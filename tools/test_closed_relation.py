"""Tests for tools/igc/closed_relation.py (coverage plan W4 / M3): order, `\\ne`, congruence, divisibility, membership and implication
between closed numbers; the asserted test; the one step back (a congruence's residue)."""
import unittest

from tools.igc.closed_relation import acts, changes_conclusion, check_line, found


def one(line, **kw):
    vs = check_line(line, **kw)
    assert len(vs) == 1, vs
    return vs[0]


def statuses(line, **kw):
    return [v.status for v in check_line(line, **kw)]


class Order(unittest.TestCase):
    def test_integers_and_chains(self):
        self.assertEqual(one(r'*   $4181 < 5934$.').status, 'true')
        self.assertEqual(one(r'So $-1 < -2$.').status, 'false')
        self.assertEqual(statuses(r'So $2 < \sqrt{5} < 3$.'), ['true', 'true'])
        self.assertEqual(statuses('So 12 > 5 > 7.'), ['true', 'false'])
        self.assertEqual(statuses(r'So $1 < 2 = 3 < 4$.'), ['true', 'true'])   # the `=` link is the `=` reader's

    def test_irrationals_exactly(self):
        self.assertEqual(one(r'So $\sqrt{2} + \sqrt{3} > \sqrt{10}$.').status, 'false')    # 3.1462 < 3.1623
        self.assertEqual(one(r'So $\sqrt{2} + \sqrt{3} < \pi$.').status, 'false')          # 3.14626 > 3.14159
        self.assertEqual(one(r'So $\frac{22}{7} > \pi$.').status, 'true')
        self.assertEqual(one(r'So $\sqrt{8} \le 2\sqrt{2}$.').status, 'true')               # equal by algebra
        self.assertEqual(one(r'So $\sqrt{8} < 2\sqrt{2}$.').status, 'false')

    def test_large_integers(self):
        self.assertEqual(one(r'So $2^{100} > 10^{30}$.').status, 'true')
        self.assertEqual(one(r'So $2^{200} < 4\sqrt{29}$.').status, 'false')               # past the field's limit, by bounds

    def test_decimal_readings(self):
        self.assertEqual(one(r'So $\sqrt{5} < 2.24$.').arith, 'unknown')    # 2.24 may be sqrt 5 rounded
        self.assertEqual(one(r'So $\sqrt{5} < 2.25$.').status, 'true')
        self.assertEqual(one(r'So $\pi > 3.14$.').arith, 'unknown')
        self.assertEqual(one(r'So $3.2 < \pi$.').status, 'false')
        self.assertFalse(one(r'So $2 \times 1.5 < 4$.').read)                # a decimal inside an expression

    def test_not_read(self):
        self.assertFalse(one(r'For $x > 0$.').read)
        self.assertFalse(one(r'$\sum_{i<j} x_i$').read)
        self.assertEqual(one(r'So $\pi < 180^\circ$.').arith, 'unknown')
        self.assertFalse(one(r'So $2\frac{1}{2} < 2$.').read)
        self.assertFalse(one(r'So $6/2(3) > 2$.').read)
        self.assertFalse(one('So 3 x 4 < 11.').read)                          # `x` as times: the left side is only part of it


class Asserted(unittest.TestCase):
    def test_conditions_and_questions(self):
        for line in (r'Is $989 < 31^2$? No.', r'If $5 > 7$, then we stop.', r'We need $5 > 7$.', r'Suppose $5 > 7$.',
                     r'So $5 > 7$, which is wrong.', r'So $5 > 7$ for all n.', r'Check whether $5 > 7$.', r'Wait, $5 > 7$.',
                     r'The value $5 > 7$.', r'$5 > 7$ or $7 > 5$.'):
            v = check_line(line)[0]
            self.assertEqual((v.arith, v.status), ('false', 'unknown'), line)
            self.assertIsNotNone(v.asserted)

    def test_rejected_next(self):
        self.assertEqual(one(r'So $5 > 7$.', after='No, that is wrong.').status, 'unknown')
        self.assertEqual(one(r'So $5 > 7$. Wait, no.').status, 'unknown')
        self.assertEqual(one(r'So $5 > 7$.', after='So the digit is 0.').status, 'false')

    def test_claims(self):
        for line in (r'So $5 > 7$.', r'Since $5 > 7$, done.', r'*   $5 > 7$.', r'Note that $5 > 7$.', r'Thus 5 > 7.'):
            self.assertEqual(check_line(line)[0].status, 'false', line)


class Others(unittest.TestCase):
    def test_ne(self):
        self.assertEqual(one(r'*   So $70468 \times 989 \neq 69692852$.').status, 'false')
        self.assertEqual(one(r'So $3153 \neq 4361$.').status, 'true')
        self.assertEqual(one(r'Then $2.034 \neq 2.678$.').status, 'true')
        self.assertFalse(one(r'So $5!=120$.').read)                           # a factorial before `=`

    def test_congruence(self):
        v = one(r'Thus $2^{10} \equiv 3 \pmod{7}$.')
        self.assertEqual((v.status, v.step_back.num.text, v.step_back.text), ('false', '3', '2'))
        self.assertTrue(changes_conclusion(v))
        self.assertEqual(len(acts(r'Thus $2^{10} \equiv 3 \pmod{7}$.')), 1)
        self.assertEqual(one(r'So $3^{2024} \equiv 2 \pmod{7}$.').status, 'true')
        self.assertEqual(one('So 17 ≡ 2 (mod 5).').status, 'true')
        self.assertEqual(one(r'So $17 \equiv 2$ (mod 5).').status, 'true')
        self.assertEqual(one(r'So $17 \equiv 2 \ (\text{mod } 5)$.').status, 'true')
        v = one(r'So $2 \equiv 3 \pmod 5$.')                                    # both residues: either may be wrong
        self.assertIsNone(v.step_back)
        self.assertEqual(len(v.candidates), 2)
        self.assertEqual(one(r'So $17 \equiv -3 \pmod 5$.').status, 'true')
        self.assertEqual(one(r'So $17 \equiv 12 \pmod 5$.').status, 'true')
        self.assertIsNone(one(r'So $17 \equiv 13 \pmod 5$.').step_back)       # 13 is no residue in range: nothing fixed
        self.assertFalse(one(r'So $17 \equiv 3$.').read)                       # no modulus
        self.assertEqual(one(r'So $17 \equiv 3$.', context=r'We work $\pmod{7}$.').status, 'true')
        self.assertEqual(one(r'So $7 \not\equiv 2 \pmod 5$.').status, 'false')

    def test_divides(self):
        self.assertEqual(statuses(r'So $7 \mid 49$, $7 \mid 50$, $0 \mid 5$, $3 \nmid 9$.'), ['true', 'false', 'false', 'false'])

    def test_member(self):
        self.assertEqual(one(r'So $3 \in \{1, 3, 5\}$.').status, 'true')
        self.assertEqual(one(r'So $2\sqrt{2} \in \{1, \sqrt{8}\}$.').status, 'true')
        self.assertEqual(one(r'So $4 \in [1, 3]$.').status, 'false')
        self.assertEqual(one(r'So $3 \in [1, 3)$.').status, 'false')
        self.assertEqual(one(r'So $3 \in (1, \infty)$.').status, 'true')
        self.assertEqual(one(r'So $\sqrt{2} \in \mathbb{Q}$.').status, 'false')
        self.assertEqual(one(r'So $\pi \notin \mathbb{Q}$.').status, 'true')
        self.assertEqual(one(r'So $\frac{6}{4} \in \mathbb{Z}$.').status, 'false')
        self.assertEqual(one(r'So $0 \in \mathbb{N}$.').arith, 'unknown')
        self.assertFalse(one(r'So $(1, 3) \in S$.').read)

    def test_implication(self):
        self.assertEqual(statuses(r'So $31^2 = 961 \implies 961 > 989$.'), ['false', 'false'])
        self.assertEqual(statuses(r'So $5 < 3 \implies 2 > 1$.'), ['unknown', 'true', 'unknown'])
        self.assertEqual(statuses(r'So $5 > 3 \iff 2 > 3$.'), ['unknown', 'false', 'false'])
        self.assertEqual(statuses(r'So $x > 3 \implies 2 > 1$.'), ['unknown', 'unknown', 'unknown'])

    def test_found(self):
        self.assertEqual([k for k, *_ in found(r'$a < b$, $c \ne d$, $e \in S$, $p \implies q$, $a \equiv b$, $a \mid b$')],
                         ['order', 'ne', 'member', 'implication', 'congruence', 'divides'])
        self.assertEqual(found(r'$x \to 3$, $\left( 1 \right)$, $\infty$, $\int$, a -> b'), [])


class Generated(unittest.TestCase):
    def test_generated_cases(self):
        from tools.igc.relation_cases import run
        reach, fails = run(seed=11, n=250)
        self.assertEqual(len({k[0] for k in reach}), 8)
        self.assertEqual(fails, [])


if __name__ == '__main__':
    unittest.main()
