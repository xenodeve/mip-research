"""vm_stages.py: the VM side of a staged Colab session (scripts/colab/session_driver.py; AGENTS.md "One Colab session carries every test
that is ready", 2026-11-25).

  python3 vm_stages.py PLAN.json [--root /content/stages]       (started detached by the driver; returns at once with --detach)

PLAN.json: {"stages": [{"name": "smoke", "cmd": "shell command", "out": "/content/smoke_out"}, ...]}. The stages run in order, each
only if the one before exited 0. For every stage, under ROOT:
  <name>.start            the time it started
  <name>.log              its stdout and stderr, each line with the unix time in front
  <name>.rc               its exit code, then the time it ended (the stage's end marker)
  <name>.tar.gz           its `out` folder (and its log), packed when it ends, leaving out any .env, key or credential file by name
and for the session:
  STATUS.json             rewritten every HEARTBEAT_S seconds and at every change: the stages' states, the stage running, the time
  DONE                    written once at the end: `ok` or `failed <stage>` (the end marker of the whole plan)

The driver reads STATUS.json and DONE with `colab download` as well as with `colab exec`, so the end is seen when one of the two
fails (2026-11-25: two status execs failed in a row and the VM sat 10 minutes idle after its job had ended). Nothing here talks to the
outside; nothing runs model-written code (a stage is a command the driver was given).
"""
import json
import os
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path

HEARTBEAT_S = 30   # how stale STATUS.json can be while a stage runs: well under the driver's poll (120 s), so a poll sees a live time
SECRET_NAMES = ('.env', '.netrc', 'credentials', 'token.json', 'id_rsa', 'id_ed25519')
SECRET_SUFFIXES = ('.env', '.key', '.pem', '.p12')


def secret(name):
    low = name.lower()
    return any(s in low for s in SECRET_NAMES) or low.endswith(SECRET_SUFFIXES)


class Runner:
    def __init__(self, plan, root):
        self.stages = plan['stages']
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.state = {s['name']: 'waiting' for s in self.stages}
        self.current, self.lock = None, threading.Lock()

    def write_status(self):
        with self.lock:
            data = dict(time=int(time.time()), current=self.current, stages=dict(self.state))
        tmp = self.root / 'STATUS.json.tmp'
        tmp.write_text(json.dumps(data), encoding='utf-8')
        os.replace(tmp, self.root / 'STATUS.json')

    def heartbeat(self, stop):
        while not stop.wait(HEARTBEAT_S):
            self.write_status()

    def pack(self, stage):
        def keep(ti):
            return None if secret(Path(ti.name).name) else ti
        path = self.root / f'{stage["name"]}.tar.gz'
        try:
            with tarfile.open(path, 'w:gz') as tar:
                if stage.get('out') and Path(stage['out']).exists():
                    tar.add(stage['out'], arcname=Path(stage['out']).name, filter=keep)
                tar.add(self.root / f'{stage["name"]}.log', arcname=f'{stage["name"]}.log')
        except Exception as e:  # noqa: BLE001 - a pack that fails must not hide the stage's own result
            (self.root / f'{stage["name"]}.packerr').write_text(repr(e), encoding='utf-8')

    def run_stage(self, stage):
        name = stage['name']
        (self.root / f'{name}.start').write_text(str(int(time.time())), encoding='utf-8')
        with self.lock:
            self.current, self.state[name] = name, 'running'
        self.write_status()
        with open(self.root / f'{name}.log', 'w', encoding='utf-8') as log:
            p = subprocess.Popen(stage['cmd'], shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                                 encoding='utf-8', errors='replace', env=dict(os.environ, **stage.get('env', {})))
            for line in p.stdout:
                log.write(f'{int(time.time())} {line}')
                log.flush()
            rc = p.wait()
        self.pack(stage)
        (self.root / f'{name}.rc').write_text(f'{rc}\n{int(time.time())}\n', encoding='utf-8')
        with self.lock:
            self.current, self.state[name] = None, 'passed' if rc == 0 else f'failed {rc}'
        self.write_status()
        return rc

    def run(self):
        stop = threading.Event()
        threading.Thread(target=self.heartbeat, args=(stop,), daemon=True).start()
        self.write_status()
        verdict = 'ok'
        for stage in self.stages:
            if self.run_stage(stage) != 0:
                verdict = f'failed {stage["name"]}'
                for s in self.stages:
                    if self.state[s['name']] == 'waiting':
                        self.state[s['name']] = 'skipped: a stage before failed'
                break
        stop.set()
        self.write_status()
        (self.root / 'DONE').write_text(verdict + '\n', encoding='utf-8')
        return 0 if verdict == 'ok' else 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    plan_path = argv[0]
    root = argv[argv.index('--root') + 1] if '--root' in argv else '/content/stages'
    if '--detach' in argv:   # the driver's exec returns at once; the runner goes on after the client's call ends
        rest = [a for a in argv if a != '--detach']
        subprocess.Popen([sys.executable, '-u', __file__] + rest, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        print('detached', flush=True)
        return 0
    plan = json.loads(Path(plan_path).read_text(encoding='utf-8'))
    return Runner(plan, root).run()


if __name__ == '__main__':
    sys.exit(main())
