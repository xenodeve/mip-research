"""SE3's oracle fact file: for each question of the fork bank, one sentence of DK1's store that holds a gold alias (modules master plan
SE3, arm (a); SE5's forms read around it). CPU only, no model; tune side only. Written apart from the mechanism's code: this script
imports nothing of tools/igc/search_steer.py (the oracle is not the code under test; the retrieval it feeds is).

For every distinct question of the bank (WORK/search/se3-fork-bank-out64.jsonl), and each of its gold aliases: DK1's BM25 on the
question (tools/dk1/store.Store.bm25, Tantivy's scorer as built), with the alias's every token a filter of the query (a Must clause of
score 0, so the score is the question's BM25 alone and every hit holds the alias's tokens), then the exact check: the alias, normalised
(suite_score.normalize_answer, SQuAD's), stands in the sentence, normalised, as a whole-token run. Headings are skipped. The sentences
that name their article's subject (DK1's names_subject) are looked at first, then any sentence; of all the aliases' passing hits the
best (score descending, atom id) is the oracle's sentence.

FIXED BEFORE ANY GOLD IS READ (each with its source):
  FETCH   50 hits a query and alias: the alias is in the query as a filter, so the exact check drops only a hit whose alias tokens
          are not one run in that order; 50 is 10x DK1's k for a short reply (search_steer.DK1_FETCH, 5), a bound on the document
          reads per query (each hit is one read), not a fitted number. A question whose 50 hits all fail is counted as a miss.

Resume (AGENTS.md, a long job is resumable): the store is being built (C:/Users/xenod/mip-work/wiki/dk1-store); the script reads the
files already finished (Store reads `atoms/*.parquet` only; the index holds the committed files only) and may be run again as the
build goes on. Every entry records the number of finished files it was read on and is read again when the store has more, found or
not (the best sentence of a third of the dump is not the best of the whole); once the build is finished (`build.json` in the store)
an entry read on the whole store is FROZEN, so a later run keeps it. Pairing needs only that the five arms of one fork run read one
file: fork_probe writes the file's sha256 into each arm's `arm.json`.

    python -I scripts/pc/se3_oracle_facts.py [--bank WORK/search/se3-fork-bank-out64.jsonl] [--store WORK/wiki/dk1-store]
           [--out WORK/search/se3-oracle-facts.jsonl] [--counts results/modules-1201/se3-oracle-facts.json]

The fact file ({id, fact, atom_id, source_url, char_span, score, subject_only, files_done}, one line a question; a miss has
fact null) is written outside the repository: it holds sentences that state the gold. results/ gets ids and counts only.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc.suite_score import normalize_answer  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
FETCH = 50


def holds(sentence, alias):
    """The alias, normalised, is a whole-token run of the sentence, normalised."""
    a = normalize_answer(alias or '')
    return bool(a) and f' {a} ' in f' {normalize_answer(sentence or "")} '


def questions(bank):
    """{id: dict(id, set, side, question, answer)} of the bank's distinct questions; the check side is refused."""
    out = {}
    for line in Path(bank).read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        x = json.loads(line)
        if x.get('side') != 'tune':
            raise SystemExit(f"{x.get('id')}: the bank is read on the tune side only")
        out.setdefault(x['id'], dict(id=x['id'], set=x.get('set'), side=x['side'], question=x['question'], answer=list(x['answer'])))
    return out


def find(store, question, aliases):
    """The oracle's sentence for one question: dict(atom_id, text, source_url, char_span, score, subject_only), or None."""
    import pyarrow.dataset as ds
    for subject_only in (True, False):
        hits = {}
        for alias in aliases:
            if not normalize_answer(alias or ''):
                continue
            for aid, score in store.bm25(question, FETCH, subject_only=subject_only, require=alias):
                hits.setdefault(aid, (score, []))[1].append(alias)
        if not hits:
            continue
        tab = store.atoms.to_table(columns=['atom_id', 'text', 'source_url', 'char_span', 'is_heading'],
                                   filter=ds.field('atom_id').isin(sorted(hits)))
        rows = {r['atom_id']: r for r in tab.to_pylist()}
        ok = [(-hits[a][0], a) for a, r in rows.items()
              if not r['is_heading'] and any(holds(r['text'], al) for al in hits[a][1])]
        if ok:
            _, a = min(ok)
            r = rows[a]
            return dict(atom_id=a, text=r['text'], source_url=r['source_url'],
                        char_span=list(r['char_span']) if r['char_span'] is not None else None, score=hits[a][0],
                        subject_only=subject_only)
    return None


def build(bank, store_dir, out, counts=None):
    from tools.dk1.store import Store
    out = Path(out)
    if ROOT == out.resolve() or ROOT in out.resolve().parents:
        raise SystemExit('the fact file holds sentences that state the gold: it is written outside the repository')
    qs = questions(bank)
    store = Store(store_dir)
    files = len(store.files_done)
    complete = (Path(store_dir) / 'build.json').exists()
    have = {}
    if out.exists():
        for line in out.read_text(encoding='utf-8').splitlines():
            if line.strip():
                x = json.loads(line)
                have[x['id']] = x
    tried = 0
    for qid, q in sorted(qs.items()):
        old = have.get(qid)
        if old is not None and old.get('files_done', 0) >= files:
            continue   # read on as many finished files as there are now (on the finished store: frozen)
        tried += 1
        got = find(store, q['question'], q['answer'])
        have[qid] = (dict(id=qid, fact=got['text'], atom_id=got['atom_id'], source_url=got['source_url'], char_span=got['char_span'],
                          score=got['score'], subject_only=got['subject_only'], files_done=files) if got else
                     dict(id=qid, fact=None, files_done=files))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + '.tmp')
    tmp.write_text(''.join(json.dumps(have[k], ensure_ascii=False) + '\n' for k in sorted(have) if k in qs), encoding='utf-8')
    tmp.replace(out)
    by = Counter()
    for qid, q in qs.items():
        x = have[qid]
        by[f"{q['set']}|{'found' if x.get('fact') else 'missed'}"] += 1
        if x.get('fact'):
            by[f"{q['set']}|found, a sentence that names its subject"] += bool(x.get('subject_only'))
    res = dict(label='DK1 store (20231101.en, the files finished when read), BM25 on the question with the gold alias as a filter; '
                     'the fork bank of SE3 (first pass F, tune side only)',
               store_files_done=files, store_complete=complete, frozen=complete, questions=len(qs), tried_this_run=tried,
               found=sum(1 for q in qs if have[q].get('fact')), by_set=dict(sorted(by.items())),
               found_ids=sorted(q for q in qs if have[q].get('fact')), missed_ids=sorted(q for q in qs if not have[q].get('fact')),
               fetch=FETCH, file='outside the repository (WORK/search), with the sentences')
    if counts:
        Path(counts).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8')
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--bank', default=str(WORK / 'search' / 'se3-fork-bank-out64.jsonl'))
    ap.add_argument('--store', default=str(WORK / 'wiki' / 'dk1-store'))
    ap.add_argument('--out', default=str(WORK / 'search' / 'se3-oracle-facts.jsonl'))
    ap.add_argument('--counts', default=str(ROOT / 'results' / 'modules-1201' / 'se3-oracle-facts.json'))
    a = ap.parse_args(argv)
    res = build(a.bank, a.store, a.out, a.counts)
    print(json.dumps({k: v for k, v in res.items() if not k.endswith('_ids')}, indent=1))


if __name__ == '__main__':
    main()
