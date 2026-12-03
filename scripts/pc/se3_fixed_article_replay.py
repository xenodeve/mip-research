"""SE3's live arm with the article fixed (modules master plan SE3, DK2): what the live DK1 extractor steers at each of the 55
own-article forks of SE2's bank (38 questions) when its article is the one the question names. CPU only, no model, no server;
tune side only.

Why: the live-retriever replay (results/modules-1201/se3-live-retriever-replay.json, 2026-12-03) found the live retriever steers
a wrong atom on 47 of 55 own-article forks mostly because it returns the wrong article; R1 (the atom's article keyed by a question
span, THE RULE `subject` of 2026-12-02, no gold) declined 42 of the 47. This replay asks the next question: with the article fixed
by that same subject rule, does the live extractor pick a sentence that holds the fact? That is the live arm's reach.

THE RULE, stated here before the first run (2026-12-03); nothing in it reads the gold:
  own        the union of the article ids the question's spans key (scripts/pc/se3_oracle_facts.subjects: DK1's question_spans
             matched to the store's title keys), every span and every article it keys pooled into one set (decided before any
             result was read: R1's own set, so a fork R1 keeps sees the same articles here).
  retrieve   DK1's own query, restricted to those articles: store.bm25(question, DK1_FETCH, subject_only=True, articles=own), the
             first atom that is no heading (DK1Retriever._retrieve with the article filter; the oracle's `require` (gold) is NOT used).
  extract    search_steer.extract(form fact_line), then fork_probe.search_fact's checks: the rule of voice and markup on the line
             and the atom, and the channel's spelling check (token_trie.ValueDag over vocab_pieces of the run's tokenizer, as
             se3_live_retriever_replay builds it).
  declined   no span keys a title (`no subject span`), nothing retrieved in the own articles, the rule of voice, or the spelling.
  classify   scripts/pc/se3_fork_read.whole (gold: a gold alias as a whole-token run), inside (no_exact), else wrong.
Sanity: on a fork the live replay's R1 kept (live atom's article in own), the fixed-article atom must equal the live atom (a
filter adds 0 to the BM25 score, so the best own non-heading atom is the live top); a difference is reported, not hidden.

Printed and written: ids, counts and booleans only (no question, alias, atom text or title).

    python -I scripts/pc/se3_fixed_article_replay.py [--bank WORK/search/se3-bank-se2-own.jsonl] [--live-progress ...]
"""
import os

os.environ['CUDA_VISIBLE_DEVICES'] = ''   # CPU only
if os.environ.get('MIP_EXPR_DEVICE') == 'cuda':
    os.environ.pop('MIP_EXPR_DEVICE')

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc import search_rows  # noqa: E402
from scripts.pc import se3_oracle_facts as OF  # noqa: E402
from scripts.pc.se3_live_retriever_replay import classify, fork_key  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
KINDS = ('gold', 'no_exact', 'wrong', 'declined')


def fixed_atoms(store, question, own):
    """DK1Retriever._retrieve with the article filter: [Atom] of the own articles, headings skipped, best first."""
    import pyarrow.dataset as ds
    from tools.igc import search_steer as SS
    hits = store.bm25(question, SS.DK1_FETCH, subject_only=True, articles=sorted(own))
    if not hits:
        return []
    tab = store.atoms.to_table(columns=['atom_id', 'text', 'source_url', 'char_span', 'is_heading'],
                               filter=ds.field('atom_id').isin([h[0] for h in hits]))
    rows = {r['atom_id']: r for r in tab.to_pylist()}
    out = []
    for aid, score in hits:
        r = rows.get(aid)
        if r is None or r['is_heading']:
            continue
        out.append(SS.Atom(aid, r['text'], r['source_url'], list(r['char_span']) if r['char_span'] is not None else None, score))
    return out


def replay_one(row, store, spell):
    from tools.igc import search_steer as SS
    q = row.get('question') or ''
    subj = OF.subjects(store, q)
    own = {str(a) for _, _, ids in subj for a in ids}
    if not own:
        return dict(kind='declined', why='no subject span', own_articles=0)
    atom, line = SS.extract(fixed_atoms(store, q, own), q, 'fact_line')
    if atom is None:
        return dict(kind='declined', why='nothing retrieved in the own articles', own_articles=len(own))
    bad = SS.voice_breaks(line) + SS.voice_breaks(str(atom.text))
    if bad:
        return dict(kind='declined', why='the rule of voice (' + ', '.join(sorted({k for k, _ in bad})) + ')', own_articles=len(own),
                    atom_id=atom.atom_id)
    if not spell(line + '\n'):
        return dict(kind='declined', why='the channel cannot spell the line', own_articles=len(own), atom_id=atom.atom_id)
    aliases = row['answer']
    assert isinstance(aliases, list) and all(isinstance(a, str) for a in aliases)
    return dict(kind=classify(line, aliases), own_articles=len(own), atom_id=atom.atom_id)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bank', default=str(WORK / 'search/se3-bank-se2-own.jsonl'))
    ap.add_argument('--store', default=str(WORK / 'wiki/dk1-store'))
    ap.add_argument('--model', default=str(WORK / 'q4b-hf'))
    ap.add_argument('--live-progress', default=str(WORK / 'search/se3-live-retriever-replay.progress.jsonl'))
    ap.add_argument('--out', default=str(WORK / 'search/se3-fixed-article-replay.jsonl'))
    a = ap.parse_args()
    if ROOT in Path(a.out).resolve().parents:
        raise SystemExit('per-fork output is written outside the repository')
    began = time.monotonic()
    rows = []
    for line in Path(a.bank).read_text(encoding='utf-8').splitlines():
        if line.strip():
            x = json.loads(line)
            assert search_rows.side(x['id']) == 'tune' == x.get('side'), 'tune side only'
            assert x.get('oracle_tier') == 'own article'
            rows.append(x)
    live = {}
    for line in Path(a.live_progress).read_text(encoding='utf-8').splitlines():
        if line.strip():
            y = json.loads(line)
            live[y['key']] = y

    from transformers import AutoTokenizer
    from tools.dk1.store import Store
    from tools.igc.token_trie import ValueDag, vocab_pieces
    tok = AutoTokenizer.from_pretrained(a.model)
    pieces = vocab_pieces(tok)
    spell = lambda t: ValueDag.build(t, pieces) is not None  # noqa: E731
    store = Store(a.store)
    recs = []
    for x in rows:
        k = fork_key(x)
        res = replay_one(x, store, spell)
        lv = live.get(k, {})
        recs.append(dict(key=k, id=x['id'], sample=x['sample'], right=bool(x.get('right')), live_kind=lv.get('kind'),
                         live_r1=(lv.get('keep') or {}).get('R1_own_article'), live_atom_same=(res.get('atom_id') == lv.get('atom_id')
                                                                                                 if res.get('atom_id') else None), **res))
    Path(a.out).write_text(''.join(json.dumps(r) + '\n' for r in recs), encoding='utf-8')

    def cell(sel):
        return dict(forks=len(sel), questions=len({y['id'] for y in sel}))

    out = dict(forks=len(recs), questions=len({y['id'] for y in recs}),
               reach={kd: cell([y for y in recs if y['kind'] == kd]) for kd in KINDS},
               declined_by={w: cell([y for y in recs if y.get('why') == w]) for w in sorted({y.get('why') for y in recs if y.get('why')})},
               by_live=({f'{lk}->{kd}': cell([y for y in recs if y['live_kind'] == lk and y['kind'] == kd])
                         for lk in ('gold', 'wrong') for kd in KINDS}),
               live_R1_kept=dict(all=cell([y for y in recs if y['live_r1']]),
                                 same_atom=cell([y for y in recs if y['live_r1'] and y['live_atom_same']]),
                                 ids_atom_differs=sorted(y['key'] for y in recs if y['live_r1'] and y['live_atom_same'] is False)),
               live_R1_declined={kd: cell([y for y in recs if y['live_r1'] is False and y['kind'] == kd]) for kd in KINDS},
               gold_on_rule_wrong_forks=cell([y for y in recs if y['kind'] == 'gold' and not y['right']]),
               rule_wrong_forks=cell([y for y in recs if not y['right']]),
               own_articles=dict(Counter(y['own_articles'] for y in recs)),
               ids={kd: sorted(y['key'] for y in recs if y['kind'] == kd) for kd in KINDS},
               seconds=round(time.monotonic() - began, 1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
