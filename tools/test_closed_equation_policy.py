"""The acting policy on a closed equation (the developer's go-ahead, 2026-11-25): a trial division's word must agree with the
remainder written, and a false line is acted on only where the slip changes what follows."""
import unittest

from tools.igc.closed_equation import acts, changes_conclusion, check_line


class Policy(unittest.TestCase):
    def one(self, line, known, divisor=None):
        got = check_line(line, known=known, divisor=divisor)
        self.assertEqual(len(got), 1, got)
        return got[0]

    def test_no_after_a_nonzero_remainder_is_the_trials_answer(self):
        v = self.one(r'$989 = 17 \times 58 + 5$. No.', {989}, divisor=17)   # 17 the divisor tried (named in the text)
        self.assertEqual(v.status, 'false')
        self.assertEqual(v.step_back.text, '3')

    def test_a_wrong_remainder_that_stays_nonzero_is_only_counted(self):
        v = self.one(r'$989 = 17 \times 58 + 5$. No.', {989})
        self.assertFalse(changes_conclusion(v))

    def test_a_factor_missed_changes_the_conclusion(self):
        v = self.one(r'$989 = 23 \times 43 + 1$. No.', {989}, divisor=23)
        self.assertEqual(v.status, 'false')
        self.assertEqual(v.step_back.text, '0')
        self.assertTrue(changes_conclusion(v))

    def test_yes_beside_a_nonzero_remainder_is_not_asserted(self):
        v = self.one(r'$69 = 23 \times 3 + 1$. Yes.', {69})
        self.assertEqual(v.status, 'unknown')

    def test_no_beside_a_zero_remainder_is_not_asserted(self):
        self.assertEqual(self.one(r'$989 = 23 \times 43 + 0$. No.', {989}).status, 'unknown')
        self.assertEqual(self.one(r'$51 = 169 \times 17$. No.', {51}).status, 'unknown')

    def test_a_false_factor_pair_is_acted_on(self):
        v = self.one(r'$604023 = 21 \times 28764$.', {604023, 21})
        self.assertEqual(v.status, 'false')
        self.assertEqual(v.step_back.text, '28763')
        self.assertTrue(changes_conclusion(v))

    def test_a_true_line_is_no_act(self):
        self.assertEqual(acts(r'$989 = 17 \times 58 + 3$. No.', known={989}), [])
        self.assertFalse(changes_conclusion(self.one(r'$989 = 17 \times 58 + 3$. No.', {989})))


if __name__ == '__main__':
    unittest.main()
