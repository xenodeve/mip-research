"""Tests for the developer's clarification of 2026-11-26 (AGENTS.md, "An intervention is written as the model's own thinking, not as
a voice from outside"): --wrong-path `check` (after the step back MIP steers the opening of a check in the model's own manner and the
computed value of the failing side; the model draws the conclusion; a false value asserted again is lowered as in `silent`), the
rename `reason` -> `sentence`, the arbiter's order at one step (a verified write, a step back on a path proved false, a steered value,
a loop close), the checker's unknown for a correctly rounded decimal or an integer part of a value that is not rational, and the
interface for conditions taken from the model's own setup (never a close)."""
import unittest

from tools.igc import candidate_check as cc
from tools.igc import tir4b
from tools.igc.candidate_check import WRONG_PATH_SENTENCE
from tools.igc.stream_detect import Arbiter, Finding, Stream
from tools.igc.stream_readers import readers
from tools.test_igc_tir4b import IDS, SPECIAL, TOK
from tools.test_mip_channel import PROMPT

LINES = (198, 271)
CLOSE = SPECIAL['</think>']
SOLVE = 'Solve for $x$: $2x + 3 = 7$.'


def rollout(question=SOLVE, **arm):
    base = dict(inline_calc=True, inline_plain=True, mathbackend=True, channel=True)
    base.update(arm)
    return tir4b.Rollout(dict(id='q', suite='arith', question=question, answer='2'), 0, PROMPT, tir4b.Arm(**base), IDS, TOK, seed=1)


def push(st, text):
    found = []
    for t in TOK.encode(text):
        found += st.push(t)
    return found


def applied(st):
    """The driver applied the reader's act (its cut rebuilds the stream): the review of 2026-11-26, R12, a reader's state changes only
    when its act is applied."""
    toks = list(st.tokens)
    st.open([])
    st.open(toks)


class Opener(unittest.TestCase):
    def test_accepted(self):
        for line, want in (('Let me check: $2(1) + 3 = 5$.', 'Let me check:'), ('Let me verify this.', 'Let me verify'),
                           ("Let's double-check x = 1:", "Let's double-check"), ('Check: 2 + 3 = 5', 'Check:'),
                           ('**Verification:** 5 = 5', '**Verification:**'), ('- Checking: 7', '- Checking:')):
            self.assertEqual(cc.check_opener(line), want, line)

    def test_refused(self):
        for line in ('We should check whether it works.', 'If I check this, ...', 'Let me compute 2 + 3.', 'Maybe check: 5?',
                     'The check is fine.', 'I need to verify the answer.'):
            self.assertIsNone(cc.check_opener(line), line)


class Check(unittest.TestCase):
    def _stream(self, r):
        return Stream(LINES, CLOSE, readers(r, wrong_path='check'), decode=TOK.decode)

    def test_the_models_own_opener_then_the_computed_side(self):
        r = rollout(wrong_path='check')
        st = self._stream(r)
        before = 'Let me check: $2(1) + 3 = 5$.\nSo try more.\n'
        f = push(st, before + 'So $x = 3$.\n')[0]
        cut = len(st.tokens) - f.detail['back']
        self.assertEqual(TOK.decode(st.tokens[:cut]), before)
        text, kind, _, _ = f.detail['steer']
        self.assertEqual(kind, 'wrong path (check)')
        self.assertEqual(text, 'Let me check: $2\\cdot (3) + 3 = 9$')   # no line end: the model goes on and draws the conclusion
        self.assertNotIn('7', text.split('=')[-1])   # nothing of the right side's comparison, no word of advice, no tag
        self.assertEqual(f.detail['info']['opener'], 'Let me check:')

    def test_no_opener_in_the_answer_only_mathematics(self):
        r = rollout(wrong_path='check')
        f = push(self._stream(r), 'We solve.\nSo $x = 3$.\n')[0]
        self.assertEqual(f.detail['steer'][0], '$2\\cdot (3) + 3 = 9$')
        self.assertIsNone(f.detail['info']['opener'])

    def test_the_false_value_asserted_again_is_lowered_as_silent(self):
        r = rollout(wrong_path='check')
        st = self._stream(r)
        first = push(st, 'So $x = 3$.\n')
        self.assertEqual(first[0].detail['steer'][1], 'wrong path (check)')
        applied(st)
        again = push(st, 'So $x = 3$.\n')
        self.assertEqual(again[0].detail['steer'][:2], ('', 'wrong path (silent)'))
        applied(st)
        self.assertEqual(push(st, 'So $x = 3$.\n'), [])   # then left to the model, counted
        self.assertEqual(st.detectors[0].reader_counts['declined: the same false value again after an act'], 1)

    def test_a_false_decomposition_line(self):
        line = 'We look.\nThen $604023 = 21 \\times 86289$.\n'
        # the line form `closed line decomposition` is untrusted (the third review of 2026-11-26): no step back, the refusal counted
        r = rollout(question='What is 604023/70?', closed_equation=True, wrong_path='check')
        st = Stream(LINES, CLOSE, readers(r, closed=True), decode=TOK.decode)
        self.assertFalse([f for f in push(st, line) if 'wrong path' in str((f.detail or {}).get('steer', ''))])
        self.assertEqual(sum(d.reader_counts.get('declined: the trust gate (wrong path on a line)', 0)
                             for d in st.detectors if hasattr(d, 'reader_counts')), 1)
        # the mechanism behind the gate, unchanged: with the gate patched to allow, the line is stepped back on with its check
        from unittest import mock
        with mock.patch('tools.igc.trust_gate.act_allowed', return_value=(True, 'patched for the test')):
            r = rollout(question='What is 604023/70?', closed_equation=True, wrong_path='check')
            st = Stream(LINES, CLOSE, readers(r, closed=True), decode=TOK.decode)
            f = push(st, line)[0]
        self.assertEqual(f.detail['steer'][:2], ('$21 \\times 86289 = 1812069$', 'wrong path (check)'))

    def test_sentence_is_the_old_reason(self):
        r = rollout(wrong_path='sentence')
        f = push(Stream(LINES, CLOSE, readers(r, wrong_path='sentence'), decode=TOK.decode), 'So $x = 3$.\n')[0]
        self.assertTrue(f.detail['steer'][0].endswith(WRONG_PATH_SENTENCE + '\n'))
        self.assertEqual(f.detail['steer'][1], 'wrong path (sentence)')

    def test_the_cli_values(self):
        from unittest import mock
        got = {}
        with mock.patch.object(tir4b, 'run', lambda a: got.setdefault('a', a)):
            tir4b.main(['run', '--model', 'm', '--rows', 'r', '--out', 'o', '--wrong-path', 'check'])
        self.assertEqual(got['a'].wrong_path, 'check')
        with self.assertRaises(SystemExit):
            tir4b.main(['run', '--model', 'm', '--rows', 'r', '--out', 'o', '--wrong-path', 'reason'])


class Order(unittest.TestCase):
    LOOP = Finding('line_back', 9, 'loop')
    STEER = Finding('closed_equation', 9, 'step back', dict(back=2, steer=('8', 'closed equation', 'e', '8')))
    WRONG = Finding('candidate_check', 9, 'step back', dict(back=4, steer=('', 'wrong path (silent)', 'e', '3')))
    WRITE = Finding('candidate_check', 9, 'close', dict(back=0))

    def first(self, findings):
        arb = Arbiter()
        arb.decide(findings)
        return arb.take()

    def test_the_order_at_one_step(self):
        self.assertEqual(self.first([self.LOOP, self.STEER, self.WRONG, self.WRITE]).kind, 'close')
        self.assertEqual(self.first([self.LOOP, self.STEER, self.WRONG]).steer[1], 'wrong path (silent)')
        self.assertEqual(self.first([self.LOOP, self.STEER]).by, 'closed_equation')
        self.assertEqual(self.first([self.LOOP]).by, 'line_back')


class Checker(unittest.TestCase):
    def test_a_rounded_decimal_or_the_integer_part_of_a_surd_is_unknown(self):
        q = 'Simplify sqrt(12) + sqrt(3).'   # 3 sqrt 3 = 5.19615...
        for c in ('5', '5.196', '5.2', '5.19615'):
            self.assertEqual(cc.check(q, c).status, 'unknown', c)
        self.assertEqual(cc.check(q, '5.3').status, 'false')
        self.assertEqual(cc.check(q, '7').status, 'false')

    def test_conditions_from_the_models_setup_never_close(self):
        qr = cc.read_setup(['2x + 3 = 7'], 'x')
        v = cc.check('', '2', qr)
        self.assertEqual((v.status, v.route, v.unique), ('true', 'setup', False))
        w = cc.check('', '3', qr)
        self.assertEqual((w.status, w.route), ('false', 'setup'))


if __name__ == '__main__':
    unittest.main()
