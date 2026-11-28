"""approx_put.py: the value after `\\approx` (round 9 P11, docs/failures.md).

The case, stated without a test set: the model writes `X \\approx` where X is arithmetic software can compute, and its own decimal can be
wrong (round 9 General: 316 of 1,952 readable `\\approx` values off; `(1.01)^{30} \\approx 1.3448888` for 1.3478489). Published work shows
the same on decimal powers and logs (MATH 401, arXiv 2304.02015; MedCalc-Bench audit, arXiv 2603.02222). A value to 10 significant
digits is a true approximation under every reading of `\\approx`, a deliberate estimate (`\\approx 34000`) included, so no rule for
estimates is needed. X is read by mathexpr in its wide mode: the value is spelled as a decimal, so its exact size does not matter.

X may also be a closed expression with no rational value (plan M1): roots of any index, pi, e, logs, trig at any angle, and their
combinations with rationals (`3 - 2\\sqrt{2}`, `\\sqrt[3]{54}`, `\\ln(1.01)`, `\\sin(2.8)`, `\\sin 20^\\circ`, `e^{0.2985}`). It is read
by exactexpr's grammar (its refusals of two readings kept) and its value computed in fixed-point interval arithmetic
(`exactexpr.closed_interval`): every operation rounds outward and every series adds a bound on what it leaves out, so the interval
always holds the value. The 10 digits are given only when both ends of the interval round to the same 10-digit decimal; rounding is
monotone, so every value inside it, the true one included, rounds to them. Otherwise the interval is narrowed (96 to 1,536 bits) and,
still unsettled, nothing is put.

Angle units, from notation only: an angle with pi in it is in radians; with a degree sign, in degrees; with neither, in radians, except
where the text before works in degrees (a degree sign or the word within its last 3,000 characters, the rule `unified_detect` already
uses for `=`): there a bare angle reads both ways and is refused. `\\sin^{-1}` (inverse or reciprocal), `\\arcsin` (radians or degrees),
`\\log x` with no base (10 or e) and `\\lg` (10 or 2) are refused. A bare `e` is Euler's number unless the text names an e of its own
(`exactexpr.euler_free`).

approx_spelled(value) -> str          10 significant digits; `d.ddd \\times 10^{k}` below 1e-4 or from 1e10
approx_found(before) -> (expr, str)   the arithmetic that ends `before` and its value spelled, or None
"""
from decimal import ROUND_HALF_EVEN, Context, Decimal
from fractions import Fraction

DIGITS = 10
WORK_BITS = (96, 192, 384, 768, 1536)   # the scales an interval is computed at, narrower each time, until its digits settle


def approx_spelled(value):
    value = Fraction(value)
    if value == 0:
        return '0'
    ctx = Context(prec=DIGITS, rounding=ROUND_HALF_EVEN)
    d = ctx.divide(Decimal(value.numerator), Decimal(value.denominator))
    sign, digits, exp = d.as_tuple()
    digits = ''.join(map(str, digits)).rstrip('0') or '0'
    top = len(''.join(map(str, d.as_tuple().digits))) + exp - 1   # power of ten of the first digit
    if -4 <= top < 10:
        text = format(d.normalize(), 'f')
        return text
    mantissa = digits[0] + ('.' + digits[1:] if len(digits) > 1 else '')
    return ('-' if sign else '') + f'{mantissa} \\times 10^{{{top}}}'


def _spelled10(value):
    """`value` rounded to 10 significant digits, all 10 written (an irrational value's `1.500000000` is no exact 1.5)."""
    ctx = Context(prec=DIGITS, rounding=ROUND_HALF_EVEN)
    d = ctx.divide(Decimal(value.numerator), Decimal(value.denominator))
    top = d.adjusted()
    d = d.quantize(Decimal(1).scaleb(top - DIGITS + 1), context=ctx)
    sign, digits, _ = d.as_tuple()
    digits = ''.join(map(str, digits))
    if -4 <= top < 10:
        return format(d, 'f')
    return ('-' if sign else '') + f'{digits[0]}.{digits[1:]} \\times 10^{{{top}}}'


def closed_digits(tree, degree_context=False, euler=False):
    """The value of an exactexpr tree to 10 significant digits, each proven, or None. A rational value is spelled as approx_spelled
    spells it."""
    from tools.igc import exactexpr
    exact = exactexpr.closed_exact(tree, euler)
    if exact is not None and exact.rational() is not None:
        return approx_spelled(exact.rational())
    for bits in WORK_BITS:
        got = exactexpr.closed_interval(tree, bits, degree_context, euler)
        if got is None:
            return None
        lo, hi = got
        if lo <= 0 <= hi:
            continue   # the sign is not settled yet
        a = _spelled10(lo)
        if a == _spelled10(hi):
            return a
    return None   # on a rounding edge at every scale: no digit is guessed


def closed_found(text):
    """(expression, its value to 10 digits) for the closed expression that ends `text` on its last line, or None. Starts are tried from the
    left with the `=` reader's rules for where a value cannot start (unified_detect._start_refused); the first that parses as an expression
    decides: a symbol in it refuses the line, it does not hand it to a shorter tail."""
    from tools.igc import exactexpr
    from tools.igc.unified_detect import _DEGREE_TEXT, _lone_number, _start_refused
    line = text.rsplit('\n', 1)[-1]
    degree_context = bool(_DEGREE_TEXT.search(text[-3000:]))
    euler = exactexpr.euler_free(text)
    for i in range(len(line)):
        if not line[i].strip() or line[i] in '$=,;:' or _start_refused(line, i):
            continue
        cand = line[i:].strip().strip('$').strip()
        if not cand or '$' in cand or _lone_number(cand):
            continue
        tree = exactexpr.closed_tree(cand)
        if tree is None:
            continue
        said = closed_digits(tree, degree_context, euler)
        return (cand, said) if said is not None else None
    return None


def approx_found(before):
    from tools.igc.mathexpr import expression_before, wide
    text = before.rstrip().rstrip('$').rstrip()
    with wide():
        got = expression_before(text)
    if got is not None:
        expr, value = got
        return expr, approx_spelled(value)
    return closed_found(text)
