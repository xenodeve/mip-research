"""Tests for tools/igc/question_work.py: the working put after the fixed-question line (`--question-work`)."""
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'pc'))


def checked(line):
    """Gate 3's own check of one line (sympy, not the Fraction the working is computed with)."""
    from gate3_values import value_right
    expr, value = line.rsplit(' = ', 1)
    return value_right(dict(what='inline value', expr=expr, value=value), '')


class WorkTests(unittest.TestCase):
    def test_every_line_is_true_and_the_last_is_the_value(self):
        from tools.igc.question_work import work_lines
        for expr, value in (('(1/(-3) + 69/(-63))/((-42)/(-294)) + ((-61580)/(-33869))/((-4)/(-286))', 120),
                            ('(18/4)/(11/(-264)*6)*1/((-25)/((-3025)/(-44))*1/(-4))', -198),
                            ('(62838630)/(-114)', Fraction(-10473105, 19)),
                            ('2^5 - 3*(-7)', 53)):
            lines = work_lines(expr, value)
            self.assertTrue(lines, expr)
            for line in lines:
                self.assertIs(checked(line), True, line)
            self.assertEqual(Fraction(lines[-1].rsplit(' = ', 1)[1]) if '/' in lines[-1].rsplit(' = ', 1)[1] else
                             Fraction(lines[-1].rsplit(' = ', 1)[1]), Fraction(value), expr)

    def test_an_integer_division_gets_its_reduction(self):
        from tools.igc.question_work import work_lines
        self.assertEqual(work_lines('(62838630)/(-114)'), ['gcd(62838630, 114) = 6', '62838630/6 = 10473105', '114/6 = 19',
                                                           '19*551216 + 1 = 10473105', '62838630/(-114) = -10473105/19'])
        self.assertEqual(work_lines('(-22052)/(7)'), ['gcd(22052, 7) = 1', '7*3150 + 2 = 22052', '(-22052)/7 = -22052/7'])
        # inside a longer expression: the reduction, not the remainder (that is the whole value's mixed number only)
        self.assertNotIn('21*1 + 2 = 23', work_lines('69/(-63) + 1'))
        self.assertIn('gcd(69, 63) = 3', work_lines('69/(-63) + 1'))

    def test_no_working_for_what_it_does_not_spell(self):
        from tools.igc.question_work import work_lines
        for expr in ('\\sqrt{12}*3', '2^(1/2)', 'x + 1', '3', '(-3)', ''):
            self.assertEqual(work_lines(expr), [], expr)
        self.assertEqual(work_lines('2*240', 481), [])   # a working that does not end at the line's value is never put
        self.assertEqual(work_lines('1/0 + 2'), [])

    def test_identity_steps_are_left_out(self):
        from tools.igc.question_work import work_lines
        self.assertEqual(work_lines('(-18)*1/(1/11) + 2'), ['(-18)/(1/11) = -198', '(-198)+2 = -196'])

    def test_one_line_is_the_question_line_again(self):
        from tools.igc.question_work import work_lines
        self.assertEqual(work_lines('(-18)*1/(1/11)'), [])     # `1/11` is no step and `*1` adds nothing: one line left
        self.assertEqual(work_lines('(-59340)/(-5)'), [])      # an integer quotient: the line itself
        self.assertEqual(work_lines('(-171)/(2221234)'), ['gcd(171, 2221234) = 1', '(-171)/2221234 = -171/2221234'])


if __name__ == '__main__':
    unittest.main()
