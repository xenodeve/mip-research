"""route_reach.py: where --system-route (a) writes an answer at once and what the candidate checker reads, per source, on the tree in
hand (the second review of 2026-11-26: the reach before and after the grammar). PC only; no model.

  python scripts/pc/route_reach.py QUESTIONS.json            (run from the tree to measure; PYTHONPATH set to that tree)

QUESTIONS.json (outside the repository: MATH-500 text stays there): [{source, qid, family, answers, question}], one entry per distinct
question of a source (the stored answers by source, the census, the held-out set). Route (a) is the real path: tir4b's
route_at_start through a stub rollout (tools/test_review_1126._RouteStub), so both evaluators and the question's own text are read
as in a run. Prints per source: distinct questions, the questions route (a) writes (and their answers on record, and families), the
candidate checker's reading by kind. Ids and counts only, never question text.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    from tools.igc import candidate_check as cc
    from tools.test_review_1126 import route_a
    rows = json.loads(Path(argv[0]).read_text(encoding='utf-8'))
    by = defaultdict(list)
    for r in rows:
        by[r['source']].append(r)
    for src, rs in by.items():
        wrote = [r for r in rs if r['question'] and route_a(r['question']) is not None]
        kinds = Counter((cc.read_question(r['question']).kind or 'not read') if r['question'] else 'no question' for r in rs)
        print(f'{src}: {len(rs)} questions; route (a) writes {len(wrote)} questions ({sum(r["answers"] for r in wrote)} answers on '
              f'record, {len({r["family"] for r in wrote})} families): {sorted(r["qid"] for r in wrote)}')
        print(f'  candidate_check reads: {dict(kinds)}')


if __name__ == '__main__':
    main()
