"""heldout_1126.py: fix a held-out set of MATH-500 questions for the widened condition reader, before anything is read (2026-11-26).

The guard against fitting (the coordinator's brief; AGENTS.md "Fix the case the structure allows, never the test set"): the condition
reader is widened from the statements of the cases only; this set is drawn first, by a seed fixed here, no rule is written from it,
and it is reported on once at the end. Population: MATH-500 test, levels 1-4, minus the census's 100 and the 5 stored-answer questions
(level 5 stays unopened). 100 questions, stratified by subject x level in proportion (largest remainder, as the census's sample.py).
Reads only the subject, the level and the problem's hash (the id); writes the ids before any question is opened.

  python scripts/pc/heldout_1126.py   -> ~/mip-work/math500/heldout-1126/ids.json and results/coverage/heldout-1126-ids.json
"""
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

SEED = 1126_2026   # fixed before any question was read; differs from the census's 20261126
N = 100
BASE = Path.home() / 'mip-work' / 'math500'
ROOT = Path(__file__).resolve().parents[2]
STORED = ['stdmath-370853d3', 'stdmath-97b18f58', 'stdmath-e3263989', 'stdmath-45fa3ef2', 'stdmath-fbf10ed4']


def main():
    rows = [json.loads(ln) for ln in (BASE / 'test.jsonl').read_text(encoding='utf-8').splitlines() if ln.strip()]
    qid = lambda r: 'stdmath-' + hashlib.sha256(r['problem'].encode('utf-8')).hexdigest()[:8]   # noqa: E731 - the census's id
    census = {x['id'] for x in json.loads((BASE / 'census' / 'sample_ids.json').read_text(encoding='utf-8'))['sample']}
    pool = [r for r in rows if r['level'] != 5 and qid(r) not in census and qid(r) not in STORED]
    cells = defaultdict(list)
    for r in pool:
        cells[(r['subject'], r['level'])].append(qid(r))
    quota = {c: N * len(v) / len(pool) for c, v in cells.items()}
    alloc = {c: int(q) for c, q in quota.items()}
    for c in sorted(quota, key=lambda c: (-(quota[c] - alloc[c]), c))[:N - sum(alloc.values())]:
        alloc[c] += 1
    rng = random.Random(SEED)
    sample = []
    for c in sorted(cells):
        sample += [dict(id=i, subject=c[0], level=c[1]) for i in rng.sample(sorted(cells[c]), alloc[c])]
    out = dict(seed=SEED, population=len(pool), excluded=dict(census=len(census), stored=len(STORED), level5='all'),
               sample=sample, by_subject=Counter(s['subject'] for s in sample), by_level=Counter(s['level'] for s in sample))
    (BASE / 'heldout-1126').mkdir(exist_ok=True)
    text = json.dumps(out, indent=1) + '\n'
    (BASE / 'heldout-1126' / 'ids.json').write_text(text, encoding='utf-8')
    (ROOT / 'results' / 'coverage' / 'heldout-1126-ids.json').write_text(text, encoding='utf-8')
    print('pool', len(pool), 'sample', len(sample), dict(out['by_level']))


if __name__ == '__main__':
    main()
