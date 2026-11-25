"""Tests for tools/igc/sandbox_gate.py and tools/igc/enumeration_read.py (master plan G8, G6).

Generated cases in reader_cases' style: each signal fires on its case, computed from the mathematics with Python's own integers as the
oracle, and stays silent on near misses built from the same grammar (asked, under a hypothesis, an evaluation instead of a claim, a
broken chain, a wording with a second reading).
"""
import random
import unittest
from math import gcd, isqrt

from tools.igc import enumeration_read
from tools.igc.reader_cases import _euclid_lines
from tools.igc.sandbox_gate import SandboxGate, gate_points, workload
from tools.igc.stream_detect import RepeatCycle, Stream

SEEDS = (0, 1, 2)
ROUNDS = 60


def enc(text):
    """A stand-in encoder: one token per 3 characters (only the block cost uses it)."""
    return list(range((len(text) + 2) // 3))


def primes_upto(n):
    return [p for p in range(2, n + 1) if all(p % q for q in range(2, isqrt(p) + 1))]


def outputs(points, kind):
    return [p for p in points if p['output'] == kind]


class EnumerationReaderTests(unittest.TestCase):
    """G6's minimal reader: each form read from its statement, the value against Python's own enumeration; near misses refused."""

    def test_generated_forms(self):
        for seed in SEEDS:
            rng = random.Random(seed)
            for _ in range(ROUNDS):
                n = rng.randint(2, 20000)
                divs = [d for d in range(1, n + 1) if n % d == 0]
                q = rng.choice([f'How many positive divisors does {n} have?', f'What is the number of positive divisors of {n}?',
                                f'Find the number of positive integer divisors of ${n}$.'])
                self.assertEqual(enumeration_read.read(q).value, len(divs), q)
                q = f'Find the sum of the positive divisors of {n}.'
                self.assertEqual(enumeration_read.read(q).value, sum(divs), q)
                b = rng.randint(3, 3000)
                ps = primes_upto(b - 1)
                q = rng.choice([f'What is the sum of the primes below {b}?', f'Find the sum of all the prime numbers less than {b}.'])
                self.assertEqual(enumeration_read.read(q).value, sum(ps), q)
                q = f'How many primes are less than or equal to {b}?'
                self.assertEqual(enumeration_read.read(q).value, len(primes_upto(b)), q)
                xs = [rng.randint(2, 5000) for _ in range(rng.choice([2, 2, 3]))]
                g = xs[0]
                for x in xs[1:]:
                    g = gcd(g, x)
                listed = ', '.join(map(str, xs[:-1])) + f' and {xs[-1]}'
                self.assertEqual(enumeration_read.read(f'Find the greatest common divisor of {listed}.').value, g)
                lcm = xs[0]
                for x in xs[1:]:
                    lcm = lcm * x // gcd(lcm, x)
                self.assertEqual(enumeration_read.read(f'What is the least common multiple of {listed}?').value, lcm)
                lo, hi, k = rng.randint(1, 500), rng.randint(600, 5000), rng.randint(2, 40)
                q = f'How many positive integers from {lo} to {hi} are divisible by {k}?'
                self.assertEqual(enumeration_read.read(q).value, sum(1 for x in range(lo, hi + 1) if x % k == 0), q)
                q = f'How many positive integers less than {hi} are not divisible by {k}?'
                self.assertEqual(enumeration_read.read(q).value, sum(1 for x in range(1, hi) if x % k), q)
                d = rng.choice([2, 3, 4])
                q = f'How many {["", "", "two", "three", "four"][d]}-digit positive integers are multiples of {k}?'
                self.assertEqual(enumeration_read.read(q).value, sum(1 for x in range(10 ** (d - 1), 10 ** d) if x % k == 0), q)

    def test_every_reading_or_none(self):
        # `between A and B` with both ends multiples of k: the readings differ, refused; with neither, one value
        self.assertIsNone(enumeration_read.read('How many multiples of 7 are between 14 and 70?'))
        self.assertEqual(enumeration_read.read('How many multiples of 7 are between 15 and 69?').value, 7)
        self.assertEqual(enumeration_read.read('How many multiples of 7 are between 14 and 70 inclusive?').value, 9)
        # `up to B`: < B and <= B differ when B is prime
        self.assertIsNone(enumeration_read.read('How many primes are there up to 31?'))
        self.assertEqual(enumeration_read.read('How many primes are there up to 30?').value, 10)
        # whole numbers start at 0 or 1, and 0 is divisible by k
        self.assertIsNone(enumeration_read.read('How many whole numbers less than 50 are divisible by 5?'))

    def test_near_misses_refused(self):
        for q in ('How many divisors does 360 have?',                       # integer divisors include the negative ones
                  'How many integers less than 100 are divisible by 7?',    # no lower end: infinite
                  'How many numbers from 1 to 100 are divisible by 7?',     # `numbers`: not said to be integers
                  'How many positive divisors does 360 have? Then find x.',
                  'How many positive integers less than 100 are divisible by 7 and by 3?',
                  'What is the sum of the primes below 50 that end in 3?',
                  'Find the greatest common divisor of 0 and 12.',
                  'What is the gcd of x and 12?',
                  'If n has 12 positive divisors, find n.',
                  'Compute 2 + 3.'):
            self.assertIsNone(enumeration_read.read(q), q)


class GateTests(unittest.TestCase):
    def test_execute_euclid_generated(self):
        for seed in SEEDS:
            rng = random.Random(seed)
            for _ in range(ROUNDS):
                g = rng.randint(1, 40)
                a, b = g * rng.randint(50, 4000), g * rng.randint(2, 49)
                if a <= b:
                    a, b = a + b, b
                lines = _euclid_lines(a, b, 'div', rng)
                if len(lines) < 3:
                    continue
                pts, _ = gate_points('', lines, encode=enc)
                ex = outputs(pts, 'execute')
                self.assertEqual(len(ex), 1, lines)
                self.assertEqual(ex[0]['source'], 'euclid')
                # the workload from the mathematics: the remainder sequence's length, two steps written at the onset
                self.assertEqual(ex[0]['steps_remaining'], len(lines) - 2)
                self.assertEqual(ex[0].get('steps_after', 0), len(lines) - 2)
                # the steps after the onset are execute's lines, never verify points
                self.assertFalse([p for p in outputs(pts, 'verify') if p['line_no'] >= 2])

    def test_execute_trial_division_generated(self):
        for seed in SEEDS:
            rng = random.Random(seed)
            for _ in range(ROUNDS):
                n = rng.randint(10 ** 4, 10 ** 7)
                ps = primes_upto(60)
                spf = next((p for p in primes_upto(isqrt(n)) if n % p == 0), n)
                if spf <= 7:
                    continue
                tried = [p for p in ps if p < spf][:3]
                lines = [f'Is {n} divisible by {p}? No.' for p in tried]
                pts, _ = gate_points('', lines, encode=enc)
                ex = outputs(pts, 'execute')
                self.assertEqual(len(ex), 1, lines)
                limit = min(spf, isqrt(n))
                self.assertEqual(ex[0]['steps_remaining'], len(primes_upto(limit)) - 3, (n, spf))

    def test_execute_long_division_generated(self):
        for seed in SEEDS:
            rng = random.Random(seed)
            for _ in range(ROUNDS):
                d = rng.randint(3, 997)
                D = rng.randint(d * 100, 10 ** 8)
                digits = str(D)
                x, rest = int(digits[0]), digits[1:]
                while x < d and rest:
                    x, rest = 10 * x + int(rest[0]), rest[1:]
                steps = []
                while True:
                    q, r = divmod(x, d)
                    steps.append((x, q, r))
                    if not rest:
                        break
                    x, rest = 10 * r + int(rest[0]), rest[1:]
                if len(steps) < 3 or any(x == 0 for x, _, _ in steps):
                    continue   # a partial dividend of 0 is refused by the tracker (algorithm_track: no zero in a recognising step)
                lines = [f'Compute {D} / {d} by long division.'] + [f'${x} \\div {d} = {q} \\text{{ rem }} {r}$' for x, q, r in steps]
                pts, _ = gate_points('', lines, encode=enc)
                ex = outputs(pts, 'execute')
                self.assertEqual(len(ex), 1, lines)
                self.assertEqual(ex[0]['steps_remaining'], len(steps) - 2, lines)

    def test_execute_near_misses(self):
        rng = random.Random(5)
        lines = _euclid_lines(9000, 377, 'div', rng)[:3] + ['$5000 = 1 \\times 4993 + 7$']
        pts, _ = gate_points('', lines[3:], encode=enc)
        self.assertFalse(outputs(pts, 'execute'))            # one division step alone: no algorithm
        pts, _ = gate_points('', ['Is 2160 divisible by 10? Yes.', 'Is 2160 divisible by 16? Yes.', 'Is 2160 divisible by 27? Yes.'],
                             encode=enc)
        self.assertFalse(outputs(pts, 'execute'))            # divisors that are not all prime: not a search by primes
        pts, _ = gate_points('', ['$1071 = 2 \\times 462 + 147$', '$462 = 3 \\times 147 + 21$', '$147 = 7 \\times 21 + 0$'],
                             encode=enc)
        ex = outputs(pts, 'execute')
        self.assertEqual(len(ex), 1)
        pts2, _ = gate_points('', ['$1071 = 2 \\times 462 + 147$', '$462 = 3 \\times 147 + 21$', '$147 = 7 \\times 21 + 0$',
                                   'Again:', '$1071 = 2 \\times 462 + 147$', '$462 = 3 \\times 147 + 21$', '$147 = 7 \\times 21 + 0$'],
                              encode=enc)
        self.assertEqual(len(outputs(pts2, 'execute')), 1)   # the same computation again is a restart, not a second point
        # `only zeros come down` against a written number that continues X1's digits with a 0: two readings, no point
        pts, _ = gate_points('', ['Is 1110617 prime?', '23?', '111 = 4*23 + 19.', '190 = 8*23 + 6.'], encode=enc)
        self.assertFalse(outputs(pts, 'execute'))
        # the dividend named before a full stop (`N / d.`) is the dividend, not a decimal: the integer quotient's steps
        pts, _ = gate_points('', ['1110617 / 13.', '111 = 8*13 + 7.', '70 = 5*13 + 5.'], encode=enc)
        ex = outputs(pts, 'execute')
        self.assertEqual(len(ex), 1)
        self.assertIn('1110617 / 13', ex[0]['workload'])
        self.assertEqual(ex[0]['steps_remaining'], 3)
        pts, _ = gate_points('', ['The decimals of 111 / 23:', '111 = 4*23 + 19.', '190 = 8*23 + 6.'], encode=enc)
        self.assertEqual([p['source'] for p in outputs(pts, 'execute')], ['long division'])

    def test_verify_decomposition_claims_and_near_misses(self):
        for seed in SEEDS:
            rng = random.Random(seed)
            for _ in range(ROUNDS):
                a, b = rng.randint(11, 999), rng.randint(11, 999)
                n = a * b
                r = rng.randint(1, min(a, b) - 1)
                wrong = rng.random() < 0.5
                shown = n + r + (1 if wrong else 0)
                pts, _ = gate_points('', [f'So ${shown} = {a} \\times {b} + {r}$.'], encode=enc)
                ve = outputs(pts, 'verify')
                self.assertEqual([p['verdict'] for p in ve], ['false' if wrong else 'true'], (shown, a, b, r))
                for silent in (f'${a} \\times {b} = {n}$',                   # an evaluation: the `=` reader's, not a claim to verify
                               f'Is ${n + r} = {a} \\times {b} + {r}$?',     # asked
                               f'If ${n + r + 1} = {a} \\times {b} + {r}$ then',   # a hypothesis
                               f'Maybe ${n + r + 1} = {a} \\times {b} + {r}$.'):
                    pts, _ = gate_points('', [silent], encode=enc)
                    self.assertFalse(outputs(pts, 'verify'), silent)

    def test_verify_relations(self):
        for seed in SEEDS:
            rng = random.Random(seed)
            for _ in range(ROUNDS):
                x, y = rng.randint(1, 10 ** 6), rng.randint(1, 10 ** 6)
                if x == y:
                    continue
                pts, _ = gate_points('', [f'So ${x} < {y}$.', 'Next.'], encode=enc)
                self.assertEqual([p['verdict'] for p in outputs(pts, 'verify')], ['true' if x < y else 'false'])
                pts, _ = gate_points('', [f'Is ${x} < {y}$?', 'Next.'], encode=enc)
                self.assertFalse(outputs(pts, 'verify'))
                pts, _ = gate_points('', [f'If ${x} < {y}$, then we stop.', 'Next.'], encode=enc)
                self.assertFalse(outputs(pts, 'verify'))

    def test_verify_question_value(self):
        q = 'What is 12345 divided by 5?'
        pts, _ = gate_points(q, ['So the answer is 2469.', 'The final answer is 2470.', 'If I ask "what is 1/2", the answer is 0.5.',
                                 'Suppose the answer is 7.', 'Output format: a single number in \\boxed{}.', 'The answer is 2469 or 2470.'],
                             encode=enc)
        ve = [p for p in outputs(pts, 'verify') if p['source'] == 'question value']
        self.assertEqual([p['verdict'] for p in ve], ['true', 'false'])
        en = outputs(pts, 'enumerated')
        self.assertEqual([(p['source'], p['value']) for p in en], [('fixed computation', '2469')])

    def test_enumerated_check_only(self):
        pts, _ = gate_points('How many positive divisors does 360 have?', ['So the answer is 24.', 'The answer is 23.'], encode=enc)
        en = outputs(pts, 'enumerated')
        self.assertEqual(len(en), 1)
        self.assertEqual(en[0]['value'], '24')
        self.assertIn('check only', en[0]['use'])
        self.assertEqual([p['verdict'] for p in outputs(pts, 'verify')], ['true', 'false'])
        pts, _ = gate_points('Find all real x with x^2 = 4.', ['x = 2'], encode=enc)
        self.assertFalse(outputs(pts, 'enumerated'))

    def test_block_would_pay_from_the_cost_argument(self):
        # a big prime N: every prime up to its root is ahead, so the predicted hand tokens pass any small block
        n = 1000003
        lines = [f'Is {n} divisible by {p}? No.' for p in (2, 3, 5)]
        pts, _ = gate_points('', lines, encode=enc)
        ex, pay = outputs(pts, 'execute')[0], outputs(pts, 'block would pay')
        self.assertGreater(ex['predicted_hand_tokens'], ex['block_cost'])
        self.assertEqual(len(pay), 1)
        self.assertEqual(ex['steps_remaining'], len(primes_upto(isqrt(n))) - 3)
        # Euclid with one step left: the hand costs less than the block
        pts, _ = gate_points('', ['$1071 = 2 \\times 462 + 147$', '$462 = 3 \\times 147 + 21$'], encode=enc)
        ex = outputs(pts, 'execute')[0]
        self.assertEqual(ex['steps_remaining'], 1)
        self.assertLess(ex['predicted_hand_tokens'], ex['block_cost'])
        self.assertFalse(outputs(pts, 'block would pay'))
        # no encoder: the cost is unknown and nothing is said
        pts, _ = gate_points('', lines, encode=None)
        self.assertFalse(outputs(pts, 'block would pay'))

    def test_words_of_intent_annotate_only(self):
        pts, _ = gate_points('', ['Let me verify this.', 'Let me check: the numbers.'], encode=enc)
        self.assertFalse(pts)
        pts, _ = gate_points('', ['Let me verify this.', 'So $1001 = 7 \\times 143$.'], encode=enc)
        self.assertEqual(len(pts), 1)
        self.assertTrue(pts[0].get('after_intent'))


class StreamTests(unittest.TestCase):
    """The gate inside a Stream: it never returns a finding (acts=False), and the other detectors' findings are the same with it."""
    NL, CLOSE = ord('\n'), 0x10FFFF + 1

    def decode(self, ids):
        return ''.join(chr(t) for t in ids if t != self.CLOSE)

    def run_stream(self, text, with_gate):
        ds = [RepeatCycle()]
        gate = None
        if with_gate:
            gate = SandboxGate('Find the greatest common divisor of 1071 and 462.', encode=enc)
            ds.append(gate)
        st = Stream([self.NL], self.CLOSE, ds, decode=self.decode)
        found = []
        for t in [ord(c) for c in text] + [self.CLOSE] + [ord(c) for c in 'The answer is 21.']:
            found += st.push(t)
        return found, gate, st

    def test_parity_and_read_only(self):
        text = ('$1071 = 2 \\times 462 + 147$\n$462 = 3 \\times 147 + 21$\n$147 = 7 \\times 21 + 0$\nSo the answer is 21.\n'
                + 'ab\n' * 200)
        f0, _, _ = self.run_stream(text, False)
        f1, gate, st = self.run_stream(text, True)
        self.assertEqual(f0, f1)
        self.assertFalse([f for f in f1 if f.detector == 'sandbox_gate'])
        kinds = [p['output'] for p in gate.points]
        self.assertEqual(kinds[0], 'enumerated')
        self.assertIn('execute', kinds)
        self.assertIn('sandbox_gate', st.stats().get('readers', {}))
        notes = [n for n in gate.notes if n['note'] == 'loop']
        self.assertTrue(notes)   # the `ab` lines are a loop the repeat check holds; the gate records it, opens nothing

    def test_workload_unknown_past_the_bound(self):
        from tools.igc.algorithm_track import TrialDivision
        a = TrialDivision(10 ** 15 + 37, [2, 3, 5])
        written, remaining, how = workload(a)
        self.assertEqual(written, 3)
        if a.smallest is not None and min(a.smallest, isqrt(a.n)) > 10 ** 7:
            self.assertIsNone(remaining)


if __name__ == '__main__':
    unittest.main()
