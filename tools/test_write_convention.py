"""Tests for --write-convention (2026-11-26): the writing convention MIP reads, led in the model's own voice inside the thinking.

The rules under test (AGENTS.md, "The model may be led to write its mathematics in a form MIP reads" and "An intervention is
written as the model's own thinking, not as a voice from outside"): the convention names no method and no kind of question; the
default (`think`) is one first-person sentence at the start of the thinking, steered through the channel under --channel and
written as the start of the thinking otherwise; `system` is the system line, kept as the comparison arm only. Where the thinking
opens is read from the chat template, never from a string written per model.
"""
import argparse
import re
import unittest
from unittest import mock

from tools.igc import mip_planner, tir4b
from tools.test_sandbox_available import HINT_WORDS
from tools.test_igc_tir4b import IDS, ROW, TOK


def args(**kw):
    a = dict(write_convention=None, system='', sandbox_available=None, no_think=False)
    a.update(kw)
    return argparse.Namespace(**a)


class Text(unittest.TestCase):
    def assert_no_hint(self, text):
        low = text.lower()
        for w in HINT_WORDS:
            self.assertIsNone(re.search(r'\b' + re.escape(w) + r'\b', low), f'{w!r} in {text!r}')

    def test_both_texts_name_no_method_or_question(self):
        self.assert_no_hint(tir4b.WRITE_CONVENTION_THINK)
        self.assert_no_hint(tir4b.WRITE_CONVENTION_SYSTEM)

    def test_think_is_first_person_and_one_line(self):
        t = tir4b.WRITE_CONVENTION_THINK
        self.assertTrue(t.startswith('I will '))
        self.assertTrue(t.endswith('\n'))
        self.assertEqual(t.count('\n'), 1)

    def test_both_state_the_three_parts(self):
        for t in (tir4b.WRITE_CONVENTION_THINK, tir4b.WRITE_CONVENTION_SYSTEM):
            self.assertIn('own line in LaTeX', t)
            self.assertIn('Let $x$ = ...', t)
            self.assertIn('$x = v$', t)

    def test_no_tag_or_label_marks_the_text(self):
        """No bracket or label marks software's tokens (the record marks them)."""
        self.assertNotRegex(tir4b.WRITE_CONVENTION_THINK, r'^[\[(<]|MIP|software|note')


class Flag(unittest.TestCase):
    def test_off_changes_nothing(self):
        a = args()
        before = dict(vars(a))
        tir4b.write_convention(a)
        self.assertEqual(vars(a), before)

    def test_system_puts_the_line_as_the_system_turn(self):
        a = tir4b.write_convention(args(write_convention='system'))
        self.assertEqual(a.system, tir4b.WRITE_CONVENTION_SYSTEM)

    def test_think_leaves_the_system_turn_empty(self):
        a = tir4b.write_convention(args(write_convention='think'))
        self.assertEqual(a.system, '')

    def test_not_with_a_system_turn_of_its_own(self):
        for mode in ('think', 'system'):
            with self.subTest(mode=mode), self.assertRaises(SystemExit) as e:
                tir4b.write_convention(args(write_convention=mode, system='Think carefully.'))
            self.assertIn('--system', str(e.exception))

    def test_system_not_with_sandbox_available(self):
        """`system` and --sandbox-available both write the system turn: refused. `think` with it is the combined arm `best` of
        session 3 (the developer's test plan, 2026-11-26): allowed, and the system turn is the availability's alone (before that
        plan both modes were refused here, one change per arm)."""
        with self.assertRaises(SystemExit) as e:
            tir4b.write_convention(args(write_convention='system', sandbox_available='tool'))
        self.assertIn('--sandbox-available', str(e.exception))
        for mode in ('tool', 'fence'):
            with self.subTest(mode=mode):
                a = tir4b.write_convention(args(write_convention='think', sandbox_available=mode))
                self.assertEqual(a.system, '')
                a.execute, a.native_tool = True, False
                for k in tir4b.AVAILABLE_REFUSED:
                    setattr(a, k, None)
                tir4b.sandbox_available(a)
                self.assertEqual(a.system, tir4b.AVAILABLE_FENCE if mode == 'fence' else '')

    def test_think_needs_a_thinking(self):
        with self.assertRaises(SystemExit) as e:
            tir4b.write_convention(args(write_convention='think', no_think=True))
        self.assertIn('--no-think', str(e.exception))

    def test_unknown_mode(self):
        with self.assertRaises(SystemExit):
            tir4b.write_convention(args(write_convention='label'))

    def test_the_command_line(self):
        base = ['run', '--model', 'none', '--rows', 'none', '--out', 'none']
        with self.assertRaises(SystemExit) as e:   # argparse: not one of the two modes
            tir4b.main(base + ['--write-convention', 'label'])
        self.assertEqual(e.exception.code, 2)
        with self.assertRaises(SystemExit) as e:   # refused at run()'s first lines, before the tokenizer loads
            tir4b.main(base + ['--write-convention', '--system', 'x'])
        self.assertIn('--system', str(e.exception))
        with self.assertRaises(SystemExit) as e:
            tir4b.main(base + ['--write-convention', 'system', '--sandbox-available', 'tool'])
        self.assertIn('--sandbox-available', str(e.exception))

    def test_bare_flag_means_think(self):
        seen = {}
        with mock.patch.object(tir4b, 'run', side_effect=lambda a: seen.update(mode=a.write_convention)):
            tir4b.main(['run', '--model', 'none', '--rows', 'none', '--out', 'none', '--write-convention'])
            self.assertEqual(seen['mode'], 'think')
            tir4b.main(['run', '--model', 'none', '--rows', 'none', '--out', 'none'])
            self.assertIsNone(seen['mode'])


class _Tmpl:
    """A chat template as Qwen3.5's renders it: thinking on opens `<think>\\n`; off closes an empty thinking."""
    def __init__(self, opens=True):
        self.opens = opens

    def apply_chat_template(self, msgs, tokenize=False, add_generation_prompt=True, enable_thinking=True, **kw):
        head = ''.join(f'<|im_start|>{m["role"]}\n{m["content"]}<|im_end|>\n' for m in msgs) + '<|im_start|>assistant\n'
        if not self.opens:
            return head
        return head + ('<think>\n' if enable_thinking else '<think>\n\n</think>\n\n')


class ThinkingOpens(unittest.TestCase):
    MSGS = [{'role': 'user', 'content': 'q'}]

    def test_read_from_the_template(self):
        self.assertTrue(tir4b.thinking_opens(_Tmpl(), self.MSGS))

    def test_a_template_with_no_thinking(self):
        self.assertFalse(tir4b.thinking_opens(_Tmpl(opens=False), self.MSGS))

    def test_another_mark_is_read_as_well(self):
        """Nothing in the reading names `<think>`: a template with another mark is read the same way."""
        class Other(_Tmpl):
            def apply_chat_template(self, msgs, enable_thinking=True, **kw):
                head = 'A:'
                return head + ('[[plan]]' if enable_thinking else '[[plan]][[/plan]]')
        self.assertTrue(tir4b.thinking_opens(Other(), self.MSGS))


class _Arm:
    def __init__(self, convention, question_line=False):
        self.write_convention, self.question_line, self.letter_count = convention, question_line, False
        self.two_evaluators, self.channel = None, True


class _R:
    def __init__(self, convention, question_line=False):
        self.arm, self.events, self.dcount = _Arm(convention, question_line), [], {}


class ChannelStart(unittest.TestCase):
    def plan_text(self, r, fixed=None):
        with mock.patch.object(mip_planner, 'fixed_line', return_value=fixed), \
                mock.patch.object(mip_planner.Planner, '_plan', side_effect=lambda *a, **k: a) as plan:
            got = mip_planner.Planner(r, ()).at_start('What is it?')
        return got, plan

    def test_think_steers_the_sentence_first(self):
        got, _ = self.plan_text(_R('think'))
        text, kind, ban, expr, value = got
        self.assertEqual(text, tir4b.WRITE_CONVENTION_THINK)
        self.assertEqual(kind, 'write convention')
        self.assertEqual((expr, value), ('', ''))   # no value: the class of the answer is not touched

    def test_with_the_question_line_the_sentence_comes_first_and_the_value_is_the_lines(self):
        got, _ = self.plan_text(_R('think', question_line=True), fixed=('2 \\times 240', '480'))
        text, kind, ban, expr, value = got
        self.assertEqual(text, tir4b.WRITE_CONVENTION_THINK + '2 \\times 240 = 480\n')
        self.assertEqual(kind, 'write convention + question line')
        self.assertEqual((expr, value), ('2 \\times 240', '480'))

    def test_system_and_off_steer_nothing(self):
        for mode in (None, 'system'):
            got, plan = self.plan_text(_R(mode))
            self.assertIsNone(got)
            plan.assert_not_called()


class TextStart(unittest.TestCase):
    """Without the channel the sentence is written as the start of the thinking: the first tokens after the prompt."""
    def test_written_first_and_recorded(self):
        arm = tir4b.Arm()
        arm.write_convention = 'think'
        r = tir4b.Rollout(ROW, 0, [1, 2, 3], arm, IDS, TOK, seed=1)
        self.assertEqual(TOK.decode(r.out), tir4b.WRITE_CONVENTION_THINK)
        self.assertEqual(r.spans, [[0, len(r.out), 'write convention']])
        self.assertEqual(r.events[0]['kind'], 'write convention')
        self.assertNotIn('value', r.events[0])

    def test_under_the_channel_nothing_is_written_here(self):
        arm = tir4b.Arm(channel=True)
        arm.write_convention = 'think'
        r = tir4b.Rollout(ROW, 0, [1, 2, 3], arm, IDS, TOK, seed=1)
        self.assertEqual(r.out, [])

    def test_off_and_system_write_nothing(self):
        for mode in (None, 'system'):
            arm = tir4b.Arm()
            arm.write_convention = mode
            self.assertEqual(tir4b.Rollout(ROW, 0, [1, 2, 3], arm, IDS, TOK, seed=1).out, [])
        self.assertEqual(tir4b.Rollout(ROW, 0, [1, 2, 3], tir4b.Arm(), IDS, TOK, seed=1).out, [])


if __name__ == '__main__':
    unittest.main()
