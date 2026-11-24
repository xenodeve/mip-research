"""symbolic_check_cases.py: cases for tools/igc/symbolic_check.py generated from the notation's grammar, the MathBackend as the oracle
(plan item T8). Nothing here comes from a test set.

A case is (family, lines, expected) where expected is the verdict the reader must give on the last line: 'true', 'false', or None
(no verdict: an equation, a definition, or a line that only tries something). 'unknown' and None are both "not false"; the near-miss
families must never give 'false'.

The oracle is independent of the reader's parser: every expression is generated as a tree, rendered once in the backend's plain syntax
(explicit `*`, `^`, `/`, brackets everywhere) for `symbolic.equal` / `symbolic.evaluate` / `symbolic.solve`, and once or more in the
notations a model or a person writes (LaTeX \\frac and ^{}, implicit products, \\cdot, plain `2x`), which is what the reader reads.

    python -m tools.igc.symbolic_check_cases [--n 400] [--seed 1]     prints the per-family table of the reader against the oracle
"""
import argparse
import random
from collections import Counter, defaultdict
from fractions import Fraction

from tools.igc.mathbackend import NotCovered, BadInput, run
from tools.igc.symbolic_check import read_text

SYMS = ('x', 'y', 'a', 'b', 't')


# ----------------------------------------------------------------------------------------------------------------------------- trees

def rand_poly(rng, syms, terms=3, deg=2):
    """A sum of monomials with small integer coefficients."""
    out = []
    for _ in range(terms):
        c = rng.choice([1, 2, 3, 4, 5, -1, -2, -3, 7])
        mono = [('num', Fraction(c))]
        for s in syms:
            k = rng.randint(0, deg)
            if k:
                mono.append(('pow', ('sym', s), k) if k > 1 else ('sym', s))
        out.append(('mul', mono) if len(mono) > 1 else mono[0])
    return ('add', out)


def rand_factor_product(rng, syms):
    """(sym + c)(sym + d) ... : a product the reader must expand."""
    n = rng.randint(2, 3)
    fs = []
    for _ in range(n):
        s = rng.choice(syms)
        c = rng.choice([1, 2, 3, -1, -2, -5, 4])
        a = rng.choice([1, 1, 1, 2, 3])
        lin = ('add', [('mul', [('num', Fraction(a)), ('sym', s)]) if a != 1 else ('sym', s), ('num', Fraction(c))])
        fs.append(lin)
    if rng.random() < 0.3:
        fs[0] = ('pow', fs[0], 2)
    return ('mul', fs)


def plain(t):
    """The backend's syntax: every operation explicit and bracketed."""
    k = t[0]
    if k == 'num':
        q = t[1]
        return f'({q.numerator}/{q.denominator})' if q.denominator != 1 else f'({q.numerator})'
    if k == 'sym':
        return t[1]
    if k == 'add':
        return '(' + ' + '.join(plain(s) for s in t[1]) + ')'
    if k == 'mul':
        return '(' + '*'.join(plain(s) for s in t[1]) + ')'
    if k == 'pow':
        return f'({plain(t[1])})^({t[2]})'
    if k == 'div':
        return f'({plain(t[1])})/({plain(t[2])})'
    raise ValueError(k)


def _num_text(q, latex):
    if q.denominator == 1:
        return str(q.numerator)
    return f'\\frac{{{q.numerator}}}{{{q.denominator}}}' if latex else f'({q.numerator}/{q.denominator})'


def notate(t, style, top=True):
    """A notation of the tree: style 'latex' (\\frac, ^{}, implicit products), 'cdot' (\\cdot between factors), 'plain' (2x, ^, /)."""
    latex = style in ('latex', 'cdot')
    k = t[0]
    if k == 'num':
        return _num_text(t[1], latex)
    if k == 'sym':
        return t[1]
    if k == 'add':
        out = ''
        for i, s in enumerate(t[1]):
            txt = notate(s, style, False)
            if i == 0:
                out = txt
            elif txt.startswith('-'):
                out += ' - ' + txt[1:]
            else:
                out += ' + ' + txt
        return out if top else out
    if k == 'mul':
        parts = []
        sign = ''
        for i, s in enumerate(t[1]):
            if s[0] == 'num' and i == 0:
                q = s[1]
                if q == -1:
                    sign = '-'
                    continue
                if q == 1:
                    continue
                if q < 0:
                    sign = '-'
                    q = -q
                parts.append(_num_text(q, latex))
                continue
            txt = notate(s, style, False)
            if s[0] == 'add':
                txt = f'\\left({txt}\\right)' if style == 'latex' and len(parts) % 2 else f'({txt})'
            parts.append(txt)
        if not parts:
            return sign + '1'
        joiner = ' \\cdot ' if style == 'cdot' else ''
        out = parts[0]
        for p in parts[1:]:
            # a number after a factor, or two letters, need a sign between them in this notation
            if joiner or p[0].isdigit() or (out[-1].isalpha() and p[0].isalpha()) or p.startswith('\\frac'):
                out += joiner or (' \\cdot ' if latex else '*') + p if not joiner else joiner + p
                if not joiner:
                    continue
            else:
                out += p
        return sign + out
    if k == 'pow':
        base = notate(t[1], style, False)
        if t[1][0] != 'sym':
            base = f'({base})'
        return f'{base}^{{{t[2]}}}' if latex else f'{base}^{t[2]}' if t[2] < 10 else f'{base}^{{{t[2]}}}'
    if k == 'div':
        a, b = notate(t[1], style, False), notate(t[2], style, False)
        return f'\\frac{{{a}}}{{{b}}}' if latex else f'({a})/({b})'
    raise ValueError(k)


def expanded_tree(text):
    """The backend's canonical form of a polynomial as a tree (sum of monomials), so it can be written in any notation."""
    from tools.igc.mathbackend import symbolic as S
    e = S.parse(text)
    terms = []
    for mono, c in sorted(e.t.items(), key=lambda it: S._term_order(it)):
        parts = [('num', c)]
        for a, x in mono:
            if a.kind != 's' or x.denominator != 1 or x < 0:
                return None
            parts.append(('pow', ('sym', a.name), int(x)) if x != 1 else ('sym', a.name))
        terms.append(('mul', parts) if len(parts) > 1 else parts[0])
    return ('add', terms) if len(terms) > 1 else (terms[0] if terms else ('num', Fraction(0)))


def perturb(rng, t):
    """A near miss: one coefficient changed by one, or one sign flipped."""
    assert t[0] == 'add'
    terms = list(t[1])
    i = rng.randrange(len(terms))
    s = terms[i]
    if s[0] == 'num':
        terms[i] = ('num', s[1] + rng.choice([1, -1]))
    elif s[0] == 'mul' and s[1][0][0] == 'num':
        c = s[1][0][1]
        nc = -c if rng.random() < 0.5 else c + rng.choice([1, -1])
        if nc == 0:
            nc = c + 2
        terms[i] = ('mul', [('num', nc)] + list(s[1][1:]))
    else:
        terms[i] = ('mul', [('num', Fraction(2)), s])
    return ('add', terms)


def _letters(text):
    import re
    return set(re.findall(r'[A-Za-z]', text))


def oracle_equal(a, b):
    try:
        return run('symbolic.equal', plain(a), plain(b))
    except (NotCovered, BadInput):
        return None


# ----------------------------------------------------------------------------------------------------------------------------- families

def _wrap(style, text):
    return f'${text}$' if style != 'plain' else text


def gen_cases(n=400, seed=1):
    rng = random.Random(seed)
    cases = []
    styles = ('latex', 'cdot', 'plain')
    for i in range(n):
        style = styles[i % 3]
        syms = rng.sample(SYMS, rng.choice([1, 1, 2]))
        A = rand_factor_product(rng, syms) if rng.random() < 0.6 else rand_poly(rng, syms)
        B = expanded_tree(plain(A))
        if B is None or B[0] != 'add':
            continue
        Bw = perturb(rng, B)
        eq = oracle_equal(A, B)
        neq = oracle_equal(A, Bw)
        if eq is not True or neq is not False:
            continue
        a, b, bw = notate(A, style), notate(B, style), notate(Bw, style)
        fam = i % 12
        if fam == 0:
            cases.append(('identity true, one link', [_wrap(style, f'{a} = {b}')], 'true'))
        elif fam == 1:
            cases.append(('rewrite false, continuation line', [_wrap(style, a), _wrap(style, f'= {bw}')], 'false'))
        elif fam == 2:
            mid = notate(A, 'latex' if style == 'plain' else 'plain') if style == 'plain' else a
            cases.append(('rewrite false, chain', [_wrap(style, f'E = {a} = {b} = {bw}')], 'false'))
        elif fam == 3:
            cases.append(('rewrite false, align rows', ['\\begin{align*}', f'{notate(A, "latex")} &= {notate(B, "latex")} \\\\',
                                                         f'&= {notate(Bw, "latex")}', '\\end{align*}'], 'false'))
        elif fam == 4:
            cases.append(('near miss: one link, not equal (an equation)', [_wrap(style, f'{a} = {bw}')], None))
        elif fam == 5:
            cases.append(('near miss: asked', [_wrap(style, a), _wrap(style, f'= {bw}') + '? No.'], None))
        elif fam == 6:
            cases.append(('near miss: tried', ['Maybe ' + _wrap(style, f'{a} = {b} = {bw}')], None))
        elif fam == 7:
            # a stated relation on s0 may make a rewrite in s0 true; a difference free of s0 (a constant, another letter) is false
            # under any relation on s0
            s0 = syms[0]
            diff = run('symbolic.canon', f'{plain(A)} - {plain(Bw)}')
            exp = 'not false' if s0 in _letters(diff) else 'false'
            cases.append(('constrained letter: not false when the difference holds it', [_wrap(style, f'{s0}^2 = 4{s0} - 3') + '.',
                                                                                         _wrap(style, a), _wrap(style, f'= {bw}')], exp))
        elif fam == 8:
            # a decimal coefficient on the wrong side: may be rounded
            cases.append(('near miss: a decimal', [_wrap(style, a), _wrap(style, f'= {bw} + 0.5')], 'not false'))
        elif fam == 9:
            # two readings of a letter against a bracket: p(...) may be a function
            cases.append(('near miss: a letter against a bracket', ['$p(x+1) = px + 2$'], 'not false'))
        elif fam == 10:
            cases.append(('near miss: a/bc', [_wrap(style, a), _wrap(style, '= 1/2' + syms[0])], 'not false'))
        else:
            cases.append(('identity true, continuation', [_wrap(style, a), _wrap(style, f'= {b}')], 'true'))
    # rational functions and radicals of numbers
    for i in range(n // 4):
        x = rng.choice(['x', 'y', 'u'])
        c, d = rng.sample([1, 2, 3, 4, -1, -2, -3, 5], 2)
        p = rng.choice([2, 3, 5, 7])
        k = rng.choice([1, 2, 3])
        if i % 2 == 0:
            A = f'\\frac{{1}}{{{x} + {c}}} + \\frac{{1}}{{{x} + {d}}}'.replace('+ -', '- ')
            num_ok = f'2{x} + {c + d}'.replace('+ -', '- ')
            num_bad = f'2{x} + {c + d + 1}'.replace('+ -', '- ')
            den = f'({x} + {c})({x} + {d})'.replace('+ -', '- ')
            B, Bw = f'\\frac{{{num_ok}}}{{{den}}}', f'\\frac{{{num_bad}}}{{{den}}}'
            pa = f'1/({x}+({c})) + 1/({x}+({d}))'
            pb = f'(2*{x}+({c + d}))/(({x}+({c}))*({x}+({d})))'
            pbw = f'(2*{x}+({c + d + 1}))/(({x}+({c}))*({x}+({d})))'
            fam = 'rational function'
        else:
            A = f'({x} + {k}\\sqrt{{{p}}})^2'
            B = f'{x}^2 + {2 * k}\\sqrt{{{p}}}{x} + {k * k * p}'
            Bw = f'{x}^2 + {2 * k}\\sqrt{{{p}}}{x} + {k * k * p + 1}'
            pa, pb, pbw = f'({x}+{k}*sqrt({p}))^2', f'{x}^2+{2 * k}*sqrt({p})*{x}+{k * k * p}', f'{x}^2+{2 * k}*sqrt({p})*{x}+{k * k * p + 1}'
            fam = 'radical coefficient'
        if run('symbolic.equal', pa, pb) is not True or run('symbolic.equal', pa, pbw) is not False:
            continue
        cases.append((f'{fam}: true, continuation', [f'${A}$', f'$= {B}$'], 'true'))
        cases.append((f'{fam}: false, continuation', [f'${A}$', f'$= {Bw}$'], 'false'))
    # solutions and values
    for i in range(n // 2):
        r1, r2 = rng.randint(-6, 6), rng.randint(-6, 6)
        x = rng.choice(['x', 't', 'y'])
        quad = rng.random() < 0.5
        if quad:
            P = ('mul', [('add', [('sym', x), ('num', Fraction(-r1))]), ('add', [('sym', x), ('num', Fraction(-r2))])])
        else:
            c = rng.choice([2, 3, 5])
            P = ('add', [('mul', [('num', Fraction(c)), ('sym', x)]), ('num', Fraction(-c * r1))])
        exp = expanded_tree(plain(P))
        sols = run('symbolic.solve', plain(P) + ' = 0', x)
        wrong = max(r1, r2) + rng.randint(1, 3)
        style = styles[i % 3]
        e_txt = notate(exp, style)
        fam = i % 6
        if fam == 0:
            cases.append(('solution true', [_wrap(style, f'{e_txt} = 0') + ', so ' + _wrap(style, f'{x} = {r1}') + '.'], 'true'))
        elif fam == 1:
            cases.append(('solution false', [_wrap(style, f'{e_txt} = 0') + ', so ' + _wrap(style, f'{x} = {wrong}') + '.'],
                          'false' if str(wrong) not in sols else 'true'))
        elif fam == 2:
            cases.append(('near miss: a trial value', [_wrap(style, f'{e_txt} = 0') + '.', 'Try ' + _wrap(style, f'{x} = {wrong}') + '.'],
                          None))
        elif fam == 3:
            v = run('symbolic.evaluate', plain(exp), {x: str(r1 + 1)})
            cases.append(('function value true', ['Let ' + _wrap(style, f'f({x}) = {e_txt}') + '.',
                                                  'Then ' + _wrap(style, f'f({r1 + 1}) = {v}') + '.'], 'true'))
        elif fam == 4:
            v = run('symbolic.evaluate', plain(exp), {x: str(r1 + 1)})
            cases.append(('function value false', ['Let ' + _wrap(style, f'f({x}) = {e_txt}') + '.',
                                                   'Then ' + _wrap(style, f'f({r1 + 1}) = {v + 1}') + '.'], 'false'))
        else:
            v = run('symbolic.evaluate', plain(exp), {x: str(r2)})
            cases.append(('hypothesis value false', ['If ' + _wrap(style, f'{x} = {r2}') + ', then ' + _wrap(style, f'{e_txt} = {v - 2}') + '.'],
                          'false'))
    return cases


def check(cases):
    """{family: Counter(outcome)} where outcome is 'ok', 'MISREAD' (a 'false' where the oracle or the rule says not false), or 'missed'."""
    table = defaultdict(Counter)
    bad = []
    for fam, lines, exp in cases:
        found = [f for _, f in read_text('\n'.join(lines))]
        last = found[-1].verdict if found else None
        verdicts = {f.verdict for f in found}
        if exp == 'false':
            ok = 'false' in verdicts
            outcome = 'ok' if ok else 'missed'
        elif exp == 'true':
            outcome = 'ok' if last == 'true' and 'false' not in verdicts else ('MISREAD' if 'false' in verdicts else 'missed')
        else:                                   # None or 'not false'
            outcome = 'MISREAD' if 'false' in verdicts else 'ok'
        table[fam][outcome] += 1
        if outcome != 'ok':
            bad.append((fam, lines, exp, [(f.kind, f.verdict, f.reason) for f in found]))
    return table, bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=400)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--show', type=int, default=5)
    a = ap.parse_args(argv)
    cases = gen_cases(a.n, a.seed)
    table, bad = check(cases)
    for fam in sorted(table):
        c = table[fam]
        print(f'{fam:48s} ok {c["ok"]:4d}  missed {c["missed"]:4d}  MISREAD {c["MISREAD"]:4d}')
    for b in bad[:a.show]:
        print(b)


if __name__ == '__main__':
    main()
