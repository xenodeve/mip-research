"""The Sandbox gate's watched ids (2026-11-26, Colab session 3 plan, section 4 item 3): the ids of the tokens that can open a code
fence, read from the tokenizer in hand (never a number written per model), go in the count-only gate's `watch`, so the channel's
`tokprob` signal carries their raw probability at every token, the line starts included. Record only: the gate's points and the
other detectors' findings are the same with the ids as without."""
import unittest

from tools.igc.sandbox_gate import SandboxGate, fence_open_ids
from tools.igc.stream_detect import RepeatCycle, Stream
from tools.test_channel_signals import SigShim
from tools.test_igc_tir4b import IDS, SPECIAL, TOK
from tools.test_mip_channel import PIECES, PROMPT, roll
from tools.test_mip_channel_wire import FixedPlanner
from tools.igc.mip_channel import ChannelService


class VocabTok:
    """A stand-in tokenizer with a few whole pieces, as a real vocabulary has (`` ``` ``, `` ```python ``, `\\n```` and pieces with
    backticks that cannot open a fence)."""
    PIECES = ['a', '```', ' ```', '\n```python', '```py', 'x```', '``', '`', '\n\n```', 'b`']

    def decode(self, ids):
        return ''.join(self.PIECES[i] for i in ids)

    def __len__(self):
        return len(self.PIECES)


class FenceIds(unittest.TestCase):
    def test_read_from_the_tokenizer(self):
        self.assertEqual(fence_open_ids(VocabTok()), (1, 2, 3, 4, 8))

    def test_candidates_limit_the_scan(self):
        """tir4b passes Ids.fence (every id whose piece holds three backticks, read once per run) as the candidates."""
        self.assertEqual(fence_open_ids(VocabTok(), candidates={1, 5, 6, 8}), (1, 8))

    def test_the_stand_in_tokenizer_of_the_harness_tests(self):
        """The tir4b tests' tokenizer has one special piece for each fence: both open one."""
        self.assertEqual(fence_open_ids(TOK, candidates=IDS.fence), tuple(sorted({SPECIAL['```python'], SPECIAL['```']})))

    def test_no_fence_no_ids(self):
        class NoFence(VocabTok):
            PIECES = ['a', 'b', '`']
        self.assertEqual(fence_open_ids(NoFence()), ())


class GateWatch(unittest.TestCase):
    NL, CLOSE = ord('\n'), 0x10FFFF + 1
    TEXT = ('$1071 = 2 \\times 462 + 147$\n$462 = 3 \\times 147 + 21$\n$147 = 7 \\times 21 + 0$\nSo the answer is 21.\n'
            + 'ab\n' * 200)

    def decode(self, ids):
        return ''.join(chr(t) for t in ids if t != self.CLOSE)

    def run_stream(self, watch):
        gate = SandboxGate('Find the greatest common divisor of 1071 and 462.', encode=lambda t: list(range((len(t) + 2) // 3)),
                           **({'watch': watch} if watch is not None else {}))
        st = Stream([self.NL], self.CLOSE, [RepeatCycle(), gate], decode=self.decode)
        found = []
        for t in [ord(c) for c in self.TEXT] + [self.CLOSE] + [ord(c) for c in 'The answer is 21.']:
            found += st.push(t)
        return found, gate

    def test_default_watches_nothing(self):
        self.assertEqual(SandboxGate('').watch, ())

    def test_the_ids_are_kept_sorted(self):
        self.assertEqual(SandboxGate('', watch={9, 7}).watch, (7, 9))

    def test_record_only(self):
        f0, g0 = self.run_stream(None)
        f1, g1 = self.run_stream((7, 9))
        self.assertEqual(f0, f1)
        self.assertEqual(g0.points, g1.points)
        self.assertEqual(g0.reader_counts, g1.reader_counts)


class ChannelSendsThem(unittest.TestCase):
    """The service sends a detector's watch ids at each open to a shim whose caps name `watch` (mip_channel._watch_for)."""
    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.svc.enable_streams(lambda r: Stream(IDS.lines, IDS.think_close, [SandboxGate('', watch=(7, 8))], decode=TOK.decode))
        self.shim = SigShim(self.svc.start())
        self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def test_the_gate_ids_reach_the_shim(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(None))
        self.shim.open_sig('a', 0, ['tokprob'], caps=['bias', 'dag_bias', 'watch'], tpk=2)
        self.assertEqual(self.shim.recv(), dict(t='watch', ids=[7, 8]))


class OneListPerConnection(unittest.TestCase):
    """The shim keeps one watch list per connection and a `watch` message replaces it (third_party/llama.cpp/mip-channel.patch: the
    channel's `c.watch.clear()`; the fake server likewise). With several answers in flight on one connection, the list sent at each open
    is the union of every answer's detectors' ids, so an answer whose detectors watch fewer ids (a row with no tools: no TL4 opening
    token) does not take another's away. Found by the integration gate's `tool-open-bias` set (2026-12-02): the `plain` row's open
    replaced the list, and the `open` row's line start read no p of the opening token, so --tool-open bias was never offered."""
    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.svc.enable_streams(lambda r: Stream(IDS.lines, IDS.think_close, [SandboxGate('', watch=r.w)], decode=TOK.decode))
        self.shim = SigShim(self.svc.start())
        self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def test_a_later_open_keeps_the_ids_of_an_answer_in_flight(self):
        a, b = roll(), roll()
        a.w, b.w = (7, 8, 99), (7, 8)   # a: the fence ids and an opening token; b: the fence ids only
        self.svc.register('a', a, FixedPlanner(None))
        self.svc.register('b', b, FixedPlanner(None))
        self.shim.open_sig('a', 0, ['tokprob'], caps=['bias', 'dag_bias', 'watch'], tpk=2)
        self.assertEqual(self.shim.recv(), dict(t='watch', ids=[7, 8, 99]))
        self.shim.open_sig('b', 1, ['tokprob'], caps=['bias', 'dag_bias', 'watch'], tpk=2)
        self.assertEqual(self.shim.recv(), dict(t='watch', ids=[7, 8, 99]))


if __name__ == '__main__':
    unittest.main()
