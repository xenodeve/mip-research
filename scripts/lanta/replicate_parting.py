"""replicate_parting.py: where the arm's and the reference's texts part, for a replication pair (results/lanta/replication-2026-12-16),
and the tokens and answer classes of each arm on the same pairs. Counts, offsets and act names only: the reply text and the gold are
never read (the parting point is read on the token ids, ids.jsonl), the reader's files (triage.json, verdicts.json) never opened; the
arm-only and reference-only ids come from read-pair.json (replicate_read.py's output).

  python scripts/lanta/replicate_parting.py RUN [--ref control] [--arm antiloop] [--window 2-7] [--out FILE.json]

Per pair: the parting point (the first token index where the two streams of out_ids differ, injected spans included, as
scripts/pc/bed4_parting.py reads it; a strict prefix parts at its own end; two identical streams have none, `part_at` null, counted
apart as `identical` and left out of every median and of the acts "at or before" it: ERRATA MR-77), the arm's acts (ACTS below, and the `early_cycles` counter) at or before it and anywhere in the
answer. An answer with no act at or before its parting point parted by path noise; one with an act there has its act's touch checked.
Over all pairs the parting points are the noise floor. Tokens per arm on the same pairs (window and all): totals, medians, the paired
difference, split by whether the arm acted in the answer and by the reference's finish (bed4_tokens.py's split, here without the reader).
"""
import argparse
import json
import statistics
from collections import Counter
from pathlib import Path

ACTS = ('loop close', 'answer close', 'answer rewind', 'tool livelock', 'early cycle')   # the antiloop arm's acts (docs/antiloop.md)


def load(d):
    recs = {(r['id'], r['sample']): r for r in json.loads((d / 'records.json').read_text(encoding='utf-8'))}
    ids = {}
    for line in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
        if line.strip():
            x = json.loads(line)
            ids[(x['id'], x['sample'])] = x
    return recs, ids


def part(x, y):
    """The first token index where the streams differ; a strict prefix parts at its own end; None for identical streams."""
    if x == y:
        return None
    n = min(len(x), len(y))
    return next((i for i in range(n) if x[i] != y[i]), n)


def acts(rec, upto=None):
    c = Counter(e['kind'] for e in rec.get('events') or () if e.get('kind') in ACTS
                and (upto is None or (isinstance(e.get('at'), int) and e['at'] <= upto)))
    if upto is None and rec.get('early_cycles'):
        c['early cycle (counter)'] += rec['early_cycles']
    return dict(c)


def key(s):
    i, n = s.rsplit('#', 1)
    return i, int(n)


def read(run, ref='control', arm='antiloop', window=(2, 7)):
    run = Path(run)
    rr, ri = load(run / ref)
    ar, ai = load(run / arm)
    keys = sorted(rr.keys() & ar.keys())
    same_prompt = sum(ri[k]['prompt_ids'] == ai[k]['prompt_ids'] for k in keys)
    rp = json.loads((run / 'read-pair.json').read_text(encoding='utf-8'))

    def one(k):
        p = part(ri[k]['out_ids'], ai[k]['out_ids'])
        ev = ar[k].get('events') or ()
        first = min((e['at'] for e in ev if e.get('kind') in ACTS and isinstance(e.get('at'), int)), default=None)
        return dict(part_at=p, acts_before_part={} if p is None else acts(ar[k], p), acts_in_answer=acts(ar[k]), first_act_at=first,
                    ref_finish=rr[k]['finish'], arm_finish=ar[k]['finish'], arm_class=ar[k].get('answer_class'),
                    arm_tokens=ar[k]['tokens'], ref_tokens=rr[k]['tokens'])

    out = dict(run=str(run), ref=ref, arm=arm, window=list(window), pairs=len(keys), prompt_ids_equal=same_prompt)
    for scope in ('window', 'all_samples'):
        for side in ('arm_only', 'ref_only'):
            ids = sorted(set(rp[scope]['rule'][f'{side}_ids']) | set(rp[scope]['corrected'][f'{side}_ids']))
            per = {s: one(key(s)) for s in ids}
            out[f'{side}_{scope}'] = dict(
                n=len(ids), identical=sum(v['part_at'] is None for v in per.values()), with_act_before_part=sum(bool(v['acts_before_part']) for v in per.values()),
                with_act_in_answer=sum(bool(v['acts_in_answer']) for v in per.values()),
                ref_finish=dict(Counter(v['ref_finish'] for v in per.values())), per_id=per)
    allp = [part(ri[k]['out_ids'], ai[k]['out_ids']) for k in keys]
    pp = [p for p in allp if p is not None]
    out['part_all_pairs'] = dict(n=len(allp), identical=len(allp) - len(pp), parted=len(pp),
                                 median=statistics.median(pp) if pp else None, min=min(pp) if pp else None, max=max(pp) if pp else None)
    lo, hi = window
    for scope, ks in (('window', [k for k in keys if lo <= k[1] <= hi]), ('all', keys)):
        ta, tr = [ar[k]['tokens'] for k in ks], [rr[k]['tokens'] for k in ks]
        diff = [a - r for a, r in zip(ta, tr)]
        acted = [bool(acts(ar[k])) for k in ks]
        stuck = [rr[k]['finish'] != 'stop' for k in ks]

        def grp(mask):
            dd = [x for x, m in zip(diff, mask) if m]
            return dict(pairs=len(dd), diff_total=sum(dd), diff_median=statistics.median(dd) if dd else None,
                        arm_more=sum(x > 0 for x in dd), arm_less=sum(x < 0 for x in dd))
        big = max(range(len(ks)), key=lambda i: abs(diff[i]))
        cls = lambda recs: dict(Counter(recs[k].get('answer_class') for k in ks))   # noqa: E731
        right_cls = lambda recs: dict(Counter(recs[k].get('answer_class') for k in ks if recs[k].get('right')))   # noqa: E731
        out[f'tokens_{scope}'] = dict(
            pairs=len(ks), arm_total=sum(ta), ref_total=sum(tr), ratio=round(sum(ta) / sum(tr), 3),
            arm_median=statistics.median(ta), ref_median=statistics.median(tr), diff_median=statistics.median(diff),
            arm_max=max(ta), ref_max=max(tr),
            largest_pair=dict(id=f'{ks[big][0]}#{ks[big][1]}', diff=diff[big], arm_acted=acted[big], ref_finish=rr[ks[big]]['finish'],
                              arm_right=bool(ar[ks[big]].get('right')), ref_right=bool(rr[ks[big]].get('right'))),
            top5_abs_share=round(sum(sorted(diff, key=abs, reverse=True)[:5]) / sum(diff), 3) if sum(diff) else None,
            arm_acted=grp(acted), arm_no_act=grp([not x for x in acted]),
            ref_stuck=grp(stuck), ref_stop=grp([not x for x in stuck]),
            ref_stop_arm_acted=grp([(not s) and a for s, a in zip(stuck, acted)]),
            ref_stuck_arm_acted=grp([s and a for s, a in zip(stuck, acted)]),
            arm_class=cls(ar), ref_class=cls(rr), arm_right_by_class=right_cls(ar), ref_right_by_class=right_cls(rr),
            arm_right=sum(bool(ar[k].get('right')) for k in ks), ref_right=sum(bool(rr[k].get('right')) for k in ks),
            arm_finish=dict(Counter(ar[k]['finish'] for k in ks)), ref_finish=dict(Counter(rr[k]['finish'] for k in ks)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--ref', default='control')
    ap.add_argument('--arm', default='antiloop')
    ap.add_argument('--window', default='2-7')
    ap.add_argument('--out')
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.window.split('-'))
    res = read(a.run, a.ref, a.arm, (lo, hi))
    text = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(text, encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
