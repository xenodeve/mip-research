"""py4d_replay.py: the replay of PY4d --code-return (modules master plan, row PY4d) on stored answers, before any live run. CPU only;
no model, no engine, nothing executed (the box records are read from a file the replay gate of PY4 wrote).

For every stored answer that finished `stop` the act --code-return would make at its end of turn is computed by the same function the
driver calls (code_check.returned_fact: the reply's value by the set's own scorer against the box value by the set's `==`), then the
trust gate's `return` on the form program output (trust_gate.program_act_allowed, as tir4b.Rollout.return_false_code asks). Only the
first send-back is replayed: what the model writes after it is a live question.

Each act is checked again apart from the reader that made it:
  - the fact's claim: the stated text and the box record's repr each read by ast.literal_eval here, and `!=` between them;
  - a second reader of the reply, written here and not code_check's or the scorer's: the last line of the reply holding
    `assert f(<args>) == v` (an `[ANSWER]` tag, a fence or a trailing period taken off), v by ast.literal_eval; the stated value
    against it by `==` (agree / differ / not read by the second reader), and whether its call is the question's own input
    (code_check.call_key);
  - the answer's own verdicts: the rule's `right` in the record and the API reader's verdict (verdicts.json `verdict` only; no value
    of it is read).
A misread is an act whose stated value the second reader reads otherwise, or an act on an answer the rule or the reader scored right.

Reach: the answers that reverted, i.e. ended wrong by the rule although the box value was in the thinking: an applied steer of
`code output` (a `steered value` done, what `code output`) or a close on the box value (`verified candidate close`, route program
output), counted with how many of them the act would meet, by distinct question.

The record written (--out) holds ids and counts only: never a value, a gold or a line of text (the box value is the gold on this bed).
"""
import argparse
import ast
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import code_check as CC  # noqa: E402
from tools.igc import trust_gate  # noqa: E402
from tools.igc.suite_score import reply  # noqa: E402

_ASSERT = re.compile(r'assert\s+f\((?P<args>.*)\)\s*==\s*(?P<value>.+?)\s*$')


def _lit(text):
    try:
        return True, ast.literal_eval(str(text).strip())
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return False, None


def second_read(text):
    """(args, value) of the last `assert f(<args>) == v` line of the reply, v a literal; (None, None) when no such line reads."""
    for line in reversed(reply(text).splitlines()):
        line = re.sub(r'\s*\[/?ANSWER\]\s*', ' ', line).strip().strip('`').strip()
        m = _ASSERT.search(line)
        if not m:
            continue
        v = m.group('value').strip().strip('`').strip()
        for cand in ([v[:-1]] if v.endswith('.') else []) + [v]:
            ok, got = _lit(cand)
            if ok:
                return m.group('args'), got
        return None, None
    return None, None


def reverted(rec):
    """The box value was in the thinking (an applied `code output` steer, or a close on the box value) and the answer ended wrong."""
    ev = rec.get('events') or ()
    steered = any(e.get('kind') == 'steered value' and e.get('what') == CC.KIND and e.get('done') for e in ev)
    closed = any(e.get('kind') == 'verified candidate close' and e.get('route') == CC.FORM for e in ev)
    return (steered or closed) and not rec.get('right'), steered, closed


def replay(records, box, questions, verdicts):
    c, acts, reach = Counter(), [], dict(reverted=[], met=[], closed=[], closed_met=[])
    not_met_finish = Counter()
    paths, second = Counter(), Counter()
    for rec in records:
        key = f"{rec['id']}#{rec.get('sample', 0)}"
        rv, steered, closed = reverted(rec)
        if rv:
            reach['reverted'].append(key)
            if closed:
                reach['closed'].append(key)
        c[f"finish {rec.get('finish')}"] += 1
        if rec.get('finish') != 'stop':
            if rv:
                not_met_finish[f"finish {rec.get('finish')}"] += 1
            continue
        b = box.get(rec['id'])
        got = CC.returned_fact(rec.get('text') or '', b)
        c[f'stands: {got.why}' if got.fact is None else 'act'] += 1
        if got.fact is None:
            if rv:
                not_met_finish[f'stands: {got.why}'] += 1
            continue
        ok, why = trust_gate.program_act_allowed('return', questions.get(rec['id'], ''), got.stated, b)
        if not ok:
            c[f'gate refused: {why}'] += 1
            if rv:
                not_met_finish[f'gate refused: {why}'] += 1
            continue
        c['act (gate ok)'] += 1
        paths[got.path] += 1
        # the fact's claim, read again here
        ok_s, s = _lit(got.stated)
        ok_b, bv = _lit((b or {}).get('value_repr'))
        claim = ok_s and ok_b and bool(s != bv)
        # the second reader
        args, v = second_read(rec.get('text') or '')
        if args is None:
            second['not read by the second reader'] += 1
            sr = 'not read'
        else:
            sr = 'agree' if ok_s and bool(v == s) else 'differ'
            second[sr] += 1
            own = CC.call_key(args) == CC.call_key((b or {}).get('input', ''))
            second['the call is the question\'s input' if own else 'the call is another input'] += 1
        verdict = (verdicts.get(key) or {}).get('verdict')
        misread = sr == 'differ' or bool(rec.get('right')) or verdict == 'right'
        acts.append(dict(key=key, right_rule=bool(rec.get('right')), reader=verdict, claim_holds=claim, second=sr, path=got.path,
                         misread=misread, reverted=rv, after_steer=steered, after_close=closed))
        if rv:
            reach['met'].append(key)
            if closed:
                reach['closed_met'].append(key)
    q = lambda keys: len({k.rsplit('#', 1)[0] for k in keys})   # noqa: E731
    return dict(
        answers=len(records), questions=len({r['id'] for r in records}), counts=dict(c), paths=dict(paths), second_reader=dict(second),
        acts=len(acts), act_questions=q([a['key'] for a in acts]),
        acts_on_right_rule=sum(a['right_rule'] for a in acts), acts_on_right_reader=sum(a['reader'] == 'right' for a in acts),
        reader_verdicts_of_acts=dict(Counter(str(a['reader']) for a in acts)),
        claim_holds=sum(a['claim_holds'] for a in acts), misreads=sum(a['misread'] for a in acts),
        reverted=dict(answers=len(reach['reverted']), questions=q(reach['reverted']), met=len(reach['met']), met_questions=q(reach['met']),
                      not_met=sorted(set(reach['reverted']) - set(reach['met'])), not_met_why=dict(not_met_finish),
                      closed=len(reach['closed']), closed_questions=q(reach['closed']), closed_met=len(reach['closed_met']),
                      closed_met_questions=q(reach['closed_met'])),
        acts_not_reverted=sorted(a['key'] for a in acts if not a['reverted']),
        act_ids=sorted(a['key'] for a in acts))


def load(d):
    d = Path(d)
    recs = json.loads((d / 'records.json').read_text(encoding='utf-8'))
    vp = d / 'verdicts.json'
    verdicts = json.loads(vp.read_text(encoding='utf-8')) if vp.exists() else {}
    return recs, verdicts


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--box', required=True, help='the box records by row id (PY4 replay gate, modules-cpu/py4/box.json)')
    p.add_argument('--rows', nargs='+', required=True, help='row files (jsonl): the questions, read for the gate\'s re-read')
    p.add_argument('--set', nargs=2, action='append', metavar=('NAME', 'DIR'), required=True, help='a records directory')
    p.add_argument('--out', required=True)
    a = p.parse_args(argv)
    box = json.loads(Path(a.box).read_text(encoding='utf-8'))
    questions = {}
    for f in a.rows:
        for line in Path(f).read_text(encoding='utf-8').splitlines():
            if line.strip():
                r = json.loads(line)
                questions[r['id']] = r.get('question') or ''
    out = dict(plan='docs/plans/2026-12-02-modules-master-plan.md PY4d (--code-return): replay of the first send-back on stored answers',
               build='the records: 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER (chunk 01 frozen ef162ce; the forks '
                     'run-ef162ce); the replay: CPU, no engine',
               gold_exposure='values compared in code only; this file holds ids and counts, no value, gold or text',
               note='acts on right answers are 0 by construction on this bed (box value = gold, the reader is the scorer)',
               sets={})
    for name, d in a.set:
        recs, verdicts = load(d)
        missing = sorted({r['id'] for r in recs} - set(box))
        out['sets'][name] = dict(dir=str(d), box_missing=missing, **replay(recs, box, questions, verdicts))
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    for name, s in out['sets'].items():
        rv = {k: v for k, v in s['reverted'].items() if k != 'not_met'}
        print(name, dict(acts=s['acts'], q=s['act_questions'], misreads=s['misreads'], on_right=(s['acts_on_right_rule'],
              s['acts_on_right_reader']), claim=s['claim_holds'], reverted=rv, second=s['second_reader'], paths=s['paths'],
              readers=s['reader_verdicts_of_acts']))


if __name__ == '__main__':
    main()
