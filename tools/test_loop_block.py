"""Tests for --loop-block (token channel phase 4): at a thinking loop the loop is cut and only a code fence is steered, no words."""
import unittest

from tools.igc import tir4b
from tools.igc.mip_planner import Planner
from tools.test_igc_tir4b import TOK, IDS

PIECES = [TOK.decode([i]) for i in range(len(TOK))]


def roll(text, **arm):
    a = dict(inline_calc=True, inline_plain=True, mathbackend=True, channel=True, execute=True, loop_block=True, loop_close=True)
    a.update(arm)
    r = tir4b.Rollout(dict(id='q', suite='arith', question='Find x.', answer='1'), 0, [1], tir4b.Arm(**a), IDS, TOK, seed=1)
    r.out = TOK.encode(text)
    return r


LOOP = 'Start.\n' + 'Check the sum again: it is still the same.\n' * 6


class LoopBlockTests(unittest.TestCase):
    def test_loop_is_cut_and_only_the_fence_is_steered(self):
        r = roll(LOOP)
        before = len(r.out)
        r.on_loop()
        self.assertLess(len(r.out), before)   # the repeated rounds are cut
        self.assertEqual(r.phase, 'think')     # the thinking is not closed
        self.assertEqual(r.steer_queue, [(tir4b.LOOP_FENCE, 'fence open', 'loop', '```python')])
        ev = [e for e in r.events if e['kind'] == 'loop block']
        self.assertEqual(len(ev), 1)
        self.assertNotIn('test it with python', r.text())   # no hint words
        p = Planner(r, PIECES).pending()
        self.assertEqual(p.text, tir4b.LOOP_FENCE)

    def test_the_fence_plan_survives_the_block_opening(self):
        """The driver reads the backticks as a block opening (phase peek) and ends the request; the plan's `python` goes on."""
        from tools.igc.mip_channel import ChannelService, _Answer
        r = roll(LOOP)
        r.on_loop()
        p = Planner(r, PIECES).pending()
        svc = ChannelService(triggers=IDS.equals, think_close=0, pieces=PIECES, tokenizer=TOK)
        a = _Answer()
        a.plan, a.at, a.prefix = p, len(r.out), list(r.out)
        r.out = r.out + TOK.encode('```')
        r.phase = 'peek'
        rest = svc._resume(r, a)
        self.assertIsNotNone(rest)
        self.assertEqual(rest.text, 'python\n')

    def test_falls_back_to_the_close_after_the_cap(self):
        r = roll(LOOP)
        r.loop_hints = tir4b.LOOP_HINTS
        r.on_loop()
        self.assertEqual(r.phase, 'answer')   # --loop-close as before

    def test_off_without_the_flag(self):
        r = roll(LOOP, loop_block=False)
        r.on_loop()
        self.assertEqual(r.steer_queue, [])
        self.assertEqual(r.phase, 'answer')


if __name__ == '__main__':
    unittest.main()
