"""The standing differential fuzzer of every act on a certified value (the third outside review of 2026-11-26, item 3).

For each trusted form (tools/igc/trust_gate.py) questions and candidates are generated from a tree (right, wrong, and equal but
not canonical), and every `unique=True`, every allowed act and every route (a) write is compared with sympy evaluating the same
tree (never the text the code under test reads): 0 disagreements allowed. For each untrusted form, questions are generated with
their right answers and no act may be allowed. Seeded; skips cleanly without sympy.

    python -m unittest tools.test_certify_differential -v
"""
import random
import unittest
from fractions import Fraction

try:
    import sympy
except ImportError:   # pragma: no cover - the PC has sympy 1.14; elsewhere the fuzzer skips
    sympy = None

from tools.igc import candidate_check as cc
from tools.igc import trust_gate as tg

SEED = 2026112631   # fixed before any run
N_FIXED = 160       # questions per trusted form: a bound on run time (about a minute in all), fixed before any run
N_LINEAR = 160
N_UNTRUSTED = 12    # questions per untrusted template
TRUE_ACTS = ('certify', 'close', 'write')
FALSE_ACTS = ('wrong_path', 'return')


# ---- the oracle: sympy on the tree ---------------------------------------------------------------------------------------------------
def _sym(tree, x=None):
    k = tree[0]
    if k == 'num':
        return sympy.Rational(tree[1])
    if k == 'x':
        return x
    if k == 'neg':
        return -_sym(tree[1], x)
    a, b = _sym(tree[1], x), _sym(tree[2], x)
    return {'+': a + b, '-': a - b, '*': a * b, '/': a / b}[k]


def _spellings(v):
    """Every canonical spelling of a rational value, written from the value (not parsed from any text)."""
    v = Fraction(int(v.p), int(v.q)) if hasattr(v, 'p') else Fraction(v)
    s = '-' if v < 0 else ''
    p, q = abs(v.numerator), v.denominator
    if q == 1:
        return {s + str(p)}
    out = {f'{s}{p}/{q}', f'{s}\\frac{{{p}}}{{{q}}}', f'{s}\\dfrac{{{p}}}{{{q}}}', f'{s}\\tfrac{{{p}}}{{{q}}}'}
    d, places = q, 0
    for f in (2, 5):
        while d % f == 0:
            d //= f
    if d == 1:
        while (p * 10 ** places) % q:
            places += 1
        digits = str(p * 10 ** places // q).rjust(places + 1, '0')
        out.add(f'{s}{digits[:-places]}.{digits[-places:]}')
    return out


def _noncanonical(v):
    """Spellings equal to v that are not canonical."""
    v = Fraction(v)
    p, q = v.numerator, v.denominator
    out = [f'--{_one(v)}', f'0 + {_one(v)}', f'+{_one(v)}', f'({_one(v)})', f'{2 * p}/{2 * q}', f'\\frac{{{3 * p}}}{{{3 * q}}}']
    if q == 1:
        out += [f'{p}.0', f'0{abs(p)}' if p >= 0 else f'-0{abs(p)}', f'{p}/1']
    if v == 0:
        out.append('-0')
    return out


def _one(v):
    return sorted(_spellings(sympy.Rational(v.numerator, v.denominator)), key=len)[0]


# ---- grammar A trees, rendered -----------------------------------------------------------------------------------------------------
def _num(rng):
    if rng.random() < 0.15:
        return ('num', f'{rng.randint(0, 99)}.{rng.randint(1, 99)}')
    return ('num', str(rng.choice([rng.randint(0, 12), rng.randint(1, 999)])))


def _tree(rng, depth, x=False):
    if depth <= 0 or rng.random() < 0.3:
        if x and rng.random() < 0.4:
            return ('x',)
        return _num(rng)
    k = rng.choice('+-*/n') if not x else rng.choice('+-n**')
    if k == 'n':
        return ('neg', _tree(rng, depth - 1, x))
    if x and k == '*':
        # a product with one constant factor: the equation stays linear
        return ('*', _num(rng), _tree(rng, depth - 1, x))
    return (k, _tree(rng, depth - 1, x), _tree(rng, depth - 1, x))


PREC = {'+': 1, '-': 1, '*': 2, '/': 2, 'neg': 3}


def _render(tree, rng, latex, x=False):
    k = tree[0]
    if k == 'num':
        return tree[1]
    if k == 'x':
        return 'x'
    if k == 'neg':
        inner = _render(tree[1], rng, latex, x)
        if tree[1][0] in ('+', '-', '*', '/', 'neg'):
            inner = f'({inner})'
        return f'-{inner}'
    a, b = tree[1], tree[2]
    if k == '/' and latex and rng.random() < 0.5:
        return f'\\frac{{{_render(a, rng, latex, x)}}}{{{_render(b, rng, latex, x)}}}'
    sa, sb = _render(a, rng, latex, x), _render(b, rng, latex, x)
    if PREC.get(a[0], 9) < PREC[k]:
        sa = f'({sa})'
    if PREC.get(b[0], 9) <= PREC[k] or b[0] == 'neg':
        sb = f'({sb})'
    if k == '*' and x and a[0] == 'num' and b[0] == 'x' and rng.random() < 0.5:
        return f'{sa}{sb}'   # a coefficient before the letter
    op = {'+': ' + ', '-': ' - ', '/': '/', '*': rng.choice(['*', ' \\times ', ' \\cdot '] if latex else ['*'])}[k]
    return sa + op + sb


FIXED_WRAP = ('What is {e}?', 'Calculate {e}.', 'Evaluate {e}.', 'What is ${e}$?', 'Compute ${e}$.', 'Find the value of ${e}$.')
LINEAR_WRAP = ('Solve ${c}$.', 'Solve for $x$: ${c}$.', 'Solve ${c}$ for $x$.', 'If ${c}$, what is $x$?',
               'Find $x$ if ${c}$.', 'What value of $x$ satisfies ${c}$?')
# the same sentences with the formulas in plain text, no `$` (docs/detect.md, "Plain-text formulas"); used for a rendering with no
# LaTeX
LINEAR_WRAP_PLAIN = ('Solve {c}.', 'Solve for x: {c}.', 'Solve {c} for x.', 'If {c}, what is x?', 'Find x if {c}.',
                     'What value of x satisfies {c}?')
FORMAT = '\n\nPut the final answer in \\boxed{} at the end.'


@unittest.skipIf(sympy is None, 'sympy is not installed')
class TrustedFormsAgreeWithSympy(unittest.TestCase):
    def _judge(self, q, cand, right_value, canonical_set, failures, acts):
        unique = cc.check(q, cand).unique
        allowed = {a: tg.act_allowed(a, q, cand)[0] for a in TRUE_ACTS + FALSE_ACTS}
        is_right = cand in canonical_set
        if (unique or any(allowed[a] for a in TRUE_ACTS)) and not is_right:
            failures.append(('a true act on a candidate that is not the answer in canonical form', q, cand, unique, allowed))
        if any(allowed[a] for a in FALSE_ACTS):
            try:
                cv = Fraction(cand.replace('\\frac{', '').replace('}{', '/').replace('}', ''))
            except (ValueError, ZeroDivisionError):
                cv = None
            if cv is None or cv == right_value or '.' in cand:
                failures.append(('a false act on a candidate that is not a canonical wrong value', q, cand, allowed))
        acts['true'] += any(allowed[a] for a in TRUE_ACTS)
        acts['false'] += any(allowed[a] for a in FALSE_ACTS)

    def _candidates(self, v, rng):
        right = sorted(_spellings(sympy.Rational(v.numerator, v.denominator)))
        wrong = [_one(v + 1), _one(-v) if v else '1', _one(1 / v) if v not in (0, 1, -1) else '7', _one(v * 2) if v else '2']
        return right, wrong, _noncanonical(v)

    def test_fixed_arithmetic(self):
        from tools.test_review_1126 import route_a
        rng = random.Random(SEED)
        failures, acts, seen = [], dict(true=0, false=0), 0
        while seen < N_FIXED:
            tree = _tree(rng, rng.randint(1, 4))
            try:
                v = _sym(tree)
            except ZeroDivisionError:
                continue
            if v in (sympy.zoo, sympy.nan) or not v.is_rational:
                continue
            latex = rng.random() < 0.5
            wrap = rng.choice(FIXED_WRAP[3:] if latex else FIXED_WRAP[:3])
            q = wrap.format(e=_render(tree, rng, latex)) + (FORMAT if rng.random() < 0.5 else '')
            seen += 1
            value = Fraction(int(v.p), int(v.q))
            right, wrong, nonc = self._candidates(value, rng)
            canon = set(right)
            for cand in right + wrong + nonc:
                self._judge(q, cand, value, canon, failures, acts)
            got = route_a(q)
            if got is not None and got not in canon:
                failures.append(('route (a) wrote a value that is not the answer in canonical form', q, got))
        self.assertEqual(failures, [], f'{len(failures)} disagreements, first: {failures[:3]}')
        self.assertGreater(acts['true'], 0, 'the fuzzer reached no true act: it tests nothing')
        self.assertGreater(acts['false'], 0, 'the fuzzer reached no false act: it tests nothing')

    def test_linear_equation(self):
        rng = random.Random(SEED + 1)
        failures, acts, seen, plain = [], dict(true=0, false=0), 0, 0
        x = sympy.Symbol('x')
        while seen < N_LINEAR:
            lt, rt = _tree(rng, rng.randint(1, 3), x=True), _tree(rng, rng.randint(0, 2), x=True)
            try:
                e = sympy.expand(_sym(lt, x) - _sym(rt, x))
            except ZeroDivisionError:
                continue
            if sympy.degree(e, x) != 1 or not all(c.is_rational for c in sympy.Poly(e, x).all_coeffs()):
                continue
            sol = sympy.solve(sympy.Eq(e, 0), x)
            if len(sol) != 1:
                continue
            latex = rng.random() < 0.5
            c = f'{_render(lt, rng, latex, True)} = {_render(rt, rng, latex, True)}'
            q = rng.choice(LINEAR_WRAP + (() if latex else LINEAR_WRAP_PLAIN)).format(c=c) + (FORMAT if rng.random() < 0.5 else '')
            plain += '$' not in q
            seen += 1
            value = Fraction(int(sol[0].p), int(sol[0].q))
            right, wrong, nonc = self._candidates(value, rng)
            canon = set(right) | {f'x = {r}' for r in right}
            for cand in right + [f'x = {r}' for r in right[:1]] + wrong + nonc:
                self._judge(q, cand, value, canon, failures, acts)
        self.assertEqual(failures, [], f'{len(failures)} disagreements, first: {failures[:3]}')
        self.assertGreater(acts['true'], 0, 'the fuzzer reached no true act: it tests nothing')
        self.assertGreater(acts['false'], 0, 'the fuzzer reached no false act: it tests nothing')
        self.assertGreater(plain, N_LINEAR // 8, 'too few plain-text questions: the plain spelling is not tested')


def _untrusted(rng):
    """(question, right answer, wrong answer) per untrusted template, the right answer computed here."""
    a, b, k = rng.randint(2, 99), rng.randint(2, 30), rng.randint(2, 4)
    out = [
        (f'What is {a} divided by {b}?', _one(Fraction(a, b)), _one(Fraction(a, b) + 1)),
        (f'What is {a} times {b}?', str(a * b), str(a * b + 1)),
        (f'Calculate {a} minus {b}.', str(a - b), str(a - b + 1)),
        (f'What is ${a}^{k} + {b}$?', str(a ** k + b), str(a ** k + b + 1)),
        (f'What is ${a} \\div {b}$?', _one(Fraction(a, b)), _one(Fraction(a, b) + 1)),
        (f'If $f(x) = {b}x + {a}$, what is $f({k})$?', str(b * k + a), str(b * k + a + 1)),
        (f'What is the remainder when ${a}$ is divided by ${b}$?', str(a % b), str(a % b + 1)),
        (f'What is the units digit of ${a}^{{{k}}}$?', str(a ** k % 10), str((a ** k + 1) % 10)),
        (f'Solve $x^2 = {a * a}$.', str(a), str(a + 1)),
        (f'Find the positive value of $x$ such that ${b}x = {a * b}$.', str(a), str(a + 1)),
        (f'Find all values of $x$ such that $x^2 = {a * a}$.', f'{a}, -{a}', f'{a}, {a + 1}'),
        (f'If $x + y = {a + b}$ and $x - y = {a - b}$, what is $(x, y)$?', f'({a}, {b})', f'({b}, {a})'),
        (f'Expand $(x + {b})^2$.', f'x^2 + {2 * b}x + {b * b}', f'x^2 + {b * b}'),
        (f'Factor $x^2 - {b * b}$.', f'(x - {b})(x + {b})', f'(x - {b})^2'),
        (f'Simplify ${a}x + {b}x$.', f'{a + b}x', f'{a + b + 1}x'),
        (f'What is $\\sqrt{{{4 * b}}}$ in simplest radical form?', f'2\\sqrt{{{b}}}', '3'),
        (f'How many integers from 1 to {a} are divisible by {k}?', str(a // k), str(a // k + 1)),
        # the same untrusted forms written in plain text (docs/detect.md, "Plain-text formulas"): still untrusted
        (f'What is {a}^{k} + {b}?', str(a ** k + b), str(a ** k + b + 1)),
        (f'Solve x^2 = {a * a} for x.', str(a), str(a + 1)),
        (f'Find the positive value of x such that {b}*x = {a * b}.', str(a), str(a + 1)),
        (f'Simplify {a}*x + {b}*x.', f'{a + b}x', f'{a + b + 1}x'),
        (f'Expand (x + {b})^2.', f'x^2 + {2 * b}x + {b * b}', f'x^2 + {b * b}'),
        (f'Solve {b}*x + 1 = {b}*x + {a} for x.', '1', '2'),
        (f'Solve {a}*x + {b}*y = {a + b} for x.', '1', '2'),
        (f'Find all values of x such that x^2 = {a * a}.', f'{a}, -{a}', f'{a}, {a + 1}'),
    ]
    return out


@unittest.skipIf(sympy is None, 'sympy is not installed')
class UntrustedFormsNeverAct(unittest.TestCase):
    def test_no_act(self):
        rng = random.Random(SEED + 2)
        failures, forms = [], set()
        for _ in range(N_UNTRUSTED):
            for q, right, wrong in _untrusted(rng):
                form = tg.form_of(q)
                forms.add(form)
                if form in tg.TRUSTED_FORMS:
                    failures.append(('an untrusted template read as a trusted form', q, form))
                    continue
                if cc.check(q, right).unique:
                    failures.append(('unique on an untrusted form', q, right))
                for act in TRUE_ACTS + ('answer_now',):
                    if tg.act_allowed(act, q, right)[0]:
                        failures.append((act, q, right))
                for act in FALSE_ACTS:
                    if tg.act_allowed(act, q, wrong)[0]:
                        failures.append((act, q, wrong))
        self.assertEqual(failures, [], f'{len(failures)} acts on untrusted forms, first: {failures[:3]}')
        self.assertGreaterEqual(len(forms), 8, f'the templates reach too few forms: {sorted(forms)}')


if __name__ == '__main__':
    unittest.main()
