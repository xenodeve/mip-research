"""The cut at the act (modules master plan PY4f-tc, stage A; scripts/pc/py4d_fork.py build_cut / fire_cut): a stored answer cut just
before the anchored fire, its reply up to the cut holding the marks the model wrote. After loading the cut, the turn's start must be the
place after the turn's `</think>`, not the last mark (else --turn-anchor silently does nothing), and the stored request to the fire, taken
on CPU, must make the act with the flag on and none with it off. Synthetic only (the toy tokenizer of test_igc_tir4b, generated rounds of
py2gen-186#2's shape); no model, no engine, no stored text."""
import unittest

from scripts.pc import py4d_fork as F
from tools.igc import tir4b
from tools.test_igc_tir4b import IDS, TOK
from tools.test_mip_channel import PROMPT
from tools.test_turn_anchor import ACTS, round_text

CLOSE = IDS.think_close


def cut_row(cut_rounds=3, fire_rounds=9, rewinds=1):
    prefix = TOK.encode('So the value is 7.\n') + [CLOSE]
    rnd = TOK.encode(round_text())
    assert rnd[-1] == CLOSE   # each round ends with the mark the model writes in its reply
    return dict(id='q1', sample=1, suite='gsm', answer='42', question='', prompt_ids=list(PROMPT), prefix_ids=prefix, prefix_spans=[],
                prefix_acted=False, prefix_step_backs=[], fork_kind=F.CUT_KIND, cut_reply_ids=rnd * cut_rounds,
                fire_ids=rnd * fire_rounds, cut_rewinds=rewinds, cut_samples=[2])


def build(anchor, row=None):
    row = row or cut_row()
    arm = tir4b.Arm(turn_anchor=anchor, **ACTS)
    return F.build_cut(row, F.CUT_SAMPLE_BASE + 2, 7, arm, IDS, TOK, tir4b.Rollout), row


class TurnStart(unittest.TestCase):
    def test_on_anchor_is_the_turn_start(self):
        r, row = build(True)
        turn = len(row['prefix_ids'])
        self.assertEqual(r._turn_start, turn)
        self.assertEqual(r.answer_anchor(), turn)
        self.assertNotEqual(r.answer_anchor(), r.answer_start())   # the reply's marks are loaded
        self.assertEqual(r.answer_start(), len(r.out))             # each round ends at a mark
        self.assertEqual(r.phase, 'answer')
        self.assertEqual((r.rewinds, r.reseed), (1, 7919))         # the spent rewind, as rewind_answer leaves it
        self.assertEqual(r._cut['marks_in_reply_at_cut'], 3)
        self.assertEqual(r._cut['seed_n'], 2)

    def test_off_anchor_is_the_last_mark(self):
        r, _ = build(False)
        self.assertEqual(r.answer_anchor(), r.answer_start())

    def test_wrong_order_is_refused(self):
        """The red case: the whole cut prefix loaded first, then the phase set: the setter keeps the last mark as the turn's start,
        answer_anchor() == answer_start(), the flag would do nothing; check_cut_anchor raises."""
        row = cut_row()
        r = tir4b.Rollout(row, 0, list(PROMPT), tir4b.Arm(turn_anchor=True, **ACTS), IDS, TOK, 7, thinking=True)
        r.out = list(row['prefix_ids']) + list(row['cut_reply_ids'])
        r.phase = 'answer'
        self.assertEqual(r.answer_anchor(), r.answer_start())
        with self.assertRaises(ValueError):
            F.check_cut_anchor(r, len(row['prefix_ids']))


class Fire(unittest.TestCase):
    def test_on_acts_at_the_fire_with_the_anchor_logged(self):
        r, row = build(True)
        turn = len(row['prefix_ids'])
        acts = F.fire_cut(r)
        self.assertEqual([a['kind'] for a in acts], ['answer rewind'])
        a = acts[0]
        self.assertEqual(a['rewind'], 2)                           # the second, the first spent before the cut
        self.assertEqual(a['anchor'], turn)
        self.assertGreater(a['answer_start'], turn)
        self.assertTrue(a['before_last_mark'])
        self.assertGreaterEqual(a['reads_held']['repeat check'], 1)
        self.assertEqual(r._cut['after_fire'], len(r.out))
        self.assertEqual(r._fork_prefix_len, len(r.out))
        self.assertLess(len(r.out), r._cut['fire_at'])             # the loop was cut out
        self.assertIsNone(r.finish)

    def test_off_does_not_act_at_the_fire(self):
        r, _ = build(False)
        self.assertEqual(F.fire_cut(r), [])
        self.assertEqual(len(r.out), r._cut['fire_at'])
        self.assertNotIn('anchor', next((e for e in r.events if e['kind'] == 'answer rewind'), {}))

    def test_off_records_no_anchor_fields(self):
        """Flag off: an answer act's event is as before (no anchor fields), so every other arm's records are unchanged."""
        r = tir4b.Rollout(dict(id='q1', suite='gsm', answer='42'), 0, list(PROMPT), tir4b.Arm(**ACTS), IDS, TOK, 7)
        self.assertEqual(r.anchor_fields(), {})
        self.assertNotIn('turn anchor', r.dcount)


if __name__ == '__main__':
    unittest.main()
