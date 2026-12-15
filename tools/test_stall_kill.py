"""The KV-pool livelock watcher (scripts/pc/stall_kill.sh), run on fake logs: hermetic, no engine, nothing stopped.

The rule (the script's header; TL3 tools arm, 2026-12-02): stop a tir4b run only when no answer has finished for STALL s counted from
the first "KV pool is full" line after the last finished answer. The test drives the real script with STALL and POLL shortened through
the environment and STALL_KILL_DRY=1, so it prints the Windows pid it would stop instead of calling taskkill. Three cases: answers keep
finishing between pool-full lines (no stop), a long tail with no pool-full line (no stop), pool full and no answer after it (stop, and
the pid named is that run dir's tir4b).
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SH = shutil.which('sh')
SCRIPT = (ROOT / 'scripts' / 'pc' / 'stall_kill.sh').as_posix()
STALL, POLL = 4, 1   # the test's bound: 4 s with no finished answer after a pool-full line, read each second (live: 2700, 60)
FULL = 'the KV pool is full; the request waits 30 s and is sent again (1)\n'   # tir4b's line, as fp-tl3-tools/control.log has it


@unittest.skipUnless(SH, 'needs sh')
class StallKill(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.run_dir = self.tmp / f'fp-stalltest-{os.getpid()}-{time.monotonic_ns()}'   # unique: the script finds the tir4b by it
        (self.run_dir / 'control').mkdir(parents=True)
        (self.run_dir / 'control' / 'inflight.jsonl').write_text('{"id": "x"}\n', encoding='utf-8')
        self.log = self.run_dir / 'control.log'
        self.log.write_text('1/10 done, 1 right, 16 s\n', encoding='utf-8')
        self.decoy = None

    def tearDown(self):
        if self.decoy is not None:
            if getattr(self, 'decoy_pid', None):
                try:
                    os.kill(self.decoy_pid, 9)   # the decoy's own python (a child of the sh below), by the pid it wrote
                except OSError:
                    pass
            self.decoy.kill()
            self.decoy.wait()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def start(self, **more):
        env = dict(os.environ, STALL=str(STALL), POLL=str(POLL), STALL_KILL_DRY='1', **more)
        return subprocess.Popen([SH, SCRIPT, self.run_dir.as_posix(), 'control'], env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)

    def add(self, line):
        with open(self.log, 'a', encoding='utf-8') as f:
            f.write(line)

    def end(self, p):
        self.add('tir4b exit 0\n')
        try:
            out, _ = p.communicate(timeout=30)
        finally:
            p.kill()   # a script that missed its end must not outlive the test
        return out

    def test_no_stop_while_answers_keep_finishing(self):
        # a pool-full line, then a finished answer 1.5 s later (inside STALL): each starts the bound, each finished answer clears it;
        # 4 rounds take about 12 s, past STALL, so without the reset the script would stop
        p = self.start()
        for k in range(2, 6):
            time.sleep(1.5)
            self.add(FULL)
            time.sleep(1.5)
            self.add(f'{k}/10 done, {k} right, {k * 10} s\n')
        out = self.end(p)
        self.assertIn('ended: tir4b exit 0', out)
        self.assertNotIn('LIVELOCK', out)
        self.assertNotIn('would stop', out)

    def test_no_stop_on_a_long_tail_with_no_pool_full_line(self):
        # one long answer that still has room: no finished answer for 2 x STALL, but the server never refused a step
        p = self.start()
        time.sleep(2 * STALL + 2 * POLL)
        out = self.end(p)
        self.assertIn('ended: tir4b exit 0', out)
        self.assertNotIn('LIVELOCK', out)
        self.assertNotIn('would stop', out)

    @unittest.skipUnless(os.name == 'nt', 'the pid lookup reads /proc/<pid>/winpid (MSYS / Git Bash)')
    def test_stop_after_pool_full_and_no_finished_answer(self):
        self.stop_case('tir4b.py run', {})

    @unittest.skipUnless(os.name == 'nt', 'the pid lookup reads /proc/<pid>/winpid (MSYS / Git Bash)')
    def test_stop_a_fork_runner_named_by_proc(self):
        # PROC: the PY4d fork runner (scripts/pc/py4d_fork.py run) is found by its own words, with the same log lines
        self.stop_case('py4d_fork.py run', dict(PROC='py4d_fork.py run'))

    @unittest.skipUnless(os.name == 'posix', 'Linux (LANTA): no /proc/<pid>/winpid, the pid itself and kill -9')
    def test_stop_on_linux_names_the_pid(self):
        self.stop_case('py4d_fork.py run', dict(PROC='py4d_fork.py run'), linux=True)

    def stop_case(self, words, more, linux=False):
        # a stand-in for the run's process: its command line holds `words` and the run dir, as the live one does
        # started through sh, as the launcher starts tir4b, so the MSYS `ps -ef` shows its arguments; it writes its own Windows pid
        pidfile = self.tmp / 'decoy.pid'
        code = f'import os, time; open({pidfile.as_posix()!r}, "w").write(str(os.getpid())); time.sleep(60)'
        if linux:   # Linux's ps shows every process's arguments: the python itself, with no sh around it to be found first
            self.decoy = subprocess.Popen([sys.executable, '-c', code, (self.run_dir / 'control').as_posix(), words])
        else:
            self.decoy = subprocess.Popen([SH, '-c', '"$0" -c "$1" "$3" "$2"', Path(sys.executable).as_posix(), code,
                                           (self.run_dir / 'control').as_posix(), words])
        for _ in range(100):
            if pidfile.exists() and pidfile.read_text():
                break
            time.sleep(0.1)
        self.decoy_pid = int(pidfile.read_text())
        p = self.start(**more)
        time.sleep(2 * POLL)   # the script counts pool-full lines written after it read the last finished answer (live, tir4b
        self.add(FULL)         # writes one at every 30 s retry, so a watcher started late still sees the next one)
        try:
            out, _ = p.communicate(timeout=STALL + 20 * POLL)
        finally:
            p.kill()
        self.assertIn('LIVELOCK stop', out)
        self.assertIn(f'no answer finished for {STALL} s; last: 1/10 done', out)
        self.assertIn(f'would stop pid {self.decoy_pid}' if linux else f'would stop winpid {self.decoy_pid}', out)
        self.assertIsNone(self.decoy.poll())   # dry: nothing was stopped
        self.assertTrue((self.run_dir / 'inflight-at-stop.jsonl').exists())


if __name__ == '__main__':
    unittest.main()
