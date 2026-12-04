"""SE3d, 2026-12-05: the live retriever's two stages scored apart on the DEV half only (modules master plan SE3d). CPU, no model.

The question: is there a rule, read from the question's text alone, that picks an article and a sentence of DK1's store with zero
wrong atoms and a useful number given? The record of 2026-12-03 (select.py revisions 1-3) scored the article and the sentence
together; here they are scored apart, so a rule is only composed from parts that are each clean.

ARTICLE predicates (each stated from the case "one name, several things", never from a row):
  P1_unique            the question's maximal keyed spans (select.maximal) key exactly one article: no second thing of that name in
                       the store.
  P2_unique_fulltitle  P1, and the span keys the article by its full title (not the title's base, i.e. no disambiguating
                       qualifier is dropped to reach it).
  P3_live_in_cands     the live retriever's atom (BM25 over the whole store, `dk1`) lies in a keyed article: two independent routes,
                       the name and the question's words, point at one article.
  P4_unique_and_live   P1 and P3.
  P5_relation_unique   exactly one keyed article holds a subject-naming sentence with every relation word (select.relation_terms)
                       under the English agent-noun derivation below.
  Scored: the chosen article holds a gold alias in any sentence (gold_any), in a subject-naming sentence (gold_subj), or in none.
SENTENCE predicates, inside the chosen article:
  S1_bm25   the best subject-naming sentence by BM25 on the question; S2_lead the first subject-naming sentence (the lead);
  S3_relation_deriv  the best subject-naming sentence holding every relation word (derivation below); S4_live the live atom;
  S5_relation_any_sentence  the best sentence of any kind (a pronoun sentence included) holding every relation word;
  A_xy      two sentence predicates agree on one atom (an agreement of two independent selections; the store has no infobox:
            DK1's atoms are sentences only, tools/dk1/store.py ATOM_COLUMNS, so infobox-against-lead agreement cannot be built).
  Scored per atom by se3_select_diagnose.classify (gold / no_exact / wrong), split by whether the article holds gold in a subject
  sentence (art_gold) or not (art_not).
AGENT-NOUN DERIVATION: English forms an agent noun as verb + -er / -or (direct -> director); a stemmed question word ending in -er or
  -or also matches the stem without the suffix (the Snowball stemmer keeps `director` and `direct` apart). Words of 4 letters or fewer
  before the suffix are left alone (a cost bound against `-er` words that are no agent nouns: `her`, `ever`; not fitted).
  Irregular verbs (write / wrote / written) are not derived: that needs a lexicon.

DEV ONLY (WORK/search/se3-select-split.json `dev`, 76 q, already read by revisions 1-3). The held-out 83 and the check side are not
read by this script. Printed and written: counts only.

    python -I scripts/pc/se3_select_stages.py
"""
import os

os.environ['CUDA_VISIBLE_DEVICES'] = ''
if os.environ.get('MIP_EXPR_DEVICE') == 'cuda':
    os.environ.pop('MIP_EXPR_DEVICE')

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc.se3_fork_read import inside, whole  # noqa: E402
from scripts.pc.se3_select_diagnose import load_half  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
FETCH = 50     # select.FETCH: the BM25 bound inside the keyed articles (its source is stated there)
AGENT = ('or', 'er')
MIN_BASE = 4   # see AGENT-NOUN DERIVATION above
COLS = ['atom_id', 'article_id', 'sent_idx', 'text', 'is_heading', 'names_subject']


def kind(text, aliases):
    t = ' '.join(str(text or '').split())
    return 'gold' if any(whole(t, a) for a in aliases) else ('no_exact' if any(inside(t, a) for a in aliases) else 'wrong')


def derived(words):
    out = set(words)
    for w in words:
        for suf in AGENT:
            if w.endswith(suf) and len(w) > len(suf) + MIN_BASE:
                out.add(w[:-len(suf)])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', default=str(WORK / 'search/se3-select-split.json'))
    ap.add_argument('--rows', default=str(WORK / 'sets-rows/search/first-pass.jsonl'))
    ap.add_argument('--store', default=str(WORK / 'wiki/dk1-store'))
    ap.add_argument('--live', default=str(WORK / 'search/se3-select-replay.dev.jsonl'), help="the 2026-12-03 dev replay: dk1's atom ids")
    ap.add_argument('--out', default=str(ROOT / 'results/modules-1201/se3-retriever-stages-dev.json'))
    a = ap.parse_args()
    import pyarrow.dataset as ds
    from tools.dk1 import select as SEL
    from tools.dk1.store import Store
    from tools.igc import search_steer as SS
    rows = load_half(a.split, a.rows, 'dev')     # asserts tune side and the dev ids only
    live = {}
    for line in Path(a.live).read_text(encoding='utf-8').splitlines():
        if line.strip():
            y = json.loads(line)
            live[y['id']] = y['dk1'].get('atom_id')
    store = Store(a.store)

    def holds(terms, text):
        st = derived(SEL.words(text))
        return bool(terms) and all(t in st or any(t.endswith(s) and t[:-len(s)] in st for s in AGENT) for t in terms)

    C = Counter()
    for x in rows:
        q, al = x['question'], list(x['answer'])
        keyed = SEL.keyed_spans(store, q)
        mx = SEL.maximal(keyed)
        arts = sorted({str(i) for _, _, ids in mx for i in ids})
        C['n_articles ' + ('0' if not arts else '1' if len(arts) == 1 else '>1')] += 1
        if not arts:
            continue
        kinds = store.key_articles_many([s for s, _, _ in mx])
        full = {str(k['article_id']) for s, _, _ in mx for k in kinds[s] if k['kind'] == 'title'}
        by_art = {}
        for r in store.atoms.to_table(columns=COLS, filter=ds.field('article_id').isin(arts)).to_pylist():
            if not r['is_heading']:
                by_art.setdefault(str(r['article_id']), []).append(r)
        subj = {k: [r for r in v if r['names_subject']] for k, v in by_art.items()}
        gold_any = {k for k, v in by_art.items() if any(whole(' '.join(r['text'].split()), al_) for r in v for al_ in al)}
        gold_subj = {k for k, v in subj.items() if any(whole(' '.join(r['text'].split()), al_) for r in v for al_ in al)}
        rank = {h: i for i, (h, _) in enumerate(store.bm25(q, FETCH, subject_only=True, articles=arts))}
        rank_all = {h: i for i, (h, _) in enumerate(store.bm25(q, FETCH, articles=arts))}
        terms = SEL.relation_terms(q, [s for s, _, _ in keyed])
        la = live.get(x['id'])
        lart = SS.article_of(SS.Atom(la, '')) if la else None
        preds = {}
        if len(arts) == 1:
            preds['P1_unique'] = arts[0]
            if arts[0] in full:
                preds['P2_unique_fulltitle'] = arts[0]
            if lart == arts[0]:
                preds['P4_unique_and_live'] = arts[0]
        if lart in arts:
            preds['P3_live_in_cands'] = lart
        rel = {k for k in arts if any(holds(terms, r['text']) for r in subj.get(k, []))}
        if len(rel) == 1:
            preds['P5_relation_unique'] = next(iter(rel))
        for name, art in preds.items():
            C[f'{name} | article | ' + ('gold_subj' if art in gold_subj else 'gold_nonsubject_only' if art in gold_any else 'no_gold')] += 1
            ss = sorted(subj.get(art, []), key=lambda r: r['sent_idx'])
            if not ss:
                continue
            bm = sorted(ss, key=lambda r: (rank.get(r['atom_id'], FETCH), r['sent_idx']))
            sents = dict(S1_bm25=bm[0], S2_lead=ss[0])
            r3 = [r for r in bm if holds(terms, r['text'])]
            if r3:
                sents['S3_relation_deriv'] = r3[0]
            r4 = [r for r in by_art.get(art, []) if r['atom_id'] == la]
            if r4:
                sents['S4_live'] = r4[0]
            r5 = [r for r in sorted(by_art.get(art, []), key=lambda r: (rank_all.get(r['atom_id'], FETCH), r['sent_idx']))
                  if holds(terms, r['text'])]
            if r5:
                sents['S5_relation_any_sentence'] = r5[0]
            for x1, x2 in (('S1_bm25', 'S2_lead'), ('S1_bm25', 'S4_live'), ('S2_lead', 'S4_live'), ('S1_bm25', 'S3_relation_deriv')):
                if x1 in sents and x2 in sents and sents[x1]['atom_id'] == sents[x2]['atom_id']:
                    sents['A_' + x1[:2] + x2[:2]] = sents[x1]
            for sn, r in sents.items():
                C[f"{name} | {sn} | {'art_gold' if art in gold_subj else 'art_not'} | {kind(r['text'], al)}"] += 1
    table = {}
    for k, v in C.items():
        parts = k.split(' | ')
        if len(parts) == 4:
            cell = table.setdefault(parts[0], {}).setdefault(parts[1], dict(gold=0, no_exact=0, wrong=0))
            cell[parts[3]] += v
    out = dict(half='dev (76 q, read before by select.py revisions 1-3)', counts=dict(sorted(C.items())),
               given_by_rule={p: {s: dict(c, given=sum(c.values())) for s, c in v.items()} for p, v in sorted(table.items())})
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(out['given_by_rule'], indent=1))


if __name__ == '__main__':
    main()
