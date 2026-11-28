"""A decimal with no digit before its point, right after what ends an operand, has no single reading (2026-11-28).

`(2+3).5` is a product with 0.5 or a full stop and a new number; `10^{-5}.71` is 7.1e-6 or 10^{-5.71}; `90^\\circ.5` is 90.5 or 45. The
readers read each as one value and put it (bed 4, the stack replay at dm_div_big-2783#0: `7.698423489 \\times 10^{-5}.71 \\times 10^{-5}
/ 2.22`, software's put joined to the rest of a stored number). A put must be true under every reading, so every reader that puts or
checks a value refuses it (mathexpr.point_after_operand; second_eval's own copy). A leading-point decimal where an operand may begin is
still read: `.5`, `-.5`, `x = .5`, `3 \\cdot .5`, `|.5 - 1|`.
"""
import unittest

from tools.igc import approx_put, closed_relation, exactexpr, mathexpr, second_eval, tir4b, unified_detect

GLUED = [r'10^{-5}.71', r'2^{3}.5', r'(2+3).5', r'(2+3) .5', r'[2+3].5', r'\left(2+3\right).5', r'(2+3)\,.5', r'3!.5', r'\sqrt{4}.5',
         r'\frac{1}{2}.5', r'{2}.5', r'(2+3)^{2}.5', r'\left|-2\right|.5', r'\lceil 2.5 \rceil.5', r'\lfloor 2.5 \rfloor.5', r'90^\circ.5',
         r'90^{\circ}.5', r'(2+3) .5 + 1', r'(2+3)\,.5 + 1',
         r'7.698423489 \times 10^{-5}.71 \times 10^{-5} / 2.22']   # the text of dm_div_big-2783#0
STILL_READ = {r'0.5 + 1': '3/2', r'-.5 + 1': '1/2', r'3 \cdot .5': '3/2', r'(2+3) \cdot 0.5': '5/2', r'.5 + .25': '3/4', r'2 + .5': '5/2',
              r'(1+1)\times.5': '1', r'|.5 - 1|': '1/2', r'(2+3) \cdot .5': '5/2', r'x = .5 + 1': '3/2'}


class PointAfterOperand(unittest.TestCase):
    def test_the_rule(self):
        refused = ['(2+3).5', '(2+3) .5', '(2+3)\\,.5', '(2+3)~.5', '(2+3)\\ .5', '[2].5', '{2}.5', '3!.5', '2 .5', '90°.5', '|-2|.5',
                   '\\rfloor.5', '\\rceil .5', '\\rvert.5', '⟧.5']
        for t in refused:
            self.assertTrue(mathexpr.point_after_operand(t, t.rindex('.')), t)
        read = ['.5', '-.5', 'x = .5', '3 \\cdot .5', '(.5', '|.5 - 1|', '2 + .5', '3 \\times .5', '\\sin .5']
        for t in read:
            self.assertFalse(mathexpr.point_after_operand(t, t.index('.')), t)


class GluedPointRefused(unittest.TestCase):
    def test_approx_reader(self):
        for t in GLUED:
            self.assertIsNone(approx_put.approx_found('so ' + t + ' '), t)

    def test_equals_reader_and_inline_calc(self):
        for t in GLUED:
            self.assertIsNone(mathexpr.expression_before('so ' + t), t)
            self.assertIsNone(unified_detect.expression_before_exact('so ' + t), t)
            self.assertIsNone(unified_detect.expression_before_with_mathbackend('so ' + t), t)
            self.assertIsNone(tir4b.inline_found('so ' + t + ' ', use_mathbackend=True), t)
            self.assertIsNone(tir4b.inline_found('so ' + t + ' '), t)

    def test_evaluators(self):
        for t in GLUED:
            self.assertIsNone(mathexpr.evaluate(t), t)
            self.assertIsNone(exactexpr.evaluate(t), t)
            self.assertIsNone(unified_detect.evaluate_exact(t), t)

    def test_tokenizers_name_the_refusal(self):
        with self.assertRaisesRegex(mathexpr._NotExact, 'right after an operand'):
            mathexpr._tokens('(2+3).5')
        with self.assertRaisesRegex(exactexpr.NotExact, 'right after an operand'):
            exactexpr._tokens('10^{-5}.71')

    def test_second_evaluator(self):
        for t in [r'10^{-5}.71', r'2^{3}.5', r'(2+3).5', r'(2+3) .5', r'[2+3].5', r'3!.5', r'\frac{1}{2}.5', r'\frac{1}{2} .5', r'|-2|.5',
                  r'90^\circ.5', r'(2+3) .5 + 1', r'7.698423489 \times 10^{-5}.71 \times 10^{-5} / 2.22']:
            with self.assertRaisesRegex(second_eval.NotRead, 'right after an operand'):
                second_eval.evaluate2(t)

    def test_closed_relation_gives_no_verdict(self):
        for t in [r'(12).5 \equiv 5 \pmod 4', r'(12).5 > 15']:
            self.assertFalse([v for v in closed_relation.check_line(t) if v.status in ('true', 'false')], t)
        self.assertEqual([v.status for v in closed_relation.check_line(r'12 > 15')], ['false'])   # the reader itself still reads

    def test_closed_equation_gives_no_verdict(self):
        from tools.igc import closed_equation   # reads integers only: unchanged by the rule, guarded here
        self.assertEqual([v.status for v in closed_equation.check_line(r'2^{3} \cdot 5 = 41')], ['false'])
        for t in [r'2^{3}.5 = 41', r'(12).5 = 7', r'10^{-5}.71 = 7']:
            self.assertEqual(closed_equation.check_line(t), [], t)


class LeadingPointStillRead(unittest.TestCase):
    def test_where_an_operand_may_begin(self):
        from fractions import Fraction
        for t, want in STILL_READ.items():
            want = Fraction(want)
            if not t.startswith('x'):
                self.assertEqual(mathexpr.evaluate(t), want, t)
                self.assertEqual(unified_detect.evaluate_exact(t), want, t)
                self.assertEqual(second_eval.evaluate2(t), want, t)
            if t.startswith('|'):
                continue   # the `=` reader starts no value at a bar, before and after the rule
            got = mathexpr.expression_before('so ' + t)
            self.assertIsNotNone(got, t)
            self.assertEqual(got[1], want, t)
        self.assertEqual(mathexpr.evaluate('.5'), Fraction(1, 2))
        self.assertEqual(approx_put.approx_found(r'so 3 \cdot .5 '), (r'3 \cdot .5', '1.5'))
        self.assertEqual(approx_put.approx_found(r'so (2+3) \cdot 0.5 '), (r'(2+3) \cdot 0.5', '2.5'))
        self.assertEqual(mathexpr.evaluate(r'90^\circ - 30^\circ'), 60)


if __name__ == '__main__':
    unittest.main()
