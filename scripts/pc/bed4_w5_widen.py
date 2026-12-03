"""bed4_w5_widen.py: W5's widening rows (master plan, "W5, fixed 2026-11-29 15:30"): when the PC stack leaves fewer than 5 missed
questions on `div_big`'s arm half, W5 widens by new unseen `div_big` rows, a new seed, every id on both machines excluded, the same hash
split; not by more seeds. The rows are drawn as bed4_fp_de.draw draws (the module file's question line 2i, answer 2i + 1, bed 2's
neutral line), from the pool left after the seed-0 rows and every id in stored work (fresh_rows.seen_ids over --seen), with the seed
`bed4-w5-widen`; only ids whose sha256 starts 0-7 (the arm half, bed4_split.py) are kept, in draw order, until --n of them. CPU only.

  python -I scripts/pc/bed4_w5_widen.py --dm-dir ~/mip-work/dm-v1.0-full --seen ~/mip-work results --out ROWS.jsonl --ids IDS.json --n 42

--n: 42, the size of the first W5 set (42 arm-half questions), fixed before any widened answer exists.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAME, MODULE = 'dm_div_big', 'extrapolate/arithmetic__div_big'


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def arm_half(qid):
    return hashlib.sha256(qid.encode('utf-8')).hexdigest()[0] in '01234567'


def draw(fr, dm_dir, seen, n):
    lines = (Path(dm_dir) / (MODULE.replace('/', '__') + '.txt')).read_text(encoding='utf-8').splitlines()
    count = len(lines) // 2
    used = set(random.Random(0).sample(range(count), min(40, count))) if MODULE in fr.USED_SEED0 else set()
    used |= {int(i.rsplit('-', 1)[1]) for i in seen if i.rsplit('-', 1)[0] == NAME}
    pool = [i for i in range(count) if i not in used]
    order = random.Random('bed4-w5-widen').sample(pool, len(pool))
    pick = [i for i in order if arm_half(f'{NAME}-{i}')][:n]
    rows = [dict(id=f'{NAME}-{i}', suite='arith', group=NAME, module=MODULE, question=lines[2 * i].strip() + fr.SUFFIX_ANY,
                 answer=lines[2 * i + 1].strip()) for i in sorted(pick)]
    return rows, len(pool)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--dm-dir', required=True)
    ap.add_argument('--seen', nargs='+', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', required=True)
    ap.add_argument('--n', type=int, default=42)
    a = ap.parse_args(argv)
    fr = _load('fresh_rows_for_w5', ROOT / 'scripts' / 'pc' / 'fresh_rows.py')
    skip = [a.out, a.ids] + [str(Path(s) / k) for s in a.seen for k in ('dm-v1.0-full', 'dm-stream')]
    seen, files = fr.seen_ids(a.seen, skip=skip)
    rows, unseen = draw(fr, a.dm_dir, seen, a.n)
    ids = [r['id'] for r in rows]
    assert len(set(ids)) == len(ids) == a.n, (len(ids), a.n)
    assert not set(ids) & seen, sorted(set(ids) & seen)[:5]
    assert all(arm_half(i) for i in ids)
    Path(a.out).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    Path(a.ids).write_text(json.dumps(dict(rule=__doc__.split('\n\n')[0], seen=dict(ids=len(seen), files=files), module=MODULE,
                                           unseen=unseen, drawn=ids), indent=1) + '\n', encoding='utf-8')
    print('seen', len(seen), 'unseen pool', unseen, 'drawn', len(ids))
    return 0


if __name__ == '__main__':
    sys.exit(main())
