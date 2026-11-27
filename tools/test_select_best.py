"""scripts/colab/select_best.py: the final stage's rule (written 2026-11-27 before any result) on made-up records; no model, no run."""
import importlib.util
import json
import shlex
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'colab' / 'select_best.py'
spec = importlib.util.spec_from_file_location('select_best_t', SCRIPT)
sb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sb)


def recs(results, exact=None, prefix='q'):
    """records.json rows: results[i] is the rule's `right` of question i (sample 0); exact the same for the exact scorer."""
    exact = results if exact is None else exact
    return [dict(id=f'{prefix}{i}', sample=0, right=bool(r), exact=dict(verdict='right' if e else 'wrong'))
            for i, (r, e) in enumerate(zip(results, exact))]


class SignTest(unittest.TestCase):
    def test_threshold(self):
        self.assertAlmostEqual(sb.sign_p(5, 5), 1 / 32)
        self.assertAlmostEqual(sb.sign_p(4, 4), 1 / 16)
        self.assertAlmostEqual(sb.sign_p(6, 7), 8 / 128)
        self.assertEqual(sb.sign_p(0, 0), 1.0)

    def win(self, k, m, n=40):
        v = [1] * k + [0] * m + [0] * (n - k - m)
        r = [0] * k + [1] * m + [0] * (n - k - m)
        idx = {(f'q{i}', 0): x for i, x in enumerate(recs(v))}
        ref = {(f'q{i}', 0): x for i, x in enumerate(recs(r))}
        return sb.wins(sb.counts(idx, ref))

    def test_smallest_win_is_five_nil(self):
        self.assertTrue(self.win(5, 0))
        self.assertFalse(self.win(4, 0))
        self.assertFalse(self.win(6, 1))
        self.assertTrue(self.win(8, 1))   # p = 10/512
        self.assertFalse(self.win(3, 3))

    def test_both_scorers_must_win(self):
        v = {(f'q{i}', 0): x for i, x in enumerate(recs([1] * 6 + [0] * 4, exact=[0] * 10))}
        r = {(f'q{i}', 0): x for i, x in enumerate(recs([0] * 10))}
        c = sb.counts(v, r)
        self.assertTrue(c['rule']['win'])
        self.assertFalse(c['exact']['win'])
        self.assertFalse(sb.wins(c))

    def test_only_pairs_both_answered(self):
        v = {(f'q{i}', 0): x for i, x in enumerate(recs([1] * 10))}
        r = {(f'q{i}', 0): x for i, x in list(enumerate(recs([0] * 10)))[:3]}
        c = sb.counts(v, r)
        self.assertEqual((c['rule']['pairs'], c['rule']['k']), (3, 3))
        self.assertFalse(sb.wins(c))


class Choose(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pc = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, arm, results, exact=None, prefix='q'):
        d = self.pc / arm
        d.mkdir(parents=True, exist_ok=True)
        (d / 'records.json').write_text(json.dumps(recs(results, exact, prefix)), encoding='utf-8')

    def base_arms(self, n=20, bed2=40):
        for arm in ('control', 'stack', 'best', 'best-route', 'convention', 'convsys', 'tool', 'fence', 'open', 'open-cr') + sb.SINGLE \
                + ('st-verified-close',):
            self.put(arm, [1] * 10 + [0] * (n - 10))
        for arm in ('bx-control', 'bx-stack', 'bx-best', 'bx-best-route', 'bx-vcc', 'bx-wp-silent', 'bx-wp-check', 'bx-wp-fact',
                    'bx-wp-sentence', 'bx-vclose', 'bx-conv', 'bx-route', 'bx-stack-all'):
            self.put(arm, [1] * 20 + [0] * (bed2 - 20), prefix='d')

    def test_nothing_wins_the_stack_alone(self):
        self.base_arms()
        res = sb.choose(self.pc)
        self.assertEqual(res['flags'], shlex.split(sb.SM.BEST_STACK))
        self.assertEqual(res['base'], 'stack')
        self.assertTrue(all(v is None for v in res['adopted'].values()))
        self.assertEqual(res['missing'], [])
        self.assertIn('THE RULE', res['rule'])

    def test_a_single_flag_and_a_sandbox_variant_win(self):
        self.base_arms()
        self.put('st-loop-trim', [1] * 16 + [0] * 4)   # 6-0 against the stack
        self.put('fence', [1] * 16 + [0] * 4)
        self.put('open', [1] * 17 + [0] * 3)          # the larger lead wins the point
        res = sb.choose(self.pc)
        self.assertEqual(res['adopted']['single loop-trim'], 'st-loop-trim')
        self.assertEqual(res['adopted']['sandbox'], 'open')
        self.assertEqual(res['flags'], shlex.split(sb.SM.BEST_STACK) + ['--loop-trim', '--execute', '--sandbox-open', 'force'])

    def test_hints_are_never_adopted(self):
        self.base_arms()
        self.put('convsys', [1] * 20)
        self.put('bx-wp-sentence', [1] * 40, prefix='d')
        res = sb.choose(self.pc)
        self.assertIsNone(res['adopted']['convention'])
        self.assertIsNone(res['adopted']['wrong-path'])
        hints = [c for c in res['comparisons'] if c.get('hint')]
        self.assertEqual({c['variant'] for c in hints}, {'convsys', 'bx-wp-sentence'})
        self.assertTrue(all(c['win'] for c in hints))   # measured and reported as winning, still not adopted

    def test_stack_dropped_when_control_wins_and_singles_go_with_it(self):
        self.base_arms()
        self.put('stack', [1] * 4 + [0] * 16)          # control 10 right, the stack 4: 6-0 for control
        self.put('st-loop-trim', [1] * 16 + [0] * 4)
        self.put('bx-vcc', [1] * 30 + [0] * 10, prefix='d')
        res = sb.choose(self.pc)
        self.assertEqual(res['base'], 'control')
        self.assertIsNone(res['adopted']['single loop-trim'])
        self.assertEqual(res['flags'], ['--verified-candidate-close'])

    def test_two_beds_pool_and_a_bed_can_veto(self):
        self.base_arms()
        self.put('best-route', [1] * 14 + [0] * 6)                     # MATH 4-0: alone no win
        self.put('bx-best-route', [1] * 23 + [0] * 17, prefix='d')     # bed 2 3-0: pooled 7-0, a win
        res = sb.choose(self.pc)
        self.assertEqual(res['adopted']['system-route'], 'best-route')
        self.assertEqual(res['flags'][-1], '--system-route')
        # a pooled win (30-5), but the reference wins on bed 2 alone (5-0): vetoed
        self.put('best', [1] * 10 + [0] * 30)
        self.put('best-route', [1] * 40)                                         # MATH 30-0
        self.put('bx-best-route', [0] * 5 + [1] * 15 + [0] * 20, prefix='d')    # bed 2 0-5
        res = sb.choose(self.pc)
        route = [c for c in res['comparisons'] if c['point'] == 'system-route'][0]
        self.assertTrue(sb.wins(route['pooled']))
        self.assertTrue(route['beds'][1]['reverse_win'])
        self.assertIsNone(res['adopted']['system-route'])

    def test_a_missing_arm_adopts_nothing(self):
        self.base_arms()
        import shutil
        shutil.rmtree(self.pc / 'tool')
        self.put('fence', [1] * 20)
        res = sb.choose(self.pc)
        self.assertIn('tool', res['missing'])
        self.assertEqual(res['adopted']['sandbox'], 'fence')

    def test_every_largest_combination_is_accepted_by_tir4b(self):
        for sandbox in ('tool', 'fence', 'open', 'open-cr'):
            for wp in ('bx-wp-silent', 'bx-wp-check', 'bx-wp-fact'):
                with self.subTest(sandbox=sandbox, wp=wp):
                    ok, why = sb.tir4b_accepts(sb.largest_combination(sandbox, wp))
                    self.assertTrue(ok, why)

    def test_a_refused_combination_drops_the_smallest_lead(self):
        self.assertFalse(sb.tir4b_accepts(['--sandbox-available', 'fence'])[0])   # no --execute: tir4b refuses it
        self.assertTrue(sb.tir4b_accepts([])[0])


if __name__ == '__main__':
    unittest.main()
