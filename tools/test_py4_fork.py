"""PY4's fork test at the act (modules master plan PY4): the bank (scripts/pc/py4_fork_bank.py) cut at each stored answer's first act
of (a) --code-check and (b) --code-steer, and tools/igc/fork_probe.py's kind `code`, which continues the prefix with nothing done
(`none`) or applies the act once through the live driver (`act`: Rollout.take_stream_action, the box record re-checked, the close
through the trust gate, the step back's value queued for the channel).

CPU only; the stand-in tokenizer and the fake box runner of test_code_check. With MIP_TOK (the 4B's tokenizer folder): fork_probe
--kind code end to end against the fake llama-server (scripts/pc/fake_llama_server.py, --did)."""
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
from unittest import mock

from scripts.pc import py4_fork_bank as B
from tools.igc import code_check as CC, fork_probe, tir4b, trust_gate
from tools.test_code_check import BOX, CLOSE, IDS, INPUT, LINES, PROMPT, QUESTION, TOK, record, row

ROOT = Path(__file__).resolve().parents[1]
TOK_DIR = os.environ.get('MIP_TOK', '')
HAVE_TOK = bool(TOK_DIR) and (Path(TOK_DIR) / 'tokenizer.json').exists()
WRONG = "'cab'"


def bank(text, right=False, rec=None):
    """The fork rows of one stored answer `text` (stand-in tokenizer)."""
    rec = record() if rec is None else rec
    ans = dict(id='cx-1', sample=0, prompt_ids=list(PROMPT), out_ids=TOK.encode(text), right=right, finish='stop')
    return B.forks_of(ans, row(), rec, TOK, LINES, CLOSE)


class Bank(unittest.TestCase):
    def test_the_first_act_per_mode_cut_after_the_finding(self):
        text = f"Rotate.\nSo f('abc', 1) == {WRONG}.\nThen f('abc', 1) == 'acb'.\n"
        forks = bank(text)
        self.assertEqual([(f['mode'], f['act']['kind']) for f in forks], [('check', 'step back'), ('steer', 'step back')])
        for f in forks:
            self.assertEqual(f['prefix_ids'], TOK.encode(text)[:f['act']['at'] + 1])
            self.assertEqual(TOK.decode(f['prefix_ids']), f"Rotate.\nSo f('abc', 1) == {WRONG}.\n")
            self.assertEqual(f['act']['steer'][3], BOX)
            self.assertEqual(f['fork_kind'], 'code')
            self.assertFalse(f['stated_right'])

    def test_a_close_only_for_check(self):
        with mock.patch.dict(trust_gate.FORMS, {'program output': (True, 'test')}):
            forks = bank(f"So f('abc', 1) == {BOX}.\nmore\n", right=True)
        self.assertEqual([(f['mode'], f['act']['kind']) for f in forks], [('check', 'close')])

    def test_summary_holds_ids_and_counts_only(self):
        s = B.summary(bank(f"So f('abc', 1) == {WRONG}.\n"))
        self.assertEqual(s['steer']['forks'], 1)
        self.assertEqual(s['steer']['ids'], ['cx-1#0'])
        self.assertNotIn(WRONG, json.dumps(s))
        self.assertNotIn(BOX, json.dumps(s))


class Fork(unittest.TestCase):
    def build(self, arm, fork):
        fork = json.loads(json.dumps(fork))   # as read from the bank file
        return fork_probe.build_code_rollout(fork, 0, 7, arm, IDS, TOK)

    def test_none_continues_the_prefix_with_nothing_done(self):
        f, = [x for x in bank(f"So f('abc', 1) == {WRONG}.\n") if x['mode'] == 'steer']
        r = self.build('none', f)
        self.assertEqual((r.out, r.events, r.steer_queue), (f['prefix_ids'], [], []))
        self.assertTrue(r.arm.channel)
        self.assertEqual(r.arm.code_box, {'cx-1': f['box']})

    def test_act_steps_back_and_queues_the_box_value(self):
        f, = [x for x in bank(f"Rotate.\nSo f('abc', 1) == {WRONG}.\n") if x['mode'] == 'steer']
        r = self.build('act', f)
        self.assertEqual(r.text() + r.steer_queue[0][0], "Rotate.\nSo f('abc', 1) == " + BOX)
        self.assertEqual(r.steer_queue[0][1], CC.KIND)
        ev, = [e for e in r.events if e['kind'] == CC.KIND]
        self.assertEqual((ev['stated'], ev['box']), (WRONG, BOX))

    def test_act_closes_through_the_gate(self):
        with mock.patch.dict(trust_gate.FORMS, {'program output': (True, 'test')}):
            f, = bank(f"So f('abc', 1) == {BOX}.\n", right=True)
            r = self.build('act', f)
        self.assertEqual(r.phase, 'answer')
        self.assertTrue(r.text().endswith(tir4b.CLOSE))
        self.assertTrue([e for e in r.events if e['kind'] == 'verified candidate close'])

    def test_a_steered_value_off_the_record_is_refused(self):
        f, = [x for x in bank(f"So f('abc', 1) == {WRONG}.\n") if x['mode'] == 'steer']
        f = dict(f, act=dict(f['act'], steer=[" 'bcx'", CC.KIND, '', "'bcx'"]))
        with self.assertRaises(ValueError):
            self.build('act', f)

    def test_the_close_refused_by_the_gate_while_untrusted(self):
        with mock.patch.dict(trust_gate.FORMS, {'program output': (True, 'test')}):
            f, = bank(f"So f('abc', 1) == {BOX}.\n", right=True)
        with mock.patch.dict(trust_gate.FORMS, {'program output': (False, 'test')}):
            with self.assertRaises(ValueError):
                self.build('act', f)

    def test_cli_checks(self):
        with self.assertRaises(SystemExit):
            fork_probe.main(['--model', 'x', '--server', 'http://x', '--forks', 'x', '--out', 'x', '--kind', 'code', '--arm', 'step'])
        with self.assertRaises(SystemExit):
            fork_probe.main(['--model', 'x', '--server', 'http://x', '--forks', 'x', '--out', 'x', '--kind', 'code', '--arm', 'act'])


def _free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class EndToEnd(unittest.TestCase):
    """fork_probe --kind code, both arms of (b), through the channel against the fake llama-server (replayed text; --did reports raise
    or force per steered step). The text after the act is the stored one, so the final answer is not asserted."""
    def test_arms(self):
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        d = Path(tempfile.mkdtemp(prefix='py4-fork-e2e-'))
        prompt = tok.encode(tok.apply_chat_template([{'role': 'user', 'content': QUESTION}], tokenize=False, add_generation_prompt=True,
                                                    enable_thinking=True), add_special_tokens=False)
        im_end = [tok.convert_tokens_to_ids('<|im_end|>')]
        think = f"s[1:] is 'bc' and s[:1] is 'a'.\nSo f({INPUT}) == {WRONG}.\nThat is the rotation.\n"
        out = tok.encode(think + f"</think>\n\n[ANSWER]\nassert f({INPUT}) == {WRONG}\n[/ANSWER]", add_special_tokens=False) + im_end
        from tools.igc.tir4b import Ids
        ids = Ids(tok, [tok.eos_token_id])
        ans = dict(id='cx-1', sample=0, prompt_ids=prompt, out_ids=out, right=False, finish='stop')
        from tools.igc.code_check import slot_triggers
        from tools.igc.token_trie import vocab_pieces
        forks = B.forks_of(ans, row(), record(), tok, ids.lines, ids.think_close, triggers=slot_triggers(vocab_pieces(tok)))
        f, = [x for x in forks if x['mode'] == 'steer']
        s, = [x for x in forks if x['mode'] == 'slot']   # (b)'s variant V2 runs on the slot fork
        (d / 'bank.jsonl').write_text(json.dumps(f) + '\n' + json.dumps(s) + '\n', encoding='utf-8')
        (d / 'ids.jsonl').write_text(json.dumps(dict(id='cx-1', sample=0, prompt_ids=prompt, out_ids=out)) + '\n', encoding='utf-8')
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))
        got = {}
        runs = [(a, 'steer') for a in fork_probe.CODE_ARMS if 'steer' in fork_probe.CODE_ARM_MODES[a]] + [('v2', 'slot')]
        for arm, mode in runs:
            port, cport = _free_port(), _free_port()
            srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK_DIR,
                                    '--ids', str(d / 'ids.jsonl'), '--port', str(port), '--channel', f'127.0.0.1:{cport}',
                                    '--wait-ms', '1000', '--did'], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.STDOUT)
            try:
                for _ in range(120):
                    try:
                        urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                        break
                    except OSError:
                        time.sleep(0.5)
                res = subprocess.run([sys.executable, '-m', 'tools.igc.fork_probe', '--model', TOK_DIR, '--server',
                                      f'http://127.0.0.1:{port}', '--forks', str(d / 'bank.jsonl'), '--out', str(d / arm),
                                      '--kind', 'code', '--code-mode', mode, '--arm', arm, '--samples', '1',
                                      '--channel-port', str(cport)], cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=600)
            finally:
                srv.terminate()
                srv.wait(30)
            self.assertEqual(res.returncode, 0, res.stderr[-3000:])
            rec, = json.loads((d / arm / 'records.json').read_text(encoding='utf-8'))
            got[arm] = (rec, json.loads((d / arm / 'report.json').read_text(encoding='utf-8')))
        self.assertFalse([e for e in got['none'][0]['events'] if e['kind'] == CC.KIND])
        self.assertIn(f"So f({INPUT}) == {WRONG}", got['none'][0]['text'])
        ev, = [e for e in got['act'][0]['events'] if e['kind'] == CC.KIND]
        self.assertEqual((ev['stated'], ev['box'], ev['applied']), (WRONG, BOX, True))
        self.assertIn(f"So f({INPUT}) == {BOX}", got['act'][0]['text'].split('</think>')[0])
        for arm, mode in runs:
            want = ('code', 'steer', 'step back') if mode == 'steer' else ('code', 'slot', None)
            self.assertEqual((got[arm][0]['fork_kind'], got[arm][0]['fork_mode'], got[arm][0]['fork_act']), want)
            self.assertEqual(got[arm][1]['forks'], 1)
        self.assertEqual(got['act'][1]['acts']['applied'], 1)
        # V1: the steered line carries its end and the reader running on the fork closes it through the gate
        self.assertEqual(got['v1'][1]['acts']['closes_after_steer'], 1)
        # V2: the box value raised at the slot the fork is cut at
        self.assertGreaterEqual(got['v2'][1]['acts']['slot_plans']['code raise'], 1)
        shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
