"""Round 4 of the outside review (Gemini, 2026-11-26): each finding fixed as a class, its cases generated from the class's statement
with a fixed seed, checked against an oracle that is not the code under test (Fraction and math, a brute-force search, the cases'
own construction). The reviewer's own reproductions are tools/test_review_gemini_1126_r4.py; the act points are
tools/test_act_points.py.

    python -m unittest tools.test_r4_classes -v
"""
import json
import math
import random
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

from tools.igc import candidate_check as cc
from tools.igc import trust_gate as tg

N = 40   # cases per class, fixed before any case was run


class J5IntegerPartIsUnknown(unittest.TestCase):
    """A false act on an integer part (floor, truncation) of a non-integer answer is refused; other integers stay false."""

    def test_generated_fractions(self):
        rnd = random.Random(501)
        for _ in range(N):
            q = rnd.randint(2, 40)
            p = rnd.choice([k for k in range(-200, 201) if k % q])   # a non-integer p/q
            ans = Fraction(p, q)
            question = f'What is {p}/{q}?'
            if tg.form_of(question) != 'fixed arithmetic':
                continue
            parts = {math.floor(ans), math.trunc(ans)}
            far = math.floor(ans) - 1 - rnd.randint(0, 5)   # an integer that is no integer part of the answer
            for act in ('wrong_path', 'return'):
                with self.subTest(question=question, act=act):
                    for ip in parts:
                        self.assertFalse(tg.act_allowed(act, question, str(ip))[0], ip)
                    self.assertTrue(tg.act_allowed(act, question, str(far))[0], far)


class RoundedIntegerIsUnknown(unittest.TestCase):
    """The developer's ruling of 2026-11-26: an integer equal to the floor, the ceiling, the truncation or a correct rounding (half
    up, half even) of a non-integer exact answer gives no false act (wrong path, send-back); the checker's verdict on it is unknown.
    Every other integer stays false. The oracle: Fraction and the definitions of each rounding, written here apart from the gate."""

    @staticmethod
    def readings(x):
        n, d = x.numerator, x.denominator
        floor = n // d
        ceil = floor + 1                               # x is not an integer
        trunc = floor if x > 0 else ceil
        twice = 2 * (x - floor)                        # in (0, 2); 1 at a half
        half_up = ceil if twice >= 1 else floor        # a half goes up (toward +infinity)
        half_away = (ceil if x > 0 else floor) if twice == 1 else half_up
        half_even = (floor if floor % 2 == 0 else ceil) if twice == 1 else half_up
        return {floor, ceil, trunc, half_up, half_away, half_even}

    def test_generated_fractions(self):
        rnd = random.Random(20261126)
        halves = 0
        for i in range(N):
            q = 2 if i % 4 == 0 else rnd.randint(2, 40)   # every fourth case a half, where the rounding rules part
            p = rnd.choice([k for k in range(-200, 201) if k % q])
            a, b = rnd.randint(1, 30), rnd.randint(1, 30)
            ans = Fraction(p, q) + a - b
            question = f'What is {p}/{q} + {a} - {b}?' if p > 0 else f'What is ({p})/{q} + {a} - {b}?'
            if tg.form_of(question) != 'fixed arithmetic' or ans.denominator == 1:
                continue
            halves += ans.denominator == 2
            ok = self.readings(ans)
            self.assertEqual(ok, {math.floor(ans), math.ceil(ans)})   # every rule lands on a neighbour
            self.assertEqual({int(v) for v in tg.integer_readings(ans)}, ok)
            fars = (math.floor(ans) - 1 - rnd.randint(0, 5), math.ceil(ans) + 1 + rnd.randint(0, 5))
            for act in ('wrong_path', 'return'):
                with self.subTest(question=question, act=act):
                    for v in ok:
                        allowed, why = tg.act_allowed(act, question, str(v))
                        self.assertFalse(allowed, v)
                        self.assertIn('unknown', why)
                    for far in fars:
                        self.assertTrue(tg.act_allowed(act, question, str(far))[0], far)
            with self.subTest(question=question, check=True):
                for v in ok:
                    self.assertNotEqual(cc.check(question, str(v), gate=False).status, 'false', v)
                for far in fars:
                    self.assertEqual(cc.check(question, str(far), gate=False).status, 'false', far)
        self.assertGreater(halves, 0)

    def test_the_worked_cases(self):
        q = 'What is (3 - 5)*7/(-4) + 1/3?'   # 23/6 = 3.83...: floor 3, ceiling and rounding 4
        for act in ('wrong_path', 'return'):
            self.assertFalse(tg.act_allowed(act, q, '4')[0])
            self.assertFalse(tg.act_allowed(act, q, '3')[0])
            self.assertTrue(tg.act_allowed(act, q, '5')[0])
        self.assertEqual(tg.integer_readings(Fraction(-7, 2)), {Fraction(-4), Fraction(-3)})
        self.assertEqual(tg.integer_readings(Fraction(5, 2)), {Fraction(2), Fraction(3)})   # half even 2, half up 3
        self.assertEqual(tg.integer_readings(Fraction(6)), frozenset())


class J5CanonicalWrappers(unittest.TestCase):
    SPACES = (' ', ' ', ' ', '　', ' ')

    def test_malformed_wrappers_read_nothing_and_well_formed_read_the_value(self):
        rnd = random.Random(502)
        for _ in range(N):
            n = rnd.randint(-500, 500)
            v = str(n)
            k, m = rnd.choice([(k, m) for k in range(4) for m in range(4) if k != m or k > 2])
            sp = rnd.choice(self.SPACES)
            bad = ('$' * k + v + '$' * m, v + sp, sp + v, f'x{sp}={sp}{v}', f'$\\boxed{{{v}}}$$', f'\\boxed{{${v}}}')
            for t in bad:
                with self.subTest(t=t):
                    self.assertIsNone(tg.canonical(t, 'x' if t.startswith('x') else None))
            for t in (f'${v}$', f'$${v}$$', f' {v} ', f'\\boxed{{{v}}}', f'$\\boxed{{{v}}}$', f'\\boxed{{${v}$}}'):
                with self.subTest(t=t):
                    self.assertEqual(tg.canonical(t), (Fraction(n), 'int'))
            self.assertEqual(tg.canonical(f'x = {v}', 'x'), (Fraction(n), 'int'))


class J2WriteIsTheBareValue(unittest.TestCase):
    def test_a_boxed_value_is_written_once(self):
        rnd = random.Random(503)
        for _ in range(N):
            a, b = rnd.randint(-99, 99), rnd.randint(-99, 99)
            question, ans = f'What is {a} + {b}?', a + b
            if tg.form_of(question) != 'fixed arithmetic':
                continue
            for wrapped in (f'\\boxed{{{ans}}}', f'${ans}$', f'$\\boxed{{{ans}}}$'):
                with self.subTest(question=question, wrapped=wrapped):
                    self.assertFalse(tg.act_allowed('write', question, wrapped)[0])
                    self.assertEqual(tg.written_value(wrapped), str(ans))
                    self.assertTrue(tg.act_allowed('write', question, tg.written_value(wrapped))[0])


def _inverse(a, n):
    """The inverse of a modulo n by search (the oracle), or None."""
    return next((v for v in range(n) if (a * v) % n == 1), None)


class J3InverseRange(unittest.TestCase):
    """`as an integer from 0 to M` names the residues modulo n only for M = n - 1; `as a residue modulo M` only for M = n."""

    def test_generated_ranges(self):
        rnd = random.Random(504)
        for _ in range(N):
            n = rnd.randint(3, 60)
            a = rnd.choice([k for k in range(2, n + 5) if math.gcd(k, n) == 1])
            inv = _inverse(a, n)
            base = f'Find the inverse of ${a}$ modulo ${n}$. Express your answer as '
            good = (f'a residue modulo ${n}$.', f'an integer from 0 to ${n - 1}$, inclusive.')
            bad = [f'a residue modulo ${m}$.' for m in (n - 1, n + 1, 2 * n) if m > 1] + \
                  [f'an integer from 0 to ${m}$.' for m in (n, n - 2, n + 1) if m > 0]
            for tail in good:
                with self.subTest(q=base + tail):
                    v = cc.check(base + tail, str(inv), gate=False)
                    self.assertEqual((v.status, v.unique), ('true', True))
            for tail in bad:
                with self.subTest(q=base + tail):
                    for cand in {inv, n - 1, n}:
                        v = cc.check(base + tail, str(cand), gate=False)
                        self.assertFalse(v.status == 'true' and v.unique, (cand, v))


class J4SuppositionStaysOpen(unittest.TestCase):
    """On the trusted linear equation, a candidate line under a supposition (with or without `=`) does not act; the same line after
    a plain line or after a hypothesis that drew its own consequence does."""
    OPEN = ('Suppose ${v}$ is the answer.', 'Suppose $x = {v}$.', 'Assume $x = {v}$.', 'What if $x = {v}$?', "Let's say $x = {v}$.",
            'Imagine $x = {v}$.', 'Assuming $x = {v}$:', 'If $x = {v}$,', 'Maybe $x = {v}$.')
    LINES = ('So $x = {v}$.', 'Therefore $x = {v}$.', 'Thus the answer is {v}.', 'So $\\boxed{{{v}}}$.', 'Hence $x = {v}$.',
             'Then $x = {v}$.')

    def reader(self, q):
        from tools.igc.stream_readers import CandidateReader
        ro = SimpleNamespace(row={'question': q}, arm=SimpleNamespace(two_evaluators=None))
        return CandidateReader(ro, close=True, wrong_path='fact')

    def test_generated(self):
        rnd = random.Random(505)
        for _ in range(N):
            a, root = rnd.randint(2, 9), rnd.randint(-20, 20)
            b = rnd.randint(-30, 30)
            c = a * root + b   # the oracle: root = (c - b) / a by construction
            q = f'Solve for $x$: ${a}x + {b} = {c}$.' if b >= 0 else f'Solve for $x$: ${a}x - {-b} = {c}$.'
            if tg.form_of(q) != 'linear equation':
                continue
            wrong = root + rnd.choice((-3, -2, -1, 1, 2, 3))
            for v in (root, wrong):
                before = rnd.choice(self.OPEN).format(v=v)
                line = rnd.choice(self.LINES).format(v=v)
                with self.subTest(q=q, before=before, line=line):
                    r = self.reader(q)
                    r.prev = [before]
                    self.assertIsNone(r.line(None, 0, 10, line, True))
            # controls: the act still happens where no supposition is open (the fix does not silence the reader)
            for before in ('We subtract and divide.', f'If $x = {root}$, then ${a}x + {b} = {c}$.'.replace('+ -', '- ')):
                with self.subTest(q=q, control=before):
                    r = self.reader(q)
                    r.prev = [before]
                    f = r.line(None, 0, 10, f'So $x = {root}$.', True)
                    self.assertIsNotNone(f)
                    self.assertEqual(f.kind, 'close')


class J6StampAndLineEnds(unittest.TestCase):
    FIELDS = ('commit', 'flags_hash', 'flags', 'time', 'skipped', 'dirty')   # what the preflight writes (preflight_stamp.write)

    def test_every_incomplete_stamp_is_refused(self):
        from tools.igc import preflight_stamp as ps
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'stamp.json'
            ps.write(p, 'abc', ['--x', '--y'], [], flag_sets=[('a', ['--x', '--y']), ('b', ['--z'])])
            self.assertTrue(ps.complete(p, 'abc')[0])
            whole = json.loads(p.read_text(encoding='utf-8'))
            muts = [{k: v for k, v in whole.items() if k != f} for f in self.FIELDS]
            muts += [dict(whole, dirty=x) for x in (None, 'false', 0, True)]
            muts += [dict(whole, skipped=x) for x in (None, {}, ['a2 patch applies'], 'none')]
            muts += [dict(whole, flags_hash='0' * 64), dict(whole, flags='--x --y'), dict(whole, commit='abd')]
            muts += [dict(whole, flag_sets=[dict(name='a', flags=['--x'], flags_hash='0' * 64)])]
            for m in muts:
                with self.subTest(m={k: m.get(k) for k in m if k != 'time'}):
                    p.write_text(json.dumps(m), encoding='utf-8')
                    self.assertFalse(ps.complete(p, 'abc')[0])

    def test_a_cr_in_any_script_the_vm_runs(self):
        from scripts.pc import session3_uploads as su
        crlf, lf = b'#!/bin/bash\r\necho hi\r\n', b'#!/bin/bash\necho hi\n'
        for name in ('scripts/colab/a.sh', 'scripts/colab/B.SH', 'scripts/x.py', su.PATCH):
            data = crlf if name.endswith(('.sh', '.SH', '.py')) else b'diff --git a/x b/x\r\n'
            with self.subTest(name=name):
                self.assertTrue(su.lf_only(name, data))
        self.assertTrue(su.lf_only('tools/run.py', b'#!/usr/bin/env python\r\n'))
        self.assertFalse(su.lf_only('tools/a.py', b'x = 1\r\n'))   # Python reads CRLF; no interpreter line
        self.assertTrue(su.lf_only('scripts/colab/a.sh', lf))


class J7SessionNames(unittest.TestCase):
    WORDS = ('L4', 'T4', 'A100', 'running', 'RUNNING', 'active', 'idle', 'H100', 'connected')

    def test_only_the_name_column(self):
        from scripts.colab.session_driver import session_names
        rnd = random.Random(507)
        for _ in range(N):
            names = {f's{rnd.randint(0, 10 ** 6)}' for _ in range(rnd.randint(0, 4))}
            header = rnd.choice(('NAME    GPU   STATUS', 'SESSION GPU STATE', 'NAME STATUS', None))
            rows = [f'{n}   {rnd.choice(self.WORDS)}   {rnd.choice(self.WORDS)}' for n in sorted(names)]
            out = '\n'.join(([header] if header else []) + rows) + '\n'
            with self.subTest(out=out):
                got = session_names(out)
                self.assertEqual(got, names)
                self.assertFalse(got & set(self.WORDS))

    def test_a_confirmed_listing_wins_over_the_count(self):
        from scripts.colab.session_driver import SessionDriver
        for active, base in ((2, 0), (3, 1), (1, 0)):
            with self.subTest(active=active, base=base):
                cli = SimpleNamespace(session='mip', sessions=lambda: {'other'})
                with tempfile.TemporaryDirectory() as d:
                    drv = SessionDriver(dict(local=d, stages=[]), cli, sleep=lambda s: None, clock=lambda: 0.0, log=lambda m: None)
                    drv.baseline_active, drv.listing_names_own = base, True
                    self.assertTrue(drv._gone(True, dict(active=active)))
                    cli.sessions = lambda: {'other', 'mip'}
                    self.assertFalse(drv._gone(True, dict(active=active)))


class J8VectorEntries(unittest.TestCase):
    Q = (r'Let $\mathbf{a} = \begin{pmatrix} 1 \\ 0 \end{pmatrix}$ and $\mathbf{b} = \begin{pmatrix} 0 \\ 1 \end{pmatrix}$. '
         r'Find the vector $\mathbf{v}$ such that $\mathbf{v} \cdot \mathbf{a} = {p}$ and $\mathbf{v} \cdot \mathbf{b} = {r}$.')

    def test_generated_entries(self):
        rnd = random.Random(508)
        for _ in range(N):
            p, r = rnd.randint(-9, 9), rnd.randint(-9, 9)
            q = self.Q.replace('{p}', str(p)).replace('{r}', str(r))

            def col(x, y):
                return f'\\begin{{pmatrix}} {x} \\\\ {y} \\end{{pmatrix}}'
            with self.subTest(q=q, form='canonical'):
                v = cc.check(q, col(p, r), gate=False)
                self.assertEqual((v.status, v.unique), ('true', True))
            for x in (f'{2 * p}/2', f'{p} + 0', f'0 + {p}', f'\\frac{{{3 * p}}}{{3}}', f'{p}.0', f'1*{p}'):
                with self.subTest(q=q, entry=x):
                    v = cc.check(q, col(x, r), gate=False)
                    self.assertFalse(v.status == 'true' and v.unique, v)


class J9NoThinkingSwitch(unittest.TestCase):
    def tok(self, render):
        class T:
            all_special_tokens = ['<|bos|>', '<|eos|>', '<think>', '</think>']
            added_tokens_encoder = {'<|bos|>': 1, '<|eos|>': 2, '<think>': 98, '</think>': 99}
            unk_token_id = None

            def apply_chat_template(self, msgs, **kw):
                return render(kw)

            def convert_tokens_to_ids(self, t):
                return self.added_tokens_encoder.get(t)
        return T()

    def test_the_three_kinds_of_template(self):
        from tools.igc import tir4b

        def strict(kw):
            if 'enable_thinking' in kw:
                raise TypeError('unexpected keyword argument enable_thinking')
            return '<|bos|>q<|eos|>'

        def none(kw):
            raise ValueError('no chat template')

        def thinking(kw):
            return '<|bos|>q<|eos|>' + ('<think>\n\n</think>\n\n' if kw.get('enable_thinking') is False else '<think>\n')
        self.assertIsNone(tir4b.think_close_id(self.tok(strict)))
        self.assertEqual(tir4b.think_close_id(self.tok(none)), 99)
        self.assertEqual(tir4b.think_close_id(self.tok(thinking)), 99)


if __name__ == '__main__':
    unittest.main()
