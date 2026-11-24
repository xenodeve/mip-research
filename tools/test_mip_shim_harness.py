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
    def run_shim(self, plan, probs=None, steps=7):
        svc = ChannelService([EQUALS], THINK_CLOSE, PIECES, Tok())
        port = svc.start()
        r = FakeRollout()
        svc.register('h1', r, OnePlan(plan))
        env = dict(os.environ, MIP_CHANNEL=f'127.0.0.1:{port}', MIP_CHANNEL_MS='2000')
        if probs is not None:
            env['MIP_CHANNEL_PROBS'] = str(probs)
        try:
            out = subprocess.run([EXE, str(steps), 'h1'], env=env, capture_output=True, text=True, timeout=60)
        finally:
            svc.stop()
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertNotIn('no plan for slot', out.stderr)   # every plan reached the shim in time
        rows = [json.loads(l) for l in out.stdout.splitlines()]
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


if __name__ == '__main__':
    unittest.main()
