"""PY4f stage 1 (scripts/pc/py4f_stage1.sh) when a chunk's pc_firstpass.sh exits non-zero: 3 is engine_lock.py's refusal (another
engine holds the card), seen twice on 2026-12-12, when the stage then hung on `wait` for its stall watcher, which waits for a log that
never comes. The stage must stop the watcher, exit 3 promptly and leave nothing running; the same --go later resumes from the first
chunk not generated (a folder holding only `commit` and `setup` is not one), and --chunk runs one chunk alone.

Hermetic: a fake frozen tree (a git repo with a smoke_l4.py of two flag sets, a fake pc_firstpass.sh and the real stall_kill.sh), a
shared clone of this repo as the runner repo (with a stamp for the fake tree), all under a temp work folder W. No engine, no GPU: the
fake pc_firstpass.sh writes what the real one writes on a refusal (or a finished chunk) and starts nothing. Skipped where the
existence-checked machine paths (the server binary, the CUDA dll, the reader's env path) are absent.
"""
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE1 = ROOT / 'scripts' / 'pc' / 'py4f_stage1.sh'
SH = shutil.which('sh')
MACHINE = ['C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe', 'D:/Github/mip-research/build-cuda/mipmath.dll',
           'D:/Github/mip-research/.env']   # existence only, as the script checks them; nothing reads the env file
PROMPT = 30   # s: the stage must be back well inside one watcher poll (60 s) plus the checks' python starts
LOOSE = 120   # s: the bound of a run that generates several fake chunks (their reader checks start python), not the claim
POLL_LOCK = 57   # s: the watcher's poll in a refused run, a number no other sleep on the machine is likely to use

SMOKE = "ANTILOOP = '--loop-close --answer-close'\nPY4F_AL = '--loop-close --answer-close --code-check --code-ban-read'\n"
FAKE_FP = r'''#!/bin/sh
# the fake first pass: records its tag, then does what $W/fp-mode says (lock: the refusal's folder and exit 3; ok: a finished chunk)
ROWS=$1; TAG=$2; OUT=$W/bed4/fp-$TAG
echo $TAG >> $W/calls.txt
mkdir -p $OUT; echo fake > $OUT/commit; echo fake > $OUT/setup
if [ "$(cat $W/fp-mode)" = lock ]; then sleep 2; echo "engine lock refused"; exit 3; fi   # 2 s: the watcher is in its sleep
mkdir -p $OUT/antiloop; echo '[]' > $OUT/antiloop/records.json
echo "tir4b exit 0" > $OUT/antiloop.log; echo "reader exit 0" > $OUT/reader.log; echo FIRSTPASS DONE
'''


def git(*a, cwd):
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=cwd, check=True, capture_output=True)


@unittest.skipUnless(SH, 'no sh')
class Stage1Stop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = [m for m in MACHINE if not Path(m).exists()]
        if missing:
            raise unittest.SkipTest(f'not on this machine: {missing}')
        cls.tmp = Path(tempfile.mkdtemp(prefix='py4fstop'))
        w = cls.tmp / 'w'
        # the fake frozen tree
        tree0 = cls.tmp / 'tree0'
        (tree0 / 'scripts' / 'colab').mkdir(parents=True)
        (tree0 / 'scripts' / 'pc').mkdir(parents=True)
        (tree0 / 'scripts' / 'colab' / 'smoke_l4.py').write_text(SMOKE, encoding='utf-8')
        (tree0 / 'scripts' / 'pc' / 'pc_firstpass.sh').write_text(FAKE_FP, encoding='utf-8', newline='\n')
        shutil.copy(ROOT / 'scripts' / 'pc' / 'stall_kill.sh', tree0 / 'scripts' / 'pc' / 'stall_kill.sh')
        git('init', '-q', cwd=tree0)
        git('config', 'core.autocrlf', 'false', cwd=tree0)
        git('add', '.', cwd=tree0)
        git('commit', '-q', '-m', 'fake tree', cwd=tree0)
        cls.sha = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=tree0, capture_output=True, text=True).stdout.strip()
        w.mkdir()
        tree0.rename(w / f'run-{cls.sha[:7]}')
        shutil.copytree(w / f'run-{cls.sha[:7]}' / 'scripts', w / 'run-d15edc5' / 'scripts')   # PY4e final's tree: flags only
        for f in ('gguf/qwen35-4b-nvfp4-axion.gguf', 'q4b-hf/tokenizer.json', 'modules-cpu/py4f/fresh-1211/gen-arm.jsonl'):
            (w / f).parent.mkdir(parents=True, exist_ok=True)
            (w / f).write_text('x', encoding='utf-8')
        # the runner repo: a shared clone of this one at HEAD (the merge-base check), the runner scripts checked out, the stamp
        repo = cls.tmp / 'repo'
        subprocess.run(['git', 'clone', '-q', '--shared', '--no-checkout', str(ROOT), str(repo)], check=True, capture_output=True)
        git('checkout', 'HEAD', '--', 'scripts/pc', cwd=repo)
        (repo / 'results' / 'modules-1201').mkdir(parents=True)
        (repo / 'results' / 'modules-1201' / f'q3-stamp-{cls.sha[:7]}.json').write_text(
            '{"modules": {"code-check-ban-read-antiloop": {"status": "pass"}}}', encoding='utf-8')
        cls.w, cls.repo = w, repo

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        shutil.rmtree(self.w / 'bed4', ignore_errors=True)
        (self.w / 'calls.txt').unlink(missing_ok=True)

    def run_stage(self, mode, *more, script=STAGE1):
        (self.w / 'fp-mode').write_text(mode, encoding='utf-8')
        env = {k: v for k, v in os.environ.items() if k not in ('DRY', 'GO')}
        env.update(W=self.w.as_posix(), REPO=self.repo.as_posix())
        # stall_kill.sh's poll (live 60 s): a finished chunk's watcher ends at its next read; a refused run's is distinctive, so a
        # `sleep 57` left behind is the watcher's
        env['POLL'] = '1' if mode == 'ok' else str(POLL_LOCK)
        t = time.monotonic()
        out = self.tmp / 'stage.out'   # a file, not a pipe: a watcher left behind would hold a pipe open and hang the test
        with open(out, 'w', encoding='utf-8') as f:
            try:
                rc = subprocess.run([SH, str(script), '--go', 'fp', self.sha, 'fresh-1211', *more], stdout=f,
                                    stderr=subprocess.STDOUT, env=env, timeout=PROMPT if mode == 'lock' else LOOSE).returncode
            except subprocess.TimeoutExpired:
                rc = None
        took = time.monotonic() - t
        text = out.read_text(encoding='utf-8', errors='replace')
        if rc is None:
            self.stop_watchers()
            self.fail(f'the stage did not return in time ({mode}): {text[-800:]}')
        return subprocess.CompletedProcess([], rc, text, ''), took

    def stop_watchers(self):
        for l in self.watchers():
            subprocess.run([SH, '-c', f'kill {l.split()[1]}'], capture_output=True)

    def calls(self):
        f = self.w / 'calls.txt'
        return f.read_text(encoding='utf-8').split() if f.exists() else []

    def ps(self):
        return (subprocess.run([SH, '-c', 'ps -ef'], capture_output=True, encoding='utf-8', errors='replace').stdout or '').splitlines()

    def watchers(self):
        return [l for l in self.ps() if 'stall_kill' in l and self.w.as_posix() in l]

    def poll_sleeps(self):
        return [l for l in self.ps() if l.rstrip().endswith(f'sleep {POLL_LOCK}')]

    def chunk(self, name, done):
        d = self.w / 'bed4' / f'fp-py4fg-{name}'
        d.mkdir(parents=True)
        (d / 'commit').write_text('fake', encoding='utf-8')
        (d / 'setup').write_text('fake', encoding='utf-8')
        if done:
            (d / 'antiloop').mkdir()
            (d / 'antiloop' / 'records.json').write_text('[]', encoding='utf-8')
            (d / 'antiloop.log').write_text('tir4b exit 0\n', encoding='utf-8')
            (d / 'reader.log').write_text('reader exit 0\n', encoding='utf-8')

    def test_lock_refused_stops_promptly(self):
        p, took = self.run_stage('lock')
        self.assertEqual(p.returncode, 3, p.stdout[-800:])
        self.assertIn('engine lock was refused', p.stdout)
        self.assertNotIn('STAGE1', p.stdout.splitlines()[-1])
        self.assertLess(took, PROMPT)
        self.assertEqual(self.calls(), ['py4fg-c00'])
        end = time.time() + 10   # 10 s: a killed MSYS process can stay in `ps` a moment; a real orphan (`sleep 57`) outlives it
        while time.time() < end and (self.watchers() or self.poll_sleeps()):
            time.sleep(0.5)
        self.assertEqual(self.watchers(), [])
        self.assertEqual(self.poll_sleeps(), [])   # the watcher's poll sleep was stopped with it

    def test_resume_from_first_chunk_not_generated(self):
        self.chunk('c00', done=True)
        self.chunk('c01', done=False)   # a refused attempt: commit and setup only, not counted as generated
        p, _ = self.run_stage('lock')
        self.assertEqual(p.returncode, 3, p.stdout[-800:])
        self.assertIn('fp c00: ', p.stdout)
        self.assertIn('generated, skipped', p.stdout)
        self.assertEqual(self.calls(), ['py4fg-c01-r2'])   # c00 kept, c01's empty folder not reused, the next free name
        p, _ = self.run_stage('ok')
        self.assertEqual(p.returncode, 0, p.stdout[-800:])
        self.assertEqual(self.calls(), ['py4fg-c01-r2', 'py4fg-c01-r3', 'py4fg-c02', 'py4fg-c03', 'py4fg-c04'])
        self.assertIn('PY4F STAGE1 fp fresh-1211 --go END', p.stdout)
        self.assertEqual(self.watchers(), [])

    def test_one_chunk(self):
        p, _ = self.run_stage('ok', '--chunk', 'c03')
        self.assertEqual(p.returncode, 0, p.stdout[-800:])
        self.assertEqual(self.calls(), ['py4fg-c03'])
        p, _ = self.run_stage('ok', '--chunk', 'c09')
        self.assertEqual(p.returncode, 1)
        self.assertEqual(self.calls(), ['py4fg-c03'])


if __name__ == '__main__':
    unittest.main()
