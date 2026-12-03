"""search_steer.py: MIP-Search's steered fact, `--search-steer` (modules master plan, ruling 12 of 2026-12-02: "wherever MIP can steer
in its usual way, change our plan to use it, all of it"; SE1, SE3, SE5, DK2). CPU; a stream detector of the token channel.

The act, in order:
1. **Detect** (SE1, problem 1). At each line end of the thinking, se1_locate's frozen rule (`first_name_moment`, revision 1) is run on
   the thinking so far; the first time it finds a name, the detector reads SE1's feature at that name's first token (its first
   occurrence, which may come before the line where the name was proposed: the features of every thinking token are kept until
   then) and marks it when the feature is past SE1's frozen threshold (`FROZEN`, imported from scripts/pc/se1_detect.py, never
   copied). Bold spans and label lines are whole within a line, so the first name found at a line end is the first name of the
   finished thinking: the offline read and this one agree (tools/test_search_steer.py, ParityWithSE1). One decision an answer: the
   first name is read once, marked or not.
2. **Step back** (the developer, 2026-12-02: going on from a guess risks a loop and that decoding is already dirty): to the start of
   the line that holds the name's first token, so the name is gone and the steered fact is a line of its own (a cut at the name
   itself would leave `The mayor might be **` before a sentence: two writers on one line, and a bold span left open).
3. **Query and retrieve** by software, from the question's text alone (`Retriever.retrieve(row_id, question)`: the row's gold and
   PopQA's `subj` never reach it): DK1's store (BM25 on the question, atoms that name their article's subject, headings skipped), an
   oracle file of fact lines by row id (SE3's fork test), or none (the step back alone, SE3's arm (c)).
4. **Extract** SE5's form "one fact line": the top atom's sentence, its whitespace collapsed. **The rule of voice in full** (the atom
   is no longer a tool's turn): an atom whose text breaks it (tools/igc/voice_rule.py: the second person, an instruction or an
   imperative, a statement about the model or software, a tag or bracket) or holds markup (MARKUP) is not steered: counted
   `declined`, and nothing is cut. Nothing retrieved: nothing is cut either.
5. **Steer** the atom into the thinking as the model's own line: the sentence and a newline, no source tag, no "according to", no
   frame sentence (none is listed in intervention_texts.py; none is used). It reaches the channel as a queued plan of kind
   `retrieved` (mode `force`: the shim raises the model's own candidates that spell it, else inserts and forces it, per step; the
   shim's `did` says which, recorded as `kinds` on the `steered value` event). The driver records an event `retrieved` with the atom's
   id, `source_url` and `char_span` (tir4b.Rollout.take_stream_action), and mark_applied says whether it was applied and whether its
   first step was raised or inserted and forced.

Never a close, never a write, nothing after `</think>` (ruling 8): the detector reads the thinking only and the plan is a line of the
thinking. A retrieved fact is evidence, not an exact check. Answer class: guided by software, sub-label `retrieved`, when the final
answer's value stands in the steered atom (answer_class.guided_sub).

Without tokprob the detector is off (`needs`), so `--search-steer` does nothing: no mark, no step back, no steer.

Model-dependent parts (AGENTS.md, "Deep, and still for every model"): the name rule reads Markdown bold and label lines (se1_locate);
the line ends are read from the decoded text (a token whose text holds a newline), not from token ids; the thresholds were frozen on
the 4B NVFP4 W4A8 (first pass F, tokprob k 64), so another build or engine needs SE1 read again before its marks mean the same.

SearchSteer(question, row_id, retriever, feature=DEFAULT_FEATURE); for_rollout(rollout, retriever, feature); make_retriever(args)
"""
import json
import re
import sys
import threading
from collections import Counter, namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.pc import se1_locate as L  # noqa: E402
from scripts.pc.se1_detect import FEATURES, FROZEN, SIGN, features as se1_features  # noqa: E402
from tools.igc.stream_detect import Detector, Finding  # noqa: E402
from tools.igc.voice_rule import breaks  # noqa: E402

KIND = 'retrieved'   # the plan's kind and the driver's event: a steered fact (ruling 12), its own recorded kind
# The default of --search-feature. SE1 froze one threshold per feature, each read alone, and chose none of them; the one with the
# highest tune-side Youden J (the pre-registered criterion, se1_detect.youden, PopQA tune) is out64: J 0.722 against p 0.656, margin
# 0.611, h 0.685 (results/modules-1201/se1-detect.json). Chosen here by that criterion, never by the check side.
DEFAULT_FEATURE = 'out64'
TOP_K = 64   # out64 is the mass outside the top 64: F was read with tokprob k 64, so a shim sending fewer gives another feature
MAX_STEERS = 1   # one act an answer: the first measurement keeps one act per answer so its effect can be read (SE3, DK2)
DK1_FETCH = 5    # DK1's k for a short reply (tools/dk1/measure.py KS); the first of them that is no heading is the top atom

# Markup an atom may carry that the rule of voice's TAG does not read: Markdown emphasis (se1_locate would read a bold span as a
# proposed name), wiki links and templates, code, a box, a special token, a heading or list mark at the start, a line break.
MARKUP = (r'\*\*', r'__', r'\[\[', r'\]\]', r'\{\{', r'\}\}', r'`', r'\\boxed\{', r'<\|', r'^\s*(?:#|=|\||[-*+]\s)', r'\n')

Atom = namedtuple('Atom', 'atom_id text source_url char_span score', defaults=(None, None, None))


# ---- retrievers: (row id, question) -> [Atom], best first ---------------------------------------------------------------------------

class Retriever:
    """Software's lookup. It is given the row's id and the question's text and nothing else of the row. `form` is SE5's extraction
    form (FORMS); `context` (a Context, or None) reads what the forms beyond the fact line need (the store, the dump)."""
    name = ''
    form = 'fact_line'
    context = None

    def retrieve(self, row_id, question):
        return []

    def extract(self, atoms, question):
        """(atom, text) of SE5's form on the top atom, or (None, None): one line (sentences joined by a space)."""
        return extract(atoms, question, self.form, self.context)

    def close(self):
        pass


class NoRetriever(Retriever):
    """SE3's arm (c): the step back alone, nothing steered."""
    name = 'none'


class OracleRetriever(Retriever):
    """SE3's arm (a): a fact line known to hold the gold, by row id, from a JSON-lines file outside the repository
    ({id, fact, source_url?, char_span?, atom_id?}). The oracle is labelled so in every record (`oracle:<id>` unless the file names
    the atom)."""
    name = 'oracle'

    def __init__(self, path, form='fact_line', context=None):
        self.form, self.context = form, context
        self.facts = {}
        for line in Path(path).read_text(encoding='utf-8').splitlines():
            if line.strip():
                x = json.loads(line)
                self.facts[str(x['id'])] = x

    def retrieve(self, row_id, question):
        x = self.facts.get(str(row_id))
        if not x or not str(x.get('fact') or '').strip():
            return []
        return [Atom(x.get('atom_id') or f'oracle:{row_id}', x['fact'], x.get('source_url'), x.get('char_span'), None)]


class DK1Retriever(Retriever):
    """DK1's store (tools/dk1/store.py): BM25 on the question as it stands (DK1's `query`), restricted to the atoms that name their
    article's subject (the plan's DK1 atom; the arm `bm25_question_names_subject`), headings skipped. A lock: the channel's answer
    workers ask from several threads."""
    name = 'dk1'

    def __init__(self, store_dir, subject_only=True, form='fact_line', dump=None):
        from tools.dk1.store import Store
        self.store, self.subject_only, self.lock = Store(store_dir), subject_only, threading.Lock()
        self.form, self.context = form, Context(store=self.store, dump=dump)
        self.cache = {}   # question -> atoms: the query is the question alone, so a second sample of a row reads nothing again

    def retrieve(self, row_id, question):
        with self.lock:
            if question not in self.cache:
                self.cache[question] = self._retrieve(question)
            return list(self.cache[question])

    def extract(self, atoms, question):
        with self.lock:   # the store and the dump are read under the lock the retrieval takes
            return extract(atoms, question, self.form, self.context)

    def _retrieve(self, question):
        import pyarrow.dataset as ds
        hits = self.store.bm25(question, DK1_FETCH, subject_only=self.subject_only)
        if not hits:
            return []
        tab = self.store.atoms.to_table(columns=['atom_id', 'text', 'source_url', 'char_span', 'is_heading'],
                                        filter=ds.field('atom_id').isin([h[0] for h in hits]))
        rows = {r['atom_id']: r for r in tab.to_pylist()}
        out = []
        for aid, score in hits:
            r = rows.get(aid)
            if r is None or r['is_heading']:
                continue
            out.append(Atom(aid, r['text'], r['source_url'], list(r['char_span']) if r['char_span'] is not None else None, score))
        return out

    def close(self):
        self.store = None


class DK1SelectRetriever(DK1Retriever):
    """DK1's store with the article and the sentence selected (tools/dk1/select.py, THE RULE `one-article+relation-1`, 2026-12-03):
    the one article the question's spans key, and in it the subject-naming sentences that hold every relation word of the question,
    best BM25 first; nothing when the spans key no article or several, or no sentence states the relation. Opt-in: `dk1` is unchanged.
    `last_why` holds the reason of the last empty retrieval (counted by the replay). VERDICT 2026-12-03: revision 3 steered 5 wrong
    atoms on 76 dev questions (gate not met, SE3d); off, in no arm, not wired into tir4b's --search-steer."""
    name = 'dk1-select'

    def __init__(self, store_dir, form='fact_line', dump=None):
        super().__init__(store_dir, subject_only=True, form=form, dump=dump)
        self.last_why, self.whys = None, {}

    def retrieve(self, row_id, question):
        with self.lock:
            if question not in self.cache:
                self.cache[question] = self._retrieve(question)
            self.last_why = self.whys.get(question)
            return list(self.cache[question])

    def _retrieve(self, question):
        from tools.dk1 import select as SEL
        _, rows, why = SEL.select(self.store, question, SEL.keyed_spans(self.store, question))
        self.whys[question] = why
        return [Atom(*r) for r in rows]


def make_retriever(kind, store=None, oracle=None, form='fact_line', dump=None):
    if form not in FORMS:
        raise ValueError(f'--search-form: one of {FORMS}')
    if kind == 'dk1':
        return DK1Retriever(store, form=form, dump=dump)
    if kind == 'dk1-select':
        return DK1SelectRetriever(store, form=form, dump=dump)
    if kind == 'oracle':
        ctx = None
        if form != 'fact_line':
            from tools.dk1.store import Store
            ctx = Context(store=Store(store) if store else None, dump=dump)
        return OracleRetriever(oracle, form=form, context=ctx)
    if kind == 'none':
        return NoRetriever()
    raise ValueError(f'--search-steer: dk1, dk1-select, oracle or none, not {kind!r}')


def form_needs(form):
    """What SE5's form reads beyond the atom: () for the fact line, ('dump',) for the passage, ('store',) for the subject and
    relation sentences."""
    return {'fact_line': (), 'passage': ('dump',), 'subject_relation': ('store',)}[form]


# ---- extraction (SE5's three forms) and the rule of voice -----------------------------------------------------------------------------

# SE5's three forms (modules master plan SE5; ruling 12): each is software's extract around the top atom, copied as it stands (no other
# model summarises), steered as one line: its sentences joined by a space, so the rule of voice, the markup check and the channel's
# spelling read the whole text at once, and no line break inside it opens another line.
#   fact_line         the top atom's sentence.
#   passage           the article's paragraph around the atom: the line of the article's text (DK1's dump; in the dump's plain text a
#                     line is a paragraph, tools/dk1/atoms.py) that holds the atom's char_span.
#   subject_relation  the sentences of the atom's article that name the article's subject (DK1's names_subject flag), ranked by BM25 on
#                     the question inside that article (the relation is what the question asks: the question's own words weigh the
#                     sentences, no list of relation words), the top DK1_FETCH, headings skipped, put back in the article's order.
FORMS = ('fact_line', 'passage', 'subject_relation')


class Context:
    """What the forms beyond the fact line read: DK1's store (the atom table and its BM25) and the dump the store was built from (the
    article's text, by article id). Articles read are cached."""

    def __init__(self, store=None, dump=None):
        self.store, self.dump, self.texts = store, dump, {}

    def article_text(self, article_id):
        if article_id not in self.texts:
            import pyarrow.dataset as ds
            if not self.dump:
                raise ValueError('--search-form passage reads the article from the dump: --search-dump DIR')
            files = sorted(str(p) for p in Path(self.dump).glob('*.parquet'))
            tab = ds.dataset(files, format='parquet').to_table(columns=['id', 'text'], filter=ds.field('id') == str(article_id))
            self.texts[article_id] = tab.column('text')[0].as_py() if tab.num_rows else None
        return self.texts[article_id]


def article_of(atom):
    """The article id of a DK1 atom (`<article id>-<sentence index>`), or None for an atom that is not DK1's."""
    aid, _, n = str(atom.atom_id or '').rpartition('-')
    return aid if aid and n.isdigit() else None


def one_line(text):
    return ' '.join(str(text or '').split())


def extract(atoms, question, form='fact_line', context=None):
    """(the top atom, SE5's form of it as one line), or (None, None): nothing retrieved, or the form has nothing for this atom (a
    passage with no article in the dump, an article with no sentence that names its subject)."""
    top = next(iter(atoms), None)
    if top is None or not one_line(top.text):
        return None, None
    if form == 'fact_line':
        return top, one_line(top.text)
    if context is None:
        raise ValueError(f'--search-form {form} reads the store or the dump: none given')
    aid = article_of(top)
    if aid is None:
        return None, None
    if form == 'passage':
        text, span = context.article_text(aid), top.char_span
        if text is None or not span:
            return None, None
        a, b = int(span[0]), int(span[1])
        start, end = text.rfind('\n', 0, a) + 1, text.find('\n', b)
        return top, one_line(text[start:end if end >= 0 else len(text)])
    if form == 'subject_relation':
        import pyarrow.dataset as ds
        st = context.store
        if st is None:
            raise ValueError('--search-form subject_relation reads the store: --search-store DIR')
        hits = st.bm25(question, DK1_FETCH, subject_only=True, articles=[aid])
        if not hits:
            return None, None
        tab = st.atoms.to_table(columns=['atom_id', 'sent_idx', 'is_heading', 'text'],
                                filter=ds.field('atom_id').isin([h[0] for h in hits]))
        rows = sorted((r for r in tab.to_pylist() if not r['is_heading']), key=lambda r: r['sent_idx'])
        return (top, one_line(' '.join(r['text'] for r in rows))) if rows else (None, None)
    raise ValueError(f'--search-form: one of {FORMS}')


def fact_line(atoms):
    """SE5's one fact line: (the top atom, its sentence with its whitespace collapsed), or (None, None)."""
    return extract(atoms, '', 'fact_line')


def voice_breaks(text):
    """[(kind, pattern)]: what in an atom's raw text breaks the rule of voice (voice_rule.breaks, every kind) or is markup."""
    out = list(breaks(text))
    out += [('markup', p) for p in MARKUP if re.search(p, text, re.M)]
    return out


# ---- the detector -------------------------------------------------------------------------------------------------------------------

class SearchSteer(Detector):
    name = 'search_steer'
    needs = ('tokprob',)
    phases = ('think',)
    acts = True
    condition = ("the first name the thinking proposes as the answer (se1_locate's frozen rule), its first token past SE1's frozen "
                 "threshold of one feature (tokprob)")

    def __init__(self, question, row_id, retriever, feature=DEFAULT_FEATURE, spell=None):
        # spell(text) -> bool: the channel can spell the line in the model's tokens (ValueDag.build over the service's pieces); a line it
        # cannot spell would be dropped by the planner after the cut, so it is declined before any cut. None: not checked (tests)
        self.spell = spell
        if feature not in FEATURES:
            raise ValueError(f'--search-feature: one of {FEATURES}')
        self.question, self.row_id, self.retriever, self.feature = question or '', row_id, retriever, feature
        self.reader_counts = Counter()
        self.feat = {}           # token index -> (token id, the four features, the top's length), until the first name is read
        self.decided = False     # the first name was read (marked or not): one decision an answer
        self.mark = None         # what was read at the first name: name_token, features, marked (for the record and the parity test)
        self.steers = 0
        self.pending, self.offer_rebuilds = False, None
        self.text, self.text_end = '', 0   # the thinking decoded up to the last line end read, and the token index after it

    def reset(self, stream):
        if self.pending:
            if stream.rebuilds != self.offer_rebuilds:   # the driver's cut rebuilt the stream: the act was applied
                self.steers += 1
                self.reader_counts['applied'] += 1
            else:
                self.reader_counts['offered, not applied'] += 1
            self.pending = False
        self.text, self.text_end = '', 0

    def feed(self, stream, i, new):
        if self.decided or stream.decode is None:
            return None
        t = stream.tokens[i]
        sig = stream.sig.get('tokprob') if new and stream.sig else None
        if sig is not None:
            self.feat[i] = (t, se1_features(sig), len(sig.get('top') or ()))
        piece = stream.decode([t])
        if '\n' not in piece:
            return None
        # a line end: the thinking up to here, read up to its last newline (a label line is read whole)
        if self.text_end > i + 1 or self.text_end > len(stream.tokens):
            self.text, self.text_end = '', 0
        self.text += stream.decode(stream.tokens[self.text_end:i + 1])
        self.text_end = i + 1
        done = self.text[:self.text.rfind('\n') + 1]
        got = L.first_name_moment(done, self.question)
        if got is None:
            return None
        self.decided = True
        name, ch = got
        at = self._token_at(stream, ch, i)
        kept = self.feat.get(at)
        self.feat = {}
        self.reader_counts['read: first name'] += 1
        if kept is None or kept[0] != stream.tokens[at]:
            self.reader_counts["declined: no tokprob at the name's first token"] += 1
            return None
        _, f, k = kept
        self.mark = dict(name_token=at, features=f, top_k=k)
        if self.feature == 'out64' and k < TOP_K:
            self.reader_counts['declined: tokprob k below 64 (out64 is the mass outside the top 64)'] += 1
            return None
        v = f[self.feature]
        if v is None or not SIGN[self.feature] * v >= SIGN[self.feature] * FROZEN[self.feature]:
            self.mark['marked'] = False
            self.reader_counts['held: first name, not marked'] += 1
            return None
        self.mark['marked'] = True
        self.reader_counts['marked'] += 1
        if self.steers >= MAX_STEERS:
            self.reader_counts["declined: the answer's steers are at the cap"] += 1
            return None
        info = dict(search_steer=self.retriever.name, name=name[:200], name_token=at, feature=self.feature, value=round(float(v), 4),
                    threshold=FROZEN[self.feature], top_k=k)
        if not isinstance(self.retriever, NoRetriever):
            atoms = self.retriever.retrieve(self.row_id, self.question)
            atom, line = self.retriever.extract(atoms, self.question)
            if atom is None:
                self.reader_counts['declined: nothing retrieved'] += 1
                return None
            # the extract as steered, and for the fact line the atom's raw text too (a line break or a list mark inside it)
            bad = voice_breaks(line) + (voice_breaks(str(atom.text)) if self.retriever.form == 'fact_line' else [])
            if bad:
                for kind in sorted({k for k, _ in bad}):
                    self.reader_counts[f'declined: the rule of voice ({kind})'] += 1
                return None
            if self.spell is not None and not self.spell(line + '\n'):
                self.reader_counts['declined: the channel cannot spell the atom'] += 1
                return None
            info.update(atom_id=atom.atom_id, source_url=atom.source_url, char_span=atom.char_span, score=atom.score, atoms=len(atoms),
                        form=self.retriever.form)
        cut = self._token_at(stream, done.rfind('\n', 0, ch) + 1, i) if done.rfind('\n', 0, ch) >= 0 else 0
        info['cut'] = cut
        steer = None
        if not isinstance(self.retriever, NoRetriever):
            lead = '' if cut == 0 or stream.decode(stream.tokens[:cut]).endswith('\n') else '\n'
            steer = (lead + line + '\n', KIND, f'retrieved {atom.atom_id}'[:200], line)
        self.pending, self.offer_rebuilds = True, stream.rebuilds
        self.reader_counts['held: step back' + (' and steer' if steer else ' alone')] += 1
        return Finding(self.name, i, 'step back', dict(back=i + 1 - cut, steer=steer, info=info))

    @staticmethod
    def _token_at(stream, ch, i):
        """The index of the token (of stream.tokens[:i + 1]) holding the character at `ch` of their decoded text."""
        lo, hi = 0, i
        while lo < hi:   # the first k with len(decode(tokens[:k + 1])) > ch
            mid = (lo + hi) // 2
            if len(stream.decode(stream.tokens[:mid + 1])) > ch:
                hi = mid
            else:
                lo = mid + 1
        return lo


def for_rollout(rollout, retriever, feature=DEFAULT_FEATURE, spell=None):
    """The detector of one answer: the question's text and the row's id, nothing else of the row."""
    row = rollout.row or {}
    return SearchSteer(row.get('question') or '', row.get('id'), retriever, feature=feature, spell=spell)
