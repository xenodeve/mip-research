"""bed4_jobs.py: the answer sets and the job list of bed 4's replay (scripts/pc/bed4_reach.py), written before any replay ran
(2026-11-27; the plan docs/plans/2026-11-27-per-arm-bed-plan.md, section 3). CPU only.

  python -I scripts/pc/bed4_jobs.py --sets results/bed4/sets.json --jobs results/bed4/jobs.json [--keep DIR]

Sources: the stored runs of the 4B NVFP4 W4A8 stack (token-channel dev1/dev2/miss1 arms a and b, this repository's results/; frozen10
a/a2/a3 and p24 a/b/c, KEEP = ~/mip-work/keep-2026-11-25). MATH level 5 (`stdmath` rows of these runs) is kept out: the reserve.
  W  every miss: not right by the rule, or not right by the exact scorer where the record holds it, or a finish other than `stop`;
  R  the right answers of a W question in the same run, and every right answer of frozen10 a (the general right sample).
Jobs: one per (arm, source) with W + R of that source (frozen10 a's R as its own job, `<arm>--f10-a-R`), for the arms whose flags
differ in what they act on; arms that share a detector or are a union are not replayed apart (bx-wp-silent / fact / sentence act
where bx-wp-check acts; bx-conv and bx-stack-all are unions; convention fires at the first token; control has no act; bx-route and
best-route are decided by route (a) at the first token). Order: the arms by the reach they were expected to have.
"""
import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARMS = ['stack', 'st-closing-line', 'st-verified-close', 'st-loop-trim', 'bx-vcc', 'bx-wp-check', 'bx-route', 'st-factor-fact',
        'st-suppress-wrong', 'st-relation-put', 'best', 'best-route', 'st-stream-act', 'st-glued-equals', 'st-two-eval']


def sources(keep):
    src = {f'tc-{a}-{b}': str(ROOT / 'results' / 'token-channel' / a / b) for a in ('dev1', 'dev2', 'miss1') for b in ('a', 'b')}
    src.update({f'f10-{a}': os.path.join(keep, 'f10res', 'f10_full', a) for a in ('a', 'a2', 'a3')})
    src.update({f'p24-{a}': os.path.join(keep, 'p24res', 'p24_full', a) for a in ('a', 'b', 'c')})
    return src


def miss(r):
    ex = r.get('exact') or {}
    exact_right = ex.get('verdict') == 'right' if ex else bool(r.get('right'))
    return (not r.get('right')) or (not exact_right) or r.get('finish') != 'stop'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--keep', default=str(Path.home() / 'mip-work' / 'keep-2026-11-25'))
    ap.add_argument('--sets', required=True)
    ap.add_argument('--jobs', required=True)
    a = ap.parse_args(argv)
    src = sources(a.keep)
    W, R = {}, {}
    for s, d in src.items():
        recs = [r for r in json.loads((Path(d) / 'records.json').read_text(encoding='utf-8')) if r['suite'] != 'stdmath']
        wq = {r['id'] for r in recs if miss(r)}
        W[s] = [f"{r['id']}#{r['sample']}" for r in recs if miss(r)]
        R[s] = [f"{r['id']}#{r['sample']}" for r in recs if not miss(r) and (r['id'] in wq or s == 'f10-a')]
    jobs = []
    for arm in ARMS:
        for s, d in src.items():
            only = W[s] + (R[s] if s != 'f10-a' else [])
            if only:
                jobs.append(dict(name=f'{arm}--{s}', arm=arm, run=d, only=only))
        jobs.append(dict(name=f'{arm}--f10-a-R', arm=arm, run=src['f10-a'], only=R['f10-a']))
    Path(a.sets).write_text(json.dumps(dict(W=W, R=R), indent=1), encoding='utf-8')
    Path(a.jobs).write_text(json.dumps(jobs, indent=1), encoding='utf-8')
    print(f"W {sum(map(len, W.values()))} answers, R {sum(map(len, R.values()))} answers, {len(jobs)} jobs")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
