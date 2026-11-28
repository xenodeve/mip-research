"""Tests for --system-route (the developer, 2026-11-26: "what software can do at once, software does; who writes the answer is no
longer a restriction"): (a) a fixed computation read exactly is answered by software at once; (b) a candidate verified exactly and
whole is written as the final answer as the model wrote it; (c) a final answer proved false goes back to the thinking with its fact,
at most ROUTE_RETURNS times. Generated cases with an oracle that is not the reader (sympy), and wordings the reader was not written
from (D19's method): a wording that could change what is asked, or a notation with two readings, is never answered this way."""
import random
import types
import unittest

from tools.igc import answer_class, tir4b
from tools.igc.stream_detect import Action
from tools.test_igc_tir4b import IDS, TOK
from tools.test_mip_channel import PROMPT

try:
    import sympy as sp
except ImportError:   # pragma: no cover
    sp = None

IM_END = TOK.convert_tokens_to_ids('<|im_end|>')
SOLVE = 'Solve for $x$: $2x + 3 = 7$.'


def rollout(question, **arm):
    base = dict(inline_calc=True, inline_plain=True, mathbackend=True, channel=True, system_route=True)
    base.update(arm)
    return tir4b.Rollout(dict(id='q', suite='arith', question=question, answer='1'), 0, PROMPT, tir4b.Arm(**base), IDS, TOK, seed=1)


def boxed(r):
    from tools.igc.standard_score import math_answer
    return math_answer(r.text())


@unittest.skipIf(sp is None, 'sympy is the oracle')
class AtOnce(unittest.TestCase):
    # wordings fixed from English request grammar before the test was written, none of them the reader's own patterns' source
    WORDINGS = ('What is {e}?', '{e} = ?', 'Calculate {e}.', 'Can you calculate {e} for me?', 'Evaluate {e}.', 'Compute {e}, please.',
                'What do you get when you compute {e}?', 'Work out {e}.')

    def test_generated_computations_in_many_wordings(self):
        rnd = random.Random(11)
        for _ in range(60):
            a, b, c, d = rnd.randint(-999, 999), rnd.randint(1, 99), rnd.randint(-99, 99), rnd.randint(1, 50)
            e = f'({a})*{b} - ({c})/{d}'
            gold = sp.Rational(a) * b - sp.Rational(c, d)
            for w in self.WORDINGS:
                q = w.format(e=e)
                r = rollout(q)
                self.assertEqual(r.finish, 'stop', q)
                got = sp.sympify(boxed(r).replace('\\frac{', '(').replace('}{', ')/(').replace('}', ')'))
                self.assertEqual(sp.simplify(got - gold), 0, (q, boxed(r), gold))   # a wrong value written is a stop
                ev = [x for x in r.events if x['kind'] == 'exact answer'][0]
                self.assertEqual((ev['via'], ev['sub']), ('route', 'software_computation'))
                rec = dict(events=r.events, text=r.text())
                self.assertEqual(answer_class.classify_answer(rec), answer_class.WRITTEN_BY_SOFTWARE)
                self.assertEqual(answer_class.written_sub(rec), 'software_computation')

    def test_never_on_a_wording_that_changes_what_is_asked_or_two_readings(self):
        for q in ('Round 7/3 to the nearest integer.', 'What is the remainder when 17 is divided by 5?',
                  'Is 17*3 - 2 prime?', 'What is twice the result of 3*4?', 'What is 6/2(1+2)?', 'What is 1/2x when x = 4?',
                  'A shop sells 3 apples for 2 dollars. What do 9 apples cost?', SOLVE, 'What is 7/3 in decimal form?'):
            r = rollout(q)
            self.assertIsNone(r.finish, q)
            self.assertEqual(r.out, [], q)

    def test_off_by_default(self):
        r = rollout('What is 2*3?', system_route=False)
        self.assertIsNone(r.finish)
        self.assertFalse(tir4b.Arm().system_route)


class WritesTheVerifiedValue(unittest.TestCase):
    def test_b_writes_the_models_value_after_the_close(self):
        r = rollout(SOLVE)
        line = TOK.encode('So $x = 2$.\n')
        r.stream_hook = lambda _r: Action('close', len(line) - 1, 0, None, 'candidate_check', tuple(line[-4:]),
                                          dict(value='2', route='conditions', line='So $x = 2$.'))
        r.take(line + TOK.encode('more'))
        self.assertEqual(r.finish, 'stop')
        self.assertEqual(r.out[-1], IM_END)
        self.assertTrue(r.text().startswith('So $x = 2$.\n</think>\n\nThe final answer is $\\boxed{2}$.'))
        rec = dict(events=r.events, text=r.text())
        self.assertEqual(answer_class.classify_answer(rec), answer_class.WRITTEN_BY_SOFTWARE)
        self.assertEqual(answer_class.written_sub(rec), 'model_verified_value')

    def test_without_the_route_b_only_closes(self):
        r = rollout(SOLVE, system_route=False)
        line = TOK.encode('So $x = 2$.\n')
        r.stream_hook = lambda _r: Action('close', len(line) - 1, 0, None, 'candidate_check', tuple(line[-4:]), dict(value='2'))
        r.take(line)
        self.assertIsNone(r.finish)
        self.assertEqual(r.phase, 'answer')


class SecondEvaluator(unittest.TestCase):
    """Every value software writes into a final answer goes through second_eval: written only when the two agree (2026-11-26)."""

    def test_a_is_not_answered_when_the_second_evaluator_differs_or_cannot_read(self):
        from unittest import mock
        for verdict in ('differ', 'not read'):
            with mock.patch('tools.igc.second_eval.confirm', return_value=(verdict, 'x')):
                r = rollout('What is 2*3 + 4?')
            self.assertIsNone(r.finish, verdict)
            self.assertEqual([e['kind'] for e in r.events], ['two evaluators refused'])
        # a surd is the untrusted form `fixed surd or power` (the third review of 2026-11-26): the trust gate refuses route (a),
        # the refusal recorded, and the model thinks
        r = rollout('Simplify sqrt(12) + sqrt(3).')
        self.assertIsNone(r.finish)
        self.assertEqual([e['kind'] for e in r.events], ['trust gate refused'])
        # behind the gate, unchanged: since 2026-11-26 the second evaluator reads surds exactly, and agrees: with the gate patched
        # to allow, answered at once
        with mock.patch('tools.igc.trust_gate.act_allowed', return_value=(True, 'patched for the test')):
            r = rollout('Simplify sqrt(12) + sqrt(3).')
        self.assertEqual((r.finish, boxed(r)), ('stop', '3\\sqrt{3}'))
        r = rollout('Simplify sqrt[3]{2} + 1.')   # a root outside the square-root field: not read, so the model thinks
        self.assertIsNone(r.finish)
        with mock.patch('tools.igc.trust_gate.act_allowed', return_value=(True, 'patched for the test')):
            r = rollout('Simplify sqrt[3]{2} + 1.')   # and not because of the gate alone: with it allowing, still not answered
        self.assertIsNone(r.finish)

    def _close(self, r, value, text):
        line = TOK.encode(text)
        r.stream_hook = lambda _r: Action('close', len(line) - 1, 0, None, 'candidate_check', tuple(line[-4:]), dict(value=value))
        r.take(line)

    def test_b_writes_only_what_the_second_evaluator_confirms(self):
        r = rollout(SOLVE)
        self._close(r, '2', 'So $x = 2$.\n')
        self.assertEqual(r.finish, 'stop')
        q = 'What integer $x$ satisfies $\\frac{1}{4}<\\frac{x}{7}<\\frac{1}{3}$?'   # an inequality: nothing the second reads
        r = rollout(q)
        self._close(r, '2', 'So $x = 2$.\n')
        # round 4 (J1, J2): the close is an act, asked again at the chokepoint where it is applied; an inequality is an untrusted
        # form, so nothing is cut or closed and the refusal is recorded
        self.assertIsNone(r.finish)
        self.assertEqual(r.phase, 'think')
        self.assertTrue(any(e['kind'] == 'stream action refused' and e['why'] == 'the trust gate' for e in r.events), r.events)
        from unittest import mock
        with mock.patch('tools.igc.trust_gate.act_allowed', return_value=(True, 'patched for the test')):
            r = rollout(q)
            self._close(r, '2', 'So $x = 2$.\n')   # behind the gate: the second evaluator reads nothing, so no write
        self.assertIsNone(r.finish)
        self.assertEqual(r.phase, 'answer')   # closed only: the model answers

    def test_the_old_flags_are_the_routes_reader_and_write(self):
        # --exact-answer and --verified-close read the question with the route's reader: a question the checker refuses is not theirs
        for q in ('What is 6/2(1+2)?', 'Round 7/3 to the nearest integer.'):
            r = rollout(q, system_route=False, exact_answer=True, verified_close=True)
            self.assertIsNone(r.exact_value(), q)
            self.assertIsNone(r.own_exact(), q)
        r = rollout('What is 7/3*2?', system_route=False, exact_answer=True)
        self.assertEqual(r.exact_value(), r.route_read())

    def test_the_loop_block_is_sandbox_open_forces_loop_moment(self):
        r = rollout(SOLVE, system_route=False, loop_close=True, execute=True, sandbox_open='force')
        r.out = TOK.encode('We try.\n' + 'Let me try again.\n' * 30)
        r.on_loop()
        self.assertEqual(r.steer_queue[-1][:2], (tir4b.LOOP_FENCE, 'fence open'))
        self.assertEqual([e['kind'] for e in r.events][-1], 'loop block')


class ReturnsAFalseAnswer(unittest.TestCase):
    def _answer(self, r, text):
        r.take(TOK.encode('Thinking.\n') + [IDS.think_close])
        r.take(TOK.encode(text) + [IM_END])

    def test_c_sends_a_false_answer_back_with_its_fact_then_lets_it_stand(self):
        r = rollout(SOLVE)
        self._answer(r, '\n\nThe answer is $\\boxed{3}$.')
        self.assertIsNone(r.finish)
        self.assertEqual(r.phase, 'think')
        self.assertNotIn('</think>', r.text())
        self.assertTrue(r.text().endswith('At $x = 3$: $2x + 3 = 9$ and $7$, and $9 \\neq 7$.\n'), r.text())
        ev = [e for e in r.events if e['kind'] == 'answer returned'][0]
        self.assertEqual(ev['returns'], 1)
        self.assertNotIn('value', ev)   # the fact carries no value: the class is untouched
        self._answer(r, '\n\nThe answer is $\\boxed{3}$.')
        self.assertEqual(r.returns, 2)
        self._answer(r, '\n\nThe answer is $\\boxed{3}$.')   # at the bound: the answer stands
        self.assertEqual(r.finish, 'stop')

    def test_a_right_or_unknown_answer_stands(self):
        for text in ('\n\nThe answer is $\\boxed{2}$.', '\n\nThe answer is $\\boxed{1/2x}$.'):
            r = rollout(SOLVE)
            self._answer(r, text)
            self.assertEqual(r.finish, 'stop', text)


class Flags(unittest.TestCase):
    def test_needs_the_stream(self):
        base = dict(channel=True, inline_calc=True, stream_detect=True, stream_act=False, unified_detect=False, glued_equals=False,
                    closed_equation=False, algorithm_track=False, repetend=False, steer_needed=False, system_route=True)
        tir4b.stream_flags(types.SimpleNamespace(**base))
        with self.assertRaises(SystemExit):
            tir4b.stream_flags(types.SimpleNamespace(**{**base, 'stream_detect': False}))

    def test_the_gate_exempts_only_what_the_route_removes(self):
        import importlib.util
        import tempfile
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location('ig_for_test', root / 'scripts' / 'pc' / 'integration_gate.py')
        ig = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ig)
        seen = {}

        def run_fn(tok, out, **kw):
            seen.update(kw)
            return 'fail', 'stub', None
        args = types.SimpleNamespace(answers=('a#0',), fresh=True, tok='t', tir4b='', live=1)
        with tempfile.TemporaryDirectory() as d:
            ig.run_set('system-route', ['--system-route'], args, 'c', Path(d), run_fn=run_fn)
            self.assertEqual(seen['required'], ('loop close', 'steered value'))
            seen.clear()
            ig.run_set('base', ['--channel'], args, 'c', Path(d), run_fn=run_fn)
            self.assertNotIn('required', seen)   # every other set keeps the preflight's own requirement
            # the all-together set holds no route, so it keeps every requirement; the route's own all-together set is exempted
            sets = dict(ig.SMOKE.gate_flag_sets())
            seen.clear()
            ig.run_set('all', sets['all'], args, 'c', Path(d), run_fn=run_fn)
            self.assertNotIn('required', seen)
            seen.clear()
            ig.run_set('all-route', sets['all-route'], args, 'c', Path(d), run_fn=run_fn)
            self.assertEqual(seen['required'], ('loop close', 'steered value'))

    def test_the_system_total(self):
        recs = [dict(events=[dict(kind='exact answer', sub='software_computation')], right=True, text=''),
                dict(events=[dict(kind='verified close', sub='model_verified_value')], right=False, text=''),
                dict(events=[], right=True, text='')]
        s = answer_class.summarize_system(recs)
        self.assertEqual(s['system'], dict(answers=3, right=2))
        self.assertEqual(s['written_by_software']['software_computation'], dict(answers=1, right=1))
        self.assertEqual(s['written_by_software']['model_verified_value'], dict(answers=1, right=0))


if __name__ == '__main__':
    unittest.main()
