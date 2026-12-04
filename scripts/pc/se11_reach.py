"""SE11, 2026-12-05: the reach of a structured-fact store (Wikidata statements) for MIP-Search's live retriever, on the DEV half only
(modules master plan SE11, backlog; context SE3d). CPU only, no model, no GPU. FIXED HERE BEFORE ANY DEV TEXT, GOLD OR STATEMENT WAS
READ BY THIS SCRIPT (the dev questions and gold were read before by select.py revisions 1-3 and the SE3d scripts).

FIRST CHECK (what the rows carry; read from the files' headers, recorded in the results JSON):
  PopQA's test.tsv carries subj_id, prop_id, obj_id, s_uri, o_uri, s_wiki_title, o_wiki_title, s_aliases, o_aliases: the Wikidata
  triple (subject, property, object) the question was generated FROM, i.e. the set's own answer key. The first-pass rows carry `prop`
  (the relation's name) and `family` (prop|s_pop quartile). SimpleQA carries no Wikidata id, but its `metadata.urls` names the pages
  its answer was taken from: its answer source. So: (a) the retriever never reads any of these fields (the live path takes the
  question's text alone: Retriever.retrieve(row_id, question), select.keyed_spans(store, question)); (b) a Wikidata store keyed
  (subject, property) is PopQA's own source, so PopQA's COVERAGE is set-favoured; SimpleQA shows coverage off that source.
  Developer ruling, 2026-12-05 (after this rule was fixed; it changes the framing, not the count): a structured store IS allowed as
  the knowledge store, having the fact is the point ("where we have no data, nothing intervenes since it is not in the Engram; where
  we do, it helps. We measure how well the system helps on the questions it CAN help. Questions never seen must work together with
  MIP-Search."). So coverage (a fact held for the question's subject and relation) is reported apart from correctness on the covered
  questions; an uncovered question is "no intervention", MIP-Search's live path (SE3d), not a loss. What still holds: the lookup
  resolves subject and relation from the question text only.

THE RESOLVER (question text only; nothing of the row but `question` reaches it):
  candidates  DK1's maximal keyed spans (tools/dk1/select.keyed_spans + maximal, as SE3d): every enwiki article (dump 20231101.en)
              whose title or title base the question names. Offline there is no Wikidata label/alias table on this machine and no
              full dump is downloaded; the enwiki title is the label lookup, and each article is mapped to its Wikidata item by its
              page id (the dump's `id`) through the Wikipedia API's page props (`wikibase_item`). Fetched live (2026-12-05), cached
              under WORK/search/se11-wikidata/ (one JSON per request): Wikidata TODAY against a 2023-11 article store, labelled so.
              The fetch ROUTE changed after bf06bc2 (statements by Special:EntityData per item, no maxlag, API errors never cached:
              wbgetentities answered 429); the count rule did not. Added after the first read (advisor): the scorer-side check of
              the set's own object item (o_uri) among a pick's values, and the U_prop counts per candidate bin.
  relation    a fixed map from PopQA's 16 question templates (the set's generator, AlexTMallen/adaptive-retrieval run_model.py
              `q_templates`, keyed by the set's prop_id) to the Wikidata property each template's relation names (by the property's
              label; checked against Wikidata's English label at run time, recorded). The map is SET-SPECIFIC: it is the set's own
              wording, so its PopQA hit rate is ~100 % by construction and is no evidence; on SimpleQA it is expected to hit ~0.
              A template matches when the whole question is the template with {} a non-empty span (case kept, final '?' required).
  ladder      per question, per set and family:
              C   candidates: 0 / 1 / >1 distinct Wikidata items (articles with no item counted apart);
              U_name   exactly one candidate item (unique by name alone; what DK1 already has);
              U_prop   exactly one candidate item holds >= 1 statement of the mapped property (the one thing a structured store adds
                       over DK1's sentences: the relation told apart by property, not words);
              right    of a pick (U_name, U_prop): is it the question's entity (SCORER ONLY: the item of PopQA's s_uri, joined by the
                       dev row id; never seen by the resolver);
              atom     the pick's statements of the mapped property, best rank (preferred if any, else normal; deprecated dropped),
                       ALL given as one atom; classed against the gold aliases as SE3d: gold (a value's English label or alias holds a
                       gold alias as whole tokens), no_exact (inside, not whole), wrong (neither). An atom of more than one value is
                       counted apart ("multi"): the model would still have to choose.
              oracle   (scorer only, the set's own source) the s_uri item's statements of the property, classed the same way: the
                       circularity shown, not a retriever.
  SimpleQA    the map is set-specific, so beside it a MAP-FREE CEILING: a candidate item holds ANY statement whose rendered value
              holds the gold as whole tokens; counted over all candidates and over U_name picks. Values rendered: item -> English
              label and aliases; time -> year, and by precision 'D Month YYYY', 'Month D, YYYY', 'Month YYYY', ISO 'YYYY-MM-DD';
              quantity -> the amount without '+', and as an integer with and without thousands commas when integral; string,
              external-id, url -> as is; monolingualtext -> its text. Qualifiers are not read (SimpleQA often asks a qualifier: a
              year an award was given), so this ceiling is a lower bound of a store that reads qualifiers.

DEV ONLY (WORK/search/se3-select-split.json `dev`, 76 q). The held-out 83, the check side and the final half are not read; test.tsv
is joined on the 76 dev ids before any other column is touched, and only `s_uri` is taken. Written: counts and row ids only (no
label, value, gold or Wikidata id). Network: Wikipedia and Wikidata public APIs, page ids and item ids only leave the machine, a
generic User-Agent.

    python -I scripts/pc/se11_reach.py
"""
import os

os.environ['CUDA_VISIBLE_DEVICES'] = ''
if os.environ.get('MIP_EXPR_DEVICE') == 'cuda':
    os.environ.pop('MIP_EXPR_DEVICE')

import argparse  # noqa: E402
import csv  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import urllib.parse  # noqa: E402
import urllib.request  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc.se3_fork_read import inside, whole  # noqa: E402
from scripts.pc.se3_select_diagnose import load_half  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
UA = 'research-script/0.1 (reach count)'   # generic, no contact (private); urllib's default UA is refused by Wikimedia
BATCH = 50          # the APIs' own limit of ids per request (MediaWiki API: 50 for a client without the apihighlimits right)
PAUSE = 0.5         # seconds between uncached requests: a polite serial client (Wikimedia API etiquette: no parallel requests)

# PopQA's generator: AlexTMallen/adaptive-retrieval run_model.py q_templates (prop_id -> template), fetched 2026-12-05; the
# property is the Wikidata property whose English label names the template's relation (checked against Wikidata at run time).
TEMPLATES = {
    22: ("What is {}'s occupation?", 'P106', 'occupation'),
    218: ('In what city was {} born?', 'P19', 'place of birth'),
    91: ('What genre is {}?', 'P136', 'genre'),
    257: ('Who is the father of {}?', 'P22', 'father'),
    182: ('In what country is {}?', 'P17', 'country'),
    164: ('Who was the producer of {}?', 'P162', 'producer'),
    526: ('Who was the director of {}?', 'P57', 'director'),
    97: ('What is {} the capital of?', 'P1376', 'capital of'),
    533: ('Who was the screenwriter for {}?', 'P58', 'screenwriter'),
    639: ('Who was the composer of {}?', 'P86', 'composer'),
    472: ('What color is {}?', 'P462', 'color'),
    106: ('What is the religion of {}?', 'P140', 'religion'),
    560: ('What sport does {} play?', 'P641', 'sport'),
    484: ('Who is the author of {}?', 'P50', 'author'),
    292: ('Who is the mother of {}?', 'P25', 'mother'),
    422: ('What is the capital of {}?', 'P36', 'capital'),
}
RX = [(re.compile('^' + re.escape(t).replace(re.escape('{}'), '(.+)') + '$'), p) for t, p, _ in TEMPLATES.values()]
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def relation(question):
    q = ' '.join(question.split())
    hits = {p for rx, p in RX if rx.match(q)}
    return hits.pop() if len(hits) == 1 else None


class Api:
    def __init__(self, cache):
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.n_net = 0

    def get(self, base, params, cache=True):
        url = base + ('?' + urllib.parse.urlencode(sorted(params.items())) if params else '')
        f = self.cache / (hashlib.sha256(url.encode()).hexdigest()[:32] + '.json')
        if cache and f.exists():
            return json.loads(f.read_text(encoding='utf-8'))
        for i in range(6):
            try:
                time.sleep(PAUSE)
                req = urllib.request.Request(url, headers={'User-Agent': UA})
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.loads(r.read().decode('utf-8'))
            except Exception:   # noqa: BLE001  network: retried, then raised
                if i == 5:
                    raise
                time.sleep(2 ** i)
                continue
            if 'error' in data:   # an API error is never cached and never read as an answer
                if i == 5:
                    raise SystemExit(f'API error {data["error"].get("code")}')
                time.sleep(5 * (i + 1))
                continue
            break
        self.n_net += 1
        if cache:
            f.write_text(json.dumps(data), encoding='utf-8')
        return data

    def items_of_pages(self, pageids):
        out = {}
        ids = sorted(set(pageids), key=int)
        for i in range(0, len(ids), BATCH):
            d = self.get('https://en.wikipedia.org/w/api.php', dict(action='query', prop='pageprops', ppprop='wikibase_item',
                                                                   pageids='|'.join(ids[i:i + BATCH]), format='json'))
            for k, v in d.get('query', {}).get('pages', {}).items():
                q = v.get('pageprops', {}).get('wikibase_item')
                if q:
                    out[str(k)] = q
        return out

    def entities(self, qids, props, languages='en'):
        """{id: entity} by Special:EntityData/<id>.json, one request an entity (the API's wbgetentities answers this client 429;
        EntityData is Wikidata's documented linked-data route, served through its cache). Each entity is cached trimmed to what
        this script reads: English labels and aliases, and every statement's rank and main-snak datavalue. A redirected id is
        stored under the id asked."""
        out = {}
        for q in sorted(set(qids)):
            f = self.cache / f'entity-{q}.json'
            if not f.exists():
                d = self.get(f'https://www.wikidata.org/wiki/Special:EntityData/{q}.json', {}, cache=False)
                ents = d.get('entities', {})
                e = ents.get(q) or (next(iter(ents.values())) if len(ents) == 1 else {})
                t = dict(labels={k: v for k, v in e.get('labels', {}).items() if k == 'en'},
                         aliases={k: v for k, v in e.get('aliases', {}).items() if k == 'en'},
                         claims={p: [dict(rank=s.get('rank'), mainsnak=dict(snaktype=s.get('mainsnak', {}).get('snaktype'),
                                                                             datavalue=s.get('mainsnak', {}).get('datavalue', {})))
                                     for s in sl] for p, sl in e.get('claims', {}).items()})
                f.write_text(json.dumps(t), encoding='utf-8')
            out[q] = json.loads(f.read_text(encoding='utf-8'))
        return out


def best(stmts):
    s = [x for x in stmts if x.get('rank') != 'deprecated' and x.get('mainsnak', {}).get('snaktype') == 'value']
    pref = [x for x in s if x.get('rank') == 'preferred']
    return pref or s


def renders(dv, names):
    """Every string a datavalue is rendered as (see the docstring)."""
    t, v = dv.get('type'), dv.get('value')
    if t == 'wikibase-entityid':
        return names.get(v.get('id'), [])
    if t == 'time':
        m = re.match(r'([+-])(\d+)-(\d\d)-(\d\d)', v.get('time', ''))
        if not m:
            return []
        y, mo, d, p = int(m.group(2)), int(m.group(3)), int(m.group(4)), v.get('precision', 0)
        out = [str(y)]
        if p >= 10 and 1 <= mo <= 12:
            out.append(f'{MONTHS[mo - 1]} {y}')
        if p >= 11 and 1 <= mo <= 12 and d:
            out += [f'{d} {MONTHS[mo - 1]} {y}', f'{MONTHS[mo - 1]} {d}, {y}', f'{y:04d}-{mo:02d}-{d:02d}']
        return out
    if t == 'quantity':
        a = str(v.get('amount', '')).lstrip('+')
        out = [a]
        try:
            f = float(a)
            if f == int(f):
                out += [str(int(f)), f'{int(f):,}']
        except ValueError:
            pass
        return out
    if t == 'monolingualtext':
        return [v.get('text', '')]
    if t == 'string':
        return [v]
    return []


def klass(strings, aliases):
    if any(whole(s, a) for s in strings for a in aliases):
        return 'gold'
    if any(inside(s, a) for s in strings for a in aliases):
        return 'no_exact'
    return 'wrong'


def atom_class(stmts, aliases, names):
    vals = [renders(x['mainsnak']['datavalue'], names) for x in stmts]
    ks = [klass(v, aliases) for v in vals]
    k = 'gold' if 'gold' in ks else 'no_exact' if 'no_exact' in ks else 'wrong'
    return k, len(vals)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', default=str(WORK / 'search/se3-select-split.json'))
    ap.add_argument('--rows', default=str(WORK / 'sets-rows/search/first-pass.jsonl'))
    ap.add_argument('--popqa', default=str(WORK / 'sets/popqa/test.tsv'))
    ap.add_argument('--store', default=str(WORK / 'wiki/dk1-store'))
    ap.add_argument('--cache', default=str(WORK / 'search/se11-wikidata'))
    ap.add_argument('--out', default=str(ROOT / 'results/modules-1201/se11-structured-reach-dev.json'))
    a = ap.parse_args()
    from tools.dk1 import select as SEL
    from tools.dk1.store import Store
    rows = load_half(a.split, a.rows, 'dev')
    dev_ids = {x['id'] for x in rows}
    store = Store(a.store)
    api = Api(a.cache)

    # resolver side: the question's text only
    res = {}
    for x in rows:
        q = x['question']
        mx = SEL.maximal(SEL.keyed_spans(store, q))
        res[x['id']] = dict(pages=sorted({str(i) for _, _, ids in mx for i in ids}, key=int), prop=relation(q))
    page_item = api.items_of_pages([p for r in res.values() for p in r['pages']])
    for r in res.values():
        r['items'] = sorted({page_item[p] for p in r['pages'] if p in page_item})
        r['pages_without_item'] = sum(p not in page_item for p in r['pages'])

    # scorer side: PopQA's s_uri joined on the dev ids first, nothing else of test.tsv taken
    # (added after the first read, 2026-12-05, advisor: the object check below; o_uri is scorer side like s_uri)
    truth, truth_o = {}, {}
    with open(a.popqa, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            rid = 'popqa-' + r['id']
            if rid in dev_ids:
                truth[rid] = r['s_uri'].rsplit('/', 1)[-1]
                truth_o[rid] = r['o_uri'].rsplit('/', 1)[-1]
    assert all(x['id'] in truth for x in rows if x['set'] == 'popqa')

    claims = api.entities({q for r in res.values() for q in r['items']} | set(truth.values()), 'claims')
    plabels = api.entities({p for _, p, _ in TEMPLATES.values()}, 'labels')
    label_check = {p: plabels.get(p, {}).get('labels', {}).get('en', {}).get('value') == lab for _, p, lab in TEMPLATES.values()}

    def stmts(q, p):
        return best(claims.get(q, {}).get('claims', {}).get(p, []))

    # object items to name: values of the mapped property (PopQA), every item value of a SimpleQA candidate (map-free ceiling)
    objs = set()
    for x in rows:
        r = res[x['id']]
        qs = r['items'] + ([truth[x['id']]] if x['id'] in truth else [])
        for q in qs:
            ps = [r['prop']] if r['prop'] else []   # the oracle's property is the mapped one too
            if x['set'] == 'simpleqa':
                ps = list(claims.get(q, {}).get('claims', {}))
            for p in ps:
                for s in best(claims.get(q, {}).get('claims', {}).get(p, [])):
                    dv = s['mainsnak'].get('datavalue', {})
                    if dv.get('type') == 'wikibase-entityid' and 'id' in dv.get('value', {}):
                        objs.add(dv['value']['id'])
    print('candidate items', len(claims), 'object items to name', len(objs), file=sys.stderr, flush=True)
    ents = api.entities(objs, 'labels|aliases')
    names = {k: [v.get('labels', {}).get('en', {}).get('value', '')] + [y['value'] for y in v.get('aliases', {}).get('en', [])]
             for k, v in ents.items()}

    C = defaultdict(Counter)
    per_q = []
    for x in rows:
        rid, st, fam, al = x['id'], x['set'], x['family'], list(x['answer'])
        r = res[rid]
        items, p = r['items'], r['prop']
        rec = dict(id=rid, set=st, family=fam)
        n = len(items)
        rec['C'] = '0' if n == 0 else '1' if n == 1 else '>1'
        rec['relation_mapped'] = bool(p)
        rec['pages_without_item'] = r['pages_without_item']
        right = truth.get(rid)
        if right:
            rec['right_among_candidates'] = right in items
        picks = {}
        if n == 1:
            picks['U_name'] = items[0]
        if p:
            holders = [q for q in items if stmts(q, p)]
            rec['holders_of_property'] = '0' if not holders else '1' if len(holders) == 1 else '>1'
            if len(holders) == 1:
                picks['U_prop'] = holders[0]
        for k, q in picks.items():
            d = dict()
            if right:
                d['right'] = q == right
            if p:
                ss = stmts(q, p)
                if ss:
                    d['atom'], nv = atom_class(ss, al, names)
                    d['multi'] = nv > 1
                else:
                    d['atom'] = 'no_statement'
                if rid in truth_o:   # scorer only: is the set's own object item among the pick's values of the property
                    ids = lambda sl: {s['mainsnak'].get('datavalue', {}).get('value', {}).get('id') for s in sl  # noqa: E731
                                      if isinstance(s['mainsnak'].get('datavalue', {}).get('value'), dict)}
                    allp = claims.get(q, {}).get('claims', {}).get(p, [])
                    o = truth_o[rid]
                    d['set_object'] = ('at best rank' if o in ids(best(allp)) else
                                       'at a lower rank only' if o in ids([s for s in allp if s.get('mainsnak', {}).get('datavalue')])
                                       else 'absent')
            rec[k] = d
        if right and p:
            ss = stmts(right, p)
            rec['oracle'] = atom_class(ss, al, names)[0] if ss else 'no_statement'
        if st == 'simpleqa':
            def any_gold(q):
                for pp, sl in claims.get(q, {}).get('claims', {}).items():
                    for s in best(sl):
                        if klass(renders(s['mainsnak'].get('datavalue', {}), names), al) == 'gold':
                            return True
                return False
            rec['mapfree_any_candidate'] = any(any_gold(q) for q in items)
            rec['mapfree_U_name'] = n == 1 and any_gold(items[0])
        per_q.append(rec)
        for key in (st, f'{st} | {fam.split("|")[0]}'):
            c = C[key]
            c['q'] += 1
            c['C ' + rec['C']] += 1
            c['relation mapped'] += rec['relation_mapped']
            c['candidate pages with no Wikidata item'] += rec['pages_without_item']
            if right:
                c['right entity among candidates'] += rec['right_among_candidates']
                c['oracle (s_uri item, scorer only) ' + rec.get('oracle', 'no_map')] += 1
            if p:
                c['holders of the property ' + rec['holders_of_property']] += 1
            for k in ('U_name', 'U_prop'):
                if k in rec:
                    c[k] += 1
                    if 'right' in rec[k]:
                        c[f'{k} right entity' if rec[k]['right'] else f'{k} WRONG entity'] += 1
                    if 'atom' in rec[k]:
                        c[f'{k} atom {rec[k]["atom"]}'] += 1
                        c[f'{k} atom multi-valued'] += rec[k].get('multi', False)
                        if right and rec[k]['atom'] == 'gold' and not rec[k]['right']:
                            c[f'{k} atom gold from a wrong entity'] += 1
                    if 'set_object' in rec[k]:
                        c[f'{k} atom {rec[k].get("atom")} | set object {rec[k]["set_object"]}'] += 1
            if 'U_prop' in rec:
                b = rec['C']
                c[f'U_prop from C {b}'] += 1
                if 'right' in rec['U_prop']:
                    c[f'U_prop from C {b} right entity'] += rec['U_prop']['right']
                c[f'U_prop from C {b} atom {rec["U_prop"].get("atom")}'] += 1
            if st == 'simpleqa':
                c['map-free: a candidate holds a statement with the gold'] += rec['mapfree_any_candidate']
                c['map-free: U_name pick holds a statement with the gold'] += rec['mapfree_U_name']
    out = dict(
        plan='docs/plans/2026-12-02-modules-master-plan.md SE11 (backlog; 2026-12-05 reach count)',
        script='scripts/pc/se11_reach.py',
        half='dev (76 q: PopQA 56, SimpleQA 20; read before by select.py revisions 1-3 and the SE3d scripts)',
        sides_read=dict(dev=76, held_out=0, check=0, final=0),
        first_check=dict(
            popqa_tsv_columns='id subj prop obj subj_id prop_id obj_id s_aliases o_aliases s_uri o_uri s_wiki_title o_wiki_title '
                              's_pop o_pop question possible_answers: the Wikidata triple the question was generated from',
            first_pass_row_keys_popqa='answer family half id prop question s_pop s_pop_quartile seed set side suite',
            first_pass_row_keys_simpleqa='answer answer_type family half id question seed set side suite topic',
            simpleqa_metadata_keys='answer_type topic urls (urls: the pages the answer was taken from)',
            consequence='a Wikidata (subject, property) store is PopQA\'s own source, so PopQA coverage is set-favoured; '
                        'SimpleQA shows coverage off that source; the resolver reads the question text only',
            ruling_2026_12_05='a structured store is allowed as the knowledge store; coverage reported apart from '
                              'correctness on covered q; uncovered q = no intervention (MIP-Search live path)'),
        sources=dict(candidates='DK1 store (enwiki 20231101.en) maximal keyed spans', page_to_item='Wikipedia API pageprops '
                     'wikibase_item, live 2026-12-05', statements='Wikidata Special:EntityData per item, live 2026-12-05 (Wikidata today against '
                     'a 2023-11 article store)', templates='AlexTMallen/adaptive-retrieval run_model.py q_templates (16)',
                     property_label_check=label_check),
        network_requests_this_run=api.n_net,
        network_requests_first_full_run=2440,
        counts={k: dict(sorted(v.items())) for k, v in sorted(C.items())},
        per_question=per_q,
    )
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    for k in ('popqa', 'simpleqa'):
        print(k, json.dumps(out['counts'][k], indent=0))
    print('labels ok', label_check, 'net', api.n_net)


if __name__ == '__main__':
    main()
