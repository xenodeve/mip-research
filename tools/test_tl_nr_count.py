"""scripts/pc/tl_nr_count.py (MIP-Tools TL-nr's CPU count): the two candidate reads and the cycle measure, on synthetic call logs only;
no stored record is read here."""
import unittest

from scripts.pc import tl_nr_count as t


def call(tool, arg, ok=False, reply=None):
    e = dict(tool=tool, arguments={'a': arg}, kind='ok' if ok else 'tool error')
    e['result' if ok else 'error'] = reply if reply is not None else f'r{arg}'
    return e


class Streak(unittest.TestCase):
    def test_fires_at_the_nth_failing_call_of_one_tool(self):
        log = [call('get', i) for i in range(25)]   # every call fails, every argument new (no exact cycle at all)
        self.assertEqual(t.streak_fire(log, 20), 20)
        self.assertEqual(t.longest_streak(log), 25)
        self.assertIsNone(t.cycles([t.key(e) for e in log], (20,))[1][20])

    def test_an_ok_reply_resets_the_run(self):
        log = [call('get', i) for i in range(19)] + [call('get', 99, ok=True)] + [call('get', i) for i in range(19)]
        self.assertIsNone(t.streak_fire(log, 20))
        self.assertEqual(t.longest_streak(log), 19)

    def test_another_tool_starts_a_new_run(self):
        log = [call('get', i) for i in range(10)] + [call('calc', i) for i in range(10)]
        self.assertIsNone(t.streak_fire(log, 20))
        self.assertEqual(t.longest_streak(log), 10)


class Cycle(unittest.TestCase):
    def test_period_22_is_read_in_calls_not_rounds(self):
        unit = [call('get', i) for i in range(22)]
        log = [call('get', 100 + i) for i in range(5)] + unit * 3   # 5 distinct, then 3 rounds of period 22
        keys = [t.key(e) for e in log]
        best, fire = t.cycles(keys, (20, 40, 100))
        self.assertEqual((best['period'], best['rounds'], best['calls']), (22, 3, 66))
        self.assertEqual(fire[20], 5 + 44)    # two full rounds (44 calls >= 20)
        self.assertEqual(fire[40], 5 + 44)    # 44 >= 40
        self.assertEqual(fire[100], None)     # 66 calls in full rounds < 100

    def test_period_1_needs_n_calls(self):
        log = [call('get', 7)] * 30
        _, fire = t.cycles([t.key(e) for e in log], (20,))
        self.assertEqual(fire[20], 20)

    def test_a_reply_that_differs_breaks_the_cycle(self):
        log = [call('get', 7, reply=str(i)) for i in range(30)]   # same tool and arguments, a new reply each time: no exact cycle
        best, fire = t.cycles([t.key(e) for e in log], (20,))
        self.assertIsNone(best['period'])
        self.assertIsNone(fire[20])


class LaterOk(unittest.TestCase):
    def test_a_new_ok_reply_after_the_fire_point(self):
        log = [call('get', 1, ok=True, reply='x')] + [call('get', i) for i in range(20)] + [call('get', 2, ok=True, reply='y')]
        self.assertTrue(t.later_new_ok(log, 21))
        log[-1] = call('get', 1, ok=True, reply='x')   # the same ok reply again brings nothing new
        self.assertFalse(t.later_new_ok(log, 21))


if __name__ == '__main__':
    unittest.main()
