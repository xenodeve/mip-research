"""bed4_confirm_rows.py: the `div_big` rows of the bed 4 confirmation (master plan, "Confirmation of stack + closing-line +
relation-put", fixed 2026-12-01 before any row was drawn): new unseen `div_big` questions from the FINAL half (sha256(id)[0] in 8-f,
bed4_split.py), never read before, drawn as bed4_w5_widen.draw draws (the module file's question line 2i, answer 2i + 1, the neutral
line), from the pool left after the seed-0 rows and every id in stored work (fresh_rows.seen_ids over --seen), with the seed
`bed4-confirm-1201`, in draw order until --n. CPU only. The rows (question and gold) go to --out outside the repository; only ids go
to --ids.

  python -I scripts/pc/bed4_confirm_rows.py --dm-dir ~/mip-work/dm-v1.0-full --seen ~/mip-work <repo> --out ROWS.jsonl --ids IDS.json --n 84

--n: 84, sized from W5's discordant rate (17-19 of 336 pairs, about 1 in 19): 84 questions x 2 seeds give about 9 discordant pairs,
enough for p < 0.05 at W5's split (14 : 3); fixed before any confirmation answer exists.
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
SEED = 'bed4-confirm-1201'


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def final_half(qid):
    return hashlib.sha256(qid.encode('utf-8')).hexdigest()[0] in '89abcdef'


def draw(fr, dm_dir, seen, n):
    lines = (Path(dm_dir) / (MODULE.replace('/', '__') + '.txt')).read_text(encoding='utf-8').splitlines()
    count = len(lines) // 2
    used = set(random.Random(0).sample(range(count), min(40, count))) if MODULE in fr.USED_SEED0 else set()
    used |= {int(i.rsplit('-', 1)[1]) for i in seen if i.rsplit('-', 1)[0] == NAME}
    pool = [i for i in range(count) if i not in used]
    order = random.Random(SEED).sample(pool, len(pool))
    final = [i for i in order if final_half(f'{NAME}-{i}')]
    pick = final[:n]
    rows = [dict(id=f'{NAME}-{i}', suite='arith', group=NAME, module=MODULE, question=lines[2 * i].strip() + fr.SUFFIX_ANY,
                 answer=lines[2 * i + 1].strip()) for i in sorted(pick)]
    return rows, len(pool), len(final)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--dm-dir', required=True)
    ap.add_argument('--seen', nargs='+', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', required=True)
    ap.add_argument('--n', type=int, default=84)
    a = ap.parse_args(argv)
    fr = _load('fresh_rows_for_confirm', ROOT / 'scripts' / 'pc' / 'fresh_rows.py')
    skip = [a.out, a.ids] + [str(Path(s) / k) for s in a.seen for k in ('dm-v1.0-full', 'dm-stream')]
    seen, files = fr.seen_ids(a.seen, skip=skip)
    rows, unseen, final = draw(fr, a.dm_dir, seen, a.n)
    ids = [r['id'] for r in rows]
    assert len(set(ids)) == len(ids) == a.n, (len(ids), a.n)
    assert not set(ids) & seen, sorted(set(ids) & seen)[:5]
    assert all(final_half(i) for i in ids)
    Path(a.out).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    Path(a.ids).write_text(json.dumps(dict(rule=__doc__.split('\n\n')[0], seen=dict(ids=len(seen), files=files), module=MODULE,
                                           unseen=unseen, unseen_final_half=final, drawn=ids), indent=1) + '\n', encoding='utf-8')
    print('seen', len(seen), 'unseen pool', unseen, 'of it final half', final, 'drawn', len(ids))
    return 0


if __name__ == '__main__':
    sys.exit(main())
