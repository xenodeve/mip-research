"""code_check.py: the question's program as software's fixed computation (modules master plan PY4) and the count of Python blocks
that do not parse (PY8). CPU; the program runs only inside the AppContainer box (ruling 7 of 2026-12-01: approved for a set's own
programs), through PY1's runner (scripts/pc/py1_oracle.Runner) and PY1's static refusal check (py1_oracle.refusals).

The box value (BoxOracle, once per row before any answer is generated, cached by program and input):
  a code_output row (CRUXEval-O's shape: the set's prompt around `def f(...)` and `assert f(<input>) == ??`) gives one program and
  one call, so its output is one fixed computation. The program and the input are cut from the question's text alone (`program_of`;
  the row's gold is never read). A program PY1's static check refuses (the clock, randomness, the environment, files, the network,
  stdin, an escape) is not run: no act on that row. Otherwise the call runs twice, in two processes of the box (`python -I`, so
  each run draws its own string-hash seed: a value that depends on a set's or a hash's order shows as two different reprs). The
  value is usable (`status` 'ok') only when both runs end `ok`, their reprs are identical, the repr was not cut (PY1's runner
  cuts at 4,000 characters) and it reads back by `ast.literal_eval` (`suite_score._value`) to a value equal to itself by type and
  value (`suite_score.same_value`). Every other row is recorded with its status and the reason, and nothing acts on it.

What the model states (`stated`, a reader of one finished line of the thinking, nothing executed, the value read by
`ast.literal_eval` only):
  - the question's own call: `f(<input>) == v`, `= v`, `-> v`, `returns v`, `is v`, `gives v`, `evaluates to v`, where the
    call's arguments are the question's input by syntax tree (a call on another input is not this question's output);
  - an explicit statement of the output: `the (final) output is v` (`would be`, `will be`, `should be`, `=`, `:`), `the return
    value is v`, `the function returns v`, `f returns v`;
  where v is the whole rest of the line (bold, backticks, `$...$`, a box, a closing `[/ANSWER]` and a sentence's period taken off;
  `5.` reads 5 before 5.0, as suite_score does) and a Python literal. A line inside a code fence is not read; a value followed by
  words is not read (counted); the question's own `assert f(...) == ??` reads nothing (`??` is no literal). Precision over reach:
  a line the reader does not take is counted by its reason, never guessed. Not read either (the replay gate of PY4, 2026-12-03,
  docs/failures.md S20): a value holding `...` (an elision: a computed Ellipsis's repr is `Ellipsis`, no literal); a pattern
  given `in the format `...`` (written from one line of the replay); a string that is one word of the question's own
  instructions (`"OUTPUT"`: a value or the slot named, two readings); a phrase after `example` or under `if` / `whether` on its
  line (an example's output, a condition, a question), or whose call named last before it (on its line, else on the lines above
  in the same paragraph, fenced ones too) is another call (`the output is v` speaks of that call). A call names an input only
  when its arguments are literals: `def f(s, n):`, `f(text)`, `f(...)` name the function. Nor a value equal to the output of
  one of the question's own examples (`example_outputs`): it reads as this call's output or as the example quoted with this
  call's input written in, two readings (written from one answer past the act, py2gen-278#0: fitted; a question whose output
  equals an example's loses its reads, PY3 1 of 160 q).

The three arms of PY4 (flags of tir4b; the stream ones need --channel --stream-detect):
  (a) `--code-check`: at a stated output, compared with the box value by `suite_score.cruxeval_equal` (the set's own score, `==`):
      equal: the verified candidate may close the thinking (the Finding 'close'; the driver's close as --verified-candidate-close
      does; class: the model's own, the close counted as a touch); unequal: a step back to the start of the stated value and the
      box value steered there (plan kind `code output`, mode force: the shim raises it where the model has it among its
      candidates, else inserts and forces it; class: guided by software). One act an answer (close or step back), in the thinking
      only; with --code-return, one act between two conclusions (the start or a return: `CodeCheck.reopened`), so at most
      1 + tir4b.ROUTE_RETURNS an answer.
  (b) `--code-steer`: at every stated output that differs from the box value, the same step back and steer (never on a value
      equal to the box's: the model already wrote it; never twice on one stated value; at most stream_readers.MAX_ACTS an answer).
      Never a close.
  (c) `--code-answer`: the question answered by software at once (tir4b.Rollout.code_answer_at_start): the thinking closed
      empty and the final answer written in the set's own declared form (`answer_text`), class written by software, sub-label
      software_computation, as --system-route (a) does for a fixed computation.

PY4d `--code-return` (ruling 13; the 2026-11-26 ruling "an answer the model wrote that software proves false may be sent back to the
thinking with the reason"): when the turn ends, the final answer's value, read by the set's own scorer (suite_score.code_expression),
is compared with the box value by the set's `==` (`returned_fact`); unequal, an exact check: the answer and its `</think>` are cut
(tir4b.Rollout.return_false_code, the cut of --system-route (c)) and the false side alone put in the thinking, `f(<input>) != v.`
(`return_line`: Python notation, the value as the answer wrote it, never the box value), the trust gate's `return` on the form
`program output` asked first; the model concludes again; at most tir4b.ROUTE_RETURNS times, then the answer stands. Equal, no
literal (unknown), no usable box value, a value spanning lines: no act, counted. The line holds `!=`, which `stated` never reads, so
(a) / (b) do not read software's line; where the model states the output again (b)'s steer puts the box value as before, and (a)'s
latch, re-armed by the return, allows one more check act (its close or its step back; py4d = --code-check --code-return). Engine
points: the finish (the end-of-turn token in the answer), the text, a continuation from a cut text; model-dependent: the template's
`</think>` and end tokens (read from the tokenizer); no optional signal (no channel, no stream detector needed).

(b)'s variants (ruling 13 of the modules plan, developer 2026-12-03: when the model does not take a steered value, MIP keeps
intervening with the Hub's existing acts), each behind its own flag so each is measured apart:
  V1 `--code-steer-close` (with --code-steer): the step back's plan carries the rest of the model's own line, the stated literal
      replaced by the box value's repr (what followed the value on its line, through the line-end token: by the reader's own
      construction only wrappers, a period or nothing, `_tail_value`), so the steered line reads whole; the first finished line
      after the applied steer, read by `stated` equal to the box value, is closed as (a) closes (the Finding 'close', the trust
      gate's form `program output`, asked again where the driver applies it: the 2026-11-26 derivation ruling, a value software
      computed steered, then a close the gate licenses). A line not read equal: no close, counted by reason. On PY4 (b)'s fork
      test (results/modules-1201/py4b-fork-read.json) the model wrote words after the steered value on its line in 34 of 48
      continuations (31 then not read), which is what the line's end in the plan prevents.
  V2 `--code-raise`: where the line being written opens the call's output slot (`f(<input>) ==`, `the output is`, ...: `slot_at`,
      `stated` itself asked of the line with the box value written into the slot, so every refusal of the reader holds), the
      planner raises the box value's tokens among the model's own candidates before anything is written (mode raise: never
      inserted; Planner._code_slot).
  V3 `--code-repeat` (with --code-steer): "never twice on one" lifted for a value proved false: a restated value already
      stepped back on (by value, the set's `==`) is stepped back on again, bounded by stream_readers.MAX_ACTS step backs an
      answer (its stated source; at the bound the model's text stands, counted); and at every later slot of the call (V2's
      reader) the box value is steered as --suppress-wrong steers its value (Planner._soft_echo: a soft plan, the value's
      leading nodes soft) with the first tokens of each value proved false lowered for that step where the box value does not
      need them (Planner._ban_first's tokens and WRONG_BAN, the box value's own first tokens exempt).
  The close of (a) and the write of (c) are acts: each passes the trust gate (trust_gate.program_act_allowed, the form `program
  output`, which re-reads the program from the question and the box record by its own path). That form was added by this build
  (2026-12-02) and no outside review round has read it; the developer moved it to trusted the same day ("treat it exactly as math
  and antiloop, the sandbox the computer"), so (a)'s close and (c)'s write are live acts under the usual gates (with the form
  untrusted in FORMS they are refused and counted `declined: the trust gate`); (a)'s step back and (b) are steered values in the
  thinking (act_points class `value`), outside the gate's scope as every computed value is.

Every steered value is checked again against the box record where the driver applies it (tir4b.Rollout.take_stream_action,
`steer_ok`): the value steered must be the record's repr itself and read back equal to it by type and value; a value that is not
stops the mechanism for the answer (event `code output refused`, nothing cut). The value comes from the record only, so with the
box as the oracle it cannot differ (tools/test_code_check.py).

PY4e `--code-ban` (ruling 15, developer 2026-12-04: "ban only the value proven false"): after `</think>`, where the reply writes the
answer value (`slot_text`: after the scorer's last opener), the tokens that would carry the slot on along a spelling of a value proved
false in this answer (`false_values`: the thinking's stated values, the step backs', the returns') and off every spelling of the box
value are banned through the request's logit bias (`CodeBan`; tir4b.Rollout.code_ban_step, one token a request in the reply while
armed). Nothing is forced or inserted; the class is untouched (the event `code ban` carries no value). Engine points: the tokenizer's
pieces (read from the model's tokenizer) and the request's logit bias, which llama.cpp applies before top_k / top_p; no channel, no
optional signal.

PY8, `--block-parse` (BlockParse): a ```python block the model closes in its thinking is parsed by `suite_score.parses_python`
(`ast.parse`, nothing runs; SY1's census used the same function); counted, parsed or not. Acts on nothing.

Model-dependent parts (AGENTS.md, "Deep, and still for every model"): none beyond the stream's line ends; the readers read Python
notation and English phrases of the output, tried on wordings in the tests that the reader was not written from.
"""
import ast
import hashlib
import re
import sys
from collections import Counter, namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.igc.stream_detect import Finding  # noqa: E402
from tools.igc.stream_readers import MAX_ACTS, _Lines  # noqa: E402
from tools.igc.suite_score import UNREAD, _value, answered, code_expression, code_value, cruxeval_equal, parses_python,     same_value  # noqa: E402

KIND = 'code output'      # the plan's kind and the driver's event: the box value steered (PY4 (a) unequal, (b))
RAISE_KIND = 'code raise'         # V2: the box value raised at the output slot (a planner plan, mode raise)
SUPPRESS_KIND = 'code suppress'   # V3: the box value steered softly at a later slot, a value proved false lowered
RETURN_KIND = 'code answer returned'   # PY4d: a final answer the box proves false, sent back to the thinking with its fact
FORM = 'program output'   # the trust gate's form for the close of (a) and the write of (c)
MECHANISM = 'code check'
RUNS = 2                  # two runs in two processes: two string-hash seeds (a cost argument: one more run per row, no data)
PY_TAGS = ('python', 'py', 'python3')   # PY8: the fence tags of a Python block


# ---- the program of a question --------------------------------------------------------------------------------------------------

_PROGRAM = re.compile(r'\[PYTHON\]\n(?P<code>.*)\nassert f\((?P<input>[^\n]*)\) == \?\?\n\[/PYTHON\]\n\[ANSWER\]\n?\Z', re.S)


def program_of(question):
    """(code, input) of a code_output question in CRUXEval-O's prompt (the last [PYTHON] block, the call `assert f(<input>) == ??`),
    or None. Read from the question's text alone."""
    q = str(question or '')
    at = q.rfind('[PYTHON]\n')
    if at < 0:
        return None
    m = _PROGRAM.match(q, at)
    if not m or '[PYTHON]' in m.group('code'):
        return None
    return m.group('code'), m.group('input')


def call_key(call_input):
    """The question's call as a syntax tree dump (`f(<input>)`), or None when it does not parse."""
    try:
        return ast.dump(ast.parse(f'f({call_input})', mode='eval'))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


# ---- the box value --------------------------------------------------------------------------------------------------------------

def box_value(record):
    """The box's value of a usable record, or UNREAD."""
    if not record or record.get('status') != 'ok':
        return UNREAD
    return _value(str(record.get('value_repr')))


def judge_runs(runs):
    """(status, why, value_repr) of a program's runs in the box (py1_oracle.Runner results): 'ok' only when every run ended ok with
    the same repr, not cut, reading back as a literal equal to itself by type and value."""
    first = runs[0]
    if first.get('status') != 'ok':
        return first.get('status') or 'crash', first.get('exception') or first.get('killed') or '', None
    if any(r.get('value_repr_cut') for r in runs):
        return 'cut', 'the value\'s repr is over the runner\'s 4,000 characters', None
    reprs = {r.get('value_repr') for r in runs}
    if any(r.get('status') != 'ok' for r in runs) or len(reprs) != 1:
        return 'unstable', 'the runs do not agree (a value that depends on the hash seed, or a run the box ended)', None
    text = first['value_repr']
    v = _value(text)
    if v is UNREAD:
        return 'not literal', f'the value ({first.get("value_type")}) has no literal repr', None
    try:
        back = _value(repr(v))
    except Exception:   # noqa: BLE001
        back = UNREAD
    if back is UNREAD or not same_value(v, back):
        return 'not literal', 'the repr does not read back to the same value', None
    return 'ok', '', text


class BoxOracle:
    """The box values of a run's code_output rows, computed once before any answer: `prepare(rows)` -> {row id: record}. `runner`
    gives an object with run(dict(id, code, input, output)) -> a py1_oracle.Runner result (the default: PY1's runner in the box)."""

    def __init__(self, runner=None):
        self._runner = runner
        self.cache = {}   # sha256(code, input) -> record without the id

    def runner(self):
        if self._runner is None:
            from scripts.pc.py1_oracle import Runner
            self._runner = Runner()
        return self._runner

    def close(self):
        if self._runner is not None and hasattr(self._runner, 'close'):
            self._runner.close()

    def record(self, question, row_id=None):
        from scripts.pc.py1_oracle import refusals
        prog = program_of(question)
        if prog is None:
            return dict(id=row_id, status='unread', why='no program and call in CRUXEval-O\'s form')
        code, call_input = prog
        key = hashlib.sha256((code + '\0' + call_input).encode('utf-8')).hexdigest()
        if key not in self.cache:
            why = refusals(code, call_input)
            if why:
                rec = dict(status='refused', why='; '.join(why))
            else:
                runs = [self.runner().run(dict(id=row_id, code=code, input=call_input, output='None')) for _ in range(RUNS)]
                status, why, text = judge_runs(runs)
                rec = dict(status=status, why=why, value_repr=text, steps=runs[0].get('steps'), runs=len(runs))
            rec.update(code=code, input=call_input, program=key[:16])
            self.cache[key] = rec
        return dict(self.cache[key], id=row_id)

    def prepare(self, rows):
        return {r['id']: self.record(r.get('question'), r['id']) for r in rows if r.get('suite') == 'code_output'}


def summary(box):
    """Counts of a run's box records by status (for the run's record and the report)."""
    return dict(Counter(r.get('status') for r in box.values()))


def steer_ok(record, value):
    """The steered value checked again against the box record: the record's repr itself, reading back equal by type and value."""
    v = box_value(record)
    if v is UNREAD or not isinstance(value, str) or value != record.get('value_repr'):
        return False
    got = _value(value)
    return got is not UNREAD and same_value(got, v)


def answer_text(call_input, value_repr):
    """(c): the final answer software writes, the set's own declared form: the assertion the prompt's `[ANSWER]` opens (CRUXEval's
    `[ANSWER] assert f(x) == v [/ANSWER]`, whose runs stop at `[/ANSWER]`, so the closing tag is never part of the answer;
    suite_score.code_expression reads `== v` of the last line). No tag of software's (the rule of voice reads a bracket at a line's
    end as a tag; a list value's own brackets are Python notation: tools/test_code_check.Voice)."""
    return f'assert f({call_input}) == {value_repr}'


# ---- PY4d: a final answer the box proves false, sent back to the thinking (--code-return) ---------------------------------------

Returned = namedtuple('Returned', 'fact stated why path')


def return_line(call_input, stated):
    """PY4d's fact line: the false side alone, in Python notation, `f(<input>) != <stated>.` (the value as the answer wrote it; the
    period keeps a list's bracket from ending the line, the rule of voice's anchored tag). Never the box value: the ruling of
    2026-11-26 on a path proved false ("never the right value"); where the right value is known it comes by the steer (--code-steer
    and its variants) when the model states the output again. No method, no word about software, no tag."""
    return f'f({call_input}) != {stated}.'


def _answer_path(text, source):
    """Which of the scorer's paths read the final answer (counted, so a misread can be looked for by path): `span` (the last closed
    fence, box or `[ANSWER]` span) or `line` (the right side of the last `==` / returns line)."""
    from tools.igc.suite_score import ANSWER_SPAN, BLOCK, _boxes, reply
    body = reply(text)
    spans = [m.group(2) for m in BLOCK.finditer(body)] + [m.group(1) for m in ANSWER_SPAN.finditer(body)]
    spans += [b for line in body.splitlines() for b in _boxes(line)]
    return 'span' if any(str(x).strip() == source for x in spans) else 'line'


def returned_fact(text, record):
    """PY4d (--code-return): Returned(fact, stated, why, path) of a finished answer `text` (the thinking, `</think>` and the reply).
    The reply's value is read by the set's own scorer (suite_score.code_expression, ast.literal_eval only, nothing executed) and
    compared with the box value by the set's `==` (cruxeval_equal): unequal, an exact check, gives the fact line (`return_line`,
    why 'false'); equal, a reply with no literal (unknown, never false), no `</think>`, no usable box value, or a stated value that
    spans lines gives fact None with the reason."""
    v = box_value(record)
    if v is UNREAD:
        return Returned(None, None, 'no usable box value', None)
    text = str(text or '')
    if not answered(text):
        return Returned(None, None, 'no final answer', None)
    source = code_expression(text)
    got = UNREAD if source is None else _value(source)
    if got is UNREAD:
        return Returned(None, None, 'no value read', None)
    source = source.strip()
    path = _answer_path(text, source)
    if '\n' in source:
        return Returned(None, source, 'the value spans lines', path)
    if cruxeval_equal(v, got):
        return Returned(None, source, 'equal', path)
    return Returned(return_line(record['input'], source), source, 'false', path)


# ---- PY4e: a value proved false banned where the reply writes the answer (--code-ban; ruling 15) ----------------------------------

BAN_KIND = 'code ban'   # PY4e: the event of a reply step whose request carried the ban (no `value` key: the class is untouched)
# a character that carries a spelled value on past its end (`5` then `0`): a digit, a letter, `_` or `.` continue a number or a name
# (`5.0`, `50`, `Truex`), so a spelling that ends in one is finished only by another character (Python's tokenizer: a NUMBER or NAME
# runs over [0-9A-Za-z_.]); a spelling that ends in a closing bracket or quote is finished where that character stands
_RUN_ON = re.compile(r'[0-9A-Za-z_.]')
_CLOSERS = ')]}\'"'
_QUOTES = '\'"'
# where the reply writes the answer value (the set's own scorer's spots, suite_score.code_expression): after `==` or `returns` (its
# RHS), after `\boxed{`, after `[ANSWER]`, after a fence's opening line. The slot is the text after the last of them in the reply
_OPENER = re.compile(r'==|\breturns\b|\\boxed\{|\[ANSWER\]|```[^\n`]*\n')


def _strings_mask(text):
    """mask[i]: True when text[i] is inside a string literal (its closing quote included, its opening quote not): whitespace at a
    position whose mask is True is part of the value."""
    out, quote, i = [], None, 0
    while i < len(text):
        c = text[i]
        if quote:
            out.append(True)
            if c == '\\' and i + 1 < len(text):
                out.append(True)
                i += 2
                continue
            if c == quote:
                quote = None
        else:
            out.append(False)
            if c in '\'"':
                quote = c
        i += 1
    return out


def norm_spelling(text):
    """A literal's text with the whitespace outside its string literals taken out (`[1, 2]` and `[1,2]` are one spelling)."""
    text = str(text).strip()
    mask = _strings_mask(text)
    return ''.join(c for c, m in zip(text, mask) if m or not c.isspace())


def spellings(value, source=None):
    """The normalized spellings of one value the ban knows: the text as written (`source`), its repr, and for a string with no quote
    or backslash in it both quotes; for an int its float form `n.0`, for a float with an integral value its int form (equal by the
    set's `==`). Bools are not crossed with ints, and no other equal form is enumerated (an escape the replay counts)."""
    out = set()
    if source is not None and str(source).strip():
        out.add(norm_spelling(source))
    try:
        out.add(norm_spelling(repr(value)))
    except Exception:   # noqa: BLE001 - a value with no repr adds nothing
        pass
    if isinstance(value, str) and not any(c in value for c in '\'"\\') and value.isprintable():
        out.add(f"'{value}'")
        out.add(f'"{value}"')
    if type(value) is int:
        out.add(f'{value}.0')
    if type(value) is float and value == value and abs(value) != float('inf') and value.is_integer():
        out.add(str(int(value)))
    return {x for x in out if x}


def _walk(text, spelling, loose=False):
    """(state, matched) of `text` against one normalized spelling (see spell_state); `matched` the characters of it written.
    `loose` (the box value's side only, where a wider match bans less): either quote stands for the other, a comma before a closing
    bracket is allowed (`[1, 2,]`), and an integer may carry a `.0...` tail (`1.0` for `1`), all equal by the set's `==`."""
    mask = _strings_mask(spelling)
    j, tail = 0, False
    for c in text:
        if loose and tail:
            if c == '0':
                continue
            tail = False
        if j == len(spelling):
            if loose and c == '.' and spelling[-1].isdigit() and not mask[j - 1]:
                tail = True
                continue
            if spelling[-1] in _CLOSERS:
                return 'done', j
            return ('off' if _RUN_ON.match(c) else 'done'), j
        if c.isspace() and not mask[j]:
            continue
        if loose and not mask[j]:
            if c == ',' and spelling[j] in ')]}':
                continue
            if c == '.' and j > 0 and spelling[j - 1].isdigit() and not spelling[j].isdigit() and spelling[j] not in '.eEjx' \
                    and not mask[j - 1]:
                tail = True
                continue
        if c != spelling[j] and not (loose and c in _QUOTES and spelling[j] in _QUOTES):
            return 'off', j
        j += 1
    if j == len(spelling) and spelling[-1] in _CLOSERS:
        return 'done', j
    return 'prefix', j


def spell_state(text, spelling):
    """How `text` (the slot's text, raw) stands to one normalized spelling: 'off' (it left it), 'prefix' (all of `text` lies on it
    and the value could still be it), or 'done' (written whole and finished: past its end a character that cannot carry it on, or
    it ended at a closing bracket or quote). Whitespace outside a string literal is skipped, as norm_spelling drops it."""
    return _walk(text, spelling)[0]


def slot_text(reply_text):
    """The text the reply writes in its answer slot now: everything after the last opener (`_OPENER`), or None when no slot is
    open (free text before any opener)."""
    last = None
    for m in _OPENER.finditer(reply_text):
        last = m
    return None if last is None else reply_text[last.end():]


def thinking_false(text, record, question):
    """The values `stated` reads in the thinking of `text` (before its last `</think>`; all of it when there is none) for the
    question's call that the box proves false (not equal to the box value by the set's `==`): [(source, value)], in order, one per
    value. The reader's context as CodeCheck.line keeps it (a fence's lines not read, the last call named in the paragraph);
    nothing executed."""
    v = box_value(record)
    prog = program_of(question or '')
    if v is UNREAD or prog is None:
        return []
    text = str(text or '')
    think = text[:text.rfind('</think>')] if '</think>' in text else text
    slot_w, examples = slot_words(question), example_outputs(question)
    out, fence, last_call = [], False, None
    for line in think.split('\n'):
        fenced = fence or line.lstrip().startswith('```')
        if line.count('```') % 2 == 1:
            fence = not fence
        last, calls = last_call, calls_in(line)
        if calls:
            last_call = calls[-1][1]
        if not line.strip():
            last_call = None
        if fenced:
            continue
        value, _at, _form = stated(line, prog[1], last_call=last, slot_words=slot_w, examples=examples)
        if value is None:
            continue
        got = _value(value)
        if got is UNREAD or cruxeval_equal(v, got) or any(cruxeval_equal(x, got) for _, x in out):
            continue
        out.append((value.strip(), got))
    return out


def false_values(text, events, record, question):
    """PY4e's values proved false in one answer: every value an applied step back of (a) / (b) cut out of the text (its `code
    output` event's `stated`), every reply --code-return sent back (its event's `stated`), and the thinking's (thinking_false);
    each read again by ast.literal_eval and kept only when not equal to the box value by the set's `==` (an exact check).
    [(source, value)], one per value."""
    v = box_value(record)
    if v is UNREAD:
        return []
    out = []
    for e in events or ():
        if e.get('stated') is None or not (e.get('kind') == RETURN_KIND or (e.get('kind') == KIND and e.get('code_check'))):
            continue
        got = _value(str(e['stated']))
        if got is not UNREAD and not cruxeval_equal(v, got) and not any(cruxeval_equal(x, got) for _, x in out):
            out.append((str(e['stated']).strip(), got))
    for source, got in thinking_false(text, record, question):
        if not any(cruxeval_equal(x, got) for _, x in out):
            out.append((source, got))
    return out


_BAN_INDEX = {}


def unordered(value):
    """True when a dict, a set or a frozenset stands anywhere in `value` (its items have no one order to spell)."""
    if isinstance(value, (dict, set, frozenset)):
        return True
    if isinstance(value, (list, tuple)):
        return any(unordered(x) for x in value)
    return False


class CodeBan:
    """PY4e `--code-ban` (ruling 15, developer 2026-12-04: "ban only the value proven false"): after `</think>`, where the reply
    writes the answer value (slot_text), the tokens whose text would carry the slot's text on along a spelling of a value proved
    false (spell_state 'prefix' or 'done') and off every spelling of the box value. A slot text off every box spelling can only
    become a value that is not the box value, so every value such a token leads to is one the box proves false (the bound: the
    box spellings are those `spellings` knows; an equal value in a form it does not know, `0x5` for `5`, is blocked only where it
    shares a false value's prefix, which the replay counts). Nothing is forced or inserted: the model takes its own next choice
    among the tokens left. `pieces`: the text of every id (token_trie.vocab_pieces, read from the model's own tokenizer)."""

    def __init__(self, record, falses, pieces):
        v = box_value(record)
        self.box = sorted(spellings(v, (record or {}).get('value_repr')))
        self.false = sorted({f for src, val in falses for f in spellings(val, src)} - set(self.box))
        # a dict or a set in the box value has as many equal spellings as orders of its items, which no prefix test covers: not armed
        self.unordered = unordered(v)
        if self.unordered:
            self.false = []
        self.pieces = pieces
        self._first = None
        self.counts = Counter()

    def _index(self):
        if self._first is None:
            key = (id(self.pieces), len(self.pieces))
            if key not in _BAN_INDEX:   # the ids by their first character, and by their first character past leading whitespace
                first, raw = {}, {}
                for t, p in enumerate(self.pieces):
                    if not p:
                        continue
                    raw.setdefault(p[0], []).append(t)
                    q = p.lstrip()
                    if q:
                        first.setdefault(q[0], []).append(t)
                _BAN_INDEX.clear()
                _BAN_INDEX[key] = (self.pieces, first, raw)   # the pieces kept with it, so the id is never reused while cached
            self._first = _BAN_INDEX[key][1:]
        return self._first

    def box_open(self, text):
        """True when `text` still lies on (or has finished) a spelling of the box value."""
        return any(_walk(text, b, loose=True)[0] != 'off' for b in self.box)

    def ban(self, reply_text):
        """(ids, targets, why) at the next step of the reply `reply_text` (the text after the last `</think>`): the token ids to ban,
        the false spellings they would carry on, and the reason when there are none."""
        if self.unordered:
            return set(), [], 'not armed: the box value holds a dict or a set'
        if not self.false:
            return set(), [], 'no value proved false'
        s = slot_text(reply_text)
        if s is None:
            return set(), [], 'no answer slot open'
        first, raw = self._index()
        ids, targets, whole, live = set(), set(), False, False
        for f in self.false:
            st, j = _walk(s, f)
            if st != 'prefix':
                continue
            live = True
            if j >= len(f):   # written whole, not finished, on the box value's way (false `1`, box `12`): its end is not banned
                whole = True
                continue
            pool = raw.get(f[j], ()) if _strings_mask(f)[j] else first.get(f[j], ())
            for t in pool:
                after = s + self.pieces[t]
                if spell_state(after, f) != 'off' and not self.box_open(after):
                    ids.add(t)
                    targets.add(f)
        if ids:
            return ids, sorted(targets), None
        if not live:
            return set(), [], 'the slot is off every value proved false'
        if whole:
            return set(), [], 'a value proved false is written whole on the box value\'s way (its end is not banned)'
        return set(), [], 'no token carries a value proved false off the box value here'


# ---- what the model states ------------------------------------------------------------------------------------------------------

_CALL = re.compile(r'(?<![\w.])f\(')
_CALL_VERB = re.compile(r'\s*(?:==|=|->|→|\breturns\b|\bis\b|\bgives\b|\bevaluates to\b)\s*')
_PHRASE = re.compile(r'(?i)\b(?:the (?:final )?output (?:is|would be|will be|should be|=|:)|the (?:final )?output:|'
                     r'the return value (?:is|would be|will be|should be)|the function (?:returns|would return|will return)|'
                     r'(?<![\w.])f (?:returns|would return|will return))\s*')
_WRAP = ((r'\*\*', r'\*\*'), (r'`', r'`'), (r'\$', r'\$'), (r'\\boxed\{', r'\}'))


def _close_paren(text, at):
    """The index just after the bracket that closes the one at `at`, quotes skipped; None if it does not close on this line."""
    depth, quote, i = 0, None, at
    while i < len(text):
        c = text[i]
        if quote:
            if c == '\\':
                i += 2
                continue
            if c == quote:
                quote = None
        elif c in '\'"':
            quote = c
        elif c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return None


def _tail_value(line, at, slot_words=()):
    """(value text, start) of the literal that is the whole rest of `line` from `at`, or (None, why)."""
    tail = line[at:]
    start = at + len(tail) - len(tail.lstrip())
    body = tail.strip()
    body = re.sub(r'\s*\[/ANSWER\]\s*$', '', body)
    changed = True
    while changed and body:
        changed = False
        for a, b in _WRAP:
            m = re.fullmatch(a + r'\s*(.*?)\s*' + b + r'[.,;:]?', body, re.S)
            if m:
                inner = m.group(1)
                start = line.index(inner, start) if inner else start
                body, changed = inner, True
                break
    if not body:
        return None, 'nothing stated'
    for cand in ([body[:-1].rstrip()] if body.endswith('.') else []) + [body]:
        if cand and _value(cand) is not UNREAD:
            if _elides(cand):
                return None, 'an elision (`...`)'
            if slot_words and _slot(cand, slot_words):
                return None, "a word of the question's own text (a placeholder reading)"
            return cand, start
    return None, 'the rest of the line is no literal'


def _elides(text):
    """`...` in prose elides: a computed Ellipsis has the repr `Ellipsis`, which is no literal (`ast.literal_eval` refuses the
    name), so an Ellipsis read from a stated value can only come from a `...` written in it, and it states nothing (Python's
    notation; the PY4 replay gate, 2026-12-03)."""
    def has(v):
        if v is Ellipsis:
            return True
        if isinstance(v, dict):
            return any(has(x) for kv in v.items() for x in kv)
        if isinstance(v, (list, tuple, set, frozenset)):
            return any(has(x) for x in v)
        return False
    try:
        return has(_value(text))
    except RecursionError:
        return True   # too deep to look through: not read (precision over reach)


def _slot(text, words):
    """A string literal whose text is one word of the question's own instructions (`"OUTPUT"`, `'answer'`): it reads as a value or
    as the slot named, two readings, so it is not read."""
    v = _value(text)
    return isinstance(v, str) and v.strip().casefold() in words


_WORD = re.compile(r'[A-Za-z]+')


def slot_words(question):
    """The words of the question's instructions (its prose before the first [PYTHON] block: no program, no example), case-folded;
    words of one letter left out (in prose an article or a pronoun, `a`, `I`: they name no slot)."""
    q = str(question or '')
    at = q.find('[PYTHON]')
    return frozenset(w.casefold() for w in _WORD.findall(q[:at] if at >= 0 else q) if len(w) > 1)


_EXAMPLE_ANSWER = re.compile(r'\[ANSWER\]\s*\nassert f\([^\n]*?\) == (?P<value>[^\n]*?)\s*\n\[/ANSWER\]')


def example_outputs(question):
    """The outputs of the question's own examples: the literal of every `[ANSWER] assert f(...) == v [/ANSWER]` before the
    question's program (the last [PYTHON] block), in order; an example whose v is no literal gives none. From the text alone."""
    q = str(question or '')
    at = q.rfind('[PYTHON]')
    out = []
    for m in _EXAMPLE_ANSWER.finditer(q, 0, at if at >= 0 else len(q)):
        v = _value(m.group('value'))
        if v is not UNREAD:
            out.append(v)
    return tuple(out)


def _example_value(text, examples):
    """A stated value equal (the set's own `==`) to an example's output reads as this call's output or as the example quoted,
    perhaps with this call's input written in (`assert f(<this input>) == <the example's output>`): two readings."""
    v = _value(text)
    return any(cruxeval_equal(e, v) for e in examples)


_EXAMPLE = re.compile(r'(?i)\bexamples?\b')   # a phrase after it speaks of an example, not of the question's call
_CONDITION = re.compile(r'(?i)\b(?:if|whether)\b')   # a phrase after it is a condition or a question, not a claim
_PATTERN = re.compile(r'(?i)\bin the (?:format|form) (?:of )?`')   # `in the format `...``: what follows is a pattern, not a claim


def calls_in(line):
    """[(start, syntax-tree key)] of every call `f(...)` on the line that names an input: its arguments are literals with no
    Ellipsis. A call on names (`def f(s, n):`, `f(text)`: the signature) or with an elision (`f(...)`, `f([...])`) names the
    function, not an input, and is left out (the replay gate of PY4, 2026-12-03: 157 phrase reads after a quoted `def f(`)."""
    out = []
    for m in _CALL.finditer(line):
        end = _close_paren(line, m.end() - 1)
        if end is None:
            continue
        try:
            tree = ast.parse(line[m.start():end], mode='eval')
            args = tree.body.args + [k.value for k in tree.body.keywords]
            if any(_elides(ast.unparse(a)) for a in args):
                continue
            for a in args:
                ast.literal_eval(a)
            out.append((m.start(), ast.dump(tree)))
        except (SyntaxError, ValueError, TypeError, AttributeError, RecursionError, MemoryError):
            continue
    return out


def stated(line, call_input, last_call=None, slot_words=(), examples=()):
    """(value text, start, form) of an output the line states for the question's call, or (None, why, None). Nothing is executed.
    `last_call`: the key (call_key) of the last call `f(...)` named on the lines before, which a phrase (`the output is v`) with no
    call before it on its own line speaks of; `slot_words`: the words of the question's own text (slot_words); `examples`: the
    outputs of the question's own examples (example_outputs)."""
    want = call_key(call_input)
    why = 'no statement of the output'
    found = None
    for m in _CALL.finditer(line):
        end = _close_paren(line, m.end() - 1)
        if end is None:
            continue
        try:
            got = ast.dump(ast.parse(line[m.start():end], mode='eval'))
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            continue
        if got != want:
            why = 'a call on another input'
            continue
        v = _CALL_VERB.match(line, end)
        if not v:
            continue
        text, start = _tail_value(line, v.end(), slot_words)
        if text is not None:
            found = (text, start, 'call')
            break
        why = start
    if found is None:
        calls = calls_in(line)
        for m in _PHRASE.finditer(line):
            text, start = _tail_value(line, m.end(), slot_words)
            if text is None:
                why = start
                continue
            # a value is stated after the phrase: whose output it is comes next (each refusal counted only where a value stood)
            before = [k for s, k in calls if s < m.start()]
            about = before[-1] if before else last_call
            if about is not None and about != want:
                why = 'the output of another call (the call named last before the phrase)'
                continue
            if _EXAMPLE.search(line, 0, m.start()):
                why = "the output of an example (the question's examples name other calls)"
                continue
            if _CONDITION.search(line, 0, m.start()):
                why = 'under a condition or a question (if, whether)'
                continue
            found = (text, start, 'phrase')
            break
    if found is None:
        return None, why, None
    if _PATTERN.search(line):
        return None, 'a pattern of the answer (in the format ...)', None
    if examples and _example_value(found[0], examples):
        return None, "a value one of the question's examples gives (two readings)", None
    return found


# the last word or sign of every alternative of `_CALL_VERB` and `_PHRASE` (an output slot ends with one of them): the tokens that end
# so are V2's / V3's triggers (tools/test_code_check checks every alternative is covered); the slot reader decides
SLOT_ENDS = ('==', '=', '->', '→', ':', 'is', 'be', 'returns', 'return', 'gives', 'to')


def slot_triggers(pieces):
    """The ids of the vocabulary pieces whose text, trailing spaces off, ends in one of SLOT_ENDS (a word as a whole word)."""
    out = set()
    for t, p in enumerate(pieces):
        s = (p or '').rstrip()
        for e in SLOT_ENDS:
            if s.endswith(e) and (not e[0].isalpha() or len(s) == len(e) or not s[-len(e) - 1].isalpha()):
                out.add(t)
                break
    return out


# ---- the stream readers ---------------------------------------------------------------------------------------------------------

class CodeCheck(_Lines):
    """PY4 (a) `check` and (b) `steer` on the thinking's finished lines (see the module's docstring)."""
    name = 'code_check'
    condition = ('a finished line of the thinking states the output of the question\'s own call (`f(<input>) == v`, `the output is v`) '
                 'as a Python literal, and the question\'s program has a usable box value')

    def __init__(self, question, record, check=False, steer=False, gate=None, spell=None, close_after=False, repeat=False):
        self.question, self.record = question or '', record or {}
        self.check, self.steer = check, steer
        self.close_after = close_after   # V1 --code-steer-close: the plan carries the line's end; the steered line read equal closes
        self.repeat = repeat             # V3 --code-repeat: a value proved false is stepped back on again (MAX_ACTS bounds it)
        self.gate = gate     # gate(value text) -> (ok, why): the trust gate's `close` on the form program output; None: refused
        self.spell = spell   # spell(text) -> bool: the channel can spell the steered text; None: not checked (tests)
        self.value = box_value(self.record)
        self.reader_counts = Counter()
        self.reader_counts[f'box: {self.record.get("status") or "no record"}'] += 1
        self.acted = False          # (a): one act an answer, committed when the driver's cut comes; re-armed by a return (PY4d)
        self.check_acts = 0         # (a)'s applied acts: at most 1 + the answer's returns (tir4b.ROUTE_RETURNS) with --code-return
        self.steered = set()        # (b): the stated values already stepped back on
        self.n_steers = 0
        self.wrong = []             # V3: the values proved false and stepped back on (parsed), for the slots after
        self.close_next = False     # V1: the first finished line after an applied steer is read for the close
        self.expect = None          # V1: that line as the steer writes it (the model's line, the box value in place)
        self.software_line = False  # the line an applied steer is on holds software's tokens: `stated` does not read it (S22)
        self.offered = []           # acts offered to the driver and not yet applied (applied() commits one; a rebuild voids the rest)
        self.fence = False
        self.prog = program_of(self.question)
        self.slot_words = slot_words(self.question)
        self.examples = example_outputs(self.question)
        self.last_call = None       # the key of the last call f(...) named in the thinking (fenced and context lines too)

    def seed(self, stated_value, close_next=False, expect=None):
        """A fork whose first act was applied outside this reader (tools/igc/fork_probe.py, kind code, --code-detect): the act's stated
        value counted as stepped back on, as applied() commits an act the driver applied."""
        self._commit(dict(what='step back and steer', check=False, key=str(stated_value).strip(), expect=expect),
                      close_next=close_next)
        self.reader_counts['applied: step back and steer (the fork\'s first act)'] += 1

    def _commit(self, off, close_next=None):
        self.acted = self.acted or off['check']
        self.check_acts += bool(off['check'])
        if off.get('key') is not None:   # a step back: its stated value is stepped back on, the steered line is software's
            self.steered.add(off['key'])
            self.n_steers += 1
            got = _value(off['key'])
            if got is not UNREAD:
                self.wrong.append(got)
            self.close_next = bool(self.close_after and not off['check'] if close_next is None else close_next and self.close_after)
            self.expect = off.get('expect') if self.close_next else None
            self.software_line = True

    def reopened(self):
        """--code-return (PY4d) sent the final answer back to the thinking (tir4b.Rollout.return_false_code): (a)'s one-act latch
        counts acts between two conclusions (the start of the thinking or a return), so it opens for one more check act. Without it,
        a return after (a) had acted could only say `f(x) != stated`, and nothing would steer the box value where the model states
        the output again (the reversion PY4d answers). The bound: returns are at most tir4b.ROUTE_RETURNS (its stated source), so
        (a)'s acts are at most 1 + ROUTE_RETURNS an answer, one per conclusion. (b) has no latch: its never-twice-on-one stands."""
        self.reader_counts['returns seen'] += 1
        if self.check and self.acted:
            self.acted = False
            self.reader_counts['re-armed: one check act after a return'] += 1

    def applied(self, kind, info):
        """The driver applied one of this reader's acts (tir4b.Rollout.take_stream_action, after the cut): the act is committed here,
        never at the next line or the next rebuild (the one-act latch of (a), (b)'s "never twice on one", V3's bound and V1's close
        all count applied acts only; docs/failures.md S21). `kind` 'close' or 'step back'; `info` the finding's info."""
        key = str((info or {}).get('stated') or '').strip()
        want = 'step back and steer' if kind != 'close' else None
        for n, off in enumerate(self.offered):
            if (want is None and off.get('key') is None) or (want is not None and off.get('key') == key):
                del self.offered[n]
                break
        else:   # applied with no offer of this reader's on record (an act built elsewhere): committed from its info
            off = dict(what=want or 'close', check=bool(self.check), key=key if want else None, expect=None)
        self._commit(off)
        self.reader_counts[f'applied: {off["what"]}'] += 1

    def reset(self, stream):
        super().reset(stream)
        self.fence = False
        self.last_call = None
        for off in self.offered:   # the text was rebuilt and the driver did not apply it: void
            self.reader_counts[f'offered, not applied: {off["what"]}'] += 1
        self.offered = []

    def proved_false(self, got):
        """True when `got` equals (the set's `==`) a value this answer was already stepped back on."""
        return any(cruxeval_equal(w, got) for w in self.wrong)

    def slot_at(self, line):
        """V2 / V3: (sep, form) when the unfinished line `line` (the text of the line being written, no line end) opens the output
        slot of the question's own call, else (None, why): `stated` itself asked of the line with the box value's repr written into
        the slot (`sep`, a space, between them unless the line ends in a space), and only a read whose value is the box repr standing
        after the line's own text counts. So every refusal of the reader holds at the slot (another call, an example, a condition, a
        pattern, a word of the question, a value an example gives), with the box value as the value. Nothing is executed."""
        if self.prog is None:
            return None, 'no program and call'
        if self.value is UNREAD:
            return None, 'no usable box value'
        if self.fence or line.lstrip().startswith('```') or line.count('```') % 2 == 1:
            return None, 'in a fence'
        sep = '' if not line or line[-1].isspace() else ' '
        box = str(self.record.get('value_repr'))
        value, at, form = stated(line + sep + box, self.prog[1], last_call=self.last_call, slot_words=self.slot_words,
                                 examples=self.examples)
        if value is None:
            return None, at
        if at < len(line) + len(sep) or value != box:
            return None, 'the box value would not stand alone in the slot'
        return sep, form

    def prime(self, text):
        self.fence = text.count('```') % 2 == 1

    def line(self, stream, start, i, text, new):
        fenced = self.fence or text.lstrip().startswith('```')
        if text.count('```') % 2 == 1:
            self.fence = not self.fence
        last, calls = self.last_call, calls_in(text)
        if calls:
            self.last_call = calls[-1][1]
        if not text.strip() or stream.decode([stream.tokens[i]]).count('\n') > 1:
            self.last_call = None   # a blank line ends the paragraph: a call named in it is no longer what `the output` speaks of
        if not new:
            return None
        c = self.reader_counts
        # an offer stays open until the driver applies it (applied()) or a rebuild voids it (reset()): the request can go on past
        # the offered line before the driver takes the action at its end (docs/failures.md S21)
        close_next, self.close_next = self.close_next, False   # V1: only the first finished line after the applied steer
        expect, self.expect = self.expect, None
        own, self.software_line = not self.software_line, False
        if close_next and expect is not None and text.strip() != expect.strip():
            c['V1 no close: the line after the cut is not the steered line'] += 1
            close_next = False
        if not own and not close_next:
            # the line the applied steer is on holds software's tokens: no stated value is read from it (docs/failures.md S22: (a)
            # closed on its own steered value, py2gen-151#1); V1's close on that line is its own explicit act (--code-steer-close)
            c['not read: the line holds the value software steered'] += 1
            return None
        if fenced:
            if close_next:
                c['V1 no close: the line after the steer is in a fence'] += 1
            return None
        prog = self.prog
        if prog is None:
            return None
        value, at, form = stated(text, prog[1], last_call=last, slot_words=self.slot_words, examples=self.examples)
        if value is None:
            if at not in ('no statement of the output',):
                c[f'not read: {at}'] += 1
            if close_next:
                c[f'V1 no close: the steered line is not read ({at})'] += 1
            return None
        c[f'read: {form}'] += 1
        if self.value is UNREAD:
            c['declined: no usable box value'] += 1
            return None
        if not (self.check or self.steer):
            return None   # V2 alone (--code-raise): the reader keeps its state for the slot reader and acts on nothing
        got = _value(value)
        info = dict(code_check='check' if self.check else 'steer', line=text.strip()[:300], stated=value[:200],
                    box=str(self.record.get('value_repr'))[:200], form=form, program=self.record.get('program'))
        if cruxeval_equal(self.value, got):
            c['equal'] += 1
            if close_next:   # V1: the steered line read whole and equal to the box value: the close (a) makes, through the gate
                ok, why = self.gate(value) if self.gate is not None else (False, 'no gate')
                if not ok:
                    c['V1 no close: the trust gate'] += 1
                    return None
                self.offered.append(dict(what='close after the steer', check=False))
                c['held: close after the steer'] += 1
                return Finding(self.name, i, 'close', dict(back=0, info=dict(info, value=value, route=FORM, after_steer=True)))
            if not self.check or self.acted:
                return None
            if self.offered:
                c['declined: an act offered, not yet applied (one act an answer)'] += 1
                return None
            ok, why = self.gate(value) if self.gate is not None else (False, 'no gate')
            if not ok:
                c['declined: the trust gate (close)'] += 1
                return None
            self.offered.append(dict(what='close', check=True))
            c['held: close'] += 1
            return Finding(self.name, i, 'close', dict(back=0, info=dict(info, value=value, route=FORM)))
        c['differs'] += 1
        if close_next:
            c['V1 no close: the line after the steer states another value'] += 1
        key = value.strip()
        if self.check and self.acted:
            return None
        if self.check and self.offered:
            c['declined: an act offered, not yet applied (one act an answer)'] += 1
            return None
        if not self.check and any(o.get('key') == key for o in self.offered):
            c['declined: this value is offered, not yet applied'] += 1
            return None
        if not self.check and not self.repeat and (key in self.steered or self.n_steers >= MAX_ACTS):
            c['declined: this value was stepped back on, or the cap'] += 1   # (b) as measured: keyed by the stated text
            return None
        if not self.check and self.repeat:
            if self.n_steers >= MAX_ACTS:   # V3's bound: MAX_ACTS step backs an answer; at the bound the model's text stands
                c['V3 declined: the bound (MAX_ACTS step backs an answer)'] += 1
                return None
            if key in self.steered or (got is not UNREAD and self.proved_false(got)):
                c['V3: a value proved false restated, stepped back on again'] += 1
        # the step back: to the token holding the value's first character; the text of that token before the value goes back with it
        line_start = len(stream.decode(stream.tokens[:start]))
        ch = line_start + at
        cut = self._token_at(stream, ch, i)
        upto = stream.decode(stream.tokens[:i + 1])
        lead = upto[len(stream.decode(stream.tokens[:cut])):ch]
        steer_text = lead + self.record['value_repr']
        if self.close_after and not self.check:
            # V1: the rest of the model's own line after the stated literal, through the line-end token, carried in the plan
            if text[at:at + len(value)] != value or upto[ch:ch + len(value)] != value:
                c['declined: V1, the stated literal is not where the reader read it'] += 1
                return None
            steer_text += upto[ch + len(value):]
        if self.spell is not None and not self.spell(steer_text):
            c['declined: the channel cannot spell the box value'] += 1
            return None
        self.offered.append(dict(what='step back and steer', check=self.check, key=key,
                                 expect=text[:at] + self.record['value_repr'] + text[at + len(value):] if self.close_after else None))
        c['held: step back and steer'] += 1
        steer = (steer_text, KIND, f'f({prog[1]})'[:200], self.record['value_repr'])
        return Finding(self.name, i, 'step back', dict(back=i + 1 - cut, steer=steer, info=info))

    @staticmethod
    def _token_at(stream, ch, i):
        lo, hi = 0, i
        while lo < hi:
            mid = (lo + hi) // 2
            if len(stream.decode(stream.tokens[:mid + 1])) > ch:
                hi = mid
            else:
                lo = mid + 1
        return lo


class BlockParse(_Lines):
    """PY8: a ```python block the model closes in its thinking, parsed by ast.parse (nothing runs); counted, never acts."""
    name = 'block_parse'
    acts = False
    condition = 'a fenced Python block closed in the thinking'

    def __init__(self):
        self.reader_counts = Counter()
        self.block = None   # (tag, [lines]) while a block is open

    def reset(self, stream):
        super().reset(stream)
        self.block = None

    def prime(self, text):
        self.block = None
        for ln in text.split('\n')[:-1]:
            self._line(ln, False)

    def _line(self, text, new):
        s = text.strip()
        if self.block is None:
            if s.startswith('```') and s.count('```') == 1:
                self.block = (s[3:].strip().lower(), [])
            return
        if s.startswith('```'):
            tag, body = self.block
            self.block = None
            if new and tag in PY_TAGS:
                ok = parses_python('\n'.join(body) + '\n')
                self.reader_counts['blocks'] += 1
                self.reader_counts['parsed' if ok else 'does not parse'] += 1
            return
        self.block[1].append(text)

    def line(self, stream, start, i, text, new):
        self._line(text, new)
        return None


def for_rollout(rollout, check=False, steer=False, spell=None, close_after=False, repeat=False):
    """The CodeCheck of one answer: the question's text and the row's box record (tir4b's arm.code_box), nothing else of the row.
    It is kept on the rollout (`code_reader`): the planner asks its slot reader (V2, V3) at a trigger, after the service's stream
    has read every token before it (mip_channel: an answer's readers and asks run in the order the shim sent them). A fork's first
    act applied outside the reader (fork_probe, kind code) is committed by `seed` from the rollout's `code_seed`."""
    row = rollout.row or {}
    record = (getattr(rollout.arm, 'code_box', None) or {}).get(row.get('id'))
    question = row.get('question') or ''

    def gate(value):
        from tools.igc.trust_gate import program_act_allowed
        return program_act_allowed('close', question, value, record)
    det = CodeCheck(question, record, check=check, steer=steer, gate=gate, spell=spell, close_after=close_after, repeat=repeat)
    seed = getattr(rollout, 'code_seed', None)
    if seed is not None:
        det.seed(seed['stated'], close_next=seed.get('close_next', False), expect=seed.get('expect'))
    try:
        rollout.code_reader = det
    except AttributeError:
        pass
    return det


def audit(records, box):
    """Every touch of --code-check / --code-steer, checked again against the box (a fresh read of the record): per answer that
    ended right and wrong, the steered values right / wrong and the closes on a value equal / not equal to the box's."""
    out = {k: dict(steered_right=0, steered_wrong=0, closes_equal=0, closes_not_equal=0, answers=0, closes_after_steer=0,
                   closes_reply_equal=0, closes_reply_differs=0, returns_false=0, returns_not_false=0,
                   ban_steps=0, bans_false=0, bans_not_false=0, ban_answers=0, ban_token_taken=0)
           for k in ('right', 'wrong')}
    for rec in records:
        side = out['right' if rec.get('right') else 'wrong']
        side['answers'] += 1
        record = box.get(rec.get('id'))
        v = box_value(record)
        for e in rec.get('events') or ():
            if e.get('kind') == 'steered value' and e.get('what') in (KIND, RAISE_KIND, SUPPRESS_KIND) and e.get('done'):
                got = _value(str(e.get('value')))
                ok = v is not UNREAD and got is not UNREAD and same_value(got, v)
                side['steered_right' if ok else 'steered_wrong'] += 1
            elif e.get('kind') == 'verified candidate close' and e.get('route') == FORM:
                got = _value(str(e.get('value')))
                ok = v is not UNREAD and got is not UNREAD and cruxeval_equal(v, got)
                side['closes_equal' if ok else 'closes_not_equal'] += 1
                # the reply's value beside the closed value (S22: py2gen-151#1 wrote its pre-steer value after the close)
                reply = code_value(str(rec.get('text') or ''))
                side['closes_reply_equal' if reply is not UNREAD and got is not UNREAD and cruxeval_equal(got, reply)
                     else 'closes_reply_differs'] += 1
                if e.get('after_steer'):
                    side['closes_after_steer'] += 1
            elif e.get('kind') == RETURN_KIND:   # PY4d: the value sent back as false, checked again: not equal to the box's
                got = _value(str(e.get('stated')))
                ok = v is not UNREAD and got is not UNREAD and not cruxeval_equal(v, got)
                side['returns_false' if ok else 'returns_not_false'] += 1
        bans = [e for e in rec.get('events') or () if e.get('kind') == BAN_KIND]
        side['ban_answers'] += bool(bans)
        for e in bans:   # PY4e: every spelling banned, read again: a literal not equal to the box value (else the stop finding)
            side['ban_steps'] += 1
            side['ban_token_taken'] += bool(e.get('chosen_banned'))
            for f in e.get('banned') or ():
                got = _value(str(f))
                ok = v is not UNREAD and got is not UNREAD and not cruxeval_equal(v, got)
                side['bans_false' if ok else 'bans_not_false'] += 1
    return out
