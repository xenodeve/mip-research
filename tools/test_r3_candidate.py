"""The classes of the third outside review of 2026-11-26 (Gemini round 3: H1, H2, H4, H5, H6a, H6b, H8, H12) in candidate_check, each
tested on generated cases (seeded) whose oracle is not the code under test: Fraction and math, and sympy where it is on the machine
(a class that needs it skips cleanly without it). Every check here calls `check(..., gate=False)`: the forms must be right by
themselves, not only behind the trust gate.

    python -m unittest tools.test_r3_candidate
"""
import math
import random
import re
import unittest
from fractions import Fraction

from tools.igc import candidate_check as cc

try:
    import sympy as sp
except ImportError:   # the classes that need the oracle skip
    sp = None

ROUNDS = 40   # generated cases per class and pattern: fixed before any run, enough to meet each wrapper and word several times


def certified(q, cand):
    v = cc.check(q, cand, gate=False)
    return v.status == 'true' and v.unique


def tq(q):
    """A Fraction as canonical LaTeX (the test's own printer)."""
    q = Fraction(q)
    if q.denominator == 1:
        return str(q.numerator)
    return ('-' if q < 0 else '') + f'\\frac{{{abs(q.numerator)}}}{{{q.denominator}}}'


def poly_from_roots(roots):
    """Integer coefficients, highest degree first, of the monic product of (x - r)."""
    c = [1]
    for r in roots:
        c = [a - r * b for a, b in zip(c + [0], [0] + c)]
    return c


def poly_tex(coefs, var='x'):
    """The canonical expanded text of a polynomial (highest degree first): no zero term, no `^1`, no unit coefficient, one sign."""
    deg, out = len(coefs) - 1, []
    for k, a in enumerate(coefs):
        e = deg - k
        if a == 0:
            continue
        mag = abs(a)
        body = (str(mag) if (mag != 1 or e == 0) else '') + (var if e >= 1 else '') + (f'^{e}' if e >= 2 else '')
        out.append(('-' if a < 0 else '+', body))
    if not out:
        return '0'
    s = ('-' if out[0][0] == '-' else '') + out[0][1]
    for sign, body in out[1:]:
        s += f' {sign} {body}'
    return s


# ---- H1: a restricting word anywhere in the question ----------------------------------------------------------------------------
class H1Restricting(unittest.TestCase):
    WORDS = sorted(set(re.findall(r'[a-z]+', cc._RESTR.replace('?P<R>', ''))) | set(cc.RESTRICTING) | {'prime', 'natural', 'nonreal'})

    def test_every_word_in_every_position_turns_unique_off(self):
        rnd = random.Random(31)
        for w in self.WORDS:
            for _ in range(3):
                roots = rnd.sample(range(-9, 10), 2)
                p = poly_tex(poly_from_roots(roots))
                allr = ', '.join(str(r) for r in roots)
                qs = (f'Solve ${p} = 0$. Enter all the {w} roots, separated by commas.',
                      f'Find the roots of ${p}$. Enter all the {w} roots, separated by commas.',
                      f'Find all {w} values of $x$ such that ${p} = 0$.',
                      f'Find all the {w} roots of ${p} = 0$.',
                      f'Find the {w} roots of ${p}$.',
                      f'Find all the roots of ${p} = 0$. Enter all the {w} roots, separated by commas.')
                for q in qs:
                    with self.subTest(q=q):
                        self.assertFalse(certified(q, allr), (q, cc.check(q, allr, gate=False)))

    def test_without_a_word_every_root_is_still_certified(self):
        rnd = random.Random(32)
        n = 0
        for _ in range(ROUNDS):
            roots = rnd.sample(range(-9, 10), 2)
            p = poly_tex(poly_from_roots(roots))
            allr = ', '.join(str(r) for r in roots)
            for q in (f'Solve ${p} = 0$. Enter all the roots, separated by commas.', f'Find the roots of ${p}$.'):
                v = cc.check(q, allr, gate=False)
                self.assertNotEqual(v.status, 'false', (q, v))
                n += v.status == 'true' and v.unique
                self.assertFalse(certified(q, str(roots[0])), q)   # one root of two is never the whole answer
        self.assertGreater(n, ROUNDS)   # reach kept


# ---- H2: a candidate vector is exactly one column -------------------------------------------------------------------------------
def col(v):
    return '\\begin{pmatrix} ' + ' \\\\ '.join(tq(x) for x in v) + ' \\end{pmatrix}'


class H2OneColumn(unittest.TestCase):
    def _system(self, rnd):
        while True:
            a = (rnd.randint(-5, 5), rnd.randint(-5, 5))
            b = (rnd.randint(-5, 5), rnd.randint(-5, 5))
            det = a[0] * b[1] - a[1] * b[0]
            if det:
                break
        s, t = rnd.randint(-9, 9), rnd.randint(-9, 9)
        v = (Fraction(s * b[1] - t * a[1], det), Fraction(t * a[0] - s * b[0], det))   # Cramer's rule: v.a = s, v.b = t
        assert v[0] * a[0] + v[1] * a[1] == s and v[0] * b[0] + v[1] * b[1] == t
        q = (f'Let $\\mathbf{{a}} = {col(a)}$ and $\\mathbf{{b}} = {col(b)}$. Find the vector $\\mathbf{{v}}$ such that '
             f'$\\mathbf{{v}} \\cdot \\mathbf{{a}} = {s}$ and $\\mathbf{{v}} \\cdot \\mathbf{{b}} = {t}$.')
        return q, v

    def test_a_sign_a_factor_a_sum_or_other_text_is_never_certified(self):
        rnd = random.Random(41)
        for _ in range(ROUNDS):
            q, v = self._system(rnd)
            c, k = col(v), rnd.randint(2, 9)
            w = col((rnd.randint(-5, 5), rnd.randint(-5, 5)))
            for bad in (f'-{c}', f'{k}{c}', f'{k} {c}', f'{k} \\cdot {c}', f'{c} \\cdot {k}', f'{c} + {w}', f'{c} - {w}', f'{w} + {c}',
                        f'\\boxed{{-{c}}}', f'$\\boxed{{{k}{c}}}$', f'({c})', f'{c} {w}', f'{c}, {w}', f'\\boxed{{{c}}} + {w}',
                        f'{c} \\text{{ or }} {w}', f'\\mathbf{{w}} = {c}', f'1{c}', f'1 \\cdot {c}', f'--{c}'):
                with self.subTest(bad=bad):
                    got = cc.check(q, bad, gate=False)
                    self.assertNotEqual(got.status, 'true', (q, bad, got))

    def test_one_column_alone_is_still_certified(self):
        rnd = random.Random(42)
        for _ in range(ROUNDS):
            q, v = self._system(rnd)
            c = col(v)
            for good in (c, f'${c}$', f'\\boxed{{{c}}}', f'$\\boxed{{{c}}}$', f'\\mathbf{{v}} = {c}'):
                got = cc.check(q, good, gate=False)
                self.assertEqual((got.status, got.unique), ('true', True), (q, good, got))
            wrong = col((v[0] + 1, v[1]))
            self.assertEqual(cc.check(q, wrong, gate=False).status, 'false')


# ---- H4: a definition or a use with two readings, judged before substitution -----------------------------------------------------
class H4Definitions(unittest.TestCase):
    @staticmethod
    def bodies(rnd):
        """(body text, reading one, reading two): each a notation with two standard readings, its two values as functions."""
        a, b, c = rnd.randint(1, 9), rnd.randint(2, 9), rnd.randint(1, 9)
        return (
            (f'{a}/{b}x', lambda x: Fraction(a, b) * x, lambda x: Fraction(a) / (b * x)),
            (f'{a}/{b}x + {c}', lambda x: Fraction(a, b) * x + c, lambda x: Fraction(a) / (b * x) + c),
            (f'{c} - {a}/{b}x', lambda x: c - Fraction(a, b) * x, lambda x: c - Fraction(a) / (b * x)),
            (f'-x^2 + {c}', lambda x: -x * x + c, lambda x: x * x + c),
            ('-x^2', lambda x: -x * x, lambda x: x * x),
            (f'{c} + -x^2', lambda x: c - x * x, lambda x: c + x * x),
        )

    def test_a_body_with_two_readings_refuses_the_question(self):
        rnd = random.Random(51)
        for _ in range(ROUNDS):
            x0 = rnd.choice([k for k in range(-6, 7) if k])
            for body, one, two in self.bodies(rnd):
                v1, v2 = one(Fraction(x0)), two(Fraction(x0))
                for q in (f'If $f(x) = {body}$, what is $f({x0})$?', f'Let $f(x) = {body}$. Solve $f(x) = {v1}$ for $x$.',
                          f'Given that $f(x) = {body}$, what is $f({x0})$?'):
                    with self.subTest(q=q):
                        self.assertIsNone(cc.read_question(q).kind, q)
                        for val in {v1, v2}:
                            self.assertFalse(certified(q, tq(val)), (q, val))
                            self.assertFalse(certified(q, str(x0)), (q, x0))

    def test_an_argument_or_a_use_with_two_readings_refuses(self):
        rnd = random.Random(52)
        for _ in range(ROUNDS):
            m, c, a = rnd.randint(2, 9), rnd.randint(-9, 9), rnd.randint(2, 6)
            body = f'{m}x + {c}' if c >= 0 else f'{m}x - {-c}'
            f = lambda x: m * x + c   # noqa: E731
            for q, vals in ((f'If $f(x) = {body}$, what is $f(-{a}^2)$?', (f(-a * a), f(a * a))),
                            (f'If $f(x) = {body}$, what is $-f({a})^2$?', (-f(a) ** 2, f(a) ** 2)),
                            (f'If $f(x) = {body}$, what is $f(1/2{a})$?', (f(Fraction(a, 2)), f(Fraction(1, 2 * a))))):
                with self.subTest(q=q):
                    for val in vals:
                        self.assertFalse(certified(q, tq(val)), (q, val))

    def test_a_plain_body_is_still_read(self):
        rnd = random.Random(53)
        for _ in range(ROUNDS):
            m, c, x0 = rnd.randint(2, 9), rnd.randint(1, 9), rnd.randint(-9, 9)
            for body, f in ((f'{m}x + {c}', lambda x: m * x + c), (f'x^2 + {c}', lambda x: x * x + c),
                            (f'{c} - {m}x', lambda x: c - m * x)):
                q = f'If $f(x) = {body}$, what is $f({x0})$?'
                got = cc.check(q, str(f(x0)), gate=False)
                self.assertEqual((got.status, got.unique), ('true', True), (q, got))
                self.assertEqual(cc.check(q, str(f(x0) + 1), gate=False).status, 'false', q)


# ---- H5: a value with two conventions, read by candidate_check itself ------------------------------------------------------------
class H5Conventions(unittest.TestCase):
    def test_closed_texts_with_two_conventions(self):
        rnd = random.Random(61)
        for _ in range(ROUNDS):
            k, m, a = rnd.randint(1, 9), rnd.randint(2, 9), rnd.randint(10, 99)
            cases = (
                (f'What is $({k} - {k})^0$?', ('1', '0')), (f'What is $0^{{{k} - {k}}}$?', ('1', '0')), ('What is $0^0$?', ('1', '0')),
                (f'What is $(-{m ** 3})^{{1/3}}$?', (str(-m), )), (f'What is $(-{m ** 3})^{{\\frac{{1}}{{3}}}}$?', (str(-m), )),
                (f'What is $(-{m * m})^{{1/2}}$?', (str(m), str(-m))),
                (f'What is ${a} \\pmod{{-{m}}}$?', (str(a % m), str(a % -m))), (f'What is $-{a} \\pmod{{{m}}}$?', (str(-a % m), str(-(a % m)))),
                (f'What is ${a} \\bmod -{m}$?', (str(a % m), str(a % -m))),
                (f'What is ${a}^\\circ$?', (str(a), )),
            )
            for q, cands in cases:
                for c in cands:
                    with self.subTest(q=q, c=c):
                        self.assertFalse(certified(q, c), (q, c, cc.check(q, c, gate=False)))

    def test_named_operations_with_two_conventions(self):
        rnd = random.Random(62)
        for _ in range(ROUNDS):
            n, d = rnd.randint(10, 9999), rnd.randint(2, 9)
            b, c = rnd.randint(1, 9), rnd.randint(2, 9)
            digits = sum(map(int, str(n)))
            mixed_sum = Fraction(d) + Fraction(b * c, c)   # d + bc/c, the mixed number's reading
            cases = (
                (f'What is the sum of the digits of $-{n}$?', (str(digits), str(-digits))),
                (f'What is the units digit of ${d}\\frac{{{b * c}}}{{{c}}}$?', (str(d * b % 10), str(int(mixed_sum) % 10))),
                (f'What is the remainder when $0^0$ is divided by ${d + 1}$?', ('1', '0')),
                (f'What is the units digit of $(5 - 5)^0$?', ('1', '0')),
                (f'What is the remainder when $-{n}$ is divided by ${d}$?', (str(-n % d), str(-(n % d)))),
                (f'What is the units digit of $-{n}$?', (str(n % 10), str(-n % 10))),
            )
            for q, cands in cases:
                for cand in cands:
                    with self.subTest(q=q, c=cand):
                        self.assertFalse(certified(q, cand), (q, cand))

    def test_one_convention_values_are_still_read(self):
        rnd = random.Random(63)
        for _ in range(ROUNDS):
            m, e, a, n = rnd.randint(2, 9), rnd.randint(2, 7), rnd.randint(10, 99), rnd.randint(10, 9999)
            for q, want in ((f'What is $(-{m})^{e}$?', (-m) ** e), (f'What is ${m}^{{{e}}}$?', m ** e),
                            (f'What is ${a} \\pmod{{{m}}}$?', a % m), (f'What is the sum of the digits of ${n}$?', sum(map(int, str(n)))),
                            (f'What is the units digit of ${m}^{{{e + 20}}}$?', pow(m, e + 20, 10))):
                got = cc.check(q, str(want), gate=False)
                self.assertEqual((got.status, got.unique), ('true', True), (q, want, got))


# ---- H6a: the canonical value form -------------------------------------------------------------------------------------------------
def squarefree(rnd):
    while True:
        n = rnd.randint(2, 60)
        if all(n % (k * k) for k in range(2, 8)):
            return n


def to_sympy(t):
    """The test's own reading of the value texts it generates (a small LaTeX subset) as a sympy expression."""
    s = t.replace('\\cdot', '*').replace(' ', '')
    for _ in range(4):
        s = re.sub(r'\\frac\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}', r'((\1)/(\2))', s)
    s = re.sub(r'\\sqrt\{([^{}]*)\}', r'sqrt(\1)', s)
    s = re.sub(r'(\d)(sqrt|\()', r'\1*\2', s)
    s = re.sub(r'\)(\d|sqrt|\()', r')*\1', s)
    return sp.sympify(s)


@unittest.skipIf(sp is None, 'sympy is the oracle')
class H6aValueForm(unittest.TestCase):
    def cases(self, rnd):
        """(value as sympy, [canonical texts], [non-canonical texts equal to it])."""
        p, q = rnd.randint(1, 30), rnd.randint(2, 30)
        g = math.gcd(p, q)
        p, q = p // g, q // g
        k, n, c, a = rnd.randint(2, 5), squarefree(rnd), rnd.randint(2, 9), rnd.randint(1, 9)
        out = []
        if q > 1:
            out.append((sp.Rational(p, q), [f'\\frac{{{p}}}{{{q}}}', f'{p}/{q}'],
                        [f'\\frac{{{p * k}}}{{{q * k}}}', f'\\frac{{\\frac{{{p}}}{{{q}}}}}{{1}}', f'\\frac{{\\frac{{{p * q}}}{{{q}}}}}{{{q}}}',
                         f'0 + \\frac{{{p}}}{{{q}}}', f'--\\frac{{{p}}}{{{q}}}', f'1\\cdot\\frac{{{p}}}{{{q}}}', f'\\frac{{{p}}}{{{q}}} + 0']))
            out.append((-sp.Rational(p, q), [f'-\\frac{{{p}}}{{{q}}}', f'-{p}/{q}'], [f'\\frac{{-{p}}}{{{q}}}', f'+-\\frac{{{p}}}{{{q}}}']))
        out.append((sp.Integer(a), [str(a)], [f'--{a}', f'0{a}', f'0 + {a}', f'+{a}', f'{a} + 0', f'\\frac{{{a * k}}}{{{k}}}', f'1 \\cdot {a}']))
        out.append((sp.Integer(0), ['0'], ['-0', '00', '0 + 0']))
        out.append((c * sp.sqrt(n), [f'{c}\\sqrt{{{n}}}'],
                    [f'\\sqrt{{{c * c * n}}}', f'\\frac{{{c * k}\\sqrt{{{n}}}}}{{{k}}}', f'{k}\\frac{{{c}\\sqrt{{{n}}}}}{{{k}}}',
                     f'0 + {c}\\sqrt{{{n}}}', f'{c}\\cdot\\sqrt{{{n}}}', f'--{c}\\sqrt{{{n}}}', f'\\frac{{{c * n}}}{{\\sqrt{{{n}}}}}',
                     f'{c}\\sqrt{{{n}}} + 0']))
        out.append((sp.sqrt(n), [f'\\sqrt{{{n}}}'], [f'1\\sqrt{{{n}}}', f'\\frac{{{n}}}{{\\sqrt{{{n}}}}}', f'\\frac{{\\sqrt{{{n}}}}}{{1}}']))
        if math.gcd(c, q) == 1 and q >= 2:
            out.append((c * sp.sqrt(n) / q, [f'\\frac{{{c}\\sqrt{{{n}}}}}{{{q}}}', f'{c}\\sqrt{{{n}}}/{q}'],
                        [f'\\frac{{{c * k}\\sqrt{{{n}}}}}{{{q * k}}}', f'\\frac{{{c * n}}}{{{q}\\sqrt{{{n}}}}}',
                         f'\\frac{{\\frac{{{c}\\sqrt{{{n}}}}}{{{q}}}}}{{1}}']))
        out.append((a + c * sp.sqrt(n), [f'{a} + {c}\\sqrt{{{n}}}', f'{c}\\sqrt{{{n}}} + {a}'],
                    [f'{a} + 0 + {c}\\sqrt{{{n}}}', f'{a} - -{c}\\sqrt{{{n}}}', f'{a} + \\sqrt{{{c * c * n}}}', f'{a} + 1\\cdot{c}\\sqrt{{{n}}}']))
        if math.gcd(math.gcd(a, c), q) == 1 and q >= 2:
            out.append(((a + c * sp.sqrt(n)) / q, [f'\\frac{{{a} + {c}\\sqrt{{{n}}}}}{{{q}}}'],
                        [f'\\frac{{{a * k} + {c * k}\\sqrt{{{n}}}}}{{{q * k}}}', f'-\\frac{{-{a} - {c}\\sqrt{{{n}}}}}{{{q}}}']))
        return out

    def test_canonical_forms_are_accepted_and_others_refused(self):
        rnd = random.Random(71)
        acc = ref = 0
        for _ in range(ROUNDS):
            for value, good, bad in self.cases(rnd):
                for t in good:
                    self.assertEqual(sp.simplify(to_sympy(t) - value), 0, t)   # the oracle: the text is the value
                    self.assertTrue(cc._value_form(t), t)
                    acc += 1
                for t in bad:
                    try:
                        same = sp.simplify(to_sympy(t) - value) == 0
                    except (sp.SympifyError, SyntaxError, TypeError):
                        same = None
                    self.assertNotEqual(same, False, t)   # the oracle: each non-canonical text is equal to the value
                    self.assertFalse(cc._value_form(t), t)
                    ref += 1
        self.assertGreater(acc, ROUNDS * 5)
        self.assertGreater(ref, ROUNDS * 15)

    def test_through_check(self):
        rnd = random.Random(72)
        n_ok = 0
        for _ in range(ROUNDS):
            n, c, k = squarefree(rnd), rnd.randint(2, 9), rnd.randint(2, 5)
            q = f'What is $\\sqrt{{{c * c * n}}}$ in simplest radical form?'
            got = cc.check(q, f'{c}\\sqrt{{{n}}}', gate=False)
            n_ok += got.status == 'true' and got.unique
            for bad in (f'\\frac{{{c * k}\\sqrt{{{n}}}}}{{{k}}}', f'{k}\\frac{{{c}\\sqrt{{{n}}}}}{{{k}}}', f'0 + {c}\\sqrt{{{n}}}',
                        f'--{c}\\sqrt{{{n}}}', f'\\sqrt{{{c * c * n}}}', f'{c}\\cdot\\sqrt{{{n}}}'):
                self.assertFalse(certified(q, bad), (q, bad))
            a, b = rnd.randint(1, 50), rnd.randint(1, 50)
            q2 = f'What is ${a} + {b}$?'
            self.assertTrue(certified(q2, str(a + b)), q2)
            for bad in (f'--{a + b}', f'0 + {a + b}', f'{a} + {b}', f'\\frac{{{2 * (a + b)}}}{{2}}', f'0{a + b}'):
                self.assertFalse(certified(q2, bad), (q2, bad))
        self.assertGreater(n_ok, ROUNDS // 2)


# ---- H6b: the canonical expanded, factored and simplified forms --------------------------------------------------------------------
@unittest.skipIf(sp is None, 'sympy is the oracle')
class H6bPolyForm(unittest.TestCase):
    X = sp.Symbol('x') if sp else None

    def equal(self, t, poly):
        s = t.replace('^', '**').replace(' ', '')
        s = re.sub(r'\\frac\{([^{}]*)\}\{([^{}]*)\}', r'((\1)/(\2))', s)
        s = re.sub(r'(\d)(x|\()', r'\1*\2', s)
        s = re.sub(r'\)(x|\(|\d)', r')*\1', s)
        s = re.sub(r'x\(', 'x*(', s)
        return sp.expand(sp.sympify(s, locals={'x': self.X}) - poly) == 0

    def test_expand(self):
        rnd = random.Random(81)
        n_ok = 0
        for _ in range(ROUNDS):
            r1, r2 = rnd.randint(-9, 9), rnd.randint(-9, 9)
            coefs = poly_from_roots([r1, r2])
            poly = sp.expand((self.X - r1) * (self.X - r2))
            q = f'Expand $(x {"-" if r1 >= 0 else "+"} {abs(r1)})(x {"-" if r2 >= 0 else "+"} {abs(r2)})$.'
            good = poly_tex(coefs)
            self.assertTrue(self.equal(good, poly), good)
            got = cc.check(q, good, gate=False)
            n_ok += got.status == 'true' and got.unique
            b, c = coefs[1], coefs[2]
            for bad in (f'1x^2 + {b}x + {c}', f'x^2 + {b}x^1 + {c}', f'x^2 + {b}x + {c} + 0', f'x^2 + 0x + {b}x + {c}',
                        f'x^2 + {b}x + {c}x^0', f'x^1x + {b}x + {c}', f'0 + x^2 + {b}x + {c}', f'(x^2 + {b}x + {c})',
                        f'x^2 + {b}x + {c} + x - x', f'--x^2 + {b}x + {c}'):
                with self.subTest(bad=bad):
                    self.assertFalse(certified(q, bad), (q, bad))
        self.assertGreater(n_ok, ROUNDS // 2)

    def test_factor(self):
        rnd = random.Random(82)
        n_ok = 0
        for _ in range(ROUNDS):
            r1, r2 = rnd.sample(range(-9, 10), 2)
            k = rnd.randint(2, 5)
            f1 = f'(x {"-" if r1 >= 0 else "+"} {abs(r1)})' if r1 else 'x'
            f2 = f'(x {"-" if r2 >= 0 else "+"} {abs(r2)})' if r2 else 'x'
            poly = sp.expand(k * (self.X - r1) * (self.X - r2))
            q = f'Factor ${poly_tex([k * a for a in poly_from_roots([r1, r2])])}$.'
            good = f'{k}{f1}{f2}'
            self.assertTrue(self.equal(good, poly), good)
            self.assertEqual(sp.factor(poly), sp.factor(to_sympy_poly(good, self.X)))
            got = cc.check(q, good, gate=False)
            n_ok += got.status == 'true' and got.unique
            for bad in (f'1({poly_tex([k * a for a in poly_from_roots([r1, r2])])})', f'{k}{f1}{f2}(1)', f'1\\cdot{k}{f1}{f2}',
                        f'{k}(x^1 {"-" if r1 >= 0 else "+"} {abs(r1)}){f2}', f'{k}(1x {"-" if r1 >= 0 else "+"} {abs(r1)}){f2}',
                        f'{k}(x + 0 {"-" if r1 >= 0 else "+"} {abs(r1)}){f2}', f'({2 * k}x {"-" if r1 >= 0 else "+"} {2 * k * abs(r1)}){f2}/2'):
                with self.subTest(bad=bad):
                    self.assertFalse(certified(q, bad), (q, bad))
            self.assertFalse(certified('Factor $x - x$.', f'0(x + {rnd.randint(1, 999)})'))
        self.assertGreater(n_ok, ROUNDS // 2)

    def test_simplify_never_certifies_a_sum_with_a_letter_below(self):
        rnd = random.Random(83)
        for _ in range(ROUNDS):
            a, b = rnd.randint(1, 9), rnd.randint(1, 9)
            for e in (f'x + \\frac{{{a}}}{{x}}', f'\\frac{{{a}}}{{x}} + \\frac{{{b}}}{{x^2}}', f'{b}x^2 + \\frac{{{a}}}{{x}}'):
                q = f'Simplify ${e}$.'
                self.assertFalse(certified(q, e), q)
            q = f'Simplify ${a}x + {b}x$.'
            self.assertTrue(certified(q, f'{a + b}x'), q)
            for bad in (f'{a + b}x + 0', f'{a + b}x^1', f'{a}x + {b}x'):
                self.assertFalse(certified(q, bad), (q, bad))


def to_sympy_poly(t, x):
    s = t.replace('^', '**').replace(' ', '')
    s = re.sub(r'(\d)(x|\()', r'\1*\2', s)
    s = re.sub(r'\)(x|\()', r')*\1', s)
    return sp.sympify(s, locals={'x': x})


# ---- H8: a hedge or two boxes on a line state no candidate ---------------------------------------------------------------------
class H8Stated(unittest.TestCase):
    HEDGES = ('or', 'maybe', 'perhaps', 'unless', 'if', 'either', 'possibly', 'probably', 'likely', 'might', 'could', 'whether',
              'otherwise', 'instead', 'alternatively', 'when', 'assuming', 'suppose')

    def test_every_hedge_in_every_position(self):
        qr = cc.read_question('Solve $2x + 3 = 7$.')
        rnd = random.Random(91)
        for w in self.HEDGES:
            for _ in range(3):
                a, b = rnd.randint(-99, 99), rnd.randint(-99, 99)
                for ln in (f'So $\\boxed{{{a}}}$ {w} $\\boxed{{{b}}}$.', f'So $\\boxed{{{a}}}$, {w} $\\boxed{{{b}}}$.',
                           f'The answer is $\\boxed{{{a}}}$ {w} $\\boxed{{{b}}}$.', f'So the answer is {a} {w} {b}.',
                           f'So the answer is ${a}$ {w} $x$ is odd.', f'So $\\boxed{{{a} \\text{{ {w} }} {b}}}$.',
                           f'So $x = {a}$ {w} $x = {b}$.', f'So $\\boxed{{{a}}}$ ({w} $\\boxed{{{b}}}$).'):
                    with self.subTest(ln=ln):
                        self.assertIsNone(cc.stated(ln, qr)[0], ln)

    def test_two_boxes_with_no_word_between(self):
        qr = cc.read_question('Solve $2x + 3 = 7$.')
        for ln in (r'So $\boxed{2}$, $\boxed{3}$.', r'So $\boxed{2}\boxed{3}$.', r'$\boxed{2}$ $\boxed{2}$'):
            self.assertIsNone(cc.stated(ln, qr)[0], ln)

    def test_a_plain_statement_is_still_read(self):
        qr = cc.read_question('Solve $2x + 3 = 7$.')
        for a in range(-20, 21):
            for ln in (f'So $\\boxed{{{a}}}$.', f'The answer is ${a}$.', f'So $x = {a}$.', f'The final answer is $\\boxed{{{a}}}$.'):
                got = cc.stated(ln, qr)
                self.assertEqual((got[0] or '').strip('$'), str(a), (ln, got))


# ---- H12: every false verdict has its fact line --------------------------------------------------------------------------------
class H12FactLines(unittest.TestCase):
    def test_a_false_inverse_states_the_product_and_its_residue(self):
        from tools.test_rule_of_voice import breaks
        rnd = random.Random(121)
        for _ in range(ROUNDS):
            p = rnd.choice((5, 7, 11, 13, 17, 19, 23, 29, 31))
            a = rnd.randint(1, p - 1)
            inv = pow(a, -1, p)
            n = rnd.choice([k for k in range(0, 3 * p) if (a * k) % p != 1])
            v = cc.check(f'Find the inverse of ${a}$ modulo ${p}$.', str(n), gate=False)
            self.assertEqual(v.status, 'false')
            line = cc.fact_line(v, str(n))
            want = f'${a} \\cdot {n} = {a * n} \\equiv {(a * n) % p} \\pmod{{{p}}}$, and ${(a * n) % p} \\neq 1$.'
            self.assertEqual(line, want)
            self.assertEqual(breaks(line), [], line)
            ranged = f'Find the inverse of ${a}$ modulo ${p}$. Express your answer as an integer from 0 to ${p - 1}$, inclusive.'
            out = inv + p * rnd.randint(1, 3)   # the inverse's class, outside the range asked
            w = cc.check(ranged, str(out), gate=False)
            self.assertEqual(w.status, 'false')
            self.assertEqual(cc.fact_line(w, str(out)), f'${out} > {p - 1}$.')

    def test_every_false_form_has_a_line(self):
        rnd = random.Random(122)
        seen = set()
        for _ in range(ROUNDS):
            a, b = rnd.randint(2, 9), rnd.randint(1, 9)
            cases = ((f'What is ${a} + {b}$?', str(a + b + 1)), (f'Solve ${a}x + {b} = 0$.', str(a + b)),
                     ('Factor $x^2 - 1$.', '(x - 1)^2'), (r'Solve $\frac{1}{x} = 2$.', '0'),
                     (f'Find the inverse of ${a}$ modulo $97$.', str(pow(a, -1, 97) + 1)),
                     (r'Let $\mathbf{a} = \begin{pmatrix} 1 \\ 0 \end{pmatrix}$. Find the vector $\mathbf{v}$ such that '
                      r'$\mathbf{v} \cdot \mathbf{a} = 1$ and $\mathbf{v} + \mathbf{a} = \begin{pmatrix} 2 \\ 0 \end{pmatrix}$.',
                      r'\begin{pmatrix} 3 \\ 0 \end{pmatrix}'))
            for q, c in cases:
                v = cc.check(q, c, gate=False)
                if v.status == 'false':
                    seen.add((v.fact or {}).get('form'))
                    self.assertTrue(cc.fact_line(v, c), (q, c, v))
        self.assertTrue({'value', 'condition', 'identity', 'domain', 'property'} <= seen, seen)


# ---- the review's own cases, with gate=False ------------------------------------------------------------------------------------
class ReviewCasesWithoutTheGate(unittest.TestCase):
    def test_none_is_certified(self):
        V = (r'Let $\mathbf{a} = \begin{pmatrix} 1 \\ 0 \end{pmatrix}$ and $\mathbf{b} = \begin{pmatrix} 0 \\ 1 \end{pmatrix}$. '
             r'Find the vector $\mathbf{v}$ such that $\mathbf{v} \cdot \mathbf{a} = 1$ and $\mathbf{v} \cdot \mathbf{b} = 0$.')
        cases = (
            ('Solve $x^2 - 4 = 0$. Enter all the positive roots, separated by commas.', '2, -2'),
            ('Solve $x^2 - 4 = 0$. Enter all the negative roots, separated by commas.', '2, -2'),
            ('Solve $2x - 1 = 0$. Enter all the integer roots, separated by commas.', '1/2'),
            ('Solve $x + 5 = 0$. Enter all the positive roots, separated by commas.', '-5'),
            ('Find the roots of $x^2 - 9$. Enter all the positive roots, separated by commas.', '3, -3'),
            ('Solve $x^2 - 5x + 6 = 0$. Enter all the even roots, separated by commas.', '2, 3'),
            ('Solve $x^2 - 5x + 6 = 0$. Enter all the odd roots, separated by commas.', '2, 3'),
            (V, r'-\begin{pmatrix} 1 \\ 0 \end{pmatrix}'), (V, r'2\begin{pmatrix} 1 \\ 0 \end{pmatrix}'),
            (V, r'\begin{pmatrix} 1 \\ 0 \end{pmatrix} + \begin{pmatrix} 5 \\ 5 \end{pmatrix}'),
            (V, r'\boxed{-\begin{pmatrix} 1 \\ 0 \end{pmatrix}}'),
            (r'If $f(x) = 1/2x$, what is $f(3)$?', '3/2'),
            (r'What is $0^0$?', '1'), (r'What is the units digit of $0^0$?', '1'),
            (r'What is the remainder when $0^0$ is divided by $5$?', '1'), (r'What is $7 \pmod{-3}$?', '1'),
            (r'What is $(-8)^{1/3}$?', '-2'), (r'What is $30^\circ$?', '30'), (r'What is the units digit of $2\frac{6}{2}$?', '6'),
            (r'What is the sum of the digits of $-123$?', '6'),
            (r'What is $\sqrt{8}$ in simplest radical form?', r'\frac{4\sqrt{2}}{2}'),
            (r'What is $\sqrt{8}$ in simplest radical form?', r'6\frac{\sqrt{2}}{3}'),
            (r'What is $\sqrt{2}$ in simplest radical form?', r'\frac{\frac{4\sqrt{2}}{2}}{2}'),
            (r'What is $\sqrt{2}$ in simplest radical form?', r'0 + \sqrt{2}'), (r'What is $2 + 3$?', '--5'),
            (r'What is $\sqrt{8}$?', r'\frac{4\sqrt{2}}{2}'),
            ('Simplify $x + 0$.', 'x + 0'), ('Simplify $x^1$.', 'x^1'), ('Simplify $1x$.', '1x'),
            (r'Simplify $x + \frac{1}{x}$.', r'x + \frac{1}{x}'), (r'Simplify $\frac{1}{x} + \frac{1}{x^2}$.', r'\frac{1}{x} + \frac{1}{x^2}'),
            ('Expand $(x + 1)^2$.', '1x^2 + 2x^1 + 1'), ('Factor $x^2 + 1$.', '1(x^2 + 1)'), ('Factor $x^2 + x$.', '(x + 0)(x + 1)'),
            ('Factor $x^2 - 1$.', '(x^1 - 1)(1x + 1)'), ('Factor $x - x$.', '0(x + 999)'),
        )
        for q, c in cases:
            with self.subTest(q=q, c=c):
                self.assertFalse(certified(q, c), (q, c, cc.check(q, c, gate=False)))
        self.assertIsNone(cc.read_question(r'Let $f(x) = 1/2x$. Solve $f(x) = 3$ for $x$.').kind)
        qr = cc.read_question('Solve $2x + 3 = 7$.')
        for ln in (r'So $\boxed{2}$ or $\boxed{3}$.', r'So $\boxed{2}$ maybe $\boxed{3}$.', r'So $\boxed{2}$, unless $\boxed{3}$.',
                   r'So $\boxed{2}$ if $\boxed{3}$.'):
            self.assertIsNone(cc.stated(ln, qr)[0], ln)
        v = cc.check('Find the inverse of $3$ modulo $7$.', '4', gate=False)
        self.assertEqual(v.status, 'false')
        self.assertTrue(cc.fact_line(v, '4'))


if __name__ == '__main__':
    unittest.main()
