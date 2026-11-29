"""tools/igc/standard_score.py: the HLE rule. python tools/test_igc_standard_score.py"""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.igc.standard_score import hle_right


def reply(line):
    return '<think>\nwork\n</think>\n\nExplanation: x\n' + line + '\nConfidence: 60%'


class Hle(unittest.TestCase):
    def test_one_value(self):
        self.assertTrue(hle_right(reply('Exact Answer: 5'), '5'))
        self.assertTrue(hle_right(reply('Exact Answer: n = 5'), '5'))
        self.assertTrue(hle_right(reply('Exact Answer: \\frac{3}{4}'), '3/4'))
        self.assertTrue(hle_right(reply('Exact Answer: 1,024 ways'), '1024'))
        self.assertTrue(hle_right(reply('Exact Answer: 3.14'), '3.15'))   # one unit in the gold's last place

    def test_hedged_line_is_no_answer(self):
        # hle-on1 6721b01e63e0 (#288): the bench rule took the first number of a hedged line and scored it right
        self.assertFalse(hle_right(reply('Exact Answer: cannot be determined; at most 5, possibly 0'), '5'))
        self.assertFalse(hle_right(reply('Exact Answer: 5 or 0'), '5'))
        self.assertFalse(hle_right(reply('Exact Answer: between 3 and 5'), '5'))

    def test_caveat_in_brackets_keeps_the_value(self):
        # hle-on1 670147f7dc19: the reader scored it right, the value before the bracket is the answer
        self.assertTrue(hle_right(reply('Exact Answer: 3 (for smooth functions; 4 if Morse/nondegenerate is required)'), '3'))

    def test_repeated_value_is_one_value(self):
        self.assertTrue(hle_right(reply('Exact Answer: 5 (that is, 5 rooms)'), '5'))

    def test_no_line_no_answer(self):
        self.assertFalse(hle_right('<think>a</think>\n\nThe answer is 5.', '5'))



class Math(unittest.TestCase):
    def test_final_answer_line_with_the_value_below(self):
        from tools.igc.standard_score import math_right
        text = '</think>\n\nThe final answer is:\n\\boxed{-8038578.5}<|im_end|>'
        self.assertTrue(math_right(text, '-16077157/2'))   # dmx_div_big-1649: was scored on `:`

    def test_final_answer_sentence_still_wins(self):
        from tools.igc.standard_score import math_right
        self.assertTrue(math_right('</think>\n\nThe final answer is 12. I hope it is correct.', '12'))

    def test_a_sentence_before_the_box_does_not_take_the_answer(self):
        """#307 rerun, dm_div_big-6241 s1: `the final answer is negative.` above `\\boxed{-3387650}` was read as `negative`."""
        from tools.igc.standard_score import math_right
        text = ('</think>\n\nSince the dividend is negative and the divisor is positive, the final answer is negative.\n\n'
                '$$ -4,027,915,850 \\div 1,189 = -3387650 $$\n\n\\boxed{-3387650}<|im_end|>')
        self.assertTrue(math_right(text, '-3387650'))
        self.assertFalse(math_right(text, '3387650'))
        # the later one wins either way: a sentence after the box is still the answer
        self.assertTrue(math_right('</think>\n\n\\boxed{11}\n\nThe final answer is 12. I hope it is correct.', '12'))

    def test_the_same_number_written_as_another_expression(self):
        from tools.igc.standard_score import math_right
        self.assertTrue(math_right('</think>\n\n\\boxed{26! 2^{25}}<|im_end|>', '2^{25}\\cdot26!'))   # r1-ctrl a6f7b142
        self.assertFalse(math_right('</think>\n\n\\boxed{26! 2^{24}}<|im_end|>', '2^{25}\\cdot26!'))
        self.assertFalse(math_right('</think>\n\n\\boxed{598.5377138413301}<|im_end|>', '1539439/2572'))   # a rounded quotient stays wrong

    def test_a_root_in_another_spelling(self):
        """#307 A100 General arm: every finished simplify_surd answer was right and scored wrong (13 of 13)."""
        from tools.igc.standard_score import math_right
        for reply, gold in (('\\boxed{7203 + 384\\sqrt{7}}', '384*sqrt(7) + 7203'),
                            ('\\boxed{-\\frac{11\\sqrt{2}}{3}}', '-11*sqrt(2)/3'),
                            ('\\boxed{45\\sqrt{13} - 5}', '-5 + 45*sqrt(13)'),
                            ('\\boxed{10\\sqrt{13}}', '10*sqrt(13)')):
            self.assertTrue(math_right('</think>\n\n' + reply, gold), reply)
        self.assertFalse(math_right('</think>\n\n\\boxed{45\\sqrt{13} + 5}', '-5 + 45*sqrt(13)'))
        self.assertFalse(math_right('</think>\n\n\\boxed{10\\sqrt{17}}', '10*sqrt(13)'))

    def test_a_set_of_answers_in_any_order(self):
        """#307 A100 General arm: `-2, 1` for gold `1,-2` and both roots for `1\\pm\\sqrt{19}` were right and scored wrong."""
        from tools.igc.standard_score import math_right
        self.assertTrue(math_right('</think>\n\n\\boxed{-2, 1}', '1,-2'))
        self.assertTrue(math_right('</think>\n\n\\boxed{1-\\sqrt{19}, 1+\\sqrt{19}}', '1\\pm\\sqrt{19}'))
        self.assertTrue(math_right('</think>\n\n\\boxed{1 \\pm \\sqrt{19}}', '1\\pm\\sqrt{19}'))
        self.assertFalse(math_right('</think>\n\n\\boxed{-2}', '1,-2'))            # half the set
        self.assertFalse(math_right('</think>\n\n\\boxed{-2, 1, 3}', '1,-2'))      # one too many
        self.assertFalse(math_right('</think>\n\n\\boxed{1+\\sqrt{19}}', '1\\pm\\sqrt{19}'))
        self.assertFalse(math_right('</think>\n\n\\boxed{2, -1}', '1,-2'))

    def test_a_set_in_set_braces(self):
        """Round 9 a3 (4B NVFP4 W4A8, llama.cpp, PC layer) stdmath-bf7ece2b x2: `\\{-2, 1-\\sqrt{5}, 1+\\sqrt{5}\\}` for gold
        `\\{1\\pm\\sqrt{5},-2\\}` was right and scored wrong: the set braces stayed on the first and last value."""
        from tools.igc.standard_score import math_right
        gold = '\\{1\\pm\\sqrt{5},-2\\}'
        self.assertTrue(math_right('</think>\n\n\\boxed{\\{-2, 1-\\sqrt{5}, 1+\\sqrt{5}\\}}', gold))
        self.assertTrue(math_right('</think>\n\n\\boxed{\\left\\{-2, 1+\\sqrt{5}, 1-\\sqrt{5}\\right\\}}', gold))
        self.assertTrue(math_right('</think>\n\n\\boxed{-2, 1\\pm\\sqrt{5}}', gold))
        self.assertFalse(math_right('</think>\n\n\\boxed{\\{-2, 1+\\sqrt{5}\\}}', gold))           # one value missing
        self.assertFalse(math_right('</think>\n\n\\boxed{\\{2, 1-\\sqrt{5}, 1+\\sqrt{5}\\}}', gold))  # a wrong value

    def test_a_decimal_of_a_value_with_no_finite_decimal_is_wrong_with_a_form_note(self):
        """The developer (2026-11-14): a rounded or cut decimal of a gold that has no finite decimal scores wrong, with a note saying it
        was rounded (round 9 1395#0 boxed `-1.9886` for `-73388/36903`); the 2026-11-11 ruling that counted it right is withdrawn
        (ERRATA MR-51). The integer part, `0`, or a decimal whose digits are wrong is a wrong value and gets no note."""
        from tools.igc.standard_score import form_note, math_right
        gold = '-73388/36903'   # -1.98867300...
        for box in ('-1.9886', '-1.9887', '-1.98867', '-1.988673008', '-1.9886730...'):
            text = '</think>\n\n\\boxed{' + box + '}'
            self.assertFalse(math_right(text, gold), box)
            self.assertEqual(form_note(text, gold), f'decimal for an exact value: answered {box}, gold {gold}', box)
        for box in ('-1', '-2', '0', '-2.0', '-1.9885', '1.9886', '-1.9868'):   # integer part, too few digits, wrong digits, wrong sign
            self.assertFalse(math_right('</think>\n\n\\boxed{' + box + '}', gold), box)
            self.assertIsNone(form_note('</think>\n\n\\boxed{' + box + '}', gold), box)
        self.assertFalse(math_right('</think>\n\n\\boxed{0.3333}', '1/3'))
        self.assertFalse(math_right('</think>\n\n\\boxed{1347.85}', '24000*(101/100)**30/24'))   # a finite decimal exists (2^a 5^b)
        self.assertFalse(math_right('</think>\n\n\\boxed{1.7320508}', '\\sqrt{3}'))
        self.assertIsNotNone(form_note('</think>\n\n\\boxed{1.7320508}', '\\sqrt{3}'))
        self.assertFalse(math_right('</think>\n\n\\boxed{0.13}', '1/8'))     # 1/8 has the finite decimal 0.125: rounding it is another value
        self.assertIsNone(form_note('</think>\n\n\\boxed{0.13}', '1/8'))
        self.assertTrue(math_right('</think>\n\n\\boxed{0.125}', '1/8'))     # a finite decimal written in full is the same number
        self.assertIsNone(form_note('</think>\n\n\\boxed{-73388/36903}', gold))   # the exact form: right, no note
        self.assertFalse(math_right('</think>\n\n\\boxed{-10710884}', '-139241497/13'))   # the integer part

    def test_a_box_asked_about_and_rejected_is_not_the_answer(self):
        """#24, round 9 (4B NVFP4 W4A8, llama.cpp, PC layer) dm_div_big-9977#0 and dm_simplify_surd-9937#0: the last box was written
        as a question and rejected on its line."""
        from tools.igc.standard_score import math_right
        text = ('</think>\n\nThe final answer is \\boxed{-70468}.\n\n\\boxed{-70468}\n\n'
                'The final answer is $\\boxed{70468}$? No, dividend is negative.\n')
        self.assertTrue(math_right(text, '-70468'))
        self.assertFalse(math_right(text, '70468'))
        text = '</think>\n\nThe final answer is $\\boxed{899940 + 7216\\sqrt{13}}$? No, it\'s negative.\n'
        self.assertFalse(math_right(text, '-899940 - 7216*sqrt(13)'))   # nothing stated is left
        self.assertFalse(math_right(text, '899940 + 7216*sqrt(13)'))
        self.assertTrue(math_right('</think>\n\nIs it $\\boxed{5}$?\n\nYes: \\boxed{5}', '5'))

    def test_two_values_boxed_on_the_last_line_is_hedged(self):
        """Round 9 dm_mul_div_longer-5942#1: `The final answer is $\\boxed{275}$ or $\\boxed{-275}$.` was scored right."""
        from tools.igc.standard_score import math_right
        text = '</think>\n\nThe final answer is $\\boxed{275}$ or $\\boxed{-275}$.\n'
        self.assertFalse(math_right(text, '-275'))
        self.assertFalse(math_right(text, '275'))
        self.assertTrue(math_right('</think>\n\nSo $\\boxed{275}$, that is $\\boxed{275}$.', '275'))   # the same value twice

    def test_a_vector_with_decimals_for_fractions(self):
        """Round 9 stdmath-2aff3e30#0: `(0.2, -3.6)` for gold `(1/5, -18/5)` was scored wrong."""
        from tools.igc.standard_score import math_right
        gold = '\\begin{pmatrix}1/5\\\\-18/5\\end{pmatrix}'
        self.assertTrue(math_right('</think>\n\n\\boxed{\\begin{pmatrix} 0.2 \\\\ -3.6 \\end{pmatrix}}<|im_end|>', gold))
        self.assertFalse(math_right('</think>\n\n\\boxed{\\begin{pmatrix} 0.2 \\\\ 3.6 \\end{pmatrix}}<|im_end|>', gold))
        self.assertFalse(math_right('</think>\n\n\\boxed{\\begin{pmatrix} 0.2 \\end{pmatrix}}<|im_end|>', gold))
        gold = '\\begin{pmatrix}1/5\\-18/5\\end{pmatrix}'   # the stored gold: rows split by a lone backslash
        self.assertTrue(math_right('</think>\n\n\\boxed{\\begin{pmatrix} 0.2 \\\\ -3.6 \\end{pmatrix}}<|im_end|>', gold))
        self.assertFalse(math_right('</think>\n\n\\boxed{\\begin{pmatrix} 0.2 \\\\ 3.6 \\end{pmatrix}}<|im_end|>', gold))

    def test_an_inequality_for_an_interval(self):
        """Round 9 stdmath-9f7f1563#0: `3 < \\lambda \\le 4` for gold `(3,4]` was scored wrong."""
        from tools.igc.standard_score import math_right
        self.assertTrue(math_right('</think>\n\n\\boxed{3 < \\lambda \\le 4}<|im_end|>', '(3,4]'))
        self.assertTrue(math_right('</think>\n\n\\boxed{3 \\leq x < 4}', '[3,4)'))
        self.assertFalse(math_right('</think>\n\n\\boxed{3 \\le \\lambda \\le 4}', '(3,4]'))
        self.assertFalse(math_right('</think>\n\n\\boxed{3 < \\lambda < 5}', '(3,4]'))


class NormalizeFrac(unittest.TestCase):
    r"""A \frac argument may be one token, not a braced group (`\frac9{19}`, `\frac12`, `\dfrac43`, `\frac{9}5`): TeX reads the next
    token as the argument. Each spelling normalizes to the braced form. MATH-500 writes them in golds (stdmath-d308b5bb, `\frac9{19}`)."""
    def n(self, s):
        from tools.igc.standard_score import normalize_math
        return normalize_math(s)

    def test_bare_first_argument_braced_second(self):
        self.assertEqual(self.n(r'\frac9{19}'), r'\frac{9}{19}')
        self.assertEqual(self.n(r'-\frac3{4}'), r'-\frac{3}{4}')
        self.assertEqual(self.n(r'\dfrac1{100}'), r'\frac{1}{100}')
        self.assertEqual(self.n(r'\tfrac7{12}'), r'\frac{7}{12}')

    def test_both_bare(self):
        self.assertEqual(self.n(r'\frac12'), r'\frac{1}{2}')
        self.assertEqual(self.n(r'\dfrac43'), r'\frac{4}{3}')
        self.assertEqual(self.n(r'\tfrac 12'), r'\frac{1}{2}')

    def test_braced_first_bare_second(self):
        self.assertEqual(self.n(r'\frac{9}5'), r'\frac{9}{5}')
        self.assertEqual(self.n(r'\dfrac{10}3'), r'\frac{10}{3}')

    def test_braced_both_unchanged(self):
        self.assertEqual(self.n(r'\frac{9}{19}'), r'\frac{9}{19}')
        self.assertEqual(self.n(r'\frac{\sqrt{3}}{2}'), r'\frac{\sqrt{3}}{2}')

    def test_inside_an_expression(self):
        self.assertEqual(self.n(r'2+\frac9{19}'), r'2+\frac{9}{19}')
        self.assertEqual(self.n(r'\frac12+\frac13'), r'\frac{1}{2}+\frac{1}{3}')
        self.assertEqual(self.n(r'\frac{\pi}2'), r'\frac{\pi}{2}')
        self.assertEqual(self.n(r'\frac\pi2'), r'\frac{\pi}{2}')

    def test_nested(self):
        self.assertEqual(self.n(r'\frac{\frac12}{3}'), r'\frac{\frac{1}{2}}{3}')
        self.assertEqual(self.n(r'\frac{1}{\frac34}'), r'\frac{1}{\frac{3}{4}}')
        self.assertEqual(self.n(r'\frac{\dfrac9{19}}2'), r'\frac{\frac{9}{19}}{2}')

    def test_every_spelling_is_one_value(self):
        from tools.igc.standard_score import math_right, math_value
        for s in (r'\frac9{19}', r'\dfrac9{19}', r'\frac{9}{19}', '9/19'):
            self.assertEqual(math_value(self.n(s)), math_value('9/19'), s)
            self.assertTrue(math_right('</think>\n\n\\boxed{\\frac{9}{19}}', s), s)
            self.assertTrue(math_right('</think>\n\n\\boxed{' + s + '}', r'\frac9{19}'), s)
        self.assertFalse(math_right('</think>\n\n\\boxed{\\frac{9}{20}}', r'\frac9{19}'))


class NormalizeEquation(unittest.TestCase):
    """`x = 5` answers 5: a name on the left labels the value on the right, and the label is dropped. An equation among variables is
    itself the answer (a plane, a line, a curve): reducing `5x - 7y + 11z + 4 = 0` to `0` keeps nothing of it (stdmath-0d9f1bfd)."""
    def n(self, s):
        from tools.igc.standard_score import normalize_math
        return normalize_math(s)

    def test_an_equation_answer_is_kept(self):
        self.assertEqual(self.n('5x - 7y + 11z + 4 = 0'), '5x-7y+11z+4=0')
        self.assertEqual(self.n('x^2 + y^2 = 4'), 'x^2+y^2=4')
        self.assertEqual(self.n('2x - y + 3z = 7'), '2x-y+3z=7')
        self.assertEqual(self.n(r'\frac{x}{2} + y = 1'), r'\frac{x}{2}+y=1')

    def test_a_label_is_dropped(self):
        for label, value in (('x', '5'), ('x', r'\frac{3}{4}'), (r'\theta', '30'), ('a_1', '7'), ('k', '-2'), ('f(x)', 'x^2+1'),
                             ('(x, y)', '(1, 2)'), ('AB', '12'), (r'\mathbf{v}', r'\begin{pmatrix} 1 \\ 2 \end{pmatrix}'),
                             ("f'(x)", '2x'), ('f^{-1}(x)', r'\frac{x-1}{2}'), ('x_{1}', '3')):
            self.assertEqual(self.n(f'{label} = {value}'), self.n(value), label)

    def test_a_label_on_a_line_or_curve_is_dropped_on_both_sides(self):
        # `y = 2x + 3` is a label and its value: gold and answer both lose `y =`, so they still meet
        self.assertEqual(self.n('y = 2x + 3'), '2x+3')
        from tools.igc.standard_score import math_right
        self.assertTrue(math_right('</think>\n\n\\boxed{y = 2x + 3}', 'y=2x+3'))

    def test_a_computation_keeps_its_last_value(self):
        self.assertEqual(self.n('2 + 3 = 5'), '5')
        self.assertEqual(self.n(r'\frac{1}{2} = 0.5'), '0.5')
        self.assertEqual(self.n('x = 2 + 3 = 5'), '5')
        self.assertEqual(self.n(r'\sqrt{2}\cdot\sqrt{8} = 4'), '4')
        self.assertEqual(self.n(r'\text{Total} = 12'), '12')

    def test_scoring_an_equation_answer(self):
        from tools.igc.standard_score import math_right
        gold = '5x - 7y + 11z + 4 = 0'
        self.assertTrue(math_right('</think>\n\n\\boxed{5x - 7y + 11z + 4 = 0}', gold))
        self.assertFalse(math_right('</think>\n\n\\boxed{0}', gold))
        self.assertFalse(math_right('</think>\n\n\\boxed{x + y + z = 0}', gold))

    def test_an_equation_answered_for_a_value_keeps_its_value(self):
        # the gold says what kind of answer was asked: against a value, the equation's value side is the answer
        from tools.igc.standard_score import math_right
        self.assertTrue(math_right('</think>\n\n\\boxed{a + b = 7}', '7'))
        self.assertTrue(math_right('</think>\n\n\\boxed{m + n = \\frac{9}{19}}', '\\frac9{19}'))
        self.assertFalse(math_right('</think>\n\n\\boxed{a + b = 8}', '7'))


if __name__ == '__main__':
    unittest.main()
