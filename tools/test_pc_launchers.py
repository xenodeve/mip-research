"""The PC launcher for a control first pass (scripts/pc/pc_firstpass.sh) and gate 1's llama dir (scripts/pc/gate1_parity.py).

The Search plan (docs/plans/2026-12-01-mip-search-plan.md, 1.4-1.5, item G0): the launcher passes MIP_CHANNEL_SIGNALS and
MIP_CHANNEL_TOKPROB_K to the server and records them in `setup` when they are set, and nothing changes when they are unset; NOEXACT=1
drops `--exact-score` from the arm; SAMPLES sets the seeds (default 2). The launcher runs in a throw-away git repository with a fake
server that writes its environment and exits, so no engine starts (TRIES=1: one health probe).
"""
import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SH = shutil.which('sh')


def _smoke():
    spec = importlib.util.spec_from_file_location('smoke_l4_launch', ROOT / 'scripts' / 'colab' / 'smoke_l4.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _git(cwd, *args):
    subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)


@unittest.skipUnless(SH and shutil.which('git'), 'needs sh and git')
@unittest.skipUnless(os.name == 'nt', 'PC only: pc_firstpass.sh takes the engine lock with the Windows pid (/proc/<pid>/winpid, MSYS / Git '
                     'Bash) through the PC\'s scripts/pc/engine_lock.py; on Linux (LANTA) there is no winpid (PB-46 (c))')
class FirstPassLauncher(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        repo = self.tmp / 'repo'
        for rel in ('scripts/pc/pc_firstpass.sh', 'scripts/colab/smoke_l4.py', 'scripts/pc/engine_lock.py'):
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, repo / rel)
        _git(repo, 'init', '-q')
        _git(repo, '-c', 'user.email=t@t', '-c', 'user.name=t', 'add', '-A')
        _git(repo, '-c', 'user.email=t@t', '-c', 'user.name=t', 'commit', '-q', '-m', 'x')
        self.repo, self.work = repo, self.tmp / 'work'
        self.envfile = self.tmp / 'server-env.txt'
        srv = self.tmp / 'fake-server.sh'
        srv.write_text(f'#!/bin/sh\nenv | grep "^MIP_CHANNEL" > "{self.envfile.as_posix()}"\nexit 0\n', encoding='utf-8')
        self.srv = srv
        gguf = self.work / 'gguf' / 'qwen35-4b-nvfp4-axion.gguf'   # engine_lock's RAM need is the GGUF's size (Q4)
        gguf.parent.mkdir(parents=True, exist_ok=True)
        gguf.write_bytes(b'x')
        self.lock = self.tmp / 'engine.lock'

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def launch_raw(self, *more, **extra):
        env = {k: v for k, v in os.environ.items() if not k.startswith('MIP_CHANNEL') and k not in ('NOEXACT', 'SAMPLES')}
        env.update(REPO=self.repo.as_posix(), W=self.work.as_posix(), MIP_ENGINE_LOCK=self.lock.as_posix(), MIP_ENGINE_LOCK_NO_PROBE='1', PORT='18093', MIP_PORT='18095', SRV=self.srv.as_posix(), TRIES='1', GPU='1', **extra)
        r = subprocess.run([SH, 'scripts/pc/pc_firstpass.sh', 'rows.jsonl', 't', *more], cwd=self.repo, env=env, capture_output=True,
                           text=True, timeout=120)
        self.assertIn('server did not start', r.stdout + r.stderr)   # the fake server exits at once: the launcher stops there
        return r.stdout + r.stderr

    def launch(self, *more, **extra):
        self.launch_raw(*more, **extra)
        setup = (self.work / 'bed4' / 'fp-t' / 'setup').read_text(encoding='utf-8')
        served = self.envfile.read_text(encoding='utf-8') if self.envfile.exists() else ''
        return setup, served

    def test_lock_released_when_the_launcher_ends(self):
        # GPU=1: the launcher's lock is the card's, engine-gpu1.lock beside MIP_ENGINE_LOCK (2026-12-02: this asserted on engine.lock,
        # which the launcher never takes, so it could not fail); taken in the temp folder, never in mip-work, and released at the end
        out = self.launch_raw()
        self.assertIn('engine.lock taken by pc-t', out)
        self.assertIn('engine.lock released by pc-t', out)
        self.assertFalse((self.tmp / 'engine-gpu1.lock').exists())
        self.assertEqual(sorted(p.name for p in self.tmp.glob('engine*.lock')), [])

    def test_arm_stack_takes_the_stack(self):
        setup, _ = self.launch(ARM='stack')
        self.assertIn('arm stack:', setup)
        self.assertIn('--loop-close', setup)

    def test_arm_antiloop_takes_the_loop_acts_alone(self):
        # SE2 (2026-12-02): the loop acts on the record-only set, no flag that puts a computed value
        setup, _ = self.launch(ARM='antiloop', NOEXACT='1')
        self.assertIn('arm antiloop:', setup)
        flags = setup.split('arm antiloop:', 1)[1].split(';', 1)[0].split()
        for f in ('--loop-close', '--answer-close', '--answer-rewind', '--early-cycle', '--guard-progress', '--shape-cap', '--cover-cap',
                  '--channel', '--stream-detect', '--unified-detect'):
            self.assertIn(f, flags)
        for f in ('--inline-calc', '--mathbackend', '--question-quote', '--approx-put', '--letter-count', '--question-line',
                  '--long-value', '--closed-equation', '--algorithm-track', '--repetend', '--steer-needed', '--exact-score'):
            self.assertNotIn(f, flags)

    def test_arms_py4_take_the_record_only_set_and_one_flag_each(self):
        # PY4 (modules plan): (a) --code-check, (b) --code-steer, (c) --code-answer, each alone on the record-only set (smoke_l4.PY4A-C)
        smoke = _smoke()
        own = {'py4a': '--code-check', 'py4b': '--code-steer', 'py4c': '--code-answer'}
        for arm, flag in own.items():
            with self.subTest(arm):
                setup, _ = self.launch(ARM=arm)
                flags = setup.split(f'arm {arm}:', 1)[1].split(';', 1)[0].split()
                self.assertEqual(flags, smoke.PILOT_RECORD_ONLY.split() + [flag])
                self.assertEqual(getattr(smoke, arm.upper()).split(), flags)
                for other in set(own.values()) - {flag}:
                    self.assertNotIn(other, flags)

    def test_arms_py4b_variants_take_b_and_one_flag_each(self):
        # ruling 13 (2026-12-03): V1, V3 on (b) (smoke_l4.PY4B1, PY4B3) differing from PY4B by their own flag; V2 (PY4B2) the raise alone
        smoke = _smoke()
        own = {'py4b1': '--code-steer-close', 'py4b2': '--code-raise', 'py4b3': '--code-repeat'}
        for arm, flag in own.items():
            with self.subTest(arm):
                setup, _ = self.launch(ARM=arm)
                flags = setup.split(f'arm {arm}:', 1)[1].split(';', 1)[0].split()
                base = [] if arm == 'py4b2' else ['--code-steer']   # V2 alone: the raise with no step back, as the gate's code-raise set
                self.assertEqual(flags, smoke.PILOT_RECORD_ONLY.split() + base + [flag])
                self.assertEqual(getattr(smoke, arm.upper()).split(), flags)
                for other in set(own.values()) - {flag} | {'--code-check', '--code-answer'}:
                    self.assertNotIn(other, flags)

    def test_arm_py4d_is_py4a_with_the_send_back(self):
        # PY4d (ruling 13): (a) with --code-return, differing from PY4A by its own flag (smoke_l4.PY4D)
        smoke = _smoke()
        setup, _ = self.launch(ARM='py4d')
        flags = setup.split('arm py4d:', 1)[1].split(';', 1)[0].split()
        self.assertEqual(flags, smoke.PILOT_RECORD_ONLY.split() + ['--code-check', '--code-return'])
        self.assertEqual(smoke.PY4D.split(), flags)
        for other in ('--code-steer', '--code-answer', '--code-steer-close', '--code-raise', '--code-repeat'):
            self.assertNotIn(other, flags)

    def test_arms_py4e_py4de_add_the_ban(self):
        # PY4e (ruling 15): py4e = py4a + --code-ban, py4de = py4d + --code-ban (smoke_l4.PY4E / PY4DE)
        smoke = _smoke()
        for arm, base in (('py4e', smoke.PY4A), ('py4de', smoke.PY4D)):
            with self.subTest(arm):
                setup, _ = self.launch(ARM=arm)
                flags = setup.split(f'arm {arm}:', 1)[1].split(';', 1)[0].split()
                self.assertEqual(flags, base.split() + ['--code-ban'])
                self.assertEqual(getattr(smoke, arm.upper()).split(), flags)

    def test_arm_py4eal_is_the_ban_on_the_antiloop_arm(self):
        # PY4e on the answer acts: py4eal = ANTILOOP + --code-check --code-ban (smoke_l4.PY4E_AL)
        smoke = _smoke()
        setup, _ = self.launch(ARM='py4eal')
        flags = setup.split('arm py4eal:', 1)[1].split(';', 1)[0].split()
        self.assertEqual(flags, smoke.ANTILOOP.split() + ['--code-check', '--code-ban'])
        self.assertEqual(smoke.PY4E_AL.split(), flags)
        self.assertEqual(sorted(flags), sorted(smoke.PY4E.split() + smoke.ANTILOOP_ACTS.split()))

    def test_arms_py4_flags_parse_in_tir4b(self):
        # every PY4 arm's flags are accepted by tir4b's own parser (the exact names of dbf1e2d)
        import shlex, sys as _sys
        _sys.path.insert(0, str(Path(__file__).resolve().parent / 'igc'))
        import tir4b
        smoke = _smoke()
        for arm in ('PY4A', 'PY4B', 'PY4C', 'PY4B1', 'PY4B2', 'PY4B3', 'PY4D', 'PY4E', 'PY4DE', 'PY4E_AL'):
            with self.subTest(arm):
                tir4b.parser().parse_args(['run', '--model', 'm', '--rows', 'r', '--out', 'o'] + shlex.split(getattr(smoke, arm)))

    def test_extra_args_are_written_into_setup(self):
        # trailing tir4b args reach the run and are recorded in `setup` beside the arm's flags
        setup, _ = self.launch('--code-check', '--live', '3', ARM='control')
        self.assertIn('extra: --code-check --live 3', setup)
        setup, _ = self.launch(ARM='control')
        self.assertIn('extra: ;', setup)

    def test_an_unknown_arm_is_refused(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith('MIP_CHANNEL')}
        env.update(REPO=self.repo.as_posix(), W=self.work.as_posix(), MIP_ENGINE_LOCK=self.lock.as_posix(), ARM='best', SRV=self.srv.as_posix())
        r = subprocess.run([SH, 'scripts/pc/pc_firstpass.sh', 'rows.jsonl', 't'], cwd=self.repo, env=env, capture_output=True, text=True,
                           timeout=60)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('ARM must be', r.stdout + r.stderr)

    def test_arm_default_is_control(self):
        setup, _ = self.launch()
        self.assertIn('arm control:', setup)
        self.assertNotIn('--loop-close', setup)

    def test_signals_unset_nothing_passed(self):
        setup, served = self.launch()
        self.assertNotIn('MIP_CHANNEL_SIGNALS', served)
        self.assertNotIn('MIP_CHANNEL_TOKPROB_K', served)
        self.assertNotIn('signals', setup)
        self.assertIn('--exact-score', setup)

    def test_signals_set_reach_the_server(self):
        setup, served = self.launch(MIP_CHANNEL_SIGNALS='tokprob,cand', MIP_CHANNEL_TOKPROB_K='64')
        self.assertIn('MIP_CHANNEL_SIGNALS=tokprob,cand', served)
        self.assertIn('MIP_CHANNEL_TOKPROB_K=64', served)
        self.assertIn('signals tokprob,cand k 64', setup)

    def test_noexact_drops_exact_score(self):
        setup, _ = self.launch(NOEXACT='1')
        self.assertNotIn('--exact-score', setup)
        self.assertIn('--channel', setup)

    def test_samples(self):
        self.assertIn('samples 2', self.launch()[0])
        self.assertIn('samples 1', self.launch(SAMPLES='1')[0])


class Gate1LlamaDir(unittest.TestCase):
    def load(self):
        spec = importlib.util.spec_from_file_location('gate1_parity', ROOT / 'scripts' / 'pc' / 'gate1_parity.py')
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m

    def test_default_unchanged(self):
        m = self.load()
        self.assertEqual(m.builds('C:/AI/llama.cpp'), m.BUILDS)
        self.assertEqual(m.BUILDS['patched'], 'C:/AI/llama.cpp/build-w4a8-mip/bin/llama-server.exe')

    def test_other_dir(self):
        b = self.load().builds('C:/AI/llama.cpp-mip2')
        self.assertEqual(b['patched'], 'C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe')
        self.assertEqual(b['stock'], 'C:/AI/llama.cpp/build-w4a8/bin/llama-server.exe')   # the stock build stays the one there is


if __name__ == '__main__':
    unittest.main()
