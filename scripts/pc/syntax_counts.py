"""syntax_counts.py: MIP-Syntax's counts of a run's records (modules master plan, SY4 / SY6; the draft
docs/plans/2026-12-01-mip-syntax-plan.md, section 3's S1-S5), by distinct question, answer and place (the thinking, the answer). CPU
only; no model is run. Two readings, never merged:

- **The dispatcher's reading of every closed call** (scripts/pc/bfcl_rows.call_reading, the rule of SY1's recount): S3 (the call does
  not parse in the template's grammar or names a tool not offered), S2 (it breaks its tool's schema, jsonschema), `template literal`
  (it fits once a value written as the template's own literal, `True`/`False`/`None` on the 4B, read from the template, is read as
  that literal: the model's format, not S2; ruling, advisor 2026-12-03; counted apart), ok. An open mark with no close is S5 here.
- **`--syntax-count`'s blocks** (the record's `syntax`, SY4 v0, syntax_guard.answer_record): the first token out of the language per
  block, S1 a ```json block, S3 a call (the grammar's reading), S4 a ```python block; S5 a block not closed. A record with no `syntax`
  (a run without the flag) is counted as such, never as 0 breaks.

- **On a JSON-schema row** (suite `parse_json` with a `schema`, SY7's JSONSchemaBench rows; scripts/pc/sy7_rows.json_reading): the
  reply's block read by json.loads then jsonschema (offline), `S1` / `S2 hold` (a keyword a grammar holds) / `S2 other` / `S5` /
  `no block` / `no answer` / `ok`, with the failing keywords counted apart.

**Reach** (the rule written before SY6's and SY7's reads): per set, the distinct questions with S1, S2, S3 or S5 in any reading
(the dispatcher's S2 / S3 / S5, --syntax-count's S1 / S3 / S5, a JSON reply's S1 / S2 hold / S5; a template literal and `S2 other`
apart); fewer than 5 = no room on that set. Amended 2026-12-05, before any SY7 answer existed (advisor): a ```json or ```python
block counts only at place `answer` (one in the thinking is a sketch nothing acts on, syntax_guard), calls at any place; every set of
the records is listed, a set with no break as 0 questions.

A call is placed by where it opens (scripts/pc/sy_reach_tl3.py's rule): in a thinking section (no `</think>` before it, or a `<think>`
after the last one, as a tool turn opens a new one) the thinking, else
the answer. Every count names its answers and distinct questions; questions also by set (the row's `set`).

  python -I scripts/pc/syntax_counts.py --records RUN/records.json --rows ROWS.jsonl --tok q4b-hf --out counts.json \
      [--ids RUN/ids.jsonl]   the blocks read again by this tree's reader (a run on a frozen tree whose reader predates a fix)
  python -I scripts/pc/syntax_counts.py --gate --rows ROWS.jsonl --tok q4b-hf --out gate.json
      the CPU gate: the rows' gold calls, rendered by the 4B's template (values as JSON; then the template's own rendering), read as
      a run's records: the JSON rendering must count 0 S2, 0 S3 and 0 broken blocks; the template's rendering 0 S2 and its literals
      apart.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # -I drops the script's folder: the repository root

THINK_CLOSE = '</think>'
READINGS = ('ok', 'template literal', 'S2', 'S3', 'S5')
BLOCK_S = {'json': 'S1', 'call': 'S3', 'python': 'S4'}


class Tally:
    """Counts with the answers and distinct questions behind each: add(key, rid, sample, n=1)."""
    def __init__(self):
        self.n = defaultdict(int)
        self.ans = defaultdict(set)
        self.q = defaultdict(set)
        self.qset = defaultdict(lambda: defaultdict(set))

    def add(self, key, rid, sample, set_name=None, n=1):
        self.n[key] += n
        self.ans[key].add((rid, sample))
        self.q[key].add(rid)
        if set_name:
            self.qset[key][set_name].add(rid)

    def out(self):
        return {k: dict(count=self.n[k], answers=len(self.ans[k]), questions=len(self.q[k]),
                        questions_by_set={s: len(v) for s, v in sorted(self.qset[k].items())})
                for k in sorted(self.n)}


def calls_in(text, g):
    """[(place, call text or None when not closed)] of every call in `text`, from each open mark to the next close mark."""
    out, pos = [], 0
    while True:
        i = text.find(g.open_mark, pos)
        if i < 0:
            return out
        o, c = text.rfind('<think>', 0, i), text.rfind(THINK_CLOSE, 0, i)   # scripts/pc/sy_reach_tl3.py's rule: a tool turn opens a
        place = 'think' if c < 0 or o > c else 'answer'                       # new thinking section
        j = text.find(g.close_mark, i)
        if j < 0:
            out.append((place, None))
            return out
        out.append((place, text[i:j + len(g.close_mark)]))
        pos = j + len(g.close_mark)


def count(records, rows, tok):
    """The counts of `records` (tir4b's records.json entries) against `rows` ({id: row}, for the tools and the set)."""
    from scripts.pc.bfcl_rows import call_reading
    from tools.igc import tool_dispatch as td
    g = td.grammar_for(tok)
    if g is None:
        raise SystemExit('the tokenizer\'s template has no call form')
    calls, blocks, replies, keywords = Tally(), Tally(), Tally(), Tally()
    answers, questions, no_syntax, no_row, sets_seen = 0, set(), Tally(), set(), set()
    for rec in records:
        rid, sample = rec.get('id'), rec.get('sample', 0)
        if rid is None or not isinstance(rec.get('text'), str):
            continue
        row = rows.get(rid)
        if row is None:
            no_row.add(rid)
            continue
        answers += 1
        questions.add(rid)
        st = row.get('set')
        if st:
            sets_seen.add(st)
        if row.get('suite') == 'parse_json' and 'schema' in row:
            from scripts.pc.sy7_rows import json_reading
            reading, kws = json_reading(row, rec['text'])
            replies.add('reply %s' % reading, rid, sample, st)
            for k in kws:
                keywords.add('S2 keyword %s' % k, rid, sample, st)
        for place, call in calls_in(rec['text'], g):
            reading = 'S5' if call is None else call_reading(tok, row.get('tools') or [], call)
            calls.add('%s calls' % place, rid, sample, st)
            calls.add('%s %s' % (place, reading), rid, sample, st)
        syn = rec.get('syntax')
        if not isinstance(syn, dict) or 'blocks' not in syn:
            no_syntax.add('records without --syntax-count', rid, sample, st)
            continue
        for b in syn['blocks']:
            kind = b.get('kind', '?')
            blocks.add('%s %s blocks' % (b.get('place'), kind), rid, sample, st)
            if b.get('broken_at') is not None and kind in BLOCK_S:
                blocks.add('%s %s %s' % (b.get('place'), BLOCK_S[kind], kind), rid, sample, st)
            if b.get('close_at') is None:
                blocks.add('%s S5 %s' % (b.get('place'), kind), rid, sample, st)
            if b.get('unread'):
                blocks.add('%s unread %s' % (b.get('place'), kind), rid, sample, st)
    reach = {st: set() for st in sets_seen}
    for tally, wanted in ((calls, ('S2', 'S3', 'S5')), (blocks, ('S1', 'S3', 'S5')), (replies, ('S1', 'S2 hold', 'S5'))):
        for key, by_set in tally.qset.items():
            place, words = key.split(' ', 1) if ' ' in key else ('', key)
            if tally is blocks and not key.endswith(' call') and place != 'answer':
                continue   # a fenced block in the thinking is counted, never acted on: not reach
            if any(words == w or words.startswith(w + ' ') for w in wanted) and not words.startswith('S2 other'):
                for set_name, qs in by_set.items():
                    reach.setdefault(set_name, set()).update(qs)
    return dict(answers=answers, questions=len(questions), records_without_a_row=sorted(no_row),
                calls_by_the_dispatcher=calls.out(), blocks_by_syntax_count=blocks.out(), json_replies=replies.out(),
                s2_keywords=keywords.out(), reach={s: dict(questions=len(q), room=len(q) >= 5) for s, q in sorted(reach.items())},
                **no_syntax.out())


def gold_records(tok, rows, json_values=True):
    """Each row's gold calls rendered by the 4B's template (bfcl_rows.render_calls) as one answer after `</think>`, with its
    --syntax-count record: what a model writing the gold would leave in a run's records."""
    from scripts.pc.bfcl_rows import render_calls
    from tools.igc.syntax_guard import answer_record
    close = tok.convert_tokens_to_ids(THINK_CLOSE)
    out = []
    for r in rows.values():
        text = 'ok' + THINK_CLOSE + '\n\n' + render_calls(tok, r, json_values=json_values)
        rec = answer_record(tok, tok.encode(text, add_special_tokens=False), close, r['tools'])
        out.append(dict(id=r['id'], sample=0, text=text, syntax=rec))
    return out


def reread(tok, records, rows, ids_lines):
    """Each record's `syntax` read again by this tree's reader from the run's ids.jsonl (`out_ids`: the same token list tir4b hands
    answer_record at record time), so a run made on a frozen tree whose reader predates a fix is counted by the fixed one; a record with
    no ids line keeps what it has. Returns how many were read again."""
    from tools.igc.syntax_guard import answer_record
    close = tok.convert_tokens_to_ids(THINK_CLOSE)
    out_ids = {}
    for line in ids_lines:
        if line.strip():
            d = json.loads(line)
            out_ids[(d['id'], d.get('sample', 0))] = d['out_ids']
    n = 0
    for rec in records:
        ids = out_ids.get((rec.get('id'), rec.get('sample', 0)))
        if ids is not None and rec.get('id') in rows:
            rec['syntax'] = answer_record(tok, ids, close, rows[rec['id']].get('tools'))
            n += 1
    return n


def read_rows(path):
    rows = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r['id']] = r
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--records', nargs='*', default=[], help="tir4b's records.json (a list) or a .jsonl of records")
    ap.add_argument('--rows', required=True, help='the rows file the run read (jsonl): tools and set per id')
    ap.add_argument('--tok', required=True, help="the model's tokenizer folder (the template's call form and literals)")
    ap.add_argument('--gate', action='store_true', help="count the rows' gold calls rendered by the template instead of a run")
    ap.add_argument('--ids', nargs='*', default=[], help="the run's ids.jsonl: read every answer's blocks again with this tree's reader")
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.tok)
    rows = read_rows(a.rows)
    from tools.igc import tool_dispatch as td
    report = dict(script='scripts/pc/syntax_counts.py', plan='docs/plans/2026-12-02-modules-master-plan.md SY4 / SY6',
                  rows=len(rows), template_literals=td.template_literals(tok))
    if a.gate:
        report['gate_json_values'] = count(gold_records(tok, rows), rows, tok)
        report['gate_template_rendering'] = count(gold_records(tok, rows, json_values=False), rows, tok)
    else:
        records = []
        for p in a.records:
            text = Path(p).read_text(encoding='utf-8')
            records += json.loads(text) if text.lstrip().startswith('[') else [json.loads(x) for x in text.splitlines() if x.strip()]
        report['records'] = a.records
        if a.ids:
            report['syntax_read_again_from_ids'] = reread(
                tok, records, rows, [x for p in a.ids for x in Path(p).read_text(encoding='utf-8').splitlines()])
        report['counts'] = count(records, rows, tok)
    s = json.dumps(report, indent=1)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(s + '\n', encoding='utf-8', newline='\n')
    print(s)


if __name__ == '__main__':
    sys.exit(main())
