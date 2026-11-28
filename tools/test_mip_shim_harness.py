"""The llama.cpp shim's own code (common/mip-channel.cpp of the patch) against the ChannelService, without llama-server: the shim's
translation unit linked with stubs (third_party/llama.cpp/shim-harness.cpp) and driven over a fake 64-id vocabulary, greedy. It checks
the wire of 2026-11-25 end to end (dist before the plan, bias, dag_bias, back refused) in the shim as built, not in a fake shim.
Skipped unless MIP_SHIM_HARNESS names the built harness (how to build it: the header of shim-harness.cpp).
  MIP_SHIM_HARNESS=<dir>/shim_harness.exe python -m unittest tools.test_mip_shim_harness -v
"""
import json
import math
import os
import subprocess
import unittest

from tools.igc import channel_signals
from tools.igc.mip_channel import ChannelService
from tools.igc.mip_planner import Plan
from tools.igc.token_trie import ValueDag

EXE = os.environ.get('MIP_SHIM_HARNESS', '')
PIECES = [f'<{i}>' for i in range(64)]
for i, p in {11: '1', 12: '2', 20: ' ', 21: ' 1', 30: '=', 40: 'w', 50: 'x'}.items():
    PIECES[i] = p
EQUALS, THINK_CLOSE = 30, 63


class Tok:
    def decode(self, ids):
        return ''.join(PIECES[i] for i in ids)


class FakeRollout:
    def __init__(self):
        self.out, self.phase, self.row, self.events, self.steer_queue = [], 'think', dict(question='q'), [], []


class OnePlan:
    def __init__(self, plan):
        self.plan = plan

    def at_start(self, question):
        return None

    def on_trigger(self, text, phase):
        return self.plan if text.endswith('=') else None


def value(**kw):
    return Plan(' 12', ValueDag.build(' 12', PIECES), 'test value', [], '3*4', '12', **kw)


@unittest.skipUnless(EXE and os.path.exists(EXE), 'set MIP_SHIM_HARNESS to the built shim harness (third_party/llama.cpp/shim-harness.cpp)')
class ShimHarness(unittest.TestCase):
    def run_shim(self, plan, probs=None, steps=7, env_extra=None, watch=(), keep=None):
        svc = ChannelService([EQUALS], THINK_CLOSE, PIECES, Tok())
        port = svc.start()
        if watch:
            svc.watch(watch)
        r = FakeRollout()
        svc.register('h1', r, OnePlan(plan))
        env = {k: v for k, v in os.environ.items() if not k.startswith(('MIP_CHANNEL', 'HARNESS_'))}
        env.update(MIP_CHANNEL=f'127.0.0.1:{port}', MIP_CHANNEL_MS='2000')
        if probs is not None:
            env['MIP_CHANNEL_PROBS'] = str(probs)
        env.update(env_extra or {})
        try:
            out = subprocess.run([EXE, str(steps), 'h1'], env=env, capture_output=True, text=True, timeout=60)
        finally:
            svc.stop()
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertNotIn('no plan for slot', out.stderr)   # every plan reached the shim in time
        rows = [json.loads(l) for l in out.stdout.splitlines()]
        if keep is not None:
            keep.update(svc=svc, rollout=r)
        return [row['tok'] for row in rows], rows, [e for e in r.events if e['kind'] == 'steered value'], svc.stats()

    def test_a_forced_value_and_its_distribution(self):
        toks, _, ev, st = self.run_shim(value())
        self.assertEqual(toks[:5], [50, 50, 30, 21, 12])   # ' 1' then '2': the value, then the model's own token again
        self.assertEqual(toks[5], 50)
        z = math.exp(5) + math.exp(3) + 62
        self.assertEqual(ev[0]['dist_rank'], 2)            # the shim saw the raw logits: 50 first, then the value's ' 1'
        self.assertAlmostEqual(ev[0]['dist_p'], math.exp(3) / z, places=6)
        self.assertEqual([t for t, _ in ev[0]['dist_top'][:2]], [50, 21])
        self.assertEqual(len(ev[0]['dist_top']), 8)
        self.assertAlmostEqual(ev[0]['dist_top'][0][1], math.exp(5) / z, places=5)
        self.assertTrue(ev[0]['done'])
        self.assertEqual(st['dists'], 2)                   # seq 0 at the first sample and seq 1 after `=`

    def test_probs_off_is_today_s_wire(self):
        toks, _, ev, st = self.run_shim(value(), probs=0)
        self.assertEqual(toks[:5], [50, 50, 30, 21, 12])
        self.assertNotIn('dist_rank', ev[0])
        self.assertEqual(st['dists'], 0)

    def test_a_bias_for_one_step(self):
        toks, rows, ev, _ = self.run_shim(Plan('', None, 'test bias', [], 'x', 'y', bias=({50: -100.0, 40: 4.0},)))
        self.assertEqual(toks[:5], [50, 50, 30, 40, 50])   # one step biased (40 at 4 over 21 at 3), then the model's own logits
        self.assertEqual((rows[3]['l50'], rows[3]['l40']), (-95, 4))
        self.assertEqual(rows[4]['l50'], 5)

    def test_a_boost_the_model_leaves(self):
        toks, rows, ev, st = self.run_shim(value(dag_bias=3.0))
        self.assertEqual(toks[:5], [50, 50, 30, 21, 50])   # ' 1' raised past 50 (3 + 3 > 5); '2' raised to 3 is not enough
        self.assertEqual((rows[3]['l21'], rows[3]['l50']), (6, 5))   # nothing banned
        self.assertEqual((rows[4]['l12'], rows[4]['l50']), (3, 5))
        self.assertEqual((st['declined'], st['dropped']), (1, 0))

    def test_back_is_refused_and_nothing_is_steered(self):
        toks, _, ev, st = self.run_shim(value(back=2))
        self.assertEqual(toks[:5], [50, 50, 30, 50, 50])
        self.assertEqual(ev[0]['refused'], ['back'])


    # ---- the engine's signals (2026-11-25; MIP_CHANNEL_SIGNALS): record only, the same tokens and plans ------------------------------
    def test_tokprob_sends_the_raw_softmax_with_every_token(self):
        base, _, _, _ = self.run_shim(value())
        keep = {}
        toks, _, ev, st = self.run_shim(value(), env_extra=dict(MIP_CHANNEL_SIGNALS='tokprob', MIP_CHANNEL_TOKPROB_K='3'),
                                        watch=[12], keep=keep)
        self.assertEqual(toks, base)                       # the same tokens: a signal changes nothing
        self.assertTrue(ev[0]['done'])
        self.assertEqual(st['signal tokprob'], len(toks))
        self.assertEqual(st['signal watch sent'], 1)
        keep['rollout'].out = toks
        got = channel_signals.read_tokprob(keep['svc'].signals_record(keep['rollout']))
        z = math.exp(5) + math.exp(3) + 62                 # steps without the id-30 spike
        self.assertAlmostEqual(got[0]['p'], math.exp(5) / z, places=3)       # 50 chosen, raw softmax at the head of the chain
        self.assertAlmostEqual(got[3]['p'], math.exp(3) / z, places=3)       # 21 forced by the plan: its raw p, not 1
        h = math.log(z) - (5 * math.exp(5) + 3 * math.exp(3)) / z
        self.assertAlmostEqual(got[0]['h'], h, places=2)
        self.assertEqual([t for t, _ in got[0]['top']][:2], [50, 21])
        self.assertEqual(len(got[0]['top']), 3)
        self.assertEqual(got[0]['w'][0][0], 12)
        self.assertAlmostEqual(got[0]['w'][0][1], 1 / z, places=4)
        z2 = math.exp(10) + math.exp(5) + math.exp(3) + 61   # step 2: id 30 at 10
        self.assertAlmostEqual(got[2]['p'], math.exp(10) / z2, places=3)

    def test_cand_reads_what_the_chain_left(self):
        base, _, _, _ = self.run_shim(value(), env_extra=dict(HARNESS_TOPK='3'))
        self.assertEqual(base[:5], [50, 50, 30, 21, 12])
        keep = {}
        toks, _, ev, st = self.run_shim(value(), env_extra=dict(MIP_CHANNEL_SIGNALS='cand', HARNESS_TOPK='3'), keep=keep)
        self.assertEqual(toks, base)
        self.assertEqual(st['signal cand'], 3)            # seq 0 awaited at the first sample; the plan's two steps
        log = keep['svc'].signals.logs[id(keep['rollout'])]
        self.assertEqual(log.seed, 4242)
        first, step1, step2 = log.cand
        self.assertEqual((first['seq'], first['n'], first['allowed']), (0, 3, []))   # top 3 kept, no plan at seq 0
        z3 = math.exp(5) + math.exp(3) + 1                 # the top 3 after the chain: 50, 21 and one id at 0
        self.assertAlmostEqual(first['drawn'][1], math.exp(5) / z3, places=5)
        # the force left only the value's first tokens, ' ' (20, logit 0) and ' 1' (21, logit 3): both survive top 3
        p21 = round(math.exp(3) / (math.exp(3) + 1), 6)
        self.assertEqual((step1['seq'], step1['n'], step1['drawn']), (1, 2, [21, p21]))
        self.assertEqual(step1['allowed'], [[20, round(1 - p21, 6)], [21, p21]])
        self.assertEqual((ev[0]['cand_n'], ev[0]['cand_allowed_kept'], ev[0]['cand_drawn_p']), (2, 2, p21))
        self.assertEqual((step2['seq'], step2['drawn'][0]), (1, 12))

    def test_a_fake_drafter_s_note(self):
        keep = {}
        toks, _, _, st = self.run_shim(value(), env_extra=dict(MIP_CHANNEL_SIGNALS='draft', HARNESS_DRAFT_AT='4'), keep=keep)
        self.assertEqual(toks[:5], [50, 50, 30, 21, 12])
        self.assertEqual(keep['svc'].signals.logs[id(keep['rollout'])].draft, [dict(at=3, ids=[7, 8, 9], acc=1)])
        self.assertEqual((st['signal draft'], st['signal draft accepted']), (1, 1))

    def test_no_signal_without_the_variable(self):
        _, _, _, st = self.run_shim(value(), env_extra=dict(HARNESS_DRAFT_AT='4'))
        self.assertFalse([k for k in st if k.startswith('signal')])


if __name__ == '__main__':
    unittest.main()
