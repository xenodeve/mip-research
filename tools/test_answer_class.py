"""Tests for tools/igc/answer_class.py (master plan I7: three classes of answer, never pooled)."""
import unittest

from tools.igc.answer_class import (
    CLASSES,
    GUIDED_BY_SOFTWARE,
    MODEL_OWN,
    WRITTEN_BY_SOFTWARE,
    classify_answer,
    summarize_classes,
)


class AnswerClassTests(unittest.TestCase):
    def test_model_own_no_events(self):
        rec = dict(text='Thinking...\n</think>\nFinal answer: $\\boxed{42}$.', events=[], right=True)
        self.assertEqual(classify_answer(rec), MODEL_OWN)

    def test_model_own_intermediate_touches_only(self):
        rec = dict(
            text='6 * 7 = 42\n42 + 1 = 43\n</think>\n$\\boxed{43}$',
            events=[dict(kind='inline value', expr='6 * 7', value='42')],
            right=True,
        )
        self.assertEqual(classify_answer(rec), MODEL_OWN)

    def test_guided_by_software_exact_and_equivalent_form(self):
        rec_exact = dict(
            text='2 * 240 = 480\n</think>\n$\\boxed{480}$',
            events=[dict(kind='steered value', what='question value', expr='2 * 240', value='480', done=True)],
            right=True,
        )
        self.assertEqual(classify_answer(rec_exact), GUIDED_BY_SOFTWARE)

        # Equivalent rational spelling (-725684640/7 vs -\frac{725684640}{7})
        rec_equiv = dict(
            text='...\n</think>\n$\\boxed{-\\frac{725684640}{7}}$',
            events=[dict(kind='question line', expr='...', value='-725684640/7')],
            right=True,
        )
        self.assertEqual(classify_answer(rec_equiv), GUIDED_BY_SOFTWARE)

    def test_model_program_run_is_guided_by_software(self):
        # G7 (the developer, 2026-11-25): the model wrote the program, software ran it and computed the value
        for shown in ('480', 'x = 480', 'answer: 480\n'):
            rec = dict(text='```python\nprint(2*240)\n```\n</think>\n$\\boxed{480}$',
                       events=[dict(kind='output', by='model', ok=True, shown=shown)], right=True)
            self.assertEqual(classify_answer(rec), GUIDED_BY_SOFTWARE, shown)

    def test_model_program_run_that_failed_or_differs_is_model_own(self):
        for ev in (dict(kind='output', by='model', ok=False, shown='480'),
                   dict(kind='output', by='forced', ok=True, shown='481'),
                   dict(kind='output', by='model', ok=True, shown='')):
            rec = dict(text='...\n</think>\n$\\boxed{480}$', events=[ev], right=True)
            self.assertEqual(classify_answer(rec), MODEL_OWN, ev)

    def test_dropped_or_withheld_plan_does_not_mark_guided(self):
        for flag in ('dropped', 'withheld', 'refused', 'declined'):
            rec = dict(
                text='...\n</think>\n$\\boxed{480}$',
                events=[dict(kind='steered value', expr='2*240', value='480', **{flag: True})],
                right=True,
            )
            self.assertEqual(classify_answer(rec), MODEL_OWN, flag)

    def test_written_by_software_takes_precedence(self):
        for kind in ('verified close', 'exact answer'):
            rec = dict(
                text='...\n</think>\n$\\boxed{480}$',
                events=[
                    dict(kind='inline value', expr='2*240', value='480'),
                    dict(kind=kind, expr='2*240', value='480'),
                ],
                right=True,
            )
            self.assertEqual(classify_answer(rec), WRITTEN_BY_SOFTWARE, kind)

    def test_summarize_classes(self):
        recs = [
            dict(text='</think>\n$\\boxed{1}$', events=[], right=True),
            dict(text='</think>\n$\\boxed{2}$', events=[], right=False),
            dict(text='</think>\n$\\boxed{480}$', events=[dict(kind='steered value', value='480', done=True)], right=True),
            dict(text='</think>\n$\\boxed{7}$', events=[dict(kind='verified close', value='7')], right=True),
        ]
        summary = summarize_classes(recs)
        self.assertEqual(tuple(summary.keys()), CLASSES)
        self.assertEqual(summary[MODEL_OWN], dict(answers=2, right=1))
        self.assertEqual(summary[GUIDED_BY_SOFTWARE], dict(answers=1, right=1))
        self.assertEqual(summary[WRITTEN_BY_SOFTWARE], dict(answers=1, right=1))

    def test_an_equation_answer_against_a_value(self):
        """normalize_math keeps an equation among variables (ERRATA MR-56): against a value, its value side is compared."""
        from tools.igc.answer_class import _values_equal
        self.assertTrue(_values_equal('a + b = 7', '7'))
        self.assertTrue(_values_equal(r'\frac9{19}', r'\frac{9}{19}'))
        self.assertFalse(_values_equal('5x - 7y + 11z + 4 = 0', '4'))
        self.assertTrue(_values_equal('5x - 7y + 11z + 4 = 0', '5x-7y+11z+4=0'))


if __name__ == '__main__':
    unittest.main()
