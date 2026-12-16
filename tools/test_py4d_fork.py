"""PY4d's fork test at the end of turn (scripts/pc/py4d_fork.py): the bank cut at the stored answer's last `</think>` (the stored reply
never in the prefix), only answers --code-return would send back; the arms' flags parsed from smoke_l4 by tir4b's own parser; the
fork's reader latched as the live reader was at `</think>`; the read's pairs and stop conditions.

CPU only; the stand-in tokenizer and the fake box runner of test_code_check. With MIP_TOK (the 4B's tokenizer folder) and the stored
records of the PC layer's PY4 (a) chunk 01 (W, default C:/Users/xenod/mip-work): both arms end to end against the fake llama-server."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

from scripts.pc import py4d_fork as F
from tools.igc import code_check as CC
from tools.test_code_check import BOX, CLOSE, PROMPT, QUESTION, TOK, record, row
from tools.test_igc_tir4b import IDS as T_IDS, TOK as T_TOK
from tools.test_mip_channel import PROMPT as CH_PROMPT

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))   # py4e_followup and py4e_final_prep import their siblings by name
TOK_DIR = os.environ.get('MIP_TOK', '')
HAVE_TOK = bool(TOK_DIR) and (Path(TOK_DIR) / 'tokenizer.json').exists()
WORK = Path(os.environ.get('W', 'C:/Users/xenod/mip-work'))
STORED = WORK / 'bed4' / 'fp-py4a2-01' / 'py4a'
REPLY = "\n\n[ANSWER]\nassert f('abc', 1) == 'cab'\n[/ANSWER]"


def stored(text, finish='stop', right=False, events=()):
    out = TOK.encode(text)
    return dict(id='cx-1', sample=0, prompt_ids=list(PROMPT), out_ids=out, spans=[]), \
        dict(id='cx-1', sample=0, text=text, finish=finish, right=right, events=list(events), tokens=len(out))


class Bank(unittest.TestCase):
    def test_a_false_reply_is_a_fork_cut_at_its_think_close(self):
        a, rec = stored('Rotate.\n</think>' + REPLY)
        f, why = F.fork_of(a, rec, row(), record(), CLOSE, TOK)
        self.assertEqual(why, 'fork')
        self.assertEqual(f['prefix_ids'][-1], CLOSE)
        self.assertEqual(f['prefix_ids'], a['out_ids'][:len(f['prefix_ids'])])
        self.assertNotIn("'cab'", TOK.decode(f['prefix_ids']))   # the stored reply is not in the prefix
        self.assertEqual(f['reply_tokens'], len(a['out_ids']) - len(f['prefix_ids']))
        self.assertEqual(f['category'], 'never touched by (a)')

    def test_the_last_think_close_and_no_other_answer(self):
        a, rec = stored('Rotate.\n</think>' + REPLY.replace("'cab'", BOX))
        self.assertEqual(F.fork_of(a, rec, row(), record(), CLOSE, TOK), (None, 'stands: equal'))
        a, rec = stored('Rotate.\n</think>\n\nI do not know.')
        self.assertEqual(F.fork_of(a, rec, row(), record(), CLOSE, TOK), (None, 'stands: no value read'))
        a, rec = stored('Rotate and rotate', finish='stuck')
        self.assertEqual(F.fork_of(a, rec, row(), record(), CLOSE, TOK), (None, 'finish stuck'))
        a, rec = stored('Rotate.\n</think>' + REPLY)
        self.assertEqual(F.fork_of(a, rec, row(), None, CLOSE, TOK), (None, 'no box record'))

    def test_the_category_from_the_thinking_events(self):
        step = dict(kind=CC.KIND, applied=True)
        steer = dict(kind='steered value', what=CC.KIND, done=True)
        a, rec = stored('Rotate.\n</think>' + REPLY, events=(step, steer))
        f, _ = F.fork_of(a, rec, row(), record(), CLOSE, TOK)
        self.assertEqual((f['category'], f['prefix_acted'], f['prefix_steer_done']),
                         ('reverted after a step back (box value steered)', True, True))
        self.assertEqual(F.category(True, False, False), 'step back, steer not done')
        self.assertEqual(F.category(False, False, True), 'closed on the box value')


def _write_dir(d, pairs):
    """An arm folder (records.json, ids.jsonl) from (ids line, record) pairs, as tir4b writes them."""
    d.mkdir(parents=True)
    (d / 'records.json').write_text(json.dumps([r for _, r in pairs]), encoding='utf-8')
    (d / 'ids.jsonl').write_text(''.join(json.dumps(a) + '\n' for a, _ in pairs), encoding='utf-8')


def _keyed(a, rec, key):
    a, rec = dict(a, id=key), dict(rec, id=key)
    return a, rec


class NotBanked(unittest.TestCase):
    """An answer whose stored ids cannot be cut into a fork (an empty reply, a second `</think>`, ids that do not decode to the stored
    text) is not banked and is listed with its reason; the rest of the bank goes on (the bank never aborts on one answer)."""

    def test_an_empty_reply_is_not_banked(self):
        a, rec = stored('Rotate.\n</think>' + REPLY)
        a['out_ids'] = TOK.encode('Rotate.\n</think>')          # the ids end at </think>: nothing after it
        self.assertEqual(F.fork_of(a, rec, row(), record(), CLOSE, None), (None, 'not banked: empty_reply'))

    def test_a_second_think_close_is_not_banked(self):
        a, rec = stored('Rotate.\n</think>\n\nmaybe\n</think>' + REPLY)
        self.assertEqual(a['out_ids'].count(CLOSE), 2)
        self.assertEqual(F.fork_of(a, rec, row(), record(), CLOSE, TOK), (None, 'not banked: second_think_close'))

    def test_ids_that_do_not_decode_to_the_text_are_not_banked(self):
        a, rec = stored('Rotate.\n</think>' + REPLY)
        a['out_ids'] = TOK.encode('Rotate again.\n</think>' + REPLY)
        self.assertEqual(F.fork_of(a, rec, row(), record(), CLOSE, TOK), (None, 'not banked: ids_text_mismatch'))

    def test_the_bank_goes_on_and_lists_what_it_did_not_bank(self):
        good = _keyed(*stored('Rotate.\n</think>' + REPLY), 'cx-1')
        empty = _keyed(*stored('Rotate.\n</think>' + REPLY), 'cx-2')
        empty[0]['out_ids'] = TOK.encode('Rotate.\n</think>')
        two = _keyed(*stored('Rotate.\n</think>\n\nmaybe\n</think>' + REPLY), 'cx-3')
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / 'fp-x' / 'py4a'
            _write_dir(d, [good, empty, two])
            rows = {k: dict(row(), id=k) for k in ('cx-1', 'cx-2', 'cx-3')}
            box = {k: record() for k in rows}
            forks, why, nb = F.build_bank([d], rows, box, CLOSE, None)
        self.assertEqual([f['id'] for f in forks], ['cx-1'])
        self.assertEqual(nb, [dict(key='cx-2#0', reason='empty_reply'), dict(key='cx-3#0', reason='second_think_close')])
        self.assertEqual(why['not banked: empty_reply, ended wrong'], 1)
        s = F.bank_summary(forks, why, nb)
        self.assertEqual(s['not_banked'], nb)
        self.assertEqual(s['not_banked_by_reason'], {'empty_reply': 1, 'second_think_close': 1})
        self.assertNotIn('not_banked', F.bank_summary(forks, why, []))   # a bank with none writes the summary as before

    def test_the_right_bank_goes_on_and_lists_what_it_did_not_bank(self):
        import py4e_followup as FU
        ev = [dict(kind=CC.KIND, applied=True, code_check={'program': 'f'}, stated="'cab'")]   # a value proved false: armed
        ok = stored('Rotate.\n</think>' + REPLY.replace("'cab'", BOX), right=True, events=ev)
        f, why = FU.right_fork_of(*ok, row(), record(), CLOSE, TOK, 'fp-x')
        self.assertEqual((why, f['id'], f['prefix_ids'][-1]), ('right, armed: fork', 'cx-1', CLOSE))
        a, rec = stored('Rotate.\n</think>' + REPLY.replace("'cab'", BOX), right=True, events=ev)
        a['out_ids'] = TOK.encode('Rotate.\n</think>')
        self.assertEqual(FU.right_fork_of(a, rec, row(), record(), CLOSE, None, 'fp-x'),
                         (None, 'right, armed, not banked: empty_reply'))
        a, rec = stored('Rotate.\n</think>\n\nmaybe\n</think>' + REPLY.replace("'cab'", BOX), right=True, events=ev)
        self.assertEqual(FU.right_fork_of(a, rec, row(), record(), CLOSE, TOK, 'fp-x'),
                         (None, 'right, armed, not banked: second_think_close'))
        a, rec = stored('Rotate.\n</think>' + REPLY.replace("'cab'", BOX), right=True, events=ev)
        a['out_ids'] = TOK.encode('Rotate again.\n</think>' + REPLY.replace("'cab'", BOX))
        self.assertEqual(FU.right_fork_of(a, rec, row(), record(), CLOSE, TOK, 'fp-x'),
                         (None, 'right, armed, not banked: ids_text_mismatch'))

    def test_outside_reads_the_reasons_beside_each_bank(self):
        import py4e_final_prep as P
        with tempfile.TemporaryDirectory() as t:
            room, right = Path(t) / 'bank-room.jsonl', Path(t) / 'bank-right.jsonl'
            room.write_text('', encoding='utf-8')
            right.write_text('', encoding='utf-8')
            room.with_suffix('.json').write_text(json.dumps(dict(forks=0, not_banked=[dict(key='cx-2#0', reason='empty_reply')])),
                                                 encoding='utf-8')
            right.with_suffix('.json').write_text(json.dumps(dict(forks=0)), encoding='utf-8')   # a summary with none
            self.assertEqual(P.not_banked_of([room, right, Path(t) / 'absent.jsonl']), {('cx-2', 0): 'empty_reply'})

    def test_outside_counts_every_refused_answer_armed_or_not(self):
        import py4e_final_prep as P
        recs = [dict(id='a', sample=0), dict(id='a', sample=1), dict(id='b', sample=0), dict(id='c', sample=0)]
        refused = {('a', 0): 'empty_reply', ('b', 0): 'second_think_close', ('c', 0): 'empty_reply'}
        banked = {('c', 0)}                                  # a key in a bank is not outside, whatever another bank said
        self.assertEqual(P.refused_outside(recs, banked, refused), {'empty_reply': 1, 'second_think_close': 1})


class Arms(unittest.TestCase):
    def test_flags_parsed_from_smoke_l4(self):
        F.use_tree(ROOT)
        a, flags, differ = F.arm_args(ROOT, 'py4a', 'm', 'http://x', 'o', 8105, 6, 2)
        d, flags_d, differ_d = F.arm_args(ROOT, 'py4d', 'm', 'http://x', 'o', 8105, 6, 2)
        self.assertTrue(a.code_check and not a.code_return and d.code_check and d.code_return)
        self.assertEqual(flags_d, flags + ['--code-return'])
        self.assertEqual(set(differ_d) - set(differ), {'code_return'})
        self.assertLessEqual(set(differ_d), F.KNOWN)
        arm = F.make_arm(d)
        self.assertTrue(arm.channel and arm.code_check and arm.code_return)

    def test_the_ban_arms(self):
        # PY4e (ruling 15): py4e = py4a + --code-ban, py4de = py4d + --code-ban, on the same runner
        F.use_tree(ROOT)
        a, flags, _ = F.arm_args(ROOT, 'py4a', 'm', 'http://x', 'o', 8105, 6, 2)
        d, flags_d, _ = F.arm_args(ROOT, 'py4d', 'm', 'http://x', 'o', 8105, 6, 2)
        e, flags_e, differ_e = F.arm_args(ROOT, 'py4e', 'm', 'http://x', 'o', 8105, 6, 2)
        de, flags_de, differ_de = F.arm_args(ROOT, 'py4de', 'm', 'http://x', 'o', 8105, 6, 2)
        self.assertEqual(flags_e, flags + ['--code-ban'])
        self.assertEqual(flags_de, flags_d + ['--code-ban'])
        self.assertTrue(F.make_arm(e).code_ban and not F.make_arm(e).code_return and F.make_arm(de).code_return)
        self.assertFalse(F.make_arm(a).code_ban)
        self.assertLessEqual(set(differ_de), F.KNOWN)

    def test_the_answer_act_arms(self):
        # PY4e on the answer acts: py4eal = ANTILOOP + --code-check --code-ban (smoke_l4.PY4E_AL), and its reference py4eal-ref at
        # the ban's cadence; make_arm carries every antiloop act (a dropped field would run an arm with no --answer-close)
        from tools.igc import tir4b
        F.use_tree(ROOT)
        smoke = F.smoke_module(ROOT)
        e, flags_e, _ = F.arm_args(ROOT, 'py4e', 'm', 'http://x', 'o', 8105, 6, 2)
        al, flags_al, differ_al = F.arm_args(ROOT, 'py4eal', 'm', 'http://x', 'o', 8105, 6, 2)
        self.assertEqual(flags_al, smoke.PY4E_AL.split())
        self.assertEqual(sorted(flags_al), sorted(flags_e + smoke.ANTILOOP_ACTS.split()))
        self.assertLessEqual(set(differ_al), F.KNOWN)
        arm = F.make_arm(al)
        want = dict(code_check=True, code_ban=True, code_return=False, answer_close=True, answer_rewind=2, guard_progress=True,
                    loop_close=True, early_cycle=True, shape_cap=1024, cover_cap=32768)
        self.assertEqual({k: getattr(arm, k) for k in want}, want)
        plain = F.make_arm(e)
        self.assertFalse(plain.answer_close or plain.loop_close or plain.answer_rewind or plain.early_cycle)
        # every flag the arm sets that is a field of tir4b's Arm reaches the Arm the runner builds (none dropped)
        fields = [k for k in differ_al if hasattr(tir4b.Arm(), k)]
        self.assertIn('answer_close', fields)
        self.assertEqual({k: getattr(arm, k) for k in fields}, {k: getattr(al, k) for k in fields})
        self.assertEqual(F.REFERENCE['py4eal'], 'py4eal-ref')
        F.check_identity('py4eal', al)
        F.check_identity('py4eal-ref', al)
        F.check_identity('py4e', e)
        for name, args in (('py4eal', e), ('py4eal-ref', e), ('py4e', al), ('py4e-ref', al)):
            with self.subTest(name):
                with self.assertRaises(SystemExit):   # the identity check: an arm's flags must be its own
                    F.check_identity(name, args)

    def test_the_reference_arms_parse_the_ban_arms_flags(self):
        # the reference of each ban arm runs the ban arm's own flags (so its arming and its cadence are the ban arm's code), the
        # ban's ids withheld by the rollout class, not by the flags
        F.use_tree(ROOT)
        for ban, ref in F.REFERENCE.items():
            b, flags_b, _ = F.arm_args(ROOT, ban, 'm', 'http://x', 'o', 8105, 6, 2)
            r, flags_r, _ = F.arm_args(ROOT, ref, 'm', 'http://x', 'o', 8105, 6, 2)
            self.assertEqual(flags_r, flags_b)
            self.assertTrue(F.make_arm(r).code_ban or getattr(F.make_arm(r), 'code_ban_read', False))   # PY4e's ban or PY4f's
            self.assertTrue(F.is_reference(ref) and not F.is_reference(ban))

    def test_the_step_backs_are_seeded(self):
        # the fork row carries no event before the cut: the applied step backs' stated values go to the rollout as events
        ev = [dict(kind='code output', applied=True, code_check='check', stated="'cab'"), dict(kind='code output', applied=False,
              stated="'x'"), dict(kind='steered value', stated="'y'")]
        self.assertEqual(F.step_backs(dict(events=ev)), [dict(kind='code output', code_check='check', stated="'cab'")])
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'fp-1' / 'py4a'
            p.mkdir(parents=True)
            (p / 'records.json').write_text(json.dumps([dict(id='q', sample=0, events=ev)]), encoding='utf-8')
            rows = F.seed_step_backs([dict(id='q', sample=0, chunk='fp-1')], tmp)
            self.assertEqual(rows[0]['prefix_step_backs'], F.step_backs(dict(events=ev)))
            with self.assertRaises(SystemExit):
                F.seed_step_backs([dict(id='q', sample=0, chunk='fp-1')], None)

    def test_the_latch_as_at_think_close_then_reopened_as_live(self):
        """A live reader that acted once, then a return (CodeCheck.reopened), allows one check act; the fork's reader, latched by
        latch_seeded, is in that state after the same return; a fork with no act in its thinking starts open, as live."""
        F.latch_seeded()
        from types import SimpleNamespace
        live = CC.CodeCheck(row()['question'], record(), check=True)
        live._commit(dict(what='step back and steer', check=True, key="'cab'"))
        rollout = SimpleNamespace(row=row(), arm=SimpleNamespace(code_box={'cx-1': record()}), _prefix_acted=True)
        fork = CC.for_rollout(rollout, check=True)
        self.assertEqual((fork.acted, fork.check_acts), (True, 1))
        for det in (live, fork):
            det.reopened()
        self.assertEqual((fork.acted, fork.check_acts), (live.acted, live.check_acts))
        rollout._prefix_acted = False
        self.assertFalse(CC.for_rollout(rollout, check=True).acted)


class Cadence(unittest.TestCase):
    """The reference of a ban arm (`py4e-ref`, `py4de-ref`) goes through the ban arm's own code: the same requests (one token a
    request in the reply exactly where the ban arm is armed) and the same seed path (seed + reseed + len(out)), with the ban's ids
    withheld: no CODE_BAN_BIAS id in its bias, no `code ban` event; each step that would have carried a ban kept apart."""
    REPLY = "\n\n[ANSWER]\nassert f('abc', 1) == 'bca'\n[/ANSWER]"
    FLAG = 'code_ban'   # CadenceRead runs the same tests with --code-ban-read

    def pair(self, think, rec=None):
        from tools.igc import tir4b
        out = []
        for cadence in (False, True):
            arm = tir4b.Arm(**{self.FLAG: True})
            arm.code_box = {'cx-1': rec if rec is not None else record()}
            r = F.fork_rollout_class(cadence)(row(), 0, CH_PROMPT, arm, T_IDS, T_TOK, seed=1)
            r.take(T_TOK.encode(think) + [T_IDS.think_close])
            out.append(r)
        return out

    def drive(self, ban, ref, text, after=None):
        """Both rollouts over the same tokens; per step (max_tokens, seed) of each and whether the ban arm's bias carried a ban."""
        from tools.igc import tir4b
        steps = []
        for n, ch in enumerate(text):
            if after is not None and n == after[0]:
                after[1](ban)
                after[1](ref)
            qb, qr = ban.request(), ref.request()
            sb, sr = (ban.seed + ban.reseed + len(ban.out)), (ref.seed + ref.reseed + len(ref.out))
            bb, br = ban.bias() or {}, ref.bias() or {}
            self.assertNotIn(tir4b.CODE_BAN_BIAS, br.values())
            steps.append(((qb[0], sb), (qr[0], sr), bool(bb)))
            tok = T_TOK.encode(ch)
            ban.take(tok)
            ref.take(tok)
        return steps

    def check_same(self, steps):
        for b, r, _ in steps:
            self.assertEqual(b, r)

    def test_armed_one_token_a_request_and_the_ban_withheld(self):
        ban, ref = self.pair("So f('abc', 1) == 'cab'.\n")
        steps = self.drive(ban, ref, self.REPLY)
        self.check_same(steps)
        self.assertTrue(all(b[0] == 1 for b, _, _ in steps))
        banned = sum(x for _, _, x in steps)
        self.assertGreater(banned, 0)
        self.assertEqual(len([e for e in ban.events if e['kind'] == CC.BAN_KIND]), banned)
        self.assertEqual([e for e in ref.events if e['kind'] == CC.BAN_KIND], [])
        self.assertEqual(len(ref.shadow_bans), banned)
        self.assertEqual({s['kind'] for s in ref.shadow_bans}, {F.SHADOW_KIND})
        self.assertFalse(any(s['chosen_in_ban'] for s in ref.shadow_bans))   # the box value's reply: no banned token taken
        self.assertEqual([s['at'] for s in ref.shadow_bans], [e['at'] for e in ban.events if e['kind'] == CC.BAN_KIND])
        self.assertEqual(ban.out, ref.out)

    def test_the_withheld_step_records_a_token_the_ban_would_have_removed(self):
        ban, ref = self.pair("So f('abc', 1) == 'cab'.\n")
        self.drive(ban, ref, "\n\n[ANSWER]\nassert f('abc', 1) == 'cab'")   # the false value: the ban arm's own token, as a replay
        self.assertTrue(any(s['chosen_in_ban'] for s in ref.shadow_bans))
        self.assertTrue(any(e['chosen_banned'] for e in ban.events if e['kind'] == CC.BAN_KIND))

    def test_not_armed_the_same_long_requests(self):
        for think, rec in (("So f('abc', 1) == 'bca'.\n", None),                    # nothing proved false
                           ("So f('abc', 1) == 'cab'.\n", record("{'a': 1}"))):     # a dict box: not armed
            with self.subTest(think=think):
                ban, ref = self.pair(think, rec)
                steps = self.drive(ban, ref, self.REPLY)
                self.check_same(steps)
                self.assertGreater(steps[0][0][0], 1)
                self.assertEqual(ref.shadow_bans, [])

    def test_the_answer_acts_at_the_fork(self):
        # py4eal and py4eal-ref from build_fork (which sets out, loop_floor and the phase after __init__): an answer loop in the
        # reply is rewound twice then closed in both, at the same steps; after the cue the ban arm bans the false value's next
        # token, the reference withholds the same step
        F.use_tree(ROOT)
        al, _, _ = F.arm_args(ROOT, 'py4eal', 'm', 'http://x', 'o', 8105, 6, 2)
        think = "So f('abc', 1) == 'cab'.\n"
        fork = dict(row(), sample=0, prompt_ids=list(CH_PROMPT), prefix_ids=T_TOK.encode(think) + [T_IDS.think_close],
                    prefix_spans=[], prefix_acted=False, prefix_step_backs=[])
        rs = []
        for cadence in (False, True):
            arm = F.make_arm(al)
            arm.code_box = {'cx-1': record()}
            rs.append(F.build_fork(fork, 0, 1, arm, T_IDS, T_TOK, F.fork_rollout_class(cadence)))
        ban, ref = rs
        text = "\n\n" + "{'cab'}\n" * 200
        for n, ch in enumerate(text):
            if any(e['kind'] == 'answer close' for e in ban.events):
                break
            for r in rs:
                self.assertEqual(r.request()[0], 1)
                r.bias()
                r.take(T_TOK.encode(ch))
        for r in rs:
            self.assertEqual([e['kind'] for e in r.events if e['kind'].startswith('answer')],
                             ['answer rewind', 'answer rewind', 'answer close'])
        self.assertEqual(ban.out, ref.out)
        steps = self.drive(ban, ref, "{'bca'}$\n")
        self.check_same(steps)
        self.assertTrue(any(x for _, _, x in steps))
        close = next(e['at'] for e in ban.events if e['kind'] == 'answer close')
        self.assertTrue(all(e['at'] >= close for e in ban.events if e['kind'] == CC.BAN_KIND))
        self.assertEqual(len(ref.shadow_bans), sum(x for _, _, x in steps))
        self.assertEqual((ban.finish, ref.finish), ('stop', 'stop'))

    def test_armed_only_after_a_return(self):
        # the thinking proved nothing false; a return's value proved false then arms both at the same step (key: code_returns)
        ban, ref = self.pair("So f('abc', 1) == 'bca'.\n")

        def ret(r):
            r.events.append(dict(kind=CC.RETURN_KIND, stated="'cab'"))
            r.code_returns += 1
        steps = self.drive(ban, ref, self.REPLY, after=(5, ret))
        self.check_same(steps)
        self.assertGreater(steps[0][0][0], 1)
        self.assertEqual(steps[5][0][0], 1)
        self.assertTrue(ref.shadow_bans and all(s['reply'] == 1 for s in ref.shadow_bans))


class ReadBan(unittest.TestCase):
    """read_ban: a ban arm against its reference, pairs (rule, reader), the stops, the bans per answer, the banned spellings read
    again against the box, what the reply wrote after a ban, where the first replies part."""

    def write(self, d, recs, verdicts, cut=(), cut_verdicts=None):
        d.mkdir(parents=True)
        (d / 'records.json').write_text(json.dumps(recs))
        (d / 'verdicts.json').write_text(json.dumps(verdicts))
        (d / 'cut').mkdir()
        (d / 'cut' / 'records.json').write_text(json.dumps(list(cut)))
        (d / 'cut' / 'verdicts.json').write_text(json.dumps(cut_verdicts or {}))

    def test_pairs_stops_and_after_a_ban(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            think = "So f('abc', 1) == 'cab'.\n</think>"   # the thinking proved a value false
            box_reply, false_reply = REPLY.replace("'cab'", BOX), REPLY

            def ban_ev(at, taken=False, banned=("'cab'",)):
                return dict(kind=CC.BAN_KIND, at=at, banned=list(banned), ids=1, chosen_banned=taken)
            # q: the ban arm writes the box value (a ban at step 3), the reference the false value (withheld at 3, its token taken)
            # r: both right, the ban arm's reply parts at step 1 where no ban stood (path noise); s: a ban on the box's spelling
            ref = [dict(id='q', sample=0, fork_arm='py4e-ref', right=False, finish='stop', text=think + false_reply, events=[],
                        shadow_bans=[dict(kind=F.SHADOW_KIND, at=13, reply=0, ids=1, spellings=1, chosen_in_ban=True)],
                        first_reply_ids=[1, 2, 3, 9, 9], fork_prefix_tokens=10),
                   dict(id='r', sample=0, fork_arm='py4e-ref', right=True, finish='stop', text=think + box_reply, events=[],
                        shadow_bans=[], first_reply_ids=[1, 2, 3], fork_prefix_tokens=10),
                   dict(id='s', sample=0, fork_arm='py4e-ref', right=False, finish='stop', text=think + false_reply, events=[],
                        shadow_bans=[], first_reply_ids=[1], fork_prefix_tokens=10)]
            ban = [dict(id='q', sample=0, fork_arm='py4e', right=True, finish='stop', text=think + box_reply,
                        events=[ban_ev(13)], first_reply_ids=[1, 2, 3, 4, 4], fork_prefix_tokens=10),
                   dict(id='r', sample=0, fork_arm='py4e', right=False, finish='stop', text=think + false_reply, events=[],
                        first_reply_ids=[1, 5, 3], fork_prefix_tokens=10),
                   dict(id='s', sample=0, fork_arm='py4e', right=False, finish='stop', text=think + false_reply,
                        events=[ban_ev(10, banned=(BOX,))], first_reply_ids=[1], fork_prefix_tokens=10)]
            self.write(tmp / 'ref', ref, {'q#0': dict(verdict='different'), 'r#0': dict(verdict='same'),
                                          's#0': dict(verdict='different')})
            self.write(tmp / 'ban', ban, {'q#0': dict(verdict='same'), 'r#0': dict(verdict='different'),
                                          's#0': dict(verdict='different')})
            rows = [dict(id=i, question=QUESTION, box=record(), prefix_step_backs=[]) for i in 'qrs']
            out = F.read_ban(tmp / 'ref', tmp / 'ban', rows)
            self.assertEqual(out['pairs'], 3)
            self.assertEqual((out['rule']['ban_only'], out['rule']['ref_only']), (1, 1))
            self.assertEqual(out['reader']['ban_only_ids'], ['q#0'])
            # r#0's ban answer carries no ban step: a draw (A8, PB-48), listed and in the sign test, not a stop
            self.assertEqual(out['stop']['a right answer turned wrong (rule)'], [])
            self.assertEqual(out['stop']['a right answer turned wrong (reader)'], [])
            self.assertEqual(out['right_to_wrong_no_ban_step']['rule'], ['r#0'])
            self.assertEqual(out['right_to_wrong_no_ban_step']['reader'], ['r#0'])
            self.assertEqual(out['rule']['ref_only_ids'], ['r#0'])   # the sign test's count is unchanged
            self.assertEqual(out['stop']['a banned spelling equal to the box value'], ['s#0'])
            self.assertEqual(out['stop']['a banned token taken (the bias not honoured)'], [])
            self.assertEqual(out['bans']['per_answer'], {'0': 1, '1': 2})
            self.assertEqual(out['bans']['answers'], dict(answers=2, questions=2))
            self.assertEqual(out['after_ban']['ban']['the box value'], dict(replies=1, answers=1, questions=1))
            self.assertEqual(out['after_ban']['ref']['a value proved false (past the ban)'], dict(replies=1, answers=1, questions=1))
            self.assertEqual(out['withheld']['token_in_ban'], dict(steps=1, answers=1, questions=1))
            p = out['parting']
            self.assertEqual(p['parted at a step that carried the ban']['ids'], ['q#0'])
            self.assertEqual(p['parted before the first ban (path noise)']['ids'], ['r#0'])
            self.assertEqual(p['identical first reply']['ids'], ['s#0'])
            self.assertEqual(out['arming_differs_before_parting'], ['s#0'])   # the ban stood where the reference withheld none
            self.assertNotIn("'cab'", json.dumps(out))   # ids and counts only, never a value
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_two_forks_of_one_question_each_read_with_its_own_step_backs(self):
        # a bank with two forks of one question (samples 0 and 1); only fork 0's thinking before the cut stepped back on 'cab'. Each
        # fork's answers are read with its own prefix_step_backs (the record's orig_key), never with the last bank row of the question
        tmp = Path(tempfile.mkdtemp())
        try:
            think = 'Rotate.\n</think>'   # the thinking itself proves nothing false: only the seeded step back does
            shadow = [dict(kind=F.SHADOW_KIND, at=13, reply=0, ids=1, spellings=1, chosen_in_ban=False)]

            def rec(sample, fork, arm, sb):
                return dict(id='q', sample=sample, orig_key=f'q#{fork}', fork_sample=fork, fork_arm=arm, right=False, finish='stop',
                            text=think + REPLY, events=[], shadow_bans=sb, first_reply_ids=[1], fork_prefix_tokens=10)
            ref = [rec(0, 0, 'py4eal-ref', shadow), rec(2, 1, 'py4eal-ref', shadow)]
            ban = [rec(0, 0, 'py4eal', []), rec(2, 1, 'py4eal', [])]
            v = {'q#0': dict(verdict='different'), 'q#2': dict(verdict='different')}
            self.write(tmp / 'ref', ref, v)
            self.write(tmp / 'ban', ban, v)
            step = dict(kind=CC.KIND, code_check='check', stated="'cab'")
            rows = [dict(id='q', sample=0, question=QUESTION, box=record(), prefix_step_backs=[step]),
                    dict(id='q', sample=1, question=QUESTION, box=record(), prefix_step_backs=[])]
            out = F.read_ban(tmp / 'ref', tmp / 'ban', rows)
            self.assertEqual(out['after_ban']['ref'], {
                'a value proved false (past the ban)': dict(replies=1, answers=1, questions=1),
                'another false value': dict(replies=1, answers=1, questions=1)})
            self.assertNotIn("'cab'", json.dumps(out))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_a_right_answer_turned_wrong_stops_only_with_a_ban_step(self):
        # read rules addendum A8 (2026-12-16; PB-48, the A/A: with answers in flight a pair is two draws): a right answer of the
        # reference turned wrong in the ban arm stops only when the ban arm's answer carries a ban step (a `code ban` event: a ban
        # built and applied); one with none is listed apart and stays in the sign test; a placeholder (no record, its ban steps
        # unknown) stays on the stop side. The same for the length-wrong variants.
        tmp = Path(tempfile.mkdtemp())
        try:
            think = "So f('abc', 1) == 'cab'.\n</think>"
            box_reply, false_reply = REPLY.replace("'cab'", BOX), REPLY
            ban_ev = dict(kind=CC.BAN_KIND, at=13, banned=["'cab'"], ids=1, chosen_banned=False)

            def rec(i, arm, reply, right, finish='stop', events=()):
                return dict(id=i, sample=0, fork_arm=arm, right=right, finish=finish, text=think + reply, events=list(events),
                            shadow_bans=[], first_reply_ids=[1], fork_prefix_tokens=10)
            ref = [rec(i, 'py4e-ref', box_reply, True) for i in 'abcde']
            ban = [rec('a', 'py4e', false_reply, False, events=[ban_ev]),            # wrong, a ban step: stop
                   rec('b', 'py4e', false_reply, False),                             # wrong, no ban step: a draw
                   rec('c', 'py4e', box_reply, True, 'length', events=[ban_ev]),     # right but `length`, a ban step: stop (length)
                   rec('d', 'py4e', box_reply, True, 'length'),                      # right but `length`, no ban step: a draw (length)
                   F.no_record_record('e#0', 'py4e', 3)]                             # no record: ban steps unknown, stop side
            v = lambda recs: {f'{x["id"]}#0': dict(verdict='same') for x in recs if x['right']}   # noqa: E731
            self.write(tmp / 'ref', ref, v(ref))
            self.write(tmp / 'ban', ban, v(ban))
            rows = [dict(id=i, question=QUESTION, box=record(), prefix_step_backs=[]) for i in 'abcde']
            out = F.read_ban(tmp / 'ref', tmp / 'ban', rows)
            for name in ('rule', 'reader'):
                self.assertEqual(out[name]['ref_only_ids'], ['a#0', 'b#0', 'e#0'])   # the sign test counts every one
                self.assertEqual(out['stop'][f'a right answer turned wrong ({name})'], ['a#0', 'e#0'])
                self.assertEqual(out['right_to_wrong_no_ban_step'][name], ['b#0'])
                self.assertEqual(out['length_wrong'][name]['ref_only_ids'], ['a#0', 'b#0', 'c#0', 'd#0', 'e#0'])
                self.assertEqual(out['stop'][f'a right answer turned wrong ({name}, length wrong)'], ['a#0', 'c#0', 'e#0'])
                self.assertEqual(out['right_to_wrong_no_ban_step'][f'{name}, length wrong'], ['b#0', 'd#0'])
            self.assertNotIn("'cab'", json.dumps(out))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_the_answer_acts_apart_and_a_close_on_a_value_proved_false(self):
        # py4eal: the answers an answer close ended are reported apart (they finish `stop`); an answer close whose value is one
        # proved false is a stop condition of the ban arm (the ban must hold after the cue); the reference's is data
        from tools.igc import tir4b
        tmp = Path(tempfile.mkdtemp())
        try:
            think = "So f('abc', 1) == 'cab'.\n</think>\n\n{'cab'}\n" + tir4b.ANSWER_CLOSE
            box_reply, false_reply = "{" + BOX + "}$\n", "{'cab'}$\n"
            close, rew = dict(kind='answer close', at=20), dict(kind='answer rewind', at=15)

            def rec(i, arm, reply, right, events):
                return dict(id=i, sample=0, fork_arm=arm, right=right, finish='stop', text=think + reply, events=events,
                            first_reply_ids=[1], fork_prefix_tokens=10, shadow_bans=[])
            ref = [rec('q', 'py4eal-ref', false_reply, False, [rew, close]), rec('r', 'py4eal-ref', box_reply, True, [close]),
                   rec('s', 'py4eal-ref', box_reply, True, [])]
            ban = [rec('q', 'py4eal', box_reply, True, [rew, close]), rec('r', 'py4eal', false_reply, False, [close]),
                   rec('s', 'py4eal', box_reply, True, [])]
            v = lambda recs: {f'{x["id"]}#0': dict(verdict='same' if x['right'] else 'different') for x in recs}   # noqa: E731
            self.write(tmp / 'ref', ref, v(ref))
            self.write(tmp / 'ban', ban, v(ban))
            rows = [dict(id=i, question=QUESTION, box=record(), prefix_step_backs=[]) for i in 'qrs']
            out = F.read_ban(tmp / 'ref', tmp / 'ban', rows)
            self.assertEqual(out['stop']['ban: an answer close that ended on a value proved false'], ['r#0'])
            acts = out['answer_acts']
            self.assertEqual(acts['ban']['answer close']['answers'], 2)
            self.assertEqual(acts['ban']['answer close']['questions'], 2)
            self.assertEqual(acts['ban']['answer close']['rule'], 1)
            self.assertEqual(acts['ban']['answer close']['reader'], 1)
            self.assertEqual(acts['ban']['answer close']['after'], {'the box value': 1, 'a value proved false (past the ban)': 1})
            self.assertEqual(acts['ban']['answer rewind']['answers'], 1)
            self.assertEqual(acts['ref']['answer close']['after'], {'the box value': 1, 'a value proved false (past the ban)': 1})
            self.assertEqual(acts['ref']['answer close']['finish'], {'stop': 2})
            self.assertNotIn("'cab'", json.dumps(out))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class ReadBanArms(unittest.TestCase):
    """PY4f (`--code-ban-read`, smoke_l4.PY4F_AL) on the same runner: py4fal = PY4E_AL with --code-ban-read in place of --code-ban,
    its reference py4fal-ref at the ban's cadence (the same flags, the CodeBanRead ban computed and withheld)."""

    def test_the_read_ban_arm_and_its_reference(self):
        from tools.igc import tir4b
        F.use_tree(ROOT)
        smoke = F.smoke_module(ROOT)
        fal, flags_f, differ_f = F.arm_args(ROOT, 'py4fal', 'm', 'http://x', 'o', 8105, 6, 2)
        ref, flags_r, _ = F.arm_args(ROOT, 'py4fal-ref', 'm', 'http://x', 'o', 8105, 6, 2)
        eal, flags_e, _ = F.arm_args(ROOT, 'py4eal', 'm', 'http://x', 'o', 8105, 6, 2)
        self.assertEqual(flags_f, smoke.PY4F_AL.split())
        self.assertEqual(flags_r, flags_f)
        # PY4F_AL is PY4E_AL with the one flag swapped (what py4f_fork.sh checks in the frozen tree)
        self.assertEqual(sorted(flags_f), sorted(['--code-ban-read' if f == '--code-ban' else f for f in flags_e]))
        self.assertLessEqual(set(differ_f), F.KNOWN)
        self.assertEqual(F.REFERENCE['py4fal'], 'py4fal-ref')
        self.assertTrue(F.is_reference('py4fal-ref') and not F.is_reference('py4fal'))
        arm = F.make_arm(fal)
        self.assertTrue(arm.code_ban_read and not arm.code_ban and arm.code_check and arm.answer_close and not arm.code_return)
        self.assertFalse(getattr(F.make_arm(eal), 'code_ban_read', False))
        fields = [k for k in differ_f if hasattr(tir4b.Arm(), k)]
        self.assertEqual({k: getattr(arm, k) for k in fields}, {k: getattr(fal, k) for k in fields})
        F.check_identity('py4fal', fal)
        F.check_identity('py4fal-ref', ref)
        for name, args in (('py4fal', eal), ('py4fal-ref', eal), ('py4eal', fal), ('py4eal-ref', fal), ('py4e', fal)):
            with self.subTest(name):
                with self.assertRaises(SystemExit):
                    F.check_identity(name, args)

    def test_a_read_ban_run_seeds_the_step_backs(self):
        # an older bank (no prefix_step_backs) and no --work: a py4fal run stops, as a py4eal run does, before anything runs
        tmp = Path(tempfile.mkdtemp())
        try:
            bank = tmp / 'bank.jsonl'
            bank.write_text(json.dumps(dict(id='q', sample=0, chunk='fp-1')) + '\n', encoding='utf-8')
            for arm in ('py4eal', 'py4fal', 'py4fal-ref'):
                with self.subTest(arm):
                    with self.assertRaisesRegex(SystemExit, 'prefix_step_backs'):   # the seeding's stop, not the parser's
                        F.main(['run', '--tree', str(ROOT), '--model', 'm', '--server', 'http://x', '--bank', str(bank),
                                '--out', str(tmp / arm), '--arm', arm, '--dry'])
            plan = F.main(['run', '--tree', str(ROOT), '--model', 'm', '--server', 'http://x', '--bank', str(bank),
                           '--out', str(tmp / 'py4a'), '--arm', 'py4a', '--dry'])
            self.assertEqual(plan['arm'], 'py4a')   # no ban: nothing to seed
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


@unittest.skipUnless(shutil.which('sh'), 'no sh')
class Py4fForkScript(unittest.TestCase):
    """scripts/pc/py4f_fork.sh refuses before any check of the machine: a mode in the environment, a mode, a SHA, a SET or a bank
    not as its usage states; and it parses (sh -n). No engine, no GPU."""
    SCRIPT = str(ROOT / 'scripts' / 'pc' / 'py4f_fork.sh')
    SHA = 'a' * 40

    def run_sh(self, *args, env=None):
        e = {k: v for k, v in os.environ.items() if k not in ('DRY', 'GO')}
        e.update(env or {})
        return subprocess.run([shutil.which('sh'), self.SCRIPT, *args], capture_output=True, text=True, env=e, timeout=60)

    def test_it_parses(self):
        self.assertEqual(subprocess.run([shutil.which('sh'), '-n', self.SCRIPT], capture_output=True).returncode, 0)

    def test_refusals(self):
        for args, env, want in ((('--dry', self.SHA, 's', 'b.jsonl'), {'DRY': '1'}, 'set in the environment'),
                                (('dry', self.SHA, 's', 'b.jsonl'), None, 'usage'),
                                (('--dry', 'abc', 's', 'b.jsonl'), None, 'full commit'),
                                (('--dry', self.SHA, 'a b', 'b.jsonl'), None, 'plain name'),
                                (('--dry', self.SHA, 's'), None, 'no bank'),
                                (('--dry', self.SHA, 's', 'b.json'), None, '.jsonl')):
            with self.subTest(args=args):
                r = self.run_sh(*args, env=env)
                self.assertEqual(r.returncode, 1)
                self.assertIn(want, r.stdout)

    def test_the_tree_is_checked_first(self):
        r = self.run_sh('--dry', self.SHA, 's', 'b.jsonl')
        self.assertEqual(r.returncode, 1)
        self.assertIn('is not at', r.stdout)


class CadenceRead(Cadence):
    """The Cadence tests again with --code-ban-read (CodeBanRead) in place of --code-ban: the reference withholds at the same steps,
    the same requests and seeds; and the harness counters of the PY4f arms (the false side's 'unknown' slots, the ban's time)."""
    FLAG = 'code_ban_read'

    def test_the_read_ban_is_the_class_armed(self):
        ban, ref = self.pair("So f('abc', 1) == 'cab'.\n")
        self.drive(ban, ref, "\n\n[ANSWER]\nassert f('abc', 1) == ")
        for r in (ban, ref):
            self.assertIsInstance(r.code_ban_state(), CC.CodeBanRead)

    def test_unknown_on_the_false_side_is_counted_per_step(self):
        # the slot `<false value> #`: the walk does not decide a comment after a whole value, so the value proved false is
        # 'unknown' there and brings no ban; the step is counted (its place, its reply, how many values) in both arms, and changes
        # no request (the reply is a replay: the ban arm takes the stored tokens)
        ban, ref = self.pair("So f('abc', 1) == 'cab'.\n")
        steps = self.drive(ban, ref, "\n\n[ANSWER]\nassert f('abc', 1) == 'cab' # x")
        self.check_same(steps)
        for r in (ban, ref):
            self.assertTrue(r.ban_read_unknown)
            self.assertTrue(all(set(u) == {'at', 'reply', 'values'} and u['values'] >= 1 for u in r.ban_read_unknown))
        self.assertEqual(ban.ban_read_unknown, ref.ban_read_unknown)
        # only the steps at and after the comment's `#` are undecided
        self.assertGreaterEqual(min(u['at'] for u in ban.ban_read_unknown), len(ban.out) - len(' x'))

    def test_the_ban_time_per_armed_step(self):
        ban, ref = self.pair("So f('abc', 1) == 'cab'.\n")
        steps = self.drive(ban, ref, self.REPLY)
        for r in (ban, ref):
            self.assertEqual(len(r.ban_step_ms), len(steps))
            self.assertTrue(all(isinstance(t, float) and t >= 0 for t in r.ban_step_ms))

    def test_a_step_over_the_bias_cap_is_withheld_by_neither(self):
        # the ban arm declines a ban that would pass BIAS_MAX (no event); the reference then records no withheld step there either
        from unittest import mock
        from tools.igc import tir4b
        ban, ref = self.pair("So f('abc', 1) == 'cab'.\n")
        with mock.patch.object(tir4b, 'BIAS_MAX', 0):
            steps = self.drive(ban, ref, "\n\n[ANSWER]\nassert f('abc', 1) == 'cab'")
        self.check_same(steps)
        self.assertEqual([e for e in ban.events if e['kind'] == CC.BAN_KIND], [])
        self.assertEqual(ref.shadow_bans, [])


class ReadBanRead(unittest.TestCase):
    """read_ban on a PY4f pair (py4fal-ref, py4fal): the PY4e counters on the same `code ban` events (bans_not_false through the
    audit, chosen_banned, the reply classes after a ban), the false side's 'unknown' slots and the ban time per step, per fork."""

    def write(self, d, recs, verdicts):
        ReadBan.write(self, d, recs, verdicts)

    def recs(self, arm, unknown, ms, taken=False, banned=("'cab'",)):
        think = 'Rotate.\n</think>'
        ev = [] if F.is_reference(arm) else [dict(kind=CC.BAN_KIND, at=13, banned=list(banned), ids=1, chosen_banned=taken)]
        sb = [dict(kind=F.SHADOW_KIND, at=13, reply=0, ids=1, spellings=1, chosen_in_ban=taken)] if F.is_reference(arm) else []

        def rec(sample, fork, u):
            return dict(id='q', sample=sample, orig_key=f'q#{fork}', fork_sample=fork, fork_arm=arm, right=False, finish='stop',
                        text=think + REPLY, events=list(ev), shadow_bans=list(sb), first_reply_ids=[1], fork_prefix_tokens=10,
                        reference=F.is_reference(arm), ban_read_unknown=u, ban_step_ms=ms)
        return [rec(0, 0, unknown[0]), rec(2, 1, unknown[1])]

    def rows(self):
        step = dict(kind=CC.KIND, code_check='check', stated="'cab'")
        return [dict(id='q', sample=0, question=QUESTION, box=record(), prefix_step_backs=[step]),
                dict(id='q', sample=1, question=QUESTION, box=record(), prefix_step_backs=[])]

    def test_counters_per_fork(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            u0 = [dict(at=12, reply=0, values=1), dict(at=14, reply=0, values=2)]
            ref = self.recs('py4fal-ref', ([], u0), [0.5, 1.5])
            ban = self.recs('py4fal', (u0, []), [2.0, 4.0], banned=(BOX,))   # a banned spelling equal to the box value
            v = {'q#0': dict(verdict='different'), 'q#2': dict(verdict='different')}
            self.write(tmp / 'ref', ref, v)
            self.write(tmp / 'ban', ban, v)
            out = F.read_ban(tmp / 'ref', tmp / 'ban', self.rows())
            self.assertEqual(out['arms'], dict(ref='py4fal-ref', ban='py4fal'))
            self.assertEqual(out['pairs'], 2)
            self.assertEqual(out['stop']['a banned spelling equal to the box value'], ['q#0', 'q#2'])
            self.assertEqual(out['audit']['wrong']['bans_not_false'], 2)
            self.assertEqual(out['ban_read_unknown']['ban'], dict(steps=2, values=3, answers=1, questions=1,
                                                                  per_answer={'0': 1, '2': 1}, ids=['q#0']))
            self.assertEqual(out['ban_read_unknown']['ref'], dict(steps=2, values=3, answers=1, questions=1,
                                                                  per_answer={'0': 1, '2': 1}, ids=['q#2']))
            t = out['ban_step_ms']['ban']
            self.assertEqual((t['steps'], t['max'], t['median']), (4, 4.0, 3.0))
            self.assertNotIn("'cab'", json.dumps(out))
            self.assertNotIn(BOX, json.dumps(out))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_chosen_banned_and_the_reply_class_per_fork(self):
        # fork 0's thinking stepped back on 'cab' (its own prefix_step_backs); fork 1's did not: the after-ban class of each reply is
        # read with its own fork's values (orig_key), never the last bank row of the question
        tmp = Path(tempfile.mkdtemp())
        try:
            ref = self.recs('py4fal-ref', ([], []), [1.0], taken=True)
            ban = self.recs('py4fal', ([], []), [1.0], taken=True)
            v = {'q#0': dict(verdict='different'), 'q#2': dict(verdict='different')}
            self.write(tmp / 'ref', ref, v)
            self.write(tmp / 'ban', ban, v)
            out = F.read_ban(tmp / 'ref', tmp / 'ban', self.rows())
            self.assertEqual(out['stop']['a banned token taken (the bias not honoured)'], ['q#0', 'q#2'])
            self.assertEqual(out['withheld']['token_in_ban'], dict(steps=2, answers=2, questions=1))
            # the ban arm's events carry 'cab' as banned, so both of its replies read it as proved false; the reference has no banned
            # spellings: fork 0 reads 'cab' as false from its own step back, fork 1 does not
            self.assertEqual(out['after_ban']['ref'], {
                'a value proved false (past the ban)': dict(replies=1, answers=1, questions=1),
                'another false value': dict(replies=1, answers=1, questions=1)})
            self.assertEqual(out['after_ban']['ban'], {
                'a value proved false (past the ban)': dict(replies=2, answers=2, questions=1)})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_absent_is_not_zero_and_a_mixed_pair_is_refused(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            ref = self.recs('py4eal-ref', ([], []), [1.0])
            ban = self.recs('py4eal', ([], []), [1.0])
            for x in ref + ban:   # a PY4e record of a tree before the counters: no field at all
                del x['ban_read_unknown'], x['ban_step_ms']
            v = {'q#0': dict(verdict='different'), 'q#2': dict(verdict='different')}
            self.write(tmp / 'ref', ref, v)
            self.write(tmp / 'ban', ban, v)
            out = F.read_ban(tmp / 'ref', tmp / 'ban', self.rows())
            self.assertEqual(out['ban_read_unknown'], dict(ref=None, ban=None))
            self.assertEqual(out['ban_step_ms'], dict(ref=None, ban=None))
            fal = self.recs('py4fal', ([], []), [1.0])
            self.write(tmp / 'fal', fal, v)
            with self.assertRaises(ValueError):   # a PY4e reference against the PY4f arm: not its pair
                F.read_ban(tmp / 'ref', tmp / 'fal', self.rows())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class Read(unittest.TestCase):
    def test_segments_and_the_sign_test(self):
        ret = dict(kind='code answer returned')
        act = dict(kind=CC.KIND, applied=True, code_check='check')
        self.assertEqual(F.segments(dict(prefix_acted=True, events=[ret, act, ret])), ([1, 1, 0], 2))
        self.assertEqual(F.segments(dict(prefix_acted=True, events=[act, ret])), ([2, 0], 1))   # two acts before one conclusion
        self.assertAlmostEqual(F.sign_p(5, 0), 1 / 32)
        self.assertEqual(F.sign_p(0, 0), 1.0)
        # the reader reads replies only: a stuck answer (no `</think>`) is never missing a verdict, a reply with none is
        recs = [dict(id='q', sample=0, text='t</think>r'), dict(id='s', sample=0, text='looping')]
        self.assertEqual(F.missing(recs, {}, [dict(id='q', sample='0r1')], {}), dict(py4a=1, py4d=0, cut=1))
        self.assertEqual(F.missing(recs, {'q#0': {}}, [], {}), dict(py4a=0, py4d=0, cut=0))

    def test_read_pairs_and_stops(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            a, d = tmp / 'py4a', tmp / 'py4d'
            for p in (a, d, d / 'cut'):
                p.mkdir(parents=True)
            ret = dict(kind='code answer returned')
            A = [dict(id='q', sample=0, right=False, events=[], first_reply_sha='x'),
                 dict(id='r', sample=0, right=True, events=[], first_reply_sha='y')]
            D = [dict(id='q', sample=0, right=True, events=[ret], first_reply_sha='x', prefix_acted=True, prefix_steer_done=True),
                 dict(id='r', sample=0, right=True, events=[], first_reply_sha='z')]
            cut = [dict(id='q', sample='0r1', right=False, text='</think>w')]
            (a / 'records.json').write_text(json.dumps(A))
            (d / 'records.json').write_text(json.dumps(D))
            (d / 'cut' / 'records.json').write_text(json.dumps(cut))
            (a / 'verdicts.json').write_text(json.dumps({'q#0': dict(verdict='different'), 'r#0': dict(verdict='same')}))
            (d / 'verdicts.json').write_text(json.dumps({'q#0': dict(verdict='same'), 'r#0': dict(verdict='same')}))
            (d / 'cut' / 'verdicts.json').write_text(json.dumps({'q#0r1': dict(verdict='same')}))
            out = F.read(a, d)
            self.assertEqual((out['rule']['py4d_only'], out['rule']['py4a_only']), (1, 0))
            self.assertEqual(out['reader']['py4d_only_ids'], ['q#0'])
            self.assertEqual(out['stop']["a return on a reply the reader calls the gold's (misread)"], ['q#0r1'])
            self.assertEqual(out['first_reply_identical'], 1)
            self.assertEqual(out['right_by_class'], dict(py4a=dict(model_own=1), py4d=dict(guided_by_software=1, model_own=1)))
            self.assertEqual(out['missing_verdicts'], dict(py4a=0, py4d=0, cut=0))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class PerReturn(unittest.TestCase):
    """Each return of the py4d arm: (a) the reopened thinking stated an output, (b) the check act after it, (c) the next reply's
    value against the value sent back and the box value; split by the record's own category; the re-armed count only as recorded."""
    RET = "\nf('abc', 1) != 'cab'.\n"
    STEP = dict(kind=CC.KIND, applied=True, code_check='check')

    def rec(self, text, events, sample=0, finish='stop', category='reverted after a step back (box value steered)'):
        return dict(id='cx-1', sample=sample, text=text, events=events, finish=finish, category=category, right=False)

    def ret(self, n):
        return dict(kind='code answer returned', fact="f('abc', 1) != 'cab'.", returns=n)

    def test_two_returns_then_the_box_value(self):
        text = ('Rotate.' + self.RET + "So f('abc', 1) == 'cab'.\n" + "\nf('abc', 1) != 'cab'.\n" +
                "Then f('abc', 1) == 'bca'.\n</think>\n\n[ANSWER]\nassert f('abc', 1) == 'bca'\n[/ANSWER]")
        rec = self.rec(text, [self.ret(1), self.ret(2), self.STEP])
        cut = {'cx-1#0r1': dict(text='</think>' + REPLY), 'cx-1#0r2': dict(text='</think>' + REPLY)}
        got = F.per_return(rec, cut, record(), QUESTION)
        self.assertEqual([g['stated'] for g in got], ['read: another value', 'acted on'])
        self.assertEqual([g['check_act'] for g in got], ['none', 'step back'])
        self.assertEqual([g['next_reply'] for g in got], ['the same false value', 'the box value'])

    def test_another_false_value_and_stuck(self):
        text = 'Rotate.' + self.RET + 'Hmm, nothing more.\n</think>' + REPLY.replace("'cab'", "'xyz'")
        got = F.per_return(self.rec(text, [self.ret(1)]), {'cx-1#0r1': dict(text='</think>' + REPLY)}, record(), QUESTION)
        self.assertEqual((got[0]['stated'], got[0]['check_act'], got[0]['next_reply']), ('none read', 'none', 'another false value'))
        stuck = self.rec('Rotate.' + self.RET + 'loop loop loop', [self.ret(1)], finish='stuck')
        got = F.per_return(stuck, {'cx-1#0r1': dict(text='</think>' + REPLY)}, record(), QUESTION)
        self.assertEqual(got[0]['next_reply'], 'stuck (no reply)')
        unread = self.rec('Rotate.' + self.RET + 'Done.\n</think>\n\nI do not know.', [self.ret(1)])
        got = F.per_return(unread, {}, record(), QUESTION)
        self.assertEqual(got[0]['next_reply'], 'no readable value')
        self.assertEqual(F.per_return(self.rec('Rotate.\n</think>' + REPLY, []), {}, record(), QUESTION), [])

    def test_aggregate_by_category_and_the_re_armed_count(self):
        text = 'Rotate.' + self.RET + 'Hmm.\n</think>' + REPLY.replace("'cab'", BOX)
        recs = [self.rec(text, [self.ret(1)]), self.rec(text, [self.ret(1)], sample=1, category='never touched by (a)')]
        cut = {'cx-1#0r1': dict(text='</think>' + REPLY), 'cx-1#1r1': dict(text='</think>' + REPLY)}
        out = F.returns_read(recs, cut, {'cx-1': record()}, {'cx-1': QUESTION})
        self.assertEqual(out['all']['returns'], 2)
        self.assertEqual(out['all']['next_reply'], {'the box value': dict(returns=2, questions=1)})
        self.assertEqual(out['by_category']['never touched by (a)']['returns'], 1)
        self.assertEqual(out['by_category']['never touched by (a)']['answers'], 1)
        self.assertIsNone(F.rearmed(recs)['count'])   # nothing recorded: never inferred
        recs[0]['code_reader_counts'] = {'re-armed: one check act after a return': 1, 'returns seen': 1}
        self.assertEqual(F.rearmed(recs)['count'], 1)



from tools.igc.free_port import free_port as _free_port   # below the ephemeral range, checked by a bind (LANTA job 6811778)


@unittest.skipUnless(HAVE_TOK and (STORED / 'ids.jsonl').exists(), 'MIP_TOK names no tokenizer folder, or no stored PY4 (a) records')
class EndToEnd(unittest.TestCase):
    """Both arms on the smoke forks (chunk 01's reverted answers) against the fake llama-server, which replays the stored text: after
    a return its cursor goes back by the tokens cut and replays on, so the count of returns is the replay's, not a model's (asserted:
    at least one, at most ROUTE_RETURNS, every cut reply kept); py4a never returns. What the model writes after a return is a live question: this exercises the harness, not the model."""
    KEYS = ['py2gen-44#0', 'py2gen-159#0']

    def test_arms(self):
        tmp = Path(tempfile.mkdtemp())
        port, mport = _free_port(), _free_port()
        srv = None
        try:
            rows = WORK / 'modules-cpu' / 'py2' / 'bed-py3-01.jsonl'
            bank = tmp / 'bank.jsonl'
            env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONIOENCODING='utf-8')
            subprocess.run([sys.executable, str(ROOT / 'scripts' / 'pc' / 'py4d_fork.py'), 'bank', '--tree', str(ROOT), '--model', TOK_DIR,
                            '--arm-dirs', str(STORED), '--rows', str(rows), '--box', str(WORK / 'modules-cpu' / 'py4' / 'box.json'),
                            '--bank', str(bank), '--only', *self.KEYS], check=True, env=env, cwd=str(ROOT), capture_output=True)
            srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK_DIR,
                                    '--ids', str(STORED / 'ids.jsonl'), '--port', str(port), '--channel', f'127.0.0.1:{mport}',
                                    '--wait-ms', '1000', '--did'], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.STDOUT)
            for _ in range(200):
                try:
                    urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=1)
                    break
                except OSError:
                    time.sleep(0.2)
            reports = {}
            for arm in ('py4a', 'py4d'):
                res = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'pc' / 'py4d_fork.py'), 'run', '--tree', str(ROOT),
                                      '--model', TOK_DIR, '--server', f'http://127.0.0.1:{port}', '--bank', str(bank),
                                      '--out', str(tmp / arm), '--arm', arm, '--samples', '1', '--live', '2',
                                      '--channel-port', str(mport)], env=env, cwd=str(ROOT), capture_output=True, text=True,
                                     timeout=600)
                self.assertEqual(res.returncode, 0, res.stdout[-2000:] + res.stderr[-3000:])
                reports[arm] = json.loads((tmp / arm / 'report.json').read_text(encoding='utf-8'))
            self.assertEqual(reports['py4a']['returns'], {'0': 2})
            self.assertEqual(reports['py4a']['cut_replies'], 0)
            returns = {int(k): v for k, v in reports['py4d']['returns'].items()}
            self.assertEqual(sum(returns.values()), 2)
            self.assertFalse(set(returns) - {1, 2})   # at least one return each, never past ROUTE_RETURNS
            self.assertEqual(reports['py4d']['cut_replies'], sum(k * v for k, v in returns.items()))   # every cut reply kept
            recs = json.loads((tmp / 'py4d' / 'records.json').read_text(encoding='utf-8'))
            for r in recs:
                self.assertEqual(r['finish'], 'stop')
                self.assertTrue(r['prefix_acted'])
            out = F.read(tmp / 'py4a', tmp / 'py4d')
            self.assertEqual(out['stop']['more than ROUTE_RETURNS (2) returns'], [])
            self.assertEqual(out['stop']['more than one check act between two conclusions'], [])
        finally:
            if srv is not None:
                srv.kill()
                srv.wait()
            shutil.rmtree(tmp, ignore_errors=True)


TREE = Path(os.environ.get('PY4D_TREE', str(WORK / 'run-859c79c')))


@unittest.skipUnless(HAVE_TOK and (STORED / 'ids.jsonl').exists() and (TREE / 'tools' / 'igc' / 'tir4b.py').exists(),
                     'MIP_TOK, the stored PY4 (a) records or the frozen tree is missing')
class EndToEndFrozen(unittest.TestCase):
    """The run as the GPU stage runs it: the frozen tree (--tree run-859c79c, tir4b imported from it), one smoke fork, against the
    fake llama-server fed only the stored tail after `</think>` (so the replayed reply is the stored one, at the fork's cut). py4a
    writes exactly that reply and stands; py4d writes the same first reply (same hash), returns it, keeps the cut reply, and puts the
    return line right after the prefix's thinking. What follows the return is replay, not a model, and is not asserted."""
    KEY = 'py2gen-44#0'

    def test_frozen_tree_at_the_cut(self):
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        tmp = Path(tempfile.mkdtemp())
        port, mport = _free_port(), _free_port()
        srv = None
        try:
            env = dict(os.environ, PYTHONPATH=str(TREE), PYTHONIOENCODING='utf-8')
            bank = tmp / 'bank.jsonl'
            subprocess.run([sys.executable, str(ROOT / 'scripts' / 'pc' / 'py4d_fork.py'), 'bank', '--tree', str(TREE), '--model',
                            TOK_DIR, '--arm-dirs', str(STORED), '--rows', str(WORK / 'modules-cpu' / 'py2' / 'bed-py3-01.jsonl'),
                            '--box', str(WORK / 'modules-cpu' / 'py4' / 'box.json'), '--bank', str(bank), '--only', self.KEY],
                           check=True, env=env, cwd=str(tmp), capture_output=True)
            fork = json.loads(bank.read_text(encoding='utf-8').splitlines()[0])
            i, s = self.KEY.split('#')
            stored_ = next(json.loads(x) for x in (STORED / 'ids.jsonl').read_text(encoding='utf-8').splitlines()
                           if x.strip() and json.loads(x)['id'] == i and int(json.loads(x).get('sample', 0)) == int(s))
            tail = stored_['out_ids'][len(fork['prefix_ids']):]
            self.assertEqual(len(tail), fork['reply_tokens'])
            (tmp / 'tail.jsonl').write_text(json.dumps(dict(id=i, sample=0, prompt_ids=fork['prompt_ids'], out_ids=tail)) + '\n',
                                            encoding='utf-8')
            srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK_DIR,
                                    '--ids', str(tmp / 'tail.jsonl'), '--port', str(port), '--channel', f'127.0.0.1:{mport}',
                                    '--wait-ms', '1000', '--did'], cwd=str(ROOT), env=dict(env, PYTHONPATH=str(ROOT)),
                                   stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
            for _ in range(200):
                try:
                    urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=1)
                    break
                except OSError:
                    time.sleep(0.2)
            recs = {}
            for arm in ('py4a', 'py4d'):
                res = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'pc' / 'py4d_fork.py'), 'run', '--tree', str(TREE),
                                      '--model', TOK_DIR, '--server', f'http://127.0.0.1:{port}', '--bank', str(bank),
                                      '--out', str(tmp / arm), '--arm', arm, '--samples', '1', '--live', '1',
                                      '--channel-port', str(mport)], env=env, cwd=str(tmp), capture_output=True, text=True,
                                     timeout=600)
                self.assertEqual(res.returncode, 0, res.stdout[-2000:] + res.stderr[-3000:])
                arm_json = json.loads((tmp / arm / 'arm.json').read_text(encoding='utf-8'))
                self.assertIn(str(TREE.resolve()), arm_json['tir4b'])   # the frozen tree's tir4b ran
                recs[arm], = json.loads((tmp / arm / 'records.json').read_text(encoding='utf-8'))
            a, d = recs['py4a'], recs['py4d']
            self.assertEqual((a['returns'], a['continuation_tokens'], a['finish']), (0, fork['reply_tokens'], 'stop'))
            self.assertEqual(d['first_reply_sha'], a['first_reply_sha'])
            self.assertGreaterEqual(d['returns'], 1)
            cut = json.loads((tmp / 'py4d' / 'cut' / 'records.json').read_text(encoding='utf-8'))
            self.assertEqual(len(cut), d['returns'])
            self.assertEqual(cut[0]['text'], '</think>' + tok.decode(tail))   # the cut reply is the stored reply, whole
            thinking = tok.decode(fork['prefix_ids'][:-1])
            self.assertTrue(d['text'].startswith(thinking))
            self.assertTrue(d['text'][len(thinking):].lstrip('\n').startswith('f('))   # the return line on the prefix's thinking
            ev = [e for e in d['events'] if e.get('kind') == 'code answer returned']
            self.assertEqual(len(ev), d['returns'])
        finally:
            if srv is not None:
                srv.kill()
                srv.wait()
            shutil.rmtree(tmp, ignore_errors=True)


@unittest.skipUnless(HAVE_TOK and (STORED / 'ids.jsonl').exists(), 'MIP_TOK names no tokenizer folder, or no stored PY4 (a) records')
class EndToEndBan(unittest.TestCase):
    """py4e-ref then py4e on one smoke fork (this repository's tree: the frozen 859c79c has no --code-ban), each against its own fake
    llama-server fed the stored tail after `</think>` (its false reply), with --ban-bias (a banned stored token is skipped) and a bias
    log. The reference sends no ban and records its withheld steps; the ban arm sends one; both are armed at the same first step;
    read-ban runs with no banned spelling equal to the box value. What follows is replay, not a model."""
    KEY = 'py2gen-44#0'

    def test_reference_and_ban(self):
        self.pair('py4e-ref', 'py4e')

    def test_reference_and_ban_read(self):
        # PY4f: py4fal-ref then py4fal (PY4F_AL, the antiloop acts and --code-ban-read) through the same runner: the reference sends
        # no ban and withholds at the ban arm's first step; the harness counters (ban_read_unknown, ban_step_ms) are carried
        recs = self.pair('py4fal-ref', 'py4fal')
        for x in recs.values():
            self.assertIsInstance(x['ban_read_unknown'], list)
            self.assertIsInstance(x['ban_step_ms'], list)
            self.assertTrue(x['ban_step_ms'])

    def pair(self, ref_arm, ban_arm):
        tmp = Path(tempfile.mkdtemp())
        srvs = []
        try:
            env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONIOENCODING='utf-8')
            bank = tmp / 'bank.jsonl'
            subprocess.run([sys.executable, str(ROOT / 'scripts' / 'pc' / 'py4d_fork.py'), 'bank', '--tree', str(ROOT), '--model',
                            TOK_DIR, '--arm-dirs', str(STORED), '--rows', str(WORK / 'modules-cpu' / 'py2' / 'bed-py3-01.jsonl'),
                            '--box', str(WORK / 'modules-cpu' / 'py4' / 'box.json'), '--bank', str(bank), '--only', self.KEY],
                           check=True, env=env, cwd=str(tmp), capture_output=True)
            fork = json.loads(bank.read_text(encoding='utf-8').splitlines()[0])
            self.assertIn('prefix_step_backs', fork)
            i, s = self.KEY.split('#')
            stored_ = next(json.loads(x) for x in (STORED / 'ids.jsonl').read_text(encoding='utf-8').splitlines()
                           if x.strip() and json.loads(x)['id'] == i and int(json.loads(x).get('sample', 0)) == int(s))
            tail = stored_['out_ids'][len(fork['prefix_ids']):]
            (tmp / 'tail.jsonl').write_text(json.dumps(dict(id=i, sample=0, prompt_ids=fork['prompt_ids'], out_ids=tail)) + '\n',
                                            encoding='utf-8')
            recs, bans = {}, {}
            for arm in (ref_arm, ban_arm):
                port, mport = _free_port(), _free_port()
                log = tmp / f'bias-{arm}.jsonl'
                srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK_DIR,
                                        '--ids', str(tmp / 'tail.jsonl'), '--port', str(port), '--channel', f'127.0.0.1:{mport}',
                                        '--wait-ms', '1000', '--did', '--bias-log', str(log), '--ban-bias'], cwd=str(ROOT), env=env,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
                srvs.append(srv)
                for _ in range(200):
                    try:
                        urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=1)
                        break
                    except OSError:
                        time.sleep(0.2)
                res = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'pc' / 'py4d_fork.py'), 'run', '--tree', str(ROOT),
                                      '--model', TOK_DIR, '--server', f'http://127.0.0.1:{port}', '--bank', str(bank),
                                      '--out', str(tmp / arm), '--arm', arm, '--samples', '1', '--live', '1',
                                      '--channel-port', str(mport)], env=env, cwd=str(tmp), capture_output=True, text=True,
                                     timeout=600)
                self.assertEqual(res.returncode, 0, res.stdout[-2000:] + res.stderr[-3000:])
                recs[arm], = json.loads((tmp / arm / 'records.json').read_text(encoding='utf-8'))
                lines = [json.loads(x) for x in log.read_text(encoding='utf-8').splitlines() if x.strip()] if log.exists() else []
                bans[arm] = sum(any(float(v) <= -100 for _, v in (x.get('logit_bias') or [])) for x in lines)
            ref, ban = recs[ref_arm], recs[ban_arm]
            ban_ev = [e for e in ban['events'] if e.get('kind') == CC.BAN_KIND]
            self.assertEqual(bans[ref_arm], 0)                        # the reference sent no ban
            self.assertEqual([e for e in ref['events'] if e.get('kind') == CC.BAN_KIND], [])
            self.assertTrue(ref['shadow_bans'] and ban_ev and bans[ban_arm] >= 1)
            self.assertEqual(ref['shadow_bans'][0]['at'], ban_ev[0]['at'])   # armed at the same first step
            self.assertTrue(ref['reference'] and not ban['reference'])
            out = F.read_ban(tmp / ref_arm, tmp / ban_arm, [fork])
            self.assertEqual(out['stop']['a banned spelling equal to the box value'], [])
            self.assertEqual(out['arming_differs_before_parting'], [])
            return recs
        finally:
            for srv in srvs:
                srv.kill()
                srv.wait()
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
