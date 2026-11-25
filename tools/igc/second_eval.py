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


_GROUPED = re.compile(r'(?<![\d.])\d+(?:(?:\\,|\{,\}|,)\d{3}(?!\d))+')


def _normalise(s):
    s = s.strip()
    # 1,000  1\,000  1{,}000: a group separator only in a whole part (a tuple writes `, ` with a space); after a decimal point
    # (`0.51,234`) a comma separates two numbers, never digits of one
    s = _GROUPED.sub(lambda m: re.sub(r'\\,|\{,\}|,', '', m.group(0)), s)
    for d in _DROP:
        s = s.replace(d, '')
    s = s.replace(r'\,', ' ')
    for k, v in _OPS.items():
        s = s.replace(k, v)
    s = s.replace('**', '^')
    return s


_TOK = re.compile(r'\s*(?:(?P<num>\d+(?:\.\d+)?|\.\d+)|(?P<frac>\\[dt]?frac)|(?P<sqrt>\\sqrt(?!\s*\[))|(?P<pi>\\pi(?![A-Za-z]))'
                  r'|(?P<deg>\^\s*\{\s*\\circ\s*\}|\^\s*\\circ(?![A-Za-z])|°)'
                  r'|(?P<fn>\\[dt]?binom(?![A-Za-z])|\\(?:gcd|lcm|sin|cos|tan|cot)(?![A-Za-z])|\\operatorname\s*\{\s*(?:gcd|lcm)\s*\}'
                  r'|(?<![A-Za-z\\])(?:gcd|lcm|sin|cos|tan|cot)(?![A-Za-z])|(?<![A-Za-z\\])[CP](?=\s*\())'
                  r'|(?P<mod>\\pmod(?![A-Za-z])|\\bmod(?![A-Za-z])|\\mod(?![A-Za-z])|(?<![A-Za-z\\])mod(?![A-Za-z]))'
                  r'|(?P<op>[-+*/^(){}\[\]|,!])|(?P<other>\\[A-Za-z]+|.))')


def _fn_name(t):
    """`\\binom` / `\\dbinom` -> binom, `\\operatorname{lcm}` -> lcm, `\\sin` / `sin` -> sin, `C` / `P` as written."""
    m = re.search(r'binom|gcd|lcm|sin|cos|tan|cot', t)
    return 'binom' if m and m.group(0) == 'binom' else m.group(0) if m else t


def _tokens(s):
    out = []
    for m in _TOK.finditer(s):
        if m.group('num'):
            out.append(('num', Fraction(m.group('num'))))
        elif m.group('deg'):
            out.append(('deg', None))
        elif m.group('fn'):
            out.append(('fn', _fn_name(m.group('fn'))))
        elif m.group('mod'):
            out.append(('mod', 'pmod' if m.group('mod') == r'\pmod' else 'mod'))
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


def _integer_fraction(toks):
    """The tokens of `\\frac{p}{q}` with p and q whole numbers written as digits."""
    if len(toks) != 7 or toks[0][0] != 'frac' or [t[1] for t in (toks[1], toks[3], toks[4], toks[6])] != ['{', '}', '{', '}']:
        return False
    return all(t[0] == 'num' and t[1].denominator == 1 for t in (toks[2], toks[5]))


class _P:
    """expr := term (('+'|'-') term)*;  term := unary (('*'|'/') unary)*  strictly left to right;  unary := ('-'|'+') unary | power;
    power := atom ('^' unary)?  (right to left);  atom := number | ( expr ) | { expr } | [ expr ] | \\frac{expr}{expr} | |expr|.
    An atom directly after an atom (no sign between) is an implicit product: not checked."""

    def __init__(self, toks):
        self.t, self.i, self.abs_depth, self.trig_depth = toks, 0, 0, 0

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
            if k in ('num', 'frac', 'sqrt', 'pi', 'fn') or (k == 'op' and v in '({[') or (k == 'op' and v == '|' and not self.abs_depth):
                # a product with no sign: one reading only while no division stands before it in the term (`-572(172370)`,
                # `(-8)(-9)`, `3! 1!`); after one (`6/2(1+2)`) two readings, not checked. Two bare numbers side by side: not checked
                if divided:
                    raise NotRead('implicit product after a division')
                prev = self.t[self.i - 1]
                if k == 'num' and prev[0] == 'num':
                    raise NotRead('two numbers side by side')
                if k == 'frac' and prev[0] == 'num' and prev[1].denominator == 1 and _integer_fraction(self.t[self.i:self.i + 7]):
                    # `2\frac{1}{2}`: a mixed number (5/2) or a product (1); `2 \frac{\sqrt{3}}{2}` is no mixed number
                    raise NotRead('a number before a fraction')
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
            if self.peek() == ('op', '!'):   # `3!!`: a double factorial (3) or a factorial of a factorial (720)
                raise NotRead('a double factorial')
            base = ('!', base)
        if self.peek()[0] == 'deg':   # `30^\\circ`, `30°`: inside a trig function's argument an angle in degrees; elsewhere a unit
            self.take()                # the value is spelled without (`-160.53^\\circ + 180^\\circ = 19.47`)
            if self.trig_depth:
                base = ('deg', base)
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
            at = self.i
            a = self.expr()
            if v == '(' and self.i - at == 7 and self.t[at][0] == 'frac' and a[1][0] == 'n' and a[2][0] == 'n':
                p_, q_ = a[1][1], a[2][1]   # `\left(rac{3}{5}
                p_, q_ = a[1][1], a[2][1]   # a bracketed fraction (left-paren frac 3 5 right-paren): the fraction or the Legendre / Jacobi symbol (q odd >= 3)
                if p_.denominator == 1 and q_.denominator == 1 and q_ >= 3 and q_ % 2 == 1:
                    raise NotRead('a bracketed fraction or a Legendre symbol')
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
            if self.peek() == ('op', '('):   # `\pi(20)`: pi times 20 or the prime-counting function
                raise NotRead('pi before a bracket')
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
        if k == 'fn':
            return self.call()
        raise NotRead('unread form')

    def call(self):
        """`\\binom{n}{k}`; `C(n, k)`, `P(n, k)`, `\\gcd(a, b, ...)`, `\\operatorname{lcm}(a, b)`; `\\sin`, `\\cos`, `\\tan` of a bracket or
        of a bare number (an angle in radians unless it carries a degree sign). A power right after a function (`\\sin^2 x`,
        `\\sin(x)^2`) or a bare argument followed by more than a sign or the end (`\\sin 30 \\times 2`) has two readings: not read."""
        name = self.take()[1]
        if name == 'binom':
            self.expect('{')
            a = self.expr()
            self.expect('}')
            self.expect('{')
            b = self.expr()
            self.expect('}')
            return ('binom', a, b)
        if name in ('C', 'P', 'gcd', 'lcm'):
            if self.peek() != ('op', '('):
                raise NotRead('a function with no bracket')
            self.take()
            args = [self.expr()]
            while self.peek() == ('op', ','):
                self.take()
                args.append(self.expr())
            self.expect(')')
            if name in ('C', 'P') and len(args) != 2 or len(args) < 2:
                raise NotRead('a function with the wrong number of arguments')
            return (name, args)
        if self.peek() == ('op', '^'):
            raise NotRead('a power on a function')
        bracket = self.peek()[0] == 'op' and self.peek()[1] in '({['
        self.trig_depth += 1
        arg = self.power()
        self.trig_depth -= 1
        if bracket:
            if arg[0] == '^':
                raise NotRead('a power after a function')
        else:
            nk, nv = self.peek()
            if not (nk is None or nk == 'op' and nv in ')}],+-'):
                raise NotRead('the extent of a function argument')
        return ('trig', name, arg)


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
    if k in ('deg', 'trig'):
        raise Irrational
    if k in ('C', 'P', 'gcd', 'lcm'):
        args = [_int(_ev(x)) for x in n[1]]
        if k in ('gcd', 'lcm'):
            return Fraction((math.gcd if k == 'gcd' else math.lcm)(*args))
        a, b = args
        if a < 0 or b < 0 or a > 10000:
            raise NotRead('a count of a negative or a large set')
        return Fraction(math.comb(a, b) if k == 'C' else math.perm(a, b))
    if k == 'binom':
        a, b = _int(_ev(n[1])), _int(_ev(n[2]))
        if a < 0 or a > 10000:
            raise NotRead('a binomial of a negative or a large n')
        return Fraction(math.comb(a, b) if b >= 0 else 0)
    if k == 'mod':
        a, m = _ev(n[1]), _ev(n[2])
        if isinstance(a, tuple) or isinstance(m, tuple) or a.denominator != 1 or m.denominator != 1 or m <= 0:
            raise NotRead('a residue of a non-integer or a modulus <= 0')
        return a % m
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


def _int(x):
    if isinstance(x, tuple) or x.denominator != 1:
        raise NotRead('a function of a non-integer')
    return int(x)


def _dec(x):
    return Decimal(x.numerator) / Decimal(x.denominator)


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
    if k in ('!', 'C', 'P', 'gcd', 'lcm', 'binom', 'mod'):
        try:
            return _dec(_ev(n))
        except Irrational:
            raise NotRead('a function of an irrational value') from None
    if k == 'deg':
        return _evn(n[1]) * _PI / 180
    if k == 'trig':
        return _trig(n[1], _evn(n[2]))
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


def _trig(name, x):
    """sin, cos, tan, cot of x (radians) by their series after reducing x by 2 pi, with 20 guard digits."""
    if isinstance(x, tuple) or abs(x) > 10 ** 6:
        raise NotRead('a trig function of a tuple or a large angle')
    with localcontext() as c:
        c.prec += 20
        two_pi = 2 * _PI
        x = x % two_pi
        sin = term = x
        cos, cterm = Decimal(1), Decimal(1)
        eps = Decimal(10) ** -(c.prec + 2)
        i = 1
        while abs(term) > eps or abs(cterm) > eps:
            term = -term * x * x / ((2 * i) * (2 * i + 1))
            cterm = -cterm * x * x / ((2 * i - 1) * (2 * i))
            sin += term
            cos += cterm
            i += 1
        if name == 'sin':
            out = sin
        elif name == 'cos':
            out = cos
        else:
            top, bottom = (sin, cos) if name == 'tan' else (cos, sin)
            if abs(bottom) < Decimal(10) ** -40:
                raise NotRead(name + ' at a pole')
            out = top / bottom
    return +out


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
    if p.peek()[0] == 'mod':
        node = _mod(p, node)
    if p.i != len(p.t):
        raise NotRead('text left over')
    return node


def _mod(p, left):
    """`X \\pmod{m}`: the residue of all of X (the modulus of a congruence). `a mod m`, `a \\bmod m`: one reading only when a and m
    are each one unit (a number, a power of numbers, a bracket); `a + b mod m` is (a + b) mod m or a + (b mod m), not read."""
    start = 0
    how = p.take()[1]
    if how == 'pmod':
        if p.peek() == ('op', '{') or p.peek() == ('op', '('):
            close = '}' if p.take()[1] == '{' else ')'
            m = p.expr()
            p.expect(close)
        else:
            m = p.power()
        return ('mod', left, m)
    if not _one_unit(p.t[start:p.i - 1]):
        raise NotRead('mod precedence')
    at = p.i
    m = p.unary()
    if p.i != len(p.t) or not _one_unit(p.t[at:p.i]):
        raise NotRead('mod precedence')
    return ('mod', left, m)


def _one_unit(toks):
    """One number, a power of numbers (`2^{10}`), or one bracket that closes at the end."""
    if not toks:
        return False
    if all(k == 'num' or (k == 'op' and v in '^{}') for k, v in toks):
        return toks[0][0] == 'num'
    if toks[0] == ('op', '(') and toks[-1] == ('op', ')'):
        depth = 0
        for j, (k, v) in enumerate(toks):
            depth += (k, v) == ('op', '(')
            depth -= (k, v) == ('op', ')')
            if depth == 0 and j != len(toks) - 1:
                return False
        return True
    return False


def evaluate2(expr):
    return _ev(parse(expr))


# ------------------------------------------------------------------------------------------------------------------- the recorded value

_REM = re.compile(r'^\s*(-?\d+)\s*(?:\\text\{\s*rem\s*\}|rem)\s*(-?\d+)\s*$')
_CUT = re.compile(r'^\s*(-?)(\d+)\.(\d+)\s*(?:\.\.\.|\\ldots|\\dots|…)\s*$')


_PM = re.compile(r'\\pm(?![A-Za-z])')


def check(expr, value):
    """('agree' | 'differ', mine, detail) or raise NotRead. `\\pm` on either side: both signs, each must agree."""
    with localcontext(_CTX):
        return _check_pm(expr, value)


def _check_pm(expr, value):
    if _PM.search(expr) or _PM.search(value):   # `\\pm`, not the start of `\\pmod`
        outs = [_check(_PM.sub(s, expr), _PM.sub(s, value)) for s in '+-']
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


def check_approx(expr, value, digits=10):
    """An approximation put after `\\approx`: agree when |x - value| is at most half a unit in the `digits`-th significant place of x
    (the value is then x rounded to `digits` places, or closer), with x the expression's value (exact, or 60 digits)."""
    with localcontext(_CTX):
        node = parse(expr)
        try:
            x = _dec(_ev(node))
        except Irrational:
            x = _evn(node)
        if isinstance(x, tuple):
            raise NotRead('tuple')
        v = _evn(parse(value))
        if x == 0:
            return ('agree' if v == 0 else 'differ'), '0', 'approximation'
        half = Decimal(5) * Decimal(10) ** (x.adjusted() - digits)
        return ('agree' if abs(x - v) <= half else 'differ'), str(x)[:30], 'approximation'


_FACT_PRIME = re.compile(r'^\s*(\d+)\s+is\s+(?:a\s+)?prime\s*$')


def check_equation(text):
    """A line software writes as a fact or a corrected step (`$391 = 17 \\times 23$`, `$\\gcd(12, 18) = 6$`, `$97$ is prime`, a unit
    of a closed equation `N \\div d = q \\text{ rem } r`), clauses split at `;`: agree when every clause is true by this evaluator. An
    equation's right side is read as a value (`q rem r`, a cut decimal); every side before it must have the same value."""
    s = text.replace('$', '').strip().rstrip('.').strip()
    outs = []
    for clause in [c for c in s.split(';') if c.strip()]:
        clause = clause.strip().rstrip('.').strip()
        m = _FACT_PRIME.match(clause)
        if m:
            n = int(m.group(1))
            if n > 10 ** 12:
                raise NotRead('a primality claim past the trial-division bound')
            prime = n > 1 and all(n % p for p in range(2, math.isqrt(n) + 1))
            outs.append(('agree' if prime else 'differ', f'{n} prime {prime}', 'primality'))
            continue
        sides = [x for x in re.split(r'(?<![<>!\\])=', clause)]
        if len(sides) < 2 or any(not x.strip() for x in sides):
            raise NotRead('not an equation')
        for left in sides[:-1]:
            outs.append(check(left, sides[-1]))
    verdict = 'agree' if all(o[0] == 'agree' for o in outs) else 'differ'
    return verdict, ' / '.join(o[1] for o in outs), 'equation'


# ------------------------------------------------------------------------------------------------------------------- the question itself
# (R5, the review of 2026-11-26): a value software writes as a question's answer is confirmed against the question's own text, read
# here by this module's own path, not against the expression another reader took from it. What the two share after this: the question's
# text and the value's text; nothing of question_read (its lines, its patterns, its LaTeX conversion) or candidate_check is used.
# The grammar read here is narrow on purpose: one line of request around one expression (in `$...$`, or plain), the infix words
# `divided by`, `times`, `multiplied by`, `plus`, `minus`, and `Divide a by b`; anything else is not read, so the write is refused.

_Q_FORMAT = re.compile(r'(?i)^(?:please reason step by step,? and )?(?:give|put) (?:the|your) final answer(?: as a single number)?'
                       r' (?:in|within) \\boxed\{\}(?: at the end)?\.?$')
_Q_LEAD = re.compile(r"(?i)^(?:what is|what's|calculate|compute|evaluate|work out|find|determine|give)(?:\s+the\s+value\s+of)?\b\s*")
_Q_DIVIDE = re.compile(r'(?i)^divide\s+(\S+)\s+by\s+(\S+)$')
_Q_INFIX = ((re.compile(r'(?i)\s+divided\s+by\s+'), '/'), (re.compile(r'(?i)\s+(?:times|multiplied\s+by)\s+'), '*'),
            (re.compile(r'(?i)\s+plus\s+'), '+'), (re.compile(r'(?i)\s+minus\s+'), '-'))
_Q_MIXED = re.compile(r'\d\s*\\[dt]?frac(?![A-Za-z])')
_Q_NEG_FRAC_POW = re.compile(r'(?:^|[-+*/^(=]|\\times|\\cdot|\\div)\s*-\s*\\[dt]?frac\s*\{[^{}]*\}\s*\{[^{}]*\}\s*\^')
# the plain expression: one run of digits, signs, brackets, points and commas (a comma is judged below)
_Q_SPAN = re.compile(r'[-+*/^()\d.,\s]*\d[-+*/^()\d.,\s]*')
# the words a request for a value may hold around its expression (this module's own list, from English request grammar)
_Q_WORDS = frozenset(('what', 'is', "what's", 'calculate', 'compute', 'evaluate', 'work', 'out', 'find', 'determine', 'give', 'the',
                      'value', 'of', 'can', 'could', 'would', 'you', 'please', 'for', 'me', 'us', 'do', 'get', 'when', 'i', 'we',
                      'tell', 'result', 'simplify', 'to', 'equal', 'equals', 'does'))
_Q_KNOWN = re.compile(r'\\(?:[dt]?frac|times|cdot|div|sqrt|left|right)(?![A-Za-z])|(?<![A-Za-z])sqrt(?![A-Za-z])')


def read_question(question):
    """The expression a question asks the value of, read by this module's own path, or raise NotRead (see above)."""
    lines = [ln.strip() for ln in str(question or '').strip().split('\n') if ln.strip()]
    if not lines:
        raise NotRead('no question')
    if any(not _Q_FORMAT.match(ln) for ln in lines[1:]):
        raise NotRead('a line after the question that is not the answer-format line')
    s = re.sub(r'\s+', ' ', lines[0]).strip()
    segs = re.findall(r'(?<!\\)\$([^$]+)\$', s)
    if segs:
        if len(segs) != 1:
            raise NotRead('more than one formula in the question')
        expr, outside = segs[0], re.sub(r'(?<!\\)\$[^$]+\$', ' ', s)
    else:
        body = re.sub(r'[\s?.!:]+$', '', s)
        m = _Q_DIVIDE.match(_Q_LEAD.sub('', body).strip())
        if m:
            body = f'({m.group(1)})/({m.group(2)})'
        for pat, op in _Q_INFIX:
            body = pat.sub(op, body)
        spans = [x for x in _Q_SPAN.finditer(body) if re.search(r'\d', x.group())]
        if len(spans) != 1:
            raise NotRead('not one expression in the question')
        expr = spans[0].group().strip().rstrip('.,').strip()
        outside = body[:spans[0].start()] + ' ' + body[spans[0].end():]
    words = re.findall(r"[A-Za-z']+", outside)
    if any(w.lower() not in _Q_WORDS for w in words) or re.sub(r"[A-Za-z'\s?.!:,=]", '', outside):
        raise NotRead('words around the expression that are not a request')
    expr = re.sub(r'\s*=\s*\?*\s*$', '', expr.strip()).strip()
    if not expr:
        raise NotRead('no expression')
    if _Q_MIXED.search(expr) or _Q_NEG_FRAC_POW.search(expr):
        raise NotRead('two readings: a digit before a fraction, or a minus before a fraction raised to a power')
    if re.search(r'[A-Za-z]', _Q_KNOWN.sub(' ', expr)):
        raise NotRead('a word or a letter left in the expression')
    plain = re.sub(r'(?<![\d.])\d{1,3}(?:,\d{3})+(?![\d.])', '', expr)   # a comma only in valid three-digit groups
    if ',' in plain:
        raise NotRead('a comma that is not a group of three digits (a decimal comma, or a list)')
    if not re.search(r'[-+*/^]|\\(?:[dt]?frac|times|cdot|div|sqrt)|sqrt', expr.lstrip(' -')):
        raise NotRead('no operation: not a computation')
    return expr


def confirm_question(question, value):
    """confirm() of a value against the question's own text read by read_question: ('agree' | 'differ' | 'not read', detail)."""
    try:
        expr = read_question(question)
    except NotRead as why:
        return 'not read', 'question: ' + str(why)
    return confirm(expr, value)


_Q_EQ_LETTER = re.compile(r'(?<![\\A-Za-z])([A-Za-z])(?![A-Za-z])')


def confirm_question_equations(question, value):
    """For a question that states its conditions as equations in one unknown in `$...$` (and a candidate value): every formula of the
    question that holds `=` is read here, the candidate put in place of its one letter (as `(value)`, a product sign before it when it
    follows a digit, a letter or a bracket), and checked by check_equation. ('agree' | 'differ' | 'not read', detail). A formula with
    another relation, two letters, a function name, or an equation the evaluator does not read: not read (the write is refused)."""
    try:
        segs = [x for x in re.findall(r'(?<!\\)\$+([^$]+)\$+', str(question or '')) if '=' in x]
        if not segs:
            raise NotRead('no equation in the question')
        letters = set()
        for seg in segs:
            if re.search(r'<|>|\\le|\\ge|\\ne|\\neq|≤|≥|≠', seg):
                raise NotRead('a relation other than `=`')
            core = re.sub(r'\\[A-Za-z]+', ' ', seg)
            letters |= set(_Q_EQ_LETTER.findall(core))
            if re.search(r'[A-Za-z]{2,}', core):
                raise NotRead('a word or a function name in an equation')
        if len(letters) != 1:
            raise NotRead('not one unknown')
        var = letters.pop()
        outs = []
        for seg in segs:
            def put(m):
                before = seg[:m.start()].rstrip()[-1:]
                return ('*' if before and (before.isalnum() or before in ')}') else '') + f'({value})'
            text = re.sub(r'(?<![\\A-Za-z])' + re.escape(var) + r'(?![A-Za-z])', put, seg)
            with localcontext(_CTX):
                outs.append(check_equation(text))
    except NotRead as why:
        return 'not read', str(why)
    except (ArithmeticError, RecursionError, ValueError, TypeError, IndexError) as why:
        return 'not read', type(why).__name__
    return ('agree' if all(o[0] == 'agree' for o in outs) else 'differ'), ' / '.join(o[1] for o in outs)


# ------------------------------------------------------------------------------------------------------------------- the guard (I9)

POLICIES = ('lenient', 'strict')


def confirm(expr, value, how='value'):
    """('agree' | 'differ' | 'not read', detail) for a value software is about to put or steer. how: 'value' (the value of expr, as a
    put spells it), 'approx' (the value after `\\approx`, to 10 significant digits), 'equation' (expr is a whole line that must be
    true; value unused). A notation outside this evaluator, or a crash in it, is 'not read', never a verdict."""
    try:
        if how == 'approx':
            got = check_approx(expr, value)
        elif how == 'equation':
            with localcontext(_CTX):
                got = check_equation(expr)
        else:
            got = check(expr, value)
    except NotRead as why:
        return 'not read', str(why)
    except (ArithmeticError, RecursionError, ValueError, TypeError, IndexError) as why:
        return 'not read', type(why).__name__
    return got[0], got[1]


def passes(verdict, policy):
    """lenient: refuse only a real disagreement; strict: use only a value the second evaluator read and agreed with."""
    return verdict == 'agree' or (verdict == 'not read' and policy != 'strict')


def guard(rollout, mechanism, expr, value, how='value'):
    """--two-evaluators: True when the value may be put. Off (arm.two_evaluators None or False): True, and nothing is read or counted.
    On: the verdict is counted under `mechanism` (Rollout.count, D5) and a refusal is also recorded as an event `two evaluators
    refused` (its keys are not `expr` / `value`, so value audits that read stored puts do not count it as one)."""
    policy = getattr(rollout.arm, 'two_evaluators', None)
    if not policy:
        return True
    verdict, detail = confirm(expr, value, how)
    ok = passes(verdict, policy)
    if verdict == 'agree':
        rollout.count(mechanism, 'two evaluators: agree')
    elif ok:
        rollout.count(mechanism, 'two evaluators: not read, passed (lenient)')
    else:
        rollout.count(mechanism, 'declined: two evaluators differ' if verdict == 'differ'
                      else 'declined: second evaluator does not read it (strict)')
        events = getattr(rollout, 'events', None)
        if events is not None:
            out = getattr(rollout, 'out', ())
            events.append(dict(kind='two evaluators refused', by=mechanism, at=len(out), policy=policy, verdict=verdict,
                               read=str(expr)[:200], refused=str(value)[:200], second=str(detail)[:200]))
    return ok
