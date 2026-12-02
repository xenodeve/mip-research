"""DK1 measurement: is a gold alias in the top k atoms, for each Search row, per retrieval arm. CPU, no model.

FIXED BEFORE ANY GOLD IS COMPARED (each with its source):
  KS        1, 5, 20, 100. 20 and 100 are the top-k cut-offs of retrieval accuracy in open-domain QA (DPR, Karpukhin et al. 2020,
            and the papers after it); 1 is SE5's one-fact form (one atom as the tool's reply); 5 is a short reply of a few
            sentences, the size a tool's reply in the thinking can take without crowding it (the RFC's own K <= 3 shards is a
            proposed value, not used here).
  query     the row's question as it stands, nothing added (plan DK1: "the query built from the question's own words").
  subject   for the key arms only, PopQA's own `subj` column joined by id (the set gives it; SimpleQA gives none, so its rows are
            counted as `no_subject` there). A key arm is a labelled arm of its own, never pooled with BM25 on the question.
  arms      bm25_question (every atom); bm25_question_names_subject (the atoms flagged names_subject: the plan's DK1 atom);
            key_order (the subject's articles by title key, atoms in sentence order); key_bm25 (BM25 on the question inside them).
  gold hit  an alias and the atom's text both under SQuAD normalisation (`suite_score.normalize_answer`), the alias found as a
            whole-token run; an alias that normalises to nothing never matches. The rank is the first atom that holds one.
Output: counts and ids only into the report (no question, gold or atom text); per row the ranked atom ids and the gold's rank go
to the details directory, which is outside the repository.
"""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from tools.igc.suite_score import normalize_answer

KS = (1, 5, 20, 100)
ARMS = ('bm25_question', 'bm25_question_names_subject', 'key_order', 'key_bm25')
KEY_ARMS = ('key_order', 'key_bm25')


def gold_hit(aliases, text):
    hay = f' {normalize_answer(text)} '
    return any(a and f' {a} ' in hay for a in (normalize_answer(x) for x in aliases))


def read_subjects(popqa_tsv):
    """{row id: subject} from PopQA's test.tsv; only the `id` and `subj` columns are taken, nothing is printed."""
    if not popqa_tsv:
        return {}
    with open(popqa_tsv, encoding='utf-8', newline='') as f:
        reader = csv.reader(f, delimiter='\t')
        head = next(reader)
        i, s = head.index('id'), head.index('subj')
        return {'popqa-' + r[i]: r[s] for r in reader if len(r) > max(i, s)}


def retrieve_all(store, data, subjects):
    """{(row id, arm): hits} for every row and arm. The key table and the atom table are each scanned once for all rows (a scan
    per row would read the whole atom table some 600 times on the real store)."""
    k = max(KS)
    names = sorted({subjects[r['id']] for r in data if subjects.get(r['id'])})
    arts = store.key_articles_many(names)
    ordered = store.key_atoms_many(arts, k)
    out = {}
    for row in data:
        rid, q, subject = row['id'], row['question'], subjects.get(row['id'])
        out[rid, 'bm25_question'] = store.bm25(q, k)
        out[rid, 'bm25_question_names_subject'] = store.bm25(q, k, subject_only=True)
        if subject:
            out[rid, 'key_order'] = ordered[subject]
            out[rid, 'key_bm25'] = store.key_bm25(q, subject, k, articles=arts[subject])
    return out


def _cell():
    return dict(questions=0, hit_at={str(k): 0 for k in KS}, hit_ids={str(k): [] for k in KS})


def run(store_dir, rows, out_json, details_dir, popqa_tsv=None, subsets=None):
    from tools.dk1.store import Store
    store = Store(store_dir)
    rows_path = Path(rows)
    data = [json.loads(line) for line in rows_path.read_text(encoding='utf-8').splitlines() if line.strip()]
    subjects = read_subjects(popqa_tsv)
    subset_ids = {name: set(json.loads(Path(p).read_text(encoding='utf-8'))) for name, p in (subsets or {}).items()}
    details_dir = Path(details_dir)
    details_dir.mkdir(parents=True, exist_ok=True)
    arms = {a: dict(sets=defaultdict(lambda: defaultdict(_cell)), no_subject=defaultdict(int)) for a in ARMS}
    hits_all = retrieve_all(store, data, subjects)
    texts = store.texts([h[0] for hits in hits_all.values() for h in hits])      # one scan of the atom table
    with open(details_dir / 'dk1-details.jsonl', 'w', encoding='utf-8', newline='\n') as det:
        for row in data:
            for arm in ARMS:
                if (row['id'], arm) not in hits_all:
                    arms[arm]['no_subject'][row['set']] += 1
                    continue
                hits = hits_all[row['id'], arm]
                rank = next((i for i, h in enumerate(hits, 1) if gold_hit(row['answer'], texts.get(h[0], ''))), None)
                det.write(json.dumps(dict(id=row['id'], arm=arm, set=row['set'], side=row.get('side'),
                                          ranked=[h[0] for h in hits], scores=[h[1] for h in hits], gold_rank=rank)) + '\n')
                groups = ['all', f"side:{row.get('side')}", f"family:{row.get('family')}"]
                groups += [f'subset:{n}' for n, ids in subset_ids.items() if row['id'] in ids]
                for g in groups:
                    c = arms[arm]['sets'][row['set']][g]
                    c['questions'] += 1
                    for k in KS:
                        if rank is not None and rank <= k:
                            c['hit_at'][str(k)] += 1
                            c['hit_ids'][str(k)].append(row['id'])
    build = json.loads((Path(store_dir) / 'build.json').read_text(encoding='utf-8'))
    report = dict(
        plan='docs/plans/2026-12-02-modules-master-plan.md, DK1 (= SE4)', ks=list(KS), arms_order=list(ARMS),
        store=dict(dump=build['dump'], files=len(build['files']), analyzer=build['analyzer'], bm25=build['bm25'],
                   versions=build['versions'], num_atoms=store.num_docs()),
        tie_capped_queries=store.tie_capped,
        rows=dict(file=rows_path.name, sha256=hashlib.sha256(rows_path.read_bytes()).hexdigest(), n=len(data)),
        subsets={n: len(ids) for n, ids in subset_ids.items()},
        arms={a: dict(sets={s: {g: dict(c, hit_ids={k: sorted(v) for k, v in c['hit_ids'].items()})
                                for g, c in sorted(groups.items())} for s, groups in sorted(v['sets'].items())},
                      no_subject=dict(v['no_subject'])) for a, v in arms.items()})
    out_json = Path(out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8', newline='\n')
    return report
