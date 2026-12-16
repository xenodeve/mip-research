"""llama_log_requests.py (PB-46 (i)): the per-request token times of a llama-server log, against the slot's cells, to see whether a
long answer's token time grows with its length. Per request (task): its slot, start and end (the log's clock), the cells at release
(`stop processing: n_tokens`), the decode (`eval time`: ms and tokens, the wall from the first token to the last, the channel's waits
before each sample included) and the prompt eval; `live` = the other requests that overlapped it (0: alone; a count of requests, not
of slots). Bins the requests of `--min-tokens` or more by cells (`--bin`), alone and all. Counts and times only: the log holds no
text at the default verbosity. argv: LOG [--bin 10000] [--min-tokens 200] [--out JSON]"""
import argparse
import bisect
import json
import re
import statistics

RX = re.compile(r'^(\S+) I slot +(\S+): id +(\d+) \| task (\d+) \| (.*)$')


def ts(s):
    m, sec, ms, us = s.split('.')   # minutes.seconds.ms.us
    return int(m) * 60 + int(sec) + int(ms) / 1e3 + int(us) / 1e6


def requests(path):
    R = {}
    with open(path, encoding='utf-8', errors='replace') as f:
        for ln in f:
            m = RX.match(ln)
            if not m:
                continue
            t, kind, slot, task, rest = ts(m.group(1)), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5)
            r = R.setdefault(task, dict(task=task, slot=slot))
            if kind == 'launch_slot_':
                r['start'] = t
            elif kind == 'release':
                r['end'] = t
                mm = re.search(r'n_tokens = (\d+)', rest)
                r['cells'] = int(mm.group(1)) if mm else None
            elif kind == 'print_timing':
                mm = re.search(r'prompt eval time = +([\d.]+) ms / +(\d+) tokens', rest)
                if mm:
                    r['pe_ms'], r['pe_n'] = float(mm.group(1)), int(mm.group(2))
                mm = re.search(r'^ +eval time = +([\d.]+) ms / +(\d+) tokens', rest)
                if mm:
                    r['ev_ms'], r['ev_n'] = float(mm.group(1)), int(mm.group(2))
    out = sorted((r for r in R.values() if 'start' in r and 'end' in r), key=lambda r: r['start'])
    starts, ends = [r['start'] for r in out], sorted(r['end'] for r in out)
    for r in out:
        r['live'] = bisect.bisect_left(starts, r['end']) - bisect.bisect_right(ends, r['start']) - 1
    return out


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('log')
    p.add_argument('--bin', type=int, default=10000)
    p.add_argument('--min-tokens', type=int, default=200)
    p.add_argument('--out')
    a = p.parse_args(argv)
    R = requests(a.log)
    sel = [r for r in R if r.get('ev_n', 0) >= a.min_tokens and r.get('cells')]
    bins = {}
    for which, rs in (('alone', [r for r in sel if r['live'] == 0]), ('all', sel)):
        b = {}
        for r in rs:
            b.setdefault(r['cells'] // a.bin * a.bin, []).append(r['ev_ms'] / r['ev_n'])
        bins[which] = {k: dict(n=len(v), ms_per_token_median=round(statistics.median(v), 1), max=round(max(v), 1)) for k, v in sorted(b.items())}
    res = dict(log=a.log, requests=len(R), with_min_tokens=len(sel), bin=a.bin, by_cells=bins,
               slowest=[dict(slot=r['slot'], cells=r['cells'], tokens=r['ev_n'], ms_per_token=round(r['ev_ms'] / r['ev_n'], 1),
                             live=r['live']) for r in sorted(sel, key=lambda r: -r['ev_ms'] / r['ev_n'])[:10]])
    print(json.dumps(res, indent=1))
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            json.dump(res, f, indent=1)


if __name__ == '__main__':
    main()
