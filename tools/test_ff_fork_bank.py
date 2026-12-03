"""Tests for scripts/pc/ff_fork_bank.py's fact check (the T11 gate: every act's value checked again independently by sympy)."""
import importlib.util
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location('ff_fork_bank', Path(__file__).resolve().parents[1] / 'scripts' / 'pc' / 'ff_fork_bank.py')
FB = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(FB)


class CheckFactTests(unittest.TestCase):
    def test_true_facts(self):
        for fact, num in (('$571$ is prime; $\\gcd(571, 14275) = 571$.', 571),
                          ('$15503 = 37 \\times 419$.', 15503),
                          ('$301347 = 3^{3} \\times 11161$; $\\gcd(31657, 301347) = 1$.', 301347),
                          ('$3211 = 13^{2} \\times 19$.', 3211),
                          ('$569$ is prime.', 569)):
            self.assertEqual(FB.check_fact(fact, num), (True, ''), fact)

    def test_false_facts(self):
        for fact, num in (('$571$ is prime; $\\gcd(571, 14275) = 1$.', 571),     # the gcd is 571
                          ('$15503 = 37 \\times 421$.', 15503),                   # wrong cofactor
                          ('$3211 = 13 \\times 247$.', 3211),                      # 247 is not prime
                          ('$221$ is prime.', 221),                                # 13 x 17
                          ('$569$ is prime.', 571)):                               # another number than the one read
            ok, why = FB.check_fact(fact, num)
            self.assertFalse(ok, fact)
            self.assertTrue(why)


if __name__ == '__main__':
    unittest.main()
