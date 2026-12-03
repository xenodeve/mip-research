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


class QuestionSpansTest(unittest.TestCase):
    """The title spans read from the question's text alone (tools/dk1/question_key.py). Invented questions only."""
    def spans(self, q):
        from tools.dk1.question_key import question_spans
        return [s for s, _ in question_spans(q)]

    def rules(self, q):
        from tools.dk1.question_key import question_spans
        return {s: r for s, r in question_spans(q)}

    def test_possessive_is_cut_before_the_key(self):
        self.assertIn('Tara Quill', self.spans("What is Tara Quill's occupation?"))
        self.assertIn('Tara Quill', self.spans('What is Tara Quill’s occupation?'))
        self.assertNotIn("Tara Quill's", self.spans("What is Tara Quill's occupation?"))

    def test_sentence_initial_wh_word_is_no_key(self):
        sp = self.spans('Who founded Ostrava Glassworks?')
        self.assertIn('Ostrava Glassworks', sp)
        self.assertNotIn('Who', sp)
        self.assertFalse(any(s.split()[0] in ('Who', 'In', 'What', 'Which') for s in sp))
        self.assertNotIn('In', self.spans('In what city was Tara Quill born?'))

    def test_a_question_that_begins_with_a_name(self):
        self.assertIn('Lumen Harbor', self.spans('Lumen Harbor lies in which country?'))

    def test_aux_complement_drops_the_final_participle(self):
        r = self.rules('In what city was dorn velk born?')       # a lowercase name: only the pattern rule reaches it
        self.assertEqual(r.get('dorn velk'), 'aux_complement')

    def test_of_complement(self):
        r = self.rules('Who was the producer of the glass bell?')
        self.assertEqual(r.get('the glass bell'), 'of_complement')

    def test_quoted_span(self):
        self.assertIn('the long road home', self.spans('Who wrote "the long road home"?'))
        self.assertIn('Grey Water', self.spans('Who sang “Grey Water” in 1990?'))

    def test_connectors_bridge_and_pieces_are_kept(self):
        sp = self.spans('When did the Bank of Veloria open in Lumen Harbor?')
        self.assertIn('Bank of Veloria', sp)
        self.assertIn('Veloria', sp)
        self.assertIn('Lumen Harbor', sp)
        self.assertNotIn('Bank of Veloria open in Lumen Harbor', sp)   # a lowercase word that is no connector ends the run

    def test_numerals_continue_a_name(self):
        self.assertIn('Kestrel 9', self.spans('When was Kestrel 9 launched?'))

    def test_no_span_twice_and_none_empty(self):
        from tools.igc.suite_score import normalize_answer
        sp = self.spans('What is the capital of Veloria?')
        keys = [normalize_answer(s) for s in sp]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all(keys))
        self.assertEqual(self.spans('what is it?'), [s for s in self.spans('what is it?') if normalize_answer(s)])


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
        for arm in M.ORACLE_ARMS:
            self.assertEqual(self.cell(arm)['questions'], 3)
            self.assertNotIn('simpleqa', self.report['arms'][arm]['sets'])
            self.assertEqual(self.report['arms'][arm]['no_subject'], {'simpleqa': 1})

    def test_oracle_arms_are_labelled(self):
        self.assertEqual(M.ORACLE_ARMS, ('oracle_subject_key_order', 'oracle_subject_key_bm25'))
        self.assertNotIn('key_order', self.report['arms'])
        for arm in M.ARMS:
            self.assertEqual(self.report['arms'][arm]['key_source'], 'oracle_subject' if arm in M.ORACLE_ARMS else
                             'question_text' if arm == 'question_key_bm25' else None)

    def test_question_key_arm_counts_every_row(self):
        c = self.cell('question_key_bm25')
        self.assertEqual(c['questions'], 3)                     # every row, no subject needed
        self.assertEqual(sorted(c['hit_ids']['1']), ['popqa-1', 'popqa-2'])
        s = self.cell('question_key_bm25', 'simpleqa')
        self.assertEqual((s['questions'], s['hit_at']['1']), (1, 1))     # SimpleQA too: the key comes from the question
        self.assertEqual(self.report['arms']['question_key_bm25']['no_subject'], {})
        self.assertEqual(self.report['arms']['question_key_bm25']['no_key'], {})
        self.assertEqual(self.report['arms']['question_key_bm25']['keyed'], {'popqa': 3, 'simpleqa': 1})

    def test_groups(self):
        self.assertEqual(self.cell('bm25_question', group='side:tune')['questions'], 2)
        self.assertEqual(self.cell('bm25_question', group='subset:control_missed')['questions'], 2)
        self.assertIn('family:occupation|q1', self.report['arms']['bm25_question']['sets']['popqa'])

    def test_no_text_in_the_report(self):
        raw = (self.tmp / 'res.json').read_text(encoding='utf-8')
        for word in ('Pellmouth', 'politician', 'Tara', 'Quill', 'mayor', 'nowhere', 'Ostrava', 'Lumen', 'Harbor'):
            self.assertNotIn(word, raw)
        details = (self.tmp / 'details' / 'dk1-details.jsonl').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(details), 4 * 5 - 2)   # 4 rows x 5 arms, less the two oracle arms' simpleqa row
        d = json.loads(details[0])
        self.assertIn('ranked', d)
        self.assertIn('gold_rank', d)


if __name__ == '__main__':
    unittest.main()
