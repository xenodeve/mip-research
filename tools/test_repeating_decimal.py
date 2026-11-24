"""Tests for tools/igc/repeating_decimal.py (master plan I2): the expansion of p/q, its notations, its digits as they are written."""
import unittest
from fractions import Fraction

from tools.igc import repeating_decimal as rd


class Expansion(unittest.TestCase):
    def test_parts(self):
        self.assertEqual(rd.expand(1, 6), rd.Expansion('', 0, '1', '6'))
        self.assertEqual(rd.expand(22, 7), rd.Expansion('', 3, '', '142857'))
        self.assertEqual(rd.expand(-5, 12), rd.Expansion('-', 0, '41', '6'))
        self.assertEqual(rd.expand(1, 8), rd.Expansion('', 0, '125', ''))

    def test_against_the_mathbackend(self):
        from tools.igc.mathbackend import run
        for q in range(1, 300):
            for p in (1, q - 1, 7 * q + 3):
                e = rd.expand(p, q)
                self.assertEqual((e.whole, e.pre, e.rep), run('numbers.repeating_decimal', Fraction(p, q)), (p, q))

    def test_notations(self):
        self.assertEqual(rd.notations(1, 6), {'overline': r'0.1\overline{6}', 'parens': '0.1(6)', 'dot': r'0.1\dot{6}',
                                              'dots': '0.1666...'})
        self.assertEqual(rd.notations(1, 7)['dot'], r'0.\dot{1}4285\dot{7}')
        self.assertEqual(rd.notations(1, 8), {'decimal': '0.125'})

    def test_the_bound(self):
        self.assertIsNotNone(rd.notations(1, 61))      # period 60
        self.assertIsNone(rd.notations(1, 97))         # period 96
        self.assertEqual(len(rd.expand(1, 61).rep), rd.MAX_PERIOD)


class Continuation(unittest.TestCase):
    def test_digits_to_come_and_where_the_repetend_closes(self):
        self.assertEqual(rd.continuation(1, 7, '1428'), rd.Continuation(True, None, '57', 6))
        self.assertEqual(rd.continuation(1, 7, '142857'), rd.Continuation(True, None, '142857', 12))
        self.assertEqual(rd.continuation(1, 6, '1'), rd.Continuation(True, None, '6', 2))

    def test_a_digit_off(self):
        self.assertEqual(rd.continuation(1, 7, '1429'), rd.Continuation(False, 3, None, None))

    def test_at_end(self):
        r = rd.at_end('so 1/7 = 0.1428')
        self.assertEqual((r.next_digits, r.closes_at), ('57', 6))
        self.assertFalse(rd.at_end('so 1/7 = 0.1438').agrees)
        self.assertIsNone(rd.at_end('so 2 + 1/7 = 0.14'))           # 1/7 is part of a longer expression
        self.assertIsNone(rd.at_end('so 1/97 = 0.0103').next_digits)  # past the bound


class ReadLine(unittest.TestCase):
    def test_notations_judged(self):
        for line, agrees in ((r'$1/3 = 0.\overline{3}$', True), (r'$\frac{1}{6} = 0.1(6)$', True), (r'$1/7 = 0.\dot{1}4285\dot{7}$', True),
                             ('So 5/13 = 0.384615384615...', True), (r'$5/13 = 0.3846...$', True), (r'$5/13 = 0.3847...$', False),
                             ('1/7 = 0.1429', True), (r'$1/3 = 0.\overline{6}$', False), ('1/8 = 0.125', True), ('1/8 = 0.15', False)):
            got = rd.read_line(line)
            self.assertEqual(len(got), 1, line)
            self.assertEqual(got[0].agrees, agrees, line)

    def test_part_of_a_longer_expression_is_not_read(self):
        for line in (r'$0.7 / (-1/185) = -129.5$', r'$1/2 - 2/2 = -0.5$', r'$2777112 / 5934 \approx 2.77 / 0.59$'):
            self.assertEqual(rd.read_line(line), [], line)

    def test_an_operation_word_before_or_a_percent_after(self):
        # the review of 2026-11-25: a word that operates on p/q made it a longer expression, read as p/q alone (2/9 steered as 1/9's
        # digits); a percent after the decimal is no decimal of p/q
        for line in ('Then 2 x 1/4 = 0.5', 'Half of 3/4 = 0.375', '1 minus 1/4 = 0.75', 'So 1/8 = 12.5%', r'$1/3 = 33.33...\%$'):
            self.assertEqual(rd.read_line(line), [], line)
        for text in ('Then 2 x 1/9 = 0.', 'Then 3 times 1/7 = 0.', 'So 2 X 1/9 = 0.2'):
            self.assertIsNone(rd.at_end(text), text)
        self.assertEqual(rd.at_end('So 1/7 = 0.').next_digits, '142857')   # a plain word is still fine


class Generated(unittest.TestCase):
    def test_generated_cases(self):
        from tools.igc.reader_cases import run
        reach, fails = run(seed=13, n=250)
        self.assertTrue(any(k[0].startswith('decimal') for k in reach))
        self.assertEqual([f for f in fails if f[0].startswith('decimal')], [])


if __name__ == '__main__':
    unittest.main()
