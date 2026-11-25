"""Tests for scripts/pc/wrong_answers.py (master plan T13): each class on a small synthetic record, and the strict `=` reader's readings."""
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'pc'))
import wrong_answers as W   # noqa: E402


def answer(text, gold, events=(), question='', finish='stop', arm=None, right=False):
    return dict(key='t:r:x-1#0', source='t', run='r', qid='x-1', family='x', sample='0', right=right, finish=finish, tokens=100,
                text=text, events=list(events), gold=gold, question=question, arm=arm or {}, fixed=None, answer_class='model_own')


def cls(ans):
    return W.propose(W.analyze(ans))[0]


class ClassTests(unittest.TestCase):
    def test_1_a_put_value_is_wrong(self):
        ev = [dict(kind='inline value', expr='2 + 3', value='6')]
        a = answer('2 + 3 = 6\n</think>\nSo \\boxed{6}', '5', ev)
        self.assertEqual(cls(a), 1)

    def test_1_not_for_a_put_with_two_readings(self):
        ev = [dict(kind='inline value', expr='1.1294 \\times 10^4 / 2.475526 \\times 10^6', value='5647/1237763')]
        res = W.analyze(answer('x\n</think>\n\\boxed{7}', '5', ev))
        self.assertEqual(len(res['puts_differ']), 1)
        self.assertTrue(res['puts_differ'][0]['two_readings'])
        self.assertNotEqual(W.propose(res)[0], 1)

    def test_approx_put_rounded_to_its_places_agrees(self):
        ev = [dict(kind='steered value', what='approx value', expr='28/17', value='1.647058824'),
              dict(kind='steered value', what='approx value', expr='8 / 9378403', value='8.530236971 \\times 10^{-7}')]
        self.assertEqual([v for _e, v, _d in W.puts_checked(ev)], ['agree', 'agree'])

    def test_2_false_closed_equation_a_reader_reads(self):
        th = 'We need 230104 / 28763.\nSo $230104 = 16 \\times 28763$.\nThen 28763 again.'
        a = answer(th + '\n</think>\n\\boxed{16}', '8', question='Divide 230104 by 28763.')
        p, _sec, ev = W.propose(W.analyze(a))
        self.assertEqual(p, 2)
        self.assertIn('closed_equation', ev)

    def test_3_false_line_no_reader_reads(self):
        res = dict(closes=[], puts_differ=[], final_vs_gold='differs', hedge=None, thinking_value=None, thinking_value_is_gold=None,
                   final='3', gold='4', finish='stop', gold_in_thinking=None,
                   false_lines=[dict(part='thinking', line=3, checker='eq_strict', text='x', reason='r', consequential=True,
                                     reader=None, cell='O.2')])
        self.assertEqual(W.propose(res)[0], 3)

    def test_4_the_gold_value_in_another_form(self):
        a = answer('30436 rem 1042\n</think>\n\\boxed{30436 \\frac{1042}{1159}}', '35276366/1159')
        self.assertEqual(cls(a), 4)

    def test_4_a_hedge_of_two_right_forms(self):
        a = answer('ok\n</think>\nThe final answer is $\\boxed{-3033667 \\frac{14}{85}}$ or $\\boxed{-\\frac{257861709}{85}}$.',
                   '-257861709/85', [dict(kind='loop close', at=5)])
        res = W.analyze(a)
        self.assertEqual([r for _b, r in res['hedge']], ['equal', 'equal'])
        self.assertEqual(W.propose(res)[0], 4)

    def test_5_after_a_loop_close(self):
        th = "I'll provide the decimal.\nWait, if I provide the fraction, it's $-171/2221234$.\nI'll provide the decimal."
        a = answer(th + '\n</think>\n\\boxed{-0.5}', '-171/2221234', [dict(kind='loop close', at=40)])
        self.assertEqual(cls(a), 5)

    def test_6_no_false_line_no_close(self):
        a = answer('The figure gives r = 7.\n</think>\n\\boxed{7}', '\\frac{14}{3}')
        self.assertEqual(cls(a), 6)

    def test_7_cut_by_the_cap(self):
        self.assertEqual(cls(answer('Step 1: multiply', '12', finish='length')), 7)

    def test_7_the_scorer_not_the_model(self):
        self.assertEqual(cls(answer('</think>\n\\boxed{148374283.02}', '148374283.02')), 7)


class StrictEqualsTests(unittest.TestCase):
    def test_false_under_every_reading(self):
        self.assertTrue(W.eq_strict('So $13.32 \\times 4170068 = 55545205.76$', ''))

    def test_a_rounded_or_cut_decimal_is_not_false(self):
        self.assertEqual(W.eq_strict('$171 / 2221234 \\approx 0.0000770$', ''), [])
        self.assertEqual(W.eq_strict('$5647 / 1237763 \\approx 0.0045622627...$', ''), [])

    def test_wrong_digits_trailing_off_are_false(self):
        self.assertTrue(W.eq_strict('$5647 / 1237763 \\approx 0.00456222...$', ''))

    def test_a_decimal_times_a_power_of_ten_is_not_a_side(self):
        self.assertEqual(W.eq_strict('$171 / 2221234 \\approx 7.69842... \\times 10^{-5}$.', ''), [])

    def test_an_integer_quotient_is_not_false(self):
        self.assertEqual(W.eq_strict('So $17 / 5 = 3$ remainder 2.', ''), [])

    def test_asked_or_rejected_is_not_read(self):
        self.assertEqual(W.eq_strict('Is $13.32 \\times 4170068 = 55545205.76$?', ''), [])
        self.assertEqual(W.eq_strict('$13.32 \\times 4170068 = 55545205.76$', 'No, that is wrong.'), [])


class ValueTests(unittest.TestCase):
    def test_values(self):
        self.assertEqual(W.value_of('-\\frac{725684640}{7}'), Fraction(-725684640, 7))
        self.assertEqual(W.value_of('30436 \\frac{1042}{1159}'), Fraction(35276366, 1159))
        self.assertEqual(W.value_of('-3033667 \\frac{14}{85}'), Fraction(-257861709, 85))
        self.assertEqual(W.decimal_relation('-0.000077', Fraction(-171, 2221234)), 'rounded')
        self.assertEqual(W.decimal_relation('30436.89905', Fraction(35276366, 1159)), 'cut')
        self.assertIsNone(W.decimal_relation('0.00456222', Fraction(5647, 1237763)))

    def test_a_restatement_is_not_a_result(self):
        self.assertIsNone(W.written_in('Divide -171/2221234 by hand.', '-171/2221234', Fraction(-171, 2221234)))
        self.assertIsNotNone(W.written_in('so the value is -171/2221234', '-171/2221234', Fraction(-171, 2221234)))

    def test_fork_ids(self):
        self.assertEqual(W._qid('miss1_a__dm_div_big-4138#0__lt'), 'dm_div_big-4138')
        self.assertEqual(W.family_of('dm_div_big-4138'), 'dm_div_big')

    def test_readings_by_pattern(self):
        rd = {'s:*:miss1_a__dm_div_big-4138#1__lt#0': {'class': 4}, 's:*:miss1_a__dm_div_big-*': {'class': 5}}
        self.assertEqual(W.reading_for('s:f:miss1_a__dm_div_big-4138#1__lt#0', rd)['class'], 4)
        self.assertEqual(W.reading_for('s:f:miss1_a__dm_div_big-9991#1__lt#0', rd)['class'], 5)
        self.assertEqual(W.reading_for('other', rd), {})


if __name__ == '__main__':
    unittest.main()
