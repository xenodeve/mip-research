"""The channel service: four cases the review of 2026-11-25 found (a value resumed twice, a bias alone withheld or replaced by on_dist, a replacement of a resumed plan)."""
import unittest

from tools.igc.mip_channel import ChannelService
from tools.igc.mip_planner import Plan, Planner
from tools.test_igc_tir4b import TOK, IDS, SPECIAL
from tools.test_mip_channel import PIECES, PROMPT, roll, spell
from tools.test_mip_channel_wire import WireShim, FixedPlanner, value_plan


class Review(unittest.TestCase):
    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.shim = WireShim(self.svc.start())
        self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def ev(self, r):
        return [e for e in r.events if e['kind'] == 'steered value']

    def test_a_value_spanning_three_requests_is_resumed_twice(self):
        # _resume sets a.at = len(out) but leaves a.prefix at the old place: the second resume's prefix check always fails
        r = roll()
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        self.shim.toks(0, '$123 \\times 456 =')
        self.assertEqual(spell(self.shim.ask(0, 1)['dag']), ' 56088')
        self.shim.toks(0, ' 5')
        r.out = TOK.encode('$123 \\times 456 = 5')
        self.svc.register('a#0#1', r, Planner(r, PIECES))
        self.shim.open('a#0#1', 1, PROMPT + r.out)
        self.assertEqual(spell(self.shim.ask(1, 0)['dag']), '6088')
        self.shim.toks(1, '6')
        r.out = TOK.encode('$123 \\times 456 = 56')
        self.svc.register('a#0#2', r, Planner(r, PIECES))
        self.shim.open('a#0#2', 2, PROMPT + r.out)
        m = self.shim.ask(2, 0)
        self.assertIsNotNone(m['dag'], 'second resume dropped: %r' % self.ev(r))
        self.assertEqual(spell(m['dag']), '088')

    def test_a_bias_alone_withheld_by_on_dist_is_marked_on_its_event(self):
        r = roll()
        bias_plan = Plan('', None, 'test bias', [], 'x', 'y', bias=({101: 2.5},))
        self.svc.register('a', r, FixedPlanner(bias_plan, lambda plan, top: None))
        self.shim.open('a', 0, PROMPT, probs=8, caps=['bias'])
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask_held(0, 1, [[5, 0.9]])
        self.assertNotIn('bias', m)                       # nothing sent
        self.assertEqual(self.svc.stats()['withheld'], 1)
        self.assertTrue(self.ev(r)[0].get('withheld'), self.ev(r))

    def test_a_bias_alone_replaced_by_on_dist_reaches_the_shim(self):
        r = roll()
        bias_plan = Plan('', None, 'test bias', [], 'x', 'y', bias=({101: 2.5},))
        self.svc.register('a', r, FixedPlanner(bias_plan, lambda plan, top: value_plan(' 12')))
        self.shim.open('a', 0, PROMPT, probs=8, caps=['bias'])
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask_held(0, 1, [[5, 0.9]])
        self.assertIsNotNone(m['dag'], 'the replacement plan was silently lost')

    def test_a_replacement_of_a_resumed_plan_is_placed_where_the_rest_starts(self):
        r = roll()
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT, probs=8, caps=['dag_bias'])
        self.shim.ask_held(0, 0, [])
        self.shim.toks(0, '$123 \\times 456 =')
        self.shim.ask_held(0, 1, [])
        self.shim.toks(0, ' 5')
        r.out = TOK.encode('$123 \\times 456 = 5')
        p = Planner(r, PIECES)
        p.on_dist = lambda plan, top: plan._replace(dag_bias=4.0)
        self.svc.register('a#0#1', r, p)
        self.shim.open('a#0#1', 1, PROMPT + r.out, probs=8, caps=['dag_bias'])
        m = self.shim.ask_held(1, 0, [])
        self.assertEqual(spell(m['dag']), '6088')
        self.assertEqual(self.ev(r)[-1]['at'], len(r.out), self.ev(r)[-1])


if __name__ == '__main__':
    unittest.main()
