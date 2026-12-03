"""syntax_guard.py: MIP-Syntax SY4 (`--syntax-count`, v0, count only) and SY5 (`--syntax-soft`, v1) (modules master plan, section SY;
the draft docs/plans/2026-12-01-mip-syntax-plan.md section 5; the engine choice of SY3, docs/plans/2026-12-02-sy3-grammar-engines.md).

The case, stated without any set's wording (draft section 2): a block the model writes in a language with a grammar (a tool call in the
model's own call format, a ```json block, a ```python block) leaves that language at some token: no continuation of the text written so
far is in the language. The reader marks that first token; it never marks a prefix that some continuation completes.

Three readers, each an incremental prefix check, and each tested against an oracle that is not the code under test (tools/test_syntax_guard.py):
- **Tool calls and JSON: llguidance's matcher on the token ids** (MIT, `pip install llguidance`, 1.9.1; third_party/llguidance/README.md).
  The 4B's tokenizer loads as it is (`LLTokenizer(tokenizer.json, n_vocab=248320)`: the logit row's width, 250 rows past the tokenizer's
  248,070 entries). A token is consumed with `consume_token`; the first False is the mark. A candidate is tested with `validate_tokens`,
  which leaves the state as it was (the matcher's error state is terminal). The call grammar is written from the template's own marks
  (tool_dispatch.call_grammar) and the row's schemas, never per model name, and it is no narrower than tool_dispatch.parse_call +
  the schema's types (whitespace around every mark, a string value any text up to the first value close, a typed value JSON under its
  sub-schema, or one of the template's own literals that sub-schema takes, ruling 2026-12-03, tool_dispatch.template_literals). With
  no `additionalProperties: false` a key past the schema's is taken with a string value, but a declared key is never read that way
  (its terminal excludes the declared names), so its type binds either way (an `integer` is read by the matcher as a `number`,
  widen_integers, and checked by its sub-schema at the value's close beside it); an object value's keys are taken in any order (the matcher
  reads any object there, free_key_order: llguidance's `%json` holds the schema's property order, JSON has none) and its sub-schema is
  checked at the value's close the same way. A string value's `enum` is not held (a string value
  is any text up to its close): the dispatcher's S2. The grammar takes keys in any order, so it cannot hold the
  required keys nor a key written twice (a CFG of every order is not worth it): the required keys are held beside it by
  call_state's walk (the mark lands on the token that commits the call to its end with one missing; SY5's fits refuses it too); a key
  written twice is left to the dispatcher, which counts it as F3. The JSON grammar is JSON (RFC 8259) with llguidance's general `\\u` escapes allowed and
  flexible whitespace, so every `json.dumps` form reads.
- **The independent re-check** of each banned step (SY5's gate 4): a byte-level JSON prefix automaton written here from RFC 8259
  (JsonPrefix) and a char-level reading of a call that mirrors tool_dispatch.parse_call (call_prefix). A step is banned only when the
  matcher and the re-check agree; a disagreement is counted and nothing is banned.
- **Python: the stdlib only** (`tokenize`, `compile` with codeop's PyCF_ALLOW_INCOMPLETE_INPUT). The resolution is the **logical line**:
  the text up to the end of the last complete logical line (a NEWLINE token of `tokenize`: no bracket open, no string open) must
  compile or be "incomplete input"; the line being written is read as viable. So the mark lands on the token that completes the first
  logical line no continuation can parse, not on the first broken token inside that line (inside a line a sound stdlib check does not
  exist: `x = 1 if y`, `0x`, a string not yet closed all read as errors to the parser and are prefixes of valid programs). At the
  block's close the whole code must compile.

Where a block opens and closes (read from the tokenizer and the template, never by name): a call opens at the template's open mark
(one token on the 4B, `<tool_call>`) and closes at its close mark; a fence block opens at a fence (a token holding three backticks)
whose tag line is `json` or `python` and closes at the next three backticks. A fence with no tag or another tag is a notation with two
readings (draft section 5): counted, never read.

What SY5 acts on (recorded decision, master agent's brief and the draft's "two readings" clause): a tool call, and a ```python block
only when the arm runs blocks (`--execute`: then the fence is a program, one reading). A ```json block in the thinking may be a sketch
or a table written as JSON: counted by v0, never acted on.

BlockReader(tok_pieces, call=CallSpec|None, llg=Grammars|None).feed(token_id) per token; .blocks (records); scan(tokens, ...) for v0.
"""
import codeop
import io
import json
import re
import tokenize
import warnings

# ---- JSON (RFC 8259): a prefix automaton, the independent re-check and the fallback when llguidance is absent -------------------------

_WS = ' \t\n\r'
_ESC = '"\\/bfnrtu'
_HEX = set('0123456789abcdefABCDEF')
_NUM_END = ('zero', 'int', 'frac', 'exp')   # number states where the number may end


class JsonPrefix:
    """Char by char, is the text so far a prefix of one JSON text (RFC 8259: one value, whitespace around it)? feed(s) -> bool;
    `broken` stays True once set; copy() for a candidate's check; complete() when the text is a whole JSON text."""
    __slots__ = ('stack', 'state', 'sub', 'lit', 'broken', 'n')

    def __init__(self):
        self.stack, self.state, self.sub, self.lit, self.broken, self.n = [], 'value', None, '', False, 0

    def copy(self):
        c = JsonPrefix.__new__(JsonPrefix)
        c.stack, c.state, c.sub, c.lit, c.broken, c.n = list(self.stack), self.state, self.sub, self.lit, self.broken, self.n
        return c

    def complete(self):
        return not self.broken and (self.state == 'end' or (self.state == 'num' and self.sub in _NUM_END and not self.stack))

    def _done_value(self):
        self.state = 'end' if not self.stack else 'comma_or_close'

    def feed(self, s):
        for ch in s:
            if self.broken:
                return False
            self.n += 1
            if not self._ch(ch):
                self.broken = True
                return False
        return not self.broken

    def _ch(self, c):
        st = self.state
        if st == 'str':
            if self.sub == 'esc':
                if c not in _ESC:
                    return False
                self.sub = 4 if c == 'u' else None
                return True
            if isinstance(self.sub, int):
                if c not in _HEX:
                    return False
                self.sub = self.sub - 1 or None
                return True
            if c == '"':
                if self.lit == 'key':
                    self.state = 'colon'
                else:
                    self._done_value()
                return True
            if c == '\\':
                self.sub = 'esc'
                return True
            return ord(c) >= 0x20
        if st == 'num':
            nxt = _num(self.sub, c)
            if nxt is not None:
                self.sub = nxt
                return True
            if self.sub not in _NUM_END:
                return False
            self._done_value()
            return self._ch(c)
        if st == 'lit':
            if not self.lit or c != self.lit[0]:
                return False
            self.lit = self.lit[1:]
            if not self.lit:
                self._done_value()
            return True
        if c in _WS:
            return True
        if st in ('value', 'value_or_close'):
            if st == 'value_or_close' and c == ']':
                self.stack.pop()
                self._done_value()
                return True
            if c == '{':
                self.stack.append('{')
                self.state = 'key_or_close'
                return True
            if c == '[':
                self.stack.append('[')
                self.state = 'value_or_close'
                return True
            if c == '"':
                self.state, self.sub, self.lit = 'str', None, 'value'
                return True
            if c == '-' or c.isdigit() and c.isascii():
                self.state, self.sub = 'num', _num('start', c)
                return True
            for word in ('true', 'false', 'null'):
                if c == word[0]:
                    self.state, self.lit = 'lit', word[1:]
                    return True
            return False
        if st in ('key_or_close', 'key'):
            if st == 'key_or_close' and c == '}':
                self.stack.pop()
                self._done_value()
                return True
            if c == '"':
                self.state, self.sub, self.lit = 'str', None, 'key'
                return True
            return False
        if st == 'colon':
            if c == ':':
                self.state = 'value'
                return True
            return False
        if st == 'comma_or_close':
            top = self.stack[-1]
            if c == ',':
                self.state = 'key' if top == '{' else 'value'
                return True
            if c == ('}' if top == '{' else ']'):
                self.stack.pop()
                self._done_value()
                return True
            return False
        return False   # 'end': only whitespace after the value


def _num(sub, c):
    """The number automaton of RFC 8259 section 6: -? (0 | [1-9][0-9]*) (. [0-9]+)? ([eE] [+-]? [0-9]+)?; None when c does not go on."""
    d = c.isdigit() and c.isascii()
    if sub == 'start':
        return 'minus' if c == '-' else 'zero' if c == '0' else 'int' if d else None
    if sub == 'minus':
        return 'zero' if c == '0' else 'int' if d else None
    if sub in ('zero', 'int'):
        if sub == 'int' and d:
            return 'int'
        return 'dot' if c == '.' else 'e' if c in 'eE' else None
    if sub in ('dot', 'frac'):
        if d:
            return 'frac'
        return 'e' if sub == 'frac' and c in 'eE' else None
    if sub in ('e', 'esign'):
        if d:
            return 'exp'
        return 'esign' if sub == 'e' and c in '+-' else None
    if sub == 'exp':
        return 'exp' if d else None
    return None


def json_prefix_ok(text):
    return JsonPrefix().feed(text)


# ---- a tool call in the template's format: the char-level re-check (mirrors tool_dispatch.parse_call and the schema's types) --------

class CallSpec:
    """What a call may hold: the grammar's marks (tool_dispatch.CallGrammar) and the row's tools ({name: parameters schema}; None:
    any name, any key, every value a string)."""
    def __init__(self, grammar, tools=None, open_id=None, close_id=None, literals=None):
        self.g, self.tools = grammar, tools
        self.open_id, self.close_id = open_id, close_id
        self.literals = dict(literals or {})   # {text: value}: the template's own literals (tool_dispatch.template_literals)

    def keys(self, name):
        """(allowed keys or None for any, {key: sub-schema}, required) of a tool."""
        if self.tools is None or name not in self.tools:
            return None, {}, []
        params = self.tools[name] or {}
        props = params.get('properties') or {}
        allowed = list(props) if params.get('additionalProperties') is False else None
        return allowed, props, list(params.get('required') or ())

    def string_typed(self, name, key):
        _, props, _ = self.keys(name)
        want = (props.get(key) or {}).get('type', 'string')
        return want == 'string' or isinstance(want, list) and 'string' in want

    def literals_for(self, name, key):
        """The template's literals a typed value of `key` may be written as: those whose value its sub-schema takes (all of them when
        the key has no sub-schema). The ruling of 2026-12-03: the template's own rendering is the model's format."""
        if not self.literals:
            return []
        _, props, _ = self.keys(name)
        sub = props.get(key) or {}
        if not sub:
            return list(self.literals)
        import jsonschema
        v = jsonschema.validators.validator_for(sub)(sub)
        return [t for t, val in self.literals.items() if v.is_valid(val)]


def _word_state(text, pos, words):
    """Read the mark's words at pos, any whitespace before each (tool_dispatch._expect): ('done', pos after) | ('partial', None) when
    the text ends inside them | ('no', None)."""
    for word in words.split():
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos == len(text):
            return 'partial', None
        rest = text[pos:pos + len(word)]
        if not word.startswith(rest):
            return 'no', None
        if len(rest) < len(word):
            return 'partial', None
        pos += len(word)
    return 'done', pos


def _ident(text, pos, close, choices):
    """A name or key up to the mark `close`: 'partial' | 'no' | (name, pos after close). choices: the allowed ones or None for any."""
    j = text.find(close, pos)
    part = text[pos:] if j < 0 else text[pos:j]
    if j < 0:   # the text ends in the name, or in a part of the close mark
        for k in range(len(close) - 1, 0, -1):
            if part.endswith(close[:k]):
                part = part[:-k]
                break
    s = part.lstrip()
    word = s.rstrip()
    if any(ch.isspace() or ch == '<' for ch in word):
        return 'no'
    if j < 0:
        if not word:
            return 'partial'
        if choices is None:
            return 'partial'
        ended = len(s) > len(word)   # whitespace after it: the name is whole
        ok = any(c == word for c in choices) if ended else any(c.startswith(word) for c in choices)
        return 'partial' if ok else 'no'
    if not word or (choices is not None and word not in choices):
        return 'no'
    return word, j + len(close)


def call_prefix(text, spec):
    """'viable' | 'broken' | 'complete' for `text`, the call after its open mark (the open token's own text not included)."""
    return call_state(text, spec)[0]


def call_state(text, spec, values=True):
    """(call_prefix's verdict, the reason when 'broken': 'required' when the text has committed to the call's end with a required key
    not written, else 'form'). values=False skips the typed values' checks (the required-key walk alone, for the matcher's path)."""
    g = spec.g
    rest_open = g.open[len(g.open_mark):] if g.open.startswith(g.open_mark) else g.open
    st, pos = _word_state(text, 0, rest_open)
    if st != 'done':
        return ('viable', None) if st == 'partial' else ('broken', 'form')
    got = _ident(text, pos, g.name_close.strip(), list(spec.tools) if spec.tools is not None else None)
    if got in ('partial', 'no'):
        return ('viable', None) if got == 'partial' else ('broken', 'form')
    name, pos = got
    allowed, props, required = spec.keys(name)
    seen = []
    vc, kc = g.value_close.strip(), g.key_close.strip()
    lead = g.key_close[len(g.key_close.rstrip()):]
    trail = g.value_close[:len(g.value_close) - len(g.value_close.lstrip())]
    while True:
        e, epos = _word_state(text, pos, g.end)
        p, ppos = _word_state(text, pos, g.param_open)
        if e == 'done':
            if text[epos:].strip():
                return 'broken', 'form'
            return ('complete', None) if all(k in seen for k in required) else ('broken', 'required')
        if e == 'partial' and p != 'done':
            if p == 'partial':
                return 'viable', None
            return ('viable', None) if all(k in seen for k in required) else ('broken', 'required')
        if p != 'done':
            return ('viable', None) if p == 'partial' else ('broken', 'form')
        got = _ident(text, ppos, kc, allowed)
        if got in ('partial', 'no'):
            return ('viable', None) if got == 'partial' else ('broken', 'form')
        key, vstart = got
        if key in seen:
            return 'broken', 'form'
        seen.append(key)
        v = text.find(vc, vstart)
        raw = text[vstart:] if v < 0 else text[vstart:v]
        if spec.string_typed(name, key) or not values:
            if v < 0:
                return 'viable', None
        else:
            lits = spec.literals_for(name, key)
            if v < 0:   # a typed value being written: JSON so far (or a prefix of a template literal), less any part of the close mark
                for k in range(len(vc) - 1, 0, -1):
                    if raw.endswith(vc[:k]):
                        raw = raw[:-k]
                        break
                w = raw.strip(_WS)
                ok = not w or JsonPrefix().feed(w) or any(t.startswith(w) for t in lits)
                return ('viable', None) if ok else ('broken', 'form')
            value = raw[len(lead):] if lead and raw.startswith(lead) else raw
            value = value[:-len(trail)] if trail and value.endswith(trail) else value
            if value.strip(_WS) in lits:
                parsed = spec.literals[value.strip(_WS)]   # its sub-schema takes it (literals_for)
            else:
                try:
                    parsed = json.loads(value)
                except ValueError:
                    return 'broken', 'form'
            sub = props.get(key) or {}
            if sub:
                import jsonschema
                if not jsonschema.validators.validator_for(sub)(sub).is_valid(parsed):
                    return 'broken', 'form'
        pos = v + len(vc)


# ---- Python: the logical-line check (stdlib) ---------------------------------------------------------------------------------------

_FLAGS = codeop.PyCF_ALLOW_INCOMPLETE_INPUT | codeop.PyCF_DONT_IMPLY_DEDENT


def _compiles(src):
    """'ok' | 'incomplete' | 'error' for a text that ends at a logical line's end."""
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        try:
            compile(src, '<block>', 'exec', _FLAGS)
            return 'ok'
        except SyntaxError as e:
            return 'incomplete' if e.msg == 'incomplete input' else 'error'
        except (ValueError, OverflowError, MemoryError, RecursionError):
            return 'error'


def _logical_ends(chunk):
    """Offsets in `chunk` just past each NEWLINE token (a logical line's end), in order, as far as `tokenize` reads."""
    starts = [0]
    for line in chunk.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    out = []
    try:
        for t in tokenize.generate_tokens(io.StringIO(chunk).readline):
            if t.type == tokenize.NEWLINE and t.string in ('\n', '\r\n', '\r'):
                out.append(starts[t.start[0] - 1] + t.start[1] + len(t.string))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass   # EOF inside brackets or a triple-quoted string: no logical line ends there
    return out


class PyPrefix:
    """A Python block's text, fed piece by piece. `broken` once a complete logical line makes the text unparseable by any continuation;
    `head` is the offset just past the last complete logical line that compiled (or was incomplete input)."""
    def __init__(self):
        self.text, self.head, self.broken = '', 0, False

    def feed(self, s):
        if self.broken:
            return False
        self.text += s
        verdict, head = self._judge(self.text, self.head)
        self.head = head
        self.broken = verdict == 'error'
        return not self.broken

    def fits(self, s):
        """Would feeding `s` keep the text viable? (state unchanged)"""
        if self.broken:
            return False
        if '\n' not in s and '\r' not in s:
            return True   # no logical line can end inside a piece with no line end
        return self._judge(self.text + s, self.head)[0] != 'error'

    @staticmethod
    def _judge(text, head):
        base = head
        for end in _logical_ends(text[base:]):   # offsets from base; each logical line is judged with every line before it
            if _compiles(text[:base + end]) == 'error':
                return 'error', head
            head = base + end
        return 'viable', head

    def close_ok(self, code=None):
        """At the block's close the whole code must compile."""
        src = self.text if code is None else code
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            try:
                compile(src, '<block>', 'exec')
                return True
            except (SyntaxError, ValueError, OverflowError, MemoryError, RecursionError):
                return False


def py_recheck(text):
    """The independent re-check of a banned Python step: the REPL's own rule, codeop.compile_command on the text up to its last
    logical line end ('exec'), raising SyntaxError for a text no continuation parses."""
    ends = _logical_ends(text)
    if not ends:
        return 'viable'
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        try:
            codeop.compile_command(text[:ends[-1]], '<block>', 'exec')
            return 'viable'
        except (SyntaxError, ValueError, OverflowError):
            return 'broken'


# ---- llguidance: the matcher on the 4B's token ids -------------------------------------------------------------------------------

JSON_OPTIONS = {'x-guidance': {'json_allow_general_unicode_escapes': True, 'whitespace_flexible': True}}


def have_llguidance():
    try:
        import llguidance  # noqa: F401
        return True
    except ImportError:
        return False


def widen_integers(schema):
    """A copy of a JSON Schema with every `integer` type read as `number`, for llguidance only. JSON Schema's integer is any number
    with a zero fractional part (`5.0`, `1e2` valid, as the dispatcher's jsonschema reads them), while llguidance 1.9.1's `%json`
    takes only the integer form (probed 2026-12-03, `multipleOf: 1` too); the language of "zero fractional part" over JSON's number
    syntax is not the integer form, so the matcher reads the wider `number` and never marks a valid value broken. An integer written
    as `5.5` is then not marked by the matcher: the independent re-check (call_prefix, jsonschema) and the dispatcher's S2 see it."""
    if isinstance(schema, list):
        return [widen_integers(x) for x in schema]
    if not isinstance(schema, dict):
        return schema
    out = {}
    for k, v in schema.items():
        if k == 'type':
            out[k] = 'number' if v == 'integer' else ([('number' if t == 'integer' else t) for t in v] if isinstance(v, list) else v)
            if isinstance(out[k], list):
                out[k] = list(dict.fromkeys(out[k]))
        elif k in ('properties', 'patternProperties', '$defs', 'definitions') and isinstance(v, dict):
            out[k] = {n: widen_integers(s) for n, s in v.items()}
        elif k in ('items', 'additionalProperties', 'additionalItems', 'not', 'contains', 'anyOf', 'oneOf', 'allOf', 'prefixItems'):
            out[k] = widen_integers(v)
        else:
            out[k] = v
    return out


def free_key_order(schema):
    """A copy of a JSON Schema with every object sub-schema that declares keys (`properties`, `required`, `additionalProperties`,
    ...) read as any object, for llguidance only. A JSON object has no key order (RFC 8259 section 4) and the dispatcher's jsonschema
    reads none, while llguidance 1.9.1's `%json` takes the declared properties only in the schema's order, and no extra key before a
    declared one (probed 2026-12-04 on synthetic values: `{"b": .., "a": ..}` refused for properties a, b; SY6's 4 marks on valid
    calls, BFCL parallel_142). A CFG of every order is not built (as for the call's keys): the matcher reads any object, and the sub-schema is
    checked at the value's close beside it (call_state, jsonschema), where the mark lands on a key, type or required key it refuses."""
    if isinstance(schema, list):
        return [free_key_order(x) for x in schema]
    if not isinstance(schema, dict):
        return schema
    t = schema.get('type')
    is_obj = t == 'object' or (isinstance(t, list) and 'object' in t) or (t is None and 'properties' in schema)
    obj_keys = ('properties', 'required', 'additionalProperties', 'patternProperties', 'propertyNames', 'minProperties',
                'maxProperties', 'dependentRequired', 'dependencies')
    out = {}
    for k, v in schema.items():
        if is_obj and k in obj_keys:
            continue
        if k in ('items', 'additionalItems', 'not', 'contains', 'anyOf', 'oneOf', 'allOf', 'prefixItems'):
            out[k] = free_key_order(v)
        elif k in ('$defs', 'definitions') and isinstance(v, dict):
            out[k] = {n: free_key_order(s) for n, s in v.items()}
        else:
            out[k] = v
    return out


def matcher_schema(schema):
    """What the matcher reads for a typed value's sub-schema: integers widened (widen_integers), the key order freed
    (free_key_order); the whole sub-schema is still checked at the value's close (BlockReader._beside)."""
    return free_key_order(widen_integers(schema))


def _lit(s):
    return json.dumps(s)   # a Lark string literal: JSON's escapes are Lark's


class Grammars:
    """The llguidance tokenizer (built once a run: ~1.4 s on the 4B) and the matchers of one block. `tokenizer_json`: the path of
    tokenizer.json or its text; `n_vocab`: the logit row's width (the model's config `vocab_size`, 248,320 on the 4B)."""
    def __init__(self, tokenizer_json, n_vocab=None, eos=None):
        import llguidance as llg
        self.llg = llg
        text = tokenizer_json
        if not tokenizer_json.lstrip().startswith('{'):
            with open(tokenizer_json, encoding='utf-8') as f:
                text = f.read()
        self.tok = llg.LLTokenizer(text, n_vocab=n_vocab, eos_token=eos)
        self._call = {}

    def matcher(self, lark):
        m = self.llg.LLMatcher(self.tok, lark, log_level=0)
        return None if m.is_error() else m

    def json_block(self, lead):
        """A ```json block's matcher, from the first token that holds any of its text: `lead` is that token's text up to the tag
        line's end (whitespace and the line end), then one JSON value, whitespace, and the close fence with anything after it."""
        return self.matcher('start: %s %%json %s /[ \\t\\r\\n]*/ ("```" /(?s:.*)/)?' % (_lit(lead), json.dumps(JSON_OPTIONS)))

    def call_lark(self, spec):
        g = spec.g
        ws = 'WS?'
        rest_open = g.open[len(g.open_mark):] if g.open.startswith(g.open_mark) else g.open
        words = lambda m: ' '.join('%s %s' % (ws, _lit(w)) for w in m.split())   # noqa: E731
        close_alts = [_lit(g.close_mark)] + (['<[%d]>' % spec.close_id] if spec.close_id is not None else [])
        end = ' '.join('%s %s' % (ws, _lit(w)) for w in g.end.split()[:-1])
        rules = ['start: %s fn' % words(rest_open),
                 'close: %s' % ' | '.join(close_alts),
                 'sval[lazy]: /(?s:.*)%s/' % re.escape(g.value_close.strip()).replace('/', '\\/'),
                 'WS: /\\s+/']
        fns = []
        names = list(spec.tools) if spec.tools is not None else None
        if names is None:
            rules.append('NAME: /[^\\s<>]+/')
            rules.append('KEY: /[^\\s<>]+/')
            rules.append('p_any: %s %s KEY %s %s sval' % (words(g.param_open), ws, ws, _lit(g.key_close.strip())))
            fns.append('%s NAME %s %s p_any* %s %s close %s' % (ws, ws, _lit(g.name_close.strip()), end, ws, ws))
        else:
            for i, name in enumerate(names):
                allowed, props, _ = spec.keys(name)
                alts = []
                for j, key in enumerate(allowed if allowed is not None else list(props)):
                    if spec.string_typed(name, key):
                        val = 'sval'
                    else:
                        sub = matcher_schema(props.get(key) or {})
                        sub.update(JSON_OPTIONS)
                        val = '%%json %s' % json.dumps(sub)
                        if self.matcher('start: %s' % val) is None:   # a schema llguidance does not take: any JSON
                            val = '%%json %s' % json.dumps(JSON_OPTIONS)
                        # the template's own literals the key's sub-schema takes (ruling 2026-12-03), beside its JSON. `%json` takes
                        # no whitespace before its value (probed 2026-12-03 on llguidance 1.9.1: `>` `\n12` refused, `>` WS? `\n12`
                        # taken), so the template's line end after the key is WS here: before this, a typed value was never read by
                        # its sub-schema with no additionalProperties (the open-key alternative took it as a string) and would be refused with `additionalProperties: false`
                        val = '%s (%s) %s %s' % (ws, ' | '.join([val] + [_lit(t) for t in spec.literals_for(name, key)]),
                                                 ws, _lit(g.value_close.strip()))
                    alts.append('%s %s %s %s' % (_lit(key), ws, _lit(g.key_close.strip()), val))
                if allowed is None:   # keys past the schema's (no `additionalProperties: false`): any other key, a string value; a
                    # declared key is never read this way, so its type binds (the terminal excludes the declared names)
                    term = 'XKEY%d' % i
                    excl = (' & ~/(%s)/' % '|'.join(re.escape(k).replace('/', '\\/') for k in props)) if props else ''
                    rules.append('%s: /[^\\s<>]+/%s' % (term, excl))
                    alts.append('%s %s %s sval' % (term, ws, _lit(g.key_close.strip())))
                rules.append('p%d: %s %s (%s)' % (i, words(g.param_open), ws, ' | '.join(alts) if alts else 'KEY_NONE'))
                fns.append('%s %s %s %s p%d* %s %s close %s' % (ws, _lit(name), ws, _lit(g.name_close.strip()), i, end, ws, ws))
        rules.insert(1, 'fn: ' + ' | '.join('(%s)' % f for f in fns))
        return '\n'.join(rules) + '\n'

    def call(self, spec):
        key = id(spec)
        if key not in self._call:
            self._call[key] = (spec, self.call_lark(spec))
        m = self.matcher(self._call[key][1])
        return m


# ---- the block reader: SY4's count and SY5's state --------------------------------------------------------------------------------

FENCE = '```'
TAGS = {'json': 'json', 'python': 'python'}


class Block:
    __slots__ = ('kind', 'place', 'open_at', 'start', 'close_at', 'broken_at', 'reason', 'matcher', 'py', 'jp', 'text', 'lead',
                 'unread', 'acted')

    def __init__(self, kind, place, open_at):
        self.kind, self.place, self.open_at = kind, place, open_at
        self.start = None          # the token index the language's text starts at (the matcher's first token)
        self.close_at = self.broken_at = None
        self.reason, self.matcher, self.py, self.jp, self.text, self.lead, self.unread = None, None, None, None, '', '', None
        self.acted = False

    def record(self):
        out = dict(kind=self.kind, place=self.place, open_at=self.open_at, close_at=self.close_at, broken_at=self.broken_at)
        if self.reason:
            out['reason'] = self.reason
        if self.unread:
            out['unread'] = self.unread
        return out


class BlockReader:
    """Every token of an answer, in order: feed(token_id). It finds the blocks, reads each one in its language, and marks the first
    token at which a block leaves it. `pieces`: the text of every token id (token_trie.vocab_pieces); `decode`: ids -> text (the
    tokenizer's own, for the block's text across UTF-8 pieces); `think_close`: the id of `</think>`; `call`: a CallSpec or None;
    `grammars`: a Grammars or None (then JSON is read by JsonPrefix, the byte-level fallback, and calls by call_prefix)."""
    def __init__(self, pieces, decode, think_close, call=None, grammars=None):
        self.pieces, self.decode, self.think_close = pieces, decode, think_close
        self.call, self.gr = call, grammars
        self.reset()

    def reset(self):
        self.tokens, self.place, self.blocks, self.cur = [], 'think', [], None
        self.fence_at = None   # (token index, char offset in the token) of a fence not yet read as a block's opening
        self.tail = ''         # the text since the last fence (for its tag line)
        self.other = None      # an open fence block of another tag (or none): its close is the next fence
        self.window = ''       # the last characters outside any block: a fence may be spelled across tokens

    @property
    def engine(self):
        return 'llguidance' if self.gr is not None else 'stdlib'

    def feed(self, t):
        i = len(self.tokens)
        self.tokens.append(t)
        piece = self.pieces[t] if 0 <= t < len(self.pieces) else ''
        if t == self.think_close:
            if self.cur is not None:
                self._end(self.cur, None, 'thinking closed in the block')
            self.place = 'answer'
            self.fence_at, self.other = None, None
            return
        b = self.cur
        if b is not None:
            self._in_block(b, i, t, piece)
            return
        if self.call is not None and (t == self.call.open_id or (self.call.open_id is None and self.call.g.open_mark in piece)):
            b = self.cur = Block('call', self.place, i)
            b.start = i + 1
            if self.gr is not None:
                b.matcher = self.gr.call(self.call)
                if b.matcher is None:
                    b.unread = 'the call grammar did not compile'
            self.blocks.append(b)
            return
        if self.fence_at is not None:
            self.tail += piece
            self._fence(i, t, piece)
            return
        self.window = (self.window + piece)[-(len(FENCE) + 64):]
        k = self.window.rfind(FENCE)
        if k < 0:
            return
        after = self.window[k + len(FENCE):]   # the fence ends in this token (the window is emptied at every fence)
        self.window = ''
        if self.other is not None:   # the close of a block of another tag
            self.other.close_at, self.other = i, None
            return
        self.fence_at, self.tail = i, after
        self._fence(i, t, piece)

    def _fence(self, i, t, piece):
        if '\n' not in self.tail:
            if len(self.tail) > 64:   # no tag line ends within 64 characters: a fence used inline, not a block
                self.fence_at, self.tail = None, ''
            return
        tag = self.tail[:self.tail.index('\n')].strip().lower()
        kind = TAGS.get(tag)
        at = self.fence_at
        self.fence_at = None
        if kind is None:
            b = Block('fence:' + (tag or 'bare'), self.place, at)
            b.unread = 'a fence with no tag or another tag: two readings'
            self.blocks.append(b)
            self.other = b
            after = self.tail[self.tail.index('\n') + 1:]
            if FENCE in after:   # closed in the same token
                b.close_at, self.other = i, None
            return
        b = self.cur = Block(kind, self.place, at)
        self.blocks.append(b)
        # the tag line ends in this token (the pieces before it held no line end): the token's text up to there is the lead, the rest
        # is the language's first text, and the token is the matcher's first
        nl = len(piece) - len(self.tail) + self.tail.index('\n') + 1
        lead, rest = piece[:nl], piece[nl:]
        b.start = i
        if kind == 'json':
            if self.gr is not None:
                b.matcher = self.gr.json_block(lead)
                if b.matcher is None:
                    b.unread = 'the json grammar did not compile'
            b.jp = JsonPrefix()
        else:
            b.py = PyPrefix()
        b.lead = lead
        self._in_block(b, i, t, piece, first=rest)

    def _in_block(self, b, i, t, piece, first=None):
        """One token of an open block. `first`: on the block's first token, its text past the tag line (the rest is the lead)."""
        text = piece if first is None else first
        if b.kind == 'call':
            closing = t == self.call.close_id or self.call.g.close_mark in (b.text + text)
            ok = self._step(b, i, t, text)
            if closing:
                if ok and b.broken_at is None:
                    if b.matcher is None and call_prefix(b.text, self.call) != 'complete':
                        self._mark(b, i, 'the call ends unfinished')
                self._end(b, i, None)
            return
        # a fence block: the close is the next three backticks in its text
        whole = b.text + text
        k = whole.find(FENCE)
        if k >= 0:
            self._step(b, i, t, text[:max(0, k - len(b.text))] if b.kind == 'python' else text, closing=True)
            if b.broken_at is None:
                code = whole[:k]
                if b.kind == 'python' and not b.py.close_ok(code):
                    self._mark(b, i, 'the code ends unfinished at the close')
                if b.kind == 'json' and not JsonPrefix_complete(code):
                    if b.matcher is None:
                        self._mark(b, i, 'the JSON ends unfinished at the close')
            self._end(b, i, None)
            return
        self._step(b, i, t, text)

    def _step(self, b, i, t, text, closing=False):
        if b.broken_at is not None:
            b.text += text
            return False
        if b.kind == 'python':
            ok = b.py.feed(text)
            b.text += text
            if not ok:
                self._mark(b, i, 'a logical line no continuation parses')
            return ok
        if b.matcher is not None:
            ok = b.matcher.consume_token(t)
            if b.jp is not None and not closing:
                b.jp.feed(text)
            b.text += text
            if not ok:
                self._mark(b, i, 'the matcher refused the token')
            elif b.kind == 'call':
                why = self._beside(b.text, text)
                if why:
                    ok = False
                    self._mark(b, i, why)
            return ok
        b.text += text
        if b.kind == 'json':
            # the text up to a trailing run of backticks (a close fence may be spelled across tokens), fed once it is known
            body = b.text[:b.text.find(FENCE)] if FENCE in b.text else b.text.rstrip('`')
            ok = b.jp.feed(body[b.jp.n:])
        else:
            ok = call_prefix(b.text, self.call) != 'broken'
        if not ok:
            self._mark(b, i, 'the prefix check refused the token')
        return ok

    def _beside(self, text, piece):
        """What the matcher cannot hold, read beside it by call_state's walk; the reason, or None. (1) The required keys: the grammar
        takes keys in any order, so it cannot hold them (a CFG of every order is not built); the walk marks the token that commits
        the call to its end with one unwritten, the first no continuation completes, where call_prefix's mark is. (2) A typed value
        by its sub-schema (jsonschema), read when a value's close mark ends in this token: the grammar reads an `integer` as a
        `number` (widen_integers), so `5.5` for an integer is marked here, at the close, the first token no continuation completes
        (`1.5` may go on to `1.5e1`)."""
        vc = self.call.g.value_close.strip()
        closed = vc in text[-(len(piece) + len(vc)):]
        st, why = call_state(text, self.call, values=closed)
        if st != 'broken':
            return None
        if why == 'required':
            return 'the call ends with a required key missing'
        return 'a value its sub-schema refuses' if closed else None

    def _mark(self, b, i, reason):
        if b.broken_at is None:
            b.broken_at, b.reason = i, reason

    def _end(self, b, i, why):
        b.close_at = i
        if why:
            b.reason = b.reason or why
        self.cur = None

    # ---- SY5: the candidates' check at the next step (state unchanged) ------------------------------------------------------------
    def soft_block(self):
        """The open block a soft ban may act on now, or None."""
        b = self.cur
        if b is None or b.broken_at is not None or b.place != 'think' or b.unread:
            return None
        return b

    def fits(self, t):
        """True | False: would token t keep the open block in its language (the primary reader)?"""
        b = self.cur
        piece = self.pieces[t] if 0 <= t < len(self.pieces) else ''
        if b.kind == 'python':
            return b.py.fits(piece.split(FENCE)[0]) if FENCE not in piece else b.py.close_ok(b.text + piece.split(FENCE)[0])
        if b.matcher is not None:
            if b.kind == 'call' and self._beside(b.text + piece, piece):
                return False
            return b.matcher.validate_tokens([t]) == 1
        if b.kind == 'json':
            return b.jp.copy().feed(piece.split(FENCE)[0])
        return call_prefix(b.text + piece, self.call) != 'broken'

    def recheck(self, t):
        """The independent re-check of `t` at the open block: 'viable' | 'broken' (JsonPrefix, call_prefix, codeop)."""
        b = self.cur
        piece = self.pieces[t] if 0 <= t < len(self.pieces) else ''
        if b.kind == 'python':
            if FENCE in piece:
                return 'viable' if PyPrefix().close_ok(b.text + piece.split(FENCE)[0]) else 'broken'
            return py_recheck(b.text + piece)
        if b.kind == 'json':
            jp = JsonPrefix()
            body = b.text + piece
            if FENCE in body:
                return 'viable' if JsonPrefix_complete(body[:body.find(FENCE)]) else 'broken'
            return 'viable' if jp.feed(body) else 'broken'
        if t == self.call.close_id:
            return 'viable' if call_prefix(b.text + self.call.g.close_mark, self.call) == 'complete' else 'broken'
        return 'broken' if call_prefix(b.text + piece, self.call) == 'broken' else 'viable'

    def records(self):
        return [b.record() for b in self.blocks]


def JsonPrefix_complete(text):  # noqa: N802 - read as a predicate on the class
    jp = JsonPrefix()
    return jp.feed(text) and jp.complete()


def summary(blocks):
    """Counts of a list of block records: by kind and place; broken (SY4: S1 JSON, S3 a call, S4 Python), unclosed (S5)."""
    from collections import Counter
    c = Counter()
    for b in blocks:
        c[(b['kind'], b['place'], 'blocks')] += 1
        if b.get('broken_at') is not None:
            c[(b['kind'], b['place'], 'broken')] += 1
        if b.get('close_at') is None:
            c[(b['kind'], b['place'], 'unclosed')] += 1
    return {'%s %s %s' % k: v for k, v in sorted(c.items())}


def scan(tokens, pieces, decode, think_close, call=None, grammars=None):
    """v0 over an answer's tokens: the block records (kind, place, open_at, close_at, broken_at, reason)."""
    r = BlockReader(pieces, decode, think_close, call=call, grammars=grammars)
    for t in tokens:
        r.feed(t)
    return r.records()


# ---- SY5: the soft ban at one step ------------------------------------------------------------------------------------------------

def candidates(top, top_k=20, top_p=0.95):
    """The model's candidates at a step from the channel's dist (the k most probable, softmax at T 1): the request's own sampler
    (tir4b SAMPLING: top_k 20, top_p 0.95, the model card's), cut at top_k and where the summed probability first reaches top_p."""
    out, mass = [], 0.0
    for t, p in list(top)[:top_k]:
        out.append(int(t))
        mass += float(p)
        if mass >= top_p:
            break
    return out


def soft_decision(reader, top, top_k=20, top_p=0.95):
    """(verdict, banned ids, step record). verdict 'none' (every candidate fits: nothing banned), 'ban' (some fit, the others are
    banned for this step), 'declined' (no candidate fits: nothing forced, the block plan ends). A candidate is banned only when the
    primary reader and the independent re-check both say it breaks the block; a disagreement is counted and the candidate is kept."""
    cands = candidates(top, top_k, top_p)
    fit, bad, disagree = [], [], []
    for t in cands:
        if reader.fits(t):
            fit.append(t)
            continue
        if reader.recheck(t) == 'broken':
            bad.append(t)
        else:
            disagree.append(t)
            fit.append(t)
    b = reader.cur
    rec = dict(at=len(reader.tokens), kind=b.kind, cands=cands, fit=fit, banned=bad, disagree=disagree)
    if not fit:
        return 'declined', [], rec
    if not bad:
        return 'none', [], rec
    return 'ban', bad, rec


# ---- wiring: the spec of a row, the run's grammars, the live reader of --syntax-soft ------------------------------------------------

_SPECS = {}


def single_id(tok, text):
    ids = tok.encode(text, add_special_tokens=False)
    return ids[0] if len(ids) == 1 else None


def call_spec(tok, tools):
    """The CallSpec of a row's tools under this tokenizer's template (tool_dispatch.grammar_for), or None (no template call form, or no
    tools). Open and close ids: the single tokens whose text is the open or close mark, when the vocabulary has them."""
    if not tools:
        return None
    from tools.igc import tool_dispatch
    g = tool_dispatch.grammar_for(tok)
    if g is None:
        return None
    key = (id(tok), json.dumps(tools, sort_keys=True))
    if key not in _SPECS:
        schemas = {}
        for t in tools:
            f = t.get('function', t)
            schemas[f['name']] = f.get('parameters') or {'type': 'object', 'properties': {}}
        _SPECS[key] = CallSpec(g, schemas, open_id=single_id(tok, g.open_mark), close_id=single_id(tok, g.close_mark),
                               literals=tool_dispatch.template_literals(tok))
    return _SPECS[key]


def any_call_spec(tok):
    """A CallSpec for a call with no row tools (any name, string values), or None when the template has no call form."""
    from tools.igc import tool_dispatch
    g = tool_dispatch.grammar_for(tok)
    return CallSpec(g, None, open_id=single_id(tok, g.open_mark), close_id=single_id(tok, g.close_mark)) if g else None


_GRAMMARS = {}


def grammars_for(tok):
    """The run's llguidance Grammars for this tokenizer (built once: ~1.4 s on the 4B), or None when llguidance is not installed or
    the tokenizer folder has no tokenizer.json (then the readers are the stdlib ones, JsonPrefix and call_prefix; the record says
    which). The width is the model's config `vocab_size` (the logit row), read beside the tokenizer."""
    import os
    key = getattr(tok, 'name_or_path', '') or id(tok)
    if key in _GRAMMARS:
        return _GRAMMARS[key]
    gr = None
    path = os.path.join(str(getattr(tok, 'name_or_path', '')), 'tokenizer.json')
    if have_llguidance() and os.path.exists(path):
        n_vocab = None
        cfg = os.path.join(os.path.dirname(path), 'config.json')
        if os.path.exists(cfg):   # a mask of the tokenizer's width would be a wrong mask
            with open(cfg, encoding='utf-8') as f:
                c = json.load(f)
            n_vocab = (c.get('text_config') or {}).get('vocab_size') or c.get('vocab_size')
        try:
            gr = Grammars(path, n_vocab=n_vocab, eos=getattr(tok, 'eos_token_id', None))
        except Exception:   # noqa: BLE001 - a tokenizer llguidance cannot take: the stdlib readers, said in the record
            gr = None
    _GRAMMARS[key] = gr
    return gr


def answer_record(tok, tokens, think_close, tools=None, grammars=None):
    """--syntax-count (SY4 v0) over one answer's tokens: dict(engine, blocks, counts). Acts on nothing."""
    from tools.igc.token_trie import vocab_pieces
    spec = call_spec(tok, tools) if tools else None
    spec = spec or any_call_spec(tok)
    gr = grammars if grammars is not None else grammars_for(tok)
    blocks = scan(tokens, vocab_pieces(tok), tok.decode, think_close, call=spec, grammars=gr)
    return dict(engine='llguidance' if gr is not None else 'stdlib', blocks=blocks, counts=summary(blocks))


from tools.igc.stream_detect import Detector  # noqa: E402


DROPPED = "dropped (the text changed: a loop's action wins)"


class SoftReader(Detector):
    """--syntax-soft's live reader: a stream detector that acts on nothing itself (acts False); it keeps a BlockReader fed with every
    token of the answer, and the planner asks it, at each step of a block, which of the model's candidates to ban (decide). Its state is
    outside the channel's plan (_Answer.plan stays None), so the arbiter sees no plan and a loop's action goes on (a loop finding always
    wins); the rebuild that follows (the driver cut or closed the text) drops the block plan, counted, and the block is read again from
    the new text."""
    name, acts, latch, phases = 'syntax_soft', False, False, ('think', 'answer')
    condition = 'a block (a tool call; a python fence the arm runs) open in the thinking'

    def __init__(self, rollout, pieces, decode, think_close, spec=None, grammars=None, skeleton_triggers=(), run_python=False):
        self.rollout, self.pieces, self.decode, self.think_close = rollout, pieces, decode, think_close
        self.spec, self.gr, self.run_python = spec, grammars, run_python
        self.skeleton_triggers = set(skeleton_triggers)
        self.counts = rollout.syntax_soft_counts
        self.log = rollout.syntax_soft_log
        self.reader = BlockReader(pieces, decode, think_close, call=spec, grammars=grammars)
        self.pending = None   # the last ban, waiting for the token the model chose

    def acts_on(self, b):
        return b.kind == 'call' or (b.kind == 'python' and self.run_python)

    def reset(self, stream):
        b = self.reader.cur
        if b is not None and b.acted and b.place == 'think' and stream.phase == 'think':   # not the model's own `</think>`
            self.counts[DROPPED] = self.counts.get(DROPPED, 0) + 1
        self.reader = BlockReader(self.pieces, self.decode, self.think_close, call=self.spec, grammars=self.gr)
        self.reader.place = stream.phase   # the stream resets its detectors at `</think>` too: the answer's blocks are the answer's
        self.pending = None

    def feed(self, stream, i, new):
        t = stream.tokens[i]
        if self.pending is not None and new:
            rec, self.pending = self.pending, None
            rec['chosen'] = t
            rec['chosen_banned'] = t in rec['banned']
            if self.reader.cur is not None:   # the independent re-check of the token the model wrote instead
                rec['chosen_recheck'] = self.reader.recheck(t)
        self.reader.feed(t)
        return None

    def decide(self, plan, top):
        b = self.reader.soft_block()
        c = self.counts
        if b is None or not self.acts_on(b):
            return None
        verdict, banned, rec = soft_decision(self.reader, top)
        c['steps'] = c.get('steps', 0) + 1
        if rec['disagree']:
            c['disagreements'] = c.get('disagreements', 0) + len(rec['disagree'])
        rec['verdict'] = verdict
        if verdict == 'declined':
            c['declined'] = c.get('declined', 0) + 1
            b.unread = 'declined: no candidate of the model fits'   # the block plan ends here; v0 goes on counting
            self.log.append(rec)
            return plan._replace(ask_next=False)
        if verdict == 'ban':
            c['banned steps'] = c.get('banned steps', 0) + 1
            c['banned tokens'] = c.get('banned tokens', 0) + len(banned)
            b.acted = True
            self.log.append(rec)
            self.pending = rec
            return plan._replace(step_ban=tuple(banned))
        return plan
