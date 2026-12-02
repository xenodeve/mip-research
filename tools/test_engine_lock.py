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


def probe(engines=(), free=64 * GB, alive=()):
    return el.Probe(engines=lambda: list(engines), free_ram=lambda: free, pid_alive=lambda pid: pid in alive)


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


if __name__ == '__main__':
    unittest.main()
