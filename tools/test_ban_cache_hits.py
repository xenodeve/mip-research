"""PB-46 (p): scripts/pc/ban_cache_hits.py on synthetic traces (hashes made here, no text, no value). The reader's real-trace check (its
hit count equal to the hits BanCache had on the same reply) is tools/test_ban_trace.py BanKeys."""
import json
import os
import tempfile
import unittest

from scripts.pc import ban_cache_hits as H


def line(k, i, rb, kh, kms=None, walked=True, ban_ms=None, sl=10, ids=3, ru=None):
    return dict(k=k, i=i, ru=ru, rb=rb, von=len(kh), kh=kh or None, kms=kms if kms is not None else ([12.0] * len(kh) or None),
                walked=walked if kh else False, ban_ms=ban_ms if ban_ms is not None else 12.0 * len(kh), sl=sl, ids=ids)


class Reader(unittest.TestCase):
    def test_rounds_that_recur_hit_from_the_second_rebuild(self):
        # rebuild r has values 0..r, slot texts a, b: each value's key is (value, slot); round r+1 repeats round r's keys plus one value
        L, i = [], 0
        for r in range(4):
            for s in 'ab':
                L.append(line('q#0', i, r, [f'{v}{s}'.ljust(12, '0') for v in range(r + 1)]))
                i += 1
        a = H.read_answers(L)['q#0']
        self.assertEqual(a['lookups'], 2 * (1 + 2 + 3 + 4))
        self.assertEqual(a['hits_earlier_rebuild'], 2 * (0 + 1 + 2 + 3))
        self.assertEqual(a['hits_same_rebuild'], 0)
        self.assertEqual([p['hits_earlier_rebuild'] for p in a['per_rebuild']], [0, 2, 4, 6])
        self.assertEqual([p['lookups'] for p in a['per_rebuild']], [2, 4, 6, 8])
        self.assertAlmostEqual(a['saved_ms'], 12.0 * 12)
        self.assertEqual(a['walked_ban_ms'], 12.0 * 20)
        self.assertFalse(a['cap_may_clear'])

    def test_texts_that_do_not_recur_never_hit(self):
        L = [line('q#0', i, i // 3, [f'{i:012x}']) for i in range(12)]
        a = H.read_answers(L)['q#0']
        self.assertEqual((a['hits_any'], a['share_any']), (0, 0.0))
        self.assertEqual(a['saved_ms'], 0.0)

    def test_same_rebuild_repeats_are_apart_and_answers_apart(self):
        L = [line('q#0', 0, 0, ['a' * 12]), line('q#0', 1, 0, ['a' * 12]), line('q#1', 0, 0, ['a' * 12])]
        res = H.read_answers(L)
        self.assertEqual((res['q#0']['hits_same_rebuild'], res['q#0']['hits_earlier_rebuild']), (1, 0))
        self.assertEqual(res['q#1']['hits_any'], 0)   # another answer's cache is its own

    def test_hits_are_counted_inside_one_process_only(self):
        # PB-46 (p): the hashes are salted per process, so one answer's lines written by two processes (an append to an earlier run's
        # folder) never match each other, even for the same hash string; each process is its own entry, the lines of one process
        # still hit as before
        L = [line('q#0', 0, 0, ['a' * 12], ru='r1'), line('q#0', 1, 1, ['a' * 12], ru='r1'),
             line('q#0', 2, 0, ['a' * 12], ru='r2'), line('q#0', 3, 1, ['b' * 12], ru='r2')]
        res = H.read_answers(L)
        self.assertEqual(sorted(res), ['q#0@r1', 'q#0@r2'])
        self.assertEqual((res['q#0@r1']['lookups'], res['q#0@r1']['hits_earlier_rebuild']), (2, 1))
        self.assertEqual((res['q#0@r2']['lookups'], res['q#0@r2']['hits_any']), (2, 0))
        # one process for the answer: keyed by the answer alone, as before
        one = H.read_answers([line('q#0', 0, 0, ['a' * 12], ru='r1'), line('q#0', 1, 1, ['a' * 12], ru='r1')])
        self.assertEqual(sorted(one), ['q#0'])
        self.assertEqual(one['q#0']['hits_earlier_rebuild'], 1)

    def test_order_by_ask_index(self):
        L = [line('q#0', 1, 1, ['a' * 12]), line('q#0', 0, 0, ['a' * 12])]
        self.assertEqual(H.read_answers(L)['q#0']['hits_earlier_rebuild'], 1)

    def test_old_trace_is_unmeasured_not_zero(self):
        L = [dict(k='q#0', i=0, walked=True, ban_ms=30.0, sl=5, ids=0)]
        a = H.read_answers(L)['q#0']
        self.assertIn('unmeasured', a)
        self.assertNotIn('share_any', a)

    def test_cap_bound(self):
        L = [line('q#0', i, 0, [f'{i:012x}'], sl=H.BAN_MEMO_CHARS // 3) for i in range(4)]
        self.assertTrue(H.read_answers(L)['q#0']['cap_may_clear'])

    def test_cli_prints_counts_only(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, 'ban-trace.jsonl')
        with open(p, 'w', encoding='utf-8') as f:
            for x in [line('q#0', 0, 0, ['a' * 12]), line('q#0', 1, 1, ['a' * 12])]:
                f.write(json.dumps(x) + '\n')
            f.write('{"k": "q#')   # torn
        out = os.path.join(d, 'o.json')
        self.assertEqual(H.main([p, '--out', out]), 0)
        with open(out, encoding='utf-8') as f:
            r = json.load(f)[p]['q#0']
        self.assertEqual(r['share_earlier_rebuild'], 0.5)


if __name__ == '__main__':
    unittest.main()
