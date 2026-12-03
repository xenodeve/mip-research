"""MIP-Syntax's reach on TL3's stored answers (modules plan SY1/SY4): the tool calls that do not parse, CPU only, no model.

THE READING, fixed before the count was run (2026-12-03):
  answers   TL3's tools arm (WORK/bed4/fp-tl3-tools): the 234 finished answers of control/records.json and the 6 answers in flight
            at the stop (inflight-at-stop.jsonl, text only), 240 in all, 120 questions.
  calls     every call in the answer's text, from each open mark to the next close mark (tool_dispatch.parse_calls with the 4B's
            grammar, read from its tokenizer): `grammar` = it does not parse in the grammar (CallError, `not closed` included);
            `schema` = it parses but names a tool the row does not list or breaks the tool's schema (Dispatcher.answer `malformed`);
            `ok` / `tool error` = it parses and fits the schema (a tool error such as a lookup miss is the tool's reply, not syntax).
            A call left open at the end of an in-flight answer is the stop's cut, counted apart (`cut at the stop`), not as a
            failure. Place: in a thinking section (no `</think>` since the start or since the last `<think>`, as a tool turn
            opens a new one) or after its close.
  harness   the record's own counts (tool_calls.malformed / unparsed / unclosed and the log's kinds), beside the re-parse.
  split     right by the record's rule score (`right`); the API reader agrees with the rule on every answer of the arm
            (tl3-pass.json `reader`), so it is the corrected score too; an in-flight answer is not right.
results/ gets ids and counts only (no question, gold or answer text).

    python scripts/pc/sy_reach_tl3.py [--run WORK/bed4/fp-tl3-tools] [--rows .../rows-tl3-tools.jsonl] [--tok DIR]
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import tool_dispatch  # noqa: E402


def fam(rid):
    return rid.split('-')[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', default='C:/Users/xenod/mip-work/bed4/fp-tl3-tools')
    ap.add_argument('--rows', default='C:/Users/xenod/mip-work/modules-cpu/tools-b1-s2/rows-tl3-tools.jsonl')
    ap.add_argument('--tok', default='C:/Users/xenod/mip-work/q4b-hf')
    ap.add_argument('--out', default=str(ROOT / 'results/tools-b1/sy-reach-tl3.json'))
    a = ap.parse_args()
    from transformers import AutoTokenizer
    g = tool_dispatch.grammar_for(AutoTokenizer.from_pretrained(a.tok))
    rows = {}
    for line in open(a.rows, encoding='utf-8'):
        r = json.loads(line)
        rows[r['id']] = r
    run = Path(a.run)
    recs = json.load(open(run / 'control/records.json', encoding='utf-8'))
    answers = [dict(key=f"{r['id']}#{r['sample']}", id=r['id'], text=r['text'], right=bool(r['right']), inflight=False,
                    harness=r.get('tool_calls') or {}, detect=r.get('detect'))
               for r in recs]
    for line in open(run / 'inflight-at-stop.jsonl', encoding='utf-8'):
        r = json.loads(line)
        answers.append(dict(key=f"{r['id']}#{r['sample']}", id=r['id'], text=r['text'], right=False, inflight=True, harness={}))

    per, totals, harness, allplaces, by_set = [], Counter(), Counter(), Counter(), Counter()
    syntax_recorded = 0
    for x in answers:
        row = rows[x['id']]
        d = tool_dispatch.Dispatcher(row['tools'], dict(register=row.get('register')), g)
        text = x['text']
        counts, reasons, places = Counter(), Counter(), Counter()
        pos = 0
        for name, args, err in tool_dispatch.parse_calls(text, g):
            i = text.find(g.open_mark, pos)
            j = text.find(g.close_mark, i)
            pos = (j + len(g.close_mark)) if j >= 0 else len(text)
            o, c = text.rfind('<think>', 0, i), text.rfind('</think>', 0, i)
            place = 'thinking' if c < 0 or o > c else 'after'   # the answer opens in the thinking; a tool turn opens a new one
            if err is not None:
                kind = 'cut at the stop' if (err == 'not closed' and x['inflight']) else 'grammar'
                reasons[err] += 1
            else:
                kind = {'malformed': 'schema'}.get(d.answer(text[i:j + len(g.close_mark)])['kind'], 'parses')
                if kind == 'schema':
                    reasons[d.answer(text[i:j + len(g.close_mark)])['reply'].split(':')[0]] += 1
            counts[kind] += 1
            places[(kind, place)] += 1
            allplaces[place] += 1
        h = x['harness']
        for k in ('malformed', 'unparsed', 'unclosed'):
            harness[k] += int(h.get(k) or 0)
        for e in h.get('log') or ():
            harness['log ' + e.get('kind', '?')] += 1
        totals.update(counts)
        by_set['in flight' if x['inflight'] else 'finished'] += sum(counts.values())
        syntax_recorded += int(any('syntax' in k for k in (x.get('detect') or {})))
        log_kinds = [e.get('kind') for e in h.get('log') or ()]
        first_bad = next((i for i, k in enumerate(log_kinds) if k != 'ok'), None)
        if counts['grammar'] or counts['schema'] or counts['cut at the stop']:
            per.append(dict(answer=x['key'], family=fam(x['id']), right=x['right'], in_flight=x['inflight'],
                            calls=sum(counts.values()), grammar=counts['grammar'], schema=counts['schema'],
                            cut_at_stop=counts['cut at the stop'], reasons=dict(reasons),
                            places={f'{k}/{p}': n for (k, p), n in places.items() if k != 'parses'},
                            harness_log_first_not_ok=(log_kinds[first_bad] if first_bad is not None else None),
                            harness_log_malformed_at=[i for i, k in enumerate(log_kinds) if k == 'malformed']))

    def split(kind):
        hit = [p for p in per if p[kind]]
        return dict(calls=sum(p[kind] for p in hit), answers=len(hit), questions=len({p['answer'].split('#')[0] for p in hit}),
                    right_answers=sum(p['right'] for p in hit), not_right_answers=sum(not p['right'] for p in hit),
                    families=dict(Counter(p['family'] for p in hit)))

    out = dict(
        label='4B NVFP4 W4A8 \u00b7 llama.cpp+MIP \u00b7 PC layer, RTX 5060 Ti, frozen 2afd840, TL3 tools arm (control, record only)',
        what="MIP-Syntax's reach on TL3: the tool calls that do not parse (the grammar) or break the schema, per answer and distinct "
             'question, right / not right',
        rule='scripts/pc/sy_reach_tl3.py docstring',
        answers=len(answers), questions=len({x['id'] for x in answers}),
        calls_in_text=sum(totals.values()), calls_by_set=dict(by_set),
        syntax_counts_recorded=dict(answers_with_a_syntax_detector=syntax_recorded,
                                    note="TL3's arm carried no --syntax-count / --syntax-soft, so the harness recorded no syntax kind; "
                                         "the count is this re-parse beside the dispatcher's own tool_calls counts"),
        by_kind=dict(totals), by_place=dict(allplaces),
        grammar_failures=split('grammar'), schema_invalid=split('schema'), cut_at_the_stop=split('cut_at_stop'),
        harness_counts_finished=dict(harness),
        reading=('no room on TL3 for MIP-Syntax: 0 of 3,871 calls fail the grammar; 1 breaks its schema (an argument outside the '
                 "tool's enum), in 1 answer that is not right (1 q, M), the 11th of its 24 calls, after 9 tool errors (the first not-ok "
                 "reply is a lookup miss), so a fixed call is not shown to change it: at most 1 wrong answer (1 q). Extends SY1's "
                 'recount (234 finished answers) to the 6 in flight; Syntax is measured apart, on a set chosen for its point (plan SY6)'),
        per_answer=per,
        date='2026-12-03')
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in out.items() if k != 'per_answer'}, indent=1))


if __name__ == '__main__':
    main()
