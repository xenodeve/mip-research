"""Ports the tests, the preflight and the integration gate take (tools/igc/free_port.py).

LANTA job 6811778 (a shared node): tools.test_integration_gate.InteractionFaultIsCaught failed with `OSError: [Errno 98] Address
already in use` at ChannelService.start. The port came from `bind(('127.0.0.1', 0))`, read back and closed: a port of the kernel's
ephemeral range, which tir4b's per-request connections and every other job on the node draw their source ports from, so it can be
taken between the choosing and the binding. A free port is chosen below that range, checked by a bind, and a step that still meets
the clash runs again with new ports (at most three tries).
"""
import importlib.util
import os
import socket
import unittest
from unittest import mock
from pathlib import Path

from tools.igc import free_port as FP

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FreePort(unittest.TestCase):
    def test_a_busy_port_is_skipped(self):
        """The first draws are ports held busy (as 8095, the default channel port, is on a shared node): none is returned."""
        held = []
        try:
            for _ in range(3):
                s = socket.socket()
                s.bind(('127.0.0.1', 0))
                s.listen(1)
                held.append(s)
            busy = [s.getsockname()[1] for s in held]
            draws = iter(busy + [FP.LOW + 1])
            with mock.patch.object(FP.random, 'randrange', lambda lo, hi: next(draws)):
                got = FP.free_port()
            self.assertNotIn(got, busy)
            self.assertEqual(got, FP.LOW + 1)
        finally:
            for s in held:
                s.close()

    def test_the_default_ports_busy(self):
        """With 8093 and 8095 (the fake server's and the channel's defaults) held, the ports chosen are neither and are bindable."""
        held = []
        try:
            for p in (8093, 8095):
                s = socket.socket()
                try:
                    s.bind(('127.0.0.1', p))
                except OSError:
                    s.close()   # held by another process already: the same situation
                    continue
                s.listen(1)
                held.append(s)
            ports = FP.free_ports(6)
            self.assertEqual(len(set(ports)), 6)
            self.assertFalse({8093, 8095} & set(ports))
            for p in ports:
                with socket.socket() as t:
                    t.bind(('127.0.0.1', p))
        finally:
            for s in held:
                s.close()

    def test_below_the_ephemeral_range(self):
        for p in FP.free_ports(20):
            self.assertTrue(FP.LOW <= p < FP.HIGH, p)
        self.assertLess(FP.HIGH, 32768)   # Linux's ip_local_port_range starts there, Windows' at 49152

    def test_falls_back_to_the_kernel_when_the_range_is_exhausted(self):
        with mock.patch.object(FP, '_bindable', lambda p: False):
            p = FP.free_port()
        self.assertTrue(0 < p < 65536)


class RetryOnPortClash(unittest.TestCase):
    CLASH = 'Traceback ...\nOSError: [Errno 98] Address already in use'

    def test_clash_then_pass_runs_again(self):
        calls = []

        def step():
            calls.append(1)
            return ('fail', self.CLASH, []) if len(calls) < 3 else ('pass', 'ok', [])

        self.assertEqual(FP.retry_on_port_clash(step)(), ('pass', 'ok', []))
        self.assertEqual(len(calls), 3)

    def test_bounded_to_three_tries(self):
        calls = []

        def step():
            calls.append(1)
            return 'fail', self.CLASH

        self.assertEqual(FP.retry_on_port_clash(step)()[0], 'fail')
        self.assertEqual(len(calls), 3)

    def test_another_failure_is_not_retried(self):
        calls = []

        def step():
            calls.append(1)
            return 'fail', 'service errors: 1'

        FP.retry_on_port_clash(step)()
        self.assertEqual(len(calls), 1)

    def test_windows_wording(self):
        self.assertTrue(FP.is_port_clash('OSError: [WinError 10048] Only one usage of each socket address'))
        self.assertTrue(FP.is_port_clash('bind: Address already in use'))
        self.assertFalse(FP.is_port_clash('Connection refused'))

    def test_signature_is_kept(self):
        import inspect

        def step(a, b=2, *, c=3):
            return 'pass', ''
        self.assertEqual(list(inspect.signature(FP.retry_on_port_clash(step)).parameters), ['a', 'b', 'c'])


class PreflightStepsRetry(unittest.TestCase):
    def test_the_end_to_end_steps_are_wrapped(self):
        PF = load('preflight_ports_t', ROOT / 'scripts' / 'pc' / 'preflight.py')
        for name in ('step_end_to_end', 'step_queued_in_flight', 'step_tools', 'run_synthetic'):
            self.assertTrue(hasattr(getattr(PF, name), '__wrapped__'), name)
        self.assertIs(PF.free_port, FP.free_port)

    def test_a_clash_in_a_step_is_met_with_new_ports(self):
        """step_end_to_end with the tir4b of the run failing once on a taken port: it runs again and passes (fake run function)."""
        PF = load('preflight_ports_t2', ROOT / 'scripts' / 'pc' / 'preflight.py')
        seen = []

        @FP.retry_on_port_clash
        def step(tok, out):
            seen.append(PF.free_port())
            return ('fail', 'OSError: [Errno 98] Address already in use') if len(seen) == 1 else ('pass', 'ok')

        self.assertEqual(step('t', 'o'), ('pass', 'ok'))
        self.assertEqual(len(seen), 2)


@unittest.skipUnless(os.environ.get('MIP_TOK') and (Path(os.environ.get('MIP_TOK', '.')) / 'tokenizer.json').exists(),
                     'MIP_TOK names no tokenizer folder')
class EndToEndWithDefaultPortsBusy(unittest.TestCase):
    def test_the_end_to_end_step_passes_with_8093_and_8095_held(self):
        import tempfile
        PF = load('preflight_ports_t3', ROOT / 'scripts' / 'pc' / 'preflight.py')
        held = []
        try:
            for p in (8093, 8095):
                s = socket.socket()
                try:
                    s.bind(('127.0.0.1', p))
                except OSError:
                    s.close()
                    continue
                s.listen(1)
                held.append(s)
            with tempfile.TemporaryDirectory() as d:
                status, detail, _ = PF.step_end_to_end(os.environ['MIP_TOK'], Path(d) / 'e2e', live=1, answers=PF.ANSWERS[:1], required=())
            self.assertEqual(status, 'pass', detail)
        finally:
            for s in held:
                s.close()


if __name__ == '__main__':
    unittest.main()
