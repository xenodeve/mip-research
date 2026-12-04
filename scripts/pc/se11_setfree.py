"""SE11, second step, 2026-12-05: a SET-FREE relation map over a Wikidata statement store PINNED to DK1's date, counted ONCE on the
DEV half (76 q), then the held-out 83 ONCE only if the dev gate passes (modules master plan SE11; context SE3d). CPU only, no
model, no GPU. THE RULES BELOW WERE FIXED AND COMMITTED BEFORE ANY DEV STATEMENT OR COUNT OF THIS SCRIPT WAS READ. They are
written from the case, not from the 4 wrong atoms of the first count (scripts/pc/se11_reach.py, kept unchanged as that record);
the dev questions and gold were read before (select.py revisions 1-3, the SE3d scripts, se11_reach.py: this is dev's fifth read
and its one recount; no tuning round follows it). A crash fix between the first start and the counts is not a rule change and is
named in the report if it happens.

THE CASE (no set's wording): a question asks one relation of one thing. The thing is named by words of the question; the relation
by the question's other words. A statement store keyed (item, property) holds the fact when exactly one thing the question's words
name holds exactly one value of a property whose name the question's words state.

1. STORE, PINNED (rule 2). Every entity (item or property) is read as of 2023-11-01T00:00:00Z, the date of DK1's article store
   (enwiki dump 20231101.en): the Wikidata API's last revision at or before that time,
     action=query & prop=revisions & titles=<Qn | Property:Pn> & rvlimit=1 & rvstart=2023-11-01T00:00:00Z & rvdir=older
     & rvprop=ids|timestamp|content & rvslots=main
   (one title a request: the API allows rvstart with one page only). The revision's content is the entity JSON (same claim, rank
   and datavalue shape as Special:EntityData; checked on items no row names). An entity with no revision before the date (created
   later) or a missing page is ABSENT from the store: cached as absent (an answer, not an error). A redirect at that date is
   followed once, as of the same date. API errors and HTTP errors are never cached; 429 waits for Retry-After (else 2^i s).
   Not pinned, stated: the enwiki page -> item map (Wikipedia page props, live 2026-12-05; the page ids are the dump's), and the
   scorer's truth (PopQA's s_uri / o_uri as the set gives them; SimpleQA's metadata urls mapped by live page props).
   No dump is downloaded.
   AMENDED 2026-12-05 after the first start, which read nothing (it stopped inside the first item request: no statement, no
   count was read; the cache held only page-prop answers): Wikidata's api.php answers this client 429 after ~10 quick requests
   (Retry-After 15 s), so (a) a 429 is waited for as told, up to MAX_429 times a request, never cached; (b) the PROPERTY NAMES
   (English label, aliases, datatype: the matcher's vocabulary, not a stored fact) come from ONE query of the public SPARQL
   endpoint, CURRENT (2026-12-05), not as of the date: per-property revisions would cost one rate-limited request each. The
   statements (the store's facts) and the object items' names stay pinned to 2023-11-01. Nothing else changed.
2. CANDIDATES (as se11_reach.py, question text only): DK1's maximal keyed spans (tools/dk1/select.keyed_spans + maximal) ->
   enwiki page ids -> Wikidata items; an item absent at the date is no candidate.
3. RELATION MAP, SET-FREE (rule 1). The property list: every property of which a candidate item holds a statement at the date
   (the candidates' own claims; no list of properties is written by hand, no PopQA template, no row's prop or family is read).
   Each property's English label and English aliases (current, see the amendment of rule 1) are its NAMES. Words: tools/dk1/select.words (lower case, the
   Snowball English stemmer) less select.closed() (the closed classes of English grammar), both UNCHANGED, no new stop word.
     R            = select.relation_terms(question, the maximal keyed spans): the question's open-class words that are not words of
                    a subject span.
     a name of P  matches when its open-class word set L is non-empty and L is a subset of R (every word of the name stands
                    among the question's relation words; the question may hold more words). A name with no open-class word matches
                    nothing.
     score(P)     = the largest |L| over P's matching names (the more of the relation the property's name states, the more
                    specific; a tie is not broken).
     answer type  from the question's first interrogative word (raw lower-case tokens [a-z0-9]+), by English grammar alone:
                    who / whom / whose / where -> the property's datatype must be wikibase-item;
                    when -> time;  how many / how much -> quantity;
                    what / which + a time noun (year, years, date, day, month, decade, century) -> time;
                    what / which + any other word that is not in select.CLOSED (an open noun: "what city") -> anything but time;
                    otherwise (what is, which was, why, how + other, no interrogative) -> no constraint.
                    A property whose datatype the answer type excludes does not match.
4. THE PICK. pairs = every (candidate item, matched property) where the item holds >= 1 best-rank statement of it (best rank:
   preferred if any, else normal; deprecated and no-value / some-value dropped). Keep the pairs of the highest score. Exactly one
   pair left: the pick. None: `no holder` (`no relation word` when R is empty, `no property name matches` when nothing matched).
   Several: `several pairs` (split: several items / one item several properties). Declined is uncovered: no intervention.
5. SEVERAL VALUES (rule 4). The pick's best-rank values (distinct by the datavalue) number exactly one: covered. More: uncovered
   (`several values`), no intervention; its atom is still classed, scorer side, to report the gold this rule costs.
6. ENTITY CHECK (rule 3). None exists here from the question text and the store alone beyond the pick rule itself: a question
   that names a thing by a name two things share, with no other attribute of the thing in its words, cannot be told apart by any
   store; "the one candidate that holds the property" is not an entity check and is not called one. Every table splits gold by
   right entity / wrong entity, judged SCORER SIDE ONLY: PopQA, the pick is the item of the row's s_uri; SimpleQA, the pick is the
   item of an en.wikipedia page named in the row's metadata urls (a source page of the answer; no such url: `not judged`).
7. SCORING (rule 5; the alias gap settled on the scoring side only, never in the lookup). A value's strings: an item -> its English
   label and aliases at the date; a time -> year, and by precision 'D Month YYYY', 'Month D, YYYY', 'Month YYYY', 'YYYY-MM-DD';
   a quantity -> its amount without '+', as an integer with and without thousands commas when integral; string, external-id, url
   as is; monolingualtext its text (se11_reach.renders). Atom class: gold (a string holds a gold alias as whole tokens; PopQA also
   when the value IS the set's own object item, o_uri: the set's answer key, scorer side, counted apart as `gold by the set's
   object only`), no_exact (a gold alias inside a string, not whole), wrong (neither). The API reader (tools/igc/answer_check.py)
   is not used: it needs the key file this run must not open; SimpleQA is scored by whole tokens only.
8. GATE (as SE3d), on dev, over COVERED questions: 0 wrong atoms, 0 no_exact, >= 10 gold atoms of the RIGHT entity. A gold atom of
   a wrong entity (a coincidence) does not count toward the 10 and is reported apart; a gold of SimpleQA `not judged` does not
   count toward the 10 either. Gate passed -> the held-out 83 once (`--half held_out`, which refuses unless the dev results file
   records the gate passed); no code change between the two.

Written: counts, row ids, the set and family, and relation keys by PROPERTY LABEL only (no value, no gold, no answer label, no
Wikidata id). Network: Wikipedia and Wikidata public APIs, a generic User-Agent, page ids / titles / entity ids only leave the
machine, serial with a pause.

    python -I scripts/pc/se11_setfree.py                 # dev
    python -I scripts/pc/se11_setfree.py --half held_out # only after the dev gate passed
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
import urllib.error  # noqa: E402
import urllib.parse  # noqa: E402
import urllib.request  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc.se11_reach import best, klass, renders  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
UA = 'research-script/0.1 (reach count)'   # generic, no contact (private)
BATCH = 50          # MediaWiki API: 50 ids a request for a client without apihighlimits
PAUSE = 0.5         # seconds between uncached requests: a polite serial client (Wikimedia API etiquette)
AS_OF = '2023-11-01T00:00:00Z'   # DK1's store: enwiki dump 20231101.en
TIME_NOUNS = frozenset('year years date day month decade century'.split())   # English nouns naming a time point or span
WD_API = 'https://www.wikidata.org/w/api.php'
WP_API = 'https://en.wikipedia.org/w/api.php'
SPARQL = 'https://query.wikidata.org/sparql'
MAX_429 = 200       # waits on 429 for one request before giving up (each Retry-After, ~15 s): a slow server is waited for
PROPS_QUERY = ('SELECT ?p ?type ?label (GROUP_CONCAT(?alias; separator="\u001f") AS ?aliases) WHERE { ?p a wikibase:Property; '
               'wikibase:propertyType ?type. OPTIONAL { ?p rdfs:label ?label FILTER(lang(?label) = "en") } '
               'OPTIONAL { ?p skos:altLabel ?alias FILTER(lang(?alias) = "en") } } GROUP BY ?p ?type ?label')
DATATYPES = {'WikibaseItem': 'wikibase-item', 'Time': 'time', 'Quantity': 'quantity', 'String': 'string',
             'ExternalId': 'external-id', 'Url': 'url', 'Monolingualtext': 'monolingualtext'}


# ---------------------------------------------------------------- the rule (pure, unit-tested)

def _sel():
    from tools.dk1 import select as SEL
    return SEL


def name_words(name):
    SEL = _sel()
    return frozenset(w for w in SEL.words(name) if w not in SEL.closed())


def answer_type(question):
    """None (no constraint), ('only', {datatypes}) or ('not', {datatypes}) from the first interrogative word (rule 3)."""
    SEL = _sel()
    toks = re.findall(r'[a-z0-9]+', (question or '').lower())
    for i, t in enumerate(toks):
        if t not in ('who', 'whom', 'whose', 'where', 'when', 'what', 'which', 'why', 'how'):
            continue
        nxt = toks[i + 1] if i + 1 < len(toks) else ''
        if t in ('who', 'whom', 'whose', 'where'):
            return ('only', frozenset({'wikibase-item'}))
        if t == 'when':
            return ('only', frozenset({'time'}))
        if t == 'how':
            return ('only', frozenset({'quantity'})) if nxt in ('many', 'much') else None
        if t in ('what', 'which'):
            if nxt in TIME_NOUNS:
                return ('only', frozenset({'time'}))
            if nxt and nxt not in SEL.CLOSED:
                return ('not', frozenset({'time'}))
            return None
        return None   # why
    return None


def type_ok(at, datatype):
    if at is None:
        return True
    kind, s = at
    return datatype in s if kind == 'only' else datatype not in s


def match_score(R, names):
    """The largest |L| over the names whose open-class word set L is non-empty and inside R; 0 when none matches."""
    best_n = 0
    for n in names:
        L = name_words(n)
        if L and L <= R:
            best_n = max(best_n, len(L))
    return best_n


def entity_names(e):
    return [e.get('labels', {}).get('en', {}).get('value', '')] + [a['value'] for a in e.get('aliases', {}).get('en', [])]


def decide(R, at, cands, ents):
    """(status, pick) by rules 3-5. cands: candidate item ids; ents: {id: trimmed entity or None (absent)}.
    pick = (item, property, [best-rank statements]) when status is 'covered' or 'several values'."""
    cands = [q for q in cands if ents.get(q)]
    if not R:
        return 'no relation word', None
    props = sorted({p for q in cands for p in ents[q].get('claims', {})})
    score = {}
    for p in props:
        e = ents.get(p)
        if not e or not type_ok(at, e.get('datatype')):
            continue
        s = match_score(R, [n for n in entity_names(e) if n])
        if s:
            score[p] = s
    if not score:
        return 'no property name matches', None
    pairs = [(q, p) for q in cands for p in score if best(ents[q].get('claims', {}).get(p, []))]
    if not pairs:
        return 'no holder', None
    top = max(score[p] for _, p in pairs)
    pairs = [(q, p) for q, p in pairs if score[p] == top]
    if len(pairs) > 1:
        return ('several pairs: several items' if len({q for q, _ in pairs}) > 1 else
                'several pairs: one item several properties'), None
    q, p = pairs[0]
    ss = best(ents[q]['claims'][p])
    vals = {json.dumps(s['mainsnak'].get('datavalue'), sort_keys=True) for s in ss}
    return ('covered' if len(vals) == 1 else 'several values'), (q, p, ss)


def classify(ss, aliases, names, set_object=None):
    """(class, by_set_object_only): rule 7 over the pick's statements."""
    ks, obj = [], False
    for s in ss:
        dv = s['mainsnak'].get('datavalue', {})
        ks.append(klass(renders(dv, names), aliases))
        if set_object and dv.get('type') == 'wikibase-entityid' and dv.get('value', {}).get('id') == set_object:
            obj = True
    k = 'gold' if 'gold' in ks else 'no_exact' if 'no_exact' in ks else 'wrong'
    if obj and k != 'gold':
        return 'gold', True
    return k, False


def _d(x):
    return x if isinstance(x, dict) else {}   # a revision's raw JSON writes an empty map as [] (PHP's empty array)


def trim(e):
    e = {k: _d(e.get(k)) for k in ('labels', 'aliases', 'claims')} | dict(datatype=e.get('datatype'))
    return dict(labels={k: v for k, v in e.get('labels', {}).items() if k == 'en'},
                aliases={k: v for k, v in e.get('aliases', {}).items() if k == 'en'},
                datatype=e.get('datatype'),
                claims={p: [dict(rank=s.get('rank'), mainsnak=dict(snaktype=s.get('mainsnak', {}).get('snaktype'),
                                                                   datavalue=s.get('mainsnak', {}).get('datavalue', {})))
                            for s in sl] for p, sl in e.get('claims', {}).items()})


def parse_revision(d):
    """('absent', None) | ('redirect', target) | ('ok', entity) from a formatversion=2 revisions answer."""
    pages = d.get('query', {}).get('pages', [])
    if not pages:
        return 'absent', None
    pg = pages[0]
    if pg.get('missing') or pg.get('invalid') or not pg.get('revisions'):
        return 'absent', None
    c = json.loads(pg['revisions'][0]['slots']['main']['content'])
    if 'redirect' in c and 'claims' not in c:
        return 'redirect', c['redirect']
    return 'ok', c


# ---------------------------------------------------------------- the network

class Api:
    def __init__(self, cache):
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.n_net = 0
        self.n_429 = 0

    def fetch(self, base, params, accept=None):
        url = base + '?' + urllib.parse.urlencode(sorted(params.items()))
        i = n429 = 0
        while True:
            time.sleep(PAUSE)
            try:
                h = {'User-Agent': UA}
                if accept:
                    h['Accept'] = accept
                req = urllib.request.Request(url, headers=h)
                self.n_net += 1
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = json.loads(r.read().decode('utf-8'))
            except urllib.error.HTTPError as ex:
                if ex.code == 429 and n429 < MAX_429:   # the server's rate limit: wait as told, never cached
                    n429 += 1
                    self.n_429 += 1
                    ra = ex.headers.get('Retry-After') if ex.headers else None
                    time.sleep(int(ra) if ra and ra.isdigit() else 15)
                    continue
                i += 1
                if i >= 8:
                    raise
                time.sleep(2 ** i)
                continue
            except Exception:   # noqa: BLE001  network: retried, then raised
                i += 1
                if i >= 8:
                    raise
                time.sleep(2 ** i)
                continue
            if isinstance(data, dict) and 'error' in data:   # never cached, never read as an answer
                i += 1
                if i >= 8:
                    raise SystemExit(f'API error {data["error"].get("code")}')
                time.sleep(5 * i)
                continue
            return data

    def property_names(self):
        """{property id: trimmed entity (English label, aliases, datatype)} of every Wikidata property, by one query of the
        public SPARQL endpoint (current, 2026-12-05; cached as one success answer)."""
        f = self.cache / 'property-names-sparql.json'
        if f.exists():
            d = json.loads(f.read_text(encoding='utf-8'))
        else:
            d = self.fetch(SPARQL, dict(query=PROPS_QUERY, format='json'), accept='application/sparql-results+json')
            f.write_text(json.dumps(d), encoding='utf-8')
        out = {}
        for b in d['results']['bindings']:
            pid = b['p']['value'].rsplit('/', 1)[-1]
            dt = b['type']['value'].rsplit('#', 1)[-1]
            dt = DATATYPES.get(dt, dt.lower())
            al = [x for x in b.get('aliases', {}).get('value', '').split('\x1f') if x]
            out[pid] = dict(labels={'en': {'value': b['label']['value']}} if 'label' in b else {},
                            aliases={'en': [{'value': x} for x in al]}, datatype=dt, claims={})
        return out

    def cached(self, key, base, params):
        f = self.cache / (key + '.json')
        if f.exists():
            return json.loads(f.read_text(encoding='utf-8'))
        d = self.fetch(base, params)
        f.write_text(json.dumps(d), encoding='utf-8')
        return d

    def items_of_pages(self, pageids):
        out = {}
        ids = sorted(set(pageids), key=int)
        for i in range(0, len(ids), BATCH):
            chunk = '|'.join(ids[i:i + BATCH])
            d = self.cached('pp-' + hashlib.sha256(chunk.encode()).hexdigest()[:32], WP_API,
                            dict(action='query', prop='pageprops', ppprop='wikibase_item', pageids=chunk, format='json'))
            for k, v in d.get('query', {}).get('pages', {}).items():
                q = v.get('pageprops', {}).get('wikibase_item')
                if q:
                    out[str(k)] = q
        return out

    def items_of_titles(self, titles):
        out = {}
        ts = sorted(set(titles))
        for i in range(0, len(ts), BATCH):
            chunk = '|'.join(ts[i:i + BATCH])
            d = self.cached('pt-' + hashlib.sha256(chunk.encode()).hexdigest()[:32], WP_API,
                            dict(action='query', prop='pageprops', ppprop='wikibase_item', titles=chunk, redirects='1',
                                 format='json'))
            q = d.get('query', {})
            back = {}
            for m in q.get('normalized', []) + q.get('redirects', []):
                back[m['to']] = back.get(m['from'], m['from'])
            for v in q.get('pages', {}).values():
                item = v.get('pageprops', {}).get('wikibase_item')
                if item:
                    t = v.get('title')
                    out[t] = item
                    if t in back:
                        out[back[t]] = item
                    for a, b in list(back.items()):   # chains: from -> normalized -> redirected
                        if b in out:
                            out.setdefault(a, out[b])
        return out

    def snapshot(self, eid, hops=1):
        """The trimmed entity as of AS_OF, or None when absent at that date (rule 1)."""
        f = self.cache / f'snap-{eid}.json'
        if f.exists():
            t = json.loads(f.read_text(encoding='utf-8'))
        else:
            title = eid if eid.startswith('Q') else f'Property:{eid}'
            d = self.fetch(WD_API, dict(action='query', prop='revisions', titles=title, rvlimit='1', rvstart=AS_OF,
                                        rvdir='older', rvprop='ids|timestamp|content', rvslots='main', format='json',
                                        formatversion='2'))
            st, c = parse_revision(d)
            t = dict(status=st, redirect=c if st == 'redirect' else None, entity=trim(c) if st == 'ok' else None)
            f.write_text(json.dumps(t), encoding='utf-8')
        if t['status'] == 'redirect':
            return self.snapshot(t['redirect'], hops - 1) if hops > 0 else None
        return t['entity']

    def snapshots(self, eids):
        return {e: self.snapshot(e) for e in sorted(set(eids))}


# ---------------------------------------------------------------- the count

def load_rows(split, rows_path, half):
    from scripts.pc.se3_select_diagnose import load_half
    if half == 'dev':
        return load_half(split, rows_path, 'dev')
    sp = json.loads(Path(split).read_text(encoding='utf-8'))
    want = set(sp['held_out'])
    rows = [json.loads(x) for x in Path(rows_path).read_text(encoding='utf-8').splitlines() if x.strip()]
    rows = [x for x in rows if x['id'] in want]
    assert len(rows) == len(want)
    return rows


def simpleqa_wiki_titles(path, idx_wanted):
    from scripts.pc.search_rows import simpleqa_meta
    out = {}
    with open(path, encoding='utf-8', newline='') as f:
        for i, r in enumerate(csv.DictReader(f)):
            if i not in idx_wanted:
                continue
            meta = simpleqa_meta(r['metadata']) or {}
            ts = []
            for u in meta.get('urls', []) or []:
                m = re.match(r'https?://en\.(?:m\.)?wikipedia\.org/wiki/([^#?]+)', str(u))
                if m:
                    ts.append(urllib.parse.unquote(m.group(1)).replace('_', ' '))
            out[i] = ts
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--half', default='dev', choices=['dev', 'held_out'])
    ap.add_argument('--split', default=str(WORK / 'search/se3-select-split.json'))
    ap.add_argument('--rows', default=str(WORK / 'sets-rows/search/first-pass.jsonl'))
    ap.add_argument('--popqa', default=str(WORK / 'sets/popqa/test.tsv'))
    ap.add_argument('--simpleqa', default=str(WORK / 'sets/simpleqa_openai/simple_qa_test_set.csv'))
    ap.add_argument('--store', default=str(WORK / 'wiki/dk1-store'))
    ap.add_argument('--cache', default=str(WORK / 'search/se11-wikidata-20231101'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    res_dir = ROOT / 'results/modules-1201'
    dev_out = res_dir / 'se11-setfree-dev.json'
    out_path = Path(a.out) if a.out else res_dir / f'se11-setfree-{a.half.replace("_", "-")}.json'
    if a.half == 'held_out':
        if not dev_out.exists() or not json.loads(dev_out.read_text(encoding='utf-8')).get('gate', {}).get('passed'):
            raise SystemExit('held-out refused: the dev results file does not record the gate passed')

    SEL = _sel()
    from tools.dk1.store import Store
    rows = load_rows(a.split, a.rows, a.half)
    ids = {x['id'] for x in rows}
    store = Store(a.store)
    api = Api(a.cache)

    # resolver side: the question's text only
    res = {}
    for x in rows:
        q = x['question']
        mx = SEL.maximal(SEL.keyed_spans(store, q))
        res[x['id']] = dict(pages=sorted({str(i) for _, _, ii in mx for i in ii}, key=int),
                            R=frozenset(SEL.relation_terms(q, [s for s, _, _ in mx])), at=answer_type(q))
    page_item = api.items_of_pages([p for r in res.values() for p in r['pages']])
    for r in res.values():
        r['items'] = sorted({page_item[p] for p in r['pages'] if p in page_item})
    cand_ents = api.snapshots({q for r in res.values() for q in r['items']})
    props = {p for e in cand_ents.values() if e for p in e.get('claims', {})}
    print('candidate items', len(cand_ents), 'properties', len(props), 'net', api.n_net, file=sys.stderr, flush=True)
    pn = api.property_names()
    prop_ents = {p: pn.get(p) for p in props}
    ents = {**cand_ents, **prop_ents}
    for r in res.values():
        r['status'], r['pick'] = decide(r['R'], r['at'], r['items'], ents)

    # scorer side, after the resolver has decided every row
    truth_s, truth_o = {}, {}
    with open(a.popqa, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            rid = 'popqa-' + r['id']
            if rid in ids:
                truth_s[rid] = r['s_uri'].rsplit('/', 1)[-1]
                truth_o[rid] = r['o_uri'].rsplit('/', 1)[-1]
    sq_idx = {int(x['id'].split('-', 1)[1]): x['id'] for x in rows if x['set'] == 'simpleqa'}
    sq_titles = simpleqa_wiki_titles(a.simpleqa, set(sq_idx))
    t_item = api.items_of_titles([t for ts in sq_titles.values() for t in ts])
    truth_sq = {sq_idx[i]: {t_item[t] for t in ts if t in t_item} for i, ts in sq_titles.items()}
    objs = set()
    for r in res.values():
        if r['pick']:
            for s in r['pick'][2]:
                dv = s['mainsnak'].get('datavalue', {})
                if dv.get('type') == 'wikibase-entityid' and 'id' in dv.get('value', {}):
                    objs.add(dv['value']['id'])
    obj_ents = api.snapshots(objs)
    names = {k: [n for n in entity_names(v) if n] for k, v in obj_ents.items() if v}

    C = defaultdict(Counter)
    per_q = []
    for x in rows:
        rid, st, fam, al = x['id'], x['set'], x['family'], list(x['answer'])
        r = res[rid]
        rec = dict(id=rid, set=st, family=fam, status=r['status'],
                   C='0' if not r['items'] else '1' if len(r['items']) == 1 else '>1')
        keys = [st]
        if r['pick']:
            q, p, ss = r['pick']
            plabel = (ents.get(p) or {}).get('labels', {}).get('en', {}).get('value', '?')
            rec['relation'] = plabel
            keys.append(f'{st} | relation {plabel}')
            k, by_obj = classify(ss, al, names, truth_o.get(rid))
            rec['atom'], rec['gold_by_set_object_only'] = k, by_obj
            if st == 'popqa':
                rec['entity'] = 'right' if q == truth_s[rid] else 'wrong'
            else:
                rec['entity'] = ('not judged' if not truth_sq.get(rid) else 'right' if q in truth_sq[rid] else 'wrong')
        per_q.append(rec)
        for key in keys:
            c = C[key]
            c['q'] += 1
            c['status ' + r['status']] += 1
            if r['pick']:
                pre = 'covered' if r['status'] == 'covered' else 'several values (uncovered)'
                c[f'{pre} | {rec["atom"]} | entity {rec["entity"]}'] += 1
                if rec['gold_by_set_object_only']:
                    c[f'{pre} | gold by the set\'s object only (alias gap, scorer side)'] += 1
        C[st]['C ' + rec['C']] += 1

    def n(k, pat):
        return sum(v for kk, v in C[k].items() if kk.startswith(pat))
    cov = {st: dict(covered=C[st]['status covered'],
                    gold_right=C[st]['covered | gold | entity right'],
                    gold_wrong_entity=C[st]['covered | gold | entity wrong'],
                    gold_not_judged=C[st]['covered | gold | entity not judged'],
                    no_exact=n(st, 'covered | no_exact'), wrong=n(st, 'covered | wrong'),
                    several_values_gold_cost=n(st, 'several values (uncovered) | gold'))
           for st in ('popqa', 'simpleqa')}
    tot = {k: sum(v[k] for v in cov.values()) for k in next(iter(cov.values()))}
    gate = dict(rule='over covered q: 0 wrong, 0 no_exact, >= 10 gold of the right entity',
                wrong=tot['wrong'], no_exact=tot['no_exact'], gold_right=tot['gold_right'],
                passed=tot['wrong'] == 0 and tot['no_exact'] == 0 and tot['gold_right'] >= 10)
    out = dict(
        plan='docs/plans/2026-12-02-modules-master-plan.md SE11 (second step, set-free relation map, store pinned)',
        script='scripts/pc/se11_setfree.py', half=a.half,
        sides_read=dict(dev=76, held_out=83 if a.half == 'held_out' else 0, check=0, final=0),
        store=f'Wikidata as of {AS_OF} (API revisions, rvstart, one title a request); page->item map live 2026-12-05',
        network_requests_this_run=api.n_net, of_which_429_waits=api.n_429,
        summary=cov, total=tot, gate=gate,
        counts={k: dict(sorted(v.items())) for k, v in sorted(C.items())},
        per_question=per_q)
    out_path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(dict(summary=cov, gate=gate, net=api.n_net), indent=1))


if __name__ == '__main__':
    main()
