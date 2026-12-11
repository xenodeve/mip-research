"""stream_detect.py: detectors fed every token of an answer's stream, and the one rule for two mechanisms on one step (2026-11-25).

Master plan S2, S9, D6 (docs/plans/2026-11-25-math-master-plan.md); audit: docs/plans/2026-11-25-channel-gap-audit.md.

The driver (tir4b's Rollout) reads its loop checks on text, chunk by chunk, and acts by ending the request. Here the same checks are fed
token by token, as the channel's service receives them from the shim, so a finding is known at the token where it holds. A finding can
ask the driver for an action (a loop handled, or a cut back n tokens with a plan steered), since a cut still needs a request today.

Ported, each proven against the driver's own function on stored traces (scripts/pc/stream_parity.py):
- `early_cycle`: tir4b.early_cycle on the thinking since the loop floor, at every line end the model wrote (--early-cycle).
- `repeat_cycle`: the exact-cycle and digit-masked counting parts of external_score.repeating (the bench's repeat check,
  --guard-progress), at every line end and every CHECK_EVERY tokens.
- `line_back`: external_score.line_back (a long line written 16 times), kept as a running count instead of a re-read of the window.
Not ported (they stay in the driver): --shape-cap, --cover-cap.

Read-only: `unified` (D6): UnifiedDetector's exact gate (stage 3) at every `=` in the thinking, counted against the arm's own `=`
reader; its latent stages need signals (router, next, text_lr; the hidden-state probes were cut 2026-11-25) no engine in use exposes, counted as absent.

Call points for readers built elsewhere (a closed equation `N = d x q + r` / `N = a x b`, an algorithm tracker, a repeating decimal):
`LineReader(name, read)` is called at every new line end with the line's text; `TokenReader(name, ids, read)` at every new token in
`ids` (an operator, `\\equiv`, ...) with the text so far. Both are read-only unless built with acts=True; a reader that acts returns
Finding(kind='step back', detail=dict(back=n, steer=(text, kind, expr, value))). Nothing is registered by default.

Stream(lines, think_close, detectors, decode=None).open(tokens, floor=0); .push(token) -> [Finding]; .stats() -> dict
Arbiter().decide(findings, plan) -> [verdict]; .release(plan); .take() -> Action | None
"""
from collections import Counter, namedtuple

from tools.igc import tir4b
from tools.igc.external_score import counting

Finding = namedtuple('Finding', 'detector at kind detail', defaults=(None,))
# kind 'loop': the driver's on_loop at `at` (a loop close, an answer close, a rewind); 'step back': cut to `at` + 1 - back, steer;
# 'close' (--verified-candidate-close): cut to `at` + 1 - back and close the thinking (placed by its own position, as a step back)
Action = namedtuple('Action', 'kind at back steer by tail info', defaults=(0, None, '', (), None))
# info: what the finding read (a step back's line, wrong number, right value, form, basis), copied onto the driver's event

CHECK_EVERY = 16   # repeat_cycle: tokens between two checks inside a line (the engine checks every 16)
WINDOW = 4096 * 8   # the most either test reads back: a period of 4,096 over 8 rounds (counting reads 128 x 64)
LINE_IDS = (198, 271)   # external_score.line_back and counting read the 4B's own ids; see Ids.same_lines


class Detector:
    """One detector of a stream. feed() sees every token; it returns a Finding only on a token that is new (sampled), never on
    context (a request's prompt: the text before, software's puts, a cut's remainder)."""
    name = ''
    acts = True             # False: its findings are counted, never handed to the arbiter
    latch = True            # one finding per window (a loop goes on until something acts); False: a reader of lines, each its own
    phases = ('think', 'answer')
    condition = ''          # the case it is for, in words (a detector is judged inside its own condition)
    needs = ()              # the engine's signals it reads (channel_signals.SIGNALS); without one it is off, `signal not available`
    watch = ()              # token ids whose raw probability it wants with every token (tokprob's watched ids)

    def reset(self, stream):
        pass

    def feed(self, stream, i, new):
        return None


class EarlyCycle(Detector):
    name, phases = 'early_cycle', ('think',)
    condition = 'the thinking since the loop floor ends in one exact cycle of 6 rounds (3 past 512 tokens) over 500 tokens or more'

    def feed(self, stream, i, new):
        if new and stream.tokens[i] in stream.lines and tir4b.early_cycle(stream.tokens[stream.floor:i + 1]):
            return Finding(self.name, i, 'loop')
        return None


def exact_cycle(tokens, longest=4096, rounds=20):
    """The first test of external_score.repeating: the tail is one exact cycle of `rounds` rounds (8 past 512 tokens)."""
    n = len(tokens)
    for period in range(1, longest + 1):
        if n < period * 8:
            break   # every count is 8 or more: no longer period fits either
        count = rounds if period <= 512 else 8
        if n < period * count or tokens[-1] != tokens[-1 - period]:
            continue
        tail = tokens[-period * count:]
        if tail == tail[:period] * count:
            return True
    return False


def masked_counting(tokens, progress=False, longest=128, rounds=64, new_share=7 / 8):
    """external_score.counting with one test added before each slice, true whenever the slices are equal (the last token of the
    tail equals the one a period before it), so the result is the same and most periods cost one comparison."""
    window = tokens[-longest * rounds:]
    masked = [15 if 15 <= t <= 24 else t for t in window]
    n = len(masked)
    for period in range(1, longest + 1):
        if n < period * rounds:
            return False
        if masked[-1] != masked[-1 - period]:
            continue
        tail = masked[-period * rounds:]
        if tail[period:] == tail[:-period]:
            if progress:
                plain = window[-period * rounds:]
                if len({tuple(plain[i:i + period]) for i in range(0, len(plain), period)}) >= new_share * rounds:
                    return False
            return True
    return False


class RepeatCycle(Detector):
    name = 'repeat_cycle'
    condition = ('the window (thinking since the loop floor, or the answer) ends in one exact cycle of 20 rounds (8 past 512), or with '
                 'digits masked in one cycle of 64 rounds (period <= 128), a cycle whose rounds are 7/8 new let go under --guard-progress')

    def __init__(self, progress=False, every=CHECK_EVERY):
        self.progress, self.every = progress, every

    def feed(self, stream, i, new):
        if not new or not (stream.tokens[i] in stream.lines or stream.new_count % self.every == 0):
            return None
        window = stream.tokens[max(stream.floor, i + 1 - WINDOW):i + 1]
        if exact_cycle(window) or masked_counting(window, self.progress):
            return Finding(self.name, i, 'loop')
        return None


class LineBack(Detector):
    """external_score.line_back over the window, as a running count: a line (the tokens between two line ids, the window's start
    counting as one) of 12 tokens or more written 16 times. The counts only grow inside one window, so the first line end where the
    driver's line_back turns true is the one where the count reaches 16."""
    name = 'line_back'
    condition = 'a line of 12 tokens or more comes back 16 times in the window'

    def __init__(self, shortest=12, rounds=16):
        self.shortest, self.rounds = shortest, rounds

    def reset(self, stream):
        self.seen, self.line_at = Counter(), stream.floor

    def feed(self, stream, i, new):
        if stream.tokens[i] not in LINE_IDS:
            return None
        line = stream.tokens[self.line_at:i]
        self.line_at = i + 1
        if len(line) < self.shortest:
            return None
        key = tuple(line)
        self.seen[key] += 1
        if new and self.seen[key] >= self.rounds:
            return Finding(self.name, i, 'loop')
        return None


class LineReader(Detector):
    """The call point at a line end: read(text_of_the_line, stream, i) -> Finding | None. For readers built elsewhere (D8 a closed
    equation, S6 an algorithm tracker, I2 a repeating decimal); read-only unless acts=True."""
    phases = ('think',)

    def __init__(self, name, read, acts=False, condition=''):
        self.name, self.read, self.acts, self.condition = name, read, acts, condition

    def reset(self, stream):
        self.line_at = stream.floor

    def feed(self, stream, i, new):
        if stream.tokens[i] not in stream.lines:
            return None
        start, self.line_at = self.line_at, i + 1
        if not new or stream.decode is None:
            return None
        return self.read(stream.decode(stream.tokens[start:i]), stream, i)


class TokenReader(Detector):
    """The call point at a token of `ids` (an operator, `\\equiv`, an arrow): read(text_so_far, stream, i) -> Finding | None.
    The text is the last `tail` tokens decoded, not the whole answer."""
    phases = ('think',)

    def __init__(self, name, ids, read, acts=False, condition='', tail=512):
        self.name, self.ids, self.read, self.acts, self.condition, self.tail = name, set(ids), read, acts, condition, tail

    def feed(self, stream, i, new):
        if not new or stream.tokens[i] not in self.ids or stream.decode is None:
            return None
        return self.read(stream.decode(stream.tokens[max(0, i + 1 - self.tail):i + 1]), stream, i)


class UnifiedWatch(Detector):
    """D6: UnifiedDetector, read-only. At every `=` the model wrote in the thinking: its stage-3 exact gate (can_intervene_exact)
    against the arm's own `=` reader (inline_found with the arm's style). Its latent stages are counted as absent at every `=`: no
    engine in use hands MIP the router or the next-token distribution (the hidden-state probe signals were cut 2026-11-25)."""
    name, acts, phases = 'unified', False, ('think',)
    condition = 'a `=` the model wrote in the thinking (stage 3); a latent signal at any token (stages 1-2, none available)'
    SIGNALS = ('router', 'next', 'text_lr')

    def __init__(self, equals, mathbackend=True, style='general', tail=512):
        from tools.igc.unified_detect import UnifiedDetector
        self.equals, self.mathbackend, self.style, self.tail = set(equals), mathbackend, style, tail
        self.ud = UnifiedDetector()
        self.counts = Counter()

    def feed(self, stream, i, new):
        if not new or stream.tokens[i] not in self.equals or stream.decode is None:
            return None
        text = stream.decode(stream.tokens[max(stream.floor, i + 1 - self.tail):i + 1])
        before = text[:text.rstrip().rfind('=')]
        self.counts['equals'] += 1
        for s in self.SIGNALS:
            self.counts[f'signal absent: {s}'] += 1
        try:
            gate = self.ud.can_intervene_exact(before)
        except Exception:  # noqa: BLE001 - a reader that raises reads nothing; counted, never acted on
            gate, self.counts['gate raised'] = None, self.counts['gate raised'] + 1
        try:
            own = tir4b.inline_found(before, whole=False, use_mathbackend=self.mathbackend, style=self.style)
        except Exception:  # noqa: BLE001
            own, self.counts['reader raised'] = None, self.counts['reader raised'] + 1
        if gate is not None and own is not None:
            self.counts['both read'] += 1
        elif gate is not None:
            self.counts['gate only'] += 1
        elif own is not None:
            self.counts['reader only'] += 1
        else:
            self.counts['neither'] += 1
        return None


class Stream:
    """One answer's tokens as the service sees them: a request opens with the answer so far (context), then each sampled token is
    pushed (new). A request whose text does not extend what was fed (the driver cut or closed) rebuilds the detectors' state from the
    window's start. The window is the thinking from `floor` (the Rollout's loop_floor), or the answer after the last `</think>`.
    anchored (--turn-anchor, PY4f-tc): the answer's window starts where the Rollout's phase last became `answer` (its answer_anchor(),
    handed at open): a `</think>` met while this request opened in the answer is the model's text and moves nothing."""

    def __init__(self, lines, think_close, detectors, decode=None, anchored=False):
        self.lines, self.think_close, self.detectors, self.decode = set(lines), think_close, list(detectors), decode
        self.anchored, self.hold = anchored, False   # hold: a `</think>` in the answer is text (anchored only)
        self.tokens, self.floor, self.phase, self.new_count = [], 0, 'think', 0
        self.held, self.fires, self.latched = Counter(), Counter(), set()
        self.rebuilds = 0
        self.signals, self.sig, self.off = None, None, {}   # None: no engine signals named (every detector that needs one is off)
        self._reset()

    def set_signals(self, names):
        """The signals the engine gives this answer (the shim's `sig`): a detector whose `needs` are not all here is skipped."""
        self.signals = set(names or ())

    def _reset(self):
        self.latched = set()
        for d in self.detectors:
            d.reset(self)

    def open(self, tokens, floor=0, anchor=None):
        """A request starts after `tokens` (the answer so far); `floor`: where the thinking's loop checks read from. `anchor`
        (anchored only): the Rollout's answer_anchor() when it is in the answer phase, else None."""
        if not self.anchored:
            anchor = None
        n = len(self.tokens)
        if len(tokens) >= n and tokens[:n] == self.tokens and (self.phase != 'think' or floor == self.floor):
            if anchor is None:
                self._plain(tokens[n:])
                return
            self.hold = True
            for t in tokens[n:]:
                self._enter(t, False)
            if self.phase == 'answer' and self.floor == anchor:
                return
        self.rebuilds += 1
        self.tokens, self.floor, self.phase, self.hold = [], floor, 'think', False
        self._reset()
        if anchor is None or not 0 <= anchor <= len(tokens):
            self._plain(tokens)
            return
        for t in tokens[:anchor]:   # up to the turn's `</think>`: the window opens there as before
            self._enter(t, False)
        if self.phase != 'answer' or self.floor != anchor:
            self.phase, self.floor = 'answer', anchor
            self._reset()
        self.hold = True
        for t in tokens[anchor:]:
            self._enter(t, False)

    def _plain(self, tokens):
        """Context fed with no anchor handed (the driver is not in the answer, or not anchored): every `</think>` opens the window, as
        before; a `</think>` pushed after this opens the turn (anchored: the later ones in it are the model's text)."""
        anchored, self.anchored, self.hold = self.anchored, False, False
        try:
            for t in tokens:
                self._enter(t, False)
        finally:
            self.anchored, self.hold = anchored, False

    def push(self, token, sig=None):
        """A sampled token; `sig`: its signals ({'tokprob': ..., 'router': ...}, channel_signals.token_signal), read by a detector
        as stream.sig while it is fed this token."""
        self.sig = sig
        try:
            return self._enter(token, True)
        finally:
            self.sig = None

    def _enter(self, t, new):
        i = len(self.tokens)
        self.tokens.append(t)
        if t == self.think_close and not (self.hold and self.phase == 'answer'):
            self.phase, self.floor = 'answer', i + 1
            self.hold = self.anchored   # the turn's start: a later `</think>` in this answer is the model's text
            self._reset()
            return []
        if self.phase == 'think' and i < self.floor:
            return []   # before the loop floor: not in the window
        self.new_count += new
        found = []
        for d in self.detectors:
            if self.phase not in d.phases:
                continue
            if d.needs and not set(d.needs) <= (self.signals or set()):
                self.off[d.name] = 'signal not available: ' + ', '.join(sorted(set(d.needs) - (self.signals or set())))
                continue
            f = d.feed(self, i, new)
            if f is None:
                continue
            self.fires[d.name] += 1
            if d.latch and d.name in self.latched:
                continue   # one finding per detector per window: a loop goes on until something acts
            self.latched.add(d.name)
            self.held[d.name] += 1
            if d.acts:
                found.append(f)
        return found

    def stats(self):
        out = dict(held=dict(self.held), fires=dict(self.fires), rebuilds=self.rebuilds)
        if self.off:
            out['off'] = dict(self.off)
        for d in self.detectors:
            if isinstance(d, UnifiedWatch):
                out['unified'] = dict(d.counts)
            elif getattr(d, 'reader_counts', None) is not None:
                out.setdefault('readers', {})[d.name] = dict(d.reader_counts)
        return out


def loop_detectors(arm):
    """The ported loop detectors the arm's own flags turn on in the driver."""
    out = []
    if arm.early_cycle:
        out.append(EarlyCycle())
    out.append(RepeatCycle(progress=arm.guard_progress))   # the bench's repeat check runs in every arm (on_loop's last branch)
    out.append(LineBack())
    return out


# ---- S9: the one rule for two mechanisms on one step ------------------------------------------------------------------------------
ORDER = ('early_cycle', 'repeat_cycle', 'line_back')   # the loop detectors among themselves; across kinds _act_rank orders (2026-11-26)

def _act_rank(f):
    """The order of acts at one step (the developer's ruling, 2026-11-26): the write of a verified value (a close), the step back on a
    path proved false (--wrong-path), a steered value (a step back that steers a number or a fact), a loop close; within a rank, ORDER
    (the loop detectors) and then the detector's name."""
    if f.kind == 'close':
        return 0
    steer = (f.detail or {}).get('steer') or ()
    if f.kind == 'step back' and len(steer) > 1 and str(steer[1]).startswith('wrong path'):
        return 1
    if f.kind == 'step back':
        return 2
    return 3


PlanState = namedtuple('PlanState', 'kind start', defaults=(None,))
# kind: 'none'; 'soft' (a soft plan still before its value's first character: nothing steered yet); 'hard' (a value being steered,
# or a soft plan whose value began); 'queued' (a plan the driver handed the channel, steered at the next request's first sample)


def plan_state(answer, rollout):
    """The PlanState of one answer in the service: its _Answer (mip_channel) and its Rollout."""
    plan = getattr(answer, 'plan', None)
    if plan is not None:
        soft = answer.node in plan.soft
        return PlanState('soft' if soft else 'hard', answer.at)
    if getattr(rollout, 'steer_queue', None):
        return PlanState('queued')
    return PlanState('none')


class Arbiter:
    """S9, the conflict rule, in one place. Never two actions on one step:

    1. A read-only detector never acts (declined 'read-only').
    2. Several acting findings at one step: one action, by ORDER (then by name); the others are declined 'merged'.
    3. An action already waiting for the driver: a new finding is declined 'pending' (one action a request).
    4. A hard plan (a value being steered, its first character written): a loop's action is deferred to the plan's end, so a cut
       never lands inside a value. release() hands it on at the end, placed there.
    5. A queued plan (a quote, a fact, a fence waiting for the next request): deferred the same way, until it has been steered.
    4b. A step back (a reader's cut to a position of its own, --closed-equation, --algorithm-track, --wrong-path) or a reader's close
       (--verified-candidate-close, placed at its own line's end) with a hard or a queued plan: declined, never deferred: moved to
       the plan's end its cut would land elsewhere, and its plan would be steered after the queued one, at the wrong place. The
       reader offers it again at a later line (stream_readers.CandidateReader: its state changes only when an act is applied; the
       review of 2026-11-26, R12).
    6. A soft plan not yet begun (nothing steered): the action goes on; the cut removes the plan's place and the service drops the
       plan at the next request (mip_channel._resume), counted dropped, as any value whose place a cut removed.
    7. No plan: the action goes on.
    In the answer there is no plan (the thinking only): rules 1-3 alone.

    Verdicts: (detector, 'acted' | 'deferred' | 'declined', reason)."""

    def __init__(self):
        self.pending, self.deferred = None, None
        self.counts = Counter()

    def _count(self, name, verdict, reason=''):
        self.counts[(name, verdict, reason)] += 1
        return name, verdict, reason

    def decide(self, findings, plan=PlanState('none'), tail=()):
        verdicts = []
        acting = []
        for f in findings:
            if f.detail is not None and f.detail.get('read_only'):
                verdicts.append(self._count(f.detector, 'declined', 'read-only'))
            else:
                acting.append(f)
        if not acting:
            return verdicts
        rank = {n: k for k, n in enumerate(ORDER)}
        acting.sort(key=lambda f: (_act_rank(f), rank.get(f.detector, len(ORDER)), f.detector))
        first, rest = acting[0], acting[1:]
        for f in rest:
            verdicts.append(self._count(f.detector, 'declined', f'merged into {first.detector}'))
        if self.pending is not None or self.deferred is not None:
            verdicts.append(self._count(first.detector, 'declined', 'pending'))
            return verdicts
        detail = first.detail or {}
        act = Action(first.kind, first.at, detail.get('back', 0), detail.get('steer'), first.detector, tuple(tail), detail.get('info'))
        if first.kind in ('step back', 'close') and plan.kind in ('hard', 'queued'):
            # a step back is placed by its own position: moved to a plan's end it would cut elsewhere, and its cut would remove the
            # value being steered (or its queued plan would be steered after the queued one, at the wrong place): declined
            verdicts.append(self._count(first.detector, 'declined', f'a step back across a {plan.kind} plan'))
            return verdicts
        if plan.kind in ('hard', 'queued'):
            self.deferred = act
            verdicts.append(self._count(first.detector, 'deferred', f'a {plan.kind} plan'))
        else:
            self.pending = act
            verdicts.append(self._count(first.detector, 'acted', 'soft plan yields' if plan.kind == 'soft' else ''))
        return verdicts

    def release(self, plan, at, tail=()):
        """The plan that held a deferred action ended (or the queued plan was steered): the action goes on at `at` (the last token
        of the plan's text). True when one was released."""
        if self.deferred is None or plan.kind in ('hard', 'queued'):
            return False
        self.pending, self.deferred = self.deferred._replace(at=at, tail=tuple(tail)), None
        self.counts[(self.pending.by, 'released', '')] += 1
        return True

    def take(self):
        act, self.pending = self.pending, None
        return act

    def stats(self):
        return {f'{n}: {v}' + (f' ({r})' if r else ''): c for (n, v, r), c in sorted(self.counts.items())}
