"""Draw test bed 2 (2026-11-26): DeepMind questions in the two forms trust_gate trusts, for Colab session 3.

Why: --verified-candidate-close, --wrong-path and --system-route act only through tools/igc/trust_gate.act_allowed, whose trusted forms
are 'fixed arithmetic' and 'linear equation'. MATH-500 has no question in either form, so on MATH these mechanisms cannot act at all.
This bed holds questions those forms are meant to read, drawn from modules no rule was written from (AGENTS.md, "The test bed must be
able to show the claim"): its questions are each one fixed computation or one linear equation, so it measures software answering
or checking (the class "guided by software" / "written by software"), not MIP guiding a model's reasoning.

Fixed before any row was read (2026-11-26): the seed, the modules and the counts below.
  - 20 `algebra__linear_1d` (interpolate): one linear equation in one unknown, "Solve ... for x.";
  - 20 fixed arithmetic: 10 from interpolate (`arithmetic__mixed` 3, `arithmetic__add_sub_multiple` 3, `arithmetic__mul_div_multiple`
    4) and 10 from extrapolate (`*_longer`, the same 3 / 3 / 4), half from extrapolate since the longer modules drew the 4B's wrong
    answers in rounds 1-10.
Ids are `dm_<module>-<index>`, index = the question's pair index in the module's file (as scripts/a100/frozen_rows.py); every id found
in stored work (--seen: text files and the text members of .tar archives) is excluded, and the seed-0 rows the old dm arms ran on
mul_div_multiple_longer are excluded as frozen_rows.py does. Every row gets SUFFIX_ANY (the neutral line, from frozen10 on).

Source: the official DeepMind Mathematics Dataset v1.0 (Apache-2.0), extracted read-only (results/bed2/README.md).

python -I scripts/pc/bed2_rows.py --dm-dir DIR --seen DIR [DIR ...] --out ROWS.jsonl --ids results/bed2/ids-1126.json
DIR holds the module files flattened as `<split>__<module>.txt`. The rows file has the answers: keep it out of this repository.
"""
import argparse
import json
import random
import re
import tarfile
from collections import Counter
from pathlib import Path

SEED = 1126
SUFFIX_ANY = '\n\nPut the final answer in \\boxed{} at the end.'
# group name -> (file, count); the names of the two modules frozen_rows.py already drew from are kept, so its ids are excluded
MODULES = {
    'dm_linear_1d': ('interpolate/algebra__linear_1d', 20),
    'dm_mixed': ('interpolate/arithmetic__mixed', 3),
    'dm_add_sub_multiple': ('interpolate/arithmetic__add_sub_multiple', 3),
    'dm_mul_div_multiple': ('interpolate/arithmetic__mul_div_multiple', 4),
    'dm_mixed_longer': ('extrapolate/arithmetic__mixed_longer', 3),
    'dm_add_sub_longer': ('extrapolate/arithmetic__add_sub_multiple_longer', 3),
    'dm_mul_div_longer': ('extrapolate/arithmetic__mul_div_multiple_longer', 4),
}
USED_SEED0 = {'extrapolate/arithmetic__mul_div_multiple_longer', 'extrapolate/arithmetic__div_big'}   # as frozen_rows.py
ID = re.compile(r'(?:stdmath-[0-9a-f]{8}|dm_[a-z0-9_]+-\d+)')   # digits allowed in the module name (linear_1d)
TEXT = {'.json', '.jsonl', '.txt', '.md', '.log', '.py', '.sh', '.s', '.csv'}


def seen_ids(dirs):
    seen = set()
    for d in dirs:
        for p in Path(d).rglob('*'):
            if not p.is_file() or p.stat().st_size >= 400_000_000:
                continue
            if p.suffix in TEXT:
                seen.update(ID.findall(p.read_text(encoding='utf-8', errors='replace')))
            elif p.suffix == '.tar':
                try:
                    with tarfile.open(p) as t:
                        for m in t:
                            if m.isfile() and Path(m.name).suffix in TEXT and m.size < 400_000_000:
                                seen.update(ID.findall(t.extractfile(m).read().decode('utf-8', errors='replace')))
                except (tarfile.TarError, OSError):
                    pass
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dm-dir', required=True)
    ap.add_argument('--seen', nargs='+', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', required=True, help='the public id list (ids and module only)')
    a = ap.parse_args()
    seen = seen_ids(a.seen)
    print('seen ids', len(seen), dict(Counter(i.rsplit('-', 1)[0] for i in seen if i.startswith('dm_'))))
    rows = []
    for name, (module, n) in MODULES.items():
        lines = (Path(a.dm_dir) / (module.replace('/', '__') + '.txt')).read_text(encoding='utf-8').splitlines()
        pairs = [(lines[i].strip(), lines[i + 1].strip()) for i in range(0, len(lines) - 1, 2)]
        used = set(random.Random(0).sample(range(len(pairs)), min(40, len(pairs)))) if module in USED_SEED0 else set()
        used |= {int(i.rsplit('-', 1)[1]) for i in seen if i.rsplit('-', 1)[0] == name}
        pool = [i for i in range(len(pairs)) if i not in used]
        for i in sorted(random.Random(f'{SEED}-{name}').sample(pool, n)):
            rows.append(dict(id=f'{name}-{i}', suite='arith', group=name, module=module,
                             question=pairs[i][0] + SUFFIX_ANY, answer=pairs[i][1]))
    ids = [r['id'] for r in rows]
    assert len(set(ids)) == len(ids), 'duplicate ids'
    assert not set(ids) & seen, sorted(set(ids) & seen)
    Path(a.out).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    Path(a.ids).parent.mkdir(parents=True, exist_ok=True)
    Path(a.ids).write_text(json.dumps(dict(seed=SEED, rows=[dict(id=r['id'], module=r['module']) for r in rows]), indent=1) + '\n',
                           encoding='utf-8')
    print('rows', len(rows), dict(Counter(r['group'] for r in rows)), '->', a.out, a.ids)


if __name__ == '__main__':
    main()
