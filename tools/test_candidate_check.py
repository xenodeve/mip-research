"""Tests for tools/igc/candidate_check.py (the developer's rulings of 2026-11-26): generated cases with an oracle that is not the
checker (sympy solves the generated system; the checker never solves), the gold passes, perturbed candidates fail with a fact that
sympy confirms, and notations with two readings give unknown."""
import random
import re
import unittest
from fractions import Fraction

from tools.igc import candidate_check as cc

try:
    import sympy as sp
except ImportError:   # pragma: no cover - the oracle is needed for the generated cases
    sp = None

ROUNDS = 60   # generated cases per kind and seed: enough to meet every sign pattern of the generator, fixed before any run


def tex(q):
    q = Fraction(q)
    if q.denominator == 1:
        return str(q.numerator)
    return ('-' if q < 0 else '') + f'\\frac{{{abs(q.numerator)}}}{{{q.denominator}}}'


def poly_tex(coeffs, var='x'):
    """coeffs high to low -> `3x^2 - 2x + 5`."""
    deg = len(coeffs) - 1
    out = ''
    for k, c in enumerate(coeffs):
        p = deg - k
        if c == 0:
            continue
        sign = '-' if c < 0 else '+'
        a = abs(c)
        body = ('' if a == 1 and p > 0 else str(a)) + (var if p >= 1 else '') + (f'^{p}' if p > 1 else '')
        out += (('-' if sign == '-' else '') + body) if not out else f' {sign} {body}'
    return out or '0'


def sympy_side(text):
    t = text.replace('\\frac{', '((').replace('}{', ')/(').replace('}', '))')
    t = re.sub(r'(\d)([a-z(])', r'\1*\2', t).replace('^', '**')
    return sp.sympify(t)


@unittest.skipIf(sp is None, 'sympy is the oracle')
class Linear(unittest.TestCase):
    def test_generated_linear_equations(self):
        x = sp.symbols('x')
        for seed in (1, 2, 3):
            rnd = random.Random(seed)
            for _ in range(ROUNDS):
                a, c = rnd.randint(-9, 9), rnd.randint(-9, 9)
                if a == c:
                    continue
                b, d = rnd.randint(-30, 30), rnd.randint(-30, 30)
                lhs, rhs = poly_tex([a, b]), poly_tex([c, d])
                q = f'Solve for $x$: ${lhs} = {rhs}$.'
                gold = sp.solve(sp.Eq(a * x + b, c * x + d), x)[0]
                v = cc.check(q, tex(Fraction(int(gold.p), int(gold.q))))
                self.assertEqual((v.status, v.unique), ('true', True), (q, gold, v))
                for wrong in (gold + 1, gold * 2 + 3, -gold - 1):
                    if wrong == gold:
                        continue
                    w = cc.check(q, tex(Fraction(int(wrong.p), int(wrong.q))))
                    self.assertEqual(w.status, 'false', (q, wrong, w))
                    f = w.fact
                    # the fact, checked again by sympy: both sides at the candidate, as stated, and they differ
                    self.assertEqual(sympy_side(f['left_value']), (a * x + b).subs(x, wrong), (q, f))
                    self.assertEqual(sympy_side(f['right_value']), (c * x + d).subs(x, wrong), (q, f))
                    line = cc.fact_line(w)
                    self.assertNotIn(f'$x = {tex(Fraction(int(gold.p), int(gold.q)))}$', line)   # the right value is never stated

    def test_the_binding_form_and_a_word_problem_wording(self):
        q = 'If $\\frac{x}2 + \\frac{x}3 = 5$, what is the value of $x$?'
        self.assertEqual(cc.check(q, '6').status, 'true')
        self.assertEqual(cc.check(q, 'x = 6').status, 'true')
        self.assertEqual(cc.check(q, '5').status, 'false')


@unittest.skipIf(sp is None, 'sympy is the oracle')
class Polynomial(unittest.TestCase):
    def test_generated_all_roots(self):
        x = sp.symbols('x')
        for seed in (1, 2, 3):
            rnd = random.Random(seed)
            for _ in range(ROUNDS):
                k = rnd.randint(2, 3)
                roots = rnd.sample(range(-9, 10), k)
                lead = rnd.choice((1, 2, -3))
                p = sp.expand(lead * sp.prod([x - r for r in roots]))
                coeffs = [int(c) for c in sp.Poly(p, x).all_coeffs()]
                q = f'Find all solutions to ${poly_tex(coeffs)} = 0$. Enter all the solutions, separated by commas.'
                gold = sorted(int(r) for r in sp.solve(p, x))
                # the form's own certificate (gate=False: the reading logic of `all / roots`, unchanged); the trust gate keeps
                # `all / roots` untrusted (H1, round 3), so with the gate the same candidate is never certified
                v = cc.check(q, ', '.join(map(str, gold)), gate=False)
                self.assertEqual((v.status, v.unique), ('true', True), (q, v))
                self.assertFalse(cc.check(q, ', '.join(map(str, gold))).unique, (q, 'untrusted form certified'))
                part = cc.check(q, ', '.join(map(str, gold[:-1])))
                self.assertEqual((part.status, part.unique), ('true', False), (q, part))   # true, never certified complete
                wrong = max(gold) + 1
                w = cc.check(q, ', '.join(map(str, gold[:-1] + [wrong])))
                self.assertEqual(w.status, 'false', (q, w))
                self.assertNotEqual(p.subs(x, wrong), 0)

    def test_a_double_root_counts_once(self):
        q = 'Find all solutions to $x^3 - 5x^2 + 8x - 4 = 0$.'   # (x-1)(x-2)^2
        self.assertEqual(cc.check(q, '1, 2', gate=False).unique, True)   # the form's own certificate
        self.assertFalse(cc.check(q, '1, 2').unique)                       # `all / roots` is untrusted: the gate refuses

    def test_roots_of_an_expression(self):
        q = 'Find the roots of $(x - 3)^3 + (x -7)^3 = (2x - 10)^3.$'
        v = cc.check(q, '3, 5, 7', gate=False)   # the form's own certificate
        self.assertEqual((v.status, v.unique), ('true', True))
        self.assertEqual((cc.check(q, '3, 5, 7').status, cc.check(q, '3, 5, 7').unique), ('true', False))   # untrusted: gated
        self.assertEqual(cc.check(q, '3, 5, 6').status, 'false')

    def test_a_degree_two_equation_and_one_value_asked_is_not_unique(self):
        q = 'If $x^2 = 9$, what is $x$?'
        v = cc.check(q, '3')
        self.assertEqual((v.status, v.unique), ('true', False))


@unittest.skipIf(sp is None, 'sympy is the oracle')
class Inequality(unittest.TestCase):
    def test_generated_chains(self):
        for seed in (1, 2):
            rnd = random.Random(seed)
            for _ in range(ROUNDS):
                lo = Fraction(rnd.randint(1, 9), rnd.randint(2, 9))
                hi = lo + Fraction(rnd.randint(1, 9), rnd.randint(2, 9))
                c = rnd.randint(2, 9)
                q = f'What integer $x$ satisfies ${tex(lo)}<\\frac{{x}}{{{c}}}<{tex(hi)}$?'
                inside = [n for n in range(-50, 120) if lo < Fraction(n, c) < hi]
                outside = [n for n in range(-50, 120) if not lo < Fraction(n, c) < hi]
                for n in inside[:2]:
                    v = cc.check(q, str(n))
                    self.assertEqual((v.status, v.unique), ('true', False), (q, n, v))   # `integer` restricts: never unique
                for n in rnd.sample(outside, 3):
                    self.assertEqual(cc.check(q, str(n)).status, 'false', (q, n))


@unittest.skipIf(sp is None, 'sympy is the oracle')
class Identity(unittest.TestCase):
    def test_generated_monomial_quotients(self):
        r = sp.symbols('r')
        rnd = random.Random(7)
        for _ in range(ROUNDS):
            a, b, c = rnd.randint(1, 12), rnd.randint(1, 12), rnd.randint(1, 12)
            p, s, t = rnd.randint(1, 6), rnd.randint(1, 6), rnd.randint(1, 6)
            q = f'Simplify $\\frac{{({a}r^{p})({b}r^{s})}}{{{c}r^{t}}}$.'
            gold = sp.simplify(a * r ** p * b * r ** s / (c * r ** t))
            coeff, power = sp.Rational(a * b, c), p + s - t
            # the canonical spelling (round 3, H6b: `r^{1}` and a unit coefficient `1r` are not the simplified form, refused)
            rp = lambda k: 'r' if k == 1 else f'r^{{{k}}}'   # noqa: E731
            g = (tex(Fraction(int(coeff.p), int(coeff.q))) if coeff != 1 else '') + (rp(power) if power else '')
            g = g or '1'
            raw = (tex(Fraction(int(coeff.p), int(coeff.q))) if coeff != 1 else '') + (f'r^{{{power}}}' if power else '')
            raw = raw or '1'
            if power < 0:
                g = f'\\frac{{{coeff.p}}}{{{"" if coeff.q == 1 else coeff.q}{rp(-power)}}}'
                raw = f'\\frac{{{coeff.p}}}{{{coeff.q}r^{{{-power}}}}}'
            self.assertEqual(sp.simplify(gold - coeff * r ** power), 0)   # the oracle confirms the candidate built is the gold
            v = cc.check(q, g, gate=False)   # the form's own certificate (identity simplify is untrusted: H6b)
            self.assertEqual((v.status, v.unique), ('true', True), (q, g, gold, v))
            self.assertFalse(cc.check(q, g).unique, (q, g, 'untrusted form certified through the gate'))
            if raw != g:   # the old, non-canonical spelling (`3r^{1}`, `\frac{1}{1r^{2}}`): equal in value, never certified
                n = cc.check(q, raw, gate=False)
                self.assertEqual((n.status, n.unique), ('true', False), (q, raw, n))
            w = cc.check(q, g + ' + 1')
            self.assertEqual(w.status, 'false', (q, g, w))


class Fixed(unittest.TestCase):
    def test_generated_fixed_computations(self):
        rnd = random.Random(11)
        for _ in range(ROUNDS):
            a, b, c = rnd.randint(-999, 999), rnd.randint(2, 99), rnd.randint(-99, 99)
            q = f'What is {a}*{b} - {c}?'
            gold = a * b - c
            self.assertEqual(cc.check(q, f'\\boxed{{{gold}}}').status, 'true', q)
            for w in (gold + 1, gold - 10, -gold if gold else 7):
                self.assertEqual(cc.check(q, str(w)).status, 'false', (q, w))

    def test_a_decimal_rounded_or_cut_is_unknown_and_far_is_false(self):
        q = 'Divide -171 by 2221234.'
        self.assertEqual(cc.check(q, '-0.000077').status, 'unknown')
        self.assertEqual(cc.check(q, '-0.0000769842...').status, 'unknown')
        self.assertEqual(cc.check(q, '-0.0000769853').status, 'false')
        self.assertEqual(cc.check(q, '-\\frac{171}{2221234}').status, 'true')

    def test_the_integer_quotient_is_the_division_read_another_way(self):
        q = 'Divide -8 by -9378403.'
        self.assertEqual(cc.check(q, '0').status, 'unknown')
        self.assertEqual(cc.check('Divide 35276366 by 1159.', '30436').status, 'unknown')
        # the ceiling and the rounding of 30436.899...: unknown by the developer's ruling of 2026-11-26 (it was false before it)
        self.assertEqual(cc.check('Divide 35276366 by 1159.', '30437').status, 'unknown')
        self.assertEqual(cc.check('Divide 35276366 by 1159.', '30438').status, 'false')   # no integer reading of the value
        self.assertEqual(cc.check('What is 7*3 - 2?', '18').status, 'false')            # no division: one reading

    def test_a_mixed_number_has_two_readings(self):
        q = 'Divide 35276366 by 1159.'
        self.assertEqual(cc.check(q, '30436 \\frac{1042}{1159}').status, 'unknown')

    def test_a_surd(self):
        q = 'Simplify sqrt(12) + sqrt(3).'
        got = cc.read_question(q)
        if got.kind == 'fixed':
            self.assertEqual(cc.check(q, '3\\sqrt{3}').status, 'true')
            self.assertEqual(cc.check(q, '2\\sqrt{3}').status, 'false')

    def test_the_fact_never_states_the_value(self):
        q = 'What is 20*(-8)/(-60)*329?'
        # 877 (the integer quotient) and 878 (the ceiling and the rounding of 877.33...) are unknown, the latter by the developer's
        # ruling of 2026-11-26 (878 was this test's false value before it); 879 is no integer reading of the value
        v = cc.check(q, '879')
        self.assertEqual(v.status, 'false')
        line = cc.fact_line(v)
        self.assertNotIn('2632/3', line)
        self.assertIn('\\neq 879', line)
        self.assertEqual(cc.check(q, '877').status, 'unknown')
        self.assertEqual(cc.check(q, '878').status, 'unknown')


class Refusals(unittest.TestCase):
    def test_a_word_that_changes_what_is_asked(self):
        q = 'What is the sum of all values of $x$ such that $x^2 = 4$?'
        self.assertIsNone(cc.read_question(q).kind)
        self.assertEqual(cc.check(q, '0').status, 'unknown')   # never false for the gold of another question

    def test_an_asked_expression_is_not_the_unknown(self):
        q = 'If $3x + 2(1 + x) = 17$, what is the value of $6x + 5$?'
        self.assertEqual(cc.check(q, '23').status, 'unknown')

    def test_two_readings_of_the_candidate(self):
        q = 'Solve for $x$: $4x = 2$.'
        self.assertEqual(cc.check(q, '1/2x').status, 'unknown')

    def test_a_question_with_a_division_of_two_readings(self):
        self.assertEqual(cc.check('What is 6/2(1+2)?', '9').status, 'unknown')

    def test_functions_and_other_letters(self):
        for q in ('Let $f(x) = x - 3$. If $g(b) = -3$, what is $b$?', 'If $x + y = 10$, what is $x$?',
                  'Evaluate $\\log_264$.', 'If $\\sin x = 1$, what is $x$?'):
            self.assertEqual(cc.check(q, '0').status, 'unknown', q)

    def test_a_restricting_word_keeps_false(self):
        q = 'What is the positive value of $x$ such that $x^2 = 9$?'
        self.assertEqual(cc.check(q, '3').status, 'true')
        self.assertFalse(cc.check(q, '3').unique)
        self.assertEqual(cc.check(q, '4').status, 'false')


class Stated(unittest.TestCase):
    QR = cc.read_question('Solve for $x$: $2x + 3 = 7$.')

    def test_forms_read(self):
        for line, want in (('So the answer is 2.', '2'), ('Thus $x = 2$.', '2'), ('$x = 2$', '2'), ('\\boxed{2}', '2'),
                           ('The final answer is $\\frac{1}{2}$', '$\\frac{1}{2}$'), ('Therefore, x = -3/4', '-3/4')):
            got, why = cc.stated(line, self.QR)
            self.assertEqual(cc._clean_tex(got or ''), cc._clean_tex(want), (line, why))

    def test_then_after_a_hypothesis_on_the_line_before(self):
        self.assertIsNone(cc.stated('Then the answer is $-4$.', self.QR, before="Let's assume the question meant `1`.")[0])
        self.assertEqual(cc.stated('Then the answer is 2.', self.QR, before='We have 2x = 4.')[0], '2')

    def test_forms_refused(self):
        for line in ('Is the answer 2?', 'If x = 2, then 2x + 3 = 7.', 'Maybe the answer is 2.', 'x = 2 or x = 3',
                     'The answer is about 2.', 'Not x = 2.', 'We need x = 2 so that it works', 'Let me check x = 2.',
                     'Wait, the answer is 3.', 'So y = 2.', 'x = 2a', 'In that case, the answer is 0.'):
            got, why = cc.stated(line, self.QR)
            self.assertIsNone(got, (line, got))
            self.assertTrue(why)


class Sentence(unittest.TestCase):
    def test_one_constant_no_value_no_method(self):
        s = cc.WRONG_PATH_SENTENCE
        self.assertFalse(re.search(r'\d', s))
        for word in ('factor', 'substitut', 'divide', 'multiply', 'quadratic', 'formula', 'try '):
            self.assertNotIn(word, s.lower())


if __name__ == '__main__':
    unittest.main()
