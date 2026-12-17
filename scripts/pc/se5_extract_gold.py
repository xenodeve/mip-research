"""SE5, before any answer: does each form's extract hold a gold alias (CPU, no model, no engine).

For every fork each form would steer (se5-eligible.json: the bank's forks less the form's `left_out_keys`), the extract the fork
arm steers (search_steer.make_retriever('oracle', form) then retriever.extract, the same call fork_probe.search_fact makes; its
`line` is the steered value, fork_probe.py build_search_rollout) is checked against the bank row's gold aliases with
se3_fork_read's own rule: an alias as a whole-token run (exact), present only inside a token (no exact check), absent (wrong).
Also: whether the extract holds the oracle fact line itself (the sentence SE3 steered), and whether it holds a whole-token run of
any alias of another fork's question in the bank is not attempted (no competing-value check exists; ruling 17's mechanical check by
subject id and property is not built: DK1 holds sentences only).

Printed: counts and ids only. No extract, fact, question or alias is printed.

    python scripts/pc/se5_extract_gold.py [--out results/modules-1205/se5-extract-gold.json]
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))

W = Path('C:/Users/xenod/mip-work')
BANK = W / 'search/se3-bank-se2-own.jsonl'
ORACLE = W / 'search/se3-oracle-facts.jsonl'
STORE = W / 'wiki/dk1-store'
DUMP = W / 'wiki/dump/20231101.en'
ELIGIBLE = ROOT / 'results/modules-1205/se5-eligible.json'
FACT_RUN = W / 'search/se3-fork-se2-own/fact'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(ROOT / 'results/modules-1205/se5-extract-gold.json'))
    a = ap.parse_args(argv)
    from tools.igc import search_steer as SS
    from se3_fork_read import inside, one_line, whole

    rows = [json.loads(ln) for ln in BANK.read_text(encoding='utf-8').splitlines() if ln.strip()]
    rows = [r for r in rows if r.get('fork_kind') == 'search']
    oracle = {}
    for ln in ORACLE.read_text(encoding='utf-8').splitlines():
        if ln.strip():
            o = json.loads(ln)
            oracle[str(o['id'])] = o
    el = json.loads(ELIGIBLE.read_text(encoding='utf-8'))
    recs = json.loads((FACT_RUN / 'records.json').read_text(encoding='utf-8'))
    wrong_fork = Counter(x['orig_key'] for x in recs if not x.get('right'))
    out = dict(plan='docs/plans/2026-12-02-modules-master-plan.md SE5: the extract each form steers, against the gold (CPU)',
               rule='scripts/pc/se3_fork_read.py whole() / inside() on suite_score.normalize_answer; gold = the bank row `answer`',
               eligible=str(ELIGIBLE.relative_to(ROOT)).replace('\\', '/'), forms={})
    for form, f in el['forms'].items():
        left = set(f['left_out_keys'])
        ret = SS.make_retriever('oracle', store=str(STORE), oracle=str(ORACLE), form=form, dump=str(DUMP))
        c, not_exact = Counter(), []
        for r in rows:
            k = f"{r['id']}#{r['sample']}"
            if k in left:
                continue
            atom, line = ret.extract(ret.retrieve(r['id'], r.get('question') or ''), r.get('question') or '')
            if atom is None:
                c['extract_none'] += 1
                not_exact.append(dict(fork=k, kind='none'))
                continue
            gold = r['answer']
            exact = any(whole(line, al) for al in gold)
            part = not exact and any(inside(line, al) for al in gold)
            kind = 'exact' if exact else 'no_exact_check' if part else 'wrong'
            o = oracle.get(str(r['id']))
            has_line = bool(o) and one_line(o['fact']) in one_line(line)
            c['forks'] += 1
            c[kind] += 1
            c['holds_oracle_line'] += has_line
            c['equals_oracle_line'] += bool(o) and one_line(o['fact']) == one_line(line)
            if k in wrong_fork:
                c['fact_line_wrong_forks'] += 1
                c[f'fact_line_wrong_forks_{kind}'] += 1
            if kind != 'exact':
                not_exact.append(dict(fork=k, set=r['set'], kind=kind, holds_oracle_line=has_line, fact_line_wrong=k in wrong_fork))
        ret.close()
        out['forms'][form] = dict(counts=dict(c), not_exact=sorted(not_exact, key=lambda x: x['fork']),
                                  q_not_exact=len({x['fork'].split('#')[0] for x in not_exact}))
        print(form, dict(c), 'q not exact', out['forms'][form]['q_not_exact'], flush=True)
    Path(a.out).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('wrote', a.out)


if __name__ == '__main__':
    main()
