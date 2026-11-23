"""--verified-close (test only, 2026-11-24): the box holds the model's own spelling of a fixed-computation question's exact value."""
import unittest
from fractions import Fraction

from tools.igc.tir4b import model_spelling


class ModelSpelling(unittest.TestCase):
    def test_last_exact_spelling(self):
        t = 'so $62838630 / 114 = 10473105/19$ and the exact answer is $-10473105/19$. Decimal: $-551216.0526$'
        self.assertEqual(model_spelling(t, Fraction(-10473105, 19)), '-10473105/19')

    def test_frac_and_integer(self):
        self.assertEqual(model_spelling('it is $-\\frac{139241497}{13}$', Fraction(-139241497, 13)), '-\\frac{139241497}{13}')
        self.assertEqual(model_spelling('so 313 and 313.0', Fraction(313)), '313.0')

    def test_cut_decimal_or_other_sign_is_not_the_value(self):
        self.assertIsNone(model_spelling('about -551216.0526315789', Fraction(-10473105, 19)))
        self.assertIsNone(model_spelling('10473105/19', Fraction(-10473105, 19)))   # the model never wrote the signed value
        self.assertIsNone(model_spelling('the integer part is -10710884', Fraction(-139241497, 13)))


if __name__ == '__main__':
    unittest.main()
