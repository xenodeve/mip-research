"""Tests for the widening of tools/igc/candidate_check.py (2026-11-26, task 4): each new kind on generated cases with sympy as the
oracle (the checker never solves), written from the statement of each case, not from any set's rows. The gold passes, perturbed
candidates fail, and a wording that could change what is asked stays unknown."""
import random
import unittest
from fractions import Fraction

from tools.igc import candidate_check as cc

try:
    import sympy as sp
except ImportError:   # pragma: no cover
    sp = None

ROUNDS = 40   # generated cases per kind and seed, fixed before any run


def tex(q):
    q = Fraction(q)
    if q.denominator == 1:
        return str(q.numerator)
    return ('-' if q < 0 else '') + f'\\frac{{{abs(q.numerator)}}}{{{q.denominator}}}'


@unittest.skipIf(sp is None, 'sympy is the oracle')
class Functions(unittest.TestCase):
    def test_a_value_of_a_defined_function(self):
        x = sp.symbols('x')
        rnd = random.Random(1)
        for _ in range(ROUNDS):
            a, b, c, k = rnd.randint(1, 9), rnd.randint(-9, 9), rnd.randint(-9, 9), rnd.randint(-6, 6)
            q = f'If $f(x) = {a}x^2 + {b}x + {c}$, what is $f({k})$?'.replace('+ -', '- ')
            gold = (a * x ** 2 + b * x + c).subs(x, k)
            self.assertEqual(cc.check(q, str(gold)).status, 'true', q)
            self.assertEqual(cc.check(q, str(gold + 1)).status, 'false', q)

    def test_a_condition_through_two_functions(self):
        b = sp.symbols('b')
        rnd = random.Random(2)
        for _ in range(ROUNDS):
            s, t, u = rnd.randint(1, 9), rnd.randint(1, 9), rnd.randint(-20, 20)
            q = f'Let $f(x) = x - {s}$ and $q(x) = bx + {t}$. If $f(q(1)) = {u}$, what is $b$?'
            gold = sp.solve(sp.Eq((b * 1 + t) - s, u), b)[0]
            v = cc.check(q, tex(Fraction(int(gold.p), int(gold.q))), gate=False)   # the form's own certificate
            self.assertEqual((v.status, v.unique), ('true', True), (q, v))
            self.assertFalse(cc.check(q, tex(Fraction(int(gold.p), int(gold.q)))).unique, q)   # function substitution: untrusted
            self.assertEqual(cc.check(q, tex(Fraction(int(gold.p), int(gold.q)) + 1)).status, 'false', q)


@unittest.skipIf(sp is None, 'sympy is the oracle')
class ExactSides(unittest.TestCase):
    def test_an_exponent_holding_the_unknown(self):
        x = sp.symbols('x')
        rnd = random.Random(3)
        for _ in range(ROUNDS):
            base, k, m = rnd.choice((2, 3, 5)), rnd.randint(1, 4), rnd.randint(1, 12)
            q = f'Solve for $x$: ${base}^{{{k}x}} = {base}^{{{m}}}$.'
            gold = sp.solve(sp.Eq(k * x, m), x)[0]
            v = cc.check(q, tex(Fraction(int(gold.p), int(gold.q))))
            self.assertEqual(v.status, 'true', (q, v))
            self.assertFalse(v.unique)   # no certificate for a side outside the algebra class
            w = cc.check(q, tex(Fraction(int(gold.p), int(gold.q)) + 1))
            self.assertEqual(w.status, 'false', (q, w))

    def test_a_root_holding_the_unknown(self):
        x = sp.symbols('x')
        rnd = random.Random(4)
        for _ in range(ROUNDS):
            c, d = rnd.randint(-20, 20), rnd.randint(1, 12)
            q = f'Solve $\\sqrt{{x + {c}}} = {d}$.'.replace('+ -', '- ')
            gold = sp.solve(sp.Eq(sp.sqrt(x + c), d), x)[0]
            self.assertEqual(cc.check(q, str(gold)).status, 'true', q)
            self.assertEqual(cc.check(q, str(gold + 2 * d + 1)).status, 'false', q)
            self.assertNotEqual(sp.sqrt(gold + 2 * d + 1 + c), d)

    def test_a_logarithm_evaluated(self):
        rnd = random.Random(5)
        for _ in range(ROUNDS):
            b, k = rnd.choice((2, 3, 5, 7)), rnd.randint(1, 6)
            q = f'Evaluate $\\log_{{{b}}} {b ** k}$.'
            gold = sp.log(b ** k, b)
            self.assertEqual(cc.check(q, str(gold)).status, 'true', q)
            self.assertEqual(cc.check(q, str(gold + 1)).status, 'false', q)

    def test_trig_and_unbraced_subscripts_stay_unknown(self):
        for q in ('Evaluate $\\sin 30$.', 'Evaluate $\\log_264$.', 'Solve for $x$: $\\cos x = 1$.'):
            self.assertEqual(cc.check(q, '6').status, 'unknown', q)


@unittest.skipIf(sp is None, 'sympy is the oracle')
class Named(unittest.TestCase):
    def test_the_remainder(self):
        rnd = random.Random(6)
        for _ in range(ROUNDS):
            a, n, m = rnd.randint(2, 30), rnd.randint(1, 3000), rnd.randint(2, 97)
            q = f'What is the remainder when ${a}^{{{n}}}$ is divided by ${m}$?'
            gold = int(sp.Mod(sp.Integer(a) ** n, m))
            v = cc.check(q, str(gold), gate=False)   # the form's own certificate
            self.assertEqual((v.status, v.unique, v.route), ('true', True, 'named'), q)
            self.assertFalse(cc.check(q, str(gold)).unique, q)   # named operations: untrusted (H5), the gate refuses
            self.assertEqual(cc.check(q, str((gold + 1) % m if m > 1 else 1)).status, 'false', q)

    def test_the_units_digit_and_the_digit_sum(self):
        rnd = random.Random(7)
        for _ in range(ROUNDS):
            a, n = rnd.randint(2, 99), rnd.randint(1, 60)
            u = int(sp.Mod(sp.Integer(a) ** n, 10))
            self.assertEqual(cc.check(f'What is the units digit of ${a}^{{{n}}}$?', str(u)).status, 'true')
            self.assertEqual(cc.check(f'What is the units digit of ${a}^{{{n}}}$?', str((u + 3) % 10)).status, 'false')
            ds = sum(int(ch) for ch in str(sp.Integer(a) ** n))
            self.assertEqual(cc.check(f'What is the sum of the digits of ${a}^{{{n}}}$?', str(ds)).status, 'true')
            self.assertEqual(cc.check(f'What is the sum of the digits of ${a}^{{{n}}}$?', str(ds + 9)).status, 'false')

    def test_the_inverse_modulo_m(self):
        rnd = random.Random(8)
        for _ in range(ROUNDS):
            m = rnd.choice((7, 11, 13, 17, 19, 23, 29, 31, 37, 101))
            a = rnd.randint(2, m - 1)
            gold = int(sp.mod_inverse(a, m))
            q = f'Find ${a}^{{-1}} \\pmod{{{m}}}$, as a residue modulo ${m}$.'
            v = cc.check(q, str(gold), gate=False)   # the form's own certificate
            self.assertEqual((v.status, v.unique), ('true', True), q)
            self.assertFalse(cc.check(q, str(gold)).unique, q)   # named operations: untrusted (H5), the gate refuses
            self.assertEqual(cc.check(q, str(gold + m)).status, 'false', q)   # outside the range the question states
            self.assertEqual(cc.check(q, str((gold % (m - 1)) + 1 if (gold % (m - 1)) + 1 != gold else gold + 1)).status, 'false', q)
            q2 = f'Find the inverse of ${a}$ modulo ${m}$.'
            v2 = cc.check(q2, str(gold + m))   # no range stated: any inverse has the property, none is certified the answer
            self.assertEqual((v2.status, v2.unique), ('true', False), q2)

    def test_the_least_positive_integer(self):
        rnd = random.Random(9)
        for _ in range(ROUNDS):
            c = rnd.randint(2, 5000)
            q = f'What is the smallest positive integer $n$ such that $n^2 > {c}$?'
            gold = next(k for k in range(1, 10000) if k * k > c)
            self.assertEqual(cc.check(q, str(gold)).status, 'true', q)
            self.assertEqual(cc.check(q, str(gold + 1)).status, 'false', q)   # satisfies the condition, not the least
            self.assertEqual(cc.check(q, str(gold - 1)).status, 'false', q)
            a, r, m = rnd.randint(2, 30), rnd.randint(0, 12), 13
            q = f'What is the smallest positive integer $n$ such that ${a}n \\equiv {r} \\pmod{{{m}}}$?'
            sols = [k for k in range(1, 200) if (a * k - r) % m == 0]
            if sols:
                self.assertEqual(cc.check(q, str(sols[0])).status, 'true', q)
                self.assertEqual(cc.check(q, str(sols[0] + m)).status, 'false', q)

    def test_a_wording_that_could_change_what_is_asked(self):
        for q in ('What is the remainder when $2^{10}$ is divided by $7$ and then doubled?',
                  'What is the sum of the units digit of $3^{5}$ and $7$?',
                  'Find the inverse of $3$ modulo $7$, plus one.',
                  'What is the smallest positive integer $n$ such that $n^2 > 50$, minus two?'):
            self.assertEqual(cc.check(q, '1').status, 'unknown', q)


def col(v):
    return '\\begin{pmatrix} ' + ' \\\\ '.join(str(x) for x in v) + ' \\end{pmatrix}'


@unittest.skipIf(sp is None, 'sympy is the oracle')
class Vectors(unittest.TestCase):
    def test_dot_and_cross_conditions(self):
        rnd = random.Random(10)
        for _ in range(ROUNDS):
            a = sp.Matrix([rnd.randint(-5, 5) for _ in range(3)])
            if a == sp.zeros(3, 1):
                continue
            v = sp.Matrix([rnd.randint(-9, 9) for _ in range(3)])
            c, w = a.dot(v), a.cross(v)
            q = (f'If $\\mathbf{{a}} = {col(list(a))},$ then find the vector $\\mathbf{{v}}$ such that $\\mathbf{{a}} \\cdot '
                 f'\\mathbf{{v}} = {c}$ and $\\mathbf{{a}} \\times \\mathbf{{v}} = {col(list(w))}.$')
            got = cc.check(q, col(list(v)), gate=False)   # the form's own certificate
            self.assertEqual((got.status, got.unique), ('true', True), (q, got))
            self.assertFalse(cc.check(q, col(list(v))).unique, q)   # vectors: untrusted (H2), the gate refuses
            bad = v + sp.Matrix([1, 0, 0])
            self.assertNotEqual((a.dot(bad), a.cross(bad)), (c, w))
            self.assertEqual(cc.check(q, col(list(bad))).status, 'false', q)
            q2 = f'If $\\mathbf{{a}} = {col(list(a))},$ then find the vector $\\mathbf{{v}}$ such that $\\mathbf{{a}} \\times \\mathbf{{v}} = {col(list(w))}.$'
            g2 = cc.check(q2, col(list(v + 2 * a)))   # another solution of the cross condition alone: true, never whole
            self.assertEqual((g2.status, g2.unique), ('true', False), q2)

    def test_a_qualifier_stays_unknown(self):
        q = ('There are an infinite number of vectors $\\mathbf{v}$ such that $\\mathbf{a} \\times \\mathbf{v} = '
             + col([1, 2, 3]) + '$. Find the vector $\\mathbf{v}$ that has the smallest magnitude.')
        self.assertEqual(cc.check(q, col([1, 2, 3])).status, 'unknown')


if __name__ == '__main__':
    unittest.main()
