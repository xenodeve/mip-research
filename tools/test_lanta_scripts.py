"""scripts/lanta/: the LANTA wrappers of the PY4f fork smoke and the unit suite (AGENTS.md, "The cycle with LANTA", "LANTA").
Hermetic: no Slurm, no LANTA, no engine. Checked: every script parses (bash -n); the sbatch files ask only for a free partition, with
the project's account, a time bound, at most 16 CPUs per GPU and a log under MIP's runs/; nothing prints a bank; pass-check.sh passes a
synthetic clean smoke folder and fails each broken condition. No record, no bank, no gold is read: the folders are made here."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANTA = ROOT / 'scripts' / 'lanta'
BASH = shutil.which('bash')
FREE = {'gpu-limited', 'compute-limited', 'memory-limited'}   # billing 0 (the lanta skill; free-sbatch re-checks it live)


def directives(path):
    out = []
    for ln in path.read_text(encoding='utf-8').splitlines()[1:]:
        if ln.startswith('#SBATCH'):
            out.append(ln[len('#SBATCH'):].split())
        elif ln.strip() and not ln.startswith('#'):
            break   # Slurm reads directives only up to the first command
    got = {}
    for d in out:
        k, _, v = d[0].partition('=') if d[0].startswith('--') else (d[0], '', d[1] if len(d) > 1 else '')
        got[k] = v
    return got


@unittest.skipUnless(BASH, 'no bash')
class Scripts(unittest.TestCase):
    def test_every_script_parses_and_has_unix_line_ends(self):
        files = sorted(LANTA.glob('*.sh')) + sorted(LANTA.glob('*.sbatch'))
        self.assertGreaterEqual(len(files), 5)
        for f in files:
            self.assertNotIn(b'\r\n', f.read_bytes(), f.name)
            p = subprocess.run([BASH, '-n', f.as_posix()], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, f'{f.name}: {p.stderr}')

    def test_the_sbatch_files_ask_for_a_free_partition_only(self):
        for name, part in (('suite.sbatch', 'compute-limited'), ('smoke-fork.sbatch', 'gpu-limited')):
            d = directives(LANTA / name)
            self.assertEqual(d['-p'], part, name)
            self.assertIn(d['-p'], FREE)
            self.assertEqual(d['-A'], 'pc701123', name)
            self.assertRegex(d['-t'], r'^\d\d:\d\d:\d\d$', name)
            self.assertLessEqual(int(d['-c']), 16, name)
            self.assertTrue(d['-o'].startswith('/project/pc701123-mipdkv/mip/runs/'), name)
        smoke = directives(LANTA / 'smoke-fork.sbatch')
        self.assertEqual(smoke['--gpus'], '1')
        h, m, _ = map(int, smoke['-t'].split(':'))
        self.assertTrue(30 <= h * 60 + m <= 120, smoke['-t'])   # the PC's ~12 min with margin, well inside the 1-day wall

    def test_every_sbatch_file_asks_for_a_free_partition_within_its_wall(self):
        files = sorted(LANTA.glob('*.sbatch'))
        self.assertGreaterEqual(len(files), 8)
        for f in files:
            d = directives(f)
            self.assertIn(d['-p'], FREE, f.name)
            self.assertEqual(d['-A'], 'pc701123', f.name)
            self.assertRegex(d['-t'], r'^\d\d:\d\d:\d\d$', f.name)
            h, m, s = map(int, d['-t'].split(':'))
            self.assertLessEqual(h * 3600 + m * 60 + s, 24 * 3600, f.name)   # the free partitions' 1-day maximum
            self.assertLessEqual(int(d['-c']), 16, f.name)
            self.assertTrue(d['-o'].startswith('/project/pc701123-mipdkv/mip/runs/'), f.name)

    def test_the_wrappers_run_the_smoke_body_with_their_own_time_limit(self):
        to, fresh, par = (directives(LANTA / n) for n in ('smoke-fork-timeout.sbatch', 'fork-fresh1211.sbatch', 'parity.sbatch'))
        self.assertEqual(to['-t'], '00:09:00')   # with the 300 s lead (up to 60 s early): SIGTERM 180-240 s in, inside the room's banned arm (160-440 s)
        self.assertEqual(to['--signal'], 'B:TERM@300')
        self.assertEqual(fresh['--signal'], 'B:TERM@300')
        self.assertEqual(fresh['-t'], '24:00:00')   # gpu-limited's maximum; the estimate's high end with a runaway is 13.5 h
        self.assertEqual(par['-p'], 'gpu-limited')
        for n in ('smoke-fork-timeout.sbatch', 'fork-fresh1211.sbatch'):
            text = (LANTA / n).read_text(encoding='utf-8')
            self.assertIn('exec bash /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/smoke-fork.sbatch', text)
            self.assertIn('. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh', text)
        text = (LANTA / 'fork-fresh1211.sbatch').read_text(encoding='utf-8')
        for k in ('SMOKE_SET=fresh-1211', 'SMOKE_LIVE=4', 'EXPECT="bank-room=138 bank-right=40"', 'fresh-1211/bank-room.jsonl',
                  'fresh-1211/bank-right.jsonl'):
            self.assertIn(k, text)
        text = (LANTA / 'smoke-fork-timeout.sbatch').read_text(encoding='utf-8')
        self.assertIn('fresh-1211|fresh-1211-final|fresh-1217|smoke2b|smoke2b-to)', text)   # never a real stage's set, the first smoke's or the first rehearsal's

    def test_the_final_half_job_is_its_own(self):   # read rules addendum A10: the set fresh-1211-final, py4fal only, --live from A10b
        d = directives(LANTA / 'fork-fresh1211-final.sbatch')
        self.assertEqual((d['-p'], d['-t'], d['--signal'], d['-J']), ('gpu-limited', '24:00:00', 'B:TERM@300', 'mip-py4f-fresh1211-final'))
        text = (LANTA / 'fork-fresh1211-final.sbatch').read_text(encoding='utf-8')
        for k in ('SMOKE_SET=fresh-1211-final', 'SMOKE_RUN=$RUNS/py4f-fresh-1211-final', 'D=$W/modules-cpu/py4f/fresh-1211-final;',
                  'SMOKE_PAIR=py4fal', 'SMOKE_LIVE=$FRESH_LIVE', 'case ${FRESH_LIVE:-} in [1-4])',
                  'EXPECT="$EXPECT $b=$((2 * $(wc -l < "$D/$b.jsonl")))"',
                  'exec bash /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/smoke-fork.sbatch',
                  '. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh'):
            self.assertIn(k, text)
        code = '\n'.join(ln for ln in text.splitlines() if not ln.startswith('#'))
        for k in ('138', 'bank-right=40', 'SMOKE_LIVE=4', 'py4fta)', '/fresh-1211/', 'py4f-fresh-1211 ', 'SMOKE_RUN=$RUNS/py4f-fresh-1211\n'):
            self.assertNotIn(k, code)   # nothing of the arm half's job: its counts, its live, its pair, its folders

    def test_the_fresh_set_job_is_its_own(self):   # read rules addendum A11: the set fresh-1217, py4fal only, --live from A11b
        d = directives(LANTA / 'fork-fresh1217.sbatch')
        self.assertEqual((d['-p'], d['-t'], d['--signal'], d['-J']), ('gpu-limited', '24:00:00', 'B:TERM@300', 'mip-py4f-fresh1217'))
        text = (LANTA / 'fork-fresh1217.sbatch').read_text(encoding='utf-8')
        for k in ('SMOKE_SET=fresh-1217', 'SMOKE_RUN=$RUNS/py4f-fresh-1217', 'D=$W/modules-cpu/py4f/fresh-1217;',
                  'SMOKE_PAIR=py4fal', 'SMOKE_LIVE=$FRESH_LIVE', 'case ${FRESH_LIVE:-} in [1-4])',
                  'EXPECT="$EXPECT $b=$((2 * $(wc -l < "$D/$b.jsonl")))"',
                  'exec bash /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/smoke-fork.sbatch',
                  '. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh'):
            self.assertIn(k, text)
        code = '\n'.join(ln for ln in text.splitlines() if not ln.startswith('#'))
        for k in ('fresh-1211', 'fresh1211', '138', 'bank-right=40', 'SMOKE_LIVE=4', 'py4fta)', 'A10b'):
            self.assertNotIn(k, code)   # nothing of fresh-1211's jobs: their sets, folders, counts, live, pair or addendum

    def test_the_eleven_minute_rehearsal_runs_the_rehearsal_body(self):
        d = directives(LANTA / 'smoke-fork-timeout-t11.sbatch')
        self.assertEqual(d['-t'], '00:11:00')
        self.assertEqual(d['--signal'], 'B:TERM@300')
        self.assertEqual(d['-p'], 'gpu-limited')
        text = (LANTA / 'smoke-fork-timeout-t11.sbatch').read_text(encoding='utf-8')
        self.assertIn('exec bash /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/smoke-fork-timeout.sbatch', text)

    def test_the_fresh_job_takes_shard_banks(self):
        text = (LANTA / 'fork-fresh1211.sbatch').read_text(encoding='utf-8')
        self.assertIn('FRESH_BANKS', text)
        self.assertIn('bank-room-c[0-9][0-9]', text)
        self.assertIn('EXPECT="$EXPECT $b=$((2 * $(wc -l < "$D/$b.jsonl")))"', text)

    def test_shard_bank_cuts_in_line_order_byte_for_byte(self):
        import sys
        sys.path.insert(0, str(LANTA))
        import shard_bank
        w = Path(tempfile.mkdtemp())
        try:
            bank = w / 'bank-room.jsonl'
            bank.write_bytes(b''.join(json.dumps(dict(id=f'q{i}', sample=0)).encode() + b'\n' for i in range(7)))
            got = shard_bank.shard(bank, 3)
            self.assertEqual([s['lines'] for s in got['shards']], [3, 2, 2])
            self.assertEqual([s['name'] for s in got['shards']], ['bank-room-c00.jsonl', 'bank-room-c01.jsonl', 'bank-room-c02.jsonl'])
            self.assertEqual(b''.join((w / s['name']).read_bytes() for s in got['shards']), bank.read_bytes())
            with self.assertRaises(SystemExit):   # never overwritten
                shard_bank.shard(bank, 3)
            with self.assertRaises(SystemExit):
                shard_bank.shard(bank, 8)
            for s in got['shards']:   # the attempt and pair suffixes never match a shard's name
                n = s['name'][:-len('.jsonl')]
                self.assertNotRegex(n, r'-r[0-9]$')
                self.assertFalse(n.endswith('-ta'))
        finally:
            shutil.rmtree(w, ignore_errors=True)

    def test_the_jobs_source_the_layout_by_its_absolute_path(self):
        env = (LANTA / 'lanta-env.sh').read_text(encoding='utf-8')
        repo = re.search(r'^REPO=\$\{LANTA_REPO:-(.*?)\}', env, re.M).group(1)
        self.assertEqual(repo, '$MIP/src/mip-research')
        for name in ('suite.sbatch', 'smoke-fork.sbatch'):
            text = (LANTA / name).read_text(encoding='utf-8')
            self.assertIn('. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh', text)
            self.assertIn('umask 077', text)

    def test_no_script_prints_a_bank_or_a_record(self):
        for f in sorted(LANTA.glob('*.sh')) + sorted(LANTA.glob('*.sbatch')):
            for ln in f.read_text(encoding='utf-8').splitlines():
                code = ln.split('#', 1)[0] if not ln.lstrip().startswith('echo') else ln
                self.assertNotRegex(code, r'\b(cat|head|tail|less|more)\b[^|]*\$(b|B|BANK|BANKS)\b', f'{f.name}: {ln}')
                self.assertNotRegex(code, r'\b(cat|head|less|more)\b[^|]*(records\.json|rows\.jsonl|verdicts\.json|\.jsonl)', f'{f.name}: {ln}')

    def test_the_smoke_job_sets_every_override(self):
        text = (LANTA / 'smoke-fork.sbatch').read_text(encoding='utf-8')
        for k in ('FK_TREE', 'FK_OUT', 'FK_GPU', 'FK_PORT', 'FK_MIP_PORT', 'FK_GGUF', 'FK_MODEL', 'FK_LOCK=0', 'FK_READER=0',
                  'FK_EXPR_DEVICE=fraction', 'FK_SETUP_EXTRA'):
            self.assertIn(k, text)
        fork = (ROOT / 'scripts' / 'pc' / 'py4f_fork.sh').read_text(encoding='utf-8')
        for k in ('FK_TREE', 'FK_OUT', 'FK_GPU', 'FK_PORT', 'FK_MIP_PORT', 'FK_GGUF', 'FK_MODEL', 'FK_LOCK', 'FK_READER', 'FK_EXPR_DEVICE',
                  'FK_SETUP_EXTRA', 'FK_HEALTH_TRIES'):
            self.assertIn('${' + k + ':', fork, k)


@unittest.skipUnless(BASH, 'no bash')
class PassCheck(unittest.TestCase):
    def setUp(self):
        self.run_dir = Path(tempfile.mkdtemp(prefix='lantapc'))
        self.log = self.run_dir / 'fork-go.log'
        self.log.write_text('PY4f fork stage, --go smoke2b\nread-ban bank-room exit 0\nread-ban bank-right exit 0\n'
                            'PY4F FORK smoke2b --go END\n', encoding='utf-8')
        for name, n in (('bank-room', 10), ('bank-right', 4)):
            f = self.run_dir / f'fork-{name}'
            for arm in ('py4fal-ref', 'py4fal'):
                (f / arm).mkdir(parents=True)
                (f / arm / 'records.json').write_text(json.dumps([{}] * n), encoding='utf-8')
                (f / f'{arm}.log').write_text('1/1 done\ntir4b exit 0\n', encoding='utf-8')
            (f / 'READER-PENDING').write_text('x\n', encoding='utf-8')
            (f / 'complete.log').write_text('{"complete": true, "why": []}\n', encoding='utf-8')
            (f / 'llama.log').write_text('I srv load_model: ok\n', encoding='utf-8')
            (f / 'setup').write_text('server /x/llama-server 0123456789abcdef gpu 0 np 5\n', encoding='utf-8')
            read = dict(pairs=n, parting={'identical first reply': dict(answers=n, questions=1, ids=[])})
            (f / 'read-py4fal.json').write_text(json.dumps(read), encoding='utf-8')

    def tearDown(self):
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def check(self, pair='py4fal'):
        p = subprocess.run([BASH, (LANTA / 'pass-check.sh').as_posix(), self.run_dir.as_posix(), pair, self.log.as_posix()],
                           capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def test_a_clean_smoke_passes(self):
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertEqual(out.strip().splitlines()[-1], 'PASS')
        self.assertIn('n/a   fork-bank-room read-pair', out)
        self.assertIn('identical first reply 4/4', out)
        self.assertNotIn('FAIL', out)

    def test_each_broken_condition_fails(self):
        room, right = self.run_dir / 'fork-bank-room', self.run_dir / 'fork-bank-right'
        cases = [
            (lambda: (room / 'llama.log').write_text('W failed to find a memory slot for batch\n', encoding='utf-8'), 'KV error lines 1'),
            (lambda: (room / 'py4fal' / 'records.json').write_text('[{}]', encoding='utf-8'), 'records 1, expected 10'),
            (lambda: (right / 'py4fal-ref.log').write_text('tir4b exit 1\n', encoding='utf-8'), "no 'tir4b exit 0'"),
            (lambda: (room / 'READER-PENDING').unlink(), 'neither DONE nor READER-PENDING'),
            (lambda: self.log.write_text('read-ban bank-room exit 0\nPY4F FORK smoke2b --go END\n', encoding='utf-8'), 'fork-bank-right read-ban'),
            (lambda: (right / 'read-py4fal.json').write_text(json.dumps(dict(parting={'identical first reply': dict(answers=3)})),
                                                             encoding='utf-8'), 'identical first reply 3/4'),
            (lambda: (room / 'DEAD').write_text('a dead line\n', encoding='utf-8'), 'is DEAD'),
        ]
        for i, (breakit, want) in enumerate(cases):
            with self.subTest(i=i, want=want):
                self.tearDown()
                self.setUp()
                room, right = self.run_dir / 'fork-bank-room', self.run_dir / 'fork-bank-right'
                breakit()
                rc, out = self.check()
                self.assertEqual(rc, 1, out)
                self.assertIn(want, out)
                self.assertEqual(out.strip().splitlines()[-1], 'FAIL')

    def test_the_turn_anchor_pair_needs_its_read_pair_line(self):
        for name in ('bank-room', 'bank-right'):
            src, dst = self.run_dir / f'fork-{name}', self.run_dir / f'fork-{name}-ta'
            src.rename(dst)
            for a in ('py4fal-ref', 'py4fal'):
                (dst / a).rename(dst / a.replace('py4fal', 'py4fta'))
                (dst / f'{a}.log').rename(dst / f"{a.replace('py4fal', 'py4fta')}.log")
            (dst / 'read-py4fal.json').rename(dst / 'read-py4fta.json')
        rc, out = self.check('py4fta')
        self.assertEqual(rc, 1, out)
        self.assertIn("read-pair: no 'read-pair bank-room ... exit 0' line", out)
        with open(self.log, 'a', encoding='utf-8') as f:
            f.write('read-pair bank-room (py4fta against /r/fork-bank-room/py4fal) exit 0\n'
                    'read-pair bank-right (py4fta against /r/fork-bank-right/py4fal) exit 0\n')
        rc, out = self.check('py4fta')
        self.assertEqual(rc, 0, out)

    def make_chain(self):
        """The room bank stopped mid-arm by a time limit (TERM; py4f_dead.py: DEAD, 3 hit answers of the banned arm), then -r2: the
        reference not rerun (its log says so, no exit line), the banned arm's 3 answers rerun."""
        keys = [f'q{i}#{k}' for i in range(5) for k in (0, 1)]
        rec = lambda k: dict(id=k.split('#')[0], sample=int(k.split('#')[1]))   # noqa: E731
        room = self.run_dir / 'fork-bank-room'
        hit = keys[7:]
        (room / 'py4fal-ref' / 'records.json').write_text(json.dumps([rec(k) for k in keys]), encoding='utf-8')
        (room / 'py4fal' / 'records.json').write_text(json.dumps([rec(k) for k in keys[:7]]), encoding='utf-8')
        (room / 'py4fal.log').write_text('7/10 done\ntir4b exit 143\n', encoding='utf-8')
        (room / 'READER-PENDING').unlink()
        (room / 'DEAD').write_text('dead (py4f_dead.py, dead.json): py4fal: tir4b exit 143\n', encoding='utf-8')
        (room / 'TERM').write_text('2026-12-16T01:00:00\n', encoding='utf-8')
        (room / 'dead.json').write_text(json.dumps(dict(dead=True, arms={'py4fal-ref': dict(hit=[]), 'py4fal': dict(hit=hit)})),
                                        encoding='utf-8')
        r2 = self.run_dir / 'fork-bank-room-r2'
        for arm, recs in (('py4fal-ref', []), ('py4fal', [rec(k) for k in hit])):
            (r2 / arm).mkdir(parents=True)
            (r2 / arm / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
        (r2 / 'py4fal-ref.log').write_text(f'no hit answer in {room.as_posix()}: not rerun (0 answers to run)\n', encoding='utf-8')
        (r2 / 'py4fal.log').write_text('3/3 done\ntir4b exit 0\n', encoding='utf-8')
        for f in ('READER-PENDING', 'llama.log', 'setup'):
            shutil.copy(room / f if f != 'READER-PENDING' else self.run_dir / 'fork-bank-right' / f, r2 / f)
        (r2 / 'complete.log').write_text('{"complete": true, "why": []}\n', encoding='utf-8')
        (r2 / 'read-py4fal.json').write_text(json.dumps(dict(pairs=10)), encoding='utf-8')
        return room, r2

    def test_a_chain_after_a_time_limit_passes_over_its_attempts(self):
        room, r2 = self.make_chain()
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn('fork-bank-room-r2 py4fal-ref exit 0 (its last run: fork-bank-room)', out)
        self.assertIn('fork-bank-room-r2 py4fal records 10 over 2 attempts', out)
        self.assertIn('fork-bank-room stopped by SIGTERM', out)

    def test_a_chain_short_of_an_answer_fails(self):
        room, r2 = self.make_chain()
        (r2 / 'py4fal' / 'records.json').write_text('[]', encoding='utf-8')
        rc, out = self.check()
        self.assertEqual(rc, 1, out)
        self.assertIn('py4fal records 7 over 2 attempts, expected 10', out)

    def test_a_kv_error_in_an_earlier_attempt_fails(self):
        room, r2 = self.make_chain()
        (room / 'llama.log').write_text('W failed to find a memory slot for batch\n', encoding='utf-8')
        rc, out = self.check()
        self.assertEqual(rc, 1, out)
        self.assertIn('KV error lines 1', out)


# ---- finish-on-pc.sh: the PC's end of a LANTA fork stage ---------------------------------------------------------------------
FAKE_READER = ('import os, sys\nfrom pathlib import Path\n'
               "with open(Path(os.environ['FIN_W']) / 'calls.txt', 'a') as f: f.write('reader ' + Path(sys.argv[1]).parent.name + '/' + Path(sys.argv[1]).name + '\\n')\n")
FAKE_FORK = r"""
import json, os, sys
from pathlib import Path
W = Path(os.environ['FIN_W'])
cmd, a = sys.argv[1], sys.argv[2:]
with open(W / 'calls.txt', 'a') as f: f.write(cmd + ' ' + ' '.join(Path(x).name for x in a if '/' in x or '\\' in x) + '\n')
if cmd == 'missing':
    per = json.loads((W / 'missing.json').read_text()) if (W / 'missing.json').exists() else {}   # 'attempt/arm' -> count
    d = Path(a[0])
    print(per.get(f'{d.parent.name}/{d.name}', (W / 'missing').read_text().strip() if (W / 'missing').exists() else 0)); sys.exit(0)
out = a[a.index('--out') + 1]
Path(out).write_text('{}')
sys.exit(0)
"""
ROWS = [dict(id='q1', sample=0, suite='s', question='x', answer='y'), dict(id='q2', sample=0, suite='s', question='x', answer='y')]
KEYS = ['q1#0', 'q1#1', 'q2#0', 'q2#1']


@unittest.skipUnless(BASH, 'no bash')
class FinishOnPC(unittest.TestCase):
    def setUp(self):
        import hashlib
        self.w = Path(tempfile.mkdtemp(prefix='lantafin'))
        tree = self.w / 'tree'
        (tree / 'tools' / 'igc').mkdir(parents=True)
        for f, t in (('tools/__init__.py', ''), ('tools/igc/__init__.py', ''), ('tools/igc/answer_check.py', FAKE_READER)):
            (tree / f).write_text(t, encoding='utf-8')
        (self.w / 'fork.py').write_text(FAKE_FORK, encoding='utf-8')
        (self.w / 'env').write_text('', encoding='utf-8')
        self.banks = self.w / 'banks'
        self.banks.mkdir()
        bank = self.banks / 'bank-room.jsonl'
        bank.write_bytes(''.join(json.dumps(r) + '\n' for r in ROWS).encode())
        sha = hashlib.sha256(bank.read_bytes()).hexdigest()[:16]
        self.run_dir = self.w / 'run'
        f = self.run_dir / 'fork-bank-room'
        for arm in ('py4fal-ref', 'py4fal'):
            (f / arm / 'cut').mkdir(parents=True)
            recs = [dict(id=k[:2], sample=int(k[-1]), finish='stop', text='t</think>r') for k in KEYS]
            (f / arm / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
            (f / arm / 'cut' / 'records.json').write_text('[]', encoding='utf-8')
            (f / arm / 'arm.json').write_text(json.dumps(dict(bank='/project/x/bank-room.jsonl', samples=2)), encoding='utf-8')
            (f / f'{arm}.log').write_text('tir4b exit 0\n', encoding='utf-8')
        (f / 'dead.json').write_text(json.dumps(dict(dead=False, arms={a: dict(expected=4, exit=0, hit=[], sticky={})
                                                                      for a in ('py4fal-ref', 'py4fal')})), encoding='utf-8')
        (f / 'READER-PENDING').write_text('x\n', encoding='utf-8')
        (f / 'rows.jsonl').write_text('', encoding='utf-8')
        (self.run_dir / 'setup-lanta-py4fal-1.txt').write_text(
            f'banks: bank-room.jsonl 2 lines sha256 {sha}; bank-right.jsonl 2 lines sha256 0000000000000000; \n', encoding='utf-8')
        self.fold = f

    def tearDown(self):
        shutil.rmtree(self.w, ignore_errors=True)

    def finish(self):
        env = dict(__import__('os').environ, FIN_W=self.w.as_posix(), FORK_PY=(self.w / 'fork.py').as_posix(),
                   READER_ENV=(self.w / 'env').as_posix(), REPO=ROOT.as_posix())
        p = subprocess.run([BASH, (LANTA / 'finish-on-pc.sh').as_posix(), self.run_dir.as_posix(), 'py4fal', (self.w / 'tree').as_posix(),
                            self.banks.as_posix()], capture_output=True, text=True, env=env, timeout=120)
        calls = (self.w / 'calls.txt').read_text(encoding='utf-8').splitlines() if (self.w / 'calls.txt').exists() else []
        return p.returncode, p.stdout + p.stderr, calls

    def test_reader_read_ban_then_done_without_judging_again(self):
        rc, out, calls = self.finish()
        self.assertEqual(rc, 0, out)
        self.assertTrue((self.fold / 'DONE').exists())
        self.assertFalse((self.fold / 'READER-PENDING').exists())
        self.assertIn('reader fork-bank-room/py4fal-ref', calls)
        self.assertIn('reader fork-bank-room/py4fal', calls)
        self.assertNotIn('reader py4fal/cut', calls)   # an empty cut/ has nothing to read, as in the runner
        rb = [c for c in calls if c.startswith('read-ban')]
        self.assertEqual(len(rb), 1)
        self.assertIn('fork-bank-room', rb[0])   # --attempts: the one attempt
        self.assertFalse((self.fold / 'rerun-keys-py4fal.json').exists())
        self.assertEqual(json.loads((self.fold / 'dead.json').read_text())['dead'], False)   # LANTA's judgment kept
        self.assertIn('bank-room.jsonl 2 lines', out)

    def test_a_reply_with_no_verdict_is_not_done(self):
        (self.w / 'missing').write_text('1')
        rc, out, _ = self.finish()
        self.assertEqual(rc, 1, out)
        self.assertFalse((self.fold / 'DONE').exists())
        self.assertTrue((self.fold / 'READER-PENDING').exists())

    def test_a_chain_gets_the_reader_on_every_attempt(self):
        """A time limit made the first attempt DEAD on LANTA and -r2 ran its hit answers: no attempt has verdicts (FK_READER=0), so the
        reader runs on the arms of every attempt of the chain, and the no-verdict gate covers every attempt."""
        f, r2 = self.fold, self.run_dir / 'fork-bank-room-r2'
        (f / 'READER-PENDING').unlink()
        (f / 'DEAD').write_text('dead\n', encoding='utf-8')
        (f / 'dead.json').write_text(json.dumps(dict(dead=True, arms={'py4fal-ref': dict(expected=4, exit=0, hit=[], sticky={}),
                                                                      'py4fal': dict(expected=4, exit=143, hit=['q2#1'], sticky={})})),
                                     encoding='utf-8')
        for arm, recs in (('py4fal-ref', []), ('py4fal', [dict(id='q2', sample=1, finish='stop', text='t</think>r')])):
            (r2 / arm).mkdir(parents=True)
            (r2 / arm / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
        (r2 / 'py4fal.log').write_text('tir4b exit 0\n', encoding='utf-8')
        (r2 / 'dead.json').write_text(json.dumps(dict(dead=False, arms={'py4fal-ref': dict(expected=0, exit=None, hit=[], sticky={}),
                                                                       'py4fal': dict(expected=1, exit=0, hit=[], sticky={})})),
                                      encoding='utf-8')
        (r2 / 'READER-PENDING').write_text('x\n', encoding='utf-8')
        (r2 / 'rows.jsonl').write_text('', encoding='utf-8')
        rc, out, calls = self.finish()
        self.assertIn('reader fork-bank-room/py4fal-ref', calls)   # the first attempt's records get their verdicts too
        self.assertIn('reader fork-bank-room/py4fal', calls)
        self.assertIn('reader fork-bank-room-r2/py4fal', calls)
        self.assertNotIn('reader fork-bank-room-r2/py4fal-ref', calls)   # an empty record list: nothing to read
        rb = [c for c in calls if c.startswith('read-ban')]
        self.assertEqual(len(rb), 1)
        self.assertIn('fork-bank-room fork-bank-room-r2', rb[0])

    def test_a_reply_with_no_verdict_in_an_earlier_attempt_is_not_done(self):
        """The gate reads every attempt: replies with no verdict in the first attempt's banned arm only block DONE."""
        f, r2 = self.fold, self.run_dir / 'fork-bank-room-r2'
        (f / 'READER-PENDING').unlink()
        (f / 'DEAD').write_text('dead\n', encoding='utf-8')
        for arm in ('py4fal-ref', 'py4fal'):
            (r2 / arm).mkdir(parents=True)
            (r2 / arm / 'records.json').write_text('[]', encoding='utf-8')
        (r2 / 'READER-PENDING').write_text('x\n', encoding='utf-8')
        (r2 / 'rows.jsonl').write_text('', encoding='utf-8')
        (r2 / 'dead.json').write_text(json.dumps(dict(dead=False, arms={'py4fal-ref': dict(expected=0, exit=None, hit=[], sticky={}),
                                                                       'py4fal': dict(expected=0, exit=None, hit=[], sticky={})})),
                                      encoding='utf-8')
        (self.w / 'missing.json').write_text(json.dumps({'fork-bank-room/py4fal': 1}))
        rc, out, _ = self.finish()
        self.assertIn('fork-bank-room/py4fal has 1 replies with no verdict', out)
        self.assertEqual(rc, 1, out)
        self.assertFalse((r2 / 'DONE').exists())

    def test_another_bank_is_refused_before_anything_runs(self):
        with open(self.banks / 'bank-room.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(dict(id='q3', sample=0)) + '\n')
        rc, out, calls = self.finish()
        self.assertEqual(rc, 1, out)
        self.assertIn('not the bank that ran', out)
        self.assertEqual(calls, [])
        self.assertFalse((self.fold / 'DONE').exists())


    # ---- after the cap: a chain whose -r3 is dead too (py4f_fork.sh's -r4 branch: read, return 4, never DONE) -----------------------
    def capped(self):
        """fork-bank-room, -r2, -r3 all DEAD (a slow answer in flight at every wall, A7 cap_2026_12_15): no READER-PENDING anywhere, as
        the runner's -r4 branch leaves it on LANTA."""
        f = self.fold
        (f / 'READER-PENDING').unlink()
        dj = json.dumps(dict(dead=True, arms={'py4fal-ref': dict(expected=4, exit=0, hit=[], sticky={}, started=True, begun_no_record=[]),
                                               'py4fal': dict(expected=4, exit=143, hit=['q2#1'], sticky={}, started=True,
                                                              begun_no_record=['q2#1'])}))
        (f / 'DEAD').write_text('dead\n', encoding='utf-8')
        (f / 'dead.json').write_text(dj, encoding='utf-8')
        for n in ('r2', 'r3'):
            r = self.run_dir / f'fork-bank-room-{n}'
            for arm in ('py4fal-ref', 'py4fal'):
                (r / arm).mkdir(parents=True)
                (r / arm / 'records.json').write_text('[]', encoding='utf-8')
            (r / 'py4fal.log').write_text('tir4b exit 143\n', encoding='utf-8')
            (r / 'dead.json').write_text(dj, encoding='utf-8')
            (r / 'DEAD').write_text('dead\n', encoding='utf-8')
        (f / 'rows.jsonl').unlink()   # a DEAD attempt holds no rows.jsonl (the runner writes it after a judgment that lived; to2's folders)
        return self.run_dir / 'fork-bank-room-r3'

    def test_a_chain_dead_at_r3_is_read_over_three_attempts_and_never_done(self):
        r3 = self.capped()
        rc, out, calls = self.finish()
        self.assertEqual(rc, 0, out)
        self.assertIn('reader fork-bank-room/py4fal', calls)   # the first attempt's records get their verdicts
        rb = [c for c in calls if c.startswith('read-ban')]
        self.assertEqual(len(rb), 1)
        self.assertIn('fork-bank-room fork-bank-room-r2 fork-bank-room-r3', rb[0])
        self.assertTrue((r3 / 'READ-CAPPED').exists())
        self.assertFalse((r3 / 'DONE').exists())
        rows = [json.loads(x) for x in (r3 / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]   # the reader's rows, built here
        self.assertEqual([r['id'] for r in rows], ['q1', 'q2'])
        self.assertIn('READ-CAPPED', out)
        self.assertFalse((r3 / 'complete.log').exists())   # not complete by construction: --complete is not run

    def test_a_capped_chain_with_a_reply_lacking_a_verdict_is_not_read_capped(self):
        r3 = self.capped()
        (self.w / 'missing').write_text('1')
        rc, out, _ = self.finish()
        self.assertEqual(rc, 1, out)
        self.assertFalse((r3 / 'READ-CAPPED').exists())

    # ---- shards: a bank cut in line order, one fork folder and chain per shard, then one read over the shards ----------------------
    def shards(self, cut_lines=(1, 1)):
        import hashlib
        shutil.rmtree(self.fold)
        lines = (self.banks / 'bank-room.jsonl').read_bytes().splitlines(keepends=True)
        setup, i = '', 0
        for n, k in enumerate(cut_lines):
            b = self.banks / f'bank-room-c{n:02d}.jsonl'
            b.write_bytes(b''.join(lines[i:i + k]))
            setup += f'{b.name} {k} lines sha256 {hashlib.sha256(b.read_bytes()).hexdigest()[:16]}; '
            f = self.run_dir / f'fork-bank-room-c{n:02d}'
            keys = [x for x in KEYS if x[:2] in {json.loads(ln)['id'] for ln in lines[i:i + k]}]
            for arm in ('py4fal-ref', 'py4fal'):
                (f / arm / 'cut').mkdir(parents=True)
                (f / arm / 'records.json').write_text(json.dumps([dict(id=x[:2], sample=int(x[-1]), finish='stop', text='t</think>r')
                                                                  for x in keys]), encoding='utf-8')
                (f / arm / 'cut' / 'records.json').write_text('[]', encoding='utf-8')
                (f / f'{arm}.log').write_text('tir4b exit 0\n', encoding='utf-8')
            (f / 'dead.json').write_text(json.dumps(dict(dead=False, arms={})), encoding='utf-8')
            (f / 'READER-PENDING').write_text('x\n', encoding='utf-8')
            (f / 'rows.jsonl').write_text('', encoding='utf-8')
            i += k
        (self.run_dir / 'setup-lanta-py4fal-2.txt').write_text(f'banks: {setup}\n', encoding='utf-8')

    def test_the_shards_are_finished_each_then_read_as_one_bank(self):
        self.shards()
        rc, out, calls = self.finish()
        self.assertEqual(rc, 0, out)
        for n in ('c00', 'c01'):
            self.assertTrue((self.run_dir / f'fork-bank-room-{n}' / 'DONE').exists())
        rb = [c for c in calls if c.startswith('read-ban')]
        self.assertEqual(len(rb), 3, rb)   # each shard, then the whole bank over the shards
        self.assertIn('fork-bank-room-c00 fork-bank-room-c01', rb[-1])
        self.assertIn('bank-room.jsonl', rb[-1])
        self.assertTrue((self.run_dir / 'read-bank-room-py4fal-shards.json').exists())
        self.assertIn('read-ban bank-room over 2 shards exit 0', out)

    def test_shards_that_are_not_the_whole_bank_are_not_read_as_one(self):
        self.shards()
        with open(self.banks / 'bank-room.jsonl', 'a', encoding='utf-8') as f:   # the whole bank has a line no shard holds
            f.write(json.dumps(dict(id='q3', sample=0)) + '\n')
        rc, out, calls = self.finish()
        self.assertEqual(rc, 1, out)
        self.assertIn('the shards are not the bank', out)
        self.assertEqual(len([c for c in calls if c.startswith('read-ban')]), 2)
        self.assertFalse((self.run_dir / 'read-bank-room-py4fal-shards.json').exists())

    def test_a_shard_not_finished_holds_the_whole_read(self):
        self.shards()
        (self.w / 'missing.json').write_text(json.dumps({'fork-bank-room-c01/py4fal': 1}))
        rc, out, calls = self.finish()
        self.assertEqual(rc, 1, out)
        self.assertEqual(len([c for c in calls if c.startswith('read-ban')]), 2)
        self.assertIn('bank-room: shard fork-bank-room-c01 is not finished', out)

if __name__ == '__main__':
    unittest.main()
