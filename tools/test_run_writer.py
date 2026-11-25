"""tools/igc/run_writer.py: a run's outputs written as it goes, so a run cut before its end loses nothing it finished and leaves the
text of every answer still in flight (2026-11-26: a Colab stage cut by the session's limit lost its report.json and signals.jsonl,
and an answer at about 70,000 tokens left no text at all)."""
import json
import os
import signal
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.igc import run_writer as rw  # noqa: E402


class Tok:
    def decode(self, ids):
        return ''.join(chr(i) for i in ids)


class R:
    def __init__(self, rid, sample, out, finish=None):
        self.row, self.sample, self.out, self.finish, self.tok = dict(id=rid), sample, list(out), finish, Tok()
        self.started = time.monotonic() - 5


class WriteAtomic(unittest.TestCase):
    def test_same_bytes_as_a_text_mode_write(self):
        d = Path(tempfile.mkdtemp())
        text = '{"a": 1}\n{"b": "é"}\n'
        (d / 'old').write_text(text, encoding='utf-8')          # how tir4b wrote records.json and report.json
        with open(d / 'old2', 'w', encoding='utf-8') as f:        # and ids.jsonl / signals.jsonl
            f.write(text)
        rw.write_atomic(d / 'new', text)
        self.assertEqual((d / 'new').read_bytes(), (d / 'old').read_bytes())
        self.assertEqual((d / 'new').read_bytes(), (d / 'old2').read_bytes())

    def test_no_temp_file_left_and_replaces(self):
        d = Path(tempfile.mkdtemp())
        rw.write_atomic(d / 'f.json', 'one')
        rw.write_atomic(d / 'f.json', 'two')
        self.assertEqual((d / 'f.json').read_text(encoding='utf-8'), 'two')
        self.assertEqual(sorted(p.name for p in d.iterdir()), ['f.json'])

    def test_a_failed_write_keeps_the_old_file(self):
        d = Path(tempfile.mkdtemp())
        rw.write_atomic(d / 'f.json', 'old')

        class Boom:
            def __str__(self):
                raise RuntimeError('boom')
        with self.assertRaises(TypeError):
            rw.write_atomic(d / 'f.json', Boom())
        self.assertEqual((d / 'f.json').read_text(encoding='utf-8'), 'old')
        self.assertEqual(sorted(p.name for p in d.iterdir()), ['f.json'])


class AReaderHoldsTheFile(unittest.TestCase):
    """On Windows a rename over a file another process holds open fails (WinError 5), where the old direct write worked: seen on the
    PC when a watcher copied the partial files during a run (2026-11-26). The rename is tried again, then the file is written in
    place as before; a partial file that cannot be removed at the end is left, never an error."""

    def test_a_rename_that_keeps_failing_falls_back_to_a_direct_write(self):
        d = Path(tempfile.mkdtemp())
        calls = []

        def deny(src, dst):
            calls.append(1)
            raise PermissionError(5, 'Access is denied')
        old = rw.os.replace
        rw.os.replace = deny
        try:
            rw.write_atomic(d / 'records.json', 'new', pause=0)
        finally:
            rw.os.replace = old
        self.assertEqual((d / 'records.json').read_text(encoding='utf-8'), 'new')
        self.assertEqual(len(calls), rw.REPLACE_TRIES)
        self.assertEqual(sorted(p.name for p in d.iterdir()), ['records.json'])

    def test_a_rename_that_works_on_a_later_try(self):
        d = Path(tempfile.mkdtemp())
        calls = []
        old = rw.os.replace

        def flaky(src, dst):
            calls.append(1)
            if len(calls) < 3:
                raise PermissionError(5, 'Access is denied')
            return old(src, dst)
        rw.os.replace = flaky
        try:
            rw.write_atomic(d / 'f.json', 'x', pause=0)
        finally:
            rw.os.replace = old
        self.assertEqual((d / 'f.json').read_text(encoding='utf-8'), 'x')
        self.assertEqual(len(calls), 3)

    def test_clear_partials_never_raises(self):
        d = Path(tempfile.mkdtemp())
        (d / rw.INFLIGHT).write_text('x', encoding='utf-8')
        old = Path.unlink

        def busy(self, missing_ok=False):
            if not self.exists():
                raise FileNotFoundError(self)
            raise PermissionError(32, 'used by another process')
        Path.unlink = busy
        try:
            left = rw.clear_partials(d, pause=0)
        finally:
            Path.unlink = old
        self.assertEqual(left, [rw.INFLIGHT])


class InFlight(unittest.TestCase):
    def test_unfinished_answers_with_their_text(self):
        rs = [R('a', 0, [104, 105], finish='stop'), R('b', 1, [120, 121, 122]), R('c', 0, [])]
        rows, waiting = rw.inflight_rows(rs)
        self.assertEqual(waiting, 1)
        self.assertEqual([(x['id'], x['sample'], x['tokens'], x['text']) for x in rows], [('b', 1, 3, 'xyz')])
        self.assertFalse(rows[0]['from_service'])
        self.assertGreaterEqual(rows[0]['seconds'], 5)

    def test_the_service_tail_is_used_when_it_is_ahead(self):
        # a request that has not come back yet (a 70,000-token line of repeating digits is one request): the shim streamed its tokens
        r = R('b', 0, [97, 98])
        rows, _ = rw.inflight_rows([r], live_tail=lambda x: (2, [99, 100, 101]))
        self.assertEqual(rows[0]['text'], 'abcde')
        self.assertEqual(rows[0]['tokens'], 5)
        self.assertTrue(rows[0]['from_service'])
        rows, _ = rw.inflight_rows([r], live_tail=lambda x: (0, [99]))   # behind what the driver already took: the driver's ids
        self.assertEqual(rows[0]['text'], 'ab')
        self.assertFalse(rows[0]['from_service'])

    def test_a_tail_that_raises_is_not_fatal(self):
        def bad(x):
            raise KeyError(x)
        rows, _ = rw.inflight_rows([R('b', 0, [97])], live_tail=bad)
        self.assertEqual(rows[0]['text'], 'a')


class Partials(unittest.TestCase):
    def test_clear_removes_only_the_partial_files(self):
        d = Path(tempfile.mkdtemp())
        for n in rw.PARTIAL_FILES + ('report.json', 'records.json'):
            (d / n).write_text('x', encoding='utf-8')
        rw.clear_partials(d)
        self.assertEqual(sorted(p.name for p in d.iterdir()), ['records.json', 'report.json'])
        rw.clear_partials(d)   # twice: nothing to remove is not an error

    def test_partial_names_never_shadow_the_finished_ones(self):
        # report.json's existence means "the run ended" to answer_check.py, watch9.sh and run_sandbox_available.sh
        self.assertNotIn('report.json', rw.PARTIAL_FILES)
        self.assertNotIn('signals.jsonl', rw.PARTIAL_FILES)


class Snapshotter(unittest.TestCase):
    def test_calls_the_function_each_period_and_survives_an_error(self):
        calls = []

        def fn():
            calls.append(1)
            if len(calls) == 1:
                raise ValueError('a bad snapshot must not end the run')
        s = rw.Snapshotter(fn, period=0.05)
        s.start()
        time.sleep(0.4)
        s.stop()
        n = len(calls)
        self.assertGreaterEqual(n, 3)
        time.sleep(0.15)
        self.assertEqual(len(calls), n)   # stopped

    def test_period_has_its_source(self):
        # two snapshots per poll of the session driver, so a pull sees a state at most one period old
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'colab'))
        import session_driver
        self.assertLessEqual(rw.SNAPSHOT_S * 2, session_driver.POLL_S)


class CutHandler(unittest.TestCase):
    def test_the_handler_flushes_then_exits(self):
        got, exits = [], []
        old = signal.getsignal(signal.SIGTERM)
        try:
            handler = rw.install_cut_handler(lambda why: got.append(why), exit=exits.append)
            self.assertIsNotNone(handler)
            handler(signal.SIGTERM, None)
        finally:
            signal.signal(signal.SIGTERM, old)
        self.assertEqual(got, [f'cut by signal {int(signal.SIGTERM)}'])
        self.assertEqual(exits, [128 + int(signal.SIGTERM)])

    def test_a_flush_that_raises_still_exits(self):
        exits = []
        old = signal.getsignal(signal.SIGTERM)
        try:
            def bad(why):
                raise OSError('disk')
            handler = rw.install_cut_handler(bad, exit=exits.append)
            handler(signal.SIGTERM, None)
        finally:
            signal.signal(signal.SIGTERM, old)
        self.assertEqual(exits, [128 + int(signal.SIGTERM)])

    def test_not_installed_off_the_main_thread(self):
        got = []
        t = threading.Thread(target=lambda: got.append(rw.install_cut_handler(lambda why: None)))
        t.start()
        t.join()
        self.assertEqual(got, [None])


if __name__ == '__main__':
    unittest.main()
