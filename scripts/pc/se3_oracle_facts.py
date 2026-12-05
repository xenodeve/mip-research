"""SE3's oracle fact file: for each question of the fork bank, one sentence of DK1's store that states a gold alias ABOUT the question's
subject (modules master plan SE3, arm (a); SE5's forms read around it). CPU only, no model; tune side only. Written apart from the
mechanism's code: this script imports nothing of tools/igc/search_steer.py (the oracle is not the code under test; the retrieval it
feeds is).

THE CASE (2026-12-02, a sample read of the first rule's file): a sentence that only holds a gold alias is not a fact about the
question. Of 10 such sentences read, 2 stated the question's relation about its subject, 2 partly, 6 not at all: the alias stood in a
sentence about something else (a biography of the gold person that does not name the asked work, a country's sport article, a review).
An oracle of that kind cannot tell, in a fork test, a fact that answers from a word that happens to be the gold.

THE RULE, stated from the case before it was built (2026-12-02, revision `subject+alias`):
  subject   the question's subject is named by the question itself: the spans DK1's question key reads from the question's text
            (tools/dk1/question_key.question_spans: quoted, possessor, of-complement, aux-complement, capitalised runs), kept only
            when a span matches a title key of the store (Store.key_articles_many; the key a live arm can have, no dataset column).
            A span that keys no title is not a subject (it drops runs such as "X born" that are not a name).
  sentence  the sentence holds a subject span AND a gold alias, each as a whole-token run after SQuAD normalisation
            (suite_score.normalize_answer), the two runs apart (no shared token: a title that contains the alias, "the X Prize"
            for X, holds the subject but not a fact naming X). Headings are skipped.
  order     the sentences of the subject's own articles (the articles its span keys) first, then a sentence of any article; in
            each tier BM25 on the question (tools/dk1/store.Store.bm25, Tantivy's scorer as built) with the alias's and the span's
            every token a filter of the query (Must clauses of score 0, so the score is the question's BM25 alone), and of all
            passing hits the best (score descending, atom id).
  nothing   a question with no such sentence stays NOT FOUND: there is no fall back to a sentence that holds the alias alone, and
            no sentence that names the subject by a pronoun or a part of its name counts (the known gap of DK1's names_subject).
What it still does not check (said so wherever its count is used): that the sentence states the asked RELATION (a sentence may hold
the subject and the gold in another relation); the sample read after each rerun measures that.

FIXED BEFORE ANY GOLD IS READ (each with its source):
  FETCH   50 hits a query (one query per tier, alias and subject span): the alias and the span are in the query as filters, so the
          exact check drops only a hit whose tokens are not whole runs, in that order, apart; 50 is 10x DK1's k for a short reply
          (search_steer.DK1_FETCH, 5), a bound on the document reads per query (each hit is one read), not a fitted number. A
          question whose hits all fail is counted as a miss.

Resume (AGENTS.md, a long job is resumable): every entry records the rule it was read under (RULE) and the number of the store's
finished files it was read on; it is read again when either differs from now (an entry of the alias-only rule, which has no `rule`
field, is read again even on the finished store), and kept otherwise: once the build is finished (`build.json` in the store) an entry
read on the whole store under this rule is FROZEN. Pairing needs only that the five arms of one fork run read one file: fork_probe
writes the file's sha256 into each arm's `arm.json`.

    python -I scripts/pc/se3_oracle_facts.py [--bank WORK/search/se3-fork-bank-out64.jsonl] [--store WORK/wiki/dk1-store]
           [--out WORK/search/se3-oracle-facts.jsonl] [--counts results/modules-1201/se3-oracle-facts.json] [--side tune]

--side check (2026-12-04, SE3's confirmation on the check side): the same rule on a bank built with se3_fork_bank.py --side check;
the bank must hold that side alone (a row of the other side stops the build), and the defaults move to the check side's own files
(se3-fork-bank-check-out64.jsonl, se3-oracle-facts-check.jsonl, se3-oracle-facts-check.json), so the tune side's are never touched.

--side final (2026-12-05, SE3's final-half confirmation): the same rule, read on the final half's drawn rows themselves
(search_rows.py --half final, every row side 'final'), not on a fork bank: a fact needs only the question, its gold and the store, no
answer of the model, so it is built before the first pass and the fork bank's own-article tier is read from it afterwards (the two
filters commute). Defaults: --bank WORK/search/rows-se3final.jsonl, --out WORK/search/se3-oracle-facts-final.jsonl, --counts
results/modules-1201/se3-oracle-facts-final.json.

--side fresh (2026-12-05, SE3's fresh-set confirmation): the same rule, read on the fresh set's drawn rows (search_rows.py --half
fresh, every row side 'fresh'), as --side final. Defaults: --bank WORK/search/rows-se3fresh.jsonl, --out
WORK/search/se3-oracle-facts-fresh.jsonl, --counts results/modules-1205/se3-oracle-facts-fresh.json.

The fact file ({id, fact, atom_id, source_url, char_span, score, subject_only, own_article, subject_rule, rule, files_done}, one line
a question; a miss has fact null and `why`) is written outside the repository: it holds sentences that state the gold. results/ gets
ids and counts only; keys of the counts file this script does not write (a sample read) are kept while the rule is the same.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.dk1.question_key import question_spans  # noqa: E402
from tools.igc.suite_score import normalize_answer  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
FETCH = 50
RULE = 'subject+alias'   # the revision of THE RULE above; an entry of another rule is read again
NO_SUBJECT = 'no question span keys a title'
NO_SENTENCE = 'no sentence holds a subject span and an alias apart'


def _runs(tokens, needle):
    """The start positions of `needle` (a token list) as a contiguous run of `tokens`."""
    n = len(needle)
    return [i for i in range(len(tokens) - n + 1) if n and tokens[i:i + n] == needle]


def holds(sentence, alias):
    """The alias, normalised, is a whole-token run of the sentence, normalised."""
    a = normalize_answer(alias or '')
    return bool(a) and f' {a} ' in f' {normalize_answer(sentence or "")} '


def runs_apart(sentence, subject, alias):
    """The subject and the alias, normalised, are whole-token runs of the sentence, normalised, sharing no token position."""
    t = normalize_answer(sentence or '').split()
    s, a = normalize_answer(subject or '').split(), normalize_answer(alias or '').split()
    if not s or not a:
        return False
    return any(i + len(s) <= j or j + len(a) <= i for i in _runs(t, s) for j in _runs(t, a))


def questions(bank, side='tune'):
    """{id: dict(id, set, side, question, answer)} of the bank's distinct questions; a row of another side is refused."""
    out = {}
    for line in Path(bank).read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        x = json.loads(line)
        if x.get('side') != side:
            raise SystemExit(f"{x.get('id')}: the bank is read on the {side} side only")
        out.setdefault(x['id'], dict(id=x['id'], set=x.get('set'), side=x['side'], question=x['question'], answer=list(x['answer'])))
    return out


def subjects(store, question):
    """[(span, rule, [article ids])] of the question's spans that key a title of the store (THE RULE, subject)."""
    spans = question_spans(question)
    arts = store.key_articles_many([s for s, _ in spans])
    return [(s, r, [a['article_id'] for a in arts[s]]) for s, r in spans if arts[s]]


def find(store, question, aliases, why=None):
    """The oracle's sentence for one question: dict(atom_id, text, source_url, char_span, score, subject_only, own_article,
    subject_rule), or None (THE RULE; `why`, a list, gets the reason of a miss)."""
    import pyarrow.dataset as ds
    subj = subjects(store, question)
    if not subj:
        if why is not None:
            why.append(NO_SUBJECT)
        return None
    aliases = [a for a in aliases if normalize_answer(a or '')]
    own = sorted({a for _, _, arts in subj for a in arts})
    for own_article in (True, False):
        hits = {}
        for span, rule, _ in subj:
            for alias in aliases:
                for aid, score in store.bm25(question, FETCH, articles=own if own_article else None, require=f'{alias} {span}'):
                    hits.setdefault(aid, (score, []))[1].append((span, rule, alias))
        if not hits:
            continue
        tab = store.atoms.to_table(columns=['atom_id', 'text', 'source_url', 'char_span', 'is_heading', 'names_subject'],
                                   filter=ds.field('atom_id').isin(sorted(hits)))
        rows = {r['atom_id']: r for r in tab.to_pylist()}
        ok = []
        for a, r in rows.items():
            if r['is_heading']:
                continue
            good = [(sp, ru) for sp, ru, al in hits[a][1] if runs_apart(r['text'], sp, al)]
            if good:   # the longest subject span the sentence holds names the subject most fully
                ok.append((-hits[a][0], a, min(good, key=lambda g: (-len(normalize_answer(g[0]).split()), g[0]))))
        if ok:
            _, a, (span, rule) = min(ok)
            r = rows[a]
            return dict(atom_id=a, text=r['text'], source_url=r['source_url'],
                        char_span=list(r['char_span']) if r['char_span'] is not None else None, score=hits[a][0],
                        subject_only=bool(r['names_subject']), own_article=own_article, subject_rule=rule)
    if why is not None:
        why.append(NO_SENTENCE)
    return None


def build(bank, store_dir, out, counts=None, side='tune'):
    from tools.dk1.store import Store
    out = Path(out)
    if ROOT == out.resolve() or ROOT in out.resolve().parents:
        raise SystemExit('the fact file holds sentences that state the gold: it is written outside the repository')
    qs = questions(bank, side)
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
        if old is not None and old.get('rule') == RULE and old.get('files_done', 0) >= files:
            continue   # read under this rule on as many finished files as there are now (on the finished store: frozen)
        tried += 1
        why = []
        got = find(store, q['question'], q['answer'], why)
        have[qid] = (dict(id=qid, fact=got['text'], atom_id=got['atom_id'], source_url=got['source_url'], char_span=got['char_span'],
                          score=got['score'], subject_only=got['subject_only'], own_article=got['own_article'],
                          subject_rule=got['subject_rule'], rule=RULE, files_done=files) if got else
                     dict(id=qid, fact=None, why=why[0], rule=RULE, files_done=files))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + '.tmp')
    tmp.write_text(''.join(json.dumps(have[k], ensure_ascii=False) + '\n' for k in sorted(have) if k in qs), encoding='utf-8')
    tmp.replace(out)
    by = Counter()
    for qid, q in qs.items():
        x = have[qid]
        by[f"{q['set']}|{'found' if x.get('fact') else 'missed'}"] += 1
        if x.get('fact'):
            by[f"{q['set']}|found, in the subject's own article"] += bool(x.get('own_article'))
            by[f"{q['set']}|found, a sentence that names its article's subject"] += bool(x.get('subject_only'))
        else:
            by[f"{q['set']}|missed, {x.get('why')}"] += 1
    res = dict(label="DK1 store (20231101.en, the files finished when read); the sentence holds a question span that keys a title "
                     "(the question's subject) and a gold alias, apart, the subject's own article first, BM25 on the question "
                     "with both as filters; no alias-only fallback; " + (
                         f"the fork bank of SE3 (first pass F, {side} side only)" if side not in ('final', 'fresh') else
                         f"the {side} rows of Search (search_rows.py --half {side}; questions and gold only, no answer read)"),
               rule=RULE, store_files_done=files, store_complete=complete, frozen=complete, questions=len(qs), tried_this_run=tried,
               found=sum(1 for q in qs if have[q].get('fact')), by_set=dict(sorted((k, v) for k, v in by.items() if v)),
               found_ids=sorted(q for q in qs if have[q].get('fact')), missed_ids=sorted(q for q in qs if not have[q].get('fact')),
               fetch=FETCH, file='outside the repository (WORK/search), with the sentences')
    if counts:
        counts = Path(counts)
        prev = json.loads(counts.read_text(encoding='utf-8')) if counts.exists() else {}
        if prev.get('rule') != RULE:
            prev = {}   # another rule's result is not this one's: the caller keeps it apart
        counts.write_text(json.dumps({**prev, **res}, indent=1) + '\n', encoding='utf-8')
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--side', default='tune', choices=('tune', 'check', 'final', 'fresh'))
    ap.add_argument('--bank', default=None, help='default: WORK/search/se3-fork-bank-out64.jsonl (check: -check-out64)')
    ap.add_argument('--store', default=str(WORK / 'wiki' / 'dk1-store'))
    ap.add_argument('--out', default=None, help='default: WORK/search/se3-oracle-facts.jsonl (check: -check)')
    ap.add_argument('--counts', default=None, help='default: results/modules-1201/se3-oracle-facts.json (check: -check)')
    a = ap.parse_args(argv)
    sfx = '' if a.side == 'tune' else '-' + a.side
    bank = str(WORK / 'search' / (f'rows-se3{a.side}.jsonl' if a.side in ('final', 'fresh') else f'se3-fork-bank{sfx}-out64.jsonl'))
    rdir = 'modules-1205' if a.side == 'fresh' else 'modules-1201'
    res = build(a.bank or bank, a.store,
                a.out or str(WORK / 'search' / f'se3-oracle-facts{sfx}.jsonl'),
                a.counts or str(ROOT / 'results' / rdir / f'se3-oracle-facts{sfx}.json'), a.side)
    print(json.dumps({k: v for k, v in res.items() if not k.endswith('_ids')}, indent=1))


if __name__ == '__main__':
    main()
