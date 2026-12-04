"""tl12_bfcl_reach.py: the reach of a reply-side argument check (rulings 14 and 15) on the SY6 BFCL first pass (modules master plan
TL12, TL8, TL10). CPU only, nothing is run; ids, kinds and counts only: no reply, gold, argument value, argument name or question
text is written or printed (an exception is counted by its type's name, never shown).

The 26 answers of the model's own call errors are selected as sy6_followup.tools_reach selects them (the reader calls the answer
different or hedged, BFCL's reading refuses it). Every check below reads the question text and the called tool's schema only; the gold
(`bfcl_possible`) is read afterwards, only to label each argument right or wrong (BFCL's own reading, sy6_followup.bfcl_value), so a
check firing on a wrong argument is reach and one firing on a right argument is a false positive.

The checks, written before any of the 26 was read (2026-12-04):
  A    the schema, as the dispatcher reads it (jsonschema; call_reading 'S2'), and a strict reading jsonschema does not make:
       A-int  a parameter typed `integer` written with a decimal point or an exponent (jsonschema takes `3.0` as an integer; BFCL's
              checker refuses a float for an integer). The template's literals (`True`, `False`, `None`) are never flagged.
  B    a value that contradicts a literal the question states for that parameter (ruling 15's candidate; one pairing only):
       B-num  the parameter is numeric (`integer` / `number`), it is the only numeric property of the tool, the question states
              exactly one distinct number (NUM below, thousands commas removed), and the written value is a number not equal to it.
       B-str  the parameter is a string, it is the only string property of the tool, the question holds exactly one quoted span
              (QUOTED below), and the written value is not that span under BFCL's standardize_string.
       B-loose (a comparison, not exact): the parameter is numeric, the question states at least one number, and the written
              number is none of them. A value absent from the question is not proven false (a unit converted, a value derived, a
              default), so B-loose licenses nothing; it is counted to show the risk of the wider reading.
  C    the count of calls: C-dup, a call identical (name and every argument as written) to an earlier call of the same answer.
       A missing call or no call would need a ban on the end of the turn; neither ruling licenses that, and the number of calls
       a question wants is not read exactly from its prose, so they are listed with no check.

  python -I scripts/pc/tl12_bfcl_reach.py --records RUN/records.json --rows ROWS.jsonl --tok q4b-hf --verdicts RUN/verdicts.json \
      --out results/modules-1202/tools-bfcl-reach.json
"""
import argparse
import itertools
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # -I drops the script's folder: the repository root

# A number as plain prose writes it: an optional sign, digits with optional thousands commas, an optional decimal part; not part of a
# word or an identifier (a letter or `_` on either side), so `x2` or `v1.0beta` give nothing. Fixed before any data was read.
NUM = re.compile(r'(?<![\w.])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?(?![\w])|(?<![\w.])-?\d+(?:\.\d+)?(?![\w])')
# A quoted span: double quotes, or single quotes not inside a word (an apostrophe is not a quote).
QUOTED = re.compile(r'"([^"\n]+)"|(?<!\w)\'([^\'\n]+)\'(?!\w)')
NUMERIC = ('integer', 'number')


def numbers_in(text):
    out = set()
    for m in NUM.finditer(text):
        try:
            out.add(float(m.group(0).replace(',', '')))
        except ValueError:
            pass
    return out


def quoted_in(text):
    return [a or b for a, b in QUOTED.findall(text)]


def _types(spec):
    t = (spec or {}).get('type', 'string')
    return set(t) if isinstance(t, list) else {t}


def _written_number(v, lits):
    w = v.strip()
    if w in lits:
        return None
    try:
        x = json.loads(w)
    except (ValueError, RecursionError):
        return None
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def checks(question, props, key, value, lits):
    """The gold-free checks that fire on argument `key` = `value` (its text as written) of a call to a tool whose properties are
    `props`, for a question `question`: a set of check names (A-int, B-num, B-str, B-loose)."""
    from scripts.pc.sy6_followup import bfcl_std
    spec = props.get(key) or {}
    ts = _types(spec)
    fired = set()
    w = value.strip()
    if ts == {'integer'} and w not in lits and re.fullmatch(r'-?\d+(\.\d*)?([eE][-+]?\d+)?', w) and re.search(r'[.eE]', w):
        fired.add('A-int')
    if not ts & {'string'} and w not in lits:   # nested values: an array's items, an object's properties
        try:
            parsed = json.loads(w)
        except (ValueError, RecursionError):
            parsed = None
        if isinstance(parsed, (list, dict)):
            fired |= _strict(parsed, spec)
    elif ts == {'string'} and isinstance(spec.get('format'), str):
        fired |= _strict(value, spec)
    if ts & set(NUMERIC) and not ts & {'string'} and _written_number(value, lits) is not None:
        fired.add('met B-loose')
        if sum(1 for s in props.values() if _types(s) & set(NUMERIC)) == 1:
            fired.add('met B-num (one numeric parameter)')
    if ts == {'string'} and sum(1 for s in props.values() if _types(s) == {'string'}) == 1:
        fired.add('met B-str (one string parameter)')
    if ts & set(NUMERIC) and not ts & {'string'}:
        x = _written_number(value, lits)
        nums = numbers_in(question)
        if x is not None:
            n_numeric = sum(1 for s in props.values() if _types(s) & set(NUMERIC))
            if n_numeric == 1 and len(nums) == 1 and x not in nums:
                fired.add('B-num')
            if nums and x not in nums:
                fired.add('B-loose')
    if ts == {'string'}:
        n_string = sum(1 for s in props.values() if _types(s) == {'string'})
        spans = quoted_in(question)
        if n_string == 1 and len(spans) == 1 and bfcl_std(value) != bfcl_std(spans[0]):
            fired.add('B-str')
    return fired


def _strict(v, spec):
    """A-int inside a nested value (a float where the schema says integer; jsonschema takes an integral float) and A-fmt (a string
    a declared `format` jsonschema's FormatChecker knows refuses; the dispatcher's validator has no format checker)."""
    import jsonschema
    out = set()
    ts = _types(spec)
    if ts == {'integer'} and isinstance(v, float):
        out.add('A-int')
    fmt = spec.get('format')
    if isinstance(v, str) and isinstance(fmt, str) and fmt in jsonschema.FormatChecker.checkers             and not jsonschema.FormatChecker().conforms(v, fmt):
        out.add('A-fmt')
    if isinstance(v, list) and isinstance(spec.get('items'), dict):
        for x in v:
            out |= _strict(x, spec['items'])
    if isinstance(v, dict):
        props = spec.get('properties') or {}
        for k, x in v.items():
            if isinstance(props.get(k), dict):
                out |= _strict(x, props[k])
    return out


def _in_question(value, question):
    """Whether the written value (BFCL's standardize_string) is inside the question's text so standardized: gold-free, a diagnostic
    of whether the model copied a span of the question (of a list, every item)."""
    from scripts.pc.sy6_followup import bfcl_std
    q = bfcl_std(question)
    try:
        v = json.loads(value)
    except (ValueError, RecursionError):
        v = value
    items = v if isinstance(v, list) else [v]
    if not items or any(isinstance(x, (dict, list)) for x in items):
        return None
    return all(bfcl_std(x if isinstance(x, str) else json.dumps(x)) in q for x in items)


def _props(row, name):
    for t in row.get('tools') or []:
        fn = t.get('function', t)
        if fn.get('name') == name:
            return (fn.get('parameters') or {}).get('properties') or {}
    return None


def arg_labels(calls, row, lits):
    """[{key: True (BFCL takes it) / False (refused) / None (no gold entry to pair)}] per call, by the pairing with the fewest refused
    arguments: a permutation when the counts agree, else each call against its best same-name possible entry."""
    from scripts.pc.sy6_followup import bfcl_value
    poss = row.get('bfcl_possible') or []

    def lab(c, p):
        (name, params), = p.items()
        if c['name'] != name:
            return None
        return {k: (any(a != '' and bfcl_value(v, a, lits) for a in params[k]) if k in params else False)
                for k, v in c['arguments'].items()}

    def bad(ls):
        return sum(1 for d in ls if d is None) * 1000 + sum(1 for d in ls if d for x in d.values() if x is False)
    best = None
    if len(calls) == len(poss) and len(poss) <= 7:
        for perm in itertools.permutations(range(len(poss))):
            ls = [lab(calls[i], poss[j]) for i, j in enumerate(perm)]
            if best is None or bad(ls) < bad(best):
                best = ls
    if best is None or any(d is None for d in best):
        best = []
        for c in calls:
            opts = [d for d in (lab(c, p) for p in poss) if d is not None]
            best.append(min(opts, key=lambda d: sum(1 for x in d.values() if x is False)) if opts else None)
    return [d if d is not None else {k: None for k in c['arguments']} for c, d in zip(calls, best)]


class Tally:
    def __init__(self):
        self.ans, self.q, self.qset, self.qhalf, self.n = set(), set(), defaultdict(set), defaultdict(set), 0

    def add(self, row, sample):
        self.n += 1
        self.ans.add((row['id'], sample))
        self.q.add(row['id'])
        self.qset[row.get('set')].add(row['id'])
        self.qhalf[row.get('half')].add(row['id'])

    def out(self, unit='arguments'):
        return {unit: self.n, 'answers': len(self.ans), 'questions': len(self.q),
                'questions_by_set': {s: len(v) for s, v in sorted(self.qset.items())},
                'questions_by_half': {s: len(v) for s, v in sorted(self.qhalf.items())}}


def reach(records, rows, verdicts, tok):
    from tools.igc import tool_dispatch as td
    from tools.igc.answer_check import key
    from tools.igc.suite_score import answered, tool_calls
    from scripts.pc.bfcl_rows import call_reading, literals_of
    from scripts.pc.syntax_counts import calls_in
    from scripts.pc.sy6_followup import call_kinds
    lits = literals_of(tok)
    g = td.grammar_for(tok)
    readings, places, errors = Counter(), Counter(), Counter()
    sel, sel_first = {}, defaultdict(Tally)
    fires = defaultdict(Tally)          # (check, label, in the 26 or not)
    wrong_args = defaultdict(Tally)     # wrong arguments in the 26 by parameter type
    dup = defaultdict(Tally)
    per_answer = []
    checked = Counter()
    banned_calls = defaultdict(set)     # check -> {(id, sample, call index)} holding a right argument it fires on
    for rec in records:
        row = rows.get(rec['id'])
        if row is None:
            continue
        sample = rec.get('sample', 0)
        text = rec['text']
        v = (verdicts.get(key(rec)) or {}).get('verdict')
        try:
            calls = tool_calls(text) if answered(text) else None
            ks = call_kinds(calls, row, lits) if answered(text) else ['no reply after the thinking']
        except Exception as e:   # noqa: BLE001 - counted by type, never shown
            errors['kinds ' + type(e).__name__] += 1
            continue
        in26 = v in ('different', 'hedged') and ks != ['accepted']
        if in26:
            sel[(rec['id'], sample)] = dict(id=rec['id'], sample=sample, set=row.get('set'), half=row.get('half'), reader=v,
                                           first_kind=ks[0], kinds=ks, wrong_arguments=[], duplicate_call=False)
            sel_first[ks[0]].add(row, sample)
        if isinstance(rec.get('syntax'), dict):   # ban_replay's enumeration: the calls the reread lines up
            for place, call in calls_in(text, g):
                places[place] += 1
                r = 'S5' if call is None else call_reading(tok, row.get('tools') or [], call)
                readings[r] += 1
        if not calls:
            continue
        try:
            labels = arg_labels(calls, row, lits)
        except Exception as e:   # noqa: BLE001
            errors['labels ' + type(e).__name__] += 1
            continue
        accepted = ks == ['accepted']
        seen = []
        for ci, (c, lab) in enumerate(zip(calls, labels)):
            sig = (c['name'], tuple(sorted(c['arguments'].items())))
            is_dup = sig in seen
            seen.append(sig)
            if is_dup:
                dup['in the 26' if in26 else ('in an answer BFCL accepts' if accepted else 'in another refused answer')].add(row, sample)
                if in26:
                    sel[(rec['id'], sample)]['duplicate_call'] = True
            props = _props(row, c['name'])
            if props is None:
                checked['calls naming no offered tool'] += 1
                continue
            checked['calls checked'] += 1
            checked['calls checked, in an answer BFCL accepts' if accepted else 'calls checked, in a refused answer'] += 1
            for k, val in c['arguments'].items():
                try:
                    f = checks(row['question'], props, k, val, lits)
                except Exception as e:   # noqa: BLE001
                    errors['checks ' + type(e).__name__] += 1
                    continue
                checked['arguments checked'] += 1
                right = True if accepted else lab.get(k)
                label = 'right' if right else ('wrong' if right is False else 'unpaired')
                where = 'in the 26' if in26 else ('answer BFCL accepts' if accepted else 'another refused answer')
                for name in sorted(f):
                    if right and not name.startswith('met '):
                        banned_calls[name].add((rec['id'], sample, ci))
                    fires['%s | %s argument | %s' % (name, label, where)].add(row, sample)
                if in26 and right is False:
                    t = '/'.join(sorted(_types(props.get(k)))) if k in props else 'not in the schema'
                    wrong_args[t].add(row, sample)
                    sel[(rec['id'], sample)]['wrong_arguments'].append(dict(type=t, checks=sorted(f),
                                                                           written_in_question=_in_question(val, row['question'])))
    for d in sel.values():
        per_answer.append(d)
    reach_q = defaultdict(set)
    for d in per_answer:
        for a in d['wrong_arguments']:
            for c in a['checks']:
                reach_q[c].add(d['id'])
    return dict(
        selection=dict(answers=len(sel), questions=len({k[0] for k in sel}),
                       questions_by_set={s: len({d['id'] for d in per_answer if d['set'] == s}) for s in sorted({d['set'] for d in per_answer})},
                       first_kind={k: v.out('answers') for k, v in sorted(sel_first.items())}),
        calls_by_reading=dict(sorted(readings.items())), calls_by_place=dict(sorted(places.items())),
        wrong_arguments_in_the_26_by_type={k: v.out() for k, v in sorted(wrong_args.items())},
        check_fires={k: v.out() for k, v in sorted(fires.items())},
        reach_questions_by_check={k: sorted(v) for k, v in sorted(reach_q.items())},
        duplicate_calls={k: v.out('calls') for k, v in sorted(dup.items())},
        errors=dict(errors), checked=dict(sorted(checked.items())),
        calls_holding_a_right_argument_a_check_fires_on={k: len(v) for k, v in sorted(banned_calls.items())},
        per_answer=sorted(per_answer, key=lambda d: (d['id'], d['sample'])))


def summary(out):
    """The four classes of the brief, read from `out`; the reach N counts a question only where an exact check fires on a wrong
    argument, the act is licensed, and the check bans no right argument anywhere in the run."""
    fires = out['check_fires']

    def n(check, label, where=''):
        return sum(v['arguments'] for k, v in fires.items() if k.startswith('%s | %s argument | %s' % (check, label, where)))
    names = ('A-int', 'A-fmt', 'B-num', 'B-str', 'B-loose')
    fp = {c: n(c, 'right') for c in names}
    hit = {c: n(c, 'wrong', 'in the 26') for c in names}
    met = {k.split(' | ')[0]: v['arguments'] for k, v in fires.items() if k.startswith('met ') and k.endswith('wrong argument | in the 26')}
    exact_ok = [c for c in ('A-int', 'A-fmt', 'B-num', 'B-str') if hit[c] and not fp[c]]
    reach_q = sorted({q for c in exact_ok for q in out['reach_questions_by_check'].get(c, [])})
    cls = defaultdict(lambda: defaultdict(set))
    for d in out['per_answer']:
        ch = {c for w in d['wrong_arguments'] for c in w['checks']}
        if d['first_kind'] == 'malformed call':
            c = 'a: malformed (S3), SY6 ruling-14 reach already'
        elif ch & {'A-int', 'A-fmt'} and not any(fp[x] for x in ch & {'A-int', 'A-fmt'}):
            c = 'a: schema break'
        elif ch & set(exact_ok):
            c = 'b: stated literal contradicted (exact, 0 right banned)'
        elif d['duplicate_call']:
            c = 'c: duplicate call'
        else:
            c = 'd: nothing exact (%s)' % d['first_kind']
        cls[c]['answers'].add((d['id'], d['sample']))
        cls[c][d['set']].add(d['id'])
        cls[c]['all'].add(d['id'])
    by_class = {c: dict(answers=len(v['answers']), questions=len(v['all']),
                        questions_by_set={k: len(x) for k, x in sorted(v.items()) if k not in ('answers', 'all')})
                for c, v in sorted(cls.items())}
    return dict(
        what='TL12 reach study: a reply-side argument check under rulings 14 / 15 on the SY6 BFCL first pass (control); ids, kinds, '
             'counts only (no reply, gold, argument value, argument name or question text)',
        plan='docs/plans/2026-12-02-modules-master-plan.md TL12 (TL9 is the MCP path), TL8, TL10, rulings 14 / 15',
        build='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (records of the SY6 first pass, RTX 5060 Ti); this reading CPU only',
        script='scripts/pc/tl12_bfcl_reach.py (tests tools/test_tl12_bfcl_reach.py)',
        answers_by_class=by_class,
        classes={
            'a_schema_ruling_14': dict(
                jsonschema_S2_calls=out['calls_by_reading'].get('S2', 0),
                strict_on_wrong_arguments={c: hit[c] for c in ('A-int', 'A-fmt')},
                strict_on_right_arguments={c: fp[c] for c in ('A-int', 'A-fmt')},
                note='no call of the run breaks its schema by the dispatcher (0 S2 of 873 answer calls), so no wrong argument value is a '
                     'schema break; the strict reading (a float for an integer, top level and inside arrays and objects; a declared '
                     'format jsonschema knows, which the dispatcher does not check) is counted above. The malformed answer '
                     '(bfcl-parallel_155#0, S3) is SY6’s ruling-14 reach already (ban_replay, 4 marks, re-check agrees), not counted again'),
            'b_stated_literal_ruling_15': dict(
                precondition_met_on_wrong_arguments=met,
                on_wrong_arguments={c: hit[c] for c in ('B-num', 'B-str', 'B-loose')},
                on_right_arguments={c: fp[c] for c in ('B-num', 'B-str', 'B-loose')},
                note='the one-literal pairing is not an exact check (a question’s one number or quoted span may belong to another '
                     'parameter or be read in another unit or form): it bans right arguments. B-loose (value absent from the question) '
                     'is not proof (a unit converted, a value derived, a default). Most wrong arguments are a span copied from the '
                     'question (per_answer written_in_question, gold-free): the error is the choice or form of a stated literal, not a '
                     'value the question contradicts. Banning every value but the question’s literal would be forcing a value, which '
                     'ruling 15 does not allow'),
            'c_call_count': dict(
                duplicate_calls=out['duplicate_calls'],
                note='a missing call or no call would need a ban on the end of the turn: no ruling licenses it, and the number of calls '
                     'a question wants is not read exactly from prose; an extra call is exact only as a byte-identical duplicate (C-dup)'),
        },
        reach_N_questions=len(reach_q), reach_ids=reach_q,
        false_positive_on_right_arguments=fp,
        right_calls_a_check_fires_on=out['calls_holding_a_right_argument_a_check_fires_on'],
        tools_thinking_side='TL4 (open the call), TL5 (the result trusted), TL6 (fill the fixed parts), TL7 (schemas out) act in the '
                            'thinking; all 873 calls of this run (and 449 of 449 on TL3) are after </think>, so they reach nothing with this '
                            'model unless a call is moved into the thinking (ruling 4), which would be a new arm with its own gate. Their '
                            'reply-side forms: TL4 (open) and TL6 (fill, force) are inserts and stay outside rulings 14 / 15; TL5\'s copied '
                            'field could become a ruling-15 ban only where a tool reply is an exact result and the restated value is not it '
                            '(BFCL single-turn has no tool replies); TL7 needs TL6. A ban on a schema break in the reply is ruling 14 '
                            '(SY6\'s reach, 1 q here).')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--records', required=True)
    ap.add_argument('--rows', required=True)
    ap.add_argument('--tok', required=True)
    ap.add_argument('--verdicts', required=True)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    from transformers import AutoTokenizer
    from scripts.pc.sy6_followup import read_rows
    tok = AutoTokenizer.from_pretrained(a.tok)
    rows = read_rows([a.rows])
    records = json.loads(Path(a.records).read_text(encoding='utf-8'))
    verdicts = json.loads(Path(a.verdicts).read_text(encoding='utf-8'))
    out = reach(records, rows, verdicts, tok)
    out = dict(summary(out), **out)
    s = json.dumps(out, indent=1)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(s + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({k: out[k] for k in ('selection', 'calls_by_reading', 'calls_by_place', 'errors')}, indent=1))


if __name__ == '__main__':
    sys.exit(main())
