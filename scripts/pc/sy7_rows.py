"""sy7_rows.py: the SY7 bed of MIP-Syntax (modules master plan, SY6's next set): BFCL's harder single-turn categories as tir4b rows of
suite `tool_call`, and JSONSchemaBench's schemas as rows of suite `parse_json`, where the 4B is likely to break a structure (deep and
nested schemas, enums, required fields, long parallel calls), so that control's first pass can show room. CPU only; no model is run and
no network is used. The set files are untrusted data: run this script with `python -I`; it prints counts and ids only, never a row's
text, a gold or a validator's message (a message carries values).

FIXED BEFORE ANY ROW WAS READ (2026-12-05; nothing of these files had been opened when this was written; SY6 found no room on BFCL
simple / multiple / parallel, `results/modules-1202/sy6-bfcl-fp.json`):
  sets (BFCL)  gorilla-llm/Berkeley-Function-Calling-Leaderboard at the revision SY6 pinned (61fc0608cfd8, Apache-2.0: HF card and
               ShishirPatil/gorilla's GitHub metadata): BFCL_v3_parallel_multiple (200), BFCL_v3_live_simple (258), BFCL_v3_live_multiple
               (1053), BFCL_v3_live_parallel (16), BFCL_v3_live_parallel_multiple (24) (counts: the files' non-empty lines at that
               revision, counted before any line was parsed; the README's 1,037 for live_multiple is an older release's). Left out, by rule:
               live_irrelevance and live_relevance (no gold call: the first's gold is no call, the second accepts any call, so neither
               has a structure scored against a schema), exec_* (the executable variant of categories already taken or taken by SY6),
               multi_turn (a conversation with state, not a single-turn `tool_call` row).
  rows (BFCL)  bfcl_rows.make_row unchanged (SY6's rules: one user turn, BFCL's own convert_to_tool, one canonical gold call per gold call,
               a row whose gold breaks its own converted schema dropped, every drop counted with its reason); the row's `set` the file's
               name.
  sets (JSB)   epfl-dlab/JSONSchemaBench at revision 5bd0f4640bad (HF card `license: mit`; the code repository
               guidance-ai/jsonschemabench has no licence in GitHub's metadata and no LICENSE file in its listing, so none of its code is
               used; the schemas are gathered by the authors from third-party sources, GitHub, Kubernetes, API specifications, curated
               collections, per the card; no schema text enters this repository). The `test` split of Github_medium, Github_hard,
               Github_ultra, JsonSchemaStore, Kubernetes, Snowplow, WashingtonPost (586, 368, 50, 148, 320, 121, 38 rows by the HF
               dataset viewer). Left out, by rule: Github_trivial and Github_easy (the set's two lowest difficulty tiers), Glaiveai2K
               (function-call parameter schemas, the BFCL kind where SY6 found no room), the train / val splits (not the set's
               evaluation split) and data/* (the same schemas regrouped).
  rows (JSB)   id `jsb-<subset>-<unique_id>`, suite `parse_json`, `schema` the parsed schema, `set` `JSONSchemaBench_<subset>`, and the
               question PROMPT below + the `json_schema` text verbatim. Dropped, each counted with its reason: the text is not JSON or
               not a JSON object or boolean; the validator its `$schema` names (else the latest) refuses it (`check_schema`); a `$ref`
               does not resolve offline (the registry holds the schema itself and the JSON Schema metaschemas only, so nothing is ever
               fetched; jsonschema's default registry fetches a remote `$ref`, so every validator here is built with OFFLINE).
               SET AFTER THE FIRST RUN STOPPED ON IT (2026-12-05; only ids and sha256 of texts were counted, no text read): a
               `unique_id` that repeats inside its subset (JsonSchemaStore: 5 ids, 12 rows, each with differing texts) has every
               row dropped (the id cannot split them); a schema text that repeats under several ids of a subset (Kubernetes 38,
               Github_medium 1) is kept once, under the smallest `unique_id`, the others dropped ('text repeats'), so one question
               never sits in both halves. No id repeats across subsets and no text is in two subsets.
  split        first hex digit of sha256(SALT + set + ':' + id) with SALT `sy7-1205:` (new: none of these ids was split before), the
               id BFCL's `id` or JSB's `unique_id`: 0-7 the arm half, 8-f the final half. The final half is written mechanically
               (rows-sy7-final.jsonl); nothing of it is printed and no gate runs on it.
  draws        the first pass: per set, the arm half's usable rows in hash order (ascending split hash), the first FIRST_PASS[set]
               (all of them for live_parallel and live_parallel_multiple), leaving out a JSB row whose prompt is longer than MAX_PROMPT
               tokens on the 4B's tokenizer (kept in the arm file, counted); the probe: the first PROBE of each set's draw.
               Sizes from SY6's first pass (291 q in 31.5 min): about the same number of questions, split between the two kinds.
  reading      on a JSB row the reply's block (suite_score.the_block: the last closed ```json or untagged block, else the whole reply
               when it has no fence) is read json.loads then jsonschema (OFFLINE; `format` is not checked: an annotation by default),
               json_reading: `no answer` (the thinking never closed), `S5` (the reply's last fence never closed), `no block` (no block
               of that tag, or a reply with no fence that neither parses nor opens with `{` or `[`), `S1` (does not parse), `S2 hold`
               (breaks the schema at a keyword a grammar holds token by token: HOLDABLE), `S2 other` (only other keywords: pattern,
               format, bounds, lengths, oneOf / anyOf / allOf / not, conditionals, uniqueItems ...), `ok`. Beside it, --syntax-count's
               own blocks (S1 a ```json block that leaves JSON). A tool row is read as SY6 (scripts/pc/syntax_counts.py).
  reach        distinct control questions per set with S1 / S2 / S3 / S5 (BFCL, the dispatcher's and --syntax-count's readings) or
               S1 / S2 hold / S5 (JSB; S2 other counted apart, as a template literal is on BFCL); fewer than 5 = no room on that set
               (a pass needs at least 5 discordant pairs: advisor, 2026-12-03, the SY6 rule).
  reference    the CPU gate's reference structures: a BFCL row's gold calls (bfcl_rows.gate_row); a JSB row has no gold, so
               reference_instance builds one from the schema and jsonschema (OFFLINE), not the builder, decides whether it is valid;
               a row with no valid reference is kept (the reader of a ```json block is schema-free, so the gate's JSON part is shown on
               the rows that have one) and counted.

  python -I scripts/pc/sy7_rows.py --sets C:/Users/xenod/mip-work/sets --out C:/Users/xenod/mip-work/syntax \
      --ids results/modules-1205/sy7-rows.json --tok C:/Users/xenod/mip-work/q4b-hf
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # -I drops the script's folder and PYTHONPATH: the repository root
from scripts.pc import bfcl_rows as br  # noqa: E402
from tools.igc.suite_score import suite_row  # noqa: E402

SALT = 'sy7-1205:'
BFCL_KEY = 'bfcl_sy7'
BFCL_SETS = (   # (set, file, possible_answer file, rows in the file, first-pass draw; None = every usable arm row)
    ('BFCL_v3_parallel_multiple', 'bfcl/BFCL_v3_parallel_multiple.json', 'bfcl/possible_answer/BFCL_v3_parallel_multiple.json', 200, 60),
    ('BFCL_v3_live_simple', 'bfcl/BFCL_v3_live_simple.json', 'bfcl/possible_answer/BFCL_v3_live_simple.json', 258, 60),
    ('BFCL_v3_live_multiple', 'bfcl/BFCL_v3_live_multiple.json', 'bfcl/possible_answer/BFCL_v3_live_multiple.json', 1053, 60),
    ('BFCL_v3_live_parallel', 'bfcl/BFCL_v3_live_parallel.json', 'bfcl/possible_answer/BFCL_v3_live_parallel.json', 16, None),
    ('BFCL_v3_live_parallel_multiple', 'bfcl/BFCL_v3_live_parallel_multiple.json',
     'bfcl/possible_answer/BFCL_v3_live_parallel_multiple.json', 24, None))
JSB_KEY = 'jsonschemabench'
JSB_SUBSETS = (('Github_medium', 586), ('Github_hard', 368), ('Github_ultra', 50), ('JsonSchemaStore', 148), ('Kubernetes', 320),
               ('Snowplow', 121), ('WashingtonPost', 38))
JSB_DRAW = 20
PROBE = 3
CTX, NP = 393216, 13   # run-sy7.sh's server: -c 393216, -np LIVE + 1 = 13 (pc_firstpass.sh)
MAX_PROMPT = CTX // NP // 2   # an answer in flight's share of the unified KV pool, half of it for the prompt and half for the answer
REF_DEPTH = 32   # reference_instance's recursion bound: termination only; it changes the gate's coverage, never a reading
PROMPT = ('Write a JSON instance that is valid under the following JSON Schema. Give the instance in a ```json block.\n\n'
          'JSON Schema:\n')
HOLDABLE = frozenset(('type', 'required', 'enum', 'const', 'additionalProperties', 'unevaluatedProperties', 'properties',
                      'patternProperties', 'items', 'prefixItems', 'additionalItems', 'unevaluatedItems', 'minItems', 'maxItems',
                      'false schema'))   # what a JSON grammar compiled from the schema holds token by token (llguidance's %json)
_DATA_KEYS = ('enum', 'const', 'examples', 'default')   # values, not subschemas: a `$ref` key in them is data


def split_hash(set_name, rid):
    return hashlib.sha256((SALT + set_name + ':' + rid).encode('utf-8')).hexdigest()


def half(set_name, rid):
    return 'arm' if split_hash(set_name, rid)[0] in '01234567' else 'final'


# --- offline JSON Schema ------------------------------------------------------------------------------------------------------------

def _specs():
    from jsonschema_specifications import REGISTRY
    return REGISTRY


def _resource(schema):
    import referencing.jsonschema as rj
    return rj.specification_with(schema.get('$schema', '') if isinstance(schema, dict) else '',
                                 default=rj.DRAFT202012).create_resource(schema)


def OFFLINE(schema):  # noqa: N802 - named as the rule in the docstring
    """The validator for `schema` (by its `$schema`, else the latest) with a registry of the metaschemas and the schema itself: a
    `$ref` that is not in it raises referencing's Unresolvable, it is never fetched."""
    import jsonschema
    res = _resource(schema)
    reg = _specs().with_resource(res.id() or '', res) if isinstance(schema, dict) else _specs()
    return jsonschema.validators.validator_for(schema)(schema, registry=reg)


def _refs_resolve(schema):
    """True when every `$ref` string under `schema` (outside the data keywords) resolves in OFFLINE's registry, an `$id` / `id` on the
    way setting the base as JSON Schema says."""
    import referencing.jsonschema as rj
    res = _resource(schema)
    resolver = _specs().with_resource(res.id() or '', res).resolver(base_uri=res.id() or '')

    def walk(node, rs):
        if isinstance(node, dict):
            sub = node.get('$id', node.get('id'))
            if isinstance(sub, str) and node is not schema:
                rs = rs.in_subresource(rj.specification_with(node.get('$schema', ''), default=rj.DRAFT202012).create_resource(node))
            ref = node.get('$ref')
            if isinstance(ref, str):
                rs.lookup(ref)
            for k, v in node.items():
                if k not in _DATA_KEYS:
                    walk(v, rs)
        elif isinstance(node, list):
            for v in node:
                walk(v, rs)
    try:
        walk(schema, resolver)
        return True
    except Exception:   # noqa: BLE001 - Unresolvable, a bad pointer, a non-string $id: the row is dropped, the reason counted
        return False


def schema_problem(text):
    """None when the schema text is usable, else the drop reason (fixed before reading)."""
    import jsonschema
    try:
        schema = json.loads(text)
    except (ValueError, RecursionError):
        return None, 'not JSON'
    if not isinstance(schema, (dict, bool)):
        return None, 'not a JSON object or boolean'
    try:
        jsonschema.validators.validator_for(schema).check_schema(schema)
    except jsonschema.SchemaError:
        return None, 'check_schema refuses it'
    except Exception:   # noqa: BLE001 - an unknown $schema URI, a recursion: refused
        return None, 'check_schema refuses it'
    if isinstance(schema, dict):
        try:
            ok = _refs_resolve(schema)
        except RecursionError:
            ok = False
        if not ok:
            return None, 'a $ref does not resolve offline'
    return schema, None


def valid(schema, instance):
    """jsonschema's verdict (OFFLINE): True, False, or None when the validator itself fails (a $ref met only at validation time,
    a recursion)."""
    try:
        return OFFLINE(schema).is_valid(instance)
    except Exception:   # noqa: BLE001
        return None


def schema_errors(schema, instance):
    """The keywords of `instance`'s errors under `schema` (OFFLINE), or None when the validator fails."""
    try:
        return sorted({e.validator if e.validator is not None else 'false schema' for e in OFFLINE(schema).iter_errors(instance)})
    except Exception:   # noqa: BLE001
        return None


# --- the reading of a JSON reply -------------------------------------------------------------------------------------------------------

def json_reading(row, text):
    """(reading, keywords) of one answer on a JSB row (the docstring's `reading`)."""
    from tools.igc.suite_score import answered, blocks, parses_json, reply, the_block
    if not answered(text):
        return 'no answer', []
    body = reply(text)
    found, unclosed = blocks(body)
    if unclosed:
        return 'S5', []
    blk = the_block(text, ('json',))
    if blk is None:
        return 'no block', []
    if not parses_json(blk):
        if not found and not blk.lstrip().startswith(('{', '[')):
            return 'no block', []
        return 'S1', []
    kws = schema_errors(row['schema'], json.loads(blk))
    if kws is None:
        return 'validator failed', []
    if not kws:
        return 'ok', []
    return ('S2 hold' if any(k in HOLDABLE for k in kws) else 'S2 other'), kws


# --- a reference instance --------------------------------------------------------------------------------------------------------------

_FORMATS = {'date-time': '2020-01-01T00:00:00Z', 'date': '2020-01-01', 'time': '00:00:00Z', 'email': 'a@example.com',
            'uri': 'https://example.com', 'uri-reference': 'https://example.com', 'hostname': 'example.com', 'ipv4': '127.0.0.1',
            'ipv6': '::1', 'uuid': '00000000-0000-0000-0000-000000000000'}


class _Fail(Exception):
    pass


def reference_instance(schema):
    """A candidate instance built from the schema, or None. Its validity is never this function's word: the caller asks jsonschema."""
    try:
        res = _resource(schema) if isinstance(schema, dict) else None
        resolver = _specs().with_resource(res.id() or '', res).resolver(base_uri=res.id() or '') if res else None
        inst = _gen(schema, resolver, 0)
    except (_Fail, RecursionError):
        return None
    except Exception:   # noqa: BLE001 - a lookup the builder cannot follow: no reference
        return None
    return inst


def _sub_ok(sub, resolver, v):
    import jsonschema
    try:
        return jsonschema.validators.validator_for(sub)(sub, registry=_specs()).is_valid(v) if not _has_ref(sub) else True
    except Exception:   # noqa: BLE001
        return False


def _has_ref(node):
    if isinstance(node, dict):
        return '$ref' in node or any(_has_ref(v) for k, v in node.items() if k not in _DATA_KEYS)
    if isinstance(node, list):
        return any(_has_ref(v) for v in node)
    return False


def _gen(s, rs, depth):
    if depth > REF_DEPTH:
        raise _Fail()
    if s is True or s == {}:
        return {}
    if s is False or not isinstance(s, dict):
        raise _Fail()
    if isinstance(s.get('$ref'), str):
        r = rs.lookup(s['$ref'])
        rest = {k: v for k, v in s.items() if k != '$ref'}
        target = r.contents
        if rest and isinstance(target, dict):
            target = dict(rest, **{k: v for k, v in target.items() if k not in rest})
        return _gen(target, r.resolver, depth + 1)
    if 'const' in s:
        return s['const']
    if isinstance(s.get('enum'), list) and s['enum']:
        return s['enum'][0]
    for key in ('default', 'examples'):
        cand = s.get(key)
        cands = cand if key == 'examples' and isinstance(cand, list) else ([cand] if key in s else [])
        for c in cands:
            if _sub_ok(s, rs, c):
                return c
    if isinstance(s.get('allOf'), list) and s['allOf']:
        merged = {k: v for k, v in s.items() if k != 'allOf'}
        for part in s['allOf']:
            if isinstance(part, dict) and isinstance(part.get('$ref'), str):
                r = rs.lookup(part['$ref'])
                part = r.contents if isinstance(r.contents, dict) else {}
            if isinstance(part, dict):
                for k, v in part.items():
                    if k == 'properties' and isinstance(v, dict):
                        merged['properties'] = dict(merged.get('properties') or {}, **v)
                    elif k == 'required' and isinstance(v, list):
                        merged['required'] = sorted(set(merged.get('required') or []) | set(v))
                    elif k not in merged:
                        merged[k] = v
        return _gen(merged, rs, depth + 1)
    for key in ('oneOf', 'anyOf'):
        if isinstance(s.get(key), list) and s[key]:
            base = {k: v for k, v in s.items() if k not in ('oneOf', 'anyOf')}
            for b in s[key]:
                try:
                    if isinstance(b, dict):
                        return _gen(dict(base, **b) if not isinstance(b.get('$ref'), str) else b, rs, depth + 1)
                    return _gen(b, rs, depth + 1)
                except _Fail:
                    continue
            raise _Fail()
    t = s.get('type')
    if isinstance(t, list):
        for one in t:
            try:
                return _gen(dict(s, type=one), rs, depth + 1)
            except _Fail:
                continue
        raise _Fail()
    if t is None:
        t = 'object' if ('properties' in s or 'required' in s) else 'array' if 'items' in s else 'string' if 'pattern' in s else None
        if t is None:
            return {}
    if t == 'object':
        props = s.get('properties') if isinstance(s.get('properties'), dict) else {}
        out = {}
        for k in s.get('required') or []:
            out[k] = _gen(props.get(k, {}), rs, depth + 1)
        for k, sub in props.items():
            if len(out) >= (s.get('minProperties') or 0):
                break
            if k not in out:
                out[k] = _gen(sub, rs, depth + 1)
        return out
    if t == 'array':
        n = s.get('minItems') or 0
        pre = s.get('prefixItems') if isinstance(s.get('prefixItems'), list) else (s.get('items') if isinstance(s.get('items'), list) else [])
        items = s.get('items') if isinstance(s.get('items'), (dict, bool)) else {}
        out = [_gen(p, rs, depth + 1) for p in pre[:max(n, 0)]]
        while len(out) < n:
            out.append(_gen(items, rs, depth + 1) if items is not True else 0)
            if s.get('uniqueItems') and len(out) > 1:
                raise _Fail()
        return out
    if t == 'string':
        if 'pattern' in s:
            raise _Fail()
        if s.get('format') in _FORMATS:
            return _FORMATS[s['format']]
        return 'a' * (s.get('minLength') or 0)
    if t in ('integer', 'number'):
        lo = s.get('minimum', s.get('exclusiveMinimum'))
        v = 0 if lo is None else (int(lo) + 1 if 'exclusiveMinimum' in s and 'minimum' not in s else lo)
        if isinstance(s.get('exclusiveMinimum'), bool) and s['exclusiveMinimum']:
            v = (lo or 0) + 1
        hi = s.get('maximum', s.get('exclusiveMaximum'))
        if isinstance(hi, (int, float)) and not isinstance(hi, bool) and v > hi:
            v = hi
        if isinstance(s.get('multipleOf'), (int, float)) and s['multipleOf']:
            v = s['multipleOf'] * -(-v // s['multipleOf']) if v else 0
        return int(v) if t == 'integer' and float(v).is_integer() else v
    if t == 'boolean':
        return False
    if t == 'null':
        return None
    raise _Fail()


# --- rows ------------------------------------------------------------------------------------------------------------------------------

def jsb_row(subset, raw):
    """A parse_json row, or (None, reason)."""
    text = raw.get('json_schema')
    if not isinstance(text, str):
        return None, 'no schema text'
    schema, why = schema_problem(text)
    if why:
        return None, why
    set_name = 'JSONSchemaBench_' + subset
    row = dict(id='jsb-%s-%s' % (subset, raw['unique_id']), suite='parse_json', question=PROMPT + text, schema=schema,
               set=set_name, jsb_id=raw['unique_id'], half=half(set_name, raw['unique_id']))
    try:
        suite_row(row)
    except ValueError as e:
        return None, 'suite_row refuses it: ' + str(e)
    return row, None


def _read_parquet(sets, manifest, rel, want):
    import pyarrow.parquet as pq
    path = sets / 'jsonschemabench' / rel
    sha = next((f['sha256'] for f in manifest[JSB_KEY]['files'] if f['path'].replace('\\', '/').endswith('jsonschemabench/' + rel)), None)
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if not sha or got != sha:
        raise SystemExit(f'{path}: sha256 is not the manifest\'s')
    rows = pq.read_table(path, columns=['json_schema', 'unique_id']).to_pylist()
    if len(rows) != want:
        raise SystemExit(f'{path}: {len(rows)} rows read, {want} expected')
    return rows, got


def repeats(raw):
    """(ids that repeat, {id: reason} for every other row to drop): the docstring's rule on repeated ids and texts."""
    n = Counter(r['unique_id'] for r in raw)
    drop = {r['unique_id']: 'id repeats' for r in raw if n[r['unique_id']] > 1}
    keep = {}
    for r in sorted((r for r in raw if r['unique_id'] not in drop), key=lambda r: r['unique_id']):
        h = hashlib.sha256(r['json_schema'].encode('utf-8')).hexdigest() if isinstance(r['json_schema'], str) else None
        if h is not None and h in keep:
            drop[r['unique_id']] = 'text repeats'
        elif h is not None:
            keep[h] = r['unique_id']
    return drop


def gate_jsb(tok, row, close):
    """The JSB part of the CPU gate on one arm row: a reference instance (jsonschema decides), written after `</think>` as a ```json block
    in two forms (indented, compact), read by --syntax-count's reader, scored by the suite's rule and read by json_reading."""
    from tools.igc.suite_score import right
    from tools.igc.syntax_guard import answer_record
    inst = reference_instance(row['schema'])
    ok = inst is not None and valid(row['schema'], inst) is True
    out = dict(reference=ok)
    if not ok:
        return out
    forms = []
    for dump in (json.dumps(inst, indent=2, ensure_ascii=False), json.dumps(inst, ensure_ascii=False)):
        text = 'ok</think>\n\n```json\n' + dump + '\n```'
        rec = answer_record(tok, tok.encode(text, add_special_tokens=False), close, None)
        bl = [b for b in rec['blocks'] if b.get('kind') == 'json']
        forms.append(dict(engine=rec['engine'], blocks=len(bl), broken=sum(b.get('broken_at') is not None for b in bl),
                          unclosed=sum(b.get('close_at') is None for b in bl), right=right(row, text),
                          reading=json_reading(row, text)[0]))
    out['forms'] = forms
    return out


def llg_compiles(schema):
    """Whether llguidance 1.9.1 compiles the schema as a JSON grammar (a count for SY5's reach on this set, never a drop)."""
    try:
        import llguidance
        g = llguidance.LLMatcher.grammar_from_json_schema(json.dumps(schema))
        err, _ = llguidance.LLMatcher.validate_grammar_with_warnings(g)
        return not err
    except Exception:   # noqa: BLE001
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sets', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', required=True)
    ap.add_argument('--tok', required=True, help="the 4B's tokenizer folder: prompt lengths and the gate on every arm row")
    a = ap.parse_args()
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.tok)
    close = tok.convert_tokens_to_ids('</think>')
    sets, out = Path(a.sets), Path(a.out)
    manifest = json.loads((sets / 'manifest.json').read_text(encoding='utf-8'))
    arm, final, per_set, split, source_sha = [], [], {}, {}, {}

    def ranked(rows, key):
        rows = sorted(rows, key=lambda r: split_hash(r['set'], r[key]))
        for i, r in enumerate(rows):
            r['hash_rank'] = i
        return rows

    for name, qrel, grel, want, draw in BFCL_SETS:
        raw, qsha = br._read(sets, manifest, BFCL_KEY, qrel, want)
        golds, gsha = br._read(sets, manifest, BFCL_KEY, grel, want)
        source_sha[qrel], source_sha[grel] = qsha, gsha
        gold_by_id = {g['id']: g for g in golds}
        rows, dropped, fin, fin_drop = [], Counter(), [], Counter()
        drop_ids = []
        for r in raw:
            h = half(name, r['id'])
            split[name + ':' + r['id']] = h
            row, reason = br.make_row(name, r, gold_by_id.get(r['id'], {}))
            if h == 'final':
                if reason:
                    fin_drop[reason] += 1
                else:
                    row['half'] = 'final'
                    fin.append(row)
                continue
            if reason:
                dropped[reason] += 1
                drop_ids.append(r['id'])
            else:
                rows.append(row)
        rk = ranked(rows, 'bfcl_id')
        fp = rk if draw is None else rk[:draw]
        per_set[name] = dict(kind='tool_call', source_rows=len(raw), arm=len(rows) + sum(dropped.values()), final=len(fin) + sum(fin_drop.values()),
                             usable=len(rows), dropped=dict(dropped), dropped_ids=sorted(drop_ids), final_dropped=sum(fin_drop.values()),
                             first_pass=[r['id'] for r in fp], probe=[r['id'] for r in fp[:PROBE]],
                             arm_ids_hash_order=[r['id'] for r in rk],
                             calls_per_row=dict(sorted(Counter(len(r['answer']) for r in rows).items())),
                             functions_offered=dict(sorted(Counter(len(r['tools']) for r in rows).items())))
        arm += rk
        final += fin
    jsb_ids = Counter()
    for subset, want in JSB_SUBSETS:
        rel = '%s/test-00000-of-00001.parquet' % subset
        raw, sha = _read_parquet(sets, manifest, rel, want)
        source_sha['jsonschemabench/' + rel] = sha
        rows, dropped, fin, fin_drop, drop_ids = [], Counter(), [], Counter(), []
        set_name = 'JSONSchemaBench_' + subset
        rep = repeats(raw)
        for r in raw:
            jsb_ids[r['unique_id']] += 1
            h = half(set_name, r['unique_id'])
            split[set_name + ':' + r['unique_id']] = h
            row, reason = (None, rep[r['unique_id']]) if r['unique_id'] in rep else jsb_row(subset, r)
            if h == 'final':
                if reason:
                    fin_drop[reason] += 1
                else:
                    fin.append(row)
                continue
            if reason:
                dropped[reason] += 1
                drop_ids.append(r['unique_id'])
            else:
                row['prompt_tokens'] = len(tok.encode(row['question'], add_special_tokens=False))
                rows.append(row)
        rk = ranked(rows, 'jsb_id')
        fp = [r for r in rk if r['prompt_tokens'] <= MAX_PROMPT][:JSB_DRAW]
        toks = sorted(r['prompt_tokens'] for r in fp)
        per_set[set_name] = dict(kind='parse_json', source_rows=len(raw), arm=len(rows) + sum(dropped.values()),
                                 final=len(fin) + sum(fin_drop.values()), usable=len(rows), dropped=dict(dropped),
                                 dropped_ids=sorted(drop_ids), final_dropped=sum(fin_drop.values()),
                                 too_long_in_arm=sum(r['prompt_tokens'] > MAX_PROMPT for r in rk),
                                 first_pass=[r['id'] for r in fp], probe=[r['id'] for r in fp[:PROBE]],
                                 arm_ids_hash_order=[r['id'] for r in rk],
                                 first_pass_prompt_tokens=dict(min=toks[0], median=toks[len(toks) // 2], max=toks[-1], total=sum(toks))
                                 if toks else None)
        arm += rk
        final += fin
    fp_ids = {i for s in per_set.values() for i in s['first_pass']}
    probe_ids = {i for s in per_set.values() for i in s['probe']}
    fp = [r for r in arm if r['id'] in fp_ids]
    probe = [r for r in arm if r['id'] in probe_ids]
    out.mkdir(parents=True, exist_ok=True)
    br.dump_jsonl(out / 'rows-sy7-arm.jsonl', arm)
    br.dump_jsonl(out / 'rows-sy7-final.jsonl', final)
    br.dump_jsonl(out / 'rows-sy7-fp.jsonl', fp)
    br.dump_jsonl(out / 'rows-sy7-probe.jsonl', probe)
    # the CPU gate, arm half only
    tg, jg = {}, {}
    for r in arm:
        if r['suite'] == 'tool_call':
            tg[r['id']] = br.gate_row(tok, suite_row(r))
        else:
            g = gate_jsb(tok, r, close)
            g['llguidance_compiles'] = llg_compiles(r['schema'])
            jg[r['id']] = g
    forms = [f for g in jg.values() for f in g.get('forms', [])]
    gate = dict(
        tool_call=dict(rows=len(tg), calls=sum(g['calls'] for g in tg.values()), blocks=sum(g['blocks'] for g in tg.values()),
                       broken=sum(g['broken'] for g in tg.values()), unclosed=sum(g['unclosed'] for g in tg.values()),
                       schema_broken=sum(g['schema_broken'] for g in tg.values()), right=sum(g['right'] for g in tg.values()),
                       rows_read_broken=sorted(i for i, g in tg.items() if g['broken'] or g['unclosed'] or g['schema_broken']
                                               or g['blocks'] != g['calls']),
                       not_right=sorted(i for i, g in tg.items() if not g['right']),
                       template_literal_calls=sum(g['template_literal'] for g in tg.values()),
                       template_literal_rows=sum(bool(g['template_literal']) for g in tg.values()),
                       template_schema_broken_calls=sum(g['template_schema_broken'] for g in tg.values()),
                       engine=sorted({g['engine'] for g in tg.values()})),
        parse_json=dict(rows=len(jg), with_reference=sum(g['reference'] for g in jg.values()),
                        without_reference_by_set=dict(sorted(Counter(r['set'] for r in arm if r['id'] in jg and not jg[r['id']]['reference']).items())),
                        forms=len(forms), blocks=sum(f['blocks'] for f in forms), broken=sum(f['broken'] for f in forms),
                        unclosed=sum(f['unclosed'] for f in forms), right=sum(f['right'] for f in forms),
                        reading_ok=sum(f['reading'] == 'ok' for f in forms),
                        rows_read_broken=sorted(i for i, g in jg.items() if any(f['broken'] or f['unclosed'] or f['blocks'] != 1
                                                                                  or not f['right'] or f['reading'] != 'ok'
                                                                                  for f in g.get('forms', []))),
                        llguidance_compiles=sum(g['llguidance_compiles'] for g in jg.values()),
                        llguidance_compiles_first_pass=sum(g['llguidance_compiles'] for i, g in jg.items() if i in fp_ids),
                        engine=sorted({f['engine'] for f in forms})),
        what='tool_call: each arm row\'s gold calls in the 4B call format (bfcl_rows.gate_row): broken, unclosed and schema_broken '
             'must be 0, right should be every row; parse_json: each arm row\'s reference instance (jsonschema-valid), as a ```json block '
             'indented and compact: broken / unclosed 0, right and reading ok on every form')
    report = dict(plan='docs/plans/2026-12-02-modules-master-plan.md SY6 / SY7', script='scripts/pc/sy7_rows.py', salt=SALT,
                  split="first hex digit of sha256('sy7-1205:' + set + ':' + id): 0-7 arm, 8-f final",
                  licence=dict(bfcl='Apache-2.0 (HF card gorilla-llm/Berkeley-Function-Calling-Leaderboard at 61fc0608cfd8; '
                                    'ShishirPatil/gorilla GitHub metadata)',
                               jsonschemabench='MIT (HF card epfl-dlab/JSONSchemaBench at 5bd0f4640bad, `license: mit`); the code '
                                               'repository guidance-ai/jsonschemabench has no licence in GitHub metadata (none of its '
                                               'code used); schemas gathered from third-party sources per the card; no schema text '
                                               'in this repository'),
                  prompt=PROMPT, max_prompt_tokens=MAX_PROMPT, draws=dict(bfcl={n: d for n, _, _, _, d in BFCL_SETS}, jsb=JSB_DRAW,
                                                                         probe=PROBE),
                  jsb_unique_id_repeats=sum(1 for v in jsb_ids.values() if v > 1),
                  counts=dict(arm=len(arm), final=len(final), first_pass=len(fp), probe=len(probe),
                              first_pass_by_kind=dict(Counter(r['suite'] for r in fp))),
                  sets=per_set, source_sha256=source_sha, gate=gate,
                  files_sha256={n: hashlib.sha256((out / n).read_bytes()).hexdigest()
                                for n in ('rows-sy7-arm.jsonl', 'rows-sy7-final.jsonl', 'rows-sy7-fp.jsonl', 'rows-sy7-probe.jsonl')})
    (out / 'sy7-register.json').write_text(json.dumps(dict(report, split_by_id=split), indent=1), encoding='utf-8', newline='\n')
    ids = Path(a.ids)
    ids.parent.mkdir(parents=True, exist_ok=True)
    ids.write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(dict(counts=report['counts'],
                          sets={k: {x: v[x] for x in ('source_rows', 'arm', 'final', 'usable', 'dropped')} | dict(fp=len(v['first_pass']))
                                for k, v in per_set.items()},
                          gate={k: {x: y for x, y in v.items() if x not in ('rows_read_broken', 'not_right')} | dict(
                              read_broken=len(v['rows_read_broken'])) if isinstance(v, dict) else v
                                for k, v in gate.items() if k != 'what'}), indent=1))


if __name__ == '__main__':
    sys.exit(main())
