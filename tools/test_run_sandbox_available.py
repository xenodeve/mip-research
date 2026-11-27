"""scripts/colab/run_sandbox_available.sh: `bash -n`, and a dry run of every arm (with and without the channel) whose tir4b command
line is parsed by tir4b's own argparse (run() stubbed: nothing loads, nothing runs). No model, no server, no model code."""
import os
import shlex
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from tools.igc import tir4b

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'colab' / 'run_sandbox_available.sh'
BASH = shutil.which('bash')
ARMS = ('control', 'tool', 'fence', 'convention', 'convsys', 'forced', 'open')
BED2 = ('bx-control', 'bx-vcc', 'bx-wp-check', 'bx-wp-sentence', 'bx-conv')   # bed 2's arms (CHANNEL=1 only)
RECORD_ONLY = ['--channel', '--channel-port', '8095', '--stream-detect', '--unified-detect', '--loop-onset', '--sandbox-gate',
               '--exact-score']   # smoke_l4.PILOT_RECORD_ONLY's order (the stamp's sets), the service port beside --channel
OWN = {'control': [], 'tool': ['--sandbox-available', 'tool'], 'fence': ['--execute', '--sandbox-available', 'fence'],
       'convention': ['--write-convention', 'think'], 'convsys': ['--write-convention', 'system'],
       'forced': ['--execute', '--force-after', '512'],
       'open': ['--execute', '--sandbox-open', 'force'],   # session 3's last stage: model-written code, the fence alone (2026-11-26)
       'bx-control': [], 'bx-vcc': ['--verified-candidate-close'], 'bx-wp-check': ['--wrong-path', 'check'],
       'bx-wp-sentence': ['--wrong-path', 'sentence'],
       'bx-conv': ['--write-convention', 'think', '--verified-candidate-close', '--wrong-path', 'check']}


def dry(**env):
    e = dict(os.environ, DRY_RUN='1', PY=sys.executable)
    e.pop('FINAL_FLAGS', None)
    e.update(env)
    out = subprocess.run([BASH, str(SCRIPT)], env=e, capture_output=True, text=True, timeout=60)
    return out


def commands(text):
    got = {}
    for line in text.splitlines():
        if line.startswith('tir4b '):
            head, rest = line.split(':', 1)
            got[head.split()[1]] = shlex.split(rest)
    return got


@unittest.skipUnless(BASH, 'no bash')
class Script(unittest.TestCase):
    def test_syntax(self):
        r = subprocess.run([BASH, '-n', str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def parsed(self, argv):
        seen = {}
        with mock.patch.object(tir4b, 'run', side_effect=lambda a: seen.update(vars(a))):
            tir4b.main(argv)
        return seen

    def test_every_arm_parses_with_and_without_the_channel(self):
        for channel in ('0', '1'):
            r = dry(CHANNEL=channel, ARMS=' '.join(ARMS))
            self.assertEqual(r.returncode, 0, r.stderr)
            cmds = commands(r.stdout)
            self.assertEqual(set(cmds), set(ARMS))
            for arm, argv in cmds.items():
                with self.subTest(channel=channel, arm=arm):
                    self.assertEqual(argv[0], 'run')
                    want = (RECORD_ONLY if channel == '1' else ['--exact-score']) + OWN[arm]
                    self.assertEqual(argv[len(argv) - len(want):], want)
                    a = self.parsed(argv)
                    self.assertEqual(bool(a['channel']), channel == '1')
                    self.assertTrue(a['ids'] and a['exact_score'])
                    self.assertEqual(a['max_tokens'], 0)   # full context, never --max-tokens

    def test_the_arms_own_refusals_pass(self):
        """write_convention and sandbox_available accept each arm's flags as parsed (the checks run() makes at its first line)."""
        for arm in ARMS:
            argv = commands(dry(CHANNEL='1', ARMS=arm).stdout)[arm]
            a = self.parsed(argv)
            import argparse
            ns = argparse.Namespace(**a)
            tir4b.write_convention(ns)
            tir4b.sandbox_available(ns)
            if arm == 'open':   # --sandbox-open is a reader on the stream with --execute: accepted under the record-only set
                tir4b.stream_flags(ns)

    def test_channel_mode_one_arm_at_a_time_at_full_inflight(self):
        r = dry(CHANNEL='1', ARMS='control tool fence convention', INFLIGHT='8')
        self.assertIn('live=8 np=9', r.stdout)
        self.assertIn('srv=/content/mip-work/bin-mip/llama-server', r.stdout)
        self.assertIn('MIP_CHANNEL=127.0.0.1:8095 MIP_CHANNEL_SIGNALS=tokprob,cand MIP_CHANNEL_TOKPROB_K=4', r.stdout)
        for argv in commands(r.stdout).values():
            self.assertEqual(argv[argv.index('--live') + 1], '8')

    def test_shared_mode_splits_inflight(self):
        r = dry(CHANNEL='0', ARMS='control tool fence convention', INFLIGHT='8')
        self.assertIn('live=2 np=9', r.stdout)
        self.assertIn('(no MIP_CHANNEL)', r.stdout)

    def test_the_gate_runs_the_same_flags(self):
        """The integration gate's pilot sets (smoke_l4.pilot_flag_sets) are the script's arms less the harness's own flags."""
        import importlib.util
        spec = importlib.util.spec_from_file_location('smoke_l4_t', SCRIPT.with_name('smoke_l4.py'))
        smoke = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(smoke)
        harness = {'--model', '--server', '--rows', '--out', '--samples', '--seed', '--live', '--ids', '--channel-port', '--channel-tag'}
        cmds = commands(dry(CHANNEL='1', ARMS=' '.join(a for a, _ in smoke.PILOT_ARMS + smoke.BED2_ARMS)).stdout)
        whole = dict(smoke.PILOT_NOT_ON_PC)
        names = [n for n, _ in smoke.pilot_flag_sets()]
        self.assertEqual(names, [f'pilot-{a}' for a, _ in smoke.PILOT_ARMS] + [f'bed2-{a}' for a, _ in smoke.BED2_GATE])
        self.assertEqual(dict(smoke.BED2_ARMS)['bx-control'], dict(smoke.PILOT_ARMS)['control'])   # covered by pilot-control
        for name, flags in smoke.pilot_flag_sets():
            arm = name.split('-', 1)[1]
            argv = cmds[arm][1:]
            if arm in whole:   # best, best-route: the gate runs the arm less its fence (model code, VM only)
                self.assertEqual(sorted(shlex.split(whole[arm])),
                                 sorted([w for w in flags if w not in shlex.split(smoke.PILOT_RECORD_ONLY)]
                                        + shlex.split(smoke.BEST_VM)), name)
                flags = flags + shlex.split(smoke.BEST_VM)
            kept, k = [], 0
            while k < len(argv):
                if argv[k] in harness:
                    k += 1 if argv[k] == '--ids' else 2
                    continue
                kept.append(argv[k])
                k += 1
            self.assertEqual(sorted(kept), sorted(flags), name)
        self.assertEqual({a for a, _ in smoke.PILOT_ARMS} | {a for a, _ in smoke.PILOT_NOT_ON_PC},
                         {'control', 'tool', 'fence', 'convention', 'convsys', 'open', 'open-cr', 'best', 'best-route', 'stack'}
                         | {f'st-{n}' for n, _ in smoke.SINGLE_FLAGS})

    def test_best_is_the_stack_and_each_points_best_variant(self):
        """p5 (the developer's test plan, 2026-11-26): the stack (smoke_l4.STACK, its --channel --stream-detect from the record-only
        set) + --write-convention think + --execute --sandbox-available fence + --verified-candidate-close + --wrong-path check;
        best-route adds --system-route. Parsed by tir4b and passed through the refusals run() makes first. Refused without the
        channel."""
        import argparse
        import importlib.util
        spec = importlib.util.spec_from_file_location('smoke_l4_b', SCRIPT.with_name('smoke_l4.py'))
        smoke = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(smoke)
        stack = [w for w in shlex.split(smoke.STACK) if w not in ('--channel', '--stream-detect')]
        points = ['--write-convention', 'think', '--verified-candidate-close', '--wrong-path', 'check', '--execute',
                  '--sandbox-available', 'fence']
        cmds = commands(dry(CHANNEL='1', ARMS='best best-route').stdout)
        for arm, extra in (('best', []), ('best-route', ['--system-route'])):
            with self.subTest(arm=arm):
                argv = cmds[arm]
                want = RECORD_ONLY + stack + points + extra
                self.assertEqual(argv[len(argv) - len(want):], want)
                self.assertEqual(argv[argv.index('--live') + 1], '8')
                a = self.parsed(argv)
                ns = argparse.Namespace(**a)
                tir4b.write_convention(ns)
                tir4b.sandbox_available(ns)
                tir4b.stream_flags(ns)
                self.assertEqual((ns.write_convention, ns.sandbox_available, ns.wrong_path), ('think', 'fence', 'check'))
                self.assertTrue(ns.verified_candidate_close and ns.execute and ns.inline_calc and ns.loop_close)
                self.assertEqual(bool(ns.system_route), arm == 'best-route')
                self.assertEqual(ns.system, tir4b.AVAILABLE_FENCE)
        self.assertEqual(dry(CHANNEL='0', ARMS='best').returncode, 3)

    def test_bed2_arms_parse_and_pass_the_refusals(self):
        import argparse
        r = dry(CHANNEL='1', ARMS=' '.join(BED2), ROWS_BED2='/content/bed2.jsonl')
        self.assertEqual(r.returncode, 0, r.stderr)
        for arm, argv in commands(r.stdout).items():
            with self.subTest(arm=arm):
                self.assertEqual(argv[argv.index('--rows') + 1], '/content/sandbox-rows/pilot.jsonl')   # one arm at a time: ROWS
                want = RECORD_ONLY + OWN[arm]
                self.assertEqual(argv[len(argv) - len(want):], want)
                ns = argparse.Namespace(**self.parsed(argv))
                tir4b.write_convention(ns)
                tir4b.sandbox_available(ns)
                tir4b.stream_flags(ns)
        self.assertEqual(dry(CHANNEL='0', ARMS='bx-vcc').returncode, 3)

    def test_concurrent_mode(self):
        """CONCURRENT=1 (2026-11-27): one server for every arm; each arm its own service port, tag, out folder and rows (bed 2's
        for bx-*); the live counts from LIVE_EACH or the slot rule; np their sum + 1."""
        import argparse
        import json
        import sys
        import tempfile
        spec = dict(arms=[dict(arm=a, group='pilot', answers=20, tokens_mid=5000, tokens_p90=10000) for a in ('control', 'best', 'open')]
                    + [dict(arm=a, group='bed2', answers=40, tokens_mid=9000, tokens_p90=17800) for a in BED2],
                    prompt_tokens=600, ctx_min=524288, ctx_step=65536, fallback_np=16, within=0.1, candidates=[8, 16, 32])
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'arms.json'
            f.write_text(json.dumps(spec), encoding='utf-8')
            arms = 'control best open ' + ' '.join(BED2)
            r = dry(CHANNEL='1', CONCURRENT='1', ARMS=arms, ARMS_FILE=str(f), SLOTS=str(Path(d) / 'none.json'), PY=sys.executable,
                    ARM_BUDGET_MIN='150')
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('np=14', r.stdout)   # the fallback 16: the pilot's three at one each, bed 2's five at two (the longer arms): 3 x 1 + 5 x 2 + 1
            self.assertIn('fallback_np', r.stdout)
            cmds = commands(r.stdout)
            self.assertEqual(set(cmds), set(arms.split()))
            ports, outs = set(), set()
            for arm, argv in cmds.items():
                with self.subTest(arm=arm):
                    self.assertEqual(argv[argv.index('--channel-tag') + 1], arm)
                    ports.add(argv[argv.index('--channel-port') + 1])
                    outs.add(argv[argv.index('--out') + 1])
                    self.assertEqual(argv[argv.index('--rows') + 1],
                                     '/content/bed2.jsonl' if arm.startswith('bx-') else '/content/sandbox-rows/pilot.jsonl')
                    ns = argparse.Namespace(**self.parsed(argv))
                    tir4b.write_convention(ns)
                    tir4b.sandbox_available(ns)
                    tir4b.stream_flags(ns)
                    self.assertTrue(ns.channel and ns.stream_detect and ns.sandbox_gate)
            self.assertEqual(len(ports), len(cmds))
            self.assertEqual(len(outs), len(cmds))
            self.assertNotIn('8095', ports)   # the mux's
            r = dry(CHANNEL='1', CONCURRENT='1', ARMS='control convention', LIVE_EACH='2', PY=sys.executable)
            self.assertIn('live=4 np=5', r.stdout)
            self.assertEqual(dry(CHANNEL='0', CONCURRENT='1', ARMS='control').returncode, 3)

    def test_unknown_arm_refused(self):
        r = dry(ARMS='control hinted')
        self.assertEqual(r.returncode, 3)


def load_smoke():
    import importlib.util
    spec = importlib.util.spec_from_file_location('smoke_l4_every', SCRIPT.with_name('smoke_l4.py'))
    smoke = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(smoke)
    return smoke


def load_colab(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(f'{name}_t', SCRIPT.with_name(f'{name}.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parsed_args(argv):
    import argparse
    seen = {}
    with mock.patch.object(tir4b, 'run', side_effect=lambda a: seen.update(vars(a))):
        tir4b.main(argv)
    return argparse.Namespace(**seen)


@unittest.skipUnless(BASH, 'no bash')
class EveryArm(unittest.TestCase):
    """2026-11-27: every arm of session 3, its flags from one source (smoke_l4.arm_table), each through tir4b's refusals, and the
    per-arm stamp check (scripts/colab/arm_stamp.py) refusing and accepting."""

    @classmethod
    def setUpClass(cls):
        import json
        import tempfile
        cls.smoke = load_smoke()
        cls.stamp_mod = load_colab('arm_stamp')
        cls.tmp = tempfile.TemporaryDirectory()
        cls.final = Path(cls.tmp.name) / 'final.json'
        # the largest combination select_best.py can choose (every point's adoptable variant with the most software in it)
        cls.final.write_text(json.dumps(dict(flags=load_colab('select_best').largest_combination())), encoding='utf-8')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def table(self):
        return self.smoke.arm_table(dict(FINAL_FLAGS=str(self.final)))

    def session_arms(self):
        return [a for a in self.table() if a not in dict(self.smoke.NOT_RUN)]

    def test_the_launcher_map_is_smoke_l4s_table(self):
        """Every arm's dry-run command, less the harness's own flags, is the record-only set + the table's flags, in that order."""
        table = self.table()
        r = dry(CHANNEL='1', CONCURRENT='1', LIVE_EACH='1', ARMS=' '.join(self.session_arms()), FINAL_FLAGS=str(self.final))
        self.assertEqual(r.returncode, 0, r.stderr)
        cmds = commands(r.stdout)
        self.assertEqual(set(cmds), set(self.session_arms()))
        for arm, argv in cmds.items():
            with self.subTest(arm=arm):
                got = self.stamp_mod.arm_flags(['python3', 'tools/igc/tir4b.py'] + argv)
                self.assertEqual(got, shlex.split(self.smoke.PILOT_RECORD_ONLY) + table[arm])
        self.assertEqual(dry(CHANNEL='1', ARMS='final').returncode, 3)   # no FINAL_FLAGS: refused, not run with no flags

    def test_every_arm_passes_tir4b_refusals(self):
        r = dry(CHANNEL='1', CONCURRENT='1', LIVE_EACH='1', ARMS=' '.join(self.session_arms()), FINAL_FLAGS=str(self.final))
        for arm, argv in commands(r.stdout).items():
            with self.subTest(arm=arm):
                ns = parsed_args(argv)
                tir4b.write_convention(ns)
                tir4b.sandbox_available(ns)
                tir4b.flag_checks(ns)
                self.assertTrue(ns.channel and ns.exact_score and ns.ids)
                self.assertEqual(ns.max_tokens, 0)

    def test_new_arms_flags(self):
        t, stack = self.table(), shlex.split(self.smoke.BEST_STACK)
        self.assertEqual(t['stack'], stack)
        self.assertEqual(t['bx-stack'], stack)
        self.assertEqual(t['st-closing-line'], stack + ['--closing-line'])
        self.assertIn('--loop-close', stack)   # --closing-line needs it
        self.assertEqual(t['st-two-eval'], stack + ['--two-evaluators', 'strict'])
        self.assertEqual(t['open-cr'], ['--execute', '--sandbox-open', 'force', '--close-repeat', '2'])
        self.assertEqual(t['bx-best'], stack + ['--write-convention', 'think', '--verified-candidate-close', '--wrong-path', 'check'])
        self.assertEqual(t['bx-best-route'], t['bx-best'] + ['--system-route'])
        self.assertEqual(t['bx-stack-all'], stack + [w for _, f in self.smoke.SINGLE_FLAGS for w in f.split()])
        self.assertEqual((t['bx-wp-silent'], t['bx-wp-fact'], t['bx-route'], t['bx-vclose']),
                         (['--wrong-path', 'silent'], ['--wrong-path', 'fact'], ['--system-route'], stack + ['--verified-close']))
        self.assertEqual(t['final-control'], [])
        self.assertNotIn('--execute', t['bx-best'] + t['bx-stack-all'])   # bed 2 runs no model code
        for arm in t:   # every model-code arm is VM only
            if '--execute' in t[arm] or '--sandbox-available' in t[arm]:
                self.assertTrue(arm in self.smoke.VM_ONLY or arm in self.smoke.FINAL_ARMS or arm in dict(self.smoke.NOT_RUN), arm)

    def test_gate_sets_are_not_duplicated(self):
        names = [n for n, _ in self.smoke.pilot_flag_sets()]
        flags = [tuple(f) for _, f in self.smoke.pilot_flag_sets()]
        self.assertEqual(len(set(flags)), len(flags), names)
        for arm in ('stack', 'best', 'best-route') + tuple(f'st-{n}' for n, _ in self.smoke.SINGLE_FLAGS):
            self.assertIn(f'pilot-{arm}', names)
        for arm in ('bx-wp-silent', 'bx-wp-fact', 'bx-route', 'bx-stack-all'):
            self.assertIn(f'bed2-{arm}', names)
        for arm in ('bx-control', 'bx-stack', 'bx-best', 'bx-best-route', 'bx-vclose'):   # the same flags as a pilot set
            self.assertNotIn(f'bed2-{arm}', names)

    # ---- the per-arm stamp check --------------------------------------------------------------------------------------------
    def make_repo(self, drop=(), dirty=False, skipped=()):
        import tempfile
        from tools.igc import preflight_stamp
        d = Path(tempfile.mkdtemp(dir=self.tmp.name))
        (d / 'BUNDLE_COMMIT').write_text('c0ffee\n', encoding='utf-8')
        commit = preflight_stamp.commit_of(d)
        base = shlex.split(self.smoke.STACK)
        sets = [('base', base)] + [(n, f) for n, f in self.smoke.pilot_flag_sets() if n not in drop]
        preflight_stamp.write(preflight_stamp.stamp_path(d), commit, base, list(skipped), dirty=dirty, flag_sets=sets)
        return d

    def stamped(self, repo, arms, **env):
        return dry(CHANNEL='1', CONCURRENT='1', LIVE_EACH='1', ARMS=arms, STAMP_CHECK='1', REPO=str(repo), **env)

    def test_stamp_accepts_every_session_arm(self):
        repo = self.make_repo()
        r = self.stamped(repo, ' '.join(self.session_arms()), FINAL_FLAGS=str(self.final))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.count('stamp ok:'), len(self.session_arms()))
        self.assertIn('PC part stamped', r.stdout)

    def test_stamp_refuses_an_unstamped_arm(self):
        repo = self.make_repo(drop=('pilot-st-loop-trim',))
        r = self.stamped(repo, 'control st-loop-trim')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn('st-loop-trim', r.stderr)
        self.assertNotIn('tir4b st-loop-trim:', r.stdout)   # nothing printed or started after a refusal

    def test_stamp_refuses_a_vm_arm_whose_pc_part_is_not_stamped(self):
        repo = self.make_repo(drop=('pilot-best',))
        self.assertEqual(self.stamped(repo, 'best').returncode, 5)
        self.assertEqual(self.stamped(repo, 'open-cr fence tool open').returncode, 0)   # their PC part is control's

    def test_stamp_refuses_a_dirty_or_skipped_stamp(self):
        self.assertEqual(self.stamped(self.make_repo(dirty=True), 'control').returncode, 5)
        self.assertEqual(self.stamped(self.make_repo(skipped=('b1 shim harness',)), 'control').returncode, 5)
        self.assertEqual(self.stamped(self.make_repo(dirty=True), 'final', FINAL_FLAGS=str(self.final)).returncode, 5)

    def test_stamp_final_needs_every_flag_stamped(self):
        import json
        repo = self.make_repo()
        bad = Path(self.tmp.name) / 'final-bad.json'
        bad.write_text(json.dumps(dict(flags=shlex.split(self.smoke.BEST_STACK) + ['--loop-block'])), encoding='utf-8')
        r = self.stamped(repo, 'final', FINAL_FLAGS=str(bad))
        self.assertEqual(r.returncode, 5)
        self.assertIn('--loop-block', r.stderr)
        bad.write_text(json.dumps(dict(flags=['--answer-rewind', '3'])), encoding='utf-8')   # a value no stamped set holds
        self.assertEqual(self.stamped(repo, 'bx-final', FINAL_FLAGS=str(bad)).returncode, 5)
        self.assertEqual(self.stamped(repo, 'final bx-final final-control bx-final-control', FINAL_FLAGS=str(self.final)).returncode, 0)

    def test_no_stamp_check_override_warns(self):
        repo = self.make_repo(drop=('pilot-control',))
        r = self.stamped(repo, 'control', NO_STAMP_CHECK='1')
        self.assertEqual(r.returncode, 0)
        self.assertIn('WITHOUT the per-arm stamp check', r.stderr)
        self.assertEqual(self.stamped(repo, 'control').returncode, 5)

    def test_arm_flags_strips_only_the_harness(self):
        cmd = ['python3', '-u', 'tools/igc/tir4b.py', 'run', '--model', 'm', '--server', 's', '--rows', 'r', '--out', 'o', '--samples', '2',
               '--seed', '1', '--live', '1', '--ids', '--channel', '--channel-port', '8096', '--channel-tag', 'x', '--answer-rewind', '2']
        self.assertEqual(self.stamp_mod.arm_flags(cmd), ['--channel', '--answer-rewind', '2'])
        self.assertEqual(self.stamp_mod.units(['--a', '--b', '2', '--c', 'x', 'y']), [('--a',), ('--b', '2'), ('--c', 'x', 'y')])


if __name__ == '__main__':
    unittest.main()
