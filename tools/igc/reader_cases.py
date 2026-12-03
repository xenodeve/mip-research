"""reader_cases.py: generated cases for the readers of 2026-11-25 (master plan T8): object x operation x notation, with exact arithmetic
as the oracle (Python's integers and the MathBackend's `numbers.repeating_decimal` / `numbers.decimal_expansion`), never a test set's rows.

Each case is built from the grammar of the notation, and its expected verdict from the oracle alone:
- closed equations (closed_equation): the division algorithm (`N = d x q + r`, `N / d = q rem r`), the factor pair (`N = a x b`,
  `a x b = N`, `N / a = b`, `\\frac{N}{a} = b`) and the prime factorization, each true, and false with one number changed (the oracle
  finds every single change that makes the line true under every reading by solving each number alone, and expects a step back only
  when there is exactly one); in every notation: `\\times`, `\\cdot`, `*`, `x`, `×`; plain, `$...$`, `\\(...\\)`; thousands
  separators `,` and `{,}`; `\\text{ rem }`, `rem`, `remainder`, `R`; `/`, `\\div`, `÷`; negative numbers; a list marker or a lead word.
- near misses that must not be judged false: the line asked (`?`), under a hypothesis word (`If`, `Suppose`, `Maybe`), rejected after
  it (`wrong`, `Wait`), working modulo m, a chain of two `=`, a cut decimal, a column-sum row, a decimal's tail glued before it, a
  variable on one side.
- the algorithm tracker (algorithm_track): Euclid chains (division, `rem` and `\\gcd` notations), trial divisions, long divisions with
  their dividend named and with only zeros brought down; the oracle's next step is Python's own loop; and broken chains (a restart) that
  must end the state.
- the repeating decimal (repeating_decimal): p/q in every notation, true and with one digit changed; cut decimals; the continuation of
  digits being written; the bound.

cases(seed, n) -> dict form -> list of case dicts; run(seed, n) -> (reach, failures): reach[form] = (passed, total).
"""
import random
from fractions import Fraction

from tools.igc import algorithm_track, closed_equation, repeating_decimal

MULS = [r'\times', r'\cdot', '*', 'x', '×']
WRAPS = [('{}', 'plain'), ('${}$', 'dollar'), (r'\({}\)', 'paren')]
LEADS = ['', 'So ', 'Then ', '*   ', '- ', 'Check: ']
REMS = [r'\text{ rem }', 'rem', 'remainder', 'R']
DIVS = ['/', r'\div', '÷']


def _sep(n, rng):
    """n written plain, with `,` or with `{,}` thousands separators."""
    s = str(abs(n))
    style = rng.choice(['', '', ',', '{,}']) if abs(n) >= 10000 else ''
    if style:
        head = len(s) % 3 or 3
        s = s[:head] + ''.join(style + s[i:i + 3] for i in range(head, len(s), 3))
    return ('-' if n < 0 else '') + s


def _wrap(body, rng, latex_ok=True):
    w, kind = rng.choice(WRAPS if latex_ok else WRAPS[:1])
    return rng.choice(LEADS) + w.format(body), kind


def _is_prime(n):
    from tools.igc.mathbackend import run
    return run('numbers.is_prime', n)


# ---------------------------------------------------------------------------------------------------------------------------
# the oracle for one changed number: every single change that makes the line true under every reading

def _single_changes_div(N, a, b, r, held):
    """For `N = a x b + r`: each number solved alone; kept when the equation holds, r >= 0 and r below every factor the written r was
    below. A factor the written r is below may be the divisor, an input: it is not changed."""
    below = [i for i, f in enumerate((a, b)) if r < abs(f)]
    out = set()
    if len(below) < 2:
        return out   # a factor the remainder is not below may still be the divisor meant: the line does not fix the divisor

    def ok(n, x, y, rr):
        return n == x * y + rr and rr >= 0 and all(rr < abs((x, y)[i]) for i in below)
    if not held and ok(a * b + r, a, b, r):
        out.add(('N', a * b + r))
    for k, (role, (num, other)) in enumerate((('factor 1', (N - r, b)), ('factor 2', (N - r, a)))):
        if k in below:
            continue
        if other and num % other == 0:
            v = num // other
            x, y = (v, b) if role == 'factor 1' else (a, v)
            if v != (a if role == 'factor 1' else b) and ok(N, x, y, r):
                out.add((role, v))
    if N - a * b != r and ok(N, a, b, N - a * b):
        out.add(('remainder', N - a * b))
    return out


def _single_changes_rem(N, d, q, r, held):
    out = set()

    def ok(n, dd, qq, rr):
        return dd != 0 and n == dd * qq + rr and 0 <= rr < abs(dd)
    if not held and ok(d * q + r, d, q, r) and d * q + r != N:
        out.add(('N', d * q + r))
    if (N - r) % d == 0 and (N - r) // d != q and ok(N, d, (N - r) // d, r):
        out.add(('quotient', (N - r) // d))
    if N - d * q != r and ok(N, d, q, N - d * q):
        out.add(('remainder', N - d * q))
    return out


def _single_changes_prod(N, factors, held, prime_form):
    """factors: [(base, exp or None)]."""
    def val(fs):
        v = 1
        for b, e in fs:
            v *= b ** (e or 1)
        return v
    out = set()
    if not held:
        out.add(('N', val(factors)))
    for i, (b, e) in enumerate(factors):
        rest = val(factors[:i] + factors[i + 1:])
        if rest == 0 or N % rest:
            continue
        t = N // rest
        k = e or 1
        root = round(abs(t) ** (1 / k)) if t else 0
        for c in (root - 1, root, root + 1):
            cc = c if t >= 0 else -c
            if c >= 0 and cc ** k == t and cc != b and (cc >= 0) == (b >= 0) and (not prime_form or (cc >= 2 and _is_prime(cc))):
                out.add((f'factor {i + 1}', cc))
        if e is not None and abs(b) >= 2:
            x, j = 1, 0
            while abs(x) < abs(t) and j < 300:
                x *= b
                j += 1
            if x == t and j != e and j >= 1:
                out.add((f'exponent {i + 1}', j))
    return out


def _established_only(ch, written, est, inputs=()):
    """The single changes kept when every OTHER number of the line is established (its absolute value in `est`) or an input
    (closed_equation's rule, from the statement: a false line alone does not fix which of its numbers is wrong). `written`: role ->
    value as the line writes it."""
    return {(role, v) for role, v in ch
            if all(r in inputs or abs(x) in est for r, x in written.items() if r != role)}


# ---------------------------------------------------------------------------------------------------------------------------
# closed equations

def _divform_case(rng, wrong):
    d = rng.choice([rng.randint(2, 99), rng.randint(100, 9999)])
    N = rng.randint(d * 3, d * 3 + rng.choice([10 ** 4, 10 ** 7, 10 ** 10]))
    if rng.random() < 0.15:
        N = -N
    q, r = divmod(N, d)
    held = rng.random() < 0.7
    roles = {'N': N, 'd': d, 'q': q, 'r': r}
    if wrong:
        role = rng.choice(['q', 'r', 'r', 'N'])
        delta = rng.choice([-10, -1, 1, 2, 10, 100])
        roles[role] = roles[role] + delta
        if roles['r'] < 0 or roles[role] == 0:
            return None
    swap = rng.random() < 0.3
    a, b = (roles['q'], roles['d']) if swap else (roles['d'], roles['q'])
    mul = rng.choice(MULS)
    fa = _sep(a, rng) if a >= 0 else f'({_sep(a, rng)})'
    fb = _sep(b, rng) if b >= 0 else f'({_sep(b, rng)})'
    body = f"{_sep(roles['N'], rng)} = {fa} {mul} {fb} + {_sep(roles['r'], rng)}"
    if mul == 'x' and '(' in body:
        return None
    line, kind = _wrap(body, rng)
    if roles['q'] == d:
        return None   # both factors would be the divisor
    known = {abs(N)} if held else set()   # the established numbers: the true N, when the text established it
    given = d if rng.random() < 0.5 else None
    true = roles['N'] == a * b + roles['r']
    step = None
    if not true and given is not None and abs(roles['N']) in known:
        cq, cr = divmod(roles['N'], d)
        step = (('factor 1' if swap else 'factor 2'), cq) if roles['q'] != cq else ('remainder', cr)
    return dict(form='division', notation=f'{kind}/{mul}' + ('/divisor given' if given else ''), line=line, known=known,
                divisor=given, status='true' if true else 'false', step=step, ambiguous=False)


def _rem_case(rng, wrong):
    d = rng.choice([rng.randint(2, 99), rng.randint(100, 99999)])
    N = rng.randint(0, rng.choice([10 ** 3, 10 ** 6, 10 ** 9]))
    q, r = divmod(N, d)
    roles = {'N': N, 'd': d, 'q': q, 'r': r}
    held = rng.random() < 0.7
    if wrong:
        role = rng.choice(['q', 'r', 'r'])
        roles[role] += rng.choice([-3, -1, 1, 1, 5])
        if roles['r'] < 0 or roles['q'] < 0:
            return None
    rem = rng.choice(REMS)
    div = rng.choice(DIVS + ['frac'])
    left = (rf"\frac{{{_sep(N, rng)}}}{{{_sep(d, rng)}}}" if div == 'frac' else f"{_sep(N, rng)} {div} {_sep(d, rng)}")
    body = f"{left} = {_sep(roles['q'], rng)} {rem} {_sep(roles['r'], rng)}"
    latex = '\\' in body
    line, kind = _wrap(body, rng, latex_ok=True)
    if latex and kind == 'plain':
        line = line.replace(body, f'${body}$')
        kind = 'dollar'
    if rem == 'R' and kind != 'plain':
        return None
    known = {N} if held else set()
    ch = _established_only(_single_changes_rem(N, d, roles['q'], roles['r'], held),
                           {'N': N, 'divisor': d, 'quotient': roles['q'], 'remainder': roles['r']}, known, ('divisor',))
    true = N == d * roles['q'] + roles['r'] and 0 <= roles['r'] < d
    step = next(iter(ch)) if len(ch) == 1 and not true else None
    if not true and not ch and held:
        cq, cr = divmod(N, d)
        step = ('quotient', cq) if roles['q'] != cq else ('remainder', cr)   # the completion: first wrong in writing order
    return dict(form='division (rem)', notation=f'{kind}/{div}/{rem}', line=line, known=known, status='true' if true else 'false',
                step=step, ambiguous=len(ch) > 1 and not true)


def _pair_case(rng, wrong):
    a = rng.randint(2, 999)
    b = rng.randint(2, 99999)
    N = a * b
    if rng.random() < 0.1:
        N, a = -N, -a
    held = rng.random() < 0.7
    roles = [N, a, b]
    if wrong:
        k = rng.choice([0, 1, 2])
        roles[k] += rng.choice([-2, -1, 1, 3])
        if roles[1] == 0 or roles[2] == 0:
            return None
    mul = rng.choice(MULS)
    fa = _sep(roles[1], rng) if roles[1] >= 0 else f'({_sep(roles[1], rng)})'
    style = rng.choice(['N = a b', 'a b = N', 'N / a = b', 'frac'])
    if style == 'N = a b':
        body = f'{_sep(roles[0], rng)} = {fa} {mul} {_sep(roles[2], rng)}'
    elif style == 'a b = N':
        body = f'{fa} {mul} {_sep(roles[2], rng)} = {_sep(roles[0], rng)}'
    elif style == 'N / a = b':
        if roles[1] < 0:
            return None
        body = f'{_sep(roles[0], rng)} {rng.choice(DIVS)} {_sep(roles[1], rng)} = {_sep(roles[2], rng)}'
    else:
        if roles[1] < 0:
            return None
        body = rf'\frac{{{_sep(roles[0], rng)}}}{{{_sep(roles[1], rng)}}} = {_sep(roles[2], rng)}'
    if mul == 'x' and '(' in body:
        return None
    line, kind = _wrap(body, rng)
    if '\\' in body and kind == 'plain':
        line, kind = line.replace(body, f'${body}$'), 'dollar'
    known = {abs(roles[0])} if held else set()
    for k in (1, 2):   # a factor the text established before (the question, a verified line, a steered value)
        if roles[k] == (a, b)[k - 1] and rng.random() < 0.5:
            known.add(abs(roles[k]))
    n, x, y = roles
    if style.startswith('N /') or style == 'frac':
        fl = Fraction(n, x)
        readings = {fl.numerator // fl.denominator}
        lo = fl.numerator // fl.denominator
        readings |= {lo + 1} if fl - lo > Fraction(1, 2) else ({lo, lo + 1} if fl - lo == Fraction(1, 2) else set())
        if fl < 0 and fl.denominator != 1:
            readings.add(lo + 1)
        true = n == x * y or y in readings
        ch = set()
        if not true:
            if not held:
                ch.add(('N', x * y))
            if n % x == 0:   # the divisor is an input: never changed
                ch.add(('quotient', n // x))
            ch = _established_only(ch, {'N': n, 'divisor': x, 'quotient': y}, known, ('divisor',))
        return dict(form='factor pair (quotient)', notation=f'{kind}/{style}', line=line, known=known,
                    status='true' if true else 'false', step=next(iter(ch)) if len(ch) == 1 and not true else None,
                    ambiguous=len(ch) > 1 and not true)
    true = n == x * y
    both_prime = x >= 2 and y >= 2 and _is_prime(x) and _is_prime(y)
    ch = _single_changes_prod(n, [(x, None), (y, None)], abs(n) in known, both_prime) if not true else set()
    if not (both_prime and abs(n) in known):   # two primes and N established: N's factorization is unique, the repair fixed
        ch = _established_only(ch, {'N': n, 'factor 1': x, 'factor 2': y}, known)
    return dict(form='factor pair', notation=f'{kind}/{style}/{mul}', line=line, known=known, status='true' if true else 'false',
                step=next(iter(ch)) if len(ch) == 1 and not true else None, ambiguous=len(ch) > 1 and not true)


def _established_product_case(rng):
    """`x * y = z` false in one number (a factor, or the product: a wrong earlier result written again), with a chosen set of the
    other numbers established. The oracle: the wrong number is stepped back exactly when the two others are established (and the
    change is whole); with fewer, nothing is fixed."""
    x, y = rng.randint(2, 9999), rng.randint(2, 999999)
    z = x * y
    wrong = rng.choice(['factor 1', 'factor 2', 'N'])
    w = {'factor 1': x, 'factor 2': y, 'N': z}
    w[wrong] += rng.choice([-1, 1, 7, 10, 1000]) * (1 if wrong != 'N' else rng.choice([1, 3, 100]))
    if w['factor 1'] <= 1 or w['factor 2'] <= 1:
        return None
    others = [k for k in w if k != wrong]
    est_roles = rng.choice([[], others[:1], others[1:], others])
    known = {abs(w[k]) for k in est_roles}
    if abs(w[wrong]) in known or any(abs(w[k]) == abs(w[wrong]) for k in others):
        return None
    mul = rng.choice(MULS)
    style = rng.choice(['N = a b', 'a b = N'])
    body = (f"{_sep(w['N'], rng)} = {_sep(w['factor 1'], rng)} {mul} {_sep(w['factor 2'], rng)}" if style == 'N = a b' else
            f"{_sep(w['factor 1'], rng)} {mul} {_sep(w['factor 2'], rng)} = {_sep(w['N'], rng)}")
    line, kind = _wrap(body, rng)
    both_prime = _is_prime(w['factor 1']) and _is_prime(w['factor 2'])
    ch = _single_changes_prod(w['N'], [(w['factor 1'], None), (w['factor 2'], None)], abs(w['N']) in known, both_prime)
    if not (both_prime and abs(w['N']) in known):   # two primes and N established: N's factorization is unique, the repair fixed
        ch = _established_only(ch, w, known)
    return dict(form='factor pair', notation=f'established {len(est_roles)} of 2/{wrong} wrong/{kind}/{style}', line=line,
                known=known, status='false', step=next(iter(ch)) if len(ch) == 1 else None, ambiguous=len(ch) > 1)


def _factorization_case(rng, wrong):
    primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 97, 101, 1009]
    ps = sorted(rng.sample(primes, rng.randint(2, 4)))
    es = [rng.choice([1, 1, 2, 3, 4]) for _ in ps]
    N = 1
    for p, e in zip(ps, es):
        N *= p ** e
    if N >= closed_equation.MAX_ABS:
        return None   # past the reader's bound no number is read
    held = rng.random() < 0.8
    fs = [(p, e) for p, e in zip(ps, es)]
    if wrong:
        i = rng.randrange(len(fs))
        p, e = fs[i]
        if rng.random() < 0.5:
            fs[i] = (p, e + rng.choice([-1, 1]) if e > 1 else e + 1)
        else:
            alt = [x for x in primes if x not in ps]
            fs[i] = (rng.choice(alt), e)
    mul = rng.choice([r'\times', r'\cdot', '×', '*'])
    brace = rng.random() < 0.5
    parts = [str(p) if e == 1 else (f'{p}^{{{e}}}' if brace else f'{p}^{e}') for p, e in fs]
    body = f'{_sep(N, rng)} = ' + f' {mul} '.join(parts)
    line, kind = _wrap(body, rng)
    if '\\' in body and kind == 'plain':
        line, kind = line.replace(body, f'${body}$'), 'dollar'
    exps = [(p, e if e != 1 else None) for p, e in fs]
    val = 1
    for p, e in fs:
        val *= p ** e
    true = val == N
    ch = _single_changes_prod(N, exps, held, len(fs) > 1 and all(_is_prime(p) for p, _ in fs)) if not true else set()
    if not held or not all(_is_prime(p) for p, _ in fs):
        written = {'N': N}
        for i, (p, e) in enumerate(fs):
            written[f'factor {i + 1}'] = p
            if e != 1:
                written[f'exponent {i + 1}'] = e
        ch = _established_only(ch, written, {N} if held else set())
    return dict(form='factorization', notation=f'{kind}/{mul}/{"braced" if brace else "bare"}', line=line,
                known={N} if held else set(), status='true' if true else 'false',
                step=next(iter(ch)) if len(ch) == 1 and not true else None, ambiguous=len(ch) > 1 and not true)


def _near_miss(rng):
    """A line of one of the forms, false by arithmetic, in a context that must not give 'false': (line, kind)."""
    d = rng.randint(3, 400)
    N = rng.randint(1000, 10 ** 7)
    q, r = divmod(N, d)
    r_bad = (r + rng.randint(1, d - 1)) % d
    if r_bad == r:
        r_bad = (r + 1) % d
    mul = rng.choice(MULS)
    core = f'{N} = {d} {mul} {q} + {r_bad}'
    kind = rng.choice(['asked', 'hypothesis', 'rejected', 'mod', 'chain', 'decimal', 'column', 'glued', 'variable', 'approx'])
    if kind == 'asked':
        line = rng.choice([f'Is ${core}$?', f'${core}$? No.', f'{core}?'])
    elif kind == 'hypothesis':
        line = rng.choice([f'If ${core}$, then', f'Suppose {core}.', f'Maybe ${core}$.', f'If it was {core}, the remainder'])
    elif kind == 'rejected':
        line = rng.choice([f'${core}$. Wrong.', f'${core}$, wait.', f'{core} is incorrect.', f'${core}$ (mistake)'])
    elif kind == 'mod':
        line = rng.choice([f'${core} \\pmod{{{d + 1}}}$', f'{core} (mod {d + 1})', f'{core} mod {d + 1}'])
    elif kind == 'chain':
        line = f'${N} = {d} {mul} {q} + {r_bad} = {d * q + r_bad}$'
    elif kind == 'decimal':
        line = rng.choice([f'${N} / {d} = {q}.{rng.randint(10, 99)}...$', f'{N} / {d} = {q}.{rng.randint(1, 9)}'])
        return line, kind
    elif kind == 'column':
        line = rng.choice([f'+ {d} {mul} {q} = {d * q + 1}', f'  + {N} = {N + 1}', f'\\times {d} = {d + 1}'])
    elif kind == 'glued':
        line = f'So 0.{N} * 10^5 = {N * 10 ** 5 + 1}.'
    elif kind == 'variable':
        line = rng.choice([f'x = {d} {mul} {q} + {r_bad}', f'N = {d} {mul} {q} + {r_bad}', f'$a_{{{d}}} = {q} + {r_bad}$'])
    else:
        line = rng.choice([f'${N} \\approx {d} \\times {q} + {r_bad}$', f'{N} ≈ {d} * {q} + {r_bad}'])
    return line, kind


# ---------------------------------------------------------------------------------------------------------------------------
# tracker and decimal cases

def _euclid_lines(a, b, style, rng):
    lines = []
    x, y = a, b
    while y:
        q, r = divmod(x, y)
        mul = rng.choice(MULS[:3])
        if style == 'div':
            lines.append(f'${x} = {q} {mul} {y} + {r}$' if rng.random() < 0.5 else f'${x} = {y} {mul} {q} + {r}$')
        elif style == 'rem':
            lines.append(f'${x} \\div {y} = {q} \\text{{ rem }} {r}$')
        else:
            lines.append(f'$\\gcd({x}, {y}) = \\gcd({y}, {r})$')
        x, y = y, r
    return lines


def _tracker_case(rng):
    kind = rng.choice(['euclid', 'euclid', 'trial', 'long', 'long0', 'broken'])
    if kind == 'euclid':
        g = rng.randint(1, 50)
        a, b = g * rng.randint(50, 5000), g * rng.randint(2, 49)
        if a <= b:
            a, b = b + a, b
        style = rng.choice(['div', 'rem', 'gcd'])
        lines = _euclid_lines(a, b, style, rng)
        if len(lines) < 3:
            return None
        return dict(form='tracker euclid', notation=style, lines=lines, a=a, b=b, question=f'Find gcd({a}, {b}).')
    if kind == 'trial':
        N = rng.randint(10 ** 5, 10 ** 9)
        small = [2, 3, 5, 7, 11, 13, 17, 19, 23]
        k = rng.randint(4, 8)
        ds = small[:k]
        near = rng.random() < 0.5
        if near:   # then on past the square root, where the quotient is about the divisor's size: `N = d x q + r`, either first
            root = int(N ** 0.5)
            ds += [p for p in range(max(29, root - 40), root + 40) if all(p % s for s in range(2, int(p ** 0.5) + 1))][:8]
        lines, slip = [], None
        for i, d in enumerate(ds):
            q, r = divmod(N, d)
            if i >= k:
                wrong_r = i == k + 2 and r > 1
                rr = r - 1 if wrong_r else r
                if wrong_r:
                    slip = (len(lines), d, q, r)
                a, b = (d, q) if rng.random() < 0.5 or d < q else (q, d)
                lines.append(f'${N} = {a} \\times {b} + {rr}$')
                continue
            lines.append(rng.choice([f'${N} = {d} \\times {q} + {r}$', f'{N} / {d} = {q} rem {r}', f'Is {N} divisible by {d}? No.'
                                     if r else f'{N} / {d} = {q}']))
        return dict(form='tracker trial', notation='past the root' if near else 'small divisors', lines=lines, N=N, ds=ds,
                    slip=slip, question=f'Is {N} prime?')
    if kind in ('long', 'long0'):
        d = rng.randint(3, 997)
        D = rng.randint(d + 1, 10 ** 7)
        lines = [f'Compute {D} / {d} by long division.'] if kind == 'long' else []
        digits = str(D)
        if kind == 'long':
            x = int(digits[0])
            rest = digits[1:]
            while x < d and rest:
                x = 10 * x + int(rest[0])
                rest = rest[1:]
        else:
            x, rest = D % d or 1, ''
        steps = []
        for _ in range(len(rest) + rng.randint(3, 6)):
            q, r = divmod(x, d)
            steps.append((x, q, r))
            c = int(rest[0]) if rest else 0
            rest = rest[1:]
            x = 10 * r + c
        for x, q, r in steps:
            lines.append(f'${x} \\div {d} = {q} \\text{{ rem }} {r}$')
        given = D if kind == 'long' else (int(str(steps[0][0]).rstrip('0') or '0'))
        return dict(form='tracker long division', notation=kind, lines=lines, steps=steps, d=d, question=f'Divide {given} by {d}.')
    # a chain that restarts: the state must end, nothing after it judged against the old chain
    a, b = rng.randint(500, 9000), rng.randint(20, 400)
    lines = _euclid_lines(a, b, 'div', rng)[:3]
    c = rng.randint(500, 9000)
    lines += [f'${c} = 1 \\times {c - 7} + 7$']
    return dict(form='tracker broken chain', notation='restart', lines=lines, a=a, b=b)


def _decimal_case(rng):
    from tools.igc.mathbackend import run
    q = rng.choice([rng.randint(2, 30), rng.randint(31, 200), rng.choice([7, 13, 17, 19, 61, 97, 101, 137])])
    p = rng.randint(1, 3 * q)
    if rng.random() < 0.1:
        p = -p
    ip, pre, rep = run('numbers.repeating_decimal', abs(Fraction(p, q)))
    sign = '-' if p < 0 else ''
    kind = rng.choice(['overline', 'parens', 'dot', 'dots', 'cut-off', 'continue', 'continue-off'])
    in_bound = len(rep) <= repeating_decimal.MAX_PERIOD
    lhs = rng.choice([f'{p}/{q}', rf'\frac{{{abs(p)}}}{{{q}}}' if p > 0 else f'{p}/{q}', f'{p} \\div {q}'])
    if kind in ('continue', 'continue-off'):
        digits = run('numbers.decimal_expansion', Fraction(abs(p), q), 80).split('.')[1]
        k = rng.randint(0, 20)
        written = digits[:k]
        if kind == 'continue-off' and k:
            written = written[:-1] + str((int(written[-1]) + 1) % 10)
        return dict(form='decimal continue', notation=kind, text=f'so {lhs} = {sign}{ip}.{written}', p=p, q=q, written=written,
                    digits=digits, pre=pre, rep=rep, in_bound=in_bound, off=kind == 'continue-off' and k > 0)
    if not rep:
        return None
    if kind == 'overline':
        dec, true = f'{sign}{ip}.{pre}\\overline{{{rep}}}', True
    elif kind == 'parens':
        dec, true = f'{sign}{ip}.{pre}({rep})', True
    elif kind == 'dot':
        dot = f'\\dot{{{rep}}}' if len(rep) == 1 else f'\\dot{{{rep[0]}}}{rep[1:-1]}\\dot{{{rep[-1]}}}'
        dec, true = f'{sign}{ip}.{pre}{dot}', True
    elif kind == 'dots':
        dec, true = f'{sign}{ip}.{pre}{(rep * 3)[:max(len(rep) * 2, 3)]}...', True
    else:
        digs = (pre + rep * 3)[:max(4, len(pre) + 2)]
        k = rng.randrange(len(digs))
        bad = digs[:k] + str((int(digs[k]) + rng.randint(2, 7)) % 10) + digs[k + 1:]
        dec, true = f'{sign}{ip}.{bad}...', False
    if kind != 'cut-off' and rng.random() < 0.3:
        # one digit of the repetend changed: a false notation
        if kind in ('overline', 'parens'):
            i = dec.rfind(rep)
            j = rng.randrange(len(rep))
            bad_rep = rep[:j] + str((int(rep[j]) + 1) % 10) + rep[j + 1:]
            dec = dec[:i] + bad_rep + dec[i + len(rep):]
            true = Fraction(p, q) == _notation_value(sign, ip, pre, bad_rep)
    return dict(form='decimal notation', notation=kind, line=f'${lhs} = {dec}$', p=p, q=q, true=true, in_bound=in_bound)


def _notation_value(sign, ip, pre, rep):
    v = Fraction(ip) + (Fraction(int(pre), 10 ** len(pre)) if pre else 0) + Fraction(int(rep), (10 ** len(rep) - 1) * 10 ** len(pre))
    return -v if sign else v


# ---------------------------------------------------------------------------------------------------------------------------

def cases(seed=0, n=400):
    rng = random.Random(seed)
    out = {}
    makers = [('closed', lambda: _divform_case(rng, rng.random() < 0.6)), ('closed', lambda: _rem_case(rng, rng.random() < 0.6)),
              ('closed', lambda: _pair_case(rng, rng.random() < 0.6)), ('closed', lambda: _factorization_case(rng, rng.random() < 0.6)),
              ('closed', lambda: _established_product_case(rng))]
    for _ in range(n):
        for _, make in makers:
            c = make()
            if c is not None:
                out.setdefault(c['form'], []).append(c)
        line, kind = _near_miss(rng)
        out.setdefault('near miss', []).append(dict(form='near miss', notation=kind, line=line))
        c = _tracker_case(rng)
        if c is not None:
            out.setdefault(c['form'], []).append(c)
            if c.get('question') and rng.random() < 0.3:
                out.setdefault(c['form'] + ' (inputs not established)', []).append(
                    dict(c, form=c['form'] + ' (inputs not established)', unestablished=True))
        c = _decimal_case(rng)
        if c is not None:
            out.setdefault(c['form'], []).append(c)
    return out


def _judge_closed(c):
    vs = closed_equation.check_line(c['line'], c['known'], c.get('divisor'))
    if len(vs) != 1:
        return f'{len(vs)} verdicts'
    v = vs[0]
    if v.status != c['status']:
        return f'status {v.status}, expected {c["status"]}: {v.reason}'
    if c['status'] == 'false':
        got = (v.step_back.num.role, v.step_back.value) if v.step_back else None
        if got != c['step']:
            return f'step back {got}, expected {c["step"]}: {v.reason}'
        if c['ambiguous'] and v.step_back is not None:
            return 'chose among several'
    return None


def _judge_near(c):
    for v in closed_equation.check_line(c['line'], ()):
        if v.status == 'false':
            return f'judged false: {v.reason}'
    return None


def _judge_tracker(c):
    if c.get('question') and c.get('unestablished'):
        # the same lines with a question that does not give the inputs: recognised and checked, but nothing to steer
        t = algorithm_track.Tracker(question='Compute it.')
        for ln in c['lines']:
            t.feed(ln)
            if t.expect():
                return f'an expectation from inputs nothing established: {t.expect()}'
        return None
    t = algorithm_track.Tracker(question=c.get('question', ''))
    if c['form'] == 'tracker euclid':
        seq = []
        x, y = c['a'], c['b']
        while y:
            seq.append((x, y) + divmod(x, y))
            x, y = y, x % y
        for k, ln in enumerate(c['lines']):
            if k >= 2 or (c['notation'] == 'gcd' and k >= 1):
                ex = t.expect()
                want = seq[k]
                if not ex or (ex[0].next['N'], ex[0].next['d'], ex[0].next['q'], ex[0].next['r']) != want:
                    return f'step {k}: expected {want}, tracker {ex}'
            for ch in t.feed(ln):
                if ch.wrong:
                    return f'flagged a right step: {ch}'
        if not any(a.kind == 'euclid' for a in t.active_all()):
            return 'not recognised'
        return None
    if c['form'] == 'tracker trial':
        for i, ln in enumerate(c['lines']):
            for ch in t.feed(ln):
                if c['slip'] and i == c['slip'][0]:
                    _, d, q, r = c['slip']
                    # past the square root both factors may be the divisor; with only r wrong both readings give the same values
                    if ch.wrong != ['r'] or ch.expected['r'] != r or {ch.expected['d'], ch.expected['q']} != {d, q}:
                        return f'the slip at {d}: {ch}'
                elif ch.wrong:
                    return f'flagged a right step: {ch}'
        tr = [a for a in t.active_all() if a.kind == 'trial division' and a.n == c['N']]
        if not tr:
            return 'not recognised'
        for d in (29, 31, 37):
            if tr[0].values_for(d) != divmod(c['N'], d):
                return f'values_for({d}) wrong'
        return None
    if c['form'] == 'tracker long division':
        steps = c['steps']
        first = 1 if c['notation'] == 'long' else 0
        for k, ln in enumerate(c['lines']):
            si = k - first
            if si >= 2:
                ex = [e for e in t.expect() if e.kind == 'long division']
                if not ex and not any(t.established(a) for a in t.active() if a.kind == 'long division'):
                    pass   # recognised from two later steps whose first partial dividend nothing established: checked, not steered
                elif not ex or (ex[0].next['N'], ex[0].next['q'], ex[0].next['r']) != steps[si]:
                    return f'step {si}: expected {steps[si]}, tracker {ex}'
            for ch in t.feed(ln):
                if ch.wrong:
                    return f'flagged a right step: {ch}'
        if not any(a.kind == 'long division' for a in t.active_all()):
            return 'not recognised'
        return None
    # broken chain: after the restart nothing is checked against the old chain
    for k, ln in enumerate(c['lines']):
        got = t.feed(ln)
        if k == len(c['lines']) - 1 and any(ch.kind == 'euclid' for ch in got):
            return f'judged the restart against the old chain: {got}'
    return None


def _judge_decimal(c):
    if c['form'] == 'decimal notation':
        rs = repeating_decimal.read_line(c['line'])
        if len(rs) != 1:
            return f'{len(rs)} reads'
        r = rs[0]
        if r.agrees != c['true']:
            return f'agrees {r.agrees}, expected {c["true"]}'
        if (r.offer is not None) != c['in_bound']:
            return f'offer {r.offer is not None}, in bound {c["in_bound"]}'
        return None
    r = repeating_decimal.at_end(c['text'])
    if r is None:
        return 'no read'
    if c['off']:
        return None if not r.agrees else 'a digit off the expansion was not seen'
    if not c['in_bound']:
        return None if r.next_digits is None else 'offered past the bound'
    if not r.agrees:
        return f'disagreed on right digits: {r.why}'
    n = len(c['written'])
    if c['digits'][n:n + len(r.next_digits)] != r.next_digits:
        return f'next digits {r.next_digits}, oracle {c["digits"][n:n + len(r.next_digits)]}'
    p0, per = len(c['pre']), len(c['rep'])
    end = r.closes_at
    if per and ((end - p0) % per or end <= n):
        return f'closes at {end}, not the end of a period after {n}'
    if not per and end != p0:
        return f'terminating value closes at {end}, not {p0}'
    return None


def run(seed=0, n=400):
    """(reach, failures): reach[(form, notation)] = [passed, total]; failures: [(form, notation, case, why)]."""
    reach, fails = {}, []
    for form, cs in cases(seed, n).items():
        for c in cs:
            if form in ('division', 'division (rem)', 'factor pair', 'factor pair (quotient)', 'factorization'):
                why = _judge_closed(c)
            elif form == 'near miss':
                why = _judge_near(c)
            elif form.startswith('tracker'):
                why = _judge_tracker(c)
            else:
                why = _judge_decimal(c)
            key = (form, c['notation'])
            cell = reach.setdefault(key, [0, 0])
            cell[1] += 1
            if why is None:
                cell[0] += 1
            else:
                fails.append((form, c['notation'], c.get('line') or c.get('text') or c.get('lines'), why))
    return reach, fails


if __name__ == '__main__':
    import sys
    reach, fails = run(int(sys.argv[1]) if len(sys.argv) > 1 else 0, int(sys.argv[2]) if len(sys.argv) > 2 else 400)
    by_form = {}
    for (form, nt), (ok, tot) in sorted(reach.items()):
        f = by_form.setdefault(form, [0, 0])
        f[0] += ok
        f[1] += tot
    for form, (ok, tot) in sorted(by_form.items()):
        print(f'{form:28} {ok}/{tot}')
    for f in fails[:60]:
        print('FAIL', f)
