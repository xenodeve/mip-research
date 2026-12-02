"""The replay gate of PY4 (scripts/pc/py4_replay.py), written before the script: the stored answers of a control arm fed through
code_check's own CodeCheck (--code-check, --code-steer) on tir4b's Stream, and --code-answer's write scored by the set's own rule.

The replay drives the readers that run live (no second implementation): the first finding of an answer is the act; what the stored
text states after it is the path the act would have cut ("past the act"). The record written holds ids and counts only: no box value,
no stated value, no line of the answer. CPU only; the stand-in tokenizer (one id a character) and a fake box runner."""
import json
import unittest

from scripts.pc import py4_replay as R
from tools.igc import code_check as CC
from tools.test_code_check import BOX, CLOSE, LINES, QUESTION, TOK, record, row

GOOD = "'bca'"     # the box value of test_code_check's program (f('abc', 1))
WRONG = "'cab'"


def ids(text):
    return TOK.encode(text)


class Replay(unittest.TestCase):
    def _run(self, text, mode, rec=None, gold=GOOD):
        rec = record() if rec is None else rec
        return R.replay_answer(ids(text), row(answer=gold), rec, TOK, LINES, CLOSE, mode)

    def test_a_equal_closes_with_the_stated_value_right(self):
        acts = self._run(f'Tracing.\nSo f(\'abc\', 1) == {GOOD}\nmore\n</think>\n\nx', 'check')
        self.assertEqual(len(acts), 1)
        a = acts[0]
        self.assertEqual((a['kind'], a['first'], a['form']), ('close', True, 'call'))
        self.assertTrue(a['value_right'])
        self.assertEqual(a['line'], 1)

    def test_a_differs_steps_back_and_steers_the_record_s_repr(self):
        acts = self._run(f'So the output is {WRONG}\nthen f(\'abc\', 1) == {GOOD}\n', 'check')
        self.assertEqual(acts[0]['kind'], 'step back')
        self.assertTrue(acts[0]['steer_ok'])
        self.assertTrue(acts[0]['value_right'])
        self.assertFalse(acts[0]['stated_right'])
        self.assertTrue(all(not a['first'] for a in acts[1:]))   # what follows is past the act

    def test_b_never_closes_and_steps_back_once_a_distinct_value(self):
        text = f'the output is {WRONG}\nthe output is {WRONG}\nthe output is {GOOD}\nthe output is "zz"\n'
        acts = self._run(text, 'steer')
        self.assertEqual([a['kind'] for a in acts], ['step back', 'step back'])
        self.assertEqual([a['first'] for a in acts], [True, False])

    def test_a_wrong_box_value_is_counted_wrong(self):
        acts = self._run(f'the output is {WRONG}\n', 'steer', gold=WRONG)
        self.assertFalse(acts[0]['value_right'])

    def test_nothing_in_a_fence_or_after_the_thinking(self):
        self.assertEqual(self._run(f'```\nthe output is {WRONG}\n```\n</think>\n\nthe output is {WRONG}\n', 'steer'), [])

    def test_the_reader_s_counts_are_kept_by_reason(self):
        from collections import Counter
        counts = Counter()
        R.replay_answer(ids(f'Write it in the format `f(\'abc\', 1) == {WRONG}`\nthe output is {WRONG}\n'), row(answer=GOOD), record(),
                        TOK, LINES, CLOSE, 'steer', counts=counts)
        self.assertEqual(counts['read: phrase'], 1)
        self.assertEqual(counts['not read: a pattern of the answer (in the format ...)'], 1)

    def test_nothing_without_a_usable_box_value(self):
        self.assertEqual(self._run(f'the output is {WRONG}\n', 'steer', rec=record(status='crash')), [])


class Answer(unittest.TestCase):
    def test_c_writes_the_box_value_in_the_set_s_form_and_the_rule_reads_it(self):
        got = R.answer_now(row(answer=GOOD), record())
        self.assertEqual(got, dict(allowed=True, why='program output', rule_right=True))
        self.assertFalse(R.answer_now(row(answer=WRONG), record())['rule_right'])

    def test_c_declined_without_a_usable_box_value(self):
        self.assertFalse(R.answer_now(row(answer=GOOD), record(status='crash'))['allowed'])


class Record(unittest.TestCase):
    def test_the_record_holds_no_value_and_no_line(self):
        acts = Replay()._run(f'So f(\'abc\', 1) == {GOOD}\nthe output is {WRONG}\n', 'steer')
        acts += Replay()._run(f'So f(\'abc\', 1) == {GOOD}\n', 'check')
        text = json.dumps([R.public(a) for a in acts])
        for s in (GOOD, WRONG, 'bca', 'cab', 'output is'):
            self.assertNotIn(s, text)

    def test_box_status_against_the_gold(self):
        self.assertEqual(R.box_vs_gold(record(), GOOD), 'equal')
        self.assertEqual(R.box_vs_gold(record(), WRONG), 'differs')
        self.assertEqual(R.box_vs_gold(record(status='crash'), GOOD), 'no usable box value')
        self.assertEqual(BOX, GOOD)
        self.assertIs(CC.box_value(record(status='crash')), CC.UNREAD)


if __name__ == '__main__':
    unittest.main()
