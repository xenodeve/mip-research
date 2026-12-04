"""scripts/pc/syntax_counts.py: MIP-Syntax's S1-S5 counts of a run's records (SY4 / SY6), on synthetic rows and records only: no set file
is read. Needs MIP_TOK=<the 4B's tokenizer folder> (the call form and the template's literals are read from its chat template)."""
import os
import unittest
from pathlib import Path

from scripts.pc import bfcl_rows as br
from scripts.pc import syntax_counts as sc
from tools.igc import suite_score as s

TOK_DIR = os.environ.get('MIP_TOK', '')
HAVE_TOK = bool(TOK_DIR) and (Path(TOK_DIR) / 'tokenizer.json').exists()

FN = {'name': 'pkg.f', 'description': 'd.', 'parameters': {'type': 'dict', 'properties': {
    'n': {'type': 'integer', 'description': 'n.'}, 'b': {'type': 'boolean', 'description': 'b.'}}, 'required': ['n']}}


def row(rid, gold, set_name='S'):
    raw = {'id': rid, 'question': [[{'role': 'user', 'content': 'Do it.'}]], 'function': [FN]}
    r, why = br.make_row(set_name, raw, {'id': rid, 'ground_truth': [{'pkg.f': gold}]})
    assert why is None, why
    return s.suite_row(r)


def call(args):
    return '<tool_call>\n<function=pkg_f>\n%s</function>\n</tool_call>' % ''.join('<parameter=%s>\n%s\n</parameter>\n' % kv for kv in args)


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class Counts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from transformers import AutoTokenizer
        cls.tok = AutoTokenizer.from_pretrained(TOK_DIR)
        cls.rows = {r['id']: r for r in (row('a', {'n': [3], 'b': [True]}), row('c', {'n': [4]}, set_name='T'))}

    def rec(self, rid, sample, text, syntax=True):
        from tools.igc.syntax_guard import answer_record
        out = dict(id=rid, sample=sample, text=text)
        if syntax:
            out['syntax'] = answer_record(self.tok, self.tok.encode(text, add_special_tokens=False),
                                          self.tok.convert_tokens_to_ids('</think>'), self.rows[rid]['tools'])
        return out

    def test_synthetic_records(self):
        recs = [
            # the thinking: a call with the template's `True` (a literal, not S2) and a python block that cannot parse (S4)
            self.rec('bfcl-a', 0, 'x ' + call([('n', '3'), ('b', 'True')]) + '\n```python\nfor i in\nx = 1\n```\n</think>\n\n'
                     + call([('n', '3'), ('b', 'true')])),
            # the answer: a required key missing (S2) and a call left open (S5)
            self.rec('bfcl-a', 1, 'x</think>\n\n' + call([('b', 'false')]) + '\n<tool_call>\n<function=pkg_f>\n<parameter=n>\n3'),
            # the JSON form (S3), from a run without --syntax-count
            self.rec('bfcl-c', 0, 'x</think>\n\n<tool_call>\n{"name": "pkg_f", "arguments": {"n": 4}}\n</tool_call>', syntax=False),
            dict(id='not-a-row', sample=0, text='x')]
        c = sc.count(recs, self.rows, self.tok)
        self.assertEqual((c['answers'], c['questions'], c['records_without_a_row']), (3, 2, ['not-a-row']))
        d = c['calls_by_the_dispatcher']
        self.assertEqual(d['think template literal']['count'], 1)
        self.assertEqual(d['answer ok'], dict(count=1, answers=1, questions=1, questions_by_set={'S': 1}))
        self.assertEqual((d['answer S2']['count'], d['answer S5']['count'], d['answer S3']['count']), (1, 1, 1))
        self.assertEqual(d['answer S3']['questions_by_set'], {'T': 1})
        self.assertEqual(d['answer calls'], dict(count=4, answers=3, questions=2, questions_by_set={'S': 1, 'T': 1}))
        self.assertNotIn('think S2', d)
        b = c['blocks_by_syntax_count']
        self.assertEqual(b['think S4 python']['count'], 1)
        self.assertNotIn('think S3 call', b)                       # the literal reads in the grammar too
        self.assertEqual(b['answer S3 call']['count'], 1)          # the required key missing, marked where the end begins
        self.assertEqual(b['answer S5 call']['count'], 1)
        self.assertEqual(c['records without --syntax-count']['questions'], 1)

    def test_blocks_read_again_from_ids(self):
        import json
        text = 'x</think>\n\n' + call([('b', 'true')])          # n required: the fixed reader marks it
        old = dict(id='bfcl-a', sample=0, text=text, syntax=dict(engine='old', blocks=[dict(kind='call', place='answer', open_at=3,
                                                                                             close_at=9, broken_at=None)]))
        ids = json.dumps(dict(id='bfcl-a', sample=0, out_ids=self.tok.encode(text, add_special_tokens=False)))
        self.assertEqual(sc.reread(self.tok, [old], self.rows, [ids]), 1)
        self.assertIsNotNone(old['syntax']['blocks'][0]['broken_at'])
        self.assertEqual(sc.count([old], self.rows, self.tok)['blocks_by_syntax_count']['answer S3 call']['count'], 1)

    def test_the_gate_gold_calls_count_no_break(self):
        for json_values in (True, False):
            c = sc.count(sc.gold_records(self.tok, self.rows, json_values=json_values), self.rows, self.tok)
            d, b = c['calls_by_the_dispatcher'], c['blocks_by_syntax_count']
            self.assertFalse([k for k in d if k.split()[1] in ('S2', 'S3', 'S5')], d)
            self.assertFalse([k for k in b if ' S' in k], b)
            lit = d.get('answer template literal', {}).get('count', 0)
            self.assertEqual(lit, 0 if json_values else 1, d)    # row a's `b: True` as the template writes it

    def test_json_schema_rows_and_reach(self):
        schema = {'type': 'object', 'required': ['a'], 'properties': {'a': {'type': 'integer'}, 'c': {'type': 'string',
                                                                                                    'pattern': '^x$'}}}
        rows = dict(self.rows)
        for i in range(6):
            rows['jsb-%d' % i] = s.suite_row(dict(id='jsb-%d' % i, suite='parse_json', question='q', schema=schema, set='J'))
        head = 'x</think>\n\n```json\n'
        texts = [head + '{"c": "x"}\n```',            # S2 hold (required)
                 head + '{"a": 1,}\n```',              # S1
                 head + '{"a": 1',                     # S5
                 head + '{"a": "1"}\n```',             # S2 hold (type)
                 head + '{"a": 1, "c": "y"}\n```',     # S2 other (pattern): not reach
                 head + '{"a": 1}\n```']               # ok
        recs = [self.rec_any(rows, 'jsb-%d' % i, 0, t) for i, t in enumerate(texts)]
        c = sc.count(recs, rows, self.tok)
        self.assertEqual({k: v['questions'] for k, v in c['json_replies'].items()},
                         {'reply S2 hold': 2, 'reply S1': 1, 'reply S5': 1, 'reply S2 other': 1, 'reply ok': 1})
        self.assertEqual(c['s2_keywords']['S2 keyword pattern']['questions'], 1)
        self.assertEqual(c['reach'], {'J': dict(questions=4, room=False)})   # S1, S5 and two S2 hold; S2 other apart

    def test_reach_lists_every_set_and_skips_thinking_blocks(self):
        rows = dict(self.rows)
        rows['jsb-t'] = s.suite_row(dict(id='jsb-t', suite='parse_json', question='q', schema={'type': 'integer'}, set='K'))
        recs = [self.rec_any(rows, 'jsb-t', 0, 'x\n```json\n{"a": 1,}\n```\n</think>\n\n```json\n3\n```'),   # S1 sketch in the thinking
                self.rec_any(rows, 'bfcl-a', 0, 'x</think>\n\n' + call([('n', '3')]))]                       # an ok call, set S
        c = sc.count(recs, rows, self.tok)
        self.assertIn('think S1 json', c['blocks_by_syntax_count'])          # still counted
        self.assertEqual(c['reach'], {'K': dict(questions=0, room=False), 'S': dict(questions=0, room=False)})

    def rec_any(self, rows, rid, sample, text):
        from tools.igc.syntax_guard import answer_record
        return dict(id=rid, sample=sample, text=text, syntax=answer_record(
            self.tok, self.tok.encode(text, add_special_tokens=False), self.tok.convert_tokens_to_ids('</think>'), rows[rid].get('tools')))


if __name__ == '__main__':
    unittest.main()
