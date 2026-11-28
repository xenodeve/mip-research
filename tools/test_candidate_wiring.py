"""Tests for the wiring of the developer's rulings of 2026-11-26: B (--verified-candidate-close), C (--wrong-path silent / fact /
reason) and A (--sandbox-open bias / force). The readers on the stream (stream_readers.CandidateReader, the closed-equation reader's C
form, sandbox_gate.SandboxOpen), the conflict rule for a close, the planner's bias plans, the driver's acts and events, the answer
classes, the flags, and the service with the fake shim of test_mip_channel end to end. No model, no code run on this PC: a block's
run uses a fake kernel."""
import types
import unittest
from unittest import mock

from tools.igc import answer_class, tir4b, trust_gate
from tools.igc.candidate_check import WRONG_PATH_SENTENCE
from tools.igc.mip_channel import ChannelService
from tools.igc.mip_planner import WRONG_BAN, Planner
from tools.igc.sandbox_gate import FENCE, SandboxOpen
from tools.igc.stream_detect import Action, Arbiter, Finding, PlanState, Stream, loop_detectors
from tools.igc.stream_readers import CandidateReader, readers
from tools.test_igc_tir4b import IDS, SPECIAL, TOK
from tools.test_mip_channel import PIECES, PROMPT, Shim

LINES = (198, 271)
CLOSE = SPECIAL['</think>']
FIXED = 'What is 20*(-8)/(-60)*329?'   # 2632/3
SOLVE = 'Solve for $x$: $2x + 3 = 7$.'


def rollout(question=FIXED, **arm):
    base = dict(inline_calc=True, inline_plain=True, mathbackend=True, no_digit_join=True, channel=True)
    base.update(arm)
    return tir4b.Rollout(dict(id='q', suite='arith', question=question, answer='1'), 0, PROMPT, tir4b.Arm(**base), IDS, TOK, seed=1)


def stream(r, **kw):
    return Stream(LINES, CLOSE, readers(r, **kw), decode=TOK.decode)


def push(st, text):
    found = []
    for t in TOK.encode(text):
        found += st.push(t)
    return found


def applied(st):
    """The driver applied the reader's act: its cut rebuilds the stream (the review of 2026-11-26, R12: a reader's state changes only
    when its act is applied, never when the finding is handed to the arbiter)."""
    toks = list(st.tokens)
    st.open([])   # the text rebuilt (as after a cut), then the same text read again
    st.open(toks)


class VerifiedClose(unittest.TestCase):
    def test_a_true_whole_candidate_closes_at_its_line_end(self):
        r = rollout(verified_candidate_close=True)
        st = stream(r, candidate=True)
        found = push(st, 'We compute.\nSo the answer is 2632/3.\n')
        self.assertEqual(len(found), 1)
        f = found[0]
        self.assertEqual((f.detector, f.kind, f.detail['back']), ('candidate_check', 'close', 0))
        self.assertEqual(TOK.decode(st.tokens[:f.at + 1]), 'We compute.\nSo the answer is 2632/3.\n')
        self.assertEqual(f.detail['info']['route'], 'fixed')
        self.assertEqual(st.detectors[0].reader_counts['held: close'], 1)

    def test_once_an_answer_and_never_on_unknown_false_or_hypothesis(self):
        r = rollout(verified_candidate_close=True)
        st = stream(r, candidate=True)
        # 879 is the false candidate (878, the rounding of 877.33..., is unknown by the developer's ruling of 2026-11-26)
        self.assertEqual(push(st, 'If so, the answer is 2632/3.\nThe answer is 877.\nThe answer is 879.\n'), [])
        self.assertEqual(len(push(st, 'So the answer is 2632/3.\n')), 1)
        applied(st)
        self.assertEqual(push(st, 'So the answer is 2632/3.\n'), [])   # once an answer
        c = st.detectors[0].reader_counts
        self.assertEqual((c['candidates unknown'], c['candidates false'], c['declined: under a hypothesis or rejection word']), (1, 1, 1))

    def test_a_root_that_is_not_the_whole_answer_does_not_close(self):
        r = rollout(question='If $x^2 = 9$, what is $x$?', verified_candidate_close=True)
        st = stream(r, candidate=True)
        self.assertEqual(push(st, 'So $x = 3$.\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['declined: true, not certified the whole answer'], 1)

    def test_the_driver_closes_and_the_answer_stays_the_models_own(self):
        r = rollout(verified_candidate_close=True)
        text = 'So the answer is 2632/3.\n'
        line = TOK.encode(text)
        r.stream_hook = lambda _r: Action('close', len(line) - 1, 0, None, 'candidate_check', tuple(line[-4:]),
                                          dict(value='2632/3', route='fixed', line='So the answer is 2632/3.'))
        r.take(line + TOK.encode('and more thinking'))
        self.assertEqual(r.text(), text + '</think>\n\n')
        self.assertEqual(r.phase, 'answer')
        ev = [e for e in r.events if e['kind'] == 'verified candidate close'][0]
        self.assertEqual(ev['value'], '2632/3')
        rec = dict(events=r.events, text=r.text() + 'The answer is $\\boxed{\\frac{2632}{3}}$.')
        self.assertEqual(answer_class.classify_answer(rec), answer_class.MODEL_OWN)

    def test_a_close_across_a_value_being_steered_is_declined(self):
        for state in ('hard', 'queued'):
            arb = Arbiter()
            v = arb.decide([Finding('candidate_check', 9, 'close', dict(back=0))], PlanState(state, 5))
            self.assertEqual(v, [('candidate_check', 'declined', f'a step back across a {state} plan')])


class WrongPath(unittest.TestCase):
    def test_fact_steps_back_to_the_line_start_and_steers_the_fact(self):
        r = rollout(question=SOLVE, wrong_path='fact')
        st = stream(r, wrong_path='fact')
        before = 'We solve it.\n'
        f = push(st, before + 'So $x = 3$.\n')[0]
        self.assertEqual(f.kind, 'step back')
        cut = len(st.tokens) - f.detail['back']
        self.assertEqual(TOK.decode(st.tokens[:cut]), before)
        text, kind, _, fact = f.detail['steer']
        self.assertEqual(kind, 'wrong path (fact)')
        self.assertEqual(text, fact + '\n')
        self.assertIn('x = 3', fact)
        self.assertIn('9', fact)          # the left side's value at the candidate
        self.assertIn('7', fact)          # the right side's
        self.assertNotIn('x = 2', fact)   # never the right value

    def test_reason_adds_the_one_fixed_sentence(self):
        r = rollout(question=SOLVE, wrong_path='sentence')
        f = push(stream(r, wrong_path='sentence'), 'So $x = 3$.\n')[0]
        self.assertTrue(f.detail['steer'][0].endswith(WRONG_PATH_SENTENCE + '\n'))
        self.assertEqual(f.detail['steer'][1], 'wrong path (sentence)')

    def test_silent_steps_back_to_the_value_and_lowers_its_first_tokens(self):
        r = rollout(question=SOLVE, wrong_path='silent')
        st = stream(r, wrong_path='silent')
        f = push(st, 'So the answer is 13.\n')[0]
        cut = len(st.tokens) - f.detail['back']
        self.assertEqual(TOK.decode(st.tokens[:cut]).rstrip(), 'So the answer is')
        self.assertEqual(f.detail['steer'][:2], ('', 'wrong path (silent)'))
        r.steer_queue.append(f.detail['steer'])
        plan = Planner(r, PIECES).pending()
        self.assertIsNone(plan.dag)
        self.assertEqual(len(plan.bias), 1)
        firsts = set(plan.bias[0])
        self.assertTrue(firsts and all(b == WRONG_BAN for b in plan.bias[0].values()))
        self.assertTrue(all('13'.startswith(PIECES[t].strip()) or (' 13').startswith(PIECES[t]) for t in firsts))

    def test_never_twice_on_one_value(self):
        r = rollout(question=SOLVE, wrong_path='fact')
        st = stream(r, wrong_path='fact')
        self.assertEqual(len(push(st, 'So $x = 3$.\n')), 1)
        applied(st)
        self.assertEqual(push(st, 'So $x = 3$.\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['declined: the same false value again after an act'], 1)

    def test_an_act_not_applied_is_offered_again(self):
        # R12: no cut came after the finding (the arbiter declined it, or the driver voided it): the reader offers it again, and the
        # state (the value acted on, the count of acts) has not changed
        r = rollout(question=SOLVE, wrong_path='fact')
        st = stream(r, wrong_path='fact')
        self.assertEqual(len(push(st, 'So $x = 3$.\n')), 1)
        self.assertEqual(len(push(st, 'So $x = 3$.\n')), 1)
        c = st.detectors[0].reader_counts
        self.assertEqual((c['offered, not applied: wrong path (fact)'], st.detectors[0].n_acts), (1, 0))

    def test_precedence_a_fixed_computation_is_never_named_false(self):
        # software knows the right value of a fixed computation: it steers it by its own mechanisms, C stays out (2026-11-26)
        for wp in ('silent', 'check', 'fact', 'sentence'):
            r = rollout(question=FIXED, wrong_path=wp)
            st = stream(r, wrong_path=wp)
            self.assertEqual(push(st, 'The answer is 879.\nThe answer is 877.\nThe answer is 878.\n'), [])
            c = st.detectors[0].reader_counts
            # 877 and 878 (floor and rounding of 877.33...: the ruling of 2026-11-26): unknown, not counted; 879: declined
            self.assertEqual(c['declined: software knows the right value (a fixed computation)'], 1)

    def test_precedence_a_d8_line_keeps_the_steered_number(self):
        for wp in ('silent', 'check', 'fact', 'sentence'):
            r = rollout(question='Divide 230104 by 28763.', closed_equation=True, wrong_path=wp)
            st = Stream(LINES, CLOSE, readers(r, closed=True), decode=TOK.decode)
            f = push(st, 'We look at 230104.\nThen $230104 = 16 \\times 28763$.\n')[0]
            self.assertEqual(f.detail['steer'], ('8', 'closed equation', '230104 = 16 \\times 28763', '8'))

    def test_a_false_line_with_no_number_fixed_is_declined_by_the_trust_gate(self):
        """The third review of 2026-11-26: the closed line decomposition is not a trusted form, so --wrong-path does not act on it."""
        r = rollout(question='What is 604023/70?', closed_equation=True, wrong_path='fact')
        st = Stream(LINES, CLOSE, readers(r, closed=True), decode=TOK.decode)
        self.assertEqual(push(st, 'We look.\nThen $604023 = 21 \\times 86289$.\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['declined: the trust gate (wrong path on a line)'], 1)

    @mock.patch.dict(trust_gate.FORMS, {'closed line decomposition': (True, 'trusted for this test of the mechanism only')})
    def test_a_false_line_with_no_number_fixed_gets_the_fact(self):
        r = rollout(question='What is 604023/70?', closed_equation=True, wrong_path='fact')
        st = Stream(LINES, CLOSE, readers(r, closed=True), decode=TOK.decode)
        before = 'We look.\n'
        f = push(st, before + 'Then $604023 = 21 \\times 86289$.\n')[0]
        cut = len(st.tokens) - f.detail['back']
        self.assertEqual(TOK.decode(st.tokens[:cut]), before)
        text, kind, _, fact = f.detail['steer']
        self.assertEqual(kind, 'wrong path (fact)')
        self.assertEqual(fact, '$604023$ and $21 \\times 86289 = 1812069$, and $604023 \\neq 1812069$.')
        self.assertEqual(text, fact + '\n')

    @mock.patch.dict(trust_gate.FORMS, {'closed line decomposition': (True, 'trusted for this test of the mechanism only')})
    def test_a_false_line_with_no_number_fixed_silent_is_declined(self):
        r = rollout(question='What is 604023/70?', closed_equation=True, wrong_path='silent')
        st = Stream(LINES, CLOSE, readers(r, closed=True), decode=TOK.decode)
        self.assertEqual(push(st, 'We look.\nThen $604023 = 21 \\times 86289$.\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['declined: --wrong-path silent, no single false number on the line'], 1)

    def test_an_evaluation_or_a_retracted_line_is_never_named_false(self):
        for text in ('So $-139241497 / 13 = -10718044$.\n',                 # N / d = q: software knows N / d
                     'So $989 = 19 \\times 52$. Wait, that is not right.\n'):   # the line rejects itself
            r = rollout(question='What is 604023/70?', closed_equation=True, wrong_path='fact')
            st = Stream(LINES, CLOSE, readers(r, closed=True), decode=TOK.decode)
            self.assertEqual(push(st, 'We look.\n' + text), [], text)

    def test_a_remainder_line_is_never_named_false(self):
        r = rollout(question='What is 604023/70?', closed_equation=True, wrong_path='fact')
        st = Stream(LINES, CLOSE, readers(r, closed=True), decode=TOK.decode)
        self.assertEqual(push(st, 'We look.\nThen $1234 = 33 \\times 37 + 23$ maybe.\nSo $1235 = 31 \\times 39 + 20$.\n'), [])

    def test_the_answer_class_never_counts_a_wrong_path_value(self):
        rec = dict(text='The answer is $\\boxed{878}$.', events=[dict(kind='steered value', what='wrong path (silent)', value='878',
                                                                         done=None)])
        self.assertEqual(answer_class.classify_answer(rec), answer_class.MODEL_OWN)


class Open(unittest.TestCase):
    TRIAL = [f'Is 1000003 divisible by {p}? No.' for p in (2, 3, 5)]

    def _gate(self, mode):
        g = SandboxOpen('', encode=lambda t: list(range((len(t) + 2) // 3)), mode=mode)

        class _S:
            floor, latched, decode = 0, set(), None
        s = _S()
        g.reset(s)
        g._start(0)
        g.primed = True
        out = [g.line(s, k, k, ln, True) for k, ln in enumerate(self.TRIAL)]
        return g, [f for f in out if f is not None]

    def test_bias_at_the_point_a_block_would_pay(self):
        g, found = self._gate('bias')
        self.assertEqual(len(found), 1)
        f = found[0]
        self.assertEqual((f.kind, f.detail['back'], f.detail['steer'][1]), ('step back', 0, 'fence bias'))
        pay = [p for p in g.points if p['output'] == 'block would pay'][0]
        import math
        self.assertAlmostEqual(float(f.detail['steer'][3]), math.log(pay['predicted_hand_tokens'] / pay['block_cost']), places=5)

    def test_force_steers_the_fence_alone(self):
        _, found = self._gate('force')
        self.assertEqual(found[0].detail['steer'][:2], (FENCE, 'fence open'))
        self.assertEqual(FENCE.strip(), '```python')   # no sentence

    def test_the_planner_raises_the_fence_tokens(self):
        r = rollout(sandbox_open='bias', execute=True)
        r.steer_queue.append(('', 'fence bias', 'sandbox gate: trial division', '1.500000'))
        plan = Planner(r, PIECES).pending()
        self.assertIsNone(plan.dag)
        self.assertTrue(plan.bias[0])
        self.assertTrue(all(PIECES[t].lstrip(' \n').startswith('```') and b == 1.5 for t, b in plan.bias[0].items()))

    def test_the_run_comes_back_through_the_channel_and_the_class_is_guided(self):
        r = rollout(sandbox_open='bias', execute=True)
        r.enter('model')
        r.pending = 'print(2632/3)'

        class Kernel:
            def __init__(self):
                self.ran = []

            def alive(self):
                return True

            def run(self, code):
                self.ran.append(code)
                return True, '877.3333333333334\n'

            def close(self):
                pass
        r.run_pending(Kernel)
        self.assertEqual(r.phase, 'think')
        item = r.steer_queue[-1]
        self.assertEqual(item[1], 'block output')
        self.assertIn('877.3333333333334', item[0])
        ev = [e for e in r.events if e['kind'] == 'output'][0]
        self.assertEqual((ev['via'], ev['ok'], ev['shown'].strip()), ('channel', True, '877.3333333333334'))
        rec = dict(text='</think>\n\nThe answer is $\\boxed{877.3333333333334}$.', events=r.events)
        self.assertEqual(answer_class.classify_answer(rec), answer_class.GUIDED_BY_SOFTWARE)


class Flags(unittest.TestCase):
    BASE = dict(channel=True, inline_calc=True, stream_detect=True, stream_act=False, unified_detect=False, glued_equals=False,
                closed_equation=False, algorithm_track=False, repetend=False, steer_needed=False, execute=True,
                verified_candidate_close=True, wrong_path='sentence', sandbox_open='bias')

    def test_each_needs_what_it_reads(self):
        tir4b.stream_flags(types.SimpleNamespace(**self.BASE))
        for bad in (dict(stream_detect=False), dict(execute=False)):
            with self.assertRaises(SystemExit, msg=bad):
                tir4b.stream_flags(types.SimpleNamespace(**{**self.BASE, **bad}))

    def test_off_by_default(self):
        a = tir4b.Arm()
        self.assertEqual((a.verified_candidate_close, a.wrong_path, a.sandbox_open), (False, None, None))
        self.assertEqual(readers(rollout()), [])

    def test_the_cli(self):
        ns = tir4b_cli(['--verified-candidate-close', '--wrong-path', 'silent', '--sandbox-open', 'force'])
        self.assertEqual((ns.verified_candidate_close, ns.wrong_path, ns.sandbox_open), (True, 'silent', 'force'))
        ns = tir4b_cli([])
        self.assertEqual((ns.verified_candidate_close, ns.wrong_path, ns.sandbox_open), (False, None, None))


def tir4b_cli(extra):
    """tir4b's own `run` parser on its required arguments plus `extra` (run() itself replaced: nothing is started)."""
    from unittest import mock
    got = {}
    with mock.patch.object(tir4b, 'run', lambda args: got.setdefault('ns', args)):
        tir4b.main(['run', '--model', 'm', '--rows', 'r', '--out', 'o'] + extra)
    return got['ns']


class ServiceEndToEnd(unittest.TestCase):
    """The service with the candidate reader acting (no --stream-act), fed by the fake shim: the action waits for the driver."""

    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=CLOSE, pieces=PIECES, tokenizer=TOK)
        self.shim = Shim(self.svc.start())
        self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def _answer(self, **arm):
        r = rollout(**arm)
        vcc, wp = arm.get('verified_candidate_close', False), arm.get('wrong_path')
        self.svc.enable_streams(lambda rr: Stream(IDS.lines, CLOSE, loop_detectors(rr.arm) + readers(rr, candidate=vcc, wrong_path=wp),
                                                  decode=TOK.decode), act=False, acting={'candidate_check'})
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        return r

    def test_b_the_close_waits_for_the_driver(self):
        r = self._answer(verified_candidate_close=True)
        self.shim.toks(0, 'So the answer is 2632/3.\n')
        self.shim.ask(0, 1)
        act = self.svc.take_action(r)
        self.assertEqual((act.kind, act.by, act.back), ('close', 'candidate_check', 0))
        self.assertEqual(self.svc.stream_stats()['readers']['candidate_check']['held: close'], 1)

    def test_c_the_fact_waits_for_the_driver_and_is_steered_at_the_next_request(self):
        r = self._answer(question=SOLVE, wrong_path='fact')
        text = 'So $x = 3$.\n'
        self.shim.toks(0, text)
        self.shim.ask(0, 1)
        act = self.svc.take_action(r)
        self.assertEqual((act.kind, act.steer[1]), ('step back', 'wrong path (fact)'))
        r.stream_hook = lambda _r: act
        r.take(TOK.encode(text))
        self.assertEqual(r.text(), '')
        self.assertEqual(r.steer_queue[0][1], 'wrong path (fact)')
        plan = Planner(r, PIECES).pending()
        self.assertEqual(plan.text, act.steer[0])
        tir4b.mark_applied(r.events + [dict(kind='steered value', what='wrong path (fact)', done=True)])


class ForkBank(unittest.TestCase):
    """The fork bank's arms (tools/igc/fork_probe.py, kinds verified_close and wrong_path): each act once at the cut, none in base."""

    def _row(self, kind, text, act):
        return dict(id='q#0', suite='arith', question=FIXED, answer='2632/3', prompt_ids=list(PROMPT), prefix_ids=TOK.encode(text),
                    prefix_spans=[], arm_kw=dict(inline_calc=True, inline_plain=True, channel=True, closed_equation=True),
                    fork_kind=kind, act=act)

    def test_b_treat_closes_and_base_thinks_on(self):
        from tools.igc import fork_probe
        row = self._row('verified_close', 'So the answer is 2632/3.\n', dict(value='2632/3', route='fixed'))
        t = fork_probe.build_rollout(row, 0, 1, 'treat', 'verified_close', IDS, TOK)
        self.assertEqual((t.phase, t.text()), ('answer', 'So the answer is 2632/3.\n</think>\n\n'))
        self.assertEqual([e['kind'] for e in t.events], ['verified candidate close'])
        self.assertFalse(t.arm.channel)
        b = fork_probe.build_rollout(row, 0, 1, 'base', 'verified_close', IDS, TOK)
        self.assertEqual((b.phase, b.events), ('think', []))

    def test_b_write_puts_the_verified_value_as_the_answer(self):
        from tools.igc import fork_probe
        row = self._row('verified_close', 'So the answer is 2632/3.\n', dict(value='2632/3', route='fixed'))
        w = fork_probe.build_rollout(row, 0, 1, 'write', 'verified_close', IDS, TOK)
        self.assertEqual(w.finish, 'stop')
        self.assertTrue(w.text().startswith('So the answer is 2632/3.\n</think>\n\nThe final answer is $\\boxed{2632/3}$.'))
        from tools.igc import answer_class
        self.assertEqual(answer_class.written_sub(dict(events=w.events)), 'model_verified_value')

    def test_c_on_an_untrusted_line_form_is_refused(self):
        """Round 4 (J2): every fork arm acts only through the gate; `closed line decomposition` is untrusted, so the act arms raise
        and only base runs."""
        from tools.igc import fork_probe
        fact = '$604023$ and $21 \\times 86289 = 1812069$, and $604023 \\neq 1812069$.'
        row = self._row('wrong_path', 'We look.\n', dict(unit='604023 = 21 \\times 86289', fact=fact))
        for arm in ('check', 'fact', 'sentence'):
            with self.assertRaises(ValueError):
                fork_probe.build_rollout(row, 0, 1, arm, 'wrong_path', IDS, TOK)
        self.assertEqual(fork_probe.build_rollout(row, 0, 1, 'base', 'wrong_path', IDS, TOK).events, [])

    @mock.patch.dict(trust_gate.FORMS, {'closed line decomposition': (True, 'trusted for this test of the mechanism only')})
    def test_c_fact_and_reason_put_the_line_at_the_cut(self):
        from tools.igc import fork_probe
        fact = '$604023$ and $21 \\times 86289 = 1812069$, and $604023 \\neq 1812069$.'
        row = self._row('wrong_path', 'We look.\n', dict(unit='604023 = 21 \\times 86289', fact=fact))
        f = fork_probe.build_rollout(row, 0, 1, 'fact', 'wrong_path', IDS, TOK)
        self.assertEqual(f.text(), 'We look.\n' + fact + '\n')
        r = fork_probe.build_rollout(row, 0, 1, 'sentence', 'wrong_path', IDS, TOK)
        self.assertEqual(r.text(), 'We look.\n' + fact + '\n' + WRONG_PATH_SENTENCE + '\n')
        b = fork_probe.build_rollout(row, 0, 1, 'base', 'wrong_path', IDS, TOK)
        self.assertEqual((b.text(), b.events), ('We look.\n', []))


if __name__ == '__main__':
    unittest.main()
