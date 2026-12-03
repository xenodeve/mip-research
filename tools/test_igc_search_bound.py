import unittest

from tools.igc.search_bound import past_root_search, search_fact


def trial(n, divisors, fmt='Try {d}: {n} / {d} = {q:.4f}...'):
    return '\n'.join(fmt.format(n=n, d=d, q=n / d) for d in divisors)


class SearchBound(unittest.TestCase):
    def test_past_the_root_fires(self):   # 2621: root 51; 53, 59, 61 past it (dm_div_big-1395, round 10 CH)
        self.assertEqual(past_root_search(trial(2621, [23, 29, 31, 37, 41, 43, 47, 53, 59, 61])), (2621, 61))

    def test_below_the_root_is_work(self):
        self.assertIsNone(past_root_search(trial(2621, [7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47])))

    def test_one_line_past_is_a_check(self):
        self.assertIsNone(past_root_search(trial(2621, [23, 29, 31, 37, 41, 43, 47, 53])))

    def test_a_fraction_written_again_is_no_search(self):   # 73388 / 36903 written in each line: the divisor does not move on
        text = trial(73388, [3, 7, 11, 13]) + '\n' + '\n'.join(['73388 / 36903 = 1.9886...'] * 3)
        self.assertIsNone(past_root_search(text))

    def test_a_divisor_above_n_is_a_fraction(self):   # 5647 / 1237763 (round 9 5070#1): not a trial divisor
        self.assertIsNone(past_root_search(trial(5647, [11, 13, 17, 19]) + '\n5647 / 1237763\n5647 / 2237763\n5647 / 3237763'))

    def test_long_division_partial_dividend(self):   # round 10 B 2783#0: `111 / 31 = 3 rem 18` is a step of 1110617 / 31
        text = '\n'.join(f'1110617 / {d}.\n111 / {d} = {111 // d} rem {111 % d}.\nNot divisible.' for d in (17, 19, 23, 29, 31))
        self.assertIsNone(past_root_search(text))

    def test_long_division_search_past_the_root(self):   # the same search past 1110617's root (1053)
        text = '\n'.join(f'1110617 / {d}.\n1110 / {d} = {1110 // d} rem {1110 % d}.\nNot divisible.'
                         for d in (1039, 1049, 1051, 1061, 1063, 1069))
        self.assertEqual(past_root_search(text), (1110617, 1069))

    def test_latex_rem_lines(self):   # round 9 General 5942#0: `$881 / 41 = 21 \text{ rem } 20$`
        text = '\n'.join(f'    ${881} / {d} = {881 // d} \\text{{ rem }} {881 % d}$.' for d in (11, 13, 17, 19, 23, 29, 31, 37, 41))
        self.assertEqual(past_root_search(text), (881, 41))

    def test_facts(self):
        self.assertEqual(search_fact(12301), '$12301$ is prime.')
        self.assertEqual(search_fact(73388), '$73388 = 2^{2} \\times 7 \\times 2621$.')
        self.assertEqual(search_fact(36903), '$36903 = 3 \\times 12301$.')


if __name__ == '__main__':
    unittest.main()
