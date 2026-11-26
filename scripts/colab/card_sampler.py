"""card_sampler.py: samples one llama-server while the card smoke's real workload runs on it (2026-11-27, the developer: "smoke
against the L4 directly, no guessing"; docs/plans/2026-11-26-colab-session3-plan.md section 0a).

  python3 card_sampler.py --port 8093 --out FILE.jsonl [--every-s 60] [--stop-file PATH]

Every `every-s` seconds one JSON line: the time; the server's own counters from /metrics (needs `--metrics`, run_concurrent.py's
SERVER_METRICS=1: tokens_predicted_total, prompt_tokens_total, n_decode_total, requests_processing); the depth of the answers in
flight from /slots (per processing slot, `n_decoded` of its current answer; their count, mean and max), so two cards are compared at
a like depth and not only at a like wall time; the VM's 1-minute load average and CPU count; and nvidia-smi's utilisation and memory.
Reads only; changes no token. Stops when the stop file exists, or on SIGTERM. A field the server does not give is left out.
"""
import argparse
import json
import os
import re
import signal
import subprocess
import time
import urllib.request
from pathlib import Path

METRICS = ('tokens_predicted_total', 'prompt_tokens_total', 'n_decode_total', 'requests_processing', 'n_busy_slots_per_decode')


def get(url, timeout=10):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def metrics(port):
    out = {}
    try:
        text = get(f'http://127.0.0.1:{port}/metrics')
    except Exception as e:  # noqa: BLE001
        return {'metrics_error': repr(e)[:200]}
    for name in METRICS:
        m = re.search(r'^llamacpp:' + name + r'\s+([0-9.eE+-]+)\s*$', text, re.M)
        if m:
            out[name] = float(m.group(1))
    return out


def depth(port):
    try:
        slots = json.loads(get(f'http://127.0.0.1:{port}/slots'))
    except Exception as e:  # noqa: BLE001
        return {'slots_error': repr(e)[:200]}
    decoded = []
    for s in slots if isinstance(slots, list) else []:
        if s.get('is_processing'):
            n = (s.get('next_token') or {}).get('n_decoded')
            if isinstance(n, (int, float)):
                decoded.append(n)
    out = {'slots_total': len(slots) if isinstance(slots, list) else None, 'slots_processing': len(decoded)}
    if decoded:
        out.update(depth_mean=round(sum(decoded) / len(decoded), 1), depth_max=max(decoded))
    return out


def gpu():
    try:
        line = subprocess.run(['nvidia-smi', '--query-gpu=name,utilization.gpu,memory.used,memory.total',
                               '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=20).stdout.strip()
        name, util, used, total = [x.strip() for x in line.splitlines()[0].split(',')]
        return {'gpu': name, 'gpu_util': float(util), 'mem_used_mib': float(used), 'mem_total_mib': float(total)}
    except Exception as e:  # noqa: BLE001
        return {'gpu_error': repr(e)[:200]}


def summarize(path, skip_s=120.0):
    """The level's numbers from its samples: generated tokens per second between the first sample at least `skip_s` after the
    first one with a token count (the start: every answer at prefill) and the last; the depth then; the highest load and memory."""
    recs = [json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]
    tok = [r for r in recs if 'tokens_predicted_total' in r]
    if len(tok) < 2:
        return {'samples': len(recs), 'tok_s': None, 'why': 'fewer than two samples with a token count'}
    start = next((r for r in tok if r['t'] - tok[0]['t'] >= skip_s), tok[0])
    last = tok[-1]
    dt = last['t'] - start['t']
    out = {'samples': len(recs), 'window_s': round(dt, 1),
           'tokens': last['tokens_predicted_total'] - start['tokens_predicted_total'],
           'tok_s': round((last['tokens_predicted_total'] - start['tokens_predicted_total']) / dt, 2) if dt > 0 else None,
           'depth_mean_start': start.get('depth_mean'), 'depth_mean_end': last.get('depth_mean'),
           'slots_processing_end': last.get('slots_processing'), 'load1_max': max(r.get('load1', 0) for r in recs),
           'nproc': recs[-1].get('nproc'), 'gpu': next((r['gpu'] for r in recs if 'gpu' in r), None),
           'gpu_util_mean': round(sum(r['gpu_util'] for r in tok if 'gpu_util' in r) / max(1, sum('gpu_util' in r for r in tok)), 1),
           'mem_used_max_mib': max((r.get('mem_used_mib', 0) for r in recs), default=None)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8093)
    ap.add_argument('--out', required=True)
    ap.add_argument('--every-s', type=float, default=60.0)
    ap.add_argument('--stop-file', default='')
    ap.add_argument('--summarize', action='store_true', help='print the summary of OUT as JSON and exit')
    a = ap.parse_args(argv)
    if a.summarize:
        print(json.dumps(summarize(a.out), indent=1))
        return 0
    stop = {'now': False}
    signal.signal(signal.SIGTERM, lambda *_: stop.__setitem__('now', True))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    while not stop['now'] and not (a.stop_file and Path(a.stop_file).exists()):
        rec = {'t': round(time.time(), 1), 'load1': os.getloadavg()[0], 'nproc': os.cpu_count()}
        rec.update(metrics(a.port))
        rec.update(depth(a.port))
        rec.update(gpu())
        with open(out, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec) + '\n')
        end = time.time() + a.every_s
        while time.time() < end and not stop['now'] and not (a.stop_file and Path(a.stop_file).exists()):
            time.sleep(1)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
