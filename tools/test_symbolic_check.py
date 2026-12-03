"""Tests of tools/igc/symbolic_check.py: hand cases for each rule, the generated cases (T8) with the MathBackend as oracle, the work
budget, and the misread classes found on written solutions (stated as cases, with no row's wording)."""
import time
import unittest

from tools.igc.symbolic_check import SymbolicReader, read_text
from tools.igc.symbolic_check_cases import check, gen_cases


def verdicts(text, context=''):
    r = SymbolicReader(context=context)
    out = []
    for line in text.split('\n'):
        out.extend((f.kind, f.verdict) for f in r.feed(line))
    return out


def has_false(text, context=''):
    return any(v == 'false' for _, v in verdicts(text, context))


class TestIdentity(unittest.TestCase):
    def test_true_one_link(self):
        self.assertEqual(verdicts('$(x+2)(x+3) = x^2 + 5x + 6$'), [('identity', 'true')])
        self.assertEqual(verdicts(r'$\frac{1}{x} + \frac{1}{x+1} = \frac{2x+1}{x(x+1)}$'), [('identity', 'true')])

    def test_one_link_not_equal_is_an_equation(self):
        self.assertEqual(verdicts('$x^2 - 1 = x + 1$'), [])
        self.assertEqual(verdicts('(x+2)(x+3) = x^2 + 5x + 5'), [])

    def test_continuation_rewrite(self):
        self.assertIn(('identity', 'false'), verdicts('$(x+2)(x+3)$\n$= x^2 + 5x + 5$'))
        self.assertIn(('identity', 'false'), verdicts('(x+2)(x+3)\n= x^2 + 5x + 5'))
        self.assertIn(('identity', 'false'), verdicts('\\begin{align*} (a+b)^2 &= a^2 + 2ab + b^2 \\\\ &= a^2 + b^2 \\end{align*}'))

    def test_chain_later_links(self):
        v = verdicts('$(x+1)^2 = x^2 + 2x + 1 = x^2 + 3x + 1$')
        self.assertEqual(v, [('identity', 'true'), ('identity', 'false')])

    def test_first_link_of_a_chain_is_a_condition(self):
        # the first link may be the condition the rest rewrites; the letters it is about are then constrained
        self.assertFalse(has_false('$n - a = 6b - 6a = 6(b - a)$'))
        self.assertFalse(has_false('Let $t = 2x = 3y = -z$.'))
        self.assertFalse(has_false('Since $PR = PS = RS$, the triangle is equilateral.'))
        self.assertFalse(has_false('$d_A^2 + d_B^2 = d_C^2 + d_D^2 = d_E^2 + d_F^2$'))

    def test_constrained_letter(self):
        # a rewrite that uses a stated relation (here u^2 = u + 1) is true under it: not false
        self.assertFalse(has_false('$u^2 = u + 1$.\n$u^3 = u \\cdot u^2$\n$= u(u + 1)$\n$= u^2 + u$'))
        # the question's relations count: a recurrence stated there
        self.assertFalse(has_false('$a_3 = a_2 + a_1 = a_1 + a_0 + a_1$', context='Let $a_{2} = a_1 + a_0$.'))
        # a difference that is a nonzero number is false whatever the relations
        self.assertTrue(has_false('$u^2 = u + 1$.\n$(u + 1)^2$\n$= u^2 + 2u + 2$'))

    def test_definition_with_parameters(self):
        # `r(x) = ax + b = -13x + 3`: a and b are unknowns the next link determines
        self.assertFalse(has_false('Therefore, $r(x) = ax+b = -13x+3$.'))
        self.assertIn(('identity', 'false'), verdicts('$f(x) = (x+1)^2 = x^2 + 2x + 2$'))

    def test_asked_or_tried(self):
        self.assertFalse(has_false('$(x+2)(x+3)$\n$= x^2 + 5x + 5$? No.'))
        self.assertFalse(has_false('Maybe $E = (x+1)^2 = x^2 + 2x + 1 = x^2 + 3x + 1$'))
        self.assertFalse(has_false('$(x+2)(x+3)$\nThis is wrong: $= x^2 + 5x + 5$'))

    def test_two_readings_refused(self):
        self.assertFalse(has_false('$(x+1)^2$\n$= 1/2x$'))            # 1/(2x) or x/2
        self.assertFalse(has_false('$(x+1)^2 + p(x)$\n$= x^2 + 2x + 1 + x$'))   # p(x): a function or a product
        self.assertTrue(has_false('$p(x+1) = px + 2 = px + 3$'))       # but px + 2 = px + 3 is false under every reading
        self.assertFalse(has_false('$(x+1)^2$\n$= x^23$'))             # x^{23} or x^2 * 3
        self.assertFalse(has_false('$(x+1)^2$\n$= x^2 + 2x + 1.5$'))   # a decimal may be rounded
        self.assertFalse(has_false('$(1+i)^2$\n$= 2i + 1$'))          # i: a letter or the imaginary unit
        self.assertEqual(verdicts('5 x 4 = 20 x'), [])                 # x: a letter or a product sign

    def test_letters_run_read_both_ways(self):
        self.assertEqual(verdicts('$(x+y)^2 = x^2 + 2xy + y^2$'), [('identity', 'true')])
        f = [f for _, f in read_text('$(x+y)^2 = x^2 + 2xy + y^2$')][0]
        self.assertEqual(f.reading, 'conventional')
        # false under the product reading and under the name reading
        self.assertTrue(has_false('$(x+y)^2$\n$= x^2 + xy + y^2$'))

    def test_power_of_a_bracket_after_a_letter(self):
        # x(1+x)^2 is x * (1+x)^2 when x is a letter of the line
        self.assertEqual(verdicts('$x(1+x)^2 = x + 2x^2 + x^3$'), [('identity', 'true')])
        self.assertFalse(has_false('Let $g(x) = -x(1+x)^2$.\nAt $x = -1/3$, $g(-1/3) = -(-1/3)(2/3)^2 = 4/27$.'))

    def test_span_of_the_wrong_part(self):
        found = [f for _, f in read_text('$(x+2)(x+3)$\n$= x^2 + 5x + 5$')]
        f = found[-1]
        self.assertEqual(f.verdict, 'false')
        self.assertEqual(f.line[f.span[0]:f.span[1]], 'x^2 + 5x + 5')
        self.assertIsNone(f.right_value)                               # a symbolic form has many true forms: none is put


class TestBindings(unittest.TestCase):
    def test_function_value(self):
        self.assertEqual(verdicts('Let $f(x) = x^2 + 1$. Then $f(3) = 10$.'), [('value', 'true')])
        found = [f for _, f in read_text('Let $f(x) = x^2 + 1$. Then $f(3) = 11$.')]
        self.assertEqual((found[0].verdict, found[0].right_value), ('false', '10'))

    def test_hypothesis_binding_holds_to_the_end_of_its_sentence(self):
        self.assertEqual(verdicts('If $x = 3$, then $2x + 1 = 8$.'), [('value', 'false')])
        self.assertEqual(verdicts('If $x = 3$, then $2x + 1 = 7$.'), [('value', 'true')])
        self.assertFalse(has_false('Setting $y=0$ gives $x = 4$. Letting $x=0$ gives $\\frac{y}{12} = 1$.'))

    def test_earlier_binding_never_false(self):
        # x = 3 on an earlier line: `2x + 1 = 8` may be a new equation in a reused letter
        v = verdicts('Let $x = 3$.\n$2x + 1 = 8$')
        self.assertNotIn(('value', 'false'), v)

    def test_condition_is_not_a_definition(self):
        self.assertFalse(has_false('Find all $n$ such that $f(n) = n$.\n$f(2) = 5$'))
        self.assertFalse(has_false('$p(n) = \\frac{n}{n^2 - 1}$ for $n = 2, 3$.\n$p(8) = 1$'))

    def test_redefinition_ends_the_old_one(self):
        self.assertFalse(has_false('Let $f(x) = x^2$.\n$f(x) = x^3$.\n$f(2) = 8$'))
        self.assertEqual(verdicts('Let $f(x) = x^2$.\nNow let $f(x) = x^3$.\n$f(2) = 8$'), [('value', 'true')])

    def test_table(self):
        r = SymbolicReader()
        r.feed('Let $f(x) = x^2 + 1$ and $a = 2$.')
        t = r.table()
        self.assertEqual(t['functions']['f'][0], 'x')
        self.assertIn('a', t['values'])


class TestSolutions(unittest.TestCase):
    def test_claims(self):
        self.assertEqual(verdicts(r'$2x + 3 = 11 \implies x = 4$'), [('solution', 'true')])
        found = [f for _, f in read_text(r'$2x + 3 = 11 \implies x = 5$')]
        self.assertEqual((found[0].verdict, found[0].right_value, found[0].solutions), ('false', '4', ['4']))
        self.assertEqual(verdicts('$x^2 - 5x + 6 = 0$, so $x = 2$ or $x = 4$.'), [('solution', 'true'), ('solution', 'false')])

    def test_plus_minus_and_radicals(self):
        self.assertEqual(verdicts(r'$x^2 - 2 = 0$ gives $x = \pm\sqrt{2}$'), [('solution', 'true')])
        self.assertEqual(verdicts(r'$x^2 - 2 = 0$ gives $x = \pm\sqrt{3}$'), [('solution', 'false')])

    def test_derivation_step(self):
        found = [f for _, f in read_text('2x + 3 = 11\n2x = 8\nx = 5')]
        self.assertEqual([(f.kind, f.verdict, f.right_value) for f in found], [('solution', 'false', '4')])

    def test_not_claims(self):
        self.assertEqual(verdicts('$x^2 - 5x + 6 = 0$.\nTry $x = 4$.'), [])
        self.assertEqual(verdicts('$13x = -9$.\nIf it were 1:\n$x = 1$.'), [])
        self.assertEqual(verdicts('$36m = 7$\n$m = 7/36$.\nThe constant term is $1$. So $m = 1$ is required.'),
                         [('solution', 'true')])
        self.assertEqual(verdicts('$x^2 - 5x + 6 = 0$.\nHere $x = 12$. So it fails.'), [])


class TestBudget(unittest.TestCase):
    def test_large_power_is_unknown_and_fast(self):
        t0 = time.perf_counter()
        v = verdicts('$(a+b+c+d+x+y)^{40}$\n$= 1$')
        self.assertLess(time.perf_counter() - t0, 10)
        self.assertNotIn(('identity', 'false'), v)
        r = SymbolicReader(budget=50)
        out = []
        for line in '$(x+1)^{6}$\n$= x^6 + 1$'.split('\n'):
            out.extend(r.feed(line))
        self.assertTrue(all(f.verdict == 'unknown' for f in out))

    def test_huge_number_power(self):
        self.assertFalse(has_false('$x^{2} + 2^{100000}$\n$= x^2$'))


class TestGenerated(unittest.TestCase):
    def test_generated_cases(self):
        for seed in (3, 11):
            table, bad = check(gen_cases(200, seed))
            self.assertEqual(bad, [], f'seed {seed}: {bad[:3]}')
            self.assertGreater(sum(c['ok'] for c in table.values()), 300)


if __name__ == '__main__':
    unittest.main()
