"""Tests of the ambiguity grammar (master plan C8): every reading the notation allows, and its exact value."""
import unittest
from fractions import Fraction

from tools.igc import ambiguity as A


def vals(text):
    return [A.show(v) for v in A.analyse(text).values]


class OneReading(unittest.TestCase):
    """Notation with one reading: one value, the standard one."""

    def check(self, text, value):
        an = A.analyse(text)
        self.assertEqual(an.status, 'one', (text, an))
        self.assertEqual(A.show(an.value), value, text)

    def test_arithmetic(self):
        self.check('2+3*4', '14')
        self.check('2 + 3 \\times 4 - 6 \\div 3', '12')
        self.check('(1+2)(3+4)', '21')
        self.check('-572(1764)', '-1009008')
        self.check('3! 1!', '6')
        self.check('4!/3!1!', '4')          # the two readings agree: (4!/3!) 1! = 4!/(3! 1!)
        self.check('0/4 \\times 10^2', '0')  # the two readings agree
        self.check('2^{10}+1', '1025')
        self.check('2^{-3}\\cdot 4', '1/2')
        self.check('\\frac{10!}{8!}', '90')
        self.check('15\\% \\times 80', '12')
        self.check('1\\,000 + 1', '1001')
        self.check('|3-8|', '5')
        self.check('\\binom{10}{3}', '120')
        self.check('\\frac12 + \\frac1{23}', '25/46')
        self.check('(3 \\times 10^{4})(2 \\times 10^{3})', '60000000')
        self.check('1, 2', '(1, 2)')

    def test_exact_values(self):
        self.check('\\sqrt{72}', '6*2^(1/2)')
        self.check('\\sqrt{12} \\cdot \\sqrt{3}', '6')
        self.check('\\frac{1}{2-\\sqrt3}', '3^(1/2) + 2')
        self.check('8^{2/3}', '4')
        self.check('\\pi \\cdot 5^2', '25*pi')
        self.check('\\sin 30^\\circ', '1/2')
        self.check('\\cos(\\pi/3)', '1/2')
        self.check('\\tan 45^\\circ', '1')
        self.check('\\log_2 32', '5')
        self.check('\\log_{8} \\frac{1}{4}', '-2/3')
        self.check('\\ln 1', '0')
        self.check('\\gcd(84, 126)', '42')

    def test_symbols(self):
        self.check('x^2+2x+x^2', '2*x + 2*x^2')
        self.check('C(7, 3)', '35')
        self.check('P(10, 4)', '5040')
        self.check('2\\pi r', '2*pi*r')

    def test_values_are_exact(self):
        two = A.analyse('\\sqrt{2}').value
        self.assertEqual(A.analyse('\\frac{2}{\\sqrt{2}}').value, two)
        self.assertIs(A.same(two, A.Num.of(Fraction(14142135623730951, 10 ** 16))), False)


class TwoReadings(unittest.TestCase):
    """Notation with two readings that no convention settles: two values, the fork named."""

    def check(self, text, values, fork, disputed=True):
        an = A.analyse(text)
        self.assertEqual(an.status, 'many', (text, an))
        self.assertEqual(sorted(A.show(v) for v in an.values), sorted(values), text)
        self.assertIn(fork, an.patterns, text)
        self.assertEqual(an.disputed, disputed, text)
        self.assertTrue(A.ambiguous(text))

    def test_division_then_product(self):
        self.check('6/2(1+2)', ['9', '1'], 'product with no sign after a division')
        self.check('1/2x', ['1/2*x', '1/2*x^-1'], 'product with no sign after a division')
        self.check('6 \\div 2(1+2)', ['9', '1'], 'product with no sign after a division')

    def test_scientific_after_division(self):
        self.check('8/4 * 10^2', ['200', '1/50'], 'scientific number after a division')
        self.check('8/4 \\times 10^{2}', ['200', '1/50'], 'scientific number after a division')

    def test_factorial_after_power(self):
        self.check('2^2!', ['4', '24'], 'factorial after a power')
        self.check('2^3!', ['64', '40320'], 'factorial after a power')
        an = A.analyse(r'\sin 30^\circ^2')
        self.assertEqual(an.status, 'many')
        self.assertIn('power after a degree sign', an.patterns)
        self.assertIn('1/4', [A.show(v) for v in an.values])
        self.assertIn('0', [A.show(v) for v in an.values])
        self.check('2^{2}%', ['1/25', '2^(1/50)'], 'percent after a power')

    def test_function_name_or_product(self):
        self.check('\\pi(20)', ['20*pi', '8'], '\\pi before a bracket')
        self.check('f(3)', ['3*f', '[ufn]'], 'letter before a bracket')

    def test_bracketed_fraction(self):
        self.check('\\left(\\frac{3}{5}\\right)', ['3/5', '-1'], 'bracketed fraction alone: Legendre/Jacobi symbol')
        self.check('\\left(\\frac{2}{7}\\right)', ['2/7', '1'], 'bracketed fraction alone: Legendre/Jacobi symbol')

    def test_mixed_number(self):
        for t in ('2 \\frac{1}{2}', '2\\frac12', '2 1/2'):
            self.check(t, ['1', '5/2'], 'mixed number or a product')

    def test_absolute_bars(self):
        self.check('|2|-3|4|', ['-10', '24'], 'absolute value bars')


class Conventions(unittest.TestCase):
    """Two readings that a convention settles: listed for the developer, enumerated here, the primary reading first."""

    def check(self, text, primary, other, fork):
        an = A.analyse(text)
        self.assertEqual(an.status, 'many', (text, an))
        self.assertEqual(A.show(an.values[0]), primary, text)
        self.assertIn(other, [A.show(v) for v in an.values], text)
        self.assertIn(fork, an.patterns, text)
        self.assertFalse(an.disputed, text)

    def test_conventions(self):
        self.check('-3^2', '-9', '9', 'minus before a power')
        self.check('2^3^2', '512', '64', 'power tower')
        self.check('3!!', '3', '720', 'double factorial')
        self.check('1/2%', '50', '1/200', 'percent after a division')
        self.check('3%^2', '9/10000', '9/100', 'percent before a power')
        self.check('7 \\bmod 3 \\times 2', '2', '1', 'mod binding')
        self.check('7 + 3 \\bmod 4', '10', '2', 'mod binding')
        self.check('7 % 3', '21/100', '1', 'percent sign between two numbers')
        self.check('2e-3', '1/500', '2*e + -3', 'e notation')
        self.check('1,234', '1234', '617/500', 'comma between digits')
        self.check('1 000', '0', '1000', 'space between digit groups')
        self.check('2·5', '10', '5/2', 'middle dot between digits')
        self.check('2 x 3', '6', '6*x', 'x between two numbers')
        self.check('0.333...', '[cut]', '1/3', 'decimal followed by dots')
        self.check('\\sqrt 12', '2', '2*3^(1/2)', '\\sqrt without braces')
        self.check('\\frac123', '3/2', '1/23', '\\frac without braces')
        self.check('$2^10$', '1024', '0', 'exponent without braces')
        self.check('2^3(4)', '32', '4096', 'exponent over a product with no sign')
        self.check('\\sin 2\\pi', '0', 'pi*[sin]', 'function argument without brackets')
        self.check('\\sin(30)', '[sin]', '1/2', 'angle unit when none is written')
        self.check('\\arcsin(1/2)', '1/6*pi', '30', 'angle unit when none is written')
        self.check('\\sin^{-1}(1/2)', '1/6*pi', '[sin]^-1', 'trig function to the power -1')
        self.check('\\log 100', '2', '2*[ln] + 2*[ln]', 'log without a base')
        self.check('1/2/3', '1/6', '3/2', 'two slashes')
        self.check('(3/5)', '3/5', '-1', 'plain bracketed fraction alone: symbol')

    def test_every_fork_is_declared(self):
        for tag, (options, cls, example) in A.READINGS.items():
            self.assertIn(cls, ('two readings', 'convention'), tag)
            self.assertGreaterEqual(len(options), 2, tag)


class Outside(unittest.TestCase):
    def test_outside(self):
        for t in ('\\operatorname{lcm}(4,6)', '3 \\pm 2', 'a \\leq b', ''):
            self.assertEqual(A.analyse(t).status, 'outside', t)

    def test_no_reading_divides_by_zero(self):
        self.assertEqual(A.analyse('1/0').status, 'outside')


class Differential(unittest.TestCase):
    """The generator and the classes of the differential run (tools/igc/ambiguity_diff.py)."""

    def test_generator_is_fixed(self):
        from tools.igc import ambiguity_diff as D
        a, b = D.systematic(), D.systematic()
        self.assertEqual(a, b)
        self.assertEqual(len({e for e, _ in a}), len(a))
        self.assertEqual(D.random_set(50, 7), D.random_set(50, 7))

    def test_classes(self):
        from tools.igc import ambiguity_diff as D
        readers = D._readers()
        cache = {}
        _, res = D.classify('6/2(1+2)', readers, cache)
        self.assertEqual(res['mathexpr'][0], 'refused, two')
        _, res = D.classify('2+3*4', readers, cache)
        self.assertEqual({r: c for r, (c, _, _) in res.items()}, {r: 'fine' for r in readers})
        _, res = D.classify('-3^2', readers, cache)
        self.assertEqual(res['mathexpr'][0], 'two readings')
        self.assertEqual(res['mathexpr'][2]['which'], [0])

    def test_run_resumes_from_its_progress_file(self):
        import os, tempfile
        from tools.igc import ambiguity_diff as D
        readers = D._readers()
        exprs = [('6/2(1+2)', 's'), ('2+3*4', 's'), ('-3^2', 's')]
        with tempfile.TemporaryDirectory() as d:
            prog = os.path.join(d, 'p.jsonl')
            first = D.run(exprs[:2], readers, prog)   # a run stopped after two
            self.assertEqual(sum(first['grammar'].values()), 2)
            whole = D.run(exprs, readers, prog)
            with open(prog, encoding='utf-8') as f:
                self.assertEqual(len(f.read().splitlines()), 3)   # the first two were not classified again
            self.assertEqual(whole['tally'], D.run(exprs, readers)['tally'])


if __name__ == '__main__':
    unittest.main()
