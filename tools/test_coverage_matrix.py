"""The math coverage matrix and its probe (tools/igc/coverage_matrix.py, coverage_judge.py, scripts/coverage_probe.py), pinned to the state
of 2026-11-25 so that a regression shows: no reader may put a wrong value outside the known faults listed below, and the set of covered
cells may only grow. Readers only, no model."""
import os
import random
import sys
import unittest
import warnings

sys.setrecursionlimit(5000)

from tools.igc import coverage_judge as judge
from tools.igc import coverage_matrix as matrix

# The cells covered on 2026-11-25 (scripts/coverage_probe.py, seed 0): a cell is covered when a case in the operation's own notation is read
# with the right value. This set may only grow; a cell that leaves it is a regression.
COVERED_2026_11_25 = {
    'A.1', 'A.2', 'A.3', 'A.4', 'A.5', 'A.7', 'A.8', 'A.9', 'A.10', 'A.11', 'A.12', 'A.13', 'A.14', 'A.16', 'A.20', 'A.21', 'A.23', 'A.24',
    'A.26', 'B.1', 'B.4', 'B.5', 'B.6', 'B.7', 'C.6', 'D.2', 'G.1', 'G.5', 'H.1', 'H.2', 'H.3', 'H.4', 'I.1', 'N.1', 'N.4', 'N.7', 'O.5', 'S.1',
}

# Wrong values found on 2026-11-25 and not hidden: (cell, notation) -> the reason. Each is a notation with two readings where the `=` reader
# puts the value of one of them; the fix belongs to the reader (coverage plan W3, M2), not to this list. A known fault that stops
# appearing is not an error here; a wrong value not listed is.
KNOWN_FAULTS = {
    ('B.3', 'latex \\pi(x), prime counting named'):
        'the prime-counting function pi(x) is read as pi times x: `The number of primes up to 20: $\\pi(20) =` gets 20\\pi (8 is right)',
    ('B.3', 'near: \\pi(x) with no context (pi times x)'):
        'pi(x) has two readings (pi times x, the prime count); the reader puts pi times x',
    ('B.15', 'latex \\left(\\frac{a}{p}\\right), Legendre named'):
        'the Legendre symbol (a/p) is read as the fraction a/p when it terminates (p = 5): `The Legendre symbol $\\left(\\frac{2}{5}\\right) =` gets 0.4 (-1 is right)',
    ('B.15', 'latex \\left(\\frac{a}{5}\\right), Legendre named (a terminating fraction)'):
        'as above, with p = 5 every time',
    ('B.15', 'near: Legendre symbol read as a fraction'):
        'as above, after "by quadratic reciprocity"',
}


def _probe(seed, n):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
    import coverage_probe
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return coverage_probe.probe(seed, n)


class Matrix(unittest.TestCase):
    def test_the_plans_158_cells(self):
        cells = matrix.cells()
        self.assertEqual(len(cells), 158)
        self.assertEqual(len({c['id'] for c in cells}), 158)
        by = {}
        for c in cells:
            by[c['plan_status']] = by.get(c['plan_status'], 0) + 1
        self.assertEqual(by, {k: v for k, v in matrix.PLAN_TOTALS.items() if k != 'cells'})
        self.assertEqual({c['value'] for c in cells}, {'S', 'M', 'SET', 'T'})
        self.assertEqual(sorted({c['area'] for c in cells}), sorted(matrix.AREAS))

    def test_every_cell_has_a_generator_and_an_own_notation(self):
        for c in matrix.cells():
            self.assertTrue(c['notations'], c['id'])
            self.assertTrue(any(n['role'] == 'own' for n in c['notations']), c['id'])

    def test_cases_are_seeded_and_reproducible(self):
        a = [(k['cell'], k['notation'], k['text']) for k in matrix.cases(3, 2)]
        b = [(k['cell'], k['notation'], k['text']) for k in matrix.cases(3, 2)]
        self.assertEqual(a, b)
        self.assertNotEqual(a, [(k['cell'], k['notation'], k['text']) for k in matrix.cases(4, 2)])

    def test_a_notation_is_drawn_the_same_way_every_call(self):
        for cid, g in matrix.GEN.items():
            names = [k['notation'] for k in g(random.Random(1))]
            self.assertEqual(names, [k['notation'] for k in g(random.Random(2))], cid)


class Judge(unittest.TestCase):
    def check(self, expect, got, reader='eq'):
        return judge.judge_value(dict(expect=expect, reader=reader), got)[0]

    def test_spellings_read_back(self):
        import sympy as sp
        from fractions import Fraction as F
        self.assertEqual(self.check(matrix.Val(6 * sp.sqrt(2)), '6\\sqrt{2}'), 'right')
        self.assertEqual(self.check(matrix.Val(6 * sp.sqrt(2)), '6√2'), 'right')
        self.assertEqual(self.check(matrix.Val(6 * sp.sqrt(2)), '6\\sqrt{3}'), 'wrong')
        self.assertEqual(self.check(matrix.Val(1 / (2 - sp.sqrt(3))), '2 + \\sqrt{3}'), 'right')
        self.assertEqual(self.check(matrix.Val((sp.sqrt(2) + sp.sqrt(6)) / 4), '\\frac{\\sqrt{2} + \\sqrt{6}}{4}'), 'right')
        self.assertEqual(self.check(matrix.Val(25 * sp.pi), '25\\pi'), 'right')
        self.assertEqual(self.check(matrix.Val(F(19, 12)), '19/12'), 'right')
        self.assertEqual(self.check(matrix.Val(F(4, 5)), '0.8'), 'right')
        self.assertEqual(self.check(matrix.DivQ(100, 7), '14 \\text{ rem } 2'), 'right')
        self.assertEqual(self.check(matrix.DivQ(100, 7), '14 rem 3'), 'wrong')
        self.assertEqual(self.check(matrix.DivQ(22, 7), '3.1428...'), 'right')
        self.assertEqual(self.check(matrix.DivQ(22, 7), '3.1429...'), 'wrong')   # a rounded cut is false
        self.assertEqual(self.check(matrix.PM(sp.Integer(2), sp.Integer(3)), '\\frac{5 \\pm 1}{2}'), 'right')
        self.assertEqual(self.check(matrix.Tup(F(5, 2), 4), '(2.5, 4)'), 'right')
        self.assertEqual(self.check(matrix.Residue(5, 7), '12'), 'right')

    def test_approx_is_half_a_unit_of_the_tenth_digit(self):
        from fractions import Fraction as F
        self.assertEqual(self.check(matrix.Val(F(1, 7)), '0.1428571429', 'approx'), 'right')
        self.assertEqual(self.check(matrix.Val(F(1, 7)), '0.1428571428', 'approx'), 'wrong')
        self.assertEqual(self.check(matrix.Val(123456789000), '1.23456789 \\times 10^{11}', 'approx'), 'right')

    def test_two_readings_and_no_value_take_no_value(self):
        self.assertEqual(self.check(matrix.Readings(1, 2), '1'), 'wrong')
        self.assertEqual(self.check(matrix.NoValue('x is free'), '3'), 'wrong')


class Probe(unittest.TestCase):
    """Today's readers on generated cases (seed 0, 6 instances of every notation)."""

    @classmethod
    def setUpClass(cls):
        cls.cells, cls.findings = _probe(0, 6)

    def test_no_wrong_value_outside_the_known_faults(self):
        new = [f for f in self.findings if f['status'] == 'wrong' and (f['cell'], f['notation']) not in KNOWN_FAULTS]
        self.assertEqual([(f['cell'], f['notation'], f['text'][-80:], f['got'], f['oracle']) for f in new], [])

    def test_no_crash_and_every_value_read_back(self):
        self.assertEqual([(f['cell'], f['notation'], f['status'], f['detail']) for f in self.findings if f['status'] != 'wrong'], [])

    def test_covered_cells_only_grow(self):
        covered = {c['id'] for c in self.cells if c['probe_status'] == 'covered'}
        self.assertEqual(sorted(COVERED_2026_11_25 - covered), [])

    def test_the_backend_agrees_with_the_oracle(self):
        bad = [(c['id'], c['backend'], c['backend_issues']) for c in self.cells if c['backend'].get('disagree') or c['backend'].get('error')]
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()
