"""sy6_gap.py: two readings of a tool_call run's records that SY6's first pass left open (MIP-Syntax, modules master plan SY6). CPU only,
nothing is run, counts and ids only (no reply, gold or reader text is written).

1. **The rule-vs-reader gap, by cause.** `suite_score.tool_call_right` is strict: the canonical gold's argument keys exactly (a parameter
   BFCL lets a call omit is left out of the gold, so writing it scores wrong), in order, each string equal as written. For every answer the
   rule scores wrong, which relaxation of the rule alone makes it right: `literal` (a bool or null written as the template's own literal,
   `True` / `False` / `None`), `number` (a number written another way: a numeric string against a number, `5.0` against `"5"`),
   `string` (a string equal after case, quotes, spaces and punctuation), `order` (the same calls in another order: parallel), `alternative`
   (BFCL's own possible values and omittable parameters, `bfcl_possible`, kept per row). The first of these that alone fixes it is its
   cause; none alone but all together is `combination`; none is `other`, split by what differs. These are the relaxations of the
   checker TL8 will write, a lower bound of BFCL's (its string normalisation and nested forms are not all here), never the reader's word.
   Counted per answer and per distinct question, with the API reader's verdict beside (`verdicts.json`: verdict only, its text is not read).
2. **`--syntax-count` blocks against the dispatcher's reading.** The blocks marked broken (S3) by the current reader on the run's `ids.jsonl`,
   each against the dispatcher's reading of the same call, with the token position kind, the rule that fired and the reader verdict.

  python -I scripts/pc/sy6_gap.py --records RUN/records.json --rows ROWS.jsonl --tok q4b-hf --verdicts RUN/verdicts.json \
      --ids RUN/ids.jsonl --out sy6-gap.json
"""
import argparse
import itertools
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # -I drops the script's folder: the repository root

CAUSES = ('literal', 'number', 'string', 'order', 'alternative')


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _float(s):
    try:
        return float(str(s).strip())
    except ValueError:
        return None


def norm(s):
    """A string with case, quotes, spaces and punctuation taken out: the shape a checker's string comparison ignores."""
    return re.sub(r'[\W_]+', '', str(s).lower())


def loose(a, b, relax):
    """Two parsed JSON values equal under the relaxations `relax` ({'number', 'string'}); equal as `suite_score._same_json` always."""
    from tools.igc.suite_score import _same_json
    if _same_json(a, b):
        return True
    if 'number' in relax:
        if _num(a) and isinstance(b, str) and _float(b) is not None:
            return a == _float(b)
        if _num(b) and isinstance(a, str) and _float(a) is not None:
            return b == _float(a)
    if 'string' in relax and isinstance(a, str) and isinstance(b, str):
        return norm(a) == norm(b)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(loose(x, y, relax) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(loose(a[k], b[k], relax) for k in a)
    return False


def value_eq(written, gold, relax, lits):
    """A written parameter value (the call's text) against a gold value; `relax` a subset of {'literal', 'number', 'string'}."""
    from tools.igc.suite_score import same_argument
    if same_argument(written, gold):
        return True
    text = written.strip()
    if 'literal' in relax and not isinstance(gold, str) and text in lits:
        if same_argument(json.dumps(lits[text]), gold):
            return True
    if isinstance(gold, str):
        if 'string' in relax and norm(text.strip('"\'')) == norm(gold):
            return True
        if 'number' in relax and _float(text) is not None and _float(gold) is not None:
            return _float(text) == _float(gold)
        return False
    try:
        parsed = json.loads(text)
    except (ValueError, RecursionError):
        parsed = text if 'string' in relax or 'number' in relax else None
        if parsed is None:
            return False
    return loose(parsed, gold, relax)


def alt_eq(written, alt, relax, lits):
    """A written value against one of BFCL's alternatives: a plain value, or a nested mapping of per-key alternatives."""
    if isinstance(alt, dict) and alt and all(isinstance(x, list) for x in alt.values()):
        try:
            v = json.loads(written)
        except (ValueError, RecursionError):
            return False
        if not isinstance(v, dict) or not set(v) <= set(alt):
            return False
        if any('' not in alt[k] and k not in v for k in alt):
            return False
        return all(any(a != '' and value_eq(json.dumps(v[k]) if not isinstance(v[k], str) else v[k], a, relax, lits)
                       for a in alt[k]) for k in v)
    return value_eq(written, alt, relax, lits)


def call_eq_canonical(c, g, relax, lits):
    """The rule's own comparison of one call to a gold call, values by `relax`."""
    return (c['name'] == g['name'] and c['arguments'].keys() == g['arguments'].keys()
            and all(value_eq(c['arguments'][k], g['arguments'][k], relax, lits) for k in g['arguments']))


def call_eq_possible(c, p, relax, lits):
    """One call against BFCL's possible answers for one gold call `{name: {param: [alternatives]}}`; a parameter with '' among its
    alternatives may be left out, and every parameter written must be one of the possible and hold one of its alternatives."""
    (name, params), = p.items()
    if c['name'] != name:
        return False
    for k, v in c['arguments'].items():
        if k not in params or not any(a != '' and alt_eq(v, a, relax, lits) for a in params[k]):
            return False
    return all(k in c['arguments'] or '' in a for k, a in params.items())


def match(calls, golds, eq, ordered):
    if len(calls) != len(golds):
        return False
    if ordered:
        return all(eq(c, g) for c, g in zip(calls, golds))
    n = len(golds)
    if n > 7:
        return False
    return any(all(eq(calls[i], golds[j]) for i, j in enumerate(perm)) for perm in itertools.permutations(range(n)))


def causes_of(calls, row, lits):
    """(set of single relaxations that alone make the rule's reading right, whether all together do)."""
    gold, poss = row['answer'], row.get('bfcl_possible') or []
    single = set()
    for r in ('literal', 'number', 'string'):
        if match(calls, gold, lambda c, g, r=r: call_eq_canonical(c, g, {r}, lits), True):
            single.add(r)
    if match(calls, gold, lambda c, g: call_eq_canonical(c, g, set(), lits), False):
        single.add('order')
    if len(poss) == len(calls) and match(calls, poss, lambda c, p: call_eq_possible(c, p, set(), lits), True):
        single.add('alternative')
    allr = {'literal', 'number', 'string'}
    together = (len(poss) == len(calls) and match(calls, poss, lambda c, p: call_eq_possible(c, p, allr, lits), False)) or \
        match(calls, gold, lambda c, g: call_eq_canonical(c, g, allr, lits), False)
    return single, together


def other_kind(calls, row):
    """What differs when no relaxation makes the answer right."""
    gold = row['answer']
    if calls is None:
        return 'malformed call'
    if not calls:
        return 'no call'
    if len(calls) != len(gold):
        return 'number of calls differs'
    if sorted(c['name'] for c in calls) != sorted(g['name'] for g in gold):
        return 'tool name differs'
    return 'argument or value differs'


def alternative_kind(calls, row):
    """`alternative` split: a parameter BFCL lets a call omit, written (the canonical gold leaves it out), or another allowed value."""
    gold = row['answer']
    if len(calls) == len(gold) and all(c['name'] == g['name'] and set(c['arguments']) > set(g['arguments'])
                                       for c, g in zip(calls, gold)):
        return 'optional parameter written'
    return 'another allowed value or key set'


class Tally:
    def __init__(self):
        self.ans, self.q, self.by_verdict, self.qset = set(), set(), Counter(), defaultdict(set)

    def add(self, rid, sample, verdict, set_name):
        self.ans.add((rid, sample))
        self.q.add(rid)
        self.by_verdict[verdict] += 1
        self.qset[set_name].add(rid)

    def out(self):
        return dict(answers=len(self.ans), questions=len(self.q), reader_verdict_of_the_answers=dict(sorted(self.by_verdict.items())),
                    questions_by_set={s: len(v) for s, v in sorted(self.qset.items())})


def gap(records, rows, verdicts, tok):
    from tools.igc.answer_check import key, reply_of
    from tools.igc.suite_score import answered, right, tool_calls
    from scripts.pc.bfcl_rows import literals_of
    lits = literals_of(tok)
    rule_right, reader, disagree, wrong = 0, Counter(), Counter(), Counter()
    by_cause, kinds, same_cause = defaultdict(Tally), defaultdict(Tally), defaultdict(Tally)
    corrected, wrong_total, q_wrong = 0, 0, set()
    for r in records:
        row = rows.get(r['id'])
        if row is None:
            continue
        rule = right(row, r['text'])
        v = (verdicts.get(key(r)) or {}).get('verdict')
        reader[v] += 1
        rule_right += bool(rule)
        # the reader's route, as tools/igc/answer_check.triage reads it
        if reply_of(r['text']) is None:
            route = 'agreed-wrong'
        elif v not in ('same', 'different', 'hedged'):
            route = 'disagree'
        else:
            route = 'disagree' if (v == 'same') != bool(rule) else 'agreed-right' if rule else 'agreed-wrong'
        disagree[(route, bool(rule), v)] += 1
        if rule:
            continue
        wrong_total += 1
        q_wrong.add(r['id'])
        st = row.get('set')
        calls = tool_calls(r['text']) if answered(r['text']) else None
        if calls is None or not calls:
            cause = 'other: ' + (other_kind(calls, row) if answered(r['text']) else 'no answer (no reply after the thinking)')
        else:
            single, together = causes_of(calls, row, lits)
            first = next((c for c in CAUSES if c in single), None)
            if first:
                cause = first
                if first == 'alternative':
                    kinds['alternative: ' + alternative_kind(calls, row)].add(r['id'], r['sample'], v, st)
                corrected += 1
            elif together:
                cause = 'combination'
                corrected += 1
            else:
                cause = 'other: ' + other_kind(calls, row)
        by_cause[cause].add(r['id'], r['sample'], v, st)
        if v == 'same':
            same_cause[cause].add(r['id'], r['sample'], v, st)
    return dict(
        answers=len(records), rule_right=rule_right,
        reader_verdicts=dict(sorted((str(k), n) for k, n in reader.items())),
        rule_wrong_answers=wrong_total, rule_wrong_questions=len(q_wrong),
        rule_vs_reader=dict(sorted(('%s | rule right=%s | reader=%s' % k, n) for k, n in disagree.items())),
        disagreements_by_answer_check_triage=sum(n for k, n in disagree.items() if k[0] == 'disagree'),
        rule_wrong_by_cause=dict(sorted((k, t.out()) for k, t in by_cause.items())),
        rule_wrong_reader_same_by_cause=dict(sorted((k, t.out()) for k, t in same_cause.items())),
        alternative_split=dict(sorted((k, t.out()) for k, t in kinds.items())),
        corrected_by_the_checker_relaxations=dict(
            rule_right_plus_relaxed=rule_right + corrected, relaxed_only=corrected,
            note='a lower bound of BFCL by the relaxations above; the reader is beside it, not the arbiter'))


def segment(prefix):
    """Where in a call's text a token falls: the tool's name, a parameter's key, or a value (or between)."""
    f = prefix.rfind('<function=')
    if f < 0:
        return 'before the name'
    if '>' not in prefix[f:]:
        return 'the tool name'
    p = prefix.rfind('<parameter=')
    if p < 0 or p < f:
        return 'between the name and the first parameter'
    if '>' not in prefix[p:]:
        return 'a parameter key'
    if '</parameter>' in prefix[p:]:
        return 'after a value, before the next key or the end'
    return 'a parameter value'


def s3_blocks(tok, records, rows, ids_lines, verdicts):
    """The call blocks the current reader marks broken, each against the dispatcher's reading of the call it opens."""
    from tools.igc import tool_dispatch as td
    from tools.igc.answer_check import key
    from tools.igc.suite_score import right
    from scripts.pc.bfcl_rows import call_reading
    from scripts.pc.syntax_counts import calls_in, reread
    g = td.grammar_for(tok)
    reread(tok, records, rows, ids_lines)
    out_ids = {}
    for line in ids_lines:
        if line.strip():
            d = json.loads(line)
            out_ids[(d['id'], d.get('sample', 0))] = d['out_ids']
    table, items, mismatched = Counter(), [], 0
    for rec in records:
        row = rows.get(rec['id'])
        syn = rec.get('syntax')
        if row is None or not isinstance(syn, dict):
            continue
        calls = calls_in(rec['text'], g)
        blocks = [b for b in syn['blocks'] if b.get('kind') == 'call']
        if len(calls) != len(blocks):
            mismatched += 1
            continue
        ids = out_ids.get((rec['id'], rec.get('sample', 0))) or []
        for b, (place, call) in zip(blocks, calls):
            if b.get('broken_at') is None:
                continue
            reading = 'S5' if call is None else call_reading(tok, row.get('tools') or [], call)
            seg = segment(tok.decode(ids[b['open_at']:b['broken_at'] + 1]))
            pos = 'at the close token' if b.get('broken_at') == b.get('close_at') else 'inside the block'
            v = (verdicts.get(key(rec)) or {}).get('verdict')
            rule = bool(right(row, rec['text']))
            table[(reading, b.get('reason'), seg, pos, 'rule right=%s' % rule, 'reader=%s' % v)] += 1
            items.append(dict(id=rec['id'], sample=rec.get('sample', 0), set=row.get('set'), place=b.get('place'),
                              dispatcher=reading, reason=b.get('reason'), segment=seg, position=pos,
                              tokens_into_block=b['broken_at'] - b['open_at'], rule_right=rule, reader=v))
    return dict(blocks_marked_broken=len(items), answers=len({(i['id'], i['sample']) for i in items}),
                questions=len({i['id'] for i in items}),
                records_where_blocks_and_calls_do_not_line_up=mismatched,
                by_dispatcher_reading=dict(Counter(i['dispatcher'] for i in items)),
                by_reason_segment_position=[dict(zip(('dispatcher', 'reason', 'segment', 'position', 'rule', 'reader'), k), blocks=n)
                                            for k, n in sorted(table.items(), key=lambda kv: -kv[1])],
                blocks=items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--records', required=True)
    ap.add_argument('--rows', required=True)
    ap.add_argument('--tok', required=True)
    ap.add_argument('--verdicts', required=True)
    ap.add_argument('--ids', required=True)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    from transformers import AutoTokenizer
    from scripts.pc.syntax_counts import read_rows
    tok = AutoTokenizer.from_pretrained(a.tok)
    rows = read_rows(a.rows)
    records = json.loads(Path(a.records).read_text(encoding='utf-8'))
    verdicts = json.loads(Path(a.verdicts).read_text(encoding='utf-8'))
    ids_lines = Path(a.ids).read_text(encoding='utf-8').splitlines()
    report = dict(script='scripts/pc/sy6_gap.py', plan='docs/plans/2026-12-02-modules-master-plan.md SY6',
                  gap=gap(records, rows, verdicts, tok), s3_blocks=s3_blocks(tok, records, rows, ids_lines, verdicts))
    s = json.dumps(report, indent=1)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(s + '\n', encoding='utf-8', newline='\n')
    print(s)


if __name__ == '__main__':
    sys.exit(main())
