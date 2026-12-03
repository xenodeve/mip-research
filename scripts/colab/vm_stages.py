"""vm_stages.py: the VM side of a staged Colab session (scripts/colab/session_driver.py; AGENTS.md "One Colab session carries every test
that is ready", 2026-11-25).

  python3 vm_stages.py PLAN.json [--root /content/stages]       (started detached by the driver; returns at once with --detach)

PLAN.json: {"session_s": 4320, "stages": [{"name": "smoke", "cmd": "shell command", "out": "/content/smoke_out", "budget_min": 30},
...]}. The stages run in order, each only if the one before exited 0 or was cut by its own budget. For every stage, under ROOT:
  <name>.start            the time it started
  <name>.log              its stdout and stderr, each line with the unix time in front
  <name>.partial.tar.gz   while it runs: its `out` folder and log, packed every PARTIAL_PACK_S seconds (removed when the final pack exists)
  <name>.cut              when it was cut: why (`budget` or `session`) and the time
  <name>.rc               its exit code, then the time it ended (the stage's end marker)
  <name>.tar.gz           its `out` folder (and its log and cut marker), packed when it ends, cut or not, leaving out any .env, key or
                          credential file by name
and for the session:
  STATUS.json             rewritten every HEARTBEAT_S seconds and at every change: the stages' states, the stage running, the time
  DONE                    written once at the end: `ok`, `failed <stage>`, or `cut <stage>` (the session's limit; the end marker)

Cuts (2026-11-26: a stage cut by the session's limit with 7 of 8 answers finished lost its report and was pulled by hand):
- a stage's own budget (`budget_min`) ends: the stage is cut (`cut: budget`), packed, and the next stage starts: one long answer cannot
  eat the session;
- the session's limit: `session_s` seconds after this runner started (the driver's deadline), or a file ROOT/CUT the driver writes
  at its deadline: the stage is cut (`cut: session`), packed, and no stage after it starts.
A cut sends SIGTERM to the stage's process group (tir4b writes what it has on SIGTERM: tools/igc/run_writer.py), waits CUT_GRACE_S,
then kills what is left.

The driver reads STATUS.json and DONE with `colab download` as well as with `colab exec`, so the end is seen when one of the two
fails (2026-11-25: two status execs failed in a row and the VM sat 10 minutes idle after its job had ended). Nothing here talks to the
outside; nothing runs model-written code (a stage is a command the driver was given).
"""
import json
import os
import signal
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path

HEARTBEAT_S = 30   # how stale STATUS.json can be while a stage runs: well under the driver's poll (120 s), so a poll sees a live time
WATCH_S = 5        # how often a running stage's budget, the session's limit and ROOT/CUT are checked: a cut is late by at most this,
#                    against budgets counted in minutes
CUT_GRACE_S = 60   # from SIGTERM to SIGKILL: tir4b's cut handler writes the finished answers' report and one decode per answer in flight,
#                    the same work as one in-flight snapshot (tools/igc/run_writer.SNAPSHOT_S = 60 s apart, each a fraction of a second)
PARTIAL_PACK_S = 300   # a running stage's partial pack: session_driver.MARGIN_MIN (5 min), so when the driver's deadline comes a pack
#                        at most one margin old exists even if its cut exec is lost
SECRET_NAMES = ('.env', '.netrc', 'credentials', 'token.json', 'id_rsa', 'id_ed25519')
SECRET_SUFFIXES = ('.env', '.key', '.pem', '.p12')


def secret(name):
    low = name.lower()
    return any(s in low for s in SECRET_NAMES) or low.endswith(SECRET_SUFFIXES)


def kill_group(p, sig):
    """Signal the stage's whole process group (its shell, tir4b, a llama-server it started). On Windows (the tests on the PC) there is
    no SIGTERM to a group: the tree is ended with taskkill."""
    if p.poll() is not None:
        return
    try:
        if os.name == 'posix':
            os.killpg(p.pid, sig)
        else:
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        pass


class Runner:
    def __init__(self, plan, root, watch_s=WATCH_S, grace_s=CUT_GRACE_S, partial_pack_s=PARTIAL_PACK_S, clock=time.time):
        self.stages = plan['stages']
        self.session_s = plan.get('session_s')
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.state = {s['name']: 'waiting' for s in self.stages}
        self.current, self.lock = None, threading.Lock()
        self.watch_s, self.grace_s, self.partial_pack_s, self.clock = watch_s, grace_s, partial_pack_s, clock
        self.t0 = clock()

    def write_status(self):
        with self.lock:
            data = dict(time=int(time.time()), current=self.current, stages=dict(self.state))
        tmp = self.root / 'STATUS.json.tmp'
        tmp.write_text(json.dumps(data), encoding='utf-8')
        os.replace(tmp, self.root / 'STATUS.json')

    def heartbeat(self, stop):
        while not stop.wait(HEARTBEAT_S):
            self.write_status()

    def session_over(self):
        """'session' when the driver wrote ROOT/CUT or session_s has passed since this runner started; else None."""
        if (self.root / 'CUT').exists():
            return 'session'
        if self.session_s is not None and self.clock() - self.t0 >= float(self.session_s):
            return 'session'
        return None

    def pack(self, stage, partial=False):
        """The stage's out folder, its log and its cut marker into <name>.tar.gz, or <name>.partial.tar.gz while it runs; written to a
        temporary name and renamed, so a download never reads half a pack."""
        def keep(ti):
            return None if secret(Path(ti.name).name) else ti
        name = stage['name']
        path = self.root / (f'{name}.partial.tar.gz' if partial else f'{name}.tar.gz')
        tmp = path.with_name(path.name + '.tmp')
        try:
            with tarfile.open(tmp, 'w:gz') as tar:
                if stage.get('out') and Path(stage['out']).exists():
                    _add_tree(tar, Path(stage['out']), keep)
                for extra in (f'{name}.log', f'{name}.cut'):
                    if (self.root / extra).exists():
                        tar.add(self.root / extra, arcname=extra)
            os.replace(tmp, path)
            if not partial:
                (self.root / f'{name}.partial.tar.gz').unlink(missing_ok=True)
        except Exception as e:  # noqa: BLE001 - a pack that fails must not hide the stage's own result
            (self.root / f'{name}.packerr').write_text(repr(e), encoding='utf-8')
            tmp.unlink(missing_ok=True)

    def watch(self, stage, p, cut):
        """While the stage runs: its budget, the session's limit, ROOT/CUT; and its partial pack every partial_pack_s seconds."""
        name, started = stage['name'], self.clock()
        budget = stage.get('budget_min')
        last_pack = started
        while p.poll() is None:
            why = self.session_over()
            if why is None and budget is not None and self.clock() - started >= float(budget) * 60:
                why = 'budget'
            if why is not None:
                cut.append(why)
                (self.root / f'{name}.cut').write_text(f'{why}\n{int(time.time())}\n', encoding='utf-8')
                kill_group(p, signal.SIGTERM)
                end = self.clock() + self.grace_s
                while p.poll() is None and self.clock() < end:
                    time.sleep(min(0.5, self.watch_s))
                kill_group(p, getattr(signal, 'SIGKILL', signal.SIGTERM))
                return
            if self.clock() - last_pack >= self.partial_pack_s:
                self.pack(stage, partial=True)
                last_pack = self.clock()
            time.sleep(self.watch_s)

    def run_stage(self, stage):
        """(exit code, why it was cut or None)."""
        name = stage['name']
        (self.root / f'{name}.start').write_text(str(int(time.time())), encoding='utf-8')
        with self.lock:
            self.current, self.state[name] = name, 'running'
        self.write_status()
        cut = []
        with open(self.root / f'{name}.log', 'w', encoding='utf-8') as log:
            p = subprocess.Popen(stage['cmd'], shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                                 encoding='utf-8', errors='replace', env=dict(os.environ, **stage.get('env', {})),
                                 start_new_session=(os.name == 'posix'))   # a group of its own: a cut reaches every process of the stage
            watcher = threading.Thread(target=self.watch, args=(stage, p, cut), daemon=True)
            watcher.start()
            for line in p.stdout:
                log.write(f'{int(time.time())} {line}')
                log.flush()
            rc = p.wait()
            watcher.join(timeout=self.grace_s + self.watch_s + 5)
            if cut:
                log.write(f'{int(time.time())} [vm_stages] the stage was cut ({cut[0]}); exit code {rc}\n')
        self.pack(stage)
        (self.root / f'{name}.rc').write_text(f'{rc}\n{int(time.time())}\n', encoding='utf-8')
        with self.lock:
            self.current = None
            self.state[name] = f'cut: {cut[0]}' if cut else 'passed' if rc == 0 else f'failed {rc}'
        self.write_status()
        return rc, (cut[0] if cut else None)

    def skip_rest(self, why):
        for s in self.stages:
            if self.state[s['name']] == 'waiting':
                self.state[s['name']] = why

    def run(self):
        stop = threading.Event()
        threading.Thread(target=self.heartbeat, args=(stop,), daemon=True).start()
        self.write_status()
        verdict = 'ok'
        for stage in self.stages:
            if self.session_over():
                verdict = f'cut before {stage["name"]}'
                self.skip_rest("skipped: the session's limit")
                break
            rc, cut = self.run_stage(stage)
            if cut == 'session':
                verdict = f'cut {stage["name"]}'
                self.skip_rest("skipped: the session's limit")
                break
            if cut is None and rc != 0:
                verdict = f'failed {stage["name"]}'
                self.skip_rest('skipped: a stage before failed')
                break
        stop.set()
        self.write_status()
        (self.root / 'DONE').write_text(verdict + '\n', encoding='utf-8')
        return 0 if verdict == 'ok' else 1


def _add_tree(tar, top, keep):
    """A folder into the tar entry by entry, a file that vanishes between the listing and its read skipped (the review of
    2026-11-26, R18: tir4b's atomic writes create and rename `.x.tmp` files in the folder while a stage runs; tarfile's own recursive
    add lists the folder, then reads each name, and one vanished name failed the whole partial pack)."""
    def add(path, arc, recursive=False):
        try:
            tar.add(str(path), arcname=arc, recursive=recursive, filter=keep)
        except FileNotFoundError:
            pass
    add(top, top.name)
    for dirpath, dirnames, filenames in os.walk(top):
        rel = Path(dirpath).relative_to(top)
        for n in sorted(dirnames) + sorted(filenames):
            add(Path(dirpath) / n, str(Path(top.name) / rel / n).replace(os.sep, '/'))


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
    if '--session-s' in argv:   # the driver's deadline as seconds left at the launch exec (R16): the later of the two reads is used
        try:
            s = float(argv[argv.index('--session-s') + 1])
            plan['session_s'] = s if plan.get('session_s') is None else min(float(plan['session_s']), s)
        except (ValueError, IndexError):
            pass
    return Runner(plan, root).run()


if __name__ == '__main__':
    sys.exit(main())
