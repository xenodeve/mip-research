"""SE3 / DK2: what the live retriever with the article and sentence selected (`--search-steer dk1-select`, tools/dk1/select.py, THE
RULE `one-article+relation-3`; select.RULE) would steer, against the live `dk1` retriever, per question. CPU only, no model, no server.

THE SPLIT (WORK/search/se3-select-split.json, fixed 2026-12-03 before any row text, gold or atom was read): the 159 tune-side
questions of the Search first pass; dev when sha256("se3-select-1203:" + row id)[0] is 0-7, else held_out. The rule was diagnosed
and built on dev (scripts/pc/se3_select_diagnose.py). The held-out half is replayed ONCE, on a committed tree: `--half held_out`
refuses when the code files differ from HEAD or the result file already holds a held-out section; its HEAD sha is recorded.

Per question (retrieval reads the question alone, so the unit is the question; the SE3 fork bank's questions and its own-article
tier are reported as subsets by id): fork_probe.search_fact (retrieve, extract fact_line, the rule of voice and markup, the channel's
spelling check over the run tokenizer's pieces), then se3_fork_read.whole (gold) / inside (no_exact) / else wrong; declined with its
reason. THE GATE: zero wrong AND zero no_exact atoms (an atom that is not the gold as a whole-token run stops Search; abstaining is
allowed). Printed and written: ids, counts, booleans only.

    python -I scripts/pc/se3_select_replay.py --half dev
    python -I scripts/pc/se3_select_replay.py --half held_out     # once, after the commit
"""
import os

os.environ['CUDA_VISIBLE_DEVICES'] = ''
if os.environ.get('MIP_EXPR_DEVICE') == 'cuda':
    os.environ.pop('MIP_EXPR_DEVICE')

import argparse  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc.se3_select_diagnose import classify, load_half  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
KINDS = ('gold', 'no_exact', 'wrong', 'declined')
CODE = ('tools/dk1/select.py', 'tools/igc/search_steer.py', 'tools/dk1/question_key.py', 'tools/dk1/store.py',
        'tools/igc/fork_probe.py', 'scripts/pc/se3_select_replay.py', 'scripts/pc/se3_select_diagnose.py')


def ids_of(path):
    return {json.loads(line)['id'] for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--half', choices=('dev', 'held_out'), required=True)
    ap.add_argument('--split', default=str(WORK / 'search/se3-select-split.json'))
    ap.add_argument('--rows', default=str(WORK / 'sets-rows/search/first-pass.jsonl'))
    ap.add_argument('--store', default=str(WORK / 'wiki/dk1-store'))
    ap.add_argument('--model', default=str(WORK / 'q4b-hf'))
    ap.add_argument('--bank', default=str(WORK / 'search/se3-fork-bank-se2-f00-07-out64.jsonl'))
    ap.add_argument('--own', default=str(WORK / 'search/se3-bank-se2-own.jsonl'))
    ap.add_argument('--retrievers', default='dk1-select,dk1', help="'dk1-select' alone skips the live dk1 baseline (its cost: BM25 "
                    "over the whole store, ties widened up to the store's TIE_CAP)")
    ap.add_argument('--out', default=str(ROOT / 'results/modules-1201/se3-retriever-select-replay.json'))
    a = ap.parse_args()
    out_path = Path(a.out)
    res = json.loads(out_path.read_text(encoding='utf-8')) if out_path.exists() else {}
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if a.half == 'held_out':
        if 'held_out' in res or (res.get('held_out_status') or {}).get('run'):
            raise SystemExit('the held-out half is replayed once: the result file already holds it')
        dirty = subprocess.run(['git', 'status', '--porcelain', '--', *CODE], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if dirty:
            raise SystemExit('the held-out half runs on committed code only: ' + ' '.join(CODE))
    began = time.monotonic()
    rows = load_half(a.split, a.rows, a.half)
    bank, own = ids_of(a.bank), ids_of(a.own)

    from transformers import AutoTokenizer
    from tools.igc import fork_probe, search_steer as SS
    from tools.dk1 import select as SEL
    from tools.igc.token_trie import ValueDag, vocab_pieces
    tok = AutoTokenizer.from_pretrained(a.model)
    pieces = vocab_pieces(tok)
    spell = lambda t: ValueDag.build(t, pieces) is not None  # noqa: E731
    rets = {n: SS.make_retriever(n, store=a.store) for n in a.retrievers.split(',')}
    recs, errors = [], []
    side_file = WORK / f'search/se3-select-replay.{a.half}.jsonl'
    done = {}
    if side_file.exists():   # resumable: a stopped run starts again where it stopped
        for line in side_file.read_text(encoding='utf-8').splitlines():
            if line.strip():
                y = json.loads(line)
                done[y['id']] = y
    pf = open(side_file, 'a', encoding='utf-8')
    for i, x in enumerate(rows):
        if x['id'] in done and done[x['id']].get('rule') == SEL.RULE and all(n in done[x['id']] for n in rets):
            recs.append(done[x['id']])
            continue
        rec = dict(rule=SEL.RULE, id=x['id'], set=x['set'], bank=x['id'] in bank, own_tier=x['id'] in own)
        for name, ret in rets.items():
            try:
                atom, line, why = fork_probe.search_fact(x, ret, spell)
            except Exception as e:   # the type only
                errors.append(dict(id=x['id'], retriever=name, error=type(e).__name__))
                rec[name] = dict(kind='error')
                continue
            if atom is None:
                if why == 'nothing retrieved' and name == 'dk1-select':
                    why = ret.last_why or why
                rec[name] = dict(kind='declined', why=why)
            else:
                rec[name] = dict(kind=classify(line, list(x['answer'])), atom_id=atom.atom_id)
        recs.append(rec)
        pf.write(json.dumps(rec) + '\n')
        pf.flush()
        print(f'{i + 1}/{len(rows)} {round(time.monotonic() - began)} s', flush=True)
    pf.close()

    def counts(sel, name):
        c = {k: dict(questions=sum(1 for r in sel if r[name]['kind'] == k)) for k in KINDS}
        c['declined_by'] = dict(Counter(r[name]['why'] for r in sel if r[name]['kind'] == 'declined'))
        return c

    def block(sel):
        return dict(questions=len(sel), by_set=dict(Counter(r['set'] for r in sel)),
                    **{name: counts(sel, name) for name in rets if all(name in r for r in sel)})

    sec = dict(
        code_head=head + (' (dev: diagnosed and built on this half; the tree may hold uncommitted work)' if a.half == 'dev' else
                          ' (committed; code files clean at the run)'),
        rule=SEL.RULE, all=block(recs), fork_bank_questions=block([r for r in recs if r['bank']]),
        own_article_tier_questions=block([r for r in recs if r['own_tier']]),
        gate=dict(rule='zero wrong and zero no_exact atoms of dk1-select (abstaining allowed); vacuous when nothing is steered',
                  vacuous=not any(r['dk1-select']['kind'] in ('gold', 'wrong', 'no_exact') for r in recs),
                  wrong=sum(1 for r in recs if r['dk1-select']['kind'] == 'wrong'),
                  no_exact=sum(1 for r in recs if r['dk1-select']['kind'] == 'no_exact'),
                  passed=(not any(r['dk1-select']['kind'] in ('wrong', 'no_exact') for r in recs)
                          and any(r['dk1-select']['kind'] == 'gold' for r in recs))),
        retrievers=sorted(rets), ids={k: sorted(r['id'] for r in recs if r['dk1-select']['kind'] == k) for k in ('gold', 'no_exact', 'wrong')},
        errors=errors, seconds=round(time.monotonic() - began, 1))
    res[a.half] = sec
    out_path.write_text(json.dumps(res, indent=1, ensure_ascii=True) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in sec.items() if k != 'ids'}, indent=1))


if __name__ == '__main__':
    main()
