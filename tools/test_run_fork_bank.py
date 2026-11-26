"""scripts/colab/run_fork_bank_1126.sh: `bash -n`, and a dry run of each mode whose fork_probe command lines are parsed by fork_probe's
own argparse (transformers stubbed: the run stops at the tokenizer, nothing loads, nothing runs). No model, no server."""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'colab' / 'run_fork_bank_1126.sh'
BASH = shutil.which('bash')


def dry(**env):
    e = dict(os.environ, DRY_RUN='1', **env)
    return subprocess.run([BASH, str(SCRIPT)], env=e, capture_output=True, text=True, timeout=60)


def commands(text):
    got = {}
    for line in text.splitlines():
        if line.startswith('fork_probe '):
            head, rest = line.split(':', 1)
            got[head.split()[1]] = shlex.split(rest)
    return got


class _Stop(Exception):
    pass


@unittest.skipUnless(BASH, 'no bash')
class Script(unittest.TestCase):
    def test_syntax(self):
        r = subprocess.run([BASH, '-n', str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_behaviour_mode_is_the_session_stage(self):
        """Colab session 3's `fb`: B treat and write, 1 sample, 8 in flight; C the four arms, 1 sample, 2 in flight each; no B base."""
        r = dry(MODE='behaviour')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('np=9 flight=8', r.stdout)
        cmds = commands(r.stdout)
        self.assertEqual(set(cmds), {'verified_close_treat', 'verified_close_write', 'wrong_path_base', 'wrong_path_check',
                                     'wrong_path_fact', 'wrong_path_sentence'})
        for name, argv in cmds.items():
            live = argv[argv.index('--live') + 1]
            self.assertEqual(argv[argv.index('--samples') + 1], '1', name)
            self.assertEqual(live, '8' if name.startswith('verified_close') else '2', name)

    def test_full_mode_has_a_slot_for_every_answer_in_flight(self):
        r = dry(MODE='full')
        self.assertIn('np=13 flight=12', r.stdout)   # C: 4 arms x 3 in flight (the old NP 9 left 3 answers without a slot)
        cmds = commands(r.stdout)
        self.assertEqual(len(cmds), 7)
        self.assertEqual(cmds['verified_close_base'][cmds['verified_close_base'].index('--samples') + 1], '4')
        self.assertEqual(cmds['wrong_path_check'][cmds['wrong_path_check'].index('--samples') + 1], '6')

    def test_the_kinds_can_be_set_apart(self):
        r = dry(MODE='behaviour', C_ARMS='base check', C_SAMPLES='2', SRV='/content/mip-work/bin-mip/llama-server')
        self.assertIn('srv=/content/mip-work/bin-mip/llama-server', r.stdout)
        self.assertEqual({n for n in commands(r.stdout) if n.startswith('wrong_path')}, {'wrong_path_base', 'wrong_path_check'})

    def test_a_kind_with_no_prefix_runs_no_arm(self):
        """The round-4 regated bank holds B 6, C 0 (forks-gated-r4.jsonl): C runs no arm (fork_probe refuses a kind with no rows),
        B keeps its arms, and the slots follow B alone."""
        with tempfile.TemporaryDirectory() as d:
            bank = Path(d) / 'forks.jsonl'
            bank.write_text(''.join(json.dumps(dict(id=f'b{i}', fork_kind='verified_close')) + '\n' for i in range(6)),
                            encoding='utf-8')
            r = dry(MODE='behaviour', FORKS=bank.as_posix())
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('C runs no arm', r.stderr)
            self.assertEqual(set(commands(r.stdout)), {'verified_close_treat', 'verified_close_write'})
            self.assertIn('np=9 flight=8', r.stdout)
        r = dry(MODE='behaviour', FORKS='/content/not-here.jsonl')   # an unreadable bank changes nothing
        self.assertEqual(len([n for n in commands(r.stdout) if n.startswith('wrong_path')]), 4)

    def test_unknown_mode_refused(self):
        self.assertEqual(dry(MODE='measure').returncode, 1)

    def test_every_line_parses_in_fork_probe(self):
        from tools.igc import fork_probe
        fake = types.ModuleType('transformers')

        class Tok:
            @staticmethod
            def from_pretrained(*_a, **_k):
                raise _Stop()
        fake.AutoTokenizer, fake.GenerationConfig = Tok, object
        with tempfile.TemporaryDirectory() as d:
            forks = Path(d) / 'forks.jsonl'
            forks.write_text(''.join(json.dumps(dict(id=k, fork_kind=k)) + '\n' for k in ('verified_close', 'wrong_path')),
                             encoding='utf-8')
            for mode in ('smoke', 'behaviour', 'full'):
                for name, argv in commands(dry(MODE=mode, FORKS=str(forks)).stdout).items():
                    with self.subTest(mode=mode, arm=name), mock.patch.dict(sys.modules, transformers=fake):
                        with self.assertRaises(_Stop):   # parsed, the rows read, stopped at the tokenizer
                            fork_probe.main(argv)


if __name__ == '__main__':
    unittest.main()
