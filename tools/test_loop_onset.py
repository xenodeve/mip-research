"""Tests of tools/igc/loop_onset.py: the structural onset of a loop and the study's count-only detectors (2026-11-25).

Cases are generated from each statement (a stretch with no new fact, a token run, a long division whose partial dividend comes back,
a trial division past the square root), never copied from stored answers."""
import random
import unittest

from tools.igc import loop_onset as lo
from tools.igc.stream_detect import Stream

NL = ord('\n')


def chars(text):
    return [ord(c) for c in text]


def decode(ids):
    return ''.join(chr(i) for i in ids)


def stream(dets, think_close=-1):
    return Stream({NL}, think_close, dets, decode=decode)


def feed(st, text):
    found = []
    for t in chars(text):
        found += st.push(t)
    return found


def fires_of(det, text, question=''):
    """Positions where the detector fires, fed one character at a time (a character is a token here)."""
    st = stream([det])
    out = []
    for i, t in enumerate(chars(text)):
        st.tokens.append(t)
        st.new_count += 1
        if det.feed(st, i, True) is not None:
            out.append(i)
    return out


class Facts(unittest.TestCase):
    def test_numbers_of_two_digits_and_relations(self):
        f = lo.facts('So $72 - 14 = 58$, and step 3.')
        self.assertIn(('n', '72'), f)
        self.assertIn(('n', '58'), f)
        self.assertNotIn(('n', '3'), f)
        self.assertIn(('r', ('72', '14', '58')), f)

    def test_thousands_and_decimals_normalised(self):
        self.assertEqual(lo.facts('1,237,763'), lo.facts('1237763'))
        self.assertIn(('n', '2.5'), lo.facts('x is 2.50'))

    def test_words_only_line_has_no_fact(self):
        self.assertEqual(lo.facts('Wait, let me re-read the question.'), set())

    def test_unit_strips_markup_and_short_lines(self):
        self.assertEqual(lo.unit('* $72 - 14 = 58$.'), lo.unit('72-14=58'.ljust(3)) if False else lo.unit('  - $72 - 14 = 58$'))
        self.assertEqual(lo.unit('Wait.'), '')
        self.assertEqual(lo.unit('Let me check the sign.'), lo.unit('let me check the sign'))


class ProgressStretch(unittest.TestCase):
    def test_rewrite_inside_a_stretch_with_no_new_fact(self):
        p = lo.Progress()
        lines = ['Compute 1234 / 56 = 22.03.', 'Wait, is the question 1234 / 56?', 'Let me check the sign again.',
                 'Wait, is the question 1234 / 56?', 'Let me check the sign again.', 'Wait, is the question 1234 / 56?']
        for j, line in enumerate(lines):
            new, rewrites, s, closed = p.line(line, j * 10, j * 10 + 9)
        self.assertEqual(p.k(), 2)
        self.assertEqual(p.stretch['start_line'], 1)
        self.assertEqual(p.stretch['first_rep_line'], 3)
        new, _, s, closed = p.line('So 1234 / 56 = 617/28, in lowest terms.', 60, 69)
        self.assertTrue(new)
        self.assertIsNotNone(closed)
        self.assertEqual((closed.start_line, closed.first_rep_line, closed.end_line, closed.k), (1, 3, 5, 2))

    def test_new_numbers_every_line_is_no_stretch(self):
        p = lo.Progress()
        for j in range(40):
            new, _, s, _ = p.line(f'Step {j}: {100 + j} + {7 * j + 11} = {100 + j + 7 * j + 11}', j, j)
            self.assertTrue(new)
        self.assertIsNone(p.stretch)


class TokenRuns(unittest.TestCase):
    def test_generated_cycles(self):
        rnd = random.Random(7)
        for _ in range(200):
            p = rnd.randint(1, 8)
            unit = [rnd.randint(100, 120) for _ in range(p)]
            if len(set(unit)) == 1:
                p, unit = 1, unit[:1]
            rounds = rnd.randint(1, 40)
            head = [rnd.randint(200, 300) for _ in range(rnd.randint(0, 20))]
            ids = head + unit * rounds + [999]
            got = lo.token_runs(ids, 0, len(ids))
            expect = rounds >= lo.RUN_ROUNDS_MIN and len(unit) * rounds >= lo.RUN_TOKENS_MIN
            self.assertEqual(bool(got), expect, (p, rounds, got))
            if got:
                onset, end, period, r = got[0]
                self.assertLessEqual(onset, len(head) + period)
                self.assertEqual(end, len(head) + len(unit) * rounds)

    def test_rounds_at_tail(self):
        self.assertEqual(lo.run_rounds_at([5, 1, 2, 1, 2, 1, 2]), (3, 6))
        self.assertEqual(lo.run_rounds_at([1, 2, 3]), (0, 0))


class AlgorithmEnds(unittest.TestCase):
    def long_division(self, d, steps):
        """The lines of the long division of 1 by d, `X = d \\times q + r`, one step a line."""
        out, r = [], 1
        for _ in range(steps):
            x = 10 * r
            q, r = divmod(x, d)
            out.append(f'${x} = {d} \\times {q} + {r}$')
        return out

    def test_long_division_fires_when_the_partial_dividend_comes_back(self):
        for d in (7, 13, 17):
            period = next(k for k in range(1, d) if pow(10, k, d) == 1)
            e = lo.Ends('Divide 1 by %d.' % d)
            fired_at = None
            for j, line in enumerate(self.long_division(d, period + 3)):
                if e.line(line) and fired_at is None:
                    fired_at = j
            self.assertIsNotNone(fired_at, d)
            self.assertEqual(fired_at, period, d)   # the step after a full period writes a partial dividend seen before

    def test_long_division_inside_one_period_never_fires(self):
        e = lo.Ends('Divide 1 by 17.')
        self.assertFalse(any(e.line(x) for x in self.long_division(17, 15)))

    def test_trial_division_past_the_square_root(self):
        n = 101 * 103
        e = lo.Ends()
        out = []
        for d in (3, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107):
            out.append(bool(e.line(f'$ {n} / {d} = {n / d:.2f} $')))
        first = out.index(True)
        self.assertEqual([3, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107][first],
                         103)

    def test_division_by_the_questions_other_number_is_not_a_trial(self):
        e = lo.Ends('Calculate 5647 / 1237763.')
        for d in (3, 7, 11):
            e.line(f'$1237763 / {d} = {1237763 / d:.2f}$')
        self.assertFalse(e.line('$1237763 / 5647 = 219.19$'))


class Detectors(unittest.TestCase):
    def test_no_new_fact_fires_at_the_third_writing(self):
        text = 'Compute 1234 / 56.\n1234 / 56 = 22.0357.\nWait, is the question 1234 / 56?\nLet me look again at the input.\n' \
               'Wait, is the question 1234 / 56?\nLet me look again at the input.\nWait, is the question 1234 / 56?\nmore\n'
        det = lo.NoNewFact(k=2)
        got = fires_of(det, text)
        third = text.index('Wait, is the question 1234 / 56?\nmore')
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0], third + len('Wait, is the question 1234 / 56?'))

    def test_no_new_fact_silent_on_progress(self):
        text = ''.join(f'Check {d}: 1237763 / {d} = {1237763 // d} rem {1237763 % d}.\n' for d in range(3, 200, 2))
        self.assertEqual(fires_of(lo.NoNewFact(k=2), text), [])

    def test_recheck_true_needs_a_true_relation(self):
        true = 'Wait, $72 - 14 = 58$.\n' * 3
        false = 'Wait, $72 - 14 = 59$.\n' * 3
        self.assertEqual(len(fires_of(lo.RecheckTrue(k=2), true)), 1)
        self.assertEqual(fires_of(lo.RecheckTrue(k=2), false), [])

    def test_token_run_fires_inside_one_line(self):
        text = 'x = 0.45' + '62' * 40 + '\n'
        got = fires_of(lo.TokenRun(rounds=8), text)
        self.assertTrue(got)
        self.assertEqual(fires_of(lo.TokenRun(rounds=8), 'x = 0.4562626262\n'), [])

    def test_count_only_in_a_stream(self):
        st = stream(lo.detectors())
        found = feed(st, 'Wait, $72 - 14 = 58$.\n' * 5 + 'y = 0.' + '26' * 60 + '\n')
        self.assertEqual(found, [])   # read-only: never handed to the arbiter
        self.assertGreater(st.stats()['fires'].get('no_new_fact', 0), 0)
        self.assertIn('token_run', st.stats()['fires'])
        self.assertIn('no_new_fact', st.stats()['readers'])

    def test_answer_window_starts_afresh(self):
        st = Stream({NL}, 0, lo.detectors(), decode=decode)
        feed(st, 'Wait, $72 - 14 = 58$.\n' * 2)
        st.push(0)   # `</think>`
        feed(st, 'Wait, $72 - 14 = 58$.\n' * 2)
        self.assertEqual(st.stats()['fires'].get('no_new_fact', 0), 0)


class Copy(unittest.TestCase):
    def test_a_repeating_stream_is_predicted(self):
        rnd = random.Random(3)
        unit = [rnd.randint(100, 5000) for _ in range(150)]
        ids = [rnd.randint(100, 5000) for _ in range(300)] + unit * 6
        det = lo.CopyPredict(fire=400)
        st = Stream({NL}, -1, [det])
        fired = []
        for i, t in enumerate(ids):
            st.tokens.append(t)
            if det.feed(st, i, True) is not None:
                fired.append(i)
        det._end_run(len(ids))
        start = 300 + 150   # the second round's first token: from here every token followed an earlier occurrence
        self.assertEqual(len(fired), 1)
        self.assertLessEqual(fired[0] - start, 400 + max(lo.COPY_ORDERS))
        a, b = det.runs[-1]
        self.assertEqual(b, len(ids) - 1)
        self.assertLessEqual(a - start, max(lo.COPY_ORDERS) + 1)

    def test_fresh_text_is_not_predicted(self):
        rnd = random.Random(4)
        ids = [rnd.randint(100, 50000) for _ in range(3000)]
        det = lo.CopyPredict(fire=64)
        st = Stream({NL}, -1, [det])
        for i, t in enumerate(ids):
            st.tokens.append(t)
            self.assertIsNone(det.feed(st, i, True))
        self.assertEqual(det.runs, [])


class Episodes(unittest.TestCase):
    def test_onsets_of_a_generated_loop(self):
        text = ('Compute 1234 / 56.\n1234 / 56 = 22.0357.\nNow the form.\nI will write 617/28.\nOr maybe 22.0357.\n'
                'I will write 617/28.\nOr maybe 22.0357.\nI will write 617/28.\nSo 617/28 and 99 more.\n')
        ids = chars(text)
        eps, lines = lo.episodes(ids, decode, {NL}, 0, len(ids), 'think')
        st = [e for e in eps if e.structure == 'stretch']
        self.assertEqual(len(st), 1)
        e = st[0]
        # `I will write 617/28.` adds 617 and 28 the first time: the stretch begins on the line after it
        self.assertEqual(e.onset_relation, text.index('Or maybe 22.0357.'))
        second = text.index('I will write 617/28.', text.index('I will write 617/28.') + 1)
        self.assertEqual(e.onset_surface, second)
        self.assertEqual(e.k, 2)


class FlagsOff(unittest.TestCase):
    def test_loop_detectors_unchanged_without_the_flag(self):
        from types import SimpleNamespace
        from tools.igc.stream_detect import loop_detectors
        arm = SimpleNamespace(early_cycle=True, guard_progress=True)
        self.assertEqual([d.name for d in loop_detectors(arm)], ['early_cycle', 'repeat_cycle', 'line_back'])


if __name__ == '__main__':
    unittest.main()
