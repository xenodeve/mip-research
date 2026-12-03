"""repeating_decimal.py: the decimal expansion of a rational p/q, exactly (master plan I2; the developer 2026-11-25: "a repeating
decimal's notation is a value software computes").

The statement: for q != 0 with p/q in lowest terms and q = 2^a 5^b m, gcd(m, 10) = 1, the decimal expansion of p/q has a terminating
part of max(a, b) digits after the point and then a repetend whose length is the multiplicative order of 10 mod m (0 when m = 1). Both
come from the division itself: the long division's remainders r_k = 10 r_{k-1} mod q repeat exactly when the repetend closes.

What is computed: sign, whole part, the terminating digits `pre`, the repetend `rep` and its period, and the notations it may be written
in, all of the same value:

    overline   0.1\\overline{6}        (LaTeX)
    parens     0.1(6)
    dot        0.1\\dot{6}, 0.\\dot{1}4285\\dot{7}   (the first and last digit of the repetend dotted)
    dots       0.1666...               (the repetend written out until it shows twice and at least three digits; the `...` reads as
                                        "and so on", so it is a notation only beside the others, never a value on its own)

The bound: nothing is offered when the period is above MAX_PERIOD = 60 (or the terminating part above MAX_PRE = 60). Why 60: (1) every
denominator up to 61 is inside it (the longest period of any q <= 61 is 60, for 61; 59 gives 58, 47 gives 46), so a fraction whose
denominator has one or two digits is covered almost whole; (2) past it the period grows with the denominator (a full-reptend prime p has
period p - 1), so the bound is in effect one on the denominator, and such a value stays available exactly as the fraction p/q (the
General Style's `spelled`) and as a 10-digit cut value (the `\\approx` put, LONG_DIGITS); (3) the repetend is steered one digit per token
(Qwen writes one digit a token), so 60 is one line of thinking held by the channel, the same order as the longest values put today.

The reader: where the thinking writes `p/q = <decimal>` (also `p \\div q`, `p ÷ q`, `\\frac{p}{q}`, a sign before p), the written digits
are compared with the expansion: a terminating decimal written as exact must equal p/q; a decimal cut (`...`, or a non-terminating value
written to some places) agrees when its digits are those of the expansion cut or rounded at its last place; a repeating notation must
have the value p/q. And while the model is writing the digits (`at_end`), the reader knows the digits to come and where the repetend
first closes.

Call surface:
    expand(p, q) -> Expansion(sign, whole, pre, rep)
    notations(p, q) -> dict | None            None past the bound
    continuation(p, q, written) -> Continuation(agrees, wrong_at, next_digits, closes_at)   `written`: the digits after the point
    read_line(line) -> list[Read]             every `p/q = <decimal>` of a finished line
    at_end(text) -> Read | None               a text that ends inside such a decimal: the digits to come
Read(p, q, written, notation, agrees, truth, offer, why, start, next_digits, closes_at)
"""
import re
from collections import namedtuple
from fractions import Fraction

MAX_PERIOD = 60
MAX_PRE = 60

Expansion = namedtuple('Expansion', 'sign whole pre rep')
Continuation = namedtuple('Continuation', 'agrees wrong_at next_digits closes_at')
Read = namedtuple('Read', 'p q written notation agrees truth offer why start next_digits closes_at')


def _order10(m):
    """The multiplicative order of 10 mod m (gcd(m, 10) = 1), from the MathBackend; 1 for m = 1."""
    if m == 1:
        return 0
    from tools.igc.mathbackend import run
    return run('numbers.order', 10, m)


def expand(p, q):
    """The exact expansion of p/q: Expansion(sign '-' or '', whole part, terminating digits, repetend)."""
    if q == 0:
        raise ZeroDivisionError('q = 0')
    x = Fraction(p, q)
    sign = '-' if x < 0 else ''
    x = abs(x)
    whole = x.numerator // x.denominator
    num, den = x.numerator - whole * x.denominator, x.denominator
    a = b = 0
    m = den
    while m % 2 == 0:
        m //= 2
        a += 1
    while m % 5 == 0:
        m //= 5
        b += 1
    pre_len, per = max(a, b), _order10(m)
    if pre_len > 10 ** 6 or per > 10 ** 6:
        raise ValueError('expansion too long to write')
    digits, r = [], num
    for _ in range(pre_len + per):     # the long division itself: digit = 10 r // den, r = 10 r mod den
        r *= 10
        digits.append(str(r // den))
        r %= den
    s = ''.join(digits)
    return Expansion(sign, whole, s[:pre_len], s[pre_len:])


def digit(e, k):
    """The k-th digit after the point (k >= 1) of the expansion e."""
    if k <= len(e.pre):
        return e.pre[k - 1]
    if not e.rep:
        return '0'
    return e.rep[(k - len(e.pre) - 1) % len(e.rep)]


def within_bound(e):
    return len(e.rep) <= MAX_PERIOD and len(e.pre) <= MAX_PRE


def notations(p, q):
    """The notations of p/q, all the same value; None past the bound. A terminating value has only its decimal."""
    e = expand(p, q)
    if not within_bound(e):
        return None
    head = f'{e.sign}{e.whole}.'
    if not e.rep:
        return {'decimal': f'{e.sign}{e.whole}' + (f'.{e.pre}' if e.pre else '')}
    dots = e.rep
    while len(dots) < 2 * len(e.rep) or len(dots) < 3:
        dots += e.rep[len(dots) % len(e.rep)]
    dot = (f'\\dot{{{e.rep}}}' if len(e.rep) == 1 else f'\\dot{{{e.rep[0]}}}{e.rep[1:-1]}\\dot{{{e.rep[-1]}}}')
    return {
        'overline': f'{head}{e.pre}\\overline{{{e.rep}}}',
        'parens': f'{head}{e.pre}({e.rep})',
        'dot': f'{head}{e.pre}{dot}',
        'dots': f'{head}{e.pre}{dots}...',
    }


def continuation(p, q, written):
    """`written`: the digits after the point the model wrote so far. Continuation(agrees, wrong_at, next_digits, closes_at):
    agrees when every written digit is the expansion's; wrong_at the 0-based index of the first that is not; next_digits the digits
    from the end of `written` up to where the repetend next closes (the end of the terminating part plus a whole number of periods,
    at least one); closes_at that index. A terminating expansion closes at its last digit."""
    e = expand(p, q)
    for k, ch in enumerate(written):
        if ch != digit(e, k + 1):
            return Continuation(False, k, None, None)
    n = len(written)
    if not e.rep:
        end = len(e.pre)
        return Continuation(n <= end or set(written[end:]) <= {'0'}, None, e.pre[n:] if n < end else '', end)
    if not within_bound(e):
        return Continuation(True, None, None, None)
    p0, per = len(e.pre), len(e.rep)
    if n < p0 + per:
        end = p0 + per
    else:
        end = p0 + per * (-(-(n - p0) // per))
        if end == n:
            end += per
    return Continuation(True, None, ''.join(digit(e, k) for k in range(n + 1, end + 1)), end)


# --------------------------------------------------------------------------------------------------------------------------------
# reading the thinking

_INT = r'(\d{1,3}(?:,\d{3})+(?!\d)|\d+)'
_QUOT = (r'(?:(?P<s1>-|−)\s*)?(?:\\[dt]?frac\s*\{\s*' + _INT + r'\s*\}\s*\{\s*' + _INT + r'\s*\}|' + _INT
         + r'\s*(?:/|÷|\\div\b)\s*' + _INT + r')')
# p/q must be the whole side: nothing that computes with it before (an operator, a bracket, a number) or after the decimal
# a word before p/q is fine (`so 1/7 = ...`) unless it is an operation on it (`2 x 1/9`, `3 times 1/7`, `half of 3/4`, `1 minus 1/4`)
_OPERATION_WORDS = (r'x|times|of|minus|plus|by|over|into|and|less|half|twice|double|triple|thrice|divided|multiplied|add|added|'
                    r'subtract|subtracted|than|to|from|with|squared|cubed|power|root|mod|modulo|percent')
_BEFORE_OK = re.compile(r'(?:^|[$:,=]|\\\(|\\\[|(?<![\\])\b(?!(?:' + _OPERATION_WORDS + r')\b)[A-Za-z]+|\\approx|≈)\s*$', re.I)
_AFTER_BAD = re.compile(r'^\s*(?:[-+*/×·÷^(\d%]|\\%|\\times|\\cdot|\\div|\\frac)')   # `1/8 = 12.5%` is no decimal of 1/8
_DEC = (r'(?P<s2>-|−)?\s*(?P<whole>\d+)\.(?P<frac>(?:\d|\\overline\s*\{\s*\d+\s*\}|\\dot\s*\{\s*\d\s*\}|\(\d+\))+)'
        r'(?P<dots>\s*(?:\.\.\.|\\ldots|\\dots|\\cdots|…))?')
_LINE = re.compile(r'(?<![\d.^_])' + _QUOT + r'\s*(?:=|\\approx|≈)\s*\$?\s*' + _DEC)
_END = re.compile(r'(?<![\d.^_])' + _QUOT + r'\s*=\s*\$?\s*(?P<s2>-|−)?\s*(?P<whole>\d+)\.(?P<frac>\d*)$')


def _pq(m):
    g = [x for x in m.groups()[1:5]]
    p, q = (g[0], g[1]) if g[0] is not None else (g[2], g[3])
    p, q = int(p.replace(',', '')), int(q.replace(',', ''))
    return (-p if m.group('s1') else p), q


def _parse_frac(frac):
    """(digits, repeating part or None, notation) of the digits after the point as written."""
    m = re.fullmatch(r'(\d*)\\overline\s*\{\s*(\d+)\s*\}', frac)
    if m:
        return m.group(1), m.group(2), 'overline'
    m = re.fullmatch(r'(\d*)\((\d+)\)', frac)
    if m:
        return m.group(1), m.group(2), 'parens'
    m = re.fullmatch(r'(\d*)\\dot\s*\{\s*(\d)\s*\}(?:(\d*)\\dot\s*\{\s*(\d)\s*\})?', frac)
    if m:
        rep = m.group(2) + ((m.group(3) or '') + m.group(4) if m.group(4) else '')
        return m.group(1), rep, 'dot'
    if re.fullmatch(r'\d+', frac):
        return frac, None, 'digits'
    return None


def _value(sign, whole, pre, rep):
    v = Fraction(int(whole)) + (Fraction(int(pre), 10 ** len(pre)) if pre else 0)
    if rep:
        v += Fraction(int(rep), (10 ** len(rep) - 1) * 10 ** len(pre))
    return -v if sign else v


def read_line(line):
    """Every `p/q = <decimal>` of a finished line, judged against the expansion of p/q."""
    out = []
    for m in _LINE.finditer(line):
        if not _BEFORE_OK.search(line[:m.start()]) or _AFTER_BAD.match(line[m.end():]):
            continue   # p/q or the decimal is part of a longer expression (`0.7 / (-1/185) = -129.5`, `\approx 2.77 / 0.59`)
        p, q = _pq(m)
        if q == 0:
            continue
        got = _parse_frac(m.group('frac'))
        if got is None:
            continue
        pre, rep, kind = got
        x = Fraction(p, q)
        neg = bool(m.group('s2'))
        whole = int(m.group('whole'))
        try:
            e = expand(p, q)
        except ValueError:
            continue
        cut = bool(m.group('dots')) or '\\approx' in m.group(0) or '≈' in m.group(0)
        if kind != 'digits':
            agrees = _value(neg, whole, pre, rep) == x
            notation = kind
        else:
            notation = 'cut' if cut else 'digits'
            sign_ok = neg == (x < 0)
            whole_ok = whole == e.whole
            if not (sign_ok and whole_ok):
                agrees = False
            elif not cut and _value(neg, whole, pre, None) == x:
                agrees = True
            else:
                # cut or rounded at its last place: the written digits are the expansion's, or the expansion rounded there
                k = len(pre)
                exact = ''.join(digit(e, i) for i in range(1, k + 1))
                scaled = abs(x) * 10 ** k
                rounded = (scaled * 2 + 1) // 2
                agrees = pre == exact or (int(str(whole) + pre) == rounded)
                if not cut and e.rep == '' and not agrees:
                    agrees = False
        noted = notations(p, q)
        truth = noted['overline'] if noted and 'overline' in noted else (noted['decimal'] if noted else
                                                                         f'{e.sign}{e.whole}.{(e.pre + e.rep)[:12]}...')
        why = '' if noted else f'period {len(e.rep)} above the bound {MAX_PERIOD}'
        out.append(Read(p, q, m.group(0), notation, agrees, truth, noted, why, m.start(), None, None))
    return out


def at_end(text):
    """The text ends inside the digits of `p/q = 0.142...`: the digits to come up to where the repetend next closes, or None
    (not this form, past the bound, or a digit already off the expansion: then `agrees` is False and nothing is offered)."""
    tail = text[-400:]
    m = _END.search(tail)
    if not m or not _BEFORE_OK.search(tail[:m.start()]):
        return None
    p, q = _pq(m)
    if q == 0:
        return None
    x = Fraction(p, q)
    if bool(m.group('s2')) != (x < 0) or int(m.group('whole')) != abs(x.numerator) // x.denominator:
        return Read(p, q, m.group(0), 'digits', False, None, None, 'the whole part or sign is not that of p/q', len(text) - len(tail)
                    + m.start(), None, None)
    try:
        c = continuation(p, q, m.group('frac'))
    except ValueError:
        return None
    if not c.agrees:
        return Read(p, q, m.group(0), 'digits', False, None, None, f'digit {c.wrong_at + 1} after the point is off', len(text)
                    - len(tail) + m.start(), None, None)
    noted = notations(p, q)
    if noted is None:
        return Read(p, q, m.group(0), 'digits', True, None, None, f'period above the bound {MAX_PERIOD}', len(text) - len(tail)
                    + m.start(), None, None)
    return Read(p, q, m.group(0), 'digits', True, noted.get('overline', noted.get('decimal')), noted, '', len(text) - len(tail)
                + m.start(), c.next_digits, c.closes_at)
