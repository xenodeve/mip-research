"""algorithm_track.py: the algorithm tracker (master plan S6, L5; the developer 2026-11-25).

A stateful reader fed the thinking line by line. It recognises, from the algorithm's own definition, that the model is running one of
three known algorithms, and from then on knows every later number of it, so a caller can steer them (a line's numbers, before the model
writes them) and check them (after). Each step is read with closed_equation's parser (`N = d x q + r`, `N / d = q rem r`, `N / d = b`)
and factor_fact's trial reader (`N / d`, `N mod d`, `d \\nmid N`, `divisible by d`); a step the model does not assert (asked, under a
hypothesis word, rejected on its line) is not read.

1. Euclid's algorithm on (a, b): r_{k-2} = q_k r_{k-1} + r_k with 0 <= r_k < r_{k-1}, until r = 0; gcd = the last nonzero remainder.
   Recognised from two division steps where the second divides the first's divisor by the first's remainder (N2 = d1, d2 = r1, r1 > 0),
   or from one line `\\gcd(a, b) = \\gcd(b, r)` (that line is the step's own statement). Known after: the whole sequence from (a, b),
   computed exactly; the model's k-th step is compared with the k-th step of the sequence.
2. Trial division of N: N is divided by candidate divisors in increasing order. Recognised from three distinct divisors 2 <= d < N of the
   same N, each new one larger than the one before (factor_fact's range: 100 <= N <= 10^15). Known after: for any divisor d the model
   writes, q = N // d and r = N mod d. In `N = a x b + r` the divisor is the factor the text names outside its math (`Let's check
   103.`, on the line or the one before), else the least factor above the last divisor tried (the divisors increase); past the square
   root both factors can be above it, and the line is then read only when both readings give the same values (the quotient right, its
   true remainder below both), else left alone. Also the fact software already knows, in factor_fact's form (`$N$ is prime.` or
   `$N = p^{e} \\times ...$.`, with `$\\gcd(a, b) = g$` when N is one of the two numbers the question divides).
3. Long division of D by d: step k divides the partial dividend X_k = 10 r_{k-1} + (the next digit of D, or 0 past D's last digit).
   Recognised from two steps with the same divisor where X2 = 10 r1 + c, 0 <= c <= 9. The dividend D is the number the text before
   divides by the same d (`D / d`, `D \\div d`, `\\frac{D}{d}`, `divide D by d`) whose digits begin with X1's; with none such, X1 itself
   is taken as D only when every link seen brings down a 0 (the decimal digits of a remainder: past D's last digit only zeros come).
   Known after: every later partial dividend, quotient digit and remainder.

Established inputs (the fault T13 found in the closed-equation reader, 2026-11-25, checked here): an algorithm's inputs are the numbers
its whole sequence follows from: Euclid's (a, b), the long division's dividend, the trial division's N. They are read from the model's
lines, and a number the model wrote is not known to be right: a wrong earlier result or a wrong copy of the question would make the
tracker steer the right continuation of a wrong start, and in a long division bring down a digit of a wrong copy over the right one
the model reads. So an algorithm is recognised and its steps checked (counted) whatever its inputs, but `expect()` (what a caller
steers) and its fact are given only when its inputs are ESTABLISHED: the question's integers, the result of a line software verified
true from established numbers (closed_equation.Ledger, fed every line), or a value a caller adds (`establish`: a value software
steered). The divisor of a division is the model's choice of what to divide by, an input that cannot be wrong.

Refused (never recognised): a chain whose steps do not link as the definition says; negative numbers; a divisor of 0 or 1; a step that
skips (two digits brought down at once) or goes back; a trial whose N is outside factor_fact's range. After a refusal the state is
dropped, never guessed.

Call surface:

    t = Tracker(question='', question_ints=())
    t.feed(line) -> list[Check]       each step of the line that an active algorithm knew before it was written
    t.expect() -> list[Expect]        what each active algorithm with established inputs knows of the next step
    t.established(algo) -> bool       its inputs are established (the question, a verified line, a value software steered)
    t.establish(values)               numbers a caller knows are right (a value software steered)
    t.active() -> list[state]          the recognised algorithms that have not ended (Euclid ends at r = 0)
    t.active_all() -> list[state]      every recognised algorithm of the answer, ended or not

Check(kind, line_no, wrote, expected, wrong): wrote / expected are {'N', 'd', 'q', 'r'}; wrong lists the roles where they differ (empty:
the step is right). Expect(kind, next, note): `next` is {'N', 'd', 'q', 'r'} of the next step, or for trial division {'N'} with
`note` saying q and r follow from the divisor the model writes (state.values_for(d)). State.fact: the local fact (trial division).
"""
import re
from collections import namedtuple

from tools.igc.closed_equation import Ledger, check_line, integers_in

Check = namedtuple('Check', 'kind line_no wrote expected wrong after_slip', defaults=(False,))
Expect = namedtuple('Expect', 'kind next note')

LINK_WINDOW = 8          # a link between two steps is read across at most this many lines
TRIAL_MIN = 3            # distinct increasing divisors that make a trial division
MIN_N, MAX_N = 100, 10 ** 15   # factor_fact's range for a trial-divided N

_DIVIDEND = [
    re.compile(r'(?<![\d.])(\d[\d,]*)\s*(?:/|÷|\\div\b)\s*(\d[\d,]*)(?!\d|\.\d)'),   # a sentence's full stop may follow (`N / d.`)
    re.compile(r'\\[dt]?frac\s*\{\s*(\d[\d,]*)\s*\}\s*\{\s*(\d[\d,]*)\s*\}'),
    re.compile(r'(?i)\bdivid(?:e|ing)\s+(\d[\d,]*)\s+by\s+(\d[\d,]*)'),
    re.compile(r'(?i)\b(\d[\d,]*)\s+divided\s+by\s+(\d[\d,]*)'),
]


def _int(s):
    return int(s.replace(',', ''))


def _steps(line, known):
    """[(N, [(d, q)], r)] for each asserted division step on the line. `N = a x b + r` leaves the divisor open: both assignments,
    those where the written r is below the divisor first (a trial division may name its divisor in the text even when the written
    remainder is not below it: `check 139 ... 2221234 = 139 x 16000 + 634`)."""
    out = []
    for v in check_line(line, known):
        if v.status == 'unknown':
            continue
        nums = {n.role: n.value for n in v.numbers}
        if v.form == 'division (rem)':
            out.append((nums['N'], [(nums['divisor'], nums['quotient'])], nums['remainder']))
        elif v.form == 'division':
            a, b, r = nums['factor 1'], nums['factor 2'], nums['remainder']
            pairs = sorted(((a, b), (b, a)), key=lambda p: (not r < abs(p[0]), abs(p[0])))
            out.append((nums['N'], pairs, r))
    return out


class Euclid:
    kind = 'euclid'

    def __init__(self, a, b, line_no):
        self.a, self.b, self.start = a, b, line_no
        self.seq = []
        x, y = a, b
        while y:
            q, r = divmod(x, y)
            self.seq.append((x, y, q, r))
            x, y = y, r
        self.gcd = x
        self.k = 0          # steps of the sequence the model has written
        self.last = None    # (N, d, r) the model wrote in its last step
        self.slipped = False   # a step of the model's was wrong: later ones follow from it
        self.ended = False
        self.fact = f'$\\gcd({min(a, b)}, {max(a, b)}) = {self.gcd}$.'
        self.inputs = (a, b)

    def check(self, n, d, q, r, line_no):
        if self.k >= len(self.seq):
            self.ended = True
            return None
        en, ed, eq, er = self.seq[self.k]
        if self.last is not None:
            ln, ld, lr = self.last
            if (n, d) == (ln, ld):
                return None   # the same step written again
            if (n, d) != (ld, lr):
                self.ended = True   # the step does not divide the last divisor by the last remainder: no longer this algorithm
                return None
        self.last = (n, d, r)
        self.k += 1
        if er == 0 or self.k >= len(self.seq):
            self.ended = True
        wrote = {'N': n, 'd': d, 'q': q, 'r': r}
        exp = {'N': en, 'd': ed, 'q': eq, 'r': er}
        wrong = [k for k in ('N', 'd', 'q', 'r') if wrote[k] is not None and wrote[k] != exp[k]]
        after, self.slipped = self.slipped, self.slipped or bool(wrong)
        return Check(self.kind, line_no, wrote, exp, wrong, after)

    def expect(self):
        if self.ended or self.k >= len(self.seq):
            return None
        n, d, q, r = self.seq[self.k]
        return Expect(self.kind, {'N': n, 'd': d, 'q': q, 'r': r}, f'step {self.k + 1} of Euclid on ({self.a}, {self.b}); '
                                                                       f'gcd {self.gcd}')


class TrialDivision:
    kind = 'trial division'

    def __init__(self, n, divisors, partner=None):
        from tools.igc.factor_fact import _format_fact
        self.n, self.divisors = n, list(divisors)
        self.inputs = (n,)
        self.ended = False
        got = _format_fact(n, partner)
        self.fact = got[0] if got else None
        try:
            from tools.igc.mathbackend import run
            p = run('numbers.smallest_prime_factor', n)
        except Exception:   # noqa: BLE001 - a refusal of the backend leaves the smallest factor unknown
            p = None
        self.smallest = p

    def values_for(self, d):
        return divmod(self.n, d) if 2 <= d < self.n else None

    def check(self, n, d, q, r, line_no):
        if n != self.n or not 2 <= d < n:
            return None
        if d not in self.divisors:
            self.divisors.append(d)
        eq, er = divmod(n, d)
        wrote = {'N': n, 'd': d, 'q': q, 'r': r}
        exp = {'N': n, 'd': d, 'q': eq, 'r': er}
        return Check(self.kind, line_no, wrote, exp, [k for k in ('q', 'r') if wrote[k] != exp[k]])

    def expect(self):
        return Expect(self.kind, {'N': self.n}, 'for the divisor d the model writes: q = N // d, r = N mod d'
                      + (f'; {self.fact}' if self.fact else ''))


class LongDivision:
    kind = 'long division'

    def __init__(self, dividend, d, first_x, basis):
        self.dividend, self.d, self.basis = dividend, d, basis
        # the divisor is the model's choice: an input that cannot be wrong. With only zeros brought down the steps produce the decimal
        # digits of a remainder, and a dividend that is the first partial dividend itself gives the digits of that number over d:
        # the input is that number without its trailing zeros (1710 -> 171: the same digits, shifted)
        self.inputs = (int(str(dividend).rstrip('0') or '0'),) if dividend == first_x else (dividend,)
        digits = str(dividend)
        lead = str(first_x)
        self.seq = []        # (X, q, r) from the step whose X is first_x
        if dividend == first_x:
            rest = ''
        else:
            rest = digits[len(lead):]
        x = first_x
        self.ended = False
        for _ in range(len(rest) + 400):
            q, r = divmod(x, d)
            self.seq.append((x, q, r))
            c = int(rest[0]) if rest else 0
            rest = rest[1:]
            x = 10 * r + c
        self.k = 0
        self.last = None    # (X, r) the model wrote in its last step
        self.slipped = False

    def check(self, n, d, q, r, line_no):
        if d != self.d:
            return None
        if self.k >= len(self.seq):
            self.ended = True
            return None
        ex, eq, er = self.seq[self.k]
        if self.last is not None:
            lx, lr = self.last
            c = ex - 10 * self.seq[self.k - 1][2]          # the digit this step brings down
            if n != 10 * lr + c:
                if n == lx:
                    return None   # the same step again
                self.ended = True   # not the next step from the model's own last one (a restart, a skip, two digits at once)
                return None
        self.last = (n, r)
        self.k += 1
        wrote = {'N': n, 'd': d, 'q': q, 'r': r}
        exp = {'N': ex, 'd': d, 'q': eq, 'r': er}
        wrong = [k for k in ('N', 'q', 'r') if wrote[k] != exp[k]]
        after, self.slipped = self.slipped, self.slipped or bool(wrong)
        return Check(self.kind, line_no, wrote, exp, wrong, after)

    def expect(self):
        if self.k >= len(self.seq):
            return None
        x, q, r = self.seq[self.k]
        return Expect(self.kind, {'N': x, 'd': self.d, 'q': q, 'r': r}, f'step {self.k + 1} of {self.dividend} / {self.d} '
                                                                         f'({self.basis})')


class Tracker:
    def __init__(self, question='', question_ints=()):
        self.question = question or ''
        self.qints = set(question_ints) | integers_in(self.question)
        self.known = set(self.qints)
        self.ledger = Ledger(self.question)   # the established numbers (closed_equation.Ledger)
        self.ledger.add(self.qints)
        self.lines = []
        self.recent = []        # (line_no, N, [(d, q)], r) of the last steps read
        self.trials = {}        # N -> [divisors in the order tried]
        self.algos = []
        self._all = []

    # ---------------------------------------------------------------------------------------------------------------------
    def _partner(self, n):
        """The other number of the question's division, when n is one of the two numbers the question divides."""
        big = sorted(x for x in self.qints if x >= MIN_N and x != n)
        if n in self.qints and len(big) == 1:
            return big[0]
        return None

    def _dividend(self, d, first_x):
        text = '\n'.join(self.lines[-200:]) + '\n' + self.question
        best = None
        for rx in _DIVIDEND:
            for m in rx.finditer(text):
                big, dd = _int(m.group(1)), _int(m.group(2))
                if dd == d and (big == first_x or str(big).startswith(str(first_x))) and big >= first_x:
                    best = big if best is None or big > best else best
        return best

    def _start(self, algo):
        self.algos.append(algo)
        self._all.append(algo)

    def _recognise(self, line_no, n, pairs, r):
        """Try to recognise an algorithm from this step and the steps before it."""
        for pn, ppairs, pr, pno in reversed(self.recent):
            if line_no - pno > LINK_WINDOW:
                break
            for pd, pq in ppairs:
                for d, q in pairs:
                    if min(pn, pd, n, d) <= 0 or abs(pd) < 2 or abs(d) < 2:
                        continue
                    # Euclid: the step divides the previous divisor by the previous remainder
                    if n == pd and d == pr and 0 < pr < pd and r < d and pn > pd and not self._has('euclid', (pn, pd)):
                        e = Euclid(pn, pd, pno)
                        e.check(pn, pd, pq, pr, pno)     # the two recognising steps: nothing was known before them
                        e.check(n, d, q, r, line_no)
                        self._start(e)
                        return e
                    # long division: same divisor, the dividend is ten times the previous remainder plus one digit
                    if d == pd and pr < pd and r < d and 0 <= n - 10 * pr <= 9 and not self._has('long division', (pd,)):
                        c = n - 10 * pr
                        dividend = self._dividend(d, pn)
                        if dividend is None:
                            if c != 0:
                                continue
                            dividend, basis = pn, 'the remainder\'s decimal digits: only zeros come down'
                        else:
                            basis = f'dividend {dividend}'
                        ld = LongDivision(dividend, d, pn, basis)
                        if ld.seq[1][0] != n:
                            continue   # the link does not follow the dividend's digits
                        ld.check(pn, pd, pq, pr, pno)
                        ld.check(n, d, q, r, line_no)
                        self._start(ld)
                        return ld
        return None

    def _has(self, kind, key):
        for a in self.algos:
            if a.kind == kind and not a.ended:
                if kind == 'euclid' and (a.a, a.b) == key:
                    return True
                if kind == 'long division' and (a.d,) == key:
                    return True
        return False

    def _trial(self, line_no, line):
        from tools.igc.factor_fact import _extract_line_trials, _norm_line
        trials, _ = _extract_line_trials(_norm_line(line), None)
        for n, d in trials:
            if not MIN_N <= n <= MAX_N or not 2 <= d < n:
                continue
            seen = self.trials.setdefault(n, [])
            if d in seen:
                continue
            if seen and d < seen[-1]:
                self.trials[n] = [d]   # gone back: the increasing run starts again
                continue
            seen.append(d)
            if len(seen) >= TRIAL_MIN and not any(a.kind == 'trial division' and a.n == n for a in self.algos):
                self._start(TrialDivision(n, seen, self._partner(n)))

    # ---------------------------------------------------------------------------------------------------------------------
    def feed(self, line):
        line_no = len(self.lines)
        checks = []
        steps = _steps(line, self.known) if '=' in line else []
        gcd_steps = re.findall(r'\\?gcd\s*\(\s*(\d[\d,]*)\s*,\s*(\d[\d,]*)\s*\)\s*=\s*\\?gcd\s*\(\s*(\d[\d,]*)\s*,\s*(\d[\d,]*)\s*\)', line)
        for n, pairs, r in steps:
            done = False
            for a in list(self.algos):
                if a.ended:
                    continue
                e = a.expect()
                cand = pairs
                if e is not None and 'd' in e.next:   # the line leaves the divisor open: take the one this algorithm expects
                    cand = sorted(pairs, key=lambda p: p[0] != e.next['d'])
                elif a.kind == 'trial division' and a.n == n and len(pairs) > 1:
                    # `N = a x b + r`: the divisor is the factor the text names outside its math (`Let's check 103.`, on this
                    # line or the one before); else the least factor above the last divisor tried (trial division tries its
                    # divisors in increasing order, so the next one tried is the least above the last); else the line is left
                    # alone (a re-check of an older divisor: no way to tell which factor is the divisor)
                    prev = next((p for p in reversed(self.lines) if p.strip()), '')
                    named = integers_in(re.sub(r'\$[^$]*\$', ' ', prev + '\n' + line))
                    last = max(a.divisors) if a.divisors else 1
                    hit = [p for p in pairs if p[0] in named and p[1] not in named]
                    if not hit:
                        up = [p for p in pairs if p[0] > last]
                        hit = [min(up)] if up else []
                        fa, fb = pairs[0]
                        if len(up) == 2 and not 0 <= n - fa * fb < min(abs(fa), abs(fb)):
                            # both factors above the last divisor (past the square root the quotient is the divisor's size):
                            # the two readings agree only when the quotient written is right and its true remainder is below
                            # both; otherwise the line is left alone
                            hit = []
                    cand = hit
                for d, q in cand:
                    got = a.check(n, d, q, r, line_no)
                    if got is not None:
                        checks.append(got)
                        done = True
                        break
            if not done:
                self._recognise(line_no, n, pairs, r)
            self.recent.append((n, pairs, r, line_no))
            self.recent = self.recent[-12:]
        for g in gcd_steps:
            a, b, b2, r = (_int(x) for x in g)
            if b2 != b or not a > b > 0:
                continue
            for e in self.algos:
                if e.kind == 'euclid' and not e.ended and e.k < len(e.seq) and e.seq[e.k][:2] == (a, b):
                    checks.append(e.check(a, b, None, r, line_no))
                    break
            else:
                if not any(e.kind == 'euclid' and (a, b) in [s[:2] for s in e.seq] for e in self.algos):
                    e = Euclid(a, b, line_no)
                    e.check(a, b, None, r, line_no)   # the recognising line is the first step; nothing was known before it
                    self._start(e)
        self._trial(line_no, line)
        self.algos = [a for a in self.algos if not a.ended]
        self.lines.append(line)
        self.known |= integers_in(line)
        self.ledger.feed(line)
        return checks

    def establish(self, values):
        self.ledger.add(values)

    def established(self, algo):
        nums = self.ledger.nums
        return all(abs(x) in nums for x in getattr(algo, 'inputs', ()))

    def expect(self):
        return [e for e in (a.expect() for a in self.algos if self.established(a)) if e is not None]

    def active(self):
        return [a for a in self.algos if not a.ended]

    def active_all(self):
        return list(self._all)
