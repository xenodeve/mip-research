"""Tests for the established numbers of tools/igc/closed_equation.py (master plan D8, the fault T13 found, 2026-11-25).

The statement: in `x \\times y = z` with all three written, a false line says only that the three are inconsistent; which one is wrong
is not fixed by the line. A number may be stepped back only when the other numbers of the line are established independently of it:
given by the question, the result of an earlier line software verified true from established numbers, a value software steered,
or the algorithm tracker's own number. A number the model merely wrote before is not established. An approximation marker on the line
(`approx`, `\\approx`, `about`, `roughly`, `~`) means the line is not asserted as exact.
"""
import unittest

from tools.igc.closed_equation import Ledger, check_line, integers_in


def one(line, known=(), **kw):
    vs = check_line(line, known, **kw)
    assert len(vs) == 1, vs
    return vs[0]


class EstablishedTests(unittest.TestCase):
    def test_a_wrong_earlier_product_is_not_an_input(self):
        # the product -939940 was written two lines before (a wrong result, never verified); 4 is the question's. The right factor
        # -224985 must not be stepped back to fit the wrong product: one established number of three fixes nothing.
        earlier = '$$ = -939940 - 656\\sqrt{1573} $$'
        ledger = Ledger('Simplify (... )*4.')
        ledger.feed(earlier)
        v = one('$4 \\times -224985 = -939940$.', ledger.known())
        self.assertEqual(v.status, 'false')
        self.assertIsNone(v.step_back)

    def test_a_wrong_earlier_product_is_not_an_input_written_once_more(self):
        # 130243625 x 84 = 10940464500; the model wrote 1,562,923,500 earlier and again: it is not an input, and 84 stays
        ledger = Ledger('What is 1302436.25 times 0.000084?')
        ledger.feed('So $130243625 \\times 84 = 1,562,923,500$ approximately, let me redo it.')
        ledger.feed('The partial sums give 1,562,923,500.')
        v = one('Okay, so $130243625 \\times 84 = 1,562,923,500$.', ledger.known())
        self.assertEqual(v.status, 'false')
        self.assertIsNone(v.step_back)

    def test_an_approximate_line_is_not_asserted(self):
        for line in ('$13201915 \\times 1352076 = 17850000000$ (approx).',
                     'roughly $13201915 \\times 1352076 = 17850000000$',
                     '$13201915 \\times 1352076 = 17850000000$, about.',
                     '$13201915 \\times 1352076 = 17850000000$ ~'):
            v = one(line, {13201915, 1352076})
            self.assertEqual(v.status, 'unknown', line)

    def test_with_both_factors_established_the_product_is_stepped_back(self):
        v = one('$4 \\times 224985 = 939940$.', {4, 224985})
        self.assertEqual((v.step_back.num.role, v.step_back.value), ('N', 899940))

    def test_with_the_product_and_one_factor_established_the_other_factor_is_stepped_back(self):
        v = one('So $230104 = 16 \\times 28763$.', {230104, 28763})
        self.assertEqual((v.step_back.num.role, v.step_back.value), ('factor 1', 8))

    def test_with_the_product_alone_established_no_factor_is_fixed(self):
        v = one('So $230104 = 16 \\times 28763$.', {230104})
        self.assertIsNone(v.step_back)

    def test_a_number_earlier_on_the_same_line_is_not_established(self):
        v = one('We got 939940, so $4 \\times 224985 = 939940$.', {4})
        self.assertIsNone(v.step_back)

    def test_a_prime_factorization_of_an_established_number_is_unique(self):
        v = one('$2160 = 2^5 \\times 3^3 \\times 5$', {2160})
        self.assertEqual((v.step_back.num.role, v.step_back.value), ('exponent 1', 4))

    def test_division_by_an_established_number_still_completes(self):
        # N established, the divisor the model's own choice (an input of the trial): the division algorithm fixes q and r
        v = one('*   $1110617 = 103 \\times 10782 + 51$.', {1110617}, divisor=103)
        self.assertEqual((v.step_back.num.role, v.step_back.value), ('remainder', 71))
        v = one('*   $1110617 = 103 \\times 10782 + 51$.', set(), divisor=103)
        self.assertIsNone(v.step_back)


class LedgerTests(unittest.TestCase):
    def test_the_question_is_established(self):
        self.assertEqual(Ledger('Divide 2221234 by 13.').known(), {2221234, 13})

    def test_a_verified_line_from_established_numbers_establishes_its_result(self):
        led = Ledger('What is 4 times 224985?')
        led.feed('$4 \\times 224985 = 899940$.')
        self.assertIn(899940, led.known())
        led.feed('So $899940 - 224985 = 674955$.')
        self.assertIn(674955, led.known())

    def test_a_true_line_from_unestablished_numbers_establishes_nothing(self):
        led = Ledger('What is 4 times 224985?')
        led.feed('$7 \\times 11 = 77$.')
        self.assertNotIn(77, led.known())

    def test_a_false_or_unasserted_line_establishes_nothing(self):
        led = Ledger('What is 4 times 224985?')
        led.feed('$4 \\times 224985 = 939940$.')
        led.feed('Is $4 \\times 224985 = 899940$?')
        self.assertNotIn(939940, led.known())
        self.assertNotIn(899940, led.known())

    def test_steered_values_are_established(self):
        led = Ledger('')
        led.add([-224985])
        self.assertIn(224985, led.known())

    def test_division_results_from_established_inputs(self):
        led = Ledger('Divide 1110617 by 103.')
        led.feed('$1110617 = 103 \\times 10782 + 71$.')
        self.assertTrue({10782, 71} <= led.known())

    def test_integers_in_unchanged(self):
        self.assertEqual(integers_in('2{,}221{,}234 and 53'), {2221234, 53})


if __name__ == '__main__':
    unittest.main()
