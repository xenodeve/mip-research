"""scripts/pc/sy6_followup.py: the kinds of a tool_call answer against BFCL's possible answers, on synthetic values only."""
import unittest

from scripts.pc import sy6_followup as f

LITS = {'True': True, 'False': False, 'None': None}
TOOLS = [{'type': 'function', 'function': {'name': n, 'parameters': {'type': 'object', 'properties': {'x': {'type': 'integer'},
          'y': {'type': 'string'}}, 'required': ['x']}}} for n in ('f', 'g')]
ROW = dict(tools=TOOLS, bfcl_possible=[{'f': {'x': [1], 'y': ['a', '']}}, {'f': {'x': [2], 'y': ['']}}],
           answer=[dict(name='f', arguments={'x': 1}), dict(name='f', arguments={'x': 2})])


def call(name, **args):
    return dict(name=name, arguments=args)


class Kinds(unittest.TestCase):
    def test_accepted(self):
        self.assertEqual(f.call_kinds([call('f', x='2'), call('f', x='1', y='A')], ROW, LITS), ['accepted'])

    def test_bfcl_string_form_is_bfcl_s(self):
        # BFCL's standardize_string (BFCL_SOURCE): case, spaces and `,./-_*^` only; any other mark still differs (sy6_gap's norm, wider,
        # takes them all); an integer gold refuses a float written (BFCL's type check), a float gold takes an integer
        self.assertTrue(f.bfcl_value('New-York', 'new york', LITS))
        self.assertFalse(f.bfcl_value('New York!', 'new york', LITS))
        self.assertFalse(f.bfcl_value("'a'", 'a', LITS))
        self.assertTrue(f.bfcl_value('["A b"]', ['ab'], LITS))
        self.assertFalse(f.bfcl_value('5.0', 5, LITS))
        self.assertTrue(f.bfcl_value('5', 5.0, LITS))
        self.assertTrue(f.bfcl_value('True', True, LITS))
        self.assertTrue(f.bfcl_value('{"k": "X"}', {'k': ['x'], 'z': ['', 1]}, LITS))
        self.assertFalse(f.bfcl_value('{"k": "X"}', {'k': ['x'], 'z': [1]}, LITS))
        self.assertEqual(f.call_kinds([call('f', x='2'), call('f', x='1', y='a!')], ROW, LITS), ['wrong argument value'])
        self.assertEqual(f.call_kinds([call('f', x='2'), call('f', x='1', y='a!')], ROW, LITS, gap=True), ['accepted'])

    def test_whole_answer_kinds(self):
        self.assertEqual(f.call_kinds(None, ROW, LITS), ['malformed call'])
        self.assertEqual(f.call_kinds([], ROW, LITS), ['no call'])
        self.assertEqual(f.call_kinds([call('f', x='1')], ROW, LITS), ['missing call'])
        self.assertEqual(f.call_kinds([call('f', x='1')] * 3, ROW, LITS), ['extra call'])
        self.assertEqual(f.call_kinds([call('f', x='1'), call('g', x='2')], ROW, LITS), ['wrong function'])

    def test_argument_kinds(self):
        self.assertEqual(f.call_kinds([call('f', x='1'), call('f', x='3')], ROW, LITS), ['wrong argument value'])
        self.assertEqual(f.call_kinds([call('f', x='1'), call('f', x='2', z='q')], ROW, LITS), ['wrong argument name'])
        self.assertEqual(f.call_kinds([call('f', x='1'), call('f', y='')], ROW, LITS),
                         ['missing required argument', 'wrong argument value'])
        # the pairing that differs least: x=2 with the second gold call, so only the first call's value is wrong
        self.assertEqual(f.call_kinds([call('f', x='2'), call('f', x='5')], ROW, LITS), ['wrong argument value'])


if __name__ == '__main__':
    unittest.main()
