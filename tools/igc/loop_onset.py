"""loop_onset.py: where a loop starts, stated from structure, and the count-only detectors written from each kind's statement.

Loop detection study, 2026-11-25 (docs/plans/2026-11-25-loop-detection-study.md; master plan L2, L11, L13-L16). No threshold here comes
from a test set: each is stated with the reason it holds for any text.

Units and facts (one window: the thinking, or the answer after `</think>`)
- A line is the text between two tokens that hold a line break. Its *unit* is the line with list markers, `$`, `\\(`, `\\)`, spaces and
  case removed; a unit of fewer than UNIT_MIN characters is not compared (`Wait.`, `So:`, `Yes.` come back in any long text).
- A line's *facts* are its numbers of two digits or more (one digit is a list marker or a step number as often as a value) and, for
  every clause that holds a relation sign (`=`, `\\approx`, `\\equiv`, `<`, `>`, `\\neq`, `equals`; not `is`, which asks as often as it states), the ordered tuple of
  the clause's numbers (any length). A line *adds a new fact* when one of its facts was not in the window before it (the question's
  facts seed the thinking's window).

Two onsets of a loop
- `onset_relation` (L2): the first line of the stretch that adds no new fact, which ends where the loop ends. The stretch is the
  maximal run of lines with no new fact; it ends at the first line that adds one (the model left), at a close, or at the end.
- `onset_surface`: the first token of the second writing of a unit inside that stretch (the first repeat).
A stretch is a *candidate* when one unit in it is written again (k >= 1 rewrites); the census calls it a loop at k >= 2 (a unit's third
writing with nothing new between: one rewrite is a check, a check of the check adds nothing under any reading of the text). The
self-exit curve reads every candidate, k = 1 up.

Two more structures, each with its own onset
- a token run: inside one line, a cycle of period p <= RUN_PERIOD tokens written back to back; onset = the first token of its second
  round. A candidate at RUN_ROUNDS_MIN rounds and RUN_TOKENS_MIN tokens (a short echo such as `0.3333` stays out).
- a known algorithm past its end (algorithm_track): a long division whose partial dividend comes back after the dividend's last
  digit (the decimal's period is complete: every later digit is known); a trial division of N by d with d * d > N (no divisor above
  the square root is needed). Onset = the first line past the end.

Detectors (stream_detect.Detector, read-only: acts = False, counted, never handed to the arbiter)
- NoNewFact(k=2): L2 on the stream: fires at the line end where a unit is written for the (k+1)-th time inside a stretch with no new
  fact.
- RecheckTrue(k=2): a relation software evaluates true (loop_class._true_relation, exact) written for the (k+1)-th time, nothing new
  between: an equation already verified and written again is not new information.
- AlgorithmEnd(): a known algorithm past its end (above), in the thinking and in the answer.
- TokenRun(rounds=8): a back-to-back cycle inside one line reaches `rounds` rounds and RUN_TOKENS_MIN tokens.
"""
import re
from collections import Counter, namedtuple

from tools.igc.stream_detect import Detector, Finding

UNIT_MIN = 12           # characters of a unit compared for a rewrite (a 12-token line is line_back's own unit; this is its text)
RUN_PERIOD = 32         # longest period of a token run inside one line
RUN_ROUNDS_MIN, RUN_TOKENS_MIN = 4, 32

_BULLET = re.compile(r'^(?:[*\-•>#]+\s*|\d+[.)]\s+)+')
_STRIP = re.compile(r'\$|\\\(|\\\)|\\\[|\\\]|\s+')
_NUM = re.compile(r'(?<![A-Za-z_\d.])-?\d[\d,]*(?:\.\d+)?')
_REL = re.compile(r'(?<![<>!=:\\])=(?!=)|\\approx|≈|\\equiv|≡|\\neq|≠|\\le(?:q)?\b|\\ge(?:q)?\b|(?<![<\\])<(?!=)|(?<![>\\-])>|'
                  r'\bequals\b')   # not `is`: it asks (`is the question 1234 / 56?`) as often as it states
_CLAUSE = re.compile(r'(?<=[.;!?])\s+|,\s+(?=[A-Za-z\\])|\\quad|\\\\|\s+(?:and|but|so|then)\s+')


def unit(line):
    """The line's unit for rewrite checks, or '' when it is too short to compare."""
    u = _STRIP.sub('', _BULLET.sub('', line.strip())).lower().rstrip('.,;:')
    return u if len(u) >= UNIT_MIN else ''


def _num(s):
    s = s.replace(',', '')
    if '.' in s:
        s = s.rstrip('0').rstrip('.') or '0'
    return s


def facts(line):
    """The numbers (two digits or more) and the relations (a clause's numbers in order, around a relation sign) of one line."""
    out = set()
    body = line.replace('{,}', ',')
    for m in _NUM.finditer(body):
        v = _num(m.group(0))
        if len(v.lstrip('-').replace('.', '')) >= 2:
            out.add(('n', v))
    for clause in _CLAUSE.split(body):
        if _REL.search(clause):
            nums = tuple(_num(m.group(0)) for m in _NUM.finditer(clause))
            if nums:
                out.add(('r', nums))
    return out


Stretch = namedtuple('Stretch', 'start_line start_tok first_rep_line first_rep_tok end_line end_tok k reps units')


class Progress:
    """One window's facts and units, fed line by line. line() returns (new, rewrites of this line's unit, the open stretch or None,
    the stretch that this line closed or None)."""

    def __init__(self, seed=()):
        self.facts, self.units = set(seed), Counter()
        self.stretch = None      # dict while a run of lines with no new fact is open
        self.n = 0

    def line(self, text, start_tok, end_tok):
        j, self.n = self.n, self.n + 1
        f = facts(text)
        new = bool(f - self.facts)
        self.facts |= f
        u = unit(text)
        rewrites = 0
        if u:
            rewrites = self.units[u]
            self.units[u] += 1
        closed = None
        if new:
            closed = self.close(j - 1)
            return new, rewrites, None, closed
        s = self.stretch
        if s is None:
            s = self.stretch = dict(start_line=j, start_tok=start_tok, first_rep_line=None, first_rep_tok=None, end_line=j,
                                    end_tok=end_tok, units=Counter(), reps=0)
        s['end_line'], s['end_tok'] = j, end_tok
        if rewrites:
            s['units'][u] = rewrites
            s['reps'] += 1
            if s['first_rep_line'] is None:
                s['first_rep_line'], s['first_rep_tok'] = j, start_tok
        return new, rewrites, s, None

    def k(self):
        s = self.stretch
        return max(s['units'].values()) if s and s['units'] else 0

    def close(self, last_line):
        s, self.stretch = self.stretch, None
        if s is None or not s['units']:
            return None
        return Stretch(s['start_line'], s['start_tok'], s['first_rep_line'], s['first_rep_tok'], s['end_line'], s['end_tok'],
                       max(s['units'].values()), s['reps'], dict(s['units']))


def token_runs(ids, start, end, period=RUN_PERIOD, rounds=RUN_ROUNDS_MIN, least=RUN_TOKENS_MIN):
    """Back-to-back cycles inside ids[start:end] (one line): [(onset, run_end, period, rounds)], onset = the second round's first
    token. The shortest period that holds at a place is taken; runs do not overlap."""
    out, i = [], start
    while i < end:
        best = None
        for p in range(1, period + 1):
            j = i + p
            while j < end and ids[j] == ids[j - p]:
                j += 1
            span = j - i
            if span >= p * rounds and span >= least:
                best = (i + p, j, p, span // p)
                break
        if best:
            out.append(best)
            i = best[1]
        else:
            i += 1
    return out


def run_rounds_at(tail, period=RUN_PERIOD):
    """The rounds of the back-to-back cycle ending at the end of `tail` (shortest period), and its tokens."""
    n = len(tail)
    for p in range(1, min(period, n - 1) + 1):
        if tail[-1] != tail[-1 - p]:
            continue
        j = n - 1
        while j - p >= 0 and tail[j] == tail[j - p]:
            j -= 1
        span = n - j - 1 + p
        if span >= 2 * p:
            return span // p, span
    return 0, 0


class Ends:
    """A known algorithm past its end, fed line by line (algorithm_track.Tracker plus factor_fact's trial reader)."""

    def __init__(self, question=''):
        from tools.igc.algorithm_track import Tracker
        from tools.igc.closed_equation import integers_in
        self.t = Tracker(question=question)
        self.qints = integers_in(question or '')
        self.trials = {}          # N -> divisors in order
        self.x_seen = {}          # id(long division) -> partial dividends written past the dividend's digits
        self.fired = set()

    def line(self, text):
        """[(kind, detail)] for this line: an algorithm whose end is already behind it."""
        from tools.igc.factor_fact import _extract_line_trials, _norm_line
        out = []
        try:
            checks = self.t.feed(text)
        except Exception:   # noqa: BLE001 - a reader that raises reads nothing
            checks = []
        for algo in self.t.active_all():
            if algo.kind == 'long division' and id(algo) not in self.x_seen:
                # recognised on this line from two steps the model wrote; no Check returns those two, so they are seeded here
                first = algo.seq[0][0]
                rest = 0 if algo.dividend == first else len(str(algo.dividend)) - len(str(first))
                self.x_seen[id(algo)] = {algo.seq[i][0] for i in range(algo.k) if i >= rest}
        for c in checks:
            if c.kind != 'long division':
                continue
            algo = next((a for a in self.t.active_all() if a.kind == 'long division' and a.d == c.wrote['d']), None)
            if algo is None:
                continue
            first = algo.seq[0][0]
            rest = 0 if algo.dividend == first else len(str(algo.dividend)) - len(str(first))
            if algo.k <= rest:
                continue
            seen = self.x_seen.setdefault(id(algo), set())
            x = c.wrote['N']
            if x in seen:
                out.append(('long division past its period', f'{algo.dividend} / {algo.d}: partial dividend {x} again'))
            seen.add(x)
        try:
            trials, _ = _extract_line_trials(_norm_line(text), None)
        except Exception:   # noqa: BLE001
            trials = []
        for n, d in trials:
            if d in self.qints:
                continue   # a division by the question's other number is a check of a common factor, not a step of the search
            seen = self.trials.setdefault(n, [])
            if seen and d <= seen[-1]:
                continue   # not the next divisor of an increasing search (a re-check, or a new search from the start)
            seen.append(d)
            if len(seen) >= 3 and d * d > n:
                out.append(('trial division past the square root', f'{n} / {d}'))
        return out


# ---- the census: every loop of one answer, labelled offline (it reads the whole answer) ----------------------------------------------

Episode = namedtuple('Episode', 'phase structure onset_relation onset_surface end k reps line_first line_end detail')


def line_breaks(tok):
    """The ids whose text holds a line break."""
    return {i for i, b in tok.bytes.items() if b and b'\n' in b and not b.strip(b' \t\r\n')}


def split_lines(ids, breaks, start, end):
    """[(start_tok, end_tok)] of the lines of ids[start:end]; end_tok is the break token (or end - 1)."""
    out, at = [], start
    for i in range(start, end):
        if ids[i] in breaks:
            if i > at:
                out.append((at, i))
            at = i + 1
    if at < end:
        out.append((at, end - 1))
    return out


def episodes(ids, decode, breaks, start, end, phase, question='', seed=()):
    """Every candidate loop of one window ids[start:end]: no-new-fact stretches with a rewrite, token runs, algorithms past their end.
    Returns ([Episode], lines) with lines [(start_tok, end_tok, text)]."""
    lines = [(s, e, decode(ids[s:e + 1])) for s, e in split_lines(ids, breaks, start, end)]
    prog, ends = Progress(seed), Ends(question)
    out = []
    algo = None   # the open algorithm-past-end episode
    for j, (s, e, text) in enumerate(lines):
        new, _, _, closed = prog.line(text, s, e)
        if closed is not None:
            out.append(Episode(phase, 'stretch', closed.start_tok, closed.first_rep_tok, closed.end_tok, closed.k, closed.reps,
                               closed.start_line, closed.end_line, None))
        for kind, detail in ends.line(text):
            if algo is None or algo['detail'][0] != kind:
                if algo is not None:
                    out.append(Episode(phase, 'algorithm', algo['onset'], algo['onset'], algo['end'], algo['n'], algo['n'],
                                       algo['line'], algo['line_end'], algo['detail']))
                algo = dict(onset=s, end=e, n=0, line=j, line_end=j, detail=(kind, detail))
            algo['end'], algo['n'], algo['line_end'] = e, algo['n'] + 1, j
        for onset, run_end, p, rounds in token_runs(ids, s, e + 1):
            out.append(Episode(phase, 'token run', onset - p, onset, run_end - 1, rounds - 1, rounds - 1, j, j, ('period', p)))
    out = _merge_runs(out)
    closed = prog.close(len(lines) - 1)
    if closed is not None:
        out.append(Episode(phase, 'stretch', closed.start_tok, closed.first_rep_tok, closed.end_tok, closed.k, closed.reps,
                           closed.start_line, closed.end_line, None))
    if algo is not None:
        out.append(Episode(phase, 'algorithm', algo['onset'], algo['onset'], algo['end'], algo['n'], algo['n'], algo['line'],
                           algo['line_end'], algo['detail']))
    return out, lines


def _merge_runs(eps, gap=RUN_TOKENS_MIN * 2):
    """Token runs on consecutive lines, each within `gap` tokens of the last, are one loop (a runaway number written line after line)."""
    runs = sorted((e for e in eps if e.structure == 'token run'), key=lambda e: e.onset_surface)
    rest = [e for e in eps if e.structure != 'token run']
    merged = []
    for e in runs:
        if merged and e.line_first - merged[-1].line_end <= 1 and e.onset_relation - merged[-1].end <= gap:
            m = merged[-1]
            merged[-1] = m._replace(end=e.end, k=m.k + e.k + 1, reps=m.reps + e.reps + 1, line_end=e.line_end)
        else:
            merged.append(e)
    return rest + merged


# ---- the detectors, count-only ------------------------------------------------------------------------------------------------------

class _LineDetector(Detector):
    """A detector read at every line end of its window, with the line's text; read-only."""
    acts, latch = False, False
    phases = ('think', 'answer')

    def __init__(self, question='', breaks=None):
        self.question, self.breaks = question, breaks
        self.counts = Counter()

    def reset(self, stream):
        self.line_at = stream.floor
        self.window_reset(stream)

    def window_reset(self, stream):
        pass

    def feed(self, stream, i, new):
        brk = self.breaks if self.breaks is not None else stream.lines
        if stream.tokens[i] not in brk:
            return None
        start, self.line_at = self.line_at, i + 1
        if stream.decode is None or i <= start:
            return None
        return self.line(stream, start, i, stream.decode(stream.tokens[start:i + 1]), new)

    @property
    def reader_counts(self):
        return self.counts


class NoNewFact(_LineDetector):
    name = 'no_new_fact'
    condition = 'a unit written for the (k+1)-th time inside a stretch of lines that adds no new number and no new relation (L2)'

    def __init__(self, k=2, question='', breaks=None):
        super().__init__(question, breaks)
        self.k = k

    def window_reset(self, stream):
        self.prog = Progress(facts(self.question) if stream.phase == 'think' else ())
        self.fired_in = None

    def line(self, stream, start, i, text, new):
        _, rewrites, s, _ = self.prog.line(text, start, i)
        if s is None:
            self.fired_in = None
            return None
        if rewrites >= self.k and new and self.fired_in != s['start_tok']:
            self.fired_in = s['start_tok']
            self.counts['fired'] += 1
            return Finding(self.name, i, 'loop', dict(read_only=True, onset_relation=s['start_tok'], onset_surface=s['first_rep_tok'],
                                                      k=rewrites))
        return None


class RecheckTrue(_LineDetector):
    name = 'recheck_true'
    condition = 'a relation software evaluates true, exactly, written for the (k+1)-th time with no new fact since its last writing'

    def __init__(self, k=2, question='', breaks=None):
        super().__init__(question, breaks)
        self.k = k

    def window_reset(self, stream):
        self.prog = Progress(facts(self.question) if stream.phase == 'think' else ())
        self.rel = Counter()
        self.since = {}

    def line(self, stream, start, i, text, new):
        from tools.igc.loop_class import _true_relation
        fresh, _, _, _ = self.prog.line(text, start, i)
        if fresh:
            self.rel.clear()   # a new fact: the count of writings with nothing new between starts again
        try:
            rel = _true_relation(_BULLET.sub('', text.strip()))
        except Exception:   # noqa: BLE001
            rel = None
        if rel is None:
            return None
        key = _STRIP.sub('', rel)
        self.rel[key] += 1
        if self.rel[key] == self.k + 1 and new:
            self.counts['fired'] += 1
            return Finding(self.name, i, 'loop', dict(read_only=True, relation=rel))
        return None


class AlgorithmEnd(_LineDetector):
    name = 'algorithm_end'
    condition = 'a long division whose partial dividend comes back past the dividend\'s digits, or a trial division of N by d with d*d > N'

    def window_reset(self, stream):
        self.ends = Ends(self.question)
        self.fired = False

    def line(self, stream, start, i, text, new):
        got = self.ends.line(text)
        if got and new and not self.fired:
            self.fired = True
            self.counts['fired'] += 1
            self.counts[got[0][0]] += 1
            return Finding(self.name, i, 'loop', dict(read_only=True, what=got[0]))
        return None


class TokenRun(Detector):
    name, acts, latch = 'token_run', False, True
    phases = ('think', 'answer')
    condition = 'inside one line, a back-to-back cycle of period <= 32 tokens reaches `rounds` rounds and 32 tokens'

    def __init__(self, rounds=8, breaks=None):
        self.rounds, self.breaks = rounds, breaks
        self.counts = Counter()

    def reset(self, stream):
        self.line_at = stream.floor

    def feed(self, stream, i, new):
        brk = self.breaks if self.breaks is not None else stream.lines
        if stream.tokens[i] in brk:
            self.line_at = i + 1
            return None
        if not new or i - self.line_at + 1 < RUN_TOKENS_MIN:
            return None
        rounds, span = run_rounds_at(stream.tokens[max(self.line_at, i + 1 - RUN_PERIOD * self.rounds - RUN_PERIOD):i + 1])
        if rounds >= self.rounds and span >= RUN_TOKENS_MIN:
            self.counts['fired'] += 1
            return Finding(self.name, i, 'loop', dict(read_only=True, rounds=rounds))
        return None

    @property
    def reader_counts(self):
        return self.counts


def detectors(question='', breaks=None, k=2, rounds=8):
    """The study's detectors, count-only (--loop-onset)."""
    return [NoNewFact(k, question, breaks), RecheckTrue(k, question, breaks), AlgorithmEnd(question, breaks), TokenRun(rounds, breaks)]
