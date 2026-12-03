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

ROOT = Path(__file__).resolve().parents[1]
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



def _free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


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


if __name__ == '__main__':
    unittest.main()
