"""PB-46 (i), LANTA job 6810794: a slow answer after `</think>` wrote `</think>` again every ~270 tokens; each time the ban was rebuilt
(tir4b._code_ban_build, a new key) with one more value proved false, and a new CodeBanRead started with nothing walked, so every step
whose slot was 'on' walked the vocabulary's trie once per value 'on' (about 12 ms a value; 400-640 ms a step at 35-52 values), while
the slot texts of each round recurred (lengths 0..N, then 0..N+1).

The fix: a cache of each value's banned ids at one slot (kind, slot text, recursion headroom, the value, the box value), kept by the
Rollout across the rebuilds of one answer (code_check.BanCache), so a rebuilt ban walks only for a value or a slot text it has not
seen. What is checked: the ban with the cache carried equals the ban without it (the code as it was) and CodeBanRead._ban_reference
(the walk before PB-40, the oracle) at every step of replies that rebuild with a growing set of values and recurring slot texts; a
cached contribution is never served for another value, another box value, another kind or another headroom; the cache is bounded;
the walks drop. Nothing here prints a value."""
import unittest

from scripts.pc import py4d_fork as PF
from tools.igc import code_check as CC, tir4b
from tools.test_code_check import record, row
from tools.test_igc_tir4b import IDS, TOK
from tools.test_mip_channel import PROMPT

VALUES = ["cab", "cabd", "cabde", "ca", "cabdef", "c", "cb", "cabdefg"]   # each proved false against the box 'bca'


def make(carry):
    r_row = row()
    arm = tir4b.Arm(code_ban_read=True, channel=True)
    arm.code_box = {r_row['id']: record()}
    cls = PF.fork_rollout_class(cadence=False)
    r = cls(r_row, 0, PROMPT, arm, IDS, TOK, seed=1)
    r._channel_post_think_ban = True
    if not carry:
        r.code_ban_carry = False
    r.take(TOK.encode("So f('abc', 1) == 'cab'.\n") + [IDS.think_close])
    return r


def rounds(n):
    """A reply that states one more value each round and writes the same answer line again (its slot texts recur), then `</think>`."""
    out = []
    for c in range(n):
        out += TOK.encode(f"So f('abc', 1) == '{VALUES[c % len(VALUES)]}'.\n[ANSWER]\nassert f('abc', 1) == 'cabdefgx'\n")
        out.append(IDS.think_close)
    return out


def drive(r, reply, counts=None):
    got, bans = [], []
    for k in range(1, len(reply) + 1):
        req = reply[:k]
        g = r.channel_code_ban_step(req, req, base=len(r.out))
        pend = getattr(r, '_channel_ban_pending', None)
        got.append((g[0], sorted(g[1]), repr(pend)))
        cb = getattr(r, '_code_ban', None)
        bans.append(None if cb is None else (len(cb.false_v), id(cb)))
        r._channel_ban_pending = None
    return got, bans


class Carry(unittest.TestCase):
    def setUp(self):
        self.calls = 0
        orig = CC.CodeBanRead._cands

        def counted(cb, *a, **kw):
            self.calls += 1
            return orig(cb, *a, **kw)
        CC.CodeBanRead._cands = counted
        self.addCleanup(setattr, CC.CodeBanRead, '_cands', orig)

    def test_the_same_ban_at_every_step_and_fewer_walks(self):
        reply = rounds(8)
        self.calls = 0
        off, bans_off = drive(make(carry=False), reply)
        walks_off = self.calls
        self.calls = 0
        on, bans_on = drive(make(carry=True), reply)
        walks_on = self.calls
        self.assertEqual(off, on)
        self.assertEqual([b and b[0] for b in bans_off], [b and b[0] for b in bans_on])
        self.assertGreater(len({b[1] for b in bans_on if b}), 4)      # rebuilt more than four times
        self.assertGreater(max(b[0] for b in bans_on if b), 4)        # with a growing set of values
        self.assertTrue(any(g[1] for g in on))                        # and bans among the steps
        self.assertLess(walks_on, walks_off / 2, (walks_on, walks_off))

    def test_against_the_reference_walk_at_every_step(self):
        r = make(carry=True)
        reply = rounds(6)
        for k in range(1, len(reply) + 1):
            req = reply[:k]
            g = r.channel_code_ban_step(req, req, base=len(r.out))
            r._channel_ban_pending = None
            cb = getattr(r, '_code_ban', None)
            if cb is None or not g[0]:
                continue
            mark = max((j for j in range(len(req)) if req[j] == IDS.think_close), default=None)
            text = TOK.decode(req[mark + 1:] if mark is not None else req)
            ids, _targets, _why = cb._ban_reference(text)
            self.assertEqual(set(g[1]), ids, k)

    def test_the_key_keeps_value_box_kind_and_headroom_apart(self):
        rec = record()
        pieces = TOK_PIECES()
        a = CC.CodeBanRead(rec, [('x', 'cab')], pieces)
        b = CC.CodeBanRead(rec, [('x', 'cabd')], pieces)
        cache = CC.BanCache()
        a.ban_cache = b.ban_cache = cache
        for s in ("assert f('abc', 1) == 'c", "assert f('abc', 1) == 'ca", "assert f('abc', 1) == 'cab"):
            self.assertEqual(a.ban(s)[0], a._ban_reference(s)[0])
            self.assertEqual(b.ban(s)[0], b._ban_reference(s)[0])
        other = record(value="'cabd'")   # another box value: 'cabd' is the box there, so the cache may not serve it
        c = CC.CodeBanRead(other, [('x', 'cab')], pieces)
        c.ban_cache = cache
        for s in ("assert f('abc', 1) == 'c", "assert f('abc', 1) == 'cab"):
            self.assertEqual(c.ban(s)[0], c._ban_reference(s)[0])
        keys = list(cache.d)
        self.assertTrue(all(len(k) == 6 for k in keys))
        self.assertEqual(len({k[4] for k in keys}), 2)   # two values
        self.assertEqual(len({k[5] for k in keys}), 2)   # two box values
        self.assertEqual({k[0] for k in keys}, {id(pieces)})

    def test_bounded(self):
        cache = CC.BanCache(cap=10)
        cache.put((0, 'line', 'abcdef', 1, 'v', 'b'), frozenset({1, 2}), 8)
        self.assertEqual(len(cache.d), 1)
        cache.put((0, 'line', 'abcdefg', 1, 'v', 'b'), frozenset({1, 2}), 9)
        self.assertEqual(len(cache.d), 1)
        self.assertLessEqual(cache.chars, 10)


class CarryOverThePB40Corpus(unittest.TestCase):
    """The PB-40 generator's cases (ints, floats, strings, None and bools, tuples, lists, nested; values proved false that are mutations of
    the box value or unrelated), in groups that share one vocabulary and ONE BanCache across every case of the group, so contributions of
    other boxes, other values and other types sit in the cache beside each lookup; each case rebuilt with its values one more at a time
    (as a reply that writes `</think>` again), every character prefix of its replies against `_ban_reference`. The cache must serve hits."""

    def test_shared_cache_equals_the_oracle(self):
        import random
        from tools import test_pb40_ban_speed as PB
        rng = random.Random(4060)
        hits = calls = 0
        orig_get = CC.BanCache.get

        def get(cache, key):
            nonlocal hits, calls
            calls += 1
            got = orig_get(cache, key)
            hits += got is not None
            return got
        CC.BanCache.get = get
        self.addCleanup(setattr, CC.BanCache, 'get', orig_get)
        types = set()
        for _group in range(6):
            cases = [PB.gen_case(rng) for _ in range(5)]
            pieces = PB.synth_pieces([t for _b, _f, texts in cases for t in texts], rng)
            cache = CC.BanCache()
            for box, falses, texts in cases:
                types |= {type(box).__name__} | {type(f).__name__ for f in falses}
                for r in range(1, len(falses) + 1):
                    cb = PB.ban_read(box, falses[:r], pieces)
                    cb.ban_cache = cache
                    for text in texts:
                        for k in range(min(len(text), 120) + 1):
                            a, b = cb.ban(text[:k]), cb._ban_reference(text[:k])
                            self.assertEqual((a[0], a[1], a[2]), (b[0], b[1], b[2]), repr(text[:k][-80:]))
        self.assertGreater(hits, 0)
        self.assertGreater(len(types), 3, types)


def TOK_PIECES():
    from tools.igc.token_trie import vocab_pieces
    return vocab_pieces(TOK)


if __name__ == '__main__':
    unittest.main()
