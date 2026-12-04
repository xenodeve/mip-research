"""SE3d, 2026-12-05 (second pass): the pronoun tie, a sentence whose subject is a third-person pronoun tied to its article's subject,
combined with the clean article predicates and the sentence rules of se3_select_stages.py. DEV half only (76 q). CPU, no model.

THE CASE (from the structure of an encyclopedia article, not from rows): in an article about E, a sentence whose grammatical subject
is a third-person pronoun, with no other named thing introduced between it and the previous sentence that names E, refers to E.

THE TIE (fixed before this script's first run; no parser and no named-entity tagger is a dependency, so each part is read from the
atom table DK1 already holds: `sent_idx`, `section`, `is_heading`, `names_subject`; no paragraph flag is stored):
  pronoun     the sentence's first word (at most 2 leading characters of punctuation, a quote or bracket) is one of English's
              third-person subject or possessive pronouns: he she it they his her its their (the closed class, as select.PRONOUNS).
              Sentence-initial only: without a parser the subject is read from the position English puts it in.
  chain       walking back from it, the previous atom (sent_idx - 1) must be no heading and in the same section (a heading opens
              another topic); if it names E (`names_subject`) the sentence is tied; if it is itself a tied pronoun sentence the tie
              runs on (a run of pronoun sentences after one naming E); any other sentence breaks the tie (it may introduce another
              thing, and without a tagger that cannot be ruled out).
  strict      chain, and no capitalised word that is not a word of E's title stands after the first word in the tied sentence or in
              the sentences of its chain (the conservative reading of "no other named thing introduced"; it also drops places and
              months, which do not match a person's pronoun: a known over-refusal).
  lead-anchor chain where the article's first non-heading sentence also anchors (an encyclopedia article opens by naming its
              subject, often in a fuller form than the title, so `names_subject` can be false there); scored apart, as is the first
              sentence alone (`first_only`).
  Known gaps: kind matching (he/she against a person, it against a thing) is not checked (needs a lexicon); a pronoun that is not
  the first word (`In 1990 he ...`) is not read.
SENTENCE RULES inside the chosen article, over the pool = subject-naming sentences + the tie's sentences (headings never):
  R_rel     the pool's sentence holding every relation word (select.relation_terms, se3_select_stages.derived), best BM25 first;
  R_tied_rel  a tied sentence holding every relation word, best BM25 first;  R_first  the article's first non-heading sentence.
ARTICLE predicates as se3_select_stages.py: P1 (the name keys one article), P3 (the live dk1 atom lies in a keyed article), P4 (P1
and P3). The live atom is the 2026-12-03 dev replay's (dev only).
GATE as SE3d: 0 wrong and 0 no_exact, at least 10 atoms given on dev before the held-out 83 is read. Printed and written: counts only.

    python -I scripts/pc/se3_select_pronoun.py
"""
import os

os.environ['CUDA_VISIBLE_DEVICES'] = ''
if os.environ.get('MIP_EXPR_DEVICE') == 'cuda':
    os.environ.pop('MIP_EXPR_DEVICE')

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc.se3_fork_read import whole  # noqa: E402
from scripts.pc.se3_select_diagnose import load_half  # noqa: E402
from scripts.pc.se3_select_stages import AGENT, FETCH, derived, kind  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
PRON = frozenset('he she it they his her its their'.split())   # English third-person subject and possessive pronouns
LEAD_PUNCT = 2   # a sentence may open with a quote and a bracket before its first word; more is not a sentence start
COLS = ['atom_id', 'article_id', 'sent_idx', 'text', 'is_heading', 'names_subject', 'section', 'title']
WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")


def first_word(text):
    m = WORD.search(text or '')
    return m.group().lower() if m and m.start() <= LEAD_PUNCT else None


def named_other(text, title_words):
    return any(w[0].isupper() and w.lower() not in title_words for w in WORD.findall(text or '')[1:])


def ties(rows, title, lead=False):
    """(chain, strict): atom ids of the pronoun sentences tied to the article's subject (THE TIE above)."""
    tw = {w.lower() for w in WORD.findall(title)}
    rows = sorted(rows, key=lambda r: r['sent_idx'])
    nh = [r for r in rows if not r['is_heading']]
    first = nh[0]['atom_id'] if nh else None
    chain, strict = set(), set()
    for i, r in enumerate(rows):
        if r['is_heading'] or r['names_subject'] or first_word(r['text']) not in PRON or i == 0:
            continue
        p = rows[i - 1]
        if p['sent_idx'] != r['sent_idx'] - 1 or p['is_heading'] or p['section'] != r['section']:
            continue
        if p['names_subject'] or (lead and p['atom_id'] == first):
            chain.add(r['atom_id'])
            if not named_other(r['text'], tw) and not named_other(p['text'], tw):
                strict.add(r['atom_id'])
        elif p['atom_id'] in chain:
            chain.add(r['atom_id'])
            if p['atom_id'] in strict and not named_other(r['text'], tw):
                strict.add(r['atom_id'])
    return chain, strict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', default=str(WORK / 'search/se3-select-split.json'))
    ap.add_argument('--rows', default=str(WORK / 'sets-rows/search/first-pass.jsonl'))
    ap.add_argument('--store', default=str(WORK / 'wiki/dk1-store'))
    ap.add_argument('--live', default=str(WORK / 'search/se3-select-replay.dev.jsonl'))
    ap.add_argument('--out', default=str(ROOT / 'results/modules-1201/se3-retriever-pronoun-dev.json'))
    a = ap.parse_args()
    import pyarrow.dataset as ds
    from tools.dk1 import select as SEL
    from tools.dk1.atoms import title_base
    from tools.dk1.store import Store
    from tools.igc import search_steer as SS
    rows = load_half(a.split, a.rows, 'dev')
    live = {}
    for line in Path(a.live).read_text(encoding='utf-8').splitlines():
        if line.strip():
            y = json.loads(line)
            live[y['id']] = y['dk1'].get('atom_id')
    store = Store(a.store)
    C, D = Counter(), Counter()
    for x in rows:
        q, al = x['question'], list(x['answer'])
        keyed = SEL.keyed_spans(store, q)
        arts = sorted({str(i) for _, _, ids in SEL.maximal(keyed) for i in ids})
        if not arts:
            continue
        by = {}
        for r in store.atoms.to_table(columns=COLS, filter=ds.field('article_id').isin(arts)).to_pylist():
            by.setdefault(str(r['article_id']), []).append(r)
        la = live.get(x['id'])
        lart = SS.article_of(SS.Atom(la, '')) if la else None
        preds = {}
        if len(arts) == 1:
            preds['P1'] = arts[0]
            if lart == arts[0]:
                preds['P4'] = arts[0]
        if lart in arts:
            preds['P3'] = lart
        terms = SEL.relation_terms(q, [s for s, _, _ in keyed])

        def holds(text):
            st = derived(SEL.words(text))
            return bool(terms) and all(t in st or any(t.endswith(s) and t[:-len(s)] in st for s in AGENT) for t in terms)

        gold = lambda r: any(whole(' '.join(r['text'].split()), al_) for al_ in al)  # noqa: E731
        if len(arts) == 1:   # where the gold stands in the one article (structure only)
            rs = sorted(by.get(arts[0], []), key=lambda r: r['sent_idx'])
            gs = [r for r in rs if gold(r) and not r['is_heading']]
            if gs and not any(r['names_subject'] for r in gs):
                D['q gold only outside subject-naming sentences'] += 1
                nh = [r for r in rs if not r['is_heading']]
                D['q of those with gold in the first sentence'] += any(r['atom_id'] == nh[0]['atom_id'] for r in gs)
                for r in gs:
                    D['gold sentences'] += 1
                    D['gold sentences opening with a pronoun'] += first_word(r['text']) in PRON
                    D['gold sentences with no earlier subject-naming sentence'] += not any(
                        p['names_subject'] and p['sent_idx'] < r['sent_idx'] for p in rs)
        for p, art in preds.items():
            rs = by.get(art, [])
            if not rs:
                continue
            title = title_base(rs[0]['title'])
            chain, strict = ties(rs, title)
            lchain, _ = ties(rs, title, lead=True)
            nh = sorted((r for r in rs if not r['is_heading']), key=lambda r: r['sent_idx'])
            rank = {h: i for i, (h, _) in enumerate(store.bm25(q, FETCH, articles=[art]))}
            order = lambda r: (rank.get(r['atom_id'], FETCH), r['sent_idx'])  # noqa: E731
            for tn, T in (('chain', chain), ('strict', strict), ('lead_anchor', lchain)):
                C[f'{p} | {tn} | tied atoms'] += len(T)
                C[f'{p} | {tn} | q with gold in a tied sentence'] += any(gold(r) for r in rs if r['atom_id'] in T)
                pool = sorted((r for r in rs if not r['is_heading'] and (r['names_subject'] or r['atom_id'] in T)), key=order)
                picks = {'R_rel': next((r for r in pool if holds(r['text'])), None),
                         'R_tied_rel': next((r for r in pool if r['atom_id'] in T and holds(r['text'])), None)}
                for sn, r in picks.items():
                    if r is not None:
                        C[f'{p} | {tn} | {sn} | {kind(r["text"], al)}'] += 1
            if nh:
                C[f'{p} | - | R_first | {kind(nh[0]["text"], al)}'] += 1
    out = dict(plan='docs/plans/2026-12-02-modules-master-plan.md SE3d (2026-12-05, pronoun tie)',
               script='scripts/pc/se3_select_pronoun.py', half='dev (76 q, read before by select.py revisions 1-3 and se3_select_stages)',
               sides_read=dict(dev=76, held_out=0, check=0, final=0),
               gate='0 wrong and 0 no_exact, at least 10 atoms given on dev before the held-out 83 is read',
               counts=dict(sorted(C.items())), gold_position_p1=dict(D))
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(out['counts'], indent=1))
    print(json.dumps(out['gold_position_p1'], indent=1))


if __name__ == '__main__':
    main()
