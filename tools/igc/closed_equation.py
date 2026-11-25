"""closed_equation.py: a closed equation with one number the arithmetic fixes (master plan D8, the developer 2026-11-25).

Built from three statements of arithmetic, not from any set's rows:
- the division algorithm: for integers N and d != 0 there is exactly one pair (q, r) with N = d*q + r and 0 <= r < |d|. Written
  `N = d x q + r` (either factor may be the divisor; the remainder written below a factor marks that factor as a divisor) or
  `N / d = q rem r` (`\\div`, `÷`, `\\frac{N}{d}`; `rem`, `remainder`, `R`, `\\text{ rem }`);
- a factor pair: `N = a x b`, and in quotient notation `N / a = b`; b = N / a when that is whole;
- a prime factorization: `N = p1^e1 x ... x pk^ek` with every base written a prime; it is unique.

What is read is one finished line of the model's thinking. A unit (a whole `$...$`, `\\(...\\)`, `\\[...\\]` span, or in a line with no
math delimiters the one run of arithmetic that holds the `=`) must be exactly one of these forms with one `=`; a chain, a decimal, a
relation other than `=`, a line working modulo m, or a row that opens with an operator (a column sum) is not read.

Verdicts, under every reading of the notation:
- 'true'    the equation holds (a true `289 = 7 x 40 + 9` is true, though 9 is no remainder by 7: it is no division-algorithm claim);
- 'false'   false under every reading: the two sides differ; `rem` with a remainder outside [0, |d|); `N / d = b` with b neither the
            exact quotient, nor the integer part, nor a nearest integer;
- 'unknown' everything else, and every line the model does not assert: a `?` on the line, `\\neq`, a hypothesis word before the
            unit (`if`, `suppose`, `maybe`, `try`, `or`, `not`, ...), a rejection after it (`no`, `wrong`, `incorrect`, `wait`,
            ...). Whether a line is asserted is the model's reasoning; a line it only tries is left alone. One reading is taken from
            the trial itself: a bare `No` (`No.`, `not divisible`) after a division with a nonzero written remainder answers "does
            d divide N?" and agrees with the line, so the line stays asserted; after a zero remainder it contradicts the line and is
            a rejection.

An approximation marker on the line (`approx`, `\\approx`, `about`, `roughly`, `~`, `estimate`) makes it 'unknown': the line is not
asserted as exact (`13201915 x 1352076 = 17850000000 (approx).`).

Which number is wrong (the fault T13 found, 2026-11-25). In `x \\times y = z` with all three written, a false line says only that the
three are inconsistent; the line alone does not fix which one is wrong. A number may be stepped back only when every other number of
the unit is ESTABLISHED independently of this line: `known` is the set of established numbers (absolute values), and only these are:
the question's integers; the result of an earlier line software verified true from established numbers (`Ledger.feed`); a value
software steered or put (`Ledger.add`); the algorithm tracker's own numbers. A number the model merely wrote before is not established:
a wrong earlier result written again (`4 x -224985 = -939940` after `= -939940 - 656\\sqrt{1573}`) would otherwise be held and the right
factor changed to fit it. Two exceptions, each from the mathematics: the divisor of a division (`N / d`, `\\frac{N}{d}`, the factor of
`N = a x b + r` a caller or the text names) is the model's choice of what to divide by, an input that cannot be wrong; and a prime
factorization of an established N is unique, so a single change that makes it one fixes the right number whatever the other bases
are. With fewer established numbers the verdict stays 'false' with no step back (counted, not acted on).

For a false line, the single wrong number: every number the line holds is tried alone; a change is a candidate when after it the line
is true under every reading (the equation holds, a remainder lies below the divisor, a factorization's base is prime, a quotient is
whole) and every other number of the unit is established (above). The divisor is never changed (`N / d`,
`\\frac{N}{d}`: d is the model's choice of what to divide by). In `N = a x b + r` the line alone does not say which factor is the
divisor: a factor the written remainder is below may be it, and when the written remainder is not below both factors, the factor it
is not below may still be the divisor meant (the remainder then wrong too: `2221234 = 347 x 6395 + 369` after `check 347`); then the
readings disagree and nothing is changed, unless the divisor is fixed: given by a caller (`divisor=`, the algorithm tracker) or named
outside the math on the line or the line before (`Let's check if 2221234 is divisible by 347.`, `before=`).
One candidate: `step_back` is that number and its right value. Two or more: 'ambiguous', listed, nothing chosen (`604023 = 21 x 86289`:
7 x 86289 and 21 x 28763 are both 604023). None: two or more numbers are wrong; when the divisor is fixed and N is held, the division
algorithm fixes (q, r), and `step_back` is the first of them, in writing order, that differs (basis 'completion'): the step back
discards the rest of the line, and the next number is the model's to write again (or another act's).

Call surface (no wiring into tir4b or the channel; the caller steps back to `step_back.num.start` within the line and steers
`step_back.value`):

    check_line(line, known=(), divisor=None, before='') -> list[Verdict]   one per unit that is one of the forms; `known`: established
    acts(line, known=(), divisor=None, before='') -> list[Verdict]          the false ones with a step back
    integers_in(text) -> set[int]                                   the integers a text writes
    Ledger(question).known() / .feed(line) / .add(values)           the established numbers, built line by line

Verdict(status, form, reason, unit, span, numbers, step_back, candidates, completion); Num(role, value, start, end, text) with
offsets into the line; StepBack(num, value, text, basis). `text` is the right value written as the model wrote that number (thousands
separators kept).
"""
import re
from collections import namedtuple
from fractions import Fraction
from math import isqrt

Num = namedtuple('Num', 'role value start end text')
StepBack = namedtuple('StepBack', 'num value text basis')
Verdict = namedtuple('Verdict', 'status form reason unit span numbers step_back candidates completion')

MAX_ABS = 10 ** 30      # past this no number is read (the arithmetic stays exact, but no line of thinking writes it)
MAX_EXP = 200

# --------------------------------------------------------------------------------------------------------------------------------
# tokens

_NUMBER = re.compile(r'\d{1,3}(?:(?:,|\{,\}|\\,)\d{3})+(?![\d.]\d)(?!\d)|\d+')
_DECIMAL = re.compile(r'\d\.\d')
_SKIP = re.compile(r'\s+|\\[,;:! ]|\\q?quad\b|~|\\left\b|\\right\b|\\[bB]ig{1,2}[lr]?\b|\\displaystyle\b|\$')
_MUL = re.compile(r'\\times\b|\\cdot\b|×|\*|·|⋅|∙')
_DIVS = re.compile(r'\\div\b|÷|/|:(?=\s*\d)')
_REM = re.compile(r'\\(?:text|mathrm|operatorname|textrm)\s*\{\s*(?:rem|remainder|R|r)\s*\.?\s*\}|\b(?:rem|remainder)\b|(?<=\s)R(?=\s)')
_FRAC = re.compile(r'\\[dt]?frac\b')
_WORD = re.compile(r'\\?[A-Za-z]+')
# relations and notations that put the line outside the three forms
_REFUSE = re.compile(r'\\(?:equiv|approx|neq?|le|ge|leq|geq|lt|gt|sim|pm|mp|sqrt|log|ln|sin|cos|tan|binom|choose|lfloor|lceil|bmod|pmod)\b'
                     r'|[≈≡≠≤≥<>%!]|\bmod(?:ulo)?\b|\.\.\.|…|\\[lc]?dots\b|\bsqrt\b|!=')
_HYPOTHESIS = re.compile(r"(?i)\b(?:if|suppose|supposing|assume|assuming|maybe|perhaps|possibly|probably|might|could|would|should|"
                         r"try|trying|tried|guess|whether|hypothetically|unless|what if|say|let's say|or|not|isn't|wasn't|n't|"
                         r"expect(?:ed)?|want|need|instead of|rather than|than)\b")
_REJECT = re.compile(r"(?i)\b(?:no|nope|wrong|incorrect|mistake|error|oops|typo|wait|false|impossible|not (?:correct|right|true|equal)|"
                     r"doesn't (?:match|work)|does not (?:match|work)|mismatch|contradiction)\b|\\neq|≠|\bvs\.?\b|\bor\b")
# an approximation marker anywhere on the line: the line is not asserted as exact (a `~` that is LaTeX's tie between two words is not)
_APPROX_MARK = re.compile(r'(?i)\bapprox(?:\.|imately|imate)?\b|\\approx|≈|\babout\b|\broughly\b|\bestimat\w*|'
                          r'(?<![A-Za-z\\])~(?![A-Za-z])')
_BLOCK_BEFORE = re.compile(r'(?i)(?:(?<![A-Za-z])(?:of|for|in|at|to|by|from|with|than|as|on|about|into|per|over|under|between|sqrt|'
                           r'log|ln|sin|cos|tan|exp|gcd|lcm|max|min|floor|ceil|mod|digits?|sum|times|plus|minus|[A-Za-z])\s*'
                           r'|[A-Za-z0-9_^\}\]])$')
_BLOCK_AFTER = re.compile(r'(?i)^(?:[A-Za-z0-9_^%!\(\[{]|\.\d)|^\s*(?:thousands?|millions?|billions?|mod\b|modulo|percent|%|!|\^|\%)')

_MATH_SPAN = re.compile(r'\$\$(.+?)\$\$|(?<!\\)\$(.+?)(?<!\\)\$|\\\((.+?)\\\)|\\\[(.+?)\\\]')


def _tokens(s, base):
    """[(kind, value, start, end)] for a unit `s` that starts at `base` in the line; None when a piece is not arithmetic."""
    out, i, n = [], 0, len(s)
    while i < n:
        m = _SKIP.match(s, i)
        if m and m.end() > i:
            i = m.end()
            continue
        m = _REM.match(s, i)
        if m:
            out.append(('rem', None, base + i, base + m.end()))
            i = m.end()
            continue
        if s[i].isdigit():
            m = _NUMBER.match(s, i)
            txt = m.group(0)
            if m.end() < n and s[m.end()] == '.' and m.end() + 1 < n and s[m.end() + 1].isdigit():
                return None   # a decimal: a cut or rounded value is no closed integer equation
            v = int(re.sub(r'\D', '', txt))
            if v > MAX_ABS:
                return None
            out.append(('int', v, base + i, base + m.end()))
            i = m.end()
            continue
        m = _MUL.match(s, i)
        if m:
            out.append(('mul', None, base + i, base + m.end()))
            i = m.end()
            continue
        # `7 x 40` is a times sign; `4x-8`, `3x - 5`, `2x(3)` are the variable x: a letter x is read as times only before a number
        if s[i] == 'x' and out and out[-1][0] in ('int', ')') and re.match(r'x\s*\d', s[i:]) \
                and (i == 0 or not s[i - 1].isalpha()):
            out.append(('mul', None, base + i, base + i + 1))
            i += 1
            continue
        m = _FRAC.match(s, i)
        if m:
            out.append(('frac', None, base + i, base + m.end()))
            i = m.end()
            continue
        m = _DIVS.match(s, i)
        if m:
            out.append(('div', None, base + i, base + m.end()))
            i = m.end()
            continue
        c = s[i]
        if c in '+':
            out.append(('+', None, base + i, base + i + 1))
        elif c in '-−–':
            out.append(('-', None, base + i, base + i + 1))
        elif c == '=':
            out.append(('=', None, base + i, base + i + 1))
        elif c == '^':
            out.append(('^', None, base + i, base + i + 1))
        elif c in '({':
            out.append(('(' if c == '(' else '{', None, base + i, base + i + 1))
        elif c in ')}':
            out.append((')' if c == ')' else '}', None, base + i, base + i + 1))
        elif c in '.,;' and i == n - 1:
            pass   # the sentence's own stop
        else:
            return None
        i += 1
    return out


# --------------------------------------------------------------------------------------------------------------------------------
# sides

class _Bad(Exception):
    pass


def _signed_int(toks, k, role):
    """(Num, next index) for an optionally signed integer at toks[k], optionally in parentheses or braces."""
    if k < len(toks) and toks[k][0] in ('(', '{'):
        close = ')' if toks[k][0] == '(' else '}'
        num, j = _signed_int(toks, k + 1, role)
        if j >= len(toks) or toks[j][0] != close:
            raise _Bad
        return num, j + 1
    sign, start = 1, None
    if k < len(toks) and toks[k][0] == '-':
        sign, start = -1, toks[k][2]
        k += 1
    if k >= len(toks) or toks[k][0] != 'int':
        raise _Bad
    t = toks[k]
    return Num(role, sign * t[1], start if start is not None else t[2], t[3], None), k + 1


def _exponent(toks, k):
    if k < len(toks) and toks[k][0] == '{':
        num, j = _signed_int(toks, k + 1, 'exp')
        if j >= len(toks) or toks[j][0] != '}':
            raise _Bad
        return num, j + 1
    return _signed_int(toks, k, 'exp')


def _side(toks):
    """('int', [N]) | ('prod', [(base, exp|None)]) | ('divform', [(a,None),(b,None)], r) | ('quot', N, d) | ('qrem', q, r); else None."""
    if not toks:
        return None
    try:
        if toks[0][0] == 'frac':
            if len(toks) < 2 or toks[1][0] != '{':
                return None
            n, j = _signed_int(toks, 2, 'N')
            if toks[j][0] != '}' or toks[j + 1][0] != '{':
                return None
            d, j = _signed_int(toks, j + 2, 'd')
            if toks[j][0] != '}' or j + 1 != len(toks):
                return None
            return ('quot', n, d)
        first, j = _signed_int(toks, 0, 'x')
        if j == len(toks):
            return ('int', first)
        kind = toks[j][0]
        if kind == 'div':
            d, j2 = _signed_int(toks, j + 1, 'd')
            return ('quot', first, d) if j2 == len(toks) else None
        if kind == 'rem':
            r, j2 = _signed_int(toks, j + 1, 'r')
            return ('qrem', first, r) if j2 == len(toks) else None
        factors, k = [], 0
        cur, at = first, 0
        k = j
        while True:
            exp = None
            if k < len(toks) and toks[k][0] == '^':
                if toks[at][0] == '-':
                    return None   # `-96^2` is -(96^2): the sign is no part of the base
                exp, k = _exponent(toks, k + 1)
            factors.append((cur, exp))
            if k < len(toks) and toks[k][0] == 'mul':
                at = k + 1
                cur, k = _signed_int(toks, k + 1, 'x')
                continue
            break
        if len(factors) < 2 and not (len(factors) == 1 and factors[0][1] is not None):
            return None
        if k == len(toks):
            return ('prod', factors)
        if toks[k][0] == '+' and len(factors) == 2 and all(e is None for _, e in factors):
            r, k2 = _signed_int(toks, k + 1, 'r')
            if k2 == len(toks) and r.value >= 0:
                return ('divform', factors, r)
        return None
    except (_Bad, IndexError):
        return None


# --------------------------------------------------------------------------------------------------------------------------------
# arithmetic

def _is_prime(n):
    from tools.igc.mathbackend import _is_prime_small
    return n >= 2 and _is_prime_small(n) is True


def _iroot(t, e):
    """The integer b with b**e == t (b >= 0 for even e), or None."""
    if e <= 0:
        return None
    if t < 0:
        if e % 2 == 0:
            return None
        b = _iroot(-t, e)
        return -b if b is not None else None
    if e == 1:
        return t
    if e == 2:
        b = isqrt(t)
        return b if b * b == t else None
    b = round(t ** (1.0 / e)) if t < 10 ** 300 else None
    if b is None:
        return None
    for c in (b - 1, b, b + 1):
        if c >= 0 and c ** e == t:
            return c
    return None


def _ilog(t, base):
    """e >= 1 with base**e == t, or None."""
    if abs(base) < 2 or t == 0:
        return None
    e, x = 0, 1
    while abs(x) < abs(t) and e <= MAX_EXP:
        x *= base
        e += 1
    return e if x == t and e >= 1 else None


def _value(factors):
    v = 1
    for b, e in factors:
        v *= b.value ** (e.value if e is not None else 1)
    return v


def _divalg(n, d):
    """(q, r) with n = d*q + r, 0 <= r < |d|."""
    q, r = divmod(n, d)
    if r < 0:
        q, r = q + 1, r - d
    return q, r


def _fmt(value, like):
    """`value` written the way the number `like` was written: thousands separators kept."""
    s = str(abs(value))
    t = like.text or ''
    sep = '{,}' if '{,}' in t else ('\\,' if '\\,' in t else (',' if ',' in t else None))
    if sep and len(s) > 3:
        head = len(s) % 3 or 3
        s = s[:head] + ''.join(sep + s[i:i + 3] for i in range(head, len(s), 3))
    return ('-' if value < 0 else '') + s


# --------------------------------------------------------------------------------------------------------------------------------
# the forms

def _judge_product(nn, factors, held):
    """Verdict parts for N = f1 x ... x fk (exponents allowed)."""
    bases = [b for b, _ in factors]
    pair = len(factors) == 2 and all(e is None for _, e in factors)
    # every base written a prime: the line may also be read as the prime factorization, so a repair keeps every base prime
    # (`214273 = 47 x 97` is a factor pair and a factorization; 2209 or 4559 for one factor would be true only as a pair)
    prime_form = all(b.value >= 2 and _is_prime(b.value) for b in bases)
    if any(e is not None and not 0 <= e.value <= MAX_EXP for _, e in factors):
        return None
    form = 'factor pair' if pair else ('factorization' if prime_form else 'product')
    if _value(factors) == nn.value:
        return form, 'true', 'the two sides are equal', [], None
    cands = []
    if not held:
        cands.append((nn, _value(factors)))
    for i, (b, e) in enumerate(factors):
        others = _value(factors[:i] + factors[i + 1:])
        if others == 0 or nn.value % others:
            continue
        t = nn.value // others
        root = _iroot(t, e.value if e is not None else 1)
        if root is not None and root != b.value and (not prime_form or _is_prime(root)) and (b.value >= 0) == (root >= 0):
            cands.append((b, root))
        if e is not None:
            k = _ilog(t, b.value)
            if k is not None and k != e.value:
                cands.append((e, k))
    return form, 'false', 'the two sides differ', cands, None


def _judge_divform(nn, factors, r, held, divisor):
    a, b = factors[0][0], factors[1][0]
    if divisor is not None and divisor not in (a.value, b.value):
        divisor = None
    below = [i for i, f in enumerate((a, b)) if r.value < abs(f.value)]
    if divisor is not None:
        below = [i for i, f in enumerate((a, b)) if f.value == divisor][:1]

    def ok(nv, av, bv, rv):
        fs = (av, bv)
        return nv == av * bv + rv and rv >= 0 and all(rv < abs(fs[i]) for i in below)

    if nn.value == a.value * b.value + r.value:
        return 'division', 'true', 'the two sides are equal', [], None
    if divisor is None and len(below) < 2:
        # the written remainder is not below one factor: that factor may still be the divisor the model meant (the remainder then
        # being a wrong number too: `2221234 = 347 x 6395 + 369` after `check 347`), and each choice of divisor fixes other values
        return 'division', 'false', 'the two sides differ; the divisor is not fixed by the line (the remainder is not below both ' \
                                    'factors)', [], None
    cands = []
    if not held and ok(a.value * b.value + r.value, a.value, b.value, r.value):
        cands.append((nn, a.value * b.value + r.value))
    # (q, r) is unique for given N and d: the divisor is the model's input, never the number changed. A factor the written remainder
    # is below may be the divisor (`2221234 = 5167 x 430 + 2004`: 5167 is the divisor tried, 430 the quotient), so only a factor it
    # is not below, or the one a caller names the quotient (`divisor=`), may be changed
    may_divide = set(below) if divisor is None else {i for i, f in enumerate((a, b)) if f.value == divisor}
    if 0 not in may_divide and b.value and (nn.value - r.value) % b.value == 0:
        av = (nn.value - r.value) // b.value
        if av != a.value and ok(nn.value, av, b.value, r.value):
            cands.append((a, av))
    if 1 not in may_divide and a.value and (nn.value - r.value) % a.value == 0:
        bv = (nn.value - r.value) // a.value
        if bv != b.value and ok(nn.value, a.value, bv, r.value):
            cands.append((b, bv))
    rv = nn.value - a.value * b.value
    if ok(nn.value, a.value, b.value, rv):
        cands.append((r, rv))
    completion = None
    if divisor is not None and held and divisor in (a.value, b.value) and divisor != 0:
        q, rr = _divalg(nn.value, divisor)
        dnum, qnum = (a, b) if a.value == divisor else (b, a)
        completion = {'d': divisor, 'q': q, 'r': rr, '_q': qnum, '_r': r}
    return 'division', 'false', 'the two sides differ', cands, completion


def _judge_qrem(nn, d, q, r, held):
    def ok(nv, dv, qv, rv):
        return dv != 0 and nv == dv * qv + rv and 0 <= rv < abs(dv)

    if d.value == 0:
        return None
    if ok(nn.value, d.value, q.value, r.value):
        return 'division (rem)', 'true', 'the division algorithm holds', [], None
    why = 'the two sides differ' if nn.value != d.value * q.value + r.value else 'the remainder is not below the divisor'
    cands = []
    if not held and ok(d.value * q.value + r.value, d.value, q.value, r.value):
        cands.append((nn, d.value * q.value + r.value))
    # the divisor is the model's input: never the number changed
    if (nn.value - r.value) % d.value == 0:
        qv = (nn.value - r.value) // d.value
        if qv != q.value and ok(nn.value, d.value, qv, r.value):
            cands.append((q, qv))
    rv = nn.value - d.value * q.value
    if rv != r.value and ok(nn.value, d.value, q.value, rv):
        cands.append((r, rv))
    qq, rr = _divalg(nn.value, d.value)
    completion = {'d': d.value, 'q': qq, 'r': rr, '_q': q, '_r': r} if held else None
    return 'division (rem)', 'false', why, cands, completion


def _judge_quot(nn, d, b, held):
    """`N / d = b`, b an integer: true under the exact, the integer-part and the nearest-integer readings of `=`."""
    if d.value == 0:
        return None
    n, dv, bv = nn.value, d.value, b.value
    x = Fraction(n, dv)
    fl = x.numerator // x.denominator
    trunc = fl if x >= 0 or x.denominator == 1 else fl + 1
    near = {fl} if x - fl < Fraction(1, 2) else ({fl + 1} if x - fl > Fraction(1, 2) else {fl, fl + 1})
    readings = {fl, trunc} | near
    if bv in readings or n == dv * bv:
        return 'factor pair (quotient)', 'true', 'true under a reading of the quotient', [], None
    cands = []
    if not held:
        cands.append((nn, dv * bv))
    if n % dv == 0:   # the divisor is the model's input: never the number changed
        cands.append((b, n // dv))
    return 'factor pair (quotient)', 'false', 'no reading of the quotient gives it', cands, None


# --------------------------------------------------------------------------------------------------------------------------------
# units of a line

_PIECE = re.compile(r'\{,\}|\\(?:times|cdot|div|text\s*\{[^}]*\}|frac|[,;! ])|\{|\}|(?<![A-Za-z])(?:rem|remainder)\b|(?<=\s)R(?=\s)'
                    r'|(?<=[\d)\s])x(?=\s*[\d(\-−])|[\d\s+\-−–*×·⋅/÷^()=]|(?<=\d),(?=\d{3})')


def _units(line):
    """[(unit text, start in line, is a math span)]: the math spans, or with none the runs of arithmetic around each `=`."""
    spans = [(m.start(g), m.group(g)) for m in _MATH_SPAN.finditer(line) for g in range(1, 5) if m.group(g) is not None]
    if spans:
        return [(t, s, True) for s, t in spans]
    if '$' in line or '\\(' in line or '\\[' in line:
        return []
    # runs of arithmetic pieces (digits, operators, `\times`-like commands, the `rem` words, thousands separators), each run that
    # holds an `=` is a unit
    out, runs = [], []
    for m in _PIECE.finditer(line):
        if runs and runs[-1][1] == m.start():
            runs[-1][1] = m.end()
        else:
            runs.append([m.start(), m.end()])
    for lo, hi in runs:
        text = line[lo:hi]
        if '=' not in text:
            continue
        strip_l = len(text) - len(text.lstrip())
        text = text.strip()
        while text and text[-1] in ',.;:':
            text = text[:-1].rstrip()
        if text:
            out.append((text, lo + strip_l, False))
    return out


_TRIAL_NO = re.compile(r"(?i)^[\s.,;:$`]*(?:no|not divisible)\b[\s.,;!]*(?:(?:so |thus |hence )?(?:not divisible|it is not|it isn't|"
                       r"not a (?:factor|divisor)|(?:does not|doesn't) divide(?: it)?)[\s.!]*)?$")


_TRIAL_YES = re.compile(r"(?i)^[\s.,;:$`]*(?:yes|divisible)\b")


def _asserted(line, start, end, trial_remainder=None):
    """None when the line asserts the unit at [start, end), else the reason it does not. `trial_remainder`: the remainder a division
    form writes; a bare `No` after a nonzero one answers the trial (does the divisor divide N?) and agrees with the line."""
    if '?' in line:
        return 'asked (`?` on the line)'
    m = _APPROX_MARK.search(line)
    if m:
        return f'an approximation marker on the line (`{m.group(0).strip()}`): not asserted as exact'
    before, after = line[:start], line[end:]
    before_txt = re.sub(r'\$[^$]*\$', ' ', before)
    after_txt = re.sub(r'\$[^$]*\$', ' ', after)
    m = _HYPOTHESIS.search(before_txt)
    if m:
        return f'under a hypothesis or negation (`{m.group(0)}` before it)'
    m = _REJECT.search(after_txt)
    if m and not (trial_remainder and _TRIAL_NO.match(after_txt)):
        return f'rejected or doubted on the line (`{m.group(0)}` after it)'
    if trial_remainder and _TRIAL_YES.match(after_txt):
        # the word answers "does the divisor divide N?": `Yes` beside a nonzero remainder disagrees with the line itself, so the word
        # is about something else and the line is not read as asserted (the developer's go-ahead, 2026-11-25; on 144 stored answers
        # `No` followed a nonzero written remainder 766 of 767 times and `Yes` a zero one 7 of 7)
        return 'the word after it (`Yes`) disagrees with the remainder written'
    if re.search(r'\\neq|≠|!=', line):
        return 'an inequality on the line'
    return None


def integers_in(text):
    """Every integer the text writes, thousands separators read (`2,221,234`, `2{,}221{,}234`)."""
    return {int(re.sub(r'\D', '', m.group(0))) for m in _NUMBER.finditer(text)}


class Ledger:
    """The established numbers of one answer, built line by line (absolute values, as `known` takes them):
    - the question's integers;
    - values software steered or put, and numbers a caller adds (the algorithm tracker's own, a step back it steered): `add`;
    - the result of a line software verified true from established numbers (`feed`, after the line is finished): a true product
      x * y = z with z established establishes x and y (one is the model's choice of factor, the other then its exact cofactor), and
      with x and y established establishes z; a true prime factorization of an established N establishes its bases and exponents (it
      is unique); a true division `N = a x b + r` with N established and the remainder below a factor, or `N / d = q rem r`, `N / d =
      q` exact, with N established, establishes its numbers (the divisor is the model's choice; q and r then follow); `E = v` where
      every integer of the expression E is established and v is E's value establishes v. A line not asserted (asked, under a hypothesis, rejected, approximate) establishes nothing, and a number
      the model merely wrote establishes nothing."""

    def __init__(self, question=''):
        self.nums = set(integers_in(question or ''))

    def known(self):
        return set(self.nums)

    def add(self, values):
        for v in values:
            try:
                self.nums.add(abs(int(v)))
            except (TypeError, ValueError):
                pass

    def feed(self, line, verdicts=None):
        """After a finished line: add what it established. `verdicts`: check_line's verdicts of this line with the ledger's numbers
        as they were before it (computed here when not given)."""
        before = set(self.nums)
        vs = check_line(line, before) if verdicts is None else verdicts
        for v in vs:
            if v.status != 'true':
                continue
            nums = {n.role: n.value for n in v.numbers}
            est = {k for k, x in nums.items() if abs(x) in before}
            factors = [k for k in nums if k.startswith('factor')]
            if v.form == 'factorization' and 'N' in est:
                self.add(nums.values())
            elif v.form in ('factor pair', 'product') and ('N' in est or all(k in est for k in nums if k != 'N')):
                self.add(nums.values())
            elif v.form == 'division' and 'N' in est and (any(nums['remainder'] < abs(nums[k]) for k in factors)
                                                         or any(k in est for k in factors)):
                self.add(nums.values())
            elif v.form == 'division (rem)' and 'N' in est:
                self.add([nums['divisor'], nums['quotient'], nums['remainder']])
            elif v.form == 'factor pair (quotient)' and 'N' in est and nums['N'] % nums['divisor'] == 0:
                self.add([nums['divisor'], nums['quotient']])
        self._expressions(line, before)

    def _expressions(self, line, before):
        """`E = v` on the line, E's integers all established and v its value (an integer): v is established."""
        if '=' not in line or '?' in line or _APPROX_MARK.search(line):
            return
        if _HYPOTHESIS.search(re.sub(r'\$[^$]*\$', ' ', line)):
            return
        try:
            from tools.igc.mathexpr import expression_before
        except Exception:   # noqa: BLE001
            return
        for m in re.finditer(r'=\s*\$?\s*(-?\d[\d,]*)(?![\d.,]*\d)', line):
            if line[m.end():m.end() + 1] in ('.',) and line[m.end() + 1:m.end() + 2].isdigit():
                continue
            try:
                got = expression_before(line[:m.start()])
            except Exception:   # noqa: BLE001
                got = None
            if not got:
                continue
            expr, value = got
            ints = integers_in(expr)
            if not ints or _DECIMAL.search(expr) or not all(x in before for x in ints) or getattr(value, 'denominator', 1) != 1:
                continue   # a decimal operand is not established by its integer parts
            if _REJECT.search(re.sub(r'\$[^$]*\$', ' ', line[m.end():])):
                continue
            w = int(m.group(1).replace(',', ''))
            if w == value:
                self.nums.add(abs(w))


def _verdict(status, form, reason, unit, span, numbers=(), step_back=None, candidates=(), completion=None):
    return Verdict(status, form, reason, unit, span, tuple(numbers), step_back, tuple(candidates), completion)


def _named(line, num, role):
    return num._replace(role=role, text=line[num.start:num.end])


def check_line(line, known=(), divisor=None, before=''):
    """One Verdict per unit of `line` that is one of the three forms (see the module's docstring). `known`: integers written before
    the line (question and thinking); the number divided or factored is held when it is among them. `divisor`: a divisor a caller
    knows the line divides by (the algorithm tracker), which fixes the completion of `N = a x b + r`. `before`: the line before it;
    a divisor named there or on the line before the unit, outside any math (`Let's check if 2221234 is divisible by 2237.`), is
    the divisor of `N = a x b + r` when it is exactly one of the two factors."""
    known = set(known)
    out = []
    # a list marker (`-   `, `*   `, `•`, `1.`) is no part of any unit: blanked, offsets kept
    m = re.match(r'\s*(?:[-*•]|\d+[.)])\s+', line)
    if m:
        line = ' ' * m.end() + line[m.end():]
    if re.match(r'\s*(?:[+×]|\\times|\\cdot)', line):
        return out   # a row of a column sum, or a continuation of the line before
    for unit, base, spanned in _units(line):
        if unit.count('=') != 1 or _REFUSE.search(unit) or _DECIMAL.search(unit):
            continue
        if unit.lstrip().startswith(('+', '×', '*', '\\times', '\\cdot', '/', '÷', '\\div')):
            continue
        if re.search(r'\\text\s*\{', unit) and not _REM.search(unit):
            continue
        toks = _tokens(unit, base)
        if toks is None:
            continue
        if not spanned:
            pre, post = line[base - 1:base] if base else '', line[base + len(unit):base + len(unit) + 1]
            if (pre and pre not in ' \t(:;,[`') or (post and post not in ' \t.,;:)]`'):
                continue   # glued to something else (`0.70468 * 10^5`: a decimal's tail)
            if _BLOCK_BEFORE.search(line[:base]):
                continue   # glued to a word, a variable, a function or a preposition: the unit is part of something larger
            if _BLOCK_AFTER.match(line[base + len(unit):]):
                continue
        eq = [i for i, t in enumerate(toks) if t[0] == '=']
        if len(eq) != 1:
            continue
        left, right = _side(toks[:eq[0]]), _side(toks[eq[0] + 1:])
        if left is None or right is None:
            continue
        span = (base, base + len(unit))
        if left[0] == 'quot' and right[0] in ('qrem', 'int'):
            nn, other = None, None
        elif left[0] == 'int' and right[0] in ('prod', 'divform'):
            nn, other = left[1], right
        elif right[0] == 'int' and left[0] in ('prod', 'divform'):
            nn, other = right[1], left
        else:
            continue
        rem = None
        if nn is not None and other[0] == 'divform':
            rem = other[2].value
        elif nn is None and right[0] == 'qrem':
            rem = right[2].value
        why_not = _asserted(line, *span, trial_remainder=rem)
        if nn is not None:
            nn = _named(line, nn, 'N')
            held = abs(nn.value) in known   # established only (a number earlier on the same line is the model's)
            if other[0] == 'prod':
                fs = [(_named(line, b, f'factor {i + 1}'), _named(line, e, f'exponent {i + 1}') if e is not None else None)
                      for i, (b, e) in enumerate(other[1])]
                got = _judge_product(nn, fs, held)
                if got is None:
                    continue
                inputs = set()
                numbers = [nn] + [x for b, e in fs for x in (b, e) if x is not None]
            elif other[0] == 'divform':
                fs = [(_named(line, b, f'factor {i + 1}'), None) for i, (b, _) in enumerate(other[1])]
                r = _named(line, other[2], 'remainder')
                dv = divisor
                if dv is None:
                    # a divisor the line names before the unit, outside any math (`Let's check 107. $1110617 = 107 x ...$`)
                    named = integers_in(re.sub(r'\$[^$]*\$', ' ', before + '\n' + line[:span[0]]))
                    hit = [f.value for f, _ in fs if abs(f.value) in named]
                    if len(hit) == 1:
                        dv = hit[0]
                got = _judge_divform(nn, fs, r, held, dv)
                numbers = [nn, fs[0][0], fs[1][0], r]
                inputs = {f.role for f, _ in fs if dv is not None and f.value == dv}   # the divisor tried: an input
            else:
                continue
        else:
            nn = _named(line, left[1], 'N')
            d = _named(line, left[2], 'divisor')
            held = abs(nn.value) in known   # established only (a number earlier on the same line is the model's)
            inputs = {'divisor'}   # the divisor of `N / d`: the model's choice of what to divide by, an input
            if right[0] == 'qrem':
                q, r = _named(line, right[1], 'quotient'), _named(line, right[2], 'remainder')
                got = _judge_qrem(nn, d, q, r, held)
                numbers = [nn, d, q, r]
            else:
                b = _named(line, right[1], 'quotient')
                got = _judge_quot(nn, d, b, held)
                numbers = [nn, d, b]
            if got is None:
                continue
        form, status, reason, cands, completion = got
        numbers = sorted(numbers, key=lambda x: x.start)
        if why_not is not None:
            out.append(_verdict('unknown', form, why_not + f'; the arithmetic alone says {status}', unit, span, numbers))
            continue
        if status == 'true':
            out.append(_verdict('true', form, reason, unit, span, numbers))
            continue
        cands, dropped = _fixed_by_the_rest(cands, numbers, known, form, held, inputs)
        seen, uniq = set(), []
        for num, v in cands:
            if (num.start, v) not in seen:
                seen.add((num.start, v))
                uniq.append(StepBack(num, v, _fmt(v, num), 'single'))
        step = None
        if len(uniq) == 1:
            step = uniq[0]
            reason += f'; one number alone makes it true: {step.num.role} {step.num.text} -> {step.text}'
        elif len(uniq) > 1:
            reason += '; ambiguous: ' + ', '.join(f'{c.num.role} {c.num.text} -> {c.text}' for c in uniq)
        elif completion is not None:
            q, r = completion['_q'], completion['_r']
            for num, v in sorted(((q, completion['q']), (r, completion['r'])), key=lambda x: x[0].start):
                if num.value != v:
                    step = StepBack(num, v, _fmt(v, num), 'completion')
                    break
            reason += (f'; two or more numbers wrong; dividing {nn.value} by {completion["d"]}: q {completion["q"]}, '
                       f'r {completion["r"]}')
        elif dropped:
            reason += ('; the line does not fix which number is wrong: the other numbers of the line are not established '
                       '(given by the question, verified, or steered)')
        else:
            reason += '; two or more numbers wrong and nothing fixes the rest'
        comp = None if completion is None else {k: v for k, v in completion.items() if not k.startswith('_')}
        out.append(_verdict('false', form, reason, unit, span, numbers, step, uniq, comp))
    return out


def _fixed_by_the_rest(cands, numbers, known, form, held, inputs):
    """(candidates kept, how many dropped): a single change is kept only when every OTHER number of the unit is established (its
    absolute value in `known`) or an input (the divisor). A prime factorization of an established N is unique: its candidates are
    kept as they are (a factor pair of two primes included)."""
    bases = [x for x in numbers if x is not None and x.role.startswith('factor')]
    if held and form in ('factorization', 'factor pair') and bases and all(x.value >= 2 and _is_prime(x.value) for x in bases):
        return list(cands), 0   # every base written prime: a repair keeps them prime (_judge_product), and N's factorization is unique
    kept = []
    for num, v in cands:
        others = [x for x in numbers if x is not None and x.start != num.start]
        if all(x.role in inputs or abs(x.value) in known for x in others):
            kept.append((num, v))
    return kept, len(cands) - len(kept)


def changes_conclusion(v):
    """Does the slip change what follows from the line? (The developer's go-ahead, 2026-11-25: detect every false line, act only where
    the slip changes what follows.) A division with a remainder is written to answer "does d divide N?": a wrong remainder that is
    nonzero where the right one is nonzero leaves that answer as it was, so the act is not needed and the line is only counted; a
    remainder written nonzero where the right one is zero (a factor missed), or zero where it is not, changes it. A factor pair, a
    factorization or an exact quotient has no remainder: its numbers are used as written by what follows, so a false one is acted on."""
    if v.status != 'false' or v.step_back is None:
        return False
    rem = next((n for n in v.numbers if n is not None and n.role == 'remainder'), None)
    if rem is None:
        return True
    if v.completion:
        right = v.completion['r']
    elif v.step_back.num.role == 'remainder':
        right = v.step_back.value
    else:
        right = rem.value
    return (rem.value == 0) != (right == 0)


def acts(line, known=(), divisor=None, before=''):
    """The false verdicts of `line` with a step back: where MIP may go back to `step_back.num.start` and steer `step_back.text`."""
    return [v for v in check_line(line, known, divisor, before) if v.status == 'false' and v.step_back is not None]
