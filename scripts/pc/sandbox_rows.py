"""sandbox_rows.py: the rows of the Sandbox availability measurement (master plan G9), fixed before any model output is read (2026-11-26).

  python scripts/pc/sandbox_rows.py [--census results/coverage/2026-11-26-math-question-ceiling.json]
         [--math500 ~/mip-work/math500/test.jsonl] [--out ~/mip-work/math500/sandbox-rows] [--ids results/sandbox-available/rows.json]

From the 100 ids of the ceiling census (development rows since 2026-11-26), stratified by the census's class of each question (C kind:
formula, solve, enumerate, needs-modelling):
  pilot   5 of each class (20 questions), drawn with SEED inside each class from the ids sorted;
  main    every question with no modelling step left after the pilot (56), and 12 of the 24 needs-modelling questions left (the part
          not expected to move, as a control slice), drawn with SEED;
  spare   the other 12 needs-modelling questions (not run).
The counts are fixed here, before any model output, by the reasons in docs/plans/2026-11-26-reasoning-guidance-lines.md (the pilot
measures the opening rate; the main stage's size is the census's no-modelling share, all of it, since power is limited by control's
accuracy, not by the row count we choose). SEED is a new date seed, not the census's.

Writes the row files (id, suite, group, question, answer: the tir4b format) OUTSIDE the repository (the question text and the gold stay
out of it), and the ids with subject, level, class and stage only to --ids in the repository.
"""
import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc.external_score import question_id  # noqa: E402
from tools.igc.standard_score import normalize_math  # noqa: E402

SEED = 20261127          # fixed 2026-11-26 before any row was drawn; not the census's seed (20261126)
PILOT_PER_CLASS = 5      # 4 classes x 5 = 20 questions: the opening-rate pilot (the plan's power section says why 20)
MAIN_MODELLING = 12      # the needs-modelling slice of the main stage: half of what the pilot leaves (24)
CLASSES = ('formula', 'solve', 'enumerate', 'needs-modelling')


def draw(census):
    rows = census['rows']
    by = {c: sorted(r['id'] for r in rows if r['C_kind'] == c) for c in CLASSES}
    rnd = random.Random(SEED)
    pilot = {c: sorted(rnd.sample(by[c], PILOT_PER_CLASS)) for c in CLASSES}
    left = {c: [i for i in by[c] if i not in pilot[c]] for c in CLASSES}
    main = {c: left[c] for c in CLASSES[:3]}
    main['needs-modelling'] = sorted(rnd.sample(left['needs-modelling'], MAIN_MODELLING))
    spare = [i for i in left['needs-modelling'] if i not in main['needs-modelling']]
    info = {r['id']: r for r in rows}
    out = []
    for stage, part in (('pilot', pilot), ('main', main)):
        for c in CLASSES:
            for i in part[c]:
                out.append(dict(id=i, stage=stage, C_kind=c, V=info[i]['V'], subject=info[i]['subject'], level=info[i]['level']))
    for i in spare:
        out.append(dict(id=i, stage='spare', C_kind='needs-modelling', V=info[i]['V'], subject=info[i]['subject'], level=info[i]['level']))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--census', default=str(ROOT / 'results' / 'coverage' / '2026-11-26-math-question-ceiling.json'))
    ap.add_argument('--math500', default=str(Path.home() / 'mip-work' / 'math500' / 'test.jsonl'))
    ap.add_argument('--out', default=str(Path.home() / 'mip-work' / 'math500' / 'sandbox-rows'))
    ap.add_argument('--ids', default=str(ROOT / 'results' / 'sandbox-available' / 'rows.json'))
    a = ap.parse_args(argv)
    census = json.loads(Path(a.census).read_text(encoding='utf-8'))
    picked = draw(census)
    m5 = {}
    for line in open(a.math500, encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            m5[question_id('stdmath', r['problem'])] = r
    missing = [p['id'] for p in picked if p['id'] not in m5]
    if missing:
        raise SystemExit(f'ids not in {a.math500}: {missing}')
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for stage in ('pilot', 'main'):
        rows = [dict(id=p['id'], suite='stdmath', group=f"math500-l{p['level']}", question=m5[p['id']]['problem'],
                     answer=normalize_math(str(m5[p['id']]['answer']))) for p in picked if p['stage'] == stage]
        (out / f'{stage}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        print(stage, len(rows), '->', out / f'{stage}.jsonl')
    ids = Path(a.ids)
    ids.parent.mkdir(parents=True, exist_ok=True)
    counts = {s: dict(Counter(p['C_kind'] for p in picked if p['stage'] == s)) for s in ('pilot', 'main', 'spare')}
    ids.write_text(json.dumps(dict(date='2026-11-26', seed=SEED, source=Path(a.census).name, counts=counts, rows=picked), indent=1)
                   + '\n', encoding='utf-8')
    print('ids ->', ids, json.dumps(counts))


if __name__ == '__main__':
    main()
