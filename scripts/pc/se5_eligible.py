"""SE5's eligible forks per form (modules master plan SE5, Next up item 4; CPU, no model run, no engine).

For each of SE5's forms (`fact_line`, `passage`, `subject_relation`) on SE3's tune-side own-article fork bank, which forks the fact arm
would steer: fork_probe's own selection (tools/igc/fork_probe.search_fact: the retriever's extract, the voice filter, the channel's
spelling check), with the retriever made as fork_probe makes it (search_steer.make_retriever, the oracle with the form's context).
Nothing is reimplemented here: the loop is run_search_forks' selection loop without the rollouts.

Room: the 2026-12-03 own-tier fork run's `fact` arm records (`id`, `sample`/`orig_key`, `right` read, nothing else), so the q with a
fact_line answer wrong by rule can be crossed with each form's eligible forks.

Prints counts and ids only: never an extract, a fact, a question or a gold. Writes the counts to --out (default
results/modules-1205/se5-eligible.json).

  python scripts/pc/se5_eligible.py [--out FILE]
"""
import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

W = Path('C:/Users/xenod/mip-work')
BANK = W / 'search/se3-bank-se2-own.jsonl'
ORACLE = W / 'search/se3-oracle-facts.jsonl'
STORE = W / 'wiki/dk1-store'
DUMP = W / 'wiki/dump/20231101.en'
MODEL = W / 'q4b-hf'
FACT_RUN = W / 'search/se3-fork-se2-own/fact'   # the 2026-12-03 own-tier fork run, frozen run-3fb6734 (its `right` only)
FORMS = ('fact_line', 'passage', 'subject_relation')


def identity(folder):
    """The folder's files (relative name and size, no content read): their count and a sha256 of the sorted list, so a copy elsewhere
    (LANTA) can be checked to be the same store and dump the counts were made on."""
    files = sorted((str(p.relative_to(folder)).replace('\\', '/'), p.stat().st_size) for p in Path(folder).rglob('*') if p.is_file())
    return dict(files=len(files), bytes=sum(s for _, s in files),
                list_sha256=hashlib.sha256(json.dumps(files).encode('utf-8')).hexdigest())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(ROOT / 'results/modules-1205/se5-eligible.json'))
    a = ap.parse_args(argv)
    from transformers import AutoTokenizer, GenerationConfig
    from tools.igc import fork_probe, tir4b
    from tools.igc import search_steer as SS
    from tools.igc.token_trie import ValueDag, vocab_pieces

    rows = [json.loads(ln) for ln in BANK.read_text(encoding='utf-8').splitlines() if ln.strip()]
    rows = [r for r in rows if r.get('fork_kind') == 'search']
    assert all(r.get('side') == 'tune' and r.get('oracle_tier') == 'own article' for r in rows), 'tune side, own tier only'
    tok = AutoTokenizer.from_pretrained(str(MODEL))
    tir4b.Ids(tok, tir4b.eos_ids(str(MODEL), tok, GenerationConfig))
    for r in rows:   # as run_search_forks: the prompt rendered here must be the bank's
        if fork_probe.search_prompt(tok, r) != list(r['prompt_ids']):
            raise SystemExit(f"{r['id']}#{r['sample']}: the prompt rendered here is not the bank's")
    pieces = vocab_pieces(tok)
    spell = lambda t: ValueDag.build(t, pieces) is not None  # noqa: E731

    # room: fact_line's answers of 2026-12-03, by fork (id#bank sample) and by q; `right` by rule only
    recs = json.loads((FACT_RUN / 'records.json').read_text(encoding='utf-8'))
    wrong_fork, wrong_q = Counter(), set()
    for x in recs:
        if not x.get('right'):
            wrong_fork[x['orig_key']] += 1   # the bank's id#sample (fork_probe.search_record)
            wrong_q.add(x['id'])
    set_of = {r['id']: r['set'] for r in rows}

    out = dict(plan='docs/plans/2026-12-02-modules-master-plan.md SE5, Next up item 4: eligible forks per form (CPU)',
               bank=str(BANK), bank_sha256=hashlib.sha256(BANK.read_bytes()).hexdigest(),
               oracle=str(ORACLE), oracle_sha256=hashlib.sha256(ORACLE.read_bytes()).hexdigest(),
               store=str(STORE), dump=str(DUMP), store_files=identity(STORE), dump_files=identity(DUMP),
               fact_line_anchor='fact_line must reproduce the 2026-12-03 run\'s eligible.json (55 of 55, the same oracle sha256)',
               selection='tools/igc/fork_probe.search_fact (run_search_forks\' loop), '
               'retriever search_steer.make_retriever(oracle, form)',
               room=dict(source=str(FACT_RUN / 'records.json') + ' (fields id, orig_key, right)',
                         fact_line_wrong_q=len(wrong_q), fact_line_wrong_forks=len(wrong_fork),
                         fact_line_wrong_answers=sum(wrong_fork.values())),
               forms={})
    for form in FORMS:
        ret = SS.make_retriever('oracle', store=str(STORE), oracle=str(ORACLE), form=form, dump=str(DUMP))
        keep, left, ntok = [], {}, []
        for r in rows:
            atom, line, why = fork_probe.search_fact(r, ret, spell)
            key = f"{r['id']}#{r['sample']}"
            if why is not None:
                left[key] = why
                continue
            keep.append(r)
            ntok.append(len(tok.encode(line, add_special_tokens=False)))
        ids = sorted({r['id'] for r in keep})
        by_set = {s: dict(forks=sum(r['set'] == s for r in keep), q=len({r['id'] for r in keep if r['set'] == s}))
                  for s in sorted(set(set_of.values()))}
        wq = sorted(set(ids) & wrong_q)
        out['forms'][form] = dict(
            forks=len(keep), q=len(ids), by_set=by_set,
            left_out=len(left), left_out_by=dict(Counter(left.values())), left_out_keys=sorted(left),
            fact_line_wrong_q_eligible=len(wq),
            fact_line_wrong_q_eligible_by_set={s: sum(set_of[i] == s for i in wq) for s in sorted(set(set_of.values()))},
            fact_line_wrong_forks_eligible=sum(f"{r['id']}#{r['sample']}" in wrong_fork for r in keep),
            fact_line_wrong_answers_eligible=sum(wrong_fork[f"{r['id']}#{r['sample']}"] for r in keep),
            extract_tokens=dict(median=statistics.median(ntok) if ntok else None, max=max(ntok) if ntok else None,
                                total=sum(ntok)),
            eligible_ids=ids)
        ret.close()
        f = out['forms'][form]
        print(form, 'forks', f['forks'], 'q', f['q'], 'by_set', f['by_set'], 'left_out_by', f['left_out_by'],
              'wrong q eligible', f['fact_line_wrong_q_eligible'], f['fact_line_wrong_q_eligible_by_set'],
              'extract tokens median/max', f['extract_tokens']['median'], f['extract_tokens']['max'], flush=True)
    print('room', out['room'])
    Path(a.out).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('wrote', a.out)


if __name__ == '__main__':
    main()
