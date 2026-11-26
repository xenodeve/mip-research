"""Independent review tests (Gemini, 2026-11-26) against commit 1323e69e50cfd776da92afea82baa8234c1e809e.

Each test reproduces a finding from C:\\Users\\top00\\AppData\\Local\\Temp\\mip-review-gemini-2026-11-26.md and fails on 1323e69.
No production code is changed.
"""
import io
import json
import math
import random
import tarfile
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

from tools.igc import candidate_check as cc
from tools.igc import exact_score as es
from tools.igc import preflight_stamp
from tools.igc import question_read as qr
from tools.igc import second_eval as se
from tools.igc import stream_detect as sd
from tools.igc import stream_readers as sr
from tools.igc.tir4b import spelled
from tools import test_rule_of_voice as rov
from scripts.colab import session_driver
from scripts.pc import session3_uploads


def _route_a(question):
    """Simulate tir4b.Rollout.route_at_start: route_read + final_write_ok."""
    got = qr.read_exact(question)
    if got is None:
        return None
    rq = cc.read_question(question)
    if rq.kind != 'fixed' or rq.expr != got[0]:
        return None
    val = got[1]
    if isinstance(val, Fraction):
        text = spelled(val)
    elif hasattr(val, 'has_pi') and not val.has_pi():
        from tools.igc.exactexpr import spell
        text = spell(val)
    else:
        return None
    if se.confirm(got[0], text, 'value')[0] != 'agree':
        return None
    if se.confirm_question(question, text)[0] != 'agree':
        return None
    return got[0], text


def _route_b_writes(question, candidate):
    """Simulate tir4b.Rollout route (b): candidate_check unique=True + verified_write_checks + final_write_ok."""
    rq = cc.read_question(question)
    v = cc.check(question, candidate, rq)
    if v.status != 'true' or not v.unique:
        return False
    if rq.kind == 'fixed':
        return se.confirm(rq.expr, candidate, 'value')[0] == 'agree' and se.confirm_question(question, candidate)[0] == 'agree'
    if rq.kind == 'conditions' and len(rq.unknowns) == 1 and rq.asks == 'value':
        if all(set(c.rels) == {'='} for c in rq.conditions):
            for c in rq.conditions:
                sides = [cc._put_letter(t, rq.unknowns[0], '(' + candidate + ')', times=True) for t, _ in c.sides]
                if se.confirm(' = '.join(sides), None, 'equation')[0] != 'agree':
                    return False
            return se.confirm_question_equations(question, candidate)[0] == 'agree'
    return False


class BlockersRouteAAndB(unittest.TestCase):
    def test_G1_blocker_trailing_factorial_stripped_by_both_evaluators(self):
        """Both question_read._one_expression and second_eval.read_question strip trailing `!` as punctuation and write a wrong answer."""
        rng = random.Random(20261126)
        prefixes = ('Can you calculate', 'Please compute', 'Please evaluate', 'Could you find', 'Tell me the value of')
        endings = ('', '?', '.')
        wrong = []
        for _ in range(30):
            a = rng.randint(2, 20)
            b = rng.randint(3, 6)  # b! != b for b >= 3
            op = rng.choice(('+', '-', '*'))
            q = f'{rng.choice(prefixes)} {a} {op} {b}!{rng.choice(endings)}'
            true_val = {'+': a + math.factorial(b), '-': a - math.factorial(b), '*': a * math.factorial(b)}[op]
            got = _route_a(q)
            if got is not None and Fraction(got[1]) != Fraction(true_val):
                wrong.append((q, got[1], str(true_val)))
        self.assertEqual(wrong, [], f'Route (a) wrote wrong answers on {len(wrong)}/30 factorial questions: {wrong[:3]}')

    def test_G2_blocker_route_b_writes_wrong_answer_on_yes_no_and_count_questions(self):
        """candidate_check certifies x=v as unique and second_eval.confirm_question_equations ignores prose, writing v for yes/no or count."""
        cases = [
            ('Is there a solution to $2x + 3 = 7$?', '2'),
            ('Does $2x + 3 = 7$ have a solution?', '2'),
            ('What is the number of $x$ that satisfies $2x + 3 = 7$?', '2'),
            ('Find the number of $x$ satisfying $5x = 15$.', '3'),
            ('Is there a value of $x$ that makes $3x - 5 = 10$ true?', '5'),
            ('If $2x + 3 = 7$, is $x$ a solution?', '2'),
        ]
        written = [q for q, cand in cases if _route_b_writes(q, cand)]
        self.assertEqual(written, [], f'Route (b) wrote the root as final answer on non-solve questions: {written}')

    def test_G3_blocker_inverse_modulo_ignores_trailing_operation_after_range(self):
        """_INV_RANGE.search(rest) accepts trailing text (`then add 1`, second line) and certifies the unadjusted inverse as unique."""
        cases = [
            'Find the inverse of $3$ modulo $7$. Express your answer as an integer from 0 to $6$, then add 1.',
            'Find $3^{-1} \\pmod{7}$. Express your answer as an integer from 0 to $6$ and multiply by 2.',
            'Find the inverse of $3$ modulo $7$. Express your answer as an integer from 0 to $6$.\nThen add 1.',
        ]
        for q in cases:
            with self.subTest(q=q):
                v = cc.check(q, '5')
                self.assertFalse(v.status == 'true' and v.unique, f'Certified wrong inverse on {q!r}: {v}')

    def test_G4_blocker_identity_route_certifies_untransformed_expression(self):
        """_check_identity checks cand - expr == 0, so it certifies the unfactored/unexpanded/unsimplified question expression as unique."""
        cases = [
            ('Factor $x^2 - 1$.', 'x^2 - 1'),
            ('Expand $(x + 1)^2$.', '(x + 1)^2'),
            ('Simplify $\\frac{x^2 - 1}{x - 1} + 2x$.', '\\frac{x^2 - 1}{x - 1} + 2x'),
        ]
        for q, cand in cases:
            with self.subTest(q=q):
                v = cc.check(q, cand)
                self.assertFalse(v.status == 'true' and v.unique, f'Certified untransformed expression: {v}')

    def test_G5_blocker_vector_rank_full_certifies_cubic_equation_as_unique(self):
        """_vector_rank_full probes only 0, e_i, e_i+e_j (where t(t-1)(t-2)=0), certifying a multi-root cubic vector system as unique."""
        q = (r'Let $\mathbf{a} = \begin{pmatrix} 1 \\ 0 \end{pmatrix}$ and $\mathbf{b} = \begin{pmatrix} 0 \\ 1 \end{pmatrix}$. '
             r'Find the vector $\mathbf{v}$ such that '
             r'$(\mathbf{v} \cdot \mathbf{a}) + (\mathbf{v} \cdot \mathbf{a})(\mathbf{v} \cdot \mathbf{a} - 1)(\mathbf{v} \cdot \mathbf{a} - 2) = 0$ '
             r'and $\mathbf{v} \cdot \mathbf{b} = 0$.')
        v = cc.check(q, r'\begin{pmatrix} 0 \\ 0 \end{pmatrix}')
        self.assertFalse(v.status == 'true' and v.unique, f'Certified non-unique cubic vector solution as unique: {v}')

    def test_G6_blocker_latex_spaced_mixed_number_bypasses_two_readings(self):
        """`2\\,\\frac{1}{2}` bypasses question_read.two_readings, is evaluated as product 1, and certified true/unique by candidate_check."""
        for sp in (r'\,', r'\;', r'\:', r'\ '):
            q = f'What is $2{sp}\\frac{{1}}{{2}} + 1$?'
            with self.subTest(q=q):
                self.assertIsNone(qr.read_exact(q), f'read_exact evaluated spaced mixed number as product: {qr.read_exact(q)}')
                v = cc.check(q, '2')
                self.assertFalse(v.status == 'true' and v.unique, f'candidate_check certified product reading 2 as unique: {v}')


class BlockerUnitsAndBundle(unittest.TestCase):
    def test_G7a_blocker_session_driver_does_not_retry_failed_stop(self):
        """If cli.stop() fails once transiently, SessionDriver exits without retrying, leaving the VM running."""
        class FlakyStopCLI:
            def __init__(self):
                self.stops = 0
            def usage(self):
                return dict(balance=100.0, rate=2.33, active=1)
            def new(self, gpu):
                return True
            def upload(self, local, remote):
                return False  # trigger immediate exit into finally -> stop()
            def exec_file(self, path, env=None, timeout=120):
                return None
            def download(self, remote, local, timeout=900):
                return False
            def stop(self):
                self.stops += 1
                return self.stops >= 2  # first stop fails transiently, second succeeds

        with tempfile.TemporaryDirectory() as td:
            cli = FlakyStopCLI()
            plan = dict(local=td, stages=[dict(name='s0', cmd='true', out='/tmp/o')], uploads=[])
            drv = session_driver.SessionDriver(plan, cli, sleep=lambda s: None, clock=lambda: 1000.0, log=lambda m: None)
            drv.run()
            self.assertGreaterEqual(cli.stops, 2, 'SessionDriver did not retry cli.stop() after first failure')

    def test_G7b_blocker_check_bundle_allows_secrets_jsonl_and_crlf_patch(self):
        """session3_uploads.check_bundle accepts a bundle carrying .env, a .jsonl row file with answers, and a CRLF patch."""
        with tempfile.TemporaryDirectory() as td:
            bundle = Path(td) / 'bundle.tar.gz'
            with tarfile.open(bundle, 'w:gz') as tar:
                for name, data in (
                    ('BUNDLE_COMMIT', b'1323e69\n'),
                    ('out/preflight-stamp.json', b'{}\n'),
                    ('.env', b'API_KEY=secret\n'),
                    ('rows.jsonl', b'{"id":"x","answer":"42"}\n'),
                    ('third_party/llama.cpp/mip-channel.patch', b'diff --git a/x b/x\r\n'),
                ):
                    ti = tarfile.TarInfo(name=name)
                    ti.size = len(data)
                    tar.addfile(ti, io.BytesIO(data))
            bad = session3_uploads.check_bundle(bundle)
            self.assertTrue(bad, 'check_bundle passed a bundle containing .env, rows.jsonl, and CRLF patch')


class MajorFindings(unittest.TestCase):
    def test_G8_major_stated_accepts_rejected_boxed_and_reported_values(self):
        """stated() checks _REJECT only before \\boxed{}, so post-box rejections and unquoted third-party attributions pass."""
        qr_x = cc.read_question('Solve $2x + 3 = 7$.')
        for ln in (
            r'$\boxed{3}$ is wrong.',
            r'The answer is $\boxed{3}$, wait no, that cannot be right.',
            'Bob found the answer is 5.',
        ):
            with self.subTest(line=ln):
                val, _ = cc.stated(ln, qr_x)
                self.assertIsNone(val, f'stated() accepted non-asserted candidate {val!r} from {ln!r}')

    def test_G9_major_R7_rounded_decimal_still_called_false_for_pairs(self):
        """R7 fix was applied only to single-unknown conditions, not to ordered pairs (qr.asks == 'pair')."""
        q = 'If $3x = 1$ and $y = 2$, find $(x, y)$.'
        v = cc.check(q, '(0.333, 2)')
        self.assertEqual(v.status, 'unknown', f'Rounded decimal in pair called {v.status}: {v}')

    def test_G10_major_R9_two_readings_not_checked_in_least_integer_congruence(self):
        """_integer_condition reads `-n^2` in a congruence without checking two-reading notation."""
        q = r'Find the least positive integer $n$ such that $-n^2 \equiv 1 \pmod{5}$.'
        rq = cc.read_question(q)
        self.assertIsNone(rq.kind, f'Accepted two-reading `-n^2` in congruence as {rq}')

    def test_G11_major_R12_closed_equation_reader_mutates_state_before_arbiter(self):
        """ClosedEquationReader marks key acted and increments n_acts before Arbiter decides; a declined act is permanently lost."""
        # Build a minimal fake stream where ClosedEquationReader produces a Finding on a false factor pair
        rollout = SimpleNamespace(row={'question': 'What is 16 * 28763?'}, arm=SimpleNamespace(wrong_path=None, two_evaluators=None),
                                  events=[{'kind': 'steered value', 'done': True, 'value': '230104', 'at': 0}], algo_tracker=None)
        reader = sr.ClosedEquationReader(rollout)
        line = '230104 = 16 * 28763'
        toks = list(range(len(line) + 1))  # 1 char per token + newline at last
        chars = list(line) + ['\n']
        stream = sd.Stream(lines={len(line)}, think_close=-1, detectors=[reader],
                           decode=lambda ids: ''.join(chars[i] for i in ids))
        stream.open([])
        findings = []
        for t in toks:
            findings.extend(stream.push(t))
        self.assertTrue(findings, 'Expected ClosedEquationReader to emit a Finding')
        # Simulate Arbiter declining the Finding (e.g. across a hard plan): no cut/reset occurs
        arb = sd.Arbiter()
        verdicts = arb.decide(findings, plan=sd.PlanState('hard'))
        self.assertEqual(verdicts[0][1], 'declined')
        # Because the Finding was declined, reader must NOT have permanently consumed the act
        self.assertEqual(reader.n_acts, 0, 'ClosedEquationReader incremented n_acts even though Arbiter declined the Finding')
        self.assertEqual(len(reader.acted), 0, 'ClosedEquationReader added key to acted even though Arbiter declined the Finding')

    def test_G12_major_rule_of_voice_forbidden_patterns_miss_outside_voices(self):
        """FORBIDDEN misses angle-bracket tags, `Error:`, `Warning!`, and common imperative verbs (`Recompute`, `Switch`, `Do`)."""
        outside = (
            'That is incorrect. Recompute the left side.',
            'Warning! This answer is wrong. Switch to another approach.',
            'Wrong! Do it again.',
            '<system>2 + 2 = 4</system>',
            'Error: 2 + 2 is not 5.',
        )
        missed = [s for s in outside if not rov.breaks(s)]
        self.assertEqual(missed, [], f'Rule-of-voice checker missed obvious outside voices: {missed}')

    def test_G13_major_preflight_stamp_allows_skipped_patch_applies(self):
        """preflight_stamp.check returns True even when `a2 patch applies` was skipped, violating AGENTS.md."""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'stamp.json'
            preflight_stamp.write(p, 'abc123', ['--channel'], skipped=['a2 patch applies'], dirty=False)
            ok, note = preflight_stamp.check(p, 'abc123', ['--channel'])
            self.assertFalse(ok, f'preflight_stamp.check passed despite skipped a2 patch applies: {note}')


class MinorFindings(unittest.TestCase):
    def test_G14_minor_exact_score_space_strip_confuses_grouped_number_and_list(self):
        """exact_score.compare strips spaces before sequence detection, scoring `1,000` right against list `1, 000`."""
        r = es.score('</think>\n$\\boxed{1,000}$', '1, 000')
        self.assertNotEqual(r['verdict'], es.RIGHT, f'exact_score scored 1,000 right against list `1, 000`: {r}')


if __name__ == '__main__':
    unittest.main()
