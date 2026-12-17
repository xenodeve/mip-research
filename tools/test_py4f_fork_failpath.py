"""PB-43: the fork stage's failure path (scripts/pc/py4f_fork.sh, scripts/pc/py4f_dead.py; read rules addendum A5 rule d as
corrected 2026-12-12, and A7). Holes closed here, each a test that failed on the runner of 4141d51:
  a. DONE only when every arm that was to run has its own `tir4b exit 0`, every bank key x sample has a record in each arm over the
     attempts, and read-ban (and read-pair) exited 0;
  b. an arm with no arm.json in a dead attempt (it never started: the reference died first) is expected whole, so all its answers
     are hit and it runs in full in -rN, never as an empty record list with a written `tir4b exit 0`;
  c. a refused engine lock or a server that did not start leaves a folder the next --go reuses: no DEAD, no rerun slot spent;
  d. the death conditions are the pin's (the KV retry pair a dead line under A5 corrected_2 item 5: the pin wins over the older
     'recorded only' sentence);
  e. dead.json records, per arm, how many of its answers were in flight at each dead line, and a bound at an exit death.
Synthetic folders and a hermetic runner harness: a fake frozen tree, a shared clone of this repository as the runner repo holding the
working tree's scripts/pc (committed in the clone), a fake engine lock, server, curl, sleep and fork runner. No engine, no GPU, no
stored record, no gold."""
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from scripts.pc import py4d_fork as F
from scripts.pc import py4f_dead as D

ROOT = Path(__file__).resolve().parents[1]
FORK = ROOT / 'scripts' / 'pc' / 'py4f_fork.sh'
SH = shutil.which('sh')
KILLWAIT_TEST = 15   # s: half of LANTA's KillWait (30 s, the lanta skill, read live), so a pass leaves the real one room
T0 = 1_000_000.0
BANK_ROWS = [dict(id='q1', sample=0, suite='s', question='x', answer='y'), dict(id='q2', sample=0, suite='s', question='x', answer='y')]
ALL = ['q1#0', 'q1#1', 'q2#0', 'q2#1']   # answer_keys of BANK_ROWS at 2 samples
ARMS = ['py4fal-ref', 'py4fal']


def drec(i, sample, finish='stop', start=1.0, end=2.0, arm='py4fal'):
    return dict(id=i, sample=sample, finish=finish, prompt_tokens=10, tokens=40, injected=0, fork_arm=arm,
                wall=dict(start=T0 + start, end=T0 + end))


def log_line(t, text):
    m, s = divmod(t, 60)
    return f'{int(m)}.{int(s):02d}.{int(round((s - int(s)) * 1000)):03d}.000 {text}'


POOL_LINE = "I srv    load_model: initializing, n_slots = 5, n_ctx_slot = 1000, kv_unified = 'true'"
RETRY = 'W decode: failed to find a memory slot for batch of size 1'


class Judge(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.bank = self.tmp / 'bank-room.jsonl'
        self.bank.write_text(''.join(json.dumps(r) + '\n' for r in BANK_ROWS), encoding='utf-8')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fold(self, name, arms, log='', exits=None, keys=None):
        """arms: arm -> records (None: the arm never started: no folder, no log)."""
        f = self.tmp / name
        f.mkdir()
        (f / 'llama.log').write_text(log_line(0.1, POOL_LINE) + '\n' + log, encoding='utf-8')
        (f / 'server-wall').write_text(f'{T0}\n', encoding='utf-8')
        for a, recs in arms.items():
            if recs is None:
                continue
            (f / a).mkdir()
            (f / a / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
            plan = dict(bank=str(self.bank), samples=2, live=4)
            if keys and a in keys:
                plan['keys'] = keys[a]
            (f / a / 'arm.json').write_text(json.dumps(plan), encoding='utf-8')
            ex = (exits or {}).get(a, 0)
            (f / f'{a}.log').write_text('1/1 done\n' + ('' if ex is None else f'tir4b exit {ex}\n'), encoding='utf-8')
        return f

    # ---- b: an arm that never started is expected whole ------------------------------------------------------------------------
    def test_an_arm_that_never_started_is_hit_whole(self):
        f = self.fold('fork-bank-room', {'py4fal-ref': [drec('q1', 0, arm='py4fal-ref')], 'py4fal': None}, exits={'py4fal-ref': 1})
        res = D.judge(f, ARMS, bank=self.bank, samples=2)
        self.assertTrue(res['dead'])
        self.assertEqual(res['arms']['py4fal']['hit'], ALL)
        self.assertEqual(res['arms']['py4fal']['expected'], 4)
        D.write(f, res)
        self.assertEqual(json.loads((f / 'rerun-keys-py4fal.json').read_text()), ALL)

    def test_a_rerun_arm_that_never_started_expects_the_previous_hit(self):
        p = self.fold('fork-bank-room', {'py4fal-ref': [drec('q1', 0, arm='py4fal-ref')], 'py4fal': None}, exits={'py4fal-ref': 1})
        D.write(p, D.judge(p, ARMS, bank=self.bank, samples=2))
        f = self.fold('fork-bank-room-r2', {'py4fal-ref': [], 'py4fal': None}, exits={'py4fal-ref': 1},
                      keys={'py4fal-ref': sorted(set(ALL) - {'q1#0'})})
        res = D.judge(f, ARMS, bank=self.bank, samples=2, prev=p)
        self.assertEqual(res['arms']['py4fal']['hit'], ALL)   # still to run: the previous attempt's hit keys of this arm

    def test_an_arm_with_no_hit_answer_is_not_rerun_and_needs_no_exit_line(self):
        p = self.fold('fork-bank-room', {'py4fal-ref': [drec(*k.split('#')[:1], int(k[-1]), arm='py4fal-ref') for k in ALL],
                                         'py4fal': [drec('q1', 0)]}, exits={'py4fal': 1})
        D.write(p, D.judge(p, ARMS, bank=self.bank, samples=2))
        self.assertFalse((p / 'rerun-keys-py4fal-ref.json').exists())
        # -r2: the reference has nothing to rerun; the runner writes its empty record list and a log with no exit line
        f = self.fold('fork-bank-room-r2', {'py4fal-ref': [], 'py4fal': [drec(k[:2], int(k[-1]), start=5, end=6) for k in ALL[1:]]},
                      exits={'py4fal-ref': None}, keys={'py4fal': ALL[1:]})
        (f / 'py4fal-ref' / 'arm.json').unlink()
        res = D.judge(f, ARMS, bank=self.bank, samples=2, prev=p)
        self.assertFalse(res['dead'], res['why'])
        self.assertEqual(res['arms']['py4fal-ref']['expected'], 0)

    # ---- a: complete over the attempts ---------------------------------------------------------------------------------------
    def test_complete_over_attempts(self):
        p = self.fold('fork-bank-room', {'py4fal-ref': [drec('q1', 0, arm='py4fal-ref')], 'py4fal': None}, exits={'py4fal-ref': 1})
        D.write(p, D.judge(p, ARMS, bank=self.bank, samples=2))
        ok, why = D.complete([p], ARMS, bank=self.bank, samples=2)
        self.assertFalse(ok)
        f = self.fold('fork-bank-room-r2', {'py4fal-ref': [drec(k[:2], int(k[-1]), arm='py4fal-ref') for k in ALL[1:]],
                                            'py4fal': [drec(k[:2], int(k[-1])) for k in ALL]},
                      keys={'py4fal-ref': ALL[1:], 'py4fal': ALL})
        D.write(f, D.judge(f, ARMS, bank=self.bank, samples=2, prev=p))
        ok, why = D.complete([p, f], ARMS, bank=self.bank, samples=2)
        self.assertTrue(ok, why)
        # a banned arm short by one answer in the last attempt: not complete
        (f / 'py4fal' / 'records.json').write_text(json.dumps([drec(k[:2], int(k[-1])) for k in ALL[:3]]), encoding='utf-8')
        D.write(f, D.judge(f, ARMS, bank=self.bank, samples=2, prev=p))
        self.assertFalse(D.complete([p, f], ARMS, bank=self.bank, samples=2)[0])

    def test_an_arm_whose_last_run_exited_non_zero_is_not_complete(self):
        """The reference wrote every record and then exited 1 (no hit answer of it), the banned arm was hit: -r2 reruns the banned
        arm alone and the reference's last run still ended non-zero, so the stage is not complete (A5 does not say what follows)."""
        p = self.fold('fork-bank-room', {'py4fal-ref': [drec(k[:2], int(k[-1]), arm='py4fal-ref') for k in ALL],
                                         'py4fal': [drec('q1', 0)]}, exits={'py4fal-ref': 1, 'py4fal': 1})
        D.write(p, D.judge(p, ARMS, bank=self.bank, samples=2))
        self.assertFalse((p / 'rerun-keys-py4fal-ref.json').exists())
        f = self.fold('fork-bank-room-r2', {'py4fal-ref': [], 'py4fal': [drec(k[:2], int(k[-1]), start=5, end=6) for k in ALL[1:]]},
                      exits={'py4fal-ref': None}, keys={'py4fal': ALL[1:]})
        (f / 'py4fal-ref' / 'arm.json').unlink()
        D.write(f, D.judge(f, ARMS, bank=self.bank, samples=2, prev=p))
        ok, why = D.complete([p, f], ARMS, bank=self.bank, samples=2)
        self.assertFalse(ok)
        self.assertEqual(why, ['py4fal-ref: its last run (fork-bank-room) ended with tir4b exit 1'])

    def test_the_read_over_attempts_takes_an_arm_that_never_started(self):
        """read-ban --attempts (load_chain) on case b: the first attempt has no folder for the banned arm."""
        p = self.fold('fork-bank-room', {'py4fal-ref': [drec('q1', 0, arm='py4fal-ref')], 'py4fal': None}, exits={'py4fal-ref': 1})
        D.write(p, D.judge(p, ARMS, bank=self.bank, samples=2))
        f = self.fold('fork-bank-room-r2', {'py4fal-ref': [drec(k[:2], int(k[-1]), arm='py4fal-ref') for k in ALL[1:]],
                                            'py4fal': [drec(k[:2], int(k[-1])) for k in ALL]},
                      keys={'py4fal-ref': ALL[1:], 'py4fal': ALL})
        D.write(f, D.judge(f, ARMS, bank=self.bank, samples=2, prev=p))
        R = F.load_chain([p / 'py4fal', f / 'py4fal'])[0]
        self.assertEqual(sorted(R), ALL)

    def test_the_real_read_over_attempts_on_case_b(self):
        """read_ban(..., chains=...) itself (not the runner's fake) on case b: the banned arm never started in attempt 1."""
        from tools import test_py4d_fork as TF
        from tools.test_py4f_read_pair import BOX_REPLY, FALSE_REPLY, rec
        from tools.test_code_check import QUESTION, record
        f1, f2 = self.tmp / 'fork-bank-room', self.tmp / 'fork-bank-room-r2'
        ok = lambda rs: {F._key(x): dict(verdict='same' if x['right'] else 'different') for x in rs}   # noqa: E731
        r1 = [rec('a', 'py4fal-ref', False, FALSE_REPLY)]
        TF.ReadBan.write(self, f1 / 'py4fal-ref', r1, ok(r1))
        (f1 / 'dead.json').write_text(json.dumps(dict(dead=True, arms={'py4fal-ref': dict(sticky={}, hit=['b#0', 'c#0']),
                                                                        'py4fal': dict(sticky={}, hit=['a#0', 'b#0', 'c#0'])})))
        r2 = [rec('b', 'py4fal-ref', False, FALSE_REPLY), rec('c', 'py4fal-ref', True, BOX_REPLY)]
        b2 = [rec(i, 'py4fal', True, BOX_REPLY) for i in 'abc']
        TF.ReadBan.write(self, f2 / 'py4fal-ref', r2, ok(r2))
        TF.ReadBan.write(self, f2 / 'py4fal', b2, ok(b2))
        (f2 / 'dead.json').write_text(json.dumps(dict(dead=False, arms={'py4fal-ref': dict(sticky={}, hit=[]), 'py4fal': dict(sticky={}, hit=[])})))
        rows = [dict(id=i, question=QUESTION, box=record(), prefix_step_backs=[]) for i in 'abc']
        out = F.read_ban(f2 / 'py4fal-ref', f2 / 'py4fal', rows,
                         chains=dict(ref=[f1 / 'py4fal-ref', f2 / 'py4fal-ref'], ban=[f1 / 'py4fal', f2 / 'py4fal']))
        self.assertEqual(out['pairs'], 3)
        self.assertEqual(out['only_one_arm'], [])
        self.assertEqual(out['attempts']['ban']['attempts'][0]['records'], 0)

    # ---- d: the pin's death conditions -----------------------------------------------------------------------------------------
    def test_the_dead_strings_are_the_pins(self):
        rules = json.loads((ROOT / 'results' / 'modules-1205' / 'py4f-fresh-read-rules.json').read_text(encoding='utf-8'))
        a5 = next(x for x in rules['addenda'] if x['id'] == 'A5')
        item5 = a5['corrected_2']['rule']['5_retry_lines']
        self.assertIn('CLASSED DEAD', item5)
        got = {s for s, _ in D.DEAD_STRINGS}
        for s in ('context shift', 'truncated = 1', 'exceeds the available context size', 'failed to find free space in the KV cache',
                  'failed to find a memory slot'):
            self.assertIn(s, got)

    def test_a_retry_line_alone_with_nothing_else_in_flight_is_not_a_death(self):
        log = '\n'.join([log_line(1, 'I slot launch_slot_: id  1 | task 1 | processing task'), log_line(30, RETRY),
                         log_line(60, 'I slot      release: id  1 | task 1 | stop processing: n_tokens = 49, truncated = 0')]) + '\n'
        f = self.fold('fork-bank-room', {'py4fal-ref': [drec(k[:2], int(k[-1]), start=100, end=101, arm='py4fal-ref') for k in ALL],
                                         'py4fal': [drec(k[:2], int(k[-1]), start=100, end=101) for k in ALL]}, log=log)
        res = D.judge(f, ARMS, bank=self.bank, samples=2)
        self.assertFalse(res['dead'], res['why'])
        self.assertEqual(res['lines'][0]['cls'], 'kv retry')   # counted, with its clock
        self.assertEqual(res['lines'][0]['clock'], 30.0)

    # ---- e: answers in flight at a death, per arm ------------------------------------------------------------------------------
    def test_in_flight_at_a_death_per_arm(self):
        log = '\n'.join([log_line(1, 'I slot launch_slot_: id  1 | task 1 | processing task'),
                         log_line(1.1, 'I slot launch_slot_: id  2 | task 2 | processing task'), log_line(30, RETRY),
                         log_line(60, 'I slot      release: id  1 | task 1 | stop processing: n_tokens = 49, truncated = 0'),
                         log_line(61, 'I slot      release: id  2 | task 2 | stop processing: n_tokens = 49, truncated = 0')]) + '\n'
        f = self.fold('fork-bank-room', {'py4fal-ref': [drec(k[:2], int(k[-1]), start=0, end=0.5, arm='py4fal-ref') for k in ALL],
                                         'py4fal': [drec('q1', 0, start=1, end=60), drec('q1', 1, start=1, end=61)]},
                      log=log, exits={'py4fal': 1})
        res = D.judge(f, ARMS, bank=self.bank, samples=2)
        # two placed by their wall times; the two with no record kept apart (counted at every line, fail closed)
        self.assertEqual(res['arms']['py4fal']['in_flight_at_dead_lines'], [dict(placed=2, no_record=2)])
        self.assertEqual(res['arms']['py4fal']['in_flight_at_dead_max_placed'], 2)
        self.assertEqual(res['arms']['py4fal-ref']['in_flight_at_dead_lines'], [dict(placed=0, no_record=0)])
        self.assertEqual(res['arms']['py4fal']['in_flight_at_exit_at_most'], 2)   # min(live 4, 2 answers with no record)
        self.assertIsNone(res['arms']['py4fal-ref']['in_flight_at_exit_at_most'])   # it exited 0 with every record


# ---- the runner, hermetic ----------------------------------------------------------------------------------------------------
MACHINE = ['D:/Github/mip-research/build-cuda/mipmath.dll', 'D:/Github/mip-research/.env']   # existence only, as the runner checks
SMOKE = ("PY4E_AL = '--loop-close --answer-close --code-check --code-ban'\n"
         "PY4F_AL = '--loop-close --answer-close --code-check --code-ban-read'\n"
         "PY4F_AL_TA = '--loop-close --answer-close --code-check --code-ban-read --turn-anchor'\n")
FAKE_READER = 'import sys\nsys.exit(0)\n'   # the fake tree's tools.igc.answer_check: reads nothing, writes nothing
# the fake fork runner (FORK_PY): `run` writes arm.json and records for its keys as $W/scenario.json says for its arm (exit code, and
# how many of its answers it finishes before that exit), logs the call; `missing` prints 0; `read-ban` / `read-pair` exit as the
# scenario says
FAKE_FORK = r'''
import json, os, sys, time
from pathlib import Path
W = Path(os.environ['W'])
sc = json.loads((W / 'scenario.json').read_text())
cmd, a = sys.argv[1], sys.argv[2:]
def opt(n, d=None):
    return a[a.index(n) + 1] if n in a else d
if cmd == 'missing':
    print(0); sys.exit(0)
if cmd in ('read-ban', 'read-pair'):
    with open(W / 'calls.txt', 'a') as f: f.write(f"{cmd} {Path(opt('--out')).parent.name}\n")
    Path(opt('--out')).write_text('{}')
    sys.exit(sc.get(cmd, 0))
assert cmd == 'run'
rows = [json.loads(l) for l in Path(opt('--bank')).read_text().splitlines() if l.strip()]
s = int(opt('--samples'))
keys = json.loads(Path(opt('--keys')).read_text()) if opt('--keys') else [f"{r['id']}#{int(r['sample']) * s + k}" for r in rows for k in range(s)]
out = Path(opt('--out')); arm = opt('--arm')
if '--dry' in a:
    print('DRY', json.dumps(dict(arm=arm, answers=len(keys), live=int(opt('--live'))))); sys.exit(0)
out.mkdir(parents=True, exist_ok=True)
plan = dict(arm=arm, bank=opt('--bank'), samples=s, live=int(opt('--live')))
if opt('--keys'): plan['keys'] = sorted(keys)
(out / 'arm.json').write_text(json.dumps(plan))
with open(W / 'calls.txt', 'a') as f: f.write(f"run {out.parent.name}/{arm} {len(keys)} live {opt('--live')}\n")
with open(W / 'run-env.txt', 'a') as f:   # what the run was given: the machine overrides' test reads it
    f.write(json.dumps(dict(arm=arm, MIP_EXPR_DEVICE=os.environ.get('MIP_EXPR_DEVICE'), CUDA_VISIBLE_DEVICES=os.environ.get('CUDA_VISIBLE_DEVICES'),
                            server=opt('--server'), channel_port=opt('--channel-port'), model=opt('--model'), tree=opt('--tree'))) + '\n')
key = f"{out.parent.name}/{arm}"
beh = sc.get(key) or sc.get(arm) or {}
n = beh.get('finish', len(keys))
t = time.time()
recs = [dict(id=k.split('#')[0], sample=int(k.split('#')[1]), finish='stop', prompt_tokens=10, tokens=40, injected=0, fork_arm=arm,
             wall=dict(start=t, end=t)) for k in sorted(keys)[:n]]
(out / 'records.json').write_text(json.dumps(recs))
print(f'{len(recs)}/{len(keys)} done')
if beh.get('term'):   # a Slurm time limit (or scancel) reaches the runner's shell while this arm runs: SIGTERM to the runner's pid
    import subprocess
    subprocess.run(['sh', '-c', 'kill -TERM "$(cat "$0")"', str(W / 'runner.pid')])
    time.sleep(0.3)
if beh.get('hang'):   # an arm still decoding when the signal comes: its records so far are on disk, the rest never finish
    with open(W / 'hang.txt', 'w') as f: f.write(arm + '\n')
    time.sleep(beh['hang'])
sys.exit(beh.get('exit', 0))
'''
# A Slurm job's end, as slurmstepd does it (the lanta skill, read live: OverTimeLimit 0, KillWait 30). At the time limit every process
# of the job gets SIGTERM (proctrack/cgroup), or with --signal=B:TERM@s only the batch shell does (mode 'batch'); SIGKILL follows after
# KillWait, or at once when the batch shell exits (the batch step ends and its remaining processes are killed). This script sends the
# SIGTERM and prints the pids of the batch shell's tree as it was; the test (SlurmJobEnd.end_job) waits for the batch shell by its
# Popen handle and sends the SIGKILL. The wait is not `kill -0` here: the batch shell is the test's own child, and on Linux a child that
# has exited stays a zombie until its parent reaps it, so `kill -0` goes on succeeding (LANTA job 6810671: 'KILLWAIT reached' on both
# tests; on Git Bash an exited process's pid is gone at once, so the PC passed). $1 the batch shell's pid file, $2 'all' or 'batch'.
SLURM_TERM = r'''
B=$(cat "$1")
if ps -e -o pid=,ppid= > /dev/null 2>&1; then pp() { ps -e -o pid=,ppid=; }; else pp() { ps | awk 'NR > 1 {print $1, $2}'; }; fi
tree() { echo $1; for c in $(pp | awk -v p=$1 '$2 == p {print $1}'); do tree $c; done; }
P=$(tree $B)
if [ "$2" = all ]; then kill -TERM $P 2>/dev/null; else kill -TERM $B; fi
echo $P
'''
FAKE_LOCK = r'''
import os, sys
from pathlib import Path
W = Path(os.environ['W'])
with open(W / 'lock-calls.txt', 'a') as f: f.write(sys.argv[1] + '\n')
if sys.argv[1] == 'acquire' and (W / 'lock-mode').read_text().strip() == 'refuse':
    print('engine lock refused (fake)'); sys.exit(3)
sys.exit(0)
'''
FAKE_SERVER = '#!/bin/sh\necho "CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES MIP_CHANNEL=$MIP_CHANNEL $*" >> $W/server-args.txt\necho "I srv    load_model: initializing, n_slots = 5, n_ctx_slot = 262144, kv_unified = \'true\'"\n' \
              '[ "$(cat $W/server-mode)" = down ] && exit 1\nexec /usr/bin/sleep 600\n'
FAKE_CURL = '#!/bin/sh\n[ "$(cat $W/server-mode)" = up ] && echo ok\nexit 0\n'
FAKE_SLEEP = '#!/bin/sh\nexec /usr/bin/sleep 0.05\n'


def git(*a, cwd):
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=cwd, check=True, capture_output=True)


class Harness:
    NEEDS_MACHINE = True   # the PC's existence checks (MACHINE); False: a run with FK_EXPR_DEVICE=fraction and FK_READER=0 needs neither

    @classmethod
    def setUpClass(cls):
        missing = [m for m in MACHINE if not Path(m).exists()] if cls.NEEDS_MACHINE else []
        if missing:
            raise unittest.SkipTest(f'not on this machine: {missing}')
        cls.tmp = Path(tempfile.mkdtemp(prefix='py4ffail'))
        w = cls.tmp / 'w'
        w.mkdir()
        tree0 = cls.tmp / 'tree0'
        for p, text in (('scripts/colab/smoke_l4.py', SMOKE), ('tools/igc/answer_check.py', FAKE_READER),
                        ('tools/__init__.py', ''), ('tools/igc/__init__.py', '')):
            (tree0 / p).parent.mkdir(parents=True, exist_ok=True)
            (tree0 / p).write_text(text, encoding='utf-8')
        git('init', '-q', cwd=tree0)
        git('add', '.', cwd=tree0)
        git('commit', '-q', '-m', 'fake tree', cwd=tree0)
        cls.sha = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=tree0, capture_output=True, text=True).stdout.strip()
        tree0.rename(w / f'run-{cls.sha[:7]}')
        for f in ('gguf/qwen35-4b-nvfp4-axion.gguf', 'q4b-hf/tokenizer.json'):
            (w / f).parent.mkdir(parents=True, exist_ok=True)
            (w / f).write_text('x', encoding='utf-8')
        fake = cls.tmp / 'fake'
        (fake / 'bin').mkdir(parents=True)
        for name, text in (('curl', FAKE_CURL), ('sleep', FAKE_SLEEP)):
            (fake / 'bin' / name).write_text(text, encoding='utf-8', newline='\n')
        (fake / 'server.sh').write_text(FAKE_SERVER, encoding='utf-8', newline='\n')
        (fake / 'fork.py').write_text(FAKE_FORK, encoding='utf-8')
        for f in (fake / 'server.sh', fake / 'bin' / 'curl', fake / 'bin' / 'sleep'):
            f.chmod(0o755)   # Linux runs them only with the execute bit (Git Bash does not ask)
        # the runner repo: a shared clone of this one, the WORKING TREE's scripts/pc committed in it (so these tests exercise the
        # code under test, not HEAD's), the stamp of the fake tree, and the fake engine lock (not committed: the runner does not
        # check it)
        repo = cls.tmp / 'repo'
        subprocess.run(['git', 'clone', '-q', '--shared', '--no-checkout', str(ROOT), str(repo)], check=True, capture_output=True)
        git('checkout', 'HEAD', '--', 'scripts/pc', cwd=repo)
        for p in (ROOT / 'scripts' / 'pc').glob('*'):
            if p.is_file():
                shutil.copy(p, repo / 'scripts' / 'pc' / p.name)
        git('config', 'core.autocrlf', 'false', cwd=repo)
        git('add', 'scripts/pc', cwd=repo)
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'working tree'], cwd=repo,
                       capture_output=True)
        (repo / 'results' / 'modules-1201').mkdir(parents=True)
        (repo / 'results' / 'modules-1201' / f'q3-stamp-{cls.sha[:7]}.json').write_text(
            '{"modules": {"code-check-ban-read-antiloop": {"status": "pass"}, '
            '"code-check-ban-read-antiloop-turn-anchor": {"status": "pass"}}}', encoding='utf-8')
        (repo / 'scripts' / 'pc' / 'engine_lock.py').write_text(FAKE_LOCK, encoding='utf-8')
        cls.w, cls.repo, cls.fake = w, repo, fake

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        shutil.rmtree(self.w / 'modules-cpu', ignore_errors=True)
        shutil.rmtree(self.w / 'runs', ignore_errors=True)
        for f in ('calls.txt', 'run-env.txt', 'lock-calls.txt', 'server-args.txt'):
            (self.w / f).unlink(missing_ok=True)
        self.bank = self.w / 'banks' / 'bank-room.jsonl'
        self.bank.parent.mkdir(exist_ok=True)
        self.bank.write_text(''.join(json.dumps(r) + '\n' for r in BANK_ROWS), encoding='utf-8')
        self.P = self.w / 'modules-cpu' / 'py4f' / 'sx'

    def go(self, scenario=None, lock='ok', server='up', setn='sx', mode='--go', more=(), extra_env=None, banks=None):
        (self.w / 'scenario.json').write_text(json.dumps(scenario or {}), encoding='utf-8')
        (self.w / 'lock-mode').write_text(lock, encoding='utf-8')
        (self.w / 'server-mode').write_text(server, encoding='utf-8')
        env = {k: v for k, v in os.environ.items() if k not in ('DRY', 'GO')}
        env.update(W=self.w.as_posix(), REPO=self.repo.as_posix(), SRV=(self.fake / 'server.sh').as_posix(),
                   FORK_PY=(self.fake / 'fork.py').as_posix(), POLL='1',
                   PATH=(self.fake / 'bin').as_posix() + os.pathsep + env.get('PATH', ''))
        for k in [k for k in env if k.startswith('FK_')]:
            del env[k]
        env.update(extra_env or {})
        banks = [b.as_posix() for b in (banks or [self.bank])]
        # the runner's own pid in $W/runner.pid (exec keeps it), so a fake arm can send it SIGTERM as a Slurm time limit does
        cmd = [SH, '-c', 'echo $$ > "$0"; exec sh "$@"', (self.w / 'runner.pid').as_posix(), str(FORK), mode, self.sha, setn, *more, *banks]
        p = subprocess.run(cmd, capture_output=True, text=True,
                           env=env, timeout=300)
        return p.returncode, p.stdout + p.stderr

    def calls(self):
        f = self.w / 'calls.txt'
        return f.read_text(encoding='utf-8').splitlines() if f.exists() else []

    def fold(self, n=''):
        return self.P / f'fork-bank-room{n}'

    def lines(self, name):
        f = self.w / name
        return f.read_text(encoding='utf-8').splitlines() if f.exists() else []


@unittest.skipUnless(SH, 'no sh')
class Runner(Harness, unittest.TestCase):
    def test_the_pc_defaults_are_unchanged(self):
        """No FK_ override: the engine lock taken and released, GPU 1, the PC's ports, the CUDA MathBackend on, the reader run, DONE,
        and a setup line with nothing appended (scripts/lanta/ changed none of this)."""
        rc, out = self.go()
        self.assertEqual(rc, 0, out[-1500:])
        self.assertEqual(self.lines('lock-calls.txt'), ['acquire', 'release'])
        srv = self.lines('server-args.txt')
        self.assertEqual(len(srv), 1)
        self.assertTrue(srv[0].startswith('CUDA_VISIBLE_DEVICES=1 MIP_CHANNEL=127.0.0.1:8095 '), srv[0])
        self.assertIn('--port 8093 ', srv[0])
        for e in map(json.loads, self.lines('run-env.txt')):
            self.assertEqual((e['MIP_EXPR_DEVICE'], e['CUDA_VISIBLE_DEVICES'], e['server'], e['channel_port']),
                             ('cuda', '1', 'http://127.0.0.1:8093', '8095'))
            self.assertEqual(e['model'], (self.w / 'q4b-hf').as_posix())
            self.assertEqual(e['tree'], (self.w / f'run-{self.sha[:7]}').as_posix())
        self.assertTrue((self.fold() / 'DONE').exists())
        self.assertFalse((self.fold() / 'READER-PENDING').exists())
        setup = (self.fold() / 'setup').read_text(encoding='utf-8')
        self.assertTrue(setup.rstrip('\n').endswith('arms py4fal-ref py4fal'), setup)
        self.assertIn(' gpu 1 np 7 ', setup)

    def test_a_clean_stage_is_done(self):
        rc, out = self.go()
        self.assertEqual(rc, 0, out[-1500:])
        self.assertTrue((self.fold() / 'DONE').exists())
        self.assertEqual(self.calls(), ['run fork-bank-room/py4fal-ref 4 live 6', 'run fork-bank-room/py4fal 4 live 6',
                                        'read-ban fork-bank-room'])

    # a
    def test_a_failed_read_writes_no_done(self):
        rc, out = self.go({'read-ban': 1})
        self.assertNotEqual(rc, 0, out[-1500:])
        self.assertFalse((self.fold() / 'DONE').exists())

    def test_an_arm_that_exits_non_zero_with_every_record_is_never_done(self):
        """Every record written, then a non-zero exit (cmd_run writes cut/ and the report after its last save): dead with no hit
        answer. No -r2 is made and nothing is DONE; what follows is not in A5 (the master agent's call)."""
        rc, out = self.go({'py4fal': dict(exit=1)})
        self.assertEqual(rc, 4, out[-1500:])
        self.assertTrue((self.fold() / 'DEAD').exists())
        rc, out = self.go()
        self.assertEqual(rc, 4, out[-1500:])
        self.assertIn('nothing to rerun', out)
        self.assertFalse(self.fold('-r2').exists())
        self.assertFalse((self.fold() / 'DONE').exists())

    # b
    def test_the_reference_dies_and_the_banned_arm_runs_in_full(self):
        rc, out = self.go({'py4fal-ref': dict(exit=1, finish=1)})
        self.assertEqual(rc, 4, out[-1500:])
        self.assertTrue((self.fold() / 'DEAD').exists())
        self.assertEqual(json.loads((self.fold() / 'rerun-keys-py4fal.json').read_text()), ALL)
        rc, out = self.go()
        self.assertEqual(rc, 0, out[-1500:])
        r2 = self.fold('-r2')
        self.assertIn('run fork-bank-room-r2/py4fal 4 live 6', self.calls())   # all four answers of the banned arm
        self.assertIn('run fork-bank-room-r2/py4fal-ref 3 live 6', self.calls())   # the reference's three with no record
        self.assertTrue((r2 / 'DONE').exists())

    def test_an_arm_with_nothing_to_rerun_gets_no_written_exit_line(self):
        rc, out = self.go({'py4fal': dict(exit=1, finish=2)})
        self.assertEqual(rc, 4, out[-1500:])
        rc, out = self.go()
        self.assertEqual(rc, 0, out[-1500:])
        r2 = self.fold('-r2')
        self.assertNotIn('tir4b exit', (r2 / 'py4fal-ref.log').read_text(encoding='utf-8'))
        self.assertEqual(json.loads((r2 / 'py4fal-ref' / 'records.json').read_text()), [])
        self.assertNotIn('run fork-bank-room-r2/py4fal-ref', ' '.join(self.calls()))
        self.assertTrue((r2 / 'DONE').exists())

    # c
    def test_a_refused_lock_leaves_a_folder_that_is_reused(self):
        rc, out = self.go(lock='refuse')
        self.assertEqual(rc, 3, out[-1500:])
        self.assertFalse((self.fold() / 'DEAD').exists())
        self.assertFalse((self.fold() / 'dead.json').exists())
        rc, out = self.go()
        self.assertEqual(rc, 0, out[-1500:])
        self.assertTrue((self.fold() / 'DONE').exists())
        self.assertFalse(self.fold('-r2').exists())

    def test_a_server_that_did_not_start_leaves_a_folder_that_is_reused(self):
        rc, out = self.go(server='down')
        self.assertNotEqual(rc, 0, out[-1500:])
        self.assertFalse((self.fold() / 'DEAD').exists())
        self.assertFalse((self.fold() / 'dead.json').exists())
        rc, out = self.go()
        self.assertEqual(rc, 0, out[-1500:])
        self.assertTrue((self.fold() / 'DONE').exists())
        self.assertFalse(self.fold('-r2').exists())

    # A7: fresh-1211 runs at --live 4, never another value
    def test_fresh1211_runs_at_live_4(self):
        rc, out = self.go(setn='fresh-1211', mode='--dry')
        self.assertEqual(rc, 0, out[-1500:])
        self.assertIn('np 5', out)
        self.assertIn('live 4', out)
        rc, out = self.go(setn='fresh-1211', mode='--dry', more=('--live', '5'))
        self.assertEqual(rc, 1, out[-1500:])
        self.assertIn('A7', out)


@unittest.skipUnless(SH, 'no sh')
class Elsewhere(Harness, unittest.TestCase):
    """The overrides scripts/lanta/ sets (a Slurm job on LANTA's free partitions): no PC file is needed, so this runs on Linux too."""
    NEEDS_MACHINE = False

    def lanta_env(self, **more):
        out = self.w / 'runs' / 'stage'
        env = dict(FK_LOCK='0', FK_GPU='0', FK_GPU_NAME='A100-SXM4-40GB', FK_PORT='18093', FK_MIP_PORT='18095', FK_EXPR_DEVICE='fraction',
                   FK_READER='0', FK_OUT=out.as_posix(), FK_GGUF=(self.w / 'gguf' / 'qwen35-4b-nvfp4-axion.gguf').as_posix(),
                   FK_MODEL=(self.w / 'q4b-hf').as_posix(), FK_SETUP_EXTRA='env 4B NVFP4 · llama.cpp+MIP · LANTA A100; job 1')
        env.update(more)
        return env, out

    def test_the_lanta_overrides_take_effect(self):
        env, out = self.lanta_env()
        rc, log = self.go(extra_env=env)
        self.assertEqual(rc, 0, log[-1500:])
        self.assertEqual(self.lines('lock-calls.txt'), [])   # no engine lock: the Slurm job owns its card
        srv = self.lines('server-args.txt')
        self.assertTrue(srv[0].startswith('CUDA_VISIBLE_DEVICES=0 MIP_CHANNEL=127.0.0.1:18095 '), srv[0])
        self.assertIn('--port 18093 ', srv[0])
        envs = list(map(json.loads, self.lines('run-env.txt')))
        self.assertEqual([e['arm'] for e in envs], ARMS)
        for e in envs:
            self.assertEqual((e['MIP_EXPR_DEVICE'], e['CUDA_VISIBLE_DEVICES'], e['server'], e['channel_port']),
                             ('', '0', 'http://127.0.0.1:18093', '18095'))
        f = out / 'fork-bank-room'
        self.assertFalse(self.P.exists())   # the stage folder is FK_OUT's, nothing under $W/modules-cpu
        self.assertTrue((f / 'READER-PENDING').exists())   # read by rule, complete; DONE waits for the PC's reader
        self.assertFalse((f / 'DONE').exists())
        self.assertIn('no API reader here', log)
        self.assertIn('read-ban fork-bank-room', self.calls())
        self.assertTrue((f / 'setup').read_text(encoding='utf-8').rstrip('\n').endswith(
            'arms py4fal-ref py4fal; env 4B NVFP4 · llama.cpp+MIP · LANTA A100; job 1'))
        # submitted again: nothing generated again, judged and read by rule again, still READER-PENDING
        n = len(self.lines('run-env.txt'))
        rc, log = self.go(extra_env=env)
        self.assertEqual(rc, 0, log[-1500:])
        self.assertEqual(len(self.lines('run-env.txt')), n)
        self.assertIn('not generated again', log)
        self.assertTrue((f / 'READER-PENDING').exists())

    def test_another_tree_path(self):
        tree = self.w / f'run-{self.sha[:7]}'
        moved = self.w / 'frozen-tree'
        tree.rename(moved)
        try:
            env, out = self.lanta_env(FK_TREE=moved.as_posix())
            rc, log = self.go(extra_env=env)
            self.assertEqual(rc, 0, log[-1500:])
            self.assertTrue(all(json.loads(e)['tree'] == moved.as_posix() for e in self.lines('run-env.txt')))
        finally:
            moved.rename(tree)

    def test_the_turn_anchor_pair_reads_beside_a_reader_pending_base(self):
        env, out = self.lanta_env()
        self.assertEqual(self.go(extra_env=env)[0], 0)
        rc, log = self.go(extra_env=env, more=('--pair', 'py4fta'))
        self.assertEqual(rc, 0, log[-1500:])
        self.assertIn('read-pair fork-bank-room-ta', self.calls())
        self.assertTrue((out / 'fork-bank-room-ta' / 'READER-PENDING').exists())

    def test_the_reader_and_the_dll_are_still_asked_for_when_on(self):
        if all(Path(m).exists() for m in MACHINE):
            self.skipTest('the PC has both files')
        env, out = self.lanta_env(FK_READER='1', FK_EXPR_DEVICE='cuda')
        rc, log = self.go(extra_env=env)
        self.assertEqual(rc, 1, log[-1500:])
        self.assertIn('missing ', log)


@unittest.skipUnless(SH, 'no sh')
class SlurmStop(Harness, unittest.TestCase):
    """A Slurm time limit (TIMEOUT: SIGTERM to the job's processes, SIGKILL 30 s later; LANTA OverTimeLimit 0, KillWait 30, the lanta
    skill, read live) or a scancel, met by the runner's shell (py4f_fork.sh). The runner must not start another arm or bank after the
    signal, must judge the attempt at once (so the next --go goes straight to -r2 with the hit answers only) and must leave a TERM mark
    that py4f_dead.py records in dead.json (stopped_by), so the stop is told apart from an arm's own death."""
    NEEDS_MACHINE = False
    lanta_env = Elsewhere.lanta_env

    def test_a_stop_in_the_first_arm_starts_no_other_arm_and_judges(self):
        # the signal while the reference decodes (3 of its 4 answers recorded): the runner's trap stops the arm at once (it waits on
        # the arm in the background), so the banned arm never starts; the resubmit reruns the reference's one answer with no record
        # and the banned arm in full
        env, out = self.lanta_env()
        rc, log = self.go({'py4fal-ref': dict(term=True, finish=3)}, extra_env=env)
        f = out / 'fork-bank-room'
        self.assertEqual(rc, 4, log[-1500:])
        self.assertEqual(self.calls(), ['run fork-bank-room/py4fal-ref 4 live 6'])   # the banned arm never started
        self.assertTrue((f / 'TERM').exists())
        self.assertTrue((f / 'DEAD').exists())
        dead = json.loads((f / 'dead.json').read_text(encoding='utf-8'))
        self.assertEqual(dead['stopped_by']['signal'], 'TERM')
        self.assertEqual(json.loads((f / 'rerun-keys-py4fal.json').read_text()), ALL)   # expected whole: it never started
        self.assertEqual(len(json.loads((f / 'rerun-keys-py4fal-ref.json').read_text())), 1)
        self.assertIn('SIGTERM', log)
        rc, log = self.go(extra_env=env)   # the resubmit: straight to -r2, the banned arm in full, the reference's hit answer only
        self.assertEqual(rc, 0, log[-1500:])
        self.assertIn('run fork-bank-room-r2/py4fal 4 live 6', self.calls())
        self.assertIn('run fork-bank-room-r2/py4fal-ref 1 live 6', self.calls())
        self.assertTrue((out / 'fork-bank-room-r2' / 'READER-PENDING').exists())
        self.assertNotIn('stopped_by', json.loads((out / 'fork-bank-room-r2' / 'dead.json').read_text(encoding='utf-8')) or {})

    def test_a_stop_inside_an_arm_reruns_only_its_answers_with_no_record(self):
        env, out = self.lanta_env()
        rc, log = self.go({'py4fal': dict(term=True, finish=1, exit=143)}, extra_env=env)
        f = out / 'fork-bank-room'
        self.assertEqual(rc, 4, log[-1500:])
        self.assertTrue((f / 'DEAD').exists())
        self.assertTrue((f / 'TERM').exists())
        self.assertEqual(len(json.loads((f / 'rerun-keys-py4fal.json').read_text())), 3)
        rc, log = self.go(extra_env=env)
        self.assertEqual(rc, 0, log[-1500:])
        self.assertIn('run fork-bank-room-r2/py4fal 3 live 6', self.calls())
        self.assertTrue((out / 'fork-bank-room-r2' / 'READER-PENDING').exists())

    def test_a_stop_starts_no_further_bank(self):
        right = self.w / 'banks' / 'bank-right.jsonl'
        right.write_text(''.join(json.dumps(r) + '\n' for r in BANK_ROWS), encoding='utf-8')
        env, out = self.lanta_env()
        rc, log = self.go({'py4fal-ref': dict(term=True, finish=3)}, extra_env=env, banks=[self.bank, right])
        self.assertEqual(rc, 4, log[-1500:])
        self.assertFalse((out / 'fork-bank-right').exists())
        self.assertNotIn('bank-right', ' '.join(self.calls()))



@unittest.skipUnless(SH, 'no sh')
class SlurmJobEnd(Harness, unittest.TestCase):
    """The TIMEOUT rehearsal of 2026-12-16 (LANTA job 6810052, TIMEOUT 00:05:22, inside the room's banned arm): no TERM, DEAD or
    dead.json was written, and the batch shell's own line after the runner never printed. The batch shell (smoke-fork.sbatch) ran the
    runner in the foreground with no trap: SIGTERM ended it at once, which ends the batch step, and slurmstepd kills the rest before the
    runner's trap (itself waiting on a foreground arm) gets its turn. Here the job's end is played as slurmstepd plays it (SLURM_TERM, then the KILL from end_job) on a
    batch shell built like smoke-fork.sbatch (the runner through scripts/lanta/term-forward.sh), the arm still decoding: the attempt
    must be marked and judged (TERM, DEAD, dead.json, rerun keys) before the kill, whether every process got the signal (a time limit)
    or only the batch shell (--signal=B:TERM@s, the lead the fork jobs ask for)."""
    NEEDS_MACHINE = False
    lanta_env = Elsewhere.lanta_env

    def end_job(self, mode):
        env, out = self.lanta_env()
        (self.w / 'scenario.json').write_text(json.dumps({'py4fal': dict(finish=1, hang=60)}), encoding='utf-8')
        (self.w / 'lock-mode').write_text('ok', encoding='utf-8')
        (self.w / 'server-mode').write_text('up', encoding='utf-8')
        (self.w / 'hang.txt').unlink(missing_ok=True)
        e = {k: v for k, v in os.environ.items() if k not in ('DRY', 'GO') and not k.startswith('FK_')}
        e.update(W=self.w.as_posix(), REPO=self.repo.as_posix(), SRV=(self.fake / 'server.sh').as_posix(),
                 FORK_PY=(self.fake / 'fork.py').as_posix(), POLL='1', PATH=(self.fake / 'bin').as_posix() + os.pathsep + e.get('PATH', ''))
        e.update(env)
        fwd = (ROOT / 'scripts' / 'lanta' / 'term-forward.sh').as_posix()
        batch = self.w / 'batch.sh'
        batch.write_text('echo $$ > "$W/batch.pid"\n'
                         f'. "{fwd}"\n'
                         f'lanta_forward_term bash "{FORK.as_posix()}" --go {self.sha} sx {self.bank.as_posix()} > "$W/go.log" 2>&1\n'
                         'echo "batch: runner exit $?" > "$W/batch-after.txt"\n', encoding='utf-8', newline='\n')
        (self.w / 'end.sh').write_text(SLURM_TERM, encoding='utf-8', newline='\n')
        (self.w / 'batch-after.txt').unlink(missing_ok=True)
        job = subprocess.Popen([SH, batch.as_posix()], env=e, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            t0 = time.time()
            while not (self.w / 'hang.txt').exists():   # the banned arm is decoding
                self.assertLess(time.time() - t0, 120, 'the arm never started')
                time.sleep(0.2)
            time.sleep(0.5)
            t1 = time.time()
            term = subprocess.run([SH, (self.w / 'end.sh').as_posix(), (self.w / 'batch.pid').as_posix(), mode],
                                  capture_output=True, text=True, timeout=60)
            pids = term.stdout.split()
            while job.poll() is None and time.time() - t1 < KILLWAIT_TEST:   # poll() reaps: an ended batch shell is seen as ended
                time.sleep(0.1)
            ended = job.poll() is not None
            took = time.time() - t1
            subprocess.run([SH, '-c', 'kill -KILL "$@" 2>/dev/null; exit 0', 'kill', *pids], timeout=30)   # at once, as slurmstepd
            said = f'batch shell ended after {took:.1f} s' if ended else 'KILLWAIT reached'
            job.wait(timeout=30)
        finally:
            if job.poll() is None:
                job.kill()
        f = out / 'fork-bank-room'
        return f, said, took

    def check(self, f, said, took):
        self.assertTrue((f / 'TERM').exists(), said)
        self.assertTrue((f / 'DEAD').exists(), said)
        dead = json.loads((f / 'dead.json').read_text(encoding='utf-8'))
        self.assertEqual(dead['stopped_by']['signal'], 'TERM')
        self.assertEqual(len(json.loads((f / 'rerun-keys-py4fal.json').read_text())), 3)   # 1 of 4 answers had its record
        self.assertIn('batch shell ended', said)   # done inside KillWait, by itself
        self.assertLess(took, KILLWAIT_TEST)
        self.assertIn('runner exit 4', (self.w / 'batch-after.txt').read_text(encoding='utf-8'))

    def test_a_time_limit_signals_every_process_and_the_attempt_is_judged_before_the_kill(self):
        self.check(*self.end_job('all'))

    def test_the_lead_signal_to_the_batch_shell_alone_stops_the_arm_and_judges(self):
        self.check(*self.end_job('batch'))

    def test_the_lanta_jobs_run_the_runner_through_the_forwarder_and_ask_for_the_lead(self):
        sm = (ROOT / 'scripts' / 'lanta' / 'smoke-fork.sbatch').read_text(encoding='utf-8')
        self.assertRegex(sm, r'\nlanta_forward_term bash "\$REPO/scripts/pc/py4f_fork.sh" --go')
        for name in ('smoke-fork.sbatch', 'fork-fresh1211.sbatch', 'fork-fresh1211-final.sbatch', 'fork-fresh1217.sbatch',
                     'smoke-fork-timeout.sbatch'):
            text = (ROOT / 'scripts' / 'lanta' / name).read_text(encoding='utf-8')
            self.assertRegex(text, r'\n#SBATCH --signal=B:TERM@\d+\n', name)


if __name__ == '__main__':
    unittest.main()
