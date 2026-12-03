"""I9 as wired: the guard on the fixed-question line and the closing line, and the `=` reader's bare angle (found by I9)."""
import unittest
from unittest import mock

from tools.igc import mip_planner, tir4b

C6 = (r'171 / 2221234 \times 10^6', '171/2221234000000')   # a value the second evaluator reads as 85500000/1110617


class _Arm:
    def __init__(self, policy):
        self.two_evaluators, self.question_line, self.letter_count = policy, True, False
        self.closing_line, self.channel = True, True


class _Rollout:
    """What Planner.at_start and Rollout.closing_line_at_loop touch."""

    def __init__(self, policy):
        self.arm, self.events, self.out, self.dcount = _Arm(policy), [], [], {}
        self.closing_lined, self.steer_queue, self.close_after_quote = False, [], False
        self.row = dict(question='What is 171 / 2221234 * 10^6?')

    def count(self, mechanism, what):
        tir4b.Rollout.count(self, mechanism, what)

    def queue_steer(self, item):   # closing_line_at_loop queues through it since 9ca40e8 (2026-11-26)
        tir4b.Rollout.queue_steer(self, item)

    def model_tokens(self):
        return 0

    def text(self):
        return 'x\n'

    def inject(self, text, kind):
        self.out.append(text)


class QuestionLine(unittest.TestCase):
    def test_refused_when_the_evaluators_differ(self):
        for policy in ('lenient', 'strict'):
            r = _Rollout(policy)
            with mock.patch.object(mip_planner, 'fixed_line', return_value=C6):
                self.assertIsNone(mip_planner.Planner(r, ()).at_start('What is it?'))
            self.assertEqual(r.dcount['question line'], {'declined: two evaluators differ': 1})
            self.assertEqual(r.events[0]['kind'], 'two evaluators refused')

    def test_off_reads_nothing(self):
        r = _Rollout(None)
        with mock.patch.object(mip_planner, 'fixed_line', return_value=C6), \
                mock.patch.object(mip_planner.Planner, '_plan', return_value='plan') as plan:
            self.assertEqual(mip_planner.Planner(r, ()).at_start('What is it?'), 'plan')
        self.assertEqual(plan.call_args[0][0], f'{C6[0]} = {C6[1]}\n')
        self.assertEqual((r.dcount, r.events), ({}, []))


class ClosingLine(unittest.TestCase):
    def test_refused_when_the_evaluators_differ(self):
        r = _Rollout('lenient')
        with mock.patch.object(mip_planner, 'closing_line', return_value=(C6[0], C6[1], None)):
            self.assertFalse(tir4b.Rollout.closing_line_at_loop(r))
        self.assertEqual(r.steer_queue, [])
        self.assertEqual(r.dcount['closing line'], {'declined: two evaluators differ': 1})
        self.assertEqual([e['kind'] for e in r.events], ['two evaluators refused'])

    def test_kept_when_they_agree_or_off(self):
        for policy in ('lenient', None):
            r = _Rollout(policy)
            with mock.patch.object(mip_planner, 'closing_line', return_value=('2 \\times 240', '480', None)):
                self.assertTrue(tir4b.Rollout.closing_line_at_loop(r))
            self.assertEqual(r.steer_queue, [('2 \\times 240 = 480\n', 'closing line', '2 \\times 240', '480')])


class BareAngle(unittest.TestCase):
    """The `=` reader refuses an angle with no degree sign and no pi, in a text that works in degrees too (as --approx-put does)."""

    def read(self, before):
        return tir4b.inline_found(before, use_mathbackend=True)

    def test_bare_angle_refused_in_a_degree_text(self):
        text = 'The angle is $45^\\circ$. So $r \\sin(45) = r \\implies \\sin(45) '
        self.assertIsNone(self.read(text))
        self.assertIsNone(self.read('The triangle has a 30 degree angle. $\\tan(45) '))

    def test_an_angle_with_its_unit_is_read(self):
        self.assertEqual(self.read('So $\\sin 45^\\circ '), ('\\sin 45^\\circ', '\\frac{\\sqrt{2}}{2}'))
        self.assertEqual(self.read('So $\\sin(\\pi/4) ')[1], '\\frac{\\sqrt{2}}{2}')


if __name__ == '__main__':
    unittest.main()
