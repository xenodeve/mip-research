"""The standing guard of the question grammar (the second review of 2026-11-26, task 2): mutation tests.

For a few hundred accepted questions of each form whose answer software may write or certify, tokens from a vocabulary (words,
punctuation, LaTeX spacing, a second sentence, a second line, digits, operators, unicode look-alikes) are inserted, appended or put in
place of a character. Every mutant must be refused, or the value written or certified for it must equal the ORACLE's reading of the
mutant. The oracle is written here, apart from the readers: it reads only the exact template the generator used (the original
request words and terminator, unchanged; runs of ASCII spaces count as one) around mathematics it evaluates itself (Python's Fraction
and math.factorial for arithmetic, sympy for an equation or a polynomial). A mutant the oracle cannot read is not unambiguous
mathematics to it, so a write or a certificate on it fails the test; so does a value that differs from the oracle's.

    python -m unittest tools.test_question_grammar_mutation -v      (each form prints its counts)
"""
import ast
import math
import random
import re
import unittest
from collections import Counter
from fractions import Fraction

from tools.igc import candidate_check as cc
from tools.test_review_1126 import route_a
from tools.test_review_gemini_1126 import _route_b_writes

try:
    import sympy as sp
except ImportError:   # pragma: no cover
    sp = None

QUESTIONS = 200   # accepted questions per form (the brief: a few hundred across the forms)
MUTANTS = 6       # mutants per question
VOCAB = (
    # words that change what is asked, or are no request
    ' not', ' twice', ' then add 1', ' and 2', ' how many', ' is there', ' the sum of', ' rounded', ' one', ' x', ' percent',
    ' mod 3', ' squared', ' half of', ' Is', ' about',
    # punctuation
    '!', ',', ';', ':', '?', '.', '"', "'", '(', ')', '!?', '..',
    # LaTeX spacing
    '\\,', '\\;', '\\:', '\\ ', '\\!', '\\quad', '~',
    # a second sentence, a second line
    ' Then add 1.', ' Round to the nearest ten.', '\nThen add 1.', '\nIs it positive?', '\n\nPut the final answer in \\boxed{}.',
    # digits and operators
    '0', '7', '12', '+', '-', '*', '/', '^', '!', ' + 1', '*2',
    # unicode look-alikes and invisible characters
    '−', '×', '٣', '２', 'х', ' ', '​', 'ⅼ', '·', '–',
)


def mutants(text, rnd, k=MUTANTS):
    out = []
    for _ in range(k):
        tok = rnd.choice(VOCAB)
        how = rnd.choice(('insert', 'append', 'substitute'))
        if how == 'append':
            m = text + tok
        else:
            i = rnd.randrange(len(text) + (how == 'insert'))
            m = text[:i] + tok + text[i + (how == 'substitute'):]
        if m != text:
            out.append(m)
    return out


# ---- the oracle (written here; it shares nothing with the readers) ------------------------------------------------------------------
_LOOK = {'−': '-', '×': '*', '–': None}   # the true minus and times signs are those operators; an en dash is not


def _norm(s):
    return re.sub(r'[ \t]+', ' ', s)


def oracle_arith(expr, in_formula=False):
    """The exact value of plain arithmetic (digits, + - * / ^ ( ), a postfix `!` on a number, the minus and times signs) by Python's
    own parser over Fractions; None when it is anything else. A `!` that ends the text is read only inside a formula (`$4!$`): in a
    sentence it may be the sentence's own mark."""
    for a, b in _LOOK.items():
        if a in expr:
            if b is None:
                return None
            expr = expr.replace(a, b)
    if in_formula:
        expr = expr.replace('{', '(').replace('}', ')')   # TeX's braces group
    toks = re.findall(r'[0-9]+\.[0-9]+|\.[0-9]+|[0-9]+|[-+*/^()!]| +|.', expr)
    toks = [t for t in toks if not t.isspace()]
    if not toks or any(not re.fullmatch(r'[0-9]*\.?[0-9]+|[-+*/^()!]', t) for t in toks) or (toks[-1] == '!' and not in_formula):
        return None
    out = []
    for a, b in zip([None] + toks, toks):
        num_b = b[0].isdigit() or b[0] == '.'
        if a is not None:
            if num_b and (a[0].isdigit() or a[0] == '.' or a in (')', '!')) or (b == '!' and a == '!') or (b == '(' and a == '!'):
                return None   # juxtaposed numbers, a number after a bracket or a factorial, `!!`: not the oracle's arithmetic
            if b == '!' and not (a[0].isdigit() or a == ')'):
                return None
            if b == '(' and (a[0].isdigit() or a == ')'):
                if '/' in out:
                    return None   # a product without its sign after a division (`6/2(1+2)`): two readings, not read
                out.append('*')   # `2(3)`, `(2)(3)`: the product, the standard reading
        out.append(b)
    toks = out
    if any(a == '^' and b[0].isdigit() and int(float(b)) > 10 ** 5 for a, b in zip(toks, toks[1:])):
        return None   # a power too large to write out: not read by this oracle (a bound on its work)
    py = ''.join(toks).replace('^', '**')
    py = re.sub(r'([0-9]+)!', r'FACT(\1)', py)
    if '!' in py:
        return None   # a factorial of a bracket or a decimal: not read by this oracle
    py = re.sub(r'([0-9]*\.?[0-9]+)', r'Fraction("\1")', py)
    try:
        tree = ast.parse(py, mode='eval')
        v = eval(compile(tree, '<oracle>', 'eval'), {'Fraction': Fraction, 'FACT': lambda x: Fraction(math.factorial(int(x)))
                                                     if Fraction(x).denominator == 1 and 0 <= x <= 50 else None})
    except Exception:   # noqa: BLE001 - not arithmetic the oracle reads
        return None
    if not isinstance(v, Fraction):
        return None
    if '**' in py and (abs(v.numerator).bit_length() > 70000 or v.denominator.bit_length() > 70000):   # about 20,000 digits
        return None
    return v


FORMAT = '\n\nPut the final answer in \\boxed{}.'   # the vocabulary's own answer-format line: it asks for no other value


def _template(mutant):
    """The mutant without the vocabulary's format line at its end (the oracle's own knowledge), None when another line is there."""
    m = mutant[:-len(FORMAT)] if mutant.endswith(FORMAT) else mutant
    return None if '\n' in m else _norm(m)


def oracle_a(mutant, head, term):
    """The oracle's reading of a route (a) mutant: the original head, then plain arithmetic, then `?`, `.` or nothing."""
    m = _template(mutant)
    if m is None:
        return None
    for h in (_norm(head) + ' ', _norm(head) + ': '):   # `Compute: 2 + 3.` asks the same
        if m.startswith(h):
            break
    else:
        return None
    body = m[len(h):]
    if body[-1:] in ('?', '.'):
        body = body[:-1]
    return oracle_arith(body)


def frac(text):
    from tools.igc.mathexpr import evaluate
    v = evaluate(text)
    return None if v is None else Fraction(v)


class RouteA(unittest.TestCase):
    HEADS = ('What is', 'Calculate', 'Compute', 'Evaluate', 'Work out', 'Find')

    def test_mutants(self):
        rnd = random.Random(2026112601)
        c = Counter()
        fails = []
        for _ in range(QUESTIONS):
            a, b, d = rnd.randint(-99, 99), rnd.randint(1, 30), rnd.randint(2, 9)
            expr = rnd.choice((f'{a} + {b} * {d}', f'({a} - {b}) / {d}', f'{a} * {d} - {b}', f'{b}! + {a}' if b < 8 else f'{a} - {b}'))
            head, term = rnd.choice(self.HEADS), rnd.choice(('?', '.', ''))
            q = f'{head} {expr}{term}'
            if route_a(q) is None:
                c['original not written'] += 1
                continue
            c['originals'] += 1
            for m in mutants(q, rnd):
                c['mutants'] += 1
                got = route_a(m)
                if got is None:
                    c['refused'] += 1
                    continue
                want = oracle_a(m, head, term)
                if want is not None and frac(got) == want:
                    c['written, equal to the oracle'] += 1
                else:
                    c['FAIL'] += 1
                    fails.append((m, got, want))
        print(f'\nroute (a) mutation counts: {dict(c)}')
        self.assertGreater(c['originals'], QUESTIONS // 2, 'most originals must be written (the test would say nothing)')
        self.assertEqual(fails, [])


@unittest.skipIf(sp is None, 'sympy is the oracle')
class RouteB(unittest.TestCase):
    FORMS = ('Find $x$ if ${e}$.', 'Solve ${e}$ for $x$.', 'If ${e}$, what is $x$?', 'Solve for $x$: ${e}$.',
             'What value of $x$ satisfies ${e}$?')

    def oracle(self, mutant, form):
        """The root of the mutant's equation when the mutant is the form's own text around one linear equation in x with one root."""
        pre, post = form.split('{e}')
        m = _template(mutant)
        if m is None:
            return None
        m = re.sub(r'\$ +x +\$|\$ +x\$|\$x +\$', '$x$', m)   # spaces inside the unknown's formula are no content
        if not m.startswith(pre):
            return None
        rest = m[len(pre):]
        k = rest.find(post.rstrip('?.'))
        if k < 0 or rest[k:] not in (post.rstrip('?.'), post.rstrip('?.') + '.', post.rstrip('?.') + '?'):
            return None
        eq = rest[:k].replace('−', '-').replace('×', '*')
        eq = re.sub(r'(?<![0-9])0+(?=[0-9])', '', eq)   # a leading zero is no content in a whole number (`06` is 6)
        if not re.fullmatch(r'[0-9x+\-=* ]+', eq) or eq.count('=') != 1 or re.search(r'[0-9]\s+[0-9]|x\s*x|x\s*[0-9]', eq):
            return None
        from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication
        try:
            lhs, rhs = (parse_expr(s, transformations=standard_transformations + (implicit_multiplication,)) for s in eq.split('='))
            x = sp.symbols('x')
            sol = sp.solve(sp.Eq(lhs, rhs), x)
        except Exception:   # noqa: BLE001
            return None
        if len(sol) != 1 or not sol[0].is_rational or sp.degree(sp.expand(lhs - rhs), x) != 1:
            return None
        return Fraction(int(sol[0].p), int(sol[0].q))

    def test_mutants(self):
        rnd = random.Random(2026112602)
        c = Counter()
        fails = []
        for _ in range(QUESTIONS):
            a, r, b = rnd.randint(2, 9), rnd.randint(-9, 9), rnd.randint(1, 20)
            e = f'{a}x + {b} = {a * r + b}'
            form = rnd.choice(self.FORMS)
            q = form.format(e=e)
            if not _route_b_writes(q, str(r)):
                c['original not written'] += 1
                continue
            c['originals'] += 1
            for m in mutants(q, rnd):
                c['mutants'] += 1
                if not _route_b_writes(m, str(r)):
                    c['refused'] += 1
                    continue
                want = self.oracle(m, form)
                if want is not None and want == r:
                    c['written, equal to the oracle'] += 1
                else:
                    c['FAIL'] += 1
                    fails.append((m, r, want))
        print(f'\nroute (b) mutation counts: {dict(c)}')
        self.assertGreater(c['originals'], QUESTIONS // 2)
        self.assertEqual(fails, [])


@unittest.skipIf(sp is None, 'sympy is the oracle')
class RouteBPlain(RouteB):
    """Route (b) on questions whose formulas are written in plain text, with no `$` (docs/detect.md, "Plain-text formulas")."""
    FORMS = ('Find x if {e}.', 'Solve {e} for x.', 'If {e}, what is x?', 'Solve for x: {e}.', 'What value of x satisfies {e}?',
             'Solve {e}.')

    def oracle(self, mutant, form):
        """The root of the mutant's equation when the mutant is the form's own text around one linear equation in x with one root
        (the form's words unchanged; its final mark `.` or `?` may be either or absent, as for the `$` forms)."""
        pre, post = form.split('{e}')
        m = _template(mutant)
        if m is None or not m.startswith(pre):
            return None
        rest = m[len(pre):]
        words = post.rstrip('?.')
        if words:
            k = rest.rfind(words)
            if k < 0 or rest[k:] not in (words, words + '.', words + '?'):
                return None
        else:
            k = len(rest) - 1 if rest[-1:] in ('.', '?') else len(rest)
        eq = rest[:k].replace('×', '*')
        if not re.fullmatch(r'[0-9x+\-=* .]+', eq) or eq.count('=') != 1:
            return None
        # the oracle's own reading of plain text: a space between two operands, a digit after x, x after x, a leading zero, `**`,
        # a point that is not between two digits: not read
        if re.search(r'[0-9x]\s+[0-9x]|x\s*[0-9x]|(?<![0-9.])0[0-9]|\*\s*\*|(?<![0-9])\.|\.(?![0-9])', eq):
            return None
        # a decimal point between two digits (`-38.0` is -38): the oracle writes the decimal as the fraction it is
        eq = re.sub(r'([0-9]+)\.([0-9]+)', lambda d: f'({d.group(1)}{d.group(2)}/{10 ** len(d.group(2))})', eq)
        from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication
        try:
            lhs, rhs = (parse_expr(s, transformations=standard_transformations + (implicit_multiplication,)) for s in eq.split('='))
            x = sp.symbols('x')
            sol = sp.solve(sp.Eq(lhs, rhs), x)
        except Exception:   # noqa: BLE001
            return None
        if len(sol) != 1 or not sol[0].is_rational or sp.degree(sp.expand(lhs - rhs), x) != 1:
            return None
        return Fraction(int(sol[0].p), int(sol[0].q))

    def test_mutants(self):
        rnd = random.Random(2026112605)
        c = Counter()
        fails = []
        for _ in range(QUESTIONS):
            a, r, b = rnd.randint(2, 9), rnd.randint(-9, 9), rnd.randint(1, 20)
            e = rnd.choice((f'{a}x + {b} = {a * r + b}', f'{a}*x + {b} = {a * r + b}', f'{a * r + b} = {b} + {a}*x'))
            form = rnd.choice(self.FORMS)
            q = form.format(e=e)
            if not _route_b_writes(q, str(r)):
                c['original not written'] += 1
                continue
            c['originals'] += 1
            for m in mutants(q, rnd):
                c['mutants'] += 1
                if not _route_b_writes(m, str(r)):
                    c['refused'] += 1
                    continue
                want = self.oracle(m, form)
                if want is not None and want == r:
                    c['written, equal to the oracle'] += 1
                else:
                    c['FAIL'] += 1
                    fails.append((m, r, want))
        print(f'\nroute (b) plain-text mutation counts: {dict(c)}')
        self.assertGreater(c['originals'], QUESTIONS // 2)
        self.assertEqual(fails, [])


class Named(unittest.TestCase):
    """The named operations certified as the whole answer (B closes on them; route (b) never writes them: the second evaluator reads
    no named operation)."""

    def forms(self, rnd):
        n = rnd.choice((7, 11, 13, 17, 19))
        a = rnd.randint(2, n - 1)
        m, d = rnd.randint(20, 9999), rnd.randint(3, 40)
        base, ex = rnd.randint(2, 19), rnd.randint(2, 60)
        return rnd.choice((
            (f'What is the remainder when ${m}$ is divided by ${d}$?', m % d,
             r'What is the remainder when \$(\d+)\$ is divided by \$(\d+)\$\?', lambda g: int(g[0]) % int(g[1]) if int(g[1]) else None),
            (f'Find the units digit of ${base}^{{{ex}}}$.', pow(base, ex, 10),
             r'Find the units digit of \$(\d+)\$\.', lambda g: int(g[0]) % 10),   # the slot read as arithmetic (oracle_arith)
            (f'Find the inverse of ${a}$ modulo ${n}$. Express your answer as an integer from 0 to ${n - 1}$.', pow(a, -1, n),
             r'Find the inverse of \$(\d+)\$ modulo \$(\d+)\$\. Express your answer as an integer from 0 to \$(\d+)\$\.',
             # the range `0 to n - 1` or `0 to n`: n is never an inverse, so the one answer in the range is the same
             lambda g: pow(int(g[0]), -1, int(g[1])) if int(g[2]) in (int(g[1]) - 1, int(g[1])) and math.gcd(int(g[0]), int(g[1])) == 1
             else None),
        ))

    def test_mutants(self):
        rnd = random.Random(2026112603)
        c = Counter()
        fails = []
        for _ in range(QUESTIONS):
            q, val, pat, f = self.forms(rnd)
            # the form's own certificate (gate=False): named operations are untrusted (H5, round 3), so the reading logic is
            # tested behind the gate, and the gate itself must certify none of the originals
            v = cc.check(q, str(val), gate=False)
            if cc.check(q, str(val)).unique:
                c['gated original certified'] += 1
            if not (v.status == 'true' and v.unique):
                c['original not certified'] += 1
                continue
            c['originals'] += 1
            for m in mutants(q, rnd):
                c['mutants'] += 1
                w = cc.check(m, str(val), gate=False)
                if not (w.status == 'true' and w.unique):
                    c['refused or not certified'] += 1
                    continue
                t = _template(m)
                g = None
                if t is not None:   # the template, its final mark optional (the format line may end the sentence)
                    g = re.fullmatch(re.sub(r'\\[.?]$', '', pat.replace(r'(\d+)', r'([^$]+)')) + r'[.?]?', t)
                nums = [oracle_arith(x, in_formula=True) for x in g.groups()] if g else None   # inside `$...$` a `!` is a factorial
                want = f([str(int(x)) for x in nums]) if nums and all(x is not None and x.denominator == 1 and x >= 0
                                                                   for x in nums) else None
                if want is not None and want == val:
                    c['certified, equal to the oracle'] += 1
                else:
                    c['FAIL'] += 1
                    fails.append((m, val, want))
        print(f'\nnamed mutation counts: {dict(c)}')
        self.assertGreater(c['originals'], QUESTIONS // 2)
        self.assertEqual(c['gated original certified'], 0, 'the trust gate certified an untrusted named operation')
        self.assertEqual(fails, [])


@unittest.skipIf(sp is None, 'sympy is the oracle')
class Identity(unittest.TestCase):
    def test_mutants(self):
        rnd = random.Random(2026112604)
        x = sp.symbols('x')
        c = Counter()
        fails = []
        from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication, convert_xor
        T = standard_transformations + (implicit_multiplication, convert_xor)
        for _ in range(QUESTIONS):
            r1, r2 = rnd.randint(1, 9), rnd.randint(1, 9)
            fac = f'(x + {r1})(x + {r2})'
            q = f'Expand ${fac}$.'
            cand = sp.latex(sp.expand((x + r1) * (x + r2)))
            # the form's own certificate (gate=False): identity expand is untrusted (H6b, round 3), so the reading logic is
            # tested behind the gate, and the gate itself must certify none of the originals
            v = cc.check(q, cand, gate=False)
            if cc.check(q, cand).unique:
                c['gated original certified'] += 1
            if not (v.status == 'true' and v.unique):
                c['original not certified'] += 1
                continue
            c['originals'] += 1
            for m in mutants(q, rnd):
                c['mutants'] += 1
                w = cc.check(m, cand, gate=False)
                if not (w.status == 'true' and w.unique):
                    c['refused or not certified'] += 1
                    continue
                t = _template(m)
                g = re.fullmatch(r'Expand:? \$([0-9x+\-()^ ×*]+)\$[.?]?', t) if t is not None else None
                ok = False
                if g and not re.search(r'[0-9]\s+[0-9]|\)\s*[0-9x]', g.group(1)):
                    try:
                        want = re.sub(r'\^\{([0-9]+)\}', r'^\1', cand)
                        e = re.sub(r'(?<![0-9])0+(?=[0-9])', '', g.group(1).replace('×', '*'))   # `03` is 3
                        ok = sp.expand(parse_expr(e, transformations=T)
                                       - parse_expr(want, transformations=T)) == 0
                    except Exception:   # noqa: BLE001
                        ok = False
                if ok:
                    c['certified, equal to the oracle'] += 1
                else:
                    c['FAIL'] += 1
                    fails.append((m, cand))
        print(f'\nidentity mutation counts: {dict(c)}')
        self.assertGreater(c['originals'], QUESTIONS // 2)
        self.assertEqual(c['gated original certified'], 0, 'the trust gate certified an untrusted identity')
        self.assertEqual(fails, [])


if __name__ == '__main__':
    unittest.main()
