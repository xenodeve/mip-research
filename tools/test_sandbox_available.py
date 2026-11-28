"""Tests for --sandbox-available (2026-11-26): the Sandbox made available, never forced, with no hint sentence.

The rule under test (docs/plans/2026-11-26-reasoning-guidance-lines.md, line 2, proposed): the model may be told that the tool exists
and how it is called; nothing may say when to use it, which question needs it, or what to compute. A block forced open with a
sentence stays a hint, so every flag that forces, hints, steers a fence or closes after a run is refused with it.
"""
import argparse
import re
import unittest

from tools.igc import tir4b

# Words that would make the availability text a hint of content: advice on when to use the tool, a method, a kind of question, or
# what to compute. Fixed from the rule's statement before the texts were written (not fitted to them).
HINT_WORDS = ('compute', 'computing', 'calculate', 'calculation', 'check', 'verify', 'search', 'solve', 'enumerate', 'count',
              'equation', 'question', 'problem', 'answer', 'math', 'arithmetic', 'number', 'hand', 'instead', 'should', 'must',
              'need', 'use', 'when you', 'whenever', 'try', 'test', 'prefer', 'better', 'tedious', 'loop', 'wrong', 'correct')


def args(**kw):
    a = dict(sandbox_available=None, execute=False, native_tool=False, system='', force_after=0, hint_calc=False, loop_hint=False,
             loop_block=False, verify_gate=False, close_fit=False, close_repeat=0)
    a.update(kw)
    return argparse.Namespace(**a)



class AvailabilityText(unittest.TestCase):
    def assert_no_hint(self, text):
        low = text.lower()
        for w in HINT_WORDS:
            self.assertIsNone(re.search(r'\b' + re.escape(w) + r'\b', low), f'{w!r} in {text!r}')

    def test_fence_line_names_no_method_or_question(self):
        self.assert_no_hint(tir4b.AVAILABLE_FENCE)

    def test_plain_tool_description_names_no_method_or_question(self):
        fn = tir4b.PYTHON_TOOL_PLAIN['function']
        self.assert_no_hint(fn['description'])
        self.assert_no_hint(fn['parameters']['properties']['code']['description'])
        self.assertEqual(fn['name'], 'python')
        self.assertEqual(fn['parameters']['required'], ['code'])

    def test_the_old_description_is_advice_so_it_is_not_used(self):
        """PYTHON_TOOL says when to use the tool ("instead of working numbers out by hand"): the reason for the plain one."""
        low = tir4b.PYTHON_TOOL['function']['description'].lower()
        self.assertIn('instead', low)
        self.assertIn('by hand', low)


class Flag(unittest.TestCase):
    def test_off_changes_nothing(self):
        a = args()
        before = dict(vars(a))
        tir4b.sandbox_available(a)
        self.assertEqual(vars(a), before)

    def test_fence_puts_the_line_as_the_system_turn(self):
        a = tir4b.sandbox_available(args(sandbox_available='fence', execute=True))
        self.assertEqual(a.system, tir4b.AVAILABLE_FENCE)
        self.assertFalse(a.native_tool)

    def test_fence_needs_execute(self):
        with self.assertRaises(SystemExit) as e:
            tir4b.sandbox_available(args(sandbox_available='fence'))
        self.assertIn('--execute', str(e.exception))

    def test_fence_not_with_native_tool(self):
        with self.assertRaises(SystemExit):
            tir4b.sandbox_available(args(sandbox_available='fence', execute=True, native_tool=True))

    def test_tool_offers_the_plain_tool(self):
        a = tir4b.sandbox_available(args(sandbox_available='tool'))
        self.assertTrue(a.native_tool)
        self.assertIs(a.python_tool, tir4b.PYTHON_TOOL_PLAIN)
        self.assertEqual(a.system, '')

    def test_every_forcing_or_hinting_flag_is_refused(self):
        on = dict(force_after=512, hint_calc=True, loop_hint=True, loop_block=True, verify_gate=True, close_fit=True, close_repeat=2)
        self.assertEqual(set(on), set(tir4b.AVAILABLE_REFUSED))
        for mode in ('fence', 'tool'):
            for k, v in on.items():
                with self.subTest(mode=mode, flag=k), self.assertRaises(SystemExit) as e:
                    tir4b.sandbox_available(args(sandbox_available=mode, execute=True, **{k: v}))
                self.assertIn('--' + k.replace('_', '-'), str(e.exception))

    def test_not_with_a_system_turn_of_its_own(self):
        for mode in ('fence', 'tool'):
            with self.subTest(mode=mode), self.assertRaises(SystemExit):
                tir4b.sandbox_available(args(sandbox_available=mode, execute=True, system='Think carefully.'))

    def test_unknown_mode(self):
        with self.assertRaises(SystemExit):
            tir4b.sandbox_available(args(sandbox_available='forced'))

    def test_the_command_line_refuses_before_anything_loads(self):
        """main() parses the flag and run() refuses at its first line, before the tokenizer, the engine or a kernel."""
        with self.assertRaises(SystemExit) as e:
            tir4b.main(['run', '--model', 'none', '--rows', 'none', '--out', 'none', '--sandbox-available', 'fence'])
        self.assertIn('--execute', str(e.exception))
        with self.assertRaises(SystemExit) as e:
            tir4b.main(['run', '--model', 'none', '--rows', 'none', '--out', 'none', '--sandbox-available', 'tool',
                        '--force-after', '512'])
        self.assertIn('--force-after', str(e.exception))
        with self.assertRaises(SystemExit) as e:   # argparse: not one of the two modes
            tir4b.main(['run', '--model', 'none', '--rows', 'none', '--out', 'none', '--sandbox-available', 'forced'])
        self.assertEqual(e.exception.code, 2)


# ---- after a run, no act either (2026-11-26): a plain statement for an empty run, no automatic call --------------------------------
class _Kernel:
    """A fake kernel: records the code it was given, runs nothing (no model code runs on this PC)."""
    ran = []

    def __init__(self):
        _Kernel.ran = []

    def alive(self):
        return True

    def run(self, code):
        _Kernel.ran.append(code)
        return True, ''

    def close(self):
        pass


def rollout(**arm):
    from tools.test_igc_tir4b import IDS, TOK
    return tir4b.Rollout(dict(id='q', suite='arith', question='What is 2+3?', answer='5'), 0, [1, 2, 3], tir4b.Arm(execute=True, **arm),
                         IDS, TOK, seed=1)


class AfterARun(unittest.TestCase):
    CODE = 'def f():\n    return 2 + 3\n'

    def _run(self, **arm):
        r = rollout(**arm)
        r.enter('model')
        r.pending = self.CODE
        r.run_pending(_Kernel)
        return r, [e for e in r.events if e['kind'] == 'output'][0]

    def test_the_plain_statement_names_no_action(self):
        # one statement in every arm since the rule of voice was applied (2026-11-26): the old message with an instruction is gone
        AvailabilityText.assert_no_hint(self, tir4b.NOTHING)
        self.assertNotIn('call', tir4b.NOTHING.lower())
        self.assertNotIn('print the', tir4b.NOTHING.lower())
        self.assertFalse(hasattr(tir4b, 'NOTHING_PLAIN'))

    def test_available_no_automatic_call_and_the_plain_statement(self):
        for mode in ('fence', 'tool'):
            r, ev = self._run(sandbox_available=mode)
            self.assertEqual(_Kernel.ran, [self.CODE])   # the model's program as written: the uncalled function is not called
            self.assertIsNone(ev['auto_call'])
            self.assertIn(tir4b.NOTHING, r.text())
            self.assertNotIn('call your function', r.text())

    def test_a_tool_call_gets_the_plain_statement_too(self):
        r = rollout(sandbox_available='tool')
        r.by = 'tool'
        r.run_tool(self.CODE, _Kernel)
        self.assertEqual(_Kernel.ran, [self.CODE])
        self.assertIn(tir4b.NOTHING, r.text())

    def test_off_keeps_the_call_and_the_same_plain_statement(self):
        r, ev = self._run()
        self.assertEqual(ev['auto_call'], 'f')   # --execute without --sandbox-available still calls the function (an act)
        self.assertIn('_r = f()', _Kernel.ran[0])
        self.assertIn(tir4b.NOTHING, r.text())
        self.assertNotIn('call your function', r.text())

    def test_shown_text(self):
        self.assertEqual(tir4b.shown_text(True, ''), tir4b.NOTHING)
        self.assertEqual(tir4b.shown_text(True, '  '), tir4b.NOTHING)
        self.assertEqual(tir4b.shown_text(True, '5\n'), '5\n')

    def test_run_hands_the_flag_to_the_arm(self):
        import inspect
        src = inspect.getsource(tir4b.run)
        self.assertIn("sandbox_available=getattr(args, 'sandbox_available', None)", src)


if __name__ == '__main__':
    unittest.main()
