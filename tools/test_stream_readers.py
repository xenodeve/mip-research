"""Tests for the readers of 2026-11-25 wired into MIP's runner: --closed-equation and --algorithm-track (tools/igc/stream_readers.py),
--repetend and --steer-needed (tools/igc/mip_planner.py, tools/igc/mip_channel.py), the multi-spelling DAG (token_trie.build_many), the
conflict rule for a step back, the driver's cut, the service with the fake shim of test_mip_channel, and the run report's rows."""
import types
import unittest

from tools.igc import tir4b
from tools.igc.mip_channel import ChannelService
from tools.igc.mip_planner import Plan, Planner, tracker_triggers
from tools.igc.stream_detect import Action, Arbiter, Finding, PlanState, Stream, loop_detectors
from tools.igc.stream_readers import MAX_ACTS, ClosedEquationReader, TrackerReader, readers
from tools.igc.token_trie import ValueDag
from tools.test_igc_tir4b import IDS, SPECIAL, TOK
from tools.test_mip_channel import PIECES, PROMPT, Shim, spell

LINES = (198, 271)
CLOSE = SPECIAL['</think>']


def rollout(question='Divide 230104 by 28763.', **arm):
    base = dict(inline_calc=True, inline_plain=True, mathbackend=True, no_digit_join=True, channel=True)
    base.update(arm)
    return tir4b.Rollout(dict(id='q', suite='arith', question=question, answer='1'), 0, PROMPT, tir4b.Arm(**base), IDS, TOK, seed=1)


def stream_of(r, closed=True, track=False):
    return Stream(LINES, CLOSE, readers(r, closed=closed, track=track), decode=TOK.decode)


def push(st, text):
    found = []
    for t in TOK.encode(text):
        found += st.push(t)
    return found


def push_applying(st, text):
    """As push, with every finding applied the way the driver applies one: a cut at once (the stream reopened on its own text), so the
    reader's state is committed (G11 / R12: a reader's state changes only when its act is applied)."""
    found = []
    for t in TOK.encode(text):
        got = st.push(t)
        if got:
            found += got
            toks = list(st.tokens)
            st.open(toks[:-1], floor=st.floor)   # the cut (a rebuild: the readers' reset commits the act) ...
            st.open(toks, floor=st.floor)        # ... and the text as it stands again, as context (not new)
    return found


def context(st, text):
    st.open(st.tokens + TOK.encode(text), floor=st.floor)


def every_path(dag):
    """Every text the DAG spells (small DAGs only)."""
    out, stack = set(), [(0, '')]
    while stack:
        node, s = stack.pop()
        for t, j in dag.edges[node].items():
            if j == dag.end:
                out.add(s + PIECES[t])
            else:
                stack.append((j, s + PIECES[t]))
    return out


# ---- --closed-equation -------------------------------------------------------------------------------------------------------------
class ClosedEquation(unittest.TestCase):
    def test_a_false_factor_pair_is_stepped_back_to_the_wrong_number(self):
        r = rollout()
        st = stream_of(r)
        before = 'We look at 230104.\n'
        found = push(st, before + 'Then $230104 = 16 \\times 28763$.\n')
        self.assertEqual(len(found), 1)
        f = found[0]
        self.assertEqual((f.detector, f.kind), ('closed_equation', 'step back'))
        cut = len(st.tokens) - f.detail['back']
        self.assertEqual(TOK.decode(st.tokens[:cut]), before + 'Then $230104 = ')   # the line kept up to the wrong number
        self.assertEqual(f.detail['steer'], ('8', 'closed equation', '230104 = 16 \\times 28763', '8'))
        info = f.detail['info']
        self.assertEqual((info['wrong'], info['right'], info['form'], info['basis'], info['role']),
                         ('16', '8', 'factor pair', 'single', 'factor 1'))
        self.assertEqual(r.events, [])   # the event is the driver's, when it cuts
        c = st.detectors[0].reader_counts
        self.assertEqual((c['read'], c['units false'], c['held']), (1, 1, 1))   # read: lines with an `=`

    def test_a_space_before_the_number_goes_with_the_steer(self):
        st = stream_of(rollout(question='Is 35 divisible by 5?'))
        f = push(st, 'So 35 / 5 = 8\n')[0]
        cut = len(st.tokens) - f.detail['back']
        self.assertEqual(TOK.decode(st.tokens[:cut]), 'So 35 / 5 = 8'[:len('So 35 / 5 = ')])
        self.assertEqual(f.detail['steer'][0], '7')

    def test_a_remainder_wrong_on_the_same_side_of_zero_is_counted_only(self):
        st = stream_of(rollout(question='Is 1000 divisible by 7?'))
        self.assertEqual(push(st, 'Check 7: 1000 = 7 \\times 142 + 5\n'), [])
        c = st.detectors[0].reader_counts
        self.assertEqual((c['units false'], c['declined: the conclusion stands (counted only)']), (1, 1))

    def test_a_remainder_wrong_across_zero_is_acted_on(self):
        st = stream_of(rollout(question='Is 1001 prime?'))
        f = push(st, 'Check 7: 1001 = 7 \\times 143 + 2\n')[0]
        self.assertEqual((f.detail['info']['role'], f.detail['info']['right']), ('remainder', '0'))

    def test_a_line_the_model_only_tries_is_left(self):
        st = stream_of(rollout())
        self.assertEqual(push(st, 'If 230104 = 16 \\times 28763?\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['units false'], 0)

    def test_two_numbers_wrong_and_nothing_fixing_them(self):
        st = stream_of(rollout(question='Is 1001 prime?'))
        self.assertEqual(push(st, '1001 = 7 \\times 140 + 3\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['declined: two or more numbers wrong, nothing fixes them'], 1)

    def test_context_is_read_never_acted_on(self):
        r = rollout(question='Find 230104 / 8.')
        st = stream_of(r)
        context(st, 'Then $230104 = 16 \\times 14381$.\nThen $230104 = 8 \\times 28763$.\n')
        self.assertEqual(st.detectors[0].reader_counts['read'], 0)
        self.assertIn(28763, st.detectors[0].known)      # a line verified true from established numbers establishes its result
        self.assertNotIn(14381, st.detectors[0].known)   # a false line establishes nothing

    def test_never_in_the_answer(self):
        st = stream_of(rollout())
        self.assertEqual(push(st, 'ok\n</think>\n\nThen $230104 = 16 \\times 28763$.\n'), [])

    def test_never_twice_on_the_same_line(self):
        r = rollout()
        st = stream_of(r)
        self.assertEqual(len(push(st, 'Then $230104 = 16 \\times 28763$.\n')), 1)
        # the cut, and the model writes the same false line again: counted and left (no loop of corrections)
        st.open(TOK.encode('Then $230104 = '), floor=0)
        self.assertEqual(push(st, '16 \\times 28763$.\nAgain $230104 = 16 \\times 28763$\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['declined: the same false line again after an act'], 2)

    def test_at_most_max_acts_an_answer(self):
        st = stream_of(rollout(question='Divide ' + ', '.join(str(35 + 5 * k) for k in range(MAX_ACTS + 3)) + ' by 5.'))
        text = ''.join(f'Take {35 + 5 * k}: {35 + 5 * k} / 5 = {8 + k + 1}\n' for k in range(MAX_ACTS + 3))
        self.assertEqual(len(push_applying(st, text)), MAX_ACTS)   # every act applied (G11: only an applied act counts)
        self.assertEqual(st.detectors[0].reader_counts["declined: the answer's acts are at the cap"], 3)

    def test_a_value_software_steered_is_never_stepped_back_on(self):
        r = rollout(question='Is 35 divisible by 5?')
        st = stream_of(r)
        at = len(TOK.encode('So 35 / 5 ='))
        r.events.append(dict(kind='steered value', at=at, value='8', done=True))   # (a reader that steered `8` there)
        self.assertEqual(push(st, 'So 35 / 5 = 8\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['declined: the number is a value software steered'], 1)

    def test_the_trackers_divisor_fixes_the_completion(self):
        r = rollout(question='Find gcd(1071, 462).')
        st = stream_of(r, closed=True, track=True)
        push(st, '1071 = 462 \\times 2 + 147\n462 = 147 \\times 3 + 21\n')
        ce = st.detectors[0]
        self.assertEqual(ce._divisor('147 = 7 \\times 20 + 7'), 21)   # the step the tracker expects divides 147 by 21
        self.assertIsNone(ce._divisor('999 = 7 \\times 142 + 5'))


class StepBackConflict(unittest.TestCase):
    STEP = Finding('closed_equation', 30, 'step back', dict(back=5, steer=('8', 'closed equation', 'e', '8'), info=dict(right='8')))

    def test_no_plan_acts_and_carries_its_info(self):
        arb = Arbiter()
        self.assertEqual(arb.decide([self.STEP]), [('closed_equation', 'acted', '')])
        act = arb.take()
        self.assertEqual((act.kind, act.back, act.info['right']), ('step back', 5, '8'))

    def test_a_step_back_across_a_value_being_steered_is_declined_not_deferred(self):
        for state in ('hard', 'queued'):
            arb = Arbiter()
            self.assertEqual(arb.decide([self.STEP], PlanState(state, 20)),
                             [('closed_equation', 'declined', f'a step back across a {state} plan')])
            self.assertIsNone(arb.deferred)
            self.assertIsNone(arb.take())

    def test_a_steered_value_at_the_same_step_goes_before_a_loop(self):
        # the developer's ruling of 2026-11-26: at one step, a verified write, a step back on a path proved false, a steered value,
        # then a loop close (before, a loop went first)
        arb = Arbiter()
        v = arb.decide([self.STEP, Finding('line_back', 30, 'loop')])
        self.assertIn(('line_back', 'declined', 'merged into closed_equation'), v)
        self.assertEqual(arb.take().by, 'closed_equation')

    def test_a_soft_plan_not_begun_yields(self):
        arb = Arbiter()
        self.assertEqual(arb.decide([self.STEP], PlanState('soft', 29)), [('closed_equation', 'acted', 'soft plan yields')])


class DriverCut(unittest.TestCase):
    def test_the_driver_cuts_queues_the_value_and_records_the_touch(self):
        r = rollout()
        st = stream_of(r)
        text = 'Then $230104 = 16 \\times 28763$.\nmore words after it'
        found = push(st, text)
        arb = Arbiter()
        arb.decide(found, PlanState('none'), st.tokens[:len(TOK.encode('Then $230104 = 16 \\times 28763$.\n'))][-8:])
        r.stream_hook = lambda _r: arb.take()
        r.take(TOK.encode(text))
        self.assertEqual(r.text(), 'Then $230104 = ')
        self.assertEqual(r.steer_queue, [('8', 'closed equation', '230104 = 16 \\times 28763', '8')])
        ev = [e for e in r.events if e['kind'] == 'stream action'][0]
        self.assertEqual((ev['by'], ev['info']['wrong'], ev['info']['right']), ('closed_equation', '16', '8'))
        self.assertEqual(r.dcount['stream closed_equation'], {'acted': 1})
        plan = Planner(r, PIECES).pending()   # steered at the next request's first sample, no digit glued on
        self.assertEqual((plan.text, plan.kind), ('8', 'closed equation'))
        self.assertTrue(set(plan.after_ban) >= set(IDS.digit_start))

    def test_a_refused_cut_is_counted_with_its_reading(self):
        r = rollout()
        r.stream_hook = lambda _r: Action('step back', 3, 2, ('8', 'closed equation', 'e', '8'), 'closed_equation', (1, 2), dict(right='8'))
        r.take(TOK.encode('nothing here\n'))
        ev = [e for e in r.events if e['kind'] == 'stream action refused'][0]
        self.assertEqual((ev['why'], ev['info']), ('the text moved', dict(right='8')))
        self.assertEqual(r.dcount['stream closed_equation'], {'declined: the text moved': 1})


class ServiceActing(unittest.TestCase):
    """The service with only the reader acting (no --stream-act): the loop detectors stay counted only."""

    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=CLOSE, pieces=PIECES, tokenizer=TOK)
        self.shim = Shim(self.svc.start())
        self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def _answer(self):
        r = rollout()
        self.svc.enable_streams(lambda rr: Stream(IDS.lines, CLOSE, loop_detectors(rr.arm) + readers(rr, closed=True),
                                                  decode=TOK.decode), act=False, acting={'closed_equation'})
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        return r

    def test_the_readers_action_waits_for_the_driver(self):
        r = self._answer()
        self.shim.toks(0, 'Then $230104 = 16 \\times 28763$.\n')
        self.shim.ask(0, 1)
        act = self.svc.take_action(r)
        self.assertEqual((act.kind, act.by, act.steer[0]), ('step back', 'closed_equation', '8'))
        st = self.svc.stream_stats()
        self.assertEqual(st['readers']['closed_equation']['held'], 1)
        self.assertEqual(st['verdicts']['closed_equation: acted'], 1)

    def test_a_loop_finding_is_not_applied(self):
        from tools.test_stream_detect import LOOP_LINE
        r = self._answer()
        self.shim.toks(0, LOOP_LINE * 20)
        self.shim.ask(0, 1)
        self.assertIsNone(self.svc.take_action(r))
        self.assertEqual(self.svc.stream_stats()['verdicts'].get('line_back: not applied (read-only run)'), 1)


# ---- --algorithm-track ---------------------------------------------------------------------------------------------------------------
class TrackerFact(unittest.TestCase):
    TRIAL = '10403 / 3 = 3467.67\n10403 / 7 = 1486.14\n10403 / 11 = 945.7\n'

    def test_the_fact_is_offered_once_at_the_line_end_where_the_search_is_recognised(self):
        r = rollout(question='Is 10403 prime?', algorithm_track=True)
        st = stream_of(r, closed=False, track=True)
        found = push_applying(st, self.TRIAL + '10403 / 13 = 800.2\n')   # the fact applied when offered (G11)
        self.assertEqual(len(found), 1)
        f = found[0]
        self.assertEqual(f.detail['back'], 0)
        self.assertEqual(f.detail['steer'], ('$10403 = 101 \\times 103$.\n', 'tracker fact', '10403', '$10403 = 101 \\times 103$.'))
        self.assertEqual(f.at, len(TOK.encode(self.TRIAL)) - 1)
        self.assertEqual(f.detail['info']['smallest'], 101)
        self.assertEqual(st.detectors[0].reader_counts['recognised: trial division'], 1)

    def test_not_again_after_a_cut_nor_when_factor_fact_gave_it(self):
        r = rollout(question='Is 10403 prime?', algorithm_track=True)
        st = stream_of(r, closed=False, track=True)
        push(st, self.TRIAL)
        st.open(TOK.encode('x\n'), floor=0)   # a cut: the state is rebuilt, the offer is not repeated
        self.assertEqual(push(st, self.TRIAL), [])
        r2 = rollout(question='Is 10403 prime?', algorithm_track=True)
        r2.factored_nums.add(10403)
        st2 = stream_of(r2, closed=False, track=True)
        self.assertEqual(push(st2, self.TRIAL), [])
        self.assertEqual(st2.detectors[0].reader_counts['declined: --factor-fact gave this N'], 1)

    def test_no_fact_when_the_divisors_are_not_all_prime(self):
        r = rollout(question='Simplify 405/90.', algorithm_track=True)
        st = stream_of(r, closed=False, track=True)
        self.assertEqual(push(st, '405 / 5 = 81\n405 / 9 = 45\n405 / 10 = 40.5\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['declined: a divisor tried is not prime (no search by primes)'], 1)

    def test_the_driver_marks_n_given(self):
        r = rollout(question='Is 10403 prime?', algorithm_track=True)
        st = stream_of(r, closed=False, track=True)
        f = push(st, self.TRIAL)[0]
        arb = Arbiter()
        arb.decide([f], PlanState('none'), st.tokens[-8:])
        r.stream_hook = lambda _r: arb.take()
        r.take(TOK.encode(self.TRIAL + 'and on'))
        self.assertEqual(r.text(), self.TRIAL)
        self.assertIn(10403, r.factored_nums)
        self.assertEqual(r.steer_queue[0][1], 'tracker fact')


class TrackerValue(unittest.TestCase):
    EUCLID = '1071 = 462 \\times 2 + 147\n462 = 147 \\times 3 + 21\n'

    def setUp(self):
        self.r = rollout(question='Find gcd(1071, 462).', algorithm_track=True)
        self.st = stream_of(self.r, closed=False, track=True)
        push(self.st, self.EUCLID)
        self.p = Planner(self.r, PIECES)

    def test_the_quotient_after_the_divisor_and_the_remainder_after_plus(self):
        plan = self.p.on_trigger(self.EUCLID + '147 = 21 \\times', 'think')
        self.assertEqual((plan.kind, plan.value), ('tracker value', '7'))
        self.assertEqual(every_path(plan.dag), {' 7', '7'})
        self.assertIn(0, plan.soft)                      # a word is the model's own
        plan = self.p.on_trigger(self.EUCLID + '147 = 21 \\times 7 +', 'think')
        self.assertEqual(plan.value, '0')
        plan = self.p.on_trigger(self.EUCLID + '147 = 7 *', 'think')   # the quotient first: the divisor follows
        self.assertEqual(plan.value, '21')

    def test_refusals(self):
        for tail in ('148 = 21 \\times', '147 = 20 \\times', 'If 147 = 21 \\times', '147 = 21 \\times 6 +', 'Maybe 147 = 21 \\times'):
            self.assertIsNone(self.p.on_trigger(self.EUCLID + tail, 'think'), tail)
        self.assertIsNone(self.p.on_trigger(self.EUCLID + '147 = 21 \\times', 'answer'))

    def test_off_without_the_flag(self):
        self.r.arm.algorithm_track = False
        self.assertIsNone(self.p.on_trigger(self.EUCLID + '147 = 21 \\times', 'think'))

    def test_the_triggers(self):
        from tools.test_igc_tir4b import WideTok
        tok = WideTok(['times', ' \\', ' +', ' rem', 'remainder', ' times', ' R'])
        pieces = [tok.decode([i]) for i in range(len(tok))]
        got = {pieces[t] for t in tracker_triggers(pieces)}
        self.assertEqual(got, {'times', ' +', ' rem', 'remainder', ' R', '*', '+'})


# ---- --repetend ------------------------------------------------------------------------------------------------------------------------
class Repetend(unittest.TestCase):
    def planner(self, on=True):
        r = rollout(question='x', repetend=on)
        return Planner(r, PIECES)

    def test_the_repeating_notations_beside_todays_value(self):
        plan = self.planner().on_trigger('So 1/6 =', 'think')
        self.assertEqual(plan.kind, 'inline value (repetend)')
        self.assertEqual(plan.text, ' 0.1666...')
        self.assertEqual(set(plan.alts), {' 0.1666...', ' 0.1\\overline{6}', ' 0.1(6)', ' 0.1\\dot{6}'})
        self.assertEqual(every_path(plan.dag), set(plan.alts))
        from fractions import Fraction
        from tools.igc.repeating_decimal import _parse_frac, _value
        for a in plan.alts:   # every spelling is 1/6
            if a.endswith('...'):
                continue
            pre, rep, _ = _parse_frac(a.strip()[2:])
            self.assertEqual(_value(False, 0, pre, rep), Fraction(1, 6))

    def test_off_is_todays_plan(self):
        on, off = self.planner().on_trigger('So 1/7 =', 'think'), self.planner(False).on_trigger('So 1/7 =', 'think')
        self.assertEqual((off.text, off.kind, off.alts), (' 0.1428...', 'inline value', ()))
        self.assertIn(' 0.\\overline{142857}', on.alts)
        self.assertEqual(off.dag.to_json(), ValueDag.build(' 0.1428...', PIECES).to_json())

    def test_nothing_past_the_bound_nor_for_a_terminating_value(self):
        p = self.planner()
        for text in ('So 1/97 =', 'So 1/8 =', 'So 3 \\times 4 ='):
            plan = p.on_trigger(text, 'think')
            self.assertTrue(plan is None or not plan.alts, text)

    def test_a_resume_inside_the_value_keeps_the_spellings_left(self):
        svc = ChannelService(triggers=IDS.equals, think_close=CLOSE, pieces=PIECES, tokenizer=TOK)
        shim = Shim(svc.start())
        shim.recv()
        try:
            r = rollout(question='x', repetend=True)
            svc.register('a', r, Planner(r, PIECES))
            shim.open('a', 0, PROMPT)
            shim.toks(0, 'So 1/6 =')
            self.assertEqual(spell(shim.ask(0, 1)['dag']), ' 0.1(6)')   # (spell takes the lowest id: `(` is the first char)
            shim.toks(0, ' 0.1')                                          # the request ends inside the value
            r.out = TOK.encode('So 1/6 = 0.1')
            svc.register('a2', r, Planner(r, PIECES))
            shim.open('a2', 0, PROMPT + r.out)
            m = shim.ask(0, 0)
            got = every_path(ValueDag(m['dag']['edges'] and [dict((t, j) for t, j in e) for e in m['dag']['edges']],
                                      m['dag']['end']))
            self.assertEqual(got, {'666...', '\\overline{6}', '(6)', '\\dot{6}'})
            shim.toks(0, '(6)')
            shim.ask(0, 1)
            ev = [e for e in r.events if e['kind'] == 'steered value'][0]
            self.assertTrue(ev['done'])
            self.assertEqual(len(ev['alts']), 4)
        finally:
            shim.s.close()
            svc.stop()


class BuildMany(unittest.TestCase):
    def test_spellings_that_extend_another_are_left_out(self):
        dag, kept = ValueDag.build_many([' 4', ' 462'], PIECES)
        self.assertEqual(kept, (' 4',))
        self.assertEqual(every_path(dag), {' 4'})

    def test_one_spelling_is_build(self):
        dag, kept = ValueDag.build_many([' 12'], PIECES)
        self.assertEqual(dag.to_json(), ValueDag.build(' 12', PIECES).to_json())

    def test_the_nodes_before_the_value(self):
        dag, _ = ValueDag.build_many([' 147', '147'], PIECES)
        self.assertEqual(len(dag.nodes_before(PIECES)), 2)


# ---- --steer-needed --------------------------------------------------------------------------------------------------------------------
class SteerNeeded(unittest.TestCase):
    def setUp(self):
        from tools.test_mip_channel_wire import WireShim
        self.svc = ChannelService(triggers=IDS.equals, think_close=CLOSE, pieces=PIECES, tokenizer=TOK)
        self.shim = WireShim(self.svc.start())
        self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def _answer(self, on=True, question='x'):
        r = rollout(question=question, steer_needed=on, question_line=True)
        self.svc.register('a', r, Planner(r, PIECES))
        self.shim.open('a', 0, PROMPT, probs=8)
        return r

    def events(self, r):
        return [e for e in r.events if e['kind'] == 'steered value']

    def test_the_models_top_token_records_not_needed_and_still_steers(self):
        r = self._answer()
        self.shim.ask_held(0, 0, [])
        self.shim.toks(0, 'So $3 \\times 4 =')
        first = ValueDag.build(' 12', PIECES).allowed(0)
        m = self.shim.ask_held(0, 1, [[first[0], 0.9], [1050, 0.05]])
        self.assertEqual(spell(m['dag']), ' 12')           # I8: the plan is still applied unchanged
        self.assertEqual(m['soft'], [])                    # never left soft/free at T > 0
        ev = self.events(r)[0]
        self.assertEqual((ev['needed'], ev.get('withheld')), (False, None))
        self.shim.toks(0, ' 12')
        self.shim.ask_held(0, 2, [])
        st = self.svc.stats()
        self.assertEqual((st['steered'], st['not needed'], st['withheld']), (1, 1, 0))
        self.assertTrue(self.events(r)[0]['done'])

    def test_another_top_token_keeps_the_plan_and_marks_it_needed(self):
        r = self._answer()
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask_held(0, 1, [[1050, 0.7]])
        self.assertEqual(m['soft'], [])
        self.assertEqual(self.events(r)[0]['needed'], True)
        self.assertNotIn('not needed', self.svc.stats())

    def test_off_nothing_changes(self):
        r = self._answer(on=False)
        self.shim.toks(0, 'So $3 \\times 4 =')
        first = ValueDag.build(' 12', PIECES).allowed(0)
        m = self.shim.ask_held(0, 1, [[first[0], 0.9]])
        self.assertEqual(m['soft'], [])
        self.assertNotIn('needed', self.events(r)[0])

    def test_a_line_software_writes_is_not_a_value(self):
        r = self._answer(question='What is 2*240?')
        line = Planner(r, PIECES).at_start('What is 2*240?')
        m = self.shim.ask_held(0, 0, [[line.dag.allowed(0)[0], 0.9]])
        self.assertEqual(m['soft'], [])
        self.assertTrue(self.events(r)[0]['what'].startswith('question line'))


# ---- the flags and the report ------------------------------------------------------------------------------------------------------
class Flags(unittest.TestCase):
    def test_each_needs_what_it_reads(self):
        base = dict(channel=True, inline_calc=True, stream_detect=True, stream_act=False, unified_detect=False, glued_equals=False,
                    closed_equation=True, algorithm_track=True, repetend=True, steer_needed=True)
        tir4b.stream_flags(types.SimpleNamespace(**base))
        for bad in (dict(stream_detect=False), dict(channel=False, stream_detect=False, closed_equation=False, algorithm_track=False),
                    dict(inline_calc=False)):
            with self.assertRaises(SystemExit, msg=bad):
                tir4b.stream_flags(types.SimpleNamespace(**{**base, **bad}))

    def test_off_by_default(self):
        a = tir4b.Arm()
        self.assertEqual((a.closed_equation, a.algorithm_track, a.repetend, a.steer_needed), (False, False, False, False))
        p = Planner(rollout(), PIECES)
        self.assertFalse(p.steer_needed)
        plan = p.on_trigger('So $3 \\times 4 =', 'think')
        self.assertIs(p.on_dist(plan, [[plan.dag.allowed(0)[0], 0.99]]), plan)


class Report(unittest.TestCase):
    def test_rows(self):
        from tools.igc.detect_report import run_report
        arm = tir4b.Arm(channel=True, inline_calc=True, closed_equation=True, algorithm_track=True, repetend=True, steer_needed=True)
        rec = dict(events=[dict(kind='stream action', by='closed_equation', info=dict(right='8')),
                           dict(kind='steered value', what='closed equation', done=True, needed=False),
                           dict(kind='steered value', what='tracker value', declined=True, needed=True),
                           dict(kind='steered value', what='inline value (repetend)', done=True)])
        stream = dict(held={'closed_equation': 1}, fires={'closed_equation': 1}, act=False,
                      verdicts={'closed_equation: acted': 1, 'closed_equation: declined (pending)': 2},
                      readers={'closed_equation': {'read': 9, 'units false': 3, 'held': 1,
                                                   'declined: the conclusion stands (counted only)': 2},
                               'algorithm_track': {'read': 9, 'recognised: euclid': 1}})
        rep = run_report(arm, [rec], {}, stream)
        ce = rep['closed equation (--closed-equation)']
        self.assertEqual((ce['status'], ce['read'], ce['held'], ce['acted: cut back'], ce['steered acted']), ('on', 9, 1, 1, 1))
        self.assertEqual(ce['declined: the conclusion stands (counted only)'], 2)
        self.assertEqual(ce['arbiter declined (pending)'], 2)
        at = rep['algorithm track (--algorithm-track)']
        self.assertEqual((at['recognised: euclid'], at['steered declined: the model wrote a word at a soft plan']), (1, 1))
        self.assertEqual(rep['repetend (--repetend)']['acted'], 1)
        sn = rep['steer needed (--steer-needed)']
        self.assertEqual((sn['not needed (first token already top-1; still steered)'], sn["needed (the first token not the model's top)"]), (1, 1))
        off = run_report(tir4b.Arm(), [], None, None)
        for k in ('closed equation (--closed-equation)', 'algorithm track (--algorithm-track)', 'repetend (--repetend)',
                  'steer needed (--steer-needed)'):
            self.assertTrue(off[k]['status'].startswith('off'), k)


if __name__ == '__main__':
    unittest.main()
