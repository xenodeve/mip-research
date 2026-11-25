"""The exact scorer (master plan T14): generated cases for every form, and near misses that must never be called right."""
import random
import unittest
from fractions import Fraction

from tools.igc import exact_score as es
from tools.igc.exact_score import RIGHT, UNDECIDED, WRONG


def reply(*boxes, between=' or '):
    return 'thinking</think>\n\nThe final answer is ' + between.join(f'$\\boxed{{{b}}}$' for b in boxes) + '.'


def latex_frac(x):
    s = '-' if x < 0 else ''
    return f'{s}\\frac{{{abs(x.numerator)}}}{{{x.denominator}}}'


def mixed(x):
    s = '-' if x < 0 else ''
    a = abs(x)
    w = a.numerator // a.denominator
    r = a - w
    return f'{s}{w} \\frac{{{r.numerator}}}{{{r.denominator}}}'


def terminating(x):
    # x has a denominator 2^a 5^b
    k = 0
    while (x * 10 ** k).denominator != 1:
        k += 1
    n = abs(x * 10 ** k).numerator
    s = str(n).rjust(k + 1, '0')
    return ('-' if x < 0 else '') + (s[:-k] + '.' + s[-k:] if k else s)


def cut(x, places, dots=True):
    a = abs(x) * 10 ** places
    n = a.numerator // a.denominator
    s = str(n).rjust(places + 1, '0')
    return ('-' if x < 0 else '') + s[:-places] + '.' + s[-places:] + ('...' if dots else '')


class Forms(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(14)

    def fractions(self, n=200):
        for _ in range(n):
            q = self.rng.randint(2, 99991)
            p = self.rng.choice([-1, 1]) * self.rng.randint(1, 10 ** 9)
            x = Fraction(p, q)
            if x.denominator > 1:
                yield x

    def test_fraction_spellings_are_right(self):
        for x in self.fractions():
            gold = f'{x.numerator}/{x.denominator}'
            for s in (latex_frac(x), f'{x.numerator}/{x.denominator}', mixed(x), f'\\dfrac{{{x.numerator}}}{{{x.denominator}}}'):
                self.assertEqual(es.score(reply(s), gold)['verdict'], RIGHT, (s, gold))

    def test_mixed_number_near_misses_are_wrong(self):
        for x in self.fractions(100):
            gold = f'{x.numerator}/{x.denominator}'
            a = abs(x)
            w = a.numerator // a.denominator
            r = a - w
            s = '-' if x < 0 else ''
            for bad in (f'{s}{w + 1} \\frac{{{r.numerator}}}{{{r.denominator}}}', f'{"" if s else "-"}{w} \\frac{{{r.numerator}}}{{{r.denominator}}}'):
                if w == 0 and bad.startswith('-0'):
                    continue
                self.assertEqual(es.score(reply(bad), gold)['verdict'], WRONG, (bad, gold))
            if r.numerator + 1 < r.denominator:
                bad = f'{s}{w} \\frac{{{r.numerator + 1}}}{{{r.denominator}}}'
                self.assertEqual(es.score(reply(bad), gold)['verdict'], WRONG, (bad, gold))

    def test_cut_or_rounded_decimal_is_never_silently_right(self):
        for x in self.fractions():
            gold = f'{x.numerator}/{x.denominator}'
            if es._terminates(x):
                continue
            places = self.rng.randint(3, 25)
            for s in (cut(x, places), cut(x, places, dots=False)):
                r = es.score(reply(s), gold)
                self.assertEqual(r['verdict'], UNDECIDED, (s, gold))
                self.assertTrue(r['sub'].startswith(f'agrees to {places} places'), (s, gold, r['sub']))

    def test_wrong_digits_are_wrong(self):
        for x in self.fractions():
            gold = f'{x.numerator}/{x.denominator}'
            places = self.rng.randint(4, 20)
            s = cut(x, places, dots=False)
            last = int(s[-1])
            bad = s[:-1] + str((last + 2) % 10)
            self.assertEqual(es.score(reply(bad), gold)['verdict'], WRONG, (bad, gold))
            self.assertEqual(es.score(reply(bad + '...'), gold)['verdict'], WRONG, (bad, gold))

    def test_terminating_decimal_is_exact(self):
        for _ in range(200):
            x = Fraction(self.rng.randint(-10 ** 8, 10 ** 8), 2 ** self.rng.randint(0, 6) * 5 ** self.rng.randint(0, 6))
            gold = f'{x.numerator}/{x.denominator}'
            self.assertEqual(es.score(reply(terminating(x)), gold)['verdict'], RIGHT, (terminating(x), gold))

    def test_integer_part_is_wrong(self):
        for x in self.fractions(100):
            gold = f'{x.numerator}/{x.denominator}'
            w = int(x)
            self.assertEqual(es.score(reply(str(w)), gold)['verdict'], WRONG)

    def test_repeating_notation(self):
        self.assertEqual(es.score(reply('0.\\overline{3}'), '1/3')['verdict'], RIGHT)
        self.assertEqual(es.score(reply('0.1\\overline{6}'), '1/6')['verdict'], RIGHT)
        self.assertEqual(es.score(reply('0.\\overline{6}'), '1/6')['verdict'], WRONG)


class OtherForms(unittest.TestCase):
    def case(self, answer, gold, verdict, sub=None):
        r = es.score(reply(answer), gold)
        self.assertEqual(r['verdict'], verdict, (answer, gold, r))
        if sub is not None:
            self.assertTrue(r['sub'].startswith(sub), (answer, gold, r['sub']))

    def test_surds(self):
        self.case('884016 - 103680\\sqrt{3}', '-103680*sqrt(3) + 884016', RIGHT)
        self.case('-899940 - 656\\sqrt{1573}', '-899940 - 7216*sqrt(13)', RIGHT)
        self.case('-899940 - 656\\sqrt{1572}', '-899940 - 7216*sqrt(13)', WRONG)
        self.case('2633616 - 103680\\sqrt{3}', '-103680*sqrt(3) + 884016', WRONG)
        self.case('\\frac{\\sqrt{2}}{2}', '\\frac{1}{\\sqrt{2}}', RIGHT)

    def test_pi(self):
        self.case('\\frac{3\\pi}{4}', '3\\pi/4', RIGHT)
        self.case('\\frac{3\\pi}{4}', '\\frac{3}{4}', WRONG)

    def test_tuple_set_interval(self):
        self.case('(1, -2)', '(1,-2)', RIGHT)
        self.case('(-2, 1)', '(1,-2)', WRONG)
        self.case('\\{-2, 1\\}', '1,-2', RIGHT)
        self.case('1 \\pm \\sqrt{19}', '1-\\sqrt{19}, 1+\\sqrt{19}', RIGHT)
        self.case('1 + \\sqrt{19}', '1-\\sqrt{19}, 1+\\sqrt{19}', WRONG)
        self.case('(3, 4]', '(3,4]', RIGHT)
        self.case('(3, 4)', '(3,4]', WRONG)
        self.case('[\\frac{1}{2}, 3)', '[0.5, 3)', RIGHT)

    def test_percent(self):
        self.case('25\\%', '\\frac{1}{4}', RIGHT, 'percent')
        self.case('25', '25\\%', UNDECIDED, 'percent sign on one side')
        self.case('26\\%', '25\\%', WRONG)

    def test_quotient_and_remainder(self):
        self.case('30436 \\text{ remainder } 1042', '35276366/1159', UNDECIDED, 'quotient and remainder')
        self.case('30436 \\text{ rem } 1041', '35276366/1159', WRONG, 'quotient and remainder')
        self.case('30437 \\text{ remainder } 1042', '35276366/1159', WRONG, 'quotient and remainder')
        self.case('6 rem 1', '13/2', UNDECIDED, 'quotient and remainder')

    def test_two_readings(self):
        self.case('6/2(1+2)', '9', UNDECIDED, 'two readings')

    def test_text(self):
        self.case('\\text{(C)}', '\\text{(C)}', RIGHT)
        self.case('\\text{(B)}', '\\text{(C)}', UNDECIDED, 'text')

    def test_names_before_the_value(self):
        self.case('x = 5', '5', RIGHT)
        self.case('x = 6', '5', WRONG)


class FinalAnswer(unittest.TestCase):
    def test_hedge_classes(self):
        r = es.score(reply('-3033667 \\frac{14}{85}', '-\\frac{257861709}{85}'), '-257861709/85')
        self.assertEqual((r['verdict'], r['sub']), (UNDECIDED, 'hedge of equal values'))
        self.assertEqual(es.scores(r), {'strict': False, 'hedge': True, 'decimal': False, 'hedge+decimal': True})
        r = es.score(reply('-\\frac{725684640}{7}', '-103669234.285714...'), '-725684640/7')
        self.assertEqual(r['sub'], 'hedge: right and agrees')
        self.assertEqual(es.scores(r), {'strict': False, 'hedge': False, 'decimal': False, 'hedge+decimal': True})
        r = es.score(reply('0.0045620049', '5647/1237763'), '5647/1237763')
        self.assertEqual(r['sub'], 'hedge: some right some wrong')
        self.assertFalse(any(es.scores(r).values()))
        r = es.score(reply('17', '18'), '34')
        self.assertEqual(r['verdict'], WRONG)

    def test_repeated_box_is_one_answer(self):
        r = es.score(reply('407', '407', '407'), '407')
        self.assertEqual(r['verdict'], RIGHT)
        self.assertEqual(len(r['boxes']), 1)

    def test_question_box_dropped_when_a_later_box_exists(self):
        text = 'x</think>\n$\\boxed{70468}$? No, the dividend is negative.\n\n$\\boxed{-70468}$'
        self.assertEqual(es.score(text, '-70468')['verdict'], RIGHT)
        text = 'x</think>\nThe final answer is $\\boxed{30436 \\frac{1042}{1159}}$ or $\\boxed{30436.89905}$?'
        r = es.score(text, '35276366/1159')
        self.assertEqual(r['sub'], 'hedge: right and agrees')

    def test_unclosed_box_is_never_right(self):
        text = 'x</think>\nThe final answer is $\\boxed{-10710884.384615384615384615'
        r = es.score(text, '-139241497/13')
        self.assertEqual(r['verdict'], UNDECIDED)
        self.assertTrue(r['sub'].startswith('box never closed; agrees to'))
        text = 'x</think>\nThe final answer is $\\boxed{-10710884.39'
        self.assertEqual(es.score(text, '-139241497/13')['verdict'], WRONG)

    def test_no_answer(self):
        self.assertEqual(es.score('still thinking', '5')['sub'], 'no final answer')
        self.assertEqual(es.score('x</think> I do not know.', '5')['verdict'], WRONG)
        self.assertEqual(es.score('x</think> The final answer is 5.', '5')['verdict'], RIGHT)

    def test_thinking_off_and_cap(self):
        self.assertEqual(es.score('work... \\boxed{5}', '5', thinking=False)['verdict'], RIGHT)
        r = es.score('work... \\boxed{5} more work', '5', thinking=False, finish='length')
        self.assertEqual(r['verdict'], UNDECIDED)
        self.assertFalse(any(es.scores(r).values()))

    def test_decimal_rule_needs_three_significant_digits_and_no_finite_gold(self):
        r = es.score(reply('-0.000077'), '-171/2221234')
        self.assertTrue(r['sub'].startswith('agrees to 6 places'))
        self.assertFalse(es.scores(r)['decimal'])   # 2 significant digits
        r = es.score(reply('-1.9887'), '-73388/36903')
        self.assertTrue(es.scores(r)['decimal'])
        r = es.score(reply('0.13'), '1/8')   # gold 0.125 has a finite decimal
        self.assertEqual(r['verdict'], UNDECIDED)
        self.assertFalse(es.scores(r)['decimal'])


class Wiring(unittest.TestCase):
    def test_add_exact_keeps_right(self):
        from tools.igc.tir4b import add_exact
        recs = [dict(id='dm_div_big-1', suite='arith', answer='35276366/1159', right=False, finish='stop',
                     text=reply('30436 \\frac{1042}{1159}')),
                dict(id='gsm-1', suite='gsm8k', answer='3', right=True, finish='stop', text='x</think> 3')]
        add_exact(recs)
        self.assertFalse(recs[0]['right'])
        self.assertEqual(recs[0]['exact']['verdict'], RIGHT)
        self.assertNotIn('exact', recs[1])
        s = es.summary([r['exact'] for r in recs if 'exact' in r])
        self.assertEqual(s['answers'], 1)
        self.assertEqual(s['scores']['strict'], 1)
        import json
        json.dumps(recs)   # records stay JSON


if __name__ == '__main__':
    unittest.main()
