"""Tests for the token channel's wire additions of 2026-11-25 (S1 probabilities with every ask, S4 bias, S5 back): a fake shim over a real
socket, as tools/test_mip_channel.py. Each addition is optional: a shim that declares none of them gets today's messages."""
import json
import select
import unittest

from tools.igc.mip_channel import ChannelService
from tools.igc.mip_planner import Plan, Planner
from tools.igc.token_trie import ValueDag
from tools.test_igc_tir4b import TOK, IDS, SPECIAL
from tools.test_mip_channel import PIECES, PROMPT, Shim, roll, spell

NEW_KEYS = {'bias', 'dag_bias', 'back'}


class WireShim(Shim):
    def open(self, mip_id, slot, prompt, probs=None, caps=None):
        m = dict(t='open', mip_id=mip_id, slot=slot, prompt=prompt)
        if probs is not None:
            m['probs'] = probs
        if caps is not None:
            m['caps'] = caps
        self.send(**m)

    def quiet(self, wait=0.3):
        """True when the service sent nothing within `wait` seconds (every line before was read whole)."""
        return not select.select([self.s], [], [], wait)[0]

    def ask_held(self, slot, seq, top):
        """A shim that sends probabilities: the plan comes only after the step's distribution."""
        self.send(t='ask', slot=slot, seq=seq)
        assert self.quiet(), 'a plan before its dist'
        self.send(t='dist', slot=slot, seq=seq, top=top)
        m = self.recv()
        assert m['t'] == 'plan' and m['slot'] == slot and m['seq'] == seq, m
        return m


class FixedPlanner:
    """A planner that answers every trigger in the thinking with one given plan."""
    def __init__(self, plan, on_dist=None):
        self.plan, self.hook = plan, on_dist

    def on_trigger(self, text, phase):
        return self.plan if phase == 'think' else None

    def at_start(self, question):
        return None

    def pending(self):
        return None

    def on_dist(self, plan, top):
        return self.hook(plan, top) if self.hook else plan


def value_plan(text=' 12', **kw):
    return Plan(text, ValueDag.build(text, PIECES), 'test value', [], '3*4', text.strip(), **kw)


class WireTests(unittest.TestCase):
    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.shim = WireShim(self.svc.start())
        self.shim.recv()   # hello

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def events(self, r):
        return [e for e in r.events if e['kind'] == 'steered value']

    # ---- backward compatibility ----------------------------------------------------------------------------------------------------
    def test_a_shim_that_declares_nothing_gets_today_s_plan_at_the_ask(self):
        r = roll()
        self.svc.register('a', r, Planner(r, PIECES))
        self.shim.open('a', 0, PROMPT)
        self.shim.ask(0, 0)
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask(0, 1)   # answered at the ask, no dist awaited
        self.assertEqual(spell(m['dag']), ' 12')
        self.assertFalse(NEW_KEYS & set(m))   # the plan message of before: no new key
        # mode and cand: the two kinds of steering (2026-11-15), on every plan since the merge of 2026-11-28
        self.assertEqual(set(m), {'t', 'slot', 'seq', 'dag', 'after_ban', 'soft', 'mode', 'cand'})
        self.assertNotIn('dist_rank', self.events(r)[0])

    def test_probs_zero_is_no_probabilities(self):
        r = roll()
        self.svc.register('a', r, Planner(r, PIECES))
        self.shim.open('a', 0, PROMPT, probs=0, caps=[])
        self.shim.toks(0, 'So $3 \\times 4 =')
        self.assertEqual(spell(self.shim.ask(0, 1)['dag']), ' 12')

    # ---- S1: the distribution before the plan ---------------------------------------------------------------------------------------
    def test_the_plan_waits_for_the_dist_and_the_event_records_rank_and_probability(self):
        r = roll()
        self.svc.register('a', r, Planner(r, PIECES))
        self.shim.open('a', 0, PROMPT, probs=8)
        self.shim.ask_held(0, 0, [[5, 0.9]])            # seq 0: no plan, still answered after its dist
        self.shim.toks(0, 'So $3 \\times 4 =')
        first = ValueDag.build(' 12', PIECES).allowed(0)
        others = [t for t in range(len(PIECES)) if t not in first and PIECES[t]][:2]
        third = first[1] if len(first) > 1 else others[1]   # a second tokenization of the value's start, when the vocabulary has one
        m = self.shim.ask_held(0, 1, [[others[0], 0.6], [first[0], 0.25], [third, 0.05]])
        self.assertEqual(spell(m['dag']), ' 12')
        ev = self.events(r)[0]
        self.assertEqual(ev['dist_rank'], 2)
        self.assertAlmostEqual(ev['dist_p'], 0.25)
        self.assertAlmostEqual(ev['dist_p_allowed'], 0.25 + (0.05 if len(first) > 1 else 0.0))
        other = others[0]
        self.assertEqual(ev['dist_top'][0], [other, 0.6])
        self.assertEqual(self.svc.stats()['dists'], 2)

    def test_a_first_token_outside_the_top_k_has_no_rank(self):
        r = roll()
        self.svc.register('a', r, Planner(r, PIECES))
        self.shim.open('a', 0, PROMPT, probs=2)
        self.shim.toks(0, 'So $3 \\times 4 =')
        first = set(ValueDag.build(' 12', PIECES).allowed(0))
        others = [t for t in range(len(PIECES)) if t not in first][:2]
        self.shim.ask_held(0, 1, [[others[0], 0.7], [others[1], 0.2]])
        ev = self.events(r)[0]
        self.assertEqual((ev['dist_rank'], ev['dist_p'], ev['dist_p_allowed']), (None, 0.0, 0.0))

    def test_the_planner_may_withhold_a_plan_after_seeing_the_dist(self):
        # S3's shape: the value's first token is already the model's first choice, so nothing is steered
        first = ValueDag.build(' 12', PIECES).allowed(0)

        def skip_rank_1(plan, top):
            return None if top and top[0][0] in plan.dag.allowed(0) else plan
        r = roll()
        self.svc.register('a', r, FixedPlanner(value_plan(), skip_rank_1))
        self.shim.open('a', 0, PROMPT, probs=8)
        self.shim.toks(0, 'So $3 \\times 4 =')
        self.assertIsNone(self.shim.ask_held(0, 1, [[first[0], 0.95]])['dag'])
        ev = self.events(r)[0]
        self.assertTrue(ev['withheld'])
        self.assertEqual(ev['dist_rank'], 1)
        self.shim.toks(0, ' 12')
        self.shim.ask_held(0, 2, [])
        st = self.svc.stats()
        self.assertEqual((st['withheld'], st['steered'], st['dropped']), (1, 0, 0))   # the model's own value: not a touch

    def test_the_planner_may_replace_a_plan_after_seeing_the_dist(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(value_plan(), lambda plan, top: value_plan(' 12', dag_bias=8.0)))
        self.shim.open('a', 0, PROMPT, probs=8, caps=['dag_bias'])
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask_held(0, 1, [[1, 0.5]])
        self.assertEqual((spell(m['dag']), m['dag_bias']), (' 12', 8.0))
        ev = self.events(r)
        self.assertTrue(ev[0]['withheld'])
        self.assertEqual((ev[1]['dag_bias'], ev[1]['seq'], ev[1]['at']), (8.0, 1, ev[0]['at']))

    def test_an_ask_whose_sample_never_came_is_dropped_at_the_next_ask(self):
        # the request ended on the trigger token: no apply, no dist; the next request's ask must not get the old plan
        r = roll()
        self.svc.register('a', r, Planner(r, PIECES))
        self.shim.open('a', 0, PROMPT, probs=8)
        self.shim.toks(0, 'So $3 \\times 4 =')
        self.shim.send(t='ask', slot=0, seq=1)
        self.assertTrue(self.shim.quiet())
        self.shim.toks(0, ' 12 and $2+2 =')
        m = self.shim.ask_held(0, 2, [])
        self.assertEqual(spell(m['dag']), ' 4')
        self.shim.send(t='dist', slot=0, seq=1, top=[])   # a late dist of the dropped ask is not answered
        self.assertTrue(self.shim.quiet())

    def test_a_dist_for_an_unknown_ask_is_ignored(self):
        self.shim.send(t='dist', slot=3, seq=9, top=[[1, 1.0]])
        self.assertTrue(self.shim.quiet())
        self.assertIsNone(self.shim.ask(3, 1)['dag'])   # the connection still serves

    # ---- S4: bias -------------------------------------------------------------------------------------------------------------------
    def test_a_bias_plan_reaches_a_shim_that_can_apply_it(self):
        bias = ({101: 2.5, 102: -1.0}, {103: 8.0})
        r = roll()
        self.svc.register('a', r, FixedPlanner(Plan('', None, 'test bias', [], 'x', 'y', bias=bias)))
        self.shim.open('a', 0, PROMPT, caps=['bias'])
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask(0, 1)
        self.assertIsNone(m['dag'])
        self.assertEqual(m['bias'], [[[101, 2.5], [102, -1.0]], [[103, 8.0]]])
        ev = self.events(r)[0]
        self.assertEqual((ev['bias_steps'], ev['done']), (2, None))
        self.shim.toks(0, ' 12')                         # a bias alone is not followed: no drop, no finish
        self.shim.ask(0, 2)
        st = self.svc.stats()
        self.assertEqual((st['dropped'], st['steered'], st['refused']), (0, 0, 0))

    def test_a_bias_plan_is_refused_to_a_shim_that_did_not_declare_it(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(Plan('', None, 'test bias', [], 'x', 'y', bias=({101: 2.5},))))
        self.shim.open('a', 0, PROMPT)
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask(0, 1)
        self.assertIsNone(m['dag'])
        self.assertFalse(NEW_KEYS & set(m))
        self.assertEqual(self.events(r)[0]['refused'], ['bias'])
        self.assertEqual(self.svc.stats()['refused'], 1)

    def test_a_boosted_dag_left_by_the_model_is_declined_not_dropped(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(value_plan(dag_bias=8.0)))
        self.shim.open('a', 0, PROMPT, caps=['dag_bias'])
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask(0, 1)
        self.assertEqual((spell(m['dag']), m['dag_bias']), (' 12', 8.0))
        self.shim.toks(0, ' thirteen')
        self.shim.ask(0, 2)
        st = self.svc.stats()
        self.assertEqual((st['declined'], st['dropped']), (1, 0))
        self.assertTrue(self.events(r)[0]['declined'])

    def test_a_boosted_dag_is_refused_without_the_cap_and_keeps_its_boost_on_a_resume(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(value_plan(dag_bias=8.0)))
        self.shim.open('a', 0, PROMPT, caps=['dag_bias'])
        self.shim.toks(0, '$3 \\times 4 =')
        self.shim.ask(0, 1)
        self.shim.toks(0, ' 1')                            # the request ends inside the value
        r.out = TOK.encode('$3 \\times 4 = 1')
        self.svc.register('a2', r, FixedPlanner(None))
        self.shim.open('a2', 0, PROMPT + r.out, caps=['dag_bias'])
        m = self.shim.ask(0, 0)
        self.assertEqual((spell(m['dag']), m['dag_bias']), ('2', 8.0))
        # the same resume to a shim without the cap: refused, never sent as a hard force
        self.shim.open('a3', 1, PROMPT)
        r2 = roll()
        self.svc.register('a3', r2, FixedPlanner(value_plan(dag_bias=8.0)))
        self.shim.toks(1, '$3 \\times 4 =')
        self.assertIsNone(self.shim.ask(1, 1)['dag'])
        self.assertEqual(self.events(r2)[0]['refused'], ['dag_bias'])

    # ---- S5: back n tokens ----------------------------------------------------------------------------------------------------------
    def test_a_back_plan_reaches_only_a_shim_that_declares_back(self):
        r = roll()
        self.svc.register('a', r, FixedPlanner(value_plan(back=3)))
        self.shim.open('a', 0, PROMPT, caps=['back'])
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask(0, 1)
        self.assertEqual((m['back'], spell(m['dag'])), (3, ' 12'))
        self.assertEqual(self.events(r)[0]['back'], 3)

    def test_a_back_plan_is_refused_by_today_s_shim(self):
        # no shim built today declares `back` (third_party/llama.cpp/README.md, "S5"): the driver keeps its request path
        r = roll()
        self.svc.register('a', r, FixedPlanner(value_plan(back=3)))
        self.shim.open('a', 0, PROMPT, probs=8, caps=['bias', 'dag_bias'])
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask_held(0, 1, [])
        self.assertIsNone(m['dag'])
        self.assertNotIn('back', m)
        self.assertEqual(self.events(r)[0]['refused'], ['back'])
        self.shim.toks(0, ' 12')
        self.shim.ask_held(0, 2, [])
        self.assertEqual(self.svc.stats()['dropped'], 0)   # refused, not followed


if __name__ == '__main__':
    unittest.main()
