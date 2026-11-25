"""channel_timing.py: where the MIP service's time goes when many answers are in flight (2026-11-25, after the L4 look at I6 lost two
closing lines to the shim's 50 ms wait with 8 answers in flight).

  python scripts/pc/channel_timing.py --tok DIR --live 8 [--answers ID#S ...] [--tok-ms 20] [--wait-ms 2000] [--out DIR] [--extra FLAGS]

Runs tir4b (the launcher's flag stack, scripts/colab/smoke_l4.py tir4b_flags(), plus --extra) against scripts/pc/fake_llama_server.py on
stored answers of results/token-channel/miss1/a, with MIP_CHANNEL_TIMING set, and prints:
- the shim side (the fake's --timing): every plan wait, seq 0 apart from the other asks: count, median, 90th / 99th percentile, max,
  how many over 50 ms (the real shim's MIP_CHANNEL_MS) and how many never came within --wait-ms;
- the service side: per message kind, the time it waited before the service's reader read it and the time the reader took on it.
A long --wait-ms lets a late plan still arrive, so its lateness is measured instead of cut at 50 ms.

Limits: the fake replays stored text (scripts/pc/fake_llama_server.py, "Limits"); --tok-ms paces each answer's tokens (0: as fast as
the CPU goes, a heavier load than any live server); the PC is not the VM (16 logical CPUs here, 12 vCPU on the Colab L4).
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
STORED = ROOT / 'results' / 'token-channel' / 'miss1' / 'a'
# the stored answers under 20,000 tokens whose two samples are both stored (so --samples 2 replays two trajectories per row); chosen
# by length only, before any timing was read: a long answer would make a paced run last past an hour
ROWS16 = ['dm_mul_div_longer-1505', 'dm_swr_p_sequence-3480', 'dm_div_big-4138', 'dm_div_big-9991', 'dm_mixed_longer-9951',
          'dm_swr_p_sequence-9951', 'stdmath-fbf10ed4', 'stdmath-45fa3ef2']


def pct(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(q * len(xs)))], 1)


def dist(xs):
    if not xs:
        return 'none'
    return (f'n {len(xs)}, median {round(statistics.median(xs), 1)}, p90 {pct(xs, 0.9)}, p99 {pct(xs, 0.99)}, max {round(max(xs), 1)}, '
            f'over 50 ms {sum(x > 50 for x in xs)}')


def summarize(shim_file, service_file):
    out = []
    waits = [json.loads(l) for l in open(shim_file, encoding='utf-8')] if Path(shim_file).exists() else []
    for name, sel in (('seq 0', lambda w: w['seq'] == 0), ('seq >= 1', lambda w: w['seq'] != 0)):
        ws = [w for w in waits if sel(w)]
        out.append(f'shim wait for a plan, {name}: {dist([w["wait_ms"] for w in ws])}; never came {sum(not w["got"] for w in ws)}; '
                   f'with a DAG {sum(w["dag"] for w in ws)}')
    rows = [json.loads(l) for l in open(service_file, encoding='utf-8')] if Path(service_file).exists() else []
    for kind in ('open', 'tok', 'ask', 'dist'):
        rs = [r for r in rows if r['kind'] == kind]
        if not rs:
            continue
        lag = [r['lag_ms'] for r in rs if r['lag_ms'] is not None]
        out.append(f'service {kind}: waited before read: {dist(lag)}; handled in: {dist([r["took_ms"] for r in rs])}')
        if kind in ('ask', 'dist'):
            for name, sel in (('seq 0', lambda r: r['seq'] == 0), ('seq >= 1', lambda r: r['seq'] != 0)):
                sub = [r['lag_ms'] for r in rs if sel(r) and r['lag_ms'] is not None]
                out.append(f'   {kind} {name} waited: {dist(sub)}')
    for kind in ('open', 'ask', 'dist'):
        sub = [r['took_ms'] for r in rows if r['kind'] == kind and (kind == 'open' or r['seq'] == 0) and r['took_ms'] is not None]
        if sub:
            out.append(f'service\'s own time on a seq 0 {kind} (less its writes): {dist(sub)}')
    writes = [r['took_ms'] for r in rows if r['kind'] == 'write']
    if writes:
        out.append(f'writes to the shim over 1 ms (blocked while the shim\'s reader is behind): {dist(writes)}')
    stalls = [r for r in rows if r['kind'] == 'stall']
    if stalls:
        from collections import Counter
        where = Counter(w.split(' < ')[0] for r in stalls for w in (r['took_ms'] or []) if 'wait' not in w and 'select' not in w
                        and '_lines' not in w and 'recv' not in w)
        out.append(f'process stalls over 30 ms (no Python ran): {dist([r["lag_ms"] for r in stalls])}; the busiest frames then: '
                   + '; '.join(f'{k} x{v}' for k, v in where.most_common(8)))
    plans = [r for r in rows if r['kind'] == 'plan']
    for name, sel in (('seq 0', lambda r: r['seq'] == 0), ('seq >= 1', lambda r: r['seq'] != 0)):
        out.append(f'service plan sent, from the shim\'s send, {name}: {dist([r["lag_ms"] for r in plans if sel(r)])}')
    return '\n'.join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--tok', default=os.environ.get('MIP_TOK') or str(Path.home() / 'mip-work' / 'q4b-hf'))
    ap.add_argument('--live', type=int, default=8)
    ap.add_argument('--rows', nargs='*', default=None, help='row ids (default: the first live/2 of ROWS16, two samples each)')
    ap.add_argument('--samples', type=int, default=2)
    ap.add_argument('--tok-ms', type=float, default=0.0)
    ap.add_argument('--wait-ms', type=int, default=2000)
    ap.add_argument('--extra', default='--closing-line', help='tir4b flags added to the launcher\'s stack')
    ap.add_argument('--out', default=str(ROOT / 'out' / 'channel-timing'))
    ap.add_argument('--timeout', type=int, default=5400)
    args = ap.parse_args(argv)

    import importlib.util
    spec = importlib.util.spec_from_file_location('preflight', ROOT / 'scripts' / 'pc' / 'preflight.py')
    pf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pf)
    free_port, stored_rows = pf.free_port, pf.stored_rows
    spec = importlib.util.spec_from_file_location('smoke_l4', ROOT / 'scripts' / 'colab' / 'smoke_l4.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    flags = mod.tir4b_flags(dict(EXTRA=args.extra))
    rows_ids = args.rows or ROWS16[:max(1, args.live // args.samples)]
    out = Path(args.out) / f'live{args.live}-tok{args.tok_ms:g}'
    if out.exists():
        import shutil
        shutil.rmtree(out)
    out.mkdir(parents=True)
    try:
        import transformers  # noqa: F401
        have_tf = True
    except ImportError:
        have_tf = False
    rows = stored_rows([f'{r}#0' for r in rows_ids], args.tok, have_tf)
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    only = [f'{r}#{k}' for r in rows_ids for k in range(args.samples)]
    env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', MIP_CHANNEL_TIMING=str(out / 'service-timing.jsonl'))
    env['PYTHONPATH'] = os.pathsep.join(([] if have_tf else [str(ROOT / 'scripts' / 'pc' / 'stand_in_hf')]) + [str(ROOT)])
    port, cport = free_port(), free_port()
    log = open(out / 'fake-server.log', 'w', encoding='utf-8')
    srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', str(args.tok),
                            '--ids', str(STORED / 'ids.jsonl'), '--only', *only, '--port', str(port), '--channel', f'127.0.0.1:{cport}',
                            '--wait-ms', str(args.wait_ms), '--slots', str(args.live + 1), '--tok-ms', str(args.tok_ms),
                            '--timing', str(out / 'shim-timing.jsonl')], cwd=str(ROOT), env=env, stdout=log, stderr=subprocess.STDOUT)
    began = time.monotonic()
    try:
        for _ in range(120):
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                break
            except OSError:
                time.sleep(0.5)
        cmd = [sys.executable, '-X', 'faulthandler', str(ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run', '--model', str(args.tok),
               '--server', f'http://127.0.0.1:{port}', '--rows', str(out / 'rows.jsonl'), '--samples', str(args.samples), '--seed', '1',
               '--ids', '--live', str(args.live), '--out', str(out / 'run'), '--channel-port', str(cport)] + flags
        with open(out / 'tir4b.out.log', 'w', encoding='utf-8') as so, open(out / 'tir4b.err.log', 'w', encoding='utf-8') as se:
            rc = subprocess.run(cmd, cwd=str(ROOT), env=env, stdout=so, stderr=se, timeout=args.timeout).returncode
    finally:
        srv.terminate()
        try:
            srv.wait(30)
        except subprocess.TimeoutExpired:
            srv.kill()
        log.close()
    took = round(time.monotonic() - began)
    rep = json.loads((out / 'run' / 'report.json').read_text(encoding='utf-8')) if (out / 'run' / 'report.json').exists() else {}
    head = (f'live {args.live}, {len(only)} answers ({len(rows_ids)} rows x {args.samples}), tok-ms {args.tok_ms:g}, wait-ms {args.wait_ms}, '
            f'tir4b exit {rc}, {took} s, tokens {rep.get("tokens")}, channel {rep.get("channel")}')
    text = head + '\n' + summarize(out / 'shim-timing.jsonl', out / 'service-timing.jsonl') + '\n'
    (out / 'summary.txt').write_text(text, encoding='utf-8')
    print(text, flush=True)
    return 0 if rc == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
