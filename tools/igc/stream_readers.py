"""stream_readers.py: the readers of 2026-11-25 wired into the stream (master plan D8 + D2, S6 / L5; the developer 2026-11-25).

Two stream detectors (stream_detect.Detector), fed every line end of the thinking in the channel's service, each behind its own flag:

- ClosedEquationReader (--closed-equation): at every line end the model wrote in the thinking, closed_equation.check_line on the
  finished line, with `known` = the ESTABLISHED numbers (closed_equation.Ledger: the question's integers, the results of earlier lines
  verified true from established numbers, values software steered or put, the algorithm tracker's expected numbers; never a number
  the model merely wrote: the fault T13 found, 2026-11-25), `before` = the line before, and
  the algorithm tracker's divisor when --algorithm-track runs and the line's N is the N of the step it expects. Every false line is
  counted. It acts only where changes_conclusion(v) (the developer's policy, 2026-11-25: detect every false line, act only where the
  slip changes what follows): a Finding 'step back' to the token where the wrong number starts (the last token boundary at or
  before step_back.num.start; the characters between it and the number must be spaces or punctuation, never the model's words), with
  the plan `line[boundary:number] + step_back.text`, steered at the next request's first sample (the driver cuts: a cut still needs a
  request). Refused, counted by reason: an ambiguous line, two numbers wrong with nothing fixing them, a slip that leaves the
  conclusion, a second act on one line, a line acted on before written again (the guard against a loop of corrections: counted and
  left), more than MAX_ACTS acts in one answer, a wrong number inside a value software steered, no clean token boundary.
- TrackerReader (--algorithm-track): one algorithm_track.Tracker per answer, fed every finished line of the thinking (the model's,
  software's and a cut's remainder alike, so its state is the text's). It is the tracker the planner reads at an operator
  (Planner._tracker_value: the next number of a Euclid or long-division step, a soft plan), set on the Rollout as `algo_tracker`. When a
  trial division of N is recognised and software knows N's factorization (and the gcd when N is one of the two numbers the question
  divides), the fact is offered once per N, in --factor-fact's form and through its queue: a Finding 'step back' of 0 tokens at the
  line end (the text after the line is dropped, as --factor-fact drops it), the fact `$N = p^{e} \\times ...$.` steered at the next
  request's first sample.

Both read only the thinking (phases ('think',)), act only on tokens the model wrote in this request (new), and keep their guards
(lines acted on, facts offered) across a cut, which rebuilds their other state from the text. Their counts are `reader_counts`
(Stream.stats()['readers'], the run report's rows).

stream_readers.readers(rollout, closed=False, track=False) -> [Detector]
"""
import re
from collections import Counter

from tools.igc.closed_equation import Ledger, changes_conclusion, check_line, integers_in
from tools.igc.stream_detect import Detector, Finding

MAX_ACTS = 16   # step backs in one answer, at most: a guard against a loop of corrections, never reached on the stored answers


class _Lines(Detector):
    """A reader of finished lines of the thinking: line(stream, start, i, text, new) at every line end, context lines too."""
    phases = ('think',)
    latch = False

    def reset(self, stream):
        self.line_at, self.primed = stream.floor, False

    def feed(self, stream, i, new):
        if stream.tokens[i] not in stream.lines:
            return None
        start, self.line_at = self.line_at, i + 1
        if stream.decode is None:
            return None
        if not self.primed:
            self.primed = True
            if start > 0:   # the text before the loop floor: not fed to the detectors, still the answer's text
                self.prime(stream.decode(stream.tokens[:start]))
        return self.line(stream, start, i, stream.decode(stream.tokens[start:i]), new)

    def prime(self, text):
        pass

    def line(self, stream, start, i, text, new):
        return None


class ClosedEquationReader(_Lines):
    name = 'closed_equation'
    condition = ('a finished line of the thinking holds a closed equation (`N = d x q + r`, `N / d = q rem r`, a factor pair, '
                 'a factorization) false under every reading, with one number that makes it true, and the slip changes what follows')

    def __init__(self, rollout):
        self.rollout = rollout
        self.qints = integers_in((rollout.row or {}).get('question') or '')
        self.acted, self.n_acts = set(), 0   # kept across a cut: the guard against a loop of corrections
        self.reader_counts = Counter()

    def reset(self, stream):
        super().reset(stream)
        self.ledger = Ledger((self.rollout.row or {}).get('question') or '')
        self.ledger.add(self.qints)
        self.n_events = 0
        self.before = ''

    @property
    def known(self):
        """The established numbers now (absolute values)."""
        return self.ledger.known()

    def _steered_values(self):
        """Values software steered or put since the last look (the rollout's events): established."""
        evs = list(getattr(self.rollout, 'events', ()))
        for e in evs[self.n_events:]:
            if e.get('kind') in ('steered value', 'inline value', 'question value') and not e.get('dropped') and \
                    (e.get('done', True)) and e.get('value') is not None:
                self.ledger.add(integers_in(str(e['value'])) if not re.fullmatch(r'-?\d+', str(e['value'])) else [e['value']])
        self.n_events = len(evs)

    def prime(self, text):
        self._steered_values()
        for ln in text.split('\n')[:-1]:
            self.ledger.feed(ln)
        lines = [ln for ln in text.split('\n') if ln.strip()]
        self.before = lines[-1] if lines else ''

    def _tracker_numbers(self, text):
        """The algorithm tracker's own numbers for the step this line writes (an expectation whose N the line writes): established."""
        tracker = getattr(self.rollout, 'algo_tracker', None)
        if tracker is None:
            return set()
        nums = integers_in(text)
        out = set()
        for e in tracker.expect():
            if e.next.get('N') in nums:
                out |= {abs(v) for v in e.next.values() if isinstance(v, int)}
        return out

    def _divisor(self, text):
        tracker = getattr(self.rollout, 'algo_tracker', None)
        if tracker is None:
            return None
        nums = integers_in(text)
        hits = {e.next['d'] for e in tracker.expect() if 'd' in e.next and e.next['N'] in nums}
        return hits.pop() if len(hits) == 1 else None

    def line(self, stream, start, i, text, new):
        self._steered_values()
        known, before = self.ledger.known() | self._tracker_numbers(text), self.before
        if text.strip():
            self.before = text
        if not new or '=' not in text:
            self.ledger.feed(text)
            return None
        c = self.reader_counts
        try:
            verdicts = check_line(text, known, self._divisor(text), before)
        except Exception:   # noqa: BLE001 - a reader that raises reads nothing; counted, never acted on
            c['reader raised'] += 1
            self.ledger.feed(text)
            return None
        self.ledger.feed(text, verdicts)
        c['read'] += 1
        cands = []
        for v in verdicts:
            c[f'units {v.status}'] += 1
            if v.status != 'false':
                continue
            if v.step_back is None:
                c['declined: ' + ('ambiguous' if v.candidates else 'two or more numbers wrong, nothing fixes them')] += 1
            elif not changes_conclusion(v):
                c['declined: the conclusion stands (counted only)'] += 1
            else:
                cands.append(v)
        if not cands:
            return None
        v = cands[0]
        c['declined: one act a line'] += len(cands) - 1
        key = (v.form, re.sub(r'\s+', '', v.unit))
        if key in self.acted:
            c['declined: the same false line again after an act'] += 1
            return None
        if self.n_acts >= MAX_ACTS:
            c['declined: the answer\'s acts are at the cap'] += 1
            return None
        sb = v.step_back
        if self._steered(stream, start, i, sb.num):
            c['declined: the number is a value software steered'] += 1
            return None
        cut = _boundary(stream, start, i, text, sb.num.start)
        if cut is None:
            c['declined: no clean token boundary before the number'] += 1
            return None
        k, at_char = cut
        if not self._two_ok(text, v, sb):
            c['declined: two evaluators (I9)'] += 1
            return None
        self.acted.add(key)
        self.n_acts += 1
        self.ledger.add([sb.value])   # software steers it: established
        c['held'] += 1
        info = dict(line=text.strip()[:300], unit=v.unit.strip()[:200], form=v.form, basis=sb.basis, role=sb.num.role,
                    wrong=sb.num.text, right=sb.text, numbers={n.role: n.value for n in v.numbers}, reason=v.reason[:300])
        steer = (text[at_char:sb.num.start] + sb.text, 'closed equation', v.unit.strip()[:200], sb.text)
        return Finding(self.name, i, 'step back', dict(back=i + 1 - k, steer=steer, info=info))

    def _two_ok(self, line, v, sb):
        """--two-evaluators (I9): the unit with the wrong number replaced by software's must be true by the second evaluator."""
        if not getattr(self.rollout.arm, 'two_evaluators', None):
            return True
        from tools.igc.second_eval import guard
        a, b = v.span
        n = sb.num
        fixed = line[a:n.start] + sb.text + line[n.end:b] if a <= n.start <= n.end <= b else v.unit
        return guard(self.rollout, 'closed equation', fixed, sb.text, how='equation')

    def _steered(self, stream, start, i, num):
        """True when the wrong number lies inside a value the channel steered on this line (software's own value is never stepped
        back on)."""
        for e in list(getattr(self.rollout, 'events', ())):
            if e.get('kind') != 'steered value' or not e.get('done') or not start <= (e.get('at') or -1) < i:
                continue
            off = len(stream.decode(stream.tokens[start:e['at']]))
            end = off + len(str(e.get('value') or '')) + 2
            if num.start < end and num.end > off:
                return True
        return False


def _boundary(stream, start, i, text, at):
    """(token index, character offset) of the last token boundary of the line at or before character `at`, where the characters
    between it and `at` are only spaces or punctuation; None when there is none."""
    best = None
    for k in range(start, i + 1):
        head = stream.decode(stream.tokens[start:k])
        if len(head) > at:
            break
        if text.startswith(head):
            best = (k, len(head))
    if best is None or re.search(r'[A-Za-z0-9]', text[best[1]:at]):
        return None
    return best


class TrackerReader(_Lines):
    name = 'algorithm_track'
    condition = ('a finished line of the thinking continues a trial division (three increasing divisors of one N), Euclid\'s '
                 'algorithm or a long division, by the algorithm\'s definition')

    def __init__(self, rollout, offer=True):
        self.rollout, self.offer = rollout, offer
        self.offered = set()   # kept across a cut: a fact once per N
        self.unestablished = set()   # N counted once as not established
        self.reader_counts = Counter()
        self.tracker = None

    def reset(self, stream):
        super().reset(stream)
        from tools.igc.algorithm_track import Tracker
        self.tracker = Tracker(question=(self.rollout.row or {}).get('question') or '')
        self.rollout.algo_tracker = self.tracker   # not `tracker`: the driver's --candidate-close tracker (CandidateAnswerTracker)

    def prime(self, text):
        for ln in text.split('\n')[:-1]:
            self.tracker.feed(ln)

    def line(self, stream, start, i, text, new):
        seen = {id(a) for a in self.tracker.active_all()}
        checks = self.tracker.feed(text)
        if not new:
            return None
        c = self.reader_counts
        c['read'] += 1
        for a in self.tracker.active_all():
            if id(a) not in seen:
                c[f'recognised: {a.kind}'] += 1
        for ch in checks:
            c[f'{ch.kind} steps checked'] += 1
            if ch.wrong:
                c[f'{ch.kind} steps the model wrote wrong'] += 1
        if not self.offer:
            return None
        for a in self.tracker.active():
            if a.kind != 'trial division' or not a.fact or a.n in self.offered:
                continue
            if not self.tracker.established(a):
                # N is a number the model wrote that nothing established (a wrong earlier result would be factored); counted once
                # per N, and offered later if a line establishes it
                if a.n not in self.unestablished:
                    self.unestablished.add(a.n)
                    c['declined: N not established (distinct N)'] += 1
                continue
            self.offered.add(a.n)
            if not all(_prime(d) for d in a.divisors):
                # trial division looks for a factor by dividing by primes in increasing order; three divisors of one N that are
                # not all prime are another computation (a fraction reduced, a product taken apart: `2160 = 10 x 216`, `405 / 90`)
                c['declined: a divisor tried is not prime (no search by primes)'] += 1
                continue
            if a.n in getattr(self.rollout, 'factored_nums', ()):
                c['declined: --factor-fact gave this N'] += 1
                continue
            if getattr(self.rollout.arm, 'two_evaluators', None):
                from tools.igc.second_eval import guard
                if not guard(self.rollout, 'tracker fact', a.fact, None, how='equation'):
                    c['declined: two evaluators (I9)'] += 1
                    continue
            c['held'] += 1
            info = dict(n=a.n, fact=a.fact, divisors=list(a.divisors), smallest=a.smallest, line=text.strip()[:300])
            return Finding(self.name, i, 'step back', dict(back=0, steer=(a.fact + '\n', 'tracker fact', str(a.n), a.fact),
                                                            info=info))
        return None


def _prime(n):
    """n prime, by trial division; a divisor above 10^7 is no candidate of a search by hand (False, never slow)."""
    if n < 2 or n > 10 ** 7:
        return False
    k = 2
    while k * k <= n:
        if n % k == 0:
            return False
        k += 1
    return True


def readers(rollout, closed=False, track=False):
    """The detectors the flags turn on, closed equation first: it reads the tracker's state before the line is fed to it."""
    out = []
    if closed:
        out.append(ClosedEquationReader(rollout))
    if track:
        out.append(TrackerReader(rollout))
    return out
