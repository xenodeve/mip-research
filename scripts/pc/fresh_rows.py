"""fresh_rows.py: the rows of Colab session 3's final stage `pb` (the developer's decision of 2026-11-27: "the combination against
control on rows nobody has seen, drawn on this machine before the session (a new seed, every id seen so far excluded)").

Fixed before any row was drawn (2026-11-27):
  - SEED 1127 (the date; not the seed of any earlier draw: frozen sets 2.., bed 2 1126, the pilot 20261127 is sandbox_rows' own);
  - MATH-500 levels 1-4, never level 5: 5 per level (20 questions), drawn with random.Random(f'{SEED}-l{level}') from the level's unseen
    questions sorted by id; the row format is scripts/pc/sandbox_rows.py's (suite `stdmath`, group `math500-l<level>`, the problem as
    written, tir4b adds the model card's math line);
  - DeepMind: bed 2's module mix and counts (scripts/pc/bed2_rows.py: 20 `linear_1d`, 3 / 3 / 4 interpolate arithmetic, 3 / 3 / 4
    extrapolate `*_longer`), drawn with random.Random(f'{SEED}-<group>') from each module's unseen indices, bed 2's row format
    (suite `arith`, its neutral line);
  - seen: every id (`stdmath-<8 hex>`, `dm_<module>-<index>`, bed 2's pattern) in any text file or text member of a tar archive
    (`.tar`, `.tar.gz`, `.tgz`) under the --seen folders, plus the seed-0 rows of the two modules the old dm arms ran (as
    frozen_rows.py); the draw's own outputs (--out, --ids) are never read as seen, so a rerun draws the same rows.
Files are read line by line (the PC has little free memory). The rows (question text and gold) go to --out, OUTSIDE the repository;
only ids, subject / level / module and the unseen counts go to --ids.

  python -I scripts/pc/fresh_rows.py --math500 ~/mip-work/math500/test.jsonl --dm-dir ~/mip-work/bed2-1126/src/dm-v1.0 \
      --seen ~/mip-work "<repo>" ... --out ~/mip-work/fresh-1127 --ids results/fresh-1127/ids.json
"""
import argparse
import gzip
import io
import json
import random
import re
import sys
import tarfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc.external_score import question_id  # noqa: E402
from tools.igc.standard_score import normalize_math  # noqa: E402

SEED = 1127
MATH_PER_LEVEL = 5
LEVELS = (1, 2, 3, 4)
SUFFIX_ANY = '\n\nPut the final answer in \\boxed{} at the end.'   # bed 2's neutral line (bed2_rows.SUFFIX_ANY)
DM_MODULES = {   # bed 2's mix (bed2_rows.MODULES)
    'dm_linear_1d': ('interpolate/algebra__linear_1d', 20),
    'dm_mixed': ('interpolate/arithmetic__mixed', 3),
    'dm_add_sub_multiple': ('interpolate/arithmetic__add_sub_multiple', 3),
    'dm_mul_div_multiple': ('interpolate/arithmetic__mul_div_multiple', 4),
    'dm_mixed_longer': ('extrapolate/arithmetic__mixed_longer', 3),
    'dm_add_sub_longer': ('extrapolate/arithmetic__add_sub_multiple_longer', 3),
    'dm_mul_div_longer': ('extrapolate/arithmetic__mul_div_multiple_longer', 4),
}
USED_SEED0 = {'extrapolate/arithmetic__mul_div_multiple_longer', 'extrapolate/arithmetic__div_big'}   # as frozen_rows.py
ID = re.compile(r'(?:stdmath-[0-9a-f]{8}|dm_[a-z0-9_]+-\d+)')   # bed2_rows.ID
TEXT = {'.json', '.jsonl', '.txt', '.md', '.log', '.py', '.sh', '.s', '.csv', '.out', '.cmd', '.ps1', '.ndjson'}
SKIP_DIRS = {'.git', '.claude', '.gemini', 'node_modules', '__pycache__', 'build', 'build-mathbackend', 'q4b-hf', 'dm-v1.0'}


def _scan_lines(lines, seen):
    for line in lines:
        seen.update(ID.findall(line))


def _scan_tar(t, seen):
    for m in t:
        if m.isfile() and Path(m.name).suffix in TEXT:
            f = t.extractfile(m)
            if f is not None:
                _scan_lines(io.TextIOWrapper(f, encoding='utf-8', errors='replace'), seen)


def seen_ids(dirs, skip=()):
    """Every id in the text files and tar archives under `dirs`, but not under any path of `skip`."""
    seen, files = set(), 0
    skip = [Path(s).resolve() for s in skip]
    for d in dirs:
        d = Path(d)
        if not d.exists():
            continue
        stack = [d]
        while stack:
            cur = stack.pop()
            try:
                entries = list(cur.iterdir())
            except OSError:
                continue
            for p in entries:
                try:
                    rp = p.resolve()
                except OSError:
                    continue
                if any(rp == s or s in rp.parents for s in skip):
                    continue
                if p.is_dir():
                    if p.name not in SKIP_DIRS:
                        stack.append(p)
                    continue
                name = p.name.lower()
                try:
                    if name.endswith(('.tar.gz', '.tgz')) or p.suffix == '.tar':
                        with tarfile.open(p) as t:
                            _scan_tar(t, seen)
                    elif p.suffix == '.gz':
                        with gzip.open(p, 'rt', encoding='utf-8', errors='replace') as f:
                            _scan_lines(f, seen)
                    elif p.suffix in TEXT:
                        with open(p, encoding='utf-8', errors='replace') as f:
                            _scan_lines(f, seen)
                    else:
                        continue
                    files += 1
                except (OSError, tarfile.TarError, EOFError, ValueError):
                    continue
    return seen, files


def draw_math(math500, seen, levels=None):
    levels = LEVELS if levels is None else levels
    rows, unseen = [], {}
    by_level = {lv: [] for lv in levels}
    for line in open(math500, encoding='utf-8'):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get('level') in by_level:
            by_level[r['level']].append((question_id('stdmath', r['problem']), r))
    for lv in levels:
        free = sorted((i, r) for i, r in by_level[lv] if i not in seen)
        unseen[lv] = dict(total=len(by_level[lv]), unseen=len(free))
        if len(free) < MATH_PER_LEVEL:
            raise SystemExit(f'MATH-500 level {lv}: {len(free)} unseen questions, fewer than {MATH_PER_LEVEL}')
        for i, r in sorted(random.Random(f'{SEED}-l{lv}').sample(free, MATH_PER_LEVEL)):
            rows.append(dict(id=i, suite='stdmath', group=f'math500-l{lv}', question=r['problem'],
                             answer=normalize_math(str(r['answer'])), _subject=r.get('subject'), _level=lv))
    return rows, unseen


def draw_dm(dm_dir, seen):
    rows, unseen = [], {}
    for name, (module, n) in DM_MODULES.items():
        path = Path(dm_dir) / (module.replace('/', '__') + '.txt')
        with open(path, encoding='utf-8') as f:
            count = sum(1 for _ in f) // 2
        used = set(random.Random(0).sample(range(count), min(40, count))) if module in USED_SEED0 else set()
        used |= {int(i.rsplit('-', 1)[1]) for i in seen if i.rsplit('-', 1)[0] == name}
        pool = [i for i in range(count) if i not in used]
        unseen[name] = dict(total=count, unseen=len(pool))
        pick = sorted(random.Random(f'{SEED}-{name}').sample(pool, n))
        want, k = set(pick), 0
        pairs = {}
        with open(path, encoding='utf-8') as f:   # only the picked pairs are kept: the module files are large
            q = None
            for j, line in enumerate(f):
                if j % 2 == 0:
                    q = line.strip()
                elif j // 2 in want:
                    pairs[j // 2] = (q, line.strip())
                    k += 1
                    if k == len(want):
                        break
        for i in pick:
            rows.append(dict(id=f'{name}-{i}', suite='arith', group=name, module=module, question=pairs[i][0] + SUFFIX_ANY,
                             answer=pairs[i][1]))
    return rows, unseen


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--math500', required=True)
    ap.add_argument('--dm-dir', required=True)
    ap.add_argument('--seen', nargs='+', required=True)
    ap.add_argument('--out', required=True, help='a folder outside the repository: rows-math.jsonl, rows-dm.jsonl')
    ap.add_argument('--ids', required=True, help='the public id list (ids, subject, level, module, the unseen counts)')
    ap.add_argument('--math-levels', type=int, nargs='*', default=None, help='MATH-500 levels to draw from (default 1-4; level 5 never)')
    ap.add_argument('--seed', type=int, default=None, help='a new draw (bed 4 confirmation 2026-12-01: 1201); 1127 is fresh-1127')
    a = ap.parse_args(argv)
    global SEED
    if a.seed is not None:
        SEED = a.seed
    seen, files = seen_ids(a.seen, skip=(a.out, a.ids))
    by = Counter(i.rsplit('-', 1)[0] for i in seen)
    print('seen ids', len(seen), 'in', files, 'files;', dict(sorted(by.items())))
    assert 5 not in (a.math_levels or ()), 'MATH level 5 is never opened'
    math_rows, math_unseen = draw_math(a.math500, seen, a.math_levels)
    dm_rows, dm_unseen = draw_dm(a.dm_dir, seen)
    ids = [r['id'] for r in math_rows + dm_rows]
    assert len(set(ids)) == len(ids), 'duplicate ids'
    assert not set(ids) & seen, sorted(set(ids) & seen)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'rows-math.jsonl').write_text(''.join(json.dumps({k: v for k, v in r.items() if not k.startswith('_')}, ensure_ascii=False)
                                                 + '\n' for r in math_rows), encoding='utf-8')
    (out / 'rows-dm.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in dm_rows), encoding='utf-8')
    Path(a.ids).parent.mkdir(parents=True, exist_ok=True)
    Path(a.ids).write_text(json.dumps(dict(
        date='2026-11-27' if SEED == 1127 else None, seed=SEED, seen_ids=len(seen), seen_files=files, seen_by_prefix=dict(sorted(by.items())),
        math_unseen_by_level={str(k): v for k, v in math_unseen.items()}, dm_unseen_by_module=dm_unseen,
        math=[dict(id=r['id'], subject=r['_subject'], level=r['_level']) for r in math_rows],
        dm=[dict(id=r['id'], module=r['module']) for r in dm_rows]), indent=1) + '\n', encoding='utf-8')
    print('MATH unseen by level', {k: v['unseen'] for k, v in math_unseen.items()}, '; drawn', len(math_rows))
    print('DeepMind unseen by module', {k: v['unseen'] for k, v in dm_unseen.items()}, '; drawn', len(dm_rows))
    print('->', out / 'rows-math.jsonl', out / 'rows-dm.jsonl', a.ids)


if __name__ == '__main__':
    main()
