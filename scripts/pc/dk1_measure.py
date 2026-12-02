"""dk1_measure.py: gold alias in the top k atoms of DK1's store, for the Search rows (plan docs/plans/2026-12-02-modules-master-plan.md,
DK1 = SE4; code tools/dk1/measure.py). Counts and ids into the repository (--out-json); the ranked atom ids per row outside it
(--details-dir). CPU only. Run with `python -I`. The two arms keyed by PopQA's `subj` are named `oracle_subject_*` (a live stream has
no such column); `question_key_bm25` keys on spans of the question's own text (tools/dk1/question_key.py).

  python -I scripts/pc/dk1_measure.py --store D:/dk1/store --rows C:/Users/xenod/mip-work/sets-rows/search/first-pass.jsonl \
      --popqa-tsv C:/Users/xenod/mip-work/sets/popqa/test.tsv --out-json results/modules-1201/dk1-ceiling.json \
      --details-dir C:/Users/xenod/mip-work/search/dk1 [--subset control_missed=<ids.json>]
  python -I scripts/pc/dk1_measure.py --fixture <tmp> --store <tmp>/store --out-json <tmp>/dk1.json --details-dir <tmp>/details
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.dk1 import fixture, measure  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--store', required=True)
    ap.add_argument('--rows')
    ap.add_argument('--popqa-tsv')
    ap.add_argument('--out-json', required=True)
    ap.add_argument('--details-dir', required=True)
    ap.add_argument('--subset', action='append', default=[], help='name=path of a JSON list of row ids, reported as its own group')
    ap.add_argument('--fixture', help='write the invented rows and PopQA subjects into this directory and use them')
    a = ap.parse_args()
    if a.fixture:
        d = Path(a.fixture)
        d.mkdir(parents=True, exist_ok=True)
        fixture.write_rows(d / 'rows.jsonl', d / 'popqa.tsv')
        a.rows, a.popqa_tsv = d / 'rows.jsonl', d / 'popqa.tsv'
    if not a.rows:
        ap.error('--rows is required without --fixture')
    subsets = dict(s.split('=', 1) for s in a.subset)
    rep = measure.run(store_dir=a.store, rows=a.rows, popqa_tsv=a.popqa_tsv, out_json=a.out_json, details_dir=a.details_dir,
                      subsets=subsets)
    for arm, v in rep['arms'].items():
        for s, groups in v['sets'].items():
            c = groups['all']
            print(arm, f"[{v['key_source']}]" if v.get('key_source') else '', s, 'questions', c['questions'], 'hit@k', c['hit_at'],
                  f"no_key {v['no_key'].get(s, 0)}" if 'no_key' in v else '')


if __name__ == '__main__':
    sys.exit(main())
