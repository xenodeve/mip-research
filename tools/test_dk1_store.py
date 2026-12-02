"""DK1 store: the streaming build, its resume after a kill, sentence-level BM25 and the title key. Invented articles only."""
import os
import shutil
import subprocess
import sys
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
    from tools.dk1 import fixture, store as S

ROOT = Path(__file__).resolve().parents[1]


def build_in_child(dump, out, crash=None):
    """The build in its own process, so a crash point is a real kill (os._exit: no cleanup, no flush, the writer not dropped)."""
    env = dict(os.environ)
    env.pop('DK1_CRASH', None)
    if crash:
        env['DK1_CRASH'] = crash
    code = ('import sys; sys.path.insert(0, sys.argv[1]); from tools.dk1 import store; '
            'store.build(sys.argv[2], sys.argv[3], dump_name="fixture")')
    return subprocess.run([sys.executable, '-I', '-c', code, str(ROOT), str(dump), str(out)], env=env,
                          capture_output=True, text=True)


@unittest.skipUnless(HAVE, 'pyarrow, tantivy or blingfire not installed')
class StoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix='dk1-store-'))
        cls.dump = cls.tmp / 'dump'
        fixture.write_dump(cls.dump)
        cls.out = cls.tmp / 'clean'
        r = build_in_child(cls.dump, cls.out)
        assert r.returncode == 0, r.stderr
        cls.store = S.Store(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.store = None
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def text_of(self, hits):
        texts = self.store.texts([h[0] for h in hits])
        return [texts[h[0]] for h in hits]

    def test_bm25_ranks_the_right_sentence_first(self):
        hits = self.store.bm25('In what city was Tara Quill born?', 5)
        self.assertEqual(self.text_of(hits)[0], 'Tara Quill is a politician by occupation, born in Pellmouth in 1961.')

    def test_bm25_query_with_operator_words_and_punctuation(self):
        hits = self.store.bm25('Who is the mayor of "Lumen Harbor" AND NOT (OR)?: +-*', 3)
        self.assertEqual(self.text_of(hits)[0], 'The mayor of Lumen Harbor is Tara Quill.')
        self.assertEqual(self.store.bm25('?!', 3), [])

    def test_ties_sort_by_atom_id(self):
        hits = self.store.bm25('zzzfiller', 50)
        scores = [h[1] for h in hits]
        self.assertEqual(hits, sorted(hits, key=lambda h: (-h[1], h[0])))
        self.assertGreater(len(scores), 1)
        # k inside a tied group of three: always the two smallest atom ids, whatever the segment layout
        self.assertEqual([h[0] for h in self.store.bm25('zzzfiller', 2)], ['50-0', '51-0'])

    def test_tie_cap_is_counted(self):
        old, S.TIE_CAP = S.TIE_CAP, 2
        try:
            before = self.store.tie_capped
            self.assertEqual(len(self.store.bm25('zzzfiller', 1)), 1)
            self.assertEqual(self.store.tie_capped, before + 1)
        finally:
            S.TIE_CAP = old

    def test_filter_adds_nothing_to_the_score(self):
        q = 'Who is the mayor of Lumen Harbor?'
        plain = dict(self.store.bm25(q, 100))
        for atom, score in self.store.key_bm25(q, 'Tara Quill', 10):
            self.assertAlmostEqual(score, plain[atom], places=5)

    def test_subject_only_population(self):
        hits = self.store.bm25('bottles', 10, subject_only=True)
        self.assertEqual(hits, [])          # "It makes bottles." does not name its subject
        self.assertTrue(self.store.bm25('bottles', 10))

    def test_title_key(self):
        arts = self.store.key_articles('Mercury')
        self.assertEqual([a['kind'] for a in arts], ['title_base', 'title_base'])
        self.assertEqual([a['article_id'] for a in arts], ['40', '41'])       # numeric order, fixed
        self.assertEqual([a['kind'] for a in self.store.key_articles('the tara quill')], ['title'])
        self.assertEqual(self.store.key_articles('Nobody Here'), [])

    def test_key_atoms_in_article_order(self):
        hits = self.store.key_atoms('Tara Quill', 10)
        self.assertEqual([h[0] for h in hits], ['21-0', '21-1', '21-2'])

    def test_key_bm25_stays_inside_the_subject(self):
        hits = self.store.key_bm25('Who is the mayor of Lumen Harbor?', 'Tara Quill', 10)
        self.assertTrue(hits)
        self.assertTrue(all(h[0].startswith('21-') for h in hits))

    def test_stored_atoms_keep_url_and_char_span(self):
        arts = {a[0]: a[2] for f in fixture.FILES for a in f}
        rows = self.store.atom_rows()
        self.assertTrue(rows)
        for r in rows:
            a, b = r['char_span']
            self.assertEqual(arts[r['article_id']][a:b], r['text'])
            self.assertEqual(r['source_url'], f"https://en.wikipedia.org/wiki?curid={r['article_id']}")

    def test_second_build_is_a_no_op(self):
        n = self.store.num_docs()
        r = build_in_child(self.dump, self.out)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(S.Store(self.out).num_docs(), n)

    def assert_same_as_clean(self, out):
        a, b = S.Store(self.out), S.Store(out)
        self.assertEqual(a.atom_rows(), b.atom_rows())
        self.assertEqual(a.num_docs(), b.num_docs())
        for q in ('In what city was Tara Quill born?', 'Who is the mayor of Lumen Harbor?', 'glass maker founded', 'zzzfiller'):
            self.assertEqual(a.bm25(q, 100), b.bm25(q, 100), q)

    def test_resume_after_kill(self):
        for crash in ('after_file:1', 'mid_file:2', 'after_commit:2'):
            with self.subTest(crash=crash):
                out = self.tmp / ('resume-' + crash.replace(':', '-'))
                r = build_in_child(self.dump, out, crash)
                self.assertEqual(r.returncode, 3, r.stderr)       # the crash hook's exit code: the kill happened
                r = build_in_child(self.dump, out)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assert_same_as_clean(out)


if __name__ == '__main__':
    unittest.main()
