"""replicate_read.py: the paired read of a replication on LANTA against the PC-layer result it replicates, under the criterion committed
before any run (results/lanta/replication-2026-12-16/README.md, "Criterion").

  python scripts/lanta/replicate_read.py --ref DIR --arm DIR --window 2-7 --pc-rule "12 0" --pc-reader "10 0" [--out FILE]

Pairs are (id, sample) present in both arms; the window keeps samples lo..hi (the PC record's own read window); every pair is also
counted as info. Per scorer, the rule (`right`) and the reader's corrected score (triage.json, as scripts/pc/bed4_compare_read.scores
reads it): arm-only and ref-only right pairs, their distinct questions, the lead and the one-sided sign test (scripts/colab/select_best:
MIN_NET 2, ALPHA 0.05). The verdict per scorer, against the PC's lead (arm-only minus ref-only on the PC):
  same sign, and lead >= 2 with p < 0.05 -> "replicated"; same sign, short of that -> "same direction";
  opposite sign (more right -> wrong than fixed, for a PC gain) -> "not replicated";
  lead 0 -> "no lead" (no room or a tie: arm_only and ref_only say which; not in the criterion as given, left for a ruling).
The pair's verdict: "not replicated" when either scorer is not replicated; else "no lead" when either has no lead; else "replicated" when
both replicate; else "same direction".
Counts and ids only: never a reply text, a value or a gold. A missing triage.json (the reader not run) stops the read.
"""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SB = _load('select_best_for_rep', 'scripts/colab/select_best.py')
CR = _load('bed4_compare_read_for_rep', 'scripts/pc/bed4_compare_read.py')


def verdict(pc_lead, k, m):
    lead = k - m
    if pc_lead == 0:
        return 'no PC direction'
    s = 1 if pc_lead > 0 else -1
    if lead == 0:
        return 'no lead'
    if lead * s < 0:
        return 'not replicated'
    win, lose = (k, m) if s > 0 else (m, k)
    return 'replicated' if win - lose >= SB.MIN_NET and SB.sign_p(win, win + lose) < SB.ALPHA else 'same direction'


def _block(ref, arm, keys, pc):
    out = {}
    for i, name in ((0, 'rule'), (1, 'corrected')):
        k = [x for x in keys if arm[x][i] and not ref[x][i]]
        m = [x for x in keys if ref[x][i] and not arm[x][i]]
        pk, pm = pc[name]
        out[name] = dict(arm_only=len(k), ref_only=len(m), lead=len(k) - len(m), p=round(SB.sign_p(len(k), len(k) + len(m)), 6),
                         arm_only_q=len({q for q, _ in k}), ref_only_q=len({q for q, _ in m}),
                         arm_only_ids=sorted(f'{q}#{s}' for q, s in k), ref_only_ids=sorted(f'{q}#{s}' for q, s in m),
                         right_arm=sum(arm[x][i] for x in keys), right_ref=sum(ref[x][i] for x in keys),
                         pc=dict(arm_only=pk, ref_only=pm, lead=pk - pm), verdict=verdict(pk - pm, len(k), len(m)))
    return out


def read(ref_dir, arm_dir, window, pc_rule, pc_reader):
    ref_dir, arm_dir = Path(ref_dir), Path(arm_dir)
    for d in (ref_dir, arm_dir):
        if not (d / 'triage.json').exists():
            raise SystemExit(f'{d}: no triage.json (run the API reader first)')
    ref, arm = CR.scores(ref_dir), CR.scores(arm_dir)
    lo, hi = (int(x) for x in window.split('-'))
    pc = dict(rule=tuple(int(x) for x in pc_rule.split()), corrected=tuple(int(x) for x in pc_reader.split()))
    both = sorted(ref.keys() & arm.keys())
    win = [x for x in both if lo <= x[1] <= hi]
    res = dict(ref=str(ref_dir), arm=str(arm_dir), window=f'{lo}-{hi}', pairs=len(win), pairs_all=len(both),
               only_in_one=len(ref.keys() ^ arm.keys()), min_net=SB.MIN_NET, alpha=SB.ALPHA)
    res['window'] = _block(ref, arm, win, pc)
    res['all_samples'] = _block(ref, arm, both, pc)   # info: the criterion reads the window only
    v = [res['window'][s]['verdict'] for s in ('rule', 'corrected')]
    res['verdict'] = ('not replicated' if any(x in ('not replicated', 'no PC direction') for x in v) else
                      'no lead' if 'no lead' in v else
                      'replicated' if all(x == 'replicated' for x in v) else 'same direction')
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ref', required=True)
    ap.add_argument('--arm', required=True)
    ap.add_argument('--window', required=True)
    ap.add_argument('--pc-rule', required=True)
    ap.add_argument('--pc-reader', required=True)
    ap.add_argument('--out')
    a = ap.parse_args()
    r = read(a.ref, a.arm, a.window, a.pc_rule, a.pc_reader)
    for name in ('rule', 'corrected'):
        b = r['window'][name]
        print(f"{name:9s} window {r['window']} pairs {r['pairs']}: arm-only {b['arm_only']} ({b['arm_only_q']} q) ref-only {b['ref_only']} "
              f"({b['ref_only_q']} q) p {b['p']} | PC {b['pc']['arm_only']} vs {b['pc']['ref_only']} -> {b['verdict']}")
    print(f"verdict {r['verdict']}")
    if a.out:
        Path(a.out).write_text(json.dumps(r, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
