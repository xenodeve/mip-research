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
      only.
  (b) `--code-steer`: at every stated output that differs from the box value, the same step back and steer (never on a value
      equal to the box's: the model already wrote it; never twice on one stated value; at most stream_readers.MAX_ACTS an answer).
      Never a close.
  (c) `--code-answer`: the question answered by software at once (tir4b.Rollout.code_answer_at_start): the thinking closed
      empty and the final answer written in the set's own declared form (`answer_text`), class written by software, sub-label
      software_computation, as --system-route (a) does for a fixed computation.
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

PY8, `--block-parse` (BlockParse): a ```python block the model closes in its thinking is parsed by `suite_score.parses_python`
(`ast.parse`, nothing runs; SY1's census used the same function); counted, parsed or not. Acts on nothing.

Model-dependent parts (AGENTS.md, "Deep, and still for every model"): none beyond the stream's line ends; the readers read Python
notation and English phrases of the output, tried on wordings in the tests that the reader was not written from.
"""
import ast
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.igc.stream_detect import Finding  # noqa: E402
from tools.igc.stream_readers import MAX_ACTS, _Lines  # noqa: E402
from tools.igc.suite_score import UNREAD, _value, cruxeval_equal, parses_python, same_value  # noqa: E402

KIND = 'code output'      # the plan's kind and the driver's event: the box value steered (PY4 (a) unequal, (b))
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


# ---- the stream readers ---------------------------------------------------------------------------------------------------------

class CodeCheck(_Lines):
    """PY4 (a) `check` and (b) `steer` on the thinking's finished lines (see the module's docstring)."""
    name = 'code_check'
    condition = ('a finished line of the thinking states the output of the question\'s own call (`f(<input>) == v`, `the output is v`) '
                 'as a Python literal, and the question\'s program has a usable box value')

    def __init__(self, question, record, check=False, steer=False, gate=None, spell=None):
        self.question, self.record = question or '', record or {}
        self.check, self.steer = check, steer
        self.gate = gate     # gate(value text) -> (ok, why): the trust gate's `close` on the form program output; None: refused
        self.spell = spell   # spell(text) -> bool: the channel can spell the steered text; None: not checked (tests)
        self.value = box_value(self.record)
        self.reader_counts = Counter()
        self.reader_counts[f'box: {self.record.get("status") or "no record"}'] += 1
        self.acted = False          # (a): one act an answer, committed when the driver's cut comes
        self.steered = set()        # (b): the stated values already stepped back on
        self.n_steers = 0
        self.offered = None
        self.fence = False
        self.prog = program_of(self.question)
        self.slot_words = slot_words(self.question)
        self.examples = example_outputs(self.question)
        self.last_call = None       # the key of the last call f(...) named in the thinking (fenced and context lines too)

    def reset(self, stream):
        super().reset(stream)
        self.fence = False
        self.last_call = None
        off, self.offered = self.offered, None
        if off is not None:   # the cut came: the offered act was applied
            self.acted = self.acted or off['check']
            if off.get('key') is not None:
                self.steered.add(off['key'])
                self.n_steers += 1
            self.reader_counts[f'applied: {off["what"]}'] += 1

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
        if self.offered is not None:
            c[f'offered, not applied: {self.offered["what"]}'] += 1
            self.offered = None
        if fenced:
            return None
        prog = self.prog
        if prog is None:
            return None
        value, at, form = stated(text, prog[1], last_call=last, slot_words=self.slot_words, examples=self.examples)
        if value is None:
            if at not in ('no statement of the output',):
                c[f'not read: {at}'] += 1
            return None
        c[f'read: {form}'] += 1
        if self.value is UNREAD:
            c['declined: no usable box value'] += 1
            return None
        got = _value(value)
        info = dict(code_check='check' if self.check else 'steer', line=text.strip()[:300], stated=value[:200],
                    box=str(self.record.get('value_repr'))[:200], form=form, program=self.record.get('program'))
        if cruxeval_equal(self.value, got):
            c['equal'] += 1
            if not self.check or self.acted:
                return None
            ok, why = self.gate(value) if self.gate is not None else (False, 'no gate')
            if not ok:
                c['declined: the trust gate (close)'] += 1
                return None
            self.offered = dict(what='close', check=True)
            c['held: close'] += 1
            return Finding(self.name, i, 'close', dict(back=0, info=dict(info, value=value, route=FORM)))
        c['differs'] += 1
        key = value.strip()
        if self.check and self.acted:
            return None
        if not self.check and (key in self.steered or self.n_steers >= MAX_ACTS):
            c['declined: this value was stepped back on, or the cap'] += 1
            return None
        # the step back: to the token holding the value's first character; the text of that token before the value goes back with it
        line_start = len(stream.decode(stream.tokens[:start]))
        ch = line_start + at
        cut = self._token_at(stream, ch, i)
        lead = stream.decode(stream.tokens[:i + 1])[len(stream.decode(stream.tokens[:cut])):ch]
        steer_text = lead + self.record['value_repr']
        if self.spell is not None and not self.spell(steer_text):
            c['declined: the channel cannot spell the box value'] += 1
            return None
        self.offered = dict(what='step back and steer', check=self.check, key=key)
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


def for_rollout(rollout, check=False, steer=False, spell=None):
    """The CodeCheck of one answer: the question's text and the row's box record (tir4b's arm.code_box), nothing else of the row."""
    row = rollout.row or {}
    record = (getattr(rollout.arm, 'code_box', None) or {}).get(row.get('id'))
    question = row.get('question') or ''

    def gate(value):
        from tools.igc.trust_gate import program_act_allowed
        return program_act_allowed('close', question, value, record)
    return CodeCheck(question, record, check=check, steer=steer, gate=gate, spell=spell)


def audit(records, box):
    """Every touch of --code-check / --code-steer, checked again against the box (a fresh read of the record): per answer that
    ended right and wrong, the steered values right / wrong and the closes on a value equal / not equal to the box's."""
    out = {k: dict(steered_right=0, steered_wrong=0, closes_equal=0, closes_not_equal=0, answers=0) for k in ('right', 'wrong')}
    for rec in records:
        side = out['right' if rec.get('right') else 'wrong']
        side['answers'] += 1
        record = box.get(rec.get('id'))
        v = box_value(record)
        for e in rec.get('events') or ():
            if e.get('kind') == 'steered value' and e.get('what') == KIND and e.get('done'):
                got = _value(str(e.get('value')))
                ok = v is not UNREAD and got is not UNREAD and same_value(got, v)
                side['steered_right' if ok else 'steered_wrong'] += 1
            elif e.get('kind') == 'verified candidate close' and e.get('route') == FORM:
                got = _value(str(e.get('value')))
                ok = v is not UNREAD and got is not UNREAD and cruxeval_equal(v, got)
                side['closes_equal' if ok else 'closes_not_equal'] += 1
    return out
