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


class TwoReadingsFromC8(unittest.TestCase):
    """The faults the ambiguity grammar (C8) found in the second evaluator, decided from the notation."""

    def _not_read(self, expr, why):
        with self.assertRaises(NotRead) as cm:
            evaluate2(expr)
        self.assertEqual(str(cm.exception), why)

    def test_pi_before_a_bracket(self):
        self._not_read(r'\pi(2)', 'pi before a bracket')     # 2 pi, or the prime-counting function (1)
        self._not_read(r'\pi (20)', 'pi before a bracket')
        self.assertEqual(check(r'2\pi', r'2 \pi')[0], 'agree')

    def test_a_number_before_a_fraction(self):
        self._not_read(r'2\frac{1}{2}', 'a number before a fraction')   # 5/2 as a mixed number, 1 as a product
        self.assertEqual(evaluate2(r'2 \times \frac{1}{2}'), 1)
        self.assertEqual(check(r'2 \frac{\sqrt{3}}{2}', r'\sqrt{3}')[0], 'agree')   # no mixed number has a root in it

    def test_a_bracketed_fraction_over_an_odd_number(self):
        self._not_read(r'\left(\frac{3}{5}\right)', 'a bracketed fraction or a Legendre symbol')   # 3/5, or the Legendre symbol -1
        self.assertEqual(evaluate2(r'\left(\frac{1}{2}\right)^2'), Fraction(1, 4))   # no Legendre symbol has an even bottom
        self.assertEqual(evaluate2(r'\left(\frac{3}{5} + 1\right)'), Fraction(8, 5))

    def test_no_group_separator_after_a_decimal_point(self):
        with self.assertRaises(NotRead):
            evaluate2('0.51,234')   # two numbers, never 0.51234
        self.assertEqual(evaluate2('12,345.5 + 1'), Fraction(123465, 10))
        self.assertEqual(evaluate2(r'1\,234\,567'), 1234567)

    def test_double_factorial(self):
        self._not_read('3!!', 'a double factorial')   # 3 as a double factorial, 720 as (3!)!
        self.assertEqual(evaluate2('3!'), 6)

    def test_the_strict_reading_after_a_division_is_kept(self):
        # a number times 10^k after `/` is read left to right: the disagreement with a scientific reading is the point
        self.assertEqual(evaluate2(r'1.1294 \times 10^4 / 2.475526 \times 10^6'), Fraction(11294 * 10 ** 6, 2475526) * 10 ** 6)   # ((1.1294 x 10^4) / 2.475526) x 10^6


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
        for expr in ('2 + 3 mod 4', '7 mod 3 + 1', '2 * 3 mod 4', r'-2^{10} \bmod 7', '2 - 7 mod 3'):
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


class Surds(unittest.TestCase):
    """Exact arithmetic in Q(sqrt 2, sqrt 3, ...): a value is a rational combination of square roots of squarefree integers, one
    spelling per value, so equality is decided exactly, never by a float."""

    def _agree(self, expr, value):
        self.assertEqual(check(expr, value)[0], 'agree', (expr, value))

    def _differ(self, expr, value):
        self.assertEqual(check(expr, value)[0], 'differ', (expr, value))

    def _not_read(self, expr, value, why=None):
        with self.assertRaises(NotRead) as cm:
            check(expr, value)
        if why is not None:
            self.assertEqual(str(cm.exception), why)

    def test_forms_a_model_writes(self):
        self._agree(r'\sqrt{12}', r'2\sqrt{3}')
        self._agree(r'\sqrt{12}', r'2 \sqrt{3}')
        self._agree(r'\sqrt{\frac{3}{2}}', r'\frac{\sqrt{6}}{2}')
        self._agree(r'3 \sqrt{2} \cdot \sqrt{8}', '12')
        self._agree(r'\sqrt{2} \times \sqrt{3}', r'\sqrt{6}')
        self._agree(r'\frac{6}{\sqrt{3}}', r'2\sqrt{3}')
        self._agree(r'\sqrt{1674}', r'3\sqrt{186}')
        self._differ(r'\sqrt{12}', r'3\sqrt{2}')
        self._differ(r'\sqrt{12}', r'2\sqrt{3} + 1')

    def test_plain_text_and_unicode(self):
        self._agree('sqrt(1573)', '11*sqrt(13)')
        self._agree('(sqrt(1008) + 1)**2', '1009 + 24*sqrt(7)')
        self._agree('sqrt(273)/(sqrt(21)/sqrt(3))', 'sqrt(39)')
        self._agree('5*sqrt(2) + sqrt(8)*-2', 'sqrt(2)')
        self._agree('√12', '2√3')
        self._agree('∛27', '3')
        self._agree(r'\sqrt2', r'\sqrt{2}')
        self._not_read(r'\sqrt 12', '2', 'a root without braces over more than one digit')   # TeX: sqrt(1) 2; else 2 sqrt 3
        self._not_read('√2(3)', '1', 'a radical sign before a product')                      # 3 sqrt 2 or sqrt 6

    def test_quotients_are_rationalised_and_powers_expand(self):
        self._agree(r'\frac{1}{\sqrt{2} + 1}', r'\sqrt{2} - 1')
        self._agree(r'\frac{1}{\sqrt{2} + \sqrt{3} + \sqrt{5}}', r'\frac{3\sqrt{2} + 2\sqrt{3} - \sqrt{30}}{12}')
        self._agree(r'(1 + \sqrt{2})^2', r'3 + 2\sqrt{2}')
        self._agree(r'(\sqrt{3} - 1)^{-2}', r'\frac{2 + \sqrt{3}}{2}')
        self._agree(r'2^{1/2}', r'\sqrt{2}')
        self._agree(r'8^{2/3}', '4')
        self._agree(r'4^{-1/2}', r'\frac{1}{2}')
        self._not_read(r'(-8)^{1/3}', '-2', 'a fractional power of a negative')   # the real root or the principal complex one

    def test_roots_of_any_index_where_exact(self):
        self._agree(r'\sqrt[3]{27}', '3')
        self._agree(r'\sqrt[3]{-8}', '-2')            # the radical of odd index over the reals: the real root
        self._agree(r'\sqrt[4]{4}', r'\sqrt{2}')
        self._agree(r'\sqrt[4]{\frac{9}{4}}', r'\frac{\sqrt{6}}{2}')
        self._not_read(r'\sqrt[3]{2}', '1', 'a root outside the square-root field')
        self._not_read(r'\sqrt[4]{-16}', '2', 'an even root of a negative')
        self._not_read(r'\sqrt{-4}', '2', 'an even root of a negative')

    def test_nested_roots_only_where_they_denest(self):
        self._agree(r'\sqrt{3 + 2\sqrt{2}}', r'1 + \sqrt{2}')
        self._agree(r'\sqrt{4 - 2\sqrt{3}}', r'\sqrt{3} - 1')
        self._not_read(r'\sqrt{2 + \sqrt{2}}', '1', 'a root of a root that does not denest')

    def test_equality_is_exact_never_a_float(self):
        # (sqrt 2 - 1)^110 is about 8e-43: the 60-digit comparison called it 0; it is not
        self._differ(r'(\sqrt{2} - 1)^{110}', '0')
        self._agree(r'(\sqrt{2} - 1)(\sqrt{2} + 1)', '1')

    def test_decimals_of_a_surd(self):
        self._agree(r'\sqrt{2}', '1.4142...')
        self._differ(r'\sqrt{2}', '1.4143...')
        self._differ(r'\sqrt{2}', '1.4142')          # a terminating decimal is rational; the root is not
        self._agree(r'-\sqrt{2}', '-1.414...')
        self.assertEqual(check_approx(r'\sqrt{2}', '1.414213562')[0], 'agree')
        self.assertEqual(check_approx(r'\sqrt{2}', '1.414213563')[0], 'differ')

    def test_an_exact_value_and_its_approximation(self):
        # the first evaluator's decimal-root put: the exact value, then `\approx` and the value rounded to its written places
        self._agree(r'\sqrt{11.7^2 - 9^2}', r'\frac{9\sqrt{69}}{10} \approx 7.4760')
        self._differ(r'\sqrt{11.7^2 - 9^2}', r'\frac{9\sqrt{69}}{10} \approx 7.4770')
        self._differ(r'\sqrt{11.7^2 - 9^2}', r'\frac{9\sqrt{70}}{10} \approx 7.4760')

    def test_plus_minus_with_roots(self):
        self._agree(r'\frac{-2 \pm \sqrt{12}}{2}', r'-1 \pm \sqrt{3}')
        self._differ(r'\frac{-2 \pm \sqrt{12}}{2}', r'1 \pm \sqrt{3}')

    def test_tuples_of_surds(self):
        self._agree(r'(\sqrt{8}, \sqrt{18})', r'(2\sqrt{2}, 3\sqrt{2})')

    def test_two_readings_with_roots_stay_refused(self):
        self._not_read(r'1/2\sqrt{3}', '1', 'implicit product after a division')   # sqrt(3)/2 or 1/(2 sqrt 3)

    def test_evaluate2_keeps_its_contract(self):
        # evaluate2 is a rational value or Irrational (exact_score, ambiguity_diff); the surd value is evaluate_surd's
        self.assertEqual(evaluate2(r'3 \sqrt{2} \cdot \sqrt{8}'), 12)
        with self.assertRaises(se.Irrational):
            evaluate2(r'\sqrt{2}')
        v = se.evaluate_surd(r'\sqrt{12} + 1')
        self.assertEqual(v.terms, {1: Fraction(1), 3: Fraction(2)})

    def test_pi_still_goes_numerically(self):
        self.assertEqual(check(r'2\pi', '6.2831853071...')[0], 'agree')
        self.assertEqual(check(r'\sqrt{2}\pi', r'\pi\sqrt{2}')[0], 'agree')


class Congruences(unittest.TestCase):
    """`a mod m` and `a \\equiv b \\pmod{m}`; the three refusals of the L4 session of 2026-11-26 (stage 2, 4B NVFP4 W4A8 · llama.cpp+MIP ·
    Colab L4, results/token-channel/session2-l4-2026-11-25.txt)."""

    def test_the_session_refusals_now_read(self):
        # dm_div_big-535#0 at 8192: the `=` reader's value with the Unicode sign (the modulus is not in the value: left side checked)
        self.assertEqual(check('1 * 4 + 5', '9 ≡ 2')[0], 'agree')
        self.assertEqual(check('1 * 4 + 5', '8 ≡ 1')[0], 'differ')
        # dm_div_big-535#1 at 7168 and 8192: a minus written before the first operand belongs to it (Concrete Mathematics 3.4: -5 mod 3 = 1)
        self.assertEqual(check('-647 mod 7', '4')[0], 'agree')
        self.assertEqual(check('-647 mod 7', '-3')[0], 'differ')
        self.assertEqual(evaluate2('-7 mod 3'), 2)
        self.assertEqual(evaluate2(r'-(2+3) \bmod 4'), 3)

    def test_a_negative_modulus_stays_refused(self):
        for expr in ('7 mod -3', '-7 mod -3'):   # floor (Concrete Mathematics: 7 mod -3 = -2) or Euclidean (1): two conventions
            with self.assertRaises(NotRead):
                evaluate2(expr)

    def test_congruence_with_its_modulus(self):
        for line in (r'2^{10} \equiv 2 \pmod{7}', r'2^{10} \equiv 2 \pmod 7', r'2^{10} \equiv 2 (\mod 7)', r'2^{10} \equiv 2 (mod 7)',
                     r'2^{10} \equiv 2 \ (\text{mod } 7)', '2^10 ≡ 2 (mod 7)', r'-647 \equiv 4 \pmod{7}', r'1024 \equiv 9 \equiv 2 \pmod{7}'):
            self.assertEqual(check_equation(line)[0], 'agree', line)
        for line in (r'2^{10} \equiv 3 \pmod{7}', r'1024 \equiv 9 \equiv 3 \pmod{7}'):
            self.assertEqual(check_equation(line)[0], 'differ', line)
        for line in (r'2^{10} \equiv 2 \pmod{0}', r'\frac{1}{2} \equiv 4 \pmod{7}', r'\sqrt{2} \equiv 1 \pmod{7}'):
            with self.assertRaises(NotRead):
                check_equation(line)

    def test_a_congruence_value(self):
        self.assertEqual(check('2^{10}', r'1024 \equiv 2 \pmod{7}')[0], 'agree')
        self.assertEqual(check('2^{10}', r'1024 \equiv 3 \pmod{7}')[0], 'differ')
        self.assertEqual(check('2^{10}', r'1000 \equiv 2 \pmod{7}')[0], 'differ')
        self.assertEqual(check('2^{10}', r'1024 \equiv 2')[0], 'agree')   # no modulus in the value: the left side only

    def test_mod_as_an_equation(self):
        self.assertEqual(check_equation('1451 mod 7 = 2')[0], 'agree')
        self.assertEqual(check_equation('-647 mod 7 = 4')[0], 'agree')
        self.assertEqual(check_equation(r'2^{10} \bmod 7 = 3')[0], 'differ')
        with self.assertRaises(NotRead):
            check_equation('7 mod 3 + 1 = 2')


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
