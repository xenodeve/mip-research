"""The ambiguity grammar (master plan C8): every parse of an expression as a model writes it (plain text and LaTeX), and the exact value of each.

An expression whose parses give more than one value has two readings, and no value is true under every reading: MIP's readers refuse it
(`docs/compute.md`, "Two readings, one value or none"). The cases found one at a time (`8/4 * 10^2`, `6/2(1+2)`, `2^2!`, `\\pi(20)`,
`\\left(\\frac{3}{5}\\right)`) are found here by enumeration: the grammar is permissive, and at every place where the notation itself allows two
readings the parser forks. Each fork is named (`READINGS`), so a two-valued expression says which notation made it so.

This module shares no code with `mathexpr`, `exactexpr` or `second_eval`: it is what they are compared against. Standard library only.

How it works. The parser is an ordinary recursive descent that asks `choose(tag, options)` at each fork. The enumerator runs it once per
sequence of choices (an odometer over the choices actually met), so every parse is produced exactly once. A convention a text uses once
(the angle unit, the base of `\\log`, `mod`'s precedence, the comma) is chosen once per parse, not per occurrence.

Values are exact: a polynomial with rational coefficients over atoms. An atom is a prime to a rational power in (0, 1) (so `\\sqrt{12}` is
2 * 3^(1/2), and two radical values are equal exactly when their forms are), pi, a letter (a free symbol), or a tagged term this module
cannot reduce (`\\sin 1`, `\\ln 3`, a cut decimal, an undefined function). Distinct forms over primes, pi and letters are distinct values.
Where a tagged term is involved, distinct forms might still be equal by an identity; there a double-precision evaluation may only prove
the two values different (they differ by more than 1e-9 relative); otherwise the result is "undecided". No equality is ever decided by a
float.

analyse(text) -> Analysis       status 'one' | 'many' | 'undecided' | 'outside', the distinct values, which readings made them differ
ambiguous(text) -> bool         status 'many'
READINGS                        every fork: its name, its options (the first is the primary reading), its class
"""
import math
import re
from fractions import Fraction

# --------------------------------------------------------------------------------------------------------------------- the forks

# class 'two readings': both readings are in standard use and neither is a convention the developer could pick; a reader refuses.
# class 'convention': a reading that a stated convention settles (`-3^2` = -9, `\\log` base 10, ...): listed for the developer, not decided here.
READINGS = {
    'product with no sign after a division': (('left to right', 'the product first'), 'two readings',
                                              '`6/2(1+2)` is 9 or 1; `1/2x` is x/2 or 1/(2x)'),
    'scientific number after a division': (('left to right', 'one scientific number'), 'two readings',
                                           '`8/4 \\times 10^2` is 200 or 1/50'),
    'factorial after a power': (('on the exponent', 'on the power'), 'two readings', '`2^3!` is 2^6 = 64 or 8! = 40320'),
    'power after a degree sign': (('on the value before', 'on the angle', 'on the number'), 'two readings',
                                  '`\\sin 30^\\circ^2` is (sin 30°)^2 = 1/4, sin((30°)^2) or sin((30^2)°) = 0'),
    'percent after a power': (('on the power', 'on the exponent'), 'two readings', '`2^{10}%` is 1024/100 or 2^(1/10)'),
    'mixed number or a product': (('product', 'mixed number'), 'two readings', '`2\\frac{1}{2}` is 1 or 5/2'),
    '\\pi before a bracket': (('product', 'prime counting function'), 'two readings', '`\\pi(20)` is 20 pi or 8'),
    'letter before a bracket': (('product', 'function'), 'two readings', '`f(3)` is 3f or a value of f'),
    'bracketed fraction alone: Legendre/Jacobi symbol': (('fraction', 'symbol'), 'two readings', '`\\left(\\frac{3}{5}\\right)` is 3/5 or -1'),
    'absolute value bars': (('close', 'open a nested one'), 'two readings', '`|2|-3|4|` is -10 or 24'),
    'double factorial': (('double factorial', 'factorial of the factorial'), 'convention', '`3!!` is 3 or 720'),
    'minus before a power': (('minus of the power', 'power of the negative'), 'convention', '`-3^2` is -9 or 9'),
    'power tower': (('from the top', 'from the bottom'), 'convention', '`2^3^2` is 512 or 64'),
    'percent after a division': (('on the number', 'on the quotient'), 'convention', '`1/2%` is 50 or 1/200'),
    'percent before a power': (('power of the percent', 'percent of the power'), 'convention', '`3%^2` is 9/10000 or 9/100'),
    'percent sign between two numbers': (('percent', 'remainder (modulo)'), 'convention', '`7 % 3` is 21/100 or 1'),
    'mod binding': (('at the product level, left to right', 'over the whole sides'), 'convention', '`7 mod 3 x 2` is 2 or 1'),
    'e notation': (('scientific number', 'the letter e'), 'convention', '`2e-3` is 0.002 or 2e - 3'),
    'comma between digits': (('thousands separator', 'decimal comma', 'list separator'), 'convention', '`1,234` is 1234, 1.234 or (1, 234)'),
    'braced comma between digits': (('thousands separator', 'decimal comma'), 'convention', '`1{,}5` is 1.5; `1{,}000` 1000 or 1'),
    'space between digit groups': (('product', 'one number'), 'convention', '`1 000` is 0 or 1000'),
    'middle dot between digits': (('times sign', 'decimal point'), 'convention', '`2·5` is 10 or 2.5'),
    'x between two numbers': (('times sign', 'a letter'), 'convention', '`2 x 3` is 6 or 6x'),
    'decimal followed by dots': (('cut decimal', 'repeating decimal'), 'convention', '`0.333...` is about 0.333 or 1/3'),
    '\\frac without braces': (('TeX (one digit each)', 'other split'), 'convention', '`\\frac123` is (1/2)3, 1/23 or 12/3'),
    '\\sqrt without braces': (('TeX (one token)', 'the whole number', 'the product that follows'), 'convention',
                              '`\\sqrt 12` is 2 (TeX: sqrt(1) 2) or 2 sqrt 3'),
    'radical sign over a product': (('the number only', 'the product that follows'), 'convention', '`√2x` is x sqrt 2 or sqrt(2x)'),
    'exponent without braces': (('the whole number', 'its first character (TeX)'), 'convention', '`2^10` in LaTeX is 1024 or 2^1 0 = 0'),
    'subscript without braces': (('the whole number', 'its first digit (TeX)'), 'convention', '`\\log_28` is log base 28 or log_2 8 = 3'),
    'exponent over a product with no sign': (('exponent only', 'over the product'), 'convention', '`2^3(4)` is 32 or 2^12'),
    'function argument without brackets': (('the product that follows', 'the first factor only', 'the first atom only'), 'convention',
                                           '`\\sin 2\\pi` is 0 or pi sin 2; `\\sin x^2` is sin(x^2) or (sin x)^2'),
    'trig function to the power -1': (('inverse function', 'reciprocal'), 'convention', '`\\sin^{-1}(1/2)` is pi/6 or 2'),
    'angle unit when none is written': (('radians', 'degrees'), 'convention', '`\\sin 30` is sin(30 rad) or 1/2; `\\arcsin(1/2)` pi/6 or 30'),
    'log without a base': (('10', 'e', '2'), 'convention', '`\\log 100` is 2, ln 100 or log_2 100'),
    'lg without a base': (('10', '2'), 'convention', '`\\lg 8` is log_10 8 or 3'),
    'bracketed fraction inside an expression: symbol': (('fraction', 'symbol'), 'convention', '`2\\left(\\frac{3}{5}\\right)` is 6/5 or -2'),
    'plain bracketed fraction alone: symbol': (('fraction', 'symbol'), 'convention', '`(3/5)` is 3/5 or the Legendre symbol -1'),
    'two slashes': (('left to right', 'right to left'), 'convention', '`1/2/3` is 1/6 or 3/2'),
}

# Bounds. Every one is a cost bound fixed when the module was written, before any differential or stored data was read; none was tuned
# on results. Past a bound a reading is "not held" (status 'undecided'), never given a value, so a bound can only lose reach, never
# make a wrong value. Source of each number:
#   MOST_RUNS 4096      parses per expression: 2^12, twelve binary forks in one expression; past that the enumeration is the cost
#   MOST_BITS 4000      bits in a coefficient (about 1,200 digits): cost of Fraction arithmetic; mathexpr.LIMIT is 10^40, far below
#   MOST_TERMS 64       terms of a value: 2^6, a product of six two-term sums; cost of the term-by-term product
#   MOST_FACTORIAL 400  400! has about 2,900 bits, inside MOST_BITS
#   MOST_FACTOR 10^12   a cofactor left after trial division to 10^6 is prime when below (10^6)^2 = 10^12 (mathematics)
#   10^30 (in _factor)  numbers past it are not factored (trial division to 10^6 cannot finish them): cost
#   64 (power of a sum) multiplications of a multi-term value: cost, as MOST_TERMS
#   400 (e notation)    |k| in `2e-k`: 10^400 is past MOST_BITS
#   10^6 (prime count)  the sieve's length: cost (about 1 MB)
#   2000 (\binom)       n in a binomial: cost
#   1e-9 (same())       relative gap a double must show to prove two tagged values different; double rounding over a few operations is
#                       below 1e-12, so the margin is three orders wide (numerics; it never decides an equality)
MOST_RUNS = 4096
MOST_BITS = 4000
MOST_TERMS = 64
MOST_FACTORIAL = 400
MOST_FACTOR = 10 ** 12


class _Fail(Exception):
    """This sequence of choices gives no parse (or the reading means nothing: a division by zero, (-3)!)."""


class _Outside(Exception):
    """Notation this grammar does not read: the expression is outside it."""


class Unknown(Exception):
    """A value this module cannot hold exactly (too large, a factor it cannot find)."""


# --------------------------------------------------------------------------------------------------------------------- exact values

def _factor(n):
    """{prime: exponent} of a positive integer, or Unknown when a cofactor past MOST_FACTOR is left after trial division to 10^6."""
    if n > 10 ** 30:
        raise Unknown('a number too large to factor')
    out = {}
    for p in (2, 3, 5):
        while n % p == 0:
            out[p] = out.get(p, 0) + 1
            n //= p
    d, step = 7, 0
    steps = (4, 2, 4, 2, 4, 6, 2, 6)
    while d * d <= n and d <= 10 ** 6:
        while n % d == 0:
            out[d] = out.get(d, 0) + 1
            n //= d
        d += steps[step % 8]
        step += 1
    if n > 1:
        if n > MOST_FACTOR and d * d <= n:
            raise Unknown('a factor too large')
        out[n] = out.get(n, 0) + 1
    return out


# atoms: ('p', prime) with exponent a Fraction in (0, 1); ('pi',), ('v', name), ('t', kind, key) with an integer exponent
_TAGGED_FLOAT = {}
_INDEPENDENT = ('p', 'pi', 'v')


def _var_float(name):
    h = 0
    for ch in name:
        h = (h * 131 + ord(ch)) % 1000003
    return 0.5 + (h % 997) / 1013.0 + 0.0137 * len(name)


def _atom_float(atom):
    if atom[0] == 'p':
        return float(atom[1])
    if atom[0] == 'pi':
        return math.pi
    if atom[0] == 'v':
        return _var_float(atom[1])
    return _TAGGED_FLOAT.get(atom, float('nan'))


def _fold(mono_dict):
    """A monomial dict -> (rational factor, canonical monomial tuple): a prime's exponent is brought into [0, 1)."""
    c = Fraction(1)
    items = []
    for atom, e in mono_dict.items():
        if atom[0] == 'p':
            whole = math.floor(e)
            if abs(whole) * atom[1].bit_length() > MOST_BITS:
                raise Unknown('too large')
            if whole:
                c *= Fraction(atom[1]) ** whole
                e = e - whole
        if e:
            items.append((atom, e))
    items.sort(key=repr)
    return c, tuple(items)


class Num:
    """Sum of rational coefficient x monomial. Two Nums whose atoms are all primes, pi and letters are equal exactly when their terms are."""
    __slots__ = ('t',)

    def __init__(self, terms):
        t = {m: c for m, c in terms.items() if c}
        if len(t) > MOST_TERMS:
            raise Unknown('too many terms')
        for c in t.values():
            if c.numerator.bit_length() > MOST_BITS or c.denominator.bit_length() > MOST_BITS:
                raise Unknown('too large')
        self.t = t

    @staticmethod
    def of(x):
        return Num({(): Fraction(x)})

    @staticmethod
    def atom(a, e=1):
        c, m = _fold({a: Fraction(e) if a[0] == 'p' else e})
        return Num({m: c})

    def rational(self):
        if not self.t:
            return Fraction(0)
        if set(self.t) == {()}:
            return self.t[()]
        return None

    def atoms(self):
        return {a for m in self.t for a, _ in m}

    def kind(self):
        """'rational', 'field' (radicals and pi), 'symbolic' (a letter or an undefined function), 'other' (a tagged term)"""
        atoms = self.atoms()
        if not atoms:
            return 'rational'
        if any(a[0] == 'v' or (a[0] == 't' and a[1] == 'ufn') for a in atoms):
            return 'symbolic'
        if all(a[0] in ('p', 'pi') for a in atoms):
            return 'field'
        return 'other'

    def key(self):
        return tuple(sorted(((m, c) for m, c in self.t.items()), key=repr))

    def __eq__(self, other):
        return isinstance(other, Num) and self.t == other.t

    def __hash__(self):
        return hash(frozenset(self.t.items()))

    def __float__(self):
        s = 0.0
        for m, c in self.t.items():
            x = float(c)
            for a, e in m:
                x *= _atom_float(a) ** float(e)
            s += x
        return s

    def __add__(self, o):
        t = dict(self.t)
        for m, c in o.t.items():
            t[m] = t.get(m, 0) + c
        return Num(t)

    def __neg__(self):
        return Num({m: -c for m, c in self.t.items()})

    def __sub__(self, o):
        return self + (-o)

    def __mul__(self, o):
        t = {}
        for m1, c1 in self.t.items():
            for m2, c2 in o.t.items():
                d = dict(m1)
                for a, e in m2:
                    d[a] = d.get(a, 0) + e
                f, m = _fold(d)
                t[m] = t.get(m, 0) + c1 * c2 * f
        return Num(t)

    def single(self):
        return len(self.t) == 1

    def inverse(self):
        if not self.t:
            raise _Fail('division by zero')
        if self.single():
            (m, c), = self.t.items()
            f, m2 = _fold({a: -e for a, e in m})
            return Num({m2: f / c})
        atoms = self.atoms()
        if all(a[0] == 'p' for a in atoms) and all(e == Fraction(1, 2) for m in self.t for _, e in m):
            num, den = Num.of(1), self
            for _ in range(12):   # rationalise one square root at a time: (A + B sqrt p)(A - B sqrt p) = A^2 - B^2 p
                ps = sorted({a for m in den.t for a, _ in m}, key=repr)
                if not ps:
                    break
                p = ps[0]
                conj = Num({m: (-c if any(a == p for a, _ in m) else c) for m, c in den.t.items()})
                num, den = num * conj, den * conj
            r = den.rational()
            if r is not None:
                if r == 0:
                    raise _Fail('division by zero')
                return num * Num.of(1 / r)
        # a sum this module cannot invert: a tagged term, normalised so the same sum gives the same atom
        lead = sorted(self.t.items(), key=lambda mc: repr(mc[0]))[0][1]
        norm = Num({m: c / lead for m, c in self.t.items()})
        atom = ('t', 'inv', norm.key())
        _TAGGED_FLOAT.setdefault(atom, 1.0 / float(norm) if float(norm) else float('nan'))
        return Num.atom(atom) * Num.of(1 / lead)

    def __truediv__(self, o):
        return self * o.inverse()

    def power(self, e):
        """self ** e for a Num exponent."""
        r = e.rational()
        if r is not None and r.denominator == 1:
            n = int(r)
            if not self.t:
                if n <= 0:
                    raise _Fail('0 to a power <= 0')
                return Num.of(0)
            if self.single():
                (m, c), = self.t.items()
                if abs(n) * max(1, c.numerator.bit_length(), c.denominator.bit_length()) > MOST_BITS:
                    raise Unknown('power too large')
                f, m2 = _fold({a: x * n for a, x in m})
                return Num({m2: (c ** n) * f})
            if abs(n) > 64:
                raise Unknown('power of a sum too large')
            out = Num.of(1)
            for _ in range(abs(n)):
                out = out * self
            return out if n >= 0 else out.inverse()
        if r is not None and self.single():
            (m, c), = self.t.items()
            sign = 1
            if c < 0:
                if r.denominator % 2 == 0:
                    raise _Fail('an even root of a negative')
                sign, c = -1, -c
            if all(a[0] == 'p' or (x * r).denominator == 1 for a, x in m):
                d = {}
                for p, k in _factor(c.numerator).items():
                    d[('p', p)] = d.get(('p', p), 0) + Fraction(k) * r
                for p, k in _factor(c.denominator).items():
                    d[('p', p)] = d.get(('p', p), 0) - Fraction(k) * r
                for a, x in m:
                    d[a] = d.get(a, 0) + (x * r if a[0] == 'p' else int(x * r))
                f, m2 = _fold(d)
                return Num({m2: f * sign})
        if not self.t:
            if r is not None and r > 0:
                return Num.of(0)
            raise _Fail('0 to that power')
        atom = ('t', 'pow', self.key(), e.key())
        try:
            fv = float(self) ** float(e)
        except (OverflowError, ValueError, ZeroDivisionError):
            fv = float('nan')
        _TAGGED_FLOAT.setdefault(atom, fv if isinstance(fv, float) else float('nan'))
        return Num.atom(atom)


def tagged(kind, key, fv):
    atom = ('t', kind, key)
    _TAGGED_FLOAT.setdefault(atom, fv)
    return Num.atom(atom)


def same(a, b):
    """True, False or None (undecided) for two values (Num or tuple)."""
    if isinstance(a, tuple) or isinstance(b, tuple):
        if not (isinstance(a, tuple) and isinstance(b, tuple)) or len(a) != len(b):
            return False
        outs = [same(x, y) for x, y in zip(a, b)]
        if all(o is True for o in outs):
            return True
        if any(o is False for o in outs):
            return False
        return None
    if a == b:
        return True
    if all(x[0] in _INDEPENDENT or (x[0] == 't' and x[1] == 'ufn') for x in a.atoms() | b.atoms()):
        return False
    try:
        fa, fb = float(a), float(b)
    except (OverflowError, ValueError, ZeroDivisionError):
        return None
    if math.isnan(fa) or math.isnan(fb) or math.isinf(fa) or math.isinf(fb):
        return None
    if abs(fa - fb) > 1e-9 * max(1.0, abs(fa), abs(fb)):
        return False
    return None


def show(v):
    if isinstance(v, tuple):
        return '(' + ', '.join(show(x) for x in v) + ')'
    r = v.rational()
    if r is not None:
        return str(r)
    parts = []
    for m, c in sorted(v.t.items(), key=lambda mc: repr(mc[0])):
        fs = []
        for a, e in m:
            if a[0] == 'p':
                name = f'{a[1]}^({e})'
            elif a[0] == 'pi':
                name = 'pi' + (f'^{e}' if e != 1 else '')
            elif a[0] == 'v':
                name = a[1] + (f'^{e}' if e != 1 else '')
            else:
                name = f'[{a[1]}]' + (f'^{e}' if e != 1 else '')
            fs.append(name)
        parts.append(('' if c == 1 and fs else '-' if c == -1 and fs else str(c) + ('*' if fs else '')) + '*'.join(fs))
    return ' + '.join(parts)


# --------------------------------------------------------------------------------------------------------------------- tokens

_FN_WORDS = {'sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'arcsin', 'arccos', 'arctan', 'sinh', 'cosh', 'tanh', 'log', 'ln', 'lg', 'exp',
             'gcd', 'lcm', 'sqrt'}
_SIZES = re.compile(r'\\(?:left|right|bigl|bigr|Bigl|Bigr|biggl|biggr|Biggl|Biggr|bigg|Bigg|big|Big|middle)(?![A-Za-z])')
_UNI = {'×': ('op', '*'), '∗': ('op', '*'), '⋅': ('op', '*'), '∙': ('op', '*'), '÷': ('op', '/'), '−': ('op', '-'), '–': ('op', '-'),
        '√': ('usqrt', None), 'π': ('pi', None), '°': ('deg', None), '…': ('dots', None), '∣': ('op', '|')}
_SUP = {'⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9'}


class Tok:
    __slots__ = ('k', 'v', 'sp')

    def __init__(self, k, v=None, sp=False):
        self.k, self.v, self.sp = k, v, sp

    def __repr__(self):
        return f'{self.k}:{self.v}' + ('_' if self.sp else '')

    def is_op(self, v):
        return self.k == 'op' and self.v == v


def tokens(text):
    """(token list, latex) or raise _Outside."""
    s = text.strip()
    latex = '\\' in s or '{' in s or '$' in s     # TeX's rules (one token per argument) hold only in LaTeX
    s = s.replace('$', '')
    s = re.sub(r'\\(?:left|right)\s*\.', '', s)
    s = _SIZES.sub('', s)
    s = re.sub(r'\\(?:displaystyle|textstyle)', '', s)
    s = re.sub(r'(?<=\d)\\,(?=\d{3}(?!\d))', '', s)            # 1\,000: the SI thin space, one reading
    s = s.replace('\\!', '')
    s = re.sub(r'\\[,;: ]|\\q?quad(?![A-Za-z])|~', ' ', s)
    s = re.sub(r'\\[lr]?vert(?![A-Za-z])', '|', s)
    s = s.replace('**', '^')
    out = []
    i, sp = 0, False

    def put(k, v=None):
        nonlocal sp
        out.append(Tok(k, v, sp))
        sp = False

    while i < len(s):
        c = s[i]
        if c.isspace():
            sp = True
            i += 1
            continue
        m = re.match(r'\d+(?:\.\d+)?|\.\d+', s[i:])
        if m:
            put('num', m.group())
            i += m.end()
            m2 = re.match(r'\.\.\.|\\[lc]?dots(?![A-Za-z])', s[i:])
            if m2:
                put('dots')
                i += m2.end()
            continue
        if c == '{' and s.startswith('{,}', i) and out and out[-1].k == 'num':
            put('op', 'bcomma')
            i += 3
            continue
        if c.isalpha() and c.isascii():
            m = re.match(r'[A-Za-z]+', s[i:])
            w = m.group()
            i += m.end()
            if w in _FN_WORDS:
                put('fn', w)
            elif w == 'mod':
                put('op', 'mod')
            elif w == 'pi':
                put('pi')
            else:
                for j, ch in enumerate(w):
                    put('letter', ch)
            continue
        if c == '\\':
            m = re.match(r'\\([A-Za-z]+)', s[i:])
            if not m:
                if s.startswith('\\%', i):
                    put('op', '%')
                    i += 2
                    continue
                raise _Outside('command ' + s[i:i + 2])
            name = m.group(1)
            i += m.end()
            if name in ('times', 'cdot', 'ast'):
                put('op', '*')
            elif name == 'div':
                put('op', '/')
            elif name in ('bmod', 'mod'):
                put('op', 'mod')
            elif name == 'pmod':
                put('pmod')
            elif name in ('frac', 'dfrac', 'tfrac'):
                put('frac')
            elif name == 'sqrt':
                put('sqrt')
            elif name == 'pi':
                put('pi')
            elif name in ('binom', 'dbinom', 'tbinom'):
                put('binom')
            elif name in _FN_WORDS:
                put('fn', name)
            elif name == 'circ':
                put('circ')
            elif name in ('ldots', 'dots', 'cdots'):
                put('dots')
            elif name in ('lparen', 'rparen'):
                put('op', '(' if name == 'lparen' else ')')
            else:
                raise _Outside('command \\' + name)
            continue
        if c in _SUP:
            m = re.match('[⁰¹²³⁴⁵⁶⁷⁸⁹]+', s[i:])
            put('op', '^')
            put('op', '{')
            out.append(Tok('num', ''.join(_SUP[x] for x in m.group()), False))
            out.append(Tok('op', '}', False))
            i += m.end()
            continue
        if c == '·':
            put('op', 'middot')
            i += 1
            continue
        if c in _UNI:
            k, v = _UNI[c]
            put(k, v)
            i += 1
            continue
        if c in '+-*/^_()[]{}!%,|':
            put('op', c)
            i += 1
            continue
        raise _Outside('symbol ' + c)
    return out, latex


# --------------------------------------------------------------------------------------------------------------------- the parser

_TRIG = ('sin', 'cos', 'tan', 'cot', 'sec', 'csc')
_ARC = ('arcsin', 'arccos', 'arctan')


def _strip(n):
    while n[0] == 'grp':
        n = n[1]
    return n


def _has(n, kinds):
    if not isinstance(n, tuple):
        return False
    if n and n[0] in kinds:
        return True
    return any(_has(x, kinds) for x in n[1:] if isinstance(x, tuple)) or any(
        _has(y, kinds) for x in n[1:] if isinstance(x, list) for y in x)


def _int_node(n):
    n = _strip(n)
    if n[0] == 'n' and n[1].denominator == 1:
        return int(n[1])
    if n[0] == 'neg':
        k = _int_node(n[1])
        return None if k is None else -k
    return None


class _P:
    def __init__(self, toks, latex, prefix):
        self.t = list(toks)
        self.latex = latex
        self.i = 0
        self.prefix = prefix
        self.rec = []
        self.g = {}
        self.abs = 0
        self.mod_low = False

    # ----- forks
    def choose(self, tag, names=None, glob=False):
        names = tuple(names) if names is not None else READINGS[tag][0]
        if glob and tag in self.g:
            if self.g[tag] not in names:
                raise _Fail('convention not applicable here')
            return self.g[tag]
        idx = len(self.rec)
        k = self.prefix[idx] if idx < len(self.prefix) else 0
        self.rec.append((tag, len(names), k, names[k]))
        if glob:
            self.g[tag] = names[k]
        return names[k]

    # ----- tokens
    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else Tok('end')

    def take(self):
        tk = self.peek()
        if tk.k == 'end':
            raise _Fail('end')
        self.i += 1
        return tk

    def expect(self, v):
        if not self.peek().is_op(v):
            raise _Fail('expected ' + v)
        self.i += 1

    def starts_atom(self, tk, fn=True):
        if tk.k in ('num', 'letter', 'frac', 'sqrt', 'usqrt', 'pi', 'binom'):
            return True
        if tk.k == 'fn':
            return fn
        return tk.k == 'op' and (tk.v in '([|' or (tk.v == '{' and self.latex))

    # ----- grammar
    def parse(self):
        if not self.t:
            raise _Outside('empty')
        if any(tk.is_op('mod') for tk in self.t):
            self.mod_low = self.choose('mod binding', glob=True) == 'over the whole sides'
        node = self.top()
        if self.i != len(self.t):
            raise _Fail('text left over')
        return node

    def top(self):
        first = self.modexpr()
        if self.peek().is_op(','):
            items = [first]
            while self.peek().is_op(','):
                self.take()
                items.append(self.modexpr())
            return ('tuple', items)
        return first

    def modexpr(self):
        node = self.sum()
        while self.mod_low and self.peek().is_op('mod'):
            self.take()
            node = ('mod', node, self.sum())
        if self.peek().k == 'pmod':   # `a \pmod{m}`: the residue of all that is written before it, one reading
            self.take()
            node = ('mod', node, self.tex_arg())
        return node

    def sum(self):
        node = self.term()
        while self.peek().k == 'op' and self.peek().v in ('+', '-'):
            op = self.take().v
            node = (op, node, self.term())
        return node

    def term(self):
        facs, ops = [self.unary()], []
        while True:
            tk = self.peek()
            if tk.k == 'op' and tk.v in ('*', '/', 'middot'):
                self.take()
                ops.append('/' if tk.v == '/' else '*')
                facs.append(self.unary())
                continue
            if tk.k == 'op' and tk.v == 'mod' and not self.mod_low:
                self.take()
                ops.append('mod')
                facs.append(self.unary())
                continue
            if tk.is_op('%'):   # after a power (`2^{10} %`), or left by postfix for the remainder reading of `7 % 3`
                nxt = self.peek(1)
                if (nxt.k == 'num' or nxt.is_op('(')) and self.choose('percent sign between two numbers', glob=True) != 'percent':
                    self.take()
                    ops.append('mod')
                    facs.append(self.unary())
                    continue
                self.take()
                facs[-1] = ('%', facs[-1])
                continue
            if tk.k == 'letter' and tk.v == 'x' and self._x_between():
                if self.choose('x between two numbers', glob=True) == 'times sign':
                    self.take()
                    ops.append('*')
                    facs.append(self.unary())
                    continue
            if not self.starts_atom(tk):
                break
            if tk.is_op('|') and self.abs > 0:
                if self.choose('absolute value bars') == 'close':
                    break
            prev = self.t[self.i - 1]
            last = _strip(facs[-1])
            if tk.k == 'num' and prev.k == 'num' and tk.sp:
                # two numbers side by side: a mixed number `2 1/2`, digit groups `1 000`, or a product
                a, b = self.peek(1), self.peek(2)
                if (a.is_op('/') and b.k == 'num' and '.' not in tk.v + b.v + prev.v and last[0] == 'n'
                        and 0 < int(tk.v) < int(b.v) and not self.peek(3).k in ('num',) and not self.peek(3).is_op('^')):
                    if self.choose('mixed number or a product') == 'mixed number':
                        self.i += 3
                        facs[-1] = ('mixed', facs[-1], Fraction(int(tk.v), int(b.v)))
                        continue
                elif (last[0] == 'n' and '.' not in prev.v and len(tk.v) == 3 and tk.v.isdigit()
                      and (len(prev.v) <= 3 or getattr(self, 'grouped', False))):
                    if self.choose('space between digit groups', glob=True) == 'one number':
                        self.take()
                        self.grouped = True
                        facs[-1] = ('n', last[1] * 1000 + int(tk.v), prev.v + tk.v)
                        continue
            f = self.power()
            fs = _strip(f)
            if (last[0] == 'n' and last[1].denominator == 1 and last[1] >= 0 and f[0] == 'frac' and prev.k in ('num',)
                    and _int_node(fs[1]) is not None and _int_node(fs[2]) is not None and 0 < _int_node(fs[1]) < _int_node(fs[2])):
                if self.choose('mixed number or a product') == 'mixed number':
                    facs[-1] = ('mixed', facs[-1], Fraction(_int_node(fs[1]), _int_node(fs[2])))
                    continue
            ops.append('J')
            facs.append(f)
        return self.build(facs, ops)

    def _x_between(self):
        prev, nxt = self.t[self.i - 1] if self.i else Tok('end'), self.peek(1)
        if prev.k not in ('num',) and not prev.is_op(')'):
            return False
        cur = self.peek()
        if nxt.k == 'num' or nxt.is_op('('):
            return (cur.sp and nxt.sp) or (not cur.sp and not nxt.sp and prev.k == 'num' and nxt.k == 'num')
        return False

    def build(self, facs, ops):
        if not ops:
            return facs[0]
        facs, ops = list(facs), list(ops)
        # a number times a power of ten after `/` or `mod`: left to right, or one scientific number
        k = 1
        while k < len(facs) - 1:
            if ops[k - 1] in ('/', 'mod') and ops[k] == '*' and _plain_number(facs[k]) and _ten_power(facs[k + 1]):
                if self.choose('scientific number after a division') == 'one scientific number':
                    facs[k:k + 2] = [('grp', ('*', facs[k], facs[k + 1]))]
                    del ops[k]
                    continue
            k += 1
        # two slashes in a row (`a/b/c`): left to right, or the second fraction first
        k = next((j for j in range(len(ops) - 1) if ops[j] == '/' and ops[j + 1] == '/'), None)
        if k is not None:
            if self.choose('two slashes', glob=True) == 'right to left':
                end = k + 1
                while end < len(ops) and ops[end] == '/':
                    end += 1
                node = facs[end]
                for j in range(end - 1, k, -1):
                    node = ('/', facs[j], node)
                facs[k + 1:end + 1] = [('grp', node)]
                del ops[k + 1:end]
        # a product with no sign after a division
        if any(o == 'J' and ('/' in ops[:j] or 'mod' in ops[:j]) for j, o in enumerate(ops)):
            if self.choose('product with no sign after a division', glob=True) == 'the product first':
                nf, no = [facs[0]], []
                for j, o in enumerate(ops):
                    if o == 'J':
                        nf[-1] = ('*', nf[-1], facs[j + 1])
                    else:
                        no.append(o)
                        nf.append(facs[j + 1])
                facs, ops = nf, no
        # a percent sign on a divisor: on that number, or on the quotient
        whole = [False] * len(facs)
        for j in range(1, len(facs)):
            if ops[j - 1] == '/' and facs[j][0] == '%':
                if self.choose('percent after a division', glob=True) == 'on the quotient':
                    whole[j] = True
                    facs[j] = facs[j][1]
        node = facs[0]
        for j, o in enumerate(ops):
            node = ('*' if o == 'J' else o, node, facs[j + 1])
            if whole[j + 1]:
                node = ('%', node)
        return node

    def unary(self):
        tk = self.peek()
        if tk.k == 'op' and tk.v in ('-', '+'):
            self.take()
            inner = self.unary()
            if tk.v == '+':
                return inner
            if inner[0] == '^' and inner[1][0] != 'grp':
                if self.choose('minus before a power', glob=True) == 'power of the negative':
                    return ('^', ('neg', inner[1]), inner[2]) + inner[3:]
            return ('neg', inner)
        return self.power()

    def power(self):
        base = self.postfix()
        if not self.peek().is_op('^'):
            return base
        if self.peek(1).k == 'circ' or (self.peek(1).is_op('{') and self.peek(2).k == 'circ' and self.peek(3).is_op('}')):
            self.i += 2 if self.peek(1).k == 'circ' else 4
            if _strip(base)[0] not in ('n', 'var', 'pi', 'frac', '/', '+', '-', '*'):
                raise _Fail('a degree sign on a value that is not an angle')
            if self.peek().is_op('^'):
                # `30^\\circ^2`: a double superscript (TeX rejects it): on what comes before (a function's value), on the angle, or on
                # the number before the degree sign
                got = self.choose('power after a degree sign')
                if got != 'on the value before':
                    self.take()
                    e = self.exponent()
                    return ('^', ('deg', base), e) if got == 'on the angle' else ('deg', ('^', base, e))
            return ('deg', base)
        if base[0] == '%':
            if self.choose('percent before a power') == 'percent of the power':
                self.take()
                e = self.exponent()
                return ('%', ('^', base[1], e))
        chain, fact, deg = [base], None, False
        while self.peek().is_op('^'):
            if self.peek(1).k == 'circ' or (self.peek(1).is_op('{') and self.peek(2).k == 'circ' and self.peek(3).is_op('}')):
                self.i += 2 if self.peek(1).k == 'circ' else 4   # `10^{22}^\circ`: a degree sign on the power
                deg = True
                break
            self.take()
            e = self.exponent()
            if self.peek().is_op('!') and not self.peek().sp:
                self.take()
                bang = '!'
                if self.peek().is_op('!') and not self.peek().sp:
                    self.take()
                    bang = '!!'
                if self.choose('factorial after a power') == 'on the exponent':
                    e = (bang, e)
                else:
                    fact = bang
            elif self.peek().is_op('%') and not self.starts_atom(self.peek(1)):
                if self.choose('percent after a power') == 'on the exponent':
                    self.take()
                    e = ('%', e)
            chain.append(e)
            if fact:
                break
        if len(chain) > 2:
            if self.choose('power tower', glob=True) == 'from the top':
                node = chain[-1]
                for b in reversed(chain[:-1]):
                    node = ('^', b, node)
            else:
                node = chain[0]
                for e in chain[1:]:
                    node = ('^', node, e)
        elif len(chain) == 2:
            node = ('^', chain[0], chain[1])
        else:
            node = chain[0]
        node = (fact, node) if fact else node
        return ('deg', node) if deg else node

    def exponent(self):
        tk = self.peek()
        if tk.is_op('{'):
            self.take()
            e = self.top()
            self.expect('}')
            return ('grp', e)
        if tk.k == 'op' and tk.v in ('-', '+'):
            self.take()
            inner = self.exponent()
            return ('neg', inner) if tk.v == '-' else inner
        if tk.k == 'num':
            if self.latex and len(tk.v) > 1:
                if self.choose('exponent without braces') == 'its first character (TeX)':
                    self._split_num(tk.v[0], tk.v[1:])
                    return self.atom()
            e = self.atom()
            if not self.latex and self.starts_atom(self.peek(), fn=False) and not self.peek().sp and not self.peek().is_op('|'):
                if self.choose('exponent over a product with no sign') == 'over the product':
                    e = ('*', e, self.power())
            return e
        e = self.atom()
        return e

    def _split_num(self, head, rest):
        """the TeX reading of a digit run as one argument: `head` is taken, `rest` stays as a number glued to what follows."""
        tk = self.t[self.i]
        self.t[self.i] = Tok('num', head, tk.sp)
        if rest:
            self.t.insert(self.i + 1, Tok('num', rest, False))

    def postfix(self):
        a = self.atom()
        while True:
            tk = self.peek()
            if tk.is_op('!') and not tk.sp:
                self.take()
                if self.peek().is_op('!') and not self.peek().sp:
                    self.take()
                    a = ('!!', a) if self.choose('double factorial') == 'double factorial' else ('!', ('!', a))
                else:
                    a = ('!', a)
                continue
            if tk.is_op('%'):
                nxt = self.peek(1)
                if nxt.k == 'num' or nxt.is_op('('):
                    if self.choose('percent sign between two numbers', glob=True) == 'remainder (modulo)':
                        break
                self.take()
                a = ('%', a)
                continue
            if tk.k == 'deg':
                self.take()
                a = ('deg', a)
                continue
            break
        return a

    # ----- atoms
    def atom(self):
        tk = self.peek()
        start = self.i
        if tk.k == 'num':
            return self.number()
        if tk.k == 'op' and tk.v in '([{':
            if tk.v == '{' and not self.latex:
                raise _Fail('brace in plain text')
            self.take()
            close = {'(': ')', '[': ']', '{': '}'}[tk.v]
            inner = self.top()
            self.expect(close)
            if tk.v == '(':
                return self.symbol_or_fraction(inner, start)
            return ('grp', inner)
        if tk.is_op('|'):
            self.take()
            self.abs += 1
            inner = self.top()
            self.abs -= 1
            self.expect('|')
            return ('abs', inner)
        if tk.k == 'frac':
            self.take()
            return self.frac()
        if tk.k == 'sqrt':
            self.take()
            return self.sqrt()
        if tk.k == 'usqrt':
            self.take()
            return self.usqrt()
        if tk.k == 'pi':
            self.take()
            if self.peek().is_op('('):
                if self.choose('\\pi before a bracket') == 'prime counting function':
                    self.take()
                    arg = self.top()
                    self.expect(')')
                    return ('primepi', arg)
            return ('pi',)
        if tk.k == 'letter':
            self.take()
            if self.peek().is_op('(') and not self.peek().sp:
                if self.choose('letter before a bracket') == 'function':
                    self.take()
                    arg = self.top()
                    self.expect(')')
                    return ('ufn', tk.v, arg)
            return ('var', tk.v)
        if tk.k == 'fn':
            self.take()
            return self.function(tk.v)
        if tk.k == 'binom':
            self.take()
            return ('binom', self.tex_arg(), self.tex_arg())
        raise _Fail('not an atom: ' + repr(tk))

    def symbol_or_fraction(self, inner, start):
        whole = start == 0 and self.i == len(self.t)
        s = _strip(inner)
        if s[0] in ('frac', '/') and _int_node(s[1]) is not None and _int_node(s[2]) is not None:
            n = _int_node(s[2])
            if n >= 3 and n % 2 == 1:
                if s[0] == 'frac':
                    tag = 'bracketed fraction alone: Legendre/Jacobi symbol' if whole else 'bracketed fraction inside an expression: symbol'
                elif whole:
                    tag = 'plain bracketed fraction alone: symbol'
                else:
                    tag = None
                if tag and self.choose(tag) == 'symbol':
                    return ('jacobi', _int_node(s[1]), n)
        return ('grp', inner)

    def number(self):
        tk = self.take()
        s = tk.v
        grouped = False
        while True:
            a, b, c = self.peek(), self.peek(1), self.peek(2)
            # e notation: `2e-3`, `2e3`
            if (a.k == 'letter' and a.v in 'eE' and not a.sp and '.' not in s[-1:]
                    and ((b.k == 'num' and not b.sp and b.v.isdigit())
                         or (b.k == 'op' and b.v in '+-' and not b.sp and c.k == 'num' and not c.sp and c.v.isdigit()))):
                if self.choose('e notation', glob=True) == 'scientific number':
                    self.take()
                    sign = 1
                    if b.k == 'op':
                        sign = -1 if b.v == '-' else 1
                        self.take()
                    k = sign * int(self.take().v)
                    if abs(k) > 400:
                        raise Unknown('exponent too large')
                    return ('n', Fraction(s) * Fraction(10) ** k, s)
                break
            if a.is_op(',') and not a.sp and b.k == 'num' and not b.sp and '.' not in s:
                names = []
                if len(b.v) == 3 and b.v.isdigit() and (grouped or len(s) <= 3):
                    names.append('thousands separator')
                if '.' not in b.v and not grouped:
                    names.append('decimal comma')
                names.append('list separator')
                got = self.choose('comma between digits', names, glob=True)
                if got == 'thousands separator':
                    self.i += 2
                    s, grouped = s + b.v, True
                    continue
                if got == 'decimal comma':
                    self.i += 2
                    s = s + '.' + b.v
                break
            if a.is_op('bcomma') and b.k == 'num' and '.' not in s and b.v.isdigit():
                names = (['thousands separator'] if len(b.v) == 3 and (grouped or len(s) <= 3) else []) + (
                    [] if grouped else ['decimal comma'])
                if not names:
                    raise _Fail('braced comma')
                got = self.choose('braced comma between digits', names, glob=True)
                self.i += 2
                if got == 'thousands separator':
                    s, grouped = s + b.v, True
                    continue
                s = s + '.' + b.v
                break
            if a.is_op('middot') and not a.sp and b.k == 'num' and not b.sp and '.' not in s and b.v.isdigit():
                if self.choose('middle dot between digits', glob=True) == 'decimal point':
                    self.i += 2
                    s = s + '.' + b.v
                break
            if a.k == 'dots' and '.' in s:
                self.take()
                frac = s.split('.')[1]
                for k in range(1, 4):
                    blk = frac[-k:]
                    if len(frac) >= 2 * k and frac.endswith(blk * 2):
                        if self.choose('decimal followed by dots') == 'repeating decimal':
                            head = s[:len(s) - k]
                            # x = head + blk repeated: head has the non-repeating part
                            hp = head.split('.')[1]
                            whole = Fraction(head) if hp else Fraction(head.rstrip('.'))
                            rep = Fraction(int(blk), (10 ** k - 1) * 10 ** len(hp))
                            return ('n', whole + rep, s + '...')
                        break
                return ('cut', s)
            break
        return ('n', Fraction(s), s)

    def tex_arg(self):
        """one argument of a LaTeX command: a braced group, or one token (TeX takes one digit of a digit run)."""
        tk = self.peek()
        if tk.is_op('{'):
            self.take()
            e = self.top()
            self.expect('}')
            return ('grp', e)
        if tk.k == 'num':
            if len(tk.v) > 1:
                self._split_num(tk.v[0], tk.v[1:])
            return self.atom()
        if tk.k in ('letter', 'pi', 'frac', 'sqrt'):
            return self.atom()
        raise _Fail('argument')

    def frac(self):
        tk = self.peek()
        if tk.k == 'num' and '.' not in tk.v and len(tk.v) >= 3:
            names = ['TeX (one digit each)'] + [f'split after {k} digits' for k in range(1, len(tk.v))]
            got = self.choose('\\frac without braces', names)
            if got != 'TeX (one digit each)':
                k = int(got.split()[2])
                self.take()
                return ('frac', ('n', Fraction(int(tk.v[:k])), tk.v[:k]), ('n', Fraction(int(tk.v[k:])), tk.v[k:]))
        a = self.tex_arg()
        b = self.tex_arg()
        return ('frac', a, b)

    def sqrt(self):
        index = None
        if self.peek().is_op('['):
            self.take()
            index = self.top()
            self.expect(']')
        tk = self.peek()
        if tk.k == 'num' and not tk.is_op('{'):
            names = ['TeX (one token)']
            if len(tk.v) > 1:
                names.append('the whole number')
            nxt = self.peek(1)
            if self.starts_atom(nxt, fn=False) and not nxt.sp and not nxt.is_op('|'):
                names.append('the product that follows')
            got = self.choose('\\sqrt without braces', names) if len(names) > 1 else names[0]
            if got == 'TeX (one token)':
                a = self.tex_arg()
            else:
                a = self.atom()
                if got == 'the product that follows':
                    while self.starts_atom(self.peek(), fn=False) and not self.peek().sp and not self.peek().is_op('|'):
                        a = ('*', a, self.power())
        elif tk.k == 'letter':
            names = ['TeX (one token)']
            nxt = self.peek(1)
            if self.starts_atom(nxt, fn=False) and not nxt.sp and not nxt.is_op('|'):
                names.append('the product that follows')
            got = self.choose('\\sqrt without braces', names) if len(names) > 1 else names[0]
            a = self.atom()
            if got == 'the product that follows':
                while self.starts_atom(self.peek(), fn=False) and not self.peek().sp and not self.peek().is_op('|'):
                    a = ('*', a, self.power())
        elif tk.is_op('('):
            a = self.atom()   # `\sqrt (1+2)`: the radical over the bracket that follows
        else:
            a = self.tex_arg()
        return ('sqrt', a, index)

    def usqrt(self):
        tk = self.peek()
        if tk.is_op('(') or tk.is_op('{'):
            a = self.atom()
            return ('sqrt', a, None)
        if tk.k in ('frac', 'sqrt'):
            return ('sqrt', self.atom(), None)
        if tk.k not in ('num', 'letter', 'pi'):
            raise _Fail('√ without an argument')
        a = self.atom()
        nxt = self.peek()
        if self.starts_atom(nxt, fn=False) and not nxt.sp and not nxt.is_op('|'):
            if self.choose('radical sign over a product') == 'the product that follows':
                while self.starts_atom(self.peek(), fn=False) and not self.peek().sp and not self.peek().is_op('|'):
                    a = ('*', a, self.power())
        return ('sqrt', a, None)

    def function(self, name):
        power = None
        base = None
        if self.peek().is_op('^'):
            self.take()
            tk = self.peek()
            if tk.is_op('{'):
                self.take()
                power = self.top()
                self.expect('}')
            elif tk.is_op('-') and self.peek(1).k == 'num':
                self.take()
                power = ('neg', self.atom())
            elif tk.k == 'num':
                self._split_num(tk.v[0], tk.v[1:]) if len(tk.v) > 1 else None
                power = self.atom()
            else:
                raise _Fail('function power')
        if self.peek().is_op('_'):
            if name != 'log':
                raise _Fail('subscript')
            self.take()
            tk = self.peek()
            if tk.is_op('{'):
                self.take()
                base = self.top()
                self.expect('}')
            elif tk.k == 'num':
                if len(tk.v) > 1 and '.' not in tk.v and self.latex:
                    if self.choose('subscript without braces') == 'its first digit (TeX)':
                        self._split_num(tk.v[0], tk.v[1:])
                base = self.atom()
            else:
                base = self.atom()
        if self.peek().is_op('('):
            self.take()
            arg = self.top()
            self.expect(')')
        else:
            if name in ('gcd', 'lcm', 'sqrt'):
                raise _Fail(name + ' without brackets')
            got = self.choose('function argument without brackets')
            if got == 'the product that follows':
                arg = self.unary()
                while self.starts_atom(self.peek(), fn=False) and not (self.peek().is_op('|') and self.abs):
                    arg = ('*', arg, self.power())
            elif got == 'the first factor only':
                arg = self.unary()
            else:
                arg = self.postfix()
        if name == 'sqrt':
            return ('sqrt', arg, None)
        if name in ('gcd', 'lcm'):
            items = arg[1] if arg[0] == 'tuple' else [arg]
            return (name, items)
        unit = None
        inverse = False
        if power is not None and _int_node(power) == -1 and name in ('sin', 'cos', 'tan'):
            if self.choose('trig function to the power -1') == 'inverse function':
                inverse, power = True, None
        if name in _TRIG and not inverse:
            if _has(arg, ('deg',)):
                unit = 'degrees (written)'
            elif _has(arg, ('pi',)):
                unit = 'radians'
            else:
                unit = self.choose('angle unit when none is written', glob=True)
            fn = name
        elif name in _ARC or inverse:
            unit = self.choose('angle unit when none is written', glob=True)
            fn = name if name in _ARC else 'arc' + name
        elif name == 'log':
            fn = name
            if base is None:
                base = {'10': ('n', Fraction(10), '10'), 'e': ('e',), '2': ('n', Fraction(2), '2')}[
                    self.choose('log without a base', glob=True)]
        elif name == 'lg':
            fn = 'log'
            base = ('n', Fraction(int(self.choose('lg without a base', glob=True))), '')
        elif name == 'ln':
            fn, base = 'log', ('e',)
        else:
            fn = name
        node = ('fn', fn, arg, base, unit)
        if power is not None:
            node = ('^', node, power)
        return node


def _plain_number(n):
    n = _strip(n)
    return n[0] == 'n'


def _ten_power(n):
    n = _strip(n)
    return n[0] == '^' and _strip(n[1])[0] == 'n' and _strip(n[1])[1] == 10 and _int_node(n[2]) is not None


# --------------------------------------------------------------------------------------------------------------------- evaluation

_E = ('t', 'e', ())
_TAGGED_FLOAT[_E] = math.e


def _sin_table():
    r2, r3, r6 = Num.of(2).power(Num.of(Fraction(1, 2))), Num.of(3).power(Num.of(Fraction(1, 2))), Num.of(6).power(Num.of(Fraction(1, 2)))
    q = Num.of(Fraction(1, 4))
    base = [Num.of(0), (r6 - r2) * q, Num.of(Fraction(1, 2)), r2 * Num.of(Fraction(1, 2)), r3 * Num.of(Fraction(1, 2)),
            (r6 + r2) * q, Num.of(1)]
    out = []
    for k in range(24):
        j = k % 12
        v = base[j] if j <= 6 else base[12 - j]
        out.append(v if k < 12 else -v)
    return out


_SIN = None


def _sin_k(k):
    global _SIN
    if _SIN is None:
        _SIN = _sin_table()
    return _SIN[k % 24]


def _pi_multiple(x):
    """x = r pi with r rational -> r, else None"""
    r = x.rational()
    if r == 0:
        return Fraction(0)
    if x.single():
        (m, c), = x.t.items()
        if m == ((('pi',), 1),):
            return c
    return None


def _trig(name, x):
    r = _pi_multiple(x)
    if r is not None and (r * 12).denominator == 1:
        k = int(r * 12)
        s, c = _sin_k(k), _sin_k(k + 6)
        if name == 'sin':
            return s
        if name == 'cos':
            return c
        if name == 'tan':
            return s / c
        if name == 'cot':
            return c / s
        if name == 'sec':
            return Num.of(1) / c
        return Num.of(1) / s
    f = {'sin': math.sin, 'cos': math.cos, 'tan': math.tan, 'cot': lambda v: 1 / math.tan(v), 'sec': lambda v: 1 / math.cos(v),
         'csc': lambda v: 1 / math.sin(v)}[name]
    try:
        fv = f(float(x))
    except (ValueError, ZeroDivisionError, OverflowError):
        fv = float('nan')
    return tagged(name, x.key(), fv)


def _arc(name, x, unit):
    rng = {'arcsin': range(-6, 7), 'arccos': range(0, 13), 'arctan': range(-5, 6)}[name]
    for k in rng:
        if name == 'arctan':
            if k in (-6, 6):
                continue
            val = _sin_k(k) / _sin_k(k + 6)
        else:
            val = _sin_k(k) if name == 'arcsin' else _sin_k(k + 6)
        if val == x:
            return Num.of(15 * k) if unit == 'degrees' else Num.atom(('pi',)) * Num.of(Fraction(k, 12))
    try:
        fv = {'arcsin': math.asin, 'arccos': math.acos, 'arctan': math.atan}[name](float(x))
    except (ValueError, OverflowError):
        raise _Fail('outside the domain')
    if unit == 'degrees':
        fv = math.degrees(fv)
    return tagged(name + ('-deg' if unit == 'degrees' else ''), x.key(), fv)


def _ln(x):
    """ln of a value: a positive rational as a sum over its primes of ('t', 'ln', p) (logs of primes are independent over Q)."""
    r = x.rational()
    if r is not None:
        if r <= 0:
            raise _Fail('log of a number <= 0')
        out = Num.of(0)
        for p, k in _factor(r.numerator).items():
            out = out + tagged('ln', p, math.log(p)) * Num.of(k)
        for p, k in _factor(r.denominator).items():
            out = out - tagged('ln', p, math.log(p)) * Num.of(k)
        return out
    if x.single():
        (m, c), = x.t.items()
        if c > 0 and all(a == _E for a, _ in m):
            e = dict(m).get(_E, 0)
            return _ln(Num.of(c)) + Num.of(e)
    try:
        fv = math.log(float(x))
    except (ValueError, OverflowError):
        fv = float('nan')
    return tagged('ln', x.key(), fv)


def _log(base, x):
    if base == Num.atom(_E):
        return _ln(x)
    b, v = base.rational(), x.rational()
    if b is not None and v is not None:
        if b <= 0 or b == 1 or v <= 0:
            raise _Fail('log outside its domain')
        # an exact rational answer: v = b^q
        fb = {p: Fraction(k) for p, k in _factor(b.numerator).items()}
        for p, k in _factor(b.denominator).items():
            fb[p] = fb.get(p, 0) - k
        fv = {p: Fraction(k) for p, k in _factor(v.numerator).items()}
        for p, k in _factor(v.denominator).items():
            fv[p] = fv.get(p, 0) - k
        if not fv:
            return Num.of(0)
        if set(fb) == set(fv):
            ratios = {fv[p] / fb[p] for p in fb}
            if len(ratios) == 1:
                return Num.of(ratios.pop())
    return _ln(x) / _ln(base)


def _jacobi(a, n):
    a %= n
    result = 1
    while a:
        while a % 2 == 0:
            a //= 2
            if n % 8 in (3, 5):
                result = -result
        a, n = n, a
        if a % 4 == 3 and n % 4 == 3:
            result = -result
        a %= n
    return result if n == 1 else 0


def _primepi(n):
    if n < 2:
        return 0
    sieve = bytearray([1]) * (n + 1)
    sieve[0] = sieve[1] = 0
    for p in range(2, math.isqrt(n) + 1):
        if sieve[p]:
            sieve[p * p::p] = bytearray(len(sieve[p * p::p]))
    return sum(sieve)


class _Symbolic(Exception):
    """An integer operation on a value with a free symbol: the result is a symbolic term."""


def _int_of(v, what):
    r = v.rational() if isinstance(v, Num) else None
    if r is None:
        if isinstance(v, Num) and v.kind() == 'field':
            raise _Fail(what + ' of an irrational number')
        if isinstance(v, Num) and v.kind() == 'symbolic':
            raise _Symbolic(what)
        raise Unknown(what + ' of a value that is not rational')
    if r.denominator != 1:
        raise _Fail(what + ' of a non-integer')
    return int(r)


def evaluate(node, angle=False):
    """The exact value of a parse (Num or a tuple of Num). _Fail: the reading means nothing; Unknown: not held exactly."""
    k = node[0]
    if k == 'n':
        return Num.of(node[1])
    if k == 'grp':
        return evaluate(node[1], angle)
    if k == 'var':
        return Num.atom(('v', node[1]))
    if k == 'pi':
        return Num.atom(('pi',))
    if k == 'e':
        return Num.atom(_E)
    if k == 'cut':
        return tagged('cut', node[1], float(node[1]))
    if k == 'tuple':
        vals = tuple(evaluate(x, angle) for x in node[1])
        if any(isinstance(v, tuple) for v in vals):
            raise _Fail('nested tuple')
        return vals
    if k in ('neg', '!', '!!', '%', 'abs', 'deg', 'primepi'):
        a = evaluate(node[1], angle)
        if isinstance(a, tuple):
            raise _Fail('arithmetic on a tuple')
        if k == 'neg':
            return -a
        if k == '%':
            return a * Num.of(Fraction(1, 100))
        if k == 'deg':
            return a * Num.atom(('pi',)) * Num.of(Fraction(1, 180)) if angle else a
        if k == 'abs':
            r = a.rational()
            if r is not None:
                return Num.of(abs(r))
            f = float(a)
            if math.isnan(f) or abs(f) < 1e-9:
                raise Unknown('sign')
            return a if f > 0 else -a
        if k == 'primepi' and a.rational() is not None:   # pi(x) counts the primes <= x, for every real x
            a = Num.of(math.floor(a.rational()))
        try:
            n = _int_of(a, k)
        except _Symbolic:
            return tagged('ufn', (k, a.key()), float('nan'))
        if k == 'primepi':
            if n > 10 ** 6:
                raise Unknown('prime counting too large')
            return Num.of(_primepi(n))
        if n < 0:
            raise _Fail('factorial of a negative')
        if n > MOST_FACTORIAL:
            raise Unknown('factorial too large')
        if k == '!':
            return Num.of(math.factorial(n))
        out = 1
        for j in range(n, 0, -2):
            out *= j
        return Num.of(out)
    if k == 'mixed':
        w = evaluate(node[1], angle)
        return w + Num.of(node[2]) if (w.rational() or 0) >= 0 else w - Num.of(node[2])
    if k == 'jacobi':
        return Num.of(_jacobi(node[1], node[2]))
    if k == 'ufn':
        a = evaluate(node[2], angle)
        if node[1] in ('C', 'P') and isinstance(a, tuple) and len(a) == 2:
            # `C(n, k)`, `P(n, k)`: the counting symbols for combinations and permutations (notation), when both are integers
            n, r = (x.rational() for x in a)
            if n is not None and r is not None and n.denominator == 1 and r.denominator == 1 and 0 <= n <= 2000:
                n, r = int(n), int(r)
                if node[1] == 'C':
                    return Num.of(math.comb(n, r) if 0 <= r <= n else 0)
                return Num.of(math.perm(n, r) if 0 <= r <= n else 0)
        return tagged('ufn', (node[1], a.key() if isinstance(a, Num) else tuple(x.key() for x in a)), float('nan'))
    if k in ('gcd', 'lcm'):
        vals = [_int_of(evaluate(x, angle), k) for x in node[1]]
        out = vals[0]
        for v in vals[1:]:
            out = math.gcd(out, v) if k == 'gcd' else (abs(out * v) // math.gcd(out, v) if out and v else 0)
        return Num.of(abs(out))
    if k == 'binom':
        n, r = _int_of(evaluate(node[1], angle), 'binom'), _int_of(evaluate(node[2], angle), 'binom')
        if n < 0 or n > 2000:
            raise Unknown('binomial outside range')
        return Num.of(math.comb(n, r) if 0 <= r <= n else 0)
    if k == 'sqrt':
        a = evaluate(node[1], angle)
        idx = Num.of(2) if node[2] is None else evaluate(node[2], angle)
        if isinstance(a, tuple) or isinstance(idx, tuple):
            raise _Fail('root of a tuple')
        i = idx.rational()
        if i is None or i.denominator != 1 or i < 2:
            raise Unknown('root index')
        return a.power(Num.of(Fraction(1, int(i))))
    if k == 'fn':
        _, name, arg, base, unit = node
        a = evaluate(arg, angle=name in _TRIG)
        if isinstance(a, tuple):
            raise _Fail('function of a tuple')
        if name in _TRIG:
            if unit == 'degrees':
                a = a * Num.atom(('pi',)) * Num.of(Fraction(1, 180))
            return _trig(name, a)
        if name in _ARC:
            return _arc(name, a, unit)
        if name == 'log':
            return _log(evaluate(base, angle), a)
        if name == 'exp':
            return Num.atom(_E).power(a)
        if name in ('sinh', 'cosh', 'tanh'):
            if a.rational() == 0:
                return Num.of(1 if name == 'cosh' else 0)
            return tagged(name, a.key(), getattr(math, name)(float(a)))
        raise _Outside('function ' + name)
    a, b = evaluate(node[1], angle), evaluate(node[2], angle)
    if isinstance(a, tuple) or isinstance(b, tuple):
        raise _Fail('arithmetic on a tuple')
    if k == '+':
        return a + b
    if k == '-':
        return a - b
    if k == '*':
        return a * b
    if k in ('/', 'frac'):
        return a / b
    if k == '^':
        return a.power(b)
    if k == 'mod':
        x, m = a.rational(), b.rational()
        if x is None or m is None:
            if 'symbolic' in (a.kind(), b.kind()):
                return tagged('ufn', ('mod', a.key(), b.key()), float('nan'))
            raise Unknown('mod of a value that is not rational')
        if m == 0:
            raise _Fail('mod 0')
        return Num.of(x - m * math.floor(x / m))
    raise _Outside('node ' + k)


# --------------------------------------------------------------------------------------------------------------------- analysis

class Analysis:
    """status: 'one' (every reading has the same value), 'many' (two or more values), 'undecided' (a reading's value is not held, or two
    values could be equal by an identity), 'outside' (the grammar does not read it). values: the distinct values, the primary reading's
    first. readings: [(choices, value)]; patterns: the forks whose readings gave another value than the primary one."""

    def __init__(self, text):
        self.text = text
        self.status = 'outside'
        self.values = []
        self.readings = []
        self.patterns = []
        self.why = ''
        self.disputed = False   # True: two values remain with every convention at its primary option

    @property
    def value(self):
        return self.values[0] if self.status == 'one' else None

    def classes(self):
        return sorted({READINGS[t][1] for t in self.patterns})

    def __repr__(self):
        return f'Analysis({self.text!r}, {self.status}, {[show(v) for v in self.values]}, {self.patterns})'


def _enumerate(text):
    toks, latex = tokens(text)
    out, prefix, runs, unknown = [], [], 0, []
    while True:
        runs += 1
        if runs > MOST_RUNS:
            raise Unknown('too many readings')
        p = _P(toks, latex, prefix)
        try:
            tree = p.parse()
            out.append((tuple((t, name, k) for t, _, k, name in p.rec), tree))
        except (_Fail, ValueError, ZeroDivisionError):
            pass
        except RecursionError:
            raise Unknown('too deep')
        ks = [k for _, _, k, _ in p.rec]
        ns = [n for _, n, _, _ in p.rec]
        j = len(ks) - 1
        while j >= 0 and ks[j] == ns[j] - 1:
            j -= 1
        if j < 0:
            break
        prefix = ks[:j] + [ks[j] + 1]
    return out


def analyse(text):
    an = Analysis(text)
    try:
        parses = _enumerate(text)
    except _Outside as e:
        an.why = str(e)
        return an
    except Unknown as e:
        an.status, an.why = 'undecided', str(e)
        return an
    if not parses:
        an.why = 'no parse'
        return an
    vals, unheld = [], False
    for choices, tree in parses:
        try:
            v = evaluate(tree)
        except _Fail:
            continue       # a reading that means nothing is not a reading
        except _Outside as e:
            an.why = str(e)
            return an
        except (Unknown, OverflowError, RecursionError, ValueError, ZeroDivisionError, MemoryError) as e:
            an.why = f'a reading not held: {e}'
            an.readings.append((choices, None))
            unheld = True
            continue
        an.readings.append((choices, v))
        vals.append((choices, v))
    if not vals and unheld:
        an.status = 'undecided'
        return an
    if not vals:
        an.why = 'every reading means nothing'
        return an
    distinct, undecided = [], False
    for _, v in vals:
        known = False
        for d in distinct:
            s = same(v, d)
            if s is True:
                known = True
                break
            if s is None:
                undecided = True
                known = True
                break
        if not known:
            distinct.append(v)
    an.values = distinct
    if len(distinct) == 1:
        an.status = 'undecided' if undecided or unheld else 'one'   # a reading not held could have another value
        return an
    an.status = 'many'
    an.patterns = _patterns(vals)
    # disputed: whatever convention a reader holds, two values remain. Readings are grouped by their convention choices; the
    # expression is disputed when every group still has two values (`6/2(1+2)`), not when one convention settles it (`2/\sqrt 12`)
    conv = {t for t, spec in READINGS.items() if spec[1] == 'convention'}
    groups = {}
    for choices, v in vals:
        key = tuple(sorted({(t, name) for t, name, _ in choices if t in conv}))
        groups.setdefault(key, []).append(v)
    def values_in(vs):
        kd = []
        for v in vs:
            if not any(same(v, d) is not False for d in kd):
                kd.append(v)
        return len(kd)
    an.disputed = all(values_in(vs) > 1 for vs in groups.values())
    return an


def _patterns(vals):
    """The forks that change the value: a fork is named when two readings that differ in it alone have different values; where no such
    pair exists (two forks must move together), the smallest sets of forks that separate two values."""
    dicts = []
    for choices, v in vals[:200]:
        d = {}
        for t, name, _ in choices:
            d.setdefault(t, name)
        dicts.append((d, v))
    single, sets = set(), []
    for i in range(len(dicts)):
        for j in range(i + 1, len(dicts)):
            (d1, v1), (d2, v2) = dicts[i], dicts[j]
            if same(v1, v2) is True:
                continue
            diff = frozenset(t for t in set(d1) & set(d2) if d1[t] != d2[t])   # a fork one reading never met is not a difference
            if len(diff) == 1:
                single |= diff
            elif diff:
                sets.append(diff)
    if single:
        return sorted(single)
    least = min((len(x) for x in sets), default=0)
    return sorted(set().union(*[x for x in sets if len(x) == least])) if sets else []


def ambiguous(text):
    return analyse(text).status == 'many'
