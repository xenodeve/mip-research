"""Tests for scripts/pc/py2_gen.py (modules master plan PY2): the generated programs are fixed by the seed, pass PY1's refusal check,
cover the grid, use no set of strings, and (in the AppContainer box, skipped where it cannot start) run to a value whose literal reads
back the same; the hash split and the bed's cut rules. Programs run only inside the box."""
import ast
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'pc'))
import py1_oracle as po   # noqa: E402
import py2_gen as pg   # noqa: E402


class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.programs = [pg.program(n) for n in range(2 * len(pg.GRID))]

    def test_the_seed_fixes_every_program(self):
        again = [pg.program(n) for n in range(len(self.programs))]
        self.assertEqual(again, self.programs)

    def test_the_grid_is_covered_in_turn(self):
        cells = [(p['family'], p['nesting'], p['size']) for p in self.programs]
        self.assertEqual(cells[:len(pg.GRID)], list(pg.GRID))
        self.assertEqual(cells[len(pg.GRID):], list(pg.GRID))

    def test_every_program_parses_and_passes_the_refusal_check(self):
        for p in self.programs:
            with self.subTest(id=p['id']):
                ast.parse(p['code'])
                ast.literal_eval(p['input'])
                self.assertEqual(po.refusals(p['code'], p['input']), [])

    def test_the_nesting_asked_is_the_nesting_written(self):
        for p in self.programs:
            with self.subTest(id=p['id']):
                self.assertEqual(po.shape(p['code'])['loop_depth'], p['nesting'])

    def test_no_set_is_built_so_no_order_depends_on_the_hash_seed(self):
        for p in self.programs:
            tree = ast.parse(p['code'])
            self.assertFalse(any(isinstance(n, (ast.Set, ast.SetComp)) or (isinstance(n, ast.Name) and n.id in ('set', 'frozenset'))
                                 for n in ast.walk(tree)), p['id'])

    def test_the_split_is_the_hash_of_the_id(self):
        import hashlib
        for p in self.programs:
            first = hashlib.sha256((pg.SALT + p['id']).encode()).hexdigest()[0]
            self.assertEqual(pg.half(p['id']), 'arm' if first in '01234567' else 'final')


class CutTests(unittest.TestCase):
    def test_the_cruxeval_cut_takes_the_most_steps_outside_the_pilot(self):
        steps = {'a': 5, 'b': 90, 'c': 90, 'd': 300, 'p': 999}
        order = ['p', 'a', 'b', 'c', 'd']   # hash order; p is the pilot's
        self.assertEqual(pg.cruxeval_cut(steps, order, pilot={'p'}, k=3), ['d', 'b', 'c'])

    def test_the_generated_cut_takes_a_few_per_cell_in_hash_order(self):
        rows = [dict(id=f'r{i}', cell=('loops', 1 + i % 2, 'small'), hash_rank=i) for i in range(10)]
        got = pg.generated_cut(rows, per_cell=2, k=3)
        self.assertEqual(got, ['r0', 'r1', 'r2'])
        self.assertEqual(pg.generated_cut(rows, per_cell=1, k=10), ['r0', 'r1'])


class BoxTests(unittest.TestCase):
    def test_programs_run_to_a_value_whose_literal_reads_back(self):
        try:
            runner = po.Runner(chunk=100)
        except Exception as e:   # noqa: BLE001
            self.skipTest(f'no isolation box here: {e}')
        try:
            for n in range(len(pg.GRID)):
                p = pg.program(n)
                with self.subTest(id=p['id']):
                    row, reason = pg.oracle(runner, p)
                    if reason:
                        self.assertIn(reason.split(':')[0], pg.DROP_REASONS)
                        self.assertNotIn(reason.split(':')[0], ('raised', 'crash', 'infra'), reason)
                    else:
                        self.assertGreater(row['steps'], 0)
                        self.assertLessEqual(len(row['answer']), pg.GOLD_MAX)
                        ast.literal_eval(row['answer'])   # the gold is a literal (oracle checked it type-strict in the box)
                        self.assertEqual(row['loop_depth'], p['nesting'])
        finally:
            runner.close()


if __name__ == '__main__':
    unittest.main()
