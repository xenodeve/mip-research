"""DK1's article and sentence selection for the live Search retriever (`--search-steer dk1-select`; modules master plan SE3, DK2;
2026-12-03). CPU, no model. Reads the question's text alone (ruling 12: the query is software's), never a row's gold or `subj`.

THE CASE (stated from the dev half's diagnosis, 2026-12-03, in words of no set): a question names its subject with words of its own,
and those words may name several articles (one name, several things: a person and a film, two places of one name); the subject's
article states many relations of the subject, of which the question asks one. The live retriever steered a sentence of another
article (BM25 over the whole store: an article the question's spans do not key), of an article of the same name, or a sentence of
the right article that states another relation. A sentence is evidence for the question only when its article is the one thing the
question's words name, and the sentence names that subject and holds the words the question uses for the relation. Where that
cannot be shown, nothing is steered: abstaining costs nothing, a wrong atom stops Search.

THE RULE (revision `one-article+relation-3`; revision 1 was written before it was run on any row, revisions 2 and 3 after one
dev run each, below; no further revision is made on this split):
  subject spans  DK1's question key (question_key.question_spans: quoted, possessor, of-complement, aux-complement, capitalised)
                 kept when the span keys a title of the store (Store.key_articles_many, the title and its base: the dump's only
                 aliases). A keyed span whose words are a contiguous run inside a longer keyed span is dropped: a part of a name
                 names less than the whole (the longer noun phrase is the more specific name).
  candidates     the articles the spans left key between them; none is `no subject span`, nothing.
  relation words the question's words (STEM: tantivy's simple tokenizer, lower case, the Snowball English stemmer: an existing
                 dependency of the store, so `producer` and `produced` meet) less the closed classes of English grammar (CLOSED:
                 question_key's WH, AUX, PREPOSITIONS, CONNECTORS, and the determiners, pronouns and the possessive clitic listed
                 below) and less every word of every keyed span (the subject's own words). None left: `no relation word`, nothing.
  sentence       EVERY atom of every candidate article that names its article's subject (DK1's names_subject) and is no
                 heading, read from the atom table by article id (no BM25 cap), kept when its stemmed words hold EVERY relation
                 word. None: `no sentence states the relation`, nothing.
  one article    the kept sentences must all lie in ONE article (the one thing of that name the question's relation is stated
                 of); kept sentences in two or more articles is `several articles state the relation`, nothing (the question's
                 words do not tell them apart). In the one article, the kept sentence BM25 on the question ranks first among the
                 article's best FETCH (Store.bm25 with the article as a filter), else the first kept one in the article's order.
REVISION 2 (2026-12-03), after revision 1's one dev run (76 dev questions: 0 gold, 0 wrong, 76 declined; `several articles` 50,
`no sentence states the relation` 21, `no subject span` 5): revision 1 asked the spans alone to name one article, and a name keys
every article of that name (a person, a film, a place), so it declined 50 of 76. Revision 2 tells the articles apart by the
question's own relation words instead: of several things of one name, the one whose article states the asked relation of its
subject. It still steers nothing when two articles state it. Its one dev run: 4 gold, 9 wrong, 63 declined (gate not met); all 13
steered atoms had several candidate articles and one relation word, and 7 of the 9 wrong lay in another candidate than the one
holding the gold: the uniqueness was tested on BM25's best 50 over all candidates pooled, so a second article stating the relation
past those 50 was never seen.
REVISION 3 (2026-12-03): uniqueness is shown over every subject-naming sentence of every candidate article (read from the atom
table by article id, the stemmed check in Python), not over a BM25 cap. Revisions that touched dev: 3; the last.
VERDICT (2026-12-03): revision 3 on dev: 4 gold, 5 wrong, 67 declined of 76 questions: the gate (0 wrong) is NOT met; the
held-out half was not replayed (results/modules-1201/se3-retriever-select-replay.json). Off, in no arm.
What it does not check: that the sentence's value is the asked one (a sentence holding every relation word may still state it of
another thing); the replay counts such atoms as wrong and the gate is zero.

CONSTANTS (each with its source):
  FETCH  50: the bound se3_oracle_facts.FETCH states (10x DK1's k for a short reply, search_steer.DK1_FETCH 5), a cost bound on
         the document reads of one BM25 query (each hit one random read of the index's doc store). Revision 3 uses it only to
         rank the kept sentences of the one article (a kept sentence past it is still steerable, by the article's order); it
         decides no article and no uniqueness. (Revision 1 first set 4096, the store's TIE_CAP, and was stopped on its first dev
         run for its cost before any result was read; revision 2 used 50 over all candidates pooled, which decided uniqueness:
         its note that the cap could cost coverage only was false.)
"""
from tools.dk1.question_key import AUX, CONNECTORS, PREPOSITIONS, WH

RULE = 'one-article+relation-3'
FETCH = 50
NO_SUBJECT = 'no subject span'
SEVERAL = 'several articles state the relation'
NO_RELATION = 'no relation word'
NO_SENTENCE = 'no sentence states the relation'

DETERMINERS = frozenset('a an the this that these those some any each every no'.split())               # English determiners
PRONOUNS = frozenset(('i me my mine we us our ours you your yours he him his she her hers it its they them their theirs '
                      'himself herself itself themselves').split())                                     # English personal pronouns
CLITIC = frozenset({'s'})   # the possessive clitic `'s`, split off by the simple tokenizer
CLOSED = WH | AUX | PREPOSITIONS | CONNECTORS | DETERMINERS | PRONOUNS | CLITIC

_AN = None


def _analyzer():
    global _AN
    if _AN is None:
        import tantivy as t
        _AN = t.TextAnalyzerBuilder(t.Tokenizer.simple()).filter(t.Filter.lowercase()).filter(t.Filter.stemmer('english')).build()
    return _AN


def words(text):
    """The text's words, lower case and stemmed, in order (the closed classes are stemmed too before they are compared)."""
    return list(_analyzer().analyze(text or ''))


def stem(word):
    w = words(word)
    return w[0] if w else ''


_CLOSED_STEMS = None


def closed():
    global _CLOSED_STEMS
    if _CLOSED_STEMS is None:
        _CLOSED_STEMS = frozenset(s for w in CLOSED for s in words(w)) | CLOSED
    return _CLOSED_STEMS


def _inside(short, long):
    n = len(short)
    return 0 < n < len(long) and any(long[i:i + n] == short for i in range(len(long) - n + 1))


def maximal(keyed):
    """[(span, rule, [article ids])] less every span whose words are a contiguous run inside a longer keyed span's words."""
    ws = [words(s) for s, _, _ in keyed]
    return [k for i, k in enumerate(keyed) if not any(_inside(ws[i], ws[j]) for j in range(len(keyed)) if j != i)]


def one_article(spans):
    """(article id, None) when the spans key exactly one article between them, else (None, the reason)."""
    arts = {str(a) for _, _, ids in spans for a in ids}
    if not arts:
        return None, NO_SUBJECT
    if len(arts) > 1:
        return None, SEVERAL
    return next(iter(arts)), None


def relation_terms(question, subject_spans):
    """The stemmed open-class words of the question that are not words of a subject span."""
    subj = {w for s in subject_spans for w in words(s)}
    return {w for w in words(question) if w not in closed() and w not in subj}


def states(terms, sentence):
    """Every relation word stands in the sentence (stemmed); an empty set states nothing."""
    return bool(terms) and terms <= set(words(sentence))


def select(store, question, keyed_spans):
    """(article id, [(atom_id, text, source_url, char_span, score)] best first, why): the sentences of THE RULE, or [] and the
    reason. keyed_spans: [(span, rule, [article ids])] of the question's spans that key a title."""
    import pyarrow.dataset as ds
    arts = sorted({str(a) for _, _, ids in maximal(keyed_spans) for a in ids})
    if not arts:
        return None, [], NO_SUBJECT
    terms = relation_terms(question, [s for s, _, _ in keyed_spans])
    if not terms:
        return None, [], NO_RELATION
    tab = store.atoms.to_table(columns=['atom_id', 'article_id', 'sent_idx', 'text', 'source_url', 'char_span', 'is_heading',
                                        'names_subject'], filter=ds.field('article_id').isin(arts))
    kept = [r for r in tab.to_pylist() if r['names_subject'] and not r['is_heading'] and states(terms, r['text'])]
    if not kept:
        return None, [], NO_SENTENCE
    art, why = one_article([(None, None, [str(r['article_id']) for r in kept])])
    if art is None:
        return None, [], why
    rank = {aid: (i, score) for i, (aid, score) in enumerate(store.bm25(question, FETCH, subject_only=True, articles=[art]))}
    kept.sort(key=lambda r: (rank.get(r['atom_id'], (FETCH, None))[0], r['sent_idx']))
    return art, [(r['atom_id'], r['text'], r['source_url'], list(r['char_span']) if r['char_span'] is not None else None,
                  rank.get(r['atom_id'], (None, None))[1]) for r in kept], None


def keyed_spans(store, question):
    """[(span, rule, [article ids])] of DK1's question spans that key a title of the store."""
    from tools.dk1.question_key import question_spans
    spans = question_spans(question)
    arts = store.key_articles_many([s for s, _ in spans])
    return [(s, r, [a['article_id'] for a in arts[s]]) for s, r in spans if arts[s]]
