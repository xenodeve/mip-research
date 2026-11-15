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
right"); under --steer-box, a `\\boxed{` in the final answer of such a question offers the exact value's spellings as a raise. A put
is never planned inside a box (tir4b._in_box).

Planner(rollout, pieces).on_trigger(text, phase) -> Plan | None;  Planner.at_start(question) -> Plan | None
"""
from collections import namedtuple
from fractions import Fraction

from tools.igc.token_trie import ValueDag

Plan = namedtuple('Plan', 'text dag kind after_ban expr value mode', defaults=('force',))


def box_spellings(value):
    """The exact value's spellings a box may hold: the integer; else `\\frac{a}{b}` (and `\\dfrac`) with the sign before it, `a/b`, and the
    terminating decimal when there is one. Notation, not a set's habit: every one is the value."""
    from fractions import Fraction
    v = Fraction(value)
    if v.denominator == 1:
        return [str(v.numerator)]
    sign, a, b = ('-' if v < 0 else ''), abs(v.numerator), v.denominator
    out = [f'{sign}\\frac{{{a}}}{{{b}}}', f'{sign}\\dfrac{{{a}}}{{{b}}}', f'{sign}{a}/{b}']
    d = b
    for p in (2, 5):
        while d % p == 0:
            d //= p
    if d == 1:
        from tools.igc.mathexpr import spelled
        out.append(spelled(v))
    return out


class Planner:
    def __init__(self, rollout, pieces, close_ids=None):
        self.rollout, self.pieces = rollout, pieces
        self.fixed = None          # (expression, Fraction) when the question is one fixed computation (at_start)
        self.close_ids = close_ids or {}   # {'think_close': id}

    def _plan(self, text, kind, ban, expr, value):
        dag = ValueDag.build(text, self.pieces)
        return Plan(text, dag, kind, sorted(ban), expr, value) if dag is not None else None

    def on_trigger(self, text, phase):
        r, ids = self.rollout, self.rollout.ids
        if phase not in ('think', 'answer') or phase == 'answer' and r.arm.think_only:
            return None
        if phase == 'think' and '</think>' in text:
            return None
        from tools.igc.tir4b import _in_box
        # `\boxed{` reaches the model as `boxed` then `{-` or `{\`: the offer starts at `boxed`, with the brace in its spellings
        if phase == 'answer' and r.arm.steer_box and self.fixed is not None and text.endswith('\\boxed'):
            return self._union(['{' + s for s in box_spellings(self.fixed[1])], 'box value', self.fixed)
        if _in_box(text):   # the box is the model's: only its own candidates, raised, under --steer-box
            if phase == 'answer' and r.arm.steer_box and self.fixed is not None and text.rstrip().endswith('\\boxed{'):
                return self._union(box_spellings(self.fixed[1]), 'box value', self.fixed)
            return None
        if phase == 'think' and r.arm.steer_close and self.fixed is not None and text.endswith('\n') \
                and self.close_ids.get('think_close') is not None:
            from tools.igc.token_trie import ValueDag
            dag = ValueDag([{self.close_ids['think_close']: 1}], 1)
            return Plan('</think>', dag, 'close offer', [], self.fixed[0], str(self.fixed[1]), 'raise')
        bare = text.rstrip()
        if bare.endswith('=') and r.arm.inline_calc:
            got = r.put_value(text)
            if got is None:
                return None
            expr, value, put, whole = got
            ban = set()
            if r.arm.no_digit_join and r.arm.inline_plain and not whole and value[-1:].isdigit():
                ban = set(ids.digit_start) | set(ids.slash_start)
            return self._plan(put, 'long value' if r.last_put_long else 'inline value', ban, expr, value)
        if (bare.endswith('\\approx') or bare.endswith('≈')) and r.arm.approx_put:
            got = r.approx_put_value(text)
            if got is None:
                return None
            expr, value, put = got
            ban = set()
            if r.arm.no_digit_join and r.arm.inline_plain:
                ban = set(ids.digit_start) | set(ids.slash_start) | set(ids.approx_hold)
            return self._plan(put, 'approx value', ban, expr, value)
        return None

    def at_start(self, question):
        """The lines steered at the start of the thinking: the fixed-question line (the question is one computation) and, with
        --letter-count, the letter counts of a string the question writes out. One plan; its kind names the lines in it."""
        if not question:
            return None
        lines, kinds, exprs, values = [], [], [], []
        from tools.igc.question_read import read_exact
        from tools.igc.mathexpr import spelled
        got = read_exact(question) if self.rollout.arm.question_line else None
        if got is not None and isinstance(got[1], Fraction):
            self.fixed = (got[0], got[1])
            expr, value = got[0], spelled(got[1])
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

    def _union(self, texts, kind, fixed):
        from tools.igc.token_trie import ValueDag
        dag = ValueDag.union([t for t in texts], self.pieces)
        return Plan(texts[0], dag, kind, [], fixed[0], str(fixed[1]), 'raise') if dag is not None else None

    def pending(self):
        """A plan the driver handed the channel (a question quote), steered at the next request's first sample, or None."""
        got = self.rollout.take_pending()
        if got is None:
            return None
        text, kind, expr, value = got
        return self._plan(text, kind, set(), expr, value)
