"""DK1 measurement: gold alias in the top k atoms, ids and counts only. Invented rows and articles only."""
import json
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
    from tools.dk1 import fixture, measure as M, store as S


class AliasMatchTest(unittest.TestCase):
    def test_token_boundary(self):
        from tools.dk1.measure import gold_hit
        self.assertTrue(gold_hit(['Pellmouth'], 'Tara Quill was born in Pellmouth, in 1961.'))
        self.assertFalse(gold_hit(['Pell'], 'Tara Quill was born in Pellmouth.'))       # not a token inside a token
        self.assertFalse(gold_hit(['1'], 'born in 1961'))
        self.assertTrue(gold_hit(['The Hague'], 'She moved to Hague.'))                  # SQuAD normalisation drops "the"
        self.assertFalse(gold_hit(['the'], 'the end'))                                    # an alias that normalises to nothing


@unittest.skipUnless(HAVE, 'pyarrow, tantivy or blingfire not installed')
class MeasureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix='dk1-measure-'))
        fixture.write_dump(cls.tmp / 'dump')
        S.build(cls.tmp / 'dump', cls.tmp / 'store', dump_name='fixture')
        fixture.write_rows(cls.tmp / 'rows.jsonl', cls.tmp / 'popqa.tsv')
        (cls.tmp / 'subset.json').write_text(json.dumps(['popqa-2', 'popqa-3']), encoding='utf-8')
        cls.report = M.run(store_dir=cls.tmp / 'store', rows=cls.tmp / 'rows.jsonl', popqa_tsv=cls.tmp / 'popqa.tsv',
                           out_json=cls.tmp / 'res.json', details_dir=cls.tmp / 'details',
                           subsets={'control_missed': cls.tmp / 'subset.json'})

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def cell(self, arm, set_='popqa', group='all'):
        return self.report['arms'][arm]['sets'][set_][group]

    def test_bm25_counts(self):
        c = self.cell('bm25_question')
        self.assertEqual(c['questions'], 3)
        self.assertEqual(c['hit_at']['1'], 2)              # popqa-1 and popqa-2 at rank 1; popqa-3's gold is nowhere
        self.assertEqual(c['hit_at']['100'], 2)
        self.assertEqual(sorted(c['hit_ids']['1']), ['popqa-1', 'popqa-2'])
        self.assertEqual(self.cell('bm25_question', 'simpleqa')['hit_at']['1'], 1)

    def test_key_arms_only_where_the_row_gives_a_subject(self):
        self.assertEqual(self.cell('key_order')['questions'], 3)
        self.assertNotIn('simpleqa', self.report['arms']['key_order']['sets'])
        self.assertEqual(self.report['arms']['key_order']['no_subject'], {'simpleqa': 1})

    def test_groups(self):
        self.assertEqual(self.cell('bm25_question', group='side:tune')['questions'], 2)
        self.assertEqual(self.cell('bm25_question', group='subset:control_missed')['questions'], 2)
        self.assertIn('family:occupation|q1', self.report['arms']['bm25_question']['sets']['popqa'])

    def test_no_text_in_the_report(self):
        raw = (self.tmp / 'res.json').read_text(encoding='utf-8')
        for word in ('Pellmouth', 'politician', 'Tara', 'Quill', 'mayor', 'nowhere'):
            self.assertNotIn(word, raw)
        details = (self.tmp / 'details' / 'dk1-details.jsonl').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(details), 4 * 4 - 2)   # 4 rows x 4 arms, less the key arms' simpleqa row
        d = json.loads(details[0])
        self.assertIn('ranked', d)
        self.assertIn('gold_rank', d)


if __name__ == '__main__':
    unittest.main()
