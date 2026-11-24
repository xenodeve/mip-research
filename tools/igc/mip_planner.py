"""mip_planner.py: what MIP steers on the token channel, by the Rollout's own rules (token channel design, 2026-11-12).

Only in the thinking; only values MIP computes. After `=`: the inline value (Rollout.put_value, today's rules). After `\\approx` or `≈`:
the value to 10 significant digits (Rollout.approx_put_value). At the start of the thinking, when the question is one fixed computation in
symbols: the line `<expression> = <value>` (the developer, 2026-11-12: "there is no reason for the model to reason it out itself when
software already can"); the thinking is not closed. A plan carries a ValueDag: the sampler allows only the tokens that can still spell the
text, so the model writes it in its own tokenization. `after_ban`: the token ids banned for one step after the value (today's
--no-digit-join: no digit or slash glued onto software's value; no scale word after an approximation).

Planner(rollout, pieces).on_trigger(text, phase) -> Plan | None;  Planner.at_start(question) -> Plan | None
"""
import re
from collections import namedtuple
from fractions import Fraction

from tools.igc.token_trie import ValueDag

Plan = namedtuple('Plan', 'text dag kind after_ban expr value soft bias dag_bias back', defaults=((), (), 0.0, 0))
# soft: the DAG nodes (character offsets) still before the value's first non-space character. At those steps the sampler bans only
# the tokens that start another number (the shim's number_start); any other token ends the plan unsteered (declined). Empty: hard. Used where a relation may be followed by a word (tools/igc/relation_put.py) and where the echo guard leaves an `=` to the
# model (--suppress-wrong): a number written there is software's value, a word is the model's own.
# bias (S4): per step from the plan's first sample, a dict token id -> logit added (finite); `dag` may be None for a bias alone.
# dag_bias (S4): > 0 makes the DAG soft: its allowed tokens get + dag_bias, nothing is banned, and a token off the DAG ends the plan
# (declined). back (S5): tokens to roll back before the plan; no shim built today can (the patch README), so the service refuses it.
# A plan that needs what the shim did not declare in `open`'s `caps` is refused, never sent half-applied (mip_channel.py).



class Planner:
    def __init__(self, rollout, pieces):
        self.rollout, self.pieces = rollout, pieces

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

    def _join_ban(self, value):
        r, ids = self.rollout, self.rollout.ids
        if r.arm.no_digit_join and r.arm.inline_plain and value[-1:].isdigit():
            return set(ids.digit_start) | set(ids.slash_start)
        return set()

    def on_trigger(self, text, phase):
        if phase != 'think' or '</think>' in text:
            return None
        r, ids = self.rollout, self.rollout.ids
        bare = text.rstrip()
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
        if r.arm.relation_put:
            from tools.igc.relation_put import equiv_value, word_before
            got = equiv_value(text)
            if got is not None:
                expr, value = got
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
        if got is None or got[1].endswith('...'):
            return None   # a cut value (`7.0466...`) is the model's to continue; soft steering of its digits is the `=` put's work
        expr, value = got
        return self._plan(f' {value}', 'suppress wrong', self._join_ban(value), expr, value, soft=True)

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

    def on_dist(self, plan, top):
        """S1: the plan for an ask, seen again with the model's top tokens at the step it acts on ([(id, p)], highest first, softmax
        over the raw logits). Returns the plan to send, another plan, or None to steer nothing. Today: the plan unchanged (S3 decides)."""
        return plan

    def pending(self):
        """A plan the driver handed the channel (a question quote), steered at the next request's first sample, or None."""
        got = self.rollout.take_pending()
        if got is None:
            return None
        text, kind, expr, value = got
        return self._plan(text, kind, set(), expr, value)
