"""Tests for tools/igc/algorithm_track.py (master plan S6, L5): Euclid, trial division and long division, tracked line by line."""
import unittest

from tools.igc.algorithm_track import Tracker


def feed(lines, **kw):
    t = Tracker(**kw)
    out = []
    for ln in lines:
        out.append(t.feed(ln))
    return t, out


class EuclidTests(unittest.TestCase):
    def test_recognised_from_two_linked_steps_and_knows_the_rest(self):
        t, _ = feed([r'$1071 = 2 \times 462 + 147$', r'$462 = 3 \times 147 + 21$'], question='Find gcd(1071, 462).')
        e = t.expect()
        self.assertEqual(e[0].kind, 'euclid')
        self.assertEqual(e[0].next, {'N': 147, 'd': 21, 'q': 7, 'r': 0})
        self.assertEqual(t.active_all()[0].fact, r'$\gcd(462, 1071) = 21$.')

    def test_a_wrong_step_is_seen(self):
        _, out = feed([r'$1071 = 2 \times 462 + 147$', r'$462 = 3 \times 147 + 21$', r'$147 = 7 \times 21 + 1$'])
        self.assertEqual(out[2][0].wrong, ['r'])
        self.assertEqual(out[2][0].expected['r'], 0)

    def test_gcd_notation(self):
        t, out = feed([r'$\gcd(1071, 462) = \gcd(462, 147)$', r'$\gcd(462, 147) = \gcd(147, 20)$'])
        self.assertEqual(out[1][0].wrong, ['r'])
        self.assertEqual(out[1][0].expected['r'], 21)

    def test_unlinked_steps_are_not_euclid(self):
        t, _ = feed([r'$1071 = 2 \times 462 + 147$', r'$500 = 3 \times 147 + 59$'])
        self.assertEqual(t.active_all(), [])

    def test_a_restart_ends_the_chain(self):
        t, out = feed([r'$1071 = 2 \times 462 + 147$', r'$462 = 3 \times 147 + 21$', r'$900 = 1 \times 893 + 7$'])
        self.assertEqual(out[2], [])
        self.assertEqual(t.active(), [])


class TrialDivisionTests(unittest.TestCase):
    LINES = ['$1110617 / 3 = 370205.67$', '$1110617 / 7 = 158659.57$', '$1110617 / 11 = 100965.18$']

    def test_recognised_with_the_fact(self):
        t, _ = feed(self.LINES)
        tr = [a for a in t.active() if a.kind == 'trial division'][0]
        self.assertEqual(tr.n, 1110617)
        self.assertEqual(tr.fact, '$1110617$ is prime.')
        self.assertEqual(tr.values_for(13), divmod(1110617, 13))

    def test_gcd_with_the_other_number_the_question_divides(self):
        t, _ = feed(['$2221234 / 3 = 740411.33$', '$2221234 / 7 = 317319.14$', '$2221234 / 11 = 201930.36$'],
                    question='Simplify 171/2221234.')
        tr = [a for a in t.active() if a.kind == 'trial division'][0]
        self.assertEqual(tr.fact, r'$2221234 = 2 \times 1110617$; $\gcd(171, 2221234) = 1$.')

    def test_later_steps_checked(self):
        _, out = feed(self.LINES + [r'$1110617 = 13 \times 85432 + 1$', r'$1110617 = 17 \times 65330 + 17$'])
        self.assertEqual(out[3][0].wrong, [])
        self.assertEqual(out[4][0].wrong, ['r'])
        self.assertEqual(out[4][0].expected['r'], 7)

    def test_named_divisor_decides(self):
        _, out = feed(self.LINES + ["Let's check if 1110617 is divisible by 139.", r'$1110617 = 139 \times 8000 + 617$'])
        self.assertEqual(out[4][0].expected['d'], 139)
        self.assertEqual(out[4][0].wrong, ['q', 'r'])

    def test_decreasing_divisors_are_not_a_trial(self):
        t, _ = feed(['$1110617 / 11 = 100965.18$', '$1110617 / 7 = 158659.57$', '$1110617 / 3 = 370205.67$'])
        self.assertEqual([a for a in t.active_all() if a.kind == 'trial division'], [])


class LongDivisionTests(unittest.TestCase):
    def test_decimal_digits_of_a_remainder(self):
        t, _ = feed([r'$1710 \div 2221234 = 0 \text{ rem } 1710$', r'$17100 \div 2221234 = 0 \text{ rem } 17100$'],
                    question='Divide 171 by 2221234.')
        self.assertEqual(t.expect()[0].next, {'N': 171000, 'd': 2221234, 'q': 0, 'r': 171000})

    def test_dividend_named_before(self):
        t, out = feed(['Compute 69692852 / 23 by long division.', r'$69 / 23 = 3 \text{ rem } 0$', r'$6 / 23 = 0 \text{ rem } 6$',
                       r'$69 / 23 = 3 \text{ rem } 0$', r'$2 / 23 = 0 \text{ rem } 3$'], question='What is 69692852 / 23?')
        self.assertEqual(out[4][0].wrong, ['r'])
        self.assertEqual(t.expect()[0].next['N'], 28)   # from the true remainder 2 and the next digit 8

    def test_a_digit_brought_down_without_a_dividend_is_refused(self):
        t, _ = feed([r'$17 \div 5 = 3 \text{ rem } 2$', r'$24 \div 5 = 4 \text{ rem } 4$'])
        self.assertEqual(t.active_all(), [])


class EstablishedInputs(unittest.TestCase):
    """The inputs an algorithm's whole sequence follows from are steered from only when established (the fault T13 found)."""

    def test_euclid_on_numbers_nothing_established_is_checked_not_steered(self):
        t, out = feed([r'$1081 = 2 \times 462 + 157$', r'$462 = 2 \times 157 + 148$'], question='Find gcd(1071, 462).')
        self.assertTrue(any(a.kind == 'euclid' for a in t.active_all()))   # recognised and checked
        self.assertEqual(t.expect(), [])                                     # 1081 is the model's, not the question's

    def test_a_value_software_steered_establishes(self):
        t, _ = feed([r'$1081 = 2 \times 462 + 157$', r'$462 = 2 \times 157 + 148$'], question='Find gcd(1071, 462).')
        t.establish([1081])
        self.assertEqual(t.expect()[0].kind, 'euclid')

    def test_long_division_of_a_wrong_copy_is_not_steered(self):
        t, _ = feed(['Compute 69692952 / 23 by long division.', r'$69 / 23 = 3 \text{ rem } 0$', r'$6 / 23 = 0 \text{ rem } 6$'],
                    question='What is 69692852 / 23?')
        self.assertEqual(t.expect(), [])

    def test_a_trial_of_a_verified_quotient_is_established(self):
        t, _ = feed([r'$2221234 = 2 \times 1110617$', '$1110617 / 3 = 370205.67$', '$1110617 / 7 = 158659.57$',
                     '$1110617 / 11 = 100965.18$'], question='Simplify 171/2221234.')
        tr = [a for a in t.active() if a.kind == 'trial division'][0]
        self.assertTrue(t.established(tr))


class Generated(unittest.TestCase):
    def test_generated_cases(self):
        from tools.igc.reader_cases import run
        reach, fails = run(seed=12, n=250)
        self.assertTrue(any(k[0].startswith('tracker') for k in reach))
        self.assertEqual([f for f in fails if f[0].startswith('tracker')], [])


if __name__ == '__main__':
    unittest.main()
