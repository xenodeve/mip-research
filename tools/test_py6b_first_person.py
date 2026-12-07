"""Unit tests for PY6b: first-person MIP token-stream steering to open a Python block in thinking (modes A/B/C)."""
import types
import unittest

from tools.igc import intervention_texts, sandbox_gate, tir4b, voice_rule
from tools.igc.mip_planner import Planner
from tools.igc.sandbox_gate import (
    FIRST_PERSON_FENCE,
    FIRST_PERSON_MAX_OPENS,
    MANUAL_TRACE_LINES,
    FirstPersonManualLoop,
    FirstPersonOnset,
    is_manual_trace_line,
)
from tools.igc.stream_detect import Stream


class _CharTok:
    """Minimal deterministic character tokenizer with newline (198) and think_close (999)."""

    def __init__(self):
        self.vocab = {198: '\n', 999: '</think>'}
        self.rev = {'\n': 198, '</think>': 999}
        self._next = 1000

    def _id(self, ch):
        if ch not in self.rev:
            i = self._next
            self._next += 1
            self.vocab[i] = ch
            self.rev[ch] = i
        return self.rev[ch]

    def encode(self, text, add_special_tokens=False):
        return [self._id(ch) for ch in text]

    def decode(self, ids):
        return ''.join(self.vocab[i] for i in ids)

    def pieces(self):
        mx = max(self.vocab) + 1
        out = [''] * mx
        for k, v in self.vocab.items():
            out[k] = v
        return out


def _feed_text(stream, tok, text):
    findings = []
    for tid in tok.encode(text):
        findings.extend(stream.push(tid))
    return findings


class TestPY6bFirstPerson(unittest.TestCase):
    def test_voice_rule_and_registration(self):
        self.assertEqual(voice_rule.breaks(FIRST_PERSON_FENCE), [])
        entries = [e for e in intervention_texts.ENTRIES if e.name == 'FIRST_PERSON_FENCE']
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].status, intervention_texts.GENERAL)
        self.assertEqual(entries[0].text, FIRST_PERSON_FENCE)

    def test_is_manual_trace_line(self):
        self.assertTrue(is_manual_trace_line('x = 5'))
        self.assertTrue(is_manual_trace_line('x += 1'))
        self.assertTrue(is_manual_trace_line('self.x = 5'))
        self.assertTrue(is_manual_trace_line('a, b = 1, 2'))
        self.assertTrue(is_manual_trace_line('- a[0] = 12'))
        self.assertTrue(is_manual_trace_line('1. a[0] = 12'))
        self.assertTrue(is_manual_trace_line('i = 0 -> x = 3'))
        self.assertTrue(is_manual_trace_line('state → 42'))
        self.assertTrue(is_manual_trace_line('f(3) => 7'))
        self.assertFalse(is_manual_trace_line(''))
        self.assertFalse(is_manual_trace_line('```python'))
        self.assertFalse(is_manual_trace_line('Let us think carefully about this function.'))
        self.assertFalse(is_manual_trace_line('if x == 5:'))
        self.assertFalse(is_manual_trace_line('x <= 5'))
        self.assertFalse(is_manual_trace_line('x >= 5'))
        self.assertFalse(is_manual_trace_line('x != 5'))
        self.assertFalse(is_manual_trace_line('3x + 5 = 11'))
        self.assertFalse(is_manual_trace_line('3x = 6'))

    def test_mode_a_at_start(self):
        tok = _CharTok()
        # Prime vocab with all characters in FIRST_PERSON_FENCE
        tok.encode(FIRST_PERSON_FENCE)
        arm = tir4b.Arm(channel=True, execute=True, first_person_python='start')
        rollout = types.SimpleNamespace(arm=arm, tok=tok, row={'question': 'Compute f(10).'}, events=[], dcount={})
        planner = Planner(rollout, tok.pieces(), close_ids={'think_close': 999})
        plan = planner.at_start('Compute f(10).')
        self.assertIsNotNone(plan)
        self.assertEqual(plan.text, FIRST_PERSON_FENCE)
        self.assertEqual(plan.kind, 'first person python')
        self.assertIsNotNone(plan.dag)
        # Mode A is capped at FIRST_PERSON_MAX_OPENS (idempotent on repeated at_start)
        self.assertIsNone(planner.at_start('Compute f(10).'))

    def test_mode_b_onset_fires_and_caps(self):
        tok = _CharTok()
        det = FirstPersonOnset('What is f(10)?')
        stream = Stream({198}, 999, [det], decode=tok.decode)
        stream.open([])
        # Repeat a long non-fact prose line 3 times (k=2 rewrites) to trigger NoNewFact
        line = 'Still checking the same reasoning carefully.\n'
        f1 = _feed_text(stream, tok, line)
        f2 = _feed_text(stream, tok, line)
        f3 = _feed_text(stream, tok, line)
        self.assertEqual(f1, [])
        self.assertEqual(f2, [])
        self.assertEqual(len(f3), 1)
        self.assertEqual(f3[0].detector, 'first_person_python')
        self.assertEqual(f3[0].kind, 'step back')
        self.assertEqual(f3[0].detail['steer'][0], FIRST_PERSON_FENCE)
        self.assertEqual(f3[0].detail['steer'][1], 'first person python')
        self.assertEqual(f3[0].detail['info']['mode'], 'onset')
        # Simulate extra tokens generated before the driver cuts back to f3[0].at + 1
        cut_tokens = list(stream.tokens)
        _feed_text(stream, tok, 'extra tokens before cut\n')
        stream.open(cut_tokens)
        self.assertEqual(det.opens, FIRST_PERSON_MAX_OPENS)
        f4 = _feed_text(stream, tok, line * 4)
        self.assertEqual(f4, [])

    def test_mode_b_skips_inside_fence_but_fires_after_quoted_snippet(self):
        tok = _CharTok()
        det = FirstPersonOnset('What is f(10)?')
        stream = Stream({198}, 999, [det], decode=tok.decode)
        stream.open([])
        line = 'Still checking the same reasoning carefully.\n'
        # Inside an open fence (before closing): must NOT fire
        _feed_text(stream, tok, '```python\n')
        self.assertTrue(det.in_fence)
        self.assertEqual(_feed_text(stream, tok, line * 4), [])
        # After closing a quoted snippet: CAN still fire once (capped by FIRST_PERSON_MAX_OPENS)
        _feed_text(stream, tok, '```\n')
        self.assertFalse(det.in_fence)
        f = _feed_text(stream, tok, line * 4)
        self.assertEqual(len(f), 1)

    def test_mode_c_manual_loop_fires_at_k_and_resets(self):
        tok = _CharTok()
        det = FirstPersonManualLoop()
        stream = Stream({198}, 999, [det], decode=tok.decode)
        stream.open([])
        # 2 trace lines, then prose -> resets streak
        self.assertEqual(_feed_text(stream, tok, 'i = 0, x = 1\ni = 1, x = 3\n'), [])
        self.assertEqual(_feed_text(stream, tok, 'Now let us inspect the pattern.\n'), [])
        self.assertEqual(det.streak, 0)
        # Now 3 consecutive trace lines (with a blank line between) -> fires on 3rd
        self.assertEqual(_feed_text(stream, tok, 'i = 0 -> x = 1\n\ni = 1 -> x = 3\n'), [])
        f = _feed_text(stream, tok, 'i = 2 -> x = 7\n')
        self.assertEqual(len(f), 1)
        self.assertEqual(f[0].detector, 'first_person_python')
        self.assertEqual(f[0].kind, 'step back')
        self.assertEqual(f[0].detail['steer'][0], FIRST_PERSON_FENCE)
        self.assertEqual(f[0].detail['info']['mode'], 'loop')
        self.assertEqual(f[0].detail['info']['streak'], MANUAL_TRACE_LINES)
        # Confirm cap after reset (driver cuts extra tokens generated after finding)
        cut_tokens = list(stream.tokens)
        _feed_text(stream, tok, 'extra tokens before cut\n')
        stream.open(cut_tokens)
        self.assertEqual(det.opens, FIRST_PERSON_MAX_OPENS)
        self.assertEqual(_feed_text(stream, tok, 'i = 3 -> x = 15\ni = 4 -> x = 31\ni = 5 -> x = 63\n'), [])

    def test_mode_c_ignores_algebra_derivation(self):
        tok = _CharTok()
        det = FirstPersonManualLoop()
        stream = Stream({198}, 999, [det], decode=tok.decode)
        stream.open([])
        self.assertEqual(_feed_text(stream, tok, '3x + 5 = 11\n3x = 6\nx = 2\n'), [])
        self.assertEqual(_feed_text(stream, tok, 'Now solve the next system.\n'), [])
        # Distinct bare variable equalities (system of equations) must NOT fire without mutation/repeat/arrow
        self.assertEqual(_feed_text(stream, tok, 'x = 2\ny = 3\nz = 5\n'), [])
        # Repeated update to the same variable DOES fire
        f = _feed_text(stream, tok, 'x = 4\n')
        self.assertEqual(len(f), 1)
        self.assertEqual(f[0].detail['info']['mode'], 'loop')

    def test_mode_c_ignores_inside_fence_but_fires_after_quoted_snippet(self):
        tok = _CharTok()
        det = FirstPersonManualLoop()
        stream = Stream({198}, 999, [det], decode=tok.decode)
        stream.open([])
        # Inside a fence: never fires
        self.assertEqual(_feed_text(stream, tok, '```python\nx = 1\nx = 2\nx = 3\n```\n'), [])
        # After closing a quoted snippet, manual trace DOES fire once (capped by FIRST_PERSON_MAX_OPENS)
        f = _feed_text(stream, tok, 'x = 1\nx = 2\nx = 3\n')
        self.assertEqual(len(f), 1)

    def test_flag_checks(self):
        def _args(**kw):
            base = dict(channel=True, execute=True, stream_detect=True, no_think=False, first_person_python='loop',
                        inline_calc=False, unified_detect=False, glued_equals=False, closed_equation=False,
                        algorithm_track=False, sandbox_gate=False, loop_onset=False, repetend=False,
                        steer_needed=False, call_skeleton=False, syntax_soft=False, closing_line=False,
                        loop_close=False, verified_candidate_close=False, wrong_path=None, sandbox_open=None,
                        system_route=False, search_steer=None, code_steer_close=False, code_repeat=False,
                        code_check=False, code_steer=False, block_parse=False, code_raise=False,
                        code_answer=False, code_return=False, code_ban=False, code_ban_read=False,
                        tool_open=None, tool_trust=False)
            base.update(kw)
            return types.SimpleNamespace(**base)

        # Valid combinations
        tir4b.stream_flags(_args(first_person_python='start', stream_detect=False))
        tir4b.stream_flags(_args(first_person_python='onset', stream_detect=True))
        tir4b.stream_flags(_args(first_person_python='loop', stream_detect=True))
        # Invalid combinations
        with self.assertRaises(SystemExit):
            tir4b.stream_flags(_args(channel=False))
        with self.assertRaises(SystemExit):
            tir4b.stream_flags(_args(execute=False))
        with self.assertRaises(SystemExit):
            tir4b.stream_flags(_args(no_think=True))
        with self.assertRaises(SystemExit):
            tir4b.stream_flags(_args(first_person_python='onset', stream_detect=False))
        with self.assertRaises(SystemExit):
            tir4b.stream_flags(_args(first_person_python='loop', stream_detect=False))
        with self.assertRaises(SystemExit):
            tir4b.stream_flags(_args(first_person_python='start', sandbox_open='force'))

    def test_run_pending_injects_tool_output_block(self):
        tok = _CharTok()
        ids = types.SimpleNamespace(
            ends=set(), lines={198}, think_close=999, fence=set(), equals=set(), approx=set(),
            relations=set(), point=set(), tool_close=-1, same_lines=True,
        )
        arm = tir4b.Arm(channel=True, execute=True, first_person_python='start')
        r = tir4b.Rollout({'id': 'q1', 'suite': 'test', 'answer': '42', 'question': 'Compute 6*7.'}, 0, [], arm, ids, tok, 0)
        r.phase = 'block'
        r.by = 'model'
        r.pending = 'print(6 * 7)'

        class _FakeKernel:
            def run(self, code):
                return True, '42\n'

            def close(self):
                pass

        r.run_pending(_FakeKernel)
        self.assertEqual(r.phase, 'think')
        self.assertEqual(r.steer_queue, [])
        self.assertIn('42', r.text())
        out_ev = [e for e in r.events if e.get('kind') == 'output']
        self.assertEqual(len(out_ev), 1)
        self.assertTrue(out_ev[0].get('fits'))


if __name__ == '__main__':
    unittest.main()
