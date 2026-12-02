"""tool_steer.py: MIP-Tools TL4 (`--tool-open`, F1: the call not made) and TL5 (`--tool-trust`, F2: the result not trusted; ruling 3)
(docs/plans/2026-12-02-modules-master-plan.md, section TL; the draft docs/plans/2026-12-01-mip-tools-mcp-plan.md). CPU; built
2026-12-02 from the cases' statements, before TL3's first pass: no row was read to write it, and its reach comes from TL3.

**The quantity a line names** (both flags read it the same way, `read_quantity`). At a place where the model is about to state a value
(the line, in the thinking, ends at `=` or at a value word `is` / `equals` / `gives` / `makes` / `yields` / `becomes`, the words
relation_put reads as `=`), the text of the line before that place (the clause) names a quantity a row's tool returns when:
- `lookup`: the clause names exactly one entry and exactly one field. The entries are the register's names that the question writes
  out (the tool's domain, read from the register's keys only, never its values) and the entries the model's own calls named; the
  fields are the `field` argument's `enum` in the tool's schema. Only the part of the clause after its last digit counts (`Zorvik has
  117 berths, so Zorvik's berths is`), and that part holds no operator (`+ - * / ^ x ÷ ·`, `\\times`, `\\cdot`, `\\div`, `\\frac`) and
  no word that names an operation or an aggregate (OPERATION_WORDS): a quantity named with one is computed from the field, not the
  field (`twice Zorvik's berths is`, `Zorvik's berths plus Quelmouth's is`).
- `calc`: the clause ends in an expression `calc` takes (integers, `+ - * /`, parentheses; `\\times`, `\\cdot`, `\\div` and `$` read as
  their ASCII forms) with at least one operation, standing whole: it starts at a digit or `(` after the line's start, a space, `=`,
  `:`, `,` or `$`, never after another operator, a digit or a letter glued to it (`2(3+4) =` is not `(3+4)`).
Two quantities, or none: nothing.

**TL4, `--tool-open {bias,force}` (F1).** The condition, stated without a set: a row brings tools; in the thinking the model is about
to state a value (the first token of a number after `=` or a value word) for a quantity a listed tool returns (above) that no call of
this answer has returned yet, and no call is open. The act: a step back to the start of that line (the number and the line that led
to it go, as MIP-Search steps back before a guessed name: going on from a guess is already a dirty decoding), and at that line start
the call's opening token alone, read from the chat template (tool_dispatch.CallGrammar.open_mark, one token on the 4B; a template whose
opening is not one token gets no TL4: counted off), no sentence:
- `force`: the opening token steered as the next token (plan kind `tool open`, a one-token DAG, mode force); the model writes the call.
- `bias`: a logit bias on the opening token for that one step (plan kind `tool bias`). **Its size** (written before the build, from the
  logit scale): b = ln(p_top / p_open), where p_top is the probability of the model's most probable token and p_open that of the
  opening token, both under the raw softmax at that very step (the `tokprob` signal of the line's first token, which was sampled at
  the same position after the same text: the step the bias acts on; the opening token is in the detector's `watch` so its probability
  comes with every token). Where both are read and applied (third_party/llama.cpp/README.md, "Protocol" and "How they are read"):
  tokprob is the softmax over the logits at the head of the chain, in the shim's `apply` before any plan, at temperature 1; a plan's
  `bias` (S4) is a finite logit the shim adds in the same `apply`, before penalties, temperature and the filters. So after the bias
  the opening token's logit equals the model's first choice at that point of the chain: its probability is at least the top
  candidate's, and no more than that; a larger bias would be a force by another name. The model still decides. (That the live shim
  reads tokprob and applies the bias at that same point is to be confirmed by TL4's fork test; repeat penalties come after both.) Not offered when p_open is not read (no `w`, not in the top), reads 0 (b would be infinite: a force),
  or already is the first choice (b <= 0: nothing to raise). Without tokprob the bias form is off (`needs`: the stream reports
  `signal not available: tokprob`), and the force form needs no signal. The request's seed is not changed by the act.
  Under `--inline-calc` the `=` reader's plan for a calc expression is hard at that number, so the arbiter declines TL4's step back
  there (stream_detect.Arbiter rule 4b): the `=` reader's value comes first; TL4's calc reach is where the `=` reader puts nothing.
Once per quantity an answer (an applied offer is not made again; the model's refusal of a bias stands; an offer the arbiter
declined may come at the quantity's next statement); no other cap. Counted: every offer, applied, the
opening taken (the token at the cut is the opening), the call that followed (ok, malformed, tool error), and F5 (an opened call on a
row whose `needs_tool` is false: the label is read by the record only, never by the detector). Class of the act: no value (the run
of the tool is TL1's, whose class of an answer that copies a tool's result is still open).

**TL5, `--tool-trust` (F2, ruling 3: decided, not researched).** Where the model, after a tool's reply with an exact result, writes the
same quantity again in its thinking (the clause names it, above) and is about to state its value (the line ends at `=` or a value
word), the result's value is steered there as MIP-Math steers a value: a soft plan (` VALUE`; a word written there is the model's
own, only a number that starts there must be the result), mode force (the shim raises the model's candidates that spell it, else
inserts and forces it; the shim's `did` records which, `kinds` on the `steered value` event of what `tool result`). Exact results only:
`calc`'s value and `lookup`'s field, when the result is an integer (a fraction has several true notations and the choice among them
is the model's; not steered in this build, counted). Every steered value is checked again in the record from the call's logged
arguments, not from the reply string (calc: the expression evaluated anew with `fractions`; lookup: the register's field), split by
answers that finished right and wrong; a wrong value is the finding that stops the mechanism. Never a close, never a write, never in
the final answer (ruling 8). **Every thinking section is thinking** (advisor, 2026-12-02, after TL3: the 4B made all 19 of its calls
natively in the reply after `</think>`, and after each tool's turn the template opened a new thinking, 2-5 sections an answer, where
the model restates the result): TL5 acts in the first thinking and in a thinking the template reopened after a tool's turn (the text
after the last `</think>` holds the tool turn's own tail, `place_at`), never in the reply text between a `</think>` and its call, nor
in the final answer after the last `</think>`. Every other mechanism of the planner stays in the first thinking.
`tool_calls.restated` counts restatements by section in every arm: `think` (the first), `reopened think`, `answer` (any text after a
`</think>` that no tool's turn reopened).

Engine points: the tokenizer and chat template (the opening token, the call's grammar), the token stream, the logits before the
sampler (bias), the sampler chain (force, raise). Model-dependent: the opening token and the call's grammar, read from the template,
never by model name. Without optional signals: TL4 force and TL5 run on the token stream alone; TL4 bias is off.

read_quantity(clause, q) -> dict | None;  Quantities(dispatcher, question);  ToolOpen(q, open_id, close_id, log, mode);
result_at(text, dispatcher, question, log) -> (key, value) | None;  recheck(key, log, register) -> bool | None;
restatements(text, q, log, think_close) -> Counter;  place_at(text, pos) -> 'think' | 'reopened think' | 'answer'
"""
import ast
import math
import re
from collections import Counter
from fractions import Fraction

from tools.igc import tool_dispatch as td
from tools.igc.stream_detect import Detector, Finding

OPEN_KIND = 'tool open'      # plan kind: the call's opening token forced (TL4 force)
BIAS_KIND = 'tool bias'      # plan kind: a bias on the opening token for one step (TL4 bias)
RESULT_KIND = 'tool result'  # plan kind: a tool's exact result steered where the model restates its quantity (TL5)

# The English names of the four operations, of their results, of a multiple or a part, and of an aggregate: a quantity named with
# one of them is computed from a field, not the field itself (fixed from the words of arithmetic before any row was read).
OPERATION_WORDS = ('plus', 'minus', 'times', 'multiplied', 'divided', 'over', 'sum', 'total', 'difference', 'product', 'quotient',
                   'ratio', 'twice', 'double', 'triple', 'half', 'third', 'quarter', 'more', 'less', 'fewer', 'combined', 'together',
                   'altogether', 'average', 'mean', 'per', 'percent', 'remaining', 'left', 'increase', 'decrease')
# The words a clause naming a field may hold besides the entry and the field: articles, possessives, `of`, connectives that begin a
# restatement, and the nouns that name a field's value as such (fixed from English grammar before any row was read). Anything else
# (an inflected operation `doubled`, `rounded`, a qualifier `former`, `expected`) makes the clause not the plain field.
FRAME_WORDS = frozenset(('a', 'an', 'the', 'of', 's', 'its', 'their', 'so', 'thus', 'hence', 'therefore', 'then', 'now', 'here',
                         'and', 'that', 'this', 'which', 'value', 'number', 'count', 'field', 'entry', 'register', 'text'))
_OP_WORD = re.compile(r'(?<![A-Za-z])(?:%s)(?![A-Za-z])' % '|'.join(OPERATION_WORDS), re.I)
_OP_SYMBOL = re.compile(r'[+\-*/^×÷·−%]|\\(?:times|cdot|div|frac|pm|mp)')
# the place a value is stated: `=` (not `<=`, `>=`, `==`, `!=`, `:=`) or a word read as `=` (relation_put._WORD), then spaces or `$`
TRIGGER_END = re.compile(r'(?:(?<![<>=!:])=|(?<![A-Za-z])(?:is|equals|gives|makes|yields|becomes))[\s$]*$')
_LATEX = ((r'\left', ''), (r'\right', ''), (r'\times', '*'), (r'\cdot', '*'), (r'\div', '/'), ('×', '*'), ('·', '*'), ('÷', '/'),
          ('−', '-'), (r'\(', ''), (r'\)', ''), (r'\[', ''), (r'\]', ''), (r'\,', ''), (r'\!', ''), ('$', ''), ('{', '('), ('}', ')'))


def _ascii(text):
    for a, b in _LATEX:
        text = text.replace(a, b)
    return text


def canon(expression):
    """The structure of an expression `calc` takes (ast.dump of its tree; parentheses and spaces do not change it), or None."""
    text = _ascii(expression).strip()
    if not text:
        return None
    try:
        td.calc_value(text)
        return ast.dump(ast.parse(text, mode='eval').body)
    except (td.ToolError, SyntaxError, ValueError, RecursionError):
        return None


def _calc_suffix(clause):
    """(the expression as written in ASCII, its canon) when the clause ends in a whole expression `calc` takes with an operation."""
    line = _ascii(clause).rstrip()
    for s in range(len(line)):
        if not (line[s].isdigit() or line[s] == '('):
            continue
        if s > 0:
            prev = line[s - 1]
            before = line[:s].rstrip()
            if prev.isspace():
                if before and (before[-1] in '+-*/^(.%' or before[-1].isdigit()):
                    continue
            elif prev not in '=:,':
                continue
        text = line[s:].strip()
        try:
            tree = ast.parse(text, mode='eval').body
        except (SyntaxError, ValueError, RecursionError):
            continue
        if not isinstance(tree, ast.BinOp):
            continue
        c = canon(text)
        if c is not None:
            return text, c
    return None


def _mentions(text, names, case):
    flags = 0 if case else re.I
    out = []
    for n in names:
        pat = r'(?<![A-Za-z0-9])' + r'[\s_]+'.join(re.escape(w) for w in re.split(r'[\s_]+', str(n).strip()) if w) + r'(?![A-Za-z0-9])'
        for m in re.finditer(pat, text, flags):
            out.append((m.start(), m.end(), n))
    return out


class Quantities:
    """What a row's tools return, read from the dispatcher's schemas and the question: `calc` (offered or not); `lookup`'s entry
    argument, its field enum, and the register's names the question writes out (names only)."""

    def __init__(self, dispatcher, question):
        self.calc = 'calc' in dispatcher.schemas
        self.entry_key, self.fields, self.names = None, (), ()
        if 'lookup' in dispatcher.schemas:
            params = dispatcher.schemas['lookup'][0]
            self.entry_key = next((k for k in params.get('required', ()) if k != 'field'), None)
            enum = ((params.get('properties') or {}).get('field') or {}).get('enum')
            self.fields = tuple(str(f) for f in enum) if isinstance(enum, list) else ()
            register = (dispatcher.data or {}).get('register') or {}
            self.names = tuple(n for n in register if _mentions(question or '', [n], True))

    def entries(self, log):
        """The register's names the question writes out and those the model's own calls named."""
        seen = list(self.names)
        for e in log or ():
            if e.get('tool') == 'lookup' and isinstance(e.get('arguments'), dict) and self.entry_key:
                n = e['arguments'].get(self.entry_key)
                if isinstance(n, str) and n and n not in seen:
                    seen.append(n)
        return seen


def read_quantity(clause, q, log=(), word=False):
    """The quantity the clause names (module docstring): dict(tool='lookup', entry, field, key) or dict(tool='calc', expression,
    canon, key); None for none, or for two. `word`: the clause ends at a value word (`is`, ...), not at `=`."""
    if q.entry_key and q.fields:
        # the clause's last part: after its last digit and its last sentence or clause mark
        tail_at = max([m.end() for m in re.finditer(r'\d|[,;:.!?](?=\s|$)', clause)], default=0)
        tail = clause[tail_at:]
        ents = _mentions(tail, q.entries(log), True)
        fields = _mentions(tail, q.fields, False)
        if ents or fields:
            if len({n for _, _, n in ents}) != 1 or len({n for _, _, n in fields}) != 1:
                return None
            if _OP_SYMBOL.search(tail) or _OP_WORD.search(tail):
                return None
            rest = tail
            for a, b, _ in sorted(ents + fields, reverse=True):
                rest = rest[:a] + ' ' + rest[b:]
            # an allow-list, not a deny-list: every other word is one of FRAME_WORDS (an inflected operation, `doubled`, `squared`,
            # `rounded`, would read as the plain field under any list of operation words)
            if any(w.lower() not in FRAME_WORDS for w in re.findall(r'[A-Za-z]+', rest)):
                return None
            entry, field = ents[0][2], fields[0][2]
            return dict(tool='lookup', entry=entry, field=field, key=f'lookup: {entry} / {field}')
    if q.calc:
        got = _calc_suffix(clause)
        if got is not None:
            if word:   # `the number of terms in 3 + 4 is`: the expression is the object of a preposition, not the subject
                from tools.igc.relation_put import _OBJECT_OF   # relation_put.subject_of_word's own rule
                line = _ascii(clause).rstrip()
                lead = line[:line.rfind(got[0])].rstrip().rstrip('(').rstrip()
                if _OBJECT_OF.search(lead):
                    return None
            return dict(tool='calc', expression=got[0], canon=got[1], key=f'calc: {got[0]}')
    return None


def answered(quantity, q, log):
    """The logged answer of this quantity: (its key, the result) of the last `ok` call that returned it, or None. Several calls with
    different results (not expected: the tools are pure) give None."""
    hits = []
    for e in log or ():
        if e.get('kind') != 'ok' or not isinstance(e.get('arguments'), dict):
            continue
        a = e['arguments']
        if quantity['tool'] == 'lookup' and e.get('tool') == 'lookup' and q.entry_key:
            if a.get(q.entry_key) == quantity['entry'] and str(a.get('field')) == quantity['field']:
                hits.append((f"lookup: {a[q.entry_key]} / {a['field']}", str(e.get('result'))))
        elif quantity['tool'] == 'calc' and e.get('tool') == 'calc':
            if canon(str(a.get('expression') or '')) == quantity['canon']:
                hits.append((f"calc: {a['expression']}", str(e.get('result'))))
    if not hits or len({r for _, r in hits}) != 1:
        return None
    return hits[-1]


def call_open(text, g):
    """True when the text holds a call opened and not closed."""
    return text.rfind(g.open_mark) > text.rfind(g.close_mark)


_INT = re.compile(r'-?\d+')


def result_at(text, dispatcher, question, log, counts=None):
    """TL5: (key, value) to steer at the end of `text` (the thinking so far, ending at `=` or a value word): the clause of its last line
    names a quantity a logged `ok` call returned, with an integer result. None otherwise. `counts`: a Counter of reasons."""
    counts = counts if counts is not None else Counter()
    line = text[text.rfind('\n') + 1:]
    m = TRIGGER_END.search(line)
    if m is None or call_open(text, dispatcher.g):
        return None
    q = Quantities(dispatcher, question)
    quantity = read_quantity(line[:m.start()], q, log, word=not m.group(0).startswith('='))
    if quantity is None:
        return None
    got = answered(quantity, q, log)
    if got is None:
        return None
    counts['held: a returned quantity restated'] += 1
    key, value = got
    if not _INT.fullmatch(value):
        counts['declined: not an integer result'] += 1
        return None
    return key, value


def recheck(key, log, register):
    """TL5's check again of a steered value, from the logged arguments of the call it names (not from the reply string): calc's
    expression evaluated anew with `fractions` (each integer a Fraction, the four operations only); lookup's field from the register.
    The value, spelled, or None when the call is not in the log or cannot be read again."""
    for e in log or ():
        if e.get('kind') != 'ok' or not isinstance(e.get('arguments'), dict):
            continue
        a = e['arguments']
        if e.get('tool') == 'calc' and key == f"calc: {a.get('expression')}":
            expr = _ascii(str(a['expression']))
            if not re.fullmatch(r'[\d\s+\-*/()]+', expr):
                return None
            try:
                v = eval(re.sub(r'\d+', lambda d: f'Fraction({d.group()})', expr), {'Fraction': Fraction, '__builtins__': {}})  # noqa: S307 - digits, operators and parentheses only
            except (ZeroDivisionError, SyntaxError):
                return None
            return str(v.numerator) if v.denominator == 1 else f'{v.numerator}/{v.denominator}'
        if e.get('tool') == 'lookup':
            others = [k for k in a if k != 'field']
            if len(others) == 1 and key == f"lookup: {a[others[0]]} / {a.get('field')}":
                try:
                    return str((register or {})[a[others[0]]][a['field']])
                except (KeyError, TypeError):
                    return None
    return None


def _reopen_mark():
    """The tail of the tool's turn the driver writes (tir4b.TOOL_TURN after its body): the template's close of the tool's turn and its
    opening of the next assistant turn's thinking. Read from the driver's own string, never written here a second time."""
    from tools.igc.tir4b import TOOL_TURN
    return TOOL_TURN[TOOL_TURN.index('{}') + 2:]


def place_at(text, pos, think_close='</think>'):
    """The section `pos` of `text` (the answer's text, the prompt's opening of the thinking not in it) stands in: 'think' (the first
    thinking: no `</think>` before it), 'reopened think' (a thinking the template opened after a tool's turn: the tool turn's tail
    stands between the last `</think>` before `pos` and `pos`), 'answer' (any other text after a `</think>`: the reply before its call,
    the final answer)."""
    close = text.rfind(think_close, 0, pos)
    if close < 0:
        return 'think'
    return 'reopened think' if text.find(_reopen_mark(), close, pos) >= 0 else 'answer'


def in_thinking(text, think_close='</think>'):
    """True when the end of `text` stands in a thinking section, the first or one reopened after a tool's turn."""
    return place_at(text, len(text), think_close) != 'answer'


def restatements(text, dispatcher, question, log, think_close='</think>'):
    """The record's count of every place the text restates a returned quantity before a number (F2 read in any arm): by section
    (place_at: the first thinking and a thinking reopened after a tool's turn, where TL5 steers; the answer, where nothing is
    steered) and whether the number written there is the result."""
    c = Counter()
    q = Quantities(dispatcher, question)
    for m in re.finditer(r'(?:(?<![<>=!:])=|(?<![A-Za-z])(?:is|equals|gives|makes|yields|becomes))[ \t$]*(-?\d+(?:/\d+)?)', text):
        start = text.rfind('\n', 0, m.start()) + 1
        before = text[:m.start()]
        if call_open(before, dispatcher.g):
            continue
        quantity = read_quantity(text[start:m.start()], q, log, word=not m.group(0).startswith('='))
        if quantity is None:
            continue
        got = answered(quantity, q, log)
        if got is None:
            continue
        place = place_at(text, m.start(), think_close)
        c[f"{place}: {'same' if m.group(1) == got[1] else 'other'} value"] += 1
    return dict(c)


class ToolOpen(Detector):
    """TL4 (module docstring). One finding a quantity: a step back of the line, with the opening forced or biased."""
    name = 'tool_open'
    phases = ('think',)
    acts = True
    latch = False   # one offer a quantity, kept across windows by `offered`; a declined offer does not silence the next quantity
    condition = ('in the thinking, a number about to be stated (after `=` or a value word) for a quantity a listed tool returns that '
                 'no call has returned yet, no call open')

    def __init__(self, q, open_id, close_id, log, mode='force', acted=None):
        # acted(key) -> bool: the driver applied an offer of this quantity (an event `tool open` in the answer's record); an offer
        # the arbiter or the driver did not apply may be made again. None: every offer counts as applied (tests of the detector alone)
        if mode not in ('bias', 'force'):
            raise ValueError('--tool-open: bias or force')
        self.q, self.open_id, self.close_id, self.log, self.mode = q, open_id, close_id, log, mode
        self.needs = ('tokprob',) if mode == 'bias' else ()
        self.watch = (open_id,) if mode == 'bias' else ()
        self.reader_counts = Counter()
        self.acted = acted
        self.offered = set()     # the quantities offered in this answer (survives a rebuild)
        self.pending, self.offer_rebuilds = None, None
        self._line()

    def _line(self):
        self.line_start, self.line_sig, self.line_clean, self.next_line, self.opened = None, None, True, False, 0

    def reset(self, stream):
        if self.pending is not None:
            self._settle(stream)
        self._line()

    def _settle(self, stream):
        if stream.rebuilds != self.offer_rebuilds:
            self.reader_counts['applied'] += 1
        else:
            self.reader_counts['offered, not applied'] += 1
        self.pending = None

    def feed(self, stream, i, new):
        t = stream.tokens[i]
        if t == self.open_id:
            self.opened += 1
        elif t == self.close_id:
            self.opened = max(0, self.opened - 1)
        piece = stream.decode([t]) if stream.decode is not None else ''
        sig = stream.sig.get('tokprob') if new and stream.sig else None
        if self.line_start is None or self.next_line:
            self.line_start, self.line_sig, self.line_clean, self.next_line = i, sig, True, False
        if '\n' in piece:
            if piece.endswith('\n'):
                self.next_line = True
            else:   # a token that holds a newline and the next line's first characters: that line starts inside it
                self.line_start, self.line_sig, self.line_clean = i, None, False
            return None
        if not new or self.opened:
            return None
        head = piece.lstrip(' $')
        if not head or not (head[0].isdigit() or head[0] in '-−'):
            return None
        line = stream.decode(stream.tokens[self.line_start:i])
        line = line[line.rfind('\n') + 1:]
        m = TRIGGER_END.search(line)
        if m is None:
            return None
        log = self.log()
        quantity = read_quantity(line[:m.start()], self.q, log, word=not m.group(0).startswith('='))
        if quantity is None:
            return None
        self.reader_counts['read: a quantity before a number'] += 1
        if answered(quantity, self.q, log) is not None:
            self.reader_counts['held: returned already (TL5)'] += 1
            return None
        key = quantity['key']
        if key in self.offered and (self.acted is None or self.acted(key[:200])):
            self.reader_counts['declined: offered before in this answer'] += 1
            return None
        self.offered.add(key)
        self.reader_counts[f"held: {quantity['tool']}"] += 1
        if not self.line_clean:
            self.reader_counts['declined: the line starts inside a token'] += 1
            return None
        info = dict(tool_open=self.mode, tool=quantity['tool'], quantity=key[:200], line=line.strip()[:240])
        if self.mode == 'force':
            steer = (stream.decode([self.open_id]), OPEN_KIND, key[:200], stream.decode([self.open_id]))
        else:
            b, why = bias_size(self.line_sig, self.open_id)
            if b is None:
                self.reader_counts['declined: ' + why] += 1
                return None
            info.update(bias=round(b, 6))
            steer = ('', BIAS_KIND, key[:200], f'{b:.6f}')
        if self.pending is not None:
            self._settle(stream)
        self.pending, self.offer_rebuilds = key, stream.rebuilds
        self.reader_counts[f'held: open ({self.mode})'] += 1
        return Finding(self.name, i, 'step back', dict(back=i + 1 - self.line_start, steer=steer, info=info))


def bias_size(sig, open_id):
    """(b, None) with b = ln(p_top / p_open) at the step `sig` (tokprob of the token sampled there) describes, or (None, why)."""
    if not sig or not sig.get('top'):
        return None, 'no tokprob at the line start'
    p_top = float(sig['top'][0][1])
    p_open = (sig.get('w') or {}).get(open_id)
    if p_open is None:
        p_open = next((float(p) for t, p in sig['top'] if t == open_id), None)
    if p_open is None:
        return None, "the opening token's probability is not read"
    if p_open <= 0:
        return None, "the opening token's probability reads 0"
    b = math.log(p_top / float(p_open))
    if not b > 0:
        return None, "the opening token is already the model's first choice"
    return b, None


def open_token(tokenizer, g):
    """The id of the call's opening mark when the tokenizer writes it as one token, else None."""
    if g is None:
        return None
    try:
        ids = tokenizer.encode(g.open_mark, add_special_tokens=False)
    except TypeError:
        ids = tokenizer.encode(g.open_mark)
    return ids[0] if len(ids) == 1 and tokenizer.decode(ids) == g.open_mark else None
