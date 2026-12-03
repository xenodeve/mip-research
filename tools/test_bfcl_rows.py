"""scripts/pc/bfcl_rows.py: BFCL single-turn as tir4b rows of suite `tool_call` (MIP-Syntax SY6, MIP-Tools TL8), on synthetic rows
only: no set file is read here. MIP_TOK=<the 4B's tokenizer folder> adds the gate on the 4B's tokenizer: a call rendered from a row's
gold by the chat template reads unbroken through --syntax-count's reader, and broken calls are marked."""
import copy
import hashlib
import os
import unittest
from pathlib import Path

from scripts.pc import bfcl_rows as br
from tools.igc import suite_score as s

TOK_DIR = os.environ.get('MIP_TOK', '')
HAVE_TOK = bool(TOK_DIR) and (Path(TOK_DIR) / 'tokenizer.json').exists()

FN = {'name': 'math.hypot', 'description': 'Norm.', 'parameters': {'type': 'dict', 'properties': {
    'x': {'type': 'integer', 'description': 'x.'},
    'y': {'type': 'float', 'description': 'y.'},
    'tags': {'type': 'array', 'items': {'type': 'float'}, 'description': 't.'},
    'pair': {'type': 'tuple', 'items': {'type': 'integer'}, 'description': 'p.'},
    'opts': {'type': 'dict', 'properties': {'mode': {'type': 'string', 'description': 'm.'},
                                            'deep': {'type': 'any', 'description': 'd.'}}, 'description': 'o.'},
    'flag': {'description': 'no type.'},
    'unit': {'type': 'string', 'enum': ['m', 'cm'], 'description': 'u.'}},
    'required': ['x', 'y']}}
RAW = {'id': 'simple_python_9', 'question': [[{'role': 'user', 'content': 'Find it.'}]], 'function': [FN]}
GOLD = {'id': 'simple_python_9', 'ground_truth': [{'math.hypot': {'x': [4], 'y': [5.0, 5], 'unit': ['', 'm'], 'tags': [[1.0, 2.0]]}}]}


class Split(unittest.TestCase):
    def test_the_tools_draft_salt(self):
        for st, rid in (('BFCL_v4_simple_python', 'simple_python_0'), ('BFCL_v3_multiple', 'multiple_7'),
                        ('BFCL_v3_parallel', 'parallel_199')):
            d = hashlib.sha256(('tools-1201:' + st + ':' + rid).encode()).hexdigest()[0]
            self.assertEqual(br.half(st, rid), 'arm' if d in '01234567' else 'final')

    def test_hash_rank_is_the_split_hash(self):
        self.assertEqual(br.split_hash('S', 'a'), hashlib.sha256(b'tools-1201:S:a').hexdigest())


class Convert(unittest.TestCase):
    def test_types_mapped_as_bfcl_does(self):
        before = copy.deepcopy(FN)
        t = br.convert_function(FN)
        self.assertEqual(FN, before)   # the set's function is not changed in place
        self.assertEqual(t['type'], 'function')
        f = t['function']
        self.assertEqual(f['name'], 'math_hypot')   # BFCL's OSS-model style: '.' -> '_'
        p = f['parameters']
        self.assertEqual(p['type'], 'object')
        q = p['properties']
        self.assertEqual(q['x']['type'], 'integer')
        self.assertEqual((q['y']['type'], q['y']['format']), ('number', 'float'))
        self.assertTrue(q['y']['description'].endswith(' This is a float type value.'))
        self.assertEqual((q['tags']['type'], q['tags']['items']['type']), ('array', 'number'))
        self.assertEqual((q['pair']['type'], q['pair']['items']['type']), ('array', 'integer'))
        self.assertEqual(q['opts']['type'], 'object')
        self.assertEqual(q['opts']['properties']['deep']['type'], 'string')   # any -> string
        self.assertEqual(q['flag']['type'], 'string')   # no type -> string
        self.assertEqual(p['required'], ['x', 'y'])

    def test_schema_is_valid_json_schema(self):
        self.assertEqual(br.schema_errors(br.convert_function(FN)), None)
        bad = br.convert_function(FN)
        bad['function']['parameters']['properties']['x']['type'] = 'integr'
        self.assertIsNotNone(br.schema_errors(bad))

    def test_unknown_item_type_is_string_not_a_crash(self):
        f = copy.deepcopy(FN)
        f['parameters']['properties']['tags']['items']['type'] = 'Widget'
        self.assertEqual(br.convert_function(f)['function']['parameters']['properties']['tags']['items']['type'], 'string')


class Gold(unittest.TestCase):
    def test_canonical_call(self):
        calls = br.canonical_calls(GOLD['ground_truth'])
        self.assertEqual(calls, [{'name': 'math_hypot', 'arguments': {'x': 4, 'y': 5.0, 'tags': [1.0, 2.0]}}])   # '' = may be omitted

    def test_possible_keeps_every_alternative_renamed(self):
        p = br.possible(GOLD['ground_truth'])
        self.assertEqual(p, [{'math_hypot': {'x': [4], 'y': [5.0, 5], 'unit': ['', 'm'], 'tags': [[1.0, 2.0]]}}])

    def test_a_required_key_is_kept_even_when_it_may_be_omitted(self):
        gt = [{'math.hypot': {'x': ['', 3], 'y': [1.0], 'unit': ['', 'm']}}]
        self.assertEqual(br.canonical_calls(gt, required={'math_hypot': ['x', 'y']}),
                         [{'name': 'math_hypot', 'arguments': {'x': 3, 'y': 1.0}}])

    def test_a_gold_that_breaks_its_own_schema_is_dropped(self):
        bad = {'id': RAW['id'], 'ground_truth': [{'math.hypot': {'x': ['four'], 'y': [5.0]}}]}
        self.assertEqual(br.make_row('S', RAW, bad)[1], 'the gold breaks its own schema')

    def test_nested_dict_gold_takes_first_alternatives(self):
        gt = [{'f': {'opts': [{'mode': ['a', 'b'], 'deep': ['', 'x']}]}}]
        self.assertEqual(br.canonical_calls(gt), [{'name': 'f', 'arguments': {'opts': {'mode': 'a'}}}])


class Row(unittest.TestCase):
    def test_row_loads_through_suite_row(self):
        row, reason = br.make_row('BFCL_v4_simple_python', RAW, GOLD)
        self.assertIsNone(reason)
        self.assertEqual(s.suite_row(row)['suite'], 'tool_call')
        self.assertEqual(row['id'], 'bfcl-simple_python_9')
        self.assertEqual(row['question'], 'Find it.')
        self.assertEqual(row['set'], 'BFCL_v4_simple_python')
        self.assertEqual(row['answer'], br.canonical_calls(GOLD['ground_truth']))
        self.assertEqual(row['tools'][0]['function']['name'], 'math_hypot')

    def test_a_reply_with_the_gold_call_scores_right(self):
        row, _ = br.make_row('BFCL_v4_simple_python', RAW, GOLD)
        text = ('ok</think>\n\n<tool_call>\n<function=math_hypot>\n<parameter=x>\n4\n</parameter>\n<parameter=y>\n5.0\n</parameter>\n'
                '<parameter=tags>\n[1.0, 2.0]\n</parameter>\n</function>\n</tool_call>')
        self.assertTrue(s.right(s.suite_row(row), text))

    def test_rows_that_do_not_fit_are_dropped_with_a_reason(self):
        two = dict(RAW, question=[[{'role': 'user', 'content': 'a'}], [{'role': 'user', 'content': 'b'}]])
        self.assertEqual(br.make_row('S', two, GOLD)[1], 'not one user turn')
        self.assertEqual(br.make_row('S', RAW, dict(GOLD, id='other'))[1], 'gold id differs')
        nogold = br.convert_function(FN)   # the gold names a function the row does not offer
        self.assertEqual(br.make_row('S', RAW, dict(GOLD, ground_truth=[{'nope': {}}]))[1], 'gold names a function not offered')
        self.assertTrue(nogold)


class Draw(unittest.TestCase):
    def test_first_by_hash_rank_seen_left_out(self):
        rows = [dict(id='bfcl-r%d' % i, set='S', bfcl_id='r%d' % i) for i in range(40)]
        ranked = br.rank(rows)
        self.assertEqual([r['id'] for r in ranked], sorted((r['id'] for r in rows), key=lambda i: br.split_hash('S', i[5:])))
        got = br.first(ranked, 5, seen={ranked[0]['bfcl_id']})
        self.assertEqual(got, ranked[1:6])


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class TokenGate(unittest.TestCase):
    """The bed can show the claim: the gold call, as the 4B's template writes it, reads unbroken; a broken one is marked."""
    @classmethod
    def setUpClass(cls):
        from transformers import AutoTokenizer
        cls.tok = AutoTokenizer.from_pretrained(TOK_DIR)
        cls.row = s.suite_row(br.make_row('BFCL_v4_simple_python', RAW, GOLD)[0])

    def test_gold_rendered_reads_unbroken_and_right(self):
        g = br.gate_row(self.tok, self.row)
        self.assertEqual((g['blocks'], g['broken'], g['unclosed'], g['schema_broken'], g['right']), (1, 0, 0, 0, True))

    def test_a_bool_is_written_as_json_for_the_rule(self):
        fn = {'name': 'f', 'description': 'd.', 'parameters': {'type': 'dict', 'properties': {
            'b': {'type': 'boolean', 'description': 'b.'}}, 'required': ['b']}}
        row = s.suite_row(br.make_row('S', dict(RAW, id='r', function=[fn]), {'id': 'r', 'ground_truth': [{'f': {'b': [True]}}]})[0])
        self.assertIn('\ntrue\n', br.render_calls(self.tok, row))
        self.assertIn('\nTrue\n', br.render_calls(self.tok, row, json_values=False))   # the template's own str()
        g = br.gate_row(self.tok, row)
        # the template's own `True` is the model's format (ruling 2026-12-03): counted apart as a template literal, not S2
        self.assertEqual((g['schema_broken'], g['right'], g['template_schema_broken'], g['template_literal']), (0, True, 0, 1))

    P = '<tool_call>\n<function=math_hypot>\n'
    E = '</function>\n</tool_call>'

    def record(self, call):
        from tools.igc.syntax_guard import answer_record
        ids = self.tok.encode('ok</think>\n\n' + call, add_special_tokens=False)
        rec = answer_record(self.tok, ids, self.tok.convert_tokens_to_ids('</think>'), self.row['tools'])
        self.assertEqual(len(rec['blocks']), 1, call)
        return rec['blocks'][0]

    def test_form_breaks_are_marked_by_the_count(self):
        # S3's form: --syntax-count's grammar (syntax_guard) marks the first token out of the template's call form
        for bad in ('<tool_call>\n{"name": "math_hypot", "arguments": {"x": 4, "y": 5}}\n</tool_call>',   # the JSON form
                    '<tool_call>\n<function=nope>\n<parameter=x>\n4\n</parameter>\n' + self.E):         # a function not offered
            self.assertIsNotNone(self.record(bad).get('broken_at'), bad)
        self.assertIsNone(self.record(self.P + '<parameter=x>\n4\n</parameter>\n').get('close_at'))   # S5: left open

    def test_schema_breaks_are_read_by_the_dispatcher(self):
        # S2 is read after the run by the dispatcher's jsonschema check (F3), as SY1's recount. Since 2026-12-03 the count's grammar
        # binds a declared key's type and the required keys with no additionalProperties too (BFCL's schemas have none); a string's
        # enum it does not (a string value is any text to its close), so the dispatcher's reading is the S2 count
        bad = (self.P + '<parameter=x>\n4\n</parameter>\n' + self.E,                                                   # y required
               self.P + '<parameter=x>\nfour\n</parameter>\n<parameter=y>\n5\n</parameter>\n' + self.E,                # x an integer
               self.P + '<parameter=x>\n4\n</parameter>\n<parameter=y>\n5\n</parameter>\n<parameter=unit>\nkm\n</parameter>\n'
               + self.E)                                                                                               # unit's enum
        for call in bad:
            self.assertEqual(br.call_reading(self.tok, self.row['tools'], call), 'S2', call)
        for call in bad[:2]:
            self.assertIsNotNone(self.record(call).get('broken_at'), call)
        self.assertIsNone(self.record(bad[2]).get('broken_at'))
        ok = self.P + '<parameter=x>\n4\n</parameter>\n<parameter=y>\n5\n</parameter>\n<parameter=extra>\nany\n</parameter>\n' + self.E
        self.assertEqual(br.call_reading(self.tok, self.row['tools'], ok), 'ok')
        self.assertIsNone(self.record(ok).get('broken_at'))
        self.assertEqual(br.call_reading(self.tok, self.row['tools'], '<tool_call>\n{"name": "math_hypot"}\n</tool_call>'), 'S3')

    def test_a_template_literal_is_counted_apart(self):
        fn = {'name': 'f', 'description': 'd.', 'parameters': {'type': 'dict', 'properties': {
            'b': {'type': 'boolean', 'description': 'b.'}, 'xs': {'type': 'array', 'items': {'type': 'boolean'}, 'description': 'x.'}},
            'required': ['b']}}
        tools = [br.convert_function(fn)]
        one = lambda args: '<tool_call>\n<function=f>\n%s</function>\n</tool_call>' % ''.join(   # noqa: E731
            '<parameter=%s>\n%s\n</parameter>\n' % kv for kv in args)
        self.assertEqual(br.literals_of(self.tok), {'True': True, 'False': False, 'None': None})
        self.assertEqual(br.call_reading(self.tok, tools, one([('b', 'True')])), 'template literal')
        self.assertEqual(br.call_reading(self.tok, tools, one([('b', 'true')])), 'ok')
        self.assertEqual(br.call_reading(self.tok, tools, one([('b', 'None')])), 'S2')            # null is no boolean
        self.assertEqual(br.call_reading(self.tok, tools, one([('b', 'true'), ('xs', '[True]')])), 'S2')   # the template writes [true]


if __name__ == '__main__':
    unittest.main()
