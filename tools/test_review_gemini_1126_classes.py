"""The findings of the second review of 2026-11-26 (G1-G14) as generated classes, each with an oracle that is not the code under test
(Python's fractions and math, sympy, the generator's own construction): not only the reviewer's examples, the class each stands for.
Fixed seeds, so a failure repeats.

    python -m unittest tools.test_review_gemini_1126_classes -v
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
from tools.igc import stream_detect as sd
from tools.igc import stream_readers as sr
from tools.test_review_1126 import route_a
from tools.test_review_gemini_1126 import _route_b_writes
from scripts.colab import session_driver
from scripts.pc import session3_uploads

try:
    import sympy as sp
except ImportError:   # pragma: no cover
    sp = None

N = 40   # cases per class: a fixed count, enough to cover each generator's branches several times
HEADS = ('What is', 'Calculate', 'Compute', 'Evaluate', 'Can you calculate', 'Please compute', 'Could you find', 'Tell me the value of',
         'Work out', 'Hey, how much is', 'Find')


def frac(text):
    from tools.igc.mathexpr import evaluate
    return Fraction(evaluate(text))


def certified(q, cand):
    v = cc.check(q, cand)
    return v.status == 'true' and v.unique


def certified_own(q, cand):
    """The form's own certificate (cc.check gate=False: the semantics before the trust gate of the third review of 2026-11-26), for
    the reach of an untrusted form's reading logic; the tests that use it also assert that `certified` (the gate on) is False."""
    v = cc.check(q, cand, gate=False)
    return v.status == 'true' and v.unique


def route_a_ungated(question):
    """route_a with the trust gate patched to allow: the reach of the readers behind the gate, for an untrusted form."""
    from unittest import mock
    with mock.patch('tools.igc.trust_gate.act_allowed', return_value=(True, 'patched for the test')):
        return route_a(question)


class G1Factorial(unittest.TestCase):
    """A `!` in the question's expression: a factorial inside it, and at its end a factorial or the sentence's mark. Route (a) writes
    nothing, or the value with every factorial taken (math.factorial, the oracle)."""

    def test_generated(self):
        rnd = random.Random(101)
        written = 0
        for _ in range(N):
            a, b, op = rnd.randint(2, 20), rnd.randint(3, 6), rnd.choice('+-*')
            fb = math.factorial(b)
            val = {'+': a + fb, '-': a - fb, '*': a * fb}[op]
            rev = {'+': fb + a, '-': fb - a, '*': fb * a}[op]
            for q, val in ((f'{rnd.choice(HEADS)} {a} {op} {b}!{rnd.choice(("", "?", ".", "!", "!?"))}', val),
                           (f'{rnd.choice(HEADS)} {b}! {op} {a}{rnd.choice(("?", "."))}', rev),
                           (f'{rnd.choice(HEADS)} ${a} {op} {b}!${rnd.choice(("", "?", "."))}', val)):
                # a `!` is the untrusted form `fixed surd or power` (the third review of 2026-11-26): the gate writes nothing
                self.assertIsNone(route_a(q), q)
                got = route_a_ungated(q)   # the reading behind the gate, unchanged
                if got is not None:
                    written += 1
                    with self.subTest(q):
                        self.assertEqual(frac(got), val)
        self.assertGreater(written, 0, 'a factorial inside the expression should still be read (the test would say nothing)')


class G2WhatIsAsked(unittest.TestCase):
    """A question whose prose asks for something other than the unknown's value (existence, a count, a truth value, an expression of
    the unknown, a sum of solutions): route (b) never writes the root, and the checker never certifies it as the whole answer."""
    TEMPLATES = ('Is there a solution to ${e}$?', 'Does ${e}$ have a solution?', 'How many solutions does ${e}$ have?',
                 'What is the number of $x$ that satisfies ${e}$?', 'Find the number of values of $x$ satisfying ${e}$.',
                 'Is $x = {r}$ a solution of ${e}$?', 'If ${e}$, is $x$ positive?', 'True or false: ${e}$ has the root ${r}$.',
                 'If ${e}$, what is $2x$?', 'If ${e}$, what is $x + 1$?', 'Find the sum of the solutions of ${e}$.',
                 'Find the product of the roots of ${e}$.', 'If ${e}$, which is larger, $x$ or ${r}$?', 'Solve ${e}$. Is $x$ even?',
                 'If ${e}$, then what is $x^2$?', 'Find $x$ if ${e}$. Then add 1.', 'Find $x$ if ${e}$, and double it.',
                 'If ${e}$, what is $x$ rounded to the nearest ten?')

    def test_generated(self):
        rnd = random.Random(102)
        for _ in range(N):
            a, r = rnd.randint(2, 9), rnd.randint(-9, 9)
            b = rnd.randint(-20, 20)
            e = f'{a}x + {b} = {a * r + b}'.replace('+ -', '- ')
            for t in self.TEMPLATES:
                q = t.format(e=e, r=r)
                with self.subTest(q):
                    self.assertFalse(_route_b_writes(q, str(r)))
                    self.assertFalse(certified(q, str(r)))

    def test_the_value_question_is_still_read(self):
        rnd = random.Random(1021)
        n = 0
        for _ in range(N):
            a, r, b = rnd.randint(2, 9), rnd.randint(-9, 9), rnd.randint(-20, 20)
            e = f'{a}x + {b} = {a * r + b}'.replace('+ -', '- ')
            n += _route_b_writes(f'Find $x$ if ${e}$.', str(r))
        self.assertGreater(n, N // 2, 'the plain value question must still be read (the test would say nothing)')


class G3NamedThenMore(unittest.TestCase):
    """A named operation's request followed by anything that may change what is asked (another clause, sentence or line): the value
    of the request alone (Python's pow, %, digit sums: the oracle) is never certified as the whole answer."""
    TAILS = (', then add 1.', ' and multiply by 2.', '. Then add 1.', '.\nThen add 1.', '. Write it in base 2.', '. Round to tens.',
             ', plus one.', '. What is twice that?', '!', '. Express your answer in base 3.')

    def test_generated(self):
        rnd = random.Random(103)
        for _ in range(N):
            n = rnd.choice((7, 11, 13, 17, 19, 23))
            a = rnd.randint(2, n - 1)
            inv = pow(a, -1, n)
            d, m = rnd.randint(3, 12), rnd.randint(20, 999)
            base, ex = rnd.randint(2, 19), rnd.randint(2, 40)
            for head, val in ((f'Find the inverse of ${a}$ modulo ${n}$. Express your answer as an integer from 0 to ${n - 1}$', inv),
                              (f'Find ${a}^{{-1}} \\pmod{{{n}}}$, as a residue modulo ${n}$', inv),
                              (f'What is the remainder when ${m}$ is divided by ${d}$', m % d),
                              (f'Find the units digit of ${base}^{{{ex}}}$', pow(base, ex, 10)),
                              (f'Compute the sum of the digits of ${m}$', sum(map(int, str(m))))):
                for tail in self.TAILS:
                    q = head + tail
                    with self.subTest(q):
                        self.assertFalse(certified(q, str(val)))


@unittest.skipIf(sp is None, 'sympy is the oracle')
class G4AskedForm(unittest.TestCase):
    """Expand, factor, simplify: the input written again (or any form the verb does not ask) is never certified; the asked form,
    built by sympy, is (the reach control)."""

    def test_generated(self):
        x = sp.symbols('x')
        rnd = random.Random(104)
        for _ in range(N):
            r1, r2 = rnd.randint(-9, 9), rnd.randint(-9, 9)
            while r2 == r1 or r1 == 0 or r2 == 0:
                r1, r2 = rnd.randint(-9, 9), rnd.randint(-9, 9)
            fac = f'(x {"-" if r1 > 0 else "+"} {abs(r1)})(x {"-" if r2 > 0 else "+"} {abs(r2)})'
            exp = sp.latex(sp.expand((x - r1) * (x - r2)))
            with self.subTest(fac=fac):
                # the identity forms are untrusted (H6b, round 3): the reading logic is checked on the form's own certificate,
                # and the gate certifies nothing
                for cert in (certified, certified_own):
                    self.assertFalse(cert(f'Expand ${fac}$.', fac))      # the input again
                    self.assertFalse(cert(f'Factor ${exp}$.', exp))      # the input again
                    self.assertFalse(cert(f'Factor ${exp}$.', f'{fac} + 0'))
                    q = f'Simplify $\\frac{{{exp}}}{{x {"-" if r1 > 0 else "+"} {abs(r1)}}} + x$.'
                    self.assertFalse(cert(q, f'\\frac{{{exp}}}{{x {"-" if r1 > 0 else "+"} {abs(r1)}}} + x'))
                self.assertTrue(certified_own(f'Expand ${fac}$.', exp))       # the asked form
                self.assertTrue(certified_own(f'Factor ${exp}$.', fac))       # the asked form
                self.assertFalse(certified(f'Expand ${fac}$.', exp))          # untrusted: the gate refuses
                self.assertFalse(certified(f'Factor ${exp}$.', fac))


@unittest.skipIf(sp is None, 'sympy is the oracle')
class G5VectorsNotAffine(unittest.TestCase):
    """Vector conditions of degree above one in v: a candidate that satisfies them is never certified the only one when sympy finds
    another solution; an affine system of full rank still is."""

    def test_generated(self):
        rnd = random.Random(105)
        col = lambda *e: '\\begin{pmatrix} ' + ' \\\\ '.join(map(str, e)) + ' \\end{pmatrix}'   # noqa: E731
        for _ in range(N // 2):
            k = rnd.randint(1, 4)
            q = (f'Let $\\mathbf{{a}} = {col(1, 0)}$ and $\\mathbf{{b}} = {col(0, 1)}$. Find the vector $\\mathbf{{v}}$ such that '
                 f'$(\\mathbf{{v}} \\cdot \\mathbf{{a}})(\\mathbf{{v}} \\cdot \\mathbf{{a}} - {k}) = 0$ and $\\mathbf{{v}} \\cdot '
                 f'\\mathbf{{b}} = 0$.')
            t = sp.symbols('t')
            self.assertEqual(len(sp.solve(t * (t - k), t)), 2)   # the oracle: two solutions
            with self.subTest(q):
                for cert in (certified, certified_own):   # refused by the form's own logic, not only by the gate
                    self.assertFalse(cert(q, col(0, 0)))
                    self.assertFalse(cert(q, col(k, 0)))
            c1, c2 = rnd.randint(-5, 5), rnd.randint(-5, 5)
            q2 = (f'Let $\\mathbf{{a}} = {col(1, 0)}$ and $\\mathbf{{b}} = {col(0, 1)}$. Find the vector $\\mathbf{{v}}$ such that '
                  f'$\\mathbf{{v}} \\cdot \\mathbf{{a}} = {c1}$ and $\\mathbf{{v}} \\cdot \\mathbf{{b}} = {c2}$.')
            self.assertTrue(certified_own(q2, col(c1, c2)), q2)   # the form's own certificate (vectors are untrusted: H2)
            self.assertFalse(certified(q2, col(c1, c2)), q2)      # the gate refuses


class G6MixedNumberSpacing(unittest.TestCase):
    """A digit before a fraction with anything between them that is no content (spaces, LaTeX spacing, braces): never read as the
    product by route (a), never certified at the product's value."""
    BETWEEN = ('', ' ', '\\,', '\\;', '\\:', '\\ ', '\\!', '~', '\\quad ', '{', '\\, ')

    def test_generated(self):
        rnd = random.Random(106)
        for _ in range(N):
            w, b, c, k = rnd.randint(1, 9), rnd.randint(1, 7), rnd.randint(2, 9), rnd.randint(1, 9)
            mixed, product = Fraction(w) + Fraction(b, c) + k, Fraction(w * b, c) + k
            for sp_ in self.BETWEEN:
                close = '}' if sp_ == '{' else ''
                q = f'What is ${w}{sp_}\\frac{{{b}}}{{{c}}}{close} + {k}$?'
                with self.subTest(q):
                    got = route_a(q)
                    if got is not None:
                        self.assertEqual(frac(got), mixed)
                    self.assertFalse(certified(q, str(product)) and product != mixed)


class G8StatedNotAsserted(unittest.TestCase):
    """A line that rejects its own value anywhere, or gives a value someone else found: stated() returns no candidate."""
    REJECT_AFTER = (' is wrong.', ', wait no.', ', but that is not right.', ' cannot be right.', ' - no, mistake.', ' Hmm.', '? No.')
    SUBJECTS = ('Bob found', 'The book says', 'My friend got', 'They wrote that', 'Someone claimed', 'Alice computed', 'The key says')

    def test_generated(self):
        qx = cc.read_question('Solve $2x + 3 = 7$.')
        rnd = random.Random(108)
        for _ in range(N):
            v = rnd.randint(-99, 99)
            for ln in [f'$\\boxed{{{v}}}${t}' for t in self.REJECT_AFTER] + \
                      [f'The answer is $\\boxed{{{v}}}${t}' for t in self.REJECT_AFTER] + \
                      [f'{s} the answer is {v}.' for s in self.SUBJECTS] + [f'{s} $\\boxed{{{v}}}$.' for s in self.SUBJECTS]:
                with self.subTest(ln):
                    self.assertIsNone(cc.stated(ln, qx)[0])

    def test_plain_statements_still_read(self):
        qx = cc.read_question('Solve $2x + 3 = 7$.')
        for ln in ('So the answer is $\\boxed{2}$.', 'The final answer is $\\boxed{2}$', 'Therefore, the answer is 2.', '$\\boxed{2}$'):
            with self.subTest(ln):
                self.assertEqual(cc.stated(ln, qx)[0], '2')


class G9RoundedInTuples(unittest.TestCase):
    """A tuple entry written as a decimal that is the value rounded or cut (Fraction, the oracle): unknown, never false."""

    def test_generated(self):
        rnd = random.Random(109)
        for _ in range(N):
            a, y = rnd.choice((3, 6, 7, 9, 11, 13)), rnd.randint(-9, 9)
            x = Fraction(1, a)
            for places in (2, 3, 4):
                for dec in (f'{float(x):.{places}f}', str(math.floor(x * 10 ** places) / 10 ** places)):
                    q = f'If ${a}x = 1$ and $y = {y}$, find $(x, y)$.'
                    with self.subTest(q=q, dec=dec):
                        self.assertNotEqual(cc.check(q, f'({dec}, {y})').status, 'false')


class G10TwoReadingsInCongruences(unittest.TestCase):
    """A side of the congruence in `the least positive integer n such that ...` with two readings: the question is not read."""

    def test_generated(self):
        rnd = random.Random(110)
        for _ in range(N):
            m, r, k = rnd.choice((5, 7, 11, 13)), rnd.randint(1, 4), rnd.choice((2, 4))   # an even power: -(n^k) and (-n)^k differ
            for side in (f'-n^{k}', f'-n^{{{k}}}', f'1/2n', f'n/2/2'):
                q = f'Find the least positive integer $n$ such that ${side} \\equiv {r} \\pmod{{{m}}}$.'
                with self.subTest(q):
                    self.assertIsNone(cc.read_question(q).kind)


class G11StateOnlyWhenApplied(unittest.TestCase):
    """Every reader that offers an act: a declined offer (no cut) leaves its state; a cut commits it."""

    def _closed(self, n, d, q):
        rollout = SimpleNamespace(row={'question': f'What is {d} * {q}?'}, arm=SimpleNamespace(wrong_path=None, two_evaluators=None),
                                  events=[{'kind': 'steered value', 'done': True, 'value': str(n), 'at': 0}], algo_tracker=None)
        reader = sr.ClosedEquationReader(rollout)
        line = f'{n} = {d} * {q + 1}'
        chars = list(line) + ['\n']
        stream = sd.Stream(lines={len(line)}, think_close=-1, detectors=[reader], decode=lambda ids: ''.join(chars[i] for i in ids))
        stream.open([])
        found = []
        for t in range(len(chars)):
            found.extend(stream.push(t))
        return reader, stream, found

    def test_closed_equation_generated(self):
        rnd = random.Random(111)
        acted = 0
        for _ in range(N // 2):
            d, q = rnd.randint(3, 40), rnd.randint(100, 9999)
            reader, stream, found = self._closed(d * q, d, q)
            if not found:
                continue
            acted += 1
            self.assertEqual((reader.n_acts, len(reader.acted)), (0, 0))      # offered, not applied
            stream.open([0], floor=0)                                          # the driver's cut: applied
            self.assertEqual((reader.n_acts, len(reader.acted)), (1, 1))
        self.assertGreater(acted, 0, 'no act offered: the test would say nothing')

    def test_tracker_fact_offered_again_when_declined(self):
        from tools.test_stream_readers import TOK, rollout, stream_of, push
        TRIAL = '10403 / 2 = 5201.5\n10403 / 3 = 3467.67\n10403 / 5 = 2080.6\n10403 / 7 = 1486.14\n'
        r = rollout(question='Is 10403 prime?', algorithm_track=True)
        st = stream_of(r, closed=False, track=True)
        first = push(st, TRIAL)
        again = push(st, '10403 / 11 = 945.7\n')
        if first:   # declined (no cut) once: the fact may come again, and nothing was spent
            self.assertTrue(again)
            self.assertNotIn(10403, st.detectors[0].offered)


class G13NoSkippedStepPasses(unittest.TestCase):
    def test_every_skipped_step_refuses_the_stamp(self):
        for steps in (['a1 unit suite'], ['a2 patch applies'], ['b0 parity'], ['b1 shim harness'], ['x'], ['a2 patch applies', 'b1']):
            with tempfile.TemporaryDirectory() as d, self.subTest(steps):
                p = Path(d) / 's.json'
                preflight_stamp.write(p, 'c', ['--channel'], skipped=steps)
                self.assertFalse(preflight_stamp.check(p, 'c', ['--channel'])[0])


class G14GroupedNumberAndList(unittest.TestCase):
    def test_generated(self):
        rnd = random.Random(114)
        for _ in range(N):
            a, b = rnd.randint(1, 999), rnd.randint(0, 999)
            grouped, listed = f'{a},{b:03d}', f'{a}, {b:03d}'
            with self.subTest(grouped):
                self.assertNotEqual(es.score('</think>\n$\\boxed{' + grouped + '}$', listed)['verdict'], es.RIGHT)
                self.assertNotEqual(es.score('</think>\n$\\boxed{' + listed + '}$', grouped)['verdict'], es.RIGHT)

    def test_one_is_not_a_request_word(self):
        for q in ('What is one + 2 + 3?', 'Quick, one + 2 + 3?', 'Compute one plus 2.'):
            self.assertIsNone(qr.read_exact(q), q)


class G7Stop(unittest.TestCase):
    class CLI:
        def __init__(self, stop_fails):
            self.stop_fails, self.stops, self.session = stop_fails, 0, 'g7'

        def usage(self):
            return dict(balance=100.0, rate=2.0, active=0 if self.stops > self.stop_fails else 1)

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
            return self.stops > self.stop_fails

    def _run(self, fails):
        with tempfile.TemporaryDirectory() as td:
            logs = []
            cli = self.CLI(fails)
            plan = dict(local=td, stages=[dict(name='s0', cmd='true', out='/tmp/o')], uploads=[])
            rc = session_driver.SessionDriver(plan, cli, sleep=lambda s: None, clock=lambda: 1000.0, log=logs.append).run()
            return rc, cli, logs

    def test_a_stop_that_fails_k_times_is_retried(self):
        for k in range(0, session_driver.STOP_TRIES):
            rc, cli, logs = self._run(k)
            self.assertEqual(cli.stops, k + 1)
            self.assertNotIn('STOP NOT CONFIRMED', logs[-1])

    def test_a_stop_never_confirmed_fails_loudly(self):
        rc, cli, logs = self._run(10 ** 6)
        self.assertEqual(rc, 4)
        self.assertEqual(cli.stops, session_driver.STOP_TRIES)
        self.assertIn('STOP NOT CONFIRMED', logs[-1])
        self.assertIn('colab stop -s g7', logs[-1])


class G7Bundle(unittest.TestCase):
    BAD = (('.env', b'X=1\n'), ('sub/.env.local', b'X=1\n'), ('k.pem', b'x'), ('a/id_rsa', b'x'), ('c/credentials.json', b'{}'),
           ('notes.txt', b'key sk-ant-' + b'a' * 30), ('aws.txt', b'AKIA' + b'A' * 16), ('r.jsonl', b'{"id":1,"answer":"2"}\n'),
           ('r.json', b'[{"question":"q","gold":"2"}]'), ('third_party/llama.cpp/mip-channel.patch', b'diff --git a b\r\n'),
           ('.claude/settings.local.json', b'{}'))

    def _bundle(self, d, extra):
        p = Path(d) / 'b.tar.gz'
        with tarfile.open(p, 'w:gz') as t:
            for name, data in (('BUNDLE_COMMIT', b'c\n'), ('out/preflight-stamp.json', b'{}\n'), ('tools/x.py', b'print(1)\n'),
                               ('third_party/llama.cpp/mip-channel.patch', b'diff --git a b\n')) + extra:
                ti = tarfile.TarInfo(name)
                ti.size = len(data)
                t.addfile(ti, io.BytesIO(data))
        return p

    def test_each_bad_member_refuses_and_a_clean_bundle_passes(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(session3_uploads.check_bundle(self._bundle(d, ())), [])
        for bad in self.BAD:
            with tempfile.TemporaryDirectory() as d, self.subTest(bad[0]):
                self.assertTrue(session3_uploads.check_bundle(self._bundle(d, (bad,))))


if __name__ == '__main__':
    unittest.main()
