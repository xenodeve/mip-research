"""run_concurrent.py: several tir4b arms at once against ONE llama-server with the MIP channel (Colab session 3, the developer's
decision of 2026-11-27: the arms run concurrently to fill the server's slots and cut the session's wall time; compute units are paid
by wall time). Started by scripts/colab/run_sandbox_available.sh with CONCURRENT=1, which builds every arm's command; this file runs
them. Label of every arm: 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4.

  python3 run_concurrent.py --spec OUT/concurrent-spec.json

The spec (JSON): {"out": DIR, "listen": 8095, "health": "http://127.0.0.1:8093/health", "server": [argv], "server_env": {..},
"server_log": FILE, "grace_s": 60, "arms": [{"arm", "cmd": [argv], "out": DIR, "port", "budget_min", "log": FILE}]}.

What it does, in order:
1. refuses a spec where two arms share an out folder, a service port or a tag, or an arm's port is the mux's (nothing is shared
   between arms but the server and the mux);
2. starts the channel mux (tools/igc/channel_mux.py) on `listen`: the server's one MIP_CHANNEL connection, routed per request to the
   arm whose `--channel-tag` the request's mip_id carries;
3. starts the server once (`server`, with `server_env`, which names the mux as MIP_CHANNEL) and waits for its health;
4. starts every arm at once, each its own tir4b process with its own out folder, live count and service port; each keeps its
   progressive records (tools/igc/run_writer.py: records.json and ids.jsonl as answers end, report.partial.json, signals.partial.jsonl
   and inflight.jsonl every 60 s and on SIGTERM);
5. cuts each arm at its own budget (`budget_min`, from the arm's start): SIGTERM (tir4b writes what it has), SIGKILL after `grace_s`;
   the arm's `<out>.cut` reads `budget`;
6. on SIGTERM to itself (the stage's own budget or the session's limit, scripts/colab/vm_stages.py, which signals the whole process
   group, so every arm has it too): waits `grace_s` for the arms to write and exit, kills what is left, stops the server and the mux;
7. writes OUT/concurrent.json: every arm's exit code, whether it was cut, its seconds, whether its report.json exists; the mux's counts.
Exit status: 0 when every arm ended with report.json and exit 0, or was cut by its budget or by a signal to the stage; 1 when an arm
failed by itself, or an arm's requests never reached its service through the mux, or the mux met a request it could not route or a
hello that differs in the tokenizer's ids (`require_routed`, on by default: such an arm ran unrecorded and unsteered); 2 when the
server did not start; 3 for a refused spec.
"""
import json
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc.channel_mux import ChannelMux  # noqa: E402

POLL_S = 2.0   # how often each arm's exit and budget are read: a cut is late by at most this, against budgets in minutes


def refuse(spec):
    """The reasons this spec must not run, or []."""
    why, seen = [], {}
    for a in spec['arms']:
        for key in ('out', 'port', 'arm'):
            v = str(Path(a[key]).resolve()) if key == 'out' else a[key]
            if (key, v) in seen:
                why.append(f'arms {seen[(key, v)]} and {a["arm"]} share {key} {a[key]}')
            seen[(key, v)] = a['arm']
        if int(a['port']) == int(spec['listen']):
            why.append(f'arm {a["arm"]}: its service port is the mux\'s ({spec["listen"]})')
        if '/' in a['arm']:
            why.append(f'arm {a["arm"]}: a tag has no `/`')
        cmd = a['cmd']
        if '--channel-tag' not in cmd or cmd[cmd.index('--channel-tag') + 1] != a['arm']:
            why.append(f'arm {a["arm"]}: its command does not carry --channel-tag {a["arm"]}')
        if '--channel-port' not in cmd or int(cmd[len(cmd) - 1 - cmd[::-1].index('--channel-port') + 1]) != int(a['port']):
            why.append(f'arm {a["arm"]}: its command\'s last --channel-port is not {a["port"]}')
        if '--out' not in cmd or Path(cmd[cmd.index('--out') + 1]).resolve() != Path(a['out']).resolve():
            why.append(f'arm {a["arm"]}: its command\'s --out is not {a["out"]}')
    return why


def healthy(url, proc, timeout):
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:
            return False
        try:
            if b'ok' in urllib.request.urlopen(url, timeout=2).read():
                return True
        except OSError:
            pass
        time.sleep(1)
    return False


def stop_proc(p, grace):
    if p.poll() is not None:
        return
    try:
        p.terminate()
        p.wait(grace)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait(30)
    except OSError:
        pass


def make_spec(out, chport, port, grace, srv, gguf, ctx, np_, sig, tpk, mode, repo):
    """The spec from the launcher's values and OUT/concurrent-arms.jsonl (one arm a line, written by the launcher): the server's line
    is the pilot's (run_sandbox_available.sh start_server), with the mux as its MIP_CHANNEL."""
    arms = [json.loads(ln) for ln in Path(out, 'concurrent-arms.jsonl').read_text(encoding='utf-8').splitlines() if ln.strip()]
    server = [srv, '-m', gguf, '-ngl', '999', '-c', str(ctx), '-np', str(np_), '-kvu', '-fa', 'on', '--no-cache-idle-slots',
              '-ctk', 'q8_0', '-ctv', 'q8_0', '-cram', '0', '--prio', '2', '--host', '127.0.0.1', '--port', str(port), '--no-webui']
    if os.environ.get('SERVER_METRICS') == '1':   # the card smoke (2026-11-27) reads tokens_predicted_total from /metrics; no token changes
        server.append('--metrics')
    return dict(out=str(out), listen=int(chport), health=f'http://127.0.0.1:{port}/health', server=server, cwd=repo,
                server_env=dict(MIP_CHANNEL=f'127.0.0.1:{chport}', MIP_CHANNEL_SIGNALS=sig, MIP_CHANNEL_TOKPROB_K=str(tpk)),
                server_log=f'{out}/llama-{mode}-concurrent.log', grace_s=float(grace), arms=arms)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == '--make-spec':
        print(json.dumps(make_spec(*argv[1:13]), indent=1))
        return 0
    spec = json.loads(Path(argv[argv.index('--spec') + 1]).read_text(encoding='utf-8'))
    out = Path(spec['out'])
    out.mkdir(parents=True, exist_ok=True)
    why = refuse(spec)
    if why:
        print('run_concurrent: refused:\n  ' + '\n  '.join(why), file=sys.stderr, flush=True)
        return 3
    grace = float(spec.get('grace_s', 60))
    poll = float(spec.get('poll_s', POLL_S))
    term = threading.Event()
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, lambda *_: term.set())

    mux = ChannelMux({a['arm']: int(a['port']) for a in spec['arms']}, '127.0.0.1', int(spec['listen']))
    mux.start()
    print(f'run_concurrent: mux on {spec["listen"]} for {[a["arm"] for a in spec["arms"]]}', flush=True)
    srv_log = open(spec.get('server_log') or out / 'llama-concurrent.log', 'w', encoding='utf-8')
    srv = subprocess.Popen(spec['server'], stdout=srv_log, stderr=subprocess.STDOUT, env=dict(os.environ, **spec.get('server_env', {})))
    procs, state = {}, {}
    rc_all = 0
    try:
        if not healthy(spec['health'], srv, float(spec.get('start_timeout_s', 180))):
            print('run_concurrent: the server did not start', file=sys.stderr, flush=True)
            srv_log.flush()
            print(Path(srv_log.name).read_text(encoding='utf-8', errors='replace')[-3000:], file=sys.stderr, flush=True)
            rc_all = 2
            return 2
        env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUNBUFFERED='1')
        for a in spec['arms']:   # all at once: each arm's service starts before its first post (tir4b), the mux joins it then
            Path(a['out']).parent.mkdir(parents=True, exist_ok=True)
            log = open(a.get('log') or out / f'{a["arm"]}.log', 'w', encoding='utf-8')
            procs[a['arm']] = (subprocess.Popen(a['cmd'], stdout=log, stderr=subprocess.STDOUT, env=env, cwd=spec.get('cwd')), log)
            state[a['arm']] = dict(start=time.time(), cut=None, rc=None)
            live = a['cmd'][a['cmd'].index('--live') + 1] if '--live' in a['cmd'] else '?'
            print(f'run_concurrent: started {a["arm"]} (live {live}, port {a["port"]}, '
                  f'budget {a.get("budget_min")} min)', flush=True)
        cutting = {}   # arm -> the time its SIGTERM went out
        while any(p.poll() is None for p, _ in procs.values()):
            now = time.time()
            for a in spec['arms']:
                name, (p, _) = a['arm'], procs[a['arm']]
                if p.poll() is not None:
                    continue
                st = state[name]
                over = a.get('budget_min') and now - st['start'] >= float(a['budget_min']) * 60
                if (over or term.is_set()) and name not in cutting:
                    st['cut'] = 'budget' if over else 'stage'
                    Path(str(a['out']) + '.cut').write_text(f'{st["cut"]}\n{int(now)}\n', encoding='utf-8')
                    print(f'run_concurrent: cut {name} ({st["cut"]}) after {now - st["start"]:.0f} s', flush=True)
                    try:
                        p.send_signal(signal.SIGTERM)
                    except OSError:
                        pass
                    cutting[name] = now
                elif name in cutting and now - cutting[name] >= grace:
                    p.kill()
            time.sleep(poll)
        for a in spec['arms']:
            p, log = procs[a['arm']]
            st = state[a['arm']]
            st['rc'] = p.wait()
            log.close()
            st['seconds'] = round(time.time() - st['start'])
            st['report'] = (Path(a['out']) / 'report.json').exists()
            ok = st['cut'] is not None or (st['rc'] == 0 and st['report'])
            if not ok:
                rc_all = 1
                print(f'run_concurrent: arm {a["arm"]} failed (exit {st["rc"]}, report.json {st["report"]})', file=sys.stderr, flush=True)
    finally:
        for name, (p, log) in procs.items():
            stop_proc(p, 5)
            if not log.closed:
                log.close()
        stop_proc(srv, 30)
        srv_log.close()
        stats = mux.stats()
        mux.stop()
        if procs and spec.get('require_routed', True):
            # an arm whose requests never reached its service ran unrecorded and unsteered: a failure, not a result (a tag the mux
            # does not know, a service that did not start); likewise any request the mux could not route
            silent = [a['arm'] for a in spec['arms'] if not stats.get(f'{a["arm"]} opens')]
            if silent or stats.get('unrouted opens') or stats.get('hello mismatch'):
                rc_all = 1
                print(f'run_concurrent: not routed: arms with no request at their service {silent}, unrouted opens '
                      f'{stats.get("unrouted opens", 0)}, hello mismatch {stats.get("hello mismatch", 0)}', file=sys.stderr, flush=True)
        summary = dict(arms={a['arm']: dict(state.get(a['arm'], {}), out=a['out'], port=a['port'], budget_min=a.get('budget_min'))
                             for a in spec['arms']}, mux=stats, server=spec['server'], exit=rc_all)
        (out / 'concurrent.json').write_text(json.dumps(summary, indent=1, default=str), encoding='utf-8')
        print('run_concurrent: ' + json.dumps(dict(exit=rc_all, mux=stats)), flush=True)
    return rc_all


if __name__ == '__main__':
    sys.exit(main())
