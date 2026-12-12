"""PB-39 (2026-12-12): a post-`</think>` ban whose key moves only between requests misses a value proved false inside the request.

The fixture, on the fake server's own wire (scripts/pc/fake_llama_server.py: its Channel, Shim and Replay, in process, no HTTP and no
engine) against the real MIP service (tools/igc/mip_channel.ChannelService, post_think_ban on) and a real tir4b Rollout with
--code-ban-read, driven as drive_http drives it (register, the fake generates, sync_rollout, take). The answer is already in its
reply (the turn's `</think>` taken); the stored reply states a NEW false program output, writes `</think>` itself, then opens the
answer slot and writes that value. Fed two ways:
  ONE    the mark and the slot inside one request (n_predict to the end);
  SPLIT  the first request ends at the reply-side mark (n_predict to it), the second writes the slot.
What decides: the ban's targets at the slot's steps (the BAN_KIND events the channel recorded), never the final text (the fake
replaces a banned stored token by skipping it). Synthetic values only (test_code_check's row and box).

Two starts: one value proved false in the thinking (armed at the turn's start, as py2gen-186#102 was with its step back), and none
(the plan says post_think_ban False and the shim asks again only right after a `</think>`).

The ONE-request cases failed before the fix (expectedFailure at 7199cb5: only the split banned); since the fix the ban re-keys at a
`</think>` inside the request (Rollout.channel_code_ban_step) and both feeds ban, with the armed count equal (one rebuild per mark)."""
import time
import unittest

from scripts.pc import fake_llama_server as FLS
from tools.igc import code_check as CC, tir4b
from tools.igc.mip_channel import ChannelService
from tools.igc.mip_planner import Planner
from tools.test_code_check import record, row
from tools.test_igc_tir4b import IDS, SPECIAL, TOK
from tools.test_mip_channel import PIECES, PROMPT

CLOSE = SPECIAL['</think>']
IM_END = SPECIAL['<|im_end|>']
NEW_FALSE = "'acb'"   # not the box value 'bca' (test_code_check.BOX): proved false once the reader states it
OLD_FALSE = "'cab'"
THINK_ARMED = "So f('abc', 1) == " + OLD_FALSE + ".\n"
THINK_UNARMED = "Let me look at f('abc', 1) once more.\n"
REPLY_HEAD = "\n\nSo f('abc', 1) == " + NEW_FALSE + ".\n"          # the new false statement, in the reply
REPLY_TAIL = "\n\n[ANSWER]\nassert f('abc', 1) == " + NEW_FALSE + "\n[/ANSWER]"


def _target(v):
    return CC.norm_spelling(repr(CC._value(v)))


class _Run:
    """One answer through the fake server's channel client against the real service."""

    def __init__(self, thinking):
        self.svc = ChannelService(IDS.equals, CLOSE, PIECES, TOK, post_think_ban=True, ban_bias=tir4b.CODE_BAN_BIAS)
        self.port = self.svc.start()
        self.ch = FLS.Channel(f'127.0.0.1:{self.port}', wait_ms=5000)
        r_row = row()
        arm = tir4b.Arm(code_ban_read=True, channel=True)
        arm.code_box = {r_row['id']: record()}
        self.r = tir4b.Rollout(r_row, 0, PROMPT, arm, IDS, TOK, seed=1)
        self.r._channel_post_think_ban = True
        self.r.take(TOK.encode(thinking) + [CLOSE])
        assert self.r.phase == 'answer'
        self.turn_end = len(self.r.out)
        self.head = TOK.encode(REPLY_HEAD) + [CLOSE]
        stored_out = self.head + TOK.encode(REPLY_TAIL) + [IM_END]
        stored = [dict(id=r_row['id'], sample=0, prompt=TOK.decode(PROMPT + self.r.out), out=stored_out)]
        self.replay = FLS.Replay(TOK, stored, self.ch, slots=1, probs=0)
        self.planner = Planner(self.r, PIECES, close_ids=dict(think_close=CLOSE))
        self.n = 0
        self.requests = 0

    def request(self, most):
        mip_id = f"{self.r.row['id']}#0#{self.n}"
        self.n += 1
        self.svc.register(mip_id, self.r, self.planner)
        reply = self.replay.generate(dict(prompt=PROMPT + self.r.out, n_predict=most, stop=[], mip_id=mip_id))
        self.svc.sync_rollout(self.r)
        self.requests += 1
        self.r.take(list(reply['tokens']))

    def close(self):
        time.sleep(0.05)   # the shim's last ask (after the end of turn) reaches the service's reader before it is drained
        self.svc.sync_rollout(self.r)
        self.svc.stop()
        if self.ch.sock is not None:
            self.ch.sock.close()

    def slot_bans(self):
        """The BAN_KIND events at the answer slot after the reply-side mark: their target spellings (a set)."""
        mark = self.turn_end + len(self.head)   # out index just after the reply-side `</think>`
        out = set()
        for e in self.r.events:
            if e.get('kind') == CC.BAN_KIND and e['at'] >= mark:
                out |= set(e.get('banned') or ())
        return out

    def armed_counts(self):
        return {k: v for k, v in (self.r.dcount.get('code ban') or {}).items() if k.startswith('armed')}


class ReaderControl(unittest.TestCase):
    """The control the outcome rests on: the stated-output reader reads the new value as false on the text before the reply-side
    mark, and not on the text before the turn's start (so a missed ban is the key's, not the reader's)."""

    def test_reader_states_the_new_value_only_after_the_turn_start(self):
        q = row()['question']
        for thinking in (THINK_ARMED, THINK_UNARMED):
            before_turn = thinking + '</think>'
            before_mark = thinking + '</think>' + REPLY_HEAD + '</think>'
            got_turn = {CC.norm_spelling(repr(v)) for _, v in CC.thinking_false(before_turn, record(), q)}
            got_mark = {CC.norm_spelling(repr(v)) for _, v in CC.thinking_false(before_mark, record(), q)}
            self.assertNotIn(_target(NEW_FALSE), got_turn)
            self.assertIn(_target(NEW_FALSE), got_mark)


class BanKeyInsideARequest(unittest.TestCase):
    def _run(self, thinking, split):
        run = _Run(thinking)
        try:
            if split:
                run.request(len(run.head))   # ends at the reply-side mark
                self.assertEqual(run.r.out[-1], CLOSE)
            run.request(-1)
            return run
        finally:
            run.close()

    def _split(self, thinking):
        run = self._run(thinking, split=True)
        self.assertEqual(run.requests, 2)
        self.assertIn(_target(NEW_FALSE), run.slot_bans(), 'SPLIT: the re-keyed ban holds the new value at the slot')
        return run

    def test_split_bans_the_new_value_armed_at_start(self):
        self._split(THINK_ARMED)

    def test_split_bans_the_new_value_unarmed_at_start(self):
        self._split(THINK_UNARMED)

    def test_one_request_bans_the_new_value_armed_at_start(self):
        run = self._run(THINK_ARMED, split=False)
        self.assertEqual(run.requests, 1)
        self.assertIn(_target(NEW_FALSE), run.slot_bans())
        self.assertEqual(run.armed_counts(), self._split(THINK_ARMED).armed_counts())   # rebuilt once at the mark, not again

    def test_one_request_bans_the_new_value_unarmed_at_start(self):
        run = self._run(THINK_UNARMED, split=False)
        self.assertEqual(run.requests, 1)
        self.assertIn(_target(NEW_FALSE), run.slot_bans())
        self.assertEqual(run.armed_counts(), self._split(THINK_UNARMED).armed_counts())

    def test_an_ask_read_after_the_take_keys_alike(self):
        # the shim's last ask can reach the service after the driver took the reply: with the request's base the key is the same
        run = _Run(THINK_ARMED)
        try:
            base = len(run.r.out)
            run.r.take(list(run.head))
            run.r.channel_code_ban_step(run.head, run.head, base=base)
            self.assertEqual(run.r._code_ban_key, (run.r.answer_start(), run.r.code_returns))
        finally:
            run.close()

    def test_a_late_ask_after_a_cut_keeps_the_old_key(self):
        # the request held a mark, then take() cut the text (a rewind or a close) before the ask was read: no key from text that is gone
        run = _Run(THINK_ARMED)
        try:
            base = len(run.r.out)
            run.r.take(list(run.head))
            del run.r.out[base + 3:]   # a cut back past the reply-side mark
            run.r.channel_code_ban_step(run.head, run.head, base=base)
            self.assertEqual(run.r._code_ban_key, (run.r.answer_start(), run.r.code_returns))
        finally:
            run.close()

    def test_code_ban_arm_keeps_the_old_key(self):
        # --code-ban (PY4e's list) over the channel: the in-request re-key is --code-ban-read's only
        r_row = row()
        arm = tir4b.Arm(code_ban=True, channel=True)
        arm.code_box = {r_row['id']: record()}
        r = tir4b.Rollout(r_row, 0, PROMPT, arm, IDS, TOK, seed=1)
        r._channel_post_think_ban = True
        r.take(TOK.encode(THINK_ARMED) + [CLOSE])
        head = TOK.encode(REPLY_HEAD) + [CLOSE]
        r.channel_code_ban_step(head, head, base=len(r.out))
        self.assertEqual(r._code_ban_key, (r.answer_start(), r.code_returns))

    def test_no_mark_in_the_request_keeps_the_old_key(self):
        run = _Run(THINK_ARMED)
        try:
            key = (run.r.answer_start(), run.r.code_returns)
            run.r.channel_code_ban_step(TOK.encode('\n\nSo'), TOK.encode('\n\nSo'))
            self.assertEqual(run.r._code_ban_key, key)
        finally:
            run.close()


if __name__ == '__main__':
    unittest.main()
