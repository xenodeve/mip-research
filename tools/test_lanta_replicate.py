"""The LANTA replication of PC-layer results (AGENTS.md, "The cycle with LANTA": PC results are replicated on LANTA to confirm the trend;
results/lanta/replication-2026-12-16/README.md). Hermetic: no Slurm, no LANTA, no engine, no API reader. Checked:
- each arm spec (scripts/lanta/replicate/specs/*.env) holds the flags the frozen tree's smoke_l4.py gives (read with `git show`, not run),
  and, where the PC's run folders are on this machine, the exact strings of their setup files and the rows' line count and sha256;
- scripts/lanta/replicate-pair.sh --dry passes a complete synthetic layout and refuses each broken condition, writing nothing;
  --go refuses an arm folder that started and did not finish, and with every arm finished starts no server and runs the check;
  with REP_RESUME=1 (RP_RESUME) an arm a TERM stopped goes on with the tree's --resume (a stand-in tir4b and server), its finished answers
  and signal lines kept, the earlier attempt archived, a finished arm left byte for byte; a LIVELOCK stop, a crash or a tree with no
  --resume still refused, the folder unchanged;
- scripts/lanta/replicate_check.py (the job's and the smoke's check) passes clean synthetic arm folders and fails each broken condition;
- scripts/lanta/replicate_read.py reads the pairs in the window, by rule and by the reader's corrected score, with the criterion's words;
- scripts/lanta/finish-pair-on-pc.sh refuses rows that are not the rows that ran, runs the (fake) reader per arm and writes DONE.
No record, row or gold of a real run is read: every folder is made here."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANTA = ROOT / 'scripts' / 'lanta'
SPECS = LANTA / 'replicate' / 'specs'
BASH = shutil.which('bash')
GIT = shutil.which('git')
PCW = Path('C:/Users/xenod/mip-work')   # the PC's work folder: the checks against it skip where it is absent
PCDIR = {'a4-tlmiss': 'tlmiss', 'a29-tlfresh': 'tlfresh', 'a9-tlfright': 'tlfresh-r8'}
# a spec arm -> (the PC run folder under bed4, the arm name in its `setup`) where it is not fp-<PCDIR>-<arm> and <arm>
PCARM = {'a10-se3chk': {'antiloop_ref': ('fp-se3chk-own-ref', 'antiloop'), 'antiloop_oracle': ('fp-se3chk-own-oracle', 'antiloop')}}
PCSERVER = {'a10-se3chk': 'gpu 0 (RTX 4070 SUPER)'}   # the others ran on GPU 1 (RTX 5060 Ti)

sys.path.insert(0, str(LANTA))
import replicate_check as RC   # noqa: E402
import replicate_read as RR    # noqa: E402


def spec(path):
    """KEY=value lines of a spec, the shell's single quotes taken off (no expansion is used in a spec)."""
    out = {}
    for ln in Path(path).read_text(encoding='utf-8').splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", ln)
        if m:
            v = m.group(2)
            out[m.group(1)] = v[1:-1] if len(v) >= 2 and v[0] == v[-1] == "'" else v
    return out


def smoke_sets(text, exact=False):
    """smoke_l4's PILOT_RECORD_ONLY and ANTILOOP_ACTS literals, read as text (the file is never run here); --exact-score taken off
    (NOEXACT=1, as pc_firstpass.sh's sed) unless the spec keeps it (REP_EXACT_SCORE=1, A10)."""
    got = {k: re.search(rf"^{k} = '([^']*)'$", text, re.M).group(1) for k in ('PILOT_RECORD_ONLY', 'ANTILOOP_ACTS')}
    control = got['PILOT_RECORD_ONLY'] if exact else re.sub(r' *--exact-score', '', got['PILOT_RECORD_ONLY'])
    return dict(control=control, antiloop=f"{control} {got['ANTILOOP_ACTS']}")


class Specs(unittest.TestCase):
    def specs(self):
        files = sorted(SPECS.glob('*.env'))
        self.assertGreaterEqual(len(files), 2)
        return [(f, spec(f)) for f in files]

    def test_every_spec_is_complete(self):
        need = ('REP_ID', 'REP_TREE', 'REP_ROWS', 'REP_ROWS_LINES', 'REP_ROWS_SHA16', 'REP_SAMPLES', 'REP_SEED', 'REP_LIVE', 'REP_CTX',
                'REP_SIGNALS', 'REP_TOKPROB_K', 'REP_ARMS')
        pair = ('REP_REF', 'REP_WINDOW', 'REP_PC_RECORD', 'REP_PC_RULE', 'REP_PC_READER')   # a paired replication only, not an A/A
        for f, s in self.specs():
            for k in need + (() if s.get('REP_AA') == '1' else pair):
                self.assertIn(k, s, f'{f.name}: {k}')
            self.assertRegex(s['REP_TREE'], r'^[0-9a-f]{40}$', f.name)
            self.assertEqual(s['REP_ID'], f.stem)
            for arm in s['REP_ARMS'].split():
                self.assertIn(f'REP_FLAGS_{arm}', s, f.name)
            if s.get('REP_AA') != '1':
                self.assertIn(s['REP_REF'], s['REP_ARMS'].split())
                self.assertTrue((ROOT / s['REP_PC_RECORD']).exists(), s['REP_PC_RECORD'])
                self.assertRegex(s['REP_WINDOW'], r'^\d+-\d+$')
            self.assertNotIn(b'\r', f.read_bytes(), f.name)   # sourced by bash, on LANTA and on the PC

    @unittest.skipUnless(GIT, 'no git')
    def test_the_flags_are_the_trees_own(self):
        for f, s in self.specs():
            p = subprocess.run([GIT, '-C', str(ROOT), 'show', f"{s['REP_TREE']}:scripts/colab/smoke_l4.py"], capture_output=True)
            if p.returncode:
                self.skipTest(f"{s['REP_TREE'][:7]} not in this clone")
            want = smoke_sets(p.stdout.decode('utf-8'), exact=s.get('REP_EXACT_SCORE') == '1')
            for arm in s['REP_ARMS'].split():
                self.assertEqual(s[f'REP_FLAGS_{arm}'], want[arm.split('_', 1)[0]], f'{f.name} {arm}')   # control_a: a copy of control

    def test_the_aa_specs_are_a4s_control_twice(self):
        """The engine-repeat A/A (results/lanta/replication-2026-12-16/README.md, "Engine repeat"): A4's rows, tree, seed and control
        flags, two copies; only -np, the live count and the fresh-server switch differ between the three specs."""
        a4 = spec(SPECS / 'a4-tlmiss.env')
        want = {'a4-aa-batch': ('12', '13', '0'), 'a4-aa-fresh': ('12', '13', '1'), 'a4-aa-serial': ('1', '1', '1')}
        for sid, (live, np_, fresh) in want.items():
            s = spec(SPECS / f'{sid}.env')
            self.assertEqual(s['REP_AA'], '1', sid)
            for k in ('REP_TREE', 'REP_ROWS', 'REP_ROWS_LINES', 'REP_ROWS_SHA16', 'REP_COMPANIONS', 'REP_SAMPLES', 'REP_SEED', 'REP_CTX',
                      'REP_SIGNALS', 'REP_TOKPROB_K', 'REP_STALL'):
                self.assertEqual(s[k], a4[k], f'{sid} {k}')
            self.assertEqual(s['REP_ARMS'], 'control_a control_b', sid)
            for arm in ('control_a', 'control_b'):
                self.assertEqual(s[f'REP_FLAGS_{arm}'], a4['REP_FLAGS_control'], f'{sid} {arm}')
            self.assertEqual((s['REP_LIVE'], s['REP_NP'], s.get('REP_FRESH_SERVER', '0')), (live, np_, fresh), sid)
        self.assertEqual(int(a4['REP_LIVE']) + 1, 13)   # the batch specs' -np is A4's own (np = live + 1)

    def test_the_pc_record_says_what_the_spec_compares_with(self):
        for f, s in self.specs():
            if s.get('REP_AA') == '1':
                continue   # an A/A has no PC read
            rec = json.loads((ROOT / s['REP_PC_RECORD']).read_text(encoding='utf-8'))
            if s['REP_ID'] == 'a4-tlmiss':
                b = rec['pass_rule_samples_2_7']
                self.assertEqual(s['REP_PC_RULE'], f"{b['rule']['antiloop_only']} {b['rule']['control_only']}")
                self.assertEqual(s['REP_PC_READER'], f"{b['reader']['antiloop_only']} {b['reader']['control_only']}")
                self.assertEqual(s['REP_WINDOW'], '2-7')
                self.assertEqual(rec['control']['answers'], int(s['REP_ROWS_LINES']) * int(s['REP_SAMPLES']))
            if s['REP_ID'] == 'a29-tlfresh':
                self.assertEqual(s['REP_PC_RULE'], f"{rec['pairs_rule']['antiloop_only']} {rec['pairs_rule']['control_only']}")
                self.assertEqual(s['REP_PC_READER'], f"{rec['pairs_corrected']['antiloop_only']} {rec['pairs_corrected']['control_only']}")
                self.assertEqual(rec['control']['answers'], int(s['REP_ROWS_LINES']) * int(s['REP_SAMPLES']))
            if s['REP_ID'] == 'a9-tlfright':   # stage 3 of the same record; its pairs are written as text ("arm-only 3 vs control-only 0 ...")
                st = rec['stage3']
                for key, scorer in (('REP_PC_RULE', 'rule'), ('REP_PC_READER', 'reader')):
                    m = re.match(r'arm-only (\d+) vs control-only (\d+)', st['pairs_s2_7'][scorer])
                    self.assertEqual(s[key], f'{m.group(1)} {m.group(2)}', key)
                self.assertEqual(s['REP_WINDOW'], '2-7')
                self.assertEqual(st['control']['answers'], int(s['REP_ROWS_LINES']) * int(s['REP_SAMPLES']))
                self.assertIn(Path(s['REP_ROWS']).name, st['rows'])
            if s['REP_ID'] == 'a10-se3chk':
                pr = rec['tiers']['own']['pairs']
                self.assertEqual(s['REP_PC_RULE'], f"{pr['rule']['arm_only']} {pr['rule']['ref_only']}")
                self.assertEqual(s['REP_PC_READER'], f"{pr['reader']['arm_only']} {pr['reader']['ref_only']}")
                self.assertEqual(s['REP_WINDOW'], '0-1')
                self.assertEqual(rec['tiers']['own']['arm_answers'], int(s['REP_ROWS_LINES']) * int(s['REP_SAMPLES']))
                self.assertTrue(rec['rows'].startswith(f"{s['REP_ROWS']}, {s['REP_ROWS_LINES']} q"), rec['rows'][:40])
                self.assertIn(f"sha256 prefix {s['REP_ROWS_SHA16']}", rec['rows'])
                name, sha = s['REP_DATA'].split('=')
                self.assertIn(f'facts {Path(name).name} sha256 prefix {sha}', rec['rows'])

    def test_the_specs_match_the_pc_runs_where_they_are_here(self):
        for f, s in self.specs():
            d = PCW / 'bed4'
            if not d.exists():
                self.skipTest('no PC work folder here')
            if s['REP_ID'] not in PCDIR and s['REP_ID'] not in PCARM:   # an A/A spec has no PC run of its own (its sources: a4-tlmiss)
                continue
            for arm in s['REP_ARMS'].split():
                folder, name = PCARM.get(s['REP_ID'], {}).get(arm) or (f"fp-{PCDIR[s['REP_ID']]}-{arm}", arm)
                setup = (d / folder / 'setup').read_text(encoding='utf-8')
                extra = s.get(f'REP_EXTRA_{arm}', '').replace('{W}', PCW.as_posix())   # {W} is the work folder: the PC's own path there
                self.assertIn(f"arm {name}: {s[f'REP_FLAGS_{arm}']}; extra: {extra};", setup)
                self.assertIn(f"samples {s['REP_SAMPLES']};", setup)
                self.assertIn(f"np {int(s['REP_LIVE']) + 1} -c {s['REP_CTX']} ", setup)
                self.assertIn(f"signals {s['REP_SIGNALS']} k {s['REP_TOKPROB_K']}", setup)
                self.assertRegex(setup, rf"; rows \S*/{re.escape(s['REP_ROWS'])}; ")   # C:/Users/... or /c/Users/...: the PC's work folder
                self.assertIn('llama.cpp 598a4d9f2', setup)
                self.assertIn(PCSERVER.get(s['REP_ID'], 'gpu 1 (RTX 5060 Ti)'), setup)
                self.assertEqual((d / folder / 'commit').read_text().strip(), s['REP_TREE'])
            for c in s.get('REP_DATA', '').split():
                name, sha = c.split('=')
                self.assertEqual(hashlib.sha256((PCW / name).read_bytes()).hexdigest()[:16], sha, name)
            rows = PCW / s['REP_ROWS']
            self.assertEqual(rows.read_bytes().count(b'\n'), int(s['REP_ROWS_LINES']))
            self.assertEqual(hashlib.sha256(rows.read_bytes()).hexdigest()[:16], s['REP_ROWS_SHA16'])
            for c in s.get('REP_COMPANIONS', '').split():
                name, sha = c.split('=')
                self.assertEqual(hashlib.sha256((rows.parent / name).read_bytes()).hexdigest()[:16], sha)


    @unittest.skipUnless(BASH and GIT, 'no bash or git')
    def test_every_spec_dries_against_the_pc_trees(self):
        """replicate-pair.sh --dry on each spec with the PC's work folder as $W: the frozen tree at the SHA, the rows, companions and
        data files at their sha256 prefixes, the flags the tree's own. Nothing is started or written (no run folder is made)."""
        srv = Path('C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe')
        if not (PCW / 'q4b-hf').exists() or not srv.exists():
            self.skipTest('no PC work folder or server here')
        runs = Path(tempfile.mkdtemp(prefix='lantadry'))
        try:
            for f, s in self.specs():
                if not (PCW / f"run-{s['REP_TREE'][:7]}").exists():
                    continue
                e = dict(os.environ, LANTA_W=PCW.as_posix(), LANTA_REPO=ROOT.as_posix(), LANTA_SRV=srv.as_posix(),
                         LANTA_GGUF=(PCW / 'gguf' / 'qwen35-4b-nvfp4-axion.gguf').as_posix(), LANTA_TOK=(PCW / 'q4b-hf').as_posix(),
                         LANTA_RUNS=runs.as_posix(), RP_PORT='29990', RP_MIP_PORT='29991')
                for smoke in ('0', '1'):
                    p = subprocess.run([BASH, (LANTA / 'replicate-pair.sh').as_posix(), '--dry', f.as_posix()], capture_output=True,
                                       text=True, env=dict(e, SMOKE=smoke), timeout=120)
                    self.assertEqual(p.returncode, 0, f'{f.name} smoke {smoke}: {p.stdout[-400:]}')
                    self.assertTrue(p.stdout.rstrip().endswith('DRY OK'), f.name)
            self.assertEqual(list(runs.iterdir()), [])
        finally:
            shutil.rmtree(runs, ignore_errors=True)


SMOKE_L4 = ("PILOT_RECORD_ONLY = '--channel --stream-detect --sandbox-gate --exact-score'\n"
            "ANTILOOP_ACTS = '--loop-close --answer-close'\n")
FLAGS = dict(control='--channel --stream-detect --sandbox-gate', antiloop='--channel --stream-detect --sandbox-gate --loop-close --answer-close')


def write_spec(path, tree_sha, rows_sha, reg_sha, **over):
    s = dict(REP_ID='t-pair', REP_NAME="'a test pair'", REP_TREE=tree_sha, REP_ROWS='set/rows.jsonl', REP_ROWS_LINES='2',
             REP_ROWS_SHA16=rows_sha, REP_COMPANIONS=f"'register.json={reg_sha}'", REP_SAMPLES='2', REP_SEED='1', REP_LIVE='3',
             REP_CTX='4096', REP_SIGNALS='tokprob,cand', REP_TOKPROB_K='64', REP_STALL='2700', REP_ARMS="'control antiloop'",
             REP_REF='control', REP_FLAGS_control=f"'{FLAGS['control']}'", REP_FLAGS_antiloop=f"'{FLAGS['antiloop']}'",
             REP_WINDOW='0-1', REP_PC_RECORD='x.json', REP_PC_RULE="'3 0'", REP_PC_READER="'3 0'", REP_MISS_SELECTED='0')
    s.update(over)
    path.write_text(''.join(f'{k}={v}\n' for k, v in s.items() if v is not None), encoding='utf-8', newline='\n')   # None: key left out


AA = dict(REP_AA='1', REP_ARMS="'control_a control_b'", REP_FLAGS_control_a=f"'{FLAGS['control']}'",
          REP_FLAGS_control_b=f"'{FLAGS['control']}'", REP_FLAGS_control=None, REP_FLAGS_antiloop=None, REP_REF=None, REP_WINDOW=None,
          REP_PC_RECORD=None, REP_PC_RULE=None, REP_PC_READER=None)


class PairLayout(unittest.TestCase):
    """A synthetic LANTA layout (a tree, the rows and register, the server, weights and tokenizer stand-ins) and replicate-pair.sh run in it."""
    def setUp(self):
        self.w = Path(tempfile.mkdtemp(prefix='lantarep'))
        self.tree = self.w / 'work' / 'run-tree'
        (self.tree / 'scripts' / 'colab').mkdir(parents=True)
        (self.tree / 'tools' / 'igc').mkdir(parents=True)
        (self.tree / 'scripts' / 'colab' / 'smoke_l4.py').write_text(SMOKE_L4, encoding='utf-8', newline='\n')
        (self.tree / 'tools' / 'igc' / 'tir4b.py').write_text('', encoding='utf-8')
        g = lambda *a: subprocess.run([GIT, '-C', str(self.tree), *a], capture_output=True, text=True, check=True)   # noqa: E731
        g('init', '-q')
        g('-c', 'user.name=t', '-c', 'user.email=t@t', 'add', '.')
        g('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'tree')
        self.sha = g('rev-parse', 'HEAD').stdout.strip()
        rows = self.w / 'work' / 'set'
        rows.mkdir(parents=True)
        (rows / 'rows.jsonl').write_bytes(b'{"id": "q1", "register": "register.json"}\n{"id": "q2", "register": "register.json"}\n')
        (rows / 'register.json').write_bytes(b'{}\n')
        sha16 = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()[:16]   # noqa: E731
        self.spec = self.w / 't-pair.env'
        self.args = (self.sha, sha16(rows / 'rows.jsonl'), sha16(rows / 'register.json'))
        write_spec(self.spec, *self.args)
        for f in ('srv', 'gguf'):
            (self.w / f).write_text('x', encoding='utf-8')
        (self.w / 'tok').mkdir()
        self.runs = self.w / 'runs'
        self.runs.mkdir()

    def tearDown(self):
        shutil.rmtree(self.w, ignore_errors=True)

    def run_pair(self, mode='--dry', **env):
        e = dict(os.environ, LANTA_W=(self.w / 'work').as_posix(), LANTA_RUNS=self.runs.as_posix(), LANTA_SRV=(self.w / 'srv').as_posix(),
                 LANTA_GGUF=(self.w / 'gguf').as_posix(), LANTA_TOK=(self.w / 'tok').as_posix(), LANTA_REPO=ROOT.as_posix(),
                 RP_TREE=self.tree.as_posix(), RP_GPU='0', RP_PORT='29990', RP_MIP_PORT='29991', RP_PY=sys.executable)
        e.update(env)
        p = subprocess.run([BASH, (LANTA / 'replicate-pair.sh').as_posix(), mode, self.spec.as_posix()], capture_output=True, text=True,
                           env=e, timeout=120)
        return p.returncode, p.stdout + p.stderr


@unittest.skipUnless(BASH and GIT, 'no bash or git')
class PairScript(PairLayout):
    def test_dry_passes_and_writes_nothing(self):
        rc, out = self.run_pair()
        self.assertEqual(rc, 0, out)
        self.assertIn('DRY OK', out)
        self.assertIn('-c 4096 -np 4 -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2', out)
        self.assertIn(f"--samples 2 --seed 1 --ids --live 3 --out {(self.runs / 'rep-t-pair').as_posix()}/control {FLAGS['control']}", out)
        self.assertIn(f"/antiloop {FLAGS['antiloop']}", out)
        self.assertEqual(list(self.runs.iterdir()), [])

    def test_smoke_dry_takes_one_row_one_seed_in_its_own_folder(self):
        rc, out = self.run_pair(SMOKE='1', SLURM_JOB_ID='77')
        self.assertEqual(rc, 0, out)
        self.assertIn('--samples 1 --seed 1 --ids --live 3', out)
        self.assertIn('--limit 1', out)
        self.assertIn('rep-t-pair-smoke-77', out)
        self.assertNotIn('rep-t-pair/control', out)

    def test_dry_refuses_each_broken_condition(self):
        rows = lambda: self.w / 'work' / 'set' / 'rows.jsonl'   # noqa: E731 (setUp makes a new folder per case)
        cases = [
            (lambda: rows().write_bytes(rows().read_bytes() + b'{"id": "q3"}\n'), 'rows'),
            (lambda: (self.w / 'work' / 'set' / 'register.json').unlink(), 'register.json'),
            (lambda: write_spec(self.spec, *self.args, REP_FLAGS_antiloop="'--channel --stream-detect --sandbox-gate --loop-close'"),
             'flags'),
            (lambda: (self.tree / 'tools' / 'igc' / 'tir4b.py').write_text('changed', encoding='utf-8'), 'clean'),
            (lambda: write_spec(self.spec, '0' * 40, *self.args[1:]), 'not at'),
            (lambda: (self.w / 'srv').unlink(), 'missing'),
            (lambda: write_spec(self.spec, *self.args, REP_SAMPLES=''), 'REP_SAMPLES'),
        ]
        for i, (breakit, want) in enumerate(cases):
            self.tearDown()
            self.setUp()
            breakit()
            rc, out = self.run_pair()
            self.assertNotEqual(rc, 0, f'case {i}: {out}')
            self.assertIn(want, out, f'case {i}')
            self.assertEqual(list(self.runs.iterdir()), [], f'case {i}')

    def test_an_aa_spec_runs_two_copies_of_control_with_its_own_np(self):
        write_spec(self.spec, *self.args, REP_LIVE='1', REP_NP='1', REP_FRESH_SERVER='1', **AA)
        rc, out = self.run_pair()
        self.assertEqual(rc, 0, out)
        self.assertIn('-c 4096 -np 1 -kvu', out)
        run = (self.runs / 'rep-t-pair').as_posix()
        self.assertIn(f"--live 1 --out {run}/control_a {FLAGS['control']} ", out)
        self.assertIn(f"--live 1 --out {run}/control_b {FLAGS['control']} ", out)
        self.assertIn('a fresh server per arm', out)
        self.assertIn('A/A', out)
        self.assertEqual(list(self.runs.iterdir()), [])

    def test_np_defaults_to_live_plus_one_and_one_server(self):
        write_spec(self.spec, *self.args, **AA)
        rc, out = self.run_pair()
        self.assertEqual(rc, 0, out)
        self.assertIn('-c 4096 -np 4 -kvu', out)
        self.assertIn('one server for every arm', out)

    def test_the_aa_and_np_switches_refuse_what_does_not_hold(self):
        cases = [
            (dict(AA, REP_FLAGS_control_b="'--channel --sandbox-gate'"), 'flags'),        # a copy that is not control
            (dict(AA, REP_ARMS="'control_a control-b'"), 'arm name'),                       # not a shell name: REP_FLAGS_<arm>
            (dict(AA, REP_ARMS="'control_a control_a'"), 'twice'),                          # two copies in one folder
            (dict(AA, REP_ARMS="'control_a mystery_b'", REP_FLAGS_mystery_b="'x'"), 'only control and antiloop'),
            (dict(AA, REP_NP='2'), 'REP_NP 2 is below REP_LIVE 3'),                         # a slot for every answer in flight
            (dict(AA, REP_NP='x'), 'REP_NP'),
            (dict(AA, REP_FRESH_SERVER='yes'), 'REP_FRESH_SERVER'),
            (dict(REP_PC_RULE=''), 'REP_PC_RULE'),                                          # a paired spec still needs its PC read
        ]
        for i, (over, want) in enumerate(cases):
            write_spec(self.spec, *self.args, **over)
            rc, out = self.run_pair()
            self.assertNotEqual(rc, 0, f'case {i}: {out}')
            self.assertIn(want, out, f'case {i}')
            self.assertEqual(list(self.runs.iterdir()), [], f'case {i}')

    def test_exact_score_is_kept_only_when_the_spec_says_so(self):
        """REP_EXACT_SCORE=1: the PC run kept --exact-score (NOEXACT unset, as A10's run-se3check.sh), so the arm's flags are the tree's
        PILOT_RECORD_ONLY whole; without the key the runner strips it (NOEXACT=1, as A4 and A29)."""
        ex = dict(REP_EXACT_SCORE='1', REP_FLAGS_control="'--channel --stream-detect --sandbox-gate --exact-score'",
                  REP_FLAGS_antiloop="'--channel --stream-detect --sandbox-gate --exact-score --loop-close --answer-close'")
        write_spec(self.spec, *self.args, **ex)
        rc, out = self.run_pair()
        self.assertEqual(rc, 0, out)
        self.assertIn('/control --channel --stream-detect --sandbox-gate --exact-score --channel-port', out)
        for i, over in enumerate((dict(ex, REP_EXACT_SCORE=None), dict(REP_EXACT_SCORE='1'), dict(ex, REP_EXACT_SCORE='yes'))):
            write_spec(self.spec, *self.args, **over)
            rc, out = self.run_pair()
            self.assertNotEqual(rc, 0, f'case {i}: {out}')
            self.assertIn('REP_EXACT_SCORE' if i == 2 else 'flags', out, f'case {i}')
            self.assertEqual(list(self.runs.iterdir()), [], f'case {i}')

    def extra_spec(self, **over):
        """A10's shape: two arms of one kind, the second with an extra that names a data file under the work folder ({W})."""
        d = self.w / 'work' / 'search'
        d.mkdir(exist_ok=True)
        (d / 'facts.jsonl').write_bytes(b'{"id": "q1"}\n')
        sha = hashlib.sha256((d / 'facts.jsonl').read_bytes()).hexdigest()[:16]
        s = dict(REP_ARMS="'antiloop_ref antiloop_oracle'", REP_REF='antiloop_ref', REP_FLAGS_control=None, REP_FLAGS_antiloop=None,
                 REP_FLAGS_antiloop_ref=f"'{FLAGS['antiloop']}'", REP_FLAGS_antiloop_oracle=f"'{FLAGS['antiloop']}'",
                 REP_EXTRA_antiloop_oracle="'--search-steer oracle --search-oracle {W}/search/facts.jsonl'",
                 REP_DATA=f"'search/facts.jsonl={sha}'")
        s.update(over)
        write_spec(self.spec, *self.args, **s)
        return sha

    def test_an_arm_extra_names_a_checked_data_file_under_the_work_folder(self):
        self.extra_spec()
        rc, out = self.run_pair()
        self.assertEqual(rc, 0, out)
        run, w = (self.runs / 'rep-t-pair').as_posix(), (self.w / 'work').as_posix()
        self.assertIn(f"--out {run}/antiloop_oracle {FLAGS['antiloop']} --search-steer oracle --search-oracle {w}/search/facts.jsonl "
                      f"--channel-port", out)
        self.assertIn(f"--out {run}/antiloop_ref {FLAGS['antiloop']} --channel-port", out)
        self.assertIn('data search/facts.jsonl', out)
        self.assertEqual(list(self.runs.iterdir()), [])

    def test_an_arm_extra_refuses_what_does_not_hold(self):
        cases = [
            (lambda: (self.w / 'work' / 'search' / 'facts.jsonl').unlink(), {}, 'missing search/facts.jsonl'),
            (None, dict(REP_DATA="'search/facts.jsonl=0000000000000000'"), 'not the spec'),
            (None, dict(REP_DATA=None), 'not in REP_DATA'),
            (None, dict(REP_EXTRA_antiloop_oracle="'--search-oracle C:/Users/x/facts.jsonl'"), 'not under {W}'),
            (None, dict(REP_EXTRA_antiloop_oracle="'--search-oracle {W}/search/other.jsonl'"), 'not in REP_DATA'),
            (None, dict(REP_EXTRA_mystery="'--x'"), 'REP_EXTRA_mystery'),
        ]
        for i, (breakit, over, want) in enumerate(cases):
            self.tearDown()
            self.setUp()
            self.extra_spec(**over)
            if breakit:
                breakit()
            rc, out = self.run_pair()
            self.assertNotEqual(rc, 0, f'case {i}: {out}')
            self.assertIn(want, out, f'case {i}')
            self.assertEqual(list(self.runs.iterdir()), [], f'case {i}')

    def test_the_fallback_tree_is_checked_and_stated(self):
        rc, out = self.run_pair(RP_TREE_SHA=self.sha)   # the same tree under the override: passes, says fallback
        self.assertEqual(rc, 0, out)
        self.assertIn('fallback: both arms at one current tree', out)
        rc, out = self.run_pair(RP_TREE_SHA='1' * 40)
        self.assertNotEqual(rc, 0)
        self.assertIn('not at ' + '1' * 40, out)
        rc, out = self.run_pair(RP_TREE_SHA='abc')
        self.assertIn('full 40-hex', out)
        rc, out = self.run_pair()
        self.assertNotIn('fallback', out)

    def test_go_refuses_an_arm_that_started_and_did_not_finish(self):
        run = self.runs / 'rep-t-pair'
        (run / 'control').mkdir(parents=True)
        (run / 'control.log').write_text('1/4 done\n', encoding='utf-8')
        rc, out = self.run_pair('--go')
        self.assertEqual(rc, 5, out)
        self.assertIn('move it aside', out)
        self.assertFalse((run / 'llama.log').exists())

    def test_go_with_every_arm_finished_starts_no_server_and_checks(self):
        run = self.runs / 'rep-t-pair'
        for arm in ('control', 'antiloop'):
            make_arm(run, arm, 4)
        (run / 'llama.log').write_text('I srv ok\n', encoding='utf-8')
        rc, out = self.run_pair('--go')
        self.assertEqual(rc, 0, out)
        self.assertIn('already finished', out)
        self.assertTrue((run / 'READER-PENDING').exists())
        self.assertEqual(json.loads((run / 'check.json').read_text(encoding='utf-8'))['pass'], True)
        self.assertIn(f'tree {self.sha}', (run / 'setup').read_text(encoding='utf-8'))

    def test_a_term_left_by_an_earlier_job_does_not_block_the_finished_folder(self):
        run = self.runs / 'rep-t-pair'
        make_arm(run, 'control', 4)
        (run / 'llama.log').write_text('I srv ok\n', encoding='utf-8')
        (run / 'TERM').write_text('2026-12-16T01:00:00\n', encoding='utf-8')
        # antiloop not run yet: --go would start it; here the server is absent, so the folder keeps its TERM only until arms start.
        # The TERM is moved aside when arms remain (TODO), checked by running the same --go with a server that cannot start.
        rc, out = self.run_pair('--go', RP_HEALTH_TRIES='1')
        self.assertNotEqual(rc, 0)
        self.assertFalse((run / 'TERM').exists())
        self.assertTrue(list(run.glob('TERM-earlier-*')))


# A stand-in for the frozen tree's tir4b (tools/igc/tir4b.py run): the --resume contract of tir4b at 859c79c and ef162ce, read from its code:
# records.json and ids.jsonl keep the answers already written and only the missing (id, sample) run; signals.jsonl holds this session's
# answers only; report.json's channel counts this session only; on SIGTERM what is finished stays in records.json and
# signals.partial.jsonl (finished: true), and the process exits 143.
FAKE_TIR4B = """import argparse, json, sys
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument('cmd')
ap.add_argument('--rows'); ap.add_argument('--samples', type=int); ap.add_argument('--out'); ap.add_argument('--limit', type=int, default=0)
ap.add_argument('--resume', action='store_true')
a, _ = ap.parse_known_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
(out / 'argv.json').write_text(json.dumps(sys.argv[1:]))   # what the runner passed (tests read it)
rows = [json.loads(x) for x in Path(a.rows).read_text().splitlines() if x.strip()]
kept = json.loads((out / 'records.json').read_text()) if a.resume and (out / 'records.json').exists() else []
have = {(r['id'], r['sample']) for r in kept}
new = [dict(id=r['id'], sample=k, finish='stop', events=[dict(kind='tool call')]) for r in rows for k in range(a.samples)
       if (r['id'], k) not in have]
(out / 'records.json').write_text(json.dumps(kept + new))
(out / 'signals.jsonl').write_text(''.join(json.dumps(dict(id=r['id'], sample=r['sample'], tokprob=dict(k=64, n=3), cand=[1])) + '\\n'
                                           for r in new))
(out / 'report.json').write_text(json.dumps(dict(answers=len(kept) + len(new), channel={'refused': 0, 'signal tokprob': 5, 'signal cand': 2})))
for f in ('signals.partial.jsonl', 'report.partial.json', 'inflight.jsonl'):
    (out / f).unlink(missing_ok=True)
print(f'{len(new)}/{len(new)} done (resume {a.resume}, kept {len(kept)})')
"""


def digest(folder):
    """Every file under a folder, by its path, with its sha256: a finished arm is left byte for byte."""
    folder = Path(folder)
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob('*')) if p.is_file()}


@unittest.skipUnless(BASH and GIT, 'no bash or git')
class Resume(PairLayout):
    """A resubmit into a run folder whose arm was stopped (REP_RESUME=1): the stopped arm goes on with tir4b's own --resume, the finished
    answers kept, the earlier attempt's files archived, never deleted; a finished arm is left byte for byte; a livelock stop or a crash
    is still refused."""

    def setUp(self):
        super().setUp()
        (self.tree / 'tools' / 'igc' / 'tir4b.py').write_text(FAKE_TIR4B, encoding='utf-8', newline='\n')
        g = lambda *a: subprocess.run([GIT, '-C', str(self.tree), *a], capture_output=True, text=True, check=True)   # noqa: E731
        g('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-am', 'tir4b with --resume')
        self.sha = g('rev-parse', 'HEAD').stdout.strip()
        self.args = (self.sha, *self.args[1:])
        write_spec(self.spec, *self.args)
        # a stand-in llama-server: answers /health with ok on --port, prints a version
        srv = self.w / 'srv'
        srv.write_text('#!/bin/bash\ncase "$1" in --version) echo fake-server; exit 0 ;; esac\necho fake server start\n'
                       'while [ $# -gt 0 ]; do [ "$1" = --port ] && P=$2; shift; done\n'
                       f'exec "{Path(sys.executable).as_posix()}" -c "'
                       'import http.server as h, sys\n'
                       'class H(h.BaseHTTPRequestHandler):\n'
                       '    def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b\'{\\\\\"status\\\\\":\\\\\"ok\\\\\"}\')\n'
                       '    def log_message(s, *a): pass\n'
                       'h.HTTPServer((\'127.0.0.1\', int(sys.argv[1])), H).serve_forever()" $P\n', encoding='utf-8', newline='\n')
        srv.chmod(0o755)
        self.run_dir = self.runs / 'rep-t-pair'

    def stopped_control(self, exit_line='tir4b exit 143', term=True, livelock=False):
        """control stopped after 2 of its 4 answers, as a TERM leaves it; antiloop not started."""
        d = self.run_dir / 'control'
        d.mkdir(parents=True)
        kept = [dict(id='q1', sample=0, finish='stop', events=[]), dict(id='q1', sample=1, finish='stuck', events=[])]
        (d / 'records.json').write_text(json.dumps(kept), encoding='utf-8')
        (d / 'ids.jsonl').write_text(''.join(json.dumps(dict(id=r['id'], sample=r['sample'], out_ids=[1, 2])) + '\n' for r in kept),
                                     encoding='utf-8')
        (d / 'signals.partial.jsonl').write_text(
            ''.join(json.dumps(dict(id=r['id'], sample=r['sample'], finished=True, tokprob=dict(k=64, n=3), cand=[1])) + '\n' for r in kept)
            + json.dumps(dict(id='q2', sample=0, finished=False, tokprob=dict(k=64, n=1))) + '\n', encoding='utf-8')
        (d / 'report.partial.json').write_text(json.dumps(dict(partial=True, channel={'refused': 0, 'signal tokprob': 9})), encoding='utf-8')
        (self.run_dir / 'control.log').write_text(f'2/4 done\n{exit_line}\n', encoding='utf-8')
        (self.run_dir / 'setup').write_text('job 11 on first-node\n', encoding='utf-8')
        (self.run_dir / 'llama.log').write_text('I srv ok\n', encoding='utf-8')
        if term:
            (self.run_dir / 'TERM').write_text('2026-12-16T01:00:00\n', encoding='utf-8')
        if livelock:
            (self.run_dir / 'stall-control.log').write_text('LIVELOCK stop x (control): KV pool full\n', encoding='utf-8')
        return kept

    def test_without_the_switch_a_stopped_arm_is_still_refused(self):
        self.stopped_control()
        before = digest(self.run_dir)
        rc, out = self.run_pair('--go')
        self.assertEqual(rc, 5, out)
        self.assertIn('REP_RESUME=1', out)
        self.assertEqual(digest(self.run_dir), before)

    def test_a_term_stop_resumes_the_missing_answers_and_keeps_the_rest(self):
        kept = self.stopped_control()
        make_arm(self.run_dir, 'antiloop', 4)   # finished earlier: must be left byte for byte
        finished = digest(self.run_dir / 'antiloop')
        rc, out = self.run_pair('--go', RP_RESUME='1', SLURM_JOB_ID='22', RP_HEALTH_TRIES='20')
        self.assertEqual(rc, 0, out)
        self.assertIn('arm control resumes', out)
        self.assertIn('arm antiloop already finished: kept', out)
        self.assertEqual(digest(self.run_dir / 'antiloop'), finished)
        recs = json.loads((self.run_dir / 'control' / 'records.json').read_text(encoding='utf-8'))
        self.assertEqual(len(recs), 4)
        self.assertEqual(recs[:2], kept)   # the finished answers kept as they were, first
        sig = [json.loads(x) for x in (self.run_dir / 'control' / 'signals.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(sorted((x['id'], x['sample']) for x in sig), [('q1', 0), ('q1', 1), ('q2', 0), ('q2', 1)])
        self.assertTrue(all('finished' not in x for x in sig))
        # the earlier attempt archived whole: its log, its partial files; nothing deleted
        arch = list((self.run_dir / 'attempts').glob('control-*'))
        self.assertEqual(len(arch), 1)
        self.assertIn('tir4b exit 143', (arch[0] / 'control.log').read_text(encoding='utf-8'))
        self.assertTrue((arch[0] / 'control' / 'signals.partial.jsonl').exists())
        self.assertEqual(len(json.loads((arch[0] / 'control' / 'records.json').read_text(encoding='utf-8'))), 2)
        # this session's log is new (the stall watcher must not see the old exit line) and says --resume ran
        log = (self.run_dir / 'control.log').read_text(encoding='utf-8')
        self.assertNotIn('tir4b exit 143', log)
        self.assertIn('kept 2', log)
        self.assertTrue(log.rstrip().endswith('tir4b exit 0'))
        # the first job's setup kept beside this job's
        self.assertTrue(any('first-node' in p.read_text(encoding='utf-8') for p in self.run_dir.glob('setup-earlier-*')))
        self.assertIn('resumed: control', (self.run_dir / 'setup').read_text(encoding='utf-8'))
        self.assertFalse((self.run_dir / 'TERM').exists())
        self.assertTrue((self.run_dir / 'READER-PENDING').exists())
        ck = json.loads((self.run_dir / 'check.json').read_text(encoding='utf-8'))
        self.assertTrue(ck['pass'], ck['lines'])
        self.assertTrue(any('attempt' in ln and 'refused 0' in ln for ln in ck['lines']), ck['lines'])

    def test_a_fresh_server_per_arm_starts_one_server_for_each(self):
        for fresh, starts in (('1', 2), ('0', 1)):
            self.tearDown()
            self.setUp()
            write_spec(self.spec, *self.args, REP_LIVE='1', REP_NP='1', REP_FRESH_SERVER=fresh, **AA)
            rc, out = self.run_pair('--go', SLURM_JOB_ID='31', RP_HEALTH_TRIES='20')
            self.assertEqual(rc, 0, out)
            log = (self.run_dir / 'llama.log').read_text(encoding='utf-8')
            self.assertEqual(log.count('fake server start'), starts, (fresh, log))
            for arm in ('control_a', 'control_b'):
                self.assertTrue((self.run_dir / f'{arm}.log').read_text(encoding='utf-8').rstrip().endswith('tir4b exit 0'))
            setup = (self.run_dir / 'setup').read_text(encoding='utf-8')
            self.assertIn('np 1 ', setup)
            self.assertIn('a fresh server per arm' if fresh == '1' else 'one server for every arm', setup)
            self.assertIn('A/A', setup)
            self.assertTrue((self.run_dir / 'AA-DONE').exists())        # read on the token ids, no API reader
            self.assertFalse((self.run_dir / 'READER-PENDING').exists())

    def test_go_passes_an_arm_extra_with_its_data_path_and_writes_it_in_setup(self):
        d = self.w / 'work' / 'search'
        d.mkdir()
        (d / 'facts.jsonl').write_bytes(b'{"id": "q1"}\n')
        sha = hashlib.sha256((d / 'facts.jsonl').read_bytes()).hexdigest()[:16]
        write_spec(self.spec, *self.args, REP_ARMS="'antiloop_ref antiloop_oracle'", REP_REF='antiloop_ref', REP_FLAGS_control=None,
                   REP_FLAGS_antiloop=None, REP_FLAGS_antiloop_ref=f"'{FLAGS['antiloop']}'", REP_FLAGS_antiloop_oracle=f"'{FLAGS['antiloop']}'",
                   REP_EXTRA_antiloop_oracle="'--search-steer oracle --search-oracle {W}/search/facts.jsonl'",
                   REP_DATA=f"'search/facts.jsonl={sha}'")
        rc, out = self.run_pair('--go', SLURM_JOB_ID='41', RP_HEALTH_TRIES='20')
        self.assertEqual(rc, 0, out)
        w = (self.w / 'work').as_posix()
        argv = json.loads((self.run_dir / 'antiloop_oracle' / 'argv.json').read_text(encoding='utf-8'))
        self.assertEqual(argv[argv.index('--search-oracle') + 1], f'{w}/search/facts.jsonl')
        self.assertIn('--search-steer', argv)
        self.assertNotIn('--search-steer', json.loads((self.run_dir / 'antiloop_ref' / 'argv.json').read_text(encoding='utf-8')))
        setup = (self.run_dir / 'setup').read_text(encoding='utf-8')
        self.assertIn(f"arm antiloop_oracle: {FLAGS['antiloop']}; extra: --search-steer oracle --search-oracle {{W}}/search/facts.jsonl", setup)
        self.assertIn(f"arm antiloop_ref: {FLAGS['antiloop']}\n", setup)
        self.assertIn(f'data search/facts.jsonl={sha} (sha256 prefixes checked; {{W}} = {w})', setup)
        self.assertTrue((self.run_dir / 'READER-PENDING').exists())

    def test_a_one_server_aa_with_one_copy_finished_is_refused(self):
        # copy b alone on a new server would be the fresh-server condition under a setup that says one server for every arm
        write_spec(self.spec, *self.args, **AA)
        make_arm(self.run_dir, 'control_a', 4)
        before = digest(self.run_dir)
        rc, out = self.run_pair('--go', RP_HEALTH_TRIES='1')
        self.assertEqual(rc, 5, out)
        self.assertIn('whole run folder', out)
        self.assertEqual(digest(self.run_dir), before)
        write_spec(self.spec, *self.args, REP_FRESH_SERVER='1', **AA)   # a fresh server per copy: copy b alone is the same condition
        rc, out = self.run_pair('--go', SLURM_JOB_ID='32', RP_HEALTH_TRIES='20')
        self.assertEqual(rc, 0, out)
        self.assertIn('arm control_a already finished: kept', out)

    def test_an_aa_copy_is_never_resumed(self):
        write_spec(self.spec, *self.args, **AA)
        d = self.run_dir / 'control_a'
        d.mkdir(parents=True)
        (d / 'records.json').write_text('[]', encoding='utf-8')
        (self.run_dir / 'control_a.log').write_text('0/4 done\ntir4b exit 143\n', encoding='utf-8')
        (self.run_dir / 'TERM').write_text('x\n', encoding='utf-8')
        before = digest(self.run_dir)
        rc, out = self.run_pair('--go', RP_RESUME='1')
        self.assertEqual(rc, 5, out)
        self.assertIn('A/A', out)
        self.assertEqual(digest(self.run_dir), before)

    def test_a_livelock_stop_is_refused(self):
        self.stopped_control(livelock=True)
        before = digest(self.run_dir)
        rc, out = self.run_pair('--go', RP_RESUME='1')
        self.assertEqual(rc, 5, out)
        self.assertIn('LIVELOCK', out)
        self.assertEqual(digest(self.run_dir), before)

    def test_a_crash_is_refused(self):
        self.stopped_control(exit_line='tir4b exit 1', term=False)
        before = digest(self.run_dir)
        rc, out = self.run_pair('--go', RP_RESUME='1')
        self.assertEqual(rc, 5, out)
        self.assertIn('exit 1', out)
        self.assertEqual(digest(self.run_dir), before)

    def test_a_tree_without_resume_is_refused(self):
        (self.tree / 'tools' / 'igc' / 'tir4b.py').write_text('print(1)\n', encoding='utf-8', newline='\n')
        g = lambda *a: subprocess.run([GIT, '-C', str(self.tree), *a], capture_output=True, text=True, check=True)   # noqa: E731
        g('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-am', 'no resume')
        write_spec(self.spec, g('rev-parse', 'HEAD').stdout.strip(), *self.args[1:])
        self.stopped_control()
        before = digest(self.run_dir)
        rc, out = self.run_pair('--go', RP_RESUME='1')
        self.assertEqual(rc, 5, out)
        self.assertIn('--resume', out)
        self.assertEqual(digest(self.run_dir), before)


def make_arm(run, arm, n, k=64, synthetic=False, refused=0, tokprob=10, cand=5, exit_line='tir4b exit 0'):
    d = Path(run) / arm
    d.mkdir(parents=True, exist_ok=True)
    keys = [(f'q{i // 2}', i % 2) for i in range(n)]
    recs = [dict(id=q, sample=s, finish='stop', events=[dict(kind='tool call'), dict(kind='loop close')]) for q, s in keys]
    (d / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
    ch = {'refused': refused, 'signal tokprob': tokprob, 'signal cand': cand}
    (d / 'report.json').write_text(json.dumps(dict(answers=n, channel=ch)), encoding='utf-8')
    (d / 'signals.jsonl').write_text(''.join(json.dumps(dict(id=q, sample=s, synthetic=synthetic, tokprob=dict(k=k, n=3), cand=[1]))
                                             + '\n' for q, s in keys), encoding='utf-8')
    (Path(run) / f'{arm}.log').write_text(f'{n}/{n} done\n{exit_line}\n', encoding='utf-8')


class Check(unittest.TestCase):
    def setUp(self):
        self.run = Path(tempfile.mkdtemp(prefix='lantarc'))
        for arm in ('control', 'antiloop'):
            make_arm(self.run, arm, 4)
        (self.run / 'llama.log').write_text('I srv ok\n', encoding='utf-8')

    def tearDown(self):
        shutil.rmtree(self.run, ignore_errors=True)

    def check(self):
        return RC.check(self.run, ['control', 'antiloop'], 4, ['tokprob', 'cand'], 64)

    def test_a_clean_pair_passes_with_counts_only(self):
        res = self.check()
        self.assertTrue(res['pass'], res['lines'])
        self.assertEqual(res['arms']['antiloop']['events'], {'tool call': 4, 'loop close': 4})
        self.assertEqual(res['arms']['control']['finish'], {'stop': 4})
        self.assertNotIn('text', json.dumps(res))

    def test_each_broken_condition_fails(self):
        cases = [
            (lambda: make_arm(self.run, 'antiloop', 4, refused=1), 'refused 1'),
            (lambda: make_arm(self.run, 'antiloop', 4, tokprob=0), 'signal tokprob 0'),
            (lambda: make_arm(self.run, 'control', 4, cand=0), 'signal cand 0'),
            (lambda: make_arm(self.run, 'control', 4, synthetic=True), 'synthetic'),
            (lambda: make_arm(self.run, 'control', 4, k=8), 'k 64'),
            (lambda: make_arm(self.run, 'control', 3), 'records 3, expected 4'),
            (lambda: make_arm(self.run, 'antiloop', 4, exit_line='tir4b exit 143'), "no 'tir4b exit 0'"),
            (lambda: (self.run / 'llama.log').write_text('W failed to find a memory slot\n', encoding='utf-8'), 'KV error lines 1'),
            (lambda: (self.run / 'antiloop' / 'report.json').unlink(), 'report.json'),
        ]
        for i, (breakit, want) in enumerate(cases):
            self.tearDown()
            self.setUp()
            breakit()
            res = self.check()
            self.assertFalse(res['pass'], f'case {i}')
            self.assertTrue(any(ln.startswith('FAIL') and want in ln for ln in res['lines']), f'case {i}: {res["lines"]}')


def make_scored(d, right, corrected=None):
    """right: {(id, sample): bool}; corrected: the reader's verdict where it differs (triage route)."""
    d.mkdir(parents=True, exist_ok=True)
    recs = [dict(id=q, sample=s, right=r, finish='stop', answer_class='model_own') for (q, s), r in right.items()]
    (d / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
    tri = []
    for (q, s), r in right.items():
        c = (corrected or {}).get((q, s), r)
        tri.append(dict(id=q, sample=s, route='agreed-right' if (r and c) else ('disagree' if r != c else 'agreed-wrong'),
                        verdict=dict(verdict='same' if c else 'different')))
    (d / 'triage.json').write_text(json.dumps(tri), encoding='utf-8')


class Read(unittest.TestCase):
    def setUp(self):
        self.w = Path(tempfile.mkdtemp(prefix='lantard'))

    def tearDown(self):
        shutil.rmtree(self.w, ignore_errors=True)

    def pairs(self, arm_wins, ref_wins, samples=8, window=(2, 7)):
        """arm_wins / ref_wins discordant pairs inside the window, on distinct questions; every other pair both right."""
        ref, arm = {}, {}
        lo, hi = window
        i = 0
        for k in range(arm_wins + ref_wins):
            q, s = f'q{k}', lo + (k % (hi - lo + 1))
            ref[(q, s)], arm[(q, s)] = (False, True) if k < arm_wins else (True, False)
            i += 1
        for s in range(samples):   # samples outside the window: the arm loses there (the window must hide it)
            if not lo <= s <= hi:
                ref[('qx', s)], arm[('qx', s)] = True, False
        make_scored(self.w / 'ref', ref)
        make_scored(self.w / 'arm', arm)

    def read(self, pc='12 0', window='2-7'):
        return RR.read(self.w / 'ref', self.w / 'arm', window, pc, pc)

    def test_a_clear_lead_in_the_window_replicates(self):
        self.pairs(6, 0)
        r = self.read()
        self.assertEqual(r['window']['rule']['arm_only'], 6)
        self.assertEqual(r['window']['rule']['ref_only'], 0)
        self.assertEqual(r['window']['rule']['arm_only_q'], 6)
        self.assertEqual(r['window']['rule']['verdict'], 'replicated')
        self.assertEqual(r['verdict'], 'replicated')
        self.assertEqual(r['all_samples']['rule']['ref_only'], 2)   # samples 0-1 counted only in the info block

    def test_a_small_lead_is_same_direction(self):
        self.pairs(3, 1)
        self.assertEqual(self.read()['verdict'], 'same direction')

    def test_a_loss_is_not_replicated_and_no_lead_is_its_own_word(self):
        for a, b, want in ((1, 3, 'not replicated'), (2, 2, 'no lead'), (0, 0, 'no lead')):
            self.tearDown()
            self.setUp()
            self.pairs(a, b)
            r = self.read()
            self.assertEqual(r['verdict'], want, (a, b))
            self.assertEqual((r['window']['rule']['arm_only'], r['window']['rule']['ref_only']), (a, b))

    def test_the_reader_decides_beside_the_rule(self):
        ref = {(f'q{k}', 2): False for k in range(6)}
        arm = {(f'q{k}', 2): True for k in range(6)}
        make_scored(self.w / 'ref', ref, corrected={(f'q{k}', 2): True for k in range(6)})   # the reader: control right after all
        make_scored(self.w / 'arm', arm)
        r = self.read()
        self.assertEqual(r['window']['rule']['verdict'], 'replicated')
        self.assertEqual(r['window']['corrected']['verdict'], 'no lead')
        self.assertEqual(r['verdict'], 'no lead')

    def test_a_missing_triage_is_refused(self):
        self.pairs(6, 0)
        (self.w / 'arm' / 'triage.json').unlink()
        with self.assertRaises(SystemExit):
            self.read()


FAKE_READER = ("import json, os, sys\nfrom pathlib import Path\n"
               "d = Path(sys.argv[1]); recs = json.loads((d / 'records.json').read_text())\n"
               "(d / 'triage.json').write_text(json.dumps([dict(id=r['id'], sample=r['sample'], route='agreed-right' if r['right'] else "
               "'agreed-wrong', verdict=dict(verdict='same')) for r in recs]))\n"
               "open(Path(os.environ['FIN_W']) / 'calls.txt', 'a').write('reader ' + d.name + '\\n')\n")
FAKE_MISSING = "import sys\nprint(0)\n"


@unittest.skipUnless(BASH, 'no bash')
class FinishPair(unittest.TestCase):
    def setUp(self):
        self.w = Path(tempfile.mkdtemp(prefix='lantafp'))
        tree = self.w / 'tree'
        (tree / 'tools' / 'igc').mkdir(parents=True)
        for f, t in (('tools/__init__.py', ''), ('tools/igc/__init__.py', ''), ('tools/igc/answer_check.py', FAKE_READER)):
            (tree / f).write_text(t, encoding='utf-8')
        (self.w / 'fork.py').write_text(FAKE_MISSING, encoding='utf-8')
        (self.w / 'env').write_text('', encoding='utf-8')
        rows = self.w / 'pcw' / 'set'
        rows.mkdir(parents=True)
        (rows / 'rows.jsonl').write_bytes(b'{"id": "q1"}\n{"id": "q2"}\n{"id": "q3"}\n')
        sha = hashlib.sha256((rows / 'rows.jsonl').read_bytes()).hexdigest()[:16]
        self.spec = self.w / 't-pair.env'
        write_spec(self.spec, 'a' * 40, sha, '0' * 16, REP_WINDOW='0-1', REP_ROWS_LINES='3')
        self.run_dir = self.w / 'rep-t-pair'
        right = {(f'q{i}', s): True for i in (1, 2, 3) for s in (0, 1)}   # 6 vs 0: p 1/64
        make_scored(self.run_dir / 'control', {k: False for k in right})
        make_scored(self.run_dir / 'antiloop', right)
        for arm in ('control', 'antiloop'):
            (self.run_dir / arm / 'triage.json').unlink()
            (self.run_dir / f'{arm}.log').write_text('tir4b exit 0\n', encoding='utf-8')
        (self.run_dir / 'READER-PENDING').write_text('x\n', encoding='utf-8')
        (self.run_dir / 'setup').write_text(f'rows set/rows.jsonl 3 lines sha256 {sha}\n', encoding='utf-8')

    def tearDown(self):
        shutil.rmtree(self.w, ignore_errors=True)

    def finish(self):
        env = dict(os.environ, FIN_W=self.w.as_posix(), FORK_PY=(self.w / 'fork.py').as_posix(), READER_ENV=(self.w / 'env').as_posix(),
                   REPO=ROOT.as_posix(), PC_W=(self.w / 'pcw').as_posix())
        p = subprocess.run([BASH, (LANTA / 'finish-pair-on-pc.sh').as_posix(), self.run_dir.as_posix(), (self.w / 'tree').as_posix(),
                            self.spec.as_posix()], capture_output=True, text=True, env=env, timeout=120)
        calls = (self.w / 'calls.txt').read_text(encoding='utf-8').splitlines() if (self.w / 'calls.txt').exists() else []
        return p.returncode, p.stdout + p.stderr, calls

    def test_reader_on_each_arm_then_the_read_then_done(self):
        rc, out, calls = self.finish()
        self.assertEqual(rc, 0, out)
        self.assertEqual(calls, ['reader control', 'reader antiloop'])
        self.assertTrue((self.run_dir / 'DONE').exists())
        self.assertFalse((self.run_dir / 'READER-PENDING').exists())
        r = json.loads((self.run_dir / 'read-pair.json').read_text(encoding='utf-8'))
        self.assertEqual(r['window']['rule']['arm_only'], 6)
        self.assertEqual(r['verdict'], 'replicated')

    def test_other_rows_are_refused_before_the_reader(self):
        rows = self.w / 'pcw' / 'set' / 'rows.jsonl'
        rows.write_bytes(rows.read_bytes() + b'{"id": "q3"}\n')
        rc, out, calls = self.finish()
        self.assertNotEqual(rc, 0)
        self.assertIn('not the rows that ran', out)
        self.assertEqual(calls, [])
        self.assertFalse((self.run_dir / 'DONE').exists())


def write_ids(d, rows):
    """rows: {(id, sample): (prompt_ids, out_ids)}; ids.jsonl only, as tir4b --ids writes it (no record, no text)."""
    d.mkdir(parents=True, exist_ok=True)
    (d / 'ids.jsonl').write_text(''.join(json.dumps(dict(id=q, sample=s, prompt_ids=p, out_ids=o)) + '\n'
                                         for (q, s), (p, o) in rows.items()), encoding='utf-8')


class AaCompare(unittest.TestCase):
    """scripts/lanta/aa_compare.py: the engine-repeat A/A read on ids.jsonl alone, on LANTA's frontend Python (3.6)."""
    def setUp(self):
        self.w = Path(tempfile.mkdtemp(prefix='lantaaa'))
        import aa_compare
        self.AC = aa_compare

    def tearDown(self):
        shutil.rmtree(self.w, ignore_errors=True)

    def test_identical_parted_median_and_token_zero(self):
        P = [1, 2, 3]
        a = {('q0', 0): (P, [5, 6, 7, 8]), ('q0', 1): (P, [5, 6, 7]), ('q1', 0): (P, [9, 9, 9, 9, 9]), ('q1', 1): (P, [4, 4]),
             ('q2', 0): (P, [1]), ('q3', 0): ([7], [1, 2]), ('q4', 0): (P, [3])}
        b = {('q0', 0): (P, [5, 6, 7, 8]),           # identical
             ('q0', 1): (P, [5, 6, 0]),              # parts at 2
             ('q1', 0): (P, [9, 9, 9, 9, 1]),        # parts at 4
             ('q1', 1): (P, [3, 4]),                 # parts at 0
             ('q2', 0): (P, [1, 2]),                 # a prefix of the other: parts at 1 (the shorter one's end)
             ('q3', 0): ([8], [1, 2])}               # another prompt: not compared, counted
        write_ids(self.w / 'a', a)
        write_ids(self.w / 'b', b)
        r = self.AC.compare('t', self.w / 'a', self.w / 'b')
        self.assertEqual((r['keys_a'], r['keys_b'], r['common'], r['prompt_differs'], r['compared']), (7, 6, 6, 1, 5))
        self.assertEqual((r['identical'], r['parted'], r['parted_at_token_0']), (1, 4, 1))
        self.assertEqual(r['part_median'], 1.5)       # over the 4 that part (0, 1, 2, 4), never the identical at their length
        self.assertEqual((r['part_min'], r['part_max']), (0, 4))
        self.assertEqual(r['compared_q'], 3)          # distinct questions among the compared keys (q0, q1, q2)
        self.assertEqual((r['first_key'], r['first_part']), ('q0#0', None))   # a's file order = run order at live 1: identical
        line = self.AC.brief(r)
        for want in ('t:', 'compared 5 (3 q)', 'identical 1', 'parted 4', 'median 1.5', 'at token 0: 1', 'first q0#0 identical'):
            self.assertIn(want, line)

    def test_nothing_parts(self):
        P = [1]
        rows = {('q0', s): (P, [2, 3]) for s in range(3)}
        write_ids(self.w / 'a', rows)
        write_ids(self.w / 'b', rows)
        r = self.AC.compare('same', self.w / 'a', self.w / 'b')
        self.assertEqual((r['identical'], r['parted'], r['part_median'], r['parted_at_token_0']), (3, 0, None, 0))
        self.assertIn('median -', self.AC.brief(r))

    def test_the_first_answer_in_file_order_is_reported(self):
        P = [1]
        write_ids(self.w / 'a', {('q9', 0): (P, [2, 3, 4]), ('q1', 0): (P, [5])})   # q9 ran first (file order), not sorted first
        write_ids(self.w / 'b', {('q1', 0): (P, [5]), ('q9', 0): (P, [2, 7, 4])})
        r = self.AC.compare('f', self.w / 'a', self.w / 'b')
        self.assertEqual((r['first_key'], r['first_part']), ('q9#0', 1))
        self.assertIn('first q9#0 parts at 1', self.AC.brief(r))

    def test_the_command_line_reads_pairs_and_writes_json(self):
        P = [1]
        write_ids(self.w / 'a', {('q0', 0): (P, [2, 3])})
        write_ids(self.w / 'b', {('q0', 0): (P, [2, 4])})
        out = self.w / 'o.json'
        p = subprocess.run([sys.executable, str(LANTA / 'aa_compare.py'), '--pair', 'x', str(self.w / 'a'), str(self.w / 'b'),
                            '--out', str(out)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('x: compared 1 (1 q), identical 0, parted 1, median 1', p.stdout)
        self.assertEqual(json.loads(out.read_text(encoding='utf-8'))[0]['parted'], 1)

    def test_it_parses_as_python_3_6_and_opens_no_record(self):
        import ast
        src = (LANTA / 'aa_compare.py').read_text(encoding='utf-8')
        ast.parse(src, feature_version=(3, 6))
        for bad in ('quantiles', 'missing_ok', 'records.json', 'triage', 'verdicts', 'inflight', ':='):
            self.assertNotIn(bad, src, bad)


class Parting(unittest.TestCase):
    """The parting point of two token streams (ERRATA MR-77, PB-48): two identical streams have none, so they are counted apart and
    left out of the median and of "acts at or before the parting point"; a strict prefix parts at its own end (as aa_compare.py).
    scripts/lanta/replicate_parting.py and scripts/pc/bed4_parting.py."""
    def setUp(self):
        self.w = Path(tempfile.mkdtemp(prefix='lantapt'))
        import replicate_parting
        sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
        import bed4_parting
        self.RP, self.BP = replicate_parting, bed4_parting

    def tearDown(self):
        shutil.rmtree(self.w, ignore_errors=True)

    def test_part_has_no_point_for_identical_streams(self):
        for part in (self.RP.part, self.BP.part):
            self.assertIsNone(part([1, 2, 3], [1, 2, 3]))
            self.assertIsNone(part([], []))
            self.assertEqual(part([1, 2, 3], [1, 9, 3]), 1)
            self.assertEqual(part([5], [6]), 0)
            self.assertEqual(part([1, 2], [1, 2, 3]), 2)   # a strict prefix parts at its own end

    def test_bed4_summary_counts_identical_apart(self):
        a = {('q0', 0): [1, 2, 3, 4, 5, 6, 7, 8, 9], ('q1', 0): [1, 2, 3], ('q2', 0): [4, 4], ('q3', 0): [7, 8, 9, 9]}
        b = {('q0', 0): [1, 2, 3, 4, 5, 6, 7, 8, 9], ('q1', 0): [1, 0, 3], ('q2', 0): [5, 4], ('q3', 0): [7, 8, 9, 1]}
        s = self.BP.summary(a, b)
        self.assertEqual((s['pairs'], s['identical'], s['parted']), (4, 1, 3))
        self.assertEqual((s['median'], s['min'], s['max']), (1, 0, 3))   # over 0, 1, 3; never the identical pair at its length 9
        self.assertIsNone(self.BP.summary({('q', 0): [1]}, {('q', 0): [1]})['median'])

    def run_pair(self):
        """Three pairs: one identical with an act in it, one parting at 2 with an act at 1, one parting at 0 with an act at 5."""
        P = [1, 2]
        streams = {('q0', 0): ([3, 4, 5, 6], [3, 4, 5, 6]), ('q1', 0): ([3, 4, 5, 6], [3, 4, 9, 6]), ('q2', 0): ([7, 7], [8, 7])}
        acts = {('q0', 0): [dict(kind='loop close', at=2)], ('q1', 0): [dict(kind='loop close', at=1)],
                ('q2', 0): [dict(kind='answer close', at=5)]}
        for side, j in (('control', 0), ('antiloop', 1)):
            d = self.w / side
            write_ids(d, {k: (P, v[j]) for k, v in streams.items()})
            recs = [dict(id=q, sample=s, finish='stop', right=True, tokens=4, answer_class='model_own',
                         events=acts[(q, s)] if side == 'antiloop' else []) for (q, s) in streams]
            (d / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
        ids = ['q0#0', 'q1#0', 'q2#0']
        blk = dict(rule=dict(arm_only_ids=ids, ref_only_ids=[]), corrected=dict(arm_only_ids=[], ref_only_ids=[]))
        (self.w / 'read-pair.json').write_text(json.dumps(dict(window=blk, all_samples=blk)), encoding='utf-8')
        return self.RP.read(self.w, window=(0, 0))

    def test_replicate_parting_leaves_identical_pairs_out(self):
        r = self.run_pair()
        pa = r['part_all_pairs']
        self.assertEqual((pa['n'], pa['identical'], pa['parted']), (3, 1, 2))
        self.assertEqual((pa['median'], pa['min'], pa['max']), (1, 0, 2))   # over 0 and 2; the identical pair is not at 4
        per = r['arm_only_window']['per_id']
        self.assertIsNone(per['q0#0']['part_at'])
        self.assertEqual(per['q0#0']['acts_before_part'], {})              # no parting point: no act "before" it
        self.assertEqual(per['q0#0']['acts_in_answer'], {'loop close': 1})
        self.assertEqual(per['q1#0']['acts_before_part'], {'loop close': 1})
        self.assertEqual(per['q2#0']['acts_before_part'], {})
        self.assertEqual(r['arm_only_window']['with_act_before_part'], 1)
        self.assertEqual(r['arm_only_window']['identical'], 1)


class Jobs(unittest.TestCase):
    def directives(self, name):
        sys.path.insert(0, str(ROOT / 'tools'))
        from test_lanta_scripts import directives
        return directives(LANTA / name)

    def test_the_job_asks_for_one_free_gpu_with_the_lead_signal(self):
        for name, wall in (('replicate-pair.sbatch', '03:00:00'), ('replicate-pair-long.sbatch', '08:00:00')):
            d = self.directives(name)
            self.assertEqual(d['-p'], 'gpu-limited', name)
            self.assertEqual(d['--gpus'], '1', name)
            self.assertEqual(d['-c'], '16', name)
            self.assertEqual(d['--signal'], 'B:TERM@300', name)
            self.assertEqual(d['-t'], wall, name)
        text = (LANTA / 'replicate-pair.sbatch').read_text(encoding='utf-8')
        for k in ('lanta_forward_term bash "$REPO/scripts/lanta/replicate-pair.sh" $MODE "$SPEC"', 'REP_DRY', 'SMOKE',
                  '. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh', 'umask 077', 'RP_PORT=$PORT',
                  'export RP_RESUME=$REP_RESUME'):
            self.assertIn(k, text)
        for name in ('replicate-pair-long.sbatch', 'replicate-pair-smoke.sbatch'):
            self.assertIn('exec bash "$REPO/scripts/lanta/replicate-pair.sbatch"', (LANTA / name).read_text(encoding='utf-8'), name)
        self.assertEqual(self.directives('replicate-pair-smoke.sbatch')['-t'], '01:00:00')

    def test_the_runner_has_no_pc_only_step(self):
        text = (LANTA / 'replicate-pair.sh').read_text(encoding='utf-8')
        code = '\n'.join(ln.split('#', 1)[0] for ln in text.splitlines())
        for bad in ('winpid', 'engine_lock', 'nvidia-smi -i', 'C:/', 'answer_check', 'MIP_EXPR_DEVICE=cuda', '$REPO/tools/igc/tir4b'):
            self.assertNotIn(bad, code, bad)
        self.assertIn('env -u MIP_EXPR_DEVICE', code)

    def test_setup_makes_a_tree_per_sha(self):
        text = (LANTA / 'setup.sh').read_text(encoding='utf-8')
        self.assertIn('SHA=${1:-$FROZEN}', text)
        self.assertIn('T=$W/run-${SHA:0:7}', text)
        self.assertIn('worktree add -q --detach "$T" "$SHA"', text)


if __name__ == '__main__':
    unittest.main()
