"""Notations of operations already computed (plan M2, W3): brace-less `\\frac12`, `{n \\choose k}`, `\\ln e^k` and `e^{\\ln a}`, a function's
name set as text (`\\text{lcm}`, `\\mathrm{sin}`, `\\operatorname{gcd}`), and the aligned chain `a &= b \\\\ &= c`. Each from the notation's
definition; the oracle is Python (`Fraction`, `math.comb`, `math.gcd`, `math.lcm`), never the reader. Cases are templates filled from a
fixed seed, and the near misses are listed with the rule that refuses them. python -m unittest tools.test_igc_notation_gaps"""
import math
import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.igc import exactexpr as x  # noqa: E402
from tools.igc import mathexpr as m  # noqa: E402
from tools.igc import unified_detect as ud  # noqa: E402

RND = random.Random(325)


def exact(text, euler=False):
    v = x.evaluate(text, euler=euler)
    return None if v is None else v.rational()


class BracelessFrac(unittest.TestCase):
    """LaTeX: an argument with no braces is one token, and a digit is one token: `\\frac12` = 1/2, `\\frac1{12}` = 1/12, `\\frac 3 4`."""

    def test_generated(self):
        for _ in range(200):
            a, b, c, d = (RND.randint(0, 9) for _ in range(4))
            b, d = b or 7, d or 3
            for text, want in ((rf'\frac{a}{b}', Fraction(a, b)), (rf'\dfrac {a} {b}', Fraction(a, b)),
                               (rf'\frac{a}{{{b}{d}}}', Fraction(a, 10 * b + d)), (rf'\tfrac{{{c}{a}}}{b}', Fraction(10 * c + a, b)),
                               (rf'\frac{a}{b} + \frac{c}{d}', Fraction(a, b) + Fraction(c, d)),
                               (rf'\frac{a}{b} \cdot \frac{c}{d}', Fraction(a, b) * Fraction(c, d))):
                with self.subTest(text=text):
                    self.assertEqual(m.evaluate(text), want)
                    self.assertEqual(exact(text), want)

    def test_near_misses(self):
        for text in (r'\frac123',      # (1/2)3: a number after a fraction with no sign
                     r'\frac12.5',     # (1/2).5
                     r'2\frac12',      # a mixed number: 2 1/2 or 2 x 1/2
                     r'\frac1', r'\frac{1}23', r'\frac12x'):
            with self.subTest(text=text):
                self.assertIsNone(m.evaluate(text))
                self.assertIsNone(exact(text))
        self.assertEqual(m.expression_before(r'so $\frac12 \cdot \frac12'), (r'\frac12 \cdot \frac12', Fraction(1, 4)))


class Choose(unittest.TestCase):
    """TeX's `\\choose` is an infix binomial over the whole brace group it stands in."""

    def test_generated(self):
        for _ in range(200):
            n, k = RND.randint(0, 60), RND.randint(0, 60)
            want = math.comb(n, k)
            for text, w in ((rf'{{{n} \choose {k}}}', want), (rf'{{{n}\choose{k}}}', want), (rf'2 \cdot {{{n} \choose {k}}}', 2 * want),
                            (rf'{{{n} \choose {k}}} + 1', want + 1)):
                with self.subTest(text=text):
                    self.assertEqual(m.evaluate(text), w)
                    self.assertEqual(exact(text), w)
            a = RND.randint(1, 9)
            self.assertEqual(exact(rf'{{{n} + {a} \choose {k}}}'), math.comb(n + a, k))   # the whole group above the bar

    def test_near_misses(self):
        for text in (r'10 \choose 3',     # no group: in TeX it takes the whole formula
                     r'(10 \choose 3)', r'\left(10 \choose 3\right)', r'{10 \choose 3.5}', r'{-1 \choose 3}', r'{n \choose 3}'):
            with self.subTest(text=text):
                self.assertIsNone(m.evaluate(text))
                self.assertIsNone(exact(text))

    def test_the_bridge_reads_it_alone(self):
        self.assertEqual(ud.expression_before_exact(r'so ${10 \choose 3} '), (r'{10 \choose 3}', Fraction(120)))


class LogOfPower(unittest.TestCase):
    """`\\ln` is the log base e: `\\ln e^k` = k and `e^{\\ln a}` = a (a > 0), where the text names no e of its own."""

    def test_generated(self):
        for _ in range(100):
            k = Fraction(RND.randint(-50, 50), RND.randint(1, 9))
            a = Fraction(RND.randint(1, 999), RND.randint(1, 9))
            ks = f'{{{k.numerator}/{k.denominator}}}' if k.denominator != 1 else f'{{{k.numerator}}}'
            asp = f'{a.numerator}/{a.denominator}' if a.denominator != 1 else str(a.numerator)
            for text, want in ((rf'\ln e^{ks}', k), (rf'\ln(e^{ks})', k), (rf'e^{{\ln ({asp})}}', a), (rf'\exp(\ln({asp}))', a),
                               (rf'\ln \mathrm{{e}}^{ks}', k)):
                with self.subTest(text=text):
                    self.assertEqual(exact(text, euler=True), want)
        self.assertEqual(exact(r'\ln e', euler=True), 1)
        self.assertEqual(x.spell(x.evaluate(r'\ln e^{\sqrt{2}}', euler=True)), r'\sqrt{2}')

    def test_near_misses(self):
        self.assertIsNone(exact(r'\ln e^3'))                  # e may be a symbol of the text: euler=False
        self.assertIsNone(exact(r'e^{\ln(-2)}', euler=True))  # no log of a negative
        self.assertIsNone(exact(r'\log e^3', euler=True))     # \log: base 10 or e
        self.assertIsNone(exact(r'e^2', euler=True))          # e itself has no exact value
        self.assertFalse(x.euler_free('Let $e = 3$.'))
        self.assertFalse(x.euler_free('the eccentricity e'))
        self.assertFalse(x.euler_free('vertices $a, b, c, d, e$'))
        self.assertFalse(x.euler_free('the basis $e_1, e_2$'))
        self.assertTrue(x.euler_free('so the growth is $e^{0.3}$ per year'))
        self.assertEqual(ud.evaluate_exact(r'\ln e^3', 'we take logs '), 3)
        self.assertIsNone(ud.evaluate_exact(r'\ln e^3', 'Let $e = 5$. '))


class NamedAsText(unittest.TestCase):
    """A function's name set as text (`\\text{}`, `\\mathrm{}`, `\\operatorname{}`) is the function."""

    def test_generated(self):
        for _ in range(100):
            a, b = RND.randint(1, 500), RND.randint(1, 500)
            for wrap in (r'\text', r'\mathrm', r'\operatorname', r'\textrm'):
                with self.subTest(wrap=wrap, a=a, b=b):
                    self.assertEqual(ud.evaluate_exact(rf'{wrap}{{lcm}}({a}, {b})'), math.lcm(a, b))
                    self.assertEqual(ud.evaluate_exact(rf"{wrap}{{gcd}}({a}, {b})"), math.gcd(a, b))
        for wrap in (r'\text', r'\mathrm', r'\operatorname'):
            self.assertEqual(exact(rf'{wrap}{{sin}} 30^\circ'), Fraction(1, 2))
            self.assertEqual(exact(rf'{wrap}{{log}}_2 32'), 5)
            self.assertEqual(exact(rf'{wrap}{{cos}}(60^\circ) + 1'), Fraction(3, 2))

    def test_near_misses(self):
        self.assertIsNone(ud.evaluate_exact(r'\text{area}(5)'))       # a word that names no function
        self.assertIsNone(ud.evaluate_exact(r'\text{lcm}(4)'))         # lcm of one number
        self.assertIsNone(exact(r'\text{sin} 30'))                     # an angle with no unit
        self.assertIsNone(m.expression_before(r'$\text{lcm}(4) \cdot 3'))   # the start after the name is its argument, no value


ALIGN = '\\begin{align*}\n'


class AlignedChain(unittest.TestCase):
    """`a &= b \\\\ &= c` is a = b = c: at the `=` of a row that holds only `&`, the left side is the previous row's right side."""

    def test_generated(self):
        for _ in range(150):
            a, b, c = (Fraction(RND.randint(-99, 99), RND.randint(1, 12)) for _ in range(3))
            sp = [f'\\frac{{{v.numerator}}}{{{v.denominator}}}' if v.denominator != 1 else str(v.numerator) for v in (a, b, c)]
            rhs = f'{sp[0]} + {sp[1]} \\cdot {sp[2]}'.replace('+ -', '- ')
            want = a + b * c
            for text in (ALIGN + f'x &= {rhs} \\\\\n&', ALIGN + f'x &= {rhs} \\\\ &', ALIGN + f'  &= {rhs} \\\\\n  &',
                         '\\begin{equation}\\begin{aligned}\n' + f'x &= {rhs} \\\\\n&', '\\begin{eqnarray}\n' + f'x &=& {rhs} \\\\\n&'):
                with self.subTest(text=text):
                    got = m.expression_before(text)
                    self.assertIsNotNone(got)
                    self.assertEqual(got[1], want)
                    self.assertEqual(ud.expression_before_exact(text)[0], rhs)
        got = ud.expression_before_exact(ALIGN + 'x &= \\sqrt{8} + \\sqrt{2} \\\\\n&')
        self.assertEqual(got, ('\\sqrt{8} + \\sqrt{2}', '3\\sqrt{2}'))

    def test_near_misses(self):
        for text in (
                '\\begin{cases}\nx &= 2 \\cdot 3 + 1 \\\\\n&',              # each row of cases is its own condition
                '\\begin{align*}\\begin{cases}\nx &= 2 + 3 \\\\\n&',
                '\\begin{array}{cc}\nx &= 2 \\cdot 3 + 1 \\\\\n&',          # & separates cells
                '\\begin{pmatrix}\n1 &= 2 + 3 \\\\\n&',
                ALIGN + 'x &= 2 \\cdot y + 1 \\\\\n&',                         # a free symbol
                ALIGN + 'x &= 7 \\\\\n&',                                      # a row that only restates a number
                ALIGN + 'x &\\approx 2 \\cdot 3 + 1 \\\\\n&',                  # the chain was approximate
                ALIGN + 'x &\\le 2 \\cdot 3 + 1 \\\\\n&',
                ALIGN + 'x &= 2 \\cdot 3 + 1 \\quad \\text{(by A)} \\\\\n&',   # an annotation in the row
                ALIGN + 'x &= 2 \\cdot 3 + 1 && (1) \\\\\n&',
                ALIGN + 'x &= 2 \\cdot 3 + 1 = 7 \\\\\n&',                     # two relations in the row
                ALIGN + 'x &= 2 \\cdot 3 \\\\\n+ 1 &',                         # the row holds more than `&`
                ALIGN + 'x &= 2 \\cdot 3 + 1\n&',                              # no row end
                ALIGN + 'x &= 2 \\cdot 3 + 1 \\\\\n\\end{align*}\n&',           # the environment is closed
                'x &= 2 \\cdot 3 + 1 \\\\\n&',                                 # no environment
                ALIGN + 'x &= 2 \\\\\n \\cdot 3 \\\\\n&',                         # the previous row is no link of the chain
        ):
            with self.subTest(text=text):
                self.assertIsNone(m.expression_before(text))
                self.assertIsNone(ud.expression_before_exact(text))

    def test_a_line_with_an_ampersand_elsewhere_is_unchanged(self):
        self.assertEqual(m.expression_before('R&D: 5 \\times 3 '), ('5 \\times 3', 15))


class InverseTrig(unittest.TestCase):
    def test_a_negative_power_of_trig_is_refused(self):
        # `\cos^{-1}(0)` is arccos 0 = pi/2 by the convention for inverse functions; read as a power it put 1
        for text in (r'\cos^{-1}(0)', r'\cos^{-1} 0', r'\tan^{-1}(1)', r'\sin^{-2}(30^\circ)'):
            with self.subTest(text=text):
                self.assertIsNone(x.evaluate(text))
                self.assertIsNone(x.evaluate(text, degrees=True))
        self.assertEqual(x.evaluate(r'\sin^2 30^\circ').rational(), Fraction(1, 4))


if __name__ == '__main__':
    unittest.main()
