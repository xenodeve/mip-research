"""scripts/pc/f1211_a5_leftovers.py: the right sets derived from read-ban's blocks, the rule / reader differ, the per-cell tally (a
`length` answer is wrong whatever its rule) and the token split by class. Synthetic data only."""
import unittest

from scripts.pc import f1211_a5_leftovers as L

KEYS = ['q-1#0', 'q-1#1', 'q-2#0', 'q-2#1']
WF = ('length', 'loop uncaught')


class Derive(unittest.TestCase):
    def test_none_right_in_both(self):
        b = dict(ref=1, ban=2, ref_only_ids=['q-1#0'], ban_only_ids=['q-2#0', 'q-2#1'])
        self.assertEqual(L.derive_right_sets(b, KEYS), dict(ref={'q-1#0'}, ban={'q-2#0', 'q-2#1'}))

    def test_one_arm_right_everywhere(self):
        b = dict(ref=3, ban=4, ref_only_ids=[], ban_only_ids=['q-1#1'])
        self.assertEqual(L.derive_right_sets(b, KEYS), dict(ref=set(KEYS) - {'q-1#1'}, ban=set(KEYS)))

    def test_not_determined(self):
        b = dict(ref=2, ban=2, ref_only_ids=['q-1#0'], ban_only_ids=['q-2#0'])
        self.assertIsNone(L.derive_right_sets(b, KEYS))

    def test_inconsistent(self):
        with self.assertRaises(ValueError):
            L.derive_right_sets(dict(ref=2, ban=1, ref_only_ids=[], ban_only_ids=[]), KEYS)

    def test_differ(self):
        rule = dict(ref=set(), ban={'q-1#0', 'q-2#0'})
        reader = dict(ref=set(), ban={'q-2#0', 'q-2#1'})
        d = L.differ(rule, reader)
        self.assertEqual(d['ban'], dict(rule_right_reader_wrong=['q-1#0'], rule_wrong_reader_right=['q-2#1']))
        self.assertIsNone(L.differ(rule, None))


class Tally(unittest.TestCase):
    def test_length_is_wrong_and_no_record_counted(self):
        recs = {'q-1#0': dict(right=True, finish='stop'), 'q-1#1': dict(right=True, finish='length'),
                'q-2#0': dict(right=False, finish='stop')}
        t = L.tally(KEYS, recs, WF, reader_right={'q-1#0', 'q-1#1'})
        self.assertEqual((t['right'], t['wrong'], t['length'], t['no_record']), (1, 1, 1, 1))
        self.assertEqual(t['reader_right'], 1)
        self.assertEqual(t['length_ids'], ['q-1#1'])
        self.assertEqual(t['no_record_ids'], ['q-2#1'])
        self.assertEqual(t['questions'], 2)


class Tokens(unittest.TestCase):
    def test_split(self):
        ref = {k: dict(continuation_tokens=10, finish='stop', steps=0, part='identical first reply') for k in KEYS}
        ban = {'q-1#0': dict(continuation_tokens=100, finish='stop', steps=2, part='parted at a step that carried the ban'),
               'q-1#1': dict(continuation_tokens=50, finish='stop', steps=1, part='parted before the first ban (path noise)'),
               'q-2#0': dict(continuation_tokens=12, finish='stop', steps=0, part='parted before the first ban (path noise)'),
               'q-2#1': dict(continuation_tokens=1000, finish='length', steps=9, part='identical first reply')}
        s = L.token_split(KEYS, ref, ban, WF, lambda r: [0] * r['steps'], lambda a, b: (b['part'], True))
        self.assertEqual(s['total'], dict(ban=1162, ref=40))
        self.assertEqual(s['runaways']['ids'], ['q-2#1'])
        self.assertEqual(s['runaways']['ban_steps'], {'q-2#1': 9})
        self.assertEqual(s['by_class']['ban step, parted at a ban (act)'], dict(answers=1, questions=1, ban=100, ref=10))
        self.assertEqual(s['by_class']['ban step, parted without a ban there (path noise)']['ban'], 50)
        self.assertEqual(s['by_class']['no ban step, no act (path noise)'], dict(answers=1, questions=1, ban=12, ref=10))
        ban['q-2#0']['events'] = [dict(kind='answer rewind')]
        s2 = L.token_split(KEYS, ref, ban, WF, lambda r: [0] * r['steps'], lambda a, b: (b['part'], True))
        self.assertEqual(s2['answer_act_ids'], ['q-2#0'])
        self.assertNotIn('no ban step, no act (path noise)', s2['by_class'])
        self.assertEqual(s['with_ban_step'], dict(answers=2, questions=1, ban=150, ref=20))
        self.assertEqual(set(s['per_question']), {'q-1', 'q-2'})


if __name__ == '__main__':
    unittest.main()
