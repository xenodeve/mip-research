"""PB-46 (i): the fork runner's ban trace (py4d_fork.BanTrace, MIP_BAN_TRACE=1), a per-step file kept beside the records so a stop does
not take the timings with it (the slow LANTA answer's `ban_step_ms` went with its record at exit 143).

What is checked: the trace changes nothing the ban step returns or records (the same armed flag and ids, pending ban, harness counter
and events as a rollout with the trace off, step by step); one line per channel ask, armed lines equal to `ban_step_ms`; every field a
number, a bool, None or a fixed code (never slot text, a target or a value); the slot's kind and length taken from the ban's own
`slot_of` call (no new reading); the file flushed every `every` lines or `seconds`, so a reader sees the lines before a stop; the
wrappers count nothing outside a step (another thread's slot_of)."""
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path

from scripts.pc import py4d_fork as PF
from tools.igc import code_check as CC, tir4b
from tools.test_code_check import record, row
from tools.test_igc_tir4b import IDS, TOK
from tools.test_mip_channel import PROMPT

REPLY = "\n\nThe value is shown below.\n\n[ANSWER]\nassert f('abc', 1) == '"
KEYS = {'k', 'i', 'cells', 'at', 'armed', 'ids', 'why', 'walked', 'nf', 'sk', 'sl', 'ws', 'rl', 'whole_ms', 'tir4b_ms', 'ban_ms',
        'slot_ms', 'slot_n', 'dec_ms', 'dec_n', 'cpu_ms', 'dt_ms', 'gap_ms', 't', 'ru', 'rb', 'von', 'kh', 'kms'}
HEX12 = set('0123456789abcdef')


def make(cls, tok):
    r_row = row()
    arm = tir4b.Arm(code_ban_read=True, channel=True)
    arm.code_box = {r_row['id']: record()}
    r = cls(r_row, 0, PROMPT, arm, IDS, tok, seed=1)
    r._channel_post_think_ban = True
    r.take(TOK.encode("So f('abc', 1) == 'cab'.\n") + [IDS.think_close])   # 'cab' proved false, the box 'bca'
    return r


class _Tok:
    """The stand-in tokenizer behind a thin proxy, so the trace's decode wrapper goes on this object only."""
    def __init__(self, tok):
        self._t = tok

    def __getattr__(self, name):
        return getattr(self._t, name)

    def __len__(self):
        return len(self._t)


def state(r, got):
    pend = getattr(r, '_channel_ban_pending', None) or getattr(r, '_channel_withheld', None)
    return (got[0], sorted(got[1]), json.dumps(pend, sort_keys=True, default=sorted) if pend else None,
            json.dumps(r.ban_read_unknown, sort_keys=True), json.dumps(r.events, sort_keys=True, default=str))


def lines(path):
    p = Path(path)
    return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()] if p.exists() else []


class BanTrace(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, PF.BAN_TRACE_FILE)

    def walk(self, cadence, trace):
        cls = PF.fork_rollout_class(cadence=cadence)
        tok = _Tok(TOK)
        r = make(cls, tok)
        tr = None
        if trace:
            tr = PF.BanTrace(self.path, every=4, seconds=3600)
            PF.install_ban_trace(CC, tok)
            r._ban_trace = tr
        reply = TOK.encode(REPLY) + TOK.encode("cab'\n[/ANSWER]")
        got = []
        for k in range(1, len(reply) + 1):
            req = reply[:k]
            g = r.channel_code_ban_step(req, req, base=len(r.out))
            got.append(state(r, g))
            if g[1]:
                r.channel_code_ban_taken(next(iter(g[1])))
            else:
                r._channel_ban_pending = None
        return r, got, tr

    def test_the_trace_changes_nothing(self):
        for cadence in (False, True):
            r0, off, _ = self.walk(cadence, trace=False)
            r1, on, tr = self.walk(cadence, trace=True)
            tr.close()
            self.assertEqual(off, on, cadence)
            self.assertEqual(r0.ban_step_ms is None, r1.ban_step_ms is None)
            self.assertEqual(len(r0.ban_step_ms), len(r1.ban_step_ms))
            os.remove(self.path)

    def test_one_line_per_ask_armed_lines_equal_ban_steps(self):
        r, got, tr = self.walk(False, trace=True)
        tr.close()
        L = lines(self.path)
        self.assertEqual(len(L), len(got))
        self.assertEqual(sum(x['armed'] for x in L), len(r.ban_step_ms))
        self.assertEqual([x['i'] for x in L], list(range(len(L))))
        self.assertTrue(any(x['ids'] for x in L))   # the case does ban somewhere

    def test_fields_are_counts_times_and_codes_only(self):
        r, got, tr = self.walk(False, trace=True)
        tr.close()
        # the random per-process hex fields (ru, kh) can spell 'cab' or 'abc' by chance: scan everything else
        text = json.dumps([{k: v for k, v in x.items() if k not in ('ru', 'kh')} for x in lines(self.path)])
        for bad in ('cab', 'bca', 'abc', 'ANSWER', 'assert'):
            self.assertNotIn(bad, text)
        for x in lines(self.path):
            self.assertEqual(set(x), KEYS)
            for k, v in x.items():
                if k == 'k':
                    self.assertEqual(v, f"{r.row['id']}#{r.sample}")
                elif k == 'why':
                    self.assertIn(v, PF.BAN_WHY_CODES.values())
                elif k == 'sk':
                    self.assertIn(v, (None, 'line', 'box', 'span', 'fence'))
                elif k == 'ru':   # PB-46 (p): the per-process run id, random, the same on every line of this process
                    self.assertEqual(v, PF.RUN_ID)
                elif k == 'kh':   # PB-46 (p): hashes only, 12 hex characters each
                    self.assertTrue(v is None or all(isinstance(h, str) and len(h) == 12 and set(h) <= HEX12 for h in v), v)
                elif k == 'kms':
                    self.assertTrue(v is None or all(isinstance(m, (int, float)) for m in v), v)
                else:
                    self.assertTrue(v is None or isinstance(v, (bool, int, float)), (k, v))

    def test_slot_from_the_bans_own_reading(self):
        r, got, tr = self.walk(False, trace=True)
        tr.close()
        reply = TOK.encode(REPLY) + TOK.encode("cab'\n[/ANSWER]")
        for k, x in enumerate(lines(self.path), 1):
            if not x['armed'] or x['why'] in ('no_false', 'unordered'):
                continue
            slot = CC.slot_of(TOK.decode(reply[:k]))
            if slot is None:
                self.assertIsNone(x['sk'])
                continue
            self.assertEqual((x['sk'], x['sl']), (slot[0], len(slot[1])))
            self.assertEqual(x['ws'], len(slot[1]) - len(slot[1].rstrip()))
            self.assertEqual(x['rl'], k)
            self.assertGreaterEqual(x['slot_n'], 1)
            self.assertGreaterEqual(x['whole_ms'], x['tir4b_ms'])
            self.assertGreaterEqual(x['tir4b_ms'], x['ban_ms'])

    def test_flushed_every_n_lines_before_close(self):
        tr = PF.BanTrace(self.path, every=3, seconds=3600)
        for i in range(7):
            tr.write(dict(i=i))
            self.assertEqual(len(lines(self.path)), (i + 1) // 3 * 3)
        tr.close()
        self.assertEqual(len(lines(self.path)), 7)

    def test_flushed_after_seconds(self):
        now = [0.0]
        tr = PF.BanTrace(self.path, every=1000, seconds=2.0, clock=lambda: now[0])
        tr.write(dict(i=0))
        self.assertEqual(lines(self.path), [])
        now[0] = 2.5
        tr.write(dict(i=1))
        self.assertEqual(len(lines(self.path)), 2)

    def test_no_count_outside_a_step(self):
        tok = _Tok(TOK)
        PF.install_ban_trace(CC, tok)
        PF.install_ban_trace(CC, tok)   # idempotent: one wrapper, not two
        self.assertFalse(getattr(getattr(CC.slot_of, '__wrapped__', None), '__wrapped__', None))
        seen = []
        t = threading.Thread(target=lambda: seen.append(CC.slot_of("x == '1")))
        t.start()
        t.join()
        self.assertEqual(seen, [('line', " '1")])
        self.assertIsNone(PF._trace_acc())

    def test_env_flag(self):
        self.assertFalse(PF.ban_trace_on({}))
        self.assertFalse(PF.ban_trace_on({'MIP_BAN_TRACE': '0'}))
        self.assertTrue(PF.ban_trace_on({'MIP_BAN_TRACE': '1'}))


VALUES = ["cab", "cabd", "cabde", "ca", "cabdef", "c", "cb", "cabdefg"]   # each proved false against the box 'bca'


def rounds(n):
    """A reply that states one more value each round and writes the same answer line again (its slot texts recur), then `</think>`
    (each `</think>` rebuilds the ban: tools/test_ban_cache_carry.py's shape of the slow answer, PB-46 (l))."""
    out = []
    for c in range(n):
        out += TOK.encode(f"So f('abc', 1) == '{VALUES[c % len(VALUES)]}'.\n[ANSWER]\nassert f('abc', 1) == 'cabdefgx'\n")
        out.append(IDS.think_close)
    return out


class BanKeys(unittest.TestCase):
    """PB-46 (p): each walked line carries, per value walked (one BanCache lookup on a tree with the cache), a 12-hex sha1 of the key
    BanCache would use, the rebuild index and the count; so a trace from the frozen tree 5317b1b (no cache) tells the hit share the cache
    would get. Checked against a tree with the cache: the hashes are those of the keys BanCache.get receives, line by line, and the
    share the reader computes is the share of hits the cache had."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        PF.install_ban_trace(CC, _Tok(TOK))   # the wrappers first: a test's own wrapper of BanCache.get then goes around the traced one

    def run_rounds(self, carry, n=5, name='t.jsonl'):
        cls = PF.fork_rollout_class(cadence=False)
        tok = _Tok(TOK)
        r_row = row()
        arm = tir4b.Arm(code_ban_read=True, channel=True)
        arm.code_box = {r_row['id']: record()}
        r = cls(r_row, 0, PROMPT, arm, IDS, tok, seed=1)
        r._channel_post_think_ban = True
        if not carry:
            r.code_ban_carry = False
        r.take(TOK.encode("So f('abc', 1) == 'cab'.\n") + [IDS.think_close])
        path = os.path.join(self.dir, name)
        tr = PF.BanTrace(path, every=1000, seconds=3600)
        PF.install_ban_trace(CC, tok)
        r._ban_trace = tr
        reply = rounds(n)
        got = []
        for k in range(1, len(reply) + 1):
            req = reply[:k]
            g = r.channel_code_ban_step(req, req, base=len(r.out))
            got.append((g[0], sorted(g[1])))
            r._channel_ban_pending = None
        tr.close()
        return r, got, lines(path)

    def test_the_hashes_are_the_keys_bancache_gets(self):
        seen = []
        orig = CC.BanCache.get

        def recording(cache, key):
            seen.append(key)
            return orig(cache, key)
        recording._ban_trace = True   # it calls the traced get: install_ban_trace must not wrap it again
        CC.BanCache.get = recording
        self.addCleanup(setattr, CC.BanCache, 'get', orig)
        r1, got1, L1 = self.run_rounds(True, name='carry.jsonl')
        keys = list(seen)
        del seen[:]
        r0, got0, L0 = self.run_rounds(False, name='nocarry.jsonl')
        self.assertEqual(seen, [])   # no cache: no lookup, the hashes come from the walk's own calls
        self.assertEqual(got0, got1)
        h1 = [h for x in L1 for h in (x['kh'] or ())]
        h0 = [h for x in L0 for h in (x['kh'] or ())]
        self.assertEqual(h1, [PF.key_hash(k) for k in keys])   # the exact key BanCache.get received, in order
        self.assertEqual(h0, h1)   # the frozen tree's path (no cache) gives the same hashes, line by line
        self.assertEqual([x['kh'] for x in L0], [x['kh'] for x in L1])
        self.assertGreater(len(h0), 20)
        for x in L0:
            self.assertEqual(x['von'], len(x['kh'] or ()) if x['von'] is not None else 0)
            self.assertEqual(len(x['kms'] or ()), len(x['kh'] or ()))
            if x['walked'] is True:
                self.assertTrue(x['kh'])
            if x['kh']:
                self.assertIsNotNone(x['rb'])

    def test_hash_equality_pattern_inside_one_process(self):
        # the salted hash keeps equality inside a process: the same key the same hash, another key (value or box value) another
        k1 = (1, 'line', 'text', 900, ('str', "'cab'"), ('str', "'bca'"))
        k2 = (1, 'line', 'text', 900, ('str', "'cba'"), ('str', "'bca'"))
        self.assertEqual(PF.key_hash(k1), PF.key_hash(tuple(k1)))
        self.assertNotEqual(PF.key_hash(k1), PF.key_hash(k2))
        h = PF.key_hash(k1)
        self.assertTrue(len(h) == 12 and set(h) <= HEX12)

    def test_another_salt_or_process_gives_another_hash(self):
        # a plain sha1 of the key is searchable: the hash must not be it, and a second salt must give another hash for the same key
        import hashlib
        import subprocess
        import sys
        k = (1, 'line', 'text', 900, ('str', "'cab'"), ('str', "'bca'"))
        plain = hashlib.sha1(repr(k).encode('utf-8')).hexdigest()[:12]
        self.assertNotEqual(PF.key_hash(k), plain)
        a, b = os.urandom(16), os.urandom(16)
        self.assertNotEqual(PF.key_hash(k, salt=a), PF.key_hash(k, salt=b))
        self.assertEqual(PF.key_hash(k, salt=a), PF.key_hash(k, salt=a))
        # two real processes: another hash for the same key, another run id; and the salt is written nowhere by the module
        code = ("import sys; sys.path.insert(0, %r); from scripts.pc import py4d_fork as F; "
                "k = (1, 'line', 'text', 900, ('str', \"'cab'\"), ('str', \"'bca'\")); print(F.key_hash(k), F.RUN_ID)"
                % str(Path(PF.__file__).resolve().parents[2]))
        outs = [subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, check=True).stdout.split() for _ in range(2)]
        self.assertNotEqual(outs[0][0], outs[1][0])
        self.assertNotEqual(outs[0][1], outs[1][1])
        self.assertNotIn(plain, (outs[0][0], outs[1][0]))
        self.assertNotEqual(PF.RUN_ID, outs[0][1])

    def test_rebuild_index_counts_the_bans_of_the_answer(self):
        r, got, L = self.run_rounds(False, n=5)
        rbs = [x['rb'] for x in L if x['rb'] is not None]
        self.assertEqual(rbs, sorted(rbs))   # never goes back
        self.assertEqual(rbs[0], 0)
        self.assertGreaterEqual(rbs[-1], 4)   # a rebuild at each of the reply's `</think>`
        self.assertEqual(set(rbs), set(range(rbs[-1] + 1)))

    def test_the_reader_predicts_the_hits_the_cache_had(self):
        from scripts.pc import ban_cache_hits as H
        hits = [0, 0]
        orig = CC.BanCache.get

        def counted(cache, key):
            g = orig(cache, key)
            hits[0] += 1
            hits[1] += g is not None
            return g
        counted._ban_trace = True
        CC.BanCache.get = counted
        self.addCleanup(setattr, CC.BanCache, 'get', orig)
        self.run_rounds(True, n=6, name='carry.jsonl')
        CC.BanCache.get = orig
        _, _, L0 = self.run_rounds(False, n=6, name='nocarry.jsonl')
        res = H.read_answers(L0)
        a = res[f"{row()['id']}#0"]
        self.assertEqual(a['lookups'], hits[0])
        self.assertEqual(a['hits_any'], hits[1])   # what BanCache had, from the frozen-style trace alone
        self.assertGreater(a['hits_earlier_rebuild'], 0)

    def test_hashing_off_writes_none(self):
        PF.BAN_TRACE_KEYS = False
        self.addCleanup(setattr, PF, 'BAN_TRACE_KEYS', True)
        _, _, L = self.run_rounds(False, n=2)
        self.assertTrue(all(x['kh'] is None and x['kms'] is None for x in L))


class Inflight(unittest.TestCase):
    """PB-46 (p): on SIGTERM the runner flushes the trace and writes the token ids of every answer that began and did not finish
    (<arm>/inflight-ids.jsonl): ids only, the request in flight included (the ids the service has seen past `out`)."""

    def test_dump_ids_of_unfinished_answers_with_the_request(self):
        d = tempfile.mkdtemp()
        tr = PF.BanTrace(os.path.join(d, PF.BAN_TRACE_FILE), every=1000, seconds=3600)
        tr.write(dict(i=0))
        cls = PF.fork_rollout_class(cadence=False)
        a, b, c = (make(cls, _Tok(TOK)) for _ in range(3))
        for x, s in ((a, 0), (b, 1), (c, 2)):
            x.sample = s
        a._begun = b._begun = True
        b.finish = 'stop'
        n_out = len(a.out)
        req = [5, 7, 9]
        a._trace_req = (n_out, req, 2)   # the service had seen 2 ids of this request
        n = PF.dump_inflight(d, [a, b, c], tr)
        self.assertEqual(n, 1)
        self.assertEqual(len(lines(tr.path)), 1)   # flushed
        L = lines(os.path.join(d, PF.INFLIGHT_IDS_FILE))
        self.assertEqual(len(L), 1)
        x = L[0]
        self.assertEqual((x['id'], x['sample']), (a.row['id'], 0))
        self.assertEqual(x['out_ids'], list(a.out) + [5, 7])
        self.assertEqual((x['taken'], x['in_request']), (n_out, 2))
        self.assertTrue(all(isinstance(t, int) for t in x['out_ids'] + x['prompt_ids']))
        self.assertNotIn('text', x)
        self.assertNotEqual(PF.INFLIGHT_IDS_FILE, 'inflight.jsonl')

    def test_a_request_seen_before_a_take_is_not_added(self):
        d = tempfile.mkdtemp()
        cls = PF.fork_rollout_class(cadence=False)
        a = make(cls, _Tok(TOK))
        a._begun = True
        a._trace_req = (len(a.out) - 1, [5], 1)   # stale: out moved on since
        PF.dump_inflight(d, [a], None)
        x = lines(os.path.join(d, PF.INFLIGHT_IDS_FILE))[0]
        self.assertEqual((x['out_ids'], x['in_request']), (list(a.out), 0))

    def test_term_handler_dumps_then_dies_by_term(self):
        d = tempfile.mkdtemp()
        tr = PF.BanTrace(os.path.join(d, PF.BAN_TRACE_FILE), every=1000, seconds=3600)
        tr.write(dict(i=0))
        killed, set_to = [], []
        h = PF.term_dump_handler(d, [], tr, kill=lambda pid, sig: killed.append(sig),
                                 set_signal=lambda sig, how: set_to.append((sig, how)))
        h(15, None)
        import signal as S
        self.assertEqual(len(lines(tr.path)), 1)
        self.assertTrue(os.path.exists(os.path.join(d, PF.INFLIGHT_IDS_FILE)))
        self.assertEqual(killed, [S.SIGTERM])
        self.assertEqual(set_to[-1], (S.SIGTERM, S.SIG_DFL))   # the default again: the re-sent TERM ends it with 143, as before
        self.assertIn((S.SIGTERM, S.SIG_IGN), set_to)   # a second TERM during the dump does not cut it


class Watch(unittest.TestCase):
    """scripts/lanta/ban_trace_watch.py: the stop rule of the LANTA reproduction job, on synthetic traces."""
    def test_slow_held_stops_normal_does_not(self):
        from scripts.lanta import ban_trace_watch as W
        normal = [(i * 0.025, 25.0) for i in range(5000)]
        slow = [(i * 0.2, 200.0) for i in range(int(W.HOLD_S / 0.2) + W.WINDOW + 10)]
        short = slow[:W.WINDOW + 100]
        self.assertFalse(W.verdict({('a/x', 'n#0'): normal})[0])
        self.assertFalse(W.verdict({('a/x', 's#0'): short})[0])
        self.assertTrue(W.verdict({('a/x', 'n#0'): normal, ('a/x', 's#0'): slow})[0])
        back = slow + [(slow[-1][0] + i * 0.025, 25.0) for i in range(1, W.WINDOW + 1)]   # slow, then normal again: not slow now
        self.assertIsNone(W.slow_since(back))

    def test_a_bimodal_stall_stops(self):
        """PB-46 (i), job 6810794: the slow answer's steps were 24 ms when the ban took no candidate walk and 65-640 ms when it did
        (31.5 % of one answer's asks, 10.8 % of the other's; 65 % of each one's asks under 50 ms), so the median stayed at about 24 ms while the token time was 200 ms. The mean sees it."""
        from scripts.lanta import ban_trace_watch as W
        n = int(W.HOLD_S / 0.2) + W.WINDOW + 10
        bimodal = [(i * 0.2, 600.0 if i % 25 < 7 else 24.0) for i in range(n)]
        self.assertLess(sorted(dt for _, dt in bimodal)[len(bimodal) // 2], 30.0)
        self.assertTrue(W.verdict({('a/x', 's#0'): bimodal})[0])

    def test_cold_walks_in_a_normal_answer_do_not_stop(self):
        """A normal answer's first candidate walk after each rebuild (365-579 ms, one at 849, PB-46 (i)): a few per request, never slow."""
        from scripts.lanta import ban_trace_watch as W
        normal = [(i * 0.025, 849.0 if i % 1024 in (5, 6, 7, 300, 301, 600, 601, 900, 901, 1000, 1001) else 25.0) for i in range(60000)]
        self.assertFalse(W.verdict({('a/x', 'n#0'): normal})[0])

    def test_lanta_6810794_fires_and_its_reference_does_not(self):
        """The copied-back trace of LANTA job 6810794 (smoke2b-tr2-r04): the banned arm must stop, its reference must not (counts only)."""
        from scripts.lanta import ban_trace_watch as W
        base = Path('C:/Users/xenod/mip-work/modules-cpu/py4f/lanta-back/smoke2b-tr2-r04/py4f-smoke2b-tr2-r04/fork-bank-room')
        arm, ref = base / 'py4fal' / 'ban-trace.jsonl', base / 'py4fal-ref' / 'ban-trace.jsonl'
        if not (arm.exists() and ref.exists()):
            self.skipTest('the LANTA copy is not on this machine')
        stop, rows = W.verdict(W.read_lines([str(arm)]))
        self.assertTrue(stop)
        self.assertEqual({r['key'] for r in rows if r['held_s'] >= W.HOLD_S}, {'py2gen-58#2', 'py2gen-58#3'})
        self.assertFalse(W.verdict(W.read_lines([str(ref)]))[0])

    def test_reads_a_torn_last_line(self):
        from scripts.lanta import ban_trace_watch as W
        d = tempfile.mkdtemp()
        p = os.path.join(d, 'ban-trace.jsonl')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(json.dumps(dict(k='a#0', t=1.0, dt_ms=None)) + '\n' + json.dumps(dict(k='a#0', t=2.0, dt_ms=30.0)) + '\n{"k": "a#')
        self.assertEqual(dict(W.read_lines([p])), {(p, 'a#0'): [(2.0, 30.0)]})


if __name__ == '__main__':
    unittest.main()
