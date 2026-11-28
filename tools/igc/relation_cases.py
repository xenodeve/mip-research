"""relation_cases.py: generated cases for the closed-relation reader (tools/igc/closed_relation.py; coverage plan W4 / M3, master plan
T8): relation x side x notation, with an oracle that is not the evaluator under test, never a test set's rows.

The oracle. Each side is built from parts whose value the generator knows: an integer, a fraction, k sqrt(n), a + b sqrt(n), a rational
multiple of pi, an integer power, a product of integers, a lone decimal. Its exact form is kept as {(squarefree radicand, power of pi):
Fraction}, reduced here by trial division (equal values are equal forms: sqrt 8 and 2 sqrt 2), and its sign is taken from Python's
`decimal` at 120 digits, with sqrt by `Decimal.sqrt` and pi from a 110-digit constant. Integers, congruences and divisibility use Python's
int (`pow(b, e, m)`, `%`). A decimal d with k places is read as the rounded or cut form of any value in [d - u/2, d + u] (d > 0), [d - u,
d + u/2] (d < 0), with u = 10^-k: the relation is expected true when it holds at every value there, false when at none, else unknown.

Cases per form: order (`<`, `\\le`, `\\leq`, `>`, `\\ge`, `\\geq`, `\\lt`, `\\gt`, `≤`, `≥`, `<=`, `>=`), chains of two links, `\\ne`
(`\\neq`, `≠`), congruence (`\\pmod{m}`, `\\pmod m`, `\\mod m`, `(\\text{mod } m)`, `(mod m)`, `≡`), divisibility (`\\mid`, `\\nmid`,
`∣`), membership (roster, the four intervals with infinite ends, Z, Q, R, N, Z^+), implication and `\\iff` between closed relations; each
in `$...$`, `\\(...\\)` and plain text where the notation allows, after a claim opener (`So`, `Thus`, `Since`, a list marker, nothing).
Near misses that must stay unknown (or unread): the same relations asked (`?`), under a hypothesis (`If`, `Suppose`, `We need`), followed
by a rejection (`which is wrong`, the next line `No.`), under a condition after them (`for all n`); a free symbol; a relation in a
subscript; a decimal inside an expression; an angle in degrees beside pi; a mixed number; `6/2(3)`; `5!=120`; a modulus with no
`\\equiv`; the premise of an implication.

cases(seed, n) -> dict form -> list of case dicts; run(seed, n) -> (reach, failures): reach[(form, notation)] = [passed, total].
"""
import random
from decimal import Decimal, getcontext
from fractions import Fraction

from tools.igc import closed_relation

getcontext().prec = 130
_PI = Decimal('3.14159265358979323846264338327950288419716939937510582097494459230781640628620899862803482534211706798214808651')

LEADS = ['So ', 'Thus ', 'Since ', 'Therefore ', '*   ', '', 'Note that ', 'Then ']
NEAR = [('If ', ', then we are done.', 'hypothesis'), ('Suppose ', '.', 'hypothesis'), ('We need ', '.', 'goal'),
        ('Is ', '?', 'asked'), ('So ', ', which is wrong.', 'rejected'), ('So ', ' for all n.', 'condition'),
        ('Check whether ', '.', 'check'), ('So ', '? No.', 'asked'), ('Wait, ', '.', 'doubt')]
WRAPS = [('${}$', 'dollar'), (r'\({}\)', 'paren'), ('{}', 'plain')]
ORDER = {'<': [r'<', r'\lt'], '<=': [r'\le', r'\leq', '≤', '<='], '>': ['>', r'\gt'], '>=': [r'\ge', r'\geq', '≥', '>=']}


# ---------------------------------------------------------------------------------------------------------------------------------
# the oracle's numbers

def _squarefree(n):
    s, r, p = 1, 1, 2
    while p * p <= n:
        while n % (p * p) == 0:
            n //= p * p
            s *= p
        if n % p == 0:
            n //= p
            r *= p
        p += 1
    return s, r * n


class V:
    """An exact oracle value: {(squarefree radicand, power of pi): Fraction}."""

    def __init__(self, t):
        self.t = {k: Fraction(c) for k, c in t.items() if c}

    @staticmethod
    def rat(q):
        return V({(1, 0): Fraction(q)})

    @staticmethod
    def root(k, n):
        s, r = _squarefree(n)
        return V({(r, 0): Fraction(k) * s})

    def __add__(self, o):
        t = dict(self.t)
        for k, c in o.t.items():
            t[k] = t.get(k, 0) + c
        return V(t)

    def __neg__(self):
        return V({k: -c for k, c in self.t.items()})

    def __sub__(self, o):
        return self + (-o)

    def __eq__(self, o):
        return self.t == o.t

    def rational(self):
        if not self.t:
            return Fraction(0)
        if set(self.t) == {(1, 0)}:
            return self.t[(1, 0)]
        return None

    def dec(self):
        s = Decimal(0)
        for (r, k), c in self.t.items():
            s += Decimal(c.numerator) / Decimal(c.denominator) * Decimal(r).sqrt() * (_PI ** k)
        return s


def _sign(v):
    q = v.rational()
    if q is not None:
        return (q > 0) - (q < 0)
    d = v.dec()
    assert abs(d) > Decimal(10) ** -100, 'the oracle cannot tell this sign'
    return (d > 0) - (d < 0)


# a side: (latex, plain or None, lo V, hi V, exact)

def _int_side(rng, lo=-50, hi=400):
    n = rng.randint(lo, hi)
    s = str(n)
    if abs(n) >= 10000 and rng.random() < 0.5:
        body = str(abs(n))
        head = len(body) % 3 or 3
        sep = rng.choice([',', '{,}'])
        s = ('-' if n < 0 else '') + body[:head] + ''.join(sep + body[i:i + 3] for i in range(head, len(body), 3))
    return s, s.replace('{,}', ','), V.rat(n), None


def _side(rng, kind=None):
    kind = kind or rng.choice(['int', 'int', 'frac', 'root', 'root', 'surd', 'pi', 'pow', 'prod', 'dec', 'big'])
    if kind == 'int':
        return _int_side(rng)
    if kind == 'frac':
        p, q = rng.randint(-40, 90), rng.randint(2, 30)
        f = rng.choice([r'\frac{%d}{%d}', r'\dfrac{%d}{%d}', '%d/%d'])
        lx = f % (p, q) if p >= 0 or '/' in f else '-' + (f % (-p, q))
        return lx, f'{p}/{q}', V.rat(Fraction(p, q)), None
    if kind == 'root':
        k, n = rng.randint(1, 6), rng.randint(2, 120)
        lx = (r'\sqrt{%d}' % n) if k == 1 else (r'%d\sqrt{%d}' % (k, n))
        pl = (f'sqrt({n})' if k == 1 else f'{k}*sqrt({n})') if rng.random() < 0.7 else (f'√{n}' if k == 1 else f'{k}√{n}')
        return lx, pl, V.root(k, n), None
    if kind == 'surd':
        a, b, n = rng.randint(-9, 12), rng.randint(1, 5), rng.randint(2, 30)
        sgn = rng.choice(['+', '-'])
        lx = r'%d %s %d\sqrt{%d}' % (a, sgn, b, n)
        return lx, f'{a} {sgn} {b}*sqrt({n})', V.rat(a) + (V.root(b, n) if sgn == '+' else -V.root(b, n)), None
    if kind == 'pi':
        p, q = rng.randint(1, 9), rng.randint(1, 8)
        lx = (r'\frac{%d\pi}{%d}' % (p, q)) if q > 1 else (r'%d\pi' % p if p > 1 else r'\pi')
        pl = f'{p}*pi/{q}' if q > 1 else (f'{p}π' if p > 1 else 'π')
        return lx, pl, V({(1, 1): Fraction(p, q)}), None
    if kind == 'pow':
        b, e = rng.randint(2, 13), rng.randint(2, 6)
        return '%d^{%d}' % (b, e), f'{b}^{e}', V.rat(b ** e), None
    if kind == 'prod':
        a, b = rng.randint(2, 99), rng.randint(2, 99)
        op = rng.choice([r'\times', r'\cdot', '*'])
        return f'{a} {op} {b}', f'{a} * {b}', V.rat(a * b), None
    if kind == 'big':
        e = rng.randint(100, 250)
        base = rng.choice([2, 3, 7])
        return '%d^{%d}' % (base, e), f'{base}^{e}', V.rat(base ** e), None
    # a lone decimal near another value is made by the caller; here a free one
    k = rng.randint(1, 4)
    d = Fraction(rng.randint(-300000, 900000), 10 ** 4).limit_denominator(10 ** k)
    d = Fraction(round(d * 10 ** k), 10 ** k)
    return _dec_side(d, k)


def _dec_side(d, k):
    u = Fraction(1, 10 ** k)
    txt = f'{"-" if d < 0 else ""}{abs(d.numerator) // d.denominator}.{(abs(d) * 10 ** k % 10 ** k).numerator:0{k}d}'
    if d > 0:
        lo, hi = d - u / 2, d + u
    elif d < 0:
        lo, hi = d - u, d + u / 2
    else:
        lo, hi = -u, u
    return txt, txt, V.rat(lo), V.rat(hi)


def _near_dec(rng, v):
    """A lone decimal close to the value v: its rounding at k places, or one unit off."""
    k = rng.randint(1, 5)
    x = v.dec()
    d = Fraction(int((x * 10 ** k).to_integral_value()), 10 ** k) + rng.choice([0, 0, Fraction(1, 10 ** k), -Fraction(1, 10 ** k)])
    return _dec_side(d, k)


def _bounds(side):
    lo = side[2]
    hi = side[3] if side[3] is not None else lo
    return lo, hi


def _expect(rel, a, b):
    """The oracle's verdict for a rel b over every reading."""
    alo, ahi = _bounds(a)
    blo, bhi = _bounds(b)
    if rel in ('>', '>='):
        alo, ahi, blo, bhi = blo, bhi, alo, ahi
        rel = '<' if rel == '>' else '<='
    smax = _sign(ahi - blo)
    smin = _sign(alo - bhi)
    if rel == '<':
        return 'true' if smax < 0 else ('false' if smin >= 0 else 'unknown')
    if rel == '<=':
        return 'true' if smax <= 0 else ('false' if smin > 0 else 'unknown')
    if rel == '!=':
        exact = a[3] is None and b[3] is None
        if smax < 0 or smin > 0:
            return 'true'
        return 'false' if exact and smin == 0 else 'unknown'
    raise ValueError(rel)


def _render(rng, body_latex, body_plain, notation_ok_plain=True):
    w, kind = rng.choice(WRAPS if (notation_ok_plain and body_plain is not None) else WRAPS[:2])
    return (w.format(body_plain) if kind == 'plain' else w.format(body_latex)), kind


def _rel_tok(rng, rel, plain):
    toks = ORDER[rel] if rel in ORDER else []
    if plain:
        toks = [t for t in toks if not t.startswith('\\')] or {'<': ['<'], '<=': ['<=', '≤'], '>': ['>'], '>=': ['>=', '≥']}[rel]
    return rng.choice(toks)


# ---------------------------------------------------------------------------------------------------------------------------------
# cases

def _order_case(rng, chain=False, near=None):
    kinds = ['int', 'frac', 'root', 'surd', 'pi', 'pow', 'prod', 'dec', 'big']
    k1 = rng.choice(kinds)
    a = _side(rng, k1)
    if k1 == 'big':
        e = rng.randint(30, 75)
        b = ('10^{%d}' % e, f'10^{e}', V.rat(10 ** e), None)
    elif k1 != 'dec' and rng.random() < 0.3:
        b = _near_dec(rng, a[2])
    elif k1 == 'root' and rng.random() < 0.3:
        # the same value written another way: sqrt(k^2 n) against k sqrt(n)
        (rad, _), coef = next(iter(a[2].t.items()))
        big_n = coef.numerator ** 2 * rad
        b = (r'\sqrt{%d}' % big_n, f'sqrt({big_n})', V.root(1, big_n), None)
    else:
        b = _side(rng, rng.choice(kinds[:-1]))
    sides = [a, b]
    rels = [rng.choice(list(ORDER))]
    if chain:
        sides.append(_side(rng, rng.choice(['int', 'root', 'frac', 'pi'])))
        rels.append(rng.choice(list(ORDER)))
    plain_ok = all(s[1] is not None for s in sides)
    use_plain = plain_ok and rng.random() < 0.35
    parts_l, parts_p = [sides[0][0]], [sides[0][1]]
    for r, s in zip(rels, sides[1:]):
        parts_l += [_rel_tok(rng, r, False), s[0]]
        parts_p += [_rel_tok(rng, r, True), s[1]]
    body_l, body_p = ' '.join(parts_l), ' '.join(parts_p)
    if use_plain:
        unit, nt = body_p, 'plain'
    else:
        w, nt = rng.choice(WRAPS[:2])
        unit = w.format(body_l)
    expects = [_expect(r, sides[i], sides[i + 1]) for i, r in enumerate(rels)]
    if near:
        lead, tail, why = near
        line = lead + unit + tail
        status = ['unknown'] * len(rels)
    else:
        line = rng.choice(LEADS) + unit + '.'
        status = expects
    return {'line': line, 'notation': nt + ('/chain' if chain else ''), 'arith': expects, 'status': status, 'kind': 'order'}


def _ne_case(rng, near=None):
    a = _side(rng, rng.choice(['int', 'frac', 'root', 'surd', 'pi', 'prod', 'pow']))
    r = rng.random()
    if r < 0.25:
        b = a   # the same value: false
    elif r < 0.4 and a[2].rational() is None and len(a[2].t) == 1:
        b = _near_dec(rng, a[2])
    else:
        b = _side(rng, rng.choice(['int', 'frac', 'root', 'pi', 'dec']))
    tok = rng.choice([r'\ne', r'\neq', '≠'])
    w, nt = rng.choice(WRAPS[:2])
    unit = w.format(f'{a[0]} {tok} {b[0]}')
    exp = _expect('!=', a, b)
    if near:
        return {'line': near[0] + unit + near[1], 'notation': nt, 'arith': [exp], 'status': ['unknown'], 'kind': 'ne'}
    return {'line': rng.choice(LEADS) + unit + '.', 'notation': nt, 'arith': [exp], 'status': [exp], 'kind': 'ne'}


def _equiv_case(rng, near=None):
    m = rng.randint(2, 40)
    form = rng.choice(['int', 'pow', 'bigpow', 'prod'])
    if form == 'int':
        a = rng.randint(-200, 5000)
        al = str(a)
    elif form == 'pow':
        b, e = rng.randint(2, 30), rng.randint(2, 12)
        a, al = b ** e, '%d^{%d}' % (b, e)
    elif form == 'bigpow':
        b, e = rng.randint(2, 30), rng.randint(200, 3000)
        a, al = None, '%d^{%d}' % (b, e)
        res = pow(b, e, m)
    else:
        x, y = rng.randint(2, 300), rng.randint(2, 300)
        a, al = x * y, f'{x} \\times {y}'
    res = (a % m) if a is not None else res
    r = res if rng.random() < 0.5 else rng.randint(0, m - 1) if rng.random() < 0.7 else rng.randint(-5, 3 * m)
    nt = rng.choice(['pmod{}', 'pmod', 'mod', 'text', 'plainparen', 'plain'])
    if nt == 'pmod{}':
        unit = f'${al} \\equiv {r} \\pmod{{{m}}}$'
    elif nt == 'pmod':
        unit = f'${al} \\equiv {r} \\pmod {m}$'
    elif nt == 'mod':
        unit = f'${al} \\equiv {r} \\mod {m}$'
    elif nt == 'text':
        unit = f'${al} \\equiv {r} \\ (\\text{{mod }} {m})$'
    elif nt == 'plainparen':
        unit = f'{al.replace("{", "").replace("}", "").replace(chr(92) + "times", "*")} ≡ {r} (mod {m})'
    else:
        unit = f'${al} \\equiv {r}$ (mod {m})'
    exp = 'true' if ((res - r) % m == 0) else 'false'
    step = None
    if exp == 'false' and 0 <= r < m and not (form == 'int' and 0 <= a < m):
        step = (str(r), str(res))
    if near:
        return {'line': near[0] + unit + near[1], 'notation': nt, 'arith': [exp], 'status': ['unknown'], 'kind': 'congruence',
                'step': None}
    return {'line': rng.choice(LEADS) + unit + '.', 'notation': nt, 'arith': [exp], 'status': [exp], 'kind': 'congruence', 'step': step}


def _divides_case(rng, near=None):
    a = rng.randint(0, 40) if rng.random() < 0.9 else 0
    b = a * rng.randint(-20, 50) if rng.random() < 0.5 else rng.randint(-200, 2000)
    tok = rng.choice([r'\mid', r'\nmid', '∣'])
    holds = (b == 0) if a == 0 else (b % a == 0)
    exp = ('true' if holds else 'false') if tok != r'\nmid' else ('false' if holds else 'true')
    w, nt = rng.choice(WRAPS[:2])
    unit = w.format(f'{a} {tok} {b}')
    if near:
        return {'line': near[0] + unit + near[1], 'notation': nt, 'arith': [exp], 'status': ['unknown'], 'kind': 'divides'}
    return {'line': rng.choice(LEADS) + unit + '.', 'notation': nt, 'arith': [exp], 'status': [exp], 'kind': 'divides'}


def _member_case(rng, near=None):
    a = _side(rng, rng.choice(['int', 'frac', 'root', 'surd', 'pi', 'dec']))
    form = rng.choice(['roster', 'interval', 'field'])
    tok = rng.choice([r'\in', r'\in', r'\notin', '∈'])
    if form == 'roster':
        els = [_side(rng, rng.choice(['int', 'frac', 'root'])) for _ in range(rng.randint(1, 4))]
        if rng.random() < 0.4 and a[3] is None:
            els.insert(rng.randint(0, len(els)), a)
        set_l = r'\{' + ', '.join(e[0] for e in els) + r'\}'
        states = [_expect('!=', a, e) for e in els]
        exp = 'true' if 'false' in states else ('false' if all(s == 'true' for s in states) else 'unknown')
        nt = 'roster'
    elif form == 'interval':
        ends = [_side(rng, rng.choice(['int', 'frac', 'root', 'pi'])) for _ in range(2)]
        if _sign(ends[0][2] - ends[1][2]) > 0:
            ends.reverse()
        if rng.random() < 0.2:
            ends[rng.randint(0, 1)] = None
        cl, ch = rng.choice('[('), rng.choice('])')
        lo_t = ends[0][0] if ends[0] else r'-\infty'
        hi_t = ends[1][0] if ends[1] else r'\infty'
        if ends[0] is None:
            cl = '('
        if ends[1] is None:
            ch = ')'
        set_l = f'{cl}{lo_t}, {hi_t}{ch}'
        parts = []
        if ends[0]:
            parts.append(_expect('<=' if cl == '[' else '<', ends[0], a))
        if ends[1]:
            parts.append(_expect('<=' if ch == ']' else '<', a, ends[1]))
        exp = 'false' if 'false' in parts else ('true' if all(p == 'true' for p in parts) else 'unknown')
        nt = 'interval'
    else:
        f = rng.choice(['Z', 'Q', 'R', 'N', 'Z+'])
        set_l = {'Z': r'\mathbb{Z}', 'Q': r'\mathbb{Q}', 'R': r'\mathbb{R}', 'N': r'\mathbb{N}', 'Z+': r'\mathbb{Z}^+'}[f]
        if a[3] is not None:
            lo, hi = a[2].rational(), a[3].rational()
            import math
            has_int = math.floor(hi) >= math.ceil(lo)
            exp = 'true' if f in 'RC' else ('false' if (f in ('Z', 'N', 'Z+') and not has_int) else 'unknown')
        else:
            q = a[2].rational()
            if f == 'R':
                exp = 'true'
            elif f == 'Q':
                exp = 'true' if q is not None else 'false'
            elif q is None or q.denominator != 1:
                exp = 'false'
            elif f == 'Z':
                exp = 'true'
            elif f == 'Z+':
                exp = 'true' if q > 0 else 'false'
            else:
                exp = 'true' if q > 0 else ('false' if q < 0 else 'unknown')
        nt = 'field ' + f
    if tok == r'\notin':
        exp = {'true': 'false', 'false': 'true'}.get(exp, exp)
    w, wk = rng.choice(WRAPS[:2])
    unit = w.format(f'{a[0]} {tok} {set_l}')
    if near:
        return {'line': near[0] + unit + near[1], 'notation': nt, 'arith': [exp], 'status': ['unknown'], 'kind': 'member'}
    return {'line': rng.choice(LEADS) + unit + '.', 'notation': nt, 'arith': [exp], 'status': [exp], 'kind': 'member'}


def _implication_case(rng):
    def rel():
        a, b = _side(rng, rng.choice(['int', 'root', 'frac'])), _side(rng, rng.choice(['int', 'root', 'frac']))
        r = rng.choice(list(ORDER))
        return f'{a[0]} {_rel_tok(rng, r, False)} {b[0]}', _expect(r, a, b)
    (l, lt), (r, rt) = rel(), rel()
    arrow = rng.choice([r'\implies', r'\Rightarrow', r'\iff', '⟹'])
    if arrow == r'\iff':
        exp = 'true' if lt == rt else 'false'
    else:
        exp = 'false' if (lt == 'true' and rt == 'false') else 'true'
    w, nt = rng.choice(WRAPS[:2])
    line = rng.choice(LEADS) + w.format(f'{l} {arrow} {r}') + '.'
    # three verdicts in writing order: the premise (unknown, a hypothesis), the arrow, the consequence (asserted when the premise
    # is true)
    cons = rt if lt == 'true' else 'unknown'
    return {'line': line, 'notation': nt + (' iff' if arrow == r'\iff' else ' implies'), 'arith': [lt, exp, rt],
            'status': ['unknown', exp, cons], 'kind': 'implication'}


NEAR_FIXED = [   # (line, notation): every relation must be unknown in status (read or not)
    (r'So $x < 3$.', 'free symbol'), (r'So $a_1 > 2$.', 'free symbol'), (r'So $\sum_{i<j} 2 = 6$.', 'subscript'),
    (r'So $2 \times 1.5 < 4$.', 'decimal in expression'), (r'So $\pi < 180^\circ$.', 'degrees beside pi'),
    (r'So $2\frac{1}{2} < 2$.', 'mixed number'), (r'So $6/2(3) > 2$.', 'division then a bracket'),
    (r'So $5!=120$.', 'factorial before ='), (r'So $2^{10} = 1024 < 5 \pmod{7}$.', 'working modulo m'),
    (r'So $17 \equiv 3$.', 'no modulus'), (r'So $(1, 3) \in S$.', 'a pair'), (r'So $\{1,2\} \ne \{2,1\}$.', 'sets'),
    (r'So $3 \pm 1 > 1$.', 'plus or minus'), (r'So $2.5... < 3x$.', 'free symbol'), (r'So 3 x 4 < 11.', 'x as times glued'),
    (r'So $0 \in \mathbb{N}$.', 'N at 0'), (r'So $\frac{1}{2} \equiv 4 \pmod 7$.', 'congruence of a fraction'),
    (r'So $\sqrt{5} < 2.24$.', 'a decimal that may be the rounded value'), (r'For $n > 2$, $3 < 2$.', 'condition before'),
]


def cases(seed=0, n=300):
    rng = random.Random(seed)
    out = {'order': [], 'chain': [], 'ne': [], 'congruence': [], 'divides': [], 'member': [], 'implication': [], 'near miss': []}
    for _ in range(n):
        out['order'].append(_order_case(rng))
        out['chain'].append(_order_case(rng, chain=True))
        out['ne'].append(_ne_case(rng))
        out['congruence'].append(_equiv_case(rng))
        out['divides'].append(_divides_case(rng))
        out['member'].append(_member_case(rng))
        out['implication'].append(_implication_case(rng))
        near = rng.choice(NEAR)
        maker = rng.choice([lambda nr: _order_case(rng, near=nr), lambda nr: _ne_case(rng, near=nr),
                            lambda nr: _equiv_case(rng, near=nr), lambda nr: _divides_case(rng, near=nr),
                            lambda nr: _member_case(rng, near=nr)])
        c = maker(near)
        c['notation'] = 'near ' + near[2]
        c['next'] = 'No.' if near[2] == 'rejected' else ''
        out['near miss'].append(c)
    for line, nt in NEAR_FIXED:
        out['near miss'].append({'line': line, 'notation': 'fixed ' + nt, 'arith': None, 'status': None, 'kind': None})
    return out


def _judge(c):
    vs = closed_relation.check_line(c['line'], after=c.get('next', ''))
    if c['status'] is None:
        bad = [v for v in vs if v.status != 'unknown']
        return None if bad == [] else f'judged {[(v.rel, v.status, v.reason) for v in bad]}'
    if len(vs) != len(c['status']):
        return f'{len(vs)} verdicts, expected {len(c["status"])}: {[(v.rel, v.status, v.reason) for v in vs]}'
    for v, st, ar in zip(vs, c['status'], c['arith']):
        if v.arith != ar:
            return f'arith {v.arith}, oracle {ar} ({v.rel}: {v.reason})'
        if v.status != st:
            return f'status {v.status}, expected {st} ({v.rel}: {v.reason}; {v.asserted})'
    if 'step' in c:
        v = vs[0]
        got = (v.step_back.num.text, v.step_back.text) if v.step_back is not None else None
        if got != c['step']:
            return f'step {got}, expected {c["step"]}'
        if closed_relation.changes_conclusion(v) != (c['step'] is not None):
            return 'changes_conclusion disagrees with the step back'
    return None


def run(seed=0, n=300):
    """(reach, failures): reach[(form, notation)] = [passed, total]; failures: [(form, notation, line, why)]."""
    reach, fails = {}, []
    for form, cs in cases(seed, n).items():
        for c in cs:
            why = _judge(c)
            cell = reach.setdefault((form, c['notation']), [0, 0])
            cell[1] += 1
            if why is None:
                cell[0] += 1
            else:
                fails.append((form, c['notation'], c['line'], why))
    return reach, fails


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    reach, fails = run(int(sys.argv[1]) if len(sys.argv) > 1 else 0, int(sys.argv[2]) if len(sys.argv) > 2 else 300)
    by_form = {}
    for (form, nt), (ok, tot) in sorted(reach.items()):
        f = by_form.setdefault(form, [0, 0])
        f[0] += ok
        f[1] += tot
    for form, (ok, tot) in sorted(by_form.items()):
        print(f'{form:14} {ok}/{tot}')
    for f in fails[:60]:
        print('FAIL', f)
