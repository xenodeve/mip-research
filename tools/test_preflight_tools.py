"""Q3: the preflight's and the integration gate's step `t1 tools` (scripts/pc/preflight.py step_tools): TL1's tool dispatcher run with
the record-only channel stack. The checker and the skip run with no tokenizer; the end-to-end step runs when MIP_TOK names the 4B's
tokenizer folder (and transformers is installed).

  python -m unittest tools.test_preflight_tools"""
import copy
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PF = _load('preflight_t1', ROOT / 'scripts' / 'pc' / 'preflight.py')
GOOD = dict(id='t1-tools-1', sample=0, right=True, finish='stop', tool_calls=dict(
    calls=3, by_tool={'lookup': 2, 'calc': 1}, by_place={'think': 2, 'reply': 1}, malformed=0,
    log=[dict(result='117'), dict(result='902'), dict(result='1019')]))


class CheckToolCalls(unittest.TestCase):
    def test_the_expected_record_passes(self):
        self.assertEqual(PF.check_tool_calls([GOOD]), [])

    def test_each_wrong_part_fails(self):
        cases = [(('tool_calls', 'calls'), 2, 'calls'), (('tool_calls', 'by_place'), {'think': 3}, 'by_place'),
                 (('tool_calls', 'malformed'), 1, 'malformed'), (('tool_calls', 'by_tool'), {'lookup': 3}, 'by_tool'),
                 (('right',), False, 'not right'), (('finish',), 'length', 'finish')]
        for path, value, word in cases:
            r = copy.deepcopy(GOOD)
            (r[path[0]] if len(path) == 2 else r)[path[-1]] = value
            fails = PF.check_tool_calls([r])
            self.assertTrue(any(word in f for f in fails), (path, fails))
        r = copy.deepcopy(GOOD)
        r['tool_calls']['log'][2]['result'] = '1018'
        self.assertTrue(any('results' in f for f in PF.check_tool_calls([r])))

    def test_no_record_or_no_tool_calls_fails(self):
        self.assertTrue(PF.check_tool_calls([]))
        r = dict(GOOD)
        del r['tool_calls']
        self.assertIn('no tool_calls record', PF.check_tool_calls([r])[0])


class Skips(unittest.TestCase):
    def test_no_tokenizer_is_skipped_not_passed(self):
        with tempfile.TemporaryDirectory() as d:
            status, why = PF.step_tools(d, Path(d) / 'out')
        self.assertEqual(status, 'skipped')
        self.assertIn('tokenizer.json', why)

    def test_no_transformers_is_skipped_not_passed(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'tokenizer.json').write_text('{}', encoding='utf-8')
            with mock.patch.object(PF, 'have_transformers', return_value=False):
                status, why = PF.step_tools(d, Path(d) / 'out')
        self.assertEqual(status, 'skipped')
        self.assertIn('transformers', why)

    def test_flags_are_the_control_arms(self):
        smoke = _load('smoke_l4_t1_test', ROOT / 'scripts' / 'colab' / 'smoke_l4.py')
        self.assertEqual(PF.record_only_flags(), smoke.PILOT_RECORD_ONLY.split())
        self.assertIn('--channel', PF.record_only_flags())


def _stub(status='pass'):
    return mock.Mock(return_value=(status, 'stub'))


class InTheSteps(unittest.TestCase):
    """Both entry points run t1 (stubbed here) and a failed t1 fails them."""
    def stubs(self, mod, t1, s5=None):
        three = mock.Mock(return_value=('pass', 'stub', []))
        return [mock.patch.object(mod, n, _stub()) for n in ('step_patch_lf', 'step_service_tests', 'step_harness')] + [
            mock.patch.object(mod, 'step_search_fork_forms', s5 or _stub()),   # the gate's s5 (the fork-form test; 84 s with MIP_TOK)
            mock.patch.object(mod, 'step_patch_applies', mock.Mock(return_value=('pass', 'stub'))),
            mock.patch.object(mod, 'step_end_to_end', three), mock.patch.object(mod, 'step_queued_in_flight', three),
            mock.patch.object(mod, 'step_tools', t1)]

    def run_with(self, mod, t1, fn, argv, s5=None):
        ps = self.stubs(mod, t1, s5)
        for p in ps:
            p.start()
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = fn(argv)
            return rc, buf.getvalue()
        finally:
            for p in ps:
                p.stop()

    def test_preflight(self):
        with tempfile.TemporaryDirectory() as d:
            rc, out = self.run_with(PF, _stub('fail'), PF.main, ['--no-stamp', '--out', d])
            self.assertEqual(rc, 1)
            self.assertIn('[FAIL   ] t1 tools', out)
            rc, out = self.run_with(PF, _stub('skipped'), PF.main, ['--no-stamp', '--out', d])
            self.assertEqual(rc, 0)
            self.assertIn('SKIPPED (not passed): t1 tools', out)

    def test_integration_gate(self):
        gate = _load('integration_gate_t1', ROOT / 'scripts' / 'pc' / 'integration_gate.py')
        with tempfile.TemporaryDirectory() as d:
            rc, out = self.run_with(gate.PF, _stub('fail'), gate.main, ['--no-stamp', '--out', d, '--only'])
            self.assertEqual(rc, 1)
            self.assertIn('[FAIL   ] t1 tools', out)

    def test_integration_gate_s5(self):
        """The gate's step s5 (preflight.step_search_fork_forms): a failed s5 fails the gate, a skipped one is listed as not passed."""
        gate = _load('integration_gate_s5', ROOT / 'scripts' / 'pc' / 'integration_gate.py')
        with tempfile.TemporaryDirectory() as d:
            rc, out = self.run_with(gate.PF, _stub(), gate.main, ['--no-stamp', '--out', d, '--only'], s5=_stub('fail'))
            self.assertEqual(rc, 1)
            self.assertIn('[FAIL   ] s5 search fork forms', out)
            rc, out = self.run_with(gate.PF, _stub(), gate.main, ['--no-stamp', '--out', d, '--only'], s5=_stub('skipped'))
            self.assertIn('[SKIPPED] s5 search fork forms', out)

    def test_step_search_fork_forms_skips_without_a_tokenizer(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(PF.step_search_fork_forms(d)[0], 'skipped')
            self.assertEqual(PF.step_search_fork_forms('')[0], 'skipped')


TOK = os.environ.get('MIP_TOK', '')


@unittest.skipUnless(TOK and (Path(TOK) / 'tokenizer.json').exists() and PF.have_transformers(),
                     'MIP_TOK names no tokenizer folder, or transformers is not installed')
class EndToEnd(unittest.TestCase):
    def test_the_step_passes(self):
        with tempfile.TemporaryDirectory() as d:
            status, detail = PF.step_tools(TOK, Path(d) / 't1')
        self.assertEqual(status, 'pass', detail)


if __name__ == '__main__':
    unittest.main()
