"""Generated cases for the second evaluator's surds and congruences (tools/igc/second_eval.py), checked against SymPy.

The oracle is SymPy, not the code under test and not the first evaluator (mathexpr, exactexpr): each case is built as a SymPy value and
spelled as a model writes it (LaTeX: `2\\sqrt{3}`, `\\frac{\\sqrt{6}}{2}`, `\\sqrt{12}`, `3 \\sqrt{2} \\cdot \\sqrt{8}`; plain text:
`sqrt(12)`, `**`; Unicode `√`), then read by the second evaluator. A disagreement is a value the second evaluator reads that is not
SymPy's, or a verdict on a written value (right or wrong by SymPy) that is not SymPy's; a case the second evaluator does not read is
counted by its reason, never a disagreement. Equality in the oracle is decided exactly (SymPy's radsimp and expand, then its minimal
polynomial when the difference is not plainly 0), never by a float.

The seeds and the sizes are fixed here, before any case was run (no case was chosen after a result). Sizes: 4,000 surd expressions with
a right and a wrong written value each, 3,000 residues and congruences.

python -m tools.igc.test_second_eval_oracle [--json FILE]     # the counts, for results/coverage/
"""
import json
import random
import sys
import unittest
from collections import Counter
from fractions import Fraction

try:
    import sympy
except ImportError:   # pragma: no cover
    sympy = None

from tools.igc import second_eval as se

SEED_SURD, SEED_CONG = 20261126, 20261127
N_SURD, N_CONG = 4000, 3000


# ------------------------------------------------------------------------------------------------------------------- surd cases

def _rad(rng):
    """A radicand a model meets: small, often with a square factor (`\\sqrt{12}`, `\\sqrt{1573}` = 11 sqrt 13)."""
    return rng.choice([2, 3, 5, 6, 7, 10, 11, 13, 15]) * rng.choice([1, 1, 1, 4, 9, 16, 25, 121])


class _Case:
    """One expression: its SymPy value and its spelling in LaTeX and plain text; `kind` the outermost operation, `atom` for a leaf."""

    def __init__(self, val, latex, plain, kind):
        self.val, self.latex, self.plain, self.kind = val, latex, plain, kind


def _leaf(rng):
    c = rng.randrange(8)
    if c <= 1:
        n = rng.randint(1, 30)
        return _Case(sympy.Integer(n), str(n), str(n), 'atom')
    if c == 2:
        p, q = rng.randint(1, 9), rng.randint(2, 9)
        return _Case(sympy.Rational(p, q), f'\\frac{{{p}}}{{{q}}}', f'({p}/{q})', 'atom')
    if c <= 5:
        r = _rad(rng)
        k = rng.choice([1, 1, 2, 3, 5])
        if k == 1:
            return _Case(sympy.sqrt(r), f'\\sqrt{{{r}}}', f'sqrt({r})', 'atom')
        form = rng.randrange(3)
        latex = [f'{k}\\sqrt{{{r}}}', f'{k} \\sqrt{{{r}}}', f'{k} \\cdot \\sqrt{{{r}}}'][form]
        return _Case(k * sympy.sqrt(r), latex, f'({k}*sqrt({r}))', 'atom')   # bracketed: `a/2*sqrt(3)` is (a/2) sqrt 3
    if c == 6:   # `\frac{\sqrt{6}}{2}`
        r, q = _rad(rng), rng.randint(2, 6)
        return _Case(sympy.sqrt(r) / q, f'\\frac{{\\sqrt{{{r}}}}}{{{q}}}', f'(sqrt({r})/{q})', 'atom')
    # a root of another index where it comes out, or a fraction under the root
    w = rng.randrange(4)
    if w == 0:
        b = rng.randint(-5, 5) or 2
        return _Case(sympy.Integer(b), f'\\sqrt[3]{{{b ** 3}}}', f'({b})', 'root3')
    if w == 1:
        r = rng.choice([2, 3, 5, 7])
        return _Case(sympy.sqrt(r), f'\\sqrt[4]{{{r * r}}}', f'sqrt({r})', 'root4')
    if w == 2:
        p, q = rng.randint(1, 12), rng.randint(2, 12)
        return _Case(sympy.sqrt(sympy.Rational(p, q)), f'\\sqrt{{\\frac{{{p}}}{{{q}}}}}', f'sqrt({p}/{q})', 'atom')
    r = rng.choice([2, 3, 5, 6, 7])
    return _Case(sympy.sqrt(r), f'√{r}', f'sqrt({r})', 'atom')


def _wrap(c):
    return c.latex if c.kind == 'atom' else f'\\left({c.latex}\\right)', c.plain if c.kind == 'atom' else f'({c.plain})'


def _expr(rng, depth):
    if depth == 0 or rng.random() < 0.3:
        return _leaf(rng)
    a, b = _expr(rng, depth - 1), _expr(rng, depth - 1)
    (la, pa), (lb, pb) = _wrap(a), _wrap(b)
    op = rng.choice('+-*/^s')
    if op == '+':
        return _Case(a.val + b.val, f'{la} + {lb}', f'{pa} + {pb}', '+')
    if op == '-':
        return _Case(a.val - b.val, f'{la} - {lb}', f'{pa} - {pb}', '-')
    if op == '*':
        sign = rng.choice([' \\cdot ', ' \\times ', ''])
        latex = f'{la}{sign}{lb}' if sign or lb.startswith('\\') else f'{la} \\cdot {lb}'
        return _Case(a.val * b.val, latex, f'{pa}*{pb}', '*')
    if op == '/':
        if b.val == 0:
            return a
        return _Case(a.val / b.val, f'\\frac{{{a.latex}}}{{{b.latex}}}', f'{pa}/{pb}', '/')
    if op == '^':
        k = rng.choice([2, 2, 3, -1, -2])
        if a.val == 0 and k < 0:
            return a
        return _Case(a.val ** k, f'\\left({a.latex}\\right)^{{{k}}}', f'({a.plain})**{k}' if k > 0 else f'({a.plain})**({k})', '^')
    # a square root of a value: a nested root, read when it denests (`\sqrt{3 + 2\sqrt{2}}`)
    s, t = rng.randint(1, 6), rng.choice([2, 3, 5, 6])
    if rng.random() < 0.6:   # (s + sqrt t)^2 = s^2 + t + 2 s sqrt t: denests
        inner_l, inner_p = f'{s * s + t} + {2 * s}\\sqrt{{{t}}}', f'{s * s + t} + {2 * s}*sqrt({t})'
        val = s + sympy.sqrt(t)
    else:                      # s + sqrt t under a root: does not denest
        inner_l, inner_p = f'{s} + \\sqrt{{{t}}}', f'{s} + sqrt({t})'
        val = sympy.sqrt(s + sympy.sqrt(t))
    return _Case(val, f'\\sqrt{{{inner_l}}}', f'sqrt({inner_p})', 'nested')


def _to_sympy(v):
    if isinstance(v, tuple):
        raise TypeError
    return sum((sympy.Rational(c.numerator, c.denominator) * sympy.sqrt(r) for r, c in v.terms.items()), sympy.Integer(0))


def _zero(d):
    """The oracle's exact test of d == 0."""
    d = sympy.expand(sympy.radsimp(d))
    if d == 0:
        return True
    if d.is_Rational:
        return False
    x = sympy.Symbol('x')
    return sympy.minimal_polynomial(d, x) == x


def _spell(val):
    """SymPy's own LaTeX of the value, expanded and rationalised: `\\frac{\\sqrt{6}}{2}`, `- 7216 \\sqrt{13} - 899940`."""
    return sympy.latex(sympy.expand(sympy.radsimp(val)))


def run_surds(n=N_SURD, seed=SEED_SURD):
    rng = random.Random(seed)
    c = Counter()
    bad = []
    for i in range(n):
        case = _expr(rng, rng.randint(1, 3))
        text = case.latex if i % 2 == 0 else case.plain
        c['expressions'] += 1
        c['latex' if i % 2 == 0 else 'plain'] += 1
        try:
            mine = se.evaluate_surd(text)
        except se.NotRead as why:
            c[f'not read: {why}'] += 1
            continue
        c['read'] += 1
        if not _zero(_to_sympy(mine) - case.val):
            c['DISAGREE value'] += 1
            bad.append(('value', text, str(mine), str(case.val)))
            continue
        right = _spell(case.val)
        # a wrong value: the right one moved by a nonzero rational or rational multiple of sqrt 2, so it differs exactly
        wrong = _spell(case.val + sympy.Rational(rng.choice([1, -1]), rng.choice([1, 2, 3])) * rng.choice([1, sympy.sqrt(2)]))
        for value, expect in ((right, 'agree'), (wrong, 'differ')):
            verdict, detail = se.confirm(text, value)
            c[f'value {expect} -> {verdict}'] += 1
            if verdict not in (expect, 'not read'):
                c['DISAGREE verdict'] += 1
                bad.append(('verdict', text, value, expect, verdict, detail))
            elif verdict == 'not read':
                c[f'value not read: {detail}'] += 1
    return c, bad


# ------------------------------------------------------------------------------------------------------------------- congruences

def _operand(rng):
    """(latex, sympy integer, one unit?) of an integer a model writes before `mod`."""
    w = rng.randrange(5)
    if w == 0:
        n = rng.randint(0, 10 ** rng.randint(1, 9))
        return str(n), sympy.Integer(n), True
    if w == 1:
        n = rng.randint(1, 10 ** rng.randint(1, 6))
        return f'-{n}', sympy.Integer(-n), True
    if w == 2:
        b, e = rng.randint(2, 30), rng.randint(2, 40)
        return f'{b}^{{{e}}}', sympy.Integer(b) ** e, True
    if w == 3:
        a, b = rng.randint(-200, 200), rng.randint(1, 500)
        return f'({a} + {b} \\times {rng.randint(1, 9)})'.replace('+ -', '- '), None, True
    a, b = rng.randint(1, 500), rng.randint(1, 500)
    return f'{a} + {b}', None, False


def _sym_of_bracket(text):
    s = text.replace('\\times', '*')
    return sympy.sympify(s)


def run_congruences(n=N_CONG, seed=SEED_CONG):
    rng = random.Random(seed)
    c = Counter()
    bad = []
    for i in range(n):
        kind = rng.randrange(3)
        lat, val, unit = _operand(rng)
        if val is None:
            val = _sym_of_bracket(lat) if unit else None
        m = rng.randint(2, 60)
        if kind == 0:   # a residue: `a mod m`, `a \bmod m`, `a \pmod{m}`
            how = rng.choice(['mod', '\\bmod', '\\pmod'])
            text = f'{lat} \\pmod{{{m}}}' if how == '\\pmod' else f'{lat} {how} {m}'
            c['residue'] += 1
            if not unit and how != '\\pmod':
                try:
                    se.evaluate2(text)
                    c['DISAGREE two readings read'] += 1
                    bad.append(('two readings read', text))
                except se.NotRead as why:
                    c[f'residue two readings, not read: {why}'] += 1
                continue
            if val is None:
                val = sympy.sympify(lat.replace('\\times', '*'))
            want = sympy.Mod(val, m)
            try:
                got = se.evaluate2(text)
            except se.NotRead as why:
                c[f'residue not read: {why}'] += 1
                continue
            if got != Fraction(int(want)):
                c['DISAGREE residue'] += 1
                bad.append(('residue', text, str(got), str(want)))
            else:
                c['residue agree'] += 1
            continue
        if val is None:
            val = sympy.sympify(lat.replace('\\times', '*'))
        r = int(sympy.Mod(val, m))
        b = r if rng.random() < 0.5 else r + rng.choice([1, m, 2 * m + 1, -1])
        truth = (int(val) - b) % m == 0
        spell = rng.choice(['\\equiv {b} \\pmod{{{m}}}', '\\equiv {b} \\pmod {m}', '\\equiv {b} \\pmod{{{m}}}', '≡ {b} (mod {m})',
                            '\\equiv {b} \\ (\\text{{mod }} {m})', '\\equiv {b} (\\mod {m})'])
        tail = spell.format(b=b, m=m)
        if kind == 1:   # a congruence line
            text = f'{lat} {tail}'
            c['congruence line'] += 1
            verdict, detail = se.confirm(text, None, how='equation')
        else:           # a congruence value after the expression
            if unit is False:
                continue
            text = f'{int(val)} {tail}'
            c['congruence value'] += 1
            verdict, detail = se.confirm(lat, text)
        expect = 'agree' if truth else 'differ'
        c[f'congruence {expect} -> {verdict}'] += 1
        if verdict == 'not read':
            c[f'congruence not read: {detail}'] += 1
        elif verdict != expect:
            c['DISAGREE congruence'] += 1
            bad.append(('congruence', text, expect, verdict, detail))
    return c, bad


@unittest.skipIf(sympy is None, 'sympy is not installed')
class Oracle(unittest.TestCase):
    def test_surds_agree_with_sympy(self):
        c, bad = run_surds()
        self.assertEqual(bad, [])
        self.assertEqual(c['expressions'], N_SURD)
        self.assertGreater(c['read'], N_SURD // 2)

    def test_residues_and_congruences_agree_with_sympy(self):
        c, bad = run_congruences()
        self.assertEqual(bad, [])
        self.assertGreater(c['residue agree'], 500)


def main():
    out = {}
    for name, f in (('surds', run_surds), ('congruences', run_congruences)):
        c, bad = f()
        out[name] = dict(sorted(c.items()))
        out[name + ' disagreements'] = bad
    text = json.dumps(out, indent=1, ensure_ascii=False)
    if '--json' in sys.argv:
        with open(sys.argv[sys.argv.index('--json') + 1], 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
