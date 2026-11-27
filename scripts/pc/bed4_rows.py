"""bed4_rows.py: bed 4, the per-arm bed: each session-3 arm's own rows, from where its software acted in the replay (bed4_read.py's
JSON), and the first-pass pools for the arms no stored row can show (master plan T27; plan
docs/plans/2026-11-27-per-arm-bed-plan.md). CPU only; no model, no network.

Rules (written before any row was chosen; the plan states them too):
  part A   the questions of the stored misses (W: wrong by the exact scorer, `stuck` or `length`; NVFP4 stack runs; MATH level 5 never)
           where the arm's own software acted in the replay. For a point on the stack (st-*, best, best-route) a question is dropped
           when the stack's own replay already steers a value within the first false line (a steered value whose index lies from 8
           tokens before to 40 after the line's start, on a class-2 or class-3 answer: a slip at a place a reader reads): today's
           stack reaches it, and the point's row would measure the stack. For the arms on control's base (bx-*): the plain
           model's misses on record whose text is here (round 9's partial list, bed 3's A2) and the acted questions, kept only in a
           form the trust gate trusts (it refuses every other act). For the stack (against control): those plain misses, any form.
  part B   the questions of stored right answers (R) where the arm's software acted in the replay, plus the MATH pilot questions where
           the arm acted live on a right answer in session 3 m1 (its own records).
  pools    unseen rows for the first passes, drawn now with fixed seeds from the files on this machine (every id in stored work
           excluded, fresh_rows.seen_ids; the fresh-1127 ids are in stored work): DeepMind `dm_mixed_longer`, `dm_mul_div_longer`
           (round 9's prompt line, the condition under which the plain model's misses were recorded), `dm_linear_1d` (bed 2's neutral
           line), and every unseen MATH-500 question of levels 3 and 4. MATH level 5 is never drawn.

Writes the rows (question and gold) outside the repository (--out: <arm>/rows-A.jsonl, rows-B.jsonl; firstpass/*.jsonl) and the ids,
family, level and part only into --ids (the repository).

  python -I scripts/pc/bed4_rows.py --read READ.json --reach DIR --m1 PILOT_DIR --bed3 ~/mip-work/bed3 --dm-dir DIR
         --math500 FILE --seen DIR [DIR ...] --out ~/mip-work/bed4 --ids results/bed4/ids.json
"""
import argparse
import glob
import importlib.util
import json
import os
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
PROMPT_R9 = '\n\nGive the final answer as a single number in \\boxed{} at the end.'   # round 9's numeric rows (bed 3, section 4)
FIRST_PASS = {   # name: (module, rows, prompt line); sizes from the plan's section 6 (the power table and the cost)
    'dm_mixed_longer': ('extrapolate/arithmetic__mixed_longer', 60, PROMPT_R9),
    'dm_mul_div_longer': ('extrapolate/arithmetic__mul_div_multiple_longer', 40, PROMPT_R9),
    'dm_linear_1d': ('interpolate/algebra__linear_1d', 40, None),
}
STACK_BASE = ('st-closing-line', 'st-verified-close', 'st-loop-trim', 'st-factor-fact', 'st-suppress-wrong', 'st-relation-put',
              'st-stream-act', 'st-glued-equals', 'st-two-eval', 'best', 'best-route')


def _trimmed(e):
    from tools.igc.tir4b import loop_trim_cut
    return loop_trim_cut(e) > 0


M1_OWN = {   # the live event of each arm's own flag (bed4_read.OWN), for part B on the MATH pilot
    'st-closing-line': lambda e: e.get('kind') == 'closing line',
    'st-loop-trim': lambda e: _trimmed(e),   # wherever the trim is recorded (tir4b.loop_trim_cut)
    'st-verified-close': lambda e: e.get('kind') == 'verified close',
    'st-factor-fact': lambda e: e.get('kind') in ('factor fact', 'factor cut') or (e.get('kind') == 'steered value' and e.get('what') == 'factor fact'),
    'st-relation-put': lambda e: e.get('kind') == 'steered value' and str(e.get('what', '')).startswith('relation value'),
    'st-suppress-wrong': lambda e: e.get('kind') == 'steered value' and e.get('what') == 'suppress wrong',
    'st-stream-act': lambda e: str(e.get('kind', '')).startswith('stream action') and e.get('by') in ('early_cycle', 'repeat_cycle', 'line_back'),
    'st-two-eval': lambda e: e.get('kind') == 'two evaluators refused',
    'convention': lambda e: e.get('kind') == 'steered value' and str(e.get('what', '')).startswith('write convention'),
    'best': lambda e: e.get('kind') in ('verified candidate close',) or (str(e.get('kind', '')).startswith('stream action') and (e.get('info') or {}).get('wrong_path')),
}


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--read', required=True)
    ap.add_argument('--reach', required=True)
    ap.add_argument('--m1', required=True)
    ap.add_argument('--bed3', required=True)
    ap.add_argument('--dm-dir', required=True)
    ap.add_argument('--math500', required=True)
    ap.add_argument('--pilot', required=True, help="session 3's MATH pilot rows (math500/sandbox-rows/pilot.jsonl): m1's questions")
    ap.add_argument('--pool', required=True, help="bed 3's pool.json (round 9 control's partial miss list)")
    ap.add_argument('--seen', nargs='+', required=True)
    ap.add_argument('--reached', default='', help='a JSON list of the questions today\'s stack reaches (bed4_read.py --reached)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', required=True)
    a = ap.parse_args(argv)
    read = json.loads(Path(a.read).read_text(encoding='utf-8'))
    reached = set(json.loads(Path(a.reached).read_text(encoding='utf-8'))) if a.reached else set()
    # question text and gold: the rows the replay itself read (each job's rows.jsonl), then bed 3's rows (A2)
    text = {}
    for p in glob.glob(os.path.join(a.reach, '*', 'rows.jsonl')):
        for line in open(p, encoding='utf-8'):
            if line.strip():
                r = json.loads(line)
                text.setdefault(r['id'], r)
    bed3 = {}
    for line in open(Path(a.bed3) / 'rows.jsonl', encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            bed3[r['id']] = r
    a2 = [json.loads(x) for x in open(Path(a.bed3) / 'rows-A2.jsonl', encoding='utf-8') if x.strip()]
    m1 = {}
    for p in glob.glob(os.path.join(a.m1, '*', 'records.json')):
        m1[os.path.basename(os.path.dirname(p))] = json.load(open(p, encoding='utf-8'))
    m1_rows = {}
    for line in open(os.path.join(a.bed3, 'rows-B.jsonl'), encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            m1_rows[r['id']] = r
    for path in (os.path.join(a.bed3, 'rows.jsonl'), a.pilot):
        for line in open(path, encoding='utf-8'):
            if line.strip():
                r = json.loads(line)
                m1_rows.setdefault(r['id'], r)
    from tools.igc import trust_gate as tg
    pool = json.loads(Path(a.pool).read_text(encoding='utf-8'))
    plain_miss = {x['qid'] for x in pool['r9_control_partial'] if not x['qid'].startswith('stdmath')} | {r['id'] for r in a2}
    ids = dict(rule=__doc__.split('Rules')[1].split('Writes:')[0].strip(), arms={}, firstpass={}, reached_by_stack=sorted(reached))
    out = Path(a.out)

    def row_of(q):
        r = text.get(q) or bed3.get(q) or m1_rows.get(q)
        if r is None:
            return None
        return dict(id=q, suite=r.get('suite', 'arith'), group=r.get('group', q.rsplit('-', 1)[0]), question=r['question'],
                    answer=r['answer'])

    def trusted(q):
        r = row_of(q)
        return r is not None and tg.form_of(r['question']) in tg.TRUSTED_FORMS

    for arm, o in read.items():
        if arm == 'stack':   # against control: the plain model's own misses on record whose text is here
            A = {q for q in plain_miss if row_of(q)}
            B = {r['id'] for r in m1.get('control', []) if r.get('right')}   # measured in m1 already (17 pairs, 0-0)
        else:
            A = set(o['W']['acted_questions'])
            if arm in STACK_BASE:
                A -= reached
            if arm.startswith('bx-'):   # control's base: the plain misses in a trusted form (the gate refuses the rest)
                A = {q for q in A | plain_miss if trusted(q)}
            B = set(o['R']['acted_questions']) - A
        live = M1_OWN.get(arm)
        if live and arm in m1:
            B |= {r['id'] for r in m1[arm] if r.get('right') and r.get('finish') == 'stop' and any(live(e) for e in r.get('events') or [])}
        rows_a = [x for x in (row_of(q) for q in sorted(A)) if x]
        rows_b = [x for x in (row_of(q) for q in sorted(B)) if x]
        (out / arm).mkdir(parents=True, exist_ok=True)
        for name, rows in (('rows-A.jsonl', rows_a), ('rows-B.jsonl', rows_b)):
            (out / arm / name).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        ids['arms'][arm] = dict(A=[dict(id=r['id'], group=r['group']) for r in rows_a],
                                B=[dict(id=r['id'], group=r['group']) for r in rows_b],
                                A_families=dict(Counter(r['group'] for r in rows_a)), B_families=dict(Counter(r['group'] for r in rows_b)),
                                missing_text=sorted((A | B) - {r['id'] for r in rows_a + rows_b}))
    # the first-pass pools
    fr = _load('fresh_rows_for_bed4', ROOT / 'scripts' / 'pc' / 'fresh_rows.py')
    seen, files = fr.seen_ids(a.seen, skip=(a.out, a.ids))
    ids['seen'] = dict(ids=len(seen), files=files)
    fp = out / 'firstpass'
    fp.mkdir(parents=True, exist_ok=True)
    for name, (module, n, prompt) in FIRST_PASS.items():
        path = Path(a.dm_dir) / (module.replace('/', '__') + '.txt')
        lines = path.read_text(encoding='utf-8').splitlines()
        count = len(lines) // 2
        used = set(random.Random(0).sample(range(count), min(40, count))) if module in fr.USED_SEED0 else set()
        used |= {int(i.rsplit('-', 1)[1]) for i in seen if i.rsplit('-', 1)[0] == name}
        pool = [i for i in range(count) if i not in used]
        pick = sorted(random.Random(f'bed4-fp-{name}').sample(pool, n))
        rows = [dict(id=f'{name}-{i}', suite='arith', group=name, module=module,
                     question=lines[2 * i].strip() + (prompt if prompt else fr.SUFFIX_ANY), answer=lines[2 * i + 1].strip()) for i in pick]
        (fp / f'{name}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        ids['firstpass'][name] = dict(module=module, unseen=len(pool), drawn=[r['id'] for r in rows],
                                      prompt='round 9 (single number)' if prompt else 'bed 2 (neutral)')
    from tools.igc.external_score import question_id
    from tools.igc.standard_score import normalize_math
    math_rows = []
    for line in open(a.math500, encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            if r.get('level') in (3, 4):
                i = question_id('stdmath', r['problem'])
                if i not in seen:
                    math_rows.append(dict(id=i, suite='stdmath', group=f"math500-l{r['level']}", question=r['problem'],
                                          answer=normalize_math(str(r['answer'])), _subject=r.get('subject'), _level=r['level']))
    math_rows.sort(key=lambda r: r['id'])
    (fp / 'math500-l3l4.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in math_rows), encoding='utf-8')
    ids['firstpass']['math500-l3l4'] = dict(drawn=[dict(id=r['id'], level=r['_level'], subject=r['_subject']) for r in math_rows],
                                            by_level=dict(Counter(r['_level'] for r in math_rows)))
    Path(a.ids).write_text(json.dumps(ids, indent=1), encoding='utf-8')
    for arm, v in ids['arms'].items():
        print(f"{arm}: A {len(v['A'])} {v['A_families']}; B {len(v['B'])} {v['B_families']}; no text here {v['missing_text']}")
    for k, v in ids['firstpass'].items():
        print(k, {kk: (len(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()})
    return 0


if __name__ == '__main__':
    sys.exit(main())
