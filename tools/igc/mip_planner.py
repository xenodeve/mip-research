"""mip_planner.py: what MIP steers on the token channel, by the Rollout's own rules (token channel design, 2026-11-12).

Only values MIP computes; in the thinking, and in the final answer when the arm is not --think-only (the developer, 2026-11-15). After `=`: the inline value (Rollout.put_value, today's rules). After `\\approx` or `≈`:
the value to 10 significant digits (Rollout.approx_put_value). At the start of the thinking, when the question is one fixed computation in
symbols: the line `<expression> = <value>` (the developer, 2026-11-12: "there is no reason for the model to reason it out itself when
software already can"); the thinking is not closed. A plan carries a ValueDag: the sampler allows only the tokens that can still spell the
text, so the model writes it in its own tokenization. `after_ban`: the token ids banned for one step after the value (today's
--no-digit-join: no digit or slash glued onto software's value; no scale word after an approximation).

Two kinds of steering (the developer, 2026-11-15): a plan's `mode` is "force" (the values: the shim raises the model's own candidates that
spell it, and inserts and forces it when none does) or "raise" (only among the model's candidates, else nothing). Under
--steer-close, after the fixed-question line, every line end in the thinking offers `</think>` as a raise ("the answer is already
right"). A put is never planned inside a box (tir4b._in_box), and nothing is steered after `</think>` (the developer, 2026-11-29:
the rulings of 2026-11-25/26 stand; --steer-box and values steered in the final answer are withdrawn). Two bans may act after it,
neither a plan of this planner: SY5's ban of a structure that cannot parse (modules plan ruling 14) and PY4e's ban of a value proven
false (ruling 15, `--code-ban`: the request's logit bias, tir4b.Rollout.code_ban_step, code_check.CodeBan); neither forces or inserts.

Added 2026-11-25, each behind its own flag (off: the planner's output is byte-identical to before):
- --repetend (I2): where the `=` reader puts a cut decimal of `p/q` and the expansion's period is within repeating_decimal's bound, the
  plan's DAG also spells the repeating notations (`0.1\\overline{6}`, `0.1(6)`, `0.1\\dot{6}`, `0.1666...`), all the same value;
- --algorithm-track (S6, L5): at an operator inside a step of Euclid's algorithm or a long division the tracker recognised
  (`N = d \\times`, `N = d \\times q +`, `N / d = q rem`), the next number of the step, as a soft plan (a number there is software's
  value, a word is the model's own); the tracker is fed line by line in the service (stream_readers.TrackerReader);
- --steer-needed (S1, S3): on_dist; see there.

Planner(rollout, pieces).on_trigger(text, phase) -> Plan | None;  Planner.at_start(question) -> Plan | None
"""
import re
from collections import namedtuple
from fractions import Fraction

from tools.igc.token_trie import ValueDag

Plan = namedtuple('Plan', 'text dag kind after_ban expr value soft bias dag_bias back alts free mode step_ban ask_next',
                  defaults=((), (), 0.0, 0, (), False, 'force', (), False))
# step_ban, ask_next (--syntax-soft, SY5, 2026-12-02; a protocol addition the shim declares with the cap `block`): step_ban, the ids banned
# at this plan's one step (dag None); ask_next, the shim asks again at the next sample, so a block is read at every token. Sent only
# when set: the wire of every other plan is unchanged.
# mode (the developer, 2026-11-15): "force" (the shim raises the model's candidates that spell the value, else inserts and forces it)
# or "raise" (only among the model's own candidates, else nothing). Passed by keyword.
# alts: every spelling the DAG writes (build_many), `text` among them; empty: `text` alone. free: --steer-needed left the plan's first
# step to the model (node 0 made soft): set by on_dist, read by the service to keep one event for the plan.
# soft: the DAG nodes (character offsets) still before the value's first non-space character. At those steps the sampler bans only
# the tokens that start another number (the shim's number_start); any other token ends the plan unsteered (declined). Empty: hard. Used where a relation may be followed by a word (tools/igc/relation_put.py) and where the echo guard leaves an `=` to the
# model (--suppress-wrong): a number written there is software's value, a word is the model's own.
# bias (S4): per step from the plan's first sample, a dict token id -> logit added (finite); `dag` may be None for a bias alone.
# dag_bias (S4): > 0 makes the DAG soft: its allowed tokens get + dag_bias, nothing is banned, and a token off the DAG ends the plan
# (declined). back (S5): tokens to roll back before the plan; no shim built today can (the patch README), so the service refuses it.
# A plan that needs what the shim did not declare in `open`'s `caps` is refused, never sent half-applied (mip_channel.py).



def fixed_line(question):
    """The fixed-question line's computation: (expression, value as spelled) when the question is one fixed computation in symbols with a
    rational value (question_read.read_exact), else None. at_start's question line and --closing-line (I6) both read it here."""
    if not question:
        return None
    from tools.igc.question_read import read_exact
    from tools.igc.mathexpr import spelled
    got = read_exact(question)
    if got is None or not isinstance(got[1], Fraction):
        return None
    return got[0], spelled(got[1])


def closing_line(question):
    """--closing-line (I6): (expression, value as spelled, None) for the line steered before a loop close, or (None, None, why) when
    there is none. The value is fixed_line's; it is refused when the question holds no fixed computation with a rational value (the
    evaluator refused, or the value is a surd), or when the same expression read by the second reader (exactexpr) gives another value:
    a put must be true under every reading of the `=`."""
    got = fixed_line(question)
    if got is None:
        return None, None, 'no fixed computation'
    from tools.igc.question_read import read_exact
    from tools.igc.exactexpr import NotExact, evaluate as exact
    value = read_exact(question)[1]
    try:
        other = exact(got[0])
    except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError, KeyError, IndexError, TypeError):
        other = None   # the second reader does not read this notation (`|a - b|`): the first reader's own refusals stand
    if other is not None and other.rational() != value:
        return None, None, 'two readings disagree'
    return got[0], got[1], None



class Planner:
    def __init__(self, rollout, pieces, close_ids=None):
        self.rollout, self.pieces = rollout, pieces
        self.fixed = None          # (expression, Fraction) when the question is one fixed computation (at_start)
        self.close_ids = close_ids or {}   # {'think_close': id}

    def _plan(self, text, kind, ban, expr, value, soft=False):
        dag = ValueDag.build(text, self.pieces)
        if dag is None:
            return None
        nodes = ()
        if soft:   # the value's leading spaces: the model may still write a word there (` ` then `incorrect`), not yet the value
            lead = len(text) - len(text.lstrip(' '))
            nodes = tuple(i for i in range(lead + 1) if dag.edges[i])
            if not nodes:
                return None
        return Plan(text, dag, kind, sorted(ban), expr, value, nodes)

    def _two_ok(self, mechanism, expr, value, how='value'):
        """--two-evaluators (I9): True when the value may be steered (off: True, nothing read). tools/igc/second_eval.guard."""
        if not getattr(self.rollout.arm, 'two_evaluators', None):
            return True
        from tools.igc.second_eval import guard
        return guard(self.rollout, mechanism, expr, value, how)

    def _join_ban(self, value):
        r, ids = self.rollout, self.rollout.ids
        if r.arm.no_digit_join and r.arm.inline_plain and value[-1:].isdigit():
            return set(ids.digit_start) | set(ids.slash_start)
        return set()

    def on_trigger(self, text, phase):
        r, ids = self.rollout, self.rollout.ids
        # the channel steers in the thinking only (the developer, 2026-11-29: the rulings of 2026-11-25/26 stand over the 2026-11-15
        # widening to the final answer; software writing the final answer is --system-route's, not a steered value)
        if phase != 'think':
            return None
        if '</think>' in text:
            # TL5 alone acts in a thinking the template reopened after a tool's turn (advisor, 2026-12-02, after TL3: the rule bars the
            # final answer, not a thinking; tool_steer.place_at); every other mechanism stays in the first thinking
            if not (getattr(r.arm, 'tool_trust', False) and getattr(r, 'tools', None) is not None):
                return None
            from tools.igc.tool_steer import _reopen_mark, in_thinking
            if not in_thinking(text):
                return None
            from tools.igc.tir4b import _in_box
            if _in_box(text[text.rfind(_reopen_mark()):]):   # the section's own box only
                return None
            return self._tool_result(text)
        if getattr(r.arm, 'code_raise', False) or getattr(r.arm, 'code_repeat', False):   # PY4 (b) V2 / V3: the call's output slot
            plan = self._code_slot(text)
            if plan is not None:
                return plan
        if getattr(r.arm, 'call_skeleton', False):   # TL6 = SY2: the fixed parts of a call opened in the thinking
            plan = self._skeleton(text)
            if plan is not None:
                return plan
        if getattr(r.arm, 'syntax_soft', False):   # SY5: a block open in the thinking is read at every token
            plan = self.block_ask()
            if plan is not None:
                return plan
        from tools.igc.tir4b import _in_box
        if _in_box(text):   # a box is the model's: no put inside it
            return None
        if getattr(r.arm, 'tool_trust', False) and getattr(r, 'tools', None) is not None:
            # --tool-trust (TL5): a tool's exact result where the thinking restates its quantity; first, so a restated `calc` expression
            # gets the tool's own result rather than the `=` reader's (the same value when both read it: the result is exact)
            plan = self._tool_result(text)
            if plan is not None:
                return plan
        if r.arm.steer_close and self.fixed is not None and text.endswith('\n') \
                and self.close_ids.get('think_close') is not None:
            from tools.igc.token_trie import ValueDag
            dag = ValueDag([{self.close_ids['think_close']: 1}], 1)
            return Plan('</think>', dag, 'close offer', [], self.fixed[0], str(self.fixed[1]), mode='raise')
        bare = text.rstrip()
        if getattr(r.arm, 'algorithm_track', False):
            plan = self._tracker_value(text)
            if plan is not None:
                return plan
        if bare.endswith('=') and r.arm.inline_calc:
            skips = r.echo_skips
            got = r.put_value(text)
            if got is None:
                if r.arm.suppress_wrong and r.echo_skips > skips:
                    return self._soft_echo(text)
                return None
            expr, value, put, whole = got
            ban = set()
            if r.arm.no_digit_join and r.arm.inline_plain and not whole and value[-1:].isdigit():
                ban = set(ids.digit_start) | set(ids.slash_start)
            plan = self._plan(put, 'long value' if r.last_put_long else 'inline value', ban, expr, value)
            if plan is not None and getattr(r.arm, 'repetend', False):
                return self._repetend(text, plan) or plan
            return plan
        if (bare.endswith('\\approx') or bare.endswith('≈')) and r.arm.approx_put:
            got = r.approx_put_value(text)
            if got is None:
                return None
            expr, value, put = got
            ban = set()
            if r.arm.no_digit_join and r.arm.inline_plain:
                ban = set(ids.digit_start) | set(ids.slash_start) | set(ids.approx_hold)
            return self._plan(put, 'approx value', ban, expr, value)
        if r.arm.relation_put:
            from tools.igc.relation_put import equiv_value, word_before
            got = equiv_value(text)
            if got is not None:
                expr, value = got
                if not self._two_ok('relation reader', expr, value):
                    return None
                if r.echoing(re.sub(r'[\s()]', '', expr) + '~equiv'):
                    return None
                return self._plan(f' {value}', 'relation value (equiv)', self._join_ban(value), expr, value, soft=True)
            before = word_before(text)
            if before is not None:
                # the word reads as `=`: the `=` reader's own value and refusals (a long division's `q rem r`, a column's borrow)
                head = before.rstrip().rstrip('$').rstrip()
                got = r.put_value(head + ' =')
                if got is None:
                    return None
                expr, value = got[0], got[1]
                from tools.igc.relation_put import subject_of_word, uneven_quotient
                if not subject_of_word(head, expr):
                    return None   # `the coefficient of $\sqrt{108}$ is`: the sentence is about something else, not this value
                if uneven_quotient(expr) and 'rem' not in value:
                    return None   # `16/5 is 3`: in words an uneven quotient is read as its whole part too; only `q rem r` is true both ways
                return self._plan(f' {value}', 'relation value (word)', self._join_ban(value), expr, value, soft=True)
        return None

    def _soft_echo(self, text):
        """--suppress-wrong: the echo guard left this `=` to the model; a number the model writes here must still be the value the `=`
        reader gives (its General Style form and refusals), not another."""
        from tools.igc.tir4b import inline_found
        r = self.rollout
        before = text[:text.rstrip().rfind('=')]
        got = inline_found(before, whole=False, use_mathbackend=r.arm.mathbackend, custom_ops=r.custom_ops(text),
                           style=r.arm.inline_style)
        if got is None or got[1].endswith('...') or not self._two_ok('suppress wrong', *got):
            return None   # a cut value (`7.0466...`) is the model's to continue; soft steering of its digits is the `=` put's work
        expr, value = got
        return self._plan(f' {value}', 'suppress wrong', self._join_ban(value), expr, value, soft=True)

    def at_start(self, question):
        """The lines steered at the start of the thinking: with --write-convention think, the model's own sentence of its writing
        convention (first; it carries no value); the fixed-question line (the question is one computation) and, with --letter-count,
        the letter counts of a string the question writes out. One plan; its kind names the lines in it."""
        if not question:
            return None
        lines, kinds, exprs, values = [], [], [], []
        if getattr(self.rollout.arm, 'write_convention', None) == 'think':   # --write-convention: first, and no value of its own
            from tools.igc.tir4b import WRITE_CONVENTION_THINK
            lines.append(WRITE_CONVENTION_THINK)
            kinds.append('write convention')
        if getattr(self.rollout.arm, 'first_person_python', None) == 'start':   # PY6b Mode A: first-person Python open at start (capped)
            from tools.igc.sandbox_gate import FIRST_PERSON_FENCE, FIRST_PERSON_MAX_OPENS
            if getattr(self, '_fpp_opened', 0) < FIRST_PERSON_MAX_OPENS:
                self._fpp_opened = getattr(self, '_fpp_opened', 0) + 1
                lines.append(FIRST_PERSON_FENCE)
                kinds.append('first person python')
        from tools.igc.question_read import read_exact
        got = fixed_line(question) if self.rollout.arm.question_line else None
        if got is not None and self._two_ok('question line', *got):
            exact = read_exact(question)
            self.fixed = (got[0], exact[1]) if exact is not None else None   # --steer-close: the exact value
            expr, value = got
            lines.append(f'{expr} = {value}\n')
            kinds.append('question line')
            exprs.append(expr)
            values.append(value)
        if self.rollout.arm.letter_count:
            from tools.igc.letters import letter_case, letter_line
            got = letter_case(question)
            if got is not None:
                line = letter_line(*got)
                lines.append(line + '\n')
                kinds.append('letter count')
                exprs.append(got[0])
                values.append(line)
        if not lines:
            return None
        return self._plan(''.join(lines), ' + '.join(kinds), set(), ' | '.join(exprs), ' | '.join(values))

    # ---- --call-skeleton (TL6 = SY2) and --syntax-soft (SY5), 2026-12-02 ---------------------------------------------------------
    def skeleton_spec(self):
        """The CallSpec of this answer's row (its tools' schemas, the template's call grammar), or None."""
        if not hasattr(self, '_spec'):
            from tools.igc.syntax_guard import call_spec
            self._spec = call_spec(self.rollout.tok, (self.rollout.row or {}).get('tools'))
        return self._spec

    def _skeleton(self, text):
        spec = self.skeleton_spec()
        if spec is None:
            return None
        g = spec.g
        at = text.rfind(g.open_mark)
        if at < 0 or text.rfind(g.close_mark) > at:
            return None
        from tools.igc import call_skeleton
        counts = self.rollout.skeleton_counts
        got = call_skeleton.due(text[at + len(g.open_mark):], spec)
        if got is None:
            key = ('off-template', at)
            if key not in self._seen():
                self._seen().add(key)
                counts['off-template'] = counts.get('off-template', 0) + 1
            return None
        if not got:
            return None
        plan = call_skeleton.build_plan(got, self.pieces, spec.close_id, g.close_mark)
        if plan is None:
            counts['unspellable'] = counts.get('unspellable', 0) + 1
            return None
        counts['plans'] = counts.get('plans', 0) + 1
        return plan

    def _seen(self):
        if not hasattr(self, '_seen_set'):
            self._seen_set = set()
        return self._seen_set

    def block_ask(self, last=None):
        """--syntax-soft: a plan that reads the open block at the next step (dag None, ask_next), or None. `last`: the token the ask
        follows; a call-skeleton trigger inside a call goes the slow way (the skeleton comes first there)."""
        r = self.rollout
        reader = getattr(r, 'syntax_live', None)
        if reader is None or not getattr(r.arm, 'syntax_soft', False):
            return None
        b = reader.reader.soft_block()
        if b is None or not reader.acts_on(b):
            return None
        if last is not None and getattr(r.arm, 'call_skeleton', False) and b.kind == 'call' and last in reader.skeleton_triggers:
            return None
        return Plan('', None, 'syntax step', [], b.kind, '', ask_next=True)

    def _soft_dist(self, plan, top):
        """SY5 at the step: ban the model's candidates that break the block, if any of them fits; none fits: declined, the chain ends."""
        reader = getattr(self.rollout, 'syntax_live', None)
        if reader is None:
            return None
        return reader.decide(plan, top)

    @property
    def steer_needed(self):
        return bool(getattr(self.rollout.arm, 'steer_needed', False))

    def on_dist(self, plan, top):
        """S1: the plan for an ask, seen again with the model's top tokens at the step it acts on ([(id, p)], highest first, softmax
        over the raw logits). Returns the plan to send, another plan, or None to steer nothing. Without --steer-needed: the plan
        unchanged.

        --steer-needed (S3, I8): record-only measurement. When the model's most probable token is already one the value plan allows first,
        the plan is still applied unchanged (a forced token and the same token sampled by the model leave identical context, whereas at
        T = 0.6 leaving step 0 free risks sampling a wrong digit whenever p < 1). Setting `free=True` tells the service to record
        `needed: False` on the event while keeping `soft` untouched. Only value plans: a line software writes (the question line, a quote,
        a fact) is no value the model was about to write; a boost (dag_bias) never binds anyway."""
        if plan is not None and plan.kind == 'syntax step':
            return self._soft_dist(plan, top)
        if not self.steer_needed or plan is None or plan.dag is None or not top or plan.dag_bias:
            return plan
        if not any(k in plan.kind for k in VALUE_KINDS):
            return plan
        if top[0][0] in plan.dag.allowed(0):
            return plan._replace(free=True)
        return plan

    def pending(self):
        """A plan the driver handed the channel (a question quote), steered at the next request's first sample, or None."""
        got = self.rollout.take_pending()
        if got is None:
            return None
        text, kind, expr, value = got
        if kind == 'wrong path (silent)':
            return self._ban_first(value, kind, expr)
        from tools.igc.code_check import RAISE_KIND
        if kind == RAISE_KIND:   # V2 on a fork cut at the slot (fork_probe, kind code): the box value raised at the first sample
            plan = self._plan(text, kind, set(), expr, value)
            return plan._replace(mode='raise') if plan is not None else None
        if kind == 'fence bias':
            return self._fence_bias(float(value), expr)
        if kind == 'call open':
            # SE3's arm (b), a labelled comparison arm (ruling 12): the call's opening token alone, `expr` the mode ('raise': only among
            # the model's own candidates, the bias arm; 'force': raised, else inserted), `value` its token id: one id, so the plan never
            # spells the mark from ordinary pieces (`<`, `tool`, ...), which would be text, not the call
            return Plan(text, ValueDag([{int(value): 1}], 1), kind, [], expr, value, mode=expr)
        if kind == 'tool bias':
            return self._tool_bias(float(value), expr)
        if kind == 'tool open':
            return self._tool_open(text, expr)
        # --closed-equation: a value steered where a wrong number was cut back is a value like any `=` put: no digit glued onto it
        ban = self._join_ban(value) if kind == 'closed equation' else set()
        if kind == 'factor fact' and not self._two_ok('factor fact', value, None, how='equation'):
            return None   # the closed equation and the tracker's fact are checked where they are found (stream_readers)
        return self._plan(text, kind, ban, expr, value)

    # ---- MIP-Tools (2026-12-02; tools/igc/tool_steer.py) ----------------------------------------------------------------------------
    def _tool_result(self, text):
        """TL5: the result of a logged call whose quantity the last line restates before `=` or a value word, as a soft value plan."""
        from tools.igc.tool_steer import RESULT_KIND, result_at
        r = self.rollout
        from collections import Counter
        counts = Counter()
        got = result_at(text, r.tools, (r.row or {}).get('question'), list(r.tool_log), counts=counts)
        for k, v in counts.items():
            for _ in range(v):
                r.count('tool trust', k)
        if got is None:
            return None
        key, value = got
        plan = self._plan(f' {value}', RESULT_KIND, self._join_ban(value), key, value, soft=True)
        if plan is None:
            r.count('tool trust', 'declined: the channel cannot spell the value')
        return plan

    def _tool_open(self, text, expr):
        """TL4 force: the call's opening token alone, as one token (a DAG of that id, so no spelling of the mark in other pieces)."""
        t = getattr(self.rollout, 'tool_open_id', None)
        if t is None or self.pieces[t] != text:
            return None
        return Plan(text, ValueDag([{t: 1}], 1), 'tool open', (), expr, text, ())

    def _tool_bias(self, b, expr):
        """TL4 bias: +b on the call's opening token for one step (b = ln(p_top / p_open) at that step: tool_steer.bias_size)."""
        t = getattr(self.rollout, 'tool_open_id', None)
        if t is None or not b > 0:
            return None
        return Plan('', None, 'tool bias', (), expr, f'{b:.6f}', (), [{t: b}])

    # ---- --wrong-path silent and --sandbox-open bias (the developer, 2026-11-26): a bias alone, one step ------------------------------
    def _first_tokens(self, value):
        """The tokens that can begin any spelling of `value`, with or without the space before it (C's `silent`, V3)."""
        firsts = set()
        for spelling in (value, ' ' + value):
            dag = ValueDag.build(spelling, self.pieces)
            if dag is not None:
                firsts |= set(dag.allowed(0))
        return firsts

    def _ban_first(self, value, kind, expr):
        """C's `silent`: at the place the false value began, the tokens that can begin any spelling of it (with or without the space
        before it) are lowered for one step (WRONG_BAN), so the model takes its own next choice there. A bias alone, no DAG."""
        firsts = self._first_tokens(value)
        if not firsts:
            return None
        return Plan('', None, kind, (), expr, value, (), [{t: WRONG_BAN for t in sorted(firsts)}])

    # ---- PY4 (b)'s variants V2 --code-raise and V3 --code-repeat (ruling 13, developer 2026-12-03; tools/igc/code_check.py) ----------
    def _code_slot(self, text):
        """The line being written opens the output slot of the question's call (code_check.CodeCheck.slot_at, the reader the service's
        stream keeps on the rollout): V2, the box value raised among the model's own candidates (mode raise, never inserted); V3, once
        a value was proved false in this answer, the box value steered as --suppress-wrong steers its value (a soft plan: the value's
        leading nodes soft, `_plan(soft=True)` as `_soft_echo`) with the first tokens of every value proved false lowered for that
        step (`_first_tokens`, WRONG_BAN, as C's `silent`) where the box value does not need them. Both are values steered (the box
        value), in the thinking only; the box value is checked again against its record first (code_check.steer_ok)."""
        r = self.rollout
        reader = getattr(r, 'code_reader', None)
        if reader is None:
            return None
        suppress = bool(getattr(r.arm, 'code_repeat', False) and reader.wrong)
        if not (getattr(r.arm, 'code_raise', False) or suppress):
            return None
        sep, form = reader.slot_at(text[text.rfind('\n') + 1:])
        if sep is None:
            return None
        from tools.igc.code_check import RAISE_KIND, SUPPRESS_KIND, steer_ok
        box = reader.record.get('value_repr')
        if not steer_ok(reader.record, box):
            r.count('code slot', "declined: the value is not the box record's")
            return None
        expr = f'f({reader.prog[1]})'[:200]
        plan = self._plan(sep + box, SUPPRESS_KIND if suppress else RAISE_KIND, set(), expr, box, soft=suppress)
        if plan is None:
            r.count('code slot', 'declined: the channel cannot spell the box value')
            return None
        r.count('code slot', f'held: {form}')
        if not suppress:
            return plan._replace(mode='raise')
        low = set()
        for w in sorted(reader.steered) + [repr(v) for v in reader.wrong]:
            low |= self._first_tokens(w)
        low -= set(plan.dag.allowed(0)) | self._first_tokens(box)   # never a token the box value needs there, spaced or not
        r.count('code slot', 'V3 lowered: the first tokens of a value proved false' if low else
                'V3 nothing to lower: every first token of a value proved false begins the box value too')
        return plan._replace(bias=[{t: WRONG_BAN for t in sorted(low)}] if low else ())

    def _fence_bias(self, b, expr):
        """A's `bias`: at the line start after a point where the Sandbox gate reads that a block would pay, the tokens that open a
        code fence get +b for one step (b = ln(H / C), the gate's predicted hand tokens over the block's cost: sandbox_gate.SandboxOpen).
        The model still decides."""
        ids = sorted(t for t in getattr(self.rollout.ids, 'fence', ()) if self.pieces[t].lstrip(' \n').startswith('```'))
        if not ids or not b > 0:
            return None
        return Plan('', None, 'fence bias', (), expr, f'{b:.3f}', (), [{t: b for t in ids}])

    # ---- --repetend (I2) -------------------------------------------------------------------------------------------------------------
    def _repetend(self, text, plan):
        """`p/q =` with the `=` reader's value a cut decimal of p/q (`0.1666...`): the plan also spells the repeating notations of
        p/q (repeating_decimal.notations), when the period is within the reader's bound. Every spelling is the value p/q; the model's
        own tokens choose which. None: not this case, past the bound, a terminating value, or no DAG for the spellings."""
        from tools.igc import repeating_decimal as rd
        m = _CUT.fullmatch(plan.value or '')
        if not m:
            return None
        tail = text.rstrip()[-400:]
        q_at = _PQ_EQ.search(tail)
        if not q_at or not rd._BEFORE_OK.search(tail[:q_at.start()]):
            return None
        p, q = rd._pq(q_at)
        if q == 0:
            return None
        try:
            noted = rd.notations(p, q)
            x = Fraction(p, q)
            agree = rd.continuation(p, q, m.group(3)).agrees
        except (ValueError, ZeroDivisionError):
            return None
        if not noted or 'overline' not in noted or not agree:
            return None   # past the bound, terminating, or today's value is not a cut of this expansion (then nothing is added)
        if bool(m.group(1)) != (x < 0) or int(m.group(2)) != abs(x.numerator) // x.denominator:
            return None
        lead = plan.text[:len(plan.text) - len(plan.text.lstrip(' '))]
        alts = [plan.text] + [lead + noted[k] for k in ('overline', 'parens', 'dot', 'dots')]
        dag, kept = ValueDag.build_many(alts, self.pieces)
        if dag is None or plan.text not in kept or len(kept) < 2:
            return None
        return plan._replace(dag=dag, alts=kept, kind=plan.kind + ' (repetend)')

    # ---- --algorithm-track (S6) ------------------------------------------------------------------------------------------------------
    def _tracker_value(self, text):
        """The next number of a step of Euclid's algorithm or a long division the tracker recognised, at an operator inside that step:
        `N = d \\times` (the quotient; `N = q \\times`: the divisor), `N = d \\times q +` (the remainder), `N / d = q rem` (the
        remainder). The step is the one the tracker expects next, with N and the numbers already written equal to its own; otherwise,
        under a hypothesis word or a `?`, or when two expected steps disagree, None. A soft plan: a number written there is the
        tracker's, a word is the model's own."""
        tracker = getattr(self.rollout, 'algo_tracker', None)
        if tracker is None:
            return None
        line = text[text.rfind('\n') + 1:]
        exp = [e for e in tracker.expect() if e.kind in ('euclid', 'long division')]
        if not exp:
            return None
        got, how = None, ''
        m = _PLUS_AT.search(line)
        if m:
            n, a, b = (int(x) for x in m.groups())
            vals = {e.next['r'] for e in exp if e.next['N'] == n and sorted((a, b)) == sorted((e.next['d'], e.next['q']))}
            got, how = vals, 'remainder'
        else:
            m = _TIMES_AT.search(line)
            if m:
                n, a = int(m.group(1)), int(m.group(2))
                vals = set()
                for e in exp:
                    if e.next['N'] != n:
                        continue
                    if a == e.next['d']:
                        vals.add(e.next['q'])
                    elif a == e.next['q']:
                        vals.add(e.next['d'])
                got, how = vals, 'factor'
            else:
                m = _REM_AT.search(line)
                if m:
                    n, d, q = (int(x) for x in m.groups())
                    got = {e.next['r'] for e in exp if (e.next['N'], e.next['d'], e.next['q']) == (n, d, q)}
                    how = 'remainder'
        if not got or len(got) != 1:
            return None
        from tools.igc.closed_equation import _HYPOTHESIS
        if '?' in line or _HYPOTHESIS.search(line[:m.start(1)]):
            return None
        v = str(got.pop())
        spellings = [v] if text[-1:].isspace() else [' ' + v, v]
        dag, kept = ValueDag.build_many(spellings, self.pieces)
        if dag is None:
            return None
        e = next(e for e in exp if e.next['N'] == int(m.group(1)))
        if getattr(self.rollout.arm, 'two_evaluators', None):
            nx = e.next   # the step's identity N = d q + r, 0 <= r < d, read again by the second evaluator
            if not (0 <= nx['r'] < nx['d']) or not self._two_ok('tracker value', f"{nx['N']} = {nx['d']} * {nx['q']} + {nx['r']}",
                                                                 v, how='equation'):
                return None
        return Plan(kept[0], dag, 'tracker value', sorted(self._join_ban(v)), f'{e.kind} {how}: {m.group(0).strip()}', v,
                    tuple(sorted(dag.nodes_before(self.pieces))), alts=kept if len(kept) > 1 else ())


# C's `silent` (the developer, 2026-11-26: "the false value's tokens lowered"): the protocol's bias is finite (third_party/llama.cpp
# README, S4), so the lowering is -10^4 nats, which multiplies the token's probability by e^-10000 (0 in float32): the token is out
# for that one step and the model takes its own next choice (as L18's nudge); a ban stated as a bias, no magnitude tuned.
WRONG_BAN = -1e4
VALUE_KINDS = ('inline value', 'long value', 'approx value', 'relation value', 'suppress wrong', 'closed equation', 'tracker value')
_CUT = re.compile(r'(-)?(\d+)\.(\d+)\.\.\.')   # the `=` reader's cut decimal: `0.1666...`
_PQ_EQ = re.compile(r'(?<![\d.^_])(?:(?P<s1>-|−)\s*)?(?:\\[dt]?frac\s*\{\s*(\d{1,3}(?:,\d{3})+(?!\d)|\d+)\s*\}\s*\{\s*'
                    r'(\d{1,3}(?:,\d{3})+(?!\d)|\d+)\s*\}|(\d{1,3}(?:,\d{3})+(?!\d)|\d+)\s*(?:/|÷|\\div\b)\s*'
                    r'(\d{1,3}(?:,\d{3})+(?!\d)|\d+))\s*=$')   # repeating_decimal's `p/q` (its _QUOT) as the whole text before `=`
_MUL = r'(?:\\times|\\cdot|×|\*|·)'
_AT = r'(?:^|(?<=[\s$:(\[]))'   # a step starts the line, or after a space, `$`, `:` or a bracket: not inside a longer expression
_TIMES_AT = re.compile(_AT + r'(\d+)\s*=\s*(\d+)\s*' + _MUL + r'\s*$')
_PLUS_AT = re.compile(_AT + r'(\d+)\s*=\s*(\d+)\s*' + _MUL + r'\s*(\d+)\s*\+\s*$')
_REM_AT = re.compile(_AT + r'(\d+)\s*(?:\\div|÷|/)\s*(\d+)\s*=\s*(\d+)\s*(?:rem|remainder|R)\s*$')


def tracker_triggers(pieces):
    """--algorithm-track: the tokens after which the planner asks the tracker (an operator of a step, a remainder word): the 4B writes
    `\\times` as ` \\` + `times`, `\\cdot` as ` \\` + `cdot`."""
    return {t for t, p in enumerate(pieces) if p in ('times', 'cdot', '×', ' ×', '*', ' *', '+', ' +', ' rem', 'rem', ' remainder',
                                                       'remainder', ' R')}
