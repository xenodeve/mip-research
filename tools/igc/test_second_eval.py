"""Tests of the second evaluator (tools/igc/second_eval.py, master plan C7, I9) and its guard (--two-evaluators)."""
import decimal
import re
import unittest
from fractions import Fraction
from pathlib import Path

from tools.igc import second_eval as se
from tools.igc.second_eval import NotRead, check, check_approx, check_equation, confirm, evaluate2, guard, passes


class Precedence(unittest.TestCase):
    def test_left_to_right_after_a_division(self):
        # the C6 fault: a / b x 10^k is (a/b) x 10^k, never a / (b x 10^k)
        self.assertEqual(evaluate2(r'171 / 2221234 \times 10^6'), Fraction(171 * 10 ** 6, 2221234))
        self.assertEqual(evaluate2('8/4 * 10^2'), 200)
        self.assertEqual(check(r'171 / 2221234 \times 10^6', '171/2221234000000')[0], 'differ')

    def test_power_binds_tightest_and_right_to_left(self):
        self.assertEqual(evaluate2('2^3^2'), 512)
        self.assertEqual(evaluate2('-2^2'), -4)

    def test_two_readings_are_not_read(self):
        for expr, why in (('6/2(1+2)', 'implicit product after a division'), ('2^2!', 'a factorial after a power'),
                          ('4!/3!1!', 'implicit product after a division'), ('12 34', 'two numbers side by side')):
            with self.assertRaises(NotRead) as cm:
                evaluate2(expr)
            self.assertEqual(str(cm.exception), why)

    def test_one_reading_products(self):
        self.assertEqual(evaluate2('-572(1764)'), -572 * 1764)
        self.assertEqual(evaluate2('(-8)(-9)'), 72)
        self.assertEqual(evaluate2('3! 1!'), 6)

    def test_letters_percent_and_e_notation_are_not_read(self):
        for expr in ('2x + 1', r'1\%', '4.18e9 / 5.93e4', r'\log 100'):
            with self.assertRaises(NotRead):
                evaluate2(expr)


class Values(unittest.TestCase):
    def test_spellings(self):
        self.assertEqual(check('7/2', '3.5')[0], 'agree')
        self.assertEqual(check('7/2', '7/2')[0], 'agree')
        self.assertEqual(check('7/2', r'\frac{7}{2}')[0], 'agree')
        self.assertEqual(check('7 / 2', r'3 \text{ rem } 1')[0], 'agree')
        self.assertEqual(check('7 / 2', '3 rem 2')[0], 'differ')
        self.assertEqual(check('1/3', '0.333...')[0], 'agree')
        self.assertEqual(check('2/3', '0.667...')[0], 'differ')   # a cut is toward zero, never rounded
        self.assertEqual(check('1/4', '0.25...')[0], 'differ')    # a terminating value is not cut
        self.assertEqual(check('1,000 + 1', '1001')[0], 'agree')

    def test_plus_minus_both_signs_and_pmod_is_not_plus_minus(self):
        self.assertEqual(check(r'3 \pm 1', r'3 \pm 1')[0], 'agree')
        self.assertEqual(check(r'3 \pm 1', '4')[0], 'differ')
        self.assertEqual(check(r'1000000 \pmod{19}', '11')[0], 'agree')

    def test_roots_and_pi_numerically(self):
        self.assertEqual(check(r'\sqrt{8}', r'2\sqrt{2}')[0], 'agree')
        self.assertEqual(check(r'2\pi', '6.2831853071...')[0], 'agree')


class Functions(unittest.TestCase):
    def test_counts_and_divisors(self):
        self.assertEqual(evaluate2(r'\binom{15}{4}'), 1365)
        self.assertEqual(evaluate2('P(15, 4)'), 32760)
        self.assertEqual(evaluate2('C(7,3)'), 35)
        self.assertEqual(evaluate2(r'\gcd(12, 18)'), 6)
        self.assertEqual(evaluate2(r'\operatorname{lcm}(4, 6)'), 12)
        self.assertEqual(evaluate2(r'\frac{\binom{5}{3}\binom{10}{1}}{\binom{15}{4}}'), Fraction(20, 273))

    def test_mod_one_reading_only(self):
        self.assertEqual(evaluate2('144 mod 13'), 1)
        self.assertEqual(evaluate2(r'2^{10} \bmod 7'), 2)
        self.assertEqual(evaluate2('(2+3) mod 4'), 1)
        self.assertEqual(evaluate2(r'139241497 \pmod{13}'), 139241497 % 13)
        self.assertEqual(evaluate2(r'2 + 3 \pmod{4}'), 1)   # \pmod is the modulus of all of the left side
        for expr in ('2 + 3 mod 4', '-7 mod 3', '7 mod 3 + 1', '2 * 3 mod 4'):
            with self.assertRaises(NotRead) as cm:
                evaluate2(expr)
            self.assertEqual(str(cm.exception), 'mod precedence')

    def test_trig_radians_unless_a_degree_sign(self):
        self.assertEqual(check(r'\sin(\pi/2)', '1')[0], 'agree')
        self.assertEqual(check(r'\cos(-\pi/6)', r'\frac{\sqrt{3}}{2}')[0], 'agree')
        self.assertEqual(check(r'\tan(-\pi/4)', '-1')[0], 'agree')
        self.assertEqual(check(r'\cot(\pi/2)', '0')[0], 'agree')
        self.assertEqual(check(r'\sin 45^\circ', r'\frac{\sqrt{2}}{2}')[0], 'agree')
        # `\sin(45)` with no degree sign reads in radians: a put of the degree value has two readings and is refused
        self.assertEqual(check(r'\sin(45)', r'\frac{\sqrt{2}}{2}')[0], 'differ')
        with self.assertRaises(NotRead):
            evaluate2(r'\sin^2(1)')
        with self.assertRaises(NotRead):
            check(r'\sin 30 \times 2', '1')

    def test_a_degree_sign_outside_trig_is_a_unit(self):
        self.assertEqual(check(r'-160.53^\circ + 180^\circ', '19.47')[0], 'agree')


class Approx(unittest.TestCase):
    def test_ten_significant_digits(self):
        self.assertEqual(check_approx(r'(1.01)^{30}', '1.347848915')[0], 'agree')
        self.assertEqual(check_approx(r'(1.01)^{30}', '1.3448888')[0], 'differ')
        self.assertEqual(check_approx(r'\sqrt{2}', '1.414213562')[0], 'agree')
        self.assertEqual(check_approx('1/30000000', r'3.333333333 \times 10^{-8}')[0], 'agree')
        self.assertEqual(check_approx('2/3', '0.67')[0], 'differ')


class Equations(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(check_equation(r'$391 = 17 \times 23$.')[0], 'agree')
        self.assertEqual(check_equation(r'$391 = 17 \times 24$.')[0], 'differ')
        self.assertEqual(check_equation(r'$360 = 2^{3} \times 3^{2} \times 5$; $\gcd(360, 84) = 12$.')[0], 'agree')
        self.assertEqual(check_equation('$97$ is prime.')[0], 'agree')
        self.assertEqual(check_equation('$91$ is prime.')[0], 'differ')
        self.assertEqual(check_equation(r'2221234 \div 2237 = 992 \text{ rem } 2130')[0], 'agree')
        with self.assertRaises(NotRead):
            check_equation('no equation here')


class _Arm:
    def __init__(self, policy):
        self.two_evaluators = policy


class _Rollout:
    def __init__(self, policy):
        self.arm, self.events, self.out, self.counts = _Arm(policy), [], [1, 2, 3], []

    def count(self, mechanism, what):
        self.counts.append((mechanism, what))


class Guard(unittest.TestCase):
    def test_policies(self):
        self.assertTrue(passes('agree', 'lenient') and passes('agree', 'strict'))
        self.assertTrue(passes('not read', 'lenient'))
        self.assertFalse(passes('not read', 'strict'))
        self.assertFalse(passes('differ', 'lenient') or passes('differ', 'strict'))

    def test_confirm(self):
        self.assertEqual(confirm('2+3', '5')[0], 'agree')
        self.assertEqual(confirm('2+3', '6')[0], 'differ')
        self.assertEqual(confirm('2x', '6'), ('not read', 'a letter or function'))
        self.assertEqual(confirm(r'\sqrt{2}', '1.414213562', how='approx')[0], 'agree')
        self.assertEqual(confirm(r'$12 = 3 \times 4$', None, how='equation')[0], 'agree')

    def test_off_reads_and_counts_nothing(self):
        for off in (None, False):
            r = _Rollout(off)
            self.assertTrue(guard(r, '= reader', '2+3', '6'))
            self.assertEqual((r.counts, r.events), ([], []))

    def test_lenient_and_strict(self):
        r = _Rollout('lenient')
        self.assertTrue(guard(r, '= reader', '2+3', '5'))
        self.assertTrue(guard(r, '= reader', '2x', '6'))
        self.assertFalse(guard(r, '= reader', r'171 / 2221234 \times 10^6', '171/2221234000000'))
        self.assertEqual([w for _, w in r.counts], ['two evaluators: agree', 'two evaluators: not read, passed (lenient)',
                                                    'declined: two evaluators differ'])
        self.assertEqual(len(r.events), 1)
        e = r.events[0]
        self.assertEqual((e['kind'], e['by'], e['verdict'], e['at']), ('two evaluators refused', '= reader', 'differ', 3))
        self.assertNotIn('expr', e)   # value audits count events with `expr` and `value` as puts
        s = _Rollout('strict')
        self.assertFalse(guard(s, '= reader', '2x', '6'))
        self.assertEqual(s.counts[-1][1], 'declined: second evaluator does not read it (strict)')


class Independence(unittest.TestCase):
    def test_no_reader_code_imported(self):
        src = Path(se.__file__).read_text(encoding='utf-8')
        imports = re.findall(r'^\s*(?:from|import)\s+([\w.]+)', src, re.M)
        self.assertEqual(sorted(set(imports)), ['decimal', 'fractions', 'math', 're'])

    def test_caller_decimal_context_unchanged(self):
        before = decimal.getcontext().prec
        check(r'\sqrt{2}', '1.41421356237...')
        check_approx(r'\pi', '3.141592654')
        self.assertEqual(decimal.getcontext().prec, before)


if __name__ == '__main__':
    unittest.main()
