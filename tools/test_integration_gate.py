"""The integration gate's own failure detection (scripts/pc/integration_gate.py, master plan T10): the skipped-step rule, the stamp's
flag sets and the launcher's check of them, each flag's exercise count, the determinism comparison, a failing flag set failing the
gate, the resume; and, with the tokenizer (MIP_TOK), a test double that puts back a fault met only when two flags of the day are on
together: the gate must pass each flag alone and fail the set that holds both (about four minutes).
  MIP_TOK=<dir with tokenizer.json> python -m unittest tools.test_integration_gate -v
"""
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GATE = load('integration_gate_t', ROOT / 'scripts' / 'pc' / 'integration_gate.py')
PF = GATE.PF


def git(*a):
    return subprocess.run(['git', *a], cwd=str(ROOT), capture_output=True, text=True).stdout.strip()


class SkippedStepRule(unittest.TestCase):
    def test_a_skipped_patch_step_fails_unless_verified_at_an_unchanged_commit(self):
        status, why = PF.patch_rule('skipped', 'skipped: no checkout')
        self.assertEqual(status, 'fail')
        self.assertIn('blocks the run', why)
        status, why = PF.patch_rule('skipped', 'skipped: no checkout', 'HEAD')   # third_party/ unchanged since HEAD
        self.assertEqual(status, 'pass')
        self.assertIn('--patch-verified HEAD', why)
        last = git('log', '-1', '--format=%H', '--', 'third_party/')   # the last change to third_party/: its parent is stale
        status, why = PF.patch_rule('skipped', 'skipped: no checkout', last + '~1')
        self.assertEqual(status, 'fail')
        self.assertIn('third_party/ changed', why)
        self.assertEqual(PF.patch_rule('fail', 'x', 'HEAD'), ('fail', 'x'))   # a real failure is never passed by the flag
        self.assertEqual(PF.patch_rule('pass', 'y'), ('pass', 'y'))


class FlagSets(unittest.TestCase):
    def setUp(self):
        self.old = dict(os.environ)
        os.environ.update(FLAGS='', EXTRA='')

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.old)

    def test_the_sets_come_from_the_launcher(self):
        sets = GATE.SMOKE.gate_flag_sets()
        names = [n for n, _ in sets]
        base = GATE.SMOKE.tir4b_flags()
        self.assertEqual(sets[0], ('base', base))
        self.assertEqual(names[-3:], ['all-route', 'all', 'antiloop'])
        self.assertEqual(len(sets), len(GATE.SMOKE.GATE_FLAGS) + 4)
        # antiloop: the loop acts on the record-only set, a set of its own (not on the stack), with no flag that puts a value
        anti = dict(sets)['antiloop']
        self.assertEqual(anti, GATE.SMOKE.PILOT_RECORD_ONLY.split() + GATE.SMOKE.ANTILOOP_ACTS.split())
        for f in ('--inline-calc', '--mathbackend', '--question-quote', '--approx-put', '--letter-count', '--question-line',
                  '--long-value', '--closed-equation', '--algorithm-track', '--repetend', '--steer-needed', '--loop-value',
                  '--closing-line', '--verified-close', '--exact-answer'):
            self.assertNotIn(f, anti)
        for f in ('--loop-close', '--answer-close', '--early-cycle', '--guard-progress', '--channel', '--stream-detect'):
            self.assertIn(f, anti)
        # --system-route answers the stored fixed-computation answers at once, so it runs alone and in an all-together set of its
        # own (where the gate exempts the passages it removes); `all` keeps every required passage and holds no route
        self.assertNotIn('--system-route', dict(sets)['all'])
        self.assertEqual(dict(sets)['all-route'], dict(sets)['all'] + ['--system-route'])
        for n, f in sets[1:-2]:
            self.assertEqual(f[:len(base)], base)
        alone = dict(sets)
        self.assertEqual(alone['two-evaluators-strict'][len(base):], ['--two-evaluators', 'strict'])
        together = alone['all'][len(base):]
        self.assertEqual(together.count('--two-evaluators'), 1)
        self.assertEqual(together[together.index('--two-evaluators') + 1], 'strict')
        for f in ('--stream-act', '--unified-detect', '--glued-equals', '--closing-line', '--relation-put'):
            self.assertIn(f, together)
            self.assertNotIn(f, base)

    def test_the_stamp_passes_every_set_run_and_no_other(self):
        from tools.igc import preflight_stamp as ps
        sets = GATE.SMOKE.gate_flag_sets()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'stamp.json'
            ps.write(p, 'abc', sets[0][1], ['b1 shim harness'], flag_sets=sets)
            self.assertFalse(ps.check(p, 'abc', sets[0][1])[0])   # G13: a skipped step is not passed, whatever the flag set
            ps.write(p, 'abc', sets[0][1], [], flag_sets=sets)
            for name, flags in sets:
                ok, note = ps.check(p, 'abc', flags)
                self.assertTrue(ok, name)
                self.assertIn(name, note)
            ok, why = ps.check(p, 'abc', sets[0][1] + ['--loop-block'])
            self.assertFalse(ok)
            self.assertIn('every flag set', why)


def rec(events, detect=None, **kw):
    return dict(dict(id='q', sample=0, right=True, answer_class='model_own', text='t', finish='stop', tokens=1, events=events,
                     detect=detect or {}, seconds=1.5), **kw)


class Exercise(unittest.TestCase):
    def run_dir(self, d, records, report=None):
        Path(d, 'records.json').write_text(json.dumps(records), encoding='utf-8')
        Path(d, 'report.json').write_text(json.dumps(report or dict(channel={}, detectors={})), encoding='utf-8')
        return d

    def test_each_flag_counts_only_its_own_event(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_dir(d, [rec([dict(kind='closing line'), dict(kind='steered value', what='relation value (equiv)'),
                                  dict(kind='loop close', cut_tokens=0), dict(kind='stream action', by='closed_equation')],
                                 detect={'= reader': {'two evaluators: agree': 3}})])
            flags = ['--closing-line', '--relation-put', '--suppress-wrong', '--loop-trim', '--two-evaluators', 'strict',
                     '--stream-act', '--closed-equation']
            ex = {f: c for f, (c, _) in GATE.exercise(flags, d, None).items()}
            self.assertEqual(ex, {'--closing-line': 1, '--relation-put': 1, '--suppress-wrong': 0, '--loop-trim': 0,
                                  '--two-evaluators': 3, '--stream-act': 0, '--closed-equation': 1})

    def test_describe_says_run_only_when_nothing_fired(self):
        res = dict(status='pass', seconds=3, exercise={'--loop-trim': dict(count=0, what='a trim')})
        self.assertIn('run only', GATE.describe(res, ['--loop-trim']))
        res['exercise']['--loop-trim']['count'] = 2
        self.assertIn('exercised (2 x a trim)', GATE.describe(res, ['--loop-trim']))


class Determinism(unittest.TestCase):
    def test_timing_is_ignored_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            for d, secs, text in ((a, 1.0, 'x = 4'), (b, 9.0, 'x = 4')):
                Path(d, 'records.json').write_text(json.dumps([rec([], seconds=secs, text=text)]), encoding='utf-8')
                Path(d, 'report.json').write_text(json.dumps(dict(seconds=secs, answers=1)), encoding='utf-8')
            self.assertEqual(GATE.compare_runs(a, b), [])
            Path(b, 'records.json').write_text(json.dumps([rec([], text='x = 5')]), encoding='utf-8')
            diffs = GATE.compare_runs(a, b)
            self.assertEqual(len(diffs), 1)
            self.assertIn('`text`', diffs[0])


class NoValueSet(unittest.TestCase):
    """smoke_l4.ANTILOOP (2026-12-02): the loop acts alone; the gate fails the set when its run steered any value, and does not require one."""

    def run_antiloop(self, events):
        seen = {}

        def fake_run(tok, out, answers, tir4b, live, flags, signals=None, required=None):
            seen['required'] = required
            run = Path(out) / 'run'
            run.mkdir(parents=True, exist_ok=True)
            Path(run, 'records.json').write_text(json.dumps([rec(events)]), encoding='utf-8')
            Path(run, 'report.json').write_text(json.dumps(dict(channel={}, detectors={})), encoding='utf-8')
            return 'pass', 'ok', flags

        class A:
            answers, fresh, tir4b, live, tok = ('x',), True, '', 1, '.'
        with tempfile.TemporaryDirectory() as d:
            res = GATE.run_set('antiloop', GATE.SMOKE.ANTILOOP.split(), A, 'abc', Path(d), fake_run)
        return res, seen['required']

    def test_a_steered_value_fails_the_set(self):
        res, required = self.run_antiloop([dict(kind='loop close'), dict(kind='steered value', what='inline value', done=True)])
        self.assertEqual(res['status'], 'fail')
        self.assertIn('steered value', res['detail'])
        self.assertNotIn('steered value', required)

    def test_loop_acts_alone_pass(self):
        res, required = self.run_antiloop([dict(kind='loop close'), dict(kind='answer close')])
        self.assertEqual(res['status'], 'pass')
        self.assertEqual(set(required), {'loop close', 'answer close'})


class GateFails(unittest.TestCase):
    """A flag set that fails fails the gate, writes no stamp, and a rerun resumes the sets already passed."""

    def test_one_failing_set_fails_the_gate_and_resume_skips_the_rest(self):
        calls = []

        def fake_run(tok, out, answers, tir4b, live, flags, signals=None):
            calls.append(Path(out).name)
            run = Path(out) / 'run'
            run.mkdir(parents=True, exist_ok=True)
            Path(run, 'records.json').write_text(json.dumps([rec([dict(kind='closing line')])]), encoding='utf-8')
            Path(run, 'report.json').write_text(json.dumps(dict(channel={}, detectors={})), encoding='utf-8')
            if '--closing-line' in flags and '--loop-trim' in flags:   # the interaction fault: only the two together
                return 'fail', 'tir4b exited 1\n  a traceback on tir4b\'s stderr', flags
            return 'pass', 'ok', flags

        old = dict(os.environ)
        os.environ.update(FLAGS='', EXTRA='')
        try:
            with tempfile.TemporaryDirectory() as d:
                stamp = Path(d) / 'stamp.json'
                argv = ['--out', d, '--stamp', str(stamp), '--skip-steps', '--tok', d]
                buf = io.StringIO()
                with redirect_stdout(buf):
                    self.assertEqual(GATE.main(argv, run_fn=fake_run), 1)
                self.assertFalse(stamp.exists())
                # every set that holds the pair: the two all-together sets and bed 2's stack + every single flag (2026-11-27)
                self.assertIn('INTEGRATION GATE FAILED (flags all-route, flags all, flags bed2-bx-stack-all)', buf.getvalue())
                self.assertIn('closing-line: exercised', buf.getvalue().replace('--closing-line', 'closing-line'))
                n_first = len(calls)
                self.assertEqual(n_first, len(GATE.SMOKE.gate_flag_sets()) + 1 + len(GATE.SMOKE.pilot_flag_sets()))   # every set, the stack again, the pilot arms
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(GATE.main(argv, run_fn=fake_run), 1)
                self.assertEqual(calls[n_first:], ['all-route', 'all', 'bed2-bx-stack-all'])   # resumed: the passed sets are kept, the failed one runs again
        finally:
            os.environ.clear()
            os.environ.update(old)


class FakeServerOneConnection(unittest.TestCase):
    """The fake shim opens one connection to the service however many first requests arrive together, as the real shim does (its
    ensure_connected holds the lock across the connect). Two connections split a request's `open` and its `tok`s (2026-11-25)."""

    def test_concurrent_first_requests_share_one_connection(self):
        import socket
        import threading
        fake = load('fake_llama_server_t', ROOT / 'scripts' / 'pc' / 'fake_llama_server.py')
        lsock = socket.socket()
        lsock.bind(('127.0.0.1', 0))
        lsock.listen(16)
        accepted = []

        def serve():
            while True:
                try:
                    c, _ = lsock.accept()
                except OSError:
                    return
                accepted.append(c)
                threading.Event().wait(0.2)   # a slow service: the hello comes late, as under load
                c.sendall(b'{"t": "hello", "triggers": [1], "think_close": 2}\n')

        threading.Thread(target=serve, daemon=True).start()
        ch = fake.Channel(f'127.0.0.1:{lsock.getsockname()[1]}', 1000)
        got = []
        threads = [threading.Thread(target=lambda: got.append(ch.ensure())) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(15)
        lsock.close()
        for c in accepted:
            c.close()
        self.assertEqual(got, [True] * 4)
        self.assertEqual(len(accepted), 1)


FAULT = '''import sys
sys.path.insert(0, {root!r})
from tools.igc import tir4b
_closing = tir4b.Rollout.closing_line_at_loop


def closing_line_at_loop(self, cut=0):   # a fault met only when two flags of the day meet: --closing-line after --loop-trim's cut
    if self.arm.closing_line and self.arm.loop_trim:
        raise RuntimeError('test double: --closing-line meets --loop-trim')
    return _closing(self, cut)


tir4b.Rollout.closing_line_at_loop = closing_line_at_loop
sys.exit(tir4b.main())
'''


@unittest.skipUnless(os.environ.get('MIP_TOK') and (Path(os.environ.get('MIP_TOK', '.')) / 'tokenizer.json').exists(),
                     'MIP_TOK names no tokenizer folder')
class InteractionFaultIsCaught(unittest.TestCase):
    def test_each_flag_alone_passes_and_the_two_together_fail(self):
        old = dict(os.environ)
        os.environ.update(FLAGS='', EXTRA='')
        try:
            with tempfile.TemporaryDirectory() as d:
                wrapper = Path(d) / 'tir4b_with_fault.py'
                wrapper.write_text(FAULT.format(root=str(ROOT)), encoding='utf-8')
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = GATE.main(['--out', str(Path(d) / 'gate'), '--skip-steps', '--no-stamp', '--tok', os.environ['MIP_TOK'],
                                    '--tir4b', str(wrapper), '--only', 'closing-line', 'loop-trim', 'all'])
                log = buf.getvalue()
                self.assertEqual(rc, 1, log)
                res = {n: json.loads((Path(d) / 'gate' / n / 'result.json').read_text(encoding='utf-8'))
                       for n in ('closing-line', 'loop-trim', 'all')}
                self.assertEqual(res['closing-line']['status'], 'pass', res['closing-line']['detail'])
                self.assertEqual(res['loop-trim']['status'], 'pass', res['loop-trim']['detail'])
                self.assertEqual(res['all']['status'], 'fail')
                self.assertIn('test double: --closing-line meets --loop-trim', res['all']['detail'])
        finally:
            os.environ.clear()
            os.environ.update(old)


if __name__ == '__main__':
    unittest.main()
