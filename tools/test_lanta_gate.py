"""scripts/lanta/integration-gate.sbatch and scripts/lanta/gate_stamp_label.py: the integration gate (scripts/pc/integration_gate.py) of a
per-SHA tree run on LANTA, its stamp labelled so it is never taken for a PC stamp. Hermetic: no Slurm, no LANTA, no gate run; the stamps
are synthetic. Checked: the job asks for a free CPU partition and the lead TERM, runs the TREE's own gate (the stamp names the tree's
commit) with --out and --stamp under the run folder, never --fresh, never sets the throwaway box unless asked at submit; the label step
adds the LANTA fields and changes no field the gate wrote, refuses a stamp of another commit, a dirty one or one already labelled; a
labelled stamp with no skip is still a complete pass (preflight_stamp.complete); py4f_fork.sh's own stamp line accepts the labelled stamp
when code-check-ban-read-antiloop passed and refuses it when that set was skipped."""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANTA = ROOT / 'scripts' / 'lanta'
SBATCH = LANTA / 'integration-gate.sbatch'
BASH = shutil.which('bash')
SHA = 'a0b0a02' + '0' * 33


def _label_mod():
    spec = importlib.util.spec_from_file_location('gate_stamp_label', LANTA / 'gate_stamp_label.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _raw_stamp(code_status='pass', skipped=(), commit=SHA, dirty=False):
    from tools.igc import preflight_stamp
    d = Path(tempfile.mkdtemp())
    base = ['--loop-close', '--answer-close']
    sets = [('base', base), ('code-check-ban-read-antiloop', base + ['--code-check', '--code-ban-read'])]
    preflight_stamp.write(d / 'raw.json', commit, base, list(skipped), dirty=dirty, flag_sets=sets,
                          extra=dict(seconds=10, gate='scripts/pc/integration_gate.py', notes=[],
                                     modules={'code-check-ban-read-antiloop': dict(status=code_status, exercise={}, detail=None)}))
    return d


class Directives(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / 'tools'))
        from test_lanta_scripts import directives
        self.d = directives(SBATCH)
        self.text = SBATCH.read_text(encoding='utf-8')
        self.code = '\n'.join(ln.split('#', 1)[0] for ln in self.text.splitlines() if not ln.lstrip().startswith('#'))

    def test_a_free_cpu_partition_with_the_lead_term(self):
        self.assertEqual(self.d['-p'], 'compute-limited')   # the gate runs against the fake server: no engine, no GPU
        self.assertNotIn('--gpus', self.d)
        self.assertEqual(self.d['-A'], 'pc701123')
        self.assertEqual(self.d['-c'], '16')
        self.assertEqual(self.d['--signal'], 'B:TERM@300')
        h, m, s = map(int, self.d['-t'].split(':'))
        self.assertTrue(3 * 3600 <= h * 3600 + m * 60 + s <= 24 * 3600, self.d['-t'])   # the PC's 7,539 s with margin, inside 1 day
        self.assertTrue(self.d['-o'].startswith('/project/pc701123-mipdkv/mip/runs/slurm/'))
        self.assertIn('. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh', self.text)
        self.assertIn('umask 077', self.text)

    def test_the_trees_own_gate_writes_outside_the_tree_and_resumes(self):
        self.assertIn('lanta_forward_term', self.code)
        self.assertRegex(self.code, r'"\$T/scripts/pc/integration_gate\.py"')
        self.assertNotIn('$REPO/scripts/pc/integration_gate.py', self.code)
        for opt in ('--out "$OUT/gate"', '--stamp "$RAW"', '--llama-dir "$PIN"', '--harness "$HB/shim_harness"', '--tok "$TOKDIR"'):
            self.assertIn(opt, self.code)
        self.assertNotIn('--fresh', self.code)
        self.assertNotIn('--patch-verified', self.code)
        self.assertRegex(self.code, r'OUT=\$RUNS/q3-gate-\$\{SHA:0:7\}')   # per SHA, not per job: a resubmit resumes passed sets
        self.assertIn('gate_stamp_label.py', self.code)

    def test_the_smoke_mode_runs_named_sets_into_the_same_folder_and_writes_no_stamp(self):
        self.assertIn('--only $GATE_ONLY', self.code)
        self.assertRegex(self.code, r'if \[ -n "\$\{GATE_ONLY:-\}" \]')
        self.assertIn('gate_stamp_label.py" --probe "$T"', self.code)
        self.assertRegex(self.code, r'unavailable\*\) fail')

    def test_the_box_is_the_built_bwrap_and_the_pcs_python(self):
        self.assertIn('export PATH="$BWRAP_DIR/bin:$PATH"', self.code)
        self.assertIn('export MIP_BOX_PYTHON=', self.code)
        self.assertIn('--want-python "$GATE_BOX_PY_WANT"', self.code)
        self.assertRegex(self.code, r'GATE_BOX_PY_WANT=\$\{GATE_BOX_PY_WANT:-3\.11\.9\}')
        self.assertIn('--box-bwrap "$BWRAP_USED"', self.code)
        self.assertIn('--box-python "$MIP_BOX_PYTHON"', self.code)

    def test_no_cuda_and_the_throwaway_box_only_when_asked(self):
        self.assertNotRegex(self.code, r'MIP_EXPR_DEVICE=cuda')
        self.assertIn('unset MIP_EXPR_DEVICE', self.code)
        lines = [ln for ln in self.code.splitlines() if 'STRATA_SANDBOX_THROWAWAY=1' in ln]
        self.assertEqual(len(lines), 1, lines)
        self.assertIn('GATE_BOX_THROWAWAY', lines[0])

    @unittest.skipUnless(BASH, 'no bash')
    def test_parses(self):
        self.assertNotIn(b'\r\n', SBATCH.read_bytes())
        p = subprocess.run([BASH, '-n', SBATCH.as_posix()], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)


class Label(unittest.TestCase):
    def setUp(self):
        self.m = _label_mod()

    def run_label(self, d, *extra, partition='compute-limited'):
        return self.m.main(['--raw', str(d / 'raw.json'), '--out', str(d / 'q3.json'), '--sha', SHA, '--partition', partition,
                            '--job', '123', '--node', 'lanta-c-001', '--box-backend', 'none (throwaway)', *extra])

    def test_the_label_names_what_ran_and_changes_no_gate_field(self):
        d = _raw_stamp()
        self.assertEqual(self.run_label(d), 0)
        raw = json.loads((d / 'raw.json').read_text(encoding='utf-8'))
        got = json.loads((d / 'q3.json').read_text(encoding='utf-8'))
        for k, v in raw.items():
            self.assertEqual(got[k], v, k)
        self.assertEqual(got['env'], 'integration gate, fake server, CPU · LANTA compute-limited')
        self.assertEqual(got['lanta'], dict(job='123', node='lanta-c-001', partition='compute-limited', box_backend='none (throwaway)',
                                            expr_device='fraction', box_bwrap=None, box_python=None))
        self.assertEqual(self.m.env_label('gpu-limited'), 'integration gate, fake server, CPU · LANTA A100')

    def test_a_labelled_stamp_with_no_skip_is_still_a_complete_pass(self):
        from tools.igc import preflight_stamp
        d = _raw_stamp()
        self.assertEqual(self.run_label(d), 0)
        ok, why = preflight_stamp.complete(d / 'q3.json', SHA)
        self.assertTrue(ok, why)

    def test_refused_another_commit_dirty_or_already_labelled(self):
        self.assertEqual(self.run_label(_raw_stamp(commit='b' * 40)), 1)
        self.assertEqual(self.run_label(_raw_stamp(dirty=True)), 1)
        d = _raw_stamp()
        self.assertEqual(self.run_label(d), 0)
        (d / 'raw.json').write_bytes((d / 'q3.json').read_bytes())
        self.assertEqual(self.run_label(d), 1)

    def test_a_skip_is_kept_in_the_stamp_never_dropped(self):
        d = _raw_stamp(code_status='skipped', skipped=['flags code-check-ban-read-antiloop'])
        self.assertEqual(self.run_label(d), 2)   # labelled as it is, and the job fails: a skipped step is not passed
        got = json.loads((d / 'q3.json').read_text(encoding='utf-8'))
        self.assertEqual(got['skipped'], ['flags code-check-ban-read-antiloop'])

    def test_backend_of_the_isolation_report(self):
        rep = lambda bw, none: {'appcontainer': (False, 'x'), 'mxc': (False, 'x'), 'bubblewrap': bw, 'none': none}
        self.assertEqual(self.m.backend_of(rep((True, ''), (True, ''))), 'bubblewrap')
        self.assertEqual(self.m.backend_of(rep((False, 'bwrap is not installed'), (True, ''))), 'none (throwaway)')
        self.assertEqual(self.m.backend_of(rep((False, 'bwrap is not installed'), (False, 'needs it'))), 'unavailable')

    def test_the_probe_runs_the_boxs_python_or_says_why_not(self):
        class R:
            def __init__(self, code, out=b'', err=b''):
                self.exit_code, self.stdout, self.stderr, self.killed = code, out, err, None

        class Box:
            def __init__(self, r):
                self.r, self.argv, self.killed = r, None, False

            def run(self, argv, timeout=None):
                self.argv = argv
                return self.r

            def kill(self):
                self.killed = True

        rep = {'bubblewrap': (False, 'bwrap is not installed'), 'none': (True, '')}
        box = Box(R(0, b'3.6.15\n'))
        self.assertEqual(self.m.probe_with(rep, lambda: box), 'none (throwaway), python 3.6.15')
        self.assertEqual(box.argv[:3], ['python', '-I', '-B'])   # as py1_oracle.Runner runs its programs
        self.assertTrue(box.killed)
        self.assertRegex(self.m.probe_with(rep, lambda: Box(R(127, b'', b'python: not found'))),
                         r'^unavailable: none \(throwaway\) started but its python did not run \(exit 127')

        def refuse():
            raise RuntimeError('bwrap did not start')
        self.assertRegex(self.m.probe_with({'bubblewrap': (True, ''), 'none': (False, 'x')}, refuse),
                         r'^unavailable: bubblewrap did not start')
        self.assertEqual(self.m.probe_with({'bubblewrap': (False, 'x'), 'none': (False, 'x')}, refuse), 'unavailable')

    def test_the_probe_refuses_a_box_python_that_is_not_the_pcs(self):
        class R:
            exit_code, stderr, killed = 0, b'', None

            def __init__(self, out):
                self.stdout = out

        class Box:
            def __init__(self, out):
                self.out = out

            def run(self, argv, timeout=None):
                return R(self.out)

            def kill(self):
                pass

        rep = {'bubblewrap': (True, ''), 'none': (False, 'x')}
        self.assertEqual(self.m.probe_with(rep, lambda: Box(b'3.11.9\n'), want='3.11.9'), 'bubblewrap, python 3.11.9')
        self.assertEqual(self.m.probe_with(rep, lambda: Box(b'3.6.15\n'), want='3.11.9'),
                         'unavailable: bubblewrap runs python 3.6.15, not 3.11.9 (MIP_BOX_PYTHON)')
        self.assertEqual(self.m.probe_with(rep, lambda: Box(b'3.6.15\n')), 'bubblewrap, python 3.6.15')   # no want: as before

    def test_the_label_records_the_bwrap_and_the_box_python(self):
        d = _raw_stamp()
        self.assertEqual(self.run_label(d, '--box-bwrap', '/p/opt/bwrap/bin/bwrap (bubblewrap 0.13.1)', '--box-python',
                                        '/p/opt/boxpy/bin/python'), 0)
        got = json.loads((d / 'q3.json').read_text(encoding='utf-8'))['lanta']
        self.assertEqual(got['box_bwrap'], '/p/opt/bwrap/bin/bwrap (bubblewrap 0.13.1)')
        self.assertEqual(got['box_python'], '/p/opt/boxpy/bin/python')


@unittest.skipUnless(BASH, 'no bash')
class BuildBwrap(unittest.TestCase):
    """scripts/lanta/build-bwrap.sh: the sha256 is the caller's, never in the file; a finished build is left as it is."""
    SCRIPT = LANTA / 'build-bwrap.sh'

    def run_it(self, *args, mip=None):
        import os
        env = dict(os.environ, LANTA_MIP=str(mip or tempfile.mkdtemp()))
        env.pop('SLURM_JOB_ID', None)
        return subprocess.run([BASH, self.SCRIPT.as_posix(), *args], capture_output=True, text=True, env=env)

    def test_refused_without_a_sha256(self):
        for args in ((), ('abc',), ('A' * 64,), ('a' * 63,)):
            p = self.run_it(*args)
            self.assertEqual(p.returncode, 2, (args, p.stdout))
            self.assertIn('refused', p.stdout)

    def test_the_version_and_url_are_pinned_and_no_sha_is_written_in(self):
        text = self.SCRIPT.read_text(encoding='utf-8')
        self.assertIn('VER=0.13.1', text)
        self.assertIn('URL=https://github.com/containers/bubblewrap/releases/download/v$VER/bubblewrap-$VER.tar.xz', text)
        self.assertNotRegex(text, r'[0-9a-f]{64}')
        self.assertNotIn(b'\r\n', self.SCRIPT.read_bytes())

    def test_a_finished_build_of_this_version_and_sha_is_left_as_it_is(self):
        mip = Path(tempfile.mkdtemp())
        b = mip / 'opt' / 'bwrap' / 'bin'
        b.mkdir(parents=True)
        (b / 'bwrap').write_text('#!/bin/sh\necho bubblewrap 0.13.1\n', encoding='utf-8', newline='\n')
        (b / 'bwrap').chmod(0o755)
        sha = 'c' * 64
        (mip / 'opt' / 'bwrap' / '.mip-bwrap-ok').write_text(f'0.13.1 {sha}\n', encoding='utf-8', newline='\n')
        p = self.run_it(sha, mip=mip)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn('ok:', p.stdout)


class ForkReadsTheStamp(unittest.TestCase):
    """py4f_fork.sh's own line (read from the file, not copied) against the labelled stamp."""

    def fork_check(self, path):
        text = (ROOT / 'scripts' / 'pc' / 'py4f_fork.sh').read_text(encoding='utf-8')
        m = re.search(r'''python -c "(import json,sys; d=json.load\(open\(sys.argv\[1\]\)\); s=\(d.get\('modules'\) or \{\}\)'''
                      r'''\.get\('code-check-ban-read-antiloop'\) or \{\}; sys.exit\(0 if s.get\('status'\)=='pass' else 1\))"''', text)
        self.assertIsNotNone(m, 'py4f_fork.sh\'s stamp line changed: read it again')
        return subprocess.run([sys.executable, '-c', m.group(1), str(path)]).returncode

    def test_accepted_when_the_set_passed_refused_when_skipped(self):
        m = _label_mod()
        for status, want in (('pass', 0), ('skipped', 1)):
            d = _raw_stamp(code_status=status, skipped=[] if status == 'pass' else ['flags code-check-ban-read-antiloop'])
            self.assertEqual(m.main(['--raw', str(d / 'raw.json'), '--out', str(d / 'q3.json'), '--sha', SHA, '--partition',
                                     'compute-limited', '--job', '1', '--node', 'n', '--box-backend', 'bubblewrap']), 0 if want == 0 else 2)
            self.assertEqual(self.fork_check(d / 'q3.json'), want, status)


if __name__ == '__main__':
    unittest.main()
