"""py4_replay.py: the replay gate of PY4 (modules master plan, row PY4: "0 wrong values on the replay; a fork test at the act; the
paired run"), on a control arm's stored answers, before any live PY4 run. CPU only; no model, no engine.

  1. The box: every code_output row's program runs in the AppContainer box through code_check.BoxOracle (PY1's runner, PY1's static
     refusal, two runs in two processes: two string-hash seeds), exactly as tir4b prepares arm.code_box; each record's value is then
     compared with the row's gold by the set's own score (suite_score.cruxeval_equal), strict type as a diagnostic.
  2. (a) --code-check and (b) --code-steer: the stored token ids of each answer (ids.jsonl `out_ids`, the tokens the engine sampled)
     are pushed through tir4b's Stream with code_check.for_rollout's CodeCheck (the trust gate asked as live, `spell` by the channel's
     ValueDag on the tokenizer's pieces). The first finding of an answer is the act the live arm would make; after it the stored text is
     no longer the path the model would take, so later findings are counted apart ("past the act", (b) only, one per distinct stated
     value as CodeCheck's own `steered` set would keep). Each act is checked again: the steered value against the box record
     (code_check.steer_ok) and against the gold; a close's stated value against the gold.
  3. (c) --code-answer: for every row the trust gate's `answer_now` on the form program output (trust_gate.program_act_allowed, as
     tir4b.Rollout.final_write_ok asks), and the text software would write (tir4b.CLOSE + code_check.answer_text) scored by the set's
     own rule (suite_score.right).

Nothing here reads a stated output or a value by a reader of its own: every reader is code_check's. The record written
(results/...) holds ids, line numbers and counts only; the hand-read dump (--dump, outside the repository) holds the lines read.
Run with `python -I` from the repository root is not needed (the programs run only in the box); PYTHONIOENCODING=utf-8.
"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
from tools.igc import code_check as CC  # noqa: E402
from tools.igc import suite_score  # noqa: E402
from tools.igc.stream_detect import Stream  # noqa: E402
from tools.igc.suite_score import UNREAD, _value, cruxeval_equal, same_value  # noqa: E402

CONTEXT = 3   # lines of context before an act in the hand-read dump (a reading aid; no count depends on it)


def public(act):
    """An act as the record keeps it: no stated value, no line text."""
    return {k: v for k, v in act.items() if not k.startswith('_')}


def box_vs_gold(record, gold):
    v = CC.box_value(record)
    if v is UNREAD:
        return 'no usable box value'
    return 'equal' if cruxeval_equal(_value(str(gold)), v) else 'differs'


def replay_answer(token_ids, row, record, tok, lines, think_close, mode, spell=None, counts=None):
    """The acts code_check's CodeCheck would offer on one stored answer. mode 'check' (a) or 'steer' (b). A list of dicts: kind
    ('close' | 'step back'), first (the act itself; False: past the act), form, line (the thinking's line number, 0-based), at (token
    index), value_right (the value the act puts or closes on, against the gold), stated_right, steer_ok; `_stated` / `_line` (the
    model's text) for the hand read only; `_back` / `_steer` / `_info` (the finding as the live driver would apply it) for the fork
    bank (scripts/pc/py4_fork_bank.py) only. `counts`: a Counter the reader's own counts (CodeCheck.reader_counts, reasons only)
    are added to."""
    rollout = SimpleNamespace(row=row, arm=SimpleNamespace(code_box={row['id']: record}))
    det = CC.for_rollout(rollout, check=mode == 'check', steer=mode == 'steer', spell=spell)
    st = Stream(lines, think_close, [det], decode=tok.decode)
    st.open([])
    gold = _value(str(row['answer']))
    acts, seen = [], set()
    for t in token_ids:
        for f in st.push(t):
            info = (f.detail or {}).get('info') or {}
            stated = str(info.get('stated') or '')
            got = _value(stated)
            act = dict(kind=f.kind, first=not acts, form=info.get('form'), at=f.at,
                       line=tok.decode(list(st.tokens[:f.at])).count('\n'),
                       stated_right=got is not UNREAD and gold is not UNREAD and cruxeval_equal(gold, got),
                       _stated=stated, _line=str(info.get('line') or ''),
                       _back=(f.detail or {}).get('back', 0), _steer=(f.detail or {}).get('steer'), _info=info)
            if f.kind == 'close':
                act.update(value_right=act['stated_right'], steer_ok=None)
            else:
                steer = (f.detail or {}).get('steer') or ()
                value = steer[3] if len(steer) > 3 else None
                v = _value(str(value))
                act.update(steer_ok=CC.steer_ok(record, value),
                           value_right=v is not UNREAD and gold is not UNREAD and cruxeval_equal(gold, v))
            if mode == 'steer':
                key = stated.strip()
                if key in seen:
                    continue
                seen.add(key)
            acts.append(act)
            if mode == 'check':
                break   # (a): one act an answer; the answer is cut or closed there
        if acts and mode == 'check':
            break
    if counts is not None:
        counts.update(det.reader_counts)
    return acts


def slots_of(token_ids, row, record, tok, lines, think_close, triggers):
    """PY4 (b) V2 / V3's slots on one stored answer: every token of the thinking in `triggers` (code_check.slot_triggers) where
    code_check's own slot reader (CodeCheck.slot_at, the state of the reader that ran over the tokens before) opens the call's output
    slot, as the planner would ask it there. A list of dicts: at (token), line (0-based), sep, form, and `then`, what the stored line
    became, read by the same `stated` with the same state: 'equal' (the box value), 'differs' (another literal), or 'not read: why'.
    `_line` (the model's text) for a hand read only."""
    rollout = SimpleNamespace(row=row, arm=SimpleNamespace(code_box={row['id']: record}))
    det = CC.for_rollout(rollout)   # no act: the reader's state (fence, the last call named) only
    st = Stream(lines, think_close, [det], decode=tok.decode)
    st.open([])
    out = []
    prog = det.prog
    for k, t in enumerate(token_ids):
        st.push(t)
        if st.phase != 'think' or t not in triggers or prog is None:
            continue
        start = det.line_at
        line = tok.decode(list(st.tokens[start:k + 1]))
        if '\n' in line:
            continue   # the token ends the line: no slot is open after it
        sep, form = det.slot_at(line)
        if sep is None:
            continue
        end = next((j for j in range(k, len(token_ids)) if token_ids[j] in lines or token_ids[j] == think_close), len(token_ids))
        whole = tok.decode(list(token_ids[start:end]))
        v, why, _ = CC.stated(whole.split('\n')[0], prog[1], last_call=det.last_call, slot_words=det.slot_words,
                              examples=det.examples)
        if v is None:
            then = f'not read: {why}'
        else:
            then = 'equal' if cruxeval_equal(det.value, _value(v)) else 'differs'
        out.append(dict(at=k, line=tok.decode(list(token_ids[:k + 1])).count('\n'), sep=sep, form=form, then=then, _line=whole))
    return out


# what a stored line became that the slot reader's own refusals should have kept from being a slot: the reader refuses these with
# the box value in the slot, so a slot whose line the model ended this way is listed (the replay gate: 0, or each listed)
SLOT_REFUSALS = ('the output of another call', "the output of an example", "a word of the question's own text",
                 "a value one of the question's examples gives", 'under a condition or a question', 'a pattern of the answer')


def slot_summary(slots):
    """Ids and counts only: slots, by form and by what the stored line became, per answer that ended right and wrong; the slots whose
    stored line the reader refused for a reason of SLOT_REFUSALS, listed."""
    out = dict(slots=len(slots), answers=tally(set((s['id'], s['sample']) for s in slots)), forms=dict(Counter(s['form'] for s in slots)))
    for end in ('right', 'wrong'):
        sel = [s for s in slots if s['right'] == (end == 'right')]
        first = {}
        for s in sel:
            first.setdefault((s['id'], s['sample']), s)
        out[f'ended_{end}'] = dict(slots=len(sel), **tally(set((s['id'], s['sample']) for s in sel)),
                                   then=dict(Counter(s['then'] for s in sel)),
                                   first_slot_then=dict(Counter(s['then'] for s in first.values())),
                                   first_slot_differs=tally(k for k, s in first.items() if s['then'] == 'differs'))
    out['refused_by_the_reader'] = [dict(id=s['id'], sample=s['sample'], line=s['line'], at=s['at'], then=s['then']) for s in slots
                                    if any(s['then'].startswith('not read: ' + r) for r in SLOT_REFUSALS)]
    return out


def answer_now(row, record):
    """(c): the gate's answer_now and the rule's score of what software would write."""
    from tools.igc.tir4b import CLOSE
    from tools.igc.trust_gate import program_act_allowed
    if CC.box_value(record) is UNREAD:
        return dict(allowed=False, why='no usable box value', rule_right=False)
    ok, why = program_act_allowed('answer_now', row['question'], record['value_repr'], record)
    right = bool(ok) and suite_score.right(row, CLOSE + CC.answer_text(record['input'], record['value_repr']))
    return dict(allowed=bool(ok), why=why, rule_right=right)


# ---- the run --------------------------------------------------------------------------------------------------------------------

def load_box(rows, cache):
    """Box records by row id, resumable: each new record is written to `cache` (outside the repository: it holds values)."""
    box = json.loads(cache.read_text(encoding='utf-8')) if cache.exists() else {}
    todo = [r for r in rows if r['id'] not in box]
    if todo:
        oracle = CC.BoxOracle()
        try:
            for n, r in enumerate(todo):
                box[r['id']] = oracle.record(r['question'], r['id'])
                cache.write_text(json.dumps(box), encoding='utf-8')
                print(f'box {n + 1}/{len(todo)} {r["id"]}: {box[r["id"]]["status"]}', flush=True)
        finally:
            oracle.close()
    return box


def tally(items):
    """answers, distinct questions."""
    items = list(items)
    return dict(answers=len(items), questions=len({i for i, _ in items}))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--arm-dirs', nargs='+', required=True, help='control arm folders (records.json, ids.jsonl)')
    ap.add_argument('--rows', nargs='+', required=True)
    ap.add_argument('--box-cache', required=True, type=Path)
    ap.add_argument('--dump', required=True, type=Path, help='hand-read lines (outside the repository)')
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--build', default='')
    a = ap.parse_args(argv)

    from transformers import AutoTokenizer
    from tools.igc.tir4b import Ids
    from tools.igc.token_trie import ValueDag, vocab_pieces
    tok = AutoTokenizer.from_pretrained(os.environ['MIP_TOK'])
    ids = Ids(tok, [tok.eos_token_id])
    pieces = vocab_pieces(tok)

    def spell(t):
        return ValueDag.build(t, pieces) is not None

    rows = {}
    for p in a.rows:
        for line in open(p, encoding='utf-8'):
            if line.strip():
                r = json.loads(line)
                rows[r['id']] = r
    box = load_box(list(rows.values()), a.box_cache)

    # 1. the box against the gold
    status = Counter(b['status'] for b in box.values())
    vs_gold = Counter(box_vs_gold(box[i], rows[i]['answer']) for i in rows)
    strict_differs = sorted(i for i in rows if CC.box_value(box[i]) is not UNREAD
                            and not same_value(_value(str(rows[i]['answer'])), CC.box_value(box[i])))
    differs = sorted(i for i in rows if box_vs_gold(box[i], rows[i]['answer']) == 'differs')

    recs, stored, reencoded, mismatch = [], {}, 0, 0
    for d in a.arm_dirs:
        recs += json.load(open(Path(d) / 'records.json', encoding='utf-8'))
        for line in open(Path(d) / 'ids.jsonl', encoding='utf-8'):
            j = json.loads(line)
            stored[(j['id'], j.get('sample', 0))] = j['out_ids']

    arms = {'check': [], 'steer': []}
    reader = Counter()   # (b)'s reader over every whole thinking: what it read and what it refused, by reason
    dump = []
    for n, rec in enumerate(recs):
        key = (rec['id'], rec.get('sample', 0))
        out = stored.get(key)
        if out is None:
            out, reencoded = tok.encode(rec['text'], add_special_tokens=False), reencoded + 1
        elif tok.decode(out) != rec['text']:
            mismatch += 1
        row = rows[rec['id']]
        for mode in arms:
            for act in replay_answer(out, row, box[rec['id']], tok, ids.lines, ids.think_close, mode, spell=spell,
                                     counts=reader if mode == 'steer' else None):
                act.update(id=rec['id'], sample=rec.get('sample', 0), right=bool(rec.get('right')), finish=rec.get('finish'))
                arms[mode].append(act)
                if act['first'] or mode == 'steer':
                    th = tok.decode(out).split('</think>')[0].split('\n')
                    dump.append(dict(mode=mode, **{k: v for k, v in act.items() if not k.startswith('_')},
                                     stated=act['_stated'], context=th[max(0, act['line'] - CONTEXT):act['line'] + 1]))
        if n % 40 == 39:
            print(f'replayed {n + 1}/{len(recs)}', flush=True)

    def side(acts):
        out = {}
        for end in ('right', 'wrong'):
            sel = [x for x in acts if x['right'] == (end == 'right')]
            out[f'ended_{end}'] = dict(
                **tally((x['id'], x['sample']) for x in sel),
                values_right=tally((x['id'], x['sample']) for x in sel if x['value_right']),
                values_wrong=tally((x['id'], x['sample']) for x in sel if not x['value_right']),
                steer_not_ok=sum(1 for x in sel if x['steer_ok'] is False),
                stated_right=sum(1 for x in sel if x['stated_right']))
        return out

    report = {}
    for mode, acts in arms.items():
        first = [x for x in acts if x['first']]
        r = dict(first_act={k: side([x for x in first if x['kind'] == k]) for k in ('close', 'step back')},
                 forms=dict(Counter(f"{x['kind']}: {x['form']}" for x in first)),
                 acts_on_right_answers=[dict(id=x['id'], sample=x['sample'], kind=x['kind'], line=x['line'], at=x['at'],
                                             form=x['form']) for x in first if x['right']])
        if mode == 'steer':
            past = [x for x in acts if not x['first']]
            r['past_the_act'] = dict(step_backs=len(past), **tally((x['id'], x['sample']) for x in past),
                                     values_wrong=sum(1 for x in past if not x['value_right']))
        report['a_code_check' if mode == 'check' else 'b_code_steer'] = r

    # V2 / V3's slots (ruling 13): where the planner would ask the slot reader, and what the stored line became
    from tools.igc.token_trie import vocab_pieces
    triggers = CC.slot_triggers(vocab_pieces(tok))
    slots = []
    for rec in recs:
        key = (rec['id'], rec.get('sample', 0))
        out = stored.get(key) or tok.encode(rec['text'], add_special_tokens=False)
        for s in slots_of(out, rows[rec['id']], box[rec['id']], tok, ids.lines, ids.think_close, triggers):
            s.update(id=rec['id'], sample=rec.get('sample', 0), right=bool(rec.get('right')))
            slots.append(s)
            dump.append(dict(mode='slot', **{k: v for k, v in s.items() if not k.startswith('_')}, context=[s['_line']]))
    report['v2_slots'] = slot_summary(slots)

    c = {i: answer_now(rows[i], box[i]) for i in rows}
    wrong_q = {r['id'] for r in recs if not r.get('right')}
    report['c_code_answer'] = dict(
        questions=len(c), allowed=sum(v['allowed'] for v in c.values()),
        declined=dict(Counter(v['why'] for v in c.values() if not v['allowed'])),
        written_rule_right=sum(v['rule_right'] for v in c.values()),
        written_rule_wrong=sum(v['allowed'] and not v['rule_right'] for v in c.values()),
        on_questions_with_a_miss=dict(questions=len(wrong_q), allowed=sum(c[i]['allowed'] for i in wrong_q),
                                      rule_right=sum(c[i]['rule_right'] for i in wrong_q)),
        wrong_written_ids=sorted(i for i, v in c.items() if v['allowed'] and not v['rule_right']))

    result = dict(
        plan='docs/plans/2026-12-02-modules-master-plan.md PY4 (the replay gate)',
        build=a.build, script='scripts/pc/py4_replay.py', records=[str(d) for d in a.arm_dirs],
        answers=len(recs), questions=len({r['id'] for r in recs}),
        token_ids=dict(stored=len(recs) - reencoded, reencoded=reencoded, decode_differs_from_text=mismatch),
        box=dict(status=dict(status), vs_gold=dict(vs_gold), differs_ids=differs, strict_type_differs_ids=strict_differs),
        reader_counts_b=dict(sorted((k, v) for k, v in reader.items() if not k.startswith('box: '))),
        **report)
    a.out.write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')
    a.dump.write_text('\n'.join(json.dumps(x, ensure_ascii=False) for x in dump) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('a_code_check', 'b_code_steer')}, indent=1))
    return result


if __name__ == '__main__':
    main()
