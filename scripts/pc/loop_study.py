"""loop_study.py: the tables of the loop detection study from a census (scripts/pc/loop_census.py output). CPU only, no model.

python scripts/pc/loop_study.py CENSUS.json [--half A|B|all] [--fires OUT.txt]

Per build label, never pooled: the census (answers, loops by kind, distinct questions), the delay of every detector per kind (caught /
should have caught, tokens from onset to its first fire), the tokens spent after onset, the self-exit curve (per kind and per k, and
per stretch length: of the stretches that reached that point, how many the model left by itself, and of those how many answers
finished right), and per detector its fires inside stretches the model left by itself in answers that finished right (the right
answers at risk if the fire were acted on), listed one by one with --fires.

Should have caught = a loop (a stretch with k >= 2, a token run, an algorithm past its end) that the model did not leave by itself: a
close ended it, or the answer ran out. A loop the model left is not a miss; a fire on it is the cost side.
"""
import argparse
import json
from collections import Counter, defaultdict
from statistics import median

DRIVER = ('early_cycle', 'repeat_cycle', 'line_back', 'shape_cap', 'cover_cap')
MINE = ('no_new_fact', 'recheck_true', 'algorithm_end', 'token_run', 'copy_run')
KIND = {'A': 'A true equation re-checked', 'B': 'B doubt how the question reads', 'C': 'C form choice', 'D': 'D factor search / known algorithm',
        'E': 'E token run', 'F': 'F contradiction or other', 'G': 'G long division in the final answer'}


def fam(q):
    """A question's family: its id without the row number (dm_div_big-5070 -> dm_div_big)."""
    return q.rsplit('-', 1)[0]


def qf(pairs):
    """`n q / m fam` of [(row, ...)]."""
    qs = {p[0]['qid'] for p in pairs}
    return f'{len(qs)} q / {len({fam(q) for q in qs})} fam'


def left(e):
    return e['end_how'].startswith('left')


def closed(e):
    return 'close' in e['end_how'] and not left(e)


def should(e):
    return e['loop'] and not left(e)


def onset(e, which):
    return e['onset_surface'] if which == 'surface' else e['onset_relation']


def pct(xs):
    if not xs:
        return '-'
    xs = sorted(xs)
    return f'med {median(xs):,.0f}, top {", ".join(f"{x:,}" for x in xs[-3:][::-1])}'


def union_len(iv):
    tot, cur = 0, None
    for a, b in sorted(iv):
        if cur is None or a > cur[1]:
            if cur:
                tot += cur[1] - cur[0] + 1
            cur = [a, b]
        else:
            cur[1] = max(cur[1], b)
    if cur:
        tot += cur[1] - cur[0] + 1
    return tot


def report(rows, out):
    p = out.append
    eps = [(r, e) for r in rows for e in r['episodes']]
    loops = [(r, e) for r, e in eps if e['loop']]
    p(f"answers {len(rows)} ({qf([(r,) for r in rows])}), right {sum(r['right'] for r in rows)}; tokens "
      f"{sum(r['tokens'] for r in rows):,}; finish {dict(Counter(r['finish'] for r in rows))}")
    p(f"candidate stretches (k >= 1) {sum(e['structure'] == 'stretch' for _, e in eps)}; loops {len(loops)} in "
      f"{len({(r['id'], r['sample'], r['source']) for r, _ in loops})} answers / {qf(loops)}")
    p(f"  answers with no loop by structure but finish length/stuck: "
      f"{[r['id'] + '#' + str(r['sample']) for r in rows if r['finish'] in ('length', 'stuck') and not any(e['loop'] for e in r['episodes'])]}")
    # census by kind
    p('loops by kind x phase x end (n loops / distinct questions):')
    p('  kind | think: left, closed, ran out | answer: left, closed, ran out | answers right')
    for k in sorted(KIND):
        ks = [(r, e) for r, e in loops if e['kind'] == k]
        if not ks:
            continue
        cell = []
        for ph in ('think', 'answer'):
            sub = [e for _, e in ks if e['phase'] == ph]
            cell.append(f"{sum(left(e) for e in sub)}, {sum(closed(e) for e in sub)}, {sum(e['end_how'].startswith('ran out') for e in sub)}")
        p(f"  {KIND[k]:38s} | {cell[0]:12s} | {cell[1]:12s} | {sum(r['right'] for r, _ in ks)} of {len(ks)} "
          f"({qf(ks)})")
    # how the closes ended loops
    p('closes that ended a loop, by the driver check found first in replay:')
    for how, n in Counter(e['end_how'] for _, e in loops if closed(e)).most_common():
        p(f'  {how}: {n}')
    # tokens after onset
    for which in ('surface', 'relation'):
        per = defaultdict(int)
        tot = 0
        for r in rows:
            iv = [(onset(e, which), e['end']) for e in r['episodes'] if should(e)]
            tot += union_len(iv) + sum(e['cut'] for e in r['episodes'] if should(e))
            for e in r['episodes']:
                if should(e):
                    per[e['kind']] += e['end'] - onset(e, which) + 1 + e['cut']
        p(f"tokens after onset ({which}) in loops the model did not leave: {tot:,} of {sum(r['tokens'] for r in rows):,} "
          f"(per kind, overlaps counted in each: {dict(sorted(per.items()))})")
    # delay table
    p('delay of each detector, per kind (should have caught = loops not left by the model); delay = tokens from the surface onset')
    for d in DRIVER + MINE:
        line = []
        for k in sorted(KIND):
            sh = [e for _, e in loops if e['kind'] == k and should(e)]
            if not sh:
                continue
            got = [e['fires'][d] - e['onset_surface'] for e in sh if e['fires'].get(d) is not None]
            gq = [(r,) for r, e in loops if e['kind'] == k and should(e) and e['fires'].get(d) is not None]
            line.append(f"{k} {len(got)}/{len(sh)} [{qf(gq) if gq else '0 q'}] ({pct([max(0, x) for x in got])})")
        p(f'  {d:13s} ' + '; '.join(line))
    # the acting close: the tokens from onset to the close that ended it
    p('the close that acted: tokens from onset (surface / relation) to the close, per kind')
    for k in sorted(KIND):
        sh = [e for _, e in loops if e['kind'] == k and closed(e)]
        if sh:
            p(f"  {KIND[k]}: n {len(sh)}; surface {pct([e['end'] - e['onset_surface'] for e in sh])}; relation "
              f"{pct([e['end'] - e['onset_relation'] for e in sh])}")
    # self-exit curve
    st = [(r, e) for r, e in eps if e['structure'] == 'stretch']
    p('self-exit curve, stretches with no new fact: of those that reached k rewrites, left by the model (left / reached; right answers '
      'among the left)')
    for k in sorted(KIND) + ['all']:
        sub = [(r, e) for r, e in st if k == 'all' or e['kind'] == k]
        if not sub:
            continue
        cells = []
        for kk in (1, 2, 3, 4, 6, 8, 12, 16):
            reach = [(r, e) for r, e in sub if e['k'] >= kk]
            if not reach:
                break
            lf = [(r, e) for r, e in reach if left(e)]
            cells.append(f"k{kk}: {len(lf)}/{len(reach)} r{sum(r['right'] for r, _ in lf)}")
        p(f"  {k}: " + ' | '.join(cells))
    p('self-exit curve by stretch length (tokens from the relation onset to the end), all kinds:')
    cells = []
    for L in (64, 256, 1024, 2048, 4096, 8192, 16384):
        reach = [(r, e) for r, e in st if e['end'] - e['onset_relation'] >= L]
        lf = [(r, e) for r, e in reach if left(e)]
        cells.append(f"{L}: {len(lf)}/{len(reach)} r{sum(r['right'] for r, _ in lf)}")
    p('  ' + ' | '.join(cells))
    p('copy predictor: episodes by the longest copy run inside them: left / reached (right among left)')
    p('  ' + ' | '.join(f"{R}: {sum(left(e) for r, e in eps if e.get('copy_run', 0) >= R)}/"
                        f"{sum(e.get('copy_run', 0) >= R for r, e in eps)} "
                        f"r{sum(r['right'] for r, e in eps if e.get('copy_run', 0) >= R and left(e))}" for R in (64, 128, 256, 512, 1024, 4096)))
    p('token runs by rounds: left / reached (right among left)')
    tr = [(r, e) for r, e in eps if e['structure'] == 'token run']
    p('  ' + ' | '.join(f"{R}: {sum(left(e) for r, e in tr if e['k'] + 1 >= R)}/{sum(e['k'] + 1 >= R for r, e in tr)} "
                        f"r{sum(r['right'] for r, e in tr if e['k'] + 1 >= R and left(e))}" for R in (4, 8, 16, 32, 64, 128)))
    # the study's detectors: caught, delay, tokens saved, and the cost side
    p('the study\'s detectors (count-only), on loops the model did not leave and on stretches it left:')
    risk = {}
    for d in MINE + DRIVER:
        sh = [(r, e) for r, e in loops if should(e)]
        got = [(r, e) for r, e in sh if e['fires'].get(d) is not None]
        saved = sum(e['end'] - e['fires'][d] for _, e in got)
        lf = [(r, e) for r, e in eps if left(e) and e['fires'].get(d) is not None]
        lf_right = [(r, e) for r, e in lf if r['right']]
        risk[d] = lf_right
        p(f"  {d:13s} caught {len(got)}/{len(sh)} ({qf(got) if got else '0 q'} of {qf(sh) if sh else '0 q'}); tokens after its "
          f"fire (an upper bound of a saving, needs a fork test) {saved:,}; fires on stretches the model left: {len(lf)} in "
          f"{len({(r['source'], r['id'], r['sample']) for r, _ in lf})} answers, "
          f"{len({(r['source'], r['id'], r['sample']) for r, _ in lf_right})} of them right ({qf(lf_right) if lf_right else '0 q'})")
        off = 0
        for r in rows:
            iv = [(min(e['onset_relation'], e['onset_surface']), e['end']) for e in r['episodes']]
            off += sum(1 for x in r['fires'].get(d, []) if x >= r.get('prefix', 0) and not any(a <= x <= b for a, b in iv))
        p(f"  {'':13s} fires outside every candidate stretch, run or algorithm episode (first 400 a detector an answer): {off}")
    return risk


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('census')
    ap.add_argument('--half', default='all')
    ap.add_argument('--fires', default=None)
    a = ap.parse_args()
    rows = json.load(open(a.census, encoding='utf-8'))
    if a.half != 'all':
        rows = [r for r in rows if r['half'] == a.half]
    out = []
    fires = []
    for label in sorted({r['label'] for r in rows}):
        sub = [r for r in rows if r['label'] == label]
        out.append(f'==== {label} (half {a.half}; sources {sorted({r["source"] for r in sub})})')
        risk = report(sub, out)
        for d, lst in risk.items():
            for r, e in lst:
                fires.append(f"{label} | {d} | {r['source']} {r['id']}#{r['sample']} {e['phase']} kind {e['kind']} k {e['k']} onset "
                             f"{e['onset_relation']}/{e['onset_surface']} fire {e['fires'][d]} end {e['end']} {e['end_how']}")
    print('\n'.join(out))
    if a.fires:
        open(a.fires, 'w', encoding='utf-8').write('\n'.join(fires) + '\n')


if __name__ == '__main__':
    main()
