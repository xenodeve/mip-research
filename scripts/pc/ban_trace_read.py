"""ban_trace_read.py (PB-46 (i)): reads one arm's ban-trace.jsonl (py4d_fork.BanTrace) for the slow mode. Counts and times only.

Per answer: asks, the sums of dt_ms (its token time), whole_ms (the service step), gap_ms (everything outside it) and cpu_ms. For the
answers with at least `--long` asks: six bins in ask order with the mean of each time and of the ban's parts, the median slot length,
the codes and the number of values proved false (nf); the walked steps' ban_ms regressed on nf, and the same nf's first half against its
second (a growth with the reply inside one nf would show there); the rounds (a change of nf: a rebuild with one more value) and their
walked steps; between the two longest answers, how much of each one's gap lies under the other's service steps, the delay from the
other's step end to its next ask, and how often their steps alternate. argv: TRACE [--long N] [--out JSON]"""
import argparse
import bisect
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path


def read(path):
    out = []
    for ln in Path(path).read_text(encoding='utf-8').splitlines():
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 2) if xs else None


def intervals(v):
    return [(x['t'] - x['whole_ms'] / 1e3, x['t']) for x in v]


def covered(gs, ge, iv):
    ends = [e for _, e in iv]
    j, c = bisect.bisect_left(ends, gs), 0.0
    while j < len(iv) and iv[j][0] < ge:
        s, e = iv[j]
        c += max(0.0, min(e, ge) - max(s, gs))
        j += 1
    return c


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('trace')
    p.add_argument('--long', type=int, default=5000)
    p.add_argument('--out')
    a = p.parse_args(argv)
    L = read(a.trace)
    by = defaultdict(list)
    for x in L:
        by[x['k']].append(x)
    res = dict(trace=str(a.trace), lines=len(L), answers={})
    for k, v in sorted(by.items()):
        res['answers'][k] = dict(asks=len(v), at=[v[0]['at'], v[-1]['at']],
                                 sum_s={f: round(sum(x[f] or 0 for x in v) / 1e3, 1) for f in ('dt_ms', 'whole_ms', 'gap_ms', 'cpu_ms')},
                                 why=dict(Counter(x['why'] for x in v)))
    long_keys = sorted((k for k, v in by.items() if len(v) >= a.long), key=lambda k: -len(by[k]))
    res['long'] = {}
    for k in long_keys:
        v, n, bins = by[k], len(by[k]), []
        for b in range(6):
            s = v[b * n // 6:(b + 1) * n // 6]
            bins.append(dict(at=[s[0]['at'], s[-1]['at']], asks=len(s), **{f'mean_{f}': mean([x[f] for x in s]) for f in
                             ('dt_ms', 'whole_ms', 'gap_ms', 'cpu_ms', 'tir4b_ms', 'ban_ms', 'slot_ms', 'dec_ms')},
                             median_sl=st.median([x['sl'] or 0 for x in s]), max_ws=max(x['ws'] or 0 for x in s),
                             nf=[min(x['nf'] or 0 for x in s), max(x['nf'] or 0 for x in s)], why=dict(Counter(x['why'] for x in s)),
                             walked=sum(x['walked'] is True for x in s)))
        W = [x for x in v if x['walked'] is True and x['why'] == 'no_token' and x['sk'] == 'line' and x['nf']]
        fit = None
        if len(W) > 2:
            xs, ys = [x['nf'] for x in W], [x['ban_ms'] for x in W]
            mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
            sxx = sum((q - mx) ** 2 for q in xs)
            if sxx:
                b = sum((q - mx) * (r - my) for q, r in zip(xs, ys)) / sxx
                fit = dict(steps=len(W), ms_per_value=round(b, 2), intercept_ms=round(my - b * mx, 1))
        halves = []
        byn = defaultdict(list)
        for x in W:
            byn[x['nf']].append(x['ban_ms'])
        for nf_, s in sorted(byn.items()):
            if len(s) >= 20:
                h = len(s) // 2
                halves.append([nf_, round(st.median(s[:h]), 1), round(st.median(s[h:]), 1)])
        rounds, cur, prev = [], [], None
        for x in v:
            if x['nf'] != prev and cur:
                rounds.append((prev, cur))
                cur = []
            prev = x['nf']
            cur.append(x)
        if cur:
            rounds.append((prev, cur))
        walked_by_round = [sum(x['walked'] is True for x in c) for _, c in rounds]
        res['long'][k] = dict(bins=bins, walked_no_token_fit=fit, same_nf_first_vs_second_half_median_ban_ms=halves,
                              rounds=len(rounds), asks_per_round_median=st.median(len(c) for _, c in rounds),
                              walked_per_round=[min(walked_by_round), st.median(walked_by_round), max(walked_by_round)],
                              bans_per_round_equal_nf=sum(sum(x['why'] == 'ban' for x in c) == nf_ for nf_, c in rounds))
    if len(long_keys) >= 2:
        A, B = by[long_keys[0]], by[long_keys[1]]
        pair = {}
        for name, S, other in ((long_keys[0], A, intervals(B)), (long_keys[1], B, intervals(A))):
            big = [x for x in S[1:] if x['gap_ms'] and x['gap_ms'] >= 300]
            allg = [x for x in S[1:] if x['gap_ms']]
            cov = lambda xs: round(sum(covered(x['t'] - x['whole_ms'] / 1e3 - x['gap_ms'] / 1e3, x['t'] - x['whole_ms'] / 1e3, other)
                                       for x in xs), 1)
            ends = sorted(e for _, e in other)
            d = []
            for x in big:
                ask = x['t'] - x['whole_ms'] / 1e3
                j = bisect.bisect_left(ends, ask) - 1
                if j >= 0:
                    d.append((ask - ends[j]) * 1e3)
            d.sort()
            pair[name] = dict(gaps_300ms=len(big), gaps_300ms_s=round(sum(x['gap_ms'] for x in big) / 1e3, 1),
                              under_other_service_s=cov(big), all_gaps_s=round(sum(x['gap_ms'] for x in allg) / 1e3, 1),
                              all_under_other_service_s=cov(allg),
                              ask_after_other_step_end_ms_p10_p50_p90=[round(d[int(q * len(d))], 1) for q in (.1, .5, .9)] if d else None)
        ev = sorted([(s, 0) for s, _ in intervals(A)] + [(s, 1) for s, _ in intervals(B)])
        pair['alternating_adjacent_steps'] = [sum(1 for x, y in zip(ev, ev[1:]) if x[1] != y[1]), len(ev) - 1]
        res['pair'] = pair
    print(json.dumps(res, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
