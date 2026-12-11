"""py2_gen.py: modules master plan PY2, a bed with more room for the Python mini-sandbox. CPU only; no model, no GPU, no network.
Two parts: (1) generated programs, CRUXEval-O's shape (`def f(...)` and one call), from a small grammar of loops, lists, dicts, strings
and integer arithmetic, the gold computed by CPython inside the AppContainer box (py1_oracle.Runner, PY1's runner and refusal check);
(2) the cut of both parts into the bed PY3's first pass runs on. Run with `python -I`.

FIXED BEFORE ANY ROW WAS READ (written and tested before the first program was generated; nothing below was changed after a step
count or a program was seen):
  seed        20261202. Every draw is sha256("py2-20261202|<row id>|<draw number>"), so the output does not depend on Python's
              random module or version.
  grid        5 families (arith, lists, dicts, strings, loops) x loop nesting 1, 2, 3 x size small (3-5), medium (6-10), large
              (11-16) = 45 cells; row n takes cell n mod 45, so every cell gets the same share; no cell is chosen from data. The size
              is the length of the input list or string, or the integer bound. Inner loops run a few times each (constants drawn per
              loop; wording corrected after the run, the code unchanged: `range(C)` 2-4 times, `range(C2, 0, -1)` 2-3, `s[:C]` up
              to 2-4, and `range(o % C + 1, C2 + 2)` 0-4 times by the outer variable), so the executed steps grow with nesting and
              size; the difficulty of a row is stated by its measured steps (PY1's count) and its nesting, both recorded.
  grammar     per family: a parameter and its input literal, accumulators, outer loop headers (for over the input, for over a range,
              a while whose counter moves first in its body so no `continue` can stall it), inner loop headers, statements over the
              loop variable and the accumulators, and a return expression. Constants: divisors and steps 2-5, moduli 97, 101, 997,
              1000 (to keep integers short; drawn per line, so a two-line statement can carry two moduli: wording corrected after
              the run, the code unchanged). No set is built (an order that would depend on the hash seed), no division but `//`
              and `%` by a constant, no import, no builtin PY1 refuses.
  pool        480 programs (`--count`), ids `py2gen-<n>`; the bed takes a part of the arm half (below), the rest stays for later stages.
  split       half of a program = first hex digit of sha256("py2-gen-1201:" + id): 0-7 the arm half, 8-f the final half. The key is
              the problem: one program, one call. The final half is written to its own file and never printed or read here.
  oracle      CPython 3.11 inside the box: the call's value, its repr as the gold; the gold is then read back by `ast.literal_eval`
              inside the box in a second run and compared type-strict (`same_value`) with a fresh value, so the gold is a literal that
              means the value.
  drop        a program is dropped, with its id and reason, when: refused (never expected), the call raised, the box crashed or
              timed out twice, the step cap was met, the gold does not read back type-strict, the gold's repr is over 200 characters
              (a cost bound: past that the question measures copying a long literal, not tracing), or its code repeats an earlier
              program's code. Dropped rows are counted per cell.

THE BED (NOT fixed before every number was seen: written after PY1's step counts of the CRUXEval arm half and the pilot's miss ranks
were printed, ids and counts only, before any answer on these rows exists and before any generated row's steps were seen; the total
from the power reasoning below):
  CRUXEval part  the arm half's rows outside the pilot's 20 (the pilot's are development rows), ranked by PY1's executed steps,
                 most first, ties in hash order; the first 40 (`cruxeval_cut`). Source of 40: a quarter of the 160, because the
                 CRUXEval arm half is thin at the top (PY1: 14 of its 403 rows at 50 steps or more, 11 outside the pilot), so most
                 of the room has to come from the generated programs. The steps of the 40th are recorded, so the same rule
                 can be applied to the final half later by the same count (that application is open).
  generated part the arm half's kept rows, the first 3 of each cell in hash order, then the first 120 of those in hash order
                 (`generated_cut`). Source of 120: 160 - 40; 3 per cell because 45 x 3 = 135 is the smallest per-cell count
                 that reaches 120, so every cell is in the bed.
  open           control's rate on the generated rows is unmeasured (the 154 rests on the pilot's hash-order CRUXEval rows, median
                 7 steps; the generated arm half's median is 65): a pilot on the generated arm-half rows outside the bed (math T17's
                 gate: control neither near 0 nor near all right) comes before the bed is spent.
  size           160 questions = 40 + 120, two seeds each, 320 answers. Source: math master plan T12 (power before a measurement):
                 a one-sided sign test over the pairs where one arm alone is right needs at least 5 such pairs with none against
                 (p = 1/32 = 0.031; 7 to 1 gives 0.035). The pilot (control, 4B NVFP4 W4A8 · llama.cpp · PC layer, results/
                 modules-1201/pc-runs-1201.json): 6 of 40 answers not right, in 4 of 20 questions; a question has a miss with rate
                 0.20 (Wilson 95 %: 0.08 to 0.42). The reach of PY4 is unmeasured, so it is stated: r = 1 for arm (c), answered by
                 software at once (every miss can turn), r = 0.5 assumed for (b). The questions needed so that at least 5 questions
                 hold a miss the arm turns, with probability 0.8 (binomial): 33 at q = 0.20 and r = 1; 66 at q = 0.20 and r = 0.5;
                 77 at q = 0.087 (the interval's low end) and r = 1; 154 at q = 0.087 and r = 0.5. The bed is built to the last,
                 154, rounded to 160. Ranking by steps is expected to raise the rate (the pilot's 3 most-step questions were 3 of its
                 4 with a miss), which is a reading of 4 questions and is not counted on.

Files (outside the repository, --out): gen-arm.jsonl (the arm half's kept rows, tir4b rows of suite `code_output` with the set's own
prompt, plus family, nesting, size, steps, loop_depth, half, hash_rank), gen-final.jsonl (the final half, written, never printed),
bed-py3.jsonl (the bed's 160 rows: the CRUXEval part from the arm rows file, then the generated part). Into the repository (--ids):
the seed, salt, grid, counts per cell and half, drops with reasons, the arm half's ids with steps and nesting, the final half by
count only, the bed's ids, the cut's steps, the files' sha256. No program, input or gold text.

  python -I scripts/pc/py2_gen.py
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
import py1_oracle as po   # noqa: E402
from cruxeval_rows import make_direct_output_prompt   # noqa: E402
from tools.igc.suite_score import suite_row   # noqa: E402

SEED = 20261202
PREFIX = f'py2-{SEED}'
SALT = 'py2-gen-1201:'
COUNT = 480
FAMILIES = ('arith', 'lists', 'dicts', 'strings', 'loops')
NESTINGS = (1, 2, 3)
SIZES = {'small': (3, 5), 'medium': (6, 10), 'large': (11, 16)}
GRID = tuple((f, n, s) for f in FAMILIES for n in NESTINGS for s in SIZES)
MODULI = (97, 101, 997, 1000)
GOLD_MAX = 200
CRUX_K, GEN_PER_CELL, GEN_K = 40, 3, 120
DROP_REASONS = ('refused', 'raised', 'crash', 'infra', 'steplimit', 'gold does not read back', 'gold too long', 'repeated code')
OUT = 'C:/Users/xenod/mip-work/modules-cpu/py2'
IDS = 'results/modules-1201/py2-bed.json'


def half(rid):
    return 'arm' if hashlib.sha256((SALT + rid).encode('utf-8')).hexdigest()[0] in '01234567' else 'final'


def hash_key(rid):
    return hashlib.sha256((SALT + rid).encode('utf-8')).hexdigest()


class Draw:
    def __init__(self, rid, prefix=PREFIX):
        # prefix: the seed's draw prefix (PREFIX for PY2's pool; another seed's for a later pool, scripts/pc/py4f_fresh_gen.py)
        self.rid, self.n, self.prefix = rid, 0, prefix

    def int(self, lo, hi):
        self.n += 1
        h = hashlib.sha256(f'{self.prefix}|{self.rid}|{self.n}'.encode('utf-8')).hexdigest()
        return lo + int(h, 16) % (hi - lo + 1)

    def pick(self, seq):
        return seq[self.int(0, len(seq) - 1)]


# --- the grammar -----------------------------------------------------------------------------------------------------------------
# A statement is a list of lines (relative indentation by leading 4-space units); `{v}` is the loop variable, `{C}` a constant 2-5,
# `{R}` a remainder below it, `{M}` a modulus. INT and CHAR say which kind of loop variable a statement takes.

def fill(lines, d, v):
    c = d.int(2, 5)
    return [ln.format(v=v, C=c, R=d.int(0, c - 1), M=d.pick(MODULI), C2=d.int(2, 5)) for ln in lines]


FAMILY = {
    'arith': dict(
        param='n', init=['a = 0', 'b = 1'],
        outer=[('for {v} in range(1, n + 1):', [], 'int'), ('for {v} in range(n, 0, -{C}):', [], 'int'),
               ('while k > 0:', ['k = n'], 'int', 'k -= {C}', 'k')],
        INT=[['a += {v} * {C}'], ['a = (a + {v} * b) % {M}'], ['b = (b * {C} + {v}) % {M}'],
             ['if {v} % {C} == {R}:', '    a += b', 'else:', '    b += 1'], ['a, b = b, (a + b) % {M}']],
        ret=['a', '(a, b)', 'a - b', 'a * {C} + b']),
    'lists': dict(
        param='nums', init=['out = []', 't = 0'],
        outer=[('for {v} in nums:', [], 'int'), ('for i in range(len(nums)):', [], 'int', '{v} = nums[i]', None),
               ('while i < len(nums):', ['i = 0'], 'int', 'i += 1', '__nums_i')],
        INT=[['if {v} % {C} == {R}:', '    out.append({v} * {C})'], ['t += {v}'], ['t = (t * {C} + {v}) % {M}'],
             ['if {v} > t % {C}:', '    out.append({v})', 'else:', '    t -= 1'], ['out.insert(0, {v} % {C})']],
        ret=['out', '(t, out[:5])', 'sum(out) + t', 'out[::-1][:6]', 'len(out)', 'sorted(out)[:5]']),
    'dicts': dict(
        param='nums', init=['d = {{}}', 't = 0'],
        outer=[('for {v} in nums:', [], 'int'), ('for i in range(len(nums) - 1, -1, -1):', [], 'int', '{v} = nums[i]', None)],
        INT=[['d[{v} % {C}] = d.get({v} % {C}, 0) + 1'], ['d[{v}] = d.get({v}, 0) + {v}'],
             ['if {v} in d:', '    d[{v}] += {C}', 'else:', '    d[{v}] = t'], ['t += len(d)'], ['t = (t + d.get({v} % {C}, {R})) % {M}']],
        ret=['d', 'sorted(d.items())', 'max(d.values()) if d else t', '(t, len(d))', 'sum(k * v for k, v in d.items()) % {M}']),
    'strings': dict(
        param='s', init=["r = ''", 'c = 0'],
        outer=[('for {v} in s:', [], 'char'), ('for i in range(len(s)):', [], 'char', '{v} = s[i]', None),
               ('while i >= 0:', ['i = len(s) - 1'], 'char', 'i -= {C}', '__s_i')],
        CHAR=[['if {v}.isdigit():', '    c += int({v})', 'else:', '    r += {v}.upper()'],
              ["if {v} in 'aeiou':", '    c += 1', 'else:', '    r = {v} + r'], ['r += {v} * (c % {C})'],
              ['c = (c * {C} + ord({v})) % {M}']],
        INT=[['c += {v}'], ['r = r[1:] + r[:1]'], ['c = (c + {v} * {C}) % {M}']],
        ret=['r', '(r, c)', 'r[:8] + str(c)', 'len(r) + c']),
    'loops': dict(
        param='n', init=['a = 0', 'cnt = 0'],
        outer=[('for {v} in range(n):', [], 'int'), ('while k < n:', ['k = 0'], 'int', 'k += {C}', 'k')],
        INT=[['if {v} % {C} == {R}:', '    continue'], ['a += {v}'], ['cnt += 1'], ['if a > {M}:', '    a -= {M}'],
             ['a = (a * {C} - {v}) % {M}'], ['if cnt > {M}:', '    break']],
        ret=['(a, cnt)', 'a', 'cnt * {C} - a']),
}
INNER = [('for {v} in range({C}):', 'int'), ('for {v} in range({o} % {C} + 1, {C2} + 2):', 'int'),
         ('for {v} in range({C2}, 0, -1):', 'int')]
INNER_CHAR = [('for {v} in s[:{C}]:', 'char')]
VARS = {'int': ('x', 'y', 'z'), 'char': ('ch', 'ch2', 'ch3')}


def _indent(lines, level):
    return ['    ' * level + ln for ln in lines]


def _statements(fam, kind, d, v, count):
    pool = FAMILY[fam]['CHAR' if kind == 'char' else 'INT']
    out = []
    for _ in range(count):
        out += fill(d.pick(pool), d, v)
    return out


def _loop(fam, d, depth, nesting, outer_var):
    """The lines of one loop at `depth` (1 = outermost), with loops nested to `nesting` inside it."""
    spec = FAMILY[fam]
    pre, body = [], []
    if depth == 1:
        o = d.pick(spec['outer'])
        header, pre, kind = o[0], list(o[1]), o[2]
        move, counter = (o[3], o[4]) if len(o) > 3 else (None, None)
        v = VARS[kind][0]
        if counter == '__nums_i':   # the element read, then the counter moved, before any statement (none can skip it)
            body = [f'{v} = nums[i]'] + fill([move], d, v)
        elif counter == '__s_i':
            body = [f'{v} = s[i]'] + fill([move], d, v)
        elif counter:
            body = fill([move], d, v)
            v = counter
        elif move:
            body = [move.format(v=v)]
        header = header.format(v=v, C=d.int(2, 5))
    else:
        kinds = INNER + (INNER_CHAR if fam == 'strings' else [])
        h, kind = d.pick(kinds)
        v = VARS[kind][depth - 1]
        c = d.int(2, 4)
        header = h.format(v=v, C=c, C2=d.int(2, 3), o=outer_var if outer_var and outer_var[0] in 'xyzk' else '0')
    stmts = _statements(fam, kind, d, v, d.int(1, 2))
    if depth < nesting:
        nested = _loop(fam, d, depth + 1, nesting, v if kind == 'int' else None)
        at = d.int(0, 1)
        stmts = stmts[:0] + nested + stmts if at == 0 else stmts + nested
    return pre + [header] + _indent(body + stmts, 1)


def _input(fam, size, d):
    lo, hi = SIZES[size]
    n = d.int(lo, hi)
    if FAMILY[fam]['param'] == 'n':
        return repr(n)
    if fam == 'strings':
        letters = 'abcdeiouxyz0123456789'
        return repr(''.join(d.pick(letters) for _ in range(n)))
    return repr([d.int(0, 20) for _ in range(n)])


def program(n, prefix=PREFIX, stem='py2gen'):
    """Program number `n`: id, cell, code and the call's input source. Pure: the same n gives the same program. `prefix` and
    `stem` (the draw's seed prefix and the id's stem) default to PY2's pool; a later pool passes its own (py4f_fresh_gen.py)."""
    fam, nesting, size = GRID[n % len(GRID)]
    rid = f'{stem}-{n}'
    d = Draw(rid, prefix)
    spec = FAMILY[fam]
    lines = [ln.format() for ln in spec['init']] + _loop(fam, d, 1, nesting, None)
    ret = d.pick(spec['ret'])
    lines.append('return ' + ret.format(C=d.int(2, 5), M=d.pick(MODULI)))
    code = f'def f({spec["param"]}):\n' + ''.join('    ' + ln + '\n' for ln in lines)
    return dict(id=rid, family=fam, nesting=nesting, size=size, code=code.rstrip('\n'), input=_input(fam, size, d))


def oracle(runner, p):
    """(row, None) with the gold from CPython in the box, or (None, reason) when the program is dropped."""
    reasons = po.refusals(p['code'], p['input'])
    if reasons:
        return None, 'refused: ' + '; '.join(reasons)
    first = runner.run(dict(id=p['id'], code=p['code'], input=p['input'], output='None'))
    if first['status'] != 'ok':
        return None, first['status'] + (f": {first.get('exception')}" if first.get('exception') else '')
    gold = first['value_repr']
    if first.get('value_repr_cut') or len(gold) > GOLD_MAX:
        return None, 'gold too long'
    second = runner.run(dict(id=p['id'], code=p['code'], input=p['input'], output=gold))
    if second['status'] != 'ok' or not (second.get('eq') and second.get('strict')):
        return None, 'gold does not read back'
    row = suite_row(dict(id=p['id'], suite='code_output', question=make_direct_output_prompt(p['code'], p['input']), answer=gold,
                         set='py2gen', half=half(p['id']), input=p['input']))
    row.update(family=p['family'], nesting=p['nesting'], size=p['size'], steps=first['steps'], calls=first['calls'],
               **po.shape(p['code']))
    return row, None


def cruxeval_cut(steps, hash_order, pilot, k=CRUX_K):
    """The CRUXEval part: outside the pilot, most steps first, ties in hash order; the first k."""
    rank = {i: n for n, i in enumerate(hash_order)}
    pool = [i for i in hash_order if i not in pilot and i in steps]
    return sorted(pool, key=lambda i: (-steps[i], rank[i]))[:k]


def generated_cut(rows, per_cell=GEN_PER_CELL, k=GEN_K):
    """The generated part: the first `per_cell` of each cell in hash order, then the first k of those in hash order."""
    taken, seen = [], Counter()
    for r in sorted(rows, key=lambda r: r['hash_rank']):
        if seen[r['cell']] < per_cell:
            seen[r['cell']] += 1
            taken.append(r)
    return [r['id'] for r in taken[:k]]


def dump(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows), encoding='utf-8', newline='\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--count', type=int, default=COUNT)
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--ids', default=str(ROOT / IDS))
    ap.add_argument('--py1', default=str(ROOT / po.REPORT))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    kept, dropped, codes = [], [], set()
    runner = po.Runner()
    try:
        for n in range(a.count):
            p = program(n)
            if p['code'] in codes:
                dropped.append(dict(id=p['id'], reason='repeated code', cell=[p['family'], p['nesting'], p['size']]))
                continue
            codes.add(p['code'])
            row, reason = oracle(runner, p)
            if reason:
                dropped.append(dict(id=p['id'], reason=reason, cell=[p['family'], p['nesting'], p['size']]))
            else:
                kept.append(row)
    finally:
        runner.close()
    arm = sorted((r for r in kept if r['half'] == 'arm'), key=lambda r: hash_key(r['id']))
    final = sorted((r for r in kept if r['half'] == 'final'), key=lambda r: hash_key(r['id']))
    for rows in (arm, final):
        for i, r in enumerate(rows):
            r['hash_rank'] = i
            r['cell'] = (r['family'], r['nesting'], r['size'])
    gen_ids = generated_cut(arm)
    for rows in (arm, final):
        for r in rows:
            r['cell'] = list(r['cell'])
    dump(out / 'gen-arm.jsonl', arm)
    dump(out / 'gen-final.jsonl', final)

    py1 = json.loads(Path(a.py1).read_text(encoding='utf-8'))
    crux_rows = po.load_arm(po.ROWS_DIR, ROOT / po.IDS_IN)
    order = [r['id'] for r in crux_rows]
    steps = py1['arm_half']['steps_per_id']
    crux_ids = cruxeval_cut(steps, order, set(order[:po.PILOT]))
    by_id = {r['id']: r for r in crux_rows}
    bed = []
    for i in crux_ids:
        r = {k: v for k, v in by_id[i].items() if k not in ('code', 'output')}
        r.update(steps=steps[i], loop_depth=py1['arm_half']['loop_depth_per_id'][i], bed_part='cruxeval')
        bed.append(r)
    gen_by_id = {r['id']: r for r in arm}
    bed += [dict(gen_by_id[i], bed_part='generated') for i in gen_ids]
    dump(out / 'bed-py3.jsonl', bed)

    def cellkey(c):
        return '/'.join(map(str, c))
    report = dict(
        plan='docs/plans/2026-12-02-modules-master-plan.md PY2', script='scripts/pc/py2_gen.py', seed=SEED, salt=SALT,
        split="first hex digit of sha256(salt + id): 0-7 arm, 8-f final", grid=[list(c) for c in GRID], pool=a.count,
        kept=len(kept), dropped=len(dropped), dropped_by_reason=dict(Counter(x['reason'].split(':')[0] for x in dropped)),
        dropped_ids=dropped, arm=len(arm), final=len(final),
        arm_by_cell=dict(Counter(cellkey(r['cell']) for r in arm)), final_by_cell=dict(Counter(cellkey(r['cell']) for r in final)),
        arm_steps_per_id={r['id']: r['steps'] for r in arm}, arm_loop_depth_per_id={r['id']: r['loop_depth'] for r in arm},
        arm_steps_quantiles=po.quantiles([r['steps'] for r in arm]), arm_steps_bands_by_id_count=po.bands([r['steps'] for r in arm]),
        arm_steps_quantiles_by_nesting={k: po.quantiles([r['steps'] for r in arm if r['nesting'] == k]) for k in NESTINGS},
        bed=dict(size=len(bed), cruxeval=len(crux_ids), generated=len(gen_ids), cruxeval_ids=crux_ids, generated_ids=gen_ids,
                 cruxeval_cut_steps_of_last=steps[crux_ids[-1]] if crux_ids else None,
                 cruxeval_steps_quantiles=po.quantiles([steps[i] for i in crux_ids]),
                 generated_steps_quantiles=po.quantiles([gen_by_id[i]['steps'] for i in gen_ids]),
                 generated_by_family=dict(Counter(gen_by_id[i]['family'] for i in gen_ids)),
                 generated_by_nesting=dict(Counter(str(gen_by_id[i]['nesting']) for i in gen_ids)),
                 seeds=2, answers=2 * len(bed),
                 sizing='T12: >= 5 discordant with none against; pilot q = 4/20 questions (Wilson 0.08-0.42); questions for P(>= 5 '
                        'turned) >= 0.8: 33 (q .20, r 1), 66 (q .20, r .5), 77 (q .087, r 1), 154 (q .087, r .5); built to 154 '
                        '-> 160 (module docstring)'),
        files_sha256={n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in ('gen-arm.jsonl', 'gen-final.jsonl', 'bed-py3.jsonl')},
    )
    Path(a.ids).parent.mkdir(parents=True, exist_ok=True)
    Path(a.ids).write_text(json.dumps(report, indent=1), encoding='utf-8', newline='\n')
    print('pool', a.count, 'kept', len(kept), 'dropped', report['dropped_by_reason'], 'arm', len(arm), 'final', len(final),
          'bed', len(bed), 'steps arm', report['arm_steps_quantiles'])


if __name__ == '__main__':
    sys.exit(main())
