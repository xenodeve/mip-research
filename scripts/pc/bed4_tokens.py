"""bed4_tokens.py: the tokens each arm spent against its reference, paired by (run, id, sample), and where the difference comes from
(developer, 2026-12-01: "write the tokens used, so we know whether they are fewer or more than control, and why").

Per arm, over the pooled runs: total and median tokens (thinking and after it), the paired difference (median, mean, how many pairs
the arm spent more or less, a bootstrap 95 % interval of the ratio of totals), how much of the total difference the 5 largest pairs
carry, the difference split by the pair's outcome under the reader (both right, both wrong, arm only, reference only), and split by
whether the arm's own act fired in that answer (its flag's own event; an arm with no own event, e.g. the stack against control, is
not split). As the pairs that part do so at a median of 80-89 tokens on this server (bed4_parting.py; identical pairs left out, ERRATA MR-78), a difference where the act never fired
is path noise, so it is the floor the act's answers are read against. Answers over 50,000 tokens and the loop closes are counted
because a few long answers set a total.

  python scripts/pc/bed4_tokens.py --dirs D1 [D2 ...] --ref stack --arms a b c [--out OUT.json]
"""
import argparse
import json
import random
import statistics
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ff_fork_bank import reader_right  # noqa: E402

LONG = 50_000   # a long answer: a fifth of the 262,144-token window, fixed before any token count was read


def own_act(arm, rec):
    """Whether the arm's own flag acted in this answer (its own event in the record), None for an arm with no own event."""
    ev = rec.get('events', [])
    if arm == 'st-closing-line':
        return any(e.get('kind') == 'closing line' and e.get('applied', True) for e in ev)
    if arm == 'st-suppress-wrong':
        return any(e.get('what') == 'suppress wrong' for e in ev)
    if arm == 'st-relation-put':
        return any(str(e.get('what', '')).startswith('relation value') for e in ev)
    if arm == 'st-factor-fact':
        return any(e.get('kind') in ('factor fact', 'factor cut') or e.get('what') == 'factor fact' for e in ev)
    return None


def sign_p2(a, b):
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    return min(1.0, 2 * sum(comb(n, i) for i in range(0, k + 1)) / 2 ** n)


def load(dirs, arm):
    recs, ver = {}, {}
    for d in dirs:
        d = Path(d)
        if not (d / arm / 'records.json').exists():
            continue
        for r in json.loads((d / arm / 'records.json').read_text(encoding='utf-8')):
            recs[(d.name, r['id'], r['sample'])] = r
        for k, v in reader_right(d / arm).items():
            ver[(d.name,) + tuple(k)] = v
    return recs, ver


def block(keys, a, r):
    d = [a[k]['tokens'] - r[k]['tokens'] for k in keys]
    return dict(n=len(keys), diff_sum=sum(d), diff_median=statistics.median(d) if d else 0,
                arm_sum=sum(a[k]['tokens'] for k in keys), ref_sum=sum(r[k]['tokens'] for k in keys))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--dirs', nargs='+', required=True)
    ap.add_argument('--ref', default='stack')
    ap.add_argument('--arms', nargs='+', required=True)
    ap.add_argument('--out')
    a = ap.parse_args(argv)
    rrec, rver = load(a.dirs, a.ref)
    res = {}
    for arm in a.arms:
        arec, aver = load(a.dirs, arm)
        keys = sorted(set(arec) & set(rrec) & set(aver) & set(rver))
        if not keys:
            continue
        d = {k: arec[k]['tokens'] - rrec[k]['tokens'] for k in keys}
        tot_a, tot_r = sum(arec[k]['tokens'] for k in keys), sum(rrec[k]['tokens'] for k in keys)
        rng = random.Random(0)
        ratios = []
        for _ in range(2000):
            s = [rng.choice(keys) for _ in keys]
            ratios.append(sum(arec[k]['tokens'] for k in s) / max(1, sum(rrec[k]['tokens'] for k in s)))
        ratios.sort()
        top = sorted(keys, key=lambda k: -abs(d[k]))[:5]
        more, less = sum(1 for k in keys if d[k] > 0), sum(1 for k in keys if d[k] < 0)
        out = dict(
            pairs=len(keys), arm_tokens=tot_a, ref_tokens=tot_r, ratio=round(tot_a / tot_r, 3),
            ratio_ci95=[round(ratios[50], 3), round(ratios[1949], 3)],
            arm_thinking=sum(arec[k].get('thinking_tokens', 0) for k in keys),
            ref_thinking=sum(rrec[k].get('thinking_tokens', 0) for k in keys),
            arm_median=statistics.median(arec[k]['tokens'] for k in keys),
            ref_median=statistics.median(rrec[k]['tokens'] for k in keys),
            pair_diff_median=statistics.median(d.values()), pairs_arm_more=more, pairs_arm_less=less,
            sign_p_two_sided=round(sign_p2(more, less), 4),
            top5_pairs=[dict(key=f'{k[0]}:{k[1]}#{k[2]}', arm=arec[k]['tokens'], ref=rrec[k]['tokens'],
                             arm_right=aver[k][1], ref_right=rver[k][1]) for k in top],
            top5_share_of_diff=round(sum(d[k] for k in top) / (tot_a - tot_r), 3) if tot_a != tot_r else None,
            diff_without_top5=sum(d[k] for k in keys if k not in top),
            long_answers=dict(arm=sum(1 for k in keys if arec[k]['tokens'] > LONG), ref=sum(1 for k in keys if rrec[k]['tokens'] > LONG)),
            loop_closes=dict(arm=sum(1 for k in keys for e in arec[k].get('events', []) if e.get('kind') == 'loop close'),
                             ref=sum(1 for k in keys for e in rrec[k].get('events', []) if e.get('kind') == 'loop close')),
            by_outcome={name: block([k for k in keys if f(aver[k][1], rver[k][1])], arec, rrec) for name, f in (
                ('both_right', lambda x, y: x and y), ('both_wrong', lambda x, y: not x and not y),
                ('arm_only_right', lambda x, y: x and not y), ('ref_only_right', lambda x, y: y and not x))},
        )
        acts = {k: own_act(arm, arec[k]) for k in keys}
        if any(v is not None for v in acts.values()):
            fired = [k for k in keys if acts[k]]
            out['by_own_act'] = dict(fired=block(fired, arec, rrec), not_fired=block([k for k in keys if not acts[k]], arec, rrec))
            after = []
            for k in fired:
                ats = [e.get('at') for e in arec[k].get('events', []) if isinstance(e.get('at'), int) and own_act(arm, dict(events=[e]))]
                if ats:
                    after.append(arec[k]['tokens'] - min(ats))
            out['by_own_act']['fired_tokens_after_first_act_median'] = statistics.median(after) if after else None
        res[arm] = out
        print(f"{arm}: {tot_a:,} vs {a.ref} {tot_r:,} (x{out['ratio']}, 95% {out['ratio_ci95']}), median {out['arm_median']} vs "
              f"{out['ref_median']}, pairs more/less {more}/{less} (p {out['sign_p_two_sided']}), top5 share {out['top5_share_of_diff']}, "
              f"long {out['long_answers']}, loop closes {out['loop_closes']}")
        for name, b in out['by_outcome'].items():
            print(f"   {name}: n {b['n']} diff {b['diff_sum']:+,} median {b['diff_median']}")
        if 'by_own_act' in out:
            for name in ('fired', 'not_fired'):
                b = out['by_own_act'][name]
                print(f"   act {name}: n {b['n']} diff {b['diff_sum']:+,} median {b['diff_median']} (arm {b['arm_sum']:,} ref {b['ref_sum']:,})")
            print(f"   tokens after the first act, median: {out['by_own_act']['fired_tokens_after_first_act_median']}")
    if a.out:
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
