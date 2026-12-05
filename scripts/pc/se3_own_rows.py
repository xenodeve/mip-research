"""se3_own_rows.py: the own-article rows of a drawn Search set, cut into first-pass chunks (modules master plan SE3; the fresh-set
confirmation, 2026-12-05, built as the final half's rows-se3final-own*.jsonl were). CPU only, no model. Reads the drawn rows and the
oracle fact file (se3_oracle_facts.py), both outside the repository; prints ids-free counts only.

THE RULE (fixed before any answer; the final half's): a row is in the own-article tier when its fact entry has a fact and
own_article true (questions, gold and the frozen DK1 store only, no answer of the model). The own rows are the drawn rows' objects
byte for byte (the line as written), in the order of the 300-row chunks the final half was cut into (WORK/search/make_rows.py's rule):
each set's rows in ascending sha256(SALT + id), then ten blocks, block i = the set's i-th tenth of PopQA then of SimpleQA (20 + 10 for
200 + 100); the own rows keep that order and are cut into N chunks of sizes as equal as can be, the larger first (138 into 5: 28, 28,
28, 27, 27). SALT is the set's draw salt (final half `search-1201|20261201|`, fresh set `search-fresh-1205|20261205|`).
Checked: on the final half's rows and facts with its salt it rebuilds rows-se3final-own.jsonl and its five chunks byte for byte.

    python -I scripts/pc/se3_own_rows.py ROWS FACTS OUT_PREFIX --salt SALT [--chunks 5]
      writes OUT_PREFIX.jsonl, OUT_PREFIX-c00.jsonl .. and OUT_PREFIX-ids.json (ids by chunk)
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


def own_ids(facts_lines):
    return {x['id'] for x in map(json.loads, facts_lines) if x.get('fact') and x.get('own_article')}


def chunk_sizes(n, k):
    return [n // k + (i < n % k) for i in range(k)]


def cut(lines, k):
    out, at = [], 0
    for size in chunk_sizes(len(lines), k):
        out.append(lines[at:at + size])
        at += size
    return out


def block_order(lines, salt, blocks=10):
    """The lines in make_rows.py's order: per set by sha256(salt + id), then `blocks` blocks of each set's next share."""
    by = {}
    for l in lines:
        r = json.loads(l)
        by.setdefault(r['set'], []).append((hashlib.sha256((salt + r['id']).encode('utf-8')).hexdigest(), l))
    sets = [s for s in ('popqa', 'simpleqa') if s in by] + sorted(set(by) - {'popqa', 'simpleqa'})
    for s in sets:
        if len(by[s]) % blocks:
            raise SystemExit(f'{s}: {len(by[s])} rows do not cut into {blocks} equal blocks')
        by[s] = [l for _, l in sorted(by[s])]
    out = []
    for i in range(blocks):
        for s in sets:
            n = len(by[s]) // blocks
            out += by[s][i * n:(i + 1) * n]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('rows')
    ap.add_argument('facts')
    ap.add_argument('out_prefix')
    ap.add_argument('--salt', required=True)
    ap.add_argument('--chunks', type=int, default=5)
    a = ap.parse_args(argv)
    rows = [l for l in Path(a.rows).read_text(encoding='utf-8').splitlines() if l.strip()]
    facts = [l for l in Path(a.facts).read_text(encoding='utf-8').splitlines() if l.strip()]
    ids = [json.loads(l)['id'] for l in rows]
    if sorted(json.loads(l)['id'] for l in facts) != sorted(ids):
        raise SystemExit('the fact file does not hold exactly the drawn rows')
    tier = own_ids(facts)
    own = [l for l in block_order(rows, a.salt) if json.loads(l)['id'] in tier]
    parts = cut(own, a.chunks)
    pre = Path(a.out_prefix)
    pre.with_name(pre.name + '.jsonl').write_text(''.join(l + '\n' for l in own), encoding='utf-8', newline='\n')
    for i, part in enumerate(parts):
        pre.with_name(f'{pre.name}-c{i:02d}.jsonl').write_text(''.join(l + '\n' for l in part), encoding='utf-8', newline='\n')
    pre.with_name(pre.name + '-ids.json').write_text(json.dumps(
        {f'c{i:02d}': [json.loads(l)['id'] for l in part] for i, part in enumerate(parts)}, indent=1) + '\n', encoding='utf-8')
    by = Counter(json.loads(l)['set'] for l in own)
    print('own rows', len(own), dict(by), 'chunks', [len(p) for p in parts],
          'by chunk and set', [dict(Counter(json.loads(l)['set'] for l in p)) for p in parts])


if __name__ == '__main__':
    sys.exit(main())
