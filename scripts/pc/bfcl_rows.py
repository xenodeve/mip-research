"""bfcl_rows.py: BFCL single-turn (simple_python, multiple, parallel) as tir4b rows of suite `tool_call`, the bed of MIP-Syntax SY6 and
MIP-Tools TL8 (modules master plan). CPU only; no model is run and no network is used. The set files are untrusted data: run this
script with `python -I`.

FIXED BEFORE ANY ROW OF THE ARM HALF WAS READ (2026-12-03): sets, split, seen (the first three), draws, tools, question; the gold
rules marked "SET AFTER THE GATE" below were written after the CPU gate had printed the schema errors of three arm-half rows.
  sets        BFCL_v4_simple_python (400; the same 400 questions as v3 `simple`, compared field by field, so v3 simple is not taken
              too), BFCL_v3_multiple (200), BFCL_v3_parallel (200): one call to one function, one call chosen among 2-4 functions,
              several calls in one reply. Local copies, each checked against mip-work/sets/manifest.json's sha256 before use.
              Apache-2.0 (HF card and the gorilla repository's GitHub metadata).
  split       the Tools draft's (docs/plans/2026-12-01-mip-tools-mcp-plan.md, section 0): first hex digit of
              sha256("tools-1201:" + set + ":" + id), 0-7 the arm half, 8-f the final half. The draft names no set string for BFCL (B2; B1 used `B1`); the set
              strings here are the files' names (BFCL_v4_simple_python, BFCL_v3_multiple, BFCL_v3_parallel), and TL8 must adopt
              them to share these halves (not re-split: arm rows have been read). The final half is
              counted by id only: no row of it is written, no field of it read beyond its id.
  seen        simple_python_0, _1 and _2 (v3 simple_0-2, the same questions) were printed while the set's format was read; they are
              development rows, left out of every draw (listed in the register). SET AFTER THE GATE: simple_python_96, multiple_119
              and parallel_88, whose schema errors the gate printed, are seen too (the first two are dropped anyway, below).
  draws       the first-pass rows: the first 100 arm-half rows of each set in hash order (ascending split hash), seen rows left out;
              the length probe: the first 10 of each of those (stage 1 of the Syntax draft, section 4).
  tools       BFCL's own conversion for an open model's native call format (bfcl_eval/model_handler/utils.py convert_to_tool and
              _cast_to_openai_type, constants/type_mappings.py GORILLA_TO_OPENAPI, gorilla commit
              6ea57973c7a6097fd7c5915698c54c17c5b1b6c8, Apache-2.0; reimplemented here, not copied): '.' in a name becomes '_'
              (OSSMODEL style), the parameters' type `object`, each property's type mapped (a float also gets `format: float` and
              " This is a float type value." on its description), a property with no type or an unknown one `string`; nested
              properties and items mapped the same way. Wrapped as {"type": "function", "function": {...}} for the chat template.
  question    the one user turn's content, verbatim; nothing added (suite_score: tir4b's prompt_text adds nothing to a suite row).
  gold        SET AFTER THE GATE (the required-key rule and the drop): `answer` (what suite_score.tool_call_right reads): one canonical call per gold call, in BFCL's order; for each parameter
              the first alternative, a parameter whose alternatives include "" (may be omitted) left out unless the schema requires
              it (then its first other alternative); a nested dict's values the same way. A row whose canonical gold breaks its own
              converted schema (jsonschema) is dropped with that reason: a model writing the gold would be counted S2. BFCL accepts any alternative, any order of parallel calls and normalises strings, so the rule's score on these
              rows is a strict lower bound of BFCL's; the faithful checker is TL8's. `bfcl_possible` keeps every alternative (names
              converted) for it. Neither is written into the repository.

Files (outside the repository, --out): bfcl-arm.jsonl (every usable arm-half row, hash order), rows-fp.jsonl (the first pass's 300),
rows-probe.jsonl (the probe's 30), register.json (the split: every id with its half, the seen ids, the draws, the files' sha256 and,
with --tok, the gate). Into the repository (--ids): the same register without anything of a row's text or gold.

  python -I scripts/pc/bfcl_rows.py --sets C:/Users/xenod/mip-work/sets --out C:/Users/xenod/mip-work/syntax \
      --ids results/modules-1202/sy6-bfcl-rows.json --tok C:/Users/xenod/mip-work/q4b-hf
"""
import argparse
import copy
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # -I drops the script's folder and PYTHONPATH: the repository root
from tools.igc.suite_score import suite_row  # noqa: E402

SALT = 'tools-1201:'
SETS = (('BFCL_v4_simple_python', 'bfcl_v4_simple_python', 'bfcl_v4/BFCL_v4_simple_python.json',
         'bfcl_v4/possible_answer/BFCL_v4_simple_python.json', 400),
        ('BFCL_v3_multiple', 'bfcl', 'bfcl/BFCL_v3_multiple.json', 'bfcl/possible_answer/BFCL_v3_multiple.json', 200),
        ('BFCL_v3_parallel', 'bfcl', 'bfcl/BFCL_v3_parallel.json', 'bfcl/possible_answer/BFCL_v3_parallel.json', 200))
SEEN = {'simple_python_0', 'simple_python_1', 'simple_python_2',   # printed while the format was read
        'simple_python_96', 'multiple_119', 'parallel_88'}              # their schema errors printed by the gate, 2026-12-03
FIRST_PASS, PROBE = 100, 10
BFCL_SOURCE = 'ShishirPatil/gorilla 6ea57973c7a6097fd7c5915698c54c17c5b1b6c8 bfcl_eval (convert_to_tool, GORILLA_TO_OPENAPI)'

GORILLA_TO_OPENAPI = {   # bfcl_eval/constants/type_mappings.py at BFCL_SOURCE, read 2026-12-03
    'integer': 'integer', 'number': 'number', 'float': 'number', 'string': 'string', 'boolean': 'boolean', 'bool': 'boolean',
    'array': 'array', 'list': 'array', 'dict': 'object', 'object': 'object', 'tuple': 'array', 'any': 'string', 'byte': 'integer',
    'short': 'integer', 'long': 'integer', 'double': 'number', 'char': 'string', 'ArrayList': 'array', 'Array': 'array',
    'HashMap': 'object', 'Hashtable': 'object', 'Queue': 'array', 'Stack': 'array', 'Any': 'string', 'String': 'string',
    'Bigint': 'integer'}


def split_hash(set_name, rid):
    return hashlib.sha256((SALT + set_name + ':' + rid).encode('utf-8')).hexdigest()


def half(set_name, rid):
    return 'arm' if split_hash(set_name, rid)[0] in '01234567' else 'final'


def _name(name):
    return name.replace('.', '_')


def _cast(schema):
    """One property's schema with BFCL's type mapping applied (in place on a copy the caller owns)."""
    t = schema.get('type')
    if t == 'float':
        schema['format'] = 'float'
        schema['description'] = schema.get('description', '') + ' This is a float type value.'
    schema['type'] = GORILLA_TO_OPENAPI.get(t, 'string') if t is not None else 'string'
    if isinstance(schema.get('properties'), dict):
        for v in schema['properties'].values():
            _cast(v)
    if isinstance(schema.get('items'), dict):
        _cast_items(schema['items'])
    return schema


def _cast_items(items):
    """An array's items: the type mapped (no float note: BFCL adds it to a property only), nested items and properties the same way."""
    t = items.get('type')
    items['type'] = GORILLA_TO_OPENAPI.get(t, 'string') if t is not None else 'string'
    if isinstance(items.get('properties'), dict):
        for v in items['properties'].values():
            _cast(v)
    if isinstance(items.get('items'), dict):
        _cast_items(items['items'])


def convert_function(fn):
    f = copy.deepcopy(fn)
    f['name'] = _name(f['name'])
    params = f.setdefault('parameters', {})
    params['type'] = 'object'
    for v in params.setdefault('properties', {}).values():
        _cast(v)
    return {'type': 'function', 'function': f}


def gold_fits(tools, call):
    import jsonschema
    p = next(t['function']['parameters'] for t in tools if t['function']['name'] == call['name'])
    return jsonschema.validators.validator_for(p)(p).is_valid(call['arguments'])


def schema_errors(tool):
    """None when the tool's parameters are a valid JSON Schema (the validator its $schema names, else the latest), else the reason."""
    import jsonschema
    p = tool['function']['parameters']
    try:
        jsonschema.validators.validator_for(p).check_schema(p)
    except jsonschema.SchemaError as e:
        return e.message
    return None


def _first(alts):
    """The canonical value of one parameter's alternatives; a nested dict's own alternatives resolved the same way."""
    v = alts[0]
    if isinstance(v, dict) and v and all(isinstance(x, list) for x in v.values()):
        return {k: _first(a) for k, a in v.items() if a and '' not in a}
    return v


def canonical_calls(ground_truth, required=None):
    """One call per gold call: each parameter's first alternative; a parameter that may be omitted ("" among its alternatives) left
    out, unless its function's schema requires it (`required`: converted name -> required keys), then its first other alternative."""
    calls = []
    for g in ground_truth:
        (name, params), = g.items()
        need = set((required or {}).get(_name(name), ()))
        args = {}
        for k, a in params.items():
            if a and '' not in a:
                args[k] = _first(a)
            elif k in need and any(x != '' for x in a):
                args[k] = _first([x for x in a if x != ''])
        calls.append(dict(name=_name(name), arguments=args))
    return calls


def possible(ground_truth):
    return [{_name(n): p for n, p in g.items()} for g in ground_truth]


def make_row(set_name, raw, gold):
    """A tool_call row, or (None, reason) when it is dropped."""
    if gold.get('id') != raw.get('id'):
        return None, 'gold id differs'
    q = raw.get('question')
    if not (isinstance(q, list) and len(q) == 1 and len(q[0]) == 1 and q[0][0].get('role') == 'user'
            and isinstance(q[0][0].get('content'), str) and q[0][0]['content'].strip()):
        return None, 'not one user turn'
    tools = [convert_function(f) for f in raw['function']]
    offered = {t['function']['name'] for t in tools}
    gt = gold.get('ground_truth')
    if not isinstance(gt, list) or not gt or not all(isinstance(g, dict) and len(g) == 1 for g in gt):
        return None, 'gold is not a list of one-function calls'
    calls = canonical_calls(gt, required={t['function']['name']: t['function']['parameters'].get('required', []) for t in tools})
    if any(c['name'] not in offered for c in calls):
        return None, 'gold names a function not offered'
    if any(schema_errors(t) for t in tools):
        return None, 'a converted schema is not valid JSON Schema'
    if any(not gold_fits(tools, c) for c in calls):   # a model that wrote the gold would be counted S2: the set's error, not the model's
        return None, 'the gold breaks its own schema'
    row = dict(id='bfcl-' + raw['id'], suite='tool_call', question=q[0][0]['content'], answer=calls, tools=tools, set=set_name,
               bfcl_id=raw['id'], half='arm', bfcl_possible=possible(gt),
               renamed={_name(f['name']): f['name'] for f in raw['function'] if '.' in f['name']})
    try:
        suite_row(row)
    except ValueError as e:
        return None, 'suite_row refuses it: ' + str(e)
    return row, None


def rank(rows):
    rows = sorted(rows, key=lambda r: split_hash(r['set'], r['bfcl_id']))
    for i, r in enumerate(rows):
        r['hash_rank'] = i
    return rows


def first(ranked, n, seen=()):
    return [r for r in ranked if r['bfcl_id'] not in seen][:n]


def render_calls(tok, row, json_values=True):
    """The row's gold calls in the 4B's own call format, by its chat template. The template writes a string value as it is, a mapping or a
    list with `tojson`, and any other value with Jinja's `| string` (a bool as `True`, null as `None`), while the dispatcher and the suite's rule read a
    value that is not a string as JSON (suite_score.same_argument), so with json_values every value that is not a string is handed to
    the template as its JSON text; without it the template's own rendering is kept (a diagnostic: what a model copying its
    template's form would write)."""
    def val(v):
        return v if isinstance(v, str) or not json_values else json.dumps(v)
    msgs = [{'role': 'user', 'content': row['question']},
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'type': 'function', 'function': {'name': c['name'], 'arguments': {k: val(v) for k, v in c['arguments'].items()}}}
                for c in row['answer']]}]
    r = tok.apply_chat_template(msgs, tools=row['tools'], tokenize=False)
    return r[r.index('<tool_call>', r.rindex('<|im_start|>assistant')):r.rindex('</tool_call>') + len('</tool_call>')]


def gate_row(tok, row):
    """The bed can show the claim, per row: the gold calls in the 4B's own call format (render_calls), read by --syntax-count's
    reader (syntax_guard.answer_record), by the dispatcher's schema check (schema_kind) and scored by the suite's rule. A row whose gold
    reads broken would count the reader's error as S2 or S3. `template_schema_broken`: the same with the template's own rendering of
    values that are not strings (a diagnostic, not a gate)."""
    from tools.igc.suite_score import right
    from tools.igc.syntax_guard import answer_record
    calls = render_calls(tok, row)
    text = 'ok</think>\n\n' + calls
    rec = answer_record(tok, tok.encode(text, add_special_tokens=False), tok.convert_tokens_to_ids('</think>'), row['tools'])
    blocks = rec['blocks']
    one = [m.group(0) for m in _CALL.finditer(calls)]
    native = [m.group(0) for m in _CALL.finditer(render_calls(tok, row, json_values=False))]
    return dict(engine=rec['engine'], blocks=len(blocks), calls=len(row['answer']),
                broken=sum(b.get('broken_at') is not None for b in blocks), unclosed=sum(b.get('close_at') is None for b in blocks),
                schema_broken=sum(schema_kind(tok, row['tools'], c) == 'malformed' for c in one), right=right(row, text),
                template_schema_broken=sum(schema_kind(tok, row['tools'], c) == 'malformed' for c in native),
                template_literal=sum(schema_kind(tok, row['tools'], c) == 'template literal' for c in native))


_CALL = re.compile(r'<tool_call>.*?</tool_call>', re.S)


_LITERALS = {}


def literals_of(tok):
    """tool_dispatch.template_literals, read once per tokenizer object."""
    from tools.igc import tool_dispatch as td
    if id(tok) not in _LITERALS or _LITERALS[id(tok)][0] is not tok:
        _LITERALS[id(tok)] = (tok, td.template_literals(tok))
    return _LITERALS[id(tok)][1]


def call_reading(tok, tools, call):
    """One closed call `call` by the dispatcher's reading (tool_dispatch.Dispatcher.answer's first three steps, the rule of SY1's
    recount, scripts/pc/sy_reach_tl3.py), nothing run: 'S3' when it does not parse in the template's grammar or names a tool not
    offered; 'S2' when it breaks its tool's schema (jsonschema); 'template literal' when it fits only once a value that is not a
    string, written as one of the template's own literals (`True`, `False`, `None` on the 4B: tool_dispatch.template_literals, read
    from the template), is read as that literal's value: the model's format, not a schema break (ruling, advisor 2026-12-03), counted
    apart; 'ok' when it fits as written. Only a whole value is a literal: `[True]` is not the template's (it writes a list with tojson)."""
    from tools.igc import tool_dispatch as td
    d = td.Dispatcher(tools, {}, td.grammar_for(tok))
    try:
        name, raw = td.parse_call(call, d.g)
    except td.CallError:
        return 'S3'
    if name not in d.schemas:
        return 'S3'
    try:
        d.check(name, raw)
        return 'ok'
    except td.ToolError:
        pass
    lits = literals_of(tok)
    props = d.schemas[name][0].get('properties') or {}

    def typed(k):
        want = (props.get(k) or {}).get('type', 'string')
        return not (want == 'string' or isinstance(want, list) and 'string' in want)
    read = {k: json.dumps(lits[v.strip()]) if typed(k) and v.strip() in lits else v for k, v in raw.items()}
    if read != raw:
        try:
            d.check(name, read)
            return 'template literal'
        except td.ToolError:
            pass
    return 'S2'


def schema_kind(tok, tools, call):
    """call_reading folded for the gate: 'malformed' for S2 or S3, else 'ok' or 'template literal'. The count's own grammar
    (--syntax-count) binds types and required keys too since 2026-12-03, but S2 is still read this way after the run: one reading
    for the count, the dispatcher's (scripts/pc/syntax_counts.py)."""
    r = call_reading(tok, tools, call)
    return 'malformed' if r in ('S2', 'S3') else r


def dump_jsonl(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows), encoding='utf-8', newline='\n')


def _read(sets, manifest, key, rel, want):
    path = sets / rel
    entry = manifest[key]['files']
    sha = next((f['sha256'] for f in entry if f['path'].replace('\\', '/').endswith(rel)), None) if isinstance(entry, list) \
        else entry.get(rel, '').rstrip('.')
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if not sha or not got.startswith(sha):
        raise SystemExit(f'{path}: sha256 is not the manifest\'s')
    raw = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if len(raw) != want or len({r.get('id') for r in raw}) != want:
        raise SystemExit(f'{path}: {len(raw)} rows read, {want} expected (or an id repeats)')
    return raw, got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sets', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', required=True)
    ap.add_argument('--tok', default=None, help="the 4B's tokenizer folder: run the gate on every arm row")
    a = ap.parse_args()
    sets, out = Path(a.sets), Path(a.out)
    manifest = json.loads((sets / 'manifest.json').read_text(encoding='utf-8'))
    arm, per_set, split, source_sha = [], {}, {}, {}
    for name, key, qrel, grel, want in SETS:
        raw, qsha = _read(sets, manifest, key, qrel, want)
        golds, gsha = _read(sets, manifest, key, grel, want)
        source_sha[qrel], source_sha[grel] = qsha, gsha
        gold_by_id = {g['id']: g for g in golds}   # an arm-half id's gold only is used below
        rows, dropped, final_ids = [], [], []
        for r in raw:
            h = half(name, r['id'])
            split[name + ':' + r['id']] = h
            if h == 'final':
                final_ids.append(r['id'])
                continue
            row, reason = make_row(name, r, gold_by_id.get(r['id'], {}))
            if reason:
                dropped.append(dict(id=r['id'], reason=reason))
            else:
                rows.append(row)
        ranked = rank(rows)
        per_set[name] = dict(source_rows=len(raw), arm=len(rows) + len(dropped), final=len(final_ids), usable=len(rows),
                             dropped=dropped, seen_in_arm=sorted(i for i in SEEN if any(r['bfcl_id'] == i for r in rows)),
                             first_pass=[r['id'] for r in first(ranked, FIRST_PASS, SEEN)],
                             probe=[r['id'] for r in first(ranked, PROBE, SEEN)],
                             arm_ids_hash_order=[r['id'] for r in ranked],
                             calls_per_row=dict(Counter(len(r['answer']) for r in rows)),
                             functions_offered=dict(Counter(len(r['tools']) for r in rows)))
        arm += ranked
    fp_ids = {i for s in per_set.values() for i in s['first_pass']}
    probe_ids = {i for s in per_set.values() for i in s['probe']}
    fp = [r for r in arm if r['id'] in fp_ids]
    probe = [r for r in arm if r['id'] in probe_ids]
    out.mkdir(parents=True, exist_ok=True)
    dump_jsonl(out / 'bfcl-arm.jsonl', arm)
    dump_jsonl(out / 'rows-fp.jsonl', fp)
    dump_jsonl(out / 'rows-probe.jsonl', probe)
    gate = None
    if a.tok:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(a.tok)
        per = {r['id']: gate_row(tok, suite_row(r)) for r in arm}
        bad = sorted(i for i, g in per.items() if g['broken'] or g['unclosed'] or g['schema_broken'] or g['blocks'] != g['calls'])
        gate = dict(rows=len(per), engine=sorted({g['engine'] for g in per.values()}), calls=sum(g['calls'] for g in per.values()),
                    schema_broken=sum(g['schema_broken'] for g in per.values()),
                    template_schema_broken_calls=sum(g['template_schema_broken'] for g in per.values()),
                    template_schema_broken_rows=sum(bool(g['template_schema_broken']) for g in per.values()),
                    template_literal_calls=sum(g['template_literal'] for g in per.values()),
                    template_literal_rows=sum(bool(g['template_literal']) for g in per.values()), blocks=sum(g['blocks'] for g in per.values()),
                    broken=sum(g['broken'] for g in per.values()),
                    unclosed=sum(g['unclosed'] for g in per.values()), rows_read_broken=bad,
                    right=sum(g['right'] for g in per.values()),
                    not_right=sorted(i for i, g in per.items() if not g['right']),
                    what='the gold calls rendered by the 4B chat template, read by syntax_guard.answer_record and scored by '
                         'suite_score.right: broken must be 0 (a broken gold is the reader\'s error), right should be every row')
    report = dict(plan='docs/plans/2026-12-02-modules-master-plan.md SY6 / TL8', script='scripts/pc/bfcl_rows.py', salt=SALT,
                  split="first hex digit of sha256('tools-1201:' + set + ':' + id): 0-7 arm, 8-f final",
                  licence='Apache-2.0 (HF card gorilla-llm/Berkeley-Function-Calling-Leaderboard; ShishirPatil/gorilla GitHub metadata)',
                  conversion=BFCL_SOURCE, manifest_note='manifest.json says 399 rows for bfcl_v4_simple_python and holds a '
                  '16-hex prefix of its sha256; the file has 400 rows (all 400 equal to v3 simple field by field) and its sha256 '
                  'starts with that prefix', seen_before_split=sorted(SEEN), draws=dict(first_pass=FIRST_PASS, probe=PROBE),
                  sets=per_set, source_sha256=source_sha, gate=gate,
                  files_sha256={n: hashlib.sha256((out / n).read_bytes()).hexdigest()
                                for n in ('bfcl-arm.jsonl', 'rows-fp.jsonl', 'rows-probe.jsonl')})
    (out / 'register.json').write_text(json.dumps(dict(report, split_by_id=split), indent=1), encoding='utf-8', newline='\n')
    ids = Path(a.ids)
    ids.parent.mkdir(parents=True, exist_ok=True)
    ids.write_text(json.dumps(report, indent=1), encoding='utf-8', newline='\n')
    print('arm', len(arm), 'first pass', len(fp), 'probe', len(probe),
          {k: (v['arm'], v['final'], v['usable'], len(v['dropped'])) for k, v in per_set.items()},
          'gate', gate and {k: gate[k] for k in ('rows', 'calls', 'blocks', 'broken', 'unclosed', 'schema_broken', 'right')})


if __name__ == '__main__':
    sys.exit(main())
