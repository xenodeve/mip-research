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

    def test_each_loop_flag_counts_only_its_own_act(self):
        """The antiloop set's flags (smoke_l4.ANTILOOP_ACTS): the three closes by event kind, the detectors by what they held; a
        detector's `read` is never an act."""
        with tempfile.TemporaryDirectory() as d:
            self.run_dir(d, [rec([dict(kind='loop close'), dict(kind='loop close'), dict(kind='answer rewind'),
                                  dict(kind='steered value', what='x', done=True)],
                                 detect={'guard progress': {'held': 3}, 'shape cap': {'read': 9}, 'cover cap': {'read': 9},
                                         'early cycle': {'read': 40, 'held': 2}},
                                 early_cycles=2, shape_loops=0, cover_loops=1)])
            flags = GATE.SMOKE.ANTILOOP_ACTS.split()
            ex = {f: c for f, (c, _) in GATE.exercise(flags, d, None).items()}
            self.assertEqual(ex, {'--guard-progress': 3, '--loop-close': 2, '--answer-close': 0, '--answer-rewind': 1,
                                  '--early-cycle': 2, '--shape-cap': 0, '--cover-cap': 1})

    def test_describe_gives_the_reason_of_an_allowed_run_only(self):
        res = dict(name='antiloop', status='pass', seconds=3, exercise={'--shape-cap': dict(count=0, what='a shape loop')})
        line = GATE.describe(res, ['--shape-cap'])
        self.assertIn('run only (' + GATE.RUN_ONLY[('antiloop', '--shape-cap')][0], line)
        self.assertNotIn('no a shape loop', line)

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

    LOOP_ACTS = [dict(kind='loop close'), dict(kind='answer close'), dict(kind='answer rewind')]
    DETECT = {'repeat check': {'read': 5}, 'shape cap': {'read': 5}, 'cover cap': {'read': 5}, 'early cycle': {'read': 9, 'held': 1}}

    def run_antiloop(self, events, detect=None, **kw):
        seen = {}
        kw.setdefault('early_cycles', 1)

        def fake_run(tok, out, answers, tir4b, live, flags, signals=None, required=None):
            seen['required'] = required
            run = Path(out) / 'run'
            run.mkdir(parents=True, exist_ok=True)
            Path(run, 'records.json').write_text(json.dumps([rec(events, detect=self.DETECT if detect is None else detect, **kw)]),
                                                 encoding='utf-8')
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
        res, required = self.run_antiloop(self.LOOP_ACTS)
        self.assertEqual(res['status'], 'pass')
        self.assertEqual(set(required), {'loop close', 'answer close'})
        self.assertEqual(res['exercise']['--answer-rewind']['count'], 1)

    def test_a_required_loop_act_missing_fails_the_set(self):
        for missing in ('answer rewind', 'early cycle'):
            with self.subTest(missing=missing):
                events = [e for e in self.LOOP_ACTS if e['kind'] != missing]
                res, _ = self.run_antiloop(events, early_cycles=0 if missing == 'early cycle' else 1)
                self.assertEqual(res['status'], 'fail')
                flag = '--answer-rewind' if missing == 'answer rewind' else '--early-cycle'
                self.assertIn(flag, res['detail'])

    def test_an_allowed_run_only_whose_condition_was_never_read_fails(self):
        detect = {k: v for k, v in self.DETECT.items() if k != 'cover cap'}
        res, _ = self.run_antiloop(self.LOOP_ACTS, detect=detect)
        self.assertEqual(res['status'], 'fail')
        self.assertIn('--cover-cap', res['detail'])


class GateFails(unittest.TestCase):
    """A flag set that fails fails the gate, writes no stamp, and a rerun resumes the sets already passed."""

    def test_one_failing_set_fails_the_gate_and_resume_skips_the_rest(self):
        calls = []

        def fake_run(tok, out, answers, tir4b, live, flags, signals=None):
            calls.append(Path(out).name)
            run = Path(out) / 'run'
            run.mkdir(parents=True, exist_ok=True)
            loop = Path(out).name == 'antiloop'   # its stored answers trigger the loop acts it requires (EXERCISED_REQUIRED)
            Path(run, 'records.json').write_text(json.dumps([
                rec(NoValueSet.LOOP_ACTS, detect=NoValueSet.DETECT, early_cycles=1) if loop else rec([dict(kind='closing line')])]),
                encoding='utf-8')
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


GM = GATE.GM


class ModuleSets(unittest.TestCase):
    """The modules' flags of 2026-12-02 as gate sets (smoke_l4.MODULE_SETS, scripts/pc/gate_modules.py): each flag alone on its base,
    all of a kind together, the right fixture kind; and the checks that fail a set (no tokenizer needed)."""
    ALONE = {'search': ('--search-steer', '--search-form'),
             'tools': ('--tool-open', '--tool-trust', '--tool-repeat-ban', '--call-skeleton', '--syntax-soft', '--syntax-count'),
             'code': ('--code-check', '--code-steer', '--code-answer', '--block-parse', '--code-return', '--code-ban',
                      '--code-ban-read')}

    def test_the_sets(self):
        mods = GATE.SMOKE.module_flag_sets()
        names = [n for n, _, _ in mods]
        self.assertEqual(len(names), len(set(names)))
        old = {n for n, _ in GATE.SMOKE.gate_flag_sets()} | {n for n, _ in GATE.SMOKE.pilot_flag_sets()}
        self.assertFalse(old & set(names))
        record_only, antiloop = GATE.SMOKE.PILOT_RECORD_ONLY.split(), GATE.SMOKE.ANTILOOP.split()
        by = {n: (k, f) for n, k, f in mods}
        for kind, flags in self.ALONE.items():
            for flag in flags:
                alone = [n for n, (k, f) in by.items() if k == kind and not n.startswith('modules-all')
                         and flag in GM.own_flags(n) and set(GM.own_flags(n)) <= {flag, '--search-steer'}]   # a form needs the source
                self.assertTrue(alone, f'{flag} alone')
            every, = [f for n, (k, f) in by.items() if n == f'modules-all-{kind}']
            for flag in flags:
                self.assertIn(flag, every)
            self.assertEqual(set(GM.own_flags(f'modules-all-{kind}')), set(flags))
        for n, (k, f) in by.items():
            base = antiloop if f[:len(antiloop)] == antiloop else record_only
            self.assertEqual(f[:len(base)], base, n)
            for w in GM.own_flags(n):
                self.assertIn(w, GM.EXERCISE)
        # Search on both bases it is measured against, with each source; the forms once each; tool-open one value in `all`
        for src in ('oracle', 'dk1'):
            got = {tuple(f[:len(antiloop)]) == tuple(antiloop) for n, (k, f) in by.items()
                   if k == 'search' and GM._flag_value(f, '--search-steer') == src and '--search-form' not in f}
            self.assertEqual(got, {True, False}, src)
        forms = sorted(GM._flag_value(f, '--search-form') for n, (k, f) in by.items() if '--search-form' in f
                       and not n.startswith('modules-all'))
        self.assertEqual(forms, ['passage', 'subject_relation'])
        self.assertEqual(by['modules-all-tools'][1].count('--tool-open'), 1)
        # the existing sets are unchanged by the module sets
        self.assertEqual([n for n, _ in GATE.SMOKE.gate_flag_sets()][-3:], ['all-route', 'all', 'antiloop'])

    def test_tool_dispatch_with_the_loop_acts(self):
        """`tools-antiloop`: TL3's arm (the record-only channel set, results/tools-b1/tl3-pass.json) plus MIP-Antiloop's acts
        (smoke_l4.ANTILOOP_ACTS) on the tools fixture, which then holds a row whose reply repeats one call with one reply (TL3's
        livelock): every loop flag is the set's own and has its own event in gate_modules.EXERCISE."""
        by = {n: (k, f) for n, k, f in GATE.SMOKE.module_flag_sets()}
        kind, flags = by['tools-antiloop']
        self.assertEqual(kind, 'tools')
        self.assertEqual(flags, GATE.SMOKE.PILOT_RECORD_ONLY.split() + GATE.SMOKE.ANTILOOP_ACTS.split())
        loop = [w for w in GATE.SMOKE.ANTILOOP_ACTS.split() if w.startswith('--')]
        self.assertEqual(GM.own_flags('tools-antiloop'), loop)
        for w in loop:
            self.assertIn(w, GM.EXERCISE)
        # gate_modules' rule: an own flag not exercised fails unless RUN_ONLY lists it; the acts the livelock triggers are not listed
        required = ('--loop-close', '--early-cycle', '--answer-close')   # --answer-close: the livelock's end (TL-gap)
        for w in loop:
            self.assertEqual(('tools-antiloop', w) in GM.RUN_ONLY, w not in required, w)
        self.assertTrue(GM.exercise_failures({'--loop-close': (0, 'x')}, 'tools-antiloop', []))

    def test_the_livelock_row_gets_the_close_after_a_call_and_no_other_row_a_loop_act(self):
        flags = ['--loop-close', '--early-cycle']
        call = dict(kind='tool call', at=40)
        ok = [dict(id='loop', early_cycles=1, events=[call, dict(kind='loop close', at=900)]),
              dict(id='open', early_cycles=0, events=[])]
        self.assertEqual(GM.loop_failures({r['id']: r for r in ok}), [])
        for bad, why in (([dict(ok[0], events=[call])], 'no loop close'),
                         ([dict(ok[0], events=[dict(kind='loop close', at=10), call])], 'before'),
                         ([ok[0], dict(ok[1], events=[dict(kind='answer close', at=5)])], 'open'),
                         ([ok[0], dict(ok[1], early_cycles=1)], 'open')):
            with self.subTest(why):
                got = GM.loop_failures({r['id']: r for r in bad})
                self.assertTrue(any(why in x for x in got), got)
        self.assertTrue(any('loop' in x for x in GM.value_failures('tools', [ok[1]], {}, flags)))   # the row must be there

    def test_with_the_answer_close_the_livelock_ends(self):
        # TL-gap: with --answer-close the livelock row must end: a `tool livelock` read over the calls, the answer cue after it, the
        # finish `stop` and no call dispatched after the livelock (the bound: 0)
        flags = ['--loop-close', '--early-cycle', '--answer-close']
        call = dict(kind='tool call', at=40)
        live = dict(kind='tool livelock', at=1900, call=19, period=1, rounds=20)
        ok = dict(id='loop', early_cycles=1, finish='stop', tool_calls=dict(livelock=dict(act='answer close')),
                  events=[call, dict(kind='loop close', at=900), dict(call, at=1000), live, dict(kind='answer close', at=1900)])
        self.assertEqual(GM.loop_failures({'loop': ok}, flags), [])
        self.assertEqual(GM.loop_failures({'loop': dict(ok, events=ok['events'][:3])}), [])   # without the flag: not asked
        for bad, why in ((dict(ok, events=ok['events'][:3]), 'no tool livelock'),
                         (dict(ok, events=ok['events'] + [dict(call, at=2000)]), 'after the livelock'),
                         (dict(ok, events=ok['events'][:4]), 'no answer close'),
                         (dict(ok, finish='length'), 'finish'),
                         (dict(ok, tool_calls={}), 'record')):
            with self.subTest(why):
                got = GM.loop_failures({'loop': bad}, flags)
                self.assertTrue(any(why in x for x in got), got)
        other = dict(id='open', early_cycles=0, events=[dict(kind='tool livelock', at=5)])
        self.assertTrue(any('open' in x for x in GM.loop_failures({'loop': ok, 'open': other}, flags)))

    def test_skipped_without_the_tokenizer_never_passed(self):
        with tempfile.TemporaryDirectory() as d:
            n, k, f = GATE.SMOKE.module_flag_sets()[0]
            res = GM.run_module_set(n, k, f, str(Path(d) / 'no-tok'), Path(d), 'abc')
            self.assertEqual(res['status'], 'skipped')
            self.assertIn('tokenizer.json', res['detail'])
            self.assertIn('skipped', GM.describe(res))

    def test_a_flag_not_exercised_fails_unless_its_reason_is_listed(self):
        self.assertEqual(GM.exercise_failures({'--tool-trust': (1, 'x')}), [])
        self.assertTrue(GM.exercise_failures({'--tool-trust': (0, 'x')}))
        rs = [dict(id='open', events=[dict(kind='tool open', applied=False)])]
        ex = GM.exercise(rs, {}, ['--tool-open', 'force'], ['--tool-open'])
        self.assertEqual(ex['--tool-open'][0], 0)   # an offer not applied is not the act
        self.assertTrue(GM.exercise_failures(ex))
        # run only with a listed reason, and what must still hold held; else a failure
        soft = {'--syntax-soft': (0, 'x')}
        self.assertTrue(GM.exercise_failures(soft, 'syntax-soft', []))
        self.assertTrue(GM.exercise_failures(soft, 'modules-all-tools', [dict(syntax_soft=dict(counts={}))]))
        self.assertEqual(GM.exercise_failures(soft, 'modules-all-tools', [dict(syntax_soft=dict(counts={'steps': 3}))]), [])

    def steered(self, what, value, **kw):
        return dict(kind='steered value', what=what, value=value, done=True, **kw)

    def test_wrong_values_fail(self):
        good = [dict(id='trust', tool_trust={}, events=[self.steered('tool result', '117', recheck='right')]),
                dict(id='reopen', tool_trust={}, events=[self.steered('tool result', '299', recheck='right')])]
        self.assertEqual(GM.value_failures('tools', good, {}, ['--tool-trust']), [])
        bad = json.loads(json.dumps(good))
        bad[0]['events'][0]['recheck'] = 'wrong'
        self.assertTrue(any('checked again' in x for x in GM.value_failures('tools', bad, {}, ['--tool-trust'])))
        bad = json.loads(json.dumps(good))
        bad[1]['events'][0]['value'] = '298'
        self.assertTrue(any('299' in x for x in GM.value_failures('tools', bad, {}, ['--tool-trust'])))
        bad = json.loads(json.dumps(good))
        del bad[0]['tool_trust']
        self.assertTrue(any('`tool_trust` missing' in x for x in GM.value_failures('tools', bad, {}, ['--tool-trust'])))
        sy = [dict(id='sy', call_skeleton={}, tool_calls=dict(log=[dict(kind='malformed', arguments={'expr': '117 + 902'})]),
                   events=[])]
        self.assertTrue(any('sy:' in x for x in GM.value_failures('tools', sy, {}, ['--call-skeleton'])))
        sy[0]['tool_calls']['log'] = [dict(kind='ok', arguments=dict(GM.SY_ARGS))]
        self.assertEqual(GM.value_failures('tools', sy, {}, ['--call-skeleton']), [])

    def test_search_line_from_the_source_and_only_in_the_thinking(self):
        fact = GM.SEARCH_ORACLE_FACT
        ok = [dict(id='q', text='a\n' + fact + '\n</think>\n\nTara Quill.', events=[self.steered('retrieved', fact)])]
        self.assertEqual(GM.value_failures('search', ok, {}, [], [fact]), [])
        other = [dict(ok[0], events=[self.steered('retrieved', 'Tara Quill was mayor of Pellmouth.')])]
        self.assertTrue(GM.value_failures('search', other, {}, [], [fact]))
        late = [dict(ok[0], text='a\n</think>\n\n' + fact)]
        self.assertTrue(any('final answer' in x for x in GM.value_failures('search', late, {}, [], [fact])))
        twice = [dict(ok[0], events=[self.steered('retrieved', fact)] * 2)]
        self.assertTrue(GM.value_failures('search', twice, {}, [], [fact]))

    def test_code_values_against_the_program(self):
        rep = dict(code_check=dict(box={'ok': 1}, touches=dict(right=dict(steered_wrong=0, closes_not_equal=0),
                                                               wrong=dict(steered_wrong=0, closes_not_equal=0))))
        ok = [dict(id='cx-1', text='x', events=[dict(kind='code output', box=GM.CODE_BOX), self.steered('code output', "'bca'")])]
        self.assertEqual(GM.value_failures('code', ok, rep, ['--code-steer']), [])
        bad = [dict(ok[0], events=[dict(kind='code output', box=GM.CODE_BOX), self.steered('code output', "'cab'")])]
        self.assertTrue(GM.value_failures('code', bad, rep, ['--code-steer']))
        wrong_rep = json.loads(json.dumps(rep))
        wrong_rep['code_check']['touches']['wrong']['steered_wrong'] = 1
        self.assertTrue(GM.value_failures('code', ok, wrong_rep, ['--code-steer']))
        self.assertTrue(any('no code_check' in x for x in GM.value_failures('code', ok, {}, ['--code-check'])))
        written = [dict(id='cx-1', text="</think>\n\n[ANSWER]\nassert f('abc', 1) == 'cab'\n[/ANSWER]",
                        events=[dict(kind='exact answer')])]
        self.assertTrue(GM.value_failures('code', written, {}, ['--code-answer']))
        written[0]['text'] = "</think>\n\n[ANSWER]\nassert f('abc', 1) == 'bca'\n[/ANSWER]"
        self.assertEqual(GM.value_failures('code', written, {}, ['--code-answer']), [])
        # the form software writes (code_check.answer_text): the bare assertion the prompt's `[ANSWER]` opens, no tag of its own
        # (gate on b477e17, 2026-12-02: a right value failed for the missing `[/ANSWER]`); suite_score reads both forms the same
        written[0]['text'] = "</think>\n\nassert f('abc', 1) == 'bca'<|im_end|>"
        self.assertEqual(GM.value_failures('code', written, {}, ['--code-answer']), [])
        written[0]['text'] = "</think>\n\nassert f('abc', 1) == 'cab'<|im_end|>"
        self.assertTrue(GM.value_failures('code', written, {}, ['--code-answer']))
        written[0]['text'] = "</think>\n\nassert f('abc', 1) == 'bca'\nor else 'cab'<|im_end|>"   # the last line states no ==
        self.assertTrue(GM.value_failures('code', written, {}, ['--code-answer']))

    def test_the_send_back_sets(self):
        # PY4d: --code-return alone, and with (a) as the py4d arm runs it (smoke_l4.PY4D), each with its own event
        by = {n: f for n, _, f in GATE.SMOKE.module_flag_sets()}
        record_only = GATE.SMOKE.PILOT_RECORD_ONLY.split()
        self.assertEqual(by['code-return'], record_only + ['--code-return'])
        self.assertEqual(by['code-check-return'], GATE.SMOKE.PY4D.split())
        self.assertEqual(GM.own_flags('code-check-return'), ['--code-check', '--code-return'])
        ret = dict(kind='code answer returned', stated="'cab'", fact="f('abc', 1) != 'cab'.")
        recs = [dict(id='cx-1', text='x', events=[ret])]
        self.assertEqual(GM.EXERCISE['--code-return'][1](recs, {}, []), 1)
        rep = dict(code_check=dict(box={'ok': 1}, touches=dict(right=dict(), wrong=dict(returns_false=1))))
        self.assertEqual(GM.value_failures('code', recs, rep, ['--code-return']), [])
        for bad in (dict(ret, stated=GM.CODE_BOX), dict(ret, fact=f"f('abc', 1) != {GM.CODE_BOX}."), dict(ret, fact="'cab' is wrong")):
            with self.subTest(bad=bad):
                self.assertTrue(GM.value_failures('code', [dict(id='cx-1', text='x', events=[bad])], rep, ['--code-return']))
        # (a)'s one act between two conclusions (S21, re-armed by a return): two check acts with a return between pass, two without fail
        act = dict(kind='code output', applied=True, box=GM.CODE_BOX)
        close = dict(kind='verified candidate close', route='program output', value=GM.CODE_BOX)
        one_each = [dict(id='cx-1', text='x', events=[act, ret, close])]
        self.assertEqual(GM.value_failures('code', one_each, rep, ['--code-check', '--code-return']), [])
        two = [dict(id='cx-1', text='x', events=[act, close, ret])]
        self.assertTrue(any('check acts between' in x for x in GM.value_failures('code', two, rep, ['--code-check', '--code-return'])))
        self.assertFalse(any('check acts between' in x for x in GM.value_failures('code', two, rep, ['--code-steer'])))
        bad_rep = dict(code_check=dict(box={'ok': 1}, touches=dict(right=dict(), wrong=dict(returns_not_false=1))))
        self.assertTrue(GM.value_failures('code', recs, bad_rep, ['--code-return']))

    def test_the_ban_sets(self):
        # PY4e (ruling 15): --code-ban alone, on (a) (smoke_l4.PY4E) and on (a) with the send-back (PY4DE), each with its own event
        by = {n: f for n, _, f in GATE.SMOKE.module_flag_sets()}
        record_only = GATE.SMOKE.PILOT_RECORD_ONLY.split()
        self.assertEqual(by['code-ban'], record_only + ['--code-ban'])
        self.assertEqual(by['code-check-ban'], GATE.SMOKE.PY4E.split())
        self.assertEqual(by['code-check-return-ban'], GATE.SMOKE.PY4DE.split())
        self.assertIn('--code-ban', by['modules-all-code'])
        # PY4e on the answer acts: the ban and (a) on ANTILOOP (smoke_l4.PY4E_AL), and every code flag on ANTILOOP all together
        self.assertEqual(by['code-check-ban-antiloop'], GATE.SMOKE.PY4E_AL.split())
        self.assertEqual(GM.own_flags('code-check-ban-antiloop'), ['--code-check', '--code-ban'])
        self.assertEqual(by['modules-all-code'][:len(GATE.SMOKE.ANTILOOP.split())], GATE.SMOKE.ANTILOOP.split())
        ban = dict(kind='code ban', banned=["'cab'"], ids=2, chosen=7, chosen_banned=False)
        recs = [dict(id='cx-1', text='x', events=[ban])]
        self.assertEqual(GM.EXERCISE['--code-ban'][1](recs, {}, []), 1)
        self.assertEqual(GM.EXERCISE['--code-ban'][1]([dict(id='cx-1', events=[dict(ban, chosen_banned=True)])], {}, []), 0)
        rep = dict(code_check=dict(box={'ok': 1}, touches=dict(right=dict(), wrong=dict(bans_false=1))))
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / 'bias.jsonl'
            log.write_text(json.dumps(dict(key='k', n_predict=1, logit_bias=[[5, -100.0], [6, -100.0]])) + '\n', encoding='utf-8')
            self.assertEqual(GM.value_failures('code', recs, rep, ['--code-ban'], fix=tmp), [])
            for bad in (dict(ban, banned=[GM.CODE_BOX]), dict(ban, value="'cab'")):
                with self.subTest(bad=bad):
                    self.assertTrue(GM.value_failures('code', [dict(id='cx-1', text='x', events=[bad])], rep, ['--code-ban'], fix=tmp))
            bad_rep = dict(code_check=dict(box={'ok': 1}, touches=dict(right=dict(), wrong=dict(bans_not_false=1))))
            self.assertTrue(GM.value_failures('code', recs, bad_rep, ['--code-ban'], fix=tmp))
            log.write_text(json.dumps(dict(key='k', n_predict=4, logit_bias=[[5, -100.0]])) + '\n', encoding='utf-8')
            self.assertTrue(GM.value_failures('code', recs, rep, ['--code-ban'], fix=tmp))   # the ban must go out one token a request
        self.assertTrue(GM.value_failures('code', recs, rep, ['--code-ban'], fix=None))       # no bias log: not shown it went out

    def test_the_reading_ban_sets(self):
        # PY4f: --code-ban-read alone, and on PY4E_AL's arm in place of --code-ban (smoke_l4.PY4F_AL), with its own event
        by = {n: f for n, _, f in GATE.SMOKE.module_flag_sets()}
        self.assertEqual(by['code-ban-read'], GATE.SMOKE.PILOT_RECORD_ONLY.split() + ['--code-ban-read'])
        self.assertEqual(by['code-check-ban-read-antiloop'], GATE.SMOKE.PY4F_AL.split())
        self.assertEqual(GATE.SMOKE.PY4F_AL.replace('--code-ban-read', '--code-ban'), GATE.SMOKE.PY4E_AL)
        self.assertIn('--code-ban-read', by['modules-all-code'])
        self.assertEqual(GM.code_answer(GATE.SMOKE.PY4F_AL.split()), GM.CODE_LOOP_ANSWER)
        ban = dict(kind='code ban', banned=["'cab'"], ids=2, chosen=7, chosen_banned=False)
        self.assertEqual(GM.EXERCISE['--code-ban-read'][1]([dict(id='cx-1', events=[ban])], {}, []), 1)
        bad = [dict(id='cx-1', text='x', events=[dict(ban, banned=[GM.CODE_BOX])])]
        rep = dict(code_check=dict(box={'ok': 1}, touches=dict(right=dict(), wrong=dict(bans_false=1))))
        self.assertTrue(GM.value_failures('code', bad, rep, ['--code-ban-read'], fix=None))

    def test_the_ban_after_the_answer_close(self):
        # code-check-ban-antiloop: the fixture's reply loops with no slot open (the code fixture's loop answer), so the answer acts
        # rewind it and close it; the check: an answer close, a `code ban` after it (the ban armed after the cue), the finish
        # `stop`, and the value after the cue not the value the thinking stated false
        from tools.igc import tir4b
        flags = GATE.SMOKE.PY4E_AL.split()
        self.assertEqual(GM.code_answer(flags), GM.CODE_LOOP_ANSWER)
        self.assertEqual(GM.code_answer(GATE.SMOKE.PY4E.split()), GM.CODE_ANSWER)
        all_code = next(f for n, _, f in GATE.SMOKE.module_flag_sets() if n == 'modules-all-code')
        self.assertEqual(GM.code_answer(all_code), GM.CODE_ANSWER)   # --code-answer answers at once: nothing loops
        self.assertGreaterEqual(GM.CODE_LOOP_ANSWER.count(GM.CODE_LOOP_ROUND), 20)   # past repeating()'s 20 rounds
        head = GM.CODE_THINK + '</think>\n\n' + GM.CODE_LOOP_ROUND + tir4b.ANSWER_CLOSE
        close, ban = dict(kind='answer close', at=50), dict(kind='code ban', at=52, banned=["'cab'"], ids=1, chosen_banned=False)
        good = dict(id='cx-1', finish='stop', text=head + "{''}$\n", events=[close, ban])
        self.assertEqual(GM.code_close_failures([good], flags), [])
        self.assertEqual(GM.code_close_failures([good], GATE.SMOKE.PY4E.split()), [])   # no answer close in the set: not read
        for bad in (dict(good, events=[ban]), dict(good, events=[close]), dict(good, events=[dict(ban, at=40), close]),
                    dict(good, finish='length'), dict(good, text=head + "{'cab'}$\n"), dict(good, text=head + 'x\n')):
            with self.subTest(bad=bad):
                self.assertTrue(GM.code_close_failures([bad], flags))

    def test_all_code_flags_run_only_behind_an_answer_written_at_once(self):
        # with --code-answer on, the answer is written at token 0 and the thinking is empty: (a), (b) and --block-parse have
        # nothing to read in modules-all-code; allowed only while the answer at once did happen, and never in their own sets
        ex = {f: (0, 'x') for f in ('--code-check', '--code-steer', '--block-parse', '--code-return', '--code-ban')}
        at_once = [dict(id='cx-1', events=[dict(kind='exact answer', via='code answer')])]
        self.assertEqual(GM.exercise_failures(ex, 'modules-all-code', at_once), [])
        self.assertEqual(len(GM.exercise_failures(ex, 'modules-all-code', [dict(id='cx-1', events=[])])), 5)
        for f in ex:
            self.assertTrue(GM.exercise_failures({f: (0, 'x')}, f.lstrip('-'), at_once))


if __name__ == '__main__':
    unittest.main()
