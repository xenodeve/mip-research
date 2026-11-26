"""Independent review round 4 tests (Gemini, 2026-11-26) against commit 4dddec1260cf7748141fa1a881ddc115873ee454.

Each test reproduces a finding from C:\\Users\\top00\\AppData\\Local\\Temp\\mip-review-gemini-round4-2026-11-26.md and fails on 4dddec1.
No production code is changed.
"""
import io
import json
import subprocess
import tarfile
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

from scripts.colab import session_driver
from scripts.pc import make_bundle, session3_uploads
from tools.igc import answer_class
from tools.igc import candidate_check as cc
from tools.igc import fork_probe
from tools.igc import stream_readers
from tools.igc import tir4b
from tools.igc import trust_gate as tg


class _Tok:
    def encode(self, s, add_special_tokens=False):
        return [ord(c) for c in s]

    def decode(self, ids):
        return ''.join(chr(i) for i in ids if 0 <= i < 0x110000)

    def convert_tokens_to_ids(self, s):
        return None


_IDS = SimpleNamespace(think_close=-1, end_of_turn=999999, ends={999999}, lines={10}, same_lines=True)


class Round4Blockers(unittest.TestCase):
    def test_J1_blocker_hand_off_writes_final_box_on_untrusted_questions_without_gate(self):
        """tir4b.Rollout.restated (--hand-off) writes \\boxed{...} and ends the answer on untrusted questions without trust_gate or final_write_ok."""
        untrusted_q = 'Solve $x^2 = 9$ and find the sum of the roots.'
        self.assertNotIn(tg.form_of(untrusted_q), tg.TRUSTED_FORMS)

        # Case 1: hand-off close exact (classified WRITTEN_BY_SOFTWARE) writes an intermediate fraction on an untrusted question
        r1 = object.__new__(tir4b.Rollout)
        r1.row = {'id': 'j1a', 'question': untrusted_q}
        r1.arm = SimpleNamespace(hand_off=True, system_route=False, two_evaluators=None)
        r1.tok = _Tok()
        r1.ids = _IDS
        r1.out = r1.tok.encode('Step: 1/3.\n0.33333333333333333333333333333333')
        r1.spans, r1.events, r1.dcount = [], [], {}
        r1.given = [Fraction(1, 3)]
        r1.phase, r1.finish, r1.thought = 'answer', None, 0
        r1.done = lambda why: setattr(r1, 'finish', why)
        acted1 = r1.restated(line_ended=False)
        with self.subTest(case='hand-off close exact (written_by_software)'):
            self.assertFalse(
                acted1 and answer_class.classify_answer({'events': r1.events, 'text': ''}) == answer_class.WRITTEN_BY_SOFTWARE,
                f'restated() wrote final box ({r1.events}) on untrusted question without consulting trust_gate',
            )

        # Case 2: hand-off close writes \\boxed{3} and finishes on the same untrusted question
        r2 = object.__new__(tir4b.Rollout)
        r2.row = {'id': 'j1b', 'question': untrusted_q}
        r2.arm = SimpleNamespace(hand_off=True, system_route=False, two_evaluators=None)
        r2.tok = _Tok()
        r2.ids = _IDS
        r2.out = r2.tok.encode('intermediate:\n3\n')
        r2.spans, r2.events, r2.dcount = [], [], {}
        r2.given = [Fraction(3)]
        r2.phase, r2.finish, r2.thought = 'answer', None, 0
        r2.done = lambda why: setattr(r2, 'finish', why)
        acted2 = r2.restated(line_ended=True)
        with self.subTest(case='hand-off close'):
            self.assertFalse(acted2 and r2.finish == 'stop', f'hand-off close boxed and stopped on untrusted question: {r2.events}')

    def test_J2_blocker_fork_probe_bypasses_trust_gate_on_treat_and_wrong_path_and_double_boxes(self):
        """fork_probe.build_rollout skips trust_gate on verified_close/treat and wrong_path/*, and double-boxes \\boxed{...} on write."""
        tok = _Tok()
        # 1) verified_close / treat acts on an untrusted surd question without calling trust_gate.act_allowed('close', ...)
        row_surd = dict(
            id='j2a', question=r'What is $\sqrt{8}$ in simplest radical form?', answer=r'2\sqrt{2}',
            prompt_ids=[65], prefix_ids=tok.encode('So $2\\sqrt{2}$.\n'),
            act=dict(value=r'2\sqrt{2}', route='fixed'), arm_kw={},
        )
        self.assertNotIn(tg.form_of(row_surd['question']), tg.TRUSTED_FORMS)
        with self.subTest(case='verified_close/treat on untrusted surd'):
            with self.assertRaises(ValueError, msg='verified_close/treat closed an untrusted form without trust_gate'):
                fork_probe.build_rollout(row_surd, 0, 1, 'treat', 'verified_close', _IDS, tok)

        # 2) wrong_path / {check, fact, sentence} acts on untrusted `closed line decomposition` without calling trust_gate
        row_wp = dict(
            id='j2b', question='What is 604023/70?', answer='604023/70',
            prompt_ids=[65], prefix_ids=tok.encode('Factoring.\n'),
            act=dict(unit=r'604023 = 21 \times 86289',
                     fact=r'$604023$ and $21 \times 86289 = 1812069$, and $604023 \neq 1812069$.',
                     check=r'$21 \times 86289 = 1812069$'),
            arm_kw={},
        )
        self.assertFalse(tg.FORMS['closed line decomposition'][0])
        for arm_name in ('check', 'fact', 'sentence'):
            with self.subTest(case=f'wrong_path/{arm_name} on untrusted closed line decomposition'):
                with self.assertRaises(ValueError, msg=f'wrong_path/{arm_name} acted on untrusted closed line decomposition'):
                    fork_probe.build_rollout(row_wp, 0, 1, arm_name, 'wrong_path', _IDS, tok)

        # 3) verified_close / write accepts \boxed{3} and emits malformed double-boxed \boxed{\boxed{3}}
        row_box = dict(
            id='j2c', question='What is 1 + 2?', answer='3',
            prompt_ids=[65], prefix_ids=tok.encode('So 3.\n'),
            act=dict(value=r'\boxed{3}', route='fixed'), arm_kw={},
        )
        with self.subTest(case='verified_close/write double-boxing'):
            try:
                ro = fork_probe.build_rollout(row_box, 0, 1, 'write', 'verified_close', _IDS, tok)
                self.assertNotIn(r'\boxed{\boxed{', ro.text(), f'Emitted malformed double box: {ro.text()!r}')
            except ValueError:
                pass


class Round4Majors(unittest.TestCase):
    def test_J3_major_modular_inverse_range_confuses_residue_modulo_with_upper_bound(self):
        """_read_named accepts `as a residue modulo (n-1)` for an inverse modulo n, certifying a wrong value (gate=False)."""
        cases = [
            ('Find the inverse of $6$ modulo $7$. Express your answer as a residue modulo $6$.', '6'),
            ('Find the inverse of $5$ modulo $6$. Express your answer as a residue modulo $5$.', '5'),
            ('Find the inverse of $10$ modulo $11$. Express your answer as a residue modulo $10$.', '10'),
        ]
        for q, bad_val in cases:
            with self.subTest(q=q):
                v = cc.check(q, bad_val, gate=False)
                self.assertFalse(v.status == 'true' and v.unique, f'Certified wrong residue {bad_val!r} on {q!r}: {v}')

    def test_J4_major_stated_and_candidate_reader_act_under_preceding_hypothesis_with_equals(self):
        """On a trusted linear equation, a preceding hypothesis containing `=` (`Suppose $x = 5$.`) is not treated as open, firing live acts."""
        q = 'Solve for $x$: $2x + 3 = 7$.'
        self.assertEqual(tg.form_of(q), 'linear equation')
        ro = SimpleNamespace(row={'question': q}, arm=SimpleNamespace(two_evaluators=None))
        cases = [
            ('Suppose $x = 5$.', 'So $x = 5$.'),
            ('What if $x = 5$?', 'So the answer is 5.'),
            ('Assume $x = 5$.', 'Therefore $x = 5$.'),
            ('Suppose $x = 2$.', 'So $x = 2$.'),
            ('What if $x = 2$?', r'So $\boxed{2}$.'),
        ]
        for before, line in cases:
            with self.subTest(before=before, line=line):
                r = stream_readers.CandidateReader(ro, close=True, wrong_path='fact')
                r.prev = [before]
                finding = r.line(None, 0, 10, line, True)
                self.assertIsNone(finding, f'CandidateReader fired live act {finding!r} under hypothesis {before!r}')

    def test_J5_major_trust_gate_false_act_on_integer_part_and_malformed_canonical_wrappers(self):
        """trust_gate allows false acts on the integer part of a non-integer answer and canonical() accepts unbalanced $, \\boxed{}, and NBSP."""
        for q, ipart in (('What is 1/3?', '0'), ('What is 7/2?', '3'), ('What is -7/2?', '-3'), ('What is -7/2?', '-4')):
            for act in ('wrong_path', 'return'):
                with self.subTest(q=q, ipart=ipart, act=act):
                    ok, why = tg.act_allowed(act, q, ipart)
                    self.assertFalse(ok, f'trust_gate allowed {act} on integer part {ipart!r} of {q!r}: {why}')
        for bad_wrap, letter in (('$$$3$', None), ('$3$$', None), ('3\u00a0', None), ('x\u00a0=\u00a03', 'x')):
            with self.subTest(bad_wrap=bad_wrap, letter=letter):
                self.assertIsNone(tg.canonical(bad_wrap, letter), f'canonical accepted malformed wrapper {bad_wrap!r}')

    def test_J6_major_make_bundle_accepts_empty_stamp_and_check_bundle_allows_crlf_shell_scripts(self):
        """make_bundle accepts a commit-only stamp missing flags_hash/flag_sets/skipped, and check_bundle misses CRLF in scripts/colab/*.sh."""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            repo = td / 'repo'
            repo.mkdir()
            (repo / 'tools' / 'igc').mkdir(parents=True)
            (repo / 'tools' / 'igc' / 'a.py').write_text('x = 1\n', encoding='utf-8', newline='\n')
            (repo / 'third_party' / 'llama.cpp').mkdir(parents=True)
            (repo / 'third_party' / 'llama.cpp' / 'mip-channel.patch').write_text('diff --git a/a b/a\n', encoding='utf-8', newline='\n')
            (repo / 'scripts' / 'colab').mkdir(parents=True)
            (repo / 'scripts' / 'colab' / 'run.sh').write_bytes(b'#!/bin/bash\r\necho hi\r\n')
            subprocess.run(['git', '-C', str(repo), 'init'], capture_output=True, check=True)
            subprocess.run(['git', '-C', str(repo), 'config', 'core.autocrlf', 'false'], capture_output=True, check=True)
            subprocess.run(['git', '-C', str(repo), 'config', 'user.email', 't@t'], capture_output=True, check=True)
            subprocess.run(['git', '-C', str(repo), 'config', 'user.name', 't'], capture_output=True, check=True)
            subprocess.run(['git', '-C', str(repo), 'add', '.'], capture_output=True, check=True)
            subprocess.run(['git', '-C', str(repo), 'commit', '-m', 'init'], capture_output=True, check=True)
            commit = subprocess.run(['git', '-C', str(repo), 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
            (repo / 'out').mkdir()
            (repo / 'out' / 'preflight-stamp.json').write_text(json.dumps({'commit': commit}), encoding='utf-8', newline='\n')
            out_tgz = td / 'bundle.tar.gz'
            rc = make_bundle.main([commit, str(out_tgz), '--repo', str(repo)])
            with self.subTest(case='commit-only stamp missing flags_hash/flag_sets'):
                self.assertNotEqual(rc, 0, 'make_bundle accepted a stamp with no flags_hash or flag_sets')

            # Independently verify check_bundle catches CRLF in allowed scripts/colab/*.sh
            sh_bundle = td / 'sh_crlf.tar.gz'
            with tarfile.open(sh_bundle, 'w:gz') as tar:
                for name, data in (
                    ('BUNDLE_COMMIT', b'c\n'),
                    ('out/preflight-stamp.json', b'{"commit": "c"}\n'),
                    ('third_party/llama.cpp/mip-channel.patch', b'diff --git a/a b/a\n'),
                    ('scripts/colab/setup_l4.sh', b'#!/bin/bash\r\necho hi\r\n'),
                ):
                    ti = tarfile.TarInfo(name)
                    ti.size = len(data)
                    tar.addfile(ti, io.BytesIO(data))
            with self.subTest(case='CRLF in scripts/colab/*.sh'):
                bad = session3_uploads.check_bundle(sh_bundle)
                self.assertTrue(bad, 'check_bundle allowed CRLF line endings in scripts/colab/setup_l4.sh')

    def test_J7_major_session_driver_ignores_confirmed_listing_when_another_vm_opened_and_token_collision(self):
        """_gone() rejects a confirmed `colab sessions` stop if another VM opened since `open_vm` began, and sessions() collides with GPU/status words."""
        class ListingConfirmsGoneCLI:
            def __init__(self):
                self.session = 'mip'
                self.new_calls = 0
                self.stopped = False

            def usage(self):
                if self.new_calls == 0:
                    return dict(balance=100.0, rate=2.33, active=0)
                return dict(balance=100.0, rate=2.33, active=1 if self.stopped else 2)

            def new(self, gpu):
                self.new_calls += 1
                return self.new_calls >= 2

            def sessions(self):
                return {'other'} if self.stopped else {'mip', 'other'}

            def upload(self, local, remote, timeout=900):
                return False

            def exec_file(self, path, env=None, timeout=120):
                return None

            def download(self, remote, local, timeout=900):
                return False

            def stop(self):
                self.stopped = True
                return True

        with tempfile.TemporaryDirectory() as td:
            cli = ListingConfirmsGoneCLI()
            sleeps = []
            plan = dict(local=td, stages=[dict(name='s0', cmd='true', out='/tmp/o')], uploads=[])
            drv = session_driver.SessionDriver(plan, cli, sleep=lambda s: sleeps.append(s), clock=lambda: 1000.0, log=lambda m: None)
            rc = drv.run()
            with self.subTest(case='listing confirms own VM gone while another VM started'):
                self.assertNotEqual(rc, 4, f'Driver exited 4 and slept {sleeps} despite colab sessions confirming own VM stopped')

        # Token collision: session named 'L4' falsely matches GPU column of another VM's row
        cli2 = session_driver.ColabCLI('colab', 'L4', log=lambda m: None)
        cli2._run = lambda args, timeout: 'NAME    GPU   STATUS\nother   L4    running\n'
        with self.subTest(case='sessions() token collision with GPU column'):
            self.assertNotIn('L4', cli2.sessions(), 'ColabCLI.sessions() matched GPU column token as an active session name')


class Round4Minors(unittest.TestCase):
    def test_J8_minor_vectors_certify_unsimplified_entries_behind_gate(self):
        """candidate_check omits `vectors` from _values_in_form, certifying unsimplified vector entries behind gate=False."""
        q = (r'Let $\mathbf{a} = \begin{pmatrix} 1 \\ 0 \end{pmatrix}$ and $\mathbf{b} = \begin{pmatrix} 0 \\ 1 \end{pmatrix}$. '
             r'Find the vector $\mathbf{v}$ such that $\mathbf{v} \cdot \mathbf{a} = 1$ and $\mathbf{v} \cdot \mathbf{b} = 0$.')
        for bad_form in (r'\begin{pmatrix} 2/2 \\ 0 \end{pmatrix}', r'\begin{pmatrix} 1 + 0 \\ 0 \end{pmatrix}'):
            with self.subTest(bad_form=bad_form):
                v = cc.check(q, bad_form, gate=False)
                self.assertFalse(v.status == 'true' and v.unique, f'Certified unsimplified vector entry {bad_form!r}: {v}')

    def test_J9_minor_think_close_id_falls_back_on_strict_non_thinking_template_signature(self):
        """think_close_id falls back to `</think>` when a non-thinking tokenizer rejects the `enable_thinking` kwarg with TypeError."""
        class StrictNonThinkingTok:
            all_special_tokens = ['<|bos|>', '<|eos|>']
            added_tokens_encoder = {'<|bos|>': 1, '<|eos|>': 2, '</think>': 99}
            unk_token_id = None

            def apply_chat_template(self, msgs, tokenize=False, add_generation_prompt=True):
                return '<|bos|>q<|eos|>'

            def convert_tokens_to_ids(self, t):
                return self.added_tokens_encoder.get(t)

        self.assertIsNone(
            tir4b.think_close_id(StrictNonThinkingTok()),
            'think_close_id returned </think> id on a template that raised TypeError for unsupported enable_thinking kwarg',
        )


if __name__ == '__main__':
    unittest.main()
