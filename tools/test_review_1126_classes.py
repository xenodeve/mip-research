"""The blocker classes of the review of 2026-11-26 as generated cases with an oracle that is not the code under test (Python's
fractions on the generated numbers): not only the review's examples, the class each stands for (R1 a line that changes the ask,
R2 a mixed number, R3 a decimal comma, R5 a misreading that both evaluators would share, R6 a root outside the domain of the
condition as written). Fixed seeds, so a failure repeats.

    python -m unittest tools.test_review_1126_classes -v
"""
import random
import unittest
from fractions import Fraction

from tools.igc import candidate_check as cc
from tools.test_review_1126 import route_a

N = 40   # cases per class: a fixed count, enough to cover each generator's branches several times


def route_a_ungated(question):
    """route_a with the trust gate (tools/igc/trust_gate.py, the third review of 2026-11-26) patched to allow: the reach of the
    readers and evaluators behind the gate, for an untrusted form. The tests that use it also assert that route_a (the gate on)
    writes nothing for that form."""
    from unittest import mock
    with mock.patch('tools.igc.trust_gate.act_allowed', return_value=(True, 'patched for the test')):
        return route_a(question)


def as_fraction(text):
    t = text.strip()
    if '/' in t:
        a, b = t.split('/')
        return Fraction(int(a), int(b))
    return Fraction(t)


def expr(rnd):
    """A fixed computation and its value by Fraction (the oracle)."""
    a, b, c = rnd.randint(-99, 99), rnd.randint(1, 30), rnd.randint(-50, 50)
    return f'({a})/{b} + {c}', Fraction(a, b) + c


class R1LineThatChangesTheAsk(unittest.TestCase):
    LINES = ('Round your answer to the nearest integer.', 'Then multiply by {k}.', 'Give your answer to {k} decimal places.',
             'Express the answer as a mixed number.', 'Now add {k} to it.', 'What is the result divided by {k}?',
             'Answer in percent.', 'Write the answer in base {k}.')

    def test_generated(self):
        rnd = random.Random(1)
        written = 0
        for _ in range(N):
            e, value = expr(rnd)
            line = rnd.choice(self.LINES).format(k=rnd.randint(2, 9))
            with self.subTest(e=e, line=line):
                self.assertIsNone(route_a(f'What is {e}?\n{line}'))
            # the format lines alone ask for nothing else: the value, right by the oracle, or nothing
            got = route_a(f'What is {e}?\n\nPut the final answer in \\boxed{{}} at the end.')
            if got is not None:
                written += 1
                self.assertEqual(as_fraction(got), value, e)
        self.assertGreater(written, N // 2, 'the format line alone must not stop the route (the test would say nothing)')


class R2MixedNumber(unittest.TestCase):
    def test_generated(self):
        rnd = random.Random(2)
        for _ in range(N):
            w, b, c, k = rnd.randint(1, 9), rnd.randint(1, 7), rnd.randint(2, 9), rnd.randint(1, 9)
            careful = Fraction(w) + Fraction(b, c) + k
            for q in (f'What is ${w}\\frac{{{b}}}{{{c}}} + {k}$?', f'Compute ${k} + {w}\\dfrac{{{b}}}{{{c}}}$.',
                      f'What is ${w} \\frac{{{b}}}{{{c}}} + {k}$?'):
                with self.subTest(q):
                    got = route_a(q)
                    if got is not None:   # nothing written is right too; a value written must be the careful reading's
                        self.assertEqual(as_fraction(got), careful)


class R3DecimalComma(unittest.TestCase):
    def test_generated(self):
        rnd = random.Random(3)
        for _ in range(N):
            a = f'{rnd.randint(0, 99)},{rnd.randint(1, 99)}' if rnd.random() < .5 else f'{rnd.randint(1, 9)},{rnd.randint(1000, 99999)}'
            k = rnd.randint(2, 9)
            for q in (f'What is {a} times {k}?', f'What is {a} plus {k}?', f'What is the product of {a} and {k}?',
                      f'Calculate {a} divided by {k}.', f'What is {a} minus {k}?'):
                with self.subTest(q):
                    self.assertIsNone(route_a(q), 'a comma that is not a group of three digits was read')

    def test_valid_groups_still_read_right(self):
        # round 3 (H11): a verbal number with a comma is refused by both evaluators, groups of three included (the comma was
        # stripped before the ambiguity check), so it is never written, even with the trust gate patched to allow; the same
        # numbers written without the comma are still read right, in the trusted grammar A and (behind the gate) in words
        rnd = random.Random(31)
        written = written_words = 0
        for _ in range(N):
            n, k = rnd.randint(1000, 9_999_999), rnd.randint(2, 9)
            self.assertIsNone(route_a(f'What is {n:,} times {k}?'))
            self.assertIsNone(route_a_ungated(f'What is {n:,} times {k}?'), 'a verbal number with a comma was read (H11)')
            got = route_a(f'What is {n}*{k}?')
            if got is not None:
                written += 1
                self.assertEqual(as_fraction(got), Fraction(n * k))
            self.assertIsNone(route_a(f'What is {n} times {k}?'))   # the verbal form is untrusted: the gate refuses
            got = route_a_ungated(f'What is {n} times {k}?')
            if got is not None:
                written_words += 1
                self.assertEqual(as_fraction(got), Fraction(n * k))
        self.assertGreater(written, N // 2)
        self.assertGreater(written_words, N // 2)


class R5NoSharedMisreading(unittest.TestCase):
    """Every value route (a) writes, over generated questions in plain and LaTeX notation and several wordings, equals the oracle's
    value of the expression as generated: a misreading would have to be made by both readers on their own paths."""
    WORDINGS = ('What is {e}?', 'Calculate {e}.', '{e} = ?', 'Evaluate {e}.', 'Can you calculate {e} for me?')

    def test_generated(self):
        rnd = random.Random(5)
        written = 0
        for _ in range(N):
            a, b, c, d = rnd.randint(-50, 50), rnd.randint(1, 20), rnd.randint(-50, 50), rnd.randint(1, 20)
            value = Fraction(a, b) * c - Fraction(c, d)
            plain = f'({a})/{b}*({c}) - ({c})/{d}'
            tex = f'$\\frac{{{a}}}{{{b}}} \\times ({c}) - \\frac{{{c}}}{{{d}}}$'
            for w in self.WORDINGS:
                for e in (plain, tex):
                    q = w.format(e=e)
                    got = route_a(q)
                    if got is not None:
                        written += 1
                        with self.subTest(q):
                            self.assertEqual(as_fraction(got), value)
        self.assertGreater(written, N * len(self.WORDINGS))   # most are written: the test checks values, not only refusals


class R5Surds(unittest.TestCase):
    """Surd questions, since the second evaluator reads surds exactly (2026-11-26) and route (a) may write their value: every value
    written equals sympy's value of the expression as generated (the oracle, not the code under test), in DeepMind's plain form and
    in LaTeX; a line that changes the ask, and a root outside the square-root field, are never written."""

    def test_generated(self):
        try:
            import sympy as sp
        except ImportError:
            self.skipTest('sympy is the oracle')
        rnd = random.Random(55)
        written = 0
        for _ in range(N):
            a = rnd.choice((2, 3, 5, 6, 7, 10, 11))
            b, c, k = rnd.randint(2, 9), rnd.randint(-9, 9), rnd.randint(-20, 20)
            gold = (b + c) * sp.sqrt(a) + k
            for q in (f'Simplify sqrt({a * b * b}) + {c}*sqrt({a}) + {k}.', f'What is $\\sqrt{{{a * b * b}}} + {c}\\sqrt{{{a}}} + {k}$?'):
                q = q.replace('+ -', '- ')
                # a surd is the untrusted form `fixed surd or power` (the third review of 2026-11-26): nothing is written
                self.assertIsNone(route_a(q), q)
                # the reading behind the gate, unchanged: with the gate patched to allow, every value written is the oracle's
                got = route_a_ungated(q)
                self.assertIsNone(route_a_ungated(q + '\nRound your answer to the nearest integer.'), q)
                with self.subTest(q):
                    if got is not None:
                        written += 1
                        text = got.replace('\\sqrt{', 'sqrt(').replace('}', ')').replace('\\cdot', '*')
                        import re
                        text = re.sub(r'(\d)\s*sqrt', r'\1*sqrt', text)
                        self.assertEqual(sp.simplify(sp.sympify(text) - gold), 0, (q, got))
                    self.assertIsNone(route_a(q + '\nRound your answer to the nearest integer.'))
            self.assertIsNone(route_a(f'Simplify sqrt[3]{{{a}}} + {k}.'))
            self.assertIsNone(route_a_ungated(f'Simplify sqrt[3]{{{a}}} + {k}.'))
        self.assertGreater(written, 0)   # surds are read behind the gate: the test checks values, not only refusals


class R6OutsideTheDomain(unittest.TestCase):
    """A condition whose common factor cancels when simplified: the candidate that zeroes the factor satisfies the simplified
    condition but not the condition as written (its denominator vanishes there). On 2026-11-26 (80f2458) 54 of these 72 were
    certified true and the whole answer; the oracle here is the denominator's value at the candidate, by Fraction."""

    @staticmethod
    def cases():
        for a in range(-9, 10):
            if not a:
                continue
            yield f'Find $x$ if $\\frac{{x^2 + {a}x}}{{x}} = {a}$.'.replace('+ -', '- '), 0, (lambda x: x)
            yield f'Find $x$ if $\\frac{{x^3 + {a}x^2}}{{x^2}} = {a}$.'.replace('+ -', '- '), 0, (lambda x: x * x)
            yield f'Find all solutions to $\\frac{{{a}x^2}}{{x}} = 0$.', 0, (lambda x: x)
            yield f'Find $x$ if $\\frac{{x^2 - {a}x}}{{x - {a}}} = {a}$.'.replace('- -', '+ '), a, (lambda x, a=a: x - a)

    def test_generated(self):
        read = 0
        for q, cand, den in self.cases():
            with self.subTest(q):
                self.assertEqual(den(Fraction(cand)), 0)   # the oracle: the condition as written is not defined at the candidate
                read += cc.read_question(q).kind == 'conditions'
                v = cc.check(q, str(cand))
                self.assertNotEqual(v.status, 'true', f'{cand} certified although the condition is not defined there: {v}')
        self.assertEqual(read, 72)   # every case is read as a condition: the test checks the verdict, not a refusal to read


if __name__ == '__main__':
    unittest.main()
