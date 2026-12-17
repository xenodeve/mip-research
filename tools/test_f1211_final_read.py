"""Tests of scripts/pc/f1211_final_read.py on small synthetic read dicts (no run folder, no record)."""
import copy
import unittest

from scripts.pc import f1211_final_read as R


def block(ref, ban, ban_only_ids, ref_only_ids, p=0.0):
    return dict(ref=ref, ban=ban, ban_only=len(ban_only_ids), ref_only=len(ref_only_ids), p=p,
                ban_only_ids=list(ban_only_ids), ref_only_ids=list(ref_only_ids))


AUDIT = {f: 0 for f in R.TOUCH_FIELDS}


def read_dict(verdict='pass', stop=None):
    rule = block(0, 3, ['q-1#0', 'q-1#1', 'q-2#0'], [])
    lb = dict(ban_only=3, ref_only=0, extra=0, lead_plain=3, p_plain=0.125, pass_plain=True, lead_bound=3, p_bound=0.125,
              pass_bound=True)
    return dict(
        pairs=4, questions=2, missing_verdicts=dict(ref=0, ban=0, cut=0), rule=rule, reader=copy.deepcopy(rule),
        corrected=copy.deepcopy(rule), stop=stop if stop is not None else {'a right answer turned wrong (rule)': [], 'ref: misread': []},
        audit=dict(right=dict(AUDIT, answers=3), wrong=dict(AUDIT, answers=1)),
        withheld=dict(steps=0), after_ban={}, answer_acts=dict(ref={}, ban={}),
        ban_read_unknown={a: dict(steps=0, values=0, answers=0, questions=0, ids=[]) for a in ('ref', 'ban')},
        answer_rewinds=dict(ban=dict(over_two=[])),
        length_wrong=dict(rule=copy.deepcopy(rule), reader=copy.deepcopy(rule),
                          length_answers={a: dict(answers=0, questions=0, ids=[]) for a in ('ref', 'ban')}),
        pass_bound=dict(verdict=verdict, length_wrong_rule=lb, length_wrong_reader=dict(lb), extra_losses=dict(pairs=0)),
        attempts=dict(unmeasured_pairs=dict(pairs=0), not_begun_pairs=dict(pairs=0),
                      no_record_pairs=dict(pairs=0, questions=0, ids=[]), flag_for_master=[],
                      ref=dict(sticky={}), ban=dict(sticky={})),
        finish=dict(ref=dict(stop=4), ban=dict(stop=4)), right_by_class={}, continuation_tokens=dict(ref=10, ban=20),
        only_one_arm=[], right_to_wrong_no_ban_step={},
        false_ended_no_ban_hit={a: dict(answers=0, questions=0) for a in ('ref', 'ban')},
        tokens_and_time={}, parting={'identical first reply': dict(answers=4, questions=2, ids=[])})


class Outcome(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(R.outcome_of(R.read_one(read_dict()), R.read_one(read_dict())), 'pass')

    def test_stop_beats_pass(self):
        room = R.read_one(read_dict(stop={'a right answer turned wrong (rule)': ['q-1#0']}))
        self.assertEqual(R.outcome_of(room, R.read_one(read_dict())), 'stop')
        right = R.read_one(read_dict(stop={'a banned spelling equal to the box value': ['q-2#1']}))
        self.assertEqual(R.outcome_of(R.read_one(read_dict()), right), 'stop')

    def test_count_field_stop(self):
        d = read_dict()
        d['audit']['wrong']['bans_not_false'] = 1
        self.assertEqual(R.outcome_of(R.read_one(d), R.read_one(read_dict())), 'stop')

    def test_ref_key_is_not_a_stop(self):
        room = R.read_one(read_dict(stop={'ref: misread': ['q-1#0']}))
        self.assertEqual(R.outcome_of(room, R.read_one(read_dict())), 'pass')
        self.assertEqual(room['ref_stop_keys'], {'ref: misread': ['q-1#0']})

    def test_unresolved(self):
        self.assertEqual(R.outcome_of(R.read_one(read_dict('unresolved')), R.read_one(read_dict())), 'unresolved')

    def test_no_pass(self):
        self.assertEqual(R.outcome_of(R.read_one(read_dict('no pass')), R.read_one(read_dict())), 'no_pass')

    def test_unknown_verdict_raises(self):
        with self.assertRaises(ValueError):
            R.outcome_of(R.read_one(read_dict('maybe')), R.read_one(read_dict()))

    def test_missing_field_raises(self):
        d = read_dict()
        del d['pass_bound']['verdict']
        with self.assertRaises(KeyError):
            R.read_one(d)
        d = read_dict()
        del d['audit']['right']['ban_token_taken']
        with self.assertRaises(KeyError):
            R.read_one(d)


class ByQuestion(unittest.TestCase):
    def test_counts_and_p(self):
        b = block(1, 3, ['q-1#0', 'q-1#1', 'q-2#0'], ['q-3#0'])
        got = R.by_question(b)
        self.assertEqual((got['ban_only_q'], got['ref_only_q'], got['both_sides_q']), (2, 1, []))
        self.assertAlmostEqual(got['p'], 0.5)   # P(X >= 2 | n 3) = 4 / 8

    def test_question_on_both_sides_listed_apart(self):
        got = R.by_question(block(1, 2, ['q-1#0', 'q-2#0'], ['q-1#1']))
        self.assertEqual((got['ban_only_q'], got['ref_only_q'], got['both_sides_q']), (1, 0, ['q-1']))

    def test_sign_p(self):
        self.assertAlmostEqual(R.sign_p(16, 1), 18 / 2 ** 17)
        self.assertEqual(R.sign_p(0, 0), 1.0)


if __name__ == '__main__':
    unittest.main()
