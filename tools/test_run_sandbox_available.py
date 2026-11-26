"""scripts/colab/run_sandbox_available.sh: `bash -n`, and a dry run of every arm (with and without the channel) whose tir4b command
line is parsed by tir4b's own argparse (run() stubbed: nothing loads, nothing runs). No model, no server, no model code."""
import os
import shlex
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from tools.igc import tir4b

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'colab' / 'run_sandbox_available.sh'
BASH = shutil.which('bash')
ARMS = ('control', 'tool', 'fence', 'convention', 'convsys', 'forced', 'open')
BED2 = ('bx-control', 'bx-vcc', 'bx-wp-check', 'bx-wp-sentence', 'bx-conv')   # bed 2's arms (CHANNEL=1 only)
RECORD_ONLY = ['--channel', '--channel-port', '8095', '--stream-detect', '--unified-detect', '--loop-onset', '--sandbox-gate']
OWN = {'control': [], 'tool': ['--sandbox-available', 'tool'], 'fence': ['--execute', '--sandbox-available', 'fence'],
       'convention': ['--write-convention', 'think'], 'convsys': ['--write-convention', 'system'],
       'forced': ['--execute', '--force-after', '512'],
       'open': ['--execute', '--sandbox-open', 'force'],   # session 3's last stage: model-written code, the fence alone (2026-11-26)
       'bx-control': [], 'bx-vcc': ['--verified-candidate-close'], 'bx-wp-check': ['--wrong-path', 'check'],
       'bx-wp-sentence': ['--wrong-path', 'sentence'],
       'bx-conv': ['--write-convention', 'think', '--verified-candidate-close', '--wrong-path', 'check']}


def dry(**env):
    e = dict(os.environ, DRY_RUN='1', **env)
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
                    want = (RECORD_ONLY if channel == '1' else []) + OWN[arm]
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
        harness = {'--model', '--server', '--rows', '--out', '--samples', '--seed', '--live', '--ids', '--channel-port'}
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
                         {'control', 'tool', 'fence', 'convention', 'convsys', 'open', 'best', 'best-route'})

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


if __name__ == '__main__':
    unittest.main()
