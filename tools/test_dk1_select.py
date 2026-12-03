"""DK1's article and sentence selection for the live Search retriever, `dk1-select` (modules master plan SE3, DK2; 2026-12-03):
written before the code. Invented articles and questions only (tools/dk1/fixture.py and strings in this file).

The case: a question names its subject with its own words; those words may name several articles (one name, several things),
and the subject's article states many relations of which the question asks one. A sentence is evidence for the question only when
its article is the one thing the question's words name, and it names the subject and holds the words the question uses for the
relation. Otherwise nothing is steered (abstaining is allowed; a wrong atom stops Search)."""
import shutil
import tempfile
import unittest
from pathlib import Path

try:
    import blingfire  # noqa: F401
    import pyarrow  # noqa: F401
    import tantivy  # noqa: F401
    HAVE = True
except ImportError:
    HAVE = False

if HAVE:
    from tools.dk1 import fixture, select as SEL
    from tools.igc import search_steer as SS


@unittest.skipUnless(HAVE, 'pyarrow, tantivy or blingfire not installed')
class Spans(unittest.TestCase):
    def test_a_span_inside_a_longer_keyed_span_is_dropped(self):
        keyed = [('Lumen Harbor', 'of_complement', ['20']), ('Harbor', 'capitalised', ['77']), ('Veloria', 'capitalised', ['5'])]
        self.assertEqual([s for s, _, _ in SEL.maximal(keyed)], ['Lumen Harbor', 'Veloria'])

    def test_a_possessive_span_still_contains_its_name(self):
        keyed = [("Tara Quill's", 'possessor', ['21']), ('Tara Quill', 'capitalised', ['21']), ('Quill', 'capitalised', ['9'])]
        self.assertEqual(sorted(s for s, _, _ in SEL.maximal(keyed)), ["Tara Quill's"])

    def test_one_article_or_none(self):
        self.assertEqual(SEL.one_article([('Tara Quill', 'capitalised', ['21'])]), ('21', None))
        self.assertEqual(SEL.one_article([('Tara Quill', 'capitalised', ['21']), ('Tara Quill (poet)', 'quoted', ['21'])]), ('21', None))
        self.assertEqual(SEL.one_article([('Mercury', 'possessor', ['40', '41'])]), (None, SEL.SEVERAL))
        self.assertEqual(SEL.one_article([('Lumen Harbor', 'of_complement', ['20']), ('Veloria', 'capitalised', ['5'])]),
                         (None, SEL.SEVERAL))
        self.assertEqual(SEL.one_article([]), (None, SEL.NO_SUBJECT))


@unittest.skipUnless(HAVE, 'pyarrow, tantivy or blingfire not installed')
class Relation(unittest.TestCase):
    def test_the_relation_words_are_the_open_class_words_outside_the_subject(self):
        self.assertEqual(SEL.relation_terms("What is Tara Quill's occupation?", ["Tara Quill's"]), {SEL.stem('occupation')})
        self.assertEqual(SEL.relation_terms('In what city was Tara Quill born?', ['Tara Quill']), {SEL.stem('city'), 'born'})
        self.assertEqual(SEL.relation_terms('Who is Tara Quill?', ['Tara Quill']), set())

    def test_every_relation_word_must_stand_in_the_sentence_up_to_its_stem(self):
        terms = SEL.relation_terms('Who produced Glass Song?', ['Glass Song'])
        self.assertTrue(SEL.states(terms, 'Glass Song is a song produced by Wren Abbott.'))
        self.assertTrue(SEL.states(SEL.relation_terms('Who was the producer of Glass Song?', ['Glass Song']),
                                   'Glass Song is a song whose producer was Wren Abbott.'))
        self.assertFalse(SEL.states(SEL.relation_terms('In what city was Tara Quill born?', ['Tara Quill']),
                                    'Tara Quill was born in Pellmouth in 1961.'))   # 'city' is not stated
        self.assertFalse(SEL.states(set(), 'Tara Quill was born in Pellmouth.'))   # no relation word: no evidence


class FakeStore:
    """Store.bm25 and Store.atoms over a list of (atom_id, article_id, text): BM25 replaced by the list order; every atom names its
    subject, none is a heading."""
    def __init__(self, atoms):
        import pyarrow as pa
        import pyarrow.dataset as ds
        self.rows = atoms
        self.atoms = ds.dataset(pa.table(dict(atom_id=[a for a, _, _ in atoms], article_id=[b for _, b, _ in atoms],
                                              text=[t for _, _, t in atoms], source_url=['u'] * len(atoms),
                                              char_span=[[0, 1]] * len(atoms), is_heading=[False] * len(atoms),
                                              names_subject=[True] * len(atoms), sent_idx=list(range(len(atoms))))))

    def bm25(self, question, k, subject_only=False, articles=None, require=None):
        return [(a, 1.0) for a, b, _ in self.rows if articles is None or b in articles][:k]


@unittest.skipUnless(HAVE, 'pyarrow, tantivy or blingfire not installed')
class Select(unittest.TestCase):
    Q = 'Who directed Glass Song?'
    KEYED = [('Glass Song', 'capitalised', ['1', '2'])]

    def test_the_one_article_that_states_the_relation(self):
        st = FakeStore([('1-0', '1', 'Glass Song is a 1990 song by Wren Abbott.'),
                        ('2-0', '2', 'Glass Song is a 1971 film directed by Ada Lune.')])
        art, rows, why = SEL.select(st, self.Q, self.KEYED)
        self.assertEqual((art, [r[0] for r in rows], why), ('2', ['2-0'], None))

    def test_two_articles_that_state_the_relation_are_declined(self):
        st = FakeStore([('1-0', '1', 'Glass Song is a 1990 music video directed by Wren Abbott.'),
                        ('2-0', '2', 'Glass Song is a 1971 film directed by Ada Lune.')])
        self.assertEqual(SEL.select(st, self.Q, self.KEYED), (None, [], SEL.SEVERAL))

    def test_a_second_article_is_read_however_low_its_bm25(self):
        # revision 3: uniqueness is shown over every subject sentence of every candidate, not over BM25's best FETCH
        rows = [('2-0', '2', 'Glass Song is a 1971 film directed by Ada Lune.')]
        rows += [(f'2-{i}', '2', f'Glass Song had a scene {i}.') for i in range(1, SEL.FETCH + 5)]
        rows += [('1-0', '1', 'Glass Song is a 1990 music video directed by Wren Abbott.')]
        self.assertEqual(SEL.select(FakeStore(rows), self.Q, self.KEYED), (None, [], SEL.SEVERAL))

    def test_no_sentence_states_the_relation(self):
        st = FakeStore([('1-0', '1', 'Glass Song is a 1990 song by Wren Abbott.')])
        self.assertEqual(SEL.select(st, self.Q, self.KEYED), (None, [], SEL.NO_SENTENCE))

    def test_an_article_outside_the_keyed_ones_is_never_read(self):
        st = FakeStore([('9-0', '9', 'Glass Song is a 1971 film directed by Ada Lune.')])
        self.assertEqual(SEL.select(st, self.Q, self.KEYED)[2], SEL.NO_SENTENCE)


@unittest.skipUnless(HAVE, 'pyarrow, tantivy or blingfire not installed')
class Store(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.test_dk1_store import build_in_child
        cls.tmp = Path(tempfile.mkdtemp(prefix='dk1-select-'))
        fixture.write_dump(cls.tmp / 'dump')
        r = build_in_child(cls.tmp / 'dump', cls.tmp / 'store')
        assert r.returncode == 0, r.stderr
        cls.ret = SS.make_retriever('dk1-select', store=cls.tmp / 'store')

    @classmethod
    def tearDownClass(cls):
        cls.ret.close()
        cls.ret = None
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_the_one_article_and_the_sentence_that_states_the_relation(self):
        a, = self.ret.retrieve('popqa-1', 'Who is the mayor of Lumen Harbor?')[:1]
        self.assertEqual(a.text, 'The mayor of Lumen Harbor is Tara Quill.')
        self.assertTrue(a.source_url.endswith('curid=20'))
        a, = self.ret.retrieve('popqa-1', "What is Tara Quill's occupation?")[:1]
        self.assertTrue(a.text.startswith('Tara Quill is a politician by occupation'))

    def test_a_name_of_several_articles_is_told_apart_by_the_relation(self):
        # 'Mercury' keys the planet and the element; only the element's article states a symbol
        a = self.ret.retrieve('x', "What is Mercury's symbol?")[0]
        self.assertEqual(a.text, 'Mercury is a chemical element with the symbol Hg.')
        self.assertTrue(a.source_url.endswith('curid=41'))

    def test_a_sentence_that_does_not_state_every_relation_word_is_declined(self):
        self.assertEqual(self.ret.retrieve('x', 'In what city was Tara Quill born?'), [])   # no sentence holds 'city'
        self.assertEqual(self.ret.last_why, SEL.NO_SENTENCE)

    def test_no_span_keys_a_title(self):
        self.assertEqual(self.ret.retrieve('x', 'Who painted the blue door?'), [])
        self.assertEqual(self.ret.last_why, SEL.NO_SUBJECT)

    def test_the_live_dk1_retriever_is_unchanged(self):
        self.assertEqual(SS.make_retriever('dk1', store=self.tmp / 'store').name, 'dk1')


if __name__ == '__main__':
    unittest.main()
