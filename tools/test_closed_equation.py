"""Tests for tools/igc/closed_equation.py (master plan D8): the division algorithm, the factor pair and the prime factorization."""
import unittest

from tools.igc.closed_equation import acts, check_line, integers_in


def one(line, known=(), **kw):
    vs = check_line(line, known, **kw)
    assert len(vs) == 1, vs
    return vs[0]


def step(line, known=(), **kw):
    v = one(line, known, **kw)
    return None if v.step_back is None else (v.step_back.num.role, v.step_back.text, v.step_back.basis)


class DivisionAlgorithm(unittest.TestCase):
    def test_true_line(self):
        self.assertEqual(one(r'$2221234 = 53 \times 41910 + 4$').status, 'true')

    def test_wrong_remainder_is_the_one_number(self):
        line = r'$2221234 = 53 \times 41910 + 14$'
        # 2221234 established; 53 the divisor tried (an input): the division algorithm fixes q and r; 41910 is right, so r
        self.assertEqual(step(line, {2221234}, divisor=53), ('remainder', '4', 'completion'))
        self.assertIsNone(step(line, {2221234}))   # the divisor not fixed and 41910 not established: which one is wrong is open
        self.assertEqual(step(line, {2221234, 53, 41910}), ('remainder', '4', 'single'))
        sb = acts(line, {2221234}, divisor=53)[0].step_back
        self.assertEqual(line[sb.num.start:sb.num.end], '14')

    def test_divisor_not_held_is_ambiguous(self):
        v = one(r'$2221234 = 53 \times 41910 + 14$')        # nothing established: N or r could each be the wrong one
        self.assertEqual(v.status, 'false')
        self.assertIsNone(v.step_back)
        self.assertEqual(v.candidates, ())

    def test_remainder_not_below_both_factors_needs_the_divisor(self):
        line = r'$2221234 = 347 \times 6395 + 369$'          # 369 >= 347: is 347 the divisor (two numbers wrong) or 6395?
        self.assertIsNone(one(line, {2221234}).step_back)
        self.assertEqual(step(line, {2221234}, before="Let's check if 2221234 is divisible by 347."),
                         ('factor 2', '6401', 'completion'))
        self.assertEqual(step(line, {2221234}, divisor=347), ('factor 2', '6401', 'completion'))

    def test_the_divisor_is_never_the_number_changed(self):
        # 5161 x 430 + 2004 = 2221234, but 5167 is the divisor being tried
        self.assertIsNone(step(r'$2221234 = 5167 \times 430 + 2004$', {2221234}))

    def test_rem_notation(self):
        self.assertEqual(one(r'$12301 / 3853 = 3 \text{ rem } 742$').status, 'true')
        self.assertEqual(step(r'$20558080 \div 2221234 = 9 \text{ rem } 167424$', {20558080}), ('remainder', '566974', 'completion'))
        self.assertEqual(step('12301 / 3853 = 4 R 742', {12301}), ('quotient', '3', 'completion'))
        self.assertEqual(step('12301 / 3853 = 4 R 742', {12301, 742}), ('quotient', '3', 'single'))
        v = one('12301 / 3853 = 4 rem 700', {12301})        # q and r wrong: the completion goes to q, the first in writing order
        self.assertEqual((v.step_back.num.role, v.step_back.value, v.step_back.basis), ('quotient', 3, 'completion'))

    def test_rem_with_remainder_above_divisor_is_false(self):
        self.assertEqual(one('17 / 5 = 2 rem 7').status, 'false')

    def test_plain_true_decomposition_is_true(self):
        self.assertEqual(one('289 = 7 x 40 + 9').status, 'true')   # 9 is no remainder by 7, but the equation holds

    def test_negative_and_thousands(self):
        self.assertEqual(step(r'-37 = 5 \times (-8) + 4', {37}, divisor=5), ('remainder', '3', 'completion'))
        self.assertIsNone(step(r'-17 = 5 \times (-4) + 4', {17}))   # 4 is not below |-4|: the divisor is not fixed by the line
        self.assertEqual(step(r'2{,}221{,}234 = 53 \times 41{,}910 + 14', {2221234}, divisor=53), ('remainder', '4', 'completion'))
        self.assertEqual(step('2,221,234 = 53 * 41,910 + 14', {2221234}, divisor=53), ('remainder', '4', 'completion'))

    def test_trailing_no_answers_the_trial(self):
        self.assertEqual(one(r'*   $2221234 = 53 \times 41910 + 14$. No.', {2221234}).status, 'false')
        # a `No` after a zero remainder contradicts the line: it is a rejection
        self.assertEqual(one(r'*   $2221234 = 53 \times 41910 + 0$. No.', {2221234}).status, 'unknown')


class FactorPairAndFactorization(unittest.TestCase):
    def test_one_factor_wrong(self):
        self.assertEqual(step(r'$230104 = 16 \times 28763$', {230104, 28763}), ('factor 1', '8', 'single'))
        self.assertIsNone(step(r'$230104 = 16 \times 28763$', {230104}))   # 28763 not established: 16 or 28763 may be wrong

    def test_two_factors_could_each_be_wrong(self):
        v = one(r'$604023 = 21 \times 86289$', {604023})     # 7 x 86289 and 21 x 28763 are both 604023
        self.assertIsNone(v.step_back)
        self.assertEqual(len(v.candidates), 0)                # neither factor established
        self.assertEqual(step(r'$604023 = 21 \times 86289$', {604023, 86289}), ('factor 1', '7', 'single'))
        self.assertEqual(step(r'$604023 = 21 \times 86289$', {604023, 21}), ('factor 2', '28763', 'single'))

    def test_product_written_last(self):
        self.assertEqual(step(r'$53 \times 41910 = 2221231$', {53, 41910}), ('N', '2221230', 'single'))
        self.assertIsNone(step(r'$53 \times 41910 = 2221231$'))

    def test_quotient_notation(self):
        self.assertEqual(step(r'$\frac{604023}{21} = 28764$', {604023}), ('quotient', '28763', 'single'))
        self.assertEqual(one('12301 / 3853 = 3').status, 'true')            # the integer part is a reading of `=`
        self.assertEqual(one('7 / 2 = 4').status, 'true')                   # and so is the nearest integer

    def test_factorization_exponent(self):
        self.assertEqual(step(r'$2160 = 2^5 \times 3^3 \times 5$', {2160}), ('exponent 1', '4', 'single'))
        self.assertEqual(step(r'$360 = 2^{2} \cdot 3^2 \cdot 5$', {360}), ('exponent 1', '3', 'single'))

    def test_prime_bases_stay_prime(self):
        # 214273 = 47^2 x 97: one factor alone gives 2209 or 4559, neither prime; only N could be wrong
        self.assertEqual(step(r'$214273 = 47 \cdot 97$', {47, 97}), ('N', '4559', 'single'))

    def test_minus_before_a_power(self):
        self.assertEqual(check_line(r'$-96^2 = -9216$'), [])


class NotRead(unittest.TestCase):
    def test_not_asserted(self):
        for line in (r'Is $2221234 = 53 \times 41910 + 14$?', r'If $2221234 = 53 \times 41910 + 14$, then',
                     r'Maybe $2221234 = 53 \times 41910 + 14$.', r'$2221234 = 53 \times 41910 + 14$. Wrong.',
                     r'Try 53: $2221234 = 53 \times 41910 + 14$.'):
            self.assertEqual(one(line, {2221234}).status, 'unknown', line)

    def test_outside_the_forms(self):
        for line in (r'$2221234 = 53 \times 41910 + 14 = 2221244$', r'$2221234 \equiv 4 \pmod{53}$', '2221234 = 53 x 41910 + 14 mod 7',
                     'So 0.70468 * 10^5 = 70468.', 'x = 53 x 41910 + 14', '+ 53 x 41910 = 2221230', r'$1237763 / 5647 = 219.19$',
                     r'$2221234 \approx 53 \times 41910$', r'`-0.2 * -135 = 27`'):
            self.assertEqual(check_line(line, {2221234}), [], line)

    def test_the_variable_x_is_no_times_sign(self):
        # the review of 2026-11-25: `4x-8 = 0` was read as the factor pair 4 x -8 = 0 and stepped back to 4 -> 0
        for line, known in (('So 4x-8 = 0, giving x = 2.', {0, 4, 8}), ('Then 2x-6 = 0', {0}), (r'$2 x - 4 = 0$', {0}),
                            (r'$3x - 5 = 10$', set()), (r'$5x(3) = 15$', set())):
            self.assertEqual(acts(line, known), [], line)
            self.assertEqual(check_line(line, known), [], line)
        self.assertEqual(check_line('So 2221234 = 53 x 41910 + 4', {2221234})[0].status, 'true')   # a spaced x before a number still is

    def test_integers_in(self):
        self.assertEqual(integers_in(r'2{,}221{,}234 and 1,110,617 and 53'), {2221234, 1110617, 53})


class Generated(unittest.TestCase):
    def test_generated_cases(self):
        from tools.igc.reader_cases import run
        reach, fails = run(seed=11, n=250)
        closed = {k: v for k, v in reach.items() if k[0] in ('division', 'division (rem)', 'factor pair', 'factor pair (quotient)',
                                                           'factorization', 'near miss')}
        self.assertTrue(closed)
        bad = [f for f in fails if f[0] in {k[0] for k in closed}]
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()
