"""second_eval.py: the second evaluator, written apart from tools.igc.mathexpr and tools.igc.exactexpr (master plan C7, I9).

It shares no parsing or evaluation code with them (it imports neither); only the number types of the standard library (Fraction, Decimal).
It reads a small grammar and follows the standard precedence strictly: `^` binds tightest (right to left), then unary sign, then `*` and
`/` strictly left to right (`a / b \\times 10^k` is (a/b) x 10^k), then `+` and `-` left to right. What it cannot read raises NotRead with
the reason, never a guess: an implicit product after a division in its term (`6/2(1+2)`: two readings; `-572(1764)` and `3! 1!` have one
and are read), a factorial after a power, a letter or function it does not know, `%`.

Roots are exact (2026-11-26). A value without pi or a trig function is an element of Q(sqrt 2, sqrt 3, sqrt 5, ...): a rational
combination of square roots of squarefree integers (`Surd`). The square roots of distinct squarefree integers are linearly independent
over Q (Besicovitch 1940), so every value has one such form and two values are equal exactly when their forms are: equality is never
decided by a float. Sums, products, quotients (rationalised, one prime at a time), integer powers, `\\sqrt{}`, `\\sqrt[n]{}`, `sqrt(...)`,
`√`, `∛`, `∜`, `a^{p/q}` are exact; a root is read when its value lies in that field (`\\sqrt[4]{4}` = sqrt 2, `\\sqrt[3]{-8}` = -2, the
real root of an odd index), a nested root when it denests (`\\sqrt{3 + 2\\sqrt{2}}` = 1 + sqrt 2, the result squared back exactly);
anything else (`\\sqrt[3]{2}`, `\\sqrt{2 + \\sqrt{2}}`, a fractional power of a negative, `\\sqrt 12` with no braces) is NotRead. The
order and the cut of such a value (a sign, a cut decimal, an approximation) are decided by rational intervals from integer square roots
(exact bounds, refined until they decide; a value that is not rational is never equal to the rational it is compared with). Pi and the
trig functions are still compared in 60-digit decimals (`_evn`); `\\pm` is checked for both signs.

`mod`: `a mod m` is the least residue in [0, m) for an integer a and an integer m > 0 (Concrete Mathematics, Graham, Knuth, Patashnik,
section 3.4: x mod y = x - y floor(x/y); `-5 mod 3 = 1`). A minus written before the first operand belongs to that operand (the same
source's `-5 mod 3`): `-647 mod 7` = 4. Read only where one reading exists: each operand one unit (a number, a power of numbers, one
bracket; a minus before a number or a bracket); `2 + 3 mod 4`, `7 mod 3 + 1`, `-2^{10} \\bmod 7` (the minus of the power or the power of
the negative, `docs/compute.md` and tools/igc/ambiguity.py), a modulus <= 0 (floor or Euclidean) are NotRead. `X \\pmod{m}` is the residue
of all of X. A congruence `a \\equiv b \\pmod{m}` (`≡`; `\\pmod m`, `(mod m)`, `(\\mod m)`, `(\\text{mod } m)`) holds when m > 0 divides a - b.

The values it compares, as a put spells them: an integer, a/b, a terminating decimal, a decimal cut with `...` (the digits must be the
exact value's cut toward zero at those places), a surd in any of the notations above, `q rem r` / `q \\text{ rem } r` (N = d q + r,
0 <= r < |d|, for an expression N / d of integers), `a \\equiv b` (a = the value; with a modulus written, also a = b mod m; without one
the residue is not checked: the modulus is not in the value), `E \\approx d` (E = the value exactly; d the value rounded to the places d
is written to: within half a unit of its last place), a tuple (componentwise).

    evaluate2(expr) -> Fraction | tuple        or NotRead; Irrational for a value that is not rational
    evaluate_surd(expr) -> Surd | tuple         or NotRead; Irrational for pi or a trig function
    check(expr, value) -> (verdict, mine, detail)   verdict 'agree' | 'differ'; or NotRead
"""
import math
import re
from decimal import Context, Decimal, ROUND_FLOOR, localcontext
from fractions import Fraction

_CTX = Context(prec=60)   # its own context: the caller's decimal context is never changed

# Bounds, each a cost bound fixed when the surd arithmetic was written (2026-11-26), before any stored value was read; past one the value
# is NotRead, never another value, so a bound can only lose reach:
#   MOST_TERMS 64          radicals in one value: 2^6, a product of six two-term sums; the cost of the term-by-term product
#   MOST_RADICAND 10^12    a squarefree radicand: trial division to 10^6 factors any n <= 10^12 completely (a cofactor with no factor
#                          <= 10^6 and below (10^6)^2 is prime: mathematics); 10^6 divisions is the cost bound
#   MOST_INDEX 256         the index of a root, the denominator of a fractional power: as the power bound (|exponent| <= 256) below
#   MOST_DIGITS 4096       decimal digits of the rational intervals that decide a sign or a cut (an integer square root of about
#                          13,600 bits per radical); starts at 32 and doubles
MOST_TERMS = 64
MOST_RADICAND = 10 ** 12
MOST_INDEX = 256
MOST_DIGITS = 4096
_TRIAL = 10 ** 6


class NotRead(Exception):
    """The second evaluator does not read this notation (the reason is the message)."""


NotChecked = NotRead   # the audit's name


class Irrational(Exception):
    """evaluate2: the value is not rational (a root); or the value holds pi or a trig function, which is checked in 60-digit decimals."""


# ------------------------------------------------------------------------------------------------------------------- surds

def _square_split(n):
    """n = s^2 * r with r squarefree, for an integer n >= 1: (s, r). NotRead when a cofactor past the trial bound is not settled."""
    if n == 1:
        return 1, 1
    s, r, p = 1, 1, 2
    while p * p <= n and p <= _TRIAL:
        if n % p == 0:
            e = 0
            while n % p == 0:
                n //= p
                e += 1
            s *= p ** (e // 2)
            if e % 2:
                r *= p
        p += 1 if p == 2 else 2
    if n > 1:
        q = math.isqrt(n)
        if q * q == n:
            s *= q                   # a square cofactor: its root goes out whole, whatever its primes
        elif p * p > n:
            r *= n                   # no factor up to its square root: prime
        else:
            raise NotRead('a radicand too large to factor')
    if r > MOST_RADICAND:
        raise NotRead('a radicand too large to factor')
    return s, r


def _a_prime_of(r):
    """The least prime factor of a squarefree 1 < r <= MOST_RADICAND."""
    p = 2
    while p * p <= r:
        if r % p == 0:
            return p
        p += 1 if p == 2 else 2
    return r


def _iroot(n, k):
    """floor(n^(1/k)) for an integer n >= 0 (Newton's method on integers, no float)."""
    if n < 2:
        return n
    x = 1 << -(-n.bit_length() // k)   # 2^ceil(bits/k) >= the root
    while True:
        y = ((k - 1) * x + n // x ** (k - 1)) // k
        if y >= x:
            return x
        x = y


class Surd:
    """sum of c * sqrt(r) over squarefree integers r >= 1 (r = 1 the rational part), every c a nonzero Fraction: `terms` {r: c}."""
    __slots__ = ('terms',)

    def __init__(self, terms):
        self.terms = {r: c for r, c in terms.items() if c}
        if len(self.terms) > MOST_TERMS:
            raise NotRead('a value with too many radicals')

    @staticmethod
    def of(q):
        return Surd({1: Fraction(q)})

    @staticmethod
    def root_of(q):
        """sqrt(q) for a rational q >= 0: sqrt(a/b) = sqrt(ab)/b, square factors taken out."""
        q = Fraction(q)
        if q < 0:
            raise NotRead('an even root of a negative')
        if q == 0:
            return Surd({})
        s, r = _square_split(q.numerator * q.denominator)
        return Surd({r: Fraction(s, q.denominator)})

    def rational(self):
        if not self.terms:
            return Fraction(0)
        if len(self.terms) == 1 and 1 in self.terms:
            return self.terms[1]
        return None

    def __eq__(self, other):
        if not isinstance(other, Surd):
            return NotImplemented
        return self.terms == other.terms

    __hash__ = None

    def __add__(self, o):
        t = dict(self.terms)
        for r, c in o.terms.items():
            t[r] = t.get(r, 0) + c
        return Surd(t)

    def __neg__(self):
        return Surd({r: -c for r, c in self.terms.items()})

    def __sub__(self, o):
        return self + (-o)

    def __mul__(self, o):
        t = {}
        for r1, c1 in self.terms.items():
            for r2, c2 in o.terms.items():
                g = math.gcd(r1, r2)   # both squarefree: sqrt(r1) sqrt(r2) = g sqrt(r1 r2 / g^2), and r1 r2 / g^2 is squarefree
                r = (r1 // g) * (r2 // g)
                if r > MOST_RADICAND:
                    raise NotRead('a radicand too large to factor')
                t[r] = t.get(r, 0) + c1 * c2 * g
        return Surd(t)

    def flip(self, p):
        """The conjugate that negates sqrt(p) (p prime): the field automorphism sqrt(r) -> -sqrt(r) for p | r, sqrt(r) for the rest."""
        return Surd({r: (-c if r % p == 0 else c) for r, c in self.terms.items()})

    def inverse(self):
        """1/self, rationalised: multiply by the conjugate in one prime at a time until the bottom is rational."""
        if not self.terms:
            raise NotRead('division by zero')
        top, bottom = Surd.of(1), self
        while bottom.rational() is None:
            p = _a_prime_of(max(r for r in bottom.terms if r > 1))
            conj = bottom.flip(p)
            top, bottom = top * conj, bottom * conj
        return top * Surd.of(1 / bottom.rational())

    def __truediv__(self, o):
        q = o.rational()
        if q is not None:
            if q == 0:
                raise NotRead('division by zero')
            return Surd({r: c / q for r, c in self.terms.items()})
        return self * o.inverse()

    def power(self, n):
        if n < 0:
            return self.inverse().power(-n)
        out, base = Surd.of(1), self
        while n:
            if n & 1:
                out = out * base
            n >>= 1
            if n:
                base = base * base
        return out

    def interval(self, digits):
        """Rational lo <= self <= hi from isqrt(r 10^(2 digits)) <= sqrt(r) 10^digits < isqrt(...) + 1: exact bounds, no float."""
        scale = 10 ** digits
        lo = hi = Fraction(0)
        for r, c in self.terms.items():
            if r == 1:
                lo, hi = lo + c, hi + c
                continue
            low = math.isqrt(r * scale * scale)
            a, b = c * Fraction(low, scale), c * Fraction(low + 1, scale)
            lo, hi = lo + min(a, b), hi + max(a, b)
        return lo, hi

    def sign(self):
        q = self.rational()
        if q is not None:
            return (q > 0) - (q < 0)
        digits = 32
        while digits <= MOST_DIGITS:   # a value that is not rational is not 0, so the bounds part from 0 at some precision
            lo, hi = self.interval(digits)
            if lo > 0:
                return 1
            if hi < 0:
                return -1
            digits *= 2
        raise NotRead('a sign not decided')

    def floor(self):
        q = self.rational()
        if q is not None:
            return q.numerator // q.denominator
        digits = 32
        while digits <= MOST_DIGITS:   # never an integer, so both bounds fall between the same two integers at some precision
            lo, hi = self.interval(digits)
            f = lo.numerator // lo.denominator
            if hi < f + 1:
                return f
            digits *= 2
        raise NotRead('a cut not decided')

    def __abs__(self):
        return -self if self.sign() < 0 else self

    def __str__(self):
        parts = []
        for r in sorted(self.terms):
            c = self.terms[r]
            parts.append(str(c) if r == 1 else (f'sqrt({r})' if c == 1 else f'-sqrt({r})' if c == -1 else f'{c}*sqrt({r})'))
        return ' + '.join(parts).replace('+ -', '- ') if parts else '0'

    def __repr__(self):
        return f'Surd({self})'


def _root(v, k):
    """The k-th root of a Surd, when it lies in the field: of a rational q, q^(1/k) is in Q(sqrt 2, sqrt 3, ...) exactly when
    q^(2/k) is rational (each automorphism sends the root to plus or minus itself, so its square is fixed); of a + b sqrt(r) (k = 2) by
    sqrt(x) + sign(b) sqrt(y), x, y = (a +- d)/2 with d = sqrt(a^2 - b^2 r) rational, and the result squared back exactly."""
    if k < 2 or k > MOST_INDEX:
        raise NotRead('a root index outside 2..256')
    q = v.rational()
    if q is not None:
        if q < 0 and k % 2 == 0:
            raise NotRead('an even root of a negative')
        sign, q = (-1 if q < 0 else 1), abs(q)
        if k == 2:
            return Surd.root_of(q)
        a, b = q.numerator ** 2, q.denominator ** 2
        ra, rb = _iroot(a, k), _iroot(b, k)
        if ra ** k != a or rb ** k != b:
            raise NotRead('a root outside the square-root field')
        return Surd.root_of(Fraction(ra, rb)) * Surd.of(sign)
    if k != 2:
        raise NotRead('a root of a root')
    if v.sign() < 0:
        raise NotRead('an even root of a negative')
    if len(v.terms) != 2 or 1 not in v.terms:
        raise NotRead('a root of a root that does not denest')
    r = next(x for x in v.terms if x != 1)
    a, b = v.terms[1], v.terms[r]
    d2 = a * a - b * b * r
    if d2 < 0:
        raise NotRead('a root of a root that does not denest')
    d = Surd.root_of(d2).rational()
    if d is None:
        raise NotRead('a root of a root that does not denest')
    x, y = (a + d) / 2, (a - d) / 2
    if x < 0 or y < 0:
        raise NotRead('a root of a root that does not denest')
    out = Surd.root_of(x) + (Surd.root_of(y) if b > 0 else -Surd.root_of(y))
    if out * out != v or out.sign() <= 0:
        raise NotRead('a root of a root that does not denest')
    return out


# ------------------------------------------------------------------------------------------------------------------- the reader

_DROP = [r'\left', r'\right', r'\bigl', r'\bigr', r'\Bigl', r'\Bigr', r'\big', r'\Big', r'\displaystyle', '$', r'\!', r'\;', r'\:', r'\ ']
_OPS = {r'\times': '*', r'\cdot': '*', r'\ast': '*', '×': '*', '·': '*', '⋅': '*', '∙': '*', r'\div': '/', '÷': '/', '−': '-', '–': '-',
        '≡': r'\equiv'}
_MODWORD = re.compile(r'\\(?:text|mathrm|operatorname)\s*\{\s*mod\s*\}')


_GROUPED = re.compile(r'(?<![\d.])\d+(?:(?:\\,|\{,\}|,)\d{3}(?!\d))+')


def _normalise(s):
    s = s.strip()
    # 1,000  1\,000  1{,}000: a group separator only in a whole part (a tuple writes `, ` with a space); after a decimal point
    # (`0.51,234`) a comma separates two numbers, never digits of one
    s = _GROUPED.sub(lambda m: re.sub(r'\\,|\{,\}|,', '', m.group(0)), s)
    for d in _DROP:
        s = s.replace(d, '')
    s = s.replace(r'\,', ' ')
    s = _MODWORD.sub(' mod ', s)
    for k, v in _OPS.items():
        s = s.replace(k, v)
    s = s.replace('**', '^')
    return s


_TOK = re.compile(r'\s*(?:(?P<num>\d+(?:\.\d+)?|\.\d+)|(?P<frac>\\[dt]?frac)'
                  r'|(?P<sqrt>\\sqrt(?![A-Za-z])|(?<![A-Za-z\\])sqrt(?=\s*\()|√|∛|∜)|(?P<pi>\\pi(?![A-Za-z]))'
                  r'|(?P<deg>\^\s*\{\s*\\circ\s*\}|\^\s*\\circ(?![A-Za-z])|°)'
                  r'|(?P<fn>\\[dt]?binom(?![A-Za-z])|\\(?:gcd|lcm|sin|cos|tan|cot)(?![A-Za-z])|\\operatorname\s*\{\s*(?:gcd|lcm)\s*\}'
                  r'|(?<![A-Za-z\\])(?:gcd|lcm|sin|cos|tan|cot)(?![A-Za-z])|(?<![A-Za-z\\])[CP](?=\s*\())'
                  r'|(?P<mod>\\pmod(?![A-Za-z])|\\bmod(?![A-Za-z])|\\mod(?![A-Za-z])|(?<![A-Za-z\\])mod(?![A-Za-z]))'
                  r'|(?P<op>[-+*/^(){}\[\]|,!])|(?P<other>\\[A-Za-z]+|.))')
# `\sqrt` then a number with no braces: TeX takes one character (`\sqrt 12` is sqrt(1) 2), a reader the whole number (2 sqrt 3)
_BARE_ROOT = re.compile(r'\s*\d[\d.]')


def _fn_name(t):
    """`\\binom` / `\\dbinom` -> binom, `\\operatorname{lcm}` -> lcm, `\\sin` / `sin` -> sin, `C` / `P` as written."""
    m = re.search(r'binom|gcd|lcm|sin|cos|tan|cot', t)
    return 'binom' if m and m.group(0) == 'binom' else m.group(0) if m else t


# A number written with no digit before its point (`.5`) right after what ends an operand (a number, a closing bracket, brace or bar, a
# factorial's `!`, a degree sign), with or without a space, has no single reading: `(2+3).5` a product with 0.5 or a full stop and a new
# number, `10^{-5}.71` digits glued to a power, `90^\circ.5` 90.5 or 45. A put must be true under every reading, so it is refused. This
# module's own copy of the rule (it shares no parsing code with mathexpr, whose point_after_operand states the same rule; 2026-11-28).
POINT_AFTER_OPERAND = 'a decimal point right after an operand: no single reading'


def _ends_operand(out):
    if not out:
        return False
    kind, v = out[-1]
    if kind in ('num', 'deg', 'pi'):
        return True
    if kind == 'op' and v in ')]}!':
        return True
    return kind == 'op' and v == '|' and sum(1 for t in out if t == ('op', '|')) % 2 == 0   # bars pair in order: an even count closes


def _tokens(s):
    out = []
    for m in _TOK.finditer(s):
        if m.group('num'):
            if m.group('num').startswith('.') and _ends_operand(out):
                raise NotRead(POINT_AFTER_OPERAND)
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
            how = m.group('sqrt')
            if how == r'\sqrt' and _BARE_ROOT.match(s, m.end()):
                raise NotRead('a root without braces over more than one digit')
            out.append(('sqrt', how))
        elif m.group('pi'):
            out.append(('pi', None))
        elif m.group('op'):
            out.append(('op', m.group('op')))
        elif m.group('other') and not m.group('other').isspace():
            o = m.group('other')
            reason = {r'\pi': 'pi', r'\pm': 'plus-minus', r'\equiv': 'congruence', '!': 'factorial', '%': 'percent',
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


def _starts_atom(tok):
    k, v = tok
    return k in ('num', 'frac', 'sqrt', 'pi', 'fn') or (k == 'op' and v in '({[')


class _P:
    """expr := term (('+'|'-') term)*;  term := unary (('*'|'/') unary)*  strictly left to right;  unary := ('-'|'+') unary | power;
    power := atom ('^' unary)?  (right to left);  atom := number | ( expr ) | { expr } | [ expr ] | \\frac{expr}{expr} | |expr| | root.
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

    def bracketed(self):
        """( expr ), { expr } or [ expr ]."""
        v = self.take()[1]
        a = self.expr()
        self.expect({'(': ')', '{': '}', '[': ']'}[v])
        return a

    def root(self):
        """`\\sqrt{x}`, `\\sqrt[n]{x}`, `\\sqrt2` (one digit), `\\sqrt(x)`; `sqrt(x)`; `√x`, `∛x`, `∜x` with x a number or a bracket.
        A radical sign before a number then an atom (`√2(3)`, `√2√3`: over the number or over the product) is not read."""
        how = self.take()[1]
        index = {'∛': ('n', Fraction(3)), '∜': ('n', Fraction(4))}.get(how)
        if how == r'\sqrt' and self.peek() == ('op', '['):
            self.take()
            index = self.expr()
            self.expect(']')
        nk, nv = self.peek()
        if how == 'sqrt':
            if (nk, nv) != ('op', '('):
                raise NotRead('sqrt with no bracket')
            a = self.bracketed()
        elif nk == 'op' and nv in '({[':
            a = self.bracketed()
        elif nk == 'num':
            self.take()
            a = ('n', nv)
            if how != r'\sqrt' and _starts_atom(self.peek()):
                raise NotRead('a radical sign before a product')
        elif how != r'\sqrt' and nk in ('frac', 'sqrt'):
            a = self.atom()
        else:
            raise NotRead('a root with no radicand')
        return ('sqrt', a) if index is None else ('root', a, index)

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
                p_, q_ = a[1][1], a[2][1]   # a bracketed fraction: the fraction or the Legendre / Jacobi symbol (q odd >= 3)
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
            return self.root()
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


# ------------------------------------------------------------------------------------------------------------------- the values

def _transcendental(n):
    """The tree holds pi, a degree angle or a trig function: its value is checked in 60-digit decimals (_evn), never exactly."""
    if n[0] in ('pi', 'deg', 'trig'):
        return True
    for x in n[1:]:
        if isinstance(x, tuple) and _transcendental(x):
            return True
        if isinstance(x, list) and any(_transcendental(y) for y in x):
            return True
    return False


def _rat(v, what):
    """The rational value of a Surd, or NotRead(what)."""
    if isinstance(v, tuple):
        raise NotRead('tuple in arithmetic' if what is None else what)
    q = v.rational()
    if q is None:
        raise NotRead(what or 'not rational')
    return q


def _int(v):
    q = _rat(v, 'a function of a non-integer')
    if q.denominator != 1:
        raise NotRead('a function of a non-integer')
    return int(q)


def _evs(n):
    """The exact value of a tree without pi or trig: a Surd, or a tuple of them."""
    k = n[0]
    if k == 'n':
        return Surd.of(n[1])
    if k in ('pi', 'deg', 'trig'):
        raise Irrational
    if k == 'sqrt':
        a = _evs(n[1])
        if isinstance(a, tuple):
            raise NotRead('root of a tuple')
        return _root(a, 2)
    if k == 'root':
        a, idx = _evs(n[1]), _evs(n[2])
        if isinstance(a, tuple):
            raise NotRead('root of a tuple')
        i = _rat(idx, 'a root index that is not an integer')
        if i.denominator != 1:
            raise NotRead('a root index that is not an integer')
        return _root(a, int(i))
    if k == '!':
        a = _evs(n[1])
        if isinstance(a, tuple) or a.rational() is None or a.rational().denominator != 1 or not 0 <= a.rational() <= 200:
            raise NotRead('factorial of a non-integer or a large one')
        return Surd.of(math.factorial(int(a.rational())))
    if k == 'neg':
        a = _evs(n[1])
        if isinstance(a, tuple):
            raise NotRead('tuple in arithmetic')
        return -a
    if k == 'abs':
        a = _evs(n[1])
        if isinstance(a, tuple):
            raise NotRead('tuple in arithmetic')
        return abs(a)
    if k == 'tuple':
        return tuple(_evs(x) for x in n[1])
    if k in ('C', 'P', 'gcd', 'lcm'):
        args = [_int(_evs(x)) for x in n[1]]
        if k in ('gcd', 'lcm'):
            return Surd.of((math.gcd if k == 'gcd' else math.lcm)(*args))
        a, b = args
        if a < 0 or b < 0 or a > 10000:
            raise NotRead('a count of a negative or a large set')
        return Surd.of(math.comb(a, b) if k == 'C' else math.perm(a, b))
    if k == 'binom':
        a, b = _int(_evs(n[1])), _int(_evs(n[2]))
        if a < 0 or a > 10000:
            raise NotRead('a binomial of a negative or a large n')
        return Surd.of(math.comb(a, b) if b >= 0 else 0)
    if k == 'mod':
        a, m = _evs(n[1]), _evs(n[2])
        if isinstance(a, tuple) or isinstance(m, tuple) or a.rational() is None or m.rational() is None:
            raise NotRead('a residue of a non-integer or a modulus <= 0')
        a, m = a.rational(), m.rational()
        if a.denominator != 1 or m.denominator != 1 or m <= 0:
            raise NotRead('a residue of a non-integer or a modulus <= 0')
        return Surd.of(a % m)   # Python's % on integers with m > 0: the least residue, x - m floor(x/m)
    a, b = _evs(n[1]), _evs(n[2])
    if isinstance(a, tuple) or isinstance(b, tuple):
        raise NotRead('tuple in arithmetic')
    if k == '+':
        return a + b
    if k == '-':
        return a - b
    if k == '*':
        return a * b
    if k == '/':
        return a / b
    if k == '^':
        e = b.rational()
        if e is None:
            raise NotRead('a power that is not rational')
        if abs(e.numerator) > 256:
            raise NotRead('a power that is not a small integer one')
        if a.rational() == 0 and e <= 0:
            raise NotRead('0 to a power <= 0')
        if e.denominator == 1:
            return a.power(int(e))
        base = a.rational()
        if base is None:
            raise NotRead('a fractional power of a root')
        if base < 0:
            raise NotRead('a fractional power of a negative')   # the real root or the principal complex value
        return _root(a, e.denominator).power(e.numerator)
    raise NotRead('node ' + k)


def _ev(n):
    """The value as a Fraction (or a tuple of them); Irrational when it is not rational, or holds pi or a trig function."""
    if _transcendental(n):
        raise Irrational
    return _as_fraction(_evs(n))


def _as_fraction(v):
    if isinstance(v, tuple):
        return tuple(_as_fraction(x) for x in v)
    q = v.rational()
    if q is None:
        raise Irrational
    return q


def _dec(x):
    return Decimal(x.numerator) / Decimal(x.denominator)


_PI = Decimal('3.14159265358979323846264338327950288419716939937510582097494459230781640628620899862803482534211706798')


def _evn(n):
    """The same tree in 60-digit decimals (pi, trig; roots beside them)."""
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
    if k == 'root':
        a, i = _evn(n[1]), _ev(n[2])
        if i.denominator != 1 or not 2 <= i <= MOST_INDEX:
            raise NotRead('a root index outside 2..256')
        if a < 0 and i % 2 == 0:
            raise NotRead('an even root of a negative')
        return (-1 if a < 0 else 1) * abs(a) ** (Decimal(1) / Decimal(int(i))) if a else a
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
    are each one unit (a number, a power of numbers, a bracket; a minus before a number or a bracket belongs to it, Concrete
    Mathematics 3.4); `a + b mod m` is (a + b) mod m or a + (b mod m), `-2^{10} mod 7` (-1024) mod 7 or 1024 mod 7: not read."""
    how = p.take()[1]
    if how == 'pmod':
        if p.peek() == ('op', '{') or p.peek() == ('op', '('):
            close = '}' if p.take()[1] == '{' else ')'
            m = p.expr()
            p.expect(close)
        else:
            m = p.power()
        return ('mod', left, m)
    first = p.t[:p.i - 1]
    if first and first[0] == ('op', '-') and (len(first) == 2 and first[1][0] == 'num' or first[1:2] == [('op', '(')]):
        first = first[1:]   # `-647 mod 7`, `-(2+3) mod 4`; not `-2^{10} mod 7`
    if not _one_unit(first):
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


def evaluate_surd(expr):
    """The exact value of an expression without pi or trig: a Surd (or a tuple of them); Irrational for pi or trig."""
    node = parse(expr)
    if _transcendental(node):
        raise Irrational
    return _evs(node)


def _show(x):
    if isinstance(x, tuple):
        return '(' + ', '.join(_show(y) for y in x) + ')'
    if isinstance(x, Surd):
        q = x.rational()
        return str(q) if q is not None else str(x)
    return str(x)


# ------------------------------------------------------------------------------------------------------------------- the recorded value

_REM = re.compile(r'^\s*(-?\d+)\s*(?:\\text\{\s*rem\s*\}|rem)\s*(-?\d+)\s*$')
_CUT = re.compile(r'^\s*(-?)(\d+)\.(\d+)\s*(?:\.\.\.|\\ldots|\\dots|…)\s*$')
_APPROX = re.compile(r'\\approx(?![A-Za-z])|≈')
_DECIMAL = re.compile(r'^\s*-?(\d+)(?:\.(\d+))?\s*$')
_EQUIV = re.compile(r'\\equiv(?![A-Za-z])|≡')
# the modulus written at the end of a congruence: `\pmod{7}`, `\pmod 7`, `(mod 7)`, `(\mod 7)`, `(\text{mod } 7)`, `\mod 7`
_MODULUS = re.compile(r'(?:\\pmod\s*\{(?P<a>[^{}]*)\}|\\pmod\s*(?P<b>[^\s{}()]+)|\(\s*\\?(?:mod|bmod)\s*(?P<c>[^()]*)\)'
                      r'|\\(?:mod|bmod)\s*(?P<d>[^\s{}()]+))\s*$')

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


def _split_congruence(text):
    """`a \\equiv b \\equiv c \\pmod{m}` -> ([a, b, c], m or None); m is the text of the modulus."""
    s = _normalise(text)
    m = _MODULUS.search(s)
    modulus = None
    if m:
        modulus = next(g for g in m.groups() if g is not None)
        s = s[:m.start()]
    return [x for x in _EQUIV.split(s)], modulus


def _congruent(parts, modulus):
    """All the parts are integers congruent mod the modulus (an integer > 0)."""
    try:
        return _congruent_exact(parts, modulus)
    except Irrational:
        raise NotRead('pi or a trig function in a congruence') from None


def _congruent_exact(parts, modulus):
    m = _evs(parse(modulus))
    if isinstance(m, tuple) or m.rational() is None or m.rational().denominator != 1 or m.rational() <= 0:
        raise NotRead('a modulus that is not an integer > 0')
    m = m.rational().numerator
    vals = []
    for x in parts:
        v = _evs(parse(x))
        if isinstance(v, tuple) or v.rational() is None or v.rational().denominator != 1:
            raise NotRead('a congruence of a non-integer')
        vals.append(v.rational().numerator)
    return all((a - b) % m == 0 for a, b in zip(vals, vals[1:]))


def _uses_transcendental(*texts):
    for t in texts:
        try:
            if _transcendental(parse(t)):
                return True
        except NotRead:
            pass
    return False


def _check(expr, value):
    pieces = [_APPROX.split(value)[0], _split_congruence(value)[0][0]] if (_APPROX.search(value) or _EQUIV.search(_normalise(value))) \
        else [value]
    if not _uses_transcendental(expr, *pieces):
        return _check_exact(expr, value)
    x, mine = _evn(parse(expr)), None
    m = _CUT.match(value)
    if m:
        places = len(m.group(3))
        cut = int((abs(x) * 10 ** places).to_integral_value(rounding=ROUND_FLOOR))
        whole, frac = divmod(cut, 10 ** places)
        mine = f"{'-' if x < 0 else ''}{whole}.{frac:0{places}d}..."
        return ('agree' if mine == value.strip().replace('\\ldots', '...') else 'differ'), mine, 'numeric (60 digits)'
    got = _evn(parse(_APPROX.split(_EQUIV.split(_normalise(value))[0])[0]))
    return ('agree' if _close(got, x) else 'differ'), str(x)[:30], 'numeric (60 digits)'


def _cut_of(x, places):
    """The value cut toward zero at `places` decimals, spelled with `...`, and the cut as a Fraction."""
    t = abs(x) * Surd.of(10 ** places)
    cut = t.floor()
    whole, frac = divmod(cut, 10 ** places)
    return f"{'-' if x.sign() < 0 else ''}{whole}.{frac:0{places}d}...", Fraction(cut, 10 ** places) * (-1 if x.sign() < 0 else 1), t


def _check_exact(expr, value):
    m = _REM.match(value)
    if m:
        node = parse(expr)
        if node[0] != '/':
            raise NotRead('rem value for an expression that is not N / d')
        try:
            N, d = _ev(node[1]), _ev(node[2])
        except Irrational:
            raise NotRead('rem value for a non-integer quotient') from None
        if isinstance(N, tuple) or isinstance(d, tuple) or N.denominator != 1 or d.denominator != 1 or d == 0:
            raise NotRead('rem value for a non-integer quotient')
        q, r = int(m.group(1)), int(m.group(2))
        ok = N == d * q + r and 0 <= r < abs(d)
        rq = N // d if d > 0 else -((-N) // d)
        rr = N - d * rq
        if rr < 0:
            rq, rr = rq + (1 if d < 0 else -1), N - d * (rq + (1 if d < 0 else -1))
        return ('agree' if ok else 'differ'), f'{rq} rem {rr}', ''
    x = evaluate_surd(expr)
    m = _CUT.match(value)
    if m:
        if isinstance(x, tuple):
            raise NotRead('tuple')
        places = len(m.group(3))
        mine, cut, t = _cut_of(x, places)
        written = Fraction(int(m.group(2) + m.group(3)), 10 ** places) * (-1 if m.group(1) else 1)
        ok = written == cut and t.rational() != t.floor()   # a terminating value is not cut
        return ('agree' if ok else 'differ'), mine, ''
    if _APPROX.search(value):
        exact, approx = _APPROX.split(value, 1)
        d = _DECIMAL.match(approx)
        if not d or _APPROX.search(approx) or isinstance(x, tuple):
            raise NotRead('an approximation that is not one decimal')
        got = evaluate_surd(exact)
        places = len(d.group(2) or '')
        half = Surd.of(Fraction(1, 2 * 10 ** places))
        near = (half - abs(x - Surd.of(Fraction(approx.strip())))).sign() >= 0
        return ('agree' if got == x and near else 'differ'), _show(x), 'exact value and its rounding'
    if _EQUIV.search(_normalise(value)):
        parts, modulus = _split_congruence(value)
        got = evaluate_surd(parts[0])
        if modulus is None:
            return ('agree' if got == x else 'differ'), _show(x), 'left side of the congruence only (no modulus in the value)'
        ok = got == x and _congruent(parts, modulus)
        return ('agree' if ok else 'differ'), _show(x), 'congruence with its modulus'
    got = evaluate_surd(value)
    return ('agree' if _same(got, x) else 'differ'), _show(x), ''


def _same(a, b):
    if isinstance(a, tuple) or isinstance(b, tuple):
        return isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def check_approx(expr, value, digits=10):
    """An approximation put after `\\approx`: agree when |x - value| is at most half a unit in the `digits`-th significant place of x
    (the value is then x rounded to `digits` places, or closer), with x the expression's value (exact, or 60 digits with pi)."""
    with localcontext(_CTX):
        node = parse(expr)
        if not _transcendental(node) and not _uses_transcendental(value):
            x = _evs(node)
            if isinstance(x, tuple):
                raise NotRead('tuple')
            v = evaluate_surd(value)
            if isinstance(v, tuple):
                raise NotRead('tuple')
            if x.sign() == 0:
                return ('agree' if v.sign() == 0 else 'differ'), '0', 'approximation'
            # the place of x's leading digit: 10^e <= |x| < 10^(e+1)
            ax = abs(x)
            e = len(str(ax.floor())) - 1 if (ax - Surd.of(1)).sign() >= 0 else -_leading_zeros(ax)
            half = Surd.of(Fraction(5) * Fraction(10) ** (e - digits))
            ok = (half - abs(x - v)).sign() >= 0
            return ('agree' if ok else 'differ'), _show(x), 'approximation'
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


def _leading_zeros(ax):
    """For 0 < ax < 1: k >= 1 with 10^-k <= ax < 10^(1-k)."""
    k = 1
    while (ax * Surd.of(10 ** k) - Surd.of(1)).sign() < 0:
        k += 1
    return k


_FACT_PRIME = re.compile(r'^\s*(\d+)\s+is\s+(?:a\s+)?prime\s*$')


def check_equation(text):
    """A line software writes as a fact or a corrected step (`$391 = 17 \\times 23$`, `$\\gcd(12, 18) = 6$`, `$97$ is prime`, a unit
    of a closed equation `N \\div d = q \\text{ rem } r`, a congruence `a \\equiv b \\pmod{m}`), clauses split at `;`: agree when every
    clause is true by this evaluator. An equation's right side is read as a value (`q rem r`, a cut decimal); every side before it must
    have the same value. A congruence needs its modulus written; every side of it must be an integer."""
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
        if _EQUIV.search(_normalise(clause)):
            parts, modulus = _split_congruence(clause)
            if modulus is None:
                raise NotRead('a congruence with no modulus')
            if any(re.search(r'(?<![<>!\\])=', x) for x in parts) or any(not x.strip() for x in parts):
                raise NotRead('a congruence mixed with an equation')
            ok = _congruent(parts, modulus)
            outs.append(('agree' if ok else 'differ', ' ≡ '.join(x.strip() for x in parts) + f' (mod {modulus})', 'congruence'))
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
# here by this module's own path, not against the expression another reader took from it.
#
# The second review of 2026-11-26 (G1 G2 G6) found that reading a question by a bag of allowed words, and by stripping what is not
# understood (closing punctuation, prose outside `$...$`), lets a new wording through each time. So this module reads a question only
# when its own grammar consumes every character of it. The grammar is written here apart from question_read's and candidate_check's
# (their code is neither imported nor copied; the specification, AGENTS.md's rulings on what software may write, is read again here,
# and the implementation is another: word tuples and a character set where they use regular expressions over phrases).
#
#   the lines      the first line, then only answer-format lines (_Q_FORMAT); any other line refuses
#   value question (read_question; route (a), the fixed route of (b)):
#                  [greeting] prefix expression [suffix] [`=` [`?`]] [`?` | `.`]
#                  prefix: a word tuple of _Q_PREFIXES (asks for the value of what follows); `divide` only before `a by b`
#                  suffix: a word tuple of _Q_SUFFIXES (`for me`, `please`); after a `what` prefix one of _Q_WHAT_ENDS (`is`, `equals`)
#                  expression: `$...$` or plain; every character in _Q_CHARS or a command of _Q_COMMANDS; `!` only after a digit or a
#                  closing bracket, never last and never twice; or `a W b` with W one of `divided by` `times` `multiplied by` `plus`
#                  `minus` and a, b numbers
#   equation question (confirm_question_equations; route (b)): the prose, each formula replaced by `@`, is one sentence of
#                  _Q_EQ_SENTENCES (`Solve @ for @.`, `If @, what is @?`, `Find @ if @.`, ...): every one asks for THE value of one
#                  unknown; the unknown's `@` is one letter, every other `@` an equation in it. `is there`, `how many`, `the number of`,
#                  `true`, `does ... have` are in no sentence, so they are refused.
#
# What the two evaluators share after this: the question's text and the value's text, and the specification they were both written
# from; no code, no pattern, no list.

_Q_FORMAT = re.compile(r'(?i)^(?:please reason step by step,? and )?(?:give|put) (?:the|your) final answer(?: as a single number)?'
                       r' (?:in|within) \\boxed\{\}(?: at the end)?\.?$')
_Q_VERBS = (('calculate',), ('compute',), ('evaluate',), ('work', 'out'), ('figure', 'out'), ('find',), ('determine',), ('simplify',))
_Q_OF = ((), ('the', 'value', 'of'), ('the', 'result', 'of'))


def _q_prefixes():
    out = set()
    for of in _Q_OF:
        for ask in (('what', 'is'), ("what's",), ('whats',), ('how', 'much', 'is')):
            out.add(ask + of)
        for v in _Q_VERBS:
            for lead in ((), ('please',)):
                out.add(lead + v + of)
                out.add(lead + (v[0] + ':',) if len(v) == 1 and not of else lead + v + of)
            for modal in ('can', 'could', 'would', 'will'):
                for pl in ((), ('please',)):
                    out.add((modal, 'you') + pl + v + of)
    for modal in ((), ('please',), ('can', 'you'), ('could', 'you'), ('would', 'you'), ('will', 'you'), ('can', 'you', 'please'),
                  ('could', 'you', 'please'), ('would', 'you', 'please'), ('will', 'you', 'please')):
        for verb in ('give', 'tell', 'show'):
            for what in ('value', 'result'):
                out.add(modal + (verb, 'me', 'the', what, 'of'))
    for need in ('need', 'want'):
        for know in ((), ('to', 'know')):
            for what in ('value', 'result'):
                out.add(('i', need) + know + ('the', what, 'of'))
    for p in ('you', 'i', 'we'):
        for when in ('when', 'if'):
            for v in (('calculate',), ('compute',), ('evaluate',), ('work', 'out'), ('simplify',)):
                out.add(('what', 'do', p, 'get', when, p) + v)
    out.add(('quick', 'one:'))
    out.add(())
    return frozenset(out)


_Q_PREFIXES = _q_prefixes()
_Q_WHAT_PREFIXES = frozenset(m + ('tell', 'me', 'what') for m in ((), ('please',), ('can', 'you'), ('could', 'you'), ('would', 'you'),
                                                                  ('will', 'you'), ('can', 'you', 'please'), ('could', 'you', 'please')))\
    | frozenset((('i', 'need', 'to', 'know', 'what'), ('i', 'want', 'to', 'know', 'what')))
_Q_SUFFIXES = frozenset(((), ('for', 'me'), ('please',), (',please',), ('for', 'me', 'please'), ('for', 'me', ',please')))
_Q_WHAT_ENDS = frozenset((('is',), ('equals',), ('is', 'equal', 'to')))
_Q_GREETINGS = frozenset(('hi', 'hey', 'hello', 'hi,', 'hey,', 'hello,'))
_Q_COMMANDS = (r'\times', r'\cdot', r'\div', r'\dfrac', r'\tfrac', r'\frac', r'\sqrt', r'\left', r'\right')
_Q_CHARS = frozenset('0123456789+-*/^()[]{}., ×÷−!')
_Q_NUM = r'-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?'
_Q_INFIX = (('divided by', '/'), ('times', '*'), ('multiplied by', '*'), ('plus', '+'), ('minus', '-'))


def _q_verbal_no_comma(m):
    """NotRead when a number of `a W b` has a comma: `1,234` is 1234 or 1.234 (a group separator or a decimal comma). A verbal form has
    no notation check after it, so the comma is refused here, as the symbolic form's comma is refused by the check of two readings
    (the third review of 2026-11-26, H11)."""
    if any(',' in g for g in m.groups()):
        raise NotRead('a number with a comma in a verbal form: a group separator or a decimal comma')
_Q_MIXED = re.compile(r'[0-9][\s{]*\\[dt]?frac(?![A-Za-z])')
_Q_NEG_FRAC_POW = re.compile(r'(?:^|[-+*/^(=]|\\times|\\cdot|\\div)\s*-\s*\\[dt]?frac\s*\{[^{}]*\}\s*\{[^{}]*\}\s*\^')
_Q_WORD_LEFT = re.compile(r"([A-Za-z']+[:,]?) ")
_Q_WORD_RIGHT = re.compile(r"(,?) ([A-Za-z']+)$")


_Q_TEXT_CHARS = frozenset(chr(c) for c in range(32, 127)) | frozenset('\n\t\r×÷−')


def _q_text_ok(question):
    """NotRead unless every character of the question is ASCII or one of the operator signs named (× ÷ −): no other unicode, no
    look-alike, no space that is not ASCII (the second review of 2026-11-26, the mutation guard)."""
    bad = [ch for ch in str(question or '') if ch not in _Q_TEXT_CHARS]
    if bad:
        raise NotRead(f'a character outside the grammar: {bad[0]!r}')


def _q_lines(question):
    _q_text_ok(question)
    lines = [ln.strip(' \t\r') for ln in str(question or '').strip(' \t\r\n').split('\n')]
    lines = [ln for ln in lines if ln]
    if not lines:
        raise NotRead('no question')
    if any(not _Q_FORMAT.match(ln) for ln in lines[1:]):
        raise NotRead('a line after the question that is not the answer-format line')
    return re.sub(r'[ \t]+', ' ', lines[0])


def _q_expression_chars(expr):
    """NotRead unless every character of the expression is named: a command of _Q_COMMANDS (each in its own place), `sqrt(`, or a
    character of _Q_CHARS; `!` after a digit or a closing bracket, never last, never twice in a row."""
    rest = expr
    for c in _Q_COMMANDS:
        rest = re.sub(re.escape(c) + r'(?![A-Za-z])', '#', rest)
    rest = re.sub(r'(?<![A-Za-z])sqrt(?=\()', '#', rest)
    bad = [ch for ch in rest if ch not in _Q_CHARS and ch != '#']
    if bad:
        raise NotRead(f'a character outside the grammar: {bad[0]!r}')
    if re.search(r'\\sqrt(?![\[{])|\\[dt]?frac(?!\{)|\\left(?![(\[])|\\right(?![)\]])', expr):
        raise NotRead('a command without its brackets')
    squeezed = expr.replace(' ', '')
    if squeezed.endswith('!'):
        raise NotRead('a `!` at the end: a factorial or the sentence\'s own mark')
    if '!!' in squeezed or re.search(r'(?:^|[^0-9)\]}])!', squeezed):
        raise NotRead('a `!` that is not one factorial of a number or a bracket')
    if re.search(r'[0-9.] +[0-9.]', expr):
        raise NotRead('two numbers side by side')
    if re.search(r'[)\]}!] *[0-9.]', expr):
        raise NotRead('a number right after a bracket or a factorial: a product written without its sign')


def read_question(question):
    """The expression a question asks the value of, read by this module's own grammar (above), or raise NotRead."""
    s = _q_lines(question)
    if s[-1:] in ('?', '.'):
        s = s[:-1].rstrip(' ')                       # the terminator
    s = re.sub(r' ?= ?\??$', '', s)                  # the ask `= ?`
    left = []
    while True:
        m = _Q_WORD_LEFT.match(s)
        if not m or (m.group(1) == 'sqrt' and s[m.end(1):m.end(1) + 1] == '('):
            break
        left.append(m.group(1).lower())
        s = s[m.end():]
    right = []
    while True:
        m = _Q_WORD_RIGHT.search(s)
        if not m:
            break
        right.insert(0, m.group(1) + m.group(2).lower())
        s = s[:m.start()]
    if left and left[0] in _Q_GREETINGS:
        left = left[1:]
    left, right = tuple(left), tuple(right)
    divide = bool(left) and left[-1] == 'divide'
    if divide:
        left = left[:-1]
        if left not in ((), ('please',)):
            raise NotRead('words before `divide`')
    elif left in _Q_WHAT_PREFIXES:
        if right not in _Q_WHAT_ENDS:
            raise NotRead('a `what` request without its verb after the expression')
        right = ()
    elif left not in _Q_PREFIXES:
        raise NotRead('words before the expression that are not a request for its value')
    if right not in _Q_SUFFIXES:
        raise NotRead('words after the expression that are not part of the request')
    s = s.strip(' ')
    if divide:
        m = re.fullmatch(rf'({_Q_NUM}) by ({_Q_NUM})', s, flags=re.A | re.I)
        if not m:
            raise NotRead('`divide` without `a by b`')
        _q_verbal_no_comma(m)
        return f'({m.group(1)})/({m.group(2)})'
    for word, op in _Q_INFIX:
        m = re.fullmatch(rf'({_Q_NUM}) {word} ({_Q_NUM})', s, flags=re.A | re.I)
        if m:
            _q_verbal_no_comma(m)
            return f'({m.group(1)}){op}({m.group(2)})'
    m = re.fullmatch(r'\$\$([^$]+)\$\$|\$([^$]+)\$', s)
    expr = (m.group(1) or m.group(2)).strip(' ') if m else s
    if '$' in expr or not expr:
        raise NotRead('no expression, or a formula sign inside it')
    _q_expression_chars(expr)
    if not m and '\\' not in expr:
        _q_power_refusal(expr)   # a plain-text power with two readings (docs/detect.md, "Plain-text formulas")
        if any(a in '+-−' and b in '+-−' for a, b in zip(expr, expr[1:])):
            raise NotRead('two signs side by side: plus or minus written in ASCII, or a dash')
    if _Q_MIXED.search(expr) or _Q_NEG_FRAC_POW.search(expr):
        raise NotRead('two readings: a digit before a fraction, or a minus before a fraction raised to a power')
    plain = re.sub(r'(?<![\d.])\d{1,3}(?:,\d{3})+(?![\d.])', '', expr)   # a comma only in valid three-digit groups
    if ',' in plain:
        raise NotRead('a comma that is not a group of three digits (a decimal comma, or a list)')
    if not re.search(r'[-+*/^×÷−!]|\\(?:[dt]?frac|times|cdot|div|sqrt)|sqrt', expr.lstrip(' -')):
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
_Q_FORMULA = re.compile(r'\$\$(.+?)\$\$|(?<!\\)\$(.+?)(?<!\\)\$|\\\[(.+?)\\\]|\\\((.+?)\\\)', re.S)
# the sentences of a question that asks for THE value of one unknown under equations (`@` a formula; U the unknown's, E an equation's)
_Q_EQ_SENTENCES = tuple(re.compile(p, re.I | re.A) for p in (
    r'solve (?P<E>@) for (?P<U>@)\.?',
    r'solve for (?P<U>@): (?P<E>@)\.?',
    r'solve (?P<E>@)\.?',
    r'if (?P<E>@(?:, @)*(?:,? and @)?), (?:then )?(?:what is|find) (?:the value of )?(?P<U>@)[?.]?',
    r'given (?:that )?(?P<E>@(?:, @)*(?:,? and @)?), (?:what is|find) (?:the value of )?(?P<U>@)[?.]?',
    r'(?:find|what is|determine|compute) (?:the value of )?(?P<U>@) (?:if|such that|for which|so that|when|where|given that) '
    r'(?P<E>@(?:, @)*(?:,? and @)?)[?.]?',
    r'(?:find|determine) the value of (?P<U>@) that satisfies (?P<E>@)\.?',
    r'(?:what|which) value of (?P<U>@) satisfies (?P<E>@)\??',
))


def _q_equation_question(question):
    """(the unknown, [the equations]) when one sentence of _Q_EQ_SENTENCES consumes the whole question, else NotRead."""
    _q_text_ok(question)
    lines = [ln.strip(' \t\r') for ln in str(question or '').strip(' \t\r\n').split('\n')]
    lines = [ln for ln in lines if ln]
    while lines and _Q_FORMAT.match(lines[-1]):
        lines.pop()
    if not lines:
        raise NotRead('no question')
    text = ' '.join(lines)
    plain = _q_plain(text)
    if plain is not None:
        p, forms = plain
        return _q_equation_sentence(p, forms)
    forms, prose, k = [], [], 0
    for m in _Q_FORMULA.finditer(text):
        inner = next(g for g in m.groups() if g is not None).strip(' \t')
        tail = ''
        if inner[-1:] in ('.', ','):   # a sentence's own mark written inside the formula (`$x = 2.$`)
            inner, tail = inner[:-1].rstrip(' '), inner[-1]
        if inner[-1:] in (';', ':', '.', ',') or not inner:
            raise NotRead('a formula that ends in another mark, or two, or is empty')
        prose.append(text[k:m.start()])
        prose.append('@' + tail)
        forms.append(inner)
        k = m.end()
    prose.append(text[k:])
    p = re.sub(r'[ \t]+', ' ', ''.join(prose)).strip(' ')
    if '$' in p or '\\' in p:
        raise NotRead('a formula sign outside a formula')
    return _q_equation_sentence(p, forms)


def _q_plain_refusal(f):
    """NotRead when a plain-text formula holds a notation with two readings or a product without its sign (docs/detect.md,
    "Plain-text formulas"); this module's own walk over its characters."""
    s = f.replace('**', '^')
    if '+-' in s or '-+' in s or '--' in s or '++' in s:
        raise NotRead('two signs side by side: plus or minus written in ASCII, or a dash')
    prev = ''   # the last character that is not a space
    gap = False
    for ch in s:
        if ch == ' ':
            gap = bool(prev)
            continue
        operand_left = prev.isalnum() or prev == ')'
        operand_right = ch.isalnum() or ch == '('
        if gap and operand_left and operand_right:
            raise NotRead('a space between two operands: a product without its sign, or two formulas')
        if prev.isalpha() and operand_right:
            raise NotRead('a digit, a letter or a bracket right after a letter: a function or a product')
        if prev == ')' and operand_right:
            raise NotRead('a digit, a letter or a bracket right after a closing bracket')
        prev, gap = ch, False
    if re.search(r'/ *-? *[0-9]+(?:\.[0-9]+)? *[A-Za-z(]', s):
        raise NotRead('a product juxtaposed after a division: two readings')
    _q_power_refusal(s)


def _q_power_refusal(s):
    """NotRead for a plain-text power with two readings: a tower (`2^3^2`, `2**3**2`) or a unary minus before a power (`-2^2`)."""
    s = s.replace('**', '^').replace('−', '-').replace('×', '*').replace('÷', '/')
    # each exponent of `^`, then what follows it: another `^` is a tower; each unary minus's operand followed by `^` is two readings
    t = re.findall(r'sqrt|[0-9]+(?:\.[0-9]+)?|[A-Za-z]|[-+*/^()=<>\[\]]', s)
    t = ['(' if x == '[' else ')' if x == ']' else x for x in t]

    def after_unit(k):
        if k < len(t) and t[k] == 'sqrt':
            return after_unit(k + 1)
        if k < len(t) and t[k] == '(':
            depth = 0
            while k < len(t):
                depth += 1 if t[k] == '(' else -1 if t[k] == ')' else 0
                k += 1
                if depth == 0:
                    return k
            return None
        return k + 1 if k < len(t) and (t[k][0].isdigit() or t[k].isalpha()) else None

    for k, tok in enumerate(t):
        if tok == '^':
            m = k + 1
            while m < len(t) and t[m] in '-+':
                m += 1
            e = after_unit(m)
            if e is not None and e < len(t) and t[e] == '^':
                raise NotRead('a power tower: right or left association')
        if tok == '-' and (k == 0 or t[k - 1] in '-+*/^(=<>'):
            e = after_unit(k + 1)
            if e is not None and e < len(t) and t[e] == '^':
                raise NotRead('a minus before a power: the minus of the power or the power of the negative')


def _q_plain(text):
    """(prose with each plain-text formula as `@`, [formulas]) for a question with no `$`, `\\`, brace or square bracket, or None for a
    question that has them (read by the `$` grammar). NotRead for a plain formula with two readings. A formula is a maximal run of:
    ASCII digits, `+ - * / ^ ( ) = < >`, a letter whose run of letters and apostrophes is one long, `.` between two digits, a space
    between two of these; a bare number is prose."""
    if re.search(r'[$\\{}\[\]@]', text):
        return None
    words = re.split(r'( +)', text)
    marks = []   # per character: is it a formula character
    for w in words:
        for i, ch in enumerate(w):
            if ch.isascii() and ch.isalpha():
                lo, hi = i, i
                while lo > 0 and (w[lo - 1].isascii() and (w[lo - 1].isalpha() or w[lo - 1] == "'")):
                    lo -= 1
                while hi + 1 < len(w) and (w[hi + 1].isascii() and (w[hi + 1].isalpha() or w[hi + 1] == "'")):
                    hi += 1
                marks.append(lo == hi)
            elif ch in '0123456789+-*/^()=<>':
                marks.append(True)
            elif ch == '.':
                marks.append(0 < i < len(w) - 1 and w[i - 1] in '0123456789' and w[i + 1] in '0123456789')
            else:
                marks.append(False)
    flat = ''.join(words)
    out, forms, i, n = [], [], 0, len(flat)
    while i < n:
        if not marks[i]:
            out.append(flat[i])
            i += 1
            continue
        j = i
        while j < n:
            if marks[j]:
                j += 1
                continue
            if flat[j] == ' ':
                k = j
                while k < n and flat[k] == ' ':
                    k += 1
                if k < n and marks[k]:
                    j = k
                    continue
            break
        f = flat[i:j]
        if re.fullmatch(r'[0-9.]+', f):
            out.append(f)
        else:
            _q_plain_refusal(f)
            out.append('@')
            forms.append(f)
        i = j
    if not forms:
        return None
    p = re.sub(r' +', ' ', ''.join(out)).strip(' ')
    return re.sub(r' ([.,?:])', r'\1', p), forms


def _q_equation_sentence(p, forms):
    """(the unknown, [the equations]) when one sentence of _Q_EQ_SENTENCES consumes the whole prose `p`, else NotRead."""
    for rx in _Q_EQ_SENTENCES:
        m = rx.fullmatch(p)
        if not m:
            continue
        ats = [i for i, ch in enumerate(p) if ch == '@']
        u = [j for j, i in enumerate(ats) if m.start('U') <= i < m.end('U')] if 'U' in rx.groupindex else []
        e = [j for j, i in enumerate(ats) if m.start('E') <= i < m.end('E')]
        if len(u) > 1 or len(u) + len(e) != len(forms):
            raise NotRead('a formula that is neither the unknown nor an equation')
        var = forms[u[0]].strip(' ') if u else None
        if var is not None and not re.fullmatch(r'[A-Za-z]', var):
            raise NotRead('the unknown asked is not one letter')
        return var, [forms[j] for j in e]
    raise NotRead('the prose is not one sentence that asks for the value of one unknown')


def confirm_question_equations(question, value):
    """For a question whose own text, read by _q_equation_question, asks for the value of one unknown under equations in `$...$` (and a
    candidate value): every equation is read here, the candidate put in place of its one letter (as `(value)`, a product sign before
    it when it follows a digit, a letter or a bracket), and checked by check_equation. ('agree' | 'differ' | 'not read', detail). A
    question the grammar does not consume, a formula with another relation, two letters, a function name, or an equation the
    evaluator does not read: not read (the write is refused)."""
    try:
        var, segs = _q_equation_question(question)
        if not segs:
            raise NotRead('no equation in the question')
        letters = set()
        for seg in segs:
            if '=' not in seg:
                raise NotRead('a condition that is not an equation')
            if re.search(r'<|>|\\le|\\ge|\\ne|\\neq|≤|≥|≠', seg):
                raise NotRead('a relation other than `=`')
            if re.search(r'\\[,;:! ]|\\q?quad(?![A-Za-z])', seg):
                raise NotRead('LaTeX spacing inside an equation')
            core = re.sub(r'\\[A-Za-z]+', ' ', seg)
            letters |= set(_Q_EQ_LETTER.findall(core))
            if re.search(r'[A-Za-z]{2,}', core):
                raise NotRead('a word or a function name in an equation')
        if len(letters) != 1 or (var is not None and letters != {var}):
            raise NotRead('not one unknown, or not the unknown asked')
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
    except Irrational:
        return 'not read', 'not rational where an integer is needed'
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
