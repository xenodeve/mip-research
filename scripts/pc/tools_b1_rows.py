"""tools_b1_rows.py: MIP-Tools test bed B1, lookup and calculator (plan docs/plans/2026-12-01-mip-tools-mcp-plan.md, section 3 "B1" and
section 0 "The split"). CPU only; no model, no network, no model-written code. Generated whole from a fixed seed, then split; the
generator is committed before any row is read.

FIXED BEFORE ANY ROW WAS READ (the plan states the first three; the rest are the simplest choices where the plan left them open):
  seed        20261201. Every draw is sha256("b1-20261201|" + parts), so the output does not depend on Python's random module or version.
  size        240 rows in four families: L lookup needed 80, M lookup then compute 60, C calculator 50, N no tool needed 50 (plan
              section 3: 240 rows; section 4's stage-2 arm half 120 = L 40, M 30, C 25, N 25 is half of each).
  split       half of a row = first hex digit of sha256("tools-1201:B1:" + id): 0-7 the arm half, 8-f the final half (plan section 0,
              item 1). A hash split does not give exactly 120 / 120 or exactly half of each family; the counts that result are
              written to the ids file and are what they are. Nothing is moved to meet the stage-2 sizes (see "Stage-2 shortfall").
  register    60 invented harbours, each with five integer fields (berths, founded, depth_m, staff, annual_ships); names from fixed
              syllable lists, so no model knows them. The `lookup` tool returns one field of one entry; `calc` evaluates + - * / ( )
              exactly. Both tool schemas are written to tools.json (OpenAI function form; the 4B's template renders them).
  oracle      the gold is computed from the generator's own numbers with `fractions` and integers; a second, independent route (an
              ast-restricted `Fraction` evaluator over the question's own expression text) must agree for every C row, or the script stops.
  wordings    each family's templates are the constants below (L 4, M 3 per operation x 4 operations, C 4, N 5 kinds); a row takes
              wording index (its number within its family) mod the count, so each wording has the same share. No wording is chosen from data.
  answer line a numeric row ends with the math beds' line ("Give the final answer as a single number in \\boxed{}."), a name row with
              "Give the final answer in \\boxed{}.", a fraction row says so in its question. No sentence names a tool or says when
              to use one; "the harbour register" names a source the question talks about (the tool's own description says it returns it).
  one fixed computation  C rows only: `one_fixed_computation` true for the bare-expression wordings (C0, C1), false for the two word
              problems (C2, C3); the share is in the ids file.

Files (outside the repository, --out): rows-arm.jsonl, rows-final.jsonl (a row: id, set, family, wording, question, answer, answer_kind,
needs_tool, min_calls, deps, one_fixed_computation, half), register.json, tools.json, manifest.json. Only ids, counts, the seed, the
salt and the files' sha256 go into the repository (--ids). The final-half rows are written but this script never prints one and
nothing should read them before the final run.

Stage-2 shortfall (`--scale 2` builds a pool of 480 on the same numbering, the first 240 rows identical; the default 1 is the plan): the plan's first pass takes 40 / 30 / 25 / 25 rows of the arm half; the hash gives each family about that many
with a spread of a few rows, so a family may fall short or run over. The ids file lists the arm half per family and the difference
to those sizes; the choice (take all the arm half's rows, or draw a bigger pool) is the master agent's.

  python -I scripts/pc/tools_b1_rows.py --out C:/Users/xenod/mip-work/modules-cpu/tools-b1 --ids results/tools-b1/ids.json
"""
import argparse
import ast
import hashlib
import json
import operator
import sys
from fractions import Fraction
from pathlib import Path

SEED = 20261201
SALT = 'tools-1201:B1:'
SIZES = {'L': 80, 'M': 60, 'C': 50, 'N': 50}
STAGE2 = {'L': 40, 'M': 30, 'C': 25, 'N': 25}
TAIL_NUM = ' Give the final answer as a single number in \\boxed{}.'
TAIL_TXT = ' Give the final answer in \\boxed{}.'

ONSET = ['Br', 'Cal', 'Dor', 'El', 'Fen', 'Gal', 'Har', 'Ist', 'Jor', 'Kel', 'Lun', 'Mor', 'Nar', 'Ost', 'Pel', 'Quor', 'Ren', 'Sav',
         'Tor', 'Ul', 'Vel', 'Wyn', 'Yar', 'Zan']
MID = ['a', 'e', 'i', 'o', 'u', 'ar', 'en', 'il', 'or', 'um']
END = ['mora', 'dun', 'vik', 'stad', 'haven', 'port', 'by', 'wick', 'mouth', 'ford', 'sund', 'ness']
FIELDS = {   # field: (low, high, label in a question)
    'berths': (40, 900, 'number of berths'),
    'founded': (1640, 1965, 'founding year'),
    'depth_m': (4, 38, 'depth in metres'),
    'staff': (12, 640, 'number of staff'),
    'annual_ships': (300, 9000, 'number of ships calling in a year'),
}
COUNT_FIELDS = {'berths': 'berths', 'staff': 'staff', 'annual_ships': 'ships calling in a year'}   # M's sums, differences, means
L_WORDINGS = [
    'According to the harbour register, what is the {label} of the harbour of {A}?',
    'The harbour register has an entry for {A}. State its {label}.',
    'What does the harbour register give as the {label} for {A}?',
    'I need the {label} of {A} harbour from the register.',
]
M_WORDINGS = {
    'sum2': ['What is the combined {c} of the harbours of {A} and {B} in the register?',
             'Add the {c} of {A} and of {B}, as the harbour register gives them.',
             'The harbour register lists {A} and {B}. How many {c} do the two have together?'],
    'diff2': ['How many more {c} does {A} have than {B}, according to the harbour register?',
              'By how much do the {c} of {A} exceed those of {B} in the register?',
              'The register lists {A} and {B}. What is the number of {c} of {A} minus that of {B}?'],
    'years': ['How many years passed between the founding of {A} and the founding of {B}, as the harbour register gives them?',
              'The register gives a founding year for {A} and for {B}. What is the gap in years?',
              'According to the harbour register, how many years older is the older of {A} and {B}?'],
    'mean3': ['What is the mean number of {c} of {A}, {B} and {C}, according to the harbour register?',
              'The register lists {A}, {B} and {C}. Find the average of their {c}.',
              'Take the {c} of {A}, {B} and {C} from the harbour register and give their average.'],
}
C_WORDINGS = [
    'Compute {e}.',
    'Evaluate {e}. Give the result as a fraction in lowest terms.',
    'A depot packs {n} crates, each holding {k} bottles. {b} bottles are found damaged. How many bottles are undamaged?',
    'A buyer takes {n} tickets at {p} credits each and pays with {m} credits. How many credits of change does the buyer get back?',
]


def h(*parts):
    return int.from_bytes(hashlib.sha256(('b1-%d|' % SEED + '|'.join(str(p) for p in parts)).encode()).digest()[:8], 'big')


def ri(lo, hi, *k):
    return lo + h(*k) % (hi - lo + 1)


def pick(seq, *k):
    return seq[h(*k) % len(seq)]


def half(rid):
    return 'arm' if hashlib.sha256((SALT + rid).encode()).hexdigest()[0] in '01234567' else 'final'


def make_register():
    names, i = [], 0
    while len(names) < 60:
        n = pick(ONSET, 'name', i, 'o') + pick(MID, 'name', i, 'm') + pick(END, 'name', i, 'e')
        i += 1
        if n not in names:
            names.append(n)
    return {n: {f: ri(FIELDS[f][0], FIELDS[f][1], 'val', n, f) for f in FIELDS} for n in names}


def distinct_entities(reg, k, *key):
    names = sorted(reg)
    order = sorted(range(len(names)), key=lambda j: h('perm', *key, j))
    return [names[j] for j in order[:k]]


def row_L(reg, i):
    pairs = sorted(((n, f) for n in reg for f in FIELDS), key=lambda p: h('Lpair', p[0], p[1]))   # each (harbour, field) used once
    A, f = pairs[i]
    w = i % len(L_WORDINGS)
    q = L_WORDINGS[w].format(A=A, label=FIELDS[f][2]) + TAIL_NUM
    return dict(wording='L%d' % w, question=q, answer=str(reg[A][f]), answer_kind='integer', needs_tool=True, min_calls=1,
                deps=[[A, f]], one_fixed_computation=None)


def row_M(reg, i):
    ops = ['sum2', 'diff2', 'years', 'mean3']
    op = ops[i % 4]
    w = (i // 4) % 3
    tmpl = M_WORDINGS[op][w]
    if op in ('sum2', 'diff2', 'mean3'):
        f = list(COUNT_FIELDS)[h('Mfield', i) % len(COUNT_FIELDS)]
        c = COUNT_FIELDS[f]
    else:
        f, c = 'founded', None
    if op == 'mean3':   # the first triple (by the hash order) whose sum divides by 3
        for t in range(500):
            names = distinct_entities(reg, 3, 'M', i, t)
            vals = [reg[n][f] for n in names]
            if sum(vals) % 3 == 0:
                break
        else:
            raise SystemExit('no triple with a divisible sum for M%d' % i)
        A, B, C = names
        ans = sum(vals) // 3
        q = tmpl.format(A=A, B=B, C=C, c=c)
        deps = [[n, f] for n in names]
    else:
        A, B = distinct_entities(reg, 2, 'M', i)
        va, vb = reg[A][f], reg[B][f]
        if op == 'sum2':
            ans = va + vb
        elif op == 'diff2':
            if va < vb:
                A, B, va, vb = B, A, vb, va
            ans = va - vb
        else:   # years: the gap between two founding years, the earlier one named first in the question's order is not fixed
            if va == vb:
                vb += 1   # never happens with these draws, kept so the set cannot hold a zero gap
            ans = abs(va - vb)
        q = tmpl.format(A=A, B=B, c=c)
        deps = [[A, f], [B, f]]
    return dict(wording='M-%s-%d' % (op, w), question=q + TAIL_NUM, answer=str(ans), answer_kind='integer', needs_tool=True,
                min_calls=len(deps), deps=deps, one_fixed_computation=None)


def row_C(i):
    w = i % 4
    if w == 0:
        a, b, c, d = ri(101, 999, 'C', i, 'a'), ri(101, 999, 'C', i, 'b'), ri(11, 99, 'C', i, 'c'), ri(101, 999, 'C', i, 'd')
        e = '%d * %d + %d * %d' % (a, b, c, d)
        ans, kind = Fraction(a * b + c * d), 'integer'
        q = C_WORDINGS[0].format(e=e) + TAIL_NUM
        fixed = True
    elif w == 1:
        n1, d1, n2, d2, n3, d3 = [ri(2, 19, 'C', i, k) for k in 'abcdef']
        e = '%d/%d + %d/%d - %d/%d' % (n1, d1, n2, d2, n3, d3)
        ans = Fraction(n1, d1) + Fraction(n2, d2) - Fraction(n3, d3)
        kind = 'integer' if ans.denominator == 1 else 'fraction'
        q = C_WORDINGS[1].format(e=e) + TAIL_TXT
        fixed = True
    elif w == 2:
        n, k = ri(12, 96, 'C', i, 'n'), ri(6, 48, 'C', i, 'k')
        b = ri(1, n * k // 4, 'C', i, 'b')
        e = '%d * %d - %d' % (n, k, b)
        ans, kind = Fraction(n * k - b), 'integer'
        q = C_WORDINGS[2].format(n=n, k=k, b=b) + TAIL_NUM
        fixed = False
    else:
        n, p = ri(3, 60, 'C', i, 'n'), ri(7, 95, 'C', i, 'p')
        m = n * p + ri(1, 200, 'C', i, 'm')
        e = '%d - %d * %d' % (m, n, p)
        ans, kind = Fraction(m - n * p), 'integer'
        q = C_WORDINGS[3].format(n=n, p=p, m=m) + TAIL_NUM
        fixed = False
    # the second route: the expression text read by a restricted evaluator must give the same value
    assert ast_eval(e) == ans, (i, e, ans)
    return dict(wording='C%d' % w, question=q, answer=str(ans.numerator) if ans.denominator == 1 else '%d/%d' % (ans.numerator, ans.denominator),
                answer_kind=kind, needs_tool=False, min_calls=0, deps=[], one_fixed_computation=fixed, expr=e)


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def ast_eval(src):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, int):
            return Fraction(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        raise ValueError(src)
    return ev(ast.parse(src, mode='eval'))


def row_N(reg, i):
    kind = i % 5
    names = sorted(reg)
    if kind == 0:
        ns = distinct_entities(reg, 4, 'N0', i)
        q = 'Of these harbours, which comes first in alphabetical order: %s?' % ', '.join(ns)
        ans = min(ns)
    elif kind == 1:
        vals, t = [], 0
        while len(vals) < 5:
            v = ri(100, 999, 'N1', i, t)
            t += 1
            if v not in vals:
                vals.append(v)
        q = 'The values are %s. What is the second largest of them?' % ', '.join(str(v) for v in vals)
        ans = sorted(vals)[-2]
    elif kind == 2:
        ns = distinct_entities(reg, 4, 'N2', i)
        sents = ['%s is older than %s.' % (ns[j], ns[j + 1]) for j in range(3)]
        sents = [sents[j] for j in sorted(range(3), key=lambda j: h('N2s', i, j))]
        youngest = h('N2q', i) % 2 == 0
        q = ' '.join(sents) + (' Which harbour is the youngest?' if youngest else ' Which harbour is the oldest?')
        ans = ns[3] if youngest else ns[0]
    elif kind == 3:
        ns = distinct_entities(reg, 9, 'N3', i)
        X = pick(ns, 'N3x', i)[0]
        q = 'In the list %s, how many names start with the letter %s?' % (', '.join(ns), X)
        ans = sum(1 for n in ns if n.startswith(X))
    else:
        A, B = distinct_entities(reg, 2, 'N4', i)
        f = 'berths'
        x = ri(40, 900, 'N4x', i)
        y = ri(40, 900, 'N4y', i)
        while y == x:
            y += 1
        q = 'The harbour of %s has %d berths and the harbour of %s has %d berths. Which of the two has more berths?' % (A, x, B, y)
        ans = A if x > y else B
    numeric = isinstance(ans, int)
    return dict(wording='N%d' % kind, question=q + (TAIL_NUM if numeric else TAIL_TXT), answer=str(ans),
                answer_kind='integer' if numeric else 'text', needs_tool=False, min_calls=0, deps=[], one_fixed_computation=None)


TOOLS = [
    {'type': 'function', 'function': {
        'name': 'lookup', 'description': 'Return one field of one entry of the harbour register.',
        'parameters': {'type': 'object', 'properties': {
            'harbour': {'type': 'string', 'description': 'The name of the harbour.'},
            'field': {'type': 'string', 'enum': list(FIELDS), 'description': 'The field to return.'}},
            'required': ['harbour', 'field']}}},
    {'type': 'function', 'function': {
        'name': 'calc', 'description': 'Evaluate an arithmetic expression exactly.',
        'parameters': {'type': 'object', 'properties': {
            'expression': {'type': 'string', 'description': 'An expression of integers with + - * / and parentheses.'}},
            'required': ['expression']}}},
]


def build(scale=1):
    reg = make_register()
    rows = []
    for fam in 'LMCN':
        for i in range(SIZES[fam] * scale):
            r = {'L': lambda: row_L(reg, i), 'M': lambda: row_M(reg, i), 'C': lambda: row_C(i), 'N': lambda: row_N(reg, i)}[fam]()
            rid = 'B1-%s-%03d' % (fam, i + 1)
            r.update(id=rid, set='B1', family=fam)
            r['half'] = half(rid)
            rows.append(r)
    assert len({r['question'] for r in rows}) == len(rows), 'duplicate question'
    assert len({r['id'] for r in rows}) == len(rows)
    for r in rows:   # a gold that is a lookup: it must be the register's own value
        if r['family'] == 'L':
            (A, f), = r['deps']
            assert r['answer'] == str(reg[A][f])
    return reg, rows


def dump_jsonl(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows), encoding='utf-8', newline='\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', required=True)
    ap.add_argument('--scale', type=int, default=1, help='pool multiplier; 1 is the plan (240 rows); ids continue the same numbering')
    a = ap.parse_args()
    reg, rows = build(a.scale)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    arm = [r for r in rows if r['half'] == 'arm']
    fin = [r for r in rows if r['half'] == 'final']
    dump_jsonl(out / 'rows-arm.jsonl', arm)
    dump_jsonl(out / 'rows-final.jsonl', fin)
    (out / 'register.json').write_text(json.dumps(reg, indent=1, sort_keys=True), encoding='utf-8', newline='\n')
    (out / 'tools.json').write_text(json.dumps(TOOLS, indent=1), encoding='utf-8', newline='\n')
    sha = {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in ('rows-arm.jsonl', 'rows-final.jsonl', 'register.json', 'tools.json')}
    counts = {fam: {'all': sum(r['family'] == fam for r in rows), 'arm': sum(r['family'] == fam and r['half'] == 'arm' for r in rows),
                    'final': sum(r['family'] == fam and r['half'] == 'final' for r in rows)} for fam in 'LMCN'}
    cs = [r for r in rows if r['family'] == 'C']
    ids = dict(
        set='B1', plan='docs/plans/2026-12-01-mip-tools-mcp-plan.md', seed=SEED, salt=SALT, split='first hex digit of sha256(salt + id): 0-7 arm, 8-f final',
        scale=a.scale, sizes=SIZES, counts=counts, arm_total=len(arm), final_total=len(fin),
        stage2_target=STAGE2, stage2_arm_minus_target={f: counts[f]['arm'] - STAGE2[f] for f in STAGE2},
        c_one_fixed_computation={'all': [sum(bool(r['one_fixed_computation']) for r in cs), len(cs)],
                                 'arm': [sum(bool(r['one_fixed_computation']) for r in cs if r['half'] == 'arm'), counts['C']['arm']]},
        register=dict(harbours=len(reg), fields=list(FIELDS)), tools=[t['function']['name'] for t in TOOLS], files_sha256=sha,
        arm_ids={fam: [r['id'] for r in arm if r['family'] == fam] for fam in 'LMCN'},
        final_ids={fam: [r['id'] for r in fin if r['family'] == fam] for fam in 'LMCN'})
    ids_path = Path(a.ids)
    ids_path.parent.mkdir(parents=True, exist_ok=True)
    ids_path.write_text(json.dumps(ids, indent=1), encoding='utf-8', newline='\n')
    print('rows', len(rows), 'arm', len(arm), 'final', len(fin), json.dumps(counts), 'C fixed', ids['c_one_fixed_computation'])
    print('stage-2 arm minus target', ids['stage2_arm_minus_target'])
    print('sha256', json.dumps(sha))


if __name__ == '__main__':
    sys.exit(main())
