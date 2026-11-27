"""Exact values a model writes past what tools.igc.mathexpr reads: square roots kept as roots, trig at exact angles, logs that come out,
sums and products over a range, `a^b mod m`, a product written with no sign, `\\binom` alone. Not a function the text defined: a model
redefines f and defines it by pieces, and reading its latest `f(x) = ...` put a wrong value in at 11 places of the stored control
answers (#306), with no rule that told them from the right ones.

The model works these out by hand: `\\sqrt{1674} = 3\\sqrt{186}`, `\\sin 30^\\circ = 1/2`, `\\log_2 8 = 3`, `\\sum_{k=1}^{10} k^2 = 385`,
`4(117) = 468`, `\\binom{10}{4} = 210`. Over the 48 control traces of a100_262k the bridge read none of them (2026-11-06).

A value is exact or there is none. A value is an element of Q(sqrt 2, sqrt 3, ...) (with optional linear pi terms, e.g. `25\pi`, and
denestable nested roots such as `\sqrt{3+2\sqrt2} = 1+\sqrt2`): a rational combination of square roots of squarefree integers, which spell
one way only, so two values are equal exactly when their spellings are. Refused: a symbol nothing binds, a word, a non-denestable root of a
root, a cube root that does not come out, a decimal whose answer is irrational (the model wants a decimal there, not
`\frac{\sqrt{3109666}}{100}`), a notation with two readings (such as `\pi(x)` or standalone `(\frac{a}{n})` with odd n >= 3), a value past
mathexpr.LIMIT, and anything slower than its worth.

evaluate(text, degrees=False) -> Value | None      the value of the whole text
Value.rational() -> Fraction | None                 the value when it is rational
spell(value, latex=True) -> str                     `3\\sqrt{186}`, `\\frac{\\sqrt{6} - \\sqrt{2}}{4}`; or `3*sqrt(186)` in plain text
"""
import functools
import math
import re
from fractions import Fraction

from tools.igc import mathexpr

LIMIT = mathexpr.LIMIT
MOST_TERMS = 16          # radicals in one value; a product of k sums has up to 2^k, and past this it is no hand step
MOST_RADICAND = 10 ** 12  # trial division to 10^6 factors it at once
MOST_RANGE = 20000       # terms of one \sum or \prod
MOST_POWER = 64


class NotExact(Exception):
    pass


# ---------------------------------------------------------------------------------------------------------------------------------
# Values: {squarefree radicand: rational coefficient}; radicand 1 is the rational part
# ---------------------------------------------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=8192)
def _square_split(n):
    """n = s^2 * r with r squarefree: (s, r, primes of r). n <= MOST_RADICAND."""
    if n > MOST_RADICAND:
        raise NotExact('a radicand too large to factor at once')
    s, r, primes, p = 1, 1, [], 2
    while p * p <= n:
        e = 0
        while n % p == 0:
            n //= p
            e += 1
        if e:
            s *= p ** (e // 2)
            if e % 2:
                r *= p
                primes.append(p)
        p += 1 if p == 2 else 2
    if n > 1:
        r *= n
        primes.append(n)
    return s, r, tuple(primes)


@functools.lru_cache(maxsize=8192)
def _factor(n):
    """{prime: exponent} of 1 <= n <= MOST_RADICAND."""
    if n > MOST_RADICAND:
        raise NotExact('too large to factor at once')
    out, p = {}, 2
    while p * p <= n:
        while n % p == 0:
            out[p] = out.get(p, 0) + 1
            n //= p
        p += 1 if p == 2 else 2
    if n > 1:
        out[n] = out.get(n, 0) + 1
    return out


MOST_PI = 4   # the largest power of pi in one term, either sign: pi^2 in an area of a circle of radius pi, 1/pi in 128/pi
# pi to 50 places, as bounds for the interval of a value with pi in it
_PI_LO = Fraction(31415926535897932384626433832795028841971693993751, 10 ** 49)
_PI_HI = _PI_LO + Fraction(1, 10 ** 49)


def _key(k):
    """A term's key: (squarefree radicand, power of pi). A bare integer is a radicand with no pi."""
    return k if isinstance(k, tuple) else (k, 0)


class Value:
    """An element of Q(sqrt 2, sqrt 3, ...)[pi, 1/pi]: {(squarefree radicand, power of pi): rational coefficient}. Pi is transcendental, so
    a value with pi in it is still spelled one way only: 3\\pi/4 + \\sqrt{2} is equal to another value exactly when their terms are."""
    __slots__ = ('t',)

    def __init__(self, terms):
        t = {}
        for k, c in terms.items():
            if c:
                k = _key(k)
                if abs(k[1]) > MOST_PI:
                    raise NotExact('a power of pi past 4')
                t[k] = t.get(k, 0) + Fraction(c)
        t = {k: c for k, c in t.items() if c}
        if len(t) > MOST_TERMS:
            raise NotExact('too many radicals')
        for c in t.values():
            if abs(c.numerator) > LIMIT or c.denominator > LIMIT:
                raise NotExact('too large to be a step')
        self.t = t

    @staticmethod
    def of(x):
        return Value({(1, 0): Fraction(x)})

    def rational(self):
        if not self.t:
            return Fraction(0)
        if set(self.t) == {(1, 0)}:
            return self.t[(1, 0)]
        return None

    def has_pi(self):
        return any(k for _, k in self.t)

    def __eq__(self, other):
        return isinstance(other, Value) and self.t == other.t

    def __hash__(self):
        return hash(frozenset(self.t.items()))

    def __repr__(self):
        return f'Value({spell(self, latex=False)})'

    def __add__(self, o):
        t = dict(self.t)
        for r, c in o.t.items():
            t[r] = t.get(r, 0) + c
        return Value(t)

    def __neg__(self):
        return Value({r: -c for r, c in self.t.items()})

    def __sub__(self, o):
        return self + (-o)

    def __mul__(self, o):
        t = {}
        for (r1, k1), c1 in self.t.items():
            for (r2, k2), c2 in o.t.items():
                g = math.gcd(r1, r2)
                r = (r1 // g) * (r2 // g)   # both squarefree: sqrt(r1) sqrt(r2) = g sqrt(r1 r2 / g^2)
                t[(r, k1 + k2)] = t.get((r, k1 + k2), 0) + c1 * c2 * g
        return Value(t)

    def flip(self, p):
        """The conjugate that negates sqrt(p): self * self.flip(p) has no sqrt(p) left."""
        return Value({(r, k): (-c if r % p == 0 else c) for (r, k), c in self.t.items()})

    def inverse(self):
        q = self.rational()
        if q is not None:
            if q == 0:
                raise NotExact('division by zero')
            return Value.of(1 / q)
        powers = {k for _, k in self.t}
        if len(powers) > 1:
            raise NotExact('pi and no pi in one denominator')   # 1/(1 + pi) has no value in this field
        k = powers.pop()
        if k:   # 1/(c pi^k) = (1/c) pi^-k
            return Value({(r, 0): c for (r, _), c in self.t.items()}).inverse() * Value({(1, -k): 1})
        num, den = Value.of(1), self
        for _ in range(8):
            q = den.rational()
            if q is not None:
                if q == 0:
                    raise NotExact('division by zero')
                return Value({r: c / q for r, c in num.t.items()})
            r = max(x for x, _ in den.t if x != 1)
            p = _square_split(r)[2][0]
            conj = den.flip(p)
            num, den = num * conj, den * conj
        raise NotExact('a denominator with too many radicals')

    def __truediv__(self, o):
        return self * o.inverse()

    def interval(self, digits=30):
        """(lo, hi) Fractions around the value."""
        scale = 10 ** digits
        lo = hi = Fraction(0)
        for (r, k), c in self.t.items():
            if r == 1:
                a = b = Fraction(1)
            else:
                a = Fraction(math.isqrt(r * scale * scale), scale)
                b = a + Fraction(1, scale)
            if k:   # pi^k between the bounds of pi, both positive
                pa, pb = (_PI_LO ** k, _PI_HI ** k) if k > 0 else (1 / _PI_HI ** -k, 1 / _PI_LO ** -k)
                a, b = a * pa, b * pb
            lo, hi = (lo + c * a, hi + c * b) if c > 0 else (lo + c * b, hi + c * a)
        return lo, hi

    def sign(self):
        if not self.t:
            return 0
        q = self.rational()
        if q is not None:
            return (q > 0) - (q < 0)
        lo, hi = self.interval()
        if lo > 0:
            return 1
        if hi < 0:
            return -1
        raise NotExact('a sign the digits do not settle')

    def floor(self):
        q = self.rational()
        if q is not None:
            return Value.of(q.numerator // q.denominator)
        lo, hi = self.interval()
        a, b = lo.numerator // lo.denominator, hi.numerator // hi.denominator
        if a != b:
            raise NotExact('a floor the digits do not settle')
        return Value.of(a)


ZERO, ONE = Value.of(0), Value.of(1)
PI = Value({(1, 1): 1})


def _denest(v):
    """sqrt(a + b sqrt(r)) = sqrt(x) + sqrt(y) when x = (a + d)/2, y = (a - d)/2 with d = sqrt(a^2 - b^2 r) rational: sqrt(4 - 2\\sqrt{3})
    = \\sqrt{3} - 1 (#306 held-out: `sqrt( (12 -6√3 +4 -2√3)/4 )`, `(sqrt(2 -√3)/2)^2`). Else NotExact."""
    if v.has_pi() or len(v.t) != 2 or (1, 0) not in v.t:
        raise NotExact('a root of a root')
    a = v.t[(1, 0)]
    (r, _), b = next(kv for kv in v.t.items() if kv[0] != (1, 0))
    disc = a * a - b * b * r
    if disc < 0:
        raise NotExact('a root of a root')
    d = _sqrt(Value.of(disc)).rational()
    if d is None:
        raise NotExact('a root of a root that does not denest')
    x, y = (a + d) / 2, (a - d) / 2
    if x < 0 or y < 0:
        raise NotExact('a root of a root')
    out = _sqrt(Value.of(x)) + (_sqrt(Value.of(y)) if b > 0 else -_sqrt(Value.of(y)))
    if out.sign() < 0:
        raise NotExact('a root of a root')
    return out


def _sqrt(v):
    q = v.rational()
    if q is None:
        return _denest(v)
    if q < 0:
        raise NotExact('the root of a negative')
    n = q.numerator * q.denominator   # sqrt(a/b) = sqrt(ab)/b
    if n == 0:
        return ZERO
    s, r, _ = _square_split(n)
    return Value({r: Fraction(s, q.denominator)})


def _root(v, k):
    if k == 2:
        return _sqrt(v)
    q = v.rational()
    if q is None or k < 1 or k > 64:
        raise NotExact('a root of a root')
    if q < 0 and k % 2 == 0:
        raise NotExact('an even root of a negative')
    sign = -1 if q < 0 else 1
    out = []
    for n in (abs(q.numerator), q.denominator):
        x = round(n ** (1.0 / k)) if n < 10 ** 300 else None
        hit = next((y for y in (x - 1, x, x + 1) if y is not None and y >= 0 and y ** k == n), None) if x is not None else None
        if hit is None:
            raise NotExact('a root that does not come out')
        out.append(hit)
    return Value.of(sign * Fraction(out[0], out[1]))


def _power(base, e):
    q = e.rational()
    if q is None:
        raise NotExact('an irrational power')
    if q.denominator != 1:
        b = base.rational()
        if b is None:
            raise NotExact('a fractional power of a root')
        if b < 0:
            # `(-8)^{1/3}`: the real root -2, or the principal value e^{(1/3) Log(-8)} = 1 + i\sqrt{3} (the definition of z^w for a
            # complex base); two standard readings (the third review of 2026-11-26, H5). The radical `\sqrt[3]{-8}` is not this: by
            # its definition the radical of odd index is the real root, one reading (_root)
            raise NotExact('a fractional power of a negative: the real root or the principal value')
        return _power(_root(base, q.denominator), Value.of(q.numerator))
    n = int(q)
    if abs(n) > MOST_POWER:
        raise NotExact('a power too large to be a step')
    if base == ZERO and n <= 0:
        # 0^0: 1 by the convention of algebra and combinatorics, undefined as a limit form (H5); 0 to a negative power: undefined
        raise NotExact('0 to the power 0 or a negative power')
    b = base.rational()
    if b is not None and abs(b.numerator) > 1 and abs(n) * max(len(str(abs(b.numerator))), len(str(b.denominator))) > 60:
        raise NotExact('too large')
    out = ONE
    for _ in range(abs(n)):
        out = out * base
    return out.inverse() if n < 0 else out


def _integer(v, what='an integer'):
    q = v.rational()
    if q is None or q.denominator != 1:
        raise NotExact('not ' + what)
    return int(q)


# exact cosines: cos(k * 15 deg) for k = 0..6 and cos(36), cos(72); the rest by symmetry
_S2, _S3, _S5, _S6 = Value({2: 1}), Value({3: 1}), Value({5: 1}), Value({6: 1})
_COS15 = [ONE, Value({6: Fraction(1, 4), 2: Fraction(1, 4)}), Value({3: Fraction(1, 2)}), Value({2: Fraction(1, 2)}), Value.of(Fraction(1, 2)),
          Value({6: Fraction(1, 4), 2: Fraction(-1, 4)}), ZERO]
_COS36 = {36: Value({1: Fraction(1, 4), 5: Fraction(1, 4)}), 72: Value({1: Fraction(-1, 4), 5: Fraction(1, 4)})}


def _cos_degrees(d):
    """cos of d degrees, d a Fraction; exact only at multiples of 15 and of 36."""
    if d.denominator != 1:
        raise NotExact('an angle with no exact cosine')
    d = int(d) % 360
    sign = 1
    if d > 180:
        d = 360 - d
    if d > 90:
        d, sign = 180 - d, -1
    if d % 15 == 0:
        v = _COS15[d // 15]
    elif d in _COS36:
        v = _COS36[d]
    elif d in (18, 54):   # cos 18 = sqrt((5 + sqrt 5)/8): a root of a root
        raise NotExact('a nested root')
    else:
        raise NotExact('an angle with no exact cosine')
    return v if sign == 1 else -v


def _trig(name, degrees):
    if name == 'cos':
        return _cos_degrees(degrees)
    if name == 'sin':
        return _cos_degrees(90 - degrees)
    s, c = _cos_degrees(90 - degrees), _cos_degrees(degrees)
    if name == 'tan':
        return s / c
    if name == 'cot':
        return c / s
    if name == 'sec':
        return ONE / c
    if name == 'csc':
        return ONE / s
    raise NotExact(name)


def _log(base, x):
    """log_base x when it is rational: base and x powers of one rational."""
    b, a = base.rational(), x.rational()
    if b is None or a is None or b <= 0 or a <= 0 or b == 1:
        raise NotExact('a log with no exact value')
    if a == 1:
        return ZERO
    vb, va = {}, {}
    for vec, q in ((vb, b), (va, a)):
        for p, e in _factor(q.numerator).items():
            vec[p] = vec.get(p, 0) + e
        for p, e in _factor(q.denominator).items():
            vec[p] = vec.get(p, 0) - e
    if set(vb) != set(va):
        raise NotExact('a log that is not rational')
    ratios = {Fraction(va[p], vb[p]) for p in vb}
    if len(ratios) != 1:
        raise NotExact('a log that is not rational')
    return Value.of(ratios.pop())


# ---------------------------------------------------------------------------------------------------------------------------------
# Reading: tokens, then a tree, then its value
# ---------------------------------------------------------------------------------------------------------------------------------

_TRIG = ('sin', 'cos', 'tan', 'cot', 'sec', 'csc')
_COMMANDS = {r'\times': ('op', '*'), r'\cdot': ('op', '*'), r'\ast': ('op', '*'), r'\div': ('op', '/'), r'\frac': ('frac',),
             r'\dfrac': ('frac',), r'\tfrac': ('frac',), r'\sqrt': ('sqrt',), r'\binom': ('binom',), r'\dbinom': ('binom',),
             r'\tbinom': ('binom',), r'\pi': ('pi',), r'\bmod': ('op', 'mod'), r'\mod': ('op', 'mod'), r'\pmod': ('pmod',),
             r'\lfloor': ('(', 'floor'), r'\rfloor': (')', 'floor'), r'\lceil': ('(', 'ceil'), r'\rceil': (')', 'ceil'),
             r'\%': ('op', '%'),   # not `\{ \}`: a set, `\{2\} \times \{2\}` is no 4 (#306)
             r'\sum': ('big', 'sum'), r'\prod': ('big', 'prod'), r'\log': ('log', None), r'\ln': ('log', 'e'), r'\lg': ('log', 'lg'),
             r'\lvert': ('(', 'abs'), r'\rvert': (')', 'abs'), r'\vert': ('bar',), r'\mid': ('bar',), r'\overline': ('overline',),
             r'\choose': ('choose',), r'\exp': ('exp',), r'\euler': ('euler',)}
_COMMANDS.update({'\\' + t: ('trig', t) for t in _TRIG})
_WORD = {'sqrt': ('sqrt',), 'pi': ('pi',), 'mod': ('op', 'mod'), 'log': ('log', None), 'ln': ('log', 'e')}
_WORD.update({t: ('trig', t) for t in _TRIG})
_SINGLE = {'*': ('op', '*'), '×': ('op', '*'), '·': ('op', '*'), '⋅': ('op', '*'), '∙': ('op', '*'), '/': ('op', '/'), '÷': ('op', '/'),
           '+': ('op', '+'), '-': ('op', '-'), '−': ('op', '-'), '–': ('op', '-'), '^': ('^',), '_': ('_',), '(': ('(', '('),
           ')': (')', '('), '[': ('(', '['), ']': (')', '['), '{': ('(', 'g'), '}': (')', 'g'), '!': ('!',), '%': ('op', '%'),
           '|': ('bar',), '°': ('deg',), ',': (',',), '=': ('=',), '√': ('sqrt',), 'π': ('pi',), '⌊': ('(', 'floor'), '⌋': (')', 'floor'),
           '⌈': ('(', 'ceil'), '⌉': (')', 'ceil'), '⟦': ('(', 'abs'), '⟧': (')', 'abs')}
_DEGREE = re.compile(r'\^\s*\{\s*\\circ\s*\}|\^\s*\\circ\b|\\degree\b')
# a function's name set as text (`\text{lcm}`, `\mathrm{sin}`, `\operatorname{ln}`) is the function; `\mathrm{e}` is Euler's number, upright
# by the ISO convention for constants. `\euler` is this reader's own name for it (no LaTeX command has that name)
_NAMED_FN = re.compile(r'\\(?:text|textrm|mathrm|rm|operatorname\*?)\s*\{\s*(sin|cos|tan|cot|sec|csc|ln|log|lg|exp)\s*\}')
_NAMED_E = re.compile(r'\\(?:text|textrm|mathrm|rm|operatorname)\s*\{\s*e\s*\}')


def _tokens(text):
    s = _NAMED_E.sub(r'\\euler ', _NAMED_FN.sub(lambda m: '\\' + m.group(1) + ' ', text))
    s = re.sub(r'(?<=\d)\\,(?=\d{3}(?!\d))', '', s)
    s = re.sub(r'\\left\s*(?:\||\\vert\b)', '⟦', re.sub(r'\\right\s*(?:\||\\vert\b)', '⟧', s))   # a sized bar says which side it is
    s = mathexpr._SIZES.sub('', mathexpr._SPACE.sub(' ', s))
    s = re.sub(r'\\(?:displaystyle|textstyle)\b', ' ', s)
    s = _DEGREE.sub('°', s).replace('$', ' ').replace('**', '^')
    s = ''.join('^' + mathexpr._SUPERSCRIPT[c] if c in mathexpr._SUPERSCRIPT else c for c in s)
    out, i, gap = [], 0, False
    while i < len(s):
        c = s[i]
        if c.isspace():
            i, gap = i + 1, True
            continue
        spaced, gap = gap, False
        m = mathexpr._NUMBER.match(s, i)
        if m and (c.isdigit() or c == '.'):
            if mathexpr.point_after_operand(s, i):   # `(2+3).5`, `10^{-5}.71`, `\sqrt{2}.5`: no single reading
                raise NotExact(mathexpr.POINT_AFTER_OPERAND)
            raw = m.group().replace(',', '')
            i = m.end()
            if s.startswith('.\\overline', i) and '.' not in raw:   # `0.\overline{49}`: the point belongs to the number
                raw += '.'
                i += 1
            out.append(('num', Fraction(raw.lower()) if 'e' in raw.lower() else Fraction(raw.rstrip('.')), '.' in raw or 'e' in raw.lower(),
                        raw, spaced))
            continue
        if c == '\\':
            m = re.match(r'\\(?:[A-Za-z]+|.)', s[i:])
            if m is None:
                raise NotExact('a backslash at the end of a line')
            word = m.group()
            if word not in _COMMANDS:
                raise NotExact(word)
            out.append(_COMMANDS[word] + (spaced,) if len(_COMMANDS[word]) < 3 else _COMMANDS[word])
            i += len(word)
            if _COMMANDS[word] == ('frac',):   # `\frac12` is 1/2: one digit is one argument (mathexpr._braceless)
                for _ in range(2):
                    j = i
                    while j < len(s) and s[j] == ' ':
                        j += 1
                    if j >= len(s) or not s[j].isdigit():
                        break
                    out.append(('num', Fraction(int(s[j])), False, s[j], False))
                    i = j + 1
            continue
        if c.isalpha() and c.isascii():
            m = re.match(r'[A-Za-z]+', s[i:])
            word = m.group()
            if word in _WORD:
                out.append(_WORD[word] + (spaced,))
            elif len(word) == 1:
                out.append(('var', word, spaced))
            else:
                raise NotExact('a word: ' + word)
            i += len(word)
            continue
        if c in _SINGLE:
            out.append(_SINGLE[c] + (spaced,))
            i += 1
            continue
        raise NotExact(c)
    return out


class _Parser:
    def __init__(self, tokens, scientific=False):
        self.t, self.i = tokens, 0
        self.loose = False   # the last term had a spaced product or quotient
        self.in_abs = 0      # bars open: a bar after a factor inside one closes it
        self.scientific = scientific      # `/ a \times 10^k` read as one scientific number, not left to right
        self.ambiguous = False    # such a divisor was met

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else ('end', None, False)

    def take(self, kind=None, value=None):
        tok = self.peek()
        if tok[0] == 'end' or (kind is not None and tok[0] != kind) or (value is not None and tok[1] != value):
            raise NotExact(f'expected {kind} {value}')
        self.i += 1
        return tok

    def at(self, kind, value=None):
        tok = self.peek()
        return tok[0] == kind and (value is None or tok[1] == value)

    def _gap(self):
        """The operator ahead has a space on either side."""
        return bool(self.peek()[-1]) or bool(self.peek(1)[-1])

    def expr(self):
        node = self.term()
        loose = self.loose
        while self.at('op', '+') or self.at('op', '-'):
            if loose and not self._gap():
                raise NotExact('the spacing groups a sum inside a product')   # `3+1 \times 1+1` meant (3+1)(1+1) (#306)
            op = self.take()[1]
            node = ('+' if op == '+' else '-', node, self.term())
            loose = loose or self.loose
        if self.at('pmod'):   # `2016 + 5 \pmod{1000}`: the whole of what comes before
            self.take()
            node = ('mod', node, self.group())
        return node

    def _starts_factor(self):
        """The next token can begin a factor glued on by a product with no sign."""
        k = self.peek()[0]
        return k in ('num', 'var', 'pi', 'sqrt', 'frac', 'binom', 'trig', 'log', 'big', '(', 'bar', 'exp', 'euler')

    def term(self):
        node = self.unary()
        divided = False
        slash_gap = None   # how the last `/` of this term was spaced
        loose = False
        while True:
            tok = self.peek()
            if tok[0] == 'op' and tok[1] in ('*', '/', 'mod'):
                gap = self._gap()
                loose = loose or (gap and tok[1] != 'mod')
                if tok[1] == '/':
                    if slash_gap and not gap:
                        # `-1/4 / 1/2` meant (-1/4)/(1/2) (#306); `3005/6 / 5` reads one way either way (#307)
                        raise NotExact('a/b / c/d: the spacing groups it')
                    slash_gap = bool(slash_gap) or gap
                self.take()
                divided = divided or tok[1] in ('/', 'mod')   # `7 mod 3(2)`: 7 mod 6 or (7 mod 3) x 2
                start = self.i
                right = self.unary()
                if tok[1] != '*' and self._scientific_ahead(start):
                    # `37 / 1.83 \times 10^7`: one scientific number or left to right (C6); _parse reads both and _Eval keeps a value
                    # only where they agree
                    self.ambiguous = True
                    if self.scientific:
                        self.take()
                        self.take('num')
                        self.take('^')
                        right = ('*', right, ('^', ('num', Fraction(10), False), self.exponent()))
                node = (tok[1], node, right)
                continue
            if self._starts_factor() and self.implicit_ok(node):
                ahead = self.peek()
                spaced_bar = ahead[0] == 'bar' and ahead[-1] is True and slash_gap is False
                if divided and not spaced_bar:   # `1/2 |x|` is (1/2)|x|: a tight fraction, then a space and a bar (the shoelace area)
                    raise NotExact('a/bc: a product after a division is read two ways')
                node = ('*', node, self.unary())
                continue
            self.loose = loose
            return node

    def _scientific_ahead(self, start):
        """The operand read from `start` is a written number (a sign, digits, a `!` or `%`) and `\\times 10^k` follows it."""
        kinds = [x[0] if x[0] != 'op' else x[1] for x in self.t[start:self.i]]
        while kinds and kinds[0] in ('+', '-'):
            kinds.pop(0)
        if not kinds or kinds[0] != 'num' or any(k not in ('!', '%') for k in kinds[1:]):
            return False
        ten = self.peek(1)
        return self.at('op', '*') and ten[0] == 'num' and ten[1] == 10 and not ten[2] and self.peek(2)[0] == '^'

    def implicit_ok(self, left):
        """A product written with no sign: `4(117)`, `(2)(3)`, `2\\sqrt{3}`, `\\binom{4}{3}\\binom{6}{1}`, `2k`, `3\\pi`. Not `3 5`, not
        `2 (2)`, not the mixed number `2\\frac{1}{3}`."""
        prev, tok = self.t[self.i - 1], self.peek()
        kind, spaced = tok[0], tok[-1] if isinstance(tok[-1], bool) else False
        prev_num = prev[0] == 'num'
        if kind == 'num':
            return prev[0] == '!' or (prev[0] == ')' and not spaced)   # \frac{9!}{4! 3! 2!}, (2)3
        if kind == '(':
            if tok[1] == 'abs':   # a bar paired as an opening one: `4 |1/4 - 1/4|` is a product, `|a| |b|` is not read
                return (prev_num or prev[0] in (')', '}')) and not (prev[0] == ')' and prev[1] == 'abs')
            if tok[1] in ('floor', 'ceil', 'g'):
                return not prev_num or not spaced
            if spaced and self.peek(1)[0] == 'num' and self.peek(2)[0] == ')':
                return False   # `2 (2)`, `from 3 (1)`: a number and a label in brackets
            # `160 (1 - 2/3)`, `\frac{78}{\sqrt{30}} (6\sqrt{30})`: a space before the bracket is still a product (#306 held-out)
            return prev_num or prev[0] in (')', '!', 'var', 'pi', '}')
        if kind == 'bar':
            # `1/2 |42√5 - 6√5|`, `4 |1/4 - 1/4|`: a factor then an opening bar (the shoelace area, #307). Inside a bar the next bar closes
            # it, and after a closing bar `|a| |b|` reads two ways
            return not self.in_abs and (prev_num or prev[0] in (')', '}')) and prev[0] != 'bar'
        if kind == 'frac' and prev_num and self._proper_fraction():
            raise NotExact('a mixed number: 2\\frac{1}{3} is 2 1/3 or 2/3')
        return True

    def _proper_fraction(self):
        """The \\frac ahead is `\\frac{a}{b}` with integers 0 <= a < b: after a number it reads as a mixed number. `308 \\frac{3+\\sqrt{5}}{2}`
        is a product."""
        t = self.t[self.i:self.i + 7]
        kinds = [x[0] for x in t]
        nums = []   # each argument braced (`{1}`) or brace-less (`\frac12`: one digit each)
        j = 1
        for _ in range(2):
            if kinds[j:j + 3] == ['(', 'num', ')']:
                nums.append(t[j + 1][1])
                j += 3
            elif kinds[j:j + 1] == ['num']:
                nums.append(t[j][1])
                j += 1
            else:
                return False
        a, b = nums
        return a.denominator == 1 and b.denominator == 1 and 0 <= a < b

    def unary(self):
        if self.at('op', '-') or self.at('op', '+'):
            opened = self.i and self.t[self.i - 1][0] == '(' and self.t[self.i - 1][1] == '('
            sign = self.take()[1]
            if sign == '-' and opened and self.at('num') and self.peek(1)[0] == '^':
                raise NotExact('(-66^2) reads two ways')   # #306
            node = self.unary()
            return ('neg', node) if sign == '-' else node
        return self.power()

    def power(self):
        base = self.postfix()
        if self.at('^'):
            self.take()
            exponent = self.exponent()
            if self.at('!') or self.t[self.i - 1][0] == '!' or self.t[self.i - 1][:2] == ('op', '%'):
                # `2^3!`, `2^{3}!`: 2^(3!) by one convention, (2^3)! as typeset; this reader took one, mathexpr the other. A percent
                # sign the same (C8: `2^{10^2}%` was read 2^(100%) = 2)
                raise NotExact('a factorial or percent after a power is read two ways')
            base = ('^', base, exponent)
            while self.at('deg'):   # `30^\circ` was read before
                self.take()
                base = ('deg', base)
                if self.at('^'):
                    raise NotExact('a power after a degree sign reads two ways')
        return base

    def exponent(self):
        if self.at('op', '-') or self.at('op', '+'):
            sign = self.take()[1]
            node = self.exponent()
            return ('neg', node) if sign == '-' else node
        if self.at('num'):
            tok = self.take()
            return ('num', tok[1])
        return self.postfix()

    def postfix(self):
        node = self.primary()
        while True:
            if self.at('!'):
                self.take()
                if self.at('!') and not self.peek()[-1]:   # (12 - 1)!! = 11 x 9 x ... x 1
                    self.take()
                    node = ('!!', node)
                else:
                    node = ('!', node)
            elif self.at('op', '%') and not self._percent_is_mod():
                self.take()
                node = ('%', node)
            elif self.at('deg'):
                self.take()
                node = ('deg', node)
                if self.at('^'):
                    # `30^\circ^2`: a double superscript, which TeX rejects; (sin 30°)^2 = 1/4 or sin((30^2)°) = 0 (C8)
                    raise NotExact('a power after a degree sign reads two ways')
            else:
                return node

    def _percent_is_mod(self):
        nxt = self.peek(1)
        return nxt[0] in ('num', '(')   # `a % m` is a remainder in code; `50%` ends its value

    def group(self):
        """A braced group, or one digit (`\\frac12`), or one symbol."""
        if self.at('(', 'g'):
            self.take()
            node = self.expr()
            self.take(')', 'g')
            return node
        if self.at('(', '('):
            self.take()
            node = self.expr()
            self.take(')', '(')
            return node
        tok = self.take()
        if tok[0] == 'num' and tok[1].denominator == 1 and 0 <= tok[1] <= 9:
            return ('num', tok[1])
        if tok[0] == 'var':
            return ('var', tok[1])
        if tok[0] == 'pi':
            return ('pi',)
        raise NotExact('an argument with no braces')

    def argument(self):
        """What a function name applies to with no brackets: `\\sin 30^\\circ`, `\\sin \\frac{\\pi}{6}`, `\\log_2 8`, `\\sin 2x`."""
        if self.at('(', '(') or self.at('(', 'g') or self.at('(', '['):
            return self.postfix_power()
        node = self.postfix_power()
        while self.peek()[0] in ('var', 'pi'):
            node = ('*', node, self.postfix_power())
        return node

    def postfix_power(self):
        node = self.power()
        return node

    def repeating(self, tok):
        """`0.\\overline{49}` = 49/99, `0.4\\overline{9}` = 1/2: the digits under the bar repeat for ever."""
        self.take('overline')
        self.take('(', 'g')
        digits = ''
        while self.at('num'):
            digits += self.take()[3]
        self.take(')', 'g')
        raw = tok[3]
        if '.' not in raw or not digits.isdigit():
            raise NotExact('a bar over no repeating digits')
        places = len(raw.split('.', 1)[1])
        value = Fraction(raw.rstrip('.')) + Fraction(int(digits), 10 ** places * (10 ** len(digits) - 1))
        return ('num', value, False)

    def based(self, tok):
        """`17_{49}` = 1 x 49 + 7: decimal digits written in base b, each under b (a digit past 9 has no decimal spelling)."""
        self.take('_')
        base = self.group()
        if base[0] != 'num' or base[1].denominator != 1 or not 2 <= base[1] <= 10 ** 6:
            raise NotExact('a subscript that is no base')
        b, digits = int(base[1]), tok[3]
        if not digits.isdigit() or any(int(c) >= b for c in digits):
            raise NotExact('a digit past its base')
        return ('num', Fraction(sum(int(c) * b ** j for j, c in enumerate(reversed(digits)))), False)

    def primary(self):
        tok = self.peek()
        kind = tok[0]
        if kind == 'num':
            self.take()
            if self.at('overline'):
                return self.repeating(tok)
            if self.at('_') and not tok[2]:
                return self.based(tok)
            return ('num', tok[1], tok[2])
        if kind == '(':
            self.take()
            node = self.expr()
            if self.at('choose'):
                # `{n \choose k}`: TeX's infix binomial takes the whole brace group it stands in; in any other bracket it is no binomial
                if tok[1] != 'g':
                    raise NotExact('\\choose outside a brace group')
                self.take()
                k = self.expr()
                self.take(')', 'g')
                return ('binom', node, k)
            close = self.take(')')
            if close[1] != tok[1]:
                raise NotExact('brackets that do not match')
            if tok[1] == 'floor':
                return ('floor', node)
            if tok[1] == 'ceil':
                return ('ceil', node)
            if tok[1] == 'abs':
                return ('abs', node)
            return node
        if kind == 'bar':
            self.take()
            self.in_abs += 1
            try:
                node = self.expr()
            finally:
                self.in_abs -= 1
            self.take('bar')
            return ('abs', node)
        if kind == 'frac':
            self.take()
            return ('/', self.group(), self.group())
        if kind == 'binom':
            self.take()
            return ('binom', self.group(), self.group())
        if kind == 'sqrt':
            self.take()
            index = None
            if self.at('(', '['):
                self.take()
                index = self.expr()
                self.take(')', '[')
                if not (self.at('(', 'g') or self.at('(', '(') or self.at('num')):
                    return ('sqrt', index, None)   # `√[45*20*144]`: the bracket is the radicand, no index follows it (R1, #306)
            if self.at('num'):   # √2, \sqrt2, \sqrt 12, `∛27` = \sqrt[3]27 (#307)
                n = self.take()
                return ('sqrt', ('num', n[1], n[2]), index)
            return ('sqrt', self.group(), index)
        if kind == 'pi':
            self.take()
            return ('pi',)
        if kind == 'trig':
            self.take()
            power = None
            if self.at('^'):   # \sin^2 x
                self.take()
                power = self.exponent()
            bracketed = self.at('(', '(') or self.at('(', 'g') or self.at('(', '[')
            arg = self.argument()
            if not bracketed and (self.at('op', '/') or self.at('^')):
                raise NotExact('\\cos \\pi/4 reads two ways')
            return ('trig', tok[1], power, arg)
        if kind == 'log':
            self.take()
            base = None
            if self.at('_'):
                self.take()
                base = self.group()
            power = None
            if self.at('^'):
                self.take()
                power = self.exponent()
            arg = self.argument()
            node = ('log', tok[1], base, arg)
            return ('^', node, power) if power is not None else node
        if kind == 'big':
            self.take()
            self.take('_')
            self.take('(', 'g')
            var = self.take('var')[1]
            self.take('=')
            lo = self.expr()
            self.take(')', 'g')
            self.take('^')
            hi = self.exponent()
            body = self.term()
            return ('big', tok[1], var, lo, hi, body)
        if kind == 'var':
            self.take()
            return ('var', tok[1])
        if kind == 'euler':   # `\mathrm{e}`
            self.take()
            return ('euler',)
        if kind == 'exp':   # `\exp(x)`, `\exp 2` = e^x
            self.take()
            if self.at('^'):
                raise NotExact('\\exp^2 x reads two ways')
            return ('^', ('euler',), self.argument())
        raise NotExact('expected a value, got ' + str(kind))


_VULGAR = {'½': '(1/2)', '⅓': '(1/3)', '⅔': '(2/3)', '¼': '(1/4)', '¾': '(3/4)', '⅕': '(1/5)', '⅛': '(1/8)'}


# Standalone notations with two mathematical readings: `\pi(x)` (prime-counting function vs pi * x) and `(\frac{a}{n})` with odd n >= 3
# (Legendre/Jacobi symbol vs fraction). Both are refused rather than putting one reading.
_PRIME_COUNT = re.compile(r'^\s*(?:\\pi|π)\s*(?:\\left\s*)?\(\s*[^()]+\s*(?:\\right\s*)?\)\s*$')


MOST_BARS = 10   # plain bars paired by enumeration: 2^10 = 1,024 parses at most; a cost bound fixed before the replay (C8); past it, refused


def _bar_pairings(tokens):
    """Absolute value bars: every way of pairing the plain bars `|` as opening and closing ones that parses is read, and the text has a
    value only where all of them give the same one (`|2|-3|4|` is -10 or 24: none; `|2-5| + |3|` pairs one way only); a sized or named
    bar (`\\left|`, `\\rvert`) fixes its own side (C8)."""
    bars = [i for i, t in enumerate(tokens) if t[0] == 'bar']
    if len(bars) > MOST_BARS:
        raise NotExact('too many bars to pair')
    nodes = []
    for mask in range(1 << len(bars)):
        side = {b: '(' if mask >> k & 1 else ')' for k, b in enumerate(bars)}
        toks, depth, ok = [], 0, True
        for i, t in enumerate(tokens):
            if i in side:
                t = (side[i], 'abs', t[-1] if isinstance(t[-1], bool) else False)
            if t[0] in ('(', ')') and t[1] == 'abs':
                depth += 1 if t[0] == '(' else -1
                if depth < 0:
                    ok = False
                    break
            toks.append(t)
        if not ok or depth:
            continue
        p = _Parser(toks)
        try:
            node = p.expr()
        except (NotExact, ValueError, ZeroDivisionError, IndexError, KeyError, RecursionError):
            continue
        if p.i == len(p.t):
            nodes.append(node)
    if not nodes:
        raise NotExact('bars that pair no way')
    return nodes[0] if len(nodes) == 1 else ('either',) + tuple(nodes)


def _parse(text):
    if _PRIME_COUNT.match(text):
        raise NotExact('pi(x) reads two ways (prime counting or pi times x)')
    m = mathexpr._LEGENDRE_SYMBOL.match(text)
    if m and int(m.group(1)) >= 3 and int(m.group(1)) % 2 == 1:
        raise NotExact('Legendre or Jacobi symbol reads two ways')
    if re.search(r'\d\s*[½⅓⅔¼¾⅕⅛]', text):
        raise NotExact('a mixed number: 3½ is 3 + 1/2, not 3 * 1/2')
    for k, v in _VULGAR.items():   # `½ *4` (R1, #307)
        text = text.replace(k, v)
    text = text.replace('∛', '\\sqrt[3]').replace('∜', '\\sqrt[4]')   # `∛2` (R1, #307)
    tokens = _tokens(text)
    if sum(1 for t in tokens if t[0] == 'bar') >= 3:
        return _bar_pairings(tokens)
    p = _Parser(tokens)
    if not p.t:
        raise NotExact('empty')
    node = p.expr()
    if p.i != len(p.t):
        raise NotExact('text left over')
    if p.ambiguous:   # `/ a \times 10^k`: left to right, and as one scientific number
        q = _Parser(tokens, scientific=True)
        grouped = q.expr()
        if q.i != len(q.t):
            raise NotExact('text left over')
        return ('either', node, grouped)
    return node


class _Eval:
    def __init__(self, degrees=False, euler=False):
        self.degrees = degrees
        self.euler = euler   # a bare `e` is Euler's number: the text names no e of its own (euler_free)
        self.decimal = False
        self.decimal_root = False
        self.irrational = False
        self.steps = 0

    def tick(self):
        self.steps += 1
        if self.steps > 60000:   # about 0.35 s: a nested sum of 4*10^8 terms stopped at 200000 took 1.15 s
            raise NotExact('too much work for one step')

    def ev(self, node, env, pi=None):
        self.tick()
        k = node[0]
        if k == 'either':   # readings of one text (C6, the bar pairings of C8): a value only where they all agree
            vals = [self.ev(x, env, pi) for x in node[1:]]
            if any(v != vals[0] for v in vals[1:]):
                raise NotExact('the readings of the text differ')
            return vals[0]
        if k == 'num':
            if len(node) > 2 and node[2]:
                self.decimal = True
            return Value.of(node[1])
        if k == 'var':
            if node[1] in env:
                return env[node[1]]
            raise NotExact('a symbol: ' + node[1])
        if k == 'euler':
            raise NotExact('e has no exact value')   # its logs and powers by its log do: `\ln e^3`, `e^{\ln 5}` below
        if k == 'pi':
            return PI if pi is None else pi   # outside an angle, pi itself: `\pi/2 - 5\pi/12 = \pi/12`, `\pi \cdot 1^2`
        if k == 'deg':
            v = self.ev(node[1], env, pi)
            return v if pi is None else v * pi / Value.of(180)
        if k == '+':
            return self.ev(node[1], env, pi) + self.ev(node[2], env, pi)
        if k == '-':
            return self.ev(node[1], env, pi) - self.ev(node[2], env, pi)
        if k == 'neg':
            return -self.ev(node[1], env, pi)
        if k == '*':
            return self.ev(node[1], env, pi) * self.ev(node[2], env, pi)
        if k == '/':
            return self.ev(node[1], env, pi) / self.ev(node[2], env, pi)
        if k == '%':
            return self.ev(node[1], env, pi) * Value.of(Fraction(1, 100))
        if k == 'mod':
            m = _integer(self.ev(node[2], env, pi), 'an integer modulus')
            if m < 1:
                # `7 \pmod{-3}`: a modulus is a positive integer in number theory; for m < 0 the remainder is 1 (least non-negative)
                # or -2 (floored division, the sign of the divisor): no reading is the notation's own (H5, 2026-11-26)
                raise NotExact('a modulus that is not a positive integer')
            a = node[1]
            if a[0] == '^':   # a^b mod m: by squaring, however large b is
                base = _integer(self.ev(a[1], env, pi))
                e = _integer(self.ev(a[2], env, pi))
                if e < 0 or e > 10 ** 18:
                    raise NotExact('a negative or huge exponent mod m')
                if base == 0 and e == 0:
                    raise NotExact('0 to the power 0')
                return Value.of(pow(base, e, m))
            # the least non-negative residue: for m > 0 the floored and the Euclidean remainder agree (`-7 mod 3` = 2)
            return Value.of(_integer(self.ev(a, env, pi)) % m)
        if k == '^':
            ex = node[2]
            if self.is_e(node[1]) and isinstance(ex, tuple) and ex[0] == 'log' and ex[1] == 'e' and ex[2] is None:
                v = self.ev(ex[3], env, pi)   # e^{\ln a} = a, a > 0
                if v.sign() <= 0:
                    raise NotExact('the log of a number not positive')
                return v
            return _power(self.ev(node[1], env, pi), self.ev(node[2], env, pi))
        if k == '!!':
            n = _integer(self.ev(node[1], env, pi))
            if not -1 <= n <= 60:
                raise NotExact('a double factorial out of reach')
            out = 1
            for j in range(n, 0, -2):
                out *= j
            return Value.of(out)
        if k == '!':
            n = _integer(self.ev(node[1], env, pi))
            if not 0 <= n <= 34:
                raise NotExact('a factorial past 34!')
            return Value.of(math.factorial(n))
        if k == 'sqrt':
            outer, self.decimal = self.decimal, False
            v = self.ev(node[1], env, pi)
            inner, self.decimal = self.decimal, outer or self.decimal
            idx = 2 if node[2] is None else _integer(self.ev(node[2], env, pi))
            out = _root(v, idx)
            if out.rational() is None:
                self.irrational = True
                self.decimal_root = self.decimal_root or inner   # `\sqrt{310.9666}`: a decimal under the root
            return out
        if k == 'binom':
            n, r = _integer(self.ev(node[1], env, pi)), _integer(self.ev(node[2], env, pi))
            if n < 0 or n > 10000:
                raise NotExact('a binomial out of reach')
            return Value.of(math.comb(n, r) if 0 <= r <= n else 0)
        if k == 'abs':
            v = self.ev(node[1], env, pi)
            return -v if v.sign() < 0 else v
        if k == 'floor':
            return self.ev(node[1], env, pi).floor()
        if k == 'ceil':
            return -((-self.ev(node[1], env, pi)).floor())
        if k == 'trig':
            if node[2] is not None and self.ev(node[2], env, pi).sign() < 0:
                # `\cos^{-1}(0)` is arccos 0 = pi/2 by the convention for inverse functions and 1/cos 0 = 1 as a power: refused (it put 1)
                raise NotExact('\\sin^{-1}: the inverse function or a reciprocal')
            out = _trig(node[1], self.angle(node[3], env))
            if node[2] is not None:
                out = _power(out, self.ev(node[2], env, pi))
            if out.rational() is None:
                self.irrational = True
            return out
        if k == 'log':
            if node[1] == 'e' and node[2] is None:   # `\ln e` = 1, `\ln e^3` = 3, `\ln e^{\sqrt 2}`: ln is the log base e
                a = node[3]
                if self.is_e(a):
                    return ONE
                if isinstance(a, tuple) and a[0] == '^' and self.is_e(a[1]):
                    return self.ev(a[2], env, pi)
            arg = self.ev(node[3], env, pi)
            if node[2] is not None:
                return _log(self.ev(node[2], env, pi), arg)
            if arg == ONE:
                return ZERO   # \ln 1, \log 1 in any base
            raise NotExact('a log whose base the text does not give')
        if k == 'big':
            _, op, var, lo, hi, body = node
            a, b = _integer(self.ev(lo, env, pi)), _integer(self.ev(hi, env, pi))
            if b - a + 1 > MOST_RANGE:
                raise NotExact('a range too long')
            if b < a - 1:
                # an upper end below the lower: empty (0 or 1, Iverson's convention) or the reversed range taken with the opposite sign
                # (the convention that keeps sum_a^b + sum_{b+1}^c = sum_a^c); b = a - 1 is empty under both
                raise NotExact('a range whose upper end is below its lower end')
            out = ZERO if op == 'sum' else ONE
            for j in range(a, b + 1):
                v = self.ev(body, dict(env, **{var: Value.of(j)}), pi)
                out = out + v if op == 'sum' else out * v
            return out
        raise NotExact(k)

    def is_e(self, node):
        return node == ('euler',) or (self.euler and node == ('var', 'e'))

    def angle(self, node, env):
        """The angle in degrees: pi stands in once as 180 and once as 360; the angle must scale with it or carry a degree mark."""
        has_pi = _has(node, 'pi')
        has_deg = _has(node, 'deg')
        if has_pi and has_deg:
            raise NotExact('pi and degrees in one angle')
        if has_pi:
            a = self.ev(node, env, Value.of(180))
            b = self.ev(node, env, Value.of(360))
            if b != a * Value.of(2):
                raise NotExact('an angle with a part apart from pi')
        elif has_deg:
            a = self.ev(node, env, Value.of(180))
        else:
            a = self.ev(node, env, None)
            if a != ZERO and not self.degrees:
                raise NotExact('an angle with no unit: degrees or radians')
        q = a.rational()
        if q is None:
            raise NotExact('an irrational angle')
        return q


def _has(node, kind):
    if not isinstance(node, tuple):
        return False
    if node[0] == kind:
        return True
    return any(_has(x, kind) for x in node[1:] if isinstance(x, tuple))


def _beyond_field(node):
    """The tree holds a value no exact field here holds: a root past the square root (`∛2`, `\\sqrt[4]{3}`) or a power by a fraction
    (`2^(1/3)`, `0.36^(1/4)`)."""
    if not isinstance(node, tuple):
        return False
    if node[0] == 'sqrt' and node[2] is not None:
        return True
    if node[0] == '^' and isinstance(node[2], tuple) and (node[2][0] in ('/', 'neg') or node[2][0] == 'num' and len(node[2]) > 2 and node[2][2]):
        return True
    return any(_beyond_field(x) for x in node[1:] if isinstance(x, tuple))


def _float_ev(node):
    """A float for the numeric nodes only (numbers, pi, + - * /, powers, roots, bars); None for anything else (a symbol, a call)."""
    k = node[0]
    if k == 'num':
        return float(node[1])
    if k == 'either':
        vals = [_float_ev(x) for x in node[1:]]
        if any(v is None for v in vals):
            return None
        return vals[0] if all(math.isclose(vals[0], v, rel_tol=1e-12, abs_tol=0.0) for v in vals) else None
    if k == 'pi':
        return math.pi
    if k in ('+', '-', '*', '/', '^'):
        a, b = _float_ev(node[1]), _float_ev(node[2])
        if a is None or b is None:
            return None
        if k == '+':
            return a + b
        if k == '-':
            return a - b
        if k == '*':
            return a * b
        if k == '/':
            return None if b == 0 else a / b
        if a < 0 and b != int(b):
            return None
        if a == 0 and b <= 0:
            return None   # 0^0 (two conventions) and 0 to a negative power (undefined), as _power
        return a ** b
    if k == 'neg':
        a = _float_ev(node[1])
        return None if a is None else -a
    if k == 'abs':
        a = _float_ev(node[1])
        return None if a is None else abs(a)
    if k == 'sqrt':
        a = _float_ev(node[1])
        n = 2 if node[2] is None else _float_ev(node[2])
        if a is None or n is None or n != int(n) or n < 2:
            return None
        if a < 0:
            return -((-a) ** (1 / n)) if int(n) % 2 else None
        return a ** (1 / n)
    return None


def _float_cut(tree, places):
    """The float value cut to `places` and marked `...`, or None where a float cannot settle the digits (near a cut, or too large)."""
    try:
        v = _float_ev(tree)
    except (OverflowError, ValueError, ZeroDivisionError):
        return None
    if v is None or not math.isfinite(v) or abs(v) > 1e9:
        return None
    scaled = abs(v) * 10 ** places
    if abs(scaled - round(scaled)) < 1e-9 * max(1.0, scaled):
        return None   # too near a cut for a float to say which side
    whole, frac = divmod(int(scaled), 10 ** places)
    return f"{'-' if v < 0 else ''}{whole}.{frac:0{places}d}..."


def decimal_value(text, degrees=False, places=4, latex=True):
    """The value cut to `places` and marked `...`, for what `evaluate` leaves to a decimal: a decimal under a root (`sqrt(1 +1.21)` =
    1.4866...), a decimal with pi (`1.530996 / \\pi` = 0.4873...). True as written whatever the model meant (#307: the General Style).
    None for anything else, and where the digits do not settle."""
    try:
        tree = _parse(text)
        if _deg_outside(tree):
            return None   # `30^\circ`: an angle, not a number (as evaluate)
        e = _Eval(degrees)
        value = e.ev(tree, {})
    except NotExact:
        return _float_cut(tree, places) if 'tree' in locals() and _beyond_field(tree) else None
    except (ValueError, ZeroDivisionError, OverflowError, RecursionError, KeyError, IndexError):
        return None
    if not (e.decimal and value.rational() is None and (e.decimal_root or value.has_pi())):
        return None
    try:
        lo, hi = value.interval(30)
    except NotExact:
        return None
    scale = 10 ** places
    cut = [int(abs(x) * scale) for x in (lo, hi)]
    if cut[0] != cut[1] or (lo < 0) != (hi < 0):
        return None
    whole, frac = divmod(cut[0], scale)
    decimal = f"{'-' if lo < 0 else ''}{whole}.{frac:0{places}d}"
    if not value.has_pi() and all(r <= 1000 for r, _ in value.t) and all(c.denominator <= 1000 and abs(c.numerator) <= 10 ** 6
                                                                           for c in value.t.values()):
        # a short exact form exists: both, each true (`\sqrt{264.5} = \frac{23\sqrt{2}}{2} \approx 16.2634`); the rounded digit goes
        # with `\approx`
        rounded = round((lo + hi) / 2 * scale)
        w, f = divmod(abs(rounded), scale)
        approx = f"{'-' if lo < 0 else ''}{w}.{f:0{places}d}"
        return f'{spell(value, latex)} \\approx {approx}' if latex else f'{spell(value, False)} ≈ {approx}'
    return decimal + '...'


def evaluate(text, degrees=False, euler=False):
    """The exact value of the whole text, or None. `degrees`: an angle with no unit is in degrees (`\\tan(45)`, `\\cot 135` in a text that
    works in degrees); without it only 0 has a unit-free value. `euler`: a bare `e` is Euler's number (`euler_free` of the text before):
    `\\ln e^3` = 3, `e^{\\ln 5}` = 5; `\\mathrm{e}` and `\\exp` always are."""
    try:
        tree = _parse(text)
        if _deg_outside(tree):
            # `30^\circ`, `90^\circ - 30^\circ`: an angle is no number; 30 degrees is 30 with the unit or pi/6 without it, and a bare
            # value is true under one reading only (H5, 2026-11-26). Inside a trig function's angle the sign is read (`\sin 30^\circ`)
            return None
        e = _Eval(degrees, euler)
        value = e.ev(tree, {})
        if e.decimal and value.rational() is None and (e.decimal_root or value.has_pi()):
            return None   # `\sqrt{310.9666}`, `1.530996 / \pi`: the model wants a decimal
        # decimals only as coefficients keep the root: `0.4 \cdot 50\sqrt{10} = 20\sqrt{10}`, `7√3 + 17.5√3 = 24.5√3` (#306 held-out: the
        # model wrote the exact root form at 89 of the 106 such `=` that have a number next, a decimal at 17)
        return value
    except (NotExact, ValueError, ZeroDivisionError, OverflowError, RecursionError, KeyError, IndexError):
        return None


# ---------------------------------------------------------------------------------------------------------------------------------
# Intervals: the decimal of a closed value no exact field here holds (e, a log, trig at any angle, a root past the square root)
# ---------------------------------------------------------------------------------------------------------------------------------
# Fixed-point interval arithmetic. A number is a pair of integers (lo, hi) with lo / 2^W <= x <= hi / 2^W. Every operation rounds lo
# down and hi up, and every series adds a bound on the terms it leaves out, so the pair always holds the true value: no digit is
# guessed. approx_put asks at a growing W and gives a digit only where both ends of the pair round to the same decimal.

# `e` named as something else in the text: `e = ...`, `e \in`, `a, b, c, d, e`, `let e`, the eccentricity. There a bare e is that thing
_E_NAMED = re.compile(r'(?<![A-Za-z\\])e\s*(?:=|:=|\\coloneqq|\\in\b|∈|\\[lg]eq?\b|\\neq?\b|<|>|≤|≥|≠|,\s*[a-df-z]\b)'
                      r'|(?<![A-Za-z\\])[a-df-z]\s*,\s*e(?![A-Za-z^_])'
                      r'|\b(?:let|where|with|and|for|set|edge|edges|vertex|element|digit|digits|eccentricity)\s+\$?\s*e(?![A-Za-z^_])'
                      r'|\beccentricit|(?<![A-Za-z\\])e\s*\(|(?<![A-Za-z\\])e_\{?[A-Za-z0-9]')


def euler_free(context):
    """True when a bare `e` in an expression is Euler's number: the text names no `e` of its own (a variable, a vertex, an edge, the
    eccentricity, a digit, an index `e_1`). `\\mathrm{e}` and `\\exp` are Euler's number whatever the text says."""
    return _E_NAMED.search(context) is None


_MOST_BITS = 3400   # past 2^3400 (about 10^1000) a value is no step of a calculation


def _fi(x, w):
    n, d = x.numerator << w, x.denominator
    return n // d, -((-n) // d)


def _fadd(a, b):
    return a[0] + b[0], a[1] + b[1]


def _fneg(a):
    return -a[1], -a[0]


def _check(a, w):
    if max(abs(a[0]), abs(a[1])).bit_length() > w + _MOST_BITS:
        raise NotExact('too large')
    return a


def _fmul(a, b, w):
    ps = (a[0] * b[0], a[0] * b[1], a[1] * b[0], a[1] * b[1])
    return _check((min(ps) >> w, -((-max(ps)) >> w)), w)


def _fdiv(a, b, w):
    if b[0] <= 0 <= b[1]:
        raise NotExact('a divisor that may be 0')
    qs = [(x << w, y) for x in a for y in b]
    return _check((min(p // q for p, q in qs), max(-((-p) // q) for p, q in qs)), w)


def _fint_div(a, m):
    """a / m for an integer m > 0."""
    return a[0] // m, -((-a[1]) // m)


def _fabs(a):
    if a[0] >= 0:
        return a
    if a[1] <= 0:
        return _fneg(a)
    return 0, max(-a[0], a[1])


def _fpow(a, n, w):
    if n < 0:
        return _fdiv((1 << w, 1 << w), _fpow(a, -n, w), w)
    if n % 2 == 0:
        a = _fabs(a)   # an even power of an interval around 0 is no less than 0
    out = (1 << w, 1 << w)
    while n:
        if n & 1:
            out = _fmul(out, a, w)
        n >>= 1
        if n:
            a = _fmul(a, a, w)
    return out


def _iroot(n, k):
    """floor(n^(1/k)) of an integer n >= 0."""
    if n < 2:
        return n
    x = 1 << ((n.bit_length() + k - 1) // k)
    while True:
        y = ((k - 1) * x + n // x ** (k - 1)) // k
        if y >= x:
            break
        x = y
    while x ** k > n:
        x -= 1
    while (x + 1) ** k <= n:
        x += 1
    return x


def _froot(a, k, w):
    if k < 2 or k > 64:
        raise NotExact('a root index out of reach')
    if a[1] < 0 and k % 2:
        return _fneg(_froot(_fneg(a), k, w))
    if a[0] < 0:
        raise NotExact('the root of a value that may be negative')
    lo = _iroot(a[0] << (w * (k - 1)), k)
    n = a[1] << (w * (k - 1))
    r = _iroot(n, k)
    return lo, r if r ** k == n else r + 1


@functools.lru_cache(maxsize=64)
def _atan_inv(n, w):
    """atan(1/n), n >= 2: an alternating series of falling terms, so what it leaves out is under its next term."""
    one = 1 << w
    p = _fint_div((one, one), n)
    total, i = (0, 0), 0
    while True:
        t = _fint_div(p, 2 * i + 1)
        total = _fadd(total, t if i % 2 == 0 else _fneg(t))
        p = _fint_div(p, n * n)
        i += 1
        if p[1] <= 1:
            return total[0] - 2, total[1] + 2


@functools.lru_cache(maxsize=64)
def _pi(w):
    """Machin: pi = 16 atan(1/5) - 4 atan(1/239)."""
    a, b = _atan_inv(5, w), _atan_inv(239, w)
    return 16 * a[0] - 4 * b[1], 16 * a[1] - 4 * b[0]


def _atanh_q(z, w):
    """atanh z for a rational 0 <= z <= 1/3: z + z^3/3 + ...; the terms left out are under 9/8 of the next."""
    zf = _fi(z, w)
    z2 = _fmul(zf, zf, w)
    p, total, i = zf, (0, 0), 0
    while True:
        total = _fadd(total, _fint_div(p, 2 * i + 1))
        p = _fmul(p, z2, w)
        i += 1
        if p[1] <= 1:
            return total[0], total[1] + 2


@functools.lru_cache(maxsize=64)
def _ln2(w):
    a = _atanh_q(Fraction(1, 3), w)
    return 2 * a[0], 2 * a[1]


def _fln_q(x, w):
    """ln x for a rational x > 0: x = m 2^k with 1 <= m < 2, ln x = k ln 2 + 2 atanh((m - 1)/(m + 1))."""
    k = x.numerator.bit_length() - x.denominator.bit_length()
    m = x / Fraction(2) ** k
    while m >= 2:
        m, k = m / 2, k + 1
    while m < 1:
        m, k = m * 2, k - 1
    a = _atanh_q((m - 1) / (m + 1), w)
    l2 = _ln2(w)
    kl = (k * l2[0], k * l2[1]) if k >= 0 else (k * l2[1], k * l2[0])
    return 2 * a[0] + kl[0], 2 * a[1] + kl[1]


def _fln(a, w):
    if a[0] <= 0:
        raise NotExact('the log of a value that may not be positive')
    return _fln_q(Fraction(a[0], 1 << w), w)[0], _fln_q(Fraction(a[1], 1 << w), w)[1]


def _fexp_q(x, w):
    """e^x for a rational x: e^y with y = x / 2^s <= 1/16 by its series (the terms left out are under 16/15 of the next), squared s
    times; e^-x = 1 / e^x."""
    one = 1 << w
    if x == 0:
        return one, one
    if x < 0:
        return _fdiv((one, one), _fexp_q(-x, w), w)
    if x > 2300:
        raise NotExact('too large')
    s = 0
    while x > Fraction(1, 16) * 2 ** s:
        s += 1
    yf = _fi(x / 2 ** s, w)
    term, total, i = (one, one), (0, 0), 0
    while True:
        total = _fadd(total, term)
        i += 1
        term = _fint_div(_fmul(term, yf, w), i)
        if term[1] <= 1:
            total = (total[0], total[1] + 2)
            break
    for _ in range(s):
        total = _fmul(total, total, w)
    return total


def _fexp(a, w):
    return _fexp_q(Fraction(a[0], 1 << w), w)[0], _fexp_q(Fraction(a[1], 1 << w), w)[1]


def _sincos_q(d, w, which):
    """sin or cos of a rational |d| <= 4 by its series; past the 9th power the terms fall and alternate, so what is left out is under the
    next term."""
    one = 1 << w
    df = _fi(d, w)
    d2 = _fmul(df, df, w)
    term, k = (df, 1) if which == 'sin' else ((one, one), 0)
    total = (0, 0)
    while True:
        total = _fadd(total, term)
        term = _fneg(_fint_div(_fmul(term, d2, w), (k + 1) * (k + 2)))
        k += 2
        if k > 9 and max(abs(term[0]), abs(term[1])) <= 1:
            return total[0] - 2, total[1] + 2


def _fsincos(a, w, which):
    """sin or cos over the interval a (radians): moved by a multiple of 2 pi to within pi of 0, then the values at its two ends, which hold
    every value between them when no turning point (sin: +-pi/2; cos: 0, +-pi) can lie inside it."""
    mid = float(Fraction(a[0] + a[1], 2 << w))
    if abs(mid) > 10 ** 6:
        raise NotExact('an angle too large')
    p = _pi(w)
    k = round(mid / (2 * math.pi))
    shift = (2 * k * p[0], 2 * k * p[1]) if k >= 0 else (2 * k * p[1], 2 * k * p[0])
    y = (a[0] - shift[1], a[1] - shift[0])
    if y[0] < -(4 << w) or y[1] > (4 << w):
        raise NotExact('an angle the reduction did not bring near 0')
    half = (p[0] // 2, -((-p[1]) // 2))
    turns = [half, _fneg(half)] if which == 'sin' else [(0, 0), p, _fneg(p)]
    for c in turns:
        if not (y[1] < c[0] or y[0] > c[1]):
            raise NotExact('an angle at a turning point')
    lo = _sincos_q(Fraction(y[0], 1 << w), w, which)
    hi = _sincos_q(Fraction(y[1], 1 << w), w, which)
    return min(lo[0], hi[0]), max(lo[1], hi[1])


def _fvalue(v, w):
    """The interval of an exact Value: rational coefficients times square roots times powers of pi."""
    out = (0, 0)
    for (r, k), c in v.t.items():
        t = _fi(c, w)
        if r != 1:
            t = _fmul(t, _froot(_fi(Fraction(r), w), 2, w), w)
        if k:
            t = _fmul(t, _fpow(_pi(w), k, w), w)
        out = _fadd(out, t)
    return out


def _deg_outside(node, angle=False):
    """A degree sign outside the angle of a trig function: `30^\\circ + 1` is no number."""
    if not isinstance(node, tuple) or not node:
        return False
    if node[0] == 'deg' and not angle:
        return True
    if node[0] == 'trig':
        return _deg_outside(node[2]) or _deg_outside(node[3], True)
    return any(_deg_outside(x, angle) for x in node[1:] if isinstance(x, tuple))


def _strip_deg(node):
    if not isinstance(node, tuple) or not node:
        return node
    if node[0] == 'deg':
        return _strip_deg(node[1])
    return tuple(_strip_deg(x) if isinstance(x, tuple) else x for x in node)


class _Approx:
    """The interval of a tree at the scale 2^W. An exact value first (its interval is as narrow as W allows); else each node by its own
    rule. Angles: with pi in them, radians; with a degree sign, degrees; with neither, radians, unless the text works in degrees, where a
    bare angle reads both ways and is refused."""

    def __init__(self, w, degree_context=False, euler=False):
        self.w, self.degree_context, self.euler = w, degree_context, euler

    def exact(self, node):
        try:
            return _Eval(False, self.euler).ev(node, {})
        except (NotExact, ValueError, ZeroDivisionError, OverflowError, RecursionError, KeyError, IndexError):
            return None

    def rational(self, node):
        v = self.exact(node)
        return None if v is None else v.rational()

    def iv(self, node):
        w = self.w
        v = self.exact(node)
        if v is not None:
            return _fvalue(v, w)
        k = node[0]
        if k == 'pi':
            return _pi(w)
        if k == 'euler' or (k == 'var' and node[1] == 'e' and self.euler):
            return _fexp_q(Fraction(1), w)
        if k in ('+', '-'):
            a, b = self.iv(node[1]), self.iv(node[2])
            return _fadd(a, b if k == '+' else _fneg(b))
        if k == 'neg':
            return _fneg(self.iv(node[1]))
        if k == '*':
            return _fmul(self.iv(node[1]), self.iv(node[2]), w)
        if k == '/':
            return _fdiv(self.iv(node[1]), self.iv(node[2]), w)
        if k == '%':
            return _fint_div(self.iv(node[1]), 100)
        if k == '^':
            return self.power(node[1], node[2])
        if k == 'sqrt':
            index = 2 if node[2] is None else self.rational(node[2])
            if index is None or index.denominator != 1:
                raise NotExact('a root index that is no integer')
            return _froot(self.iv(node[1]), int(index), w)
        if k == 'abs':
            return _fabs(self.iv(node[1]))
        if k in ('floor', 'ceil'):
            a = self.iv(node[1])
            ends = (a[0] >> w, a[1] >> w) if k == 'floor' else (-((-a[0]) >> w), -((-a[1]) >> w))
            if ends[0] != ends[1]:
                raise NotExact('a floor the digits do not settle')
            return ends[0] << w, ends[0] << w
        if k == 'trig':
            return self.trig(node)
        if k == 'log':
            _, kind, base, arg = node
            a = self.iv(arg)
            if kind == 'e' and base is None:
                return _fln(a, w)
            if kind is None and base is not None:
                return _fdiv(_fln(a, w), _fln(self.iv(base), w), w)
            raise NotExact('a log whose base the text does not give')   # `\log 5`: base 10 or e; `\lg`: 10 or 2
        raise NotExact(k)   # a symbol, `!`, a binomial, mod, a sum over a range, two readings: exact or nothing

    def power(self, base, exponent):
        w = self.w
        if base == ('euler',) or (self.euler and base == ('var', 'e')):
            return _fexp(self.iv(exponent), w)
        q = self.rational(exponent)
        if q is not None and q.denominator == 1 and abs(q) <= 4096:
            b = self.iv(base)
            if q <= 0 and b[0] <= 0 <= b[1]:
                raise NotExact('a base that may be 0 to the power 0 or a negative power')   # 0^0: two conventions (as _power)
            return _fpow(b, int(q), w)   # the size of the result is bounded by _check
        if q is not None and q.denominator <= 64 and abs(q.numerator) <= 4096:
            b = self.iv(base)
            if b[0] <= 0:
                raise NotExact('a fractional power of a value that may not be positive')
            return _fpow(_froot(b, q.denominator, w), q.numerator, w)
        b = self.iv(base)   # `1.05^{12.5}`, `2^{\sqrt 2}`: e^{x ln b}, b > 0
        if b[0] <= 0:
            raise NotExact('an irrational power of a value that may not be positive')
        return _fexp(_fmul(self.iv(exponent), _fln(b, w), w), w)

    def trig(self, node):
        w = self.w
        _, name, power, arg = node
        n = None
        if power is not None:
            q = self.rational(power)
            if q is None or q < 0 or q.denominator != 1 or q > 64:
                raise NotExact('\\sin^{-1}: the inverse function or a reciprocal')
            n = int(q)
        has_pi, has_deg = _has(arg, 'pi'), _has(arg, 'deg')
        if has_pi and has_deg:
            raise NotExact('pi and degrees in one angle')
        if has_deg:
            if _has(arg, 'trig') or _has(arg, 'log'):
                raise NotExact('a function inside an angle in degrees')
            p = _pi(w)
            angle = _fint_div(_fmul(self.iv(_strip_deg(arg)), p, w), 180)
        elif has_pi or not self.degree_context:
            angle = self.iv(arg)
        else:
            raise NotExact('an angle with no unit in a text that works in degrees')
        if name in ('sin', 'csc'):
            out = _fsincos(angle, w, 'sin')
        elif name in ('cos', 'sec'):
            out = _fsincos(angle, w, 'cos')
        else:
            s, c = _fsincos(angle, w, 'sin'), _fsincos(angle, w, 'cos')
            out = _fdiv(s, c, w) if name == 'tan' else _fdiv(c, s, w)
        if name in ('csc', 'sec'):
            out = _fdiv((1 << w, 1 << w), out, w)
        return out if n is None else _fpow(out, n, w)


def closed_tree(text):
    """The tree of a closed expression (exactexpr's grammar, its refusals of two readings included), or None."""
    try:
        return _parse(text)
    except (NotExact, ValueError, ZeroDivisionError, OverflowError, RecursionError, KeyError, IndexError):
        return None


def closed_exact(tree, euler=False):
    """The exact Value of a tree, angles with no unit refused, or None."""
    if _deg_outside(tree):
        return None
    return _Approx(0, False, euler).exact(tree)


def closed_interval(tree, bits, degree_context=False, euler=False):
    """(lo, hi) Fractions that hold the value of the tree, at the scale 2^bits, or None when it has none (a symbol, an angle whose unit
    the text leaves open, a log of a negative, a degree sign outside an angle, too large)."""
    if _deg_outside(tree):
        return None
    try:
        lo, hi = _Approx(bits, degree_context, euler).iv(tree)
    except (NotExact, ValueError, ZeroDivisionError, OverflowError, RecursionError, KeyError, IndexError):
        return None
    return Fraction(lo, 1 << bits), Fraction(hi, 1 << bits)


# ---------------------------------------------------------------------------------------------------------------------------------
# Spelling
# ---------------------------------------------------------------------------------------------------------------------------------

def _times_pi(g, k, latex):
    """`g pi^k` spelled, g with no pi in it: `\\frac{3\\pi}{4}`, `3π/4`, `(1 + \\sqrt{2})\\pi`, `\\frac{128}{\\pi}`."""
    s = spell(g, latex)
    if k == 0:
        return s
    sym = '\\pi' if latex else 'π'
    if abs(k) > 1:
        sym = f'\\pi^{{{abs(k)}}}' if latex else f'π^{abs(k)}'
    q = g.rational()
    if q is not None:
        sign, a, d = '-' if q < 0 else '', abs(q.numerator), q.denominator
        if k > 0:
            num = sym if a == 1 else f'{a}{sym}'
            return sign + num if d == 1 else (f'{sign}\\frac{{{num}}}{{{d}}}' if latex else f'{sign}{num}/{d}')
        den = sym if d == 1 else f'{d}{sym}'
        return f'{sign}\\frac{{{a}}}{{{den}}}' if latex else f'{sign}{a}/' + (den if d == 1 else f'({den})')
    if len(g.t) == 1 and k > 0:   # one root: `\frac{36\sqrt{5}\pi}{25}`, `36*sqrt(5)*π/25`
        ((r, _), c), = g.t.items()
        sign, a, d = '-' if c < 0 else '', abs(c.numerator), c.denominator
        root = f'\\sqrt{{{r}}}' if latex else f'sqrt({r})'
        num = (f'{a}' if a != 1 else '') + (root + sym if latex else root + '*' + sym)
        if not latex and a != 1:
            num = f'{a}*{root}*{sym}'
        return sign + num if d == 1 else (f'{sign}\\frac{{{num}}}{{{d}}}' if latex else f'{sign}{num}/{d}')
    single = ' ' not in s and '/' not in s and not s.startswith(('\\frac', '-\\frac'))
    if k > 0:
        if latex:
            return f'{s}{sym}' if single else f'({s}){sym}'
        return f'{s}*{sym}' if single else f'({s})*{sym}'
    return f'\\frac{{{s}}}{{{sym}}}' if latex else f'({s})/{sym}'


def _terminates(c):
    d = c.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d == 1


def spell(value, latex=True, decimal=False):
    """One spelling per value: rational part first, then the roots by radicand; a common denominator under one fraction bar. `decimal`:
    the text works in decimals, so coefficients that terminate are written as decimals."""
    q = value.rational()
    if q is not None:
        return mathexpr.spelled(q)
    if value.has_pi():
        groups = {}
        for (r, k), c in value.t.items():
            groups.setdefault(k, {})[(r, 0)] = c
        # the part with no pi first, then pi, pi^2, ..., then 1/pi: `\frac{\pi}{12}`, `5 + \frac{\pi}{4}`, `\frac{128}{\pi}`
        order = sorted(groups, key=lambda k: (k != 0, k < 0, abs(k)))
        text = ''
        for k in order:
            part = _times_pi(Value(groups[k]), k, latex)
            text = part if not text else text + (' - ' + part[1:] if part.startswith('-') else ' + ' + part)
        return text
    if all(c < 0 for c in value.t.values()):   # `-\frac{1 + \sqrt{5}}{4}`; with no denominator `-2 - \sqrt{3}` below
        inner = spell(-value, latex)
        if latex and inner.startswith('\\frac'):
            return '-' + inner
        if not latex and '/' in inner:
            return f'-({inner})' if ' ' in inner else '-' + inner
    terms = sorted((r, c) for (r, _), c in value.t.items())   # no pi here: the radicand alone
    if decimal and all(_terminates(c) for _, c in terms):
        # the text works in decimals: `24.5\sqrt{3}`, not `\frac{49\sqrt{3}}{2}` (`7√3 + 17.5√3 = 24.5√3`, #306 held-out)
        parts = []
        for r, c in terms:
            a = mathexpr.spelled(abs(c))
            root = f'\\sqrt{{{r}}}' if latex else f'sqrt({r})'
            body = a if r == 1 else (root if a == '1' else (f'{a}{root}' if latex else f'{a}*{root}'))
            parts.append(('-' if c < 0 else '+', body))
        lead = next((j for j, (sign, _) in enumerate(parts) if sign == '+'), 0)
        parts = [parts[lead]] + parts[:lead] + parts[lead + 1:]
        text = ('-' if parts[0][0] == '-' else '') + parts[0][1]
        for sign, body in parts[1:]:
            text += f' {sign} {body}'
        return text
    den = 1
    for _, c in terms:
        den = den * c.denominator // math.gcd(den, c.denominator)
    parts = []
    for r, c in terms:
        n = c * den
        assert n.denominator == 1
        n = int(n)
        if r == 1:
            body = str(abs(n))
        else:
            root = f'\\sqrt{{{r}}}' if latex else f'sqrt({r})'
            body = root if abs(n) == 1 else (f'{abs(n)}{root}' if latex else f'{abs(n)}*{root}')
        parts.append(('-' if n < 0 else '+', body))
    lead = next((j for j, (sign, _) in enumerate(parts) if sign == '+'), 0)
    parts = [parts[lead]] + parts[:lead] + parts[lead + 1:]   # `\sqrt{2} - 1`, as a model writes it, not `-1 + \sqrt{2}`
    text = ('-' if parts[0][0] == '-' else '') + parts[0][1]
    for sign, body in parts[1:]:
        text += f' {sign} {body}'
    if den == 1:
        return text
    if len(parts) == 1:
        sign, body = parts[0]
        lead = '-' if sign == '-' else ''
        return f'{lead}\\frac{{{body}}}{{{den}}}' if latex else f'{lead}{body}/{den}'
    return f'\\frac{{{text}}}{{{den}}}' if latex else f'({text})/{den}'
