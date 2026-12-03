"""scripts/pc/sy6_gap.py: the relaxations and the matching, on synthetic values only (no tokenizer, no set file)."""
import unittest

from scripts.pc import sy6_gap as g

LITS = {'True': True, 'False': False, 'None': None}


class Relaxations(unittest.TestCase):
    def test_strict_is_the_rule(self):
        self.assertTrue(g.value_eq('5.0', 5, set(), LITS))
        self.assertFalse(g.value_eq('True', True, set(), LITS))

    def test_literal(self):
        self.assertTrue(g.value_eq('True', True, {'literal'}, LITS))
        self.assertTrue(g.value_eq('None', None, {'literal'}, LITS))
        self.assertFalse(g.value_eq('True', False, {'literal'}, LITS))

    def test_number_and_string(self):
        self.assertTrue(g.value_eq('5.0', '5', {'number'}, LITS))
        self.assertFalse(g.value_eq('5.0', '5', set(), LITS))
        self.assertTrue(g.value_eq('new york', 'New York', {'string'}, LITS))
        self.assertFalse(g.value_eq('new york', 'New York', set(), LITS))

    def test_order_and_possible(self):
        a = dict(name='f', arguments={'x': '1'})
        b = dict(name='f', arguments={'x': '2'})
        gold = [dict(name='f', arguments={'x': 1}), dict(name='f', arguments={'x': 2})]
        eq = lambda c, p: g.call_eq_canonical(c, p, set(), LITS)  # noqa: E731
        self.assertFalse(g.match([b, a], gold, eq, True))
        self.assertTrue(g.match([b, a], gold, eq, False))
        poss = {'f': {'x': [1, ''], 'y': [[1], '']}}
        self.assertTrue(g.call_eq_possible(dict(name='f', arguments={}), poss, set(), LITS))
        self.assertTrue(g.call_eq_possible(dict(name='f', arguments={'x': '1', 'y': '[1]'}), poss, set(), LITS))
        self.assertFalse(g.call_eq_possible(dict(name='f', arguments={'z': '1'}), poss, set(), LITS))

    def test_segment(self):
        self.assertEqual(g.segment('<tool_call>\n<function=f>\n<parameter=k'), 'a parameter key')
        self.assertEqual(g.segment('<tool_call>\n<function=f>\n<parameter=k>\n{"a'), 'a parameter value')


if __name__ == '__main__':
    unittest.main()
