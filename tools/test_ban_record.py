"""scripts/pc/ban_record.py: which recorded `code ban` events the kept text still holds (the ban replay gate's record check, LANTA
ban-replay job 6809919: bans made before an answer rewind or close, at positions the cut later removed, were compared with the text
written after the cut)."""
import unittest

from scripts.pc.ban_record import kept_bans


def ban(at, ids=1):
    return dict(kind='code ban', at=at, ids=ids)


class KeptBans(unittest.TestCase):
    def test_no_cut_every_ban_kept(self):
        self.assertEqual(kept_bans([ban(10), ban(11, 2)]), ({10: 1, 11: 2}, 0))

    def test_a_rewind_makes_the_bans_at_and_after_its_cut_stale(self):
        ev = [ban(10), ban(20), ban(30), dict(kind='answer rewind', at=20, cut_tokens=15), ban(20, 3), ban(21)]
        self.assertEqual(kept_bans(ev), ({10: 1, 20: 3, 21: 1}, 2))

    def test_an_answer_close_and_any_cut_count_as_cuts(self):
        ev = [ban(5), ban(9), dict(kind='answer close', at=9, cut_tokens=0), dict(kind='stream action', at=4, cut_tokens=2), ban(4)]
        self.assertEqual(kept_bans(ev), ({4: 1}, 2))

    def test_an_event_that_cuts_nothing_after_the_ban_leaves_it(self):
        ev = [ban(5), dict(kind='loop close', at=6), dict(kind='answer rewind', at=8, cut_tokens=3)]
        self.assertEqual(kept_bans(ev), ({5: 1}, 0))

    def test_other_kinds_and_uncounted_ids_are_not_bans(self):
        self.assertEqual(kept_bans([dict(kind='code output', at=3, ids=1), dict(kind='code ban', at=4, ids=[1])]), ({}, 0))


if __name__ == '__main__':
    unittest.main()
