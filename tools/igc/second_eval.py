"""second_eval.py: the second evaluator, written apart from tools.igc.mathexpr and tools.igc.exactexpr (master plan C7, I9).

It shares no parsing or evaluation code with them (it imports neither); only the number types of the standard library (Fraction, Decimal).
It reads a small grammar and follows the standard precedence strictly: `^` binds tightest (right to left, an integer exponent), then unary
sign, then `*` and `/` strictly left to right (`a / b \\times 10^k` is (a/b) x 10^k), then `+` and `-` left to right. What it cannot read
raises NotRead with the reason, never a guess: an implicit product after a division in its term (`6/2(1+2)`: two readings; `-572(1764)`
and `3! 1!` have one and are read), a factorial after a power, a letter or function it does not know, `%`. A value with a root that is
not rational, or pi, is compared in 60-digit decimals; `\\pm` is checked for both signs.

The values it compares, as a put spells them: an integer, a/b, a terminating decimal, a decimal cut with `...` (the digits must be the
exact value's cut toward zero at those places), `q rem r` / `q \\text{ rem } r` (N = d q + r, 0 <= r < |d|, for an expression N / d of
integers), `a \\equiv b` (only a = the value is checked), a tuple (componentwise).

    evaluate2(expr) -> Fraction | tuple        or NotRead
    check(expr, value) -> (verdict, mine, detail)   verdict 'agree' | 'differ'; or NotRead
"""
import math
import re
from decimal import Context, Decimal, ROUND_FLOOR, localcontext
from fractions import Fraction

_CTX = Context(prec=60)   # its own context: the caller's decimal context is never changed


class NotRead(Exception):
    """The second evaluator does not read this notation (the reason is the message)."""


NotChecked = NotRead   # the audit's name


# ------------------------------------------------------------------------------------------------------------------- the second evaluator

_DROP = [r'\left', r'\right', r'\bigl', r'\bigr', r'\Bigl', r'\Bigr', r'\big', r'\Big', r'\displaystyle', '$', r'\!', r'\;', r'\:', r'\ ']
_OPS = {r'\times': '*', r'\cdot': '*', r'\ast': '*', '×': '*', '·': '*', '⋅': '*', '∙': '*', r'\div': '/', '÷': '/', '−': '-', '–': '-'}


def _normalise(s):
    s = s.strip()
    s = re.sub(r'(?<=\d)\\,(?=\d{3}(?!\d))', '', s)        # 1\,000
    s = re.sub(r'(?<=\d)\{,\}(?=\d{3}(?!\d))', '', s)       # 1{,}000
    s = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', s)           # 1,000 (a tuple writes `, ` with a space)
    for d in _DROP:
        s = s.replace(d, '')
    s = s.replace(r'\,', ' ')
    for k, v in _OPS.items():
        s = s.replace(k, v)
    s = s.replace('**', '^')
    return s


_TOK = re.compile(r'\s*(?:(?P<num>\d+(?:\.\d+)?|\.\d+)|(?P<frac>\\[dt]?frac)|(?P<sqrt>\\sqrt(?!\s*\[))|(?P<pi>\\pi(?![A-Za-z]))'
                  r'|(?P<op>[-+*/^(){}\[\]|,!])|(?P<other>\\[A-Za-z]+|.))')


def _tokens(s):
    out = []
    for m in _TOK.finditer(s):
        if m.group('num'):
            out.append(('num', Fraction(m.group('num'))))
        elif m.group('frac'):
            out.append(('frac', None))
        elif m.group('sqrt'):
            out.append(('sqrt', None))
        elif m.group('pi'):
            out.append(('pi', None))
        elif m.group('op'):
            out.append(('op', m.group('op')))
        elif m.group('other') and not m.group('other').isspace():
            o = m.group('other')
            reason = {r'\sqrt': 'root', r'\pi': 'pi', r'\pm': 'plus-minus', r'\equiv': 'congruence', '!': 'factorial', '%': 'percent',
                      '=': 'an = inside'}.get(o)
            if reason is None:
                reason = 'a letter or function' if re.match(r'\\?[A-Za-z]', o) else f'symbol {o!r}'
            raise NotRead(reason)
    return out


class _P:
    """expr := term (('+'|'-') term)*;  term := unary (('*'|'/') unary)*  strictly left to right;  unary := ('-'|'+') unary | power;
    power := atom ('^' unary)?  (right to left);  atom := number | ( expr ) | { expr } | [ expr ] | \\frac{expr}{expr} | |expr|.
    An atom directly after an atom (no sign between) is an implicit product: not checked."""

    def __init__(self, toks):
        self.t, self.i, self.abs_depth = toks, 0, 0

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else (None, None)

    def take(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def expect(self, v):
        if self.peek() != ('op', v):
            raise NotRead('unbalanced')
        self.i += 1

    def expr(self):
        node = self.term()
        while self.peek()[0] == 'op' and self.peek()[1] in '+-':
            op = self.take()[1]
            node = (op, node, self.term())
        return node

    def term(self):
        node = self.unary()
        divided = False
        while True:
            k, v = self.peek()
            if k == 'op' and v in '*/':
                self.take()
                divided = divided or v == '/'
                node = (v, node, self.unary())
                continue
            if k in ('num', 'frac', 'sqrt', 'pi') or (k == 'op' and v in '({[') or (k == 'op' and v == '|' and not self.abs_depth):
                # a product with no sign: one reading only while no division stands before it in the term (`-572(172370)`,
                # `(-8)(-9)`, `3! 1!`); after one (`6/2(1+2)`) two readings, not checked. Two bare numbers side by side: not checked
                if divided:
                    raise NotRead('implicit product after a division')
                prev = self.t[self.i - 1]
                if k == 'num' and prev[0] == 'num':
                    raise NotRead('two numbers side by side')
                node = ('*', node, self.unary())
                continue
            return node

    def unary(self):
        if self.peek()[0] == 'op' and self.peek()[1] in '+-':
            op = self.take()[1]
            inner = self.unary()
            return ('neg', inner) if op == '-' else inner
        return self.power()

    def power(self):
        base = self.atom()
        while self.peek() == ('op', '!'):
            self.take()
            base = ('!', base)
        if self.peek() == ('op', '^'):
            self.take()
            if self.peek() == ('op', '{'):
                self.take()
                e = self.expr()
                self.expect('}')
            else:
                e = self.unary()
            if self.peek() == ('op', '!') or self.t[self.i - 1] == ('op', '!'):   # `2^3!`, `2^{3}!`: 2^(3!) or (2^3)!
                raise NotRead('a factorial after a power')
            return ('^', base, e)
        return base

    def atom(self):
        k, v = self.peek()
        if k == 'num':
            self.take()
            return ('n', v)
        if k == 'frac':
            self.take()
            self.expect('{')
            a = self.expr()
            self.expect('}')
            self.expect('{')
            b = self.expr()
            self.expect('}')
            return ('/', a, b)
        if k == 'op' and v in '({[':
            self.take()
            a = self.expr()
            if self.peek() == ('op', ','):
                items = [a]
                while self.peek() == ('op', ','):
                    self.take()
                    items.append(self.expr())
                self.expect({'(': ')', '{': '}', '[': ']'}[v])
                return ('tuple', items)
            self.expect({'(': ')', '{': '}', '[': ']'}[v])
            return a
        if k == 'pi':
            self.take()
            return ('pi',)
        if k == 'sqrt':
            self.take()
            self.expect('{')
            a = self.expr()
            self.expect('}')
            return ('sqrt', a)
        if k == 'op' and v == '|':
            self.take()
            self.abs_depth += 1
            a = self.expr()
            self.abs_depth -= 1
            self.expect('|')
            return ('abs', a)
        raise NotRead('unread form')


class Irrational(Exception):
    """A root that is not rational, or pi: the value is checked numerically to 60 digits instead (_evn)."""


def _ev(n):
    k = n[0]
    if k == 'n':
        return n[1]
    if k == 'pi':
        raise Irrational
    if k == 'sqrt':
        a = _ev(n[1])
        if isinstance(a, tuple) or a < 0:
            raise NotRead('root of a negative or a tuple')
        p, q = math.isqrt(a.numerator), math.isqrt(a.denominator)
        if p * p != a.numerator or q * q != a.denominator:
            raise Irrational
        return Fraction(p, q)
    if k == '!':
        a = _ev(n[1])
        if isinstance(a, tuple) or a.denominator != 1 or not 0 <= a <= 200:
            raise NotRead('factorial of a non-integer or a large one')
        return Fraction(math.factorial(int(a)))
    if k == 'neg':
        return -_ev(n[1])
    if k == 'abs':
        return abs(_ev(n[1]))
    if k == 'tuple':
        return tuple(_ev(x) for x in n[1])
    a, b = _ev(n[1]), _ev(n[2])
    if isinstance(a, tuple) or isinstance(b, tuple):
        raise NotRead('tuple in arithmetic')
    if k == '+':
        return a + b
    if k == '-':
        return a - b
    if k == '*':
        return a * b
    if k == '/':
        if b == 0:
            raise NotRead('division by zero')
        return a / b
    if k == '^':
        if b.denominator != 1 or abs(b) > 256:
            raise NotRead('a power that is not a small integer one')
        if a == 0 and b <= 0:
            raise NotRead('0 to a power <= 0')
        return a ** int(b)
    raise NotRead('node ' + k)


_PI = Decimal('3.14159265358979323846264338327950288419716939937510582097494459230781640628620899862803482534211706798')


def _evn(n):
    """The same tree in 60-digit decimals (roots, pi)."""
    k = n[0]
    if k == 'n':
        return Decimal(n[1].numerator) / Decimal(n[1].denominator)
    if k == 'pi':
        return +_PI
    if k == 'sqrt':
        a = _evn(n[1])
        if a < 0:
            raise NotRead('root of a negative')
        return a.sqrt()
    if k == '!':
        return Decimal(_ev(n))
    if k == 'neg':
        return -_evn(n[1])
    if k == 'abs':
        return abs(_evn(n[1]))
    if k == 'tuple':
        return tuple(_evn(x) for x in n[1])
    a, b = _evn(n[1]), _evn(n[2])
    if isinstance(a, tuple) or isinstance(b, tuple):
        raise NotRead('tuple in arithmetic')
    if k == '+':
        return a + b
    if k == '-':
        return a - b
    if k == '*':
        return a * b
    if k == '/':
        if b == 0:
            raise NotRead('division by zero')
        return a / b
    if k == '^':
        if b != b.to_integral_value() or abs(b) > 256:
            raise NotRead('a power that is not a small integer one')
        return a ** int(b)
    raise NotRead('node ' + k)


def _close(a, b):
    if isinstance(a, tuple) or isinstance(b, tuple):
        return isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    return abs(a - b) <= Decimal('1e-40') * max(Decimal(1), abs(a), abs(b))


def parse(expr):
    toks = _tokens(_normalise(expr))
    if not toks:
        raise NotRead('empty')
    p = _P(toks)
    node = p.expr()
    if p.i != len(p.t):
        raise NotRead('text left over')
    return node


def evaluate2(expr):
    return _ev(parse(expr))


# ------------------------------------------------------------------------------------------------------------------- the recorded value

_REM = re.compile(r'^\s*(-?\d+)\s*(?:\\text\{\s*rem\s*\}|rem)\s*(-?\d+)\s*$')
_CUT = re.compile(r'^\s*(-?)(\d+)\.(\d+)\s*(?:\.\.\.|\\ldots|\\dots|…)\s*$')


def check(expr, value):
    """('agree' | 'differ', mine, detail) or raise NotRead. `\\pm` on either side: both signs, each must agree."""
    with localcontext(_CTX):
        return _check_pm(expr, value)


def _check_pm(expr, value):
    if r'\pm' in expr or r'\pm' in value:
        outs = [_check(expr.replace(r'\pm', s), value.replace(r'\pm', s)) for s in '+-']
        verdict = 'agree' if all(o[0] == 'agree' for o in outs) else 'differ'
        return verdict, ' / '.join(o[1] for o in outs), 'plus-minus, both signs'
    return _check(expr, value)


def _check(expr, value):
    try:
        return _check_exact(expr, value)
    except Irrational:
        pass
    x, mine = _evn(parse(expr)), None
    m = _CUT.match(value)
    if m:
        places = len(m.group(3))
        cut = int((abs(x) * 10 ** places).to_integral_value(rounding=ROUND_FLOOR))
        whole, frac = divmod(cut, 10 ** places)
        mine = f"{'-' if x < 0 else ''}{whole}.{frac:0{places}d}..."
        return ('agree' if mine == value.strip().replace('\\ldots', '...') else 'differ'), mine, 'numeric (60 digits)'
    got = _evn(parse(value.split(r'\equiv')[0]))
    return ('agree' if _close(got, x) else 'differ'), str(x)[:30], 'numeric (60 digits)'


def _check_exact(expr, value):
    m = _REM.match(value)
    if m:
        node = parse(expr)
        if node[0] != '/':
            raise NotRead('rem value for an expression that is not N / d')
        N, d = _ev(node[1]), _ev(node[2])
        if N.denominator != 1 or d.denominator != 1 or d == 0:
            raise NotRead('rem value for a non-integer quotient')
        q, r = int(m.group(1)), int(m.group(2))
        ok = N == d * q + r and 0 <= r < abs(d)
        rq = N // d if d > 0 else -((-N) // d)
        rr = N - d * rq
        if rr < 0:
            rq, rr = rq + (1 if d < 0 else -1), N - d * (rq + (1 if d < 0 else -1))
        return ('agree' if ok else 'differ'), f'{rq} rem {rr}', ''
    x = evaluate2(expr)
    m = _CUT.match(value)
    if m:
        if isinstance(x, tuple):
            raise NotRead('tuple')
        places = len(m.group(3))
        t = abs(x) * 10 ** places
        cut = t.numerator // t.denominator
        whole, frac = divmod(cut, 10 ** places)
        mine = f"{'-' if x < 0 else ''}{whole}.{frac:0{places}d}..."
        written = Fraction(int(m.group(2) + m.group(3)), 10 ** places) * (-1 if m.group(1) else 1)
        ok = written == (-1 if x < 0 else 1) * Fraction(cut, 10 ** places) and abs(x) * 10 ** places != cut
        return ('agree' if ok else 'differ'), mine, ''
    if r'\equiv' in value:
        left = value.split(r'\equiv')[0]
        got = evaluate2(left)
        return ('agree' if got == x else 'differ'), str(x), 'left side of the congruence only'
    got = evaluate2(value)
    return ('agree' if got == x else 'differ'), _show(x), ''


def _show(x):
    if isinstance(x, tuple):
        return '(' + ', '.join(_show(y) for y in x) + ')'
    return str(x)
