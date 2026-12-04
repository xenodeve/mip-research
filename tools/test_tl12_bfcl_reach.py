"""scripts/pc/tl12_bfcl_reach.py's gold-free checks, on synthetic questions and schemas."""
import unittest

from scripts.pc.tl12_bfcl_reach import checks, numbers_in, quoted_in

LITS = {'True': True, 'False': False, 'None': None}
NUM1 = {'n': {'type': 'integer'}, 'unit': {'type': 'string', 'enum': ['a', 'b']}}
NUM2 = {'a': {'type': 'number'}, 'b': {'type': 'integer'}}
STR1 = {'city': {'type': 'string'}, 'k': {'type': 'integer'}}


class Literals(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(numbers_in('take 1,250 and 3.5, not x2 or v1'), {1250.0, 3.5})

    def test_quoted_not_apostrophe(self):
        self.assertEqual(quoted_in("it's the 'alpha' one, don't"), ['alpha'])


class Checks(unittest.TestCase):
    def test_float_for_integer(self):
        self.assertIn('A-int', checks('q 4', NUM1, 'n', '4.0', LITS))
        self.assertNotIn('A-int', checks('q 4', NUM1, 'n', '4', LITS))
        self.assertNotIn('A-int', checks('q 4', NUM1, 'n', 'None', LITS))

    def test_nested_float_for_integer(self):
        arr = {'xs': {'type': 'array', 'items': {'type': 'integer'}}}
        self.assertIn('A-int', checks('q', arr, 'xs', '[1, 2.0]', LITS))
        self.assertNotIn('A-int', checks('q', arr, 'xs', '[1, 2]', LITS))
        obj = {'o': {'type': 'object', 'properties': {'k': {'type': 'integer'}}}}
        self.assertIn('A-int', checks('q', obj, 'o', '{"k": 3.5}', LITS))

    def test_format(self):
        d = {'day': {'type': 'string', 'format': 'date'}}
        self.assertIn('A-fmt', checks('q', d, 'day', '2026-13-40', LITS))
        self.assertNotIn('A-fmt', checks('q', d, 'day', '2026-12-04', LITS))

    def test_bnum_one_number_one_param(self):
        self.assertIn('B-num', checks('a value of 7', NUM1, 'n', '8', LITS))
        self.assertNotIn('B-num', checks('a value of 7', NUM1, 'n', '7', LITS))
        self.assertNotIn('B-num', checks('values 7 and 9', NUM1, 'n', '8', LITS))   # two numbers: no pairing
        self.assertNotIn('B-num', checks('a value of 7', NUM2, 'a', '8', LITS))     # two numeric params

    def test_bloose(self):
        self.assertIn('B-loose', checks('values 7 and 9', NUM2, 'a', '8', LITS))
        self.assertNotIn('B-loose', checks('values 7 and 9', NUM2, 'a', '9.0', LITS))
        self.assertNotIn('B-loose', checks('no number', NUM2, 'a', '8', LITS))

    def test_bstr(self):
        self.assertIn('B-str', checks('the city "Alpha Town"', STR1, 'city', 'Beta', LITS))
        self.assertNotIn('B-str', checks('the city "Alpha Town"', STR1, 'city', 'alpha_town', LITS))
        self.assertNotIn('B-str', checks('the city Alpha', STR1, 'city', 'Beta', LITS))


if __name__ == '__main__':
    unittest.main()
