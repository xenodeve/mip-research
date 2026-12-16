"""Rule d as corrected (read rules addendum A5, 2026-12-12): DEAD is set by scripts/pc/py4f_dead.py from the server log's strings and
the records' wall times, never by hand; the runaway (a `length` / `loop uncaught` finish, or the answer that filled the pool) is sticky,
fixed wrong in every attempt and never rerun; the other answers in flight at a dead line are hit and rerun alone; the read over the
attempts (py4d_fork.load_chain, read-ban / read-pair --attempts) keeps the first attempt's record unless a later one replaced a hit
answer; of a last dead attempt's hit answers, one with no record is scored `length` in its arm and stays in the pairs (advisor
2026-12-15, read rules A7 no_record_2026_12_15) and one with a record is reported unmeasured. Also stage A's runaway stop (py4d_fork.RUNAWAY_TOKENS since the
last act, finish `loop uncaught`) and py4f_cut.py read's classing of a `length` / `loop uncaught` finish. Synthetic folders and the
toy tokenizer only: no stored record, no engine, no GPU."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.pc import py4d_fork as F
from scripts.pc import py4f_cut as CUT
from scripts.pc import py4f_dead as D
from tools.igc import tir4b
from tools.test_code_check import QUESTION, record
from tools.test_py4f_cut import cut_row
from tools.test_py4f_read_pair import BOX_REPLY, FALSE_REPLY, ban_ev, rec
from tools.test_igc_tir4b import IDS, TOK
from tools.test_turn_anchor import ACTS
from tools import test_py4d_fork as TF

POOL = 1000
T0 = 1_000_000.0   # server-wall


def log_line(t, text):
    m, s = divmod(t, 60)
    return f'{int(m)}.{int(s):02d}.{int(round((s - int(s)) * 1000)):03d}.000 {text}'


def server_log(events):
    """A llama-server log: the pool line, then (t, text) events in order."""
    out = [log_line(0.1, f"I srv    load_model: initializing, n_slots = 7, n_ctx_slot = {POOL}, kv_unified = 'true'")]
    out += [log_line(t, x) for t, x in events]
    return '\n'.join(out) + '\n'


def launch(slot, task):
    return f'I slot launch_slot_: id  {slot} | task {task} | processing task, is_child = 0'


def release(slot, task, n, trunc=0):
    return f'I slot      release: id  {slot} | task {task} | stop processing: n_tokens = {n}, truncated = {trunc}'


RETRY = 'W decode: failed to find a memory slot for batch of size 1'
SHIFT = 'W slot context shift: id  1 | task 9 | n_keep = 0, n_discard = 10'


def drec(i, sample, finish='stop', total=100, start=None, end=None, arm='py4fal'):
    r = dict(id=i, sample=sample, finish=finish, prompt_tokens=10, tokens=total - 10, injected=0, fork_arm=arm)
    if start is not None:
        r['wall'] = dict(start=T0 + start, end=T0 + end)
    return r


class Judge(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fold(self, log, arms, wall=True, exits=None):
        f = self.tmp / 'fork-bank-room'
        f.mkdir()
        (f / 'llama.log').write_text(log, encoding='utf-8')
        if wall:
            (f / 'server-wall').write_text(f'{T0}\n', encoding='utf-8')
        for a, recs in arms.items():
            (f / a).mkdir()
            (f / a / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
            (f / a / 'arm.json').write_text(json.dumps(dict(keys=[F._key(x) for x in recs] + (exits or {}).get(a + ':missing', []))),
                                           encoding='utf-8')
            (f / f'{a}.log').write_text(f"1/1 done\ntir4b exit {(exits or {}).get(a, 0)}\n", encoding='utf-8')
        return f

    def test_runaway_alone_in_flight_is_sticky_and_the_attempt_lives(self):
        """fresh94's shape: the retry lines while only the runaway generates; it is sticky (finished length, filled the pool), nothing
        is hit, no DEAD."""
        log = server_log([(1, launch(1, 1)), (2, release(1, 1, 90)), (3, launch(6, 2)), (50, RETRY), (60, release(6, 2, 999))])
        f = self.fold(log, {'py4fal-ref': [drec('a', 0, start=0.5, end=2.5, arm='py4fal-ref'), drec('b', 0, start=3, end=20, arm='py4fal-ref')],
                            'py4fal': [drec('b', 0, 'length', total=1000, start=21, end=60)]})
        res = D.judge(f, ['py4fal-ref', 'py4fal'])
        self.assertFalse(res['dead'])
        self.assertEqual(res['placed_by'], 'wall')
        self.assertEqual(res['arms']['py4fal']['hit'], [])
        self.assertIn('b#0', res['arms']['py4fal']['sticky'])
        self.assertEqual(res['lines'][0]['in_flight'], ['py4fal:b#0'])
        self.assertEqual(res['lines'][0]['pool_filler'], ['py4fal:b#0'])
        D.write(f, res)
        self.assertFalse((f / 'DEAD').exists())
        self.assertTrue((f / 'dead.json').exists())

    def test_a_bystander_in_flight_is_hit_and_the_attempt_dies(self):
        """The runaway fills the pool while another answer generates: the runaway sticky, the bystander hit, DEAD and its rerun keys
        written by the script."""
        log = server_log([(1, launch(5, 1)), (1.2, launch(6, 2)), (50, RETRY), (55, release(5, 1, 120)), (60, release(6, 2, 800))])
        f = self.fold(log, {'py4fal-ref': [], 'py4fal': [drec('run', 0, 'stop', total=850, start=1, end=60),
                                                         drec('by', 1, start=1, end=55), drec('early', 0, start=1, end=30)]})
        res = D.judge(f, ['py4fal-ref', 'py4fal'])
        self.assertTrue(res['dead'])
        self.assertEqual(res['arms']['py4fal']['hit'], ['by#1'])
        self.assertTrue(res['arms']['py4fal']['sticky']['run#0'].startswith('filled the pool'))   # a stop finish, still the filler
        D.write(f, res)
        self.assertEqual(json.loads((f / 'rerun-keys-py4fal.json').read_text()), ['by#1'])
        self.assertFalse((f / 'rerun-keys-py4fal-ref.json').exists())
        self.assertIn('in flight at a dead line', (f / 'DEAD').read_text())

    def test_a_pool_filler_with_no_record_makes_no_recorded_answer_sticky(self):
        """The advisor's case (2026-12-15): the answer that filled the pool has no record (its arm stopped before it ended) and a
        finished bystander is the longest recorded answer in flight. No recorded answer reaches the slot's count, so none is named the
        filler: the bystander is hit (rerun), never fixed wrong; the filler, with no record, is hit as every answer with no record is."""
        log = server_log([(1, launch(5, 1)), (1.2, launch(6, 2)), (50, RETRY), (55, release(6, 2, 120)), (70, release(5, 1, 800))])
        f = self.fold(log, {'py4fal-ref': [], 'py4fal': [drec('by', 1, total=121, start=1, end=55), drec('early', 0, start=1, end=30)]},
                      exits={'py4fal': 1, 'py4fal:missing': ['run#0']})
        res = D.judge(f, ['py4fal-ref', 'py4fal'])
        self.assertTrue(res['dead'])
        self.assertEqual(res['arms']['py4fal']['sticky'], {})
        self.assertEqual(res['arms']['py4fal']['hit'], ['by#1', 'run#0'])
        self.assertEqual(res['lines'][0]['pool_filler'], ['(no record)'])

    def test_every_answer_recorded_and_none_reaching_the_count_names_the_longest(self):
        """Every answer in flight has a record and none reaches the slot's count (the filler was rewound after the line and ended
        shorter than it stood, PB-42): the longest recorded answer in flight is the filler, sticky, as before 2026-12-15."""
        log = server_log([(1, launch(5, 1)), (1.2, launch(6, 2)), (50, RETRY), (55, release(6, 2, 120)), (70, release(5, 1, 800))])
        f = self.fold(log, {'py4fal-ref': [], 'py4fal': [drec('run', 0, total=600, start=1, end=70),
                                                         drec('by', 1, total=121, start=1, end=55)]})
        res = D.judge(f, ['py4fal-ref', 'py4fal'])
        self.assertEqual(res['lines'][0]['pool_filler'], ['py4fal:run#0'])
        self.assertTrue(res['arms']['py4fal']['sticky']['run#0'].startswith('filled the pool'))
        self.assertEqual(res['arms']['py4fal']['hit'], ['by#1'])

    def test_a_context_shift_kills_with_the_answers_it_hits(self):
        log = server_log([(1, launch(1, 9)), (1.1, launch(2, 10)), (40, SHIFT), (41, release(1, 9, 600)), (42, release(2, 10, 300))])
        f = self.fold(log, {'py4fal-ref': [drec('x', 0, start=1, end=41, total=601, arm='py4fal-ref'),
                                           drec('y', 0, start=1, end=42, total=301, arm='py4fal-ref')], 'py4fal': []})
        res = D.judge(f, ['py4fal-ref', 'py4fal'])
        self.assertEqual(res['lines'][0]['cls'], 'context shift')
        self.assertTrue(res['dead'])
        self.assertEqual(res['arms']['py4fal-ref']['sticky'], {'x#0': 'filled the pool (context shift line 4, a slot at 600 of 1000 cells)'})
        self.assertEqual(res['arms']['py4fal-ref']['hit'], ['y#0'])

    def test_unplaced_lines_fail_closed(self):
        """No server-wall and two slots at the line: every answer of both arms is hit (but the length one, sticky by its finish)."""
        log = server_log([(1, launch(1, 1)), (1.1, launch(2, 2)), (40, RETRY), (41, release(1, 1, 600)), (42, release(2, 2, 300))])
        f = self.fold(log, {'py4fal-ref': [drec('x', 0, arm='py4fal-ref')], 'py4fal': [drec('x', 0, 'length', total=601), drec('y', 0)]},
                      wall=False)
        res = D.judge(f, ['py4fal-ref', 'py4fal'])
        self.assertTrue(res['placed_by'].startswith('unplaced'))
        self.assertEqual(res['arms']['py4fal-ref']['hit'], ['x#0'])
        self.assertEqual(res['arms']['py4fal']['hit'], ['y#0'])
        self.assertEqual(list(res['arms']['py4fal']['sticky']), ['x#0'])

    def test_log_alone_places_one_answer(self):
        """No wall times: one slot processing at every dead line, no other slot launched after, its last release = one record's
        final length - 1: the log alone places that answer (fresh94's evidence)."""
        log = server_log([(1, launch(3, 1)), (2, release(3, 1, 50)), (3, launch(6, 2)), (40, RETRY), (41, release(6, 2, 700)),
                          (42, launch(6, 3)), (43, release(6, 3, 999))])
        f = self.fold(log, {'py4fal-ref': [drec('a', 0, total=51, arm='py4fal-ref')], 'py4fal': [drec('b', 0, 'length', total=1000)]},
                      wall=False)
        res = D.judge(f, ['py4fal-ref', 'py4fal'])
        self.assertEqual(res['placed_by'], 'log, one answer in flight')
        self.assertFalse(res['dead'])
        self.assertEqual(res['lines'][0]['in_flight'], ['py4fal:b#0'])

    def test_a_non_zero_exit_or_short_records_kill(self):
        log = server_log([(1, launch(1, 1)), (2, release(1, 1, 50))])
        f = self.fold(log, {'py4fal-ref': [drec('a', 0, start=0.5, end=2, arm='py4fal-ref')], 'py4fal': []},
                      exits={'py4fal': 3, 'py4fal:missing': ['a#0']})
        res = D.judge(f, ['py4fal-ref', 'py4fal'])
        self.assertTrue(res['dead'])
        self.assertEqual(res['arms']['py4fal']['missing'], ['a#0'])
        self.assertEqual(res['arms']['py4fal']['hit'], ['a#0'])
        self.assertIn('py4fal: tir4b exit 3', res['why'])

    def test_the_runner_sets_dead_by_the_script_only(self):
        text = (Path(F.__file__).parent / 'py4f_fork.sh').read_text(encoding='utf-8')
        code = [ln for ln in text.splitlines() if not ln.lstrip().startswith('#')]
        self.assertTrue(any('py4f_dead.py' in ln for ln in code))
        self.assertEqual([ln for ln in code if '> $OUT/DEAD' in ln or 'DEAD by hand' in ln], [])


class Begun(unittest.TestCase):
    """Advisor ruling 2026-12-15 (item 2): the `length` placeholder only for an answer that BEGAN in its arm and has no record. The
    fork run writes each answer's key as it begins (<arm>/begun.json, ids only, atomic: py4d_fork.fork_begun, hooked at the
    rollout's first request); py4f_dead.py lists per arm `started` (arm.json written: the run began) and `begun_no_record` (begun
    keys with no record; None when the folder has no begun.json: an older run, so no placeholder)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_each_begun_key_is_written(self):
        from types import SimpleNamespace
        begin = F.fork_begun(self.tmp)
        for i in 'ab':
            begin(SimpleNamespace(row=dict(id=i), sample=1))
        self.assertEqual(json.loads((self.tmp / F.BEGUN_FILE).read_text(encoding='utf-8')), ['a#1', 'b#1'])

    def test_the_rollout_reports_its_begin_once_at_its_first_request(self):
        r = RunawayStop.build(self)
        F.fire_cut(r)
        seen = []
        r.on_begin = seen.append
        r.request()
        r.request()
        self.assertEqual(seen, [r])

    def judged(self, begun):
        f = self.tmp / 'fork-bank-room-r3'
        for a, recs in (('py4fal-ref', [drec('a', 0, arm='py4fal-ref')]), ('py4fal', [drec('a', 0)])):
            (f / a).mkdir(parents=True)
            (f / a / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
            (f / a / 'arm.json').write_text(json.dumps(dict(keys=['a#0', 'b#0', 'c#0'], live=4)), encoding='utf-8')
            (f / f'{a}.log').write_text('1/3 done\ntir4b exit 1\n', encoding='utf-8')
            if begun is not None:
                (f / a / F.BEGUN_FILE).write_text(json.dumps(begun), encoding='utf-8')
        return D.judge(f, ['py4fal-ref', 'py4fal'])

    def test_dead_json_lists_the_begun_answers_with_no_record(self):
        res = self.judged(['a#0', 'b#0'])
        for a in ('py4fal-ref', 'py4fal'):
            self.assertTrue(res['arms'][a]['started'])
            self.assertEqual(res['arms'][a]['begun_no_record'], ['b#0'])   # c#0 never began: not listed
            self.assertEqual(res['arms'][a]['missing'], ['b#0', 'c#0'])

    def test_no_begun_file_lists_none(self):
        res = self.judged(None)
        self.assertIsNone(res['arms']['py4fal']['begun_no_record'])

    def test_an_arm_that_never_started_is_not_started(self):
        f = self.tmp / 'fork-bank-room-r3'
        f.mkdir()
        res = D.judge(f, ['py4fal'], bank=None, prev=None)
        self.assertFalse(res['arms']['py4fal']['started'])


class Chain(unittest.TestCase):
    """read_ban over the attempts: the first attempt stands, a hit answer is replaced by the rerun, the sticky answer is wrong /
    `length` in every attempt; a last dead attempt's hit answer with no record is a `length` answer in its arm, in the pairs and
    listed apart (advisor 2026-12-15), one with a record is unmeasured; without --attempts the read is as before."""
    write = TF.ReadBan.write

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def attempt(self, name, ref, ban, dead=None):
        f = self.tmp / name
        same = {F._key(x): dict(verdict='same' if x['right'] else 'different') for x in ref}
        self.write(f / 'py4fal-ref', ref, same)
        self.write(f / 'py4fal', ban, {F._key(x): dict(verdict='same' if x['right'] else 'different') for x in ban})
        if dead is not None:
            (f / 'dead.json').write_text(json.dumps(dead), encoding='utf-8')
        return f

    def rows(self):
        return [dict(id=i, question=QUESTION, box=record(), prefix_step_backs=[]) for i in 'abc']

    def first(self, dead_hit=('b#0',)):
        ref = [rec('a', 'py4fal-ref', False, FALSE_REPLY), rec('b', 'py4fal-ref', False, FALSE_REPLY), rec('c', 'py4fal-ref', True, BOX_REPLY)]
        # a: the runaway of the ban arm, its text scored right by the rule though it filled the pool and finished stop (sticky);
        # b: in flight at the dead line (hit), wrong in this attempt; c: right in both arms
        ban = [rec('a', 'py4fal', True, BOX_REPLY, [ban_ev(13)]), rec('b', 'py4fal', False, FALSE_REPLY, [ban_ev(13)]),
               rec('c', 'py4fal', True, BOX_REPLY)]
        dead = dict(dead=True, arms={'py4fal-ref': dict(sticky={}, hit=[]),
                                     'py4fal': dict(sticky={'a#0': 'filled the pool'}, hit=list(dead_hit))})
        return self.attempt('fork-bank-room', ref, ban, dead)

    def test_rerun_replaces_only_the_hit_answer(self):
        f1 = self.first()
        f2 = self.attempt('fork-bank-room-r2', [], [rec('b', 'py4fal', True, BOX_REPLY, [ban_ev(13)])],
                          dict(dead=False, arms={'py4fal-ref': dict(sticky={}, hit=[]), 'py4fal': dict(sticky={}, hit=[])}))
        chains = dict(ref=[f1 / 'py4fal-ref', f2 / 'py4fal-ref'], ban=[f1 / 'py4fal', f2 / 'py4fal'])
        out = F.read_ban(f2 / 'py4fal-ref', f2 / 'py4fal', self.rows(), chains=chains)
        self.assertEqual(out['pairs'], 3)
        lw = out['length_wrong']['rule']
        self.assertEqual(lw['ban_only_ids'], ['b#0'])               # the rerun's b, right; a stays wrong (sticky)
        self.assertEqual(out['rule']['ban_only_ids'], ['a#0', 'b#0'])   # the stored rule verdict beside: a's text scored right
        self.assertEqual(out['length_wrong']['length_answers']['ban']['ids'], ['a#0'])
        self.assertEqual(out['attempts']['ban']['sticky'], {'a#0': dict(attempt='fork-bank-room', why='filled the pool')})
        self.assertEqual(out['attempts']['unmeasured_pairs']['pairs'], 0)

    # ---- after the cap (advisor rulings 2026-12-15: read rules A7 no_record_2026_12_15 and cap_2026_12_15) -------------------------

    def dead_of(self, hit_ref=(), hit_ban=(), begun_ref=(), begun_ban=(), sticky_ban=None, begun=True):
        """A dead.json of a dead attempt: the hits named, every arm started, `begun_no_record` per arm (None: no begun.json)."""
        arms = {}
        for a, hit, bg in (('py4fal-ref', hit_ref, begun_ref), ('py4fal', hit_ban, begun_ban)):
            arms[a] = dict(sticky=dict(sticky_ban or {}) if a == 'py4fal' else {}, hit=list(hit), started=True,
                           begun_no_record=list(bg) if begun else None)
        return dict(dead=True, arms=arms)

    def chain(self, first_ref, first_ban, last_ref=(), last_ban=(), n=3, **dead):
        """n attempts, all dead with the same dead.json: the base holds first_*, the middle ones nothing, the last (-r3 at n=3) last_*."""
        d = self.dead_of(**dead)
        names = ['fork-bank-room', 'fork-bank-room-r2', 'fork-bank-room-r3'][:n]
        fs = [self.attempt(names[0], first_ref, first_ban, d)]
        fs += [self.attempt(nm, [], [], d) for nm in names[1:-1]]
        if n > 1:
            fs.append(self.attempt(names[-1], list(last_ref), list(last_ban), d))
        return fs, dict(ref=[f / 'py4fal-ref' for f in fs], ban=[f / 'py4fal' for f in fs])

    def read(self, *a, **kw):
        fs, chains = self.chain(*a, **kw)
        return F.read_ban(fs[-1] / 'py4fal-ref', fs[-1] / 'py4fal', self.rows(), chains=chains)

    def three(self, ref_b_right=True, ban_b_right=True, **dead):
        ref = [rec('a', 'py4fal-ref', False, FALSE_REPLY),
               rec('b', 'py4fal-ref', ref_b_right, BOX_REPLY if ref_b_right else FALSE_REPLY), rec('c', 'py4fal-ref', True, BOX_REPLY)]
        ban = [rec('a', 'py4fal', False, FALSE_REPLY),
               rec('b', 'py4fal', ban_b_right, BOX_REPLY if ban_b_right else FALSE_REPLY), rec('c', 'py4fal', True, BOX_REPLY)]
        return self.read(ref, ban, **dead)

    def test_after_the_cap_an_answer_with_no_record_is_length_and_stays_in_the_pairs(self):
        """Advisor ruling 2026-12-15 (A7 no_record_2026_12_15; flips the 2026-12-12 test that held b unmeasured; on cap_2026_12_15 the
        chain is base, -r2, -r3 and b BEGAN in the ban arm of -r3): b has no record over the attempts, so it is scored a `length`
        answer in its arm, its pair stays in the counts, and it is listed apart."""
        ref = [rec('a', 'py4fal-ref', False, FALSE_REPLY), rec('b', 'py4fal-ref', False, FALSE_REPLY), rec('c', 'py4fal-ref', True, BOX_REPLY)]
        ban = [rec('a', 'py4fal', True, BOX_REPLY, [ban_ev(13)]), rec('b', 'py4fal', False, FALSE_REPLY, [ban_ev(13)]),
               rec('c', 'py4fal', True, BOX_REPLY)]
        out = self.read(ref, ban, hit_ban=['b#0'], begun_ban=['b#0'], sticky_ban={'a#0': 'filled the pool'})
        self.assertEqual(out['pairs'], 3)
        self.assertEqual(out['attempts']['unmeasured_pairs'], dict(pairs=0, questions=0, ids=[]))
        self.assertEqual(out['attempts']['no_record_pairs'], dict(ref=[], ban=['b#0'], pairs=1, questions=1, ids=['b#0']))
        self.assertEqual(out['attempts']['ban']['no_record'], ['b#0'])
        self.assertEqual(out['length_wrong']['length_answers']['ban']['ids'], ['a#0', 'b#0'])   # the runaway and the no-record answer
        self.assertEqual(out['finish']['ban'], {'stop': 1, 'length': 2})   # a (sticky) and b (no record)

    STOPS = ('a right answer turned wrong (rule)', 'a right answer turned wrong (reader)',
             'a right answer turned wrong (rule, length wrong)', 'a right answer turned wrong (reader, length wrong)')

    def test_no_record_in_the_ban_arm_only_is_length_there_and_a_right_to_wrong(self):
        out = self.three(hit_ban=['b#0'], begun_ban=['b#0'])
        self.assertEqual(out['pairs'], 3)
        self.assertEqual(out['attempts']['no_record_pairs'], dict(ref=[], ban=['b#0'], pairs=1, questions=1, ids=['b#0']))
        self.assertEqual(out['length_wrong']['length_answers']['ban']['ids'], ['b#0'])
        self.assertEqual(out['length_wrong']['length_answers']['ref']['ids'], [])
        for s in self.STOPS:   # the reference right on b, the ban arm with no record of it: a right answer turned wrong
            self.assertEqual(out['stop'][s], ['b#0'], s)
        self.assertEqual(out['rule']['ref'], 2)
        self.assertEqual(out['rule']['ban'], 1)

    def test_no_record_in_the_reference_only_is_length_there(self):
        out = self.three(hit_ref=['b#0'], begun_ref=['b#0'])
        self.assertEqual(out['pairs'], 3)
        self.assertEqual(out['attempts']['no_record_pairs'], dict(ref=['b#0'], ban=[], pairs=1, questions=1, ids=['b#0']))
        self.assertEqual(out['length_wrong']['length_answers']['ref']['ids'], ['b#0'])
        self.assertEqual(out['rule']['ban_only_ids'], ['b#0'])
        self.assertEqual(out['length_wrong']['reader']['ban_only_ids'], ['b#0'])
        for s in self.STOPS:
            self.assertEqual(out['stop'][s], [], s)

    def test_no_record_in_both_arms_is_length_in_both(self):
        out = self.three(hit_ref=['b#0'], hit_ban=['b#0'], begun_ref=['b#0'], begun_ban=['b#0'])
        self.assertEqual(out['pairs'], 3)
        self.assertEqual(out['attempts']['no_record_pairs'], dict(ref=['b#0'], ban=['b#0'], pairs=1, questions=1, ids=['b#0']))
        for n in ('ref', 'ban'):
            self.assertEqual(out['length_wrong']['length_answers'][n]['ids'], ['b#0'])
            self.assertEqual(out['finish'][n], {'stop': 2, 'length': 1})
        self.assertEqual(out['rule']['ref'], 1)
        self.assertEqual(out['rule']['ban'], 1)

    def test_an_answer_with_a_record_is_untouched(self):
        """An answer with a record over the attempts keeps it, its finish and its verdict; only an answer with no record gets the
        `length` placeholder. On the code before the 2026-12-15 ruling the c#0 assertions held; the test errored there at the
        placeholder's (b#0 had no record, KeyError)."""
        out = self.three(hit_ban=['b#0'], begun_ban=['b#0'])
        R = F.load_chain([self.tmp / n / 'py4fal' for n in ('fork-bank-room', 'fork-bank-room-r2', 'fork-bank-room-r3')])[0]
        self.assertEqual(R['c#0']['finish'], 'stop')
        self.assertTrue(R['c#0']['right'])
        self.assertNotIn('no_record', R['c#0'])
        self.assertEqual(R['b#0']['no_record']['attempt'], 'fork-bank-room-r3')
        self.assertEqual(out['corrected']['ref'], 2)   # b and c, both recorded in the reference
        self.assertEqual(out['corrected']['ban'], 1)   # c only

    def test_a_placeholder_short_of_r3_is_refused(self):
        """cap_2026_12_15 (item 3): the placeholder only at -r3 (load_chain.ATTEMPTS, A5 rule d: at most two reruns)."""
        with self.assertRaisesRegex(ValueError, 'r3'):
            self.three(n=2, hit_ban=['b#0'], begun_ban=['b#0'])

    def test_an_answer_that_never_began_is_not_scored(self):
        """cap_2026_12_15 (item 2): b, hit with no record in -r3's ban arm, never BEGAN there: no placeholder; its pair leaves the
        counts, listed apart (attempts.not_begun_pairs) and counted as a ban-arm loss in the bound."""
        out = self.three(hit_ban=['b#0'], begun_ban=[])
        self.assertEqual(out['pairs'], 2)
        self.assertEqual(out['attempts']['ban']['not_begun'], ['b#0'])
        self.assertEqual(out['attempts']['not_begun_pairs'], dict(pairs=1, questions=1, ids=['b#0']))
        self.assertEqual(out['attempts']['no_record_pairs']['pairs'], 0)
        self.assertEqual(out['pass_bound']['extra_losses']['ids'], ['b#0'])
        for s in self.STOPS:
            self.assertEqual(out['stop'][s], [], s)

    def test_no_begun_file_scores_nothing(self):
        out = self.three(hit_ban=['b#0'], begun=False)
        self.assertEqual(out['attempts']['ban']['not_begun'], ['b#0'])
        self.assertEqual(out['attempts']['no_record_pairs']['pairs'], 0)

    def test_an_arm_with_no_start_in_the_chain_is_refused(self):
        """cap_2026_12_15 (item 2): an arm that started in no attempt is not read (read-ban exits non-zero), no placeholder."""
        f = self.tmp / 'fork-bank-room'
        f.mkdir()
        (f / 'dead.json').write_text(json.dumps(dict(dead=True, arms={'py4fal': dict(sticky={}, hit=['a#0'], started=False,
                                                                                      begun_no_record=None)})), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'started in no attempt'):
            F.load_chain([f / 'py4fal'])

    def test_after_the_cap_a_hit_answer_with_a_record_stays_unmeasured(self):
        """Pin: a hit answer of a dead last attempt that has a record there is still unmeasured (no score invented; cap_2026_12_15
        item 4 bounds it instead: counted as a ban-arm loss in pass_bound)."""
        f1 = self.first()
        f2 = self.attempt('fork-bank-room-r2', [], [rec('b', 'py4fal', False, FALSE_REPLY)],
                          dict(dead=True, arms={'py4fal-ref': dict(sticky={}, hit=[]), 'py4fal': dict(sticky={}, hit=['b#0'])}))
        chains = dict(ref=[f1 / 'py4fal-ref', f2 / 'py4fal-ref'], ban=[f1 / 'py4fal', f2 / 'py4fal'])
        out = F.read_ban(f2 / 'py4fal-ref', f2 / 'py4fal', self.rows(), chains=chains)
        self.assertEqual(out['pairs'], 2)
        self.assertEqual(out['attempts']['unmeasured_pairs'], dict(pairs=1, questions=1, ids=['b#0']))
        self.assertEqual(out['attempts']['no_record_pairs']['pairs'], 0)
        self.assertEqual(out['length_wrong']['length_answers']['ban']['ids'], ['a#0'])   # the runaway still counted wrong
        self.assertEqual(out['pass_bound']['extra_losses']['ids'], ['b#0'])

    def test_a_no_record_answer_whose_partner_is_unmeasured_leaves_the_pairs_and_is_flagged(self):
        """b began and has no record in -r3's ban arm while the reference's b finished in -r3 but was hit there (unmeasured). No score
        is invented: the pair leaves the counts, is listed (no_record_with_unmeasured_partner), counted once in the bound, and, its
        no-record side being the ban arm, flagged for the master (cap_2026_12_15 item 4)."""
        ref = [rec(i, 'py4fal-ref', True, BOX_REPLY) for i in 'abc']
        ban = [rec(i, 'py4fal', True, BOX_REPLY) for i in 'abc']
        out = self.read(ref, ban, last_ref=[rec('b', 'py4fal-ref', True, BOX_REPLY)], hit_ref=['b#0'], hit_ban=['b#0'],
                        begun_ban=['b#0'])
        self.assertEqual(out['pairs'], 2)
        self.assertEqual(out['attempts']['unmeasured_pairs']['ids'], ['b#0'])
        self.assertEqual(out['attempts']['no_record_pairs'], dict(ref=[], ban=['b#0'], pairs=0, questions=0, ids=[]))
        self.assertEqual(out['attempts']['no_record_with_unmeasured_partner'], dict(pairs=1, questions=1, ids=['b#0']))
        self.assertEqual(out['attempts']['flag_for_master'], ['b#0'])
        self.assertEqual(out['pass_bound']['extra_losses'], dict(pairs=1, questions=1, ids=['b#0']))   # once, not twice
        for s in self.STOPS:
            self.assertEqual(out['stop'][s], [], s)

    def test_read_pair_scores_a_no_record_answer_of_the_new_arm_length(self):
        dead = dict(dead=True, arms={'py4fta': dict(sticky={}, hit=['b#0'], started=True, begun_no_record=['b#0'])})
        news = []
        for n, recs in (('fork-bank-room-ta', 'abc'), ('fork-bank-room-ta-r2', ''), ('fork-bank-room-ta-r3', '')):
            f = self.tmp / n
            self.write(f / 'py4fta', [rec(i, 'py4fta', True, BOX_REPLY) for i in recs], {f'{i}#0': dict(verdict='same') for i in recs})
            (f / 'dead.json').write_text(json.dumps(dead), encoding='utf-8')
            news.append(f / 'py4fta')
        f1b = self.tmp / 'fork-bank-room-b'   # the base: one attempt, alive, every answer recorded and right
        self.write(f1b / 'py4fal', [rec(i, 'py4fal', True, BOX_REPLY) for i in 'abc'], {f'{i}#0': dict(verdict='same') for i in 'abc'})
        (f1b / 'dead.json').write_text(json.dumps(dict(dead=False, arms={'py4fal': dict(sticky={}, hit=[])})), encoding='utf-8')
        out = F.read_pair(f1b / 'py4fal', news[-1], self.rows(), chains=dict(base=[f1b / 'py4fal'], new=news))
        self.assertEqual(out['pairs'], 3)
        self.assertEqual(out['length_wrong']['length_answers']['new']['ids'], ['b#0'])
        self.assertEqual(out['stop']['new']['a right answer of the base turned wrong in the new arm (rule, length wrong)'], ['b#0'])
        # A9 through the attempts: the placeholder has no events, so whether the anchor acted is unknown: the stop side, no draw
        self.assertEqual(out['right_to_wrong_no_anchor_act']['rule, length wrong'], [])
        self.assertEqual(out['right_to_wrong_as_written']['rule, length wrong'], dict(answers=1, questions=1, ids=['b#0']))
        self.assertEqual(out['attempts']['no_record_pairs']['ids'], ['b#0'])
        self.assertNotIn('b#0', out['new_turn_acts']['by_key'])
        self.assertIn('pass_bound', out)

    def test_a_rerun_of_an_answer_not_hit_is_refused(self):
        f1 = self.first()
        f2 = self.attempt('fork-bank-room-r2', [], [rec('c', 'py4fal', False, FALSE_REPLY)])
        with self.assertRaises(ValueError):
            F.load_chain([f1 / 'py4fal', f2 / 'py4fal'])

    def test_without_attempts_the_read_is_as_before(self):
        f1 = self.first()
        a = F.read_ban(f1 / 'py4fal-ref', f1 / 'py4fal', self.rows())
        self.assertNotIn('attempts', a)
        self.assertEqual(a['length_wrong']['length_answers']['ban']['ids'], [])   # the dead.json is not read without --attempts

    def test_the_r4_branch_reads_and_never_writes_done(self):
        """Pin (cap_2026_12_15 item 3; true before it): after -r3 the runner may write the read over the attempts, never DONE."""
        text = (Path(F.__file__).parent / 'py4f_fork.sh').read_text(encoding='utf-8')
        branch = text[text.index('if [ $OUT = $BASEF-r4 ]'):]
        branch = branch[:branch.index('\n  fi\n')]
        self.assertIn('read-ban', branch)
        self.assertIn('return 4', branch)
        self.assertNotIn('DONE', branch.replace('not DONE', ''))

    def test_read_pair_over_attempts(self):
        f1 = self.first()
        for n in ('fork-bank-room-ta',):
            f = self.tmp / n
            self.write(f / 'py4fta', [rec(i, 'py4fta', True, BOX_REPLY) for i in 'abc'], {f'{i}#0': dict(verdict='same') for i in 'abc'})
            (f / 'dead.json').write_text(json.dumps(dict(dead=False, arms={'py4fta': dict(sticky={}, hit=[])})), encoding='utf-8')
        # the base chain stops at f1 (dead): its hit b is unmeasured, so b leaves the pairs; a is the base's sticky runaway (wrong)
        out = F.read_pair(f1 / 'py4fal', self.tmp / 'fork-bank-room-ta' / 'py4fta', self.rows(),
                          chains=dict(base=[f1 / 'py4fal'], new=[self.tmp / 'fork-bank-room-ta' / 'py4fta']))
        self.assertEqual(out['attempts']['unmeasured_pairs']['ids'], ['b#0'])
        self.assertEqual(out['length_wrong']['rule']['new_only_ids'], ['a#0'])
        self.assertEqual(out['pairs'], 2)


class Shards(unittest.TestCase):
    """A bank cut in line order into shards (bank-<b>-cNN.jsonl, scripts/lanta/shard_bank.py), each shard its own fork folder and
    chain (fork-bank-room-cNN, -r2, -r3) in its own job: read_ban over the shards' chains reads the whole bank as one pair of arms,
    each shard's chain by load_chain's rule d, the keys disjoint across shards (a key in two shards is refused)."""
    write = TF.ReadBan.write
    attempt = Chain.attempt
    rows = Chain.rows

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def recs(self, ids, arm, right):
        return [rec(i, arm, right[i], BOX_REPLY if right[i] else FALSE_REPLY, [ban_ev(13)] if arm == 'py4fal' else ()) for i in ids]

    def done(self):
        return dict(dead=False, arms={'py4fal-ref': dict(sticky={}, hit=[]), 'py4fal': dict(sticky={}, hit=[])})

    def test_the_shards_read_as_the_whole_bank(self):
        ref_r, ban_r = dict(a=False, b=False, c=True), dict(a=True, b=True, c=True)
        whole = self.attempt('fork-bank-room', self.recs('abc', 'py4fal-ref', ref_r), self.recs('abc', 'py4fal', ban_r), self.done())
        s0 = self.attempt('fork-bank-room-c00', self.recs('ab', 'py4fal-ref', ref_r), self.recs('ab', 'py4fal', ban_r), self.done())
        s1 = self.attempt('fork-bank-room-c01', self.recs('c', 'py4fal-ref', ref_r), self.recs('c', 'py4fal', ban_r), self.done())
        one = F.read_ban(whole / 'py4fal-ref', whole / 'py4fal', self.rows(), chains=dict(ref=[whole / 'py4fal-ref'], ban=[whole / 'py4fal']))
        got = F.read_ban(s1 / 'py4fal-ref', s1 / 'py4fal', self.rows(),
                         chains=dict(ref=[[s0 / 'py4fal-ref'], [s1 / 'py4fal-ref']], ban=[[s0 / 'py4fal'], [s1 / 'py4fal']]))
        for k in ('pairs', 'questions', 'rule', 'reader', 'length_wrong', 'pass_bound', 'finish', 'bans'):
            self.assertEqual(got[k], one[k], k)
        self.assertEqual(got['attempts']['ban']['shards'], [['fork-bank-room-c00'], ['fork-bank-room-c01']])

    def test_a_shard_chain_keeps_its_own_rule_d(self):
        """The rerun of a hit answer replaces it in its own shard only; the other shard's records stand."""
        ref_r, ban_r = dict(a=False, b=False, c=True), dict(a=True, b=False, c=True)
        d0 = dict(dead=True, arms={'py4fal-ref': dict(sticky={}, hit=[]), 'py4fal': dict(sticky={}, hit=['b#0'])})
        s0 = self.attempt('fork-bank-room-c00', self.recs('ab', 'py4fal-ref', ref_r), self.recs('ab', 'py4fal', ban_r), d0)
        s0r2 = self.attempt('fork-bank-room-c00-r2', [], self.recs('b', 'py4fal', dict(b=True)), self.done())
        s1 = self.attempt('fork-bank-room-c01', self.recs('c', 'py4fal-ref', ref_r), self.recs('c', 'py4fal', ban_r), self.done())
        got = F.read_ban(s1 / 'py4fal-ref', s1 / 'py4fal', self.rows(),
                         chains=dict(ref=[[s0 / 'py4fal-ref', s0r2 / 'py4fal-ref'], [s1 / 'py4fal-ref']],
                                     ban=[[s0 / 'py4fal', s0r2 / 'py4fal'], [s1 / 'py4fal']]))
        self.assertEqual(got['pairs'], 3)
        self.assertEqual(got['rule']['ban_only_ids'], ['a#0', 'b#0'])

    def test_a_key_in_two_shards_is_refused(self):
        r = dict(a=True, b=True, c=True)
        s0 = self.attempt('fork-bank-room-c00', self.recs('ab', 'py4fal-ref', r), self.recs('ab', 'py4fal', r), self.done())
        s1 = self.attempt('fork-bank-room-c01', self.recs('bc', 'py4fal-ref', r), self.recs('bc', 'py4fal', r), self.done())
        with self.assertRaisesRegex(ValueError, 'in two shards'):
            F.read_ban(s1 / 'py4fal-ref', s1 / 'py4fal', self.rows(),
                       chains=dict(ref=[[s0 / 'py4fal-ref'], [s1 / 'py4fal-ref']], ban=[[s0 / 'py4fal'], [s1 / 'py4fal']]))

    def test_the_cli_takes_one_shard_per_flag(self):
        """read-ban --shard (one per shard, its attempts in order) writes the read over the shards; --attempts with it is refused."""
        r = dict(a=False, b=True, c=True)
        s0 = self.attempt('fork-bank-room-c00', self.recs('ab', 'py4fal-ref', r), self.recs('ab', 'py4fal', r), self.done())
        s1 = self.attempt('fork-bank-room-c01', self.recs('c', 'py4fal-ref', r), self.recs('c', 'py4fal', r), self.done())
        bank = self.tmp / 'bank-room.jsonl'
        bank.write_text(''.join(json.dumps(x) + '\n' for x in self.rows()), encoding='utf-8')
        root = str(Path(F.__file__).resolve().parents[2])
        o = self.tmp / 'read.json'
        base = ['read-ban', '--tree', root, '--bank', str(bank), '--ref', 'py4fal-ref', '--ban', 'py4fal', '--out', str(o)]
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            F.main(base + ['--shard', str(s0), '--shard', str(s1)])
        got = json.loads(o.read_text(encoding='utf-8'))
        self.assertEqual(got['pairs'], 3)
        self.assertEqual(got['attempts']['ban']['shards'], [['fork-bank-room-c00'], ['fork-bank-room-c01']])
        with self.assertRaises(SystemExit):
            F.main(base + ['--shard', str(s0), '--attempts', str(s0)])


class Bound(unittest.TestCase):
    """cap_2026_12_15 item 4: no score is invented for an unmeasured pair; PASS must also hold with every unmeasured, mixed or
    never-begun pair counted as a ban-arm loss (losses + U, each key once), on the length-wrong rule and reader blocks the pass rule
    reads (A5 pass_rule): lead >= PASS_LEAD and sign_p < PASS_P. If only the bound fails the verdict is 'unresolved', never a stop."""
    write = TF.ReadBan.write

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def read(self, wins, unmeasured):
        """`wins` keys the ban arm right and the reference wrong, one key wrong in both; `unmeasured` of the wins hit with a record in
        the (only, dead) attempt's ban arm."""
        ids = [f'w{i}' for i in range(wins)] + ['z']
        f = self.tmp / 'fork-bank-room'
        ref = [rec(i, 'py4fal-ref', False, FALSE_REPLY) for i in ids]
        ban = [rec(i, 'py4fal', i != 'z', BOX_REPLY if i != 'z' else FALSE_REPLY) for i in ids]
        for d, rs in ((f / 'py4fal-ref', ref), (f / 'py4fal', ban)):
            self.write(d, rs, {F._key(x): dict(verdict='same' if x['right'] else 'different') for x in rs})
        hit = [f'{i}#0' for i in ids[:unmeasured]]
        (f / 'dead.json').write_text(json.dumps(dict(dead=bool(hit), arms={'py4fal-ref': dict(sticky={}, hit=[]),
                                                                            'py4fal': dict(sticky={}, hit=hit)})), encoding='utf-8')
        rows = [dict(id=i, question=QUESTION, box=record(), prefix_step_backs=[]) for i in ids]
        return F.read_ban(f / 'py4fal-ref', f / 'py4fal', rows, chains=dict(ref=[f / 'py4fal-ref'], ban=[f / 'py4fal']))

    def test_the_constants(self):
        self.assertEqual((F.PASS_LEAD, F.PASS_P), (2, 0.05))

    def test_pass_with_nothing_unmeasured(self):
        out = self.read(5, 0)   # 5 wins, 0 losses: p = 1/32
        self.assertEqual(out['pass_bound']['verdict'], 'pass')
        self.assertEqual(out['pass_bound']['extra_losses']['pairs'], 0)

    def test_only_the_bound_fails_is_unresolved_not_a_stop(self):
        plain = self.read(5, 0)
        shutil.rmtree(self.tmp / 'fork-bank-room')
        out = self.read(6, 1)   # 5 wins counted, 1 unmeasured: with it a loss, p = 7/64
        lw = out['pass_bound']['length_wrong_rule']
        self.assertTrue(lw['pass_plain'])
        self.assertFalse(lw['pass_bound'])
        self.assertEqual(out['pass_bound']['verdict'], 'unresolved')
        self.assertEqual(out['stop'], plain['stop'])   # the bound never adds to the stop lists

    def test_no_pass(self):
        out = self.read(2, 0)
        self.assertEqual(out['pass_bound']['verdict'], 'no pass')


class RunSave(unittest.TestCase):
    """PB-44 (advisor, 2026-12-15): every answer cmd_run has finished is on disk before anything can stop the arm. save wrote at most
    once per 30 s and the last save ran only after a clean drive, so an answer that finished inside the window was lost when the arm
    then stopped (a raise, or stall_kill's taskkill, which runs no finally): hit, and `length` after -r3. Fake rollouts, a stub record
    builder and a fixed clock; no engine."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def rollouts(self, n=3):
        from types import SimpleNamespace
        return [SimpleNamespace(row=dict(id=f'q{i}'), sample=0, prompt=[1], out=[2], spans=[], finish=None) for i in range(n)]

    def saver(self, rs):
        return F.fork_saver(self.tmp, rs, 'py4fal', 0.0, record=lambda r, arm: dict(id=r.row['id'], sample=r.sample, right=False),
                            clock=lambda: 1000.0)

    def on_disk(self):
        return sorted(F._key(x) for x in json.loads((self.tmp / 'records.json').read_text(encoding='utf-8')))

    def test_answers_finished_inside_the_window_are_on_disk_when_the_drive_raises(self):
        rs = self.rollouts()
        save = self.saver(rs)

        def drive():
            rs[0].finish = 'stop'
            save()
            rs[1].finish = 'stop'   # within 30 s of the write before (the clock does not move)
            save()
            raise RuntimeError('the arm stops')
        with self.assertRaises(RuntimeError):
            F.drive_saving(drive, save, lambda: None)
        self.assertEqual(self.on_disk(), ['q0#0', 'q1#0'])

    def test_every_finish_is_written_when_it_happens(self):
        """No finally runs under taskkill //F: only a write at each finish covers stall_kill's stop."""
        rs = self.rollouts()
        save = self.saver(rs)
        for r in rs[:2]:
            r.finish = 'stop'
            save()
        self.assertEqual(self.on_disk(), ['q0#0', 'q1#0'])

    def test_the_service_is_closed_when_the_last_save_raises(self):
        closed = []

        def bad_save(last=False):
            raise OSError('disk')
        with self.assertRaises(OSError):
            F.drive_saving(lambda: None, bad_save, lambda: closed.append(1))
        self.assertEqual(closed, [1])

    def test_a_drive_that_raises_still_exits_non_zero_after_the_save(self):
        """Pin (advisor, 2026-12-15): the finally's save does not swallow the failure. A process whose drive raises inside
        drive_saving exits non-zero with the finished records on disk, and nothing between it and the process exit catches it
        (cmd_run holds no `except`, main returns the command's result, the module calls main() bare), so py4f_fork.sh's
        `RC=$?; echo "tir4b exit $RC"` still records the failure."""
        import inspect
        import subprocess
        import sys
        code = ("import sys; from types import SimpleNamespace as N; from scripts.pc import py4d_fork as F\n"
                "rs = [N(row=dict(id='q0'), sample=0, prompt=[1], out=[2], spans=[], finish=None)]\n"
                "save = F.fork_saver(sys.argv[1], rs, 'py4fal', 0.0, record=lambda r, a: dict(id='q0', sample=0, right=False))\n"
                "def drive():\n    rs[0].finish = 'stop'\n    save()\n    raise RuntimeError('the arm stops')\n"
                "F.drive_saving(drive, save, lambda: None)\n")
        p = subprocess.run([sys.executable, '-c', code, str(self.tmp)], cwd=str(Path(F.__file__).resolve().parents[2]),
                           capture_output=True, text=True, timeout=120)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('RuntimeError', p.stderr)
        self.assertEqual(self.on_disk(), ['q0#0'])
        run = inspect.getsource(F.cmd_run)
        self.assertEqual(run.count('drive_saving('), 1)
        self.assertNotIn('except', run)
        self.assertNotIn('except', inspect.getsource(F.main))
        self.assertIn("if __name__ == '__main__':\n    main()", Path(F.__file__).read_text(encoding='utf-8').replace('\r\n', '\n'))

    def test_written_atomically(self):
        from tools.igc import run_writer
        rs = self.rollouts()
        save = self.saver(rs)
        seen, orig = [], run_writer.write_atomic
        run_writer.write_atomic = lambda path, text, *a, **kw: (seen.append(Path(path).name), orig(path, text, *a, **kw))[1]
        try:
            rs[0].finish = 'stop'
            save()
        finally:
            run_writer.write_atomic = orig
        self.assertEqual(sorted(seen), ['ids.jsonl', 'records.json'])


class RunawayStop(unittest.TestCase):
    """Stage A's runaway stop: counted from the act, reset by an act, set only on cut rollouts (cmd_run), recorded `loop uncaught`."""

    def build(self):
        arm = tir4b.Arm(turn_anchor=True, **ACTS)
        return F.build_cut(cut_row(), F.CUT_SAMPLE_BASE + 2, 7, arm, IDS, TOK, F.fork_rollout_class())

    def test_the_constant_is_two_cover_windows(self):
        self.assertEqual(F.RUNAWAY_TOKENS, 2 * ACTS['cover_cap'])
        self.assertIn(F.RUNAWAY_FINISH, F.WRONG_FINISHES)

    def test_off_unless_set(self):
        r = self.build()
        F.fire_cut(r)
        r._since_act = 10 ** 9
        self.assertIsNotNone(r.request())   # no cap set (py4f_cut.py check's walk, every fork row): never stopped
        self.assertIsNone(r.finish)

    def test_an_act_resets_the_count_and_the_cap_stops(self):
        r = self.build()
        r.runaway_cap, r._since_act = 100, 99
        acts = F.fire_cut(r)   # the stored request to the fire: the act lands, the count restarts
        self.assertTrue(acts)
        self.assertEqual(r._since_act, 0)
        r.take(TOK.encode('So the value'))
        self.assertGreater(r._since_act, 0)
        self.assertIsNotNone(r.request())
        r._since_act = 100
        self.assertIsNone(r.request())
        self.assertEqual(r.finish, F.RUNAWAY_FINISH)
        self.assertEqual(r.runaway['last_act']['kind'], 'answer rewind')
        self.assertEqual(r.runaway['since_last_act'], 100)
        self.assertIsNotNone(r.wall)
        rec_ = F.fork_record(r, 'py4fta')
        self.assertEqual((rec_['finish'], rec_['runaway']['cap']), (F.RUNAWAY_FINISH, 100))
        self.assertIn('wall', rec_)

    def test_answer_keys_and_rerun_keys(self):
        rows = [dict(id='q', sample=1), dict(cut_row(), id='c')]
        self.assertEqual(F.answer_keys(rows, 2), ['q#2', 'q#3', 'c#102'])
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / 'k.json').write_text(json.dumps(['q#2']))
            self.assertEqual(F.read_keys(tmp / 'k.json'), {'q#2'})
            (tmp / 'e.json').write_text('[]')
            with self.assertRaises(SystemExit):
                F.read_keys(tmp / 'e.json')
            self.assertIsNone(F.read_keys(None))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class CutRead(unittest.TestCase):
    """py4f_cut.py read: the stored off answer finished `length`, so it is wrong whatever the rule said; an on seed that stops right is
    a gain; an on seed stopped as `loop uncaught` is wrong."""

    def test_check_takes_the_stored_folder_from_an_argument(self):
        row = dict(cut_source=dict(records='C:/Users/x/fork/py4fal'))   # this PC's absolute path, as py4f_cut.py bank writes it
        self.assertEqual(CUT.stored_folder(row), Path('C:/Users/x/fork/py4fal'))
        self.assertEqual(CUT.stored_folder(row, 'fresh94/py4fal'), Path('fresh94/py4fal'))   # --records on another machine

    def test_length_off_and_loop_uncaught_on(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            row = dict(cut_row(), off_on_record=dict(finish='length', right=True, tokens=5000, continuation_after_cut=4000, seconds=9.0,
                                                     acts_after_cut=[]))
            (tmp / 'bank-cut.jsonl').write_text(json.dumps(row) + '\n')
            (tmp / 'on').mkdir()
            recs = [dict(id='q1', sample=102, seed=1, finish='stop', right=True, tokens=10, continuation_tokens=5, seconds=1.0,
                         events=[], cut=dict(seed_n=2, fire_acts=[])),
                    dict(id='q1', sample=103, seed=2, finish=F.RUNAWAY_FINISH, right=True, tokens=10, continuation_tokens=5,
                         seconds=1.0, events=[], cut=dict(seed_n=3, fire_acts=[]), runaway=dict(cap=F.RUNAWAY_TOKENS))]
            (tmp / 'on' / 'records.json').write_text(json.dumps(recs))
            import argparse
            res = CUT.cmd_read(argparse.Namespace(cut_bank=str(tmp / 'bank-cut.jsonl'), on=str(tmp / 'on'), out=None))
            s = res['summary']
            self.assertFalse(s['off']['counted_right'])
            self.assertTrue(s['off']['right_rule'])   # the stored rule verdict kept beside
            self.assertEqual(s['counted']['gains'], ['q1#102'])
            self.assertEqual(s['counted']['on_right'], 1)
            self.assertEqual(s['loop_uncaught'], ['q1#103'])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
