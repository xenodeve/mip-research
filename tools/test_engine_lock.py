"""Tests of scripts/pc/engine_lock.py (modules master plan Q4): the shared engine.lock every PC launcher takes before an engine starts."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('engine_lock', ROOT / 'scripts' / 'pc' / 'engine_lock.py')
el = importlib.util.module_from_spec(spec)
spec.loader.exec_module(el)

GB = 1 << 30


def probe(engines=(), free=64 * GB, alive=(), on_gpu=None):
    return el.Probe(engines=lambda: list(engines), free_ram=lambda: free, pid_alive=lambda pid: pid in alive,
                    engines_on=lambda g: list((on_gpu or {}).get(g, ())))


class EngineLockTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.lock = Path(self.dir.name) / 'engine.lock'

    def tearDown(self):
        self.dir.cleanup()

    def test_acquire_then_held_lock_refuses(self):
        ok, msg = el.acquire(self.lock, 'run-a', pid=111, need=0, probe=probe(alive={111}))
        self.assertTrue(ok, msg)
        ok, msg = el.acquire(self.lock, 'run-b', pid=222, need=0, probe=probe(alive={111, 222}))
        self.assertFalse(ok)
        self.assertIn('run-a', msg)

    def test_release_frees_it(self):
        el.acquire(self.lock, 'run-a', pid=111, need=0, probe=probe(alive={111}))
        ok, _ = el.release(self.lock, 'run-a')
        self.assertTrue(ok)
        self.assertFalse(self.lock.exists())
        ok, msg = el.acquire(self.lock, 'run-b', pid=222, need=0, probe=probe(alive={222}))
        self.assertTrue(ok, msg)

    def test_release_by_another_owner_refused(self):
        el.acquire(self.lock, 'run-a', pid=111, need=0, probe=probe(alive={111}))
        ok, _ = el.release(self.lock, 'run-b')
        self.assertFalse(ok)
        self.assertTrue(self.lock.exists())

    def test_dead_holder_is_reclaimed(self):
        el.acquire(self.lock, 'run-a', pid=111, need=0, probe=probe(alive={111}))
        ok, msg = el.acquire(self.lock, 'run-b', pid=222, need=0, probe=probe(alive={222}))
        self.assertTrue(ok, msg)
        self.assertIn('stale', msg)
        self.assertEqual(el.read(self.lock)['owner'], 'run-b')

    def test_stale_lock_removed_by_another_before_reclaim(self):
        # 2026-12-02: a launcher saw a stale lock, and the file was gone by the time it unlinked it (FileNotFoundError, the run died)
        el.acquire(self.lock, 'run-a', pid=111, need=0, probe=probe(alive={111}))
        lock = self.lock

        def gone(pid):
            lock.unlink()   # the stale file is removed between the read and the unlink
            return False
        p = el.Probe(engines=lambda: [], free_ram=lambda: 64 * GB, pid_alive=gone, engines_on=lambda g: [])
        ok, msg = el.acquire(self.lock, 'run-b', pid=222, need=0, probe=p)
        self.assertTrue(ok, msg)
        self.assertEqual(el.read(self.lock)['owner'], 'run-b')

    def test_holder_without_pid_is_never_reclaimed(self):
        el.acquire(self.lock, 'run-a', pid=None, need=0, probe=probe())
        ok, _ = el.acquire(self.lock, 'run-b', pid=222, need=0, probe=probe(alive={222}))
        self.assertFalse(ok)

    def test_engine_alive_refuses_and_leaves_no_lock(self):
        ok, msg = el.acquire(self.lock, 'run-a', pid=111, need=0, probe=probe(engines=['llama-server.exe 4242']))
        self.assertFalse(ok)
        self.assertIn('llama-server', msg)
        self.assertFalse(self.lock.exists())

    def test_low_ram_refuses(self):
        ok, msg = el.acquire(self.lock, 'run-a', pid=111, need=8 * GB, probe=probe(free=2 * GB))
        self.assertFalse(ok)
        self.assertIn('free RAM', msg)
        self.assertFalse(self.lock.exists())

    def test_need_from_file_size(self):
        f = Path(self.dir.name) / 'model.gguf'
        f.write_bytes(b'x' * 4096)
        self.assertEqual(el.need_bytes(str(f), 0), 4096)
        self.assertEqual(el.need_bytes(None, 5), 5 * (1 << 20))

    def test_engine_names_matched_case_insensitively(self):
        rows = ['Image Name  PID', 'LLAMA-SERVER.EXE  10', 'python.exe  11', 'strata.exe  12']
        self.assertEqual(el.engines_in(rows), ['LLAMA-SERVER.EXE  10', 'strata.exe  12'])

    def test_per_card_locks_are_apart(self):
        ok, msg = el.acquire(el.lock_path(self.lock, 0), 'a', pid=1, need=0, gpu=0, probe=probe(alive={1, 2}))
        self.assertTrue(ok, msg)
        ok, msg = el.acquire(el.lock_path(self.lock, 1), 'b', pid=2, need=0, gpu=1, probe=probe(alive={1, 2}))
        self.assertTrue(ok, msg)
        ok, _ = el.acquire(el.lock_path(self.lock, 1), 'c', pid=3, need=0, gpu=1, probe=probe(alive={1, 2, 3}))
        self.assertFalse(ok)

    def test_per_card_engine_check_reads_only_that_card(self):
        busy = {0: ['llama-server.exe 4242']}
        ok, msg = el.acquire(el.lock_path(self.lock, 1), 'b', pid=2, need=0, gpu=1,
                             probe=probe(engines=['llama-server.exe 4242'], on_gpu=busy))
        self.assertTrue(ok, msg)
        ok, msg = el.acquire(el.lock_path(self.lock, 0), 'a', pid=1, need=0, gpu=0, probe=probe(on_gpu=busy))
        self.assertFalse(ok)
        self.assertIn('GPU 0', msg)

    def test_compute_apps_rows_filtered_by_card_and_engine(self):
        rows = [r'10, GPU-aaa, C:\x\llama-server.exe', r'11, GPU-bbb, C:\x\llama-server.exe', r'12, GPU-aaa, C:\Windows\explorer.exe']
        self.assertEqual(el.engines_on_rows(rows, 'GPU-aaa'), ['llama-server.exe 10'])

    def test_cli_per_card_lock_follows_the_env_lock(self):
        # the launchers' path: MIP_ENGINE_LOCK names the shared lock and --gpu N takes engine-gpuN.lock beside it, never in mip-work
        # (2026-12-02: a dead-pid engine-gpu1.lock appeared there while the suite ran; card 7 so a regression cannot meet a live lock)
        import subprocess
        import sys
        env = dict(os.environ, MIP_ENGINE_LOCK=self.lock.as_posix(), MIP_ENGINE_LOCK_NO_PROBE='1')
        cli = [sys.executable, str(ROOT / 'scripts' / 'pc' / 'engine_lock.py')]
        r = subprocess.run(cli + ['acquire', '--gpu', '7', '--owner', 'cli-t', '--pid', str(os.getpid())], env=env, capture_output=True,
                           text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(el.read(self.lock.with_name('engine-gpu7.lock'))['owner'], 'cli-t')
        r = subprocess.run(cli + ['release', '--gpu', '7', '--owner', 'cli-t'], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(list(Path(self.dir.name).glob('engine*.lock')), [])

    def test_lock_path_per_card(self):
        self.assertEqual(el.lock_path(Path('w/engine.lock'), None), Path('w/engine.lock'))
        self.assertEqual(el.lock_path(Path('w/engine.lock'), 1), Path('w/engine-gpu1.lock'))


if __name__ == '__main__':
    unittest.main()
