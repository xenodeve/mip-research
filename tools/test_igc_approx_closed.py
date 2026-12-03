"""The decimal of a closed irrational expression after `\\approx` (plan M1, W2: tools/igc/approx_put.closed_found, exactexpr.closed_interval).

Generated cases against an oracle that is not the reader: Python's `decimal` at 60 digits (its sqrt, ln, exp and log10 are correctly
rounded) and, for pi and trig, mpmath at 60 digits where it is installed (it comes with sympy, which the backend's simulators use).
Each case is a template filled from a fixed seed, not a row of any set; the near misses that must stay refused are listed by the rule
that refuses them. python -m unittest tools.test_igc_approx_closed"""
import random
import sys
import unittest
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.igc.approx_put import approx_found  # noqa: E402

try:
    import mpmath
except ImportError:   # pragma: no cover
    mpmath = None


def ten(d):
    """A Decimal rounded to 10 significant digits, half to even."""
    with localcontext() as c:
        c.prec = 10
        c.rounding = ROUND_HALF_EVEN
        return +d


def read(before):
    got = approx_found(before)
    return None if got is None else got[1]


def as_decimal(spelled):
    if '\\times' in spelled:
        m, e = spelled.split(' \\times 10^')
        return Decimal(m) * Decimal(10) ** int(e.strip('{}'))
    return Decimal(spelled)


def near_edge(d):
    """The oracle's value lies within 10^-40 of its own rounding edge: no reader can be asked for those digits."""
    with localcontext() as c:
        c.prec = 60
        scaled = abs(d).scaleb(-d.adjusted() + 9)   # 10 digits before the point
        frac = scaled - scaled.to_integral_value(rounding='ROUND_FLOOR')
        return abs(frac - Decimal('0.5')) < Decimal(10) ** -40


class Oracle(unittest.TestCase):
    def check(self, cases):
        for latex, want in cases:
            with self.subTest(latex=latex):
                got = read('So $' + latex + ' ')
                if near_edge(want):
                    self.assertIsNone(got)
                    continue
                self.assertIsNotNone(got, latex)
                self.assertEqual(as_decimal(got), ten(want), latex)

    def test_roots_logs_exp_against_decimal(self):
        rnd = random.Random(20261125)
        cases = []
        with localcontext() as c:
            c.prec = 60
            for _ in range(60):
                a, b, n = rnd.randint(1, 40), rnd.randint(2, 9999), rnd.randint(2, 999)
                if int(Decimal(b).sqrt()) ** 2 == b:
                    b += 1
                cases.append((rf'{a}\sqrt{{{b}}} - {n}', a * Decimal(b).sqrt() - n))
                cases.append((rf'\frac{{{n} + \sqrt{{{b}}}}}{{{a}}}', (n + Decimal(b).sqrt()) / a))
                q = Decimal(rnd.randint(1, 99999)) / 1000
                cases.append((rf'\ln({q})', q.ln()))
                cases.append((rf'\log_{{10}} {n}', Decimal(n).log10()))
                cases.append((rf'\log_2 {n}', Decimal(n).ln() / Decimal(2).ln()))
                cases.append((rf'e^{{{q}}}', q.exp()))
                cases.append((rf'e^{{-{q}}}', (-q).exp()))
                cases.append((rf'{n}^{{{q}}}', (q * Decimal(n).ln()).exp()))
                k = rnd.randint(3, 7)
                cases.append((rf'\sqrt[{k}]{{{n}}}', (Decimal(n).ln() / k).exp()))
                cases.append((rf'1/\ln({n})', 1 / Decimal(n).ln()))
        self.check(cases)

    @unittest.skipIf(mpmath is None, 'mpmath is not installed')
    def test_pi_and_trig_against_mpmath(self):
        mpmath.mp.dps = 60
        rnd = random.Random(1125)
        cases = []

        def dec(x):
            return Decimal(mpmath.nstr(x, 55, strip_zeros=False))
        for _ in range(60):
            q = Fraction(rnd.randint(-99999, 99999), 10 ** rnd.randint(1, 4))
            qm = mpmath.mpf(q.numerator) / q.denominator
            d = Fraction(rnd.randint(1, 3599), 10)   # degrees, with a decimal
            dm = mpmath.mpf(d.numerator) / d.denominator * mpmath.pi / 180
            qs = str(float(q)) if q.denominator != 1 else str(q.numerator)
            ds = str(float(d))
            r, s = rnd.randint(1, 30), rnd.randint(2, 13)
            cases += [(rf'\sin({qs})', dec(mpmath.sin(qm))), (rf'\cos({qs})', dec(mpmath.cos(qm))), (rf'\tan({qs})', dec(mpmath.tan(qm))),
                      (rf'\sin {ds}^\circ', dec(mpmath.sin(dm))), (rf'\cos({ds}^\circ)', dec(mpmath.cos(dm))),
                      (rf'\pi \cdot {r}^2', dec(mpmath.pi * r * r)), (rf'\frac{{{r}\pi}}{{{s}}}', dec(r * mpmath.pi / s)),
                      (rf'\sin(\frac{{{r}\pi}}{{{s * 7}}})', dec(mpmath.sin(r * mpmath.pi / (s * 7)))),
                      (rf'\pi - {qs}', dec(mpmath.pi - qm)), (rf'\sec({qs})', dec(mpmath.sec(qm))), (rf'\cot({qs})', dec(mpmath.cot(qm))),
                      (rf'\sin^2({qs}) + \sqrt{{{s}}}', dec(mpmath.sin(qm) ** 2 + mpmath.sqrt(s)))]
        self.check(cases)

    def test_forms(self):
        self.assertEqual(read('$\\pi '), '3.141592654')
        self.assertEqual(read('so $3 - 2\\sqrt{2} '), '0.1715728753')
        self.assertEqual(read('$e^{30} '), '1.068647458 \\times 10^{13}')
        self.assertEqual(read('$\\sqrt{2} \\cdot 10^{-7} '), '1.414213562 \\times 10^{-7}')
        self.assertEqual(read('$\\sqrt{2.25} + \\sqrt{2} '), '2.914213562')
        self.assertEqual(read('$\\binom{10}{3} '), '120')                  # a rational value: as approx_spelled spells it
        self.assertEqual(read('$\\sin^2(1) + \\cos^2(1) '), '1.000000000')  # irrational parts: all ten digits written
        self.assertEqual(read('$\\mathrm{e}^2 '), '7.389056099')
        self.assertEqual(read('$\\exp(2) '), '7.389056099')
        self.assertEqual(read('$\\text{ln}(2) '), '0.6931471806')

    def test_digits_settle_or_nothing(self):
        # 1.0000000005 + 3e-40: the 96-bit interval straddles the edge, 192 bits settle it
        self.assertEqual(read('$1.0000000005 + \\pi \\cdot 10^{-40} '), '1.000000001')
        # 1e-512 above the edge: past every scale tried, so no digit is guessed
        tiny = ' \\cdot '.join(['10^{-64}'] * 8)
        self.assertIsNone(read('$1.0000000005 + \\pi \\cdot ' + tiny + ' '))


class Refused(unittest.TestCase):
    def test_near_misses(self):
        for before in (
                '$\\tan^{-1}(2) ',                       # inverse or reciprocal
                '$\\sin^{-1}(0.5) ',
                '$\\arctan(2) ',                         # radians or degrees
                '$\\log(1.01) ',                         # base 10 or e
                '$\\lg 8 ',                              # base 10 or 2
                'The angle is 30 degrees. $\\sin(2.8) ',  # a bare angle in a text that works in degrees
                'with $x = 40^\\circ$ we get $\\cos(2) ',
                '$\\sin(\\pi/7 + 30^\\circ) ',           # pi and a degree sign in one angle
                '$30^\\circ + \\sqrt{2} ',              # a degree sign outside an angle
                '$\\sqrt{-2} ', '$\\ln(-1) ', '$\\ln 0 ', '$\\log_1 5 ',
                '$x\\sqrt{2} ', '$\\sqrt{2} x ', '$2\\pi r ', '$\\sin(2x) ',
                'Let $e = 3$. Then $e^2 ',                # e named as a number of the text
                'the eccentricity is $e$, so $e^{0.5} ',
                'for the edges $a, b, c, d, e$: $e^{2} ',
                '$\\exp^2 3 ',
                '$(-2)^{\\sqrt{2}} ', '$(-8)^{0.5} ',
                # within 1e-512 of a turning point of sin: no scale tried separates them, so refused, not guessed
                '$\\sin(\\pi/2 + ' + ' \\cdot '.join(['10^{-64}'] * 8) + ') ',
        ):
            with self.subTest(before=before):
                self.assertIsNone(approx_found(before))
        # pi/2 is no turning point of cos: -sin(1e-80), every digit proven
        self.assertEqual(approx_found('$\\cos(\\pi/2 + 10^{-80}) ')[1], '-1.000000000 \\times 10^{-80}')

    def test_tails_are_not_values(self):
        self.assertIsNone(approx_found('$2\\tan^{-1}(x) + \\pi '))
        self.assertIsNone(approx_found('$y + \\sqrt{3} '))
        self.assertEqual(approx_found('$\\cot^{-1}(-0.17) \\approx \\pi - 1.4 '), ('\\pi - 1.4', '1.741592654'))


if __name__ == '__main__':
    unittest.main()
