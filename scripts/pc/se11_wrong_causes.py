"""SE11, 2026-12-05: the failing step of each COVERED wrong atom of the set-free dev recount (scripts/pc/se11_setfree.py,
results/modules-1201/se11-setfree-dev.json), SCORER SIDE, after the count. Reading only: no rule of se11_setfree changes, no dev
count is redone; the picks are recomputed with se11_setfree's own frozen functions for these rows alone (the same cached store),
and the held-out half is not touched. CPU only.

For each covered wrong row (2 PopQA, 3 SimpleQA), the first step that fails, in the lookup's order:
  entity     the pick is not the question's thing. PopQA: not the item of `s_uri`. SimpleQA: not the item of an en.wikipedia page
             named in `metadata.urls` (a source page of the answer; a source-page test, not a full entity check).
  relation   the pick is the right entity and its matched property holds no gold, but another property of the pick does (whole tokens).
  value      the pick is the right entity and no property of it holds the gold at the store's date (the store and the set's key
             disagree, or the store lacks the fact).
  scoring    the matched property's value holds the gold by the set's normalisation (tools/igc/suite_score.normalize_answer equal)
             though not as whole tokens: the whole-token rule, not the lookup.
Also recorded (PopQA): where the set's own object item (`o_uri`) stands on the subject at the date: property label and rank, or
absent. For a wrong entity (SimpleQA): whether a source-page item is among the candidates and whether it holds the gold under the
matched property.
Names of item values: the store's (as of 2023-11-01) for the matched property; for the other properties, the 2026-12-05 cache of
the first count (scripts/pc/se11_reach.py, Special:EntityData, current) where it holds them, else not named (a lower bound on
`relation`). Written: ids, property labels, ranks, step names, booleans; no value, gold or Wikidata id.

    python -I scripts/pc/se11_wrong_causes.py
"""
import os

os.environ['CUDA_VISIBLE_DEVICES'] = ''

import csv  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc import se11_setfree as SF  # noqa: E402
from scripts.pc.se11_reach import best, klass, renders  # noqa: E402

WORK = SF.WORK
OLD_CACHE = WORK / 'search/se11-wikidata'


def old_names(qid):
    f = OLD_CACHE / f'entity-{qid}.json'
    if not f.exists():
        return None
    e = json.loads(f.read_text(encoding='utf-8'))
    return [n for n in SF.entity_names(e) if n]


def main():
    from tools.dk1.store import Store
    from tools.igc.suite_score import normalize_answer
    res = json.loads((ROOT / 'results/modules-1201/se11-setfree-dev.json').read_text(encoding='utf-8'))
    wrong = [r for r in res['per_question'] if r['status'] == 'covered' and r.get('atom') == 'wrong']
    want = {r['id'] for r in wrong}
    rows = {x['id']: x for x in SF.load_rows(str(WORK / 'search/se3-select-split.json'),
                                             str(WORK / 'sets-rows/search/first-pass.jsonl'), 'dev') if x['id'] in want}
    SEL = SF._sel()
    store = Store(str(WORK / 'wiki/dk1-store'))
    api = SF.Api(WORK / 'search/se11-wikidata-20231101')
    pn = api.property_names()
    truth_s, truth_o = {}, {}
    with open(WORK / 'sets/popqa/test.tsv', encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            k = 'popqa-' + r['id']
            if k in want:
                truth_s[k], truth_o[k] = r['s_uri'].rsplit('/', 1)[-1], r['o_uri'].rsplit('/', 1)[-1]
    sq_idx = {int(k.split('-', 1)[1]): k for k in want if k.startswith('simpleqa-')}
    titles = SF.simpleqa_wiki_titles(str(WORK / 'sets/simpleqa_openai/simple_qa_test_set.csv'), set(sq_idx))
    t_item = api.items_of_titles([t for ts in titles.values() for t in ts])
    truth_sq = {sq_idx[i]: sorted({t_item[t] for t in ts if t in t_item}) for i, ts in titles.items()}

    def label(p):
        return (pn.get(p) or {}).get('labels', {}).get('en', {}).get('value', '?')

    out = []
    for r in wrong:
        x = rows[r['id']]
        q, al = x['question'], list(x['answer'])
        mx = SEL.maximal(SEL.keyed_spans(store, q))
        pages = sorted({str(i) for _, _, ii in mx for i in ii}, key=int)
        pi = api.items_of_pages(pages)
        items = sorted({pi[p] for p in pages if p in pi})
        ents = {**api.snapshots(items)}
        props = {p for e in ents.values() if e for p in e.get('claims', {})}
        ents.update({p: pn.get(p) for p in props})
        status, pick = SF.decide(frozenset(SEL.relation_terms(q, [s for s, _, _ in mx])), SF.answer_type(q), items, ents)
        assert status == 'covered' and label(pick[1]) == r['relation'], r['id']   # the frozen rule gives the same pick
        item, prop, ss = pick
        e = ents[item]

        def holds_gold(ent, p, snap_names):
            for s in best(ent['claims'].get(p, [])):
                dv = s['mainsnak'].get('datavalue', {})
                nm = snap_names
                if dv.get('type') == 'wikibase-entityid':
                    i = dv.get('value', {}).get('id')
                    nm = {i: (snap_names or {}).get(i) or old_names(i) or []}
                if klass(renders(dv, nm or {}), al) == 'gold':
                    return True
            return False

        vals = [s['mainsnak'].get('datavalue', {}) for s in ss]
        objs = [v['value']['id'] for v in vals if v.get('type') == 'wikibase-entityid']
        snap_names = {k: [n for n in SF.entity_names(v) if n] for k, v in api.snapshots(objs).items() if v}
        rendered = [s for v in vals for s in renders(v, snap_names)]
        norm_eq = any(normalize_answer(s) == normalize_answer(a) for s in rendered for a in al)
        rec = dict(id=r['id'], set=x['set'], relation=r['relation'])
        if x['set'] == 'popqa':
            right = item == truth_s[r['id']]
            where = []
            for p, sl in e['claims'].items():
                for s in sl:
                    v = s['mainsnak'].get('datavalue', {}).get('value')
                    if isinstance(v, dict) and v.get('id') == truth_o[r['id']]:
                        where.append(dict(property=label(p), rank=s.get('rank')))
            rec['set_object_on_subject_at_date'] = where or 'absent'
        else:
            src = truth_sq.get(r['id'], [])
            right = item in src if src else None
            rec['source_page_items'] = len(src)
            rec['source_item_among_candidates'] = any(s in items for s in src)
            src_hold = False
            for s_item in src:
                se = api.snapshot(s_item)
                if se and holds_gold(se, prop, None):
                    src_hold = True
            rec['source_item_holds_gold_under_matched_property'] = src_hold
        rec['entity'] = 'right' if right else 'not judged' if right is None else 'wrong'
        other = sorted({label(p) for p in e['claims'] if p != prop and holds_gold(e, p, None)})
        rec['gold_under_another_property_of_pick'] = other
        rec['matched_value_equal_by_set_normalisation'] = norm_eq
        if right is False:
            step = 'entity'
        elif norm_eq:
            step = 'scoring'
        elif other:
            step = 'relation'
        else:
            step = 'value'
        rec['failing_step'] = step
        out.append(rec)
    path = ROOT / 'results/modules-1201/se11-setfree-dev-wrong-causes.json'
    path.write_text(json.dumps(dict(script='scripts/pc/se11_wrong_causes.py', of='results/modules-1201/se11-setfree-dev.json',
                                    note='scorer side, after the count; no rule changed; held-out not read',
                                    network_requests=api.n_net, rows=out), indent=1, ensure_ascii=False) + '\n',
                    encoding='utf-8', newline='\n')
    for rec in out:
        print(json.dumps(rec, ensure_ascii=False))
    print('net', api.n_net)


if __name__ == '__main__':
    main()
