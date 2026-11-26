"""Independent review round 3 tests (Gemini, 2026-11-26) against commit d7ada7aac4fc814e63e245376770287e18a02461.

Each test reproduces a finding from C:\\Users\\top00\\AppData\\Local\\Temp\\mip-review-gemini-round3-2026-11-26.md and fails on d7ada7a.
No production code is changed.
"""
import io
import json
import random
import tarfile
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from scripts.colab import session_driver
from scripts.pc import session3_uploads
from tools.igc import candidate_check as cc
from tools.igc import enumeration_read as er
from tools.igc import tir4b
from tools.test_review_1126 import route_a


def _make_rollout(question):
    class _Tok:
        def encode(self, s, add_special_tokens=False):
            return [ord(c) for c in s]
        def decode(self, ids):
            return ''.join(chr(i) for i in ids if 0 <= i < 0x110000)
        def convert_tokens_to_ids(self, s):
            return None

    r = object.__new__(tir4b.Rollout)
    r.row = {'id': 'r3', 'question': question}
    r.arm = SimpleNamespace(system_route=True, two_evaluators=None)
    r.tok = _Tok()
    r.ids = SimpleNamespace(think_close=-1, end_of_turn=None, ends=set(), lines={10})
    r.out, r.events, r.spans, r.counts = [], [], [], {}
    r.count = lambda m, k, n=1: None
    return r


class Round3Blockers(unittest.TestCase):
    def test_H1_blocker_formats_drop_restricting_words(self):
        """FORMATS strips ?P<R> so restricting words in `Enter all the <R> roots, separated by commas.` leave restricted=False."""
        cases = [
            ('Solve $x^2 - 4 = 0$. Enter all the positive roots, separated by commas.', '2, -2'),
            ('Solve $x^2 - 4 = 0$. Enter all the negative roots, separated by commas.', '2, -2'),
            ('Solve $2x - 1 = 0$. Enter all the integer roots, separated by commas.', '1/2'),
            ('Solve $x + 5 = 0$. Enter all the positive roots, separated by commas.', '-5'),
            ('Find the roots of $x^2 - 9$. Enter all the positive roots, separated by commas.', '3, -3'),
            ('Solve $x^2 - 5x + 6 = 0$. Enter all the even roots, separated by commas.', '2, 3'),
            ('Solve $x^2 - 5x + 6 = 0$. Enter all the odd roots, separated by commas.', '2, 3'),
        ]
        for q, bad_cand in cases:
            with self.subTest(q=q):
                v = cc.check(q, bad_cand)
                self.assertFalse(v.status == 'true' and v.unique, f'Certified wrong restricted roots on {q!r}: {v}')

    def test_H2_blocker_check_vectors_search_drops_sign_and_outer_ops(self):
        """_check_vectors uses _PM.search(t) instead of fullmatch, certifying -v, 2v, and v + w as true/unique."""
        q = (r'Let $\mathbf{a} = \begin{pmatrix} 1 \\ 0 \end{pmatrix}$ and $\mathbf{b} = \begin{pmatrix} 0 \\ 1 \end{pmatrix}$. '
             r'Find the vector $\mathbf{v}$ such that $\mathbf{v} \cdot \mathbf{a} = 1$ and $\mathbf{v} \cdot \mathbf{b} = 0$.')
        for bad in (
            r'-\begin{pmatrix} 1 \\ 0 \end{pmatrix}',
            r'2\begin{pmatrix} 1 \\ 0 \end{pmatrix}',
            r'\begin{pmatrix} 1 \\ 0 \end{pmatrix} + \begin{pmatrix} 5 \\ 5 \end{pmatrix}',
            r'\boxed{-\begin{pmatrix} 1 \\ 0 \end{pmatrix}}',
        ):
            with self.subTest(bad=bad):
                v = cc.check(q, bad)
                self.assertFalse(v.status == 'true' and v.unique, f'Certified wrong vector {bad!r} as unique: {v}')

    def test_H3_blocker_enumeration_read_k_digit_integers_and_reversed_ranges(self):
        """enumeration_read counts negative k-digit integers as a separate reading (equal count by symmetry) instead of union, and accepts reversed ranges."""
        rng = random.Random(2026112603)
        certified_half = []
        for _ in range(15):
            k = rng.randint(3, 19)
            q = f'How many two-digit integers are divisible by {k}?'
            pos_only = sum(1 for n in range(10, 100) if n % k == 0)
            v = cc.check(q, str(pos_only))
            if v.status == 'true' and v.unique:
                certified_half.append((q, pos_only))
        self.assertEqual(certified_half, [], f'Certified positive-only count on {len(certified_half)}/15 two-digit integer questions: {certified_half[:3]}')
        for q in ('How many primes are between 20 and 10?', 'How many integers from 10 to 5 are divisible by 2?'):
            with self.subTest(q=q):
                self.assertIsNone(er.read(q), f'Accepted reversed range {q!r}: {er.read(q)}')

    def test_H4_blocker_substitute_functions_destroys_two_reading_ambiguity(self):
        """_substitute_functions turns `1/2x` into `1/2\\cdot (3)` before ambiguity checks run, certifying one reading as unique."""
        q1 = r'If $f(x) = 1/2x$, what is $f(3)$?'
        v1 = cc.check(q1, '3/2')
        self.assertFalse(v1.status == 'true' and v1.unique, f'Certified one reading of 1/2x as unique: {v1}')
        q2 = r'Let $f(x) = 1/2x$. Solve $f(x) = 3$ for $x$.'
        self.assertIsNone(cc.read_question(q2).kind, f'Accepted two-reading definition body in {q2!r}')

    def test_H5_blocker_closed_and_integer_value_certify_undefined_or_ambiguous_forms(self):
        """_read_closed_text and _integer_value certify 0^0, negative modulus, (-8)^(1/3), 30^circ, and improper digit+frac."""
        cases = [
            (r'What is $0^0$?', '1'),
            (r'What is the units digit of $0^0$?', '1'),
            (r'What is the remainder when $0^0$ is divided by $5$?', '1'),
            (r'What is $7 \pmod{-3}$?', '1'),
            (r'What is $(-8)^{1/3}$?', '-2'),
            (r'What is $30^\circ$?', '30'),
            (r'What is the units digit of $2\frac{6}{2}$?', '6'),
        ]
        for q, cand in cases:
            with self.subTest(q=q):
                v = cc.check(q, cand)
                self.assertFalse(v.status == 'true' and v.unique, f'Certified undefined/ambiguous {q!r} -> {cand!r}: {v}')

    def test_H6a_blocker_value_form_certifies_and_route_b_writes_unreduced_surds_and_double_neg(self):
        """_value_form accepts unreduced surd fractions, `0 + \\sqrt{2}`, and `--5`, and route (b) passes final_write_ok on them."""
        cases = [
            (r'What is $\sqrt{8}$ in simplest radical form?', r'\frac{4\sqrt{2}}{2}'),
            (r'What is $\sqrt{8}$ in simplest radical form?', r'6\frac{\sqrt{2}}{3}'),
            (r'What is $\sqrt{2}$ in simplest radical form?', r'\frac{\frac{4\sqrt{2}}{2}}{2}'),
            (r'What is $\sqrt{2}$ in simplest radical form?', r'0 + \sqrt{2}'),
            (r'What is $2 + 3$?', '--5'),
        ]
        for q, bad_form in cases:
            with self.subTest(q=q, bad_form=bad_form):
                v = cc.check(q, bad_form)
                self.assertFalse(v.status == 'true' and v.unique, f'Certified non-canonical value {bad_form!r} on {q!r}: {v}')
        # Also verify route (b) live write path passes final_write_ok on unreduced surd fraction
        q_live, cand_live = r'What is $\sqrt{8}$?', r'\frac{4\sqrt{2}}{2}'
        r = _make_rollout(q_live)
        checks = r.verified_write_checks(cand_live)
        wrote = cc.check(q_live, cand_live).unique and checks is not None and all(
            r.final_write_ok('system route (b)', e, val, how, candidate=cand_live) for e, val, how in checks)
        self.assertFalse(wrote, 'Route (b) certified and passed final_write_ok to write unreduced \\frac{4\\sqrt{2}}{2}')

    def test_H6b_blocker_asked_form_certifies_unsimplified_and_trivially_factored(self):
        """_asked_form certifies untransformed inputs (`x+0`, `x^1`, `1x`, `x+1/x`), `1(x^2+1)`, `(x+0)(x+1)`, and `0(x+999)`."""
        cases = [
            ('Simplify $x + 0$.', 'x + 0'),
            ('Simplify $x^1$.', 'x^1'),
            ('Simplify $1x$.', '1x'),
            (r'Simplify $x + \frac{1}{x}$.', r'x + \frac{1}{x}'),
            (r'Simplify $\frac{1}{x} + \frac{1}{x^2}$.', r'\frac{1}{x} + \frac{1}{x^2}'),
            ('Expand $(x + 1)^2$.', '1x^2 + 2x^1 + 1'),
            ('Factor $x^2 + 1$.', '1(x^2 + 1)'),
            ('Factor $x^2 + x$.', '(x + 0)(x + 1)'),
            ('Factor $x^2 - 1$.', '(x^1 - 1)(1x + 1)'),
            ('Factor $x - x$.', '0(x + 999)'),
        ]
        for q, bad_form in cases:
            with self.subTest(q=q, bad_form=bad_form):
                v = cc.check(q, bad_form)
                self.assertFalse(v.status == 'true' and v.unique, f'Certified bad identity form {bad_form!r} on {q!r}: {v}')

    def test_H7_blocker_check_bundle_misses_nested_json_answers_and_unnormalized_patch(self):
        """check_bundle misses answers nested under a dict key (`{"rows": [...]}`) and CRLF patch under `././` prefix."""
        with tempfile.TemporaryDirectory() as td:
            b = Path(td) / 'bundle.tar.gz'
            with tarfile.open(b, 'w:gz') as tar:
                for name, data in (
                    ('BUNDLE_COMMIT', b'd7ada7a\n'),
                    ('out/preflight-stamp.json', b'{}\n'),
                    ('nested_rows.json', json.dumps({'rows': [{'id': 'q1', 'question': 'What is 1+1?', 'answer': '2'}]}).encode()),
                    ('././third_party/llama.cpp/mip-channel.patch', b'diff --git a/x b/x\r\n'),
                ):
                    ti = tarfile.TarInfo(name=name)
                    ti.size = len(data)
                    tar.addfile(ti, io.BytesIO(data))
            bad = session3_uploads.check_bundle(b)
            self.assertGreaterEqual(len(bad), 2, f'check_bundle missed nested JSON answers and/or ././ CRLF patch: {bad}')


class Round3Majors(unittest.TestCase):
    def test_H8_major_stated_ignores_or_and_hypothesis_between_two_boxes(self):
        """On a line with two \\boxed{}, stated() checks head before the first box and tail after the last, ignoring `or`/`maybe` between them."""
        qr_x = cc.read_question('Solve $2x + 3 = 7$.')
        for ln in (
            r'So $\boxed{2}$ or $\boxed{3}$.',
            r'So $\boxed{2}$ maybe $\boxed{3}$.',
            r'So $\boxed{2}$, unless $\boxed{3}$.',
            r'So $\boxed{2}$ if $\boxed{3}$.',
        ):
            with self.subTest(line=ln):
                val, _ = cc.stated(ln, qr_x)
                self.assertIsNone(val, f'stated() accepted hedged/multi-box line {ln!r} as {val!r}')

    def test_H9_major_stop_confirmed_fails_loudly_when_another_vm_is_active(self):
        """When another session's VM is already active (active=1 before & after), stop_confirmed sleeps 465 s and exits 4 even after a clean stop."""
        class TwoVMCLI:
            def __init__(self):
                self.stops = 0
            def usage(self):
                return dict(balance=100.0, rate=2.33, active=1)
            def new(self, gpu):
                return True
            def upload(self, local, remote, timeout=900):
                return False
            def exec_file(self, path, env=None, timeout=120):
                return None
            def download(self, remote, local, timeout=900):
                return False
            def stop(self):
                self.stops += 1
                return True

        with tempfile.TemporaryDirectory() as td:
            cli = TwoVMCLI()
            sleeps = []
            plan = dict(local=td, stages=[dict(name='s0', cmd='true', out='/tmp/o')], uploads=[])
            drv = session_driver.SessionDriver(plan, cli, sleep=lambda s: sleeps.append(s), clock=lambda: 1000.0, log=lambda m: None)
            rc = drv.run()
            self.assertNotEqual(rc, 4, f'Driver falsely exited 4 and slept {sum(sleeps)} s when another VM stayed active')

    def test_H10_major_think_close_id_misidentifies_header_token_on_non_thinking_templates(self):
        """think_close_id does not compare enable_thinking=False vs True, returning <|end_header_id|>/<|im_start|> on non-thinking templates."""
        class NonThinkingTok:
            all_special_tokens = ['<|begin_of_text|>', '<|eot_id|>', '<|start_header_id|>', '<|end_header_id|>']
            added_tokens_encoder = {t: i + 100 for i, t in enumerate(all_special_tokens)}
            unk_token_id = None
            def apply_chat_template(self, msgs, tokenize=False, add_generation_prompt=True, **kw):
                c = msgs[0]['content']
                return f'<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n{c}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n'
            def convert_tokens_to_ids(self, t):
                return self.added_tokens_encoder.get(t)

        got = tir4b.think_close_id(NonThinkingTok())
        self.assertIsNone(got, f'think_close_id returned header token id {got} on a template with no thinking tags')

    def test_H11_major_verbal_route_a_bypasses_ambiguity_on_comma_numbers(self):
        """`1,234 * 2` is refused by ambiguity (thousands vs decimal comma), but `1,234 times 2` strips commas before ambiguity runs and writes 2468."""
        self.assertIsNone(route_a('What is 1,234 * 2?'))
        self.assertIsNone(route_a('What is 1,234 times 2?'), 'VERBAL stripped commas before ambiguity and wrote 2468')


class Round3Minors(unittest.TestCase):
    def test_H12_minor_fact_line_empty_for_false_modular_inverse_property(self):
        """fact_line returns empty string for `form == 'property'` (false modular inverse with no range), disabling route (c) return."""
        v = cc.check('Find the inverse of $3$ modulo $7$.', '4')
        self.assertEqual(v.status, 'false')
        self.assertTrue(cc.fact_line(v, '4'), 'fact_line returned empty string for false modular inverse (form=property)')


if __name__ == '__main__':
    unittest.main()
