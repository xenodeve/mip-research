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
from fractions import Fraction

from tools.igc.closed_equation import Ledger, changes_conclusion, check_line, integers_in
from tools.igc.candidate_check import WRONG_PATH_SENTENCE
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
        # G11 (R12's class, the second review of 2026-11-26): acted, n_acts and the ledger change only when an act is applied. A
        # finding handed to the arbiter is `offered`; it is committed at the driver's cut (reset); a line that ends with the offer
        # still waiting and no cut means the arbiter declined it or the driver voided it, and nothing was spent.
        self.offered = None
        self.reader_counts = Counter()

    def reset(self, stream):
        super().reset(stream)
        self.ledger = Ledger((self.rollout.row or {}).get('question') or '')
        self.ledger.add(self.qints)
        self.n_events = 0
        self.before = ''
        self._commit()

    def _commit(self):
        """The offered act was applied (a cut came): its state changes now."""
        off, self.offered = getattr(self, 'offered', None), None
        if off is None:
            return
        self.acted.add(off['key'])
        self.n_acts += 1
        if off.get('value') is not None:
            self.ledger.add([off['value']])   # software steered it: established
        self.reader_counts[f'applied: {off["what"]}'] += 1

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
        if new and self.offered is not None:   # a line ended and no cut came: declined by the arbiter or voided by the driver
            self.reader_counts[f'offered, not applied: {self.offered["what"]}'] += 1
            self.offered = None
        if new:
            from tools.igc.candidate_check import check_opener
            self.opener = check_opener(text) or getattr(self, 'opener', None)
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
        cands, wrong_only = [], []
        wp = getattr(self.rollout.arm, 'wrong_path', None)
        for v in verdicts:
            c[f'units {v.status}'] += 1
            if v.status != 'false':
                continue
            if v.step_back is None:
                c['declined: ' + ('ambiguous' if v.candidates else 'two or more numbers wrong, nothing fixes them')] += 1
                if wp and not any(n is not None and n.role == 'remainder' for n in v.numbers):
                    wrong_only.append(v)   # false, and no number software can name right: C's case (a remainder line is counted only)
            elif not changes_conclusion(v):
                c['declined: the conclusion stands (counted only)'] += 1
            else:
                cands.append(v)
        if not cands:
            return self._wrong_path(stream, start, i, text, wrong_only[0], wp) if wrong_only else None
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
        # software knows the right number here: it steers it as before, under --wrong-path too (the developer, 2026-11-26: "where
        # software knows the right value, it steers that value as before; the line that names a path false is for where software
        # knows only that the value is false")
        self.offered = dict(key=key, value=sb.value, what='step back')   # committed when the cut comes (G11)
        c['held'] += 1
        info = dict(line=text.strip()[:300], unit=v.unit.strip()[:200], form=v.form, basis=sb.basis, role=sb.num.role,
                    wrong=sb.num.text, right=sb.text, numbers={n.role: n.value for n in v.numbers}, reason=v.reason[:300])
        steer = (text[at_char:sb.num.start] + sb.text, 'closed equation', v.unit.strip()[:200], sb.text)
        return Finding(self.name, i, 'step back', dict(back=i + 1 - k, steer=steer, info=info))

    def _wrong_path(self, stream, start, i, text, v, wp):
        """--wrong-path (C, the developer 2026-11-26) on a false closed equation where no single number is fixed (ambiguous, or two
        numbers wrong with nothing fixing them) and the line holds no remainder (a factor pair, a factorization, an exact quotient:
        what follows uses its numbers as written). Software knows the line is false and not what is right: `fact` / `reason` step
        back to the line's start and steer the line's two sides with their values (`line_fact`); `silent` needs one false number
        to lower and there is none here, so it is declined (counted)."""
        c = self.reader_counts
        from tools.igc.trust_gate import act_allowed
        ok, _ = act_allowed('wrong_path', (self.rollout.row or {}).get('question') or '', v.unit, line_form='closed line decomposition')
        if not ok:   # the third review of 2026-11-26: a line form no outside round has reviewed does not act
            c['declined: the trust gate (wrong path on a line)'] += 1
            return None
        key = (v.form, re.sub(r'\s+', '', v.unit))
        if key in self.acted:
            c['declined: the same false line again after an act'] += 1
            return None
        if self.n_acts >= MAX_ACTS:
            c['declined: the answer\'s acts are at the cap'] += 1
            return None
        if not _decomposition(v):
            # `a x b = N`, `N / d = q`: an expression evaluated, whose value software computes (the `=` reader steers it): the right
            # value is known there, so it is not C's (the precedence ruling); C takes only a decomposition of N written N first
            c['declined: --wrong-path, an evaluation whose value software knows'] += 1
            return None
        from tools.igc.candidate_check import _REJECT
        if _REJECT.search(text):
            # the line rejects its own claim (`So $989 = 19 \times 52$. Wait, ...`: the sandbox gate's one misread on stored answers)
            c['declined: --wrong-path, the line rejects it itself'] += 1
            return None
        if wp == 'silent':
            c['declined: --wrong-path silent, no single false number on the line'] += 1
            return None
        if wp == 'check':
            line = line_check(v.unit, self.opener)
            if line is None:
                c['declined: --wrong-path check, the line\'s sides not evaluated'] += 1
                return None
            self.offered = dict(key=key, what='wrong path (check)')
            c['held: wrong path (check)'] += 1
            info = dict(line=text.strip()[:300], unit=v.unit.strip()[:200], form=v.form, reason=v.reason[:300], wrong_path=wp,
                        check=line, opener=self.opener)
            return Finding(self.name, i, 'step back', dict(back=i + 1 - start, steer=(line, 'wrong path (check)', v.unit.strip()[:200],
                                                                                     line), info=info))
        fact = line_fact(v.unit)
        if fact is None:
            c['declined: --wrong-path, the line\'s two sides not evaluated'] += 1
            return None
        self.offered = dict(key=key, what=f'wrong path ({wp})')
        c[f'held: wrong path ({wp})'] += 1
        info = dict(line=text.strip()[:300], unit=v.unit.strip()[:200], form=v.form, reason=v.reason[:300], wrong_path=wp, fact=fact)
        text_line = fact + ('\n' + WRONG_PATH_SENTENCE if wp == 'sentence' else '') + '\n'
        return Finding(self.name, i, 'step back', dict(back=i + 1 - start, steer=(text_line, f'wrong path ({wp})',
                                                                                 v.unit.strip()[:200], fact), info=info))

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
        self.offered = set()   # kept across a cut: a fact once per N (or declined for good: a divisor not prime, I9, --factor-fact)
        self.pending = None   # G11: the N whose fact is handed to the arbiter; added to `offered` only when the cut comes
        self.unestablished = set()   # N counted once as not established
        self.reader_counts = Counter()
        self.tracker = None

    def reset(self, stream):
        super().reset(stream)
        from tools.igc.algorithm_track import Tracker
        self.tracker = Tracker(question=(self.rollout.row or {}).get('question') or '')
        self.rollout.algo_tracker = self.tracker   # not `tracker`: the driver's --candidate-close tracker (CandidateAnswerTracker)
        if getattr(self, 'pending', None) is not None:   # the fact was applied (a cut came): once per N from now on
            self.offered.add(self.pending)
            self.reader_counts['applied: tracker fact'] += 1
            self.pending = None

    def prime(self, text):
        for ln in text.split('\n')[:-1]:
            self.tracker.feed(ln)

    def line(self, stream, start, i, text, new):
        seen = {id(a) for a in self.tracker.active_all()}
        checks = self.tracker.feed(text)
        if not new:
            return None
        c = self.reader_counts
        if self.pending is not None:   # a line ended and no cut came: declined by the arbiter or voided by the driver
            c['offered, not applied: tracker fact'] += 1
            self.pending = None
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
            if not all(_prime(d) for d in a.divisors):
                self.offered.add(a.n)
                # trial division looks for a factor by dividing by primes in increasing order; three divisors of one N that are
                # not all prime are another computation (a fraction reduced, a product taken apart: `2160 = 10 x 216`, `405 / 90`)
                c['declined: a divisor tried is not prime (no search by primes)'] += 1
                continue
            if a.n in getattr(self.rollout, 'factored_nums', ()):
                self.offered.add(a.n)
                c['declined: --factor-fact gave this N'] += 1
                continue
            if getattr(self.rollout.arm, 'two_evaluators', None):
                from tools.igc.second_eval import guard
                if not guard(self.rollout, 'tracker fact', a.fact, None, how='equation'):
                    self.offered.add(a.n)
                    c['declined: two evaluators (I9)'] += 1
                    continue
            self.pending = a.n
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


def line_check(unit, opener=None):
    """--wrong-path check on a false decomposition `N = expression`: the model's own opener (or none) and the expression side
    computed, `$a \\times b = P$`; None when it does not evaluate."""
    from tools.igc.mathexpr import evaluate, spelled
    from tools.igc.question_read import _plain, two_readings
    if unit.count('=') != 1:
        return None
    left, right = (x.strip().strip('$').strip() for x in unit.split('='))
    side = right if re.search(r'[-+*/^]|\\times|\\cdot', right) else left
    try:
        v = None if two_readings(side) else evaluate(_plain(side).replace('^{', '^(').replace('}', ')'))   # R2
    except Exception:   # noqa: BLE001
        v = None
    if v is None:
        return None
    return (opener + ' ' if opener else '') + f'${side} = {spelled(Fraction(v))}$'


def line_fact(unit):
    """C's fact for a false closed equation (the developer, 2026-11-26): the line's two sides with their values, `$L = a$ and $R = b$,
    and $a \\neq b$.` (a side that is a number alone is written once). Never the number that would make the line true. None when a
    side does not evaluate exactly (`q rem r`, a word)."""
    from tools.igc.mathexpr import evaluate, spelled
    from tools.igc.question_read import _plain, two_readings
    if unit.count('=') != 1:
        return None
    left, right = (x.strip().strip('$').strip() for x in unit.split('='))
    vals = []
    for side in (left, right):
        try:
            v = None if two_readings(side) else evaluate(_plain(side).replace('^{', '^(').replace('}', ')'))   # R2
        except Exception:   # noqa: BLE001
            v = None
        if v is None:
            return None
        vals.append(spelled(Fraction(v)))
    if vals[0] == vals[1]:
        return None   # not false as evaluated here: no fact to state
    parts = [f'${s} = {v}$' if re.sub(r'\s+', '', s) != v else f'${v}$' for s, v in zip((left, right), vals)]
    return f'{parts[0]} and {parts[1]}, and ${vals[0]} \\neq {vals[1]}$.'


class CandidateReader(_Lines):
    """--verified-candidate-close (B) and --wrong-path (C) on a stated candidate (the developer's rulings, 2026-11-26).

    At every line end of the thinking the model wrote, candidate_check.stated reads whether the line states a candidate result
    (strict; refusals counted by reason) and candidate_check.check judges it against the question, exactly.
    - B: a candidate that is true and certified the whole answer closes the thinking (a Finding 'close' at the line end; the driver
      cuts after the line and writes the close, and the model answers with its own value). Once an answer.
    - C: a candidate proved false, where software does not know the right value (conditions, an identity; never a fixed
      computation, whose value software steers by its own mechanisms: the developer, 2026-11-26), is stepped back on: `silent` back to the value, its first tokens lowered for one step; `fact` back to
      the line's start and the fact line steered (the condition that fails with both sides' values, or `expr \\neq v`); `sentence` the
      fact and WRONG_PATH_SENTENCE (comparison arms); `check` (the General Style's candidate, the developer 2026-11-26: "as if the
      model itself thought it was wrong") back to the line's start, then the opening of a check in the model's own manner (its last
      opener in this answer, candidate_check.check_opener; none: only the mathematics) and the failing side with the candidate put in,
      `=` its value; the model writes on and draws the conclusion; the same false value asserted again is lowered as `silent`. Never the right value, never a method; at most MAX_ACTS an answer, and never twice on one value.
    Unknown never acts."""
    name = 'candidate_check'
    condition = ('a finished line of the thinking states a candidate result (a box, `the answer is v`, `x = v` for the unknown asked) '
                 'that the exact candidate check judges true and the whole answer (B) or false (C)')

    def __init__(self, rollout, close=False, wrong_path=None):
        from tools.igc import candidate_check
        self.cc = candidate_check
        self.rollout, self.close, self.wrong_path = rollout, close, wrong_path
        self.question = (rollout.row or {}).get('question') or ''
        try:
            self.qr = candidate_check.read_question(self.question)
        except Exception:   # noqa: BLE001 - a question the reader cannot take: every candidate is unknown
            self.qr = candidate_check.QRead(None, why='the question reader raised')
        self.closed, self.acted, self.n_acts = False, set(), 0   # kept across a cut
        # R12 (the review of 2026-11-26): the state above changes only when an act is applied. A finding handed to the arbiter is
        # `offered`; it is committed when the driver's cut comes (reset after a rebuild: the act applied, or, rarely, another
        # mechanism's cut, after which this reader does not offer it again: the safe side); a line that ends with the offer still
        # waiting and no cut means the arbiter declined it or the driver voided it, and the reader may offer it again.
        self.offered = None
        self.silenced = set()   # --wrong-path check: false values lowered after being asserted again
        self.opener = None
        self.reader_counts = Counter()
        self.reader_counts[f'question: {self.qr.kind or "not read"}'] += 1

    def reset(self, stream):
        super().reset(stream)
        self.prev = []
        self.opener = getattr(self, 'opener', None)   # the model's last check opener: kept across a cut (it was written)
        self._commit()

    def _commit(self):
        """The offered act was applied (a cut came): its state changes now."""
        off, self.offered = getattr(self, 'offered', None), None
        if off is None:
            return
        if off['kind'] == 'close':
            self.closed = True
        else:
            self.acted.add(off['key'])
            self.n_acts += 1
            if off.get('silenced'):
                self.silenced.add(off['key'])
        self.reader_counts[f'applied: {off["what"]}'] += 1

    def prime(self, text):
        lines = text.split('\n')[:-1]
        self.prev = [ln for ln in lines if ln.strip()][-2:]
        for ln in lines:
            self.opener = self.cc.check_opener(ln) or self.opener

    def line(self, stream, start, i, text, new):
        before = '\n'.join(self.prev[-2:])
        if text.strip():
            self.prev = (self.prev + [text])[-2:]
        if new:
            self.opener = self.cc.check_opener(text) or self.opener
        if not new or self.qr.kind is None:
            return None
        c = self.reader_counts
        if self.offered is not None:   # a line ended and no cut came: the offer was declined by the arbiter or voided by the driver
            c[f'offered, not applied: {self.offered["what"]}'] += 1
            self.offered = None
        value, why = self.cc.stated(text, self.qr, before)
        if value is None:
            if why not in ('empty', 'no candidate form for this question', 'no binding of the unknown'):
                c[f'declined: {why}'] += 1
            return None
        try:
            v = self.cc.check(self.question, value, self.qr)
        except Exception:   # noqa: BLE001
            c['checker raised'] += 1
            return None
        c[f'candidates {v.status}'] += 1
        info = dict(line=text.strip()[:300], value=value[:200], status=v.status, route=v.route, unique=v.unique,
                    reason=(v.reason or '')[:200])
        if v.status == 'true':
            if not (self.close and v.unique):
                if self.close:
                    c['declined: true, not certified the whole answer'] += 1
                return None
            if self.closed:
                return None
            if not self._two_ok(v, value):
                c['declined: two evaluators (I9)'] += 1
                return None
            ok, why = self.gate('close', value)
            if not ok:
                c['declined: the trust gate (close)'] += 1
                return None
            self.offered = dict(kind='close', what='close')
            c['held: close'] += 1
            return Finding(self.name, i, 'close', dict(back=0, info=dict(info, act='verified candidate close')))
        if v.status != 'false' or not self.wrong_path:
            return None
        if v.route in ('fixed', 'named'):   # 'named': a named operation's value software computed (2026-11-26)
            # software knows the right value of a fixed computation and steers it by its own mechanisms (the question line, the
            # closing line): the line that names a path false is only for where software knows the value is false and not what is
            # right (the developer, 2026-11-26)
            c['declined: software knows the right value (a fixed computation)'] += 1
            return None
        ok, why = self.gate('wrong_path', value)
        if not ok:
            c['declined: the trust gate (wrong path)'] += 1
            return None
        key = re.sub(r'\s+', '', value)
        mode = self.wrong_path
        silence = False
        if key in self.acted:
            if mode == 'check' and key not in self.silenced:
                # the model asserts the false value again after the check: its tokens are lowered, as `silent` does (once)
                silence = True
                mode = 'silent'
            else:
                c['declined: the same false value again after an act'] += 1
                return None
        if self.n_acts >= MAX_ACTS:
            c['declined: the answer\'s acts are at the cap'] += 1
            return None
        fact = self.cc.fact_line(v, value)
        info.update(fact=fact, wrong_path=mode)
        if mode == 'check':
            line = self.cc.check_line(v, value, self.opener)
            if not line:
                c['declined: --wrong-path check, no side holding the unknown to compute'] += 1
                return None
            info.update(opener=self.opener, check=line)
            back, steer = i + 1 - start, (line, 'wrong path (check)', (v.fact or {}).get('condition') or 'candidate', line)
        elif mode == 'silent':
            at = text.rfind(value)
            cut = _boundary(stream, start, i, text, at) if at >= 0 else None
            if cut is None:
                c['declined: no clean token boundary before the value'] += 1
                return None
            k, _ = cut
            back, steer = i + 1 - k, ('', 'wrong path (silent)', (v.fact or {}).get('expr') or 'candidate', value)
        else:
            if not fact:
                c['declined: no fact line'] += 1
                return None
            line = fact + ('\n' + WRONG_PATH_SENTENCE if mode == 'sentence' else '') + '\n'
            back, steer = i + 1 - start, (line, f'wrong path ({mode})', (v.fact or {}).get('expr') or 'candidate', fact)
        self.offered = dict(kind='step back', key=key, silenced=silence, what=f'wrong path ({mode})')
        c[f'held: wrong path ({mode})'] += 1
        return Finding(self.name, i, 'step back', dict(back=back, steer=steer, info=dict(info, act='wrong path')))

    def gate(self, act, value):
        """The trust gate (tools/igc/trust_gate.py, the third review of 2026-11-26) at the point of the act."""
        from tools.igc.trust_gate import act_allowed
        return act_allowed(act, self.question, value)

    def _two_ok(self, v, value):
        """--two-evaluators (I9): a fixed computation's value read again by the second evaluator before the close."""
        if not getattr(self.rollout.arm, 'two_evaluators', None) or v.route != 'fixed':
            return True
        from tools.igc.second_eval import guard
        return guard(self.rollout, 'verified candidate', (v.fact or {}).get('expr') or '', str((v.fact or {}).get('value')))


def readers(rollout, closed=False, track=False, candidate=False, wrong_path=None):
    """The detectors the flags turn on, closed equation first: it reads the tracker's state before the line is fed to it."""
    out = []
    if closed:
        out.append(ClosedEquationReader(rollout))
    if track:
        out.append(TrackerReader(rollout))
    if candidate or wrong_path:
        out.append(CandidateReader(rollout, close=candidate, wrong_path=wrong_path))
    return out


def _decomposition(v):
    """True when a closed equation states a decomposition of N, N written first (sandbox_gate's reading, kept here: sandbox_gate
    imports this module)."""
    if v.form == 'factor pair (quotient)':
        return False
    nums = {n.role: n for n in v.numbers}
    n = nums.get('N')
    return n is not None and all(n.start <= x.start for x in v.numbers)
