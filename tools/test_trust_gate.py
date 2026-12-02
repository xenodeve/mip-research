"""The trust gate (tools/igc/trust_gate.py; the third outside review of 2026-11-26): every act on a certified value checks the
registry at the point of the act, and no untrusted form can act. The oracle is never the code under test: Fraction and the plain
arithmetic of a careful reader; the act points are found in the source.

    python -m unittest tools.test_trust_gate -v
"""
import inspect
import unittest
from fractions import Fraction
from types import SimpleNamespace

from tools.igc import candidate_check as cc
from tools.igc import trust_gate as tg
from tools.igc.tir4b import Rollout

TRUE_ACTS = ('certify', 'close', 'write', 'answer_now')
FALSE_ACTS = ('wrong_path', 'return')

# (the form, its best case: a question the form reads, the right answer, a wrong answer), written for this test from the forms'
# statements (no set's wording). For each, the form's own reader gives its best: true (and, where the form certifies, unique).
VECTOR_Q = (r'Let $\mathbf{a} = \begin{pmatrix} 1 \\ 0 \end{pmatrix}$ and $\mathbf{b} = \begin{pmatrix} 0 \\ 1 \end{pmatrix}$. '
            r'Find the vector $\mathbf{v}$ such that $\mathbf{v} \cdot \mathbf{a} = 1$ and $\mathbf{v} \cdot \mathbf{b} = 0$.')
UNTRUSTED_BEST = (
    ('route (a) verbal', 'What is 12 divided by 4?', '3', '4'),
    ('fixed surd or power', r'What is $2^3 + 1$?', '9', '8'),
    ('fixed other', r'What is $7 \div 2$?', '7/2', '3'),
    ('function substitution', r'If $f(x) = 2x + 1$, what is $f(3)$?', '7', '6'),
    ('value forms with surds', r'What is $\sqrt{8}$ in simplest radical form?', r'2\sqrt{2}', '3'),
    ('named operations', r'What is the remainder when $17$ is divided by $5$?', '2', '3'),
    ('named operations', r'What is the units digit of $3^{4}$?', '1', '3'),
    ('named operations', r'Find the inverse of $3$ modulo $7$.', '5', '4'),
    ('enumeration', 'How many primes are between 10 and 20?', '4', '5'),
    ('conditions (other)', r'Solve $x^3 = 8$.', '2', '3'),
    ('conditions restricted', r'Find the positive value of $x$ such that $x^2 = 9$.', '3', '4'),
    ('conditions restricted', r'Find the positive value of $x$ such that $2x = 6$.', '3', '4'),
    ('all / roots', r'Find all values of $x$ such that $x^2 = 9$.', '3, -3', '3, 4'),
    ('all / roots', r'Solve $x - 3 = 0$. Enter all the solutions, separated by commas.', '3', '4'),
    ('pair', r'If $x + y = 3$ and $x - y = 1$, what is $(x, y)$?', '(2, 1)', '(1, 2)'),
    ('identity expand', r'Expand $(x + 1)^2$.', 'x^2 + 2x + 1', 'x^2 + 1'),
    ('identity factor', r'Factor $x^2 - 1$.', '(x - 1)(x + 1)', '(x - 1)^2'),
    ('identity simplify', r'Simplify $2x + 3x$.', '5x', '6x'),
    ('vectors', VECTOR_Q, r'\begin{pmatrix} 1 \\ 0 \end{pmatrix}', r'\begin{pmatrix} 0 \\ 1 \end{pmatrix}'),
    ('not read', 'Is 7 a prime number?', 'yes', 'no'),
)


class _WriteStub:
    """The parts of a Rollout every final write uses (the real final_write_ok)."""
    final_write_ok = Rollout.final_write_ok

    def __init__(self, question):
        self.row = {'question': question}
        self.events, self.counts = [], []

    def count(self, *a):
        self.counts.append(a)


def _reader(question):
    from tools.igc.stream_readers import CandidateReader
    ro = SimpleNamespace(row={'question': question}, arm=SimpleNamespace(two_evaluators=None))
    r = CandidateReader(ro, close=True, wrong_path='fact')
    r.prev = []
    return r


class Registry(unittest.TestCase):
    def test_every_form_has_a_status_and_only_three_are_trusted(self):
        for name, (trusted, why) in tg.FORMS.items():
            self.assertIsInstance(trusted, bool, name)
            self.assertTrue(why.strip(), name)
        # 'program output' moved by the developer, 2026-12-02 (PY4: the sandbox the computer, as math and antiloop)
        self.assertEqual(tg.TRUSTED_FORMS, frozenset({'fixed arithmetic', 'linear equation', 'program output'}))
        self.assertEqual(cc_trusted(), tg.TRUSTED_FORMS)

    def test_program_output_is_never_a_math_question_s_form(self):
        # the form is reached only through program_act_allowed (a code_output question and its box record): form_of never names
        # it, so act_allowed (every math route) acts on the two math forms only, as before the move
        for _, q, _, _ in UNTRUSTED_BEST:
            self.assertNotEqual(tg.form_of(q), 'program output', q)
        self.assertEqual(tg.form_of('What is 1 + 1?'), 'fixed arithmetic')
        self.assertFalse(tg.act_allowed('write', 'not a question anyone reads', '2')[0])

    def test_form_of_names_only_registered_forms(self):
        for _, q, _, _ in UNTRUSTED_BEST:
            self.assertIn(tg.form_of(q), tg.FORMS, q)

    def test_unknown_act_raises(self):
        with self.assertRaises(ValueError):
            tg.act_allowed('steer', 'What is 1 + 1?', '2')


def cc_trusted():
    from tools.igc import candidate_check
    return getattr(candidate_check, 'TRUSTED_FORMS', tg.TRUSTED_FORMS)


class ActPointsCallTheGate(unittest.TestCase):
    """Every act reads the registry at the point of the act, through the one function act_allowed."""

    def test_each_act_point_calls_act_allowed(self):
        from tools.igc import fork_probe
        from tools.igc.stream_readers import CandidateReader
        for fn in (cc.check, Rollout.final_write_ok, Rollout.return_false_answer, CandidateReader.gate, fork_probe.build_rollout):
            with self.subTest(fn=fn.__qualname__):
                self.assertIn('act_allowed(', inspect.getsource(fn))
        from tools.igc.stream_readers import ClosedEquationReader
        self.assertIn("line_form='closed line decomposition'", inspect.getsource(ClosedEquationReader._wrong_path))
        self.assertFalse(tg.act_allowed('wrong_path', 'What is 604023/70?', '604023 = 21 \times 86289',
                                        line_form='closed line decomposition')[0])
        src = inspect.getsource(CandidateReader.line)
        self.assertIn("self.gate('close'", src)
        self.assertIn("self.gate('wrong_path'", src)

    def test_every_final_write_passes_final_write_ok(self):
        """Every call of write_final in tir4b is preceded, in its function, by final_write_ok (the gate inside it)."""
        import re
        from tools.igc import tir4b
        src = inspect.getsource(tir4b)
        for m in re.finditer(r'\n    def (\w+)\(self[^\n]*\n(.*?)(?=\n    def |\nclass |\ndef |\Z)', src, re.S):
            name, body = m.group(1), m.group(2)
            if name == 'write_final' or 'self.write_final(' not in body:
                continue
            with self.subTest(fn=name):
                self.assertLess(body.index('final_write_ok('), body.index('self.write_final('))


class UntrustedFormsCannotAct(unittest.TestCase):
    """The best case of every untrusted form: its own reader judges the right answer true, and still nothing acts."""

    def test_best_case_cannot_act(self):
        from tools.test_review_1126 import route_a
        for form, q, right, wrong in UNTRUSTED_BEST:
            with self.subTest(form=form, q=q):
                self.assertEqual(tg.form_of(q), form)
                self.assertNotIn(form, tg.TRUSTED_FORMS)
                for act in TRUE_ACTS:
                    self.assertFalse(tg.act_allowed(act, q, right)[0], act)
                for act in FALSE_ACTS:
                    self.assertFalse(tg.act_allowed(act, q, wrong)[0], act)
                self.assertFalse(cc.check(q, right).unique)
                self.assertIsNone(route_a(q))
                w = _WriteStub(q)
                self.assertFalse(w.final_write_ok('system route (b)', q, None, 'equation', candidate=right))
                self.assertFalse(w.final_write_ok('verified close', q, right))
                self.assertFalse(w.final_write_ok('exact answer', q, right))
                self.assertTrue(any(e.get('kind') == 'trust gate refused' for e in w.events))
                for value in (right, wrong):
                    r = _reader(q)
                    for line in (f'So the answer is $\\boxed{{{value}}}$.', f'Therefore the answer is {value}.'):
                        self.assertIsNone(r.line(None, 0, 10, line, True), (value, line))

    def test_the_forms_own_reader_gives_its_best(self):
        """The cases are real best cases: the form's own reader (gate off) judges the right answer true where it reads it."""
        for form, q, right, wrong in UNTRUSTED_BEST:
            if form == 'not read':
                continue
            with self.subTest(form=form, q=q):
                self.assertEqual(cc.check(q, right, gate=False).status, 'true')


class TrustedForms(unittest.TestCase):
    def test_fixed_arithmetic(self):
        q = 'What is (3 - 5)*7/(-4) + 1/3?'
        ans = Fraction(3 - 5) * 7 / -4 + Fraction(1, 3)   # 23/6
        self.assertEqual(tg.form_of(q), 'fixed arithmetic')
        for act in TRUE_ACTS:
            self.assertEqual(tg.act_allowed(act, q, '23/6'), (True, 'fixed arithmetic'), act)
            self.assertTrue(tg.act_allowed(act, q, r'\frac{23}{6}')[0])
            self.assertFalse(tg.act_allowed(act, q, '46/12')[0], 'unreduced')
            self.assertFalse(tg.act_allowed(act, q, '--23/6')[0], 'a double sign')
            self.assertFalse(tg.act_allowed(act, q, '3.8333')[0], 'a rounded decimal')
        self.assertEqual(ans, Fraction(23, 6))
        for act in FALSE_ACTS:
            # the developer's ruling of 2026-11-26: 4 is the ceiling and the rounding of 23/6, so it no longer makes a path false
            # (it was the false value here before the ruling); 5 is neither floor nor ceiling
            self.assertTrue(tg.act_allowed(act, q, '5')[0])
            self.assertFalse(tg.act_allowed(act, q, '4')[0], 'a correct rounding (and the ceiling): unknown')
            self.assertFalse(tg.act_allowed(act, q, '3')[0], 'the floor: unknown')
            self.assertFalse(tg.act_allowed(act, q, '23/6')[0])
            self.assertFalse(tg.act_allowed(act, q, '3.8')[0], 'a decimal never makes a path false')

    def test_linear_equation(self):
        q = r'Solve for $x$: $3(x - 1) = x + 4$.'
        self.assertEqual(tg.form_of(q), 'linear equation')
        for act in ('certify', 'close', 'write'):
            self.assertTrue(tg.act_allowed(act, q, '7/2')[0])
            self.assertTrue(tg.act_allowed(act, q, 'x = 7/2')[0])
            self.assertTrue(tg.act_allowed(act, q, '3.5')[0])
            self.assertFalse(tg.act_allowed(act, q, '14/4')[0])
        self.assertFalse(tg.act_allowed('answer_now', q, '7/2')[0], 'route (a) is for fixed arithmetic only')
        self.assertTrue(tg.act_allowed('wrong_path', q, '2')[0])
        self.assertFalse(tg.act_allowed('wrong_path', q, '7/2')[0])

    def test_mutations_leave_the_trusted_forms(self):
        """Each mutation adds a notation or a word the trusted grammars do not hold: the question is no longer trusted."""
        for q in ('What is 1,234 * 2?', 'What is 6/2(1+2)?', 'What is 2^3?', 'What is 0^0?', r'What is $2\frac{1}{2}$?',
                  r'What is $7 \div 2$?', 'What is 1 234 + 1?', 'What is 1.5.2 + 1?', 'What is 007 + 1?', 'What is -2^2?',
                  r'Solve $1/2x = 3$.', r'Solve $x^2 = 4$.', r'Solve $2x = 2x + 1$.', r'Solve $x + y = 3$.',
                  r'Find the positive value of $x$ such that $2x = 6$.',
                  r'Solve $2x + 3 = 7$. Express your answer as a common fraction.',
                  r'If $f(x) = 2x$, what is $f(3)$?', r'Solve $e + 1 = 3$.', r'Solve $x/x = 1$.', r'Solve $2x \cdot x = 8$.',
                  r'Solve $2x = 6$ and $x + 1 = 4$.', r'Solve $2x < 6$.'):
            with self.subTest(q=q):
                self.assertNotIn(tg.form_of(q), tg.TRUSTED_FORMS)


if __name__ == '__main__':
    unittest.main()
