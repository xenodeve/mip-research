"""py4_fork_bank.py: PY4's fork bank (modules master plan PY4: "a fork test at the act"), from a control arm's stored answers. CPU only;
no model, no engine; the programs run only inside the AppContainer box (through py4_replay.load_box, the same cache).

Each stored answer's token ids are pushed through code_check's own CodeCheck exactly as scripts/pc/py4_replay.py does (its
replay_answer, no reader of its own). The FIRST act of each answer, per arm, is a fork: (a) --code-check, a close or a step back;
(b) --code-steer, a step back. The fork's prefix is the answer's tokens up to and including the token where the finding was made
(`at`), so the live driver (tools/igc/tir4b.Rollout.take_stream_action) makes the cut itself; the act is kept as the finding gave
it (kind, back, steer, info) for tools/igc/fork_probe.py's kind `code` to apply once, through the live code. Only the first act:
(b)'s later acts (past the act) are not exercised by a fork (the SE3 precedent: no detector runs on a fork).

    python scripts/pc/py4_fork_bank.py --arm-dirs DIR... --rows ROWS... --box-cache FILE --bank OUT.jsonl --out results/...json

The bank (outside the repository: it holds the question, the gold, the box record and the model's line) has one JSON line a fork:
id, sample, suite, question, answer, prompt_ids, prefix_ids, mode ('check' | 'steer'), act {kind, at, back, steer, info}, box (the
record), orig_right, orig_finish, form, line, stated_right, value_right, fork_kind 'code'. The result json (results/) gets ids and
counts only."""
import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
from scripts.pc import py4_replay as R  # noqa: E402

MODES = ('check', 'steer')
SLOT = 'slot'   # PY4 (b) V2 (ruling 13) and the safety group: the answer cut at the first output slot whose stored line states a value


def slot_fork(answer, row, record, tok, lines, think_close, triggers):
    """The `slot` fork of one stored answer, or None: the prefix ends at the token that opens the first output slot of the question's
    call (py4_replay.slots_of: code_check's own slot reader) whose stored line goes on to state a value (`then` equal or differs, read
    by `stated`). On an answer that ended right it is the safety group: a right answer cut just before a stated output."""
    for s in R.slots_of(answer['out_ids'], row, record, tok, lines, think_close, triggers):
        if s['then'] not in ('equal', 'differs'):
            continue
        return dict(id=row['id'], sample=answer['sample'], suite=row.get('suite'), question=row['question'], answer=row['answer'],
                    prompt_ids=list(answer['prompt_ids']), prefix_ids=list(answer['out_ids'][:s['at'] + 1]), mode=SLOT, act=None,
                    sep=s['sep'], form=s['form'], slot_then=s['then'], box=record, orig_right=bool(answer.get('right')),
                    orig_finish=answer.get('finish'), line=s['line'], fork_kind='code')
    return None


def forks_of(answer, row, record, tok, lines, think_close, spell=None, triggers=None):
    """The fork rows of one stored answer (`answer`: id, sample, prompt_ids, out_ids, right, finish): the first act per mode, and with
    `triggers` (code_check.slot_triggers) the slot fork."""
    out = []
    if triggers is not None:
        f = slot_fork(answer, row, record, tok, lines, think_close, triggers)
        if f is not None:
            out.append(f)
    for mode in MODES:
        acts = [a for a in R.replay_answer(answer['out_ids'], row, record, tok, lines, think_close, mode, spell=spell) if a['first']]
        if not acts:
            continue
        a = acts[0]
        out.append(dict(
            id=row['id'], sample=answer['sample'], suite=row.get('suite'), question=row['question'], answer=row['answer'],
            prompt_ids=list(answer['prompt_ids']), prefix_ids=list(answer['out_ids'][:a['at'] + 1]), mode=mode,
            act=dict(kind=a['kind'], at=a['at'], back=a['_back'], steer=list(a['_steer']) if a['_steer'] is not None else None,
                     info=a['_info']),
            box=record, orig_right=bool(answer.get('right')), orig_finish=answer.get('finish'), form=a['form'], line=a['line'],
            stated_right=a['stated_right'], value_right=a['value_right'], fork_kind='code'))
    return out


def summary(forks):
    """Ids and counts only."""
    out = {}
    for mode in MODES:
        sel = [f for f in forks if f['mode'] == mode]
        out[mode] = dict(
            forks=len(sel), questions=len({f['id'] for f in sel}),
            by_kind_and_end={f'{k}, ended {e}': n for (k, e), n in sorted(Counter(
                (f['act']['kind'], 'right' if f['orig_right'] else 'wrong') for f in sel).items())},
            ids=sorted(f"{f['id']}#{f['sample']}" for f in sel))
    sel = [f for f in forks if f['mode'] == SLOT]
    if sel:
        out[SLOT] = dict(
            forks=len(sel), questions=len({f['id'] for f in sel}),
            by_then_and_end={f'{t}, ended {e}': n for (t, e), n in sorted(Counter(
                (f['slot_then'], 'right' if f['orig_right'] else 'wrong') for f in sel).items())},
            ids=sorted(f"{f['id']}#{f['sample']}" for f in sel))
        safe = [f for f in sel if f['orig_right']]
        out['safety'] = dict(
            what='right answers cut just before a stated output (the first output slot whose stored line states a value)',
            forks=len(safe), questions=len({f['id'] for f in safe}), ids=sorted(f"{f['id']}#{f['sample']}" for f in safe))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--arm-dirs', nargs='+', required=True, help='control arm folders (records.json, ids.jsonl)')
    ap.add_argument('--rows', nargs='+', required=True)
    ap.add_argument('--box-cache', required=True, type=Path)
    ap.add_argument('--bank', required=True, type=Path, help='the fork bank (outside the repository)')
    ap.add_argument('--out', required=True, type=Path, help='ids and counts')
    ap.add_argument('--build', default='')
    a = ap.parse_args(argv)

    from transformers import AutoTokenizer
    from tools.igc.tir4b import Ids
    from tools.igc.token_trie import ValueDag, vocab_pieces
    tok = AutoTokenizer.from_pretrained(os.environ['MIP_TOK'])
    ids = Ids(tok, [tok.eos_token_id])
    pieces = vocab_pieces(tok)
    from tools.igc.code_check import slot_triggers
    triggers = slot_triggers(pieces)

    def spell(t):
        return ValueDag.build(t, pieces) is not None

    rows = {}
    for p in a.rows:
        for line in open(p, encoding='utf-8'):
            if line.strip():
                r = json.loads(line)
                rows[r['id']] = r
    box = R.load_box(list(rows.values()), a.box_cache)
    forks = []
    for d in a.arm_dirs:
        recs = {(x['id'], x.get('sample', 0)): x for x in json.load(open(Path(d) / 'records.json', encoding='utf-8'))}
        for line in open(Path(d) / 'ids.jsonl', encoding='utf-8'):
            j = json.loads(line)
            rec = recs[(j['id'], j.get('sample', 0))]
            if tok.decode(j['out_ids']) != rec['text']:
                raise SystemExit(f"{j['id']}#{j.get('sample', 0)}: the stored ids do not decode to the record's text")
            ans = dict(j, sample=j.get('sample', 0), right=rec.get('right'), finish=rec.get('finish'))
            forks += forks_of(ans, rows[j['id']], box[j['id']], tok, ids.lines, ids.think_close, spell=spell, triggers=triggers)
    a.bank.write_text(''.join(json.dumps(f, ensure_ascii=False) + '\n' for f in forks), encoding='utf-8')
    result = dict(plan='docs/plans/2026-12-02-modules-master-plan.md PY4 (a fork test at the act)', build=a.build,
                  script='scripts/pc/py4_fork_bank.py', records=[str(d) for d in a.arm_dirs], **summary(forks))
    a.out.write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({m: {k: v for k, v in result[m].items() if k != 'ids'} for m in MODES + (SLOT, 'safety') if m in result}, indent=1))
    return result


if __name__ == '__main__':
    main()
