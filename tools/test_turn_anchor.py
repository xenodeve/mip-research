"""--turn-anchor (modules master plan PY4f-tc, PB-37's second shape): the answer-turn loop reads (looping_now's window, the Cover and
line_back_due bases, the floors of rewind_answer and close_answer) start where the phase last became `answer`, not after the last
`</think>`; off by default, so no existing arm changes. Synthetic only (the toy tokenizer of test_igc_tir4b, generated rounds, no
stored text); no model, no engine. One gate fixture per path a turn can start on (CM-12 / PB-27): the model's own close, a runner
close (PB-16: software's close stays a boundary), a tool reply, a reopened thinking (--code-return / --system-route (c)), and the
mark the model writes in its reply (the case)."""
import random
import unittest

from tools.igc import tir4b
from tools.igc.stream_detect import Stream
from tools.test_code_check import record, row
from tools.test_igc_tir4b import IDS, TOK, Kernel, play
from tools.test_mip_channel import PROMPT

CLOSE = IDS.think_close
ACTS = dict(answer_close=True, answer_rewind=2, guard_progress=True, loop_close=True, early_cycle=True, shape_cap=1024,
            cover_cap=32768)   # smoke_l4.ANTILOOP's answer acts and caps, as PY4f's arms run them


def round_text(seed=186, chars=640):
    """One round of py2gen-186#2's shape, generated: text with no repeat inside it (random letters), line ends every ~60
    characters, and the round ends with the model writing `</think>` in its reply. Past 512 tokens, so the repeat check wants 8
    rounds (external_score.repeating)."""
    rng = random.Random(seed)
    out = []
    for i in range(chars):
        out.append('\n' if i % 61 == 60 else rng.choice('abcdefghijklmnopqrstuvwxyz '))
    return ''.join(out) + '\n</think>'


def rollout(anchor, **kw):
    arm = tir4b.Arm(turn_anchor=anchor, **kw)
    return tir4b.Rollout(dict(id='q1', suite='gsm', answer='42'), 0, PROMPT, arm, IDS, TOK, seed=1)


def acts(r):
    return [(e['kind'], e['at']) for e in r.events if e['kind'] in ('answer rewind', 'answer close')]


class Flag(unittest.TestCase):
    def test_off_by_default(self):
        self.assertFalse(tir4b.Arm().turn_anchor)
        base = ['run', '--model', 'm', '--rows', 'r', '--out', 'o']
        self.assertFalse(tir4b.parser().parse_args(base).turn_anchor)
        self.assertTrue(tir4b.parser().parse_args(base + ['--turn-anchor']).turn_anchor)


def turn(r, think='think\n', reply=''):
    """The thinking closed by the model (the request ends at its `</think>`, a stop in the thinking), then the reply's tokens."""
    r.take(TOK.encode(think) + [CLOSE])
    assert r.phase == 'answer'
    if reply:
        r.take(TOK.encode(reply))
    return r


class TheCase(unittest.TestCase):
    """py2gen-186#2's shape: after the thinking closes, the reply writes one block that ends with `</think>`, again and again."""
    ROUNDS = 40

    def _play(self, anchor):
        r = rollout(anchor, **ACTS)
        play(r, 'So the value is 7.\n</think>\n\n' + round_text() * self.ROUNDS, Kernel([]))
        return r

    def test_off_never_fires(self):
        r = self._play(False)
        self.assertEqual(acts(r), [])                                # every read restarts at each mark: one round seen
        self.assertEqual(r.finish, 'stop')                           # the script ran out (live: to the context end)
        self.assertEqual(r.text().count('</think>'), self.ROUNDS + 1)

    def test_on_rewinds_twice_then_closes(self):
        r = self._play(True)
        self.assertEqual([k for k, _ in acts(r)], ['answer rewind', 'answer rewind', 'answer close'])
        first = len(TOK.encode('So the value is 7.\n</think>'))
        self.assertEqual(r.answer_anchor(), first)                   # the turn's start, not the last mark
        self.assertGreater(r.answer_start(), first)                  # the model's marks are still in the reply
        self.assertTrue(r.text().endswith('\n') or r.finish == 'stop')


class OneMark(unittest.TestCase):
    """An answer with one `</think>`: on and off read the same windows and act at the same token."""
    def test_same_acts(self):
        loop = 'x = 12 + 30 = 42 and so on\n' * 60
        got = []
        for anchor in (False, True):
            r = rollout(anchor, **ACTS)
            play(r, 'Thinking about it.\n</think>\n\n' + loop, Kernel([]))
            self.assertEqual(r.answer_anchor(), r.answer_start())
            got.append((acts(r), r.finish, r.text()))
        self.assertEqual(got[0], got[1])
        self.assertTrue(got[0][0])                                  # the loop is read and acted on, both ways

    def test_no_think_turn_starts_at_zero(self):
        for anchor in (False, True):
            r = tir4b.Rollout(dict(id='q1', suite='gsm', answer='42'), 0, PROMPT, tir4b.Arm(turn_anchor=anchor), IDS, TOK, seed=1,
                              thinking=False)
            self.assertEqual(r.phase, 'answer')
            r.take(TOK.encode('abc\n</think>\ndef'))   # no thinking: the mark is the reply's text
            self.assertEqual(r.answer_anchor(), 0 if anchor else len(TOK.encode('abc\n</think>')))


class Paths(unittest.TestCase):
    """Each way a turn starts, and each way it ends, as before."""
    def test_the_models_mark_in_the_reply_moves_nothing(self):
        r = turn(rollout(True))
        a = len(r.out)
        self.assertEqual(r.answer_anchor(), a)
        r.take(TOK.encode('reply one\n</think>\nreply two'))
        self.assertEqual(r.phase, 'answer')
        self.assertEqual(r.answer_anchor(), a)
        self.assertGreater(r.answer_start(), a)
        self.assertEqual(rollout(False).answer_anchor(), 0)

    def test_a_runner_close_is_a_boundary(self):
        r = rollout(True)
        r.take(TOK.encode('think think\n'))
        r.inject(tir4b.LOOP_CLOSE, 'loop close')
        r.phase = 'answer'
        a = r.answer_start()
        self.assertEqual(r.out[a - 1], CLOSE)
        self.assertEqual(r.answer_anchor(), a)                      # after software's `</think>`, never inside its text
        r.take(TOK.encode('reply\n</think>\nmore'))
        self.assertEqual(r.answer_anchor(), a)

    def test_a_tool_reply_starts_a_new_turn(self):
        r = turn(rollout(True), reply='\nreply\n</think>\nreply')
        first = r.answer_anchor()
        self.assertLess(first, r.answer_start())
        r.by = 'tool'
        r.tool_reply('42')
        self.assertEqual(r.phase, 'think')
        r.take(TOK.encode('again\n') + [CLOSE])
        self.assertEqual(r.phase, 'answer')
        self.assertEqual(r.answer_anchor(), len(r.out))             # the new close, as before
        self.assertEqual(r.answer_anchor(), r.answer_start())
        self.assertGreater(r.answer_anchor(), first)

    def test_a_reopened_thinking_starts_a_new_turn(self):
        # --code-return / --system-route (c): the answer and its `</think>` cut, the thinking open again, then a new close
        r = turn(rollout(True), reply='\nreply\n</think>\nreply')
        self.assertLess(r.answer_anchor(), r.answer_start())
        self.assertIsNotNone(r.reopen_thinking())
        r.thinking_reopened()
        self.assertEqual(r.phase, 'think')
        r.take(TOK.encode('\nback in the thinking\n') + [CLOSE])
        self.assertEqual(r.answer_anchor(), len(r.out))
        self.assertEqual(r.answer_anchor(), r.answer_start())

    def test_a_cut_past_the_start_falls_back(self):
        r = turn(rollout(True), reply='\nreply')
        r._turn_start = len(r.out) + 5                              # a start the text no longer holds
        self.assertEqual(r.answer_anchor(), r.answer_start())
        r._turn_start = 3                                           # no `</think>` just before it
        self.assertEqual(r.answer_anchor(), r.answer_start())


class BanStays(unittest.TestCase):
    """The ban's key, thinking and reply slot stay on the last mark (modules plan PY4f-tc: moving them changes PY4f's arm)."""
    def test_key_on_the_last_mark(self):
        from tools.test_code_ban import AnswerActs
        for anchor in (False, True):
            arm = tir4b.Arm(code_ban=True, code_check=True, turn_anchor=anchor)
            arm.code_box = {'cx-1': record()}
            r = tir4b.Rollout(row(), 0, PROMPT, arm, IDS, TOK, seed=1)
            r.take(TOK.encode(AnswerActs.THINK) + [CLOSE])
            first = len(r.out)
            r.take(TOK.encode("reply\n</think>\nreply"))
            self.assertIsNotNone(r.code_ban_state())
            self.assertEqual(r._code_ban_key[0], r.answer_start())
            self.assertGreater(r._code_ban_key[0], first)
            self.assertEqual(r.answer_anchor(), first if anchor else r.answer_start())


class StreamMirror(unittest.TestCase):
    """stream_detect.Stream's answer floor equals the driver's answer_anchor() in each case (the channel hands it at open)."""
    def _stream(self, anchored):
        return Stream(IDS.lines, CLOSE, [], decode=TOK.decode, anchored=anchored)

    def test_off_as_before(self):
        s = self._stream(False)
        toks = TOK.encode('think\n</think>\nreply\n</think>\nreply')
        s.open(toks, anchor=7)                                      # ignored when not anchored
        self.assertEqual(s.floor, len(TOK.encode('think\n</think>\nreply\n</think>')))

    def test_no_anchor_handed_reads_as_before(self):
        # the driver is not in the answer (a tool reply, a reopened thinking): the context is read as the unanchored stream reads it
        toks = TOK.encode('think\n</think>\nreply\n</think>\nreply')
        a, b = self._stream(True), self._stream(False)
        a.open(toks, anchor=None)
        b.open(toks)
        self.assertEqual((a.floor, a.phase), (b.floor, b.phase))

    def test_pushes_after_the_turns_start(self):
        r = turn(rollout(True), reply='\nreply')
        s = self._stream(True)
        s.open(list(r.out), anchor=r.answer_anchor())
        self.assertEqual(s.floor, r.answer_anchor())
        for t in TOK.encode('\n</think>\nmore'):
            s.push(t)
        r.take(TOK.encode('\n</think>\nmore'))
        self.assertEqual(s.floor, r.answer_anchor())
        self.assertEqual(s.rebuilds, 0)                             # a fresh stream: the first open extends nothing
        s.open(list(r.out), anchor=r.answer_anchor())               # extends: no rebuild
        self.assertEqual((s.floor, s.rebuilds), (r.answer_anchor(), 0))

    def test_rebuild_lands_on_the_anchor(self):
        r = turn(rollout(True), reply='\nreply\n</think>\nreply\n</think>\nx')
        s = self._stream(True)
        s.open(list(r.out), anchor=r.answer_anchor())
        self.assertEqual(s.floor, r.answer_anchor())
        self.assertEqual(s.phase, 'answer')

    def test_a_tool_reply_resets_as_before(self):
        r = turn(rollout(True), reply='\nreply\n</think>\nreply')
        s = self._stream(True)
        s.open(list(r.out), anchor=r.answer_anchor())
        self.assertEqual(s.floor, r.answer_anchor())
        r.by = 'tool'
        r.tool_reply('42')                                          # the driver is in the thinking: the channel hands no anchor
        s.open(list(r.out), anchor=None)
        for t in TOK.encode('again\n</think>'):
            s.push(t)
        r.take(TOK.encode('again\n') + [CLOSE])
        self.assertEqual(s.floor, r.answer_anchor())
        self.assertEqual(s.floor, len(r.out))

    def test_the_thinking_close_opens_the_turn(self):
        r = rollout(True)
        r.take(TOK.encode('think'))
        s = self._stream(True)
        s.open(list(r.out), anchor=None)
        for t in TOK.encode('\n</think>\nreply\n</think>\nmore'):
            s.push(t)
        r.take(TOK.encode('\n') + [CLOSE])
        r.take(TOK.encode('\nreply\n</think>\nmore'))
        self.assertEqual(s.floor, r.answer_anchor())
        self.assertLess(s.floor, r.answer_start())


class ChannelHandOff(unittest.TestCase):
    """The channel hands the driver's anchor to the stream at each open (mip_channel._stream_enqueue_open -> _stream_open)."""
    def test_the_streams_floor_is_the_rollouts_anchor(self):
        from tools.igc.mip_channel import ChannelService
        from tools.test_mip_channel import PIECES
        from tools.test_mip_channel_wire import FixedPlanner
        for anchored in (True, False):
            with self.subTest(anchored=anchored):
                svc = ChannelService(triggers=IDS.equals, think_close=CLOSE, pieces=PIECES, tokenizer=TOK)
                svc.enable_streams(lambda r: Stream(IDS.lines, CLOSE, [], decode=TOK.decode, anchored=r.arm.turn_anchor))
                r = turn(rollout(anchored), reply='\nreply\n</think>\nreply\n</think>\nmore')
                svc.register('a#0', r, FixedPlanner(None))
                svc._stream_enqueue_open(dict(mip_id='a#0', base=len(r.out)))
                svc._sync(r)
                self.assertEqual(svc.streams[id(r)].floor, r.answer_anchor())
                self.assertEqual(r.answer_anchor() < r.answer_start(), anchored)


if __name__ == '__main__':
    unittest.main()
