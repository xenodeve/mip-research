"""DK1 store: the streaming, resumable build of the atom table and its index, and the two retrievals beside each other (sentence-level
BM25; an exact title key). CPU only.

Library (ruling 6, existing libraries over our own code): Tantivy through `tantivy` (tantivy-py 0.27.0, MIT). Chosen for what was
tested here: it indexes on disk with a bounded writer heap, commits atomically per input file, and scores with statistics global to
the index, so a build killed and resumed ranks exactly as a clean build (tools/test_dk1_store.py). Not measured here: `bm25s` (MIT)
and `rank_bm25` (Apache-2.0) build their index in memory (one pass over the whole corpus, no per-file commit); Pyserini
(Apache-2.0) needs a Java runtime. The atom table is parquet (pyarrow, Apache-2.0), the dump's own format: no custom file format.

FIXED BEFORE ANY GOLD IS COMPARED (each with its source):
  analyzer     Tantivy's `default` analyzer as tantivy-py's docs describe it, rebuilt under the name `dk1` (SimpleTokenizer:
               split on every character that is not alphanumeric; RemoveLongFilter 40; LowerCaser): the library's default, no
               stemming, no stop words (BM25's idf weighs common words down). Registered by name so the index and the query are
               cut by the same code.
  BM25         Tantivy's scorer, k1 = 1.2 and b = 0.75, idf log(1 + (N - n + 0.5) / (n + 0.5)): read from the library's own
               `Query.explain` on a built index (2026-12-02), not set by us. One document per sentence. The question becomes one
               Should clause per distinct token (nothing in the question acts as query syntax: no parser runs on it); a filter
               (subject-only, articles) is a Must clause with score 0, so a score is BM25 alone.
  order        hits sorted by (score descending, atom id); the search is widened until the k-th score is not tied with the last
               hit fetched, so the top k does not depend on the segment layout. TIE_CAP 4096 bounds the widening (cost argument:
               each hit costs a document read; 4096 is 40x the largest k); a query that reaches it is counted (`tie_capped`)
               and its order at the k-th place is the library's.
  BATCH        256 articles per read (`iter_batches`): memory bounded by the batch, not the file. The dump's mean article is
               20.25 GB / 6,407,814 rows = 3.2 KB in memory (Hugging Face datasets-server size of 20231101.en), so a batch is
               about 0.8 MB on average.
  HEAP         512 MB writer heap (tantivy-py's docstring: at least 3,000,000 bytes per thread; a larger heap means fewer,
               larger flushed segments; 512 MB is about 1 % of this PC's 47.7 GB).
  compression  zstd for the atom table (pyarrow's codec with the best ratio among its defaults; disk is the budget).
  title key    `atoms.title_keys`; articles matched as the full title before the title's base, then by numeric article id;
               an article's atoms in sentence order (`key_order`), or BM25 on the question inside the matched articles (`key_bm25`).

Resume (AGENTS.md: a long job writes its progress and restarts where it stopped): per input file, the atom and key tables are
written to a temporary name and renamed, then the index commit, then `progress.json`. A kill before the commit loses only that
file's uncommitted documents (Tantivy drops them); a kill after the commit and before the marker is found on restart by the file's
`src` term in the index, and the file is marked done without indexing it twice.
"""
import json
import os
from pathlib import Path

from tools.dk1.atoms import article_atoms, title_keys
from tools.igc.suite_score import normalize_answer

ANALYZER = 'dk1'
BATCH = 256
HEAP = 512_000_000
TIE_CAP = 4096
ATOM_COLUMNS = ['atom_id', 'article_id', 'title', 'dump', 'section', 'source_url', 'sent_idx', 'start', 'end', 'char_span',
                'is_heading', 'names_subject', 'text']
KIND_ORDER = {'title': 0, 'title_base': 1}


def analyzer():
    import tantivy as t
    return t.TextAnalyzerBuilder(t.Tokenizer.simple()).filter(t.Filter.remove_long(40)).filter(t.Filter.lowercase()).build()


def schema():
    import tantivy as t
    sb = t.SchemaBuilder()
    sb.add_text_field('text', stored=False, tokenizer_name=ANALYZER, index_option='freq')
    sb.add_bytes_field('atom_id', stored=True, indexed=False)          # read back only, never searched: no term dictionary
    for f in ('article_id', 'subj', 'src'):                              # filters only: no frequencies, no positions
        sb.add_text_field(f, stored=False, tokenizer_name='raw', index_option='basic')
    return sb.build()


def open_index(path, create=False):
    import tantivy as t
    path = Path(path)
    if create:
        path.mkdir(parents=True, exist_ok=True)
    idx = t.Index(schema(), path=str(path), reuse=True)
    idx.register_tokenizer(ANALYZER, analyzer())
    return idx


def _atom_schema():
    import pyarrow as pa
    s, i, b = pa.string(), pa.int32(), pa.bool_()
    kind = {'sent_idx': i, 'start': i, 'end': i, 'char_span': pa.list_(i, 2), 'is_heading': b, 'names_subject': b}
    return pa.schema([(c, kind.get(c, s)) for c in ATOM_COLUMNS])


def _write_json(path, obj):
    tmp = Path(str(path) + '.tmp')
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True), encoding='utf-8')
    os.replace(tmp, path)


def _crash(point, n):
    """Test hook: DK1_CRASH=<point>:<file number, 1-based> kills the process there (exit 3, no cleanup)."""
    if os.environ.get('DK1_CRASH') == f'{point}:{n}':
        os._exit(3)


def build(dump_dir, out_dir, dump_name, batch_size=BATCH, heap=HEAP):
    import pyarrow as pa
    import pyarrow.parquet as pq
    import tantivy
    out = Path(out_dir)
    for sub in ('atoms', 'keys', 'index'):
        (out / sub).mkdir(parents=True, exist_ok=True)
    files = sorted(Path(dump_dir).glob('*.parquet'))
    if not files:
        raise SystemExit(f'no parquet file in {dump_dir}')
    prog_path = out / 'progress.json'
    progress = json.loads(prog_path.read_text(encoding='utf-8')) if prog_path.exists() else dict(dump=dump_name, done={})
    if progress.get('dump') != dump_name:
        raise SystemExit(f'{out} was built from {progress.get("dump")}, not {dump_name}')
    idx = open_index(out / 'index', create=True)
    writer, aschema = None, _atom_schema()
    for n, f in enumerate(files, 1):
        key, stem = f.name, f.stem
        if key in progress['done']:
            continue
        idx.reload()
        if idx.searcher().doc_freq('src', key) > 0:      # committed, then killed before the marker
            progress['done'][key] = _counts(out, stem)
            _write_json(prog_path, progress)
            continue
        writer = writer or idx.writer(heap)
        atoms_tmp, keys_tmp = out / 'atoms' / (stem + '.parquet.tmp'), out / 'keys' / (stem + '.parquet.tmp')
        keys = []
        with pq.ParquetWriter(atoms_tmp, aschema, compression='zstd') as pw:
            for bi, batch in enumerate(pq.ParquetFile(f).iter_batches(batch_size=batch_size,
                                                                       columns=['id', 'url', 'title', 'text'])):
                rows = []
                for art in batch.to_pylist():
                    keys += title_keys(art)
                    for t in article_atoms(art, dump_name):
                        rows.append(t)
                        writer.add_document(tantivy.Document(text=t['text'], atom_id=t['atom_id'].encode(), article_id=t['article_id'],
                                                             subj='1' if t['names_subject'] else '0', src=key))
                pw.write_table(pa.Table.from_pylist(rows, schema=aschema))
                if bi == 0:
                    _crash('mid_file', n)
        pq.write_table(pa.Table.from_pylist(keys, schema=pa.schema([('key', pa.string()), ('kind', pa.string()),
                                                                   ('article_id', pa.string())])), keys_tmp)
        os.replace(atoms_tmp, out / 'atoms' / (stem + '.parquet'))
        os.replace(keys_tmp, out / 'keys' / (stem + '.parquet'))
        writer.commit()
        _crash('after_commit', n)
        progress['done'][key] = _counts(out, stem)
        _write_json(prog_path, progress)
        _crash('after_file', n)
    if writer is not None:
        writer.wait_merging_threads()
    _write_json(out / 'build.json', dict(
        dump=dump_name, files=[f.name for f in files], analyzer='tantivy default (simple, remove_long 40, lowercase)',
        bm25='tantivy K1 1.2, B 0.75', batch=batch_size, heap=heap, versions=_versions()))
    return progress


def _counts(out, stem):
    import pyarrow.parquet as pq
    return dict(atoms=pq.ParquetFile(out / 'atoms' / (stem + '.parquet')).metadata.num_rows,
                keys=pq.ParquetFile(out / 'keys' / (stem + '.parquet')).metadata.num_rows)


def _versions():
    from importlib.metadata import version
    return {p: version(p) for p in ('tantivy', 'pyarrow', 'blingfire')}


class Store:
    def __init__(self, out_dir):
        import pyarrow.dataset as ds
        import tantivy
        self.t = tantivy
        self.out = Path(out_dir)
        self.idx = open_index(self.out / 'index')
        self.idx.reload()
        self.searcher = self.idx.searcher()
        self.schema = self.idx.schema
        self.analyzer = analyzer()
        self.tie_capped = 0
        # the finished files only, by name: a build in progress keeps a `.parquet.tmp` in the folder, which a dataset opened on the
        # folder reads as parquet and fails on (2026-12-02, the store read while it was built). A file renamed before its index commit
        # has no committed document, so no BM25 hit points into it
        self.files_done = sorted(p.name for p in (self.out / 'atoms').glob('*.parquet'))
        self.atoms = ds.dataset([str(self.out / 'atoms' / f) for f in self.files_done], format='parquet')
        self.keys = ds.dataset(sorted(str(p) for p in (self.out / 'keys').glob('*.parquet')), format='parquet')

    def num_docs(self):
        return self.searcher.num_docs

    def terms(self, text):
        return sorted(set(self.analyzer.analyze(text)))

    def bm25(self, question, k, subject_only=False, articles=None, require=None):
        """require: a text whose every token the sentence must hold (a filter: a Must clause with score 0 per token, so the score is
        BM25 of the question alone); the order of the tokens is not checked (the index keeps no positions)."""
        t = self.t
        terms = self.terms(question)
        if not terms or articles == []:
            return []
        should = t.Query.boolean_query([(t.Occur.Should, t.Query.term_query(self.schema, 'text', w)) for w in terms])
        must = [(t.Occur.Must, should)]
        zero = lambda q: t.Query.const_score_query(q, 0.0)  # noqa: E731  (a filter adds nothing to the BM25 score)
        if require is not None:
            need = self.terms(require)
            if not need:
                return []
            must += [(t.Occur.Must, zero(t.Query.term_query(self.schema, 'text', w))) for w in need]
        if subject_only:
            must.append((t.Occur.Must, zero(t.Query.term_query(self.schema, 'subj', '1'))))
        if articles is not None:
            must.append((t.Occur.Must, zero(t.Query.term_set_query(self.schema, 'article_id', list(articles)))))
        query = t.Query.boolean_query(must)
        limit = k
        while True:
            hits = self.searcher.search(query, limit, count=False).hits
            if len(hits) < limit or hits[k - 1][0] != hits[-1][0]:
                break
            if limit >= TIE_CAP:
                self.tie_capped += 1       # the tie at the k-th place is wider than the cap: its order is the library's
                break
            limit = min(limit * 2, TIE_CAP)  # the k-th score is tied with the last fetched: widen until the tie is inside
        out = sorted(((bytes(self.searcher.doc(a)['atom_id'][0]).decode(), float(s)) for s, a in hits), key=lambda h: (-h[1], h[0]))
        return out[:k]

    def texts(self, atom_ids):
        import pyarrow.dataset as ds
        if not atom_ids:
            return {}
        tab = self.atoms.to_table(columns=['atom_id', 'text'], filter=ds.field('atom_id').isin(sorted(set(atom_ids))))
        return dict(zip(tab.column('atom_id').to_pylist(), tab.column('text').to_pylist()))

    def atom_rows(self):
        return sorted(self.atoms.to_table().to_pylist(), key=lambda r: r['atom_id'])

    def key_articles_many(self, names):
        """{name: [dict(kind, article_id)]} for every name, in one scan of the key table."""
        import pyarrow.dataset as ds
        keys = {n: normalize_answer(n or '') for n in names}
        wanted = sorted({k for k in keys.values() if k})
        by_key = {}
        if wanted:
            for r in self.keys.to_table(filter=ds.field('key').isin(wanted)).to_pylist():
                by_key.setdefault(r['key'], []).append(r)
        num = lambda a: (0, int(a), '') if a.isdigit() else (1, 0, a)  # noqa: E731
        out = {}
        for n, key in keys.items():
            rows = sorted(by_key.get(key, []), key=lambda r: (KIND_ORDER[r['kind']], num(r['article_id'])))
            seen, arts = set(), []
            for r in rows:
                if r['article_id'] not in seen:
                    seen.add(r['article_id'])
                    arts.append(dict(kind=r['kind'], article_id=r['article_id']))
            out[n] = arts
        return out

    def key_articles(self, name):
        return self.key_articles_many([name])[name]

    def key_atoms_many(self, articles_by_name, k):
        """{name: [(atom_id, None)]}: the matched articles' atoms in (article order, sentence order), one scan of the atom table."""
        import pyarrow.dataset as ds
        every = sorted({a['article_id'] for arts in articles_by_name.values() for a in arts})
        by_article = {}
        if every:
            tab = self.atoms.to_table(columns=['atom_id', 'article_id', 'sent_idx'], filter=ds.field('article_id').isin(every))
            for r in tab.to_pylist():
                by_article.setdefault(r['article_id'], []).append(r)
        out = {}
        for n, arts in articles_by_name.items():
            rows = []
            for a in arts:
                rows += sorted(by_article.get(a['article_id'], []), key=lambda r: r['sent_idx'])
            out[n] = [(r['atom_id'], None) for r in rows[:k]]
        return out

    def key_atoms(self, name, k):
        return self.key_atoms_many({name: self.key_articles(name)}, k)[name]

    def key_bm25(self, question, name, k, articles=None):
        arts = [a['article_id'] for a in (articles if articles is not None else self.key_articles(name))]
        return self.bm25(question, k, articles=arts) if arts else []
