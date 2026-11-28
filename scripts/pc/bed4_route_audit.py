"""bed4_route_audit.py: the written-answer audit of --system-route (a) on unseen DeepMind rows, CPU only, no model (bed 4, master plan
T27, 2026-11-27).

`--system-route` writes the final answer at once when the question is one fixed computation software reads exactly (route (a), class
"written by software"). Its measurement is not a gain over control but an audit: zero wrong written answers (AGENTS.md: "a wrong answer
written by software is the one finding that stops the mechanism"). Route (a) needs no model text, so it is audited here on many rows
the model never saw: the real path (tir4b's route_at_start through the stub rollout of tools/test_review_1126.route_a) against the
dataset's own gold (the DeepMind generator's answer: an oracle that is not the code under test).

  python -I scripts/pc/bed4_route_audit.py --dm-dir DIR --seen DIR [DIR ...] --per 1000 [--out FILE]

Rows: for each module file in DIR (the DeepMind v1.0 files bed 2 kept, bed2_rows.MODULES), `--per` pairs drawn with
random.Random('bed4-route-<module>') from the pairs whose id (`dm_<group>-<index>`, bed 2's naming) is in no stored work
(fresh_rows.seen_ids over --seen) and not seed 0's draw of the modules frozen_rows.py used. The prompt line is bed 2's neutral line.
Prints per module: rows, route (a) answers, = gold, != gold (each listed by id with both values), unreadable. Ids only.
"""
import argparse
import importlib.util
import random
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--dm-dir', required=True)
    ap.add_argument('--seen', nargs='+', required=True)
    ap.add_argument('--per', type=int, default=1000)
    ap.add_argument('--out', default='')
    a = ap.parse_args(argv)
    fr = _load('fresh_rows_for_audit', ROOT / 'scripts' / 'pc' / 'fresh_rows.py')
    from tools.test_review_1126 import route_a
    seen, files = fr.seen_ids(a.seen)
    lines = [f'seen ids {len(seen)} in {files} files']
    total = Counter()
    for name, (module, _n) in fr.DM_MODULES.items():
        path = Path(a.dm_dir) / (module.replace('/', '__') + '.txt')
        text = path.read_text(encoding='utf-8').splitlines()
        count = len(text) // 2
        used = set(random.Random(0).sample(range(count), min(40, count))) if module in fr.USED_SEED0 else set()
        used |= {int(i.rsplit('-', 1)[1]) for i in seen if i.rsplit('-', 1)[0] == name}
        pool = [i for i in range(count) if i not in used]
        pick = sorted(random.Random(f'bed4-route-{module}').sample(pool, min(a.per, len(pool))))
        c, bad = Counter(), []
        for i in pick:
            q, gold = text[2 * i].strip() + fr.SUFFIX_ANY, text[2 * i + 1].strip()
            c['rows'] += 1
            wrote = route_a(q)
            if wrote is None:
                continue
            c['route (a) answers'] += 1
            try:
                same = Fraction(str(wrote).replace(' ', '')) == Fraction(gold.replace(' ', ''))
            except (ValueError, ZeroDivisionError):
                c['unreadable'] += 1
                bad.append((f'{name}-{i}', str(wrote), gold, 'unreadable'))
                continue
            c['= gold' if same else '!= gold'] += 1
            if not same:
                bad.append((f'{name}-{i}', str(wrote), gold, 'differs'))
        total.update(c)
        lines.append(f'{name} ({module}): unseen {len(pool)} of {count}; ' + ', '.join(f'{k} {v}' for k, v in c.items()))
        lines += [f'  {b[0]}: route wrote {b[1]}, gold {b[2]} ({b[3]})' for b in bad]
    lines.append('TOTAL ' + ', '.join(f'{k} {v}' for k, v in total.items()))
    text = '\n'.join(lines) + '\n'
    print(text, end='')
    if a.out:
        Path(a.out).write_text(text, encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
