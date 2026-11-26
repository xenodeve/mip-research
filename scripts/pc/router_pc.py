"""router_pc.py: --system-route (a) on a row file, on the PC (the second review of 2026-11-26, task 4: what the session stage `rt` would
write, computed without a VM). The real path (tir4b.route_at_start through tools/test_review_1126._RouteStub: both evaluators, the
question's own text), every written value scored by the exact scorer against the row's gold. No model, no generation.

  python scripts/pc/router_pc.py ROWS.jsonl
"""
import json
import sys
from collections import Counter

from tools.test_review_1126 import route_a
from tools.igc import exact_score as es

rows = [json.loads(ln) for ln in open(sys.argv[1], encoding='utf-8') if ln.strip()]
fam = Counter()
wrote = right = 0
wrong = []
for r in rows:
    v = route_a(r['question'])
    if v is None:
        continue
    wrote += 1
    fam[r['id'].rsplit('-', 1)[0]] += 1
    s = es.score('</think>\n$\\boxed{' + v + '}$', str(r['answer']))
    if s['verdict'] == es.RIGHT:
        right += 1
    else:
        wrong.append((r['id'], s['verdict'], v, r['answer']))
print(f'rows {len(rows)}; route (a) writes {wrote} ({dict(fam)}); right by the exact scorer {right}; not right {wrong}')
