"""relation_put.py: values after relations other than `=` and `\\approx`, for the token channel (--relation-put, phase 2 of the token
channel design, 2026-11-12; the developer, 2026-11-23: "another model may write more of its values where `=` does not catch them; no
overfitting to Qwen's habits").

A model can state a value it computed after a relation other than `=`: `X \\equiv r \\pmod m`, `X is r`, `X equals r`, `X gives r`. What
is true there is fixed by the relation, not by how often a model writes it:
- `\\equiv` / `≡`: the least non-negative residue of X, modulo the one modulus the nearby text names (`\\pmod{m}`, `(mod m)`, `mod m`,
  `modulo m`); no modulus, or two different ones in the last lines, and nothing is steered (another reading of the line is possible).
- a word (`is`, `equals`, `gives`, `makes`, `yields`, `becomes`) right after an expression: the word reads as `=`, so the planner asks
  the `=` reader itself (Rollout.put_value) for the General Style's value there, with every refusal it has (a long division's step gets
  `q rem r`; a column's borrow is refused; so is `-73388 / 36903` beside C's integer division).
- an arrow (`\\to`, `->`, `→`) is not read: it is no equality (`41815 / 5934 -> 7` a quotient digit, `2-8 \\to 4` a borrow,
  `1% -> \\$101` a consequence; the replay of 2026-11-23 found all three).
These plans are **soft** (`Plan.soft`): the model may write a word or a symbol there (`X is incorrect`); only a number that starts
there must be software's value. The sampler bans, at the steps before the value's first character, every token that starts a number
other than the value's own (the shim's `number_start` set); any other token ends the plan unsteered ("declined").

relation_at_end(text) -> (kind, before) | None       kind 'equiv' or 'word'
equiv_value(text) -> (expr, residue) | None          an equiv's expr ends `\\pmod{m}`
word_before(text) -> str | None                      the text up to the word, when the word follows an expression's end
number_start(pieces) -> set[int]                     the token ids whose text starts a number (after spaces): a digit, or a minus sign
"""
import re
from fractions import Fraction

_EQUIV = re.compile(r'(?:\\equiv|≡)\s*$')
_WORD = re.compile(r'(?<![A-Za-z])(?:is|equals|gives|makes|yields|becomes)\s*$')
_MOD = re.compile(r'\\pmod\s*\{\s*(\d+)\s*\}|\\pmod\s+(\d+)|\(\s*\\?(?:bmod|mod)\s+(\d+)\s*\)|\\bmod\s*\{?\s*(\d+)|\bmod(?:ulo)?\s+(\d+)')
_MOD_LINES = 6     # the modulus is read from this many lines back, the trigger's own line included
_MOD_SAME = 3      # and the last this many named must agree: two moduli in view is two readings
_MINUS = ('-', '−')


def relation_at_end(text):
    """(kind, the text before the relation) when `text` ends at a relation this module reads, else None."""
    bare = text.rstrip()
    for kind, rx in (('equiv', _EQUIV), ('word', _WORD)):
        m = rx.search(bare)
        if m:
            return kind, bare[:m.start()]
    return None


def _modulus(text):
    ctx = '\n'.join(text.rsplit('\n', _MOD_LINES)[-_MOD_LINES:])
    named = [int(next(g for g in m.groups() if g)) for m in _MOD.finditer(ctx)]
    if not named or len(set(named[-_MOD_SAME:])) > 1:
        return None
    m = named[-1]
    return m if m >= 2 else None


def equiv_value(text):
    """(expression with its modulus, the least non-negative residue) for a text that ends at `\\equiv`, or None."""
    from tools.igc.unified_detect import expression_before_exact
    hit = relation_at_end(text)
    if hit is None or hit[0] != 'equiv':
        return None
    before = hit[1]
    if not re.search(r'\d', before.rsplit('\n', 1)[-1]):
        return None
    got = expression_before_exact(before.rstrip().rstrip('$').rstrip())
    if got is None or not isinstance(got[1], Fraction) or got[1].denominator != 1:
        return None
    m = _modulus(text)
    if m is None:
        return None
    return f'{got[0]} \\pmod{{{m}}}', str(got[1].numerator % m)


def word_before(text):
    """The text before a value word, when the word follows the end of an expression (a digit, a bracket or a closed `$`), else None:
    `$13 \\times 7$ is` gives `$13 \\times 7$`; `The answer is` and `12 apples is` give None."""
    hit = relation_at_end(text)
    if hit is None or hit[0] != 'word':
        return None
    tail = hit[1].rstrip()
    if not tail or not (tail[-1].isdigit() or tail[-1] in ')}]$'):
        return None
    return tail


_OBJECT_OF = re.compile(r'(?<![A-Za-z])(?:of|for|in|at|to|by|from|with|than|as|on|about|into|per|over|under|between)\s*$', re.I)


def subject_of_word(head, expr):
    """True when `expr`, which ends `head`, is what the sentence before the word is about: not the object of a preposition
    (`the coefficient of $\\sqrt{108}$ is 1`, `the digit at $10^{-5}$ is 7`: the replay of 2026-11-23 found both)."""
    at = head.rfind(expr)
    if at < 0:
        return False
    lead = head[:at].rstrip().rstrip('$(').rstrip()
    return not _OBJECT_OF.search(lead)


def uneven_quotient(expr):
    """True for one integer divided by another that does not come out (`16/5`, `112 \\div 5934`): after a word its value has two
    readings, the exact one and the whole part (`16/5 is 3`, round 9's survey `scripts/pc/no_equals_survey.py`)."""
    from tools.igc.mathexpr import evaluate, simple_quotient
    if not simple_quotient(expr):
        return False
    v = evaluate(expr)
    return v is not None and v.denominator != 1


def number_start(pieces):
    """Token ids whose text, after leading spaces, starts a number: a digit, or a minus sign alone or before a digit."""
    out = set()
    for t, p in enumerate(pieces):
        s = p.lstrip(' ')
        if not s:
            continue
        if s[0].isdigit() or (s[0] in _MINUS and (len(s) == 1 or s[1].isdigit() or s[1] == ' ')):
            out.add(t)
    return out
