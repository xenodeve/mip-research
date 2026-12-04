"""scripts/pc/sy7_rows.py: the SY7 bed's split, schema drops, offline validation, reference instances and the JSON reply reading, on
synthetic schemas and texts only: no set file is read."""
import json
import unittest
import urllib.request
from unittest import mock

from scripts.pc import sy7_rows as s7
from tools.igc import suite_score as ss

NESTED = {'type': 'object', 'required': ['a', 'b'], 'additionalProperties': False,
          'properties': {'a': {'type': 'integer', 'minimum': 3},
                         'b': {'type': 'array', 'minItems': 2, 'items': {'$ref': '#/definitions/item'}},
                         'c': {'type': 'string', 'pattern': '^x+$'}},
          'definitions': {'item': {'type': 'object', 'required': ['k'], 'properties': {'k': {'enum': ['p', 'q']}}}}}


def reply(body):
    return 'thinking</think>\n\n' + body


class Split(unittest.TestCase):
    def test_salt_and_halves(self):
        h = s7.split_hash('S', '1')
        self.assertEqual(h, __import__('hashlib').sha256(b'sy7-1205:S:1').hexdigest())
        self.assertEqual(s7.half('S', '1'), 'arm' if h[0] in '01234567' else 'final')
        halves = {s7.half('S', str(i)) for i in range(64)}
        self.assertEqual(halves, {'arm', 'final'})


class Schemas(unittest.TestCase):
    def test_usable_schema_kept(self):
        schema, why = s7.schema_problem(json.dumps(NESTED))
        self.assertIsNone(why)
        self.assertEqual(schema, NESTED)

    def test_drops(self):
        self.assertEqual(s7.schema_problem('{not json')[1], 'not JSON')
        self.assertEqual(s7.schema_problem('[1, 2]')[1], 'not a JSON object or boolean')
        self.assertEqual(s7.schema_problem(json.dumps({'type': 12}))[1], 'check_schema refuses it')
        self.assertEqual(s7.schema_problem(json.dumps({'$ref': '#/definitions/missing'}))[1], 'a $ref does not resolve offline')

    def test_a_remote_ref_is_never_fetched(self):
        remote = {'type': 'object', 'properties': {'x': {'$ref': 'https://example.invalid/s.json'}}}
        with mock.patch.object(urllib.request, 'urlopen', side_effect=OSError('no network in tests')) as fetch:
            self.assertEqual(s7.schema_problem(json.dumps(remote))[1], 'a $ref does not resolve offline')
            self.assertIsNone(s7.valid(remote, {'x': 1}))   # the validator fails rather than fetch
        fetch.assert_not_called()   # the broad excepts would hide a fetch's failure: the call itself is what is checked

    def test_a_ref_inside_data_is_data(self):
        schema = {'type': 'object', 'default': {'$ref': 'https://example.invalid/x'}}
        self.assertIsNone(s7.schema_problem(json.dumps(schema))[1])

    def test_metaschema_ref_resolves_offline(self):
        schema = {'$schema': 'http://json-schema.org/draft-07/schema#', 'properties': {
            'm': {'$ref': 'http://json-schema.org/draft-07/schema#'}}}
        with mock.patch.object(urllib.request, 'urlopen', side_effect=OSError('no network in tests')) as fetch:
            self.assertIsNone(s7.schema_problem(json.dumps(schema))[1])
        fetch.assert_not_called()


class Repeats(unittest.TestCase):
    def test_repeated_ids_and_texts(self):
        raw = [dict(unique_id='b', json_schema='{"type": "integer"}'), dict(unique_id='a', json_schema='{"type": "integer"}'),
               dict(unique_id='c', json_schema='{}'), dict(unique_id='c', json_schema='{"type": "string"}'),
               dict(unique_id='d', json_schema='{"type": "null"}')]
        self.assertEqual(s7.repeats(raw), {'c': 'id repeats', 'b': 'text repeats'})


class Reference(unittest.TestCase):
    def test_reference_is_valid_by_jsonschema(self):
        inst = s7.reference_instance(NESTED)
        self.assertIsNotNone(inst)
        self.assertIs(s7.valid(NESTED, inst), True)

    def test_a_pattern_gives_no_reference(self):
        self.assertIsNone(s7.reference_instance({'type': 'string', 'pattern': '^x$'}))

    def test_one_of_and_all_of(self):
        schema = {'oneOf': [{'type': 'string', 'pattern': 'z'}, {'type': 'object', 'required': ['n'],
                                                                     'properties': {'n': {'type': 'number', 'minimum': 1.5}}}],
                  'allOf': [{'required': []}]}
        inst = s7.reference_instance(schema)
        self.assertIs(s7.valid(schema, inst), True)


class Reading(unittest.TestCase):
    row = dict(id='jsb-x', suite='parse_json', question='q', schema=NESTED)

    def test_ok(self):
        inst = s7.reference_instance(NESTED)
        self.assertEqual(s7.json_reading(self.row, reply('```json\n' + json.dumps(inst) + '\n```')), ('ok', []))
        self.assertTrue(ss.right(ss.suite_row(self.row), reply('```json\n' + json.dumps(inst) + '\n```')))

    def test_classes(self):
        self.assertEqual(s7.json_reading(self.row, 'thinking only')[0], 'no answer')
        self.assertEqual(s7.json_reading(self.row, reply('```json\n{"a": 3'))[0], 'S5')
        self.assertEqual(s7.json_reading(self.row, reply('```json\n{"a": 3,}\n```'))[0], 'S1')
        self.assertEqual(s7.json_reading(self.row, reply('{"a": 3,'))[0], 'S1')
        self.assertEqual(s7.json_reading(self.row, reply('I cannot.'))[0], 'no block')
        self.assertEqual(s7.json_reading(self.row, reply('```python\nx = 1\n```'))[0], 'no block')
        missing = s7.json_reading(self.row, reply('```json\n{"a": 3}\n```'))
        self.assertEqual(missing, ('S2 hold', ['required']))
        bad_pattern = {'a': 3, 'b': [{'k': 'p'}, {'k': 'q'}], 'c': 'y'}
        self.assertEqual(s7.json_reading(self.row, reply('```json\n' + json.dumps(bad_pattern) + '\n```')), ('S2 other', ['pattern']))
        low = dict(bad_pattern, c='xx', a=1)
        self.assertEqual(s7.json_reading(self.row, reply('```json\n' + json.dumps(low) + '\n```')), ('S2 other', ['minimum']))
        extra = dict(bad_pattern, c='xx', z=0)
        self.assertEqual(s7.json_reading(self.row, reply('```json\n' + json.dumps(extra) + '\n```'))[0], 'S2 hold')


if __name__ == '__main__':
    unittest.main()
