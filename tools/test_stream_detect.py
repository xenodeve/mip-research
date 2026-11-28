"""Tests for tools/igc/stream_detect.py (S2 detectors on the stream, S9 the conflict rule, D6 UnifiedDetector read-only),
their place in the channel's service (a fake shim over a real socket) and the driver's hook, and tools/igc/detect_report.py (D5)."""
import random
import unittest

from tools.igc import tir4b
from tools.igc.external_score import counting, line_back, repeating
from tools.igc.stream_detect import (Action, Arbiter, EarlyCycle, Finding, LineBack, LineReader, PlanState, RepeatCycle, Stream,
                                     TokenReader, UnifiedWatch, exact_cycle, loop_detectors, masked_counting, plan_state)
from tools.test_igc_tir4b import IDS, SPECIAL, TOK

LINES = (198, 271)
CLOSE = SPECIAL['</think>']
LOOP_LINE = 'the same line of the loop\n'   # 26 tokens a line in the test tokenizer, so line_back counts it


def stream(*ds, decode=None):
    return Stream(LINES, CLOSE, ds, decode=decode)


def feed(st, text, new=True):
    found = []
    for t in TOK.encode(text):
        found += st.push(t) if new else []
        if not new:
            st.open(st.tokens + [t], floor=st.floor)
    return found


def _cycle_answer(rng, n_pre, period, rounds, digits=False):
    pre = [rng.randrange(1000, 1200) for _ in range(n_pre)]
    alphabet = list(range(15, 25)) if digits else list(range(1000, 1200))
    unit = [rng.choice(alphabet) for _ in range(period)]
    return pre + unit * rounds + unit[:rng.randrange(period)]


class SameAsTheDriver(unittest.TestCase):
    """The stream's functions against external_score's, on generated token lists with and without cycles."""

    def test_exact_cycle_is_repeatings_first_test(self):
        rng = random.Random(3)
        for _ in range(300):
            toks = _cycle_answer(rng, rng.randrange(0, 50), rng.randrange(1, 40), rng.randrange(1, 30))
            want = any(len(toks) >= p * (20 if p <= 512 else 8) and toks[-1] == toks[-1 - p] and
                       toks[-p * (20 if p <= 512 else 8):] == toks[-p * (20 if p <= 512 else 8):][:p] * (20 if p <= 512 else 8)
                       for p in range(1, 4097))
            self.assertEqual(exact_cycle(toks), want)

    def test_masked_counting_is_counting(self):
        rng = random.Random(5)
        for _ in range(200):
            toks = _cycle_answer(rng, rng.randrange(0, 50), rng.randrange(1, 12), rng.randrange(40, 90), digits=rng.random() < 0.5)
            for progress in (False, True):
                self.assertEqual(masked_counting(toks, progress), counting(toks, progress=progress))

    def test_line_back_as_a_running_count(self):
        rng = random.Random(9)
        words = ['a long line that comes back again\n', 'short\n', 'another line, different each time %d\n']
        text = ''.join(rng.choice(words).replace('%d', str(rng.randrange(5))) for _ in range(120))
        st = stream(LineBack())
        lb = st.detectors[0]
        toks = TOK.encode(text)
        for i, t in enumerate(toks):
            st.push(t)
            if t in LINES:
                running = bool(lb.seen) and max(lb.seen.values()) >= 16
                self.assertEqual(running, line_back(toks[:i + 1]), i)

    def test_repeat_and_line_back_together_are_repeating(self):
        st = stream(RepeatCycle(), LineBack())
        rep, lb = st.detectors
        toks = TOK.encode('some thinking first\n' + LOOP_LINE * 24)
        for i, t in enumerate(toks):
            found = st.push(t)
            if t in LINES:
                mine = rep.feed(st, i, True) is not None or (bool(lb.seen) and max(lb.seen.values()) >= 16)
                self.assertEqual(mine, repeating(toks[:i + 1]), i)
            del found


class StreamTests(unittest.TestCase):
    def test_a_loop_is_found_once_by_each_detector_and_line_back_first(self):
        st = stream(EarlyCycle(), RepeatCycle(), LineBack())
        found = feed(st, 'Let me think.\n' + LOOP_LINE * 40)
        names = [f.detector for f in found]
        self.assertEqual(names[0], 'line_back')          # the 16th writing of the line
        self.assertEqual(sorted(names), ['early_cycle', 'line_back', 'repeat_cycle'])   # each once: latched in its window
        self.assertTrue(all(st.tokens[f.at] in LINES for f in found if f.detector != 'repeat_cycle'))
        self.assertEqual(st.stats()['held'], dict(early_cycle=1, line_back=1, repeat_cycle=1))

    def test_context_is_read_but_never_found_on(self):
        st = stream(LineBack())
        st.open(TOK.encode(LOOP_LINE * 20))               # software's text, or a request's prompt: context
        self.assertEqual(st.stats()['held'], {})
        self.assertEqual(st.detectors[0].seen[tuple(TOK.encode(LOOP_LINE[:-1]))], 20)
        self.assertEqual([f.detector for f in feed(st, LOOP_LINE)], ['line_back'])   # the next one the model writes is found

    def test_the_answer_is_its_own_window(self):
        st = stream(EarlyCycle(), LineBack())
        feed(st, LOOP_LINE * 10)
        st.push(CLOSE)
        self.assertEqual((st.phase, st.floor), ('answer', len(st.tokens)))
        self.assertEqual(feed(st, LOOP_LINE * 10), [])     # 10 in the answer: the thinking's 10 do not count
        self.assertEqual([f.detector for f in feed(st, LOOP_LINE * 6)], ['line_back'])   # early_cycle reads the thinking only

    def test_a_cut_rebuilds_the_window(self):
        st = stream(LineBack())
        feed(st, LOOP_LINE * 15)
        kept = st.tokens[:len(TOK.encode(LOOP_LINE)) * 2]   # the driver cut back to two lines
        st.open(kept)
        self.assertEqual(st.rebuilds, 1)
        self.assertEqual(feed(st, LOOP_LINE * 13), [])     # 2 + 13: not yet 16
        self.assertEqual(len(feed(st, LOOP_LINE)), 1)

    def test_the_loop_floor(self):
        st = stream(LineBack())
        text = TOK.encode(LOOP_LINE * 15)
        st.open(text, floor=len(text))                    # a nudge moved the floor: what came before is not read
        self.assertEqual(feed(st, LOOP_LINE * 15), [])
        self.assertEqual(len(feed(st, LOOP_LINE)), 1)

    def test_loop_detectors_follow_the_arm(self):
        names = [d.name for d in loop_detectors(tir4b.Arm(early_cycle=True, guard_progress=True))]
        self.assertEqual(names, ['early_cycle', 'repeat_cycle', 'line_back'])
        self.assertEqual([d.name for d in loop_detectors(tir4b.Arm())], ['repeat_cycle', 'line_back'])
        self.assertTrue(loop_detectors(tir4b.Arm(guard_progress=True))[0].progress)

    def test_readers_are_called_at_their_place_and_read_only_by_default(self):
        lines, toks = [], []
        lr = LineReader('closed equation', lambda text, st, i: lines.append(text) or Finding('closed equation', i, 'step back'))
        tr = TokenReader('operator', TOK.encode('*'), lambda text, st, i: toks.append(text[-6:]))
        st = stream(lr, tr, decode=TOK.decode)
        found = feed(st, 'So 12 = 3 * 4\nthen 7 * 6\n')
        self.assertEqual(lines, ['So 12 = 3 * 4', 'then 7 * 6'])
        self.assertEqual(toks, [' = 3 *', 'en 7 *'])   # the text so far, its last characters
        self.assertEqual(found, [])                          # acts=False: counted, never handed on
        self.assertEqual(st.stats()['held'], {'closed equation': 1})

    def test_unified_is_read_only_and_counts_against_the_reader(self):
        uw = UnifiedWatch(IDS.equals)
        st = stream(uw, decode=TOK.decode)
        self.assertEqual(feed(st, 'So $3 \\times 4 = 12$ and $x + 1 = 5$\n'), [])
        self.assertEqual(uw.counts['equals'], 2)
        self.assertEqual(uw.counts['signal absent: router'], 2)
        self.assertNotIn('signal absent: probe_L24', uw.counts)   # the probe signals were cut 2026-11-25
        self.assertEqual(uw.counts['both read'] + uw.counts['gate only'] + uw.counts['reader only'] + uw.counts['neither'], 2)
        self.assertGreaterEqual(uw.counts['both read'], 1)   # 3 x 4 is read by both
        self.assertIn('unified', st.stats())


class ConflictRule(unittest.TestCase):
    """S9: never two actions on one step."""
    LOOP = Finding('early_cycle', 40, 'loop')

    def test_no_plan_acts(self):
        arb = Arbiter()
        self.assertEqual(arb.decide([self.LOOP]), [('early_cycle', 'acted', '')])
        act = arb.take()
        self.assertEqual((act.kind, act.at, act.by), ('loop', 40, 'early_cycle'))
        self.assertIsNone(arb.take())

    def test_several_findings_one_action(self):
        arb = Arbiter()
        v = arb.decide([Finding('line_back', 40, 'loop'), self.LOOP, Finding('repeat_cycle', 40, 'loop')])
        self.assertEqual(v[-1], ('early_cycle', 'acted', ''))
        self.assertIn(('line_back', 'declined', 'merged into early_cycle'), v)
        self.assertIn(('repeat_cycle', 'declined', 'merged into early_cycle'), v)
        self.assertEqual(arb.take().by, 'early_cycle')

    def test_an_action_waiting_declines_the_next(self):
        arb = Arbiter()
        arb.decide([self.LOOP])
        self.assertEqual(arb.decide([Finding('line_back', 60, 'loop')]), [('line_back', 'declined', 'pending')])
        self.assertEqual(arb.take().at, 40)

    def test_a_value_being_steered_defers_the_close_to_its_end(self):
        arb = Arbiter()
        self.assertEqual(arb.decide([self.LOOP], PlanState('hard', 35)), [('early_cycle', 'deferred', 'a hard plan')])
        self.assertIsNone(arb.take())                                # nothing while the value is written
        self.assertFalse(arb.release(PlanState('hard', 35), 41))    # still in the value
        self.assertTrue(arb.release(PlanState('none'), 44, (7, 8)))
        act = arb.take()
        self.assertEqual((act.at, act.tail), (44, (7, 8)))          # placed at the value's end, never inside it

    def test_a_queued_plan_goes_first(self):
        arb = Arbiter()
        self.assertEqual(arb.decide([self.LOOP], PlanState('queued')), [('early_cycle', 'deferred', 'a queued plan')])
        self.assertFalse(arb.release(PlanState('hard', 50), 52))     # the queued quote is being steered now
        self.assertTrue(arb.release(PlanState('none'), 60))
        self.assertEqual(arb.take().at, 60)

    def test_a_soft_plan_not_begun_yields(self):
        arb = Arbiter()
        self.assertEqual(arb.decide([self.LOOP], PlanState('soft', 40)), [('early_cycle', 'acted', 'soft plan yields')])
        self.assertEqual(arb.take().at, 40)

    def test_a_deferred_action_declines_the_next_finding(self):
        arb = Arbiter()
        arb.decide([self.LOOP], PlanState('hard', 35))
        self.assertEqual(arb.decide([Finding('line_back', 42, 'loop')], PlanState('hard', 35)), [('line_back', 'declined', 'pending')])

    def test_read_only_finding(self):
        arb = Arbiter()
        self.assertEqual(arb.decide([Finding('closed equation', 9, 'step back', dict(read_only=True))]),
                         [('closed equation', 'declined', 'read-only')])
        self.assertIsNone(arb.take())

    def test_a_step_back_carries_its_plan(self):
        arb = Arbiter()
        arb.decide([Finding('closed equation', 30, 'step back', dict(back=5, steer=(' 7', 'closed equation', '35/5', '7')))])
        act = arb.take()
        self.assertEqual((act.kind, act.back, act.steer[0]), ('step back', 5, ' 7'))

    def test_plan_state_from_the_service(self):
        class A:
            pass
        a, r = A(), A()
        a.plan, r.steer_queue = None, []
        self.assertEqual(plan_state(a, r).kind, 'none')
        r.steer_queue = [('q', 'question quote', 'e', 'v')]
        self.assertEqual(plan_state(a, r).kind, 'queued')

        class P:
            soft = (0, 1)
        a.plan, a.node, a.at = P(), 0, 12
        self.assertEqual(plan_state(a, r), PlanState('soft', 12))
        a.node = 3
        self.assertEqual(plan_state(a, r), PlanState('hard', 12))


def loop_rollout(**arm):
    a = tir4b.Arm(loop_close=True, early_cycle=True, guard_progress=True, **arm)
    return tir4b.Rollout(dict(id='q', suite='arith', question='', answer='1'), 0, [1, 2, 3], a, IDS, TOK, seed=1)


class DriverHook(unittest.TestCase):
    """Rollout.take_stream_action: the service's action applied where a cut still needs a request."""

    def test_a_loop_found_mid_request_is_cut_back_and_closed(self):
        r = loop_rollout()
        text = TOK.encode('First.\n' + LOOP_LINE * 20)
        at = len(TOK.encode('First.\n' + LOOP_LINE * 16)) - 1     # the line end where line_back held
        r.stream_hook = lambda _r: Action('loop', at, 0, None, 'line_back', tuple(text[at - 3:at + 1]))
        r.take(text)
        self.assertEqual(r.phase, 'answer')
        self.assertEqual(r.text(), 'First.\n' + LOOP_LINE * 16 + tir4b.LOOP_CLOSE)
        ev = [e for e in r.events if e['kind'] == 'stream action'][0]
        self.assertEqual((ev['by'], ev['cut_tokens'], ev['at']), ('line_back', len(TOK.encode(LOOP_LINE * 4)), at + 1))
        self.assertEqual(r.dcount['stream line_back'], {'acted': 1})

    def test_refused_when_the_text_moved(self):
        r = loop_rollout()
        r.stream_hook = lambda _r: Action('loop', 5, 0, None, 'line_back', (1, 2, 3))
        r.take(TOK.encode('Nothing like it here\n'))
        self.assertEqual(r.phase, 'think')
        self.assertEqual([e['why'] for e in r.events if e['kind'] == 'stream action refused'], ['the text moved'])

    def test_never_across_softwares_text(self):
        r = loop_rollout()
        r.inject('2*240 = 480\n', 'question line')
        at = len(r.out) + 1   # inside the model's `ab`: 4 back reaches into the question line
        r.stream_hook = lambda _r: Action('step back', at, 4, None, 'closed equation', ())
        r.take(TOK.encode('ab\n'))
        self.assertEqual([e['why'] for e in r.events if e['kind'] == 'stream action refused'], ["the cut would cross software's text"])

    def test_a_step_back_queues_its_plan(self):
        r = loop_rollout(channel=True)
        text = TOK.encode('So 35/5 = 8\n')
        r.stream_hook = lambda _r: Action('step back', len(text) - 1, 3, (' 7', 'closed equation', '35/5', '7'), 'closed equation', ())
        r.take(text)
        self.assertEqual(r.text(), 'So 35/5 =')
        self.assertEqual(r.steer_queue, [(' 7', 'closed equation', '35/5', '7')])
        self.assertEqual(r.phase, 'think')

    def test_off_by_default(self):
        r = loop_rollout()
        self.assertIsNone(r.stream_hook)


class ServiceStreams(unittest.TestCase):
    """The stream inside ChannelService, driven by the fake shim of test_mip_channel."""

    def setUp(self):
        from tools.igc.mip_channel import ChannelService
        from tools.test_mip_channel import PIECES, Shim
        self.svc = ChannelService(triggers=IDS.equals, think_close=CLOSE, pieces=PIECES, tokenizer=TOK)
        self.port = self.svc.start()
        self.shim = Shim(self.port)
        self.shim.recv()
        self.pieces = PIECES

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def _answer(self, act):
        from tools.igc.mip_planner import Planner
        r = loop_rollout(inline_calc=True, inline_plain=True, mathbackend=True, channel=True)
        self.svc.enable_streams(lambda rr: Stream(IDS.lines, CLOSE, loop_detectors(rr.arm)), act=act)
        self.svc.register('a#0#0', r, Planner(r, self.pieces))
        self.shim.open('a#0#0', 0, [1, 2, 3])
        return r

    def test_counted_only_by_default(self):
        r = self._answer(act=False)
        self.shim.toks(0, LOOP_LINE * 20)
        self.shim.ask(0, 1)                                  # a reply: every token before it was read
        st = self.svc.stream_stats()
        self.assertEqual(st['held'].get('line_back'), 1)
        self.assertEqual(st['verdicts'].get('line_back: acted'), 1)
        self.assertEqual(st['verdicts'].get('line_back: not applied (read-only run)'), 1)
        self.assertIsNone(self.svc.take_action(r))

    def test_the_driver_takes_the_action(self):
        r = self._answer(act=True)
        self.shim.toks(0, LOOP_LINE * 20)
        self.shim.ask(0, 1)
        act = self.svc.take_action(r)
        self.assertEqual((act.kind, act.by), ('loop', 'line_back'))
        self.assertEqual(act.at, len(TOK.encode(LOOP_LINE * 16)) - 1)

    def test_a_steered_value_defers_the_close(self):
        r = self._answer(act=True)
        r.steer_queue.append((LOOP_LINE * 3, 'question quote', 'q', 'q'))   # a plan of three lines, steered at the next first sample
        self.shim.toks(0, LOOP_LINE * 14)
        self.shim.ask(0, 1)
        r.out = TOK.encode(LOOP_LINE * 14)
        from tools.igc.mip_planner import Planner
        self.svc.register('a#0#1', r, Planner(r, self.pieces))
        self.shim.open('a#0#1', 0, [1, 2, 3] + r.out)
        self.assertIsNotNone(self.shim.ask(0, 0)['dag'])    # the queued plan is steered now
        self.shim.toks(0, LOOP_LINE * 3)                     # its second line is the 16th: the finding comes inside the plan
        self.shim.ask(0, 1)
        act = self.svc.take_action(r)
        self.assertEqual(act.at, len(TOK.encode(LOOP_LINE * 17)) - 1)   # the end of the plan's text, not the line inside it
        v = self.svc.stream_stats()['verdicts']
        self.assertEqual((v.get('line_back: deferred (a hard plan)'), v.get('line_back: released')), (1, 1))


class DetectReport(unittest.TestCase):
    def test_counts_from_a_played_answer(self):
        from tools.igc.detect_report import run_report
        from tools.test_igc_tir4b import Kernel, play
        r = tir4b.Rollout(dict(id='q', suite='arith', question='', answer='1'), 0, [1, 2, 3],
                          tir4b.Arm(inline_calc=True, inline_plain=True, mathbackend=True, early_cycle=True, loop_close=True), IDS, TOK, seed=1)
        play(r, 'So $3 \\times 4 = 12$.\n' + LOOP_LINE * 40, Kernel([]))
        rec = r.record(lambda row, text: False)
        rep = run_report(r.arm, [rec], flags=dict(inline_calc=True))
        self.assertEqual(rep['= reader (--inline-calc)']['acted'], 1)
        self.assertGreaterEqual(rep['= reader (--inline-calc)']['read'], 1)
        self.assertGreaterEqual(rep['early cycle (--early-cycle)']['read'], 1)
        self.assertEqual(rep['loop handling (--loop-close, --answer-close, --answer-rewind)']['loop close'], 1)
        self.assertEqual(rep['hand-value check (--check-hand)']['status'][:4], 'off:')
        self.assertIn('not set', rep['approx (--approx-put)']['status'])
        self.assertTrue(rep['residual probes']['status'].startswith('off: dropped'))   # the developer, 2026-11-25
        self.assertTrue(rep['UnifiedDetector (--unified-detect)']['status'].startswith('off'))

    def test_stream_rows(self):
        from tools.igc.detect_report import run_report
        rep = run_report(tir4b.Arm(channel=True), [], {}, dict(held={'line_back': 2}, fires={'line_back': 5},
                                                              verdicts={'line_back: acted': 2}, act=False, unified={'equals': 3}))
        self.assertEqual(rep['stream line_back (--stream-detect)'], dict(status='on: counted only', held=2, fires=5, acted=2))
        self.assertEqual(rep['UnifiedDetector (--unified-detect)'], dict(status='on: read-only, never acts', equals=3))


class GluedEquals(unittest.TestCase):
    """--glued-equals: a registration of more trigger tokens for the `=` reader the channel already has."""

    def test_the_tokens(self):
        from tools.test_igc_tir4b import WideTok
        tok = WideTok([')=', ' }=', '|=', '==', '<=', ' +=', '=>', '="', '=-', 'x='])
        got = {tok.decode([i]) for i in tir4b.glued_equals(tok, tir4b.Ids(tok, [6]).equals)}
        self.assertEqual(got, {')=', ' }=', '|=', 'x='})

    def test_the_planner_reads_there_as_after_a_bare_equals(self):
        from tools.igc.mip_planner import Planner
        from tools.test_mip_channel import PIECES
        r = tir4b.Rollout(dict(id='q', suite='arith', question='', answer='1'), 0, [1], tir4b.Arm(inline_calc=True, inline_plain=True,
                          mathbackend=True, channel=True), IDS, TOK, seed=1)
        plan = Planner(r, PIECES).on_trigger('So $(3+4)=', 'think')   # the text the shim's `)=` token ends
        self.assertEqual(plan.text, ' 7')

    def test_needs_the_channel_and_the_reader(self):
        import types
        base = dict(channel=True, inline_calc=True, stream_detect=False, stream_act=False, unified_detect=False, glued_equals=True)
        tir4b.stream_flags(types.SimpleNamespace(**base))
        for bad in (dict(channel=False), dict(inline_calc=False)):
            with self.assertRaises(SystemExit):
                tir4b.stream_flags(types.SimpleNamespace(**{**base, **bad}))


class Flags(unittest.TestCase):
    def test_each_needs_the_one_before(self):
        import types
        ok = types.SimpleNamespace(channel=True, stream_detect=True, stream_act=True, unified_detect=True)
        tir4b.stream_flags(ok)
        for bad in (dict(channel=False, stream_detect=True), dict(stream_detect=False, stream_act=True),
                    dict(stream_detect=False, unified_detect=True)):
            args = types.SimpleNamespace(**{**vars(ok), **bad})
            with self.assertRaises(SystemExit):
                tir4b.stream_flags(args)


class UnifiedDetectorNoProbeTest(unittest.TestCase):
    """The hidden-state probe signals were cut 2026-11-25: not weighed, and a trace that still carries them does not crash."""

    def test_default_weights_have_no_probe(self):
        from tools.igc.unified_detect import UnifiedDetector
        for kind, w in UnifiedDetector().weights.items():
            self.assertFalse([s for s in w if s.startswith('probe_')], kind)

    def test_trace_with_probe_signals_ignores_them(self):
        import numpy as np
        from tools.igc.unified_detect import UnifiedDetector
        d = UnifiedDetector()
        base = {'router': [0.1, 0.9, 0.5], 'text_lr': [0.2, 0.8, 0.4], 'next': [0.3, 0.7, 0.1]}
        with_probe = dict(base, probe_L24=[9.0, 0.0, 1.0], probe_L31=[5.0, 5.0, 0.0])
        a = d.score_trace({'signals': base}, 'comp')
        b = d.score_trace({'signals': with_probe}, 'comp')
        self.assertTrue(np.allclose(a, b))
        with self.assertRaises(ValueError):
            d.score_trace({'signals': {'probe_L24': [1.0]}}, 'comp')

    def test_should_suppress_reflect_uses_next_mass_only(self):
        from tools.igc.unified_detect import UnifiedDetector
        d = UnifiedDetector()
        self.assertFalse(d.should_suppress_reflect(0, 0.9))
        self.assertFalse(d.should_suppress_reflect(3, 0.05))
        self.assertTrue(d.should_suppress_reflect(3, 0.2))


if __name__ == '__main__':
    unittest.main()
