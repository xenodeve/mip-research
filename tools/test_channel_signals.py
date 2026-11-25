"""The engine's signals on the token channel (2026-11-25; tools/igc/channel_signals.py): every message kind against the real
ChannelService through a fake shim over a socket, the records, the counts, and the stream detectors that need a signal. Record only:
nothing here may change a plan or a token."""
import base64
import json
import struct
import unittest

from tools.igc import channel_signals as cs
from tools.igc.detect_report import run_report
from tools.igc.mip_channel import ChannelService
from tools.igc.signal_detect import DigitProb, RouterSeen
from tools.igc.stream_detect import Stream
from tools.test_igc_tir4b import TOK, IDS, SPECIAL
from tools.test_mip_channel import PIECES, PROMPT, roll
from tools.test_mip_channel_wire import FixedPlanner, WireShim, value_plan

DIGITS = [t for t in range(len(PIECES)) if PIECES[t].strip().isdigit() and len(PIECES[t].strip()) == 1]


class SigShim(WireShim):
    def open_sig(self, mip_id, slot, sig, caps=('bias', 'dag_bias'), **extra):
        self.send(t='open', mip_id=mip_id, slot=slot, prompt=PROMPT, probs=0, caps=list(caps), sig=list(sig), **extra)

    def tok_p(self, slot, tid, p=0.5, **extra):
        self.send(t='tok', slot=slot, id=tid, p=p, h=1.25, top=[[tid, p], [tid + 1, 0.1]], **extra)


class Signals(unittest.TestCase):
    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.shim = SigShim(self.svc.start())
        self.hello = self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def barrier(self, mip_id='zz'):
        r = roll()
        self.svc.register(mip_id, r, FixedPlanner(None))
        self.shim.open(mip_id, 9, PROMPT)
        self.shim.ask(9, 0)   # the service reads lines in order: everything before this ask was handled

    # ---- off: today's wire -----------------------------------------------------------------------------------------------------------
    def test_a_shim_without_sig_gets_no_signal_counts_and_no_watch(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(None))
        self.shim.open('a', 0, PROMPT)
        self.shim.toks(0, 'So 3')
        self.barrier()
        self.assertFalse([k for k in self.svc.stats() if k.startswith('signal')])
        self.assertIsNone(self.svc.signals_record(r))

    def test_watch_goes_only_to_a_shim_whose_caps_name_it(self):
        self.svc.watch([7, 9])
        r = roll()
        self.svc.register('a', r, FixedPlanner(None))
        self.shim.open('a', 0, PROMPT, caps=['bias', 'dag_bias'])   # no `watch`
        self.assertTrue(self.shim.quiet())
        self.barrier()
        self.assertEqual(self.svc.stats()['signal watch refused (not in caps)'], 2)   # this open and the barrier's
        self.shim.open_sig('a', 1, ['tokprob'], caps=['bias', 'dag_bias', 'watch'], tpk=2)
        m = self.shim.recv()
        self.assertEqual(m, dict(t='watch', ids=[7, 9]))
        self.assertEqual(self.svc.stats()['signal watch sent'], 1)

    # ---- point 2: tokprob --------------------------------------------------------------------------------------------------------
    def test_tokprob_is_stored_by_position_and_read_back(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(None))
        self.shim.open_sig('a', 0, ['tokprob'], tpk=2)
        ids = TOK.encode('So 3 + 4')
        for k, t in enumerate(ids):
            self.shim.tok_p(0, t, p=0.25 + 0.05 * k, w=[[7, 0.001]])
        self.barrier()
        r.out = list(ids)   # the driver's copy of the answer, as after the reply
        st = self.svc.stats()
        self.assertEqual(st['signal tokprob'], len(ids))
        self.assertEqual(st['signal tokprob watched'], len(ids))
        self.assertEqual(st['signal opens with tokprob'], 1)
        rec = self.svc.signals_record(r)
        self.assertEqual(rec['sig'], ['tokprob'])
        self.assertFalse(rec['synthetic'])
        back = cs.read_tokprob(json.loads(json.dumps(rec)))
        self.assertEqual(sorted(back), list(range(len(ids))))
        self.assertEqual(back[1]['id'], ids[1])
        self.assertAlmostEqual(back[1]['p'], 0.30, places=3)   # float16
        self.assertAlmostEqual(back[0]['h'], 1.25, places=3)
        self.assertEqual([t for t, _ in back[2]['top']], [ids[2], ids[2] + 1])
        self.assertEqual(back[2]['w'][0][0], 7)
        self.assertEqual(rec['tokprob']['bytes'], len(ids) * (6 + 10 + 6 * 3))   # pos+len, id p h and 2 counts, 2 top + 1 watched

    def test_a_position_the_driver_cut_is_not_recorded(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(None))
        self.shim.open_sig('a', 0, ['tokprob'])
        ids = TOK.encode('So 3 + 4')
        for t in ids:
            self.shim.tok_p(0, t)
        self.barrier()
        r.out = list(ids[:2]) + [ids[2] + 1]   # the driver cut after two tokens and the next request wrote another token
        self.assertEqual(sorted(cs.read_tokprob(self.svc.signals_record(r))), [0, 1])

    # ---- point 3: cand -----------------------------------------------------------------------------------------------------------
    def test_cand_lands_on_the_plan_it_was_read_for(self):
        r = roll()
        plan = value_plan()
        self.svc.register('a', r, FixedPlanner(plan))
        self.shim.open_sig('a', 0, ['cand'], seed=4242)
        self.shim.ask(0, 0)
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask(0, 1)
        self.assertIsNotNone(m['dag'])
        first = sorted(t for t, _ in m['dag']['edges'][0])
        self.shim.send(t='cand', slot=0, seq=1, n=40, drawn=[first[0], 0.7], allowed=[[first[0], 0.7]] + [[t, None] for t in first[1:]])
        self.shim.send(t='tok', slot=0, id=first[0])
        self.barrier()
        ev = [e for e in r.events if e['kind'] == 'steered value'][0]
        self.assertEqual((ev['cand_n'], ev['cand_allowed_kept'], ev['cand_allowed'], ev['cand_drawn_p']), (40, 1, len(first), 0.7))
        self.assertEqual(self.svc.stats()['signal cand'], 1)
        self.assertEqual(self.svc.signals.logs[id(r)].seed, 4242)

    # ---- point 6: draft ----------------------------------------------------------------------------------------------------------
    def test_a_draft_is_recorded_at_its_place_in_the_answer(self):
        r = roll(out='So 3')
        n0 = len(r.out)
        self.svc.register('a', r, FixedPlanner(None))
        self.shim.open_sig('a', 0, ['draft'])
        self.shim.send(t='draft', slot=0, at=5, ids=[1, 2, 3], acc=2)
        self.barrier()
        self.assertEqual(self.svc.signals.logs[id(r)].draft, [dict(at=n0 + 5, ids=[1, 2, 3], acc=2)])
        st = self.svc.stats()
        self.assertEqual((st['signal draft'], st['signal draft tokens'], st['signal draft accepted']), (1, 3, 2))

    def test_draft_from_a_shim_that_did_not_declare_it_is_ignored(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(None))
        self.shim.open('a', 0, PROMPT)
        self.shim.send(t='draft', slot=0, at=5, ids=[1, 2, 3], acc=2)
        self.barrier()
        self.assertNotIn('signal draft', self.svc.stats())

    # ---- point 7: the router, only on a mixture of experts ------------------------------------------------------------------------
    def test_the_router_is_taken_only_with_moe_in_the_open(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(None))
        self.shim.open_sig('a', 0, ['router'])   # no `moe`: a dense model never offers the router
        rr = base64.b64encode(bytes([1, 2, 3, 4])).decode()
        self.shim.send(t='tok', slot=0, id=5, r=rr)
        self.barrier()
        st = self.svc.stats()
        self.assertEqual(st['signal router declared without moe (ignored)'], 1)
        self.assertEqual(st['signal router refused (no moe in open)'], 1)
        self.assertNotIn('signal router', st)

    def test_router_picks_of_a_moe_model_are_stored(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(None))
        self.shim.open_sig('a', 0, ['router'], moe=dict(layers=2, n_expert=16, k=2))
        rr = base64.b64encode(bytes([1, 2, 3, 4])).decode()
        rs = base64.b64encode(struct.pack('<4e', 0.5, 0.5, 0.75, 0.25)).decode()
        self.shim.send(t='tok', slot=0, id=5, r=rr, rs=rs)
        self.barrier()
        r.out = [5]
        self.assertEqual(self.svc.stats()['signal router'], 1)
        rec = self.svc.signals_record(r)
        self.assertEqual(rec['router']['moe'], dict(layers=2, n_expert=16, k=2))
        sig = cs.token_signal(dict(t='tok', id=5, r=rr, rs=rs), dict(layers=2, n_expert=16, k=2))
        self.assertEqual(sig['router']['ids'], [[1, 2], [3, 4]])
        self.assertEqual(sig['router']['weights'], [[0.5, 0.5], [0.75, 0.25]])

    # ---- detectors that need a signal --------------------------------------------------------------------------------------------
    def test_a_detector_reads_its_signal_and_is_off_without_it(self):
        def make(rollout):
            return Stream([198], SPECIAL['</think>'], [DigitProb(DIGITS), RouterSeen()], decode=TOK.decode)
        self.svc.enable_streams(make)
        r1, r2 = roll(), roll()
        self.svc.register('a', r1, FixedPlanner(None))
        self.svc.register('b', r2, FixedPlanner(None))
        self.shim.open_sig('a', 0, ['tokprob'])
        for t in TOK.encode('So 3 + 4 = 7'):
            self.shim.tok_p(0, t, p=0.3)
        self.shim.open('b', 1, PROMPT)
        self.shim.toks(1, 'So 3')
        self.barrier()
        st = self.svc.stream_stats()
        self.assertEqual(st['readers']['digit_prob']['digits'], 3)
        self.assertEqual(st['readers']['digit_prob']['p < 0.5'], 3)
        self.assertEqual(st['off']['router_seen'], {'signal not available: router': 2})   # a, and b
        self.assertEqual(st['off']['digit_prob'], {'signal not available: tokprob': 1})  # b only
        rep = run_report(r1.arm, [], self.svc.stats(), st)
        self.assertTrue(rep['stream router_seen (--stream-detect)']['status'].startswith('off: signal not available: router'))
        self.assertEqual(rep['engine signals (MIP_CHANNEL_SIGNALS)']['status'], 'on: recorded only')

    def test_signals_change_no_plan(self):
        """The same plans with and without every signal on the same text."""
        def plans(sig):
            svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
            shim = SigShim(svc.start())
            shim.recv()
            r = roll()
            svc.register('a', r, FixedPlanner(value_plan()))
            if sig:
                shim.open_sig('a', 0, ['tokprob', 'cand', 'draft'], caps=['bias', 'dag_bias', 'watch'], tpk=4)
            else:
                shim.open('a', 0, PROMPT, probs=0, caps=['bias', 'dag_bias'])
            out = [shim.ask(0, 0)]
            for t in TOK.encode('So $3 \\times 4 ='):
                if sig:
                    shim.tok_p(0, t)
                else:
                    shim.send(t='tok', slot=0, id=t)
            out.append(shim.ask(0, 1))
            shim.s.close()
            svc.stop()
            return out
        self.assertEqual(plans(False), plans(True))


class Report(unittest.TestCase):
    def test_no_signal_rows_without_signals(self):
        rep = run_report(roll().arm, [], dict(asks=1), None)
        self.assertNotIn('engine signals (MIP_CHANNEL_SIGNALS)', rep)
        self.assertTrue(rep['MoE router']['status'].startswith('off: only on a mixture-of-experts model'))

    def test_router_row_turns_on_when_the_engine_gave_it(self):
        rep = run_report(roll().arm, [], {'signal router': 5}, None)
        self.assertEqual(rep['MoE router']['status'], 'on: recorded only')


if __name__ == '__main__':
    unittest.main()
