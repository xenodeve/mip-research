"""A quantity named in words, and a bracketed label after a number, are not arithmetic the `=` reader may complete (#30, SE2 2026-12-02;
docs/failures.md D20).

The case, stated without any set's wording:
1. A minus with a space on each side, after a word (`<number> <word> - <number>`), is binary: its left operand is the quantity the words
   name, which software cannot read. The expression from the minus on is the tail of a longer one, so a value for it is false under
   the reading the text means (`2,400 head - 150 =` is not `-150`); nor is any later start of the same statement (`3! + 5`).
2. A number, a space, then a bracket of two bare integers joined by `/` or a dash (`150 (2001/2003)`, `40 (2018-2019)`, `40 (1914-18)`) has
   readings other than a product: a mixed number (`12 (3/4)` = 12 3/4), a date or a label, a range (abbreviated or not). A put must be
   true under every reading of the `=`, so nothing is put for an expression that holds it or follows it in the same statement. Glued
   (`150(2001/2003)`) or with an operator (`150 \\times (...)`) it is a product, read as before; a bracket with another operator inside
   (`2 (3 + 4)`) or a dash from higher to lower that no abbreviation explains (`19 (51699 - 3)`) has no second reading and stays a product.
A relation (`=`, `\\approx`, an order sign), a semicolon or a sentence's end separates statements: a mark on one side says nothing of the
other. `!`, `, ` and `:` do not (a factorial, a function's arguments, a ratio).
Every line here is invented (no row of any set).
"""
import unittest
from fractions import Fraction as F

from tools.igc import tir4b
from tools.igc.mathexpr import expression_before
from tools.igc.unified_detect import expression_before_with_mathbackend as exact_before


def put(text):
    return tir4b.inline_found(text, use_mathbackend=True)


class AQuantityInWordsBeforeAMinus(unittest.TestCase):
    def test_the_left_operand_in_words_is_not_dropped(self):
        for text in ('    *   So the herd had 2,400 head - 150 (2001/2003) ', 'So the town had 2,400 people - 150 (2001/2003) ',
                     'Then 2400 head - 150 (2001/2003) ', 'We had 2,400 head - 150 + 5 ', 'the herd - 150 + 5 ',
                     'so the sum - 3 \\times 4 ', 'Step one - 3 + 4 ', 'We had 90 boxes − 12 \\times 2 ',
                     'Note: 2,400 head - 150 + 5 '):
            self.assertIsNone(expression_before(text), text)
            self.assertIsNone(exact_before(text), text)
            self.assertIsNone(put(text), text)

    def test_no_later_start_of_the_same_statement(self):
        # `!`, `, ` and `:` do not end the statement: `3! + 5` after `head -` is still its tail
        for text in ('We had 2,400 head - 3! + 5 ', 'the herd - gcd(12, 18) ', 'the herd - gcd(12, 18) + 1 ', 'the herd - 3! '):
            self.assertIsNone(put(text), text)

    def test_a_sign_glued_to_its_number_is_still_a_sign(self):
        self.assertEqual(expression_before('The value is -3 + 4 '), ('-3 + 4', 1))
        self.assertEqual(put('The value is -3 + 4 '), ('-3 + 4', '1'))
        self.assertEqual(put('so -(25 * 130) '), ('-(25 * 130)', '-3250'))

    def test_a_relation_separates_statements(self):
        # a lead word and a spaced sign before the `=` say nothing of the expression after it
        self.assertEqual(put('So - (P1 + P2) = - (-2/5 + 2169/35) ')[0], '- (-2/5 + 2169/35)')
        self.assertEqual(put('So - P1 = -(-2/5) ')[0], '-(-2/5)')

    def test_numbers_alone_are_read_whole(self):
        self.assertEqual(put('Then 2,400 - 150 '), ('2,400 - 150', '2250'))
        self.assertEqual(put('$2,400 - 150 '), ('2,400 - 150', '2250'))
        self.assertEqual(put('Then 2,400 + 1,300 '), ('2,400 + 1,300', '3700'))

    def test_a_bullet_and_a_symbol_as_before(self):
        self.assertEqual(expression_before('  - 6 / 4 ')[0], '6 / 4')
        for text in ('x - 3 \\times 4 ', 'b_2 - 3 + 4 '):
            self.assertIsNone(expression_before(text), text)
            self.assertIsNone(put(text), text)


class ALabelAfterANumber(unittest.TestCase):
    def test_a_slash_or_range_pair_after_a_space_is_not_multiplied(self):
        for text in ('Then 2,400 - 150 (2001/2003) ', 'Then 150 (2001/2003) ', 'Then 150 (2000/2004) ', 'We get 12 (3/4) + 1 ',
                     'Then 5 (3/4) ', 'We get 7 (1 - 2) ', 'Count 40 (2018-2019) ', 'Count 40 (2018–2019) + 2 ',
                     'Count 40 (2018 — 2019) ', '$150 (2001/2003)$ ', 'Then 40 (1914-18) ', 'Then 2,400 - 40 (1914-18) ',
                     'Then 150 (2001/2003) + 3! ', 'Then 150 (2001/2003) + gcd(4, 6) '):
            self.assertIsNone(exact_before(text), text)
            self.assertIsNone(put(text), text)

    def test_no_later_start_inside_or_after_the_label_is_read(self):
        # the label's own quotient (`2000/2004` = 500/501) or its decimal is no value of the line either
        for text in ('Then 150 (2000/2004) ', 'Total 150 (2000/2004) '):
            self.assertIsNone(put(text), text)

    def test_a_product_written_as_one_is_read(self):
        self.assertEqual(put('We get 150(2001/2003) '), ('150(2001/2003)', '300150/2003'))
        self.assertEqual(put('We get 150 \\times (2001/2003) '), ('150 \\times (2001/2003)', '300150/2003'))
        self.assertEqual(exact_before('Then 2 (3 + 4) '), ('2 (3 + 4)', F(14)))
        self.assertEqual(exact_before('Then 2 [3 + 4] '), ('2 [3 + 4]', F(14)))
        self.assertEqual(exact_before('Then 5(3/4) '), ('5(3/4)', F(15, 4)))
        # a dash from the higher number to the lower that no abbreviation explains is no range: a product
        self.assertEqual(exact_before('   $ 19 \\times 51696 = 19 (51699 - 3) '), ('19 (51699 - 3)', F(982224)))


if __name__ == '__main__':
    unittest.main()
