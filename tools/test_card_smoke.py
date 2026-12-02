"""The card smoke (2026-11-27: the L4 and the A100 compared on the same real workload): the sampler's summary, the opt-in --metrics
of run_concurrent's server line, the build architecture of setup_l4.sh (89 unless set), and the stage script's syntax."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'colab'))
import card_sampler  # noqa: E402
import run_concurrent  # noqa: E402


class Summary(unittest.TestCase):
    def write(self, recs):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        p = Path(d, 's.jsonl')
        p.write_text(''.join(json.dumps(r) + '\n' for r in recs), encoding='utf-8')
        return p

    def test_tok_s_from_the_counter_after_the_start(self):
        recs = [{'t': 0, 'load1': 1.0, 'metrics_error': 'down'},
                {'t': 60, 'load1': 2.0, 'tokens_predicted_total': 0, 'inflight_decoded': 100, 'depth_mean': 50, 'gpu_util': 90,
                 'mem_used_mib': 10},
                {'t': 180, 'load1': 3.0, 'tokens_predicted_total': 1000, 'inflight_decoded': 300, 'depth_mean': 900, 'gpu_util': 95,
                 'mem_used_mib': 12},
                {'t': 300, 'load1': 2.5, 'tokens_predicted_total': 2000, 'inflight_decoded': 500, 'depth_mean': 1700, 'gpu_util': 97,
                 'mem_used_mib': 12}]
        s = card_sampler.summarize(self.write(recs))
        self.assertEqual(s['tokens'], 1200)            # live counts 1300 at t 180 (120 s after the first) and 2500 at t 300
        self.assertEqual(s['tok_s'], 10.0)
        self.assertEqual(s['depth_mean_start'], 900)
        self.assertEqual(s['depth_mean_end'], 1700)
        self.assertEqual(s['load1_max'], 3.0)

    def test_no_counter_is_no_measurement(self):
        s = card_sampler.summarize(self.write([{'t': 0, 'metrics_error': 'down'}, {'t': 60, 'metrics_error': 'down'}]))
        self.assertIsNone(s['tok_s'])


class Slots(unittest.TestCase):
    """The /slots shape at llama.cpp 1deefcca3 (server-context.cpp to_json): next_token is a list of one object (the L4 card smoke
    of 2026-11-27 crashed on it)."""

    def test_list_shaped_next_token(self):
        slots = [{'id': 0, 'is_processing': True, 'n_prompt_tokens': 400, 'next_token': [{'n_decoded': 100, 'n_remain': -1}]},
                 {'id': 1, 'is_processing': True, 'n_prompt_tokens': 1000, 'next_token': [{'n_decoded': 50}]},
                 {'id': 2, 'is_processing': False, 'n_prompt_tokens': 9, 'next_token': [{'n_decoded': 7}]},
                 {'id': 3, 'is_processing': True}]
        v = card_sampler.slots_view(slots)
        self.assertEqual(v['slots_processing'], 2)
        self.assertEqual(v['inflight_decoded'], 150)
        self.assertEqual(v['depth_mean'], 775.0)
        self.assertEqual(v['depth_max'], 1050)

    def test_object_shaped_next_token_and_junk(self):
        v = card_sampler.slots_view([{'is_processing': True, 'next_token': {'n_decoded': 5}}, 'junk', {'is_processing': True,
                                                                                                    'next_token': []}])
        self.assertEqual(v['inflight_decoded'], 5)
        self.assertEqual(card_sampler.slots_view({'not': 'a list'})['slots_processing'], 0)


class Metrics(unittest.TestCase):
    def spec(self, env):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        Path(d, 'concurrent-arms.jsonl').write_text(json.dumps(dict(arm='a', port=1, out=d, budget_min=None, log='x', cmd=['x'])) + '\n',
                                                    encoding='utf-8')
        old = os.environ.pop('SERVER_METRICS', None)
        try:
            if env is not None:
                os.environ['SERVER_METRICS'] = env
            return run_concurrent.make_spec(d, 8095, 8093, 60, 'srv', 'g.gguf', 524288, 9, 'tokprob', 4, 'pilot', '.')
        finally:
            os.environ.pop('SERVER_METRICS', None)
            if old is not None:
                os.environ['SERVER_METRICS'] = old

    def test_metrics_only_when_asked(self):
        self.assertNotIn('--metrics', self.spec(None)['server'])
        self.assertNotIn('--metrics', self.spec('0')['server'])
        self.assertIn('--metrics', self.spec('1')['server'])


class Setup(unittest.TestCase):
    def test_arch_defaults_to_89_and_both_builds_use_it(self):
        s = (ROOT / 'scripts' / 'colab' / 'setup_l4.sh').read_text(encoding='utf-8')
        self.assertIn('CUDA_ARCH="${CUDA_ARCH:-89}"', s)
        self.assertEqual(s.count('-DCMAKE_CUDA_ARCHITECTURES="$CUDA_ARCH"'), 2)
        self.assertNotIn('-DCMAKE_CUDA_ARCHITECTURES=89', s)

    @unittest.skipUnless(shutil.which('bash'), 'no bash')
    def test_stage_script_parses(self):
        for name in ('card_smoke.sh', 'setup_l4.sh'):
            r = subprocess.run([shutil.which('bash'), '-n', str(ROOT / 'scripts' / 'colab' / name)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == '__main__':
    unittest.main()
