"""py4d_fork.read_pair (two ban arms against each other, TWO_BANS: py4fta read against py4fal) and read_ban's added counters (the
corrected score, the length-wrong pair counts, the tokens-and-time split, false_ended_no_ban_hit). Synthetic folders only: no stored
record, no engine, no GPU."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.pc import py4d_fork as F
from tools.igc import code_check as CC
from tools.test_code_check import BOX, QUESTION, record
from tools import test_py4d_fork as TF   # a module, not its classes: ReadBan's tests run once, in their own file

THINK = "So f('abc', 1) == 'cab'.\n</think>"   # the thinking proved 'cab' false
BOX_REPLY, FALSE_REPLY = TF.REPLY.replace("'cab'", BOX), TF.REPLY


def ban_ev(at, taken=False, banned=("'cab'",)):
    return dict(kind=CC.BAN_KIND, at=at, banned=list(banned), ids=1, chosen_banned=taken)


def rec(i, arm, right, reply, events=(), finish='stop', tokens=10, seconds=1.0):
    return dict(id=i, sample=0, fork_arm=arm, right=right, finish=finish, text=THINK + reply, events=list(events), shadow_bans=[],
                first_reply_ids=[1, 2, 3], fork_prefix_tokens=10, continuation_tokens=tokens, seconds=seconds,
                reference=F.is_reference(arm))


class ReadPair(unittest.TestCase):
    write = TF.ReadBan.write

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def rows(self, ids):
        return [dict(id=i, question=QUESTION, box=record(), prefix_step_backs=[]) for i in ids]

    def fixture(self):
        # a: the new arm right after a rewind and a close (its window from before the reply's last mark), the base wrong (banned, then
        #    another value); b: the base right, the new arm wrong (a turned-wrong pair); c: both wrong, the new arm finished `length`
        #    though the rule scored its text right; d: the new arm took a banned token; e: both end on 'cab' with no ban step;
        # f: the base right, the new arm finished `length` with its text scored right (turned wrong only on the length-wrong counts);
        # g: both end on 'cab' though a ban step stood in the reply (the value written whole on the box's way: no step held it)
        acts = [dict(kind='answer rewind', at=40, rewind=2, anchor=20, answer_start=35, before_last_mark=True,
                     reads_held={'repeat': 1}),
                dict(kind='answer close', at=60, anchor=20, answer_start=35, before_last_mark=False, reads_held={'repeat': 2})]
        base = [rec('a', 'py4fal', False, FALSE_REPLY, [ban_ev(13)]),
                rec('b', 'py4fal', True, BOX_REPLY),
                rec('c', 'py4fal', False, FALSE_REPLY, [ban_ev(13)]),
                rec('d', 'py4fal', False, FALSE_REPLY, [ban_ev(13)]),
                rec('e', 'py4fal', False, FALSE_REPLY),
                rec('f', 'py4fal', True, BOX_REPLY),
                rec('g', 'py4fal', False, FALSE_REPLY, [ban_ev(13)])]
        new = [rec('a', 'py4fta', True, BOX_REPLY, [ban_ev(13)] + acts, tokens=50, seconds=5.0),
               rec('b', 'py4fta', False, FALSE_REPLY, [ban_ev(13)]),
               rec('c', 'py4fta', True, BOX_REPLY, [ban_ev(13)], finish='length', tokens=1000, seconds=100.0),
               rec('d', 'py4fta', False, FALSE_REPLY, [ban_ev(13, taken=True)]),
               rec('e', 'py4fta', False, FALSE_REPLY),
               rec('f', 'py4fta', True, BOX_REPLY, finish='length'),
               rec('g', 'py4fta', False, FALSE_REPLY, [ban_ev(13)])]
        same = dict(verdict='same')
        diff = dict(verdict='different')
        self.write(self.tmp / 'base', base, {'a#0': diff, 'b#0': same, 'c#0': diff, 'd#0': diff, 'e#0': diff, 'f#0': same,
                                             'g#0': diff})
        self.write(self.tmp / 'new', new, {'a#0': same, 'b#0': diff, 'c#0': same, 'd#0': diff, 'e#0': diff, 'f#0': same,
                                           'g#0': diff})
        return self.rows('abcdefg')

    def test_the_pair_counts_and_the_length_rule(self):
        out = F.read_pair(self.tmp / 'base', self.tmp / 'new', self.fixture())
        self.assertEqual(out['arms'], dict(base='py4fal', new='py4fta'))
        self.assertEqual(out['pairs'], 7)
        # as scored: the new arm right on a, c and f (c and f finished length), the base on b and f
        self.assertEqual(out['rule'], dict(base=2, new=3, new_only=2, base_only=1, p=0.5, new_only_ids=['a#0', 'c#0'],
                                           base_only_ids=['b#0']))
        # a length finish read as wrong on rule and reader (A5's amendment of rule d): c is no longer a win of the new arm
        self.assertEqual(out['length_wrong']['rule']['new_only_ids'], ['a#0'])
        self.assertEqual(out['length_wrong']['reader']['new_only_ids'], ['a#0'])
        self.assertEqual(out['length_wrong']['length_answers']['new'], dict(answers=2, questions=2, ids=['c#0', 'f#0']))
        self.assertEqual(out['length_wrong']['rule']['base_only_ids'], ['b#0', 'f#0'])
        self.assertEqual(out['length_wrong']['length_answers']['base'], dict(answers=0, questions=0, ids=[]))
        # corrected: rule AND reader same AND finish stop
        self.assertEqual((out['corrected']['base'], out['corrected']['new']), (2, 1))
        self.assertEqual(out['corrected']['new_only_ids'], ['a#0'])

    def test_each_arm_has_its_own_stops(self):
        out = F.read_pair(self.tmp / 'base', self.tmp / 'new', self.fixture())
        # A9: b and f carry no anchor act in the new arm, so their losses are draws (PB-48), listed apart, not stops
        self.assertEqual(out['stop']['new']['a right answer of the base turned wrong in the new arm (rule)'], [])
        self.assertEqual(out['stop']['new']['a right answer of the base turned wrong in the new arm (reader)'], [])
        for name in ('rule', 'reader'):   # f turns wrong only when its `length` finish is read as wrong
            self.assertEqual(out['stop']['new'][f'a right answer of the base turned wrong in the new arm ({name}, length wrong)'],
                             [])
        self.assertEqual(out['right_to_wrong_no_anchor_act'], {'rule': ['b#0'], 'reader': ['b#0'],
                                                               'rule, length wrong': ['b#0', 'f#0'],
                                                               'reader, length wrong': ['b#0', 'f#0']})
        # A6's anchor_stop as written (every loss, act or not), reported beside
        self.assertEqual(out['right_to_wrong_as_written']['rule'], dict(answers=1, questions=1, ids=['b#0']))
        self.assertEqual(out['right_to_wrong_as_written']['reader, length wrong'], dict(answers=2, questions=2, ids=['b#0', 'f#0']))
        self.assertEqual(out['stop']['new']['a banned token taken (the bias not honoured)'], ['d#0'])
        self.assertEqual(out['stop']['base']['a banned token taken (the bias not honoured)'], [])
        self.assertEqual(out['answer_rewinds']['new']['per_answer'], {'0': 6, '1': 1})
        self.assertEqual(out['stop']['new']['more than 2 answer rewinds'], [])
        self.assertIn('ban: an answer close that ended on a value proved false', out['stop']['base'])

    def test_turn_acts_and_the_split(self):
        out = F.read_pair(self.tmp / 'base', self.tmp / 'new', self.fixture())
        t = out['new_turn_acts']
        self.assertEqual((t['answers'], t['questions'], t['window_before_last_mark']), (1, 1, ['a#0']))
        self.assertEqual([a['read'] for a in t['by_key']['a#0']], [['repeat'], ['repeat']])
        tt = out['tokens_and_time']['new']
        self.assertEqual(tt['touched_by_an_answer_act'], dict(answers=1, questions=1, continuation_tokens=50, seconds=5.0))
        self.assertEqual(tt['rest']['continuation_tokens'], 1050)
        # ends on the value proved false with no step whose ban held the written token: b and g (ban steps, none taken) and e (no ban
        # step); d's taken token is a hit. In the base, a, c and d end false too, their bans honoured
        self.assertEqual(out['false_ended_no_ban_hit']['new']['ids'], ['b#0', 'e#0', 'g#0'])
        self.assertEqual(out['false_ended_no_ban_hit']['base']['ids'], ['a#0', 'c#0', 'd#0', 'e#0', 'g#0'])
        self.assertNotIn("'cab'", json.dumps(out))
        self.assertNotIn(BOX, json.dumps(out))

    def test_a_loss_stops_only_with_an_anchor_act(self):
        # A9: b turned wrong after an answer rewind whose window started before the reply's last mark (the anchored path fired):
        # a stop; f turned wrong (length wrong) after a close whose window started at the last mark (the path the base has too): a draw
        rows = self.fixture()
        new = json.loads((self.tmp / 'new' / 'records.json').read_text())
        for x in new:
            if x['id'] == 'b':
                x['events'].append(dict(kind='answer rewind', at=30, rewind=1, anchor=20, answer_start=25, before_last_mark=True))
            if x['id'] == 'f':
                x['events'].append(dict(kind='answer close', at=30, anchor=20, answer_start=20, before_last_mark=False))
        (self.tmp / 'new' / 'records.json').write_text(json.dumps(new))
        out = F.read_pair(self.tmp / 'base', self.tmp / 'new', rows)
        s = out['stop']['new']
        self.assertEqual(s['a right answer of the base turned wrong in the new arm (rule)'], ['b#0'])
        self.assertEqual(s['a right answer of the base turned wrong in the new arm (reader, length wrong)'], ['b#0'])
        self.assertEqual(out['right_to_wrong_no_anchor_act']['rule, length wrong'], ['f#0'])
        self.assertEqual(out['right_to_wrong_as_written']['rule, length wrong']['ids'], ['b#0', 'f#0'])

    def test_unknown_is_a_stop(self):
        act = lambda **k: dict(kind='answer rewind', at=30, **k)   # noqa: E731
        B = {'a#0': dict(events=[act(before_last_mark=True)]),
             'b#0': dict(events=[act(before_last_mark=False), dict(kind='answer close', at=40, before_last_mark=False)]),
             'c#0': dict(events=[act()]),                                   # the field missing: unknown, not absent
             'd#0': dict(events=[], no_record=dict(attempt='-r3')),         # a placeholder: no events, unknown
             'f#0': dict(events=[dict(kind='answer close', at=40, before_last_mark=False)], finish='stuck'),   # stuck after a close
             'g#0': dict(events=[dict(kind='tool livelock', at=40)]),     # not an anchored read
             'h#0': dict(events=[dict(kind=CC.BAN_KIND, at=13)])}         # a ban step is not an anchor act
        stop, draw = F.turned_wrong_anchor_split(['a#0', 'b#0', 'c#0', 'd#0', 'e#0', 'f#0', 'g#0', 'h#0'], B)
        self.assertEqual(stop, ['a#0', 'c#0', 'd#0', 'e#0', 'f#0'])   # e: not in the arm's records at all
        self.assertEqual(draw, ['b#0', 'g#0', 'h#0'])

    def test_only_the_two_ban_pair_is_read(self):
        rows = self.fixture()
        with self.assertRaises(ValueError):   # the other way round is not a TWO_BANS pair
            F.read_pair(self.tmp / 'new', self.tmp / 'base', rows)
        with self.assertRaises(ValueError):   # a ban arm against another arm's folder through read_ban is refused as before
            F.read_ban(self.tmp / 'base', self.tmp / 'new', rows)


class ReadBanAdded(unittest.TestCase):
    """read_ban's added keys on a reference pair: every key it had is unchanged; the corrected score and the length-wrong counts."""
    write = TF.ReadBan.write

    def test_added_keys(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            ref = [rec('a', 'py4fal-ref', False, FALSE_REPLY), rec('b', 'py4fal-ref', True, BOX_REPLY)]
            ban = [rec('a', 'py4fal', True, BOX_REPLY, [ban_ev(13)], finish='length'), rec('b', 'py4fal', True, BOX_REPLY)]
            v = {'a#0': dict(verdict='same'), 'b#0': dict(verdict='same')}
            self.write(tmp / 'ref', ref, {'a#0': dict(verdict='different'), 'b#0': dict(verdict='same')})
            self.write(tmp / 'ban', ban, v)
            out = F.read_ban(tmp / 'ref', tmp / 'ban', [dict(id=i, question=QUESTION, box=record(), prefix_step_backs=[])
                                                         for i in 'ab'])
            self.assertEqual((out['rule']['ban_only'], out['rule']['ref_only']), (1, 0))   # as before: the rule's verdict on the text
            self.assertEqual((out['length_wrong']['rule']['ban_only'], out['length_wrong']['rule']['ref_only']), (0, 0))
            self.assertEqual((out['corrected']['ref'], out['corrected']['ban']), (1, 1))
            self.assertEqual(out['tokens_and_time']['ban']['touched_by_an_answer_act']['answers'], 0)
            self.assertEqual(out['false_ended_no_ban_hit']['ref']['ids'], ['a#0'])   # withheld nothing, ends false
            self.assertEqual(out['stop']['a right answer turned wrong (rule, length wrong)'], [])   # a was wrong in the reference
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
