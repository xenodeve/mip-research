"""Q9 (ruling 18, developer 2026-12-07): post-</think> ban-only over the async MIP Token Channel.
Tests: (1) fake_llama_server.Shim safety invariant (post-</think> rejects dag and positive bias, keeps negative ban);
(2) Rollout with --code-ban-read over the channel runs continuously (request()[0] > 1, bias() is None) and records BAN_KIND events;
(3) CadenceRollout withholds bans over the channel, records ban_step_ms and shadow_bans without BAN_KIND events;
(4) the fake shim's connection sets TCP_NODELAY, as the engine's shim does (mip-channel.patch)."""
import unittest

from scripts.pc import fake_llama_server as FLS, py4d_fork as PF
from tools.igc import code_check as CC, tir4b
from tools.test_code_check import BOX, record, row
from tools.test_igc_tir4b import IDS, TOK
from tools.test_mip_channel import PROMPT


class _StubCh:
    def __init__(self, think_close=99, post_think_ban=True, post_think_ban_ms=30000):
        self.triggers = set()
        self.think_close = think_close
        self.number_start = set()
        self.watch = []
        self.low = set()
        self.did = False
        self.block = False
        self.alt = []
        self.wait_ms = 50
        self.post_think_ban = post_think_ban
        self.post_think_ban_ms = post_think_ban_ms
        self.sent = []
        self.next_plan = None
        self.last_timeout_ms = None

    def send(self, m):
        self.sent.append(m)

    def take(self, slot, seq, timeout_ms=None):
        self.last_timeout_ms = timeout_ms
        return self.next_plan


def _make_rollout(cls, with_channel=True):
    r_row = row()
    arm = tir4b.Arm(code_ban_read=True, channel=with_channel)
    arm.code_box = {r_row['id']: record()}
    r = cls(r_row, 0, PROMPT, arm, IDS, TOK, seed=1)
    if with_channel:
        r._channel_post_think_ban = True
    # BOX is 'bca'; 'cab' in thinking is proved false
    r.take(TOK.encode("So f('abc', 1) == 'cab'.\n") + [IDS.think_close])
    return r


class Q9ChannelBan(unittest.TestCase):
    def test_post_think_safety_invariant(self):
        ch = _StubCh(think_close=99, post_think_ban=True, post_think_ban_ms=12345)
        # Fork prompt already contains think_close (99)
        shim = FLS.Shim(ch, 'q#0#0', slot=1, prompt=[1, 2, 99], probs=0)
        self.assertTrue(shim.think_closed)
        open_msg = [m for m in ch.sent if m.get('t') == 'open'][0]
        self.assertIn('post_think_ban', open_msg['caps'])
        ask0 = [m for m in ch.sent if m.get('t') == 'ask'][0]
        self.assertTrue(ask0.get('post_think'))

        # Plan with non-null dag, dag_bias, positive bias (+50.0), zero (0.0), negative (-100.0) and -inf
        ch.next_plan = dict(
            t='plan', slot=1, seq=0, post_think_ban=True,
            dag={'edges': [[(10, 1)]], 'end': 1}, dag_bias=25.0,
            bias=[[[10, 50.0], [20, -100.0], [21, float('-inf')], [30, 0.0]]],
        )
        shim.probs = 2
        ch.alt = [7]   # unbanned alternative candidate in top
        picked = shim.apply(want=20)
        self.assertEqual(ch.last_timeout_ms, 12345)
        self.assertTrue(shim.post_think_ban)
        self.assertFalse(shim.active)
        self.assertEqual(shim.bias, [[(20, -100.0), (21, float('-inf'))]])
        self.assertEqual(picked, 7)   # banned token 20 excluded in favor of unbanned 7

        # Accepting a token after </think> clears 1-step bias and sends next post_think ask
        ch.sent.clear()
        shim.accept(5)
        self.assertEqual(shim.bias, [])
        asks = [m for m in ch.sent if m.get('t') == 'ask']
        self.assertEqual(len(asks), 1)
        self.assertTrue(asks[0].get('post_think'))

    def test_channel_rollout_no_1tok_http(self):
        r = _make_rollout(tir4b.Rollout, with_channel=True)
        self.assertTrue(r.code_ban_via_channel())
        req = r.request()
        self.assertIsNotNone(req)
        self.assertGreater(req[0], 1)   # continuous generation, NOT 1-token HTTP
        self.assertIsNone(r.bias())     # no HTTP logit_bias for code ban

        # Slot opens in reply with leading quote: channel_code_ban_step bans 'c' (starts false 'cab'), never 'b' (starts box 'bca')
        reply_toks = list(TOK.encode("\n\n[ANSWER]\nassert f('abc', 1) == '"))
        armed, ban_ids = r.channel_code_ban_step(reply_toks, reply_toks)
        self.assertTrue(armed)
        c_id = TOK.encode('c')[0]
        b_id = TOK.encode('b')[0]
        self.assertIn(c_id, ban_ids)
        self.assertNotIn(b_id, ban_ids)

        r.channel_code_ban_taken(b_id)
        ban_events = [e for e in r.events if e.get('kind') == CC.BAN_KIND]
        self.assertEqual(len(ban_events), 1)
        self.assertFalse(ban_events[0]['chosen_banned'])
        self.assertEqual(ban_events[0]['chosen'], b_id)
        self.assertEqual(ban_events[0]['model_tokens'], r.model_tokens() + len(reply_toks))

    def test_missing_cap_fails_fast(self):
        from tools.igc.mip_channel import ChannelService
        svc = ChannelService([], IDS.think_close, [TOK.decode([i]) for i in range(len(TOK))], TOK, post_think_ban=True)
        svc.post_think_cap_missing = True
        with self.assertRaises(RuntimeError):
            svc.sync_rollout(object())

    def test_cadence_rollout_channel_withheld(self):
        Cadence = PF.fork_rollout_class(cadence=True)
        r = _make_rollout(Cadence, with_channel=True)
        self.assertTrue(r.code_ban_via_channel())
        self.assertGreater(r.request()[0], 1)

        reply_toks = list(TOK.encode("\n\n[ANSWER]\nassert f('abc', 1) == '"))
        armed, ban_ids = r.channel_code_ban_step(reply_toks, reply_toks)
        self.assertTrue(armed)
        self.assertEqual(ban_ids, set())   # withheld on reference
        self.assertEqual(len(r.ban_step_ms), 1)

        c_id = TOK.encode('c')[0]
        r.channel_code_ban_taken(c_id)
        self.assertEqual(len(r.shadow_bans), 1)
        self.assertTrue(r.shadow_bans[0]['chosen_in_ban'])
        self.assertEqual([e for e in r.events if e.get('kind') == CC.BAN_KIND], [])



class NoDelay(unittest.TestCase):
    def test_the_fake_shim_sets_tcp_nodelay_as_the_engine_shim(self):
        # without it, each small message waits for the last one's ACK: ~40 ms an ask on Linux loopback (LANTA job 6809869, 2026-12-15:
        # 34-48 ms against <= 1.1 ms on the PC), which let the service lag the shim; the engine's shim sets it (mip-channel.patch)
        import json
        import socket
        import threading
        srv = socket.socket()
        srv.bind(('127.0.0.1', 0))
        srv.listen(1)

        def serve():
            conn, _ = srv.accept()
            conn.sendall((json.dumps(dict(t='hello', triggers=[1], think_close=2)) + '\n').encode('utf-8'))
            got.wait(10)
            conn.close()
        got = threading.Event()
        t = threading.Thread(target=serve, daemon=True)
        t.start()
        ch = FLS.Channel(f'127.0.0.1:{srv.getsockname()[1]}', 50)
        try:
            self.assertTrue(ch.ensure())
            self.assertTrue(ch.sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY))
        finally:
            got.set()
            t.join(10)
            srv.close()


if __name__ == '__main__':
    unittest.main()
