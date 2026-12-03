"""answer_class.py: the three classes of answer, never pooled (AGENTS.md, master plan I7, developer 2026-11-25).

Every arm reports its answers, and its right answers, in three disjoint classes:
- ``model_own``: software steered or put no value that the final answer states (even if software touched intermediate steps or closed a loop).
- ``guided_by_software``: the model wrote the final answer itself, and its value equals one software steered or put in the thinking (the
  fixed-question line, a closing line, a value at an `=`, etc.).
- ``written_by_software``: software chose or wrote the value in the final answer (`--verified-close`, `--exact-answer`).

A run of the model's own program (an `output` event of tir4b: `--execute`, a forced block, a hinted block, a tool call) counts as
software's value (the developer, 2026-11-25, master plan G7): the model wrote the program, software computed the value. An answer whose
final value equals a value the run printed (a whole printed line, or the text after the last `=` or `:` of a printed line) is
``guided_by_software``; a run that failed prints no value.

A fact MIP-Search steered into the thinking (--search-steer, ruling 12 of 2026-12-02: a `steered value` of what `retrieved`, applied)
makes the answer ``guided_by_software`` with the sub-label ``retrieved`` when the final answer's value stands in the steered atom
(`guided_sub`): a boxed or stated mathematical answer as a run of whole words of the atom; a knowledge reply (suite kqa, no box) when
a statement it commits to (suite_score.committed_statements) commits as one value (suite_score._alias_reading 'right', so a hedged
reply is not guided) to a value run that stands whole in the other text: a value run of the statement standing in the atom, or one
of the atom standing in the statement. A value run is a maximal run of words that are neither the question's words nor function
words, a comma, semicolon, colon or bracket ending it (`_value_runs`). The value is read from the reply and the atom alone, never
from the gold, so a wrong value the atom supplied is guided too. (Before 2026-12-03 every content word of the statement had to be a
word of the atom: a reply that adds its own words beside the value was the model's own; SE3's own tier labelled 5 of 28 right
answers guided, all 28 committing an alias the atom holds; docs/failures.md.) A retrieved fact is evidence, never an exact check:
the class says which part supplied the value, not that it is right.

A value a row's tool returned (advisor, 2026-12-02, after TL3: the 4B calls B1's tools natively in the reply): an answer whose final
value equals the result of a dispatched call that answered `ok` (the record's `tool_calls.log`, compared as a value software steered
is: normalize_math, then the exact value) is ``guided_by_software`` with the sub-label ``tool``, in every arm, control included (the
model asked, software computed: the precedent is a run of the model's own program). A `search` reply is a passage, evidence and not an
exact result: not read here (its steered atom is `retrieved`'s). The sub-label `tool` comes before `retrieved` when both hold.

`classify_answer(record, question=None)` -> one of CLASSES; `guided_sub(record, question=None)` -> 'tool', 'retrieved' or None.
`summarize_classes(records)` -> `{cls: {'answers': n, 'right': r}}` for all three classes.
"""
import re

from tools.igc.standard_score import equation_side, math_answer, math_value, normalize_math

MODEL_OWN = 'model_own'
GUIDED_BY_SOFTWARE = 'guided_by_software'
WRITTEN_BY_SOFTWARE = 'written_by_software'
CLASSES = (MODEL_OWN, GUIDED_BY_SOFTWARE, WRITTEN_BY_SOFTWARE)

# Event kinds where software directly wrote or chose the value inside the final answer.
WRITTEN_KINDS = frozenset({'verified close', 'exact answer',
                           'hand-off close exact'})   # --hand-off: software's exact value replaces the model's decimal in the box (R13)

# Event kinds that are never a computed value put/steered into the thinking.
NON_VALUE_KINDS = frozenset({'loop close', 'answer close', 'answer rewind', 'loop hint', 'loop block',
                             'question quote', 'output', 'line end', 'letter count',
                             # --closing-line (I6): the act's own record; the value counts through its `steered value` event
                             # (what='closing line'), which says whether the channel wrote it (done) or dropped it
                             'closing line', 'closing line refused',
                             # B (the developer, 2026-11-26): the close after a verified candidate gives no value: the answer stays
                             # the model's own, the touch counted
                             'verified candidate close',
                             # --search-steer: the act's own records; the atom counts through its `steered value` (what='retrieved')
                             'retrieved', 'search step back',
                             # PY4 (--code-check, --code-steer): the act's own records; the box value counts through its `steered
                             # value` (what='code output')
                             'code output', 'code output refused',
                             # PY4d (--code-return): the false side of a final answer, no value of the answer
                             'code answer returned',
                             # --tool-open (TL4): the act's own record; its plan (`tool open` / `tool bias`) carries no value
                             'tool open'})
# Steered plans that carry no value software computed for the answer: C's lines and lowered tokens (a fact about a false value, the
# false value itself), A's fence (the developer, 2026-11-26). A value the run printed counts through its `output` event.
# a retrieved atom is read by guided_sub, not as a value; TL4's `tool open` / `tool bias` are the call's opening
NON_VALUE_WHATS = ('wrong path', 'fence open', 'fence bias', 'retrieved', 'tool open', 'tool bias')
RETRIEVED = 'retrieved'
TOOL = 'tool'
NOT_EXACT_TOOLS = ('search',)   # a retrieved passage: evidence, never an exact result


def _values_equal(ans, val):
    """True when the model's final answer string `ans` equals the software-provided value `val`."""
    if not ans or not val:
        return False
    na, nv = normalize_math(ans), normalize_math(val)
    na = equation_side(na, nv)   # `a + b = 7` against the value 7: its value side (normalize_math keeps an equation among variables)
    if na and nv and na == nv:
        return True
    va, vv = math_value(ans), math_value(val)
    if va is not None and vv is not None and va == vv:
        return True
    return False


def _active_thinking_values(events):
    """Yield every value string software actually put or steered into the thinking (not dropped, withheld, refused, or declined)."""
    for e in events or ():
        kind = e.get('kind', '')
        if kind in WRITTEN_KINDS or kind in NON_VALUE_KINDS:
            continue
        if e.get('dropped') or e.get('withheld') or e.get('refused') or e.get('declined'):
            continue
        if e.get('applied') is False:   # a queued line the shim never applied (no plan in time, 2026-11-25): not software's value
            continue
        if str(e.get('what') or '').startswith(NON_VALUE_WHATS):
            continue
        val = e.get('value')
        if isinstance(val, str) and val.strip():
            yield val.strip()


def _printed_values(events):
    """Yield every value a run of the model's own program printed (G7): each printed line, and the text after its last `=` or `:`."""
    for e in events or ():
        if e.get('kind') != 'output' or not e.get('ok'):
            continue
        for line in str(e.get('shown') or '').splitlines():
            line = line.strip()
            if not line:
                continue
            yield line
            for sep in ('=', ':'):
                if sep in line:
                    tail = line.rsplit(sep, 1)[1].strip()
                    if tail:
                        yield tail


def _steered_atoms(events):
    """The atoms --search-steer steered into the thinking and the channel wrote (not dropped, withheld, refused or declined)."""
    for e in events or ():
        if e.get('kind') != 'steered value' or e.get('what') != RETRIEVED or not e.get('done'):
            continue
        if e.get('dropped') or e.get('withheld') or e.get('refused') or e.get('declined') or e.get('applied') is False:
            continue
        if isinstance(e.get('value'), str) and e['value'].strip():
            yield e['value']


def _has_run(words, run):
    return bool(run) and any(words[i:i + len(run)] == run for i in range(len(words) - len(run) + 1))


def _value_runs(text, qwords):
    """A text's value runs (a kqa reply or an atom): its maximal runs of words that are neither the question's words nor function
    words, a comma, semicolon, colon or bracket ending a run (a value is a name or a phrase; the question's words name its subject
    and relation, the function words join)."""
    from tools.igc.suite_score import FUNCTION_WORDS, normalize_answer
    out = []
    for part in re.split(r'[,;:()\[\]]', text or ''):
        cur = []
        for w in normalize_answer(part).split():
            if w in qwords or w in FUNCTION_WORDS:
                if cur:
                    out.append(cur)
                cur = []
            else:
                cur.append(w)
        if cur:
            out.append(cur)
    return out


def _in_atom(record, atom, question):
    """The final answer's value stands in `atom` (see the module's docstring)."""
    from tools.igc.suite_score import _alias_reading, committed_statements, normalize_answer
    hay = normalize_answer(atom).split()
    if record.get('suite') == 'kqa':
        qwords = set(normalize_answer(re.sub(r"(\w)['’]s\b", r'\1', question or '')).split())
        atom_runs = {tuple(r) for r in _value_runs(atom, qwords)}
        # the alias branch: a gold alias that stands whole in the atom (the scorer's reading of the value; fires on right answers only)
        held = [a for a in (record.get('answer') or ()) if isinstance(a, str) and _has_run(hay, normalize_answer(a).split())]
        for st in committed_statements(record.get('text') or ''):
            if held and _alias_reading(st, held) == 'right':
                return True
            # the equal-run branch, gold-free, every answer: one value run of the reply equal to one of the atom, committed as one value
            if any(tuple(r) in atom_runs and _alias_reading(st, [' '.join(r)]) == 'right' for r in _value_runs(st, qwords)):
                return True
        return False
    ans = math_answer(record.get('text') or '')
    want = normalize_answer(ans or '').split()
    return bool(want) and any(hay[i:i + len(want)] == want for i in range(len(hay) - len(want) + 1))


def _tool_results(record):
    """The results of the dispatched calls that answered `ok` (the record's tool_calls.log), exact tools only."""
    for e in ((record.get('tool_calls') or {}).get('log') or ()):
        if e.get('kind') == 'ok' and e.get('tool') not in NOT_EXACT_TOOLS and isinstance(e.get('result'), str) and e['result'].strip():
            yield e['result'].strip()


def _from_tool(record):
    """True when the final answer's value equals a dispatched tool's `ok` result."""
    ans = math_answer(record.get('text') or '')
    return bool(ans) and any(_values_equal(ans, v) for v in _tool_results(record))


def guided_sub(record, question=None):
    """'tool' when the final answer's value equals a dispatched tool's `ok` result; else 'retrieved' when it stands in an atom
    --search-steer steered (and the channel wrote); else None."""
    if _from_tool(record):
        return TOOL
    return RETRIEVED if any(_in_atom(record, a, question) for a in _steered_atoms(record.get('events'))) else None


def classify_answer(record, question=None):
    """Classify one answer record into `model_own`, `guided_by_software`, or `written_by_software`. `question`: the row's question,
    read only by the retrieved atom's rule (guided_sub)."""
    events = record.get('events') or ()
    for e in events:
        if e.get('kind') in WRITTEN_KINDS:
            return WRITTEN_BY_SOFTWARE
    text = record.get('text') or ''
    if record.get('suite') == 'code_output':
        # PY4: a code_output reply's value (suite_score.code_value, ast.literal_eval only) against each value software steered in the
        # thinking, by the set's own equality (cruxeval_equal); a printed value of the model's own program as for mathematics
        from tools.igc.suite_score import UNREAD, _value, code_value, cruxeval_equal
        got = code_value(text)
        if got is not UNREAD:
            for val in list(_active_thinking_values(events)) + list(_printed_values(events)):
                v = _value(val)
                if v is not UNREAD and cruxeval_equal(v, got):
                    return GUIDED_BY_SOFTWARE
        return MODEL_OWN
    ans = math_answer(text)
    if ans:
        for val in _active_thinking_values(events):
            if _values_equal(ans, val):
                return GUIDED_BY_SOFTWARE
        for val in _printed_values(events):
            if _values_equal(ans, val):
                return GUIDED_BY_SOFTWARE
        if _from_tool(record):
            return GUIDED_BY_SOFTWARE
    if guided_sub(record, question) is not None:
        return GUIDED_BY_SOFTWARE
    return MODEL_OWN


def summarize_classes(records):
    """Count answers and right answers per class, never pooling them."""
    out = {cls: dict(answers=0, right=0) for cls in CLASSES}
    for r in records:
        cls = r.get('answer_class') or classify_answer(r)
        if cls not in out:
            cls = MODEL_OWN
        out[cls]['answers'] += 1
        if r.get('right'):
            out[cls]['right'] += 1
    return out


# The system's result (the developer, 2026-11-26: "what software can do at once, software does; who writes the answer is no longer a
# restriction"): the result reported is the system's (model + MIP); the classes stay a diagnostic of which part did what, and "written
# by software" is split by where the value came from.
WRITTEN_SUB = {'exact answer': 'software_computation',     # software's own computation of the question (--exact-answer, route (a))
               'verified close': 'model_verified_value',
               'hand-off close exact': 'software_computation'}   # --hand-off's exact value in the box (R13, 2026-11-26)   # the model's value, verified by software and written (--verified-close, (b))


def written_sub(record):
    """The sub-label of an answer written by software, or None for the other classes."""
    for e in record.get('events') or ():
        if e.get('kind') in WRITTEN_SUB:
            return e.get('sub') or WRITTEN_SUB[e['kind']]
    return None


def summarize_system(records):
    """The system's total (every answer, every right one) and the written answers by sub-label; the classes are summarize_classes'."""
    subs = sorted(set(WRITTEN_SUB.values()))
    out = dict(system=dict(answers=0, right=0), written_by_software={s: dict(answers=0, right=0) for s in subs})
    for r in records:
        out['system']['answers'] += 1
        out['system']['right'] += bool(r.get('right'))
        sub = written_sub(r)
        if sub is not None:
            w = out['written_by_software'].setdefault(sub, dict(answers=0, right=0))
            w['answers'] += 1
            w['right'] += bool(r.get('right'))
    return out
