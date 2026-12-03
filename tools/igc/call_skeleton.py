"""call_skeleton.py: `--call-skeleton`, MIP-Tools TL6 = MIP-Syntax SY2 (modules master plan; the MCP Adapter design, ruling 4 of
2026-12-01: "software fills the fixed parts of a call and the model writes only the slots"; route (a) of the Syntax draft, section 1).

When a call opens in the thinking (the template's open mark, `<tool_call>` on the 4B), software forces the parts of the call the template
and the row's schemas fix, in the template's own text (tool_dispatch.call_grammar, read from the chat template, never per model name):
- the rest of the open (`\\n<function=` on the 4B);
- the name, when the row offers one tool, with its close (`>`); with several tools the name and its close are the model's;
- each required key's wrapper in the schema's order (`\\n<parameter=KEY>\\n`);
- a value the schema fixes (`const`, or an `enum` of one value), with its close;
- the end of the call (`\\n</function>\\n</tool_call>`), when every required key is written and no optional key is left.
Where the next part is a choice (an optional key left: the end, or the wrapper of one of those keys), the plan spells every choice and
the model's own token picks the branch. The slots are the model's: a value the schema does not fix, from the key's wrapper up to the
value's close, which the model writes itself (software cannot know where an unbounded value ends: forcing at the first `</` would
rewrite a value such as `</x>`); after the model's value close the next fixed part is forced.

`due(after, spec)` is a pure function of the call's text so far (from just after the open mark) and the row's schemas, so a request cut
and resumed needs no state: it returns the texts that continue the call through every fixed part up to the next slot or the call's end
(one text, or one per choice), '' when the text is inside a slot, or None when the text has left the template's form (counted
`off-template`; nothing is forced). The plan is a ValueDag of those texts, mode `force` (the shim raises the model's own candidates
that spell it, else inserts and forces it), kind `call skeleton`; the call's close mark is spelled by its own token alone, so the
driver's `</tool_call>` stop and dispatch see it.

The rule of voice: the forced text is the model's own call format and the schema's names, nothing else (draft section 5).
Only in the thinking (ruling 4: calls in the thinking first; nothing is steered after `</think>`).
"""
from tools.igc.syntax_guard import CallSpec  # noqa: F401  (the spec a caller builds)

KIND = 'call skeleton'


def _fixed_value(sub):
    """The text of a value the schema fixes (const, or an enum of one), as the template writes it (a string raw, anything else as
    JSON), or None."""
    import json
    if not isinstance(sub, dict):
        return None
    if 'const' in sub:
        v = sub['const']
    elif isinstance(sub.get('enum'), list) and len(sub['enum']) == 1:
        v = sub['enum'][0]
    else:
        return None
    return v if isinstance(v, str) else json.dumps(v)


def _order(params):
    """(required keys in the schema's property order, then any required key not in properties; the optional keys in order)."""
    props = list((params or {}).get('properties') or {})
    req = list((params or {}).get('required') or ())
    ordered = [k for k in props if k in req] + [k for k in req if k not in props]
    return ordered, [k for k in props if k not in req]


def _next(spec, name, written):
    """The fixed texts after a complete argument (or the name), from `written` (keys done): a list of choices, each running through
    every fixed part to the next slot or the end. Recursion follows fixed values."""
    g = spec.g
    params = (spec.tools or {}).get(name) or {}
    props = params.get('properties') or {}
    req, opt = _order(params)
    left = [k for k in req if k not in written]
    if left:
        keys = left[:1]
    else:
        keys = [k for k in opt if k not in written]
    outs = [] if left else [g.end]
    for k in keys:
        head = g.param_open + k + g.key_close
        v = _fixed_value(props.get(k))
        if v is None:
            outs.append(head)
            continue
        for tail in _next(spec, name, written + [k]):
            outs.append(head + v + g.value_close + tail)
    return outs


def _against(rest, choices):
    """rest (what the model wrote since the last boundary) against the fixed choices: ('due', [rests of the choices it begins]) |
    ('past', choice) when it holds a whole choice | ('off', None)."""
    whole = [c for c in choices if rest.startswith(c)]
    if whole:
        return 'past', max(whole, key=len)
    begun = [c[len(rest):] for c in choices if c.startswith(rest)]
    if begun:
        return 'due', begun
    return 'off', None


def due(after, spec):
    """See the module's docstring. `after`: the call's text from just after the open mark."""
    g = spec.g
    if not g.open.startswith(g.open_mark):
        return None
    tools = spec.tools or {}
    names = list(tools)
    head = g.open[len(g.open_mark):]
    first = [head + names[0] + g.name_close + t for t in _next(spec, names[0], [])] if len(names) == 1 else [head]
    state, got = _against(after, first)
    if state == 'due':
        return got if got else ''
    if state == 'off':
        return None
    pos = len(head)
    if len(names) == 1:
        name = names[0]
        pos += len(name) + len(g.name_close)
        written = []
        # the fixed part may have run past the name through fixed values; re-read the arguments from the name's close
    else:
        j = after.find(g.name_close, pos)
        if j < 0:
            return ''   # the model is writing the name
        name = after[pos:j]
        if name not in tools:
            return None
        pos = j + len(g.name_close)
        written = []
    vc = g.value_close.strip()
    while True:
        choices = _next(spec, name, written)
        rest = after[pos:]
        state, got = _against(rest, choices)
        if state == 'due':
            return got if got else ''
        if state == 'off':
            # the model may have written a key of its own choosing (an optional key with a free value) or left the form
            p = g.param_open
            if not rest.startswith(p):
                return None
            k = rest.find(g.key_close, len(p))
            if k < 0:
                return ''
            key = rest[len(p):k]
            params = tools.get(name) or {}
            if key in written or key not in (params.get('properties') or {}):
                return None
            vstart = pos + k + len(g.key_close)
        else:
            if got == g.end or got.endswith(g.end):
                return None if after[pos + len(got):].strip() else ''   # the call is whole: nothing is due
            # a choice ending at a key's wrapper (the value is a slot): find its key
            last = got.rfind(g.param_open)
            key = got[last + len(g.param_open):len(got) - len(g.key_close)]
            for chunk in got.split(g.param_open)[1:-1]:   # keys whose fixed values the choice ran through
                written.append(chunk[:chunk.index(g.key_close)])
            vstart = pos + len(got)
        written.append(key)
        v = after.find(vc, vstart)
        if v < 0:
            return ''   # the model is writing the value
        pos = v + len(vc)
        # the template's value close may carry whitespace before the mark (`\n</parameter>`): what the model wrote is the slot's end


def build_plan(texts, pieces, close_id, close_mark, kind=KIND):
    """A Plan (mip_planner.Plan) that spells every text; a text ending in the call's close mark ends with the close token alone."""
    from tools.igc.mip_planner import Plan
    from tools.igc.token_trie import ValueDag
    dags = []
    for t in texts:
        d = close_dag(t, pieces, close_id, close_mark)
        if d is not None:
            dags.append((t, d))
    if not dags:
        return None
    if len(dags) == 1:
        t, d = dags[0]
        return Plan(t, d, kind, [], '', t, mode='force')
    dag = ValueDag.union([d for _, d in dags], pieces)
    if dag is None:
        return None
    alts = tuple(t for t, _ in dags)
    return Plan(alts[0], dag, kind, [], '', alts[0], alts=alts, mode='force')


def close_dag(text, pieces, close_id, close_mark):
    """ValueDag.build, except that a text ending in the close mark spells the mark with its own token only (the driver stops and
    dispatches on that token; `</` `tool` `_call` `>` would read the same and dispatch nothing)."""
    from tools.igc.token_trie import ValueDag
    if close_id is None or not close_mark or not text.endswith(close_mark):
        return ValueDag.build(text, pieces)
    body = text[:-len(close_mark)]
    if not body:
        return ValueDag([{close_id: 1}], 1)
    d = ValueDag.build(body, pieces)
    if d is None:
        return None
    n = d.end
    edges = [dict(e) for e in d.edges]
    edges[n] = {close_id: n + 1}
    edges.append({})
    return ValueDag(edges, n + 1)
