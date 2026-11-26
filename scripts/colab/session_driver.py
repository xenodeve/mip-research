"""session_driver.py: one Colab session that carries every ready test as a list of stages, run on the PC (2026-11-25).

  python scripts/colab/session_driver.py PLAN.json [--colab PATH] [--dry-run]

PLAN.json:
  {"session": "l4s", "gpu": "L4", "max_minutes": 90, "max_cu": 3.0, "poll_s": 120, "local": "C:/.../l4-run-<date>",
   "uploads": [["local path", "/content/remote path"], ...],
   "stages": [{"name": "smoke", "cmd": "shell command on the VM", "out": "/content/smoke_out", "setup": false}, ...]}

AGENTS.md "One Colab session carries every test that is ready": the stages run in order, the cheapest and the one that can stop the
rest first, each only if the one before passed; each stage's results are pulled as it ends; the session's limits (minutes and compute
units) hold for the whole session; the VM is stopped when the last stage ends, when a stage fails, or at the deadline.

What the L4 session of 2026-11-25 taught (each line a fix):
- the VM side (scripts/colab/vm_stages.py) writes an end marker per stage (`<name>.rc`) and for the plan (`DONE`), and a STATUS.json
  heartbeat, so the end is visible without the job's own output;
- an exec that fails is "unknown", not "running": the driver retries with backoff and reads the same markers with `colab download`
  too (two status execs failed in a row and the VM sat 10 minutes idle after its job had ended);
- a hard deadline, min(max_minutes, max_cu / the rate `colab usage` shows while the VM is active, less a margin): past it the driver
  pulls what exists and stops the VM;
- `colab new` answering "Service Unavailable" opens no VM and costs nothing: it is retried NEW_WAIT_S apart until the plan's
  `new_wait_total_s` (default 1200 s, wall clock from the first try, the time of the calls included) has passed;
- before any VM is opened every local file the plan uploads must exist and be non-empty (exit 3 with the list, no VM); after a failed
  upload or launch the VM is stopped at once (nothing started on it, nothing to pull), and a stage that has no start marker (its state
  never seen as started) is never pulled;
- at the end: the rate, the minutes, the units, the tokens of every pulled report.json, and units per million generated tokens
  (all in, and generation only when the plan marks its setup stage).

What the L4 session of 2026-11-26 taught (stage 2 was cut by the session's limit with 7 of 8 answers finished; its report was lost and
the driver could not pull it):
- at the deadline the driver writes /content/stages/CUT on the VM, waits up to CUT_WAIT_S for the runner to cut the stage (SIGTERM,
  tir4b writes what it has) and pack it, pulls it as it is (its pack, or the partial pack the runner rewrites while a stage runs, and
  its `<name>.cut`), and only then stops the VM; the VM side also cuts by itself at `session_s` (the deadline, sent in the plan), so
  a lost exec cannot leave a stage unpacked;
- a stage may carry `budget_min`: the runner cuts it when its budget ends and the next stage starts (one long answer cannot eat the
  session);
- the final report names every stage that was cut (budget or session) or still running at the stop, and the files pulled for it;
  a stage's tokens come from its report.json, or from tir4b's report.partial.json when the run was cut (marked partial).

What the second review of 2026-11-26 found (G7): a stop that fails once left the VM running. The stop is now tried until `colab usage`
shows no active assignment (STOP_TRIES, STOP_BACKOFF_S apart); if it never does, the run exits 4 and its last line says so, with the
commands to run by hand. Every upload and the launch exec are bounded by the time left before the stop, as the downloads were (R17).

What the third review of 2026-11-26 found (H9): `usage` counts the account's assignments, so "no active assignment" fails on a clean
stop whenever another VM of the account is up (465 s of retries, then exit 4). The stop now confirms the driver's OWN VM: the session
name the driver passes to `colab new -s` is its id; `colab sessions` ("List all active sessions") is read after `new` and, when it
names that session, the stop is confirmed when the listing no longer does; when it never named it (or the client has no listing), the
stop is confirmed when the `stop` call answered and `usage`'s assignments are back to the count seen before `new` (the baseline). An
account with no assignment at all confirms the stop in every case. `t_stop` is the time of the confirmation (the units are counted to
it); `t_stop_asked` is when the first stop was asked.

Never uploads a .env, a key or a credential file (refused by name, as the VM side's pack does); never pushes anything anywhere else.
"""
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

NEW_WAIT_S = 300                   # an L4 that is not to be had: another try every five minutes, until the plan's `new_wait_total_s` ends
NEW_WAIT_TOTAL_S = 1200            # default of `new_wait_total_s`: wall clock from the first try, including the `colab new` calls themselves
POLL_S = 120                       # default of the plan's `poll_s`: how often the driver reads the VM's STATUS.json
CUT_POLL_S = 30                    # while waiting for a cut: the runner's STATUS.json heartbeat (vm_stages.HEARTBEAT_S)
CUT_WAIT_S = 150                   # the longest wait for a cut stage to end and be packed: the runner's grace from SIGTERM to SIGKILL
#                                    (vm_stages.CUT_GRACE_S = 60 s), its watch period (5 s) and a pack, read every CUT_POLL_S; it fits
#                                    in MARGIN_MIN, which the deadline keeps for this wait, the pulls and the stop
MARGIN_MIN = 5                     # the deadline keeps five minutes for the last pulls and the stop
STOP_RESERVE_S = 120               # the stop call's own bound (ColabCLI.stop): every other call must end this long before the stop is due
DOWNLOAD_S = 900                   # ColabCLI.download's own bound; a download is started only when it can end in time (R17)
EXEC_S = 120                       # ColabCLI.exec_file's default timeout; the client adds 30 s
BACKOFF_S = (30, 60, 120)          # after an exec and a download both failed: try again sooner than a poll, then back to the poll
STOP_TRIES = 6                     # G7 (the second review of 2026-11-26): the stop is tried until `colab usage` shows no active assignment,
STOP_BACKOFF_S = (15, 30, 60, 120, 240)   # at most STOP_TRIES times about 8 minutes apart in all (a transient CLI failure lasts seconds
#                                    to minutes; a VM left running costs the rate every hour), then the driver fails loudly
UPLOAD_S = 900                     # ColabCLI.upload's own bound; an upload is started only when it can end before the stop (G7)
SECRET = re.compile(r'(\.env|\.netrc|credentials|token\.json|id_rsa|id_ed25519|\.key|\.pem|\.p12)$', re.I)

STATUS_PY = """import json, os, sys
root = os.environ.get('ROOT', '/content/stages')
def rd(p):
    try:
        return open(p).read()
    except OSError:
        return None
print('STATUS ' + (rd(os.path.join(root, 'STATUS.json')) or 'null').strip())
print('DONE ' + json.dumps((rd(os.path.join(root, 'DONE')) or '').strip() or None))
"""
CUT_PY = """import os
# the driver's deadline (2026-11-26): the runner (vm_stages.py) cuts the stage running, packs it and starts no other
open(os.path.join(os.environ.get('ROOT', '/content/stages'), 'CUT'), 'w').write('cut by the driver at its deadline\\n')
print('CUT_SENT')
"""
LAUNCH_PY = """import os, subprocess, sys
# the pattern that worked on 2026-11-25 (job.py): nohup, every standard stream closed, a session of its own, no intermediate process;
# SESSION_S: the seconds left to the driver's deadline when this exec was sent (R16), so the runner's own cut is not late by the uploads
extra = ['--session-s', os.environ['SESSION_S']] if os.environ.get('SESSION_S') else []
subprocess.Popen(['nohup', sys.executable, '-u', '/content/vm_stages.py', '/content/plan.json', '--root', '/content/stages'] + extra,
                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, cwd='/content')
print('LAUNCHED')
"""


class ColabCLI:
    """The `colab` executable, each call bounded; a failed call returns None (an error is never read as a state)."""

    def __init__(self, exe, session, log=print):
        self.exe, self.session, self.log = exe, session, log

    def _run(self, args, timeout):
        env = dict(os.environ, MSYS_NO_PATHCONV='1')
        try:
            p = subprocess.run([self.exe] + args, capture_output=True, text=True, timeout=timeout, env=env, encoding='utf-8',
                               errors='replace')
        except (OSError, subprocess.SubprocessError) as e:
            self.log(f'colab {args[0]}: {e!r}')
            return None
        if p.returncode != 0:
            self.log(f'colab {args[0]} exit {p.returncode}: {(p.stderr or p.stdout)[-300:]}')
            return None
        return p.stdout

    def usage(self):
        out = self._run(['usage'], 60)
        if out is None:
            return None
        num = lambda pat: float(m.group(1)) if (m := re.search(pat, out)) else None   # noqa: E731
        return dict(balance=num(r'balance:\s*([0-9.]+)'), rate=num(r'rate:\s*([0-9.]+)'), active=num(r'assignments:\s*([0-9]+)'))

    def new(self, gpu):
        # gpu "CPU" (or empty): a CPU runtime, `colab new` without --gpu (2026-11-27: the integration gate runs there when the PC
        # cannot, before any GPU is opened)
        cpu = not gpu or str(gpu).upper() == 'CPU'
        return self._run(['new', '-s', self.session] + ([] if cpu else ['--gpu', gpu]), 900) is not None

    def upload(self, local, remote, timeout=UPLOAD_S):
        return self._run(['upload', '-s', self.session, str(local), remote], timeout) is not None

    def exec_file(self, path, env=None, timeout=120):
        args = ['exec', '-s', self.session, '--timeout', str(timeout), '-f', str(path)]
        for k, v in (env or {}).items():
            args += ['--env', f'{k}={v}']
        return self._run(args, timeout + 30)

    def download(self, remote, local, timeout=900):
        return self._run(['download', '-s', self.session, remote, str(local)], timeout) is not None

    def stop(self):
        return self._run(['stop', '-s', self.session], 120) is not None

    def sessions(self):
        """The words of `colab sessions` ("List all active sessions"), as a set; None when the call failed. The driver asks only
        whether its own session name is among them (SessionDriver.own_listed), and trusts the listing only after it was seen to name
        the session `new` opened."""
        out = self._run(['sessions'], 60)
        return None if out is None else session_names(out)


def session_names(out):
    """The session names of a `colab sessions` table: the first column of each row, the header row left out (J7, round 4: every word
    of the table was taken, so a session named like a GPU or a status, `L4`, `running`, matched another VM's row). A header row is
    the first row when every word of it is upper case (`NAME GPU STATUS`)."""
    rows = [ln.split() for ln in str(out).splitlines() if ln.strip()]
    if rows and all(re.fullmatch(r'[A-Z_]+', w) for w in rows[0]):
        rows = rows[1:]
    return {r[0] for r in rows}


class SessionDriver:
    def __init__(self, plan, cli, sleep=time.sleep, clock=time.time, log=print):
        self.plan, self.cli, self.sleep, self.clock, self.log = plan, cli, sleep, clock, log
        self.local = Path(plan['local'])
        self.local.mkdir(parents=True, exist_ok=True)
        self.stages = [s['name'] for s in plan['stages']]
        self.pulled, self.state, self.done = set(), {}, None
        self.pulled_files = {}   # stage -> the files pulled for it
        self.partial_tokens = set()
        self.end = None
        self.stop_by = None   # R17: the VM is stopped by the deadline plus MARGIN_MIN, whatever the pulls do (units before records)
        self.t_new = self.t_stop = self.t_stop_asked = None
        self.baseline_active = None   # H9: the account's assignments before `new` (another VM of the account counts there)
        self.listing_names_own = False   # H9: `colab sessions` was seen to name this driver's session after `new`
        self.rate = None
        self.unknown = 0
        self.launched = False

    # ---- the calls, each bounded by the time left before the stop (R17, the review of 2026-11-26) --------------------------------------
    def _left(self):
        return None if self.stop_by is None else self.stop_by - STOP_RESERVE_S - self.clock()

    def _download(self, remote, local):
        """cli.download bounded by the time left before the stop: its timeout cut to that time; skipped (False) when under 30 s is
        left, or when the client takes no timeout and its own bound (DOWNLOAD_S) does not fit."""
        left = self._left()
        if left is None or left >= DOWNLOAD_S:
            return self.cli.download(remote, local)
        if left >= 30:
            try:
                return self.cli.download(remote, local, timeout=int(left))
            except TypeError:   # a client with no timeout of its own to cut
                pass
        self.log(f'skipped the download of {remote}: {max(0, left):.0f} s left before the stop')
        return False

    def _upload(self, local, remote):
        """cli.upload bounded by the time left before the stop (G7): its timeout cut to that time; refused (False) when under a minute
        is left: the VM is then stopped with nothing launched."""
        left = self._left()
        if left is None or left >= UPLOAD_S:
            return self.cli.upload(local, remote)
        if left >= 60:
            try:
                return self.cli.upload(local, remote, timeout=int(left))
            except TypeError:   # a client with no timeout of its own to cut
                pass
        self.log(f'refused the upload of {local}: {max(0, left):.0f} s left before the stop')
        return False

    def own_listed(self):
        """True / False: whether `colab sessions` names this driver's session; None when the client has no listing or it failed."""
        fn = getattr(self.cli, 'sessions', None)
        if fn is None:
            return None
        names = fn()
        if names is None:
            return None
        return getattr(self.cli, 'session', None) in names

    def learn_own(self):
        """After `new`: whether the account's listing names the session just opened (then the stop is confirmed by its absence)."""
        self.listing_names_own = self.own_listed() is True
        self.log(f'own session {getattr(self.cli, "session", None)!r} '
                 + ('named by `colab sessions`: its stop is confirmed when the listing no longer names it' if self.listing_names_own else
                    'not identified by a listing: its stop is confirmed by the stop call and the assignments back to '
                    f'{self.baseline_active}'))

    def _gone(self, ok, u):
        """H9: whether this driver's own VM is gone, after a stop call that answered (ok) and the usage u read after it."""
        active = (u or {}).get('active')
        if active is None:
            return False                      # usage unknown: an error is never read as a state
        if active == 0:
            return True                       # no assignment on the account at all
        if self.listing_names_own:
            # J7 (round 4): the listing was seen to name this driver's own session, so its absence proves this VM gone whatever
            # another VM of the account does meanwhile; read before the count, which cannot tell this VM from another
            listed = self.own_listed()
            return listed is False            # None (no answer) is unknown, not gone
        base = self.baseline_active or 0      # unknown before `new`: as strict as no other VM
        if active > base:
            self.log(f'assignments {active:.0f} > {base:.0f} before `new`: this VM, or one opened since by someone else')
            return False
        return bool(ok)

    def stop_confirmed(self):
        """G7 and H9: cli.stop(), then `colab usage`; done when this driver's own VM is gone (_gone), else tried again
        (STOP_BACKOFF_S apart), at most STOP_TRIES times. (True, usage) when confirmed; (False, the last usage) when every try failed.
        t_stop is the time of the confirmation (of the last try when none confirmed); t_stop_asked the time of the first try."""
        u = None
        self.t_stop_asked = self.clock()
        for k in range(1, STOP_TRIES + 1):
            ok = self.cli.stop()
            u = self.cli.usage()
            if self._gone(ok, u):
                self.t_stop = self.clock()
                if k > 1:
                    self.log(f'stop confirmed on try {k}')
                return True, u
            self.log(f'stop try {k} of {STOP_TRIES}: stop {"answered" if ok else "failed"}, usage {u}: not confirmed')
            if k < STOP_TRIES:
                self.sleep(STOP_BACKOFF_S[min(k - 1, len(STOP_BACKOFF_S) - 1)])
        self.t_stop = self.clock()   # not confirmed: the VM may still run, so the minutes to here are a lower bound
        return False, u

    def _exec(self, path, env=None):
        """cli.exec_file with its timeout cut to the time left before the stop; skipped (None) when under a minute is left."""
        left = self._left()
        timeout = EXEC_S if left is None else min(EXEC_S, int(left) - 30)
        if timeout < 30:
            self.log(f'skipped an exec: {max(0, left or 0):.0f} s left before the stop')
            return None
        return self.cli.exec_file(path, env=env, timeout=timeout) if env else self.cli.exec_file(path, timeout=timeout)

    # ---- reading the VM -----------------------------------------------------------------------------------------------------------
    def read_status(self):
        """(stages dict, done) from an exec, else from downloads of the markers; None when neither answered (unknown)."""
        tmp = Path(tempfile.mkdtemp())
        script = tmp / 'status.py'
        script.write_text(STATUS_PY, encoding='utf-8')
        out = self._exec(script)
        if out is not None and 'STATUS ' in out:
            try:
                st = json.loads(out.split('STATUS ', 1)[1].split('\n', 1)[0])
                done = json.loads(out.split('DONE ', 1)[1].split('\n', 1)[0])
                return (st or {}).get('stages', {}), done
            except (ValueError, IndexError):
                pass
        if self._download('/content/stages/STATUS.json', tmp / 'STATUS.json'):
            st = json.loads((tmp / 'STATUS.json').read_text(encoding='utf-8'))
            done = None
            if self._download('/content/stages/DONE', tmp / 'DONE'):
                done = (tmp / 'DONE').read_text(encoding='utf-8').strip() or None
            return st.get('stages', {}), done
        return None

    def pull_stage(self, name):
        """A stage's pack and markers. A stage cut or still running: its cut marker too, and its partial pack when it is still running
        or its final pack is not there (vm_stages.py rewrites the partial pack while a stage runs)."""
        st = str(self.state.get(name, ''))
        files = [f'{name}.tar.gz', f'{name}.log', f'{name}.start', f'{name}.rc']
        if st.startswith('cut') or st == 'running' or not st:
            files.append(f'{name}.cut')
        got = [f for f in files if self._download(f'/content/stages/{f}', self.local / f)]
        if f'{name}.tar.gz' not in got or st == 'running':
            f = f'{name}.partial.tar.gz'
            if self._download(f'/content/stages/{f}', self.local / f):
                got.append(f)
        self.pulled.add(name)
        self.pulled_files[name] = got
        self.log(f'pulled stage {name} ({st or "state unknown"}): {", ".join(got) or "nothing"}')

    def started(self, name):
        """True when the stage's state was seen as running, passed or failed (so its `<name>.start` marker exists on the VM)."""
        st = str(self.state.get(name, ''))
        return st == 'running' or self.ended(st)

    @staticmethod
    def ended(st):
        """A stage state that is final: passed, failed, or cut (by its budget or the session's limit)."""
        st = str(st)
        return st == 'passed' or st.startswith('failed') or st.startswith('cut')

    def pull_what_exists(self):
        started = [n for n in self.stages if self.started(n)]
        if not self.state and self.launched:   # launched, but no status was ever read: try every stage
            started = list(self.stages)
        for name in self.stages:
            if name not in self.pulled and name in started:
                self.pull_stage(name)
        if started:
            for f in ('STATUS.json', 'DONE'):
                self._download(f'/content/stages/{f}', self.local / f)

    # ---- the session --------------------------------------------------------------------------------------------------------------
    def open_vm(self):
        before = self.cli.usage()
        self.log(f'usage before: {before}')
        self.balance_before = (before or {}).get('balance')
        self.baseline_active = (before or {}).get('active')
        total = float(self.plan.get('new_wait_total_s', NEW_WAIT_TOTAL_S))
        t0, k = self.clock(), 0
        while True:
            k += 1
            if k > 1:
                # J7 (round 4): the count before `new` is read again before each try, so a VM another hand opened during the wait
                # is in the baseline the stop's fallback count compares with
                again = self.cli.usage()
                if (again or {}).get('active') is not None:
                    self.baseline_active = again['active']
            if self.cli.new(self.plan.get('gpu', 'L4')):
                self.t_new = self.clock()
                self.learn_own()
                return True
            self.cli.stop()   # nothing to stop when no VM was assigned; harmless
            left = total - (self.clock() - t0)
            if left <= 0:
                self.log(f'no VM after {k} tries and {total - left:.0f} s (limit {total:.0f} s)')
                return False
            self.log(f'no VM (try {k}); again in {min(NEW_WAIT_S, left):.0f} s ({left:.0f} s of {total:.0f} s left)')
            self.sleep(min(NEW_WAIT_S, left))

    def missing_uploads(self):
        """The plan's local upload files that do not exist or are empty."""
        bad = []
        for local, _ in self.plan.get('uploads', []):
            p = Path(local)
            if not p.is_file() or p.stat().st_size == 0:
                bad.append(str(local))
        return bad

    def deadline(self):
        u = self.cli.usage() or {}
        self.rate = u.get('rate') or self.plan.get('rate_guess')
        minutes = float(self.plan.get('max_minutes', 90))
        if self.rate:
            minutes = min(minutes, float(self.plan.get('max_cu', 3.0)) / self.rate * 60)
        self.log(f'rate {self.rate} CU/h; deadline {minutes - MARGIN_MIN:.0f} min after the VM opened')
        return self.t_new + (minutes - MARGIN_MIN) * 60

    def upload_all(self):
        tmp = Path(tempfile.mkdtemp())
        vm_plan = dict(stages=[{k: v for k, v in s.items() if k in ('name', 'cmd', 'out', 'env', 'budget_min')} for s in self.plan['stages']])
        files = list(self.plan.get('uploads', [])) + [[str(Path(__file__).with_name('vm_stages.py')), '/content/vm_stages.py']]
        longest = 0.0
        for local, remote in files:
            if SECRET.search(Path(local).name):
                raise SystemExit(f'refused to upload {local}: a secret by its name')
            t0 = self.clock()
            if not self._upload(local, remote):
                return False
            longest = max(longest, self.clock() - t0)
        # R16 (the review of 2026-11-26): the runner counts session_s from its own start, after every upload; the plan is written
        # last, its session_s taken now less the longest upload so far (the plan's own upload is not longer), and the launch exec
        # sends the seconds left at that moment too (SESSION_S; the runner uses the smaller)
        if self.end is not None:   # the runner cuts by itself at the deadline too (vm_stages.Runner.session_over)
            vm_plan['session_s'] = round(max(0.0, self.end - self.clock() - longest), 1)
        (tmp / 'plan.json').write_text(json.dumps(vm_plan), encoding='utf-8')
        if not self._upload(str(tmp / 'plan.json'), '/content/plan.json'):
            return False
        (tmp / 'launch.py').write_text(LAUNCH_PY, encoding='utf-8')
        env = dict(SESSION_S=str(round(max(0.0, self.end - self.clock()), 1))) if self.end is not None else None
        out = self._exec(tmp / 'launch.py', env=env)   # bounded by the time left before the stop (G7)
        if out is not None and 'LAUNCHED' in out:
            return True
        # an exec that timed out is unknown, not failed (2026-11-26: the launch exec timed out and the VM was stopped at once): ask
        # the VM for the runner's own STATUS.json before concluding that nothing started
        self.log('the launch exec gave no answer; looking for the runner STATUS.json')
        for _ in range(3):
            if self._download('/content/stages/STATUS.json', tmp / 'STATUS.json'):
                self.log('the runner is up (STATUS.json found): the launch worked')
                return True
            self.sleep(20)
        return False

    def run(self):
        """The session (_run); exit 4 whatever happened before when the stop was never confirmed (G7)."""
        self.stop_failed = False
        rc = self._run()
        return 4 if self.stop_failed else rc

    def _run(self):
        bad = self.missing_uploads()
        if bad:
            self.log('REFUSED: local files to upload missing or empty, no VM opened: ' + ', '.join(bad))
            return 3
        if not self.open_vm():
            self.log('no VM was assigned: nothing ran, nothing to stop')
            return 2
        rc = 1
        try:
            end = self.end = self.deadline()
            self.stop_by = end + MARGIN_MIN * 60
            if not self.upload_all():
                self.log('upload or launch failed: stopping the VM first; no stage is known to have started, so nothing is pulled')
                return 1
            self.launched = True
            poll = float(self.plan.get('poll_s', POLL_S))
            while True:
                got = self.read_status()
                if got is None:
                    self.unknown += 1
                    wait = BACKOFF_S[min(self.unknown - 1, len(BACKOFF_S) - 1)]
                    self.log(f'status unknown ({self.unknown} in a row): exec and download both failed')
                else:
                    self.unknown = 0
                    self.state, self.done = got
                    for name, st in self.state.items():
                        if name not in self.pulled and self.ended(st):
                            self.pull_stage(name)
                    if self.done:
                        self.log(f'plan ended: {self.done}')
                        rc = 0 if self.done == 'ok' else 1
                        break
                    wait = poll
                if self.clock() >= end:
                    self.log('DEADLINE: cutting the stage running, pulling what exists, then stopping the VM')
                    self.cut_at_deadline()
                    break
                self.sleep(min(wait, max(1.0, end - self.clock())))
        finally:
            self.pull_what_exists()
            stopped, after = self.stop_confirmed()
            self.log(f'usage after: {after}')
            self.balance_after = (after or {}).get('balance')
            self.log(self.summary())
            if not stopped:
                self.stop_failed = True
                self.log(f'STOP NOT CONFIRMED after {STOP_TRIES} tries: the VM may still be running and spending units. Run by hand now: '
                         f'colab stop -s {getattr(self.cli, "session", "<session>")} ; colab sessions ; colab usage   (until the session is not '
                         f'listed and the assignments are back to {self.baseline_active})')
        return rc

    def cut_at_deadline(self):
        """Write the runner's CUT file, then read the status every CUT_POLL_S until the plan has ended or CUT_WAIT_S has passed,
        pulling each stage as it ends (the cut one packed as it is)."""
        tmp = Path(tempfile.mkdtemp())
        (tmp / 'cut.py').write_text(CUT_PY, encoding='utf-8')
        out = self._exec(tmp / 'cut.py')
        self.log('cut sent' if out is not None and 'CUT_SENT' in out else
                 'the cut exec gave no answer: the runner cuts by itself at session_s; waiting for it')
        t0 = self.clock()
        while self.clock() - t0 < CUT_WAIT_S and (self._left() is None or self._left() > 30):
            self.sleep(min(CUT_POLL_S, CUT_WAIT_S - (self.clock() - t0)))
            got = self.read_status()
            if got is None:
                continue
            self.state, self.done = got
            for name, st in self.state.items():
                if name not in self.pulled and self.ended(st):
                    self.pull_stage(name)
            if self.done:
                self.log(f'plan ended after the cut: {self.done}')
                return True
        self.log(f'the runner did not end within {CUT_WAIT_S} s of the cut: pulling the partial pack')
        return False

    # ---- the session's cost ---------------------------------------------------------------------------------------------------------
    def tokens(self):
        """Generated tokens per stage, from the report.json inside each pulled stage pack."""
        out = {}
        for name in self.stages:
            pack = self.local / f'{name}.tar.gz'
            if not pack.exists() or not tarfile.is_tarfile(pack):
                pack = self.local / f'{name}.partial.tar.gz'
            if not pack.exists():
                continue
            try:
                with tarfile.open(pack) as tar:
                    members = tar.getmembers()
                    # a run's report.json; a run cut before its end left tools/igc/run_writer's report.partial.json instead
                    done = {str(Path(m.name).parent) for m in members if m.name.endswith('report.json')}
                    for m in members:
                        partial = m.name.endswith('report.partial.json') and str(Path(m.name).parent) not in done
                        if m.name.endswith('report.json') or partial:
                            out[name] = out.get(name, 0) + int(json.load(tar.extractfile(m)).get('tokens') or 0)
                            if partial:
                                self.partial_tokens.add(name)
            except (tarfile.TarError, ValueError, OSError, EOFError):
                pass
        return out

    def stage_seconds(self, name):
        """A stage's wall clock from its pulled markers (<name>.start, the first line of <name>.rc is the code, the second the end)."""
        try:
            t0 = int((self.local / f'{name}.start').read_text(encoding='utf-8').split()[0])
            t1 = int((self.local / f'{name}.rc').read_text(encoding='utf-8').split()[1])
            return t1 - t0
        except (OSError, ValueError, IndexError):
            return None

    def summary(self):
        minutes = (self.t_stop - self.t_new) / 60 if self.t_new and self.t_stop else None
        cu = self.rate * minutes / 60 if self.rate and minutes is not None else None
        toks = self.tokens()
        total = sum(toks.values())
        lines = [f'session: rate {self.rate} CU/h, {minutes:.1f} min' if minutes is not None else 'session: no VM time',
                 f'units by the rate: {cu:.2f} CU' if cu is not None else 'units: unknown',
                 f'balance {getattr(self, "balance_before", None)} -> {getattr(self, "balance_after", None)}',
                 f'tokens: {total} ({toks})' + (f'; partial (finished answers of a cut run only): {sorted(self.partial_tokens)}'
                                                  if self.partial_tokens else '')]
        for name in self.stages:
            st = str(self.state.get(name, ''))
            if st.startswith('cut') or st == 'running':
                what = f'cut ({st.split(": ", 1)[1]})' if st.startswith('cut') else 'running at the stop'
                lines.append(f'{name}: {what}; pulled {", ".join(self.pulled_files.get(name, [])) or "nothing"}')
        if cu and total:
            lines.append(f'CU per million generated tokens, all in: {cu / total * 1e6:.1f}')
        gen_s = sum(self.stage_seconds(s['name']) or 0 for s in self.plan['stages'] if not s.get('setup'))
        if self.rate and total and gen_s:
            lines.append(f'CU per million generated tokens, the stages that generate only ({gen_s / 60:.1f} min): '
                         f'{self.rate * gen_s / 3600 / total * 1e6:.1f}')
        return '\n'.join(lines)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    plan = json.loads(Path(argv[0]).read_text(encoding='utf-8'))
    exe = argv[argv.index('--colab') + 1] if '--colab' in argv else str(Path.home() / '.local' / 'bin' / 'colab.exe')
    if '--dry-run' in argv:
        print(json.dumps(plan, indent=1))
        return 0
    log_path = Path(plan['local']) / 'driver.log'
    log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(msg):
        line = f'{time.strftime("%H:%M:%S")} {msg}'
        print(line, flush=True)
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    return SessionDriver(plan, ColabCLI(exe, plan.get('session', 'mip'), log=log), log=log).run()


if __name__ == '__main__':
    sys.exit(main())
