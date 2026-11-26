"""The PC preflight's own failure detection (scripts/pc/preflight.py, master plan T10), its stamp (tools/igc/preflight_stamp.py) and
the launcher's gate (scripts/colab/smoke_l4.py).

The end-to-end fault test runs the preflight's replay with the tracker-overwrite fault of the 2026-11-25 L4 smoke put back by a test
double (a wrapper that patches stream_readers.TrackerReader.reset at run time; the code is not changed) and shows the preflight fails
on it. It needs the Qwen3.5-4B tokenizer folder: skipped unless MIP_TOK names it (about a minute).
  MIP_TOK=<dir with tokenizer.json> python -m unittest tools.test_preflight -v
"""
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name, path, env=None):
    old = dict(os.environ)
    os.environ.update(env or {})
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        os.environ.clear()
        os.environ.update(old)


PF = load('preflight', ROOT / 'scripts' / 'pc' / 'preflight.py')


def write_run(d, records, report=None):
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    (d / 'records.json').write_text(json.dumps(records), encoding='utf-8')
    if report is not False:
        rep = dict(answers=len(records), by_class={}, channel={'asks': 1}) if report is None else report
        (d / 'report.json').write_text(json.dumps(rep), encoding='utf-8')


def rec(kinds, done=True, **kw):
    events = [dict(kind=k, done=done) if k == 'steered value' else dict(kind=k) for k in kinds]
    return dict(dict(id='q', sample=0, right=True, answer_class='model_own', text='t', finish='stop', tokens=1, detect={},
                     events=events), **kw)


ALL = ('loop close', 'answer close', 'steered value', 'stream action')


class QueuedInFlight(unittest.TestCase):
    """c8 (2026-11-25): with 8 answers in flight a line queued for a request's first sample must come back applied."""

    def test_a_seq_0_miss_fails(self):
        log = ('mip-channel: no plan for slot 12 seq 0 in 50 ms (1 missed)\n'
               'mip-channel: no plan for slot 13 seq 4 in 50 ms (2 missed)\n')
        fails = PF.queued_failures([], log)
        self.assertEqual(len(fails), 1)
        self.assertIn('1 seq 0 plans never reached the shim', fails[0])

    def test_a_slow_seq_0_in_the_service_fails(self):
        rows = [dict(kind='open', seq=None, took_ms=100.5), dict(kind='dist', seq=0, took_ms=3.0), dict(kind='dist', seq=4, took_ms=80.0)]
        fails = PF.queued_failures([], '', rows)
        self.assertEqual(len(fails), 1)
        self.assertIn('1 seq 0 messages took the service over 50 ms (worst 100 ms)', fails[0])

    def test_a_line_not_applied_fails(self):
        recs = [dict(id='a', sample=0, events=[dict(kind='closing line', applied=False, not_applied='no plan in time'),
                                               dict(kind='queued line not applied', what='closing line', why='no plan in time')]),
                dict(id='b', sample=0, events=[dict(kind='steered value', what='tracker fact', seq=0, dropped=True, dropped_node=0)])]
        fails = PF.queued_failures(recs, '')
        self.assertEqual(len(fails), 3)

    def test_applied_lines_and_later_asks_pass(self):
        recs = [dict(id='a', sample=0, events=[dict(kind='closing line', applied=True),
                                               dict(kind='steered value', what='closing line', seq=0, done=True),
                                               dict(kind='steered value', what='inline value', seq=3, dropped=True, dropped_node=0)])]
        self.assertEqual(PF.queued_failures(recs, 'mip-channel: no plan for slot 2 seq 5 in 50 ms (1 missed)\n'), [])


class CheckRun(unittest.TestCase):
    def test_a_run_through_every_event_passes(self):
        with tempfile.TemporaryDirectory() as d:
            write_run(d, [rec(ALL[:2]), rec(ALL[2:])])
            self.assertEqual(PF.check_run(d, 0, '', 2), [])

    def test_each_failure_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            write_run(d, [rec(('loop close', 'stream action')), rec(('steered value',), done=False)])
            fails = PF.check_run(d, 0, '', 2)
            self.assertTrue(any('answer close' in f for f in fails))
            self.assertTrue(any('steered value' in f for f in fails))   # a steered value never finished does not count
        with tempfile.TemporaryDirectory() as d:
            write_run(d, [rec(ALL)])
            self.assertIn('tir4b exited 1', PF.check_run(d, 1, '', 1))
            self.assertTrue(any('traceback' in f for f in PF.check_run(d, 0, 'x\nTraceback (most recent call last):\n  boom', 1)))
            self.assertTrue(any('1 answers, not 2' in f for f in PF.check_run(d, 0, '', 2)))
        with tempfile.TemporaryDirectory() as d:
            write_run(d, [rec(ALL)], dict(answers=1, by_class={}, channel={'service errors': 2}))
            self.assertTrue(any('service errors' in f for f in PF.check_run(d, 0, '', 1)))
        with tempfile.TemporaryDirectory() as d:
            write_run(d, [rec(ALL, answer_class=None), rec(ALL, right=None)], dict(answers=2, channel={}))
            fails = PF.check_run(d, 0, '', 2)
            self.assertTrue(any('answer_class' in f for f in fails))
            self.assertTrue(any('`right`' in f for f in fails))
            self.assertIn('report.json has no by_class', fails)
        with tempfile.TemporaryDirectory() as d:
            r = rec(ALL)
            del r['detect']
            write_run(d, [r])
            self.assertTrue(any("record fields missing ['detect']" in f for f in PF.check_run(d, 0, '', 1)))
            write_run(d, [rec(ALL)])
            self.assertTrue(any('fake server' in f for f in PF.check_run(d, 0, '', 1, server_log='Traceback (most recent call last):\n x')))
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(PF.check_run(d, 1, '', 1)[-1], 'no records.json')
            write_run(d, [rec(ALL)], report=False)
            self.assertIn('no report.json', PF.check_run(d, 0, '', 1))

    def test_the_patch_steps(self):
        self.assertEqual(PF.step_patch_lf()[0], 'pass')
        status, why = PF.step_patch_applies('')
        self.assertEqual(status, 'skipped')
        self.assertIn('skipped: no checkout', why)
        changed, created = PF.patch_paths(PF.PATCH.read_text(encoding='utf-8'))
        self.assertIn('common/sampling.cpp', changed)
        self.assertIn('common/mip-channel.cpp', created)
        self.assertEqual(PF.step_harness('')[0], 'skipped')


class Stamp(unittest.TestCase):
    def test_round_trip_and_refusals(self):
        from tools.igc import preflight_stamp as ps
        flags = ['--channel', '--loop-close']
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'out' / 'preflight-stamp.json'
            self.assertFalse(ps.check(p, 'abc', flags)[0])
            ps.write(p, 'abc', flags, ['b1 shim harness'])
            ok, note = ps.check(p, 'abc', flags)
            self.assertFalse(ok)   # G13: a skipped step is not passed (AGENTS.md), so no stamp with one reads as passed
            self.assertIn('b1 shim harness', note)
            ps.write(p, 'abc', flags, ['a2 patch applies'])
            ok, note = ps.check(p, 'abc', flags)
            self.assertFalse(ok)
            self.assertIn('patch applies', note)
            ps.write(p, 'abc', flags, [])
            self.assertTrue(ps.check(p, 'abc', flags)[0])
            self.assertIn('commit', ps.check(p, 'abd', flags)[1])
            self.assertIn('flag stack', ps.check(p, 'abc', flags + ['--repetend'])[1])
            self.assertFalse(ps.check(p, None, flags)[0])
            ps.write(p, 'abc', flags, [], dirty=True)
            self.assertIn('uncommitted', ps.check(p, 'abc', flags)[1])

    def test_the_launcher_refuses_without_a_stamp_unless_overridden(self):
        from tools.igc import preflight_stamp as ps
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'BUNDLE_COMMIT').write_text('c0ffee\n', encoding='utf-8')
            env = dict(REPO=d, PREFLIGHT_STAMP='', SMOKE_NO_PREFLIGHT='', FLAGS='', EXTRA='')
            smoke = load('smoke_l4_t', ROOT / 'scripts' / 'colab' / 'smoke_l4.py', env)
            old = dict(os.environ)
            os.environ.update(env)
            try:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    self.assertEqual(smoke.preflight_gate([]), 4)
                    self.assertEqual(smoke.preflight_gate(['--no-preflight']), 0)
                self.assertIn('REFUSED', buf.getvalue())
                self.assertIn('WARNING', buf.getvalue())
                ps.write(ps.stamp_path(d), 'c0ffee', smoke.tir4b_flags(), [])
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(smoke.preflight_gate([]), 0)
                os.environ['EXTRA'] = '--relation-put'   # another flag stack than the preflight ran
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(smoke.preflight_gate([]), 4)
            finally:
                os.environ.clear()
                os.environ.update(old)

    def test_one_source_for_the_flags(self):
        smoke = load('smoke_l4_f', ROOT / 'scripts' / 'colab' / 'smoke_l4.py', dict(FLAGS='', EXTRA=''))
        old = dict(os.environ)
        os.environ.update(FLAGS='', EXTRA='')
        try:
            self.assertEqual(PF.launcher_flags(), smoke.tir4b_flags())
            for f in ('--channel', '--loop-close', '--answer-close', '--stream-detect', '--algorithm-track', '--steer-needed'):
                self.assertIn(f, PF.launcher_flags())
        finally:
            os.environ.clear()
            os.environ.update(old)


FAULT = '''import sys
sys.path.insert(0, {root!r})
from tools.igc import stream_readers
_reset = stream_readers.TrackerReader.reset


def reset(self, stream):   # the fault of the 2026-11-25 L4 smoke, put back: the reader's tracker over the driver's
    _reset(self, stream)
    self.rollout.tracker = self.tracker


stream_readers.TrackerReader.reset = reset
from tools.igc import tir4b
sys.exit(tir4b.main())
'''


@unittest.skipUnless(os.environ.get('MIP_TOK') and (Path(os.environ.get('MIP_TOK', '.')) / 'tokenizer.json').exists(),
                     'MIP_TOK names no tokenizer folder')
class FaultIsCaught(unittest.TestCase):
    def test_the_tracker_overwrite_fails_the_preflight(self):
        with tempfile.TemporaryDirectory() as d:
            wrapper = Path(d) / 'tir4b_with_fault.py'
            wrapper.write_text(FAULT.format(root=str(ROOT)), encoding='utf-8')
            with redirect_stdout(io.StringIO()):
                status, detail, _ = PF.step_end_to_end(os.environ['MIP_TOK'], Path(d) / 'run', answers=('dm_swr_p_sequence-3480#0',),
                                                       tir4b=wrapper, live=1)
        self.assertEqual(status, 'fail')
        self.assertIn('tir4b exited 1', detail)
        self.assertIn('has_live_candidate', detail)


if __name__ == '__main__':
    unittest.main()
