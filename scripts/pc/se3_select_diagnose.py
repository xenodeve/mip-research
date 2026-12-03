"""Why the live DK1 retriever's atoms are wrong (modules master plan SE3, DK2; 2026-12-03). CPU only, no model, no server.
DEV HALF ONLY: the split is fixed in WORK/search/se3-select-split.json (rule: dev when sha256("se3-select-1203:" + row id)[0] is
0-7; population: the 159 tune-side questions of the Search first pass), written before any row text, gold or atom was read. A
held-out or check-side id is refused before its row is used.

Per dev question, two pipelines are replayed (retrieval reads the question alone, so the unit is the question):
  live    DK1Retriever (`--search-steer dk1`): BM25 on the question over subject-naming atoms, first non-heading atom.
  fixed   the same BM25 restricted to every article a question span keys (se3_fixed_article_replay's rule, R1's set).
Each steered line is classified gold / no_exact / wrong (se3_fork_read.whole / inside); a wrong one gets ONE cause, in this order:
  no_gold_in_keyed     no atom of any keyed article holds a gold alias as a whole-token run (the store cannot give it this way)
  wrong_article_same_span   the atom's article is keyed by a span that also keys a gold article (one key, several articles)
  wrong_article_other_span  the atom's article is keyed only by spans that key no gold article (a span names something else)
  wrong_article_unkeyed     the atom's article is keyed by no span (the live pipeline only)
  right_article_wrong_sentence  the atom's article holds a gold alias in some atom; split by whether a subject-naming atom does
Printed and written: ids, counts, booleans only.

    python -I scripts/pc/se3_select_diagnose.py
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
from scripts.pc import search_rows  # noqa: E402
from scripts.pc.se3_fork_read import inside, whole  # noqa: E402
from tools.dk1.question_key import question_spans  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
GOLD_FETCH = 4096   # an upper bound on the atoms read per alias inside the keyed articles (store.TIE_CAP), not a fitted number


def classify(line, aliases):
    if any(whole(line, a) for a in aliases):
        return 'gold'
    if any(inside(line, a) for a in aliases):
        return 'no_exact'
    return 'wrong'


def load_half(split_path, rows_path, half):
    sp = json.loads(Path(split_path).read_text(encoding='utf-8'))
    want = set(sp[half])
    rows = []
    for line in Path(rows_path).read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        x = json.loads(line)
        if x['id'] not in want:
            continue   # nothing of another half's row is used
        assert search_rows.side(x['id']) == 'tune' == x['side']
        rows.append(x)
    assert len(rows) == len(want)
    return rows


def gold_atoms(store, aliases, articles, subject_only=False):
    """{atom_id: article_id} of the atoms of `articles` holding a gold alias as a whole-token run."""
    import pyarrow.dataset as ds
    if not articles:
        return {}
    hits = set()
    for a in aliases:
        if not a.strip():
            continue
        for aid, _ in store.bm25(a, GOLD_FETCH, subject_only=subject_only, articles=sorted(articles), require=a):
            hits.add(aid)
    if not hits:
        return {}
    tab = store.atoms.to_table(columns=['atom_id', 'article_id', 'text', 'is_heading'], filter=ds.field('atom_id').isin(sorted(hits)))
    return {r['atom_id']: r['article_id'] for r in tab.to_pylist()
            if not r['is_heading'] and any(whole(r['text'], a) for a in aliases)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', default=str(WORK / 'search/se3-select-split.json'))
    ap.add_argument('--rows', default=str(WORK / 'sets-rows/search/first-pass.jsonl'))
    ap.add_argument('--store', default=str(WORK / 'wiki/dk1-store'))
    ap.add_argument('--model', default=str(WORK / 'q4b-hf'))
    ap.add_argument('--out', default=str(WORK / 'search/se3-select-diag.dev.jsonl'))
    ap.add_argument('--replay', help="a dev replay's per-question file (se3_select_replay.py): split dk1-select's steered atoms by "
                                     'where the gold lies among the candidate articles, and stop')
    a = ap.parse_args()
    rows = load_half(a.split, a.rows, 'dev')
    if a.replay:
        return steered_causes(a, {x['id']: x for x in rows})

    from transformers import AutoTokenizer
    from scripts.pc.se3_fixed_article_replay import fixed_atoms
    from tools.igc import search_steer as SS
    from tools.igc.token_trie import ValueDag, vocab_pieces
    tok = AutoTokenizer.from_pretrained(a.model)
    pieces = vocab_pieces(tok)
    spell = lambda t: ValueDag.build(t, pieces) is not None  # noqa: E731
    ret = SS.make_retriever('dk1', store=a.store, form='fact_line')
    store = ret.store
    spans = {x['id']: question_spans(x['question']) for x in rows}
    keyed = store.key_articles_many(sorted({s for v in spans.values() for s, _ in v}))

    def steer(atoms, q):
        atom, line = SS.extract(atoms, q, 'fact_line')
        if atom is None:
            return None, None, 'nothing retrieved'
        if SS.voice_breaks(line) + SS.voice_breaks(str(atom.text)):
            return None, None, 'voice'
        if not spell(line + '\n'):
            return None, None, 'spell'
        return atom, line, None

    recs = []
    for x in rows:
        q, aliases = x['question'], list(x['answer'])
        by_span = [(s, r, [k['article_id'] for k in keyed[s]], [k['kind'] for k in keyed[s]]) for s, r in spans[x['id']] if keyed[s]]
        own = {aid for _, _, ids, _ in by_span for aid in ids}
        g_any = gold_atoms(store, aliases, own)
        g_subj = gold_atoms(store, aliases, own, subject_only=True)
        gold_arts = set(g_any.values())
        rec = dict(id=x['id'], set=x['set'], spans=len(spans[x['id']]), keyed_spans=len(by_span), own_articles=len(own),
                   gold_articles=len(gold_arts), gold_articles_subject=len(set(g_subj.values())),
                   span_rules_keying_gold=sorted({r for _, r, ids, _ in by_span if gold_arts & set(ids)}),
                   max_articles_per_span=max((len(ids) for _, _, ids, _ in by_span), default=0))
        for name, atoms in (('live', ret._retrieve(q)), ('fixed', fixed_atoms(store, q, own) if own else [])):
            atom, line, why = steer(atoms, q)
            if atom is None:
                rec[name] = dict(kind='declined', why=why if own or name == 'live' else 'no subject span')
                continue
            kind = classify(line, aliases)
            art = SS.article_of(atom)
            d = dict(kind=kind)
            if kind != 'gold':
                spans_of = [(s, r, ids) for s, r, ids, _ in by_span if art in ids]
                if not gold_arts:
                    cause = 'no_gold_in_keyed'
                elif art in gold_arts:
                    cause = ('right_article_wrong_sentence (a subject atom holds gold)' if art in set(g_subj.values())
                             else 'right_article_wrong_sentence (only a non-subject atom holds gold)')
                elif not spans_of:
                    cause = 'wrong_article_unkeyed'
                elif any(gold_arts & set(ids) for _, _, ids in spans_of):
                    cause = 'wrong_article_same_span'
                else:
                    cause = 'wrong_article_other_span'
                d.update(cause=cause, atom_span_rules=sorted({r for _, r, _ in spans_of}),
                         atom_span_articles=max((len(ids) for _, _, ids in spans_of), default=0))
            rec[name] = d
        recs.append(rec)
    Path(a.out).write_text(''.join(json.dumps(r) + '\n' for r in recs), encoding='utf-8')

    def cell(sel):
        return len(sel)
    out = dict(questions=len(recs), by_set=dict(Counter(r['set'] for r in recs)),
               no_keyed_span=sum(1 for r in recs if not r['own_articles']),
               gold_in_keyed=sum(1 for r in recs if r['gold_articles']),
               gold_in_keyed_subject_atom=sum(1 for r in recs if r['gold_articles_subject']),
               span_rules_keying_gold=dict(Counter(ru for r in recs for ru in r['span_rules_keying_gold'])))
    for name in ('live', 'fixed'):
        out[name] = dict(kinds=dict(Counter(r[name]['kind'] for r in recs)),
                         causes=dict(Counter(r[name].get('cause') for r in recs if r[name].get('cause'))),
                         declined=dict(Counter(r[name].get('why') for r in recs if r[name]['kind'] == 'declined')),
                         wrong_atom_span_rules=dict(Counter(ru for r in recs for ru in r[name].get('atom_span_rules', ()))))
    print(json.dumps(out, indent=1))


def steered_causes(a, rows):
    """dk1-select's steered atoms (gold / wrong / no_exact) of a dev replay, by where a gold alias lies among the candidate
    articles (tools/dk1/select.maximal's spans): in the atom's article, in another candidate only, or in none. Dev ids only."""
    from tools.dk1 import select as SEL
    from tools.dk1.store import Store
    from tools.igc import search_steer as SS
    store = Store(a.store)
    c = Counter()
    for line in Path(a.replay).read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        assert r['id'] in rows, 'dev ids only'
        kind = r['dk1-select']['kind']
        if kind not in ('gold', 'wrong', 'no_exact'):
            continue
        x = rows[r['id']]
        keyed = SEL.keyed_spans(store, x['question'])
        arts = {str(i) for _, _, ids in SEL.maximal(keyed) for i in ids}
        gold_arts = {str(v) for v in gold_atoms(store, list(x['answer']), arts).values()}
        art = SS.article_of(SS.Atom(r['dk1-select']['atom_id'], ''))
        where = ('the atom article holds gold' if art in gold_arts else
                 'gold in another candidate only' if gold_arts else 'gold in no candidate')
        c[f"{kind} | {where} | candidates {'1' if len(arts) == 1 else '>1'} | relation words "
          f"{len(SEL.relation_terms(x['question'], [sp for sp, _, _ in keyed]))} | {x['set']}"] += 1
    print(json.dumps(dict(sorted(c.items())), indent=1))


if __name__ == '__main__':
    main()
