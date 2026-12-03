"""enumeration_read.py: the minimal reader of a finite question (master plan G6; the developer's decision of 2026-11-25: check only).

A question whose formal reading is a finite enumeration or one named operation of the MathBackend has a value software can compute
before the model writes a token. This reader reads a handful of forms from their statement, and refuses everything else:

- the number, or the sum, of the positive divisors of N (`how many positive divisors does N have`, `the number of positive divisors
  of N`, `the sum of the positive divisors of N`). `divisors` without `positive` is refused: the integer divisors of N include the
  negative ones, and a count over them doubles;
- the number, or the sum, of the primes in a stated range (`below B`, `less than B`, `at most B`, `less than or equal to B`, `not
  exceeding B`, `up to B`, `between A and B`, `from A to B`, `inclusive` / `exclusive` stated or not);
- the gcd or the lcm of two or more stated positive integers (`the greatest common divisor of a and b`, `the gcd of a, b and c`,
  `\\gcd(a, b)`, `\\operatorname{lcm}(a, b)`, `the least common multiple of ...`);
- a count over a stated integer range with one stated condition of divisibility (`how many positive integers less than B are
  divisible by k`, `how many integers from A to B are multiples of k`, `how many multiples of k are between A and B`, `how many
  three-digit positive integers are divisible by k`, `... not divisible by k`).

Every reading. A range word with more than one reading gives one enumeration per reading, and the question is read only when every
reading gives the same value (D19's method, master plan G6's gate): `up to B` is `< B` or `<= B`; `between A and B` has each end in or
out (four readings) unless `inclusive` or `exclusive` is stated; `whole numbers` and `natural numbers` start at 0 or at 1; `from A to B`
names its two ends (one reading, both in). A count over `integers` with no lower end is infinite: refused. A range stated from its
larger end (`between 20 and 10`, `from 10 to 5`) is refused: the interval between them or nothing. A k-digit set with no sign word
(`two-digit integers`) is the positive members or the signed set, each reading the whole set (the union of both signs), never a half.
Anything left in the question that is not a request word (a second sentence, a unit, another condition, a variable) refuses the reading.

Two computations that must agree. Each value is computed twice, by exhaustive enumeration inside a work budget (WORK items) and by the
backend's operation or the closed form (divisor count from the factorization, `numbers.prime_pi`, `numbers.gcd` / `numbers.lcm`,
floor(B/k) - floor((A-1)/k)); a disagreement or a budget passed refuses the reading.

The developer's decision (2026-11-25): software's value is used only to check the model's value, never steered (a reading of words is
more likely to be misread than an expression); a false value may be stepped back on under D2 once that passes its gates.

    read(question) -> Enumeration | None
    Enumeration(form, params, value, readings, closed)   value: an int; readings: how many readings were computed (all agree)
"""
import re
from collections import namedtuple
from math import gcd, isqrt

Enumeration = namedtuple('Enumeration', 'form params value readings closed')

WORK = 2 * 10 ** 6   # items an enumeration may visit (range members, trial divisors), at most
INT = r'(\d{1,3}(?:,\d{3})+|\d+)'
WORDS_N = {'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6}
LEAD = (r'(?:(?:please|now|so|then)\s+)?(?:what\s+is|what\'s|find|compute|calculate|determine|evaluate|give|state|work\s+out)'
        r'(?:\s+the\s+value\s+of)?\s+')


class _Refuse(Exception):
    pass


def _int(s):
    return int(s.replace(',', ''))


def _clean(question):
    """The question's text, without the answer-format lines at its end, as plain lower-case text; '' (read nothing) when another line
    follows a format line, when LaTeX spacing stands anywhere (`\\,` `\\!` `\\;` `\\:` `\\ ` `\\quad`: a space inside a number, `2\\,3`),
    or when the question ends in anything but one `?` or `.` (a `!` after a number is a factorial; the second review of 2026-11-26:
    nothing is stripped, every other line is part of the question and must fit a form)."""
    from tools.igc.question_read import FORMAT_LINE
    if any(not (32 <= ord(ch) < 127 or ch in '\n\t\r') for ch in (question or '')):
        return ''   # ASCII only: a unicode look-alike or a space that is not ASCII reads nothing
    lines = [ln.strip(' \t\r') for ln in (question or '').strip(' \t\r\n').split('\n')]
    lines = [ln for ln in lines if ln]
    while lines and FORMAT_LINE.match(lines[-1]):
        lines.pop()
    if not lines or any(FORMAT_LINE.match(ln) for ln in lines):
        return ''
    q = ' '.join(lines)
    if re.search(r'(?<!\\)\\(?:[,;:! ]|q?quad(?![A-Za-z]))|~', q):
        return ''
    q = re.sub(r'(?<=[0-9])\{,\}(?=[0-9]{3})', ',', q)   # `1{,}000`: a group separator between digit groups only
    q = q.replace('$', '')
    q = re.sub(r'\\(?:text|mathrm|operatorname)\{([^{}]*)\}', r'\1', q)
    q = re.sub(r'\\(gcd|lcm)\b', r'\1', q)
    q = q.replace('\\left', '').replace('\\right', '')
    q = re.sub(r'[ \t]+', ' ', q).strip().lower()
    q = re.sub(r' ?[?.]$', '', q)
    if re.search(r'[^a-z0-9 ,()\'-]', q):
        return ''   # a mark the forms do not name (`!`, `\`, `:`, a second sentence's `.`): read nothing
    return q


def _strip_lead(q):
    return re.sub(rf'^{LEAD}', '', q)


# ---- the computations, each twice --------------------------------------------------------------------------------------------------
def _prime(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    k = 3
    while k * k <= n:
        if n % k == 0:
            return False
        k += 2
    return True


def _divisors_enum(n):
    if isqrt(n) > WORK:
        raise _Refuse('work budget')
    out = []
    for d in range(1, isqrt(n) + 1):
        if n % d == 0:
            out.append(d)
            if d * d != n:
                out.append(n // d)
    return sorted(out)


def _divisor_value(what, n):
    from tools.igc.mathbackend import run
    if n < 1:
        raise _Refuse('N < 1')
    ds = _divisors_enum(n)
    if what == 'number':
        a, b = len(ds), run('numbers.num_divisors', n)
    else:
        a, b = sum(ds), run('numbers.sigma', n)
    if a != b:
        raise _Refuse('enumeration and the backend disagree')
    return a


def _primes_in(lo, hi, what):
    """(enumerated, closed) number or sum of the primes p with lo <= p <= hi."""
    from tools.igc.mathbackend import run
    lo = max(lo, 0)
    if hi < lo:
        return 0, 0
    if hi - lo > WORK:
        raise _Refuse('work budget')
    ps = [p for p in range(lo, hi + 1) if _prime(p)]
    if what == 'number':
        closed = run('numbers.prime_pi', hi) - (run('numbers.prime_pi', lo - 1) if lo >= 2 else 0)
        return len(ps), closed
    closed = sum(run('numbers.primes_upto', hi)) - (sum(run('numbers.primes_upto', lo - 1)) if lo >= 2 else 0)
    return sum(ps), closed


def _count_div(lo, hi, k, negate):
    """(enumerated, closed) count of the integers lo <= n <= hi divisible by k (or not, with negate)."""
    if k < 1:
        raise _Refuse('k < 1')
    if hi < lo:
        return 0, 0
    if hi - lo > WORK:
        raise _Refuse('work budget')
    enum = sum(1 for n in range(lo, hi + 1) if (n % k == 0) != negate)
    closed = hi // k - (lo - 1) // k
    if negate:
        closed = (hi - lo + 1) - closed
    return enum, closed


def _agree(pairs):
    """The one value every reading gives, each reading's enumeration equal to its closed form; else a refusal."""
    vals = set()
    for enum, closed in pairs:
        if enum != closed:
            raise _Refuse('enumeration and the closed form disagree')
        vals.add(enum)
    if len(vals) != 1:
        raise _Refuse('the readings give different values')
    return vals.pop()


# ---- ranges and their readings -----------------------------------------------------------------------------------------------------
def _upper_readings(word, b):
    """The upper ends a bound word allows (inclusive)."""
    if word in ('less than', 'below', 'under', 'smaller than', 'lower than'):
        return [b - 1]
    if word in ('less than or equal to', 'at most', 'not exceeding', 'not greater than', 'no more than', 'no greater than'):
        return [b]
    if word == 'up to':
        return [b - 1, b]
    raise _Refuse(f'bound word {word}')


UPPER = (r'(less than or equal to|less than|below|under|smaller than|lower than|at most|not exceeding|not greater than|no more than|'
         r'no greater than|up to)')


def _range_readings(text, lows):
    """[(lo, hi)] every reading of a stated range: `UPPER B`, `between A and B [inclusive|exclusive]`, `from A to B [inclusive]`.
    `lows`: the lower ends the set's noun allows (1 for positive integers; 0 and 1 for whole / natural numbers; None: no lower end)."""
    text = text.strip()
    m = re.fullmatch(rf'{UPPER} {INT}', text)
    if m:
        if lows is None:
            raise _Refuse('no lower end')
        return [(lo, hi) for lo in lows for hi in _upper_readings(m.group(1), _int(m.group(2)))]
    m = re.fullmatch(rf'between {INT} and {INT}(?:,? (inclusive|exclusive))?', text)
    if m:
        a, b, how = _int(m.group(1)), _int(m.group(2)), m.group(3)
        if a > b:   # `between 20 and 10`: the interval [10, 20] or nothing; two readings (H3, 2026-11-26)
            raise _Refuse('a range stated from its larger end')
        if how == 'inclusive':
            ends = [(a, b)]
        elif how == 'exclusive':
            ends = [(a + 1, b - 1)]
        else:
            ends = [(a + i, b - j) for i in (0, 1) for j in (0, 1)]
        # every lower end the noun allows (`natural numbers between 0 and 10 inclusive`: 0 in or out), never only the least
        return sorted({(max(lo, low), hi) for lo, hi in ends for low in lows}) if lows else ends
    m = re.fullmatch(rf'from {INT} (?:to|through) {INT}(?:,? inclusive)?', text)
    if m:
        a, b = _int(m.group(1)), _int(m.group(2))
        if a > b:   # `from 10 to 5`: counted down (5..10) or empty; two readings (H3, 2026-11-26)
            raise _Refuse('a range stated from its larger end')
        return sorted({(max(a, low), b) for low in lows}) if lows else [(a, b)]
    raise _Refuse('no range read')


NOUNS = {'positive integers': [1], 'positive whole numbers': [1], 'whole numbers': [0, 1], 'natural numbers': [0, 1],
         'nonnegative integers': [0], 'non-negative integers': [0], 'integers': None}
# `numbers` alone is not read: no word says they are integers, and a count of real numbers in a range is infinite
DIGITS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6}


def _k_digit_readings(nd, noun):
    """Every reading of `the nd-digit <noun>`: a list of readings, each a list of disjoint ranges whose counts add up (the third review
    of 2026-11-26, H3). A reading is the WHOLE set the phrase may name, never a part of it: the signed reading of `two-digit integers` is
    the union {-99..-10} U {10..99}, so its count is compared with the positive reading's, and the two differ whenever the count is not
    0. (Comparing the negative half alone with the positive half agreed by symmetry and certified the positive count.)
    - `positive integers` / `positive numbers`: the positive members, one reading; 0 is not positive, so a one-digit set is 1..9.
    - `whole numbers` / `natural numbers`: no negative member; a one-digit set starts at 0 or at 1 (both conventions are in use).
    - `integers` / `numbers` with no sign word: the positive members only (the common reading in counting problems) or the signed set
      (an integer's digits do not count its sign); both readings.
    A one-digit set reads 0 in or out (is 0 a one-digit number? both readings) wherever the noun allows 0."""
    lo, hi = (10 ** (nd - 1) if nd > 1 else 1), 10 ** nd - 1
    positive = [[(lo, hi)]]
    if noun in ('positive integers', 'positive numbers'):
        return positive
    nonneg = positive + ([[(0, hi)]] if nd == 1 else [])
    if noun in ('whole numbers', 'natural numbers'):
        return nonneg
    if noun in ('integers', 'numbers'):
        return nonneg + [r + [(-hi, -lo)] for r in nonneg]
    raise _Refuse(f'noun {noun}')


def _k_digit_count(nd, noun, k, negate):
    """(the one count every reading of the k-digit set gives, how many readings): each reading's ranges counted twice and added."""
    pairs = []
    for reading in _k_digit_readings(nd, noun):
        got = [_count_div(lo, hi, k, negate) for lo, hi in reading]
        pairs.append((sum(e for e, _ in got), sum(c for _, c in got)))
    return _agree(pairs), len(pairs)


# ---- the forms ---------------------------------------------------------------------------------------------------------------------
def _divisors(q):
    for rx, what in ((rf'how many positive (?:integer )?(?:divisors|factors) does {INT} have', 'number'),
                     (rf'(?:the )?(number|count|sum) of (?:all )?(?:the )?positive (?:integer )?(?:divisors|factors) of {INT}', None),
                     (rf'how many positive (?:integers|numbers) divide {INT}', 'number')):
        m = re.fullmatch(rx, q)
        if m:
            if what is None:
                what, n = ('sum' if m.group(1) == 'sum' else 'number'), _int(m.group(2))
            else:
                n = _int(m.group(1))
            return Enumeration(f'{what} of positive divisors', dict(n=n), _divisor_value(what, n), 1, 'numbers.'
                               + ('num_divisors' if what == 'number' else 'sigma'))
    return None


def _primes(q):
    m = re.fullmatch(r'(?:the )?(number|count|sum) of (?:all )?(?:the )?(?:prime numbers|primes) (.+)', q) \
        or re.fullmatch(r'how many (?:prime numbers|primes) (?:are there )?(.+?)(?: are there)?', q)
    if not m:
        return None
    if len(m.groups()) == 2:
        what, rest = ('sum' if m.group(1) == 'sum' else 'number'), m.group(2)
    else:
        what, rest = 'number', m.group(1)
    rest = re.sub(r'^(?:that are |which are |are )', '', rest)
    readings = _range_readings(rest, [2])
    value = _agree([_primes_in(lo, hi, what) for lo, hi in readings])
    return Enumeration(f'{what} of primes in a range', dict(range=rest), value, len(readings), 'numbers.prime_pi'
                       if what == 'number' else 'numbers.primes_upto')


def _gcd_lcm(q):
    from tools.igc.mathbackend import run
    m = re.fullmatch(r'(?:the )?(greatest common (?:divisor|factor)|highest common factor|gcd|gcf|hcf|least common multiple|lcm) '
                     rf'of ((?:{INT}, )*{INT},? and {INT})', q)
    if m:
        kind, nums = m.group(1), [_int(x) for x in re.findall(INT, m.group(2))]
    else:
        m = re.fullmatch(rf'(gcd|lcm) ?\(((?:{INT}, ?)+{INT})\)', q)
        if not m:
            return None
        kind, nums = m.group(1), [_int(x) for x in re.findall(INT, m.group(2))]
    if len(nums) < 2 or min(nums) < 1:
        raise _Refuse('gcd / lcm of a number below 1')
    is_lcm = kind in ('least common multiple', 'lcm')
    if is_lcm:
        enum = nums[0]
        for x in nums[1:]:
            enum = enum * x // gcd(enum, x)
        closed = run('numbers.lcm', *nums)
    else:
        if min(nums) > WORK:
            raise _Refuse('work budget')
        enum = max(d for d in range(1, min(nums) + 1) if all(x % d == 0 for x in nums))
        closed = run('numbers.gcd', *nums)
    if enum != closed:
        raise _Refuse('enumeration and the backend disagree')
    return Enumeration('lcm' if is_lcm else 'gcd', dict(numbers=nums), enum, 1, 'numbers.lcm' if is_lcm else 'numbers.gcd')


def _count(q):
    cond = r'(?:are |is )?(not divisible by|divisible by|multiples of|not multiples of|a multiple of|not a multiple of) ' + INT
    m = re.fullmatch(rf'how many ({"|".join(map(re.escape, NOUNS))}) (?:are there )?(.+?),? (?:that |which )?{cond}', q)
    if m:
        lows = NOUNS[m.group(1)]
        rng, word, k = m.group(2), m.group(3), _int(m.group(4))
    else:
        m = re.fullmatch(rf'how many (one|two|three|four|five|six)-digit (positive integers|positive numbers|numbers|integers|whole '
                         rf'numbers|natural numbers) (?:are there )?(?:that |which )?{cond}', q)
        if m:
            nd = DIGITS[m.group(1)]
            noun, word, k = m.group(2), m.group(3), _int(m.group(4))
            negate = word.startswith('not')
            value, n_readings = _k_digit_count(nd, noun, k, negate)
            return Enumeration('count divisible in a range', dict(range=f'{nd}-digit', k=k, negate=negate), value, n_readings,
                               'floor(B/k) - floor((A-1)/k)')
        m = re.fullmatch(rf'how many (?:positive )?multiples of {INT} (?:are there )?(.+)', q)
        if not m:
            return None
        k, rng, word = _int(m.group(1)), re.sub(r'^(?:are |lie )', '', m.group(2)), 'multiples of'
        lows = [1] if ' positive ' in f' {q} ' else None
        if lows is None and not rng.startswith(('between', 'from')):
            raise _Refuse('multiples with no lower end')
    negate = word.startswith('not')
    readings = _range_readings(re.sub(r'^(?:are |is |lie )', '', rng), lows)
    value = _agree([_count_div(lo, hi, k, negate) for lo, hi in readings])
    return Enumeration('count divisible in a range', dict(range=rng, k=k, negate=negate), value, len(readings),
                       'floor(B/k) - floor((A-1)/k)')


FORMS = (_divisors, _primes, _gcd_lcm, _count)


def read(question):
    """The Enumeration the question states, or None (refused: not one of the forms, a second reading that differs, a budget)."""
    q = _strip_lead(_clean(question))
    if not q or len(q) > 200:
        return None
    for form in FORMS:
        try:
            got = form(q)
        except _Refuse:
            return None
        except (ValueError, OverflowError, ArithmeticError):
            return None
        if got is not None:
            return got
    return None


def explain(question):
    """(form, reason) for a test or a report: why a question was read or refused."""
    q = _strip_lead(_clean(question))
    for form in FORMS:
        try:
            got = form(q)
        except _Refuse as e:
            return form.__name__, f'refused: {e}'
        if got is not None:
            return form.__name__, 'read'
    return None, 'no form'
