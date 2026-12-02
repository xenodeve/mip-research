"""Plain-text formulas in the question grammar (docs/detect.md, "Plain-text formulas"; the developer, 2026-11-26).

A question may write its formula in ASCII in the sentence, with no `$`. Each reader on the certify / write path reads it with its
own code: route (a) (question_read), the second evaluator (second_eval), the candidate checker (candidate_check) and the trust gate
(trust_gate). These tests hold the statement, not any set's rows:

  - class tests: questions generated from a tree, each written in plain text and with `$` formulas; both spellings get the same
    reading in every reader and the same acts, and the value is the oracle's (sympy on the tree, Fraction for arithmetic);
  - every notation with two readings, and every product written without its sign, is refused by every reader;
  - the extent of a formula in the sentence (a sentence period, a decimal point, a lone letter, an English word).

    python -m unittest tools.test_plain_text_grammar -v
"""
import random
import unittest
from fractions import Fraction

from tools.igc import candidate_check as cc
from tools.igc import question_read as qr
from tools.igc import second_eval as se
from tools.igc import trust_gate as tg
from tools.test_review_1126 import route_a

try:
    import sympy
except ImportError:   # pragma: no cover
    sympy = None

SEED = 2026112641   # fixed before any run
N = 200             # generated questions per class: a bound on run time, fixed before any run
ACTS = ('certify', 'close', 'write', 'answer_now', 'wrong_path', 'return')

# (plain, `$`) spellings of the same sentence around one linear equation `{c}` in x
LINEAR_PAIRS = (
    ('Solve {c} for x.', 'Solve ${c}$ for $x$.'),
    ('Solve {c}.', 'Solve ${c}$.'),
    ('Solve for x: {c}.', 'Solve for $x$: ${c}$.'),
    ('If {c}, what is x?', 'If ${c}$, what is $x$?'),
    ('Find x if {c}.', 'Find $x$ if ${c}$.'),
    ('What value of x satisfies {c}?', 'What value of $x$ satisfies ${c}$?'),
)
FIXED_PAIRS = (('What is {e}?', 'What is ${e}$?'), ('Calculate {e}.', 'Calculate ${e}$.'), ('Evaluate {e}.', 'Evaluate ${e}$.'))
FORMAT = '\n\nPut the final answer in \\boxed{} at the end.'


# ---- the generator and the oracle (sympy on the tree; never the text the readers read) -------------------------------------------
def _num(rng):
    if rng.random() < 0.15:
        return ('num', f'{rng.randint(0, 99)}.{rng.randint(1, 9)}')
    return ('num', str(rng.choice([rng.randint(0, 12), rng.randint(1, 999)])))


def _tree(rng, depth, x=False):
    if depth <= 0 or rng.random() < 0.3:
        return ('x',) if x and rng.random() < 0.45 else _num(rng)
    k = rng.choice('+-*/n') if not x else rng.choice('+-n*')
    if k == 'n':
        return ('neg', _tree(rng, depth - 1, x))
    if x and k == '*':
        return ('*', _num(rng), _tree(rng, depth - 1, x))   # one constant factor: the equation stays linear
    return (k, _tree(rng, depth - 1, x), _tree(rng, depth - 1, x))


def _val(tree, xv=None):
    k = tree[0]
    if k == 'num':
        return sympy.Rational(tree[1])
    if k == 'x':
        return xv
    if k == 'neg':
        return -_val(tree[1], xv)
    a, b = _val(tree[1], xv), _val(tree[2], xv)
    return {'+': a + b, '-': a - b, '*': a * b, '/': a / b}[k]


PREC = {'+': 1, '-': 1, '*': 2, '/': 2, 'neg': 3}


def _render(tree, rng):
    """ASCII only: `*` for a product (a coefficient may stand directly before x), `/`, brackets where the precedence needs them."""
    k = tree[0]
    if k == 'num':
        return tree[1]
    if k == 'x':
        return 'x'
    if k == 'neg':
        inner = _render(tree[1], rng)
        return f'-({inner})' if tree[1][0] in ('+', '-', '*', '/', 'neg') else f'-{inner}'
    a, b = tree[1], tree[2]
    sa, sb = _render(a, rng), _render(b, rng)
    if PREC.get(a[0], 9) < PREC[k]:
        sa = f'({sa})'
    if PREC.get(b[0], 9) <= PREC[k] or b[0] == 'neg':
        sb = f'({sb})'
    if k == '*' and a[0] == 'num' and b[0] == 'x' and rng.random() < 0.5:
        return f'{sa}{sb}'
    return sa + {'+': ' + ', '-': ' - ', '/': '/', '*': rng.choice(('*', ' * '))}[k] + sb


def _fraction(v):
    return Fraction(int(v.p), int(v.q))


def _text(v):
    return str(v.numerator) if v.denominator == 1 else f'{v.numerator}/{v.denominator}'


def _readings(q, cand):
    """What every reader does with the question (and one candidate): the parts that must be equal between two spellings."""
    r = cc.read_question(q)
    return dict(
        cc=(r.kind, r.unknowns, r.asks, r.restricted, len(r.conditions)),
        form=tg.form_of(q),
        linear=tg._linear_equation(q),
        se=se.confirm_question_equations(q, cand)[0],
        acts=tuple(tg.act_allowed(a, q, cand)[0] for a in ACTS),
        check=(cc.check(q, cand).status, cc.check(q, cand).unique),
    )


@unittest.skipIf(sympy is None, 'sympy is the oracle')
class PlainEqualsDollar(unittest.TestCase):
    def test_linear_equation(self):
        rng = random.Random(SEED)
        x = sympy.Symbol('x')
        seen, fails, trusted = 0, [], 0
        while seen < N:
            lt, rt = _tree(rng, rng.randint(1, 3), True), _tree(rng, rng.randint(0, 2), True)
            try:
                e = sympy.expand(_val(lt, x) - _val(rt, x))
            except ZeroDivisionError:
                continue
            if sympy.degree(e, x) != 1:
                continue
            root = _fraction(sympy.solve(sympy.Eq(e, 0), x)[0])
            c = f'{_render(lt, rng)} = {_render(rt, rng)}'
            plain, dollar = rng.choice(LINEAR_PAIRS)
            tail = FORMAT if rng.random() < 0.4 else ''
            qp, qd = plain.format(c=c) + tail, dollar.format(c=c) + tail
            seen += 1
            for cand in (_text(root), _text(root + 1)):
                a, b = _readings(qp, cand), _readings(qd, cand)
                if a != b:
                    fails.append(('the two spellings read differently', qp, qd, cand, a, b))
            got = tg._linear_equation(qp)
            if got is not None:
                trusted += 1
                if got != ('x', root):
                    fails.append(('the gate\'s root is not the oracle\'s', qp, got, root))
                if not tg.act_allowed('write', qp, _text(root))[0] or tg.act_allowed('write', qp, _text(root + 1))[0]:
                    fails.append(('the write act is not exactly on the root', qp, root))
        self.assertEqual(fails, [], f'{len(fails)} failures, first: {fails[:3]}')
        self.assertGreater(trusted, N // 2, 'most generated questions must be read as the linear form (the test would say nothing)')

    def test_fixed_arithmetic(self):
        rng = random.Random(SEED + 1)
        seen, fails, read = 0, [], 0
        while seen < N:
            tree = _tree(rng, rng.randint(1, 4))
            try:
                v = _val(tree)
            except ZeroDivisionError:
                continue
            if v in (sympy.zoo, sympy.nan) or tree[0] == 'num':
                continue   # a bare number is no computation, and in plain text it is not a formula (Extent.test_bare_number)
            value = _fraction(v)
            e = _render(tree, rng)
            plain, dollar = rng.choice(FIXED_PAIRS)
            qp, qd = plain.format(e=e), dollar.format(e=e)
            seen += 1
            ra, rb = qr.read_exact(qp), qr.read_exact(qd)
            if ra != rb:
                fails.append(('read_exact differs', qp, qd, ra, rb))
            if ra is not None:
                read += 1
                if ra[1] != value:
                    fails.append(('read_exact is not the oracle', qp, ra, value))
            wa, wb = route_a(qp), route_a(qd)
            if wa != wb or (wa is not None and Fraction(wa) != value):
                fails.append(('route (a) differs or is wrong', qp, wa, wb, value))
            for cand in (_text(value), _text(value + 1)):
                a, b = _readings(qp, cand), _readings(qd, cand)
                a.pop('se'), b.pop('se')
                if a != b:
                    fails.append(('the two spellings read differently', qp, qd, cand, a, b))
            try:
                sa = se.evaluate2(se.read_question(qp))
            except (se.NotRead, se.Irrational, ArithmeticError):
                sa = None
            if sa is not None and sa != value:
                fails.append(('the second evaluator is not the oracle', qp, sa, value))
        self.assertEqual(fails, [], f'{len(fails)} failures, first: {fails[:3]}')
        self.assertGreater(read, N // 2)


# ---- notations with two readings, and products without their sign: refused by every reader ------------------------------------------
TWO_READINGS_EQ = (
    'Solve 1/2x = 3 for x.',            # (1/2)x or 1/(2x)
    'Solve 1/2(x + 1) = 3 for x.',
    'Solve 6/-2x = 3 for x.',
    'Solve 2 x = 4 for x.',             # a space between two operands
    'Solve x 2 = 4 for x.',
    'Solve 3 (x + 1) = 6 for x.',
    'Solve x2 = 4 for x.',              # a digit after a letter
    'Solve (x)2 = 4 for x.',            # after a closing bracket
    'Solve (x + 1)(2) = 4 for x.',
    'Solve (x + 1)x = 4 for x.',
    'Solve x(2) = 4 for x.',            # a function or a product
    'Solve -x^2 = -4 for x.',           # a minus before a power
    'Solve -2^2*x = 8 for x.',
    'Solve -(2)^2*x = 8 for x.',
    'Solve 2^3^2*x = 4 for x.',         # a power tower
    'Solve 2**3**2*x = 4 for x.',
    'Solve 2^(1)^2*x = 4 for x.',
    'Find a 2*x = 4.',                  # an English word before a formula
    'Solve 2*x = 4 +- 1 for x.',        # two signs side by side: plus or minus in ASCII, or a dash
    'Solve 2*x+-3 = 4 for x.',
    'Solve 2*x = 4 -- 1 for x.',
)
TWO_READINGS_FIXED = (
    'What is -2^2?', 'What is -2**2?', 'Calculate -(3)^2.', 'What is 2^3^2?', 'What is 2**3**2?', 'What is 2^(3)^2?',
    'What is 6/2(1+2)?', 'What is (2)(3)?', 'What is 2 3?', 'What is 1/2(4)?',
    'What is 4 +- 1?', 'What is 4--1?', 'What is 4 -+ 1?', 'Calculate 3 + -+2.',
)


class TwoReadingsRefused(unittest.TestCase):
    def test_equations(self):
        for q in TWO_READINGS_EQ:
            with self.subTest(q):
                r = cc.read_question(q)
                self.assertIsNone(r.kind, f'candidate_check read it: {r}')
                self.assertNotIn(tg.form_of(q), tg.TRUSTED_FORMS)
                self.assertIsNone(tg._linear_equation(q))
                self.assertEqual(se.confirm_question_equations(q, '2')[0], 'not read')
                for a in ACTS:
                    for cand in ('1', '2', '-1', '1/2'):
                        self.assertFalse(tg.act_allowed(a, q, cand)[0], (a, cand))

    def test_fixed(self):
        for q in TWO_READINGS_FIXED:
            with self.subTest(q):
                self.assertIsNone(qr.read_exact(q))
                self.assertIsNone(route_a(q))
                self.assertIsNone(cc.read_question(q).kind)
                self.assertNotIn(tg.form_of(q), tg.TRUSTED_FORMS)
                with self.assertRaises(se.NotRead):   # the question's grammar or the evaluation of what it read
                    se.evaluate2(se.read_question(q))

    def test_each_reader_refuses_on_its_own(self):
        """The plain splitters of the readers are separate code: each refuses the two-reading notations by itself."""
        for q in TWO_READINGS_EQ:
            body = cc.question_body(q)
            with self.subTest(q):
                p, segs = cc.plain_formulas(body)
                self.assertIsNone(p, segs)
                try:
                    got = se._q_plain(body)
                except se.NotRead:
                    got = None
                if got is not None:   # the second evaluator's splitter took it: its sentence or its equation check must refuse
                    self.assertEqual(se.confirm_question_equations(q, '2')[0], 'not read')
                plain = tg._plain_prose(q)
                if plain is not None:   # the gate's splitter only refuses a space between operands: grammar L refuses the rest
                    self.assertIsNone(tg._linear_equation(q))
        for e in ('-2^2', '-2**2', '-(3)^2', '2^3^2', '2**3**2', '2^(3)^2', '2^-1^2'):
            with self.subTest(e):
                self.assertIsNotNone(qr.power_two_readings(e))   # route (a)'s own check
                with self.assertRaises(se.NotRead):               # the second evaluator's own check
                    se._q_power_refusal(e)
                self.assertIsNotNone(cc._plain_two_readings(e))  # the candidate checker's own check
        for e in ('(-2)^2', '2^(3^2)', '-2*3^2', '2^-1', '(2^3)^2'):
            with self.subTest(e):
                self.assertIsNone(qr.power_two_readings(e))
                se._q_power_refusal(e)
                self.assertIsNone(cc._plain_two_readings(e))


# ---- the extent of a formula in the sentence ---------------------------------------------------------------------------------------
class Extent(unittest.TestCase):
    def test_sentence_period_and_decimal_point(self):
        self.assertEqual(cc.plain_formulas('Solve 2*x = 4.5 for x.'), ('solve @ for @.', ['2*x = 4.5', 'x']))
        self.assertEqual(cc.plain_formulas('Solve for x: 2*x = 4.'), ('solve for @: @.', ['x', '2*x = 4']))
        self.assertEqual(tg._linear_equation('Solve for x: 2*x = 4.5.'), ('x', Fraction(9, 4)))
        self.assertEqual(tg._linear_equation('Solve 2*x = 4. for x'), None)   # a period inside the sentence: no form
        self.assertEqual(se.confirm_question_equations('Solve 2*x = 4.5 for x.', '9/4')[0], 'agree')

    def test_words_and_lone_letters(self):
        self.assertEqual(cc.plain_formulas("Solve 2*x = 4 for x's value.")[0], 'solve @ for x\'s value.')
        for q in ("Solve 2*x = 4 for x's value.", 'Find a value of x if 2*x = 4.', 'Solve 2*x = 4 for x, then add 1.',
                  'Solve 2*x = 4 for x and y.', 'Is 2*x = 4 for x?', 'How many x satisfy 2*x = 4?', 'Solve 2*x = 4 for x!'):
            with self.subTest(q):
                self.assertIsNone(tg._linear_equation(q))
                self.assertEqual(se.confirm_question_equations(q, '2')[0], 'not read')
                self.assertFalse(tg.act_allowed('write', q, '2')[0])
        # a lone letter is the unknown it names
        self.assertEqual(tg._linear_equation('Find a if 2*a = 6.'), ('a', Fraction(3)))
        self.assertEqual(cc.read_question('Find a if 2*a = 6.').unknowns, ('a',))

    def test_bare_number_stays_prose(self):
        """A bare number is not a formula: the named operations and the enumerations read the question as before."""
        p, segs = cc.plain_formulas('What is the remainder when 2^10 is divided by 7?')
        self.assertEqual((p, segs), ('what is the remainder when @ is divided by 7?', ['2^10']))
        self.assertIsNone(cc.read_question('What is the remainder when 2^10 is divided by 7?').kind)
        self.assertEqual(cc.plain_formulas('How many integers from 1 to 100 are divisible by 7?')[0], None)
        self.assertIsNone(cc.read_question('What is 12?').kind)   # `$12$` is read as 'fixed other' (untrusted), plain `12` is prose
        self.assertIsNone(route_a('What is 12?'))

    def test_mixed_is_not_plain(self):
        """A question with a `$` formula is read by the `$` grammar only: a plain letter beside it stays prose (refused)."""
        for q in ('Solve $2x = 4$ for x.', 'Solve 2*x = 4 for $x$.'):
            with self.subTest(q):
                self.assertIsNone(tg._linear_equation(q))
                self.assertIsNone(cc.read_question(q).kind)
                self.assertEqual(se.confirm_question_equations(q, '2')[0], 'not read')

    def test_unicode_and_format_line(self):
        q = 'Solve 2*x = 4 for x.' + FORMAT
        self.assertEqual(tg._linear_equation(q), ('x', Fraction(2)))
        self.assertTrue(tg.act_allowed('write', q, '2')[0])
        for bad in ('Solve 2*x = 4 for x.\nThen add 1.', 'Solve 2*x − 1 = 3 for x.', 'Solve 2×x = 4 for x.',
                    'Solve 2*x = 4 for x.'):
            with self.subTest(bad):
                self.assertIsNone(tg._linear_equation(bad))
                self.assertFalse(tg.act_allowed('write', bad, '2')[0])

    def test_trusted_forms_unchanged(self):
        # the math forms unchanged; 'program output' (moved by the developer 2026-12-02) is a code_output form form_of never names
        self.assertEqual(tg.TRUSTED_FORMS, frozenset(('fixed arithmetic', 'linear equation', 'program output')))
        for q in ('Solve x^2 = 49 for x.', 'Find the positive value of x such that 3*x = 6.', 'Simplify 3*x + 2*x.',
                  'Expand (x + 2)*(x + 3).', 'What is 2^10 + 1?', 'Solve 2*x + 3*y = 5 for x.', 'Solve 2*x + 1 = 2*x + 3 for x.'):
            with self.subTest(q):
                self.assertNotIn(tg.form_of(q), tg.TRUSTED_FORMS)
                for a in ACTS:
                    self.assertFalse(tg.act_allowed(a, q, '7')[0])


if __name__ == '__main__':
    unittest.main()


class AdjacentSignsInsideDollars(unittest.TestCase):
    """`$4 +- 1$`: two signs side by side have two readings inside `$` as in plain text (plus or minus, or plus a negative); no
    reader answers, certifies or licenses a write; with a space between them (`4 - -1`, `4 + -1`) one reading, still read."""
    def test_refused_in_every_act(self):
        from tools.igc import question_read as q, candidate_check as c, trust_gate as g
        for body in ('4 +- 1', '4 -+ 1', '4--1', '4 ++ 1', '7 * -+2'):
            s = f'What is ${body}$?'
            self.assertIsNone(q.read_exact(s), s)
            self.assertFalse(c.check(s, '3').unique, s)
            for act in ('write', 'close', 'wrong_path', 'return'):
                self.assertFalse(g.act_allowed(act, s, '3')[0], (s, act))

    def test_spaced_sign_still_read(self):
        from fractions import Fraction
        from tools.igc import question_read as q
        self.assertEqual(q.read_exact('What is $4 - -1$?')[1], Fraction(5))
        self.assertEqual(q.read_exact('What is $4 + -1$?')[1], Fraction(3))
