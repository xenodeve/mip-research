"""tool_dispatch.py: MIP-Tools TL1 (docs/plans/2026-12-02-modules-master-plan.md, "TL. MIP-Tools / MCP Adapter"; the draft
docs/plans/2026-12-01-mip-tools-mcp-plan.md). The dispatcher that answers a row's own tools (`lookup`, `calc`) and the parser of the
model's call against a tool's schema. Pure: no model, no network, nothing the model wrote is run (`calc` reads an expression by `ast`
and evaluates only integers with + - * / and unary signs, exactly, as `Fraction`).

The call's grammar is read from the model's own chat template (`call_grammar`): an assistant message with one sentinel call is
rendered and the fixed marks around the sentinels are the grammar (for the 4B: `<tool_call>\\n<function=NAME>\\n<parameter=KEY>\\nVALUE
\\n</parameter>\\n...</function>\\n</tool_call>`). Nothing is written per model name. A value is the text the template wraps; it is read
by the schema's type (a string as written, anything else as JSON, as the template writes a mapping or a list with `tojson`), then
checked with `jsonschema` (ruling 6) against the tool's `parameters`.

What an answer to a call is (`Dispatcher.answer`): `kind` 'ok' (the tool's value), 'malformed' (F3: the call does not parse in the
grammar, names a tool the row does not offer, or its arguments break the schema), or 'tool error' (a well-formed call the tool cannot
answer: a name not in the register, an expression it cannot evaluate). The `reply` is the tool's own plain text (the tool's turn,
AGENTS.md "the rule of voice": no advice, no second person, nothing about the model or software).

`search` (MIP-Search SE3 arm (b), the opened call, a labelled comparison arm of ruling 12): one string argument `query`, answered by a
retriever handed in the row's data (`data['retriever']`, the Retriever interface of tools/igc/search_steer.py: retrieve(row id, text)
and extract(atoms, text), SE5's form), with `data['row_id']`; the reply is the extract as plain text, its atom's provenance on the
answer (`source`) for the record only. This module imports no retriever: the caller hands one in."""
import ast
import json
from fractions import Fraction

SENTINELS = dict(N='zqnamezq', K1='zqkeyonezq', V1='zqvalueonezq', K2='zqkeytwozq', V2='zqvaluetwozq')
KNOWN = ('lookup', 'calc', 'search')   # the tools this dispatcher answers; a row with any other tool is not its

# SE3's arm (b): the tool's line says what the tool is and how it is called, never when or for which question (AGENTS.md, "no hints at
# all": a line that only states that a tool exists and how it is called is not a hint)
SEARCH_TOOL = {'type': 'function', 'function': {
    'name': 'search', 'description': 'Returns text from an encyclopedia that matches the query.',
    'parameters': {'type': 'object', 'properties': {'query': {'type': 'string', 'description': 'The text to search for.'}},
                   'required': ['query']}}}
NOT_ANSWERED = ('tool_call',)   # suites whose tools are rendered and whose call is the answer (suite_score): never dispatched


class CallError(ValueError):
    """The call does not parse in the grammar."""


class ToolError(ValueError):
    """A well-formed call the tool cannot answer."""


class CallGrammar:
    """The fixed marks of one call: open NAME name_close (param_open KEY key_close VALUE value_close)* end."""
    FIELDS = ('open', 'name_close', 'param_open', 'key_close', 'value_close', 'end')

    def __init__(self, **marks):
        for f in self.FIELDS:
            setattr(self, f, marks[f])
        self.open_mark = self.open.split()[0]     # the first mark of a call (`<tool_call>` on the 4B), where a call is looked for
        self.close_mark = self.end.split()[-1]    # the last (`</tool_call>`), the stop the harness answers at

    def __eq__(self, other):
        return isinstance(other, CallGrammar) and all(getattr(self, f) == getattr(other, f) for f in self.FIELDS)

    def __repr__(self):
        return 'CallGrammar(%s)' % ', '.join('%s=%r' % (f, getattr(self, f)) for f in self.FIELDS)


def grammar_from_render(two, zero):
    """The grammar from a call rendered with the sentinels (`two`: name N, arguments K1=V1, K2=V2 in that order) and the same call
    with no argument (`zero`); None when the render does not split that way."""
    S = SENTINELS
    try:
        at = {k: two.index(v) for k, v in S.items()}
    except ValueError:
        return None
    if not at['N'] < at['K1'] < at['V1'] < at['K2'] < at['V2']:
        return None
    opened = two[:at['N']]
    a = two[at['N'] + len(S['N']):at['K1']]          # name_close + param_open
    key_close = two[at['K1'] + len(S['K1']):at['V1']]
    s = two[at['V1'] + len(S['V1']):at['K2']]        # value_close + param_open
    if key_close != two[at['K2'] + len(S['K2']):at['V2']]:
        return None
    tail = two[at['V2'] + len(S['V2']):]             # value_close + end
    n = 0
    while n < min(len(a), len(s)) and a[-1 - n] == s[-1 - n]:
        n += 1
    # the common tail can reach into the name's own close (`>` ends both `<function=N>` and `</parameter>` on the 4B): the name needs
    # a mark that is not blank to end it, so the shared part is cut until the name's close holds one
    while n > 0 and not a[:len(a) - n].strip():
        n -= 1
    param_open, name_close, value_close = a[len(a) - n:], a[:len(a) - n], s[:len(s) - n]
    if not param_open.strip() or not tail.startswith(value_close) or not value_close.strip():
        return None
    end = tail[len(value_close):]
    if not opened.strip() or not end.strip() or zero != opened + S['N'] + name_close + end:
        return None
    return CallGrammar(open=opened, name_close=name_close, param_open=param_open, key_close=key_close, value_close=value_close, end=end)


CONTENT = 'zqcontentzq'   # the assistant's text before the call: the call is read from right after it


def _turn(arguments=None):
    msg = {'role': 'assistant', 'content': CONTENT}
    if arguments is not None:
        msg['tool_calls'] = [{'type': 'function', 'function': {'name': SENTINELS['N'], 'arguments': arguments}}]
    return [{'role': 'user', 'content': 'q'}, msg]


def call_grammar(tok):
    """The call grammar of this tokenizer's chat template, or None (no template, or one that renders no call this way). The call is
    what rendering the sentinel call adds after the assistant's text, against the same turn with no call (the whitespace the template
    puts between the text and the call is not part of the call)."""
    S = SENTINELS
    try:
        base, two, zero = (tok.apply_chat_template(_turn(a), tokenize=False)
                           for a in (None, {S['K1']: S['V1'], S['K2']: S['V2']}, {}))
    except Exception:   # noqa: BLE001 - no chat template, or one that takes no tool calls
        return None
    if not all(isinstance(t, str) and t.count(CONTENT) == 1 for t in (base, two, zero)):
        return None
    rest = base[base.index(CONTENT) + len(CONTENT):]

    def added(text):
        after = text[text.index(CONTENT) + len(CONTENT):]
        if not after.endswith(rest) or len(after) <= len(rest):
            return ''
        return after[:len(after) - len(rest)].lstrip()
    return grammar_from_render(added(two), added(zero))


LITERAL_VALUES = (True, False, None)   # JSON's three literals (RFC 8259 section 3): the only values whose text a template's str() can
                                       # spell otherwise than JSON while a number reads the same (str(1.5) == '1.5', str(10**20) the same)


def template_literals(tok):
    """{text: value} for each JSON literal (true, false, null) that this tokenizer's chat template writes as a call's argument in a text
    that is not its JSON (the 4B's writes a value that is not a mapping or a list with Jinja's `| string`: `True`, `False`, `None`).
    Read by rendering a sentinel call holding each literal (ruling, advisor 2026-12-03: such a literal is the model's own format, not a
    schema break); {} when the template writes JSON or renders no call this way. Never written per model name."""
    g = grammar_for(tok)
    if g is None:
        return {}
    S = SENTINELS
    out = {}
    for v in LITERAL_VALUES:
        try:
            base, two = (tok.apply_chat_template(_turn(a), tokenize=False) for a in (None, {S['K1']: v, S['K2']: S['V2']}))
        except Exception:   # noqa: BLE001 - a template that takes no such value
            continue
        if not all(isinstance(t, str) and t.count(CONTENT) == 1 for t in (base, two)):
            continue
        rest = base[base.index(CONTENT) + len(CONTENT):]
        after = two[two.index(CONTENT) + len(CONTENT):]
        if not after.endswith(rest):
            continue
        try:
            _, args = parse_call(after[:len(after) - len(rest)].lstrip(), g)
        except CallError:
            continue
        text = args.get(S['K1'], '').strip()
        if text and text != json.dumps(v):
            out[text] = v
    return out


_GRAMMARS = {}


def grammar_for(tok):
    """call_grammar, read once per tokenizer object."""
    key = id(tok)
    if key not in _GRAMMARS or _GRAMMARS[key][0] is not tok:
        _GRAMMARS[key] = (tok, call_grammar(tok))
    return _GRAMMARS[key][1]


def _expect(text, pos, marks):
    """The position after the marks' words (each whitespace-separated word in order, any whitespace around them), or None."""
    for word in marks.split():
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if not text.startswith(word, pos):
            return None
        pos += len(word)
    return pos


def parse_call(text, g):
    """(name, {key: raw value}) of one call `text` (from its open mark to its close mark); CallError when it does not parse: not in
    the grammar (the JSON form among them), stray text, a key twice, an empty name or key, or not closed."""
    pos = _expect(text, 0, g.open)
    if pos is None:
        raise CallError('not opened as a call')
    close = g.name_close.strip()
    j = text.find(close, pos) if close else -1
    if j < 0:
        raise CallError('no end of the name')
    name = text[pos:j].strip()
    if not name or any(c.isspace() or c == '<' for c in name):
        raise CallError('no name')
    pos = j + len(close)
    lead = g.key_close[len(g.key_close.rstrip()):]           # the whitespace the template writes before a value
    trail = g.value_close[:len(g.value_close) - len(g.value_close.lstrip())]   # and after it
    args = {}
    while True:
        after = _expect(text, pos, g.end)
        if after is not None:
            if text[after:].strip():
                raise CallError('text after the call')
            return name, args
        p = _expect(text, pos, g.param_open)
        if p is None:
            raise CallError('text where an argument or the end was due')
        kc = g.key_close.strip()
        k = text.find(kc, p)
        if k < 0:
            raise CallError('no end of an argument name')
        key = text[p:k].strip()
        if not key or any(c.isspace() or c == '<' for c in key):
            raise CallError('no argument name')
        if key in args:
            raise CallError('an argument twice')
        vstart = k + len(kc)
        vc = g.value_close.strip()
        v = text.find(vc, vstart)
        if v < 0:
            raise CallError('an argument not closed')
        value = text[vstart:v]
        if lead and value.startswith(lead):
            value = value[len(lead):]
        if trail and value.endswith(trail):
            value = value[:-len(trail)]
        args[key] = value
        pos = v + len(vc)


def parse_calls(text, g):
    """Every call in `text`, in order, as (name, args, None) or (None, None, the CallError's reason): from each open mark to the
    next close mark; an open mark with no close after it is one call that does not parse."""
    out, pos = [], 0
    while True:
        i = text.find(g.open_mark, pos)
        if i < 0:
            return out
        j = text.find(g.close_mark, i)
        if j < 0:
            out.append((None, None, 'not closed'))
            return out
        try:
            out.append(parse_call(text[i:j + len(g.close_mark)], g) + (None,))
        except CallError as e:
            out.append((None, None, str(e)))
        pos = j + len(g.close_mark)


# --- the tools ------------------------------------------------------------------------------------------------------------------

_BIN = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b}
_UNARY = {ast.UAdd: lambda a: a, ast.USub: lambda a: -a}


def calc_value(expression):
    """The exact value of an expression of integers with + - * / ( ) and unary signs, as a Fraction; ToolError for anything else
    (a power, a decimal, a name, a call, a boolean) and for a division by zero."""
    try:
        tree = ast.parse(expression.strip(), mode='eval')
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        raise ToolError('cannot read the expression') from None

    def ev(n):
        if isinstance(n, ast.Constant) and type(n.value) is int:   # `True` is an int to isinstance; not a number here
            return Fraction(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Div) and b == 0:
                raise ToolError('division by zero')
            return _BIN[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UNARY:
            return _UNARY[type(n.op)](ev(n.operand))
        raise ToolError('not an expression of integers with + - * / and parentheses')
    try:
        return ev(tree.body)
    except RecursionError:
        raise ToolError('the expression is nested too deep') from None


# The most digits a result is written with: Python's own default for writing an integer (sys.int_info.default_max_str_digits, 4300),
# fixed here so the answer does not depend on a process-wide setting another module changes (mathbackend/sim_numbers.py lifts it).
MAX_DIGITS = 4300


def spell(value):
    for part in (value.numerator, value.denominator):
        if abs(part).bit_length() > MAX_DIGITS * 3.3219280948873626:   # log2(10): more bits than MAX_DIGITS decimal digits hold
            raise ToolError('the value has too many digits to write')
    try:
        return str(value.numerator) if value.denominator == 1 else '%d/%d' % (value.numerator, value.denominator)
    except ValueError:   # Python's own limit, where it is lower than ours
        raise ToolError('the value has too many digits to write') from None


def calc(expression):
    return spell(calc_value(expression))


def lookup(args, data, schema):
    """One field of one register entry: the argument `field` names the field, the schema's other required argument the entry."""
    register = data.get('register') or {}
    entry_key = next(k for k in schema.get('required', ()) if k != 'field')
    name = args[entry_key]
    if name not in register:
        raise ToolError('no entry: %s' % name)
    if args['field'] not in register[name]:
        raise ToolError('no field: %s' % args['field'])
    return str(register[name][args['field']])


def search(args, data):
    """(reply, source) of one `search` call: the retriever's extract of its top atom for the query the model wrote, as plain text, and
    the atom's provenance (for the record); ToolError when nothing is found."""
    r = data.get('retriever')
    if r is None:
        raise ToolError('no retriever')
    query = str(args['query'])
    atom, text = r.extract(r.retrieve(data.get('row_id'), query), query)
    if atom is None or not text:
        raise ToolError('no result')
    return text, dict(atom_id=atom.atom_id, source_url=atom.source_url, char_span=atom.char_span, form=getattr(r, 'form', None))


def _function(tool):
    return tool.get('function', tool)


def tool_names(tools):
    return [_function(t).get('name') for t in tools or ()]


def dispatched(row):
    """True when this row's calls are the dispatcher's: it brings a tool the dispatcher knows and its suite does not score the call
    itself (suite `tool_call`, whose rows keep the path they had before TL1: rendered, never answered). The one test run_rows, Rollout
    and tir4b's grammar check share."""
    return bool(row) and row.get('suite') not in NOT_ANSWERED and any(n in KNOWN for n in tool_names(row.get('tools')))


def check_tools(tools, data):
    """Why the dispatcher cannot answer these tools (a string), or None. Raises nothing."""
    import jsonschema
    names = tool_names(tools)
    if len(set(names)) != len(names):
        return 'a tool named twice'
    unknown = [n for n in names if n not in KNOWN]
    if unknown:
        return 'tools the dispatcher does not know: %s' % ', '.join(map(str, unknown))
    for t in tools:
        f = _function(t)
        params = f.get('parameters') or {'type': 'object', 'properties': {}}
        try:
            jsonschema.validators.validator_for(params).check_schema(params)
        except jsonschema.SchemaError as e:
            return 'the schema of %s: %s' % (f['name'], e.message)
        if f['name'] == 'lookup':
            req = params.get('required') or []
            if 'field' not in req or len([k for k in req if k != 'field']) != 1:
                return 'lookup needs `field` and one entry argument, both required'
            if not isinstance((data or {}).get('register'), dict):
                return 'lookup with no register'
        if f['name'] == 'calc' and (params.get('required') or []) != ['expression']:
            return 'calc needs one required argument, `expression`'
        if f['name'] == 'search':
            if (params.get('required') or []) != ['query'] or ((params.get('properties') or {}).get('query') or {}).get('type') != 'string':
                return 'search needs one required string argument, `query`'
            if (data or {}).get('retriever') is None:
                return 'search with no retriever'
    return None


class Dispatcher:
    def __init__(self, tools, data, grammar):
        import jsonschema
        self.g, self.data = grammar, data or {}
        self.schemas = {}
        for t in tools:
            f = _function(t)
            params = f.get('parameters') or {'type': 'object', 'properties': {}}
            self.schemas[f['name']] = (params, jsonschema.validators.validator_for(params)(params))

    def name(self, text):
        """The name the call `text` gives, or None when it does not parse."""
        try:
            return parse_call(text, self.g)[0]
        except CallError:
            return None

    def check(self, name, raw):
        """The arguments read by the schema's types; ToolError with the plain reason when they break the schema."""
        from jsonschema.exceptions import best_match
        params, validator = self.schemas[name]
        props = params.get('properties') or {}
        args = {}
        for k, v in raw.items():
            want = (props.get(k) or {}).get('type', 'string')
            if want == 'string' or isinstance(want, list) and 'string' in want:
                args[k] = v
                continue
            try:
                args[k] = json.loads(v)
            except ValueError:
                args[k] = v   # left as written: the schema refuses it
        err = best_match(validator.iter_errors(args))
        if err is not None:
            raise ToolError(err.message[:300])
        return args

    def answer(self, text):
        """dict(kind, tool, arguments, reply) for one call `text`: kind 'ok', 'malformed' (F3) or 'tool error'."""
        try:
            name, raw = parse_call(text, self.g)
        except CallError:
            return dict(kind='malformed', tool=None, arguments=None, reply='the call does not parse')
        if name not in self.schemas:
            return dict(kind='malformed', tool=name, arguments=raw, reply='unknown tool: %s' % name)
        try:
            args = self.check(name, raw)
        except ToolError as e:
            return dict(kind='malformed', tool=name, arguments=raw, reply='invalid arguments: %s' % e)
        source = None
        try:
            if name == 'calc':
                reply = calc(args['expression'])
            elif name == 'search':
                reply, source = search(args, self.data)
            else:
                reply = lookup(args, self.data, self.schemas[name][0])
        except ToolError as e:
            return dict(kind='tool error', tool=name, arguments=args, reply=str(e))
        out = dict(kind='ok', tool=name, arguments=args, reply=reply)
        if source is not None:
            out['source'] = source
        return out
