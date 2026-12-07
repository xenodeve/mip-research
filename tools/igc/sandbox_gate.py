"""sandbox_gate.py: the Sandbox gate, count only (master plan G8; design docs/plans/2026-11-25-sandbox-gate-design.md).

The developer's question (2026-11-25): from the token stream, can MIP know at each point whether the Sandbox should open yet? On the
mathematics side the Sandbox is software that writes its own program (G4): (a) the verifier of a claim the model wrote (G1), (b) the
executor of a hand algorithm the model is carrying out (G5), (c) the enumerator of a finite question (G6). "Opening" is software
starting or using one of these at a token. The gate reads the stream line by line in the channel's service (a stream_detect.Detector,
acts=False: it never hands a finding to the arbiter, it changes no token) and records, at each point, one output:

- `enumerated`  at the first token: the question's value is known before the model writes (question_read.read_exact: a fixed
                computation, steered by its own mechanism since 2026-11-12; enumeration_read.read: a finite question, check only by the
                developer's decision of 2026-11-25);
- `execute`     at the line end where the algorithm tracker recognises a hand algorithm (Euclid, trial division by primes, long
                division) from its first steps: from here software knows every later number of it; the workload ahead is computed
                from the mathematics (WORKLOAD);
- `verify`      at the line end of a claim software can check, with its verdict (true / false / unknown): a closed equation of D8's
                forms, a closed relation (order, congruence, divisibility, membership), an algebraic identity / value / solution
                (symbolic_check), a candidate final value set against the question's own value;
- `block would pay` (the profile option only; recorded, never acted on in the General Style arm) at an `execute` point where the hand
                tokens predicted for the rest of the algorithm exceed the tokens of the smallest block that computes it.

Signals that only annotate a point (they open nothing): the model's own words of intent (`let me verify`, `check:`), recorded as where
the model itself starts a check; a loop detector's finding, recorded with what was open when it fired. The probability of the code
fence (the model's own inclination to open a block) is not in any stored record; see the design page for what a run must record.

The conflict rule on paper (stream_detect.Arbiter): every output is read-only, so the arbiter declines it ('read-only'); a line that
is a step of a recognised algorithm is execute's, never verify's (the executor knows the step's value, its check is the executor's);
`enumerated` is before every other output; `block would pay` rides on an `execute` point; a loop action wins over every gate output.

    SandboxGate(question='', encode=None)    a stream_detect.Detector (via stream_readers._Lines); .points, .notes, .reader_counts
    gate_points(question, lines) -> [dict]   the same over finished lines of text (tests, offline reads)
"""
import math
import re
from collections import Counter
from fractions import Fraction
from math import isqrt

from tools.igc.closed_equation import check_line as equation_check, integers_in
from tools.igc.stream_readers import _Lines, _prime

OUTPUTS = ('enumerated', 'execute', 'verify', 'block would pay')
FORCED_OPEN = 11            # tokens of the engine's forced open (`Need a short Python program here.`, a blank line, the fence)
LOOP_NAMES = ('early_cycle', 'repeat_cycle', 'line_back')
PRIME_LIMIT = 10 ** 7       # trial division's workload is counted exactly up to this bound on the largest prime tried, else unknown
INTENT = re.compile(r"(?i)(?:\b(?:let me|let's|let us|i'll|i will|i need to|we need to|now)\s+(?:just\s+|quickly\s+|carefully\s+)?"
                    r"(?:compute|calculate|verify|check|double[- ]check|re-?check|confirm|evaluate|divide|multiply|factor|test)\b"
                    r"|^\s*(?:[*-]\s*)?(?:\*\*)?(?:check|verify|verification|double[- ]check|sanity check)(?:\*\*)?\s*:)")
CANDIDATE = re.compile(r'(?i)\\boxed\{|\b(?:final answer|the answer)\s+(?:is|should be|would be|=)\s')


HYPOTHESIS = re.compile(r"(?i)\b(?:in that case|in this case|or|if|when|whenever|suppose|supposing|assume|assuming|usually|often|typically|normally|generally|"
                        r"maybe|perhaps|might|could|would|should|for example|e\.g\.|say|imagine|whether|unless|otherwise|instead)\b")
LEAD_ADVERBS = re.compile(r'(?i)^(?:definitely|indeed|exactly|simply|just|still|clearly|therefore|thus|so|then)\s+')


def _candidate_asserted(line):
    """None when the line asserts a candidate final value, else why not: a `?`, a quotation (the question's own words, an example),
    a word of hypothesis before the value (from the grammar of a claim, as closed_relation reads one)."""
    if '?' in line:
        return 'asked'
    if re.search('["“”]', line):
        return 'a quotation on the line'
    m = re.search(r'(?i)\\boxed\{|\b(?:final answer|the answer)\b', line)
    head = line[:m.start()] if m else line
    if HYPOTHESIS.search(re.sub(r'\$[^$]*\$', ' ', head)):
        return 'under a hypothesis word'
    return None


def _boxed_or_stated(line):
    """The value a candidate final line states: the content of its last `\\boxed{}`, else the text after `answer is`; None when
    there is none, or two values are offered (`or`)."""
    from tools.igc.standard_score import last_boxed
    got = last_boxed(line)
    if got is None:
        m = re.search(r'(?i)\b(?:final answer|the answer)\s+(?:is|should be|would be|=)\s+\$?([^$\n]+?)\$?\s*[.]?\s*$', line)
        got = LEAD_ADVERBS.sub('', m.group(1).strip()) if m else None
    got = (got or '').strip()
    if not got or re.search(r'(?i)\bor\b', got):
        return None
    if not re.search(r'\d', got) or re.search(r'[A-Za-z]', re.sub(r'\\[A-Za-z]+', '', got)):
        return None   # words (`not an integer`, `the expression`) or a symbol (`X^2`): no value stated

    return got


def _same_value(text, value):
    """True / False / None (unknown) for a stated value against the question's exact value (a Fraction, an int, or exactexpr's)."""
    from tools.igc.standard_score import math_value
    if text is None:
        return None
    try:
        got = math_value(text)
    except Exception:   # noqa: BLE001 - a value that does not parse is unknown
        got = None
    if got is None:
        return None
    m = re.fullmatch(r'\s*\$?(-?)(\d+)\.(\d+)\.*\$?\s*', text)
    if m and isinstance(value, (int, Fraction)) and Fraction(got) != Fraction(value):
        # a decimal written alone stands for any value it may be the rounded or the cut form of (closed_relation's reading):
        # false only when the value lies outside both, else unknown
        k = len(m.group(3))
        u, d = Fraction(1, 10 ** k), abs(Fraction(got))
        v = abs(Fraction(value))
        if (m.group(1) == '-') == (Fraction(value) < 0) and d - u / 2 <= v <= d + u:
            return None
    try:
        if isinstance(value, (int, Fraction)):
            return Fraction(got) == Fraction(value)
        rational = value.rational() if hasattr(value, 'rational') else None
        if rational is not None:
            return Fraction(got) == rational
    except (TypeError, ValueError):
        return None
    return None


# ---- the workload ahead, from the mathematics ------------------------------------------------------------------------------------
def workload(a):
    """(steps written, steps remaining, how) of a recognised algorithm, or (written, None, why) when the count is unknown.
    Euclid on (a, b): the length of the remainder sequence, computed exactly. Long division of D by d: the steps that remain to the
    integer quotient's last digit, then, when the remainder r = D mod d is nonzero, the decimal steps until a remainder repeats (the
    preperiod plus the period of r/d). Trial division of N by primes: the primes up to min(the smallest prime factor, isqrt N), counted
    exactly, minus those the model has tried (the search stops at the first factor, or proves N prime at its square root)."""
    from tools.igc.mathbackend import run
    if a.kind == 'euclid':
        return a.k, len(a.seq) - a.k, f'Euclid on ({a.a}, {a.b}): {len(a.seq)} division steps'
    if a.kind == 'long division':
        D, d = a.dividend, a.d
        x0 = a.seq[0][0]
        if D != x0:
            # the dividend's digits are being brought down: the algorithm's forced end is the integer quotient's last digit; the
            # decimal digits after it are the model's choice (the value may be written as a fraction), so they are not counted
            int_steps = len(str(D)) - len(str(x0)) + 1
            r0 = a.seq[int_steps - 1][2]
            tail = _decimal_tail(r0, d)
            return a.k, max(0, int_steps - a.k), (f'{D} / {d}: {int_steps} steps to the integer quotient (remainder {r0}'
                                                  + (f'; its decimals {tail}, not counted)' if r0 else ')'))
        # only zeros come down (the decimal digits of x0 / d): the expansion ends where it terminates or where its repetend closes
        s_, t_ = _decimal_shape(Fraction(x0 % d, d)) if x0 % d else (0, 0)
        total = 1 + s_ + t_
        return a.k, max(0, total - a.k), (f'the decimals of {x0} / {d}: {total} steps until the expansion '
                                          + ('terminates' if not t_ else f'repeats (preperiod {s_}, period {t_})'))
    if a.kind == 'trial division':
        tried = sorted(set(a.divisors))
        p = a.smallest
        if p is None:
            return len(tried), None, 'the smallest prime factor is unknown'
        limit = min(p, isqrt(a.n))
        if limit > PRIME_LIMIT:
            return len(tried), None, f'the primes up to {limit} are past the bound {PRIME_LIMIT}'
        need = run('numbers.prime_pi', limit)
        done = sum(1 for d in tried if d <= limit and _prime(d))
        return len(tried), max(0, need - done), (f'trial division of {a.n}: the {need} primes up to {limit} ('
                                                 + ('N is prime' if p == a.n else f'smallest factor {p}') + ')')
    return 0, None, 'no count'


def _decimal_shape(f):
    from tools.igc.mathbackend import run
    return run('numbers.decimal_preperiod', f), run('numbers.decimal_period', f)


def _decimal_tail(r, d):
    if not r:
        return ''
    s_, t_ = _decimal_shape(Fraction(r, d))
    return f'terminate after {s_} digits' if not t_ else f'repeat with preperiod {s_} and period {t_}'


def program(a):
    """(program, printed) software would write for the algorithm's whole computation (G4: software is the author)."""
    if a.kind == 'euclid':
        return f'import math\nprint(math.gcd({a.a}, {a.b}))', str(a.gcd)
    if a.kind == 'long division':
        f = Fraction(a.dividend, a.d)
        return f'from fractions import Fraction\nprint(Fraction({a.dividend}, {a.d}))', str(f)
    if a.kind == 'trial division':
        p = a.smallest if a.smallest is not None else a.n
        return (f'n = {a.n}\nprint(next((p for p in range(2, int(n ** 0.5) + 1) if n % p == 0), n))', str(p))
    return None, None


def block_cost(a, encode):
    """Tokens of the smallest block that computes the algorithm: the forced open, software's program, the closing fence, the output
    block. encode(text) -> token ids; None leaves the cost unknown."""
    if encode is None:
        return None
    from tools.igc.tir4b import output_block
    code, printed = program(a)
    if code is None:
        return None
    return FORCED_OPEN + len(encode(code)) + len(encode('\n```')) + len(encode(output_block(printed)))


def _decomposition(v):
    """True when a closed equation states a decomposition of N: N written first, then its factors (and remainder)."""
    if v.form == 'factor pair (quotient)':
        return False
    nums = {n.role: n for n in v.numbers}
    n = nums.get('N')
    return n is not None and all(n.start <= x.start for x in v.numbers)


def _progress(tracker, a):
    """Steps of a recognised algorithm written so far: Euclid's and long division's step count; for trial division, the divisors of
    its N tried (the tracker's list for N, which every trial notation feeds, and the divisors the algorithm checked)."""
    if a.kind in ('euclid', 'long division'):
        return a.k
    return len(set(tracker.trials.get(a.n, ())) | set(a.divisors))


def fence_open_ids(tokenizer, candidates=None):
    """The ids of the tokens that can open a code fence: their piece, past any leading spaces and line ends, starts with three
    backticks (the same reading as mip_planner's fence bias). Read from the tokenizer in hand, never written per model; `candidates`
    (tir4b's Ids.fence, every id whose piece holds three backticks, read once per run) limits the scan, else the whole vocabulary.
    For the gate's `watch` (record only), so the `tokprob` signal carries their raw probability at every token."""
    ids = range(len(tokenizer)) if candidates is None else candidates
    return tuple(sorted(int(t) for t in ids if tokenizer.decode([t]).lstrip(' \n').startswith('```')))


# ---- the gate --------------------------------------------------------------------------------------------------------------------
class SandboxGate(_Lines):
    name = 'sandbox_gate'
    acts = False
    condition = ('the question states a fixed computation or a finite enumeration (at the first token); a finished line of the thinking '
                 'continues a recognised hand algorithm, or states a claim a reader of closed equations, closed relations or algebra can '
                 'judge, or a candidate final value')

    def __init__(self, question='', encode=None, symbolic=True, watch=()):
        self.question, self.encode, self.symbolic_on = question or '', encode, symbolic
        self.watch = tuple(sorted(int(t) for t in watch))   # fence_open_ids: recorded with the signals, never read here
        self.points, self.notes = [], []
        self.reader_counts = Counter()
        self.started = False
        self.fixed = self.enum = None
        self.qints = integers_in(self.question)
        self.algo_points = {}     # id(algorithm) -> its execute point, kept across a cut
        self.exec_keys = {}       # the computation (kind and inputs) -> its first execute point: a restart is the same computation
        self.seen_algos = set()

    def reset(self, stream):
        if getattr(self, 'pending_rel', None) is not None:   # the thinking closed or a cut came: judge the last relation as written
            self._relations(*self.pending_rel, after='')
        super().reset(stream)
        from tools.igc.algorithm_track import Tracker
        self.tracker = Tracker(question=self.question)
        self.known, self.before = set(), ''
        self.line_no, self.line_span = 0, {}
        self.trial_first = {}
        self.pending_rel = None     # (line text, i, line_no): a closed relation is judged once the next line is known
        self.intent_at = -10
        self.latched_seen = set(getattr(stream, 'latched', ()))
        self.sym = None
        if self.symbolic_on:
            from tools.igc.symbolic_check import SymbolicReader
            try:
                self.sym = SymbolicReader(context=self.question)
            except Exception:   # noqa: BLE001 - a question the reader cannot take: no symbolic verdicts
                self.sym = None

    # -- the first token --------------------------------------------------------------------------------------------------------
    def _start(self, i):
        self.started = True
        from tools.igc import enumeration_read, question_read
        try:
            got = question_read.read_exact(self.question)
        except Exception:   # noqa: BLE001
            got = None
        if got is not None:
            self.fixed = got
            self._point('enumerated', i, -1, 'fixed computation', value=str(got[1]), expr=got[0][:200])
        try:
            en = enumeration_read.read(self.question)
        except Exception:   # noqa: BLE001
            en = None
        if en is not None:
            self.enum = en
            self._point('enumerated', i, -1, 'enumeration', value=str(en.value), form=en.form, readings=en.readings,
                        closed=en.closed, use='check only (the developer, 2026-11-25)')

    def feed(self, stream, i, new):
        if not self.started:
            self._start(i)
        if getattr(stream, 'latched', None) is not None:
            for name in LOOP_NAMES:
                if name in stream.latched and name not in self.latched_seen:
                    self.latched_seen.add(name)
                    open_algos = [f'{a.kind}' for a in self.tracker.active()]
                    self.notes.append(dict(note='loop', at=i, detector=name, during=open_algos or ['nothing open']))
                    self.reader_counts[f'note: loop during {"an open algorithm" if open_algos else "nothing open"}'] += 1
            self.latched_seen &= set(stream.latched)
        return super().feed(stream, i, new)

    def prime(self, text):
        for ln in text.split('\n')[:-1]:
            self.tracker.feed(ln)
            if self.sym is not None:
                self._sym_feed(ln)
            self.known |= integers_in(ln)
        lines = [ln for ln in text.split('\n') if ln.strip()]
        self.before = lines[-1] if lines else ''

    def _point(self, output, i, line_no, source, **detail):
        p = dict(output=output, at=i, line_no=line_no, source=source, **detail)
        if line_no >= 0 and self.intent_at >= line_no - 2:
            p['after_intent'] = True
        self.points.append(p)
        self.reader_counts[f'{output}: {source}'] += 1
        return p

    def _sym_feed(self, text):
        try:
            return self.sym.feed(text)
        except Exception:   # noqa: BLE001 - a reader that raises reads nothing; counted
            self.reader_counts['symbolic raised'] += 1
            return []

    # -- each finished line ------------------------------------------------------------------------------------------------------
    def line(self, stream, start, i, text, new):
        ln = self.line_no
        self.line_no += 1
        self.line_span[ln] = (start, i)
        known, before = self.known | self.qints, self.before
        self.known |= integers_in(text)
        if text.strip():
            self.before = text
        if new and INTENT.search(text):
            self.intent_at = ln
            self.reader_counts['note: words of intent'] += 1
        # the judged relation of the line before, now that its next line is known
        if self.pending_rel is not None:
            self._relations(*self.pending_rel, after=text)
            self.pending_rel = None
        # the executor: the tracker fed every line (the model's, software's, a cut's remainder: its state is the text's)
        progress = {id(a): _progress(self.tracker, a) for a in self.tracker.active_all()}
        trials = {n: len(ds) for n, ds in self.tracker.trials.items()}
        checks = self.tracker.feed(text)
        for n, ds in self.tracker.trials.items():
            if len(ds) == 1 and trials.get(n, 0) != 1:
                self.trial_first[n] = ln
        # a step of a recognised algorithm: a step it checked, a step that moved it on, or the line that recognised it
        stepped = any(c.kind in ('euclid', 'long division', 'trial division') for c in checks)
        for a in self.tracker.active_all():
            now = _progress(self.tracker, a)
            if id(a) not in progress:
                stepped = True
            elif now > progress[id(a)]:
                stepped = True
                if id(a) in self.algo_points:
                    pt = self.algo_points[id(a)]
                    pt['steps_after'] = pt.get('steps_after', 0) + (now - progress[id(a)])
                    pt['last_step_at'] = i
            if id(a) in self.seen_algos:
                continue
            self.seen_algos.add(id(a))
            if new:
                self._execute(a, ln, start, i)
        sym = self._sym_feed(text) if self.sym is not None else []
        if not new:
            return None
        if stepped:
            self.reader_counts['line: a step of a recognised algorithm (execute, not verify)'] += 1
        elif '?' in text:
            self.reader_counts['line: asked (`?`), no claim'] += 1
        else:
            self._equations(text, known, before, ln, i)
            for f in sym:
                if not getattr(f, 'asserted', True):
                    self.reader_counts['declined: a symbolic claim not asserted'] += 1
                    continue
                if f.verdict == 'unknown':
                    # symbolic_check gives unknown where it reads a relation it cannot judge: an equation (a condition on the
                    # unknowns), a binding, a symbol outside its class; none is a claim the verifier can check
                    self.reader_counts['declined: a symbolic relation with no verdict (an equation, a binding, outside its class)'] += 1
                    continue
                self._point('verify', i, ln, f'symbolic {f.kind}', verdict=f.verdict, line=text.strip()[:240],
                            claim=f'{f.left} = {f.right}'[:200], reason=(f.reason or '')[:160])
        if not stepped and re.search(r'\\(?:le|ge|lt|gt|leq|geq|ne|neq|equiv|mid|nmid|in|notin)\b|[<>≤≥≠≡∣∤∈∉]', text):
            self.pending_rel = (text, i, ln)
        if CANDIDATE.search(text) and (self.fixed is not None or self.enum is not None):
            stated = _boxed_or_stated(text)
            why = _candidate_asserted(text)
            if stated is None or why is not None:
                self.reader_counts[f'declined: a candidate final value {why or "with no single value"}'] += 1
                return None
            value = self.enum.value if self.enum is not None else self.fixed[1]
            same = _same_value(stated, value)
            self._point('verify', i, ln, 'question value', verdict={True: 'true', False: 'false', None: 'unknown'}[same],
                        stated=(stated or '')[:120], value=str(value)[:120], line=text.strip()[:240])
        return None

    def _equations(self, text, known, before, ln, i):
        if '=' not in text:
            return
        try:
            verdicts = equation_check(text, known, None, before)
        except Exception:   # noqa: BLE001
            self.reader_counts['closed equation raised'] += 1
            return
        for v in verdicts:
            if v.status == 'unknown':
                # closed_equation's unknown is a line it does not read as asserted (asked, a hypothesis, rejected): not a claim
                self.reader_counts['declined: a closed equation not asserted'] += 1
                continue
            if not _decomposition(v):
                # `a x b = N`, `N / d = q`: an expression evaluated to its value, which the `=` reader computes and steers before
                # it is written; the verifier's claim is a decomposition of N (`N = a x b + r`, `N = p^e ...`), N on the left
                self.reader_counts['declined: a closed equation that evaluates (the `=` reader\'s)'] += 1
                continue
            self._point('verify', i, ln, f'closed equation ({v.form})', verdict=v.status, claim=v.unit.strip()[:200],
                        line=text.strip()[:240], reason=v.reason[:160])

    def _relations(self, text, i, ln, after=''):
        from tools.igc import closed_relation
        try:
            verdicts = closed_relation.check_line(text, after=after)
        except Exception:   # noqa: BLE001
            self.reader_counts['closed relation raised'] += 1
            return
        for v in verdicts:
            if not v.read:
                continue   # a side that is not closed: no claim software can judge
            if v.status == 'unknown' and v.arith in ('true', 'false'):
                # the arithmetic decides it and the verdict is still unknown: the line does not assert it (closed_relation)
                self.reader_counts['declined: a closed relation not asserted'] += 1
                continue
            self._point('verify', i, ln, f'closed relation ({v.kind})', verdict=v.status, claim=v.unit.strip()[:200],
                        line=text.strip()[:240], reason=(v.reason or '')[:160])

    def _execute(self, a, ln, start, i):
        if a.kind == 'trial division' and not all(_prime(d) for d in a.divisors):
            # trial division searches for a factor by the primes in increasing order; other divisors of one N are another
            # computation (a fraction reduced, a product taken apart), as stream_readers.TrackerReader declines them
            self.reader_counts['declined: a trial whose divisors are not all prime'] += 1
            return
        if a.kind == 'trial division' and a.smallest is not None and max(a.divisors) > a.smallest:
            # the search by increasing primes stops at the first factor: a divisor tried past N's smallest prime factor is
            # another computation (a common factor tested against another number, a factorization written out)
            self.reader_counts['declined: a trial past the smallest prime factor (no search from the least prime)'] += 1
            return
        key = (a.kind, (a.a, a.b) if a.kind == 'euclid' else (a.dividend, a.d) if a.kind == 'long division' else a.n)
        if key in self.exec_keys:
            # the model starts the same computation again: the executor already has it; the restart's steps count on the first point
            pt = self.exec_keys[key]
            pt['restarts'] = pt.get('restarts', 0) + 1
            self.algo_points[id(a)] = pt
            self.reader_counts['execute: the same computation recognised again (a restart)'] += 1
            return
        if a.kind == 'long division' and a.dividend == a.seq[0][0]:
            # read as `only zeros come down` (the decimals of X1 / d); a number written in the text or the question that
            # continues X1's digits with a 0 makes the zero that number's next digit instead: two readings, no workload
            x1 = str(a.dividend)
            if any(str(n).startswith(x1 + '0') for n in self.known | self.qints):
                self.reader_counts['declined: a long division read as decimals that a written number continues'] += 1
                self.exec_keys[key] = {}
                return
        written, remaining, how = workload(a)
        if remaining == 0:
            # recognised at its last step: the executor has nothing ahead (counted, no point)
            self.reader_counts[f'execute: {a.kind} recognised at its last step'] += 1
            self.exec_keys[key] = {}
            return
        first = self._first_line(a, ln)
        s0 = self.line_span.get(first, (start, i))[0]
        per_step = (i + 1 - s0) / written if written else None
        cost = block_cost(a, self.encode)
        hand = remaining * per_step if remaining is not None and per_step is not None else None
        pt = self._point('execute', i, ln, a.kind, steps_written=written, steps_remaining=remaining, workload=how,
                         tokens_per_step=round(per_step, 1) if per_step else None,
                         predicted_hand_tokens=round(hand) if hand is not None else None, block_cost=cost,
                         line=(self.tracker.lines[-1] if self.tracker.lines else '').strip()[:240])
        self.algo_points[id(a)] = pt
        self.exec_keys[key] = pt
        if hand is not None and cost is not None and hand > cost:
            self._point('block would pay', i, ln, a.kind, predicted_hand_tokens=round(hand), block_cost=cost,
                        use='profile option only; never acted on in the General Style arm')

    def _first_line(self, a, ln):
        if a.kind == 'euclid':
            return a.start
        if a.kind == 'trial division':
            return self.trial_first.get(a.n, ln)
        x0 = a.seq[0][0]
        for n, pairs, r, pno in self.tracker.recent:
            if n == x0 and any(d == a.d for d, _ in pairs):
                return pno
        return ln


def gate_points(question, lines, encode=None, symbolic=True):
    """The gate over finished lines of text, each line one token (tests and offline reads): its points and notes."""
    class _S:
        floor, latched, decode = 0, set(), None
    g = SandboxGate(question, encode=encode, symbolic=symbolic)
    s = _S()
    g.reset(s)
    g._start(0)
    g.primed = True
    for k, ln in enumerate(lines):
        g.line(s, k, k, ln, True)
    if g.pending_rel is not None:
        g._relations(*g.pending_rel, after='')
        g.pending_rel = None
    return g.points, g.notes


# ---- A: detection opens the Sandbox (the developer, 2026-11-26) --------------------------------------------------------------------
FENCE = '```python\n'   # the fence alone, no sentence: tir4b.LOOP_FENCE's text (a block's opening the runner reads as python)
MAX_OPENS = 3           # blocks opened in one answer, at most: tir4b.LOOP_HINTS, the bound the loop's own block (--loop-block) keeps


class SandboxOpen(SandboxGate):
    """--sandbox-open {bias,force}: where the gate reads `block would pay` (an execute point whose predicted hand tokens H exceed the
    smallest block's cost C), MIP opens the block. Software chooses the moment; the model writes the program; the run's value comes
    back through the channel (tir4b.Rollout.run_pending under --sandbox-open), and an answer whose value came from the run is
    "guided by software" (answer_class). The act is a Finding 'step back' of 0 tokens at that line end (the text after the line is
    dropped; the next request starts at the line start), with:
    - `bias`: the tokens that open a code fence get +ln(H / C) for that one step (the cost argument as a log-odds: the odds of the
      fence raised by the predicted ratio of the costs, so a block that saves more is pressed for more); the model still decides;
    - `force`: the fence alone (FENCE) steered as the next text, no sentence.
    Once per computation (a restart is the same point, SandboxGate), at most MAX_OPENS an answer; nothing at an execute point the
    gate does not price (H unknown) or where H <= C. Its precision is the gate's: H > C is necessary for a block to pay, not
    sufficient (the 4B wrote 40 of 82 forced blocks too long; the sandbox gate design)."""
    name = 'sandbox_open'
    acts = True

    def __init__(self, question='', encode=None, mode='bias'):
        super().__init__(question, encode=encode)
        self.mode, self.opens = mode, 0
        self.pending_open = False   # G11's class: an open counts toward MAX_OPENS only when it is applied (the driver's cut)

    def reset(self, stream):
        if getattr(self, 'pending_open', False):
            self.opens += 1
            self.reader_counts['applied: open'] += 1
        self.pending_open = False
        super().reset(stream)

    def line(self, stream, start, i, text, new):
        n = len(self.points)
        super().line(stream, start, i, text, new)
        if not new:
            return None
        if self.pending_open:   # a line ended and no cut came: the offer was declined or voided
            self.reader_counts['offered, not applied: open'] += 1
            self.pending_open = False
        for p in self.points[n:]:
            if p['output'] != 'block would pay':
                continue
            if self.opens >= MAX_OPENS:
                self.reader_counts['declined: the answer\'s opens are at the cap'] += 1
                return None
            hand, cost = p.get('predicted_hand_tokens'), p.get('block_cost')
            if not hand or not cost or hand <= cost:
                continue
            self.pending_open = True
            info = dict(point=p['source'], predicted_hand_tokens=hand, block_cost=cost, line=text.strip()[:240], mode=self.mode)
            if self.mode == 'force':
                steer = (FENCE, 'fence open', f'sandbox gate: {p["source"]}', FENCE.strip())
            else:
                b = math.log(hand / cost)
                info['bias'] = round(b, 3)
                steer = ('', 'fence bias', f'sandbox gate: {p["source"]}', f'{b:.6f}')
            self.reader_counts[f'held: open ({self.mode})'] += 1
            from tools.igc.stream_detect import Finding
            return Finding(self.name, i, 'step back', dict(back=0, steer=steer, info=info))
        return None


# ---- PY6b: first-person MIP token stream steering to open a Python block in thinking (developer, 2026-12-07) ---------------------
# First-person declarative voice (2026-12-02 DK3 ruling: steered through the token channel in the model's own voice, not a hint;
# registered in tools/igc/intervention_texts.py as GENERAL and checked by tools/test_rule_of_voice.py).
FIRST_PERSON_FENCE = "I'll run this in Python to check.\n```python\n"
FIRST_PERSON_MAX_OPENS = 1  # fixed before data: at most one first-person Python open per answer, so an ignored block is not repeated
MANUAL_TRACE_LINES = 3      # fixed before data: 3 consecutive non-blank trace lines (blank lines allowed) establish a manual loop

# Left-hand state assignment (bare var, dotted attr, indexed var, or tuple unpack; optional language-agnostic bullet/number prefix;
# excludes algebra like `3x + 5 = 11` and comparisons `==`/`!=`/`<=`/`>=`). No English prose words.
_TRACE_EQ = re.compile(
    r'^(?:[*\-•]\s+|\d+[.):]\s+)?'
    r'(?P<lhs>[A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[[^\]]+\]|\s*,\s*[A-Za-z_]\w*)*)\s*'
    r'(?P<op>[+\-*/%&|^]?=(?!=))\s*\S'
)
_TRACE_ARROW = re.compile(r'(?:->|→|=>)\s*\S')


def manual_trace_signal(line):
    """Model-agnostic structural check for a manual execution/trace step outside code fences.
    Returns None if not a trace line, or (lhs_key, strong) where `strong` is True for arrows (`->`/`→`/`=>`),
    indexed/dotted/augmented updates (`a[i]=`, `obj.x=`, `+=`), and False for bare single-variable equalities (`x = 2`)
    so distinct-variable algebra (`x = 2`, `y = 3`, `z = 5`) does not trigger unless a variable is updated repeatedly."""
    s = (line or '').strip()
    if not s or s.startswith('```'):
        return None
    if _TRACE_ARROW.search(s):
        return ('', True)
    m = _TRACE_EQ.search(s)
    if not m:
        return None
    lhs, op = m.group('lhs').strip(), m.group('op')
    strong = (len(op) > 1) or ('[' in lhs) or ('.' in lhs) or (',' in lhs)
    return (lhs, strong)


def is_manual_trace_line(line):
    """True when `line` carries a structural manual-trace update or transition arrow outside code fences."""
    return manual_trace_signal(line) is not None


class FirstPersonOnset:
    """--first-person-python onset (PY6b Mode B): wraps tools/igc/loop_onset.detectors(question) in thinking. When any onset
    detector fires outside a code fence (and before the model has opened a block on its own), steers FIRST_PERSON_FENCE through
    the token channel at that point (at most FIRST_PERSON_MAX_OPENS per answer)."""
    name = 'first_person_python'
    acts = True
    latch = False
    phases = ('think',)
    condition = 'a loop_onset detector fires in thinking before any Python block is opened'
    needs = ()
    watch = ()

    def __init__(self, question=''):
        from tools.igc.loop_onset import detectors as onset_detectors
        self.question = question
        self._detectors = onset_detectors(question)
        self.opens = 0
        self.pending_open = False
        self.in_fence = False
        self.seen_fence = False
        self._line_buf = ''
        self.reader_counts = Counter()

    def reset(self, stream):
        if self.pending_open:
            self.opens += 1
            self.reader_counts['applied: open (onset)'] += 1
        self.pending_open = False
        self.in_fence = False
        self.seen_fence = False
        self._line_buf = ''
        for d in self._detectors:
            d.reset(stream)

    def feed(self, stream, i, new):
        piece = stream.decode([stream.tokens[i]]) if stream.decode is not None else ''
        is_line = stream.tokens[i] in stream.lines
        self._line_buf += piece
        if is_line:
            if self._line_buf.lstrip().startswith('```'):
                self.in_fence = not self.in_fence
                self.seen_fence = True
            self._line_buf = ''
        hit = None
        for d in self._detectors:
            f = d.feed(stream, i, new)
            if f is not None and hit is None:
                hit = f
        if not new or hit is None or self.in_fence or self.seen_fence or self.pending_open:
            return None
        if self.opens >= FIRST_PERSON_MAX_OPENS:
            self.reader_counts['declined: the answer\'s opens are at the cap'] += 1
            return None
        self.pending_open = True
        self.reader_counts['held: open (onset)'] += 1
        text = FIRST_PERSON_FENCE if is_line else '\n' + FIRST_PERSON_FENCE
        steer = (text, 'first person python', f'onset: {hit.detector}', FIRST_PERSON_FENCE.strip())
        from tools.igc.stream_detect import Finding
        return Finding(self.name, i, 'step back', dict(back=0, steer=steer, info=dict(mode='onset', trigger=hit.detector)))


class FirstPersonManualLoop(_Lines):
    """--first-person-python loop (PY6b Mode C): model-agnostic structural manual-trace detector. When MANUAL_TRACE_LINES
    consecutive non-blank lines outside code fences carry state updates (`=`) or transitions (`->`/`→`/`=>`) before any code
    block is opened, steers FIRST_PERSON_FENCE through the token channel (at most FIRST_PERSON_MAX_OPENS per answer)."""
    name = 'first_person_python'
    acts = True
    phases = ('think',)
    condition = f'{MANUAL_TRACE_LINES} consecutive structural trace lines (`=` or `->`/`→`/`=>`) in thinking outside code fences'

    def __init__(self):
        super().__init__()
        self.opens = 0
        self.pending_open = False
        self.in_fence = False
        self.seen_fence = False
        self.streak = 0
        self.streak_vars = set()
        self.streak_strong = False
        self.reader_counts = Counter()

    def _clear_streak(self):
        self.streak = 0
        self.streak_vars.clear()
        self.streak_strong = False

    def reset(self, stream):
        if self.pending_open:
            self.opens += 1
            self.reader_counts['applied: open (loop)'] += 1
        self.pending_open = False
        self.in_fence = False
        self.seen_fence = False
        self._clear_streak()
        super().reset(stream)

    def line(self, stream, start, i, text, new):
        stripped = text.strip()
        if stripped.startswith('```'):
            self.in_fence = not self.in_fence
            self.seen_fence = True
            self._clear_streak()
            return None
        if self.in_fence:
            self._clear_streak()
            return None
        if not stripped:
            return None
        sig = manual_trace_signal(stripped)
        if sig is not None:
            lhs, strong = sig
            self.streak += 1
            if strong or (lhs and lhs in self.streak_vars):
                self.streak_strong = True
            if lhs:
                self.streak_vars.add(lhs)
        else:
            self._clear_streak()
            return None
        if not new or self.seen_fence or self.pending_open:
            return None
        if self.opens >= FIRST_PERSON_MAX_OPENS:
            self.reader_counts['declined: the answer\'s opens are at the cap'] += 1
            return None
        if self.streak < MANUAL_TRACE_LINES or not self.streak_strong:
            return None
        self.pending_open = True
        self.reader_counts['held: open (loop)'] += 1
        steer = (FIRST_PERSON_FENCE, 'first person python', f'manual trace: {self.streak} lines', FIRST_PERSON_FENCE.strip())
        info = dict(mode='loop', streak=self.streak, line=stripped[:240])
        from tools.igc.stream_detect import Finding
        return Finding(self.name, i, 'step back', dict(back=0, steer=steer, info=info))
