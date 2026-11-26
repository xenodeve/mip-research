"""Unit tests for tools.igc.fork_probe using a local mock llama-server /completion HTTP endpoint."""
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.igc import fork_probe, tir4b
from tools.test_igc_tir4b import IDS, SPECIAL, TOK


def _transformers_or_stand_in():
    """{} when `transformers` imports; else {'transformers': the stand-in package} (scripts/pc/stand_in_hf/transformers, the stand-in
    tokenizer the PC preflight uses), so the test runs the real fork_probe.main on a machine without transformers. It is put in
    sys.modules for this test alone; the test then patches AutoTokenizer and GenerationConfig on it as on the real package."""
    try:
        import transformers  # noqa: F401
        return {}
    except ImportError:
        import importlib.util
        init = Path(__file__).resolve().parents[1] / 'scripts' / 'pc' / 'stand_in_hf' / 'transformers' / '__init__.py'
        spec = importlib.util.spec_from_file_location('transformers', init)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return {'transformers': module}


class _FakeArgs:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def _start_server(responder):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != '/completion':
                self.send_response(404)
                self.end_headers()
                return
            length = int(self.headers.get('Content-Length', '0'))
            body = json.loads(self.rfile.read(length).decode('utf-8'))
            requests.append(body)
            reply = responder(body, len(requests))
            payload = json.dumps(reply).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format, *args):
            pass

    srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, t, requests


class ForkProbeTests(unittest.TestCase):
    def _factor_row(self):
        prompt = TOK.encode('Simplify 12301.')
        prefix_text = '12301 / 2\n12301 / 3\n12301 / 5\n12301 / 7\n12301 / 11\n'
        prefix_ids = TOK.encode(prefix_text)
        return dict(
            id='dev1_a__dm_div_big-1395#0',
            orig_id='dm_div_big-1395',
            orig_sample=0,
            orig_seed=1,
            orig_key='dm_div_big-1395#0',
            fork_kind='factor_fact',
            suite='arith',
            answer='1',
            question='Simplify 12301.',
            orig_right=False,
            api_verdict='different',
            orig_tokens=20000,
            arm_kw=dict(
                inline_calc=True, inline_plain=True, mathbackend=True, think_only=True,
                no_digit_join=True, guard_progress=True, loop_close=True, answer_close=True,
                early_cycle=True, shape_cap=1024, cover_cap=32768,
            ),
            num=12301,
            fact='$12301$ is prime.',
            prompt_ids=prompt,
            prefix_ids=prefix_ids,
            prefix_spans=[],
        )

    def _rewind_row(self):
        prompt = TOK.encode('Find x.')
        prefix_ids = TOK.encode('Let me solve.\n</think>\n')
        return dict(
            id='miss1_a__stdmath-97b18f58#0',
            orig_id='stdmath-97b18f58',
            orig_sample=0,
            orig_seed=1,
            orig_key='stdmath-97b18f58#0',
            fork_kind='answer_rewind',
            suite='stdmath',
            answer='42',
            question='Find x.',
            orig_right=False,
            api_verdict='different',
            orig_tokens=15000,
            arm_kw=dict(
                inline_calc=True, inline_plain=True, mathbackend=True, think_only=True,
                no_digit_join=True, guard_progress=True, loop_close=True, answer_close=True,
                early_cycle=True, shape_cap=1024, cover_cap=32768,
            ),
            cut_tokens=500,
            prompt_ids=prompt,
            prefix_ids=prefix_ids,
            prefix_spans=[[len(prefix_ids) - 2, len(prefix_ids), 'loop close']],
        )

    def test_factor_fact_base_vs_treat(self):
        row = self._factor_row()
        fact_toks = TOK.encode('$12301$ is prime.\n')
        expected_treat_prompt = row['prompt_ids'] + row['prefix_ids'] + fact_toks

        def responder(body, _n):
            has_fact = body['prompt'] == expected_treat_prompt
            reply_text = '\n12301 / 13\n12301 / 17\n</think>\n\\boxed{1}' if has_fact else '\n12301 / 13\n</think>\n\\boxed{0}'
            return dict(tokens=TOK.encode(reply_text) + [SPECIAL['<|im_end|>']], stop_type='eos')

        srv, thread, reqs = _start_server(responder)
        try:
            url = f'http://127.0.0.1:{srv.server_port}'
            post = fork_probe._make_http_post(url)
            with tempfile.TemporaryDirectory() as tmp:
                base_out = Path(tmp) / 'base'
                treat_out = Path(tmp) / 'treat'
                base_recs, base_rep = fork_probe.run_forks(
                    [row], _FakeArgs(model='unused', server=url, forks='f.jsonl', out=str(base_out),
                                      arm='base', kind='factor_fact', samples=1, seed=1, live=1),
                    TOK, IDS, post,
                )
                treat_recs, treat_rep = fork_probe.run_forks(
                    [row], _FakeArgs(model='unused', server=url, forks='f.jsonl', out=str(treat_out),
                                      arm='treat', kind='factor_fact', samples=1, seed=1, live=1),
                    TOK, IDS, post,
                )
                self.assertEqual(reqs[0]['prompt'], row['prompt_ids'] + row['prefix_ids'])
                self.assertEqual(reqs[1]['prompt'], expected_treat_prompt)
                self.assertEqual(base_rep['right'], 0)
                self.assertEqual(treat_rep['right'], 1)
                self.assertFalse(any(e['kind'] == 'factor fact' for e in base_recs[0]['events']))
                ff_events = [e for e in treat_recs[0]['events'] if e['kind'] == 'factor fact']
                self.assertEqual(len(ff_events), 1)
                self.assertEqual(treat_recs[0]['orig_key'], 'dm_div_big-1395#0')
                self.assertEqual(treat_recs[0]['fork_prefix_tokens'], len(row['prefix_ids']))
                self.assertGreater(treat_recs[0]['continuation_tokens'], len(fact_toks))
                self.assertTrue((treat_out / 'records.json').exists())
                self.assertTrue((treat_out / 'ids.jsonl').exists())
                self.assertTrue((treat_out / 'report.json').exists())
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=2)

    def test_answer_rewind_base_vs_treat_reseed(self):
        row = self._rewind_row()
        loop_chunk = 'Initial value.\n' + 'Wait, let me recheck the decimal value carefully.\n' * 22
        init_seeds = []

        def responder(body, _n):
            prompt_tail = TOK.decode(body['prompt'][-80:])
            if prompt_tail.endswith(tir4b.ANSWER_CLOSE):
                return dict(tokens=TOK.encode('\\boxed{0}\n'), stop_type='word', stopping_word='\n')
            if not init_seeds:
                init_seeds.append(body['seed'])
            if body['seed'] == init_seeds[0]:
                return dict(tokens=TOK.encode(loop_chunk), stop_type='limit')
            return dict(tokens=TOK.encode('\\boxed{42}.') + [SPECIAL['<|im_end|>']], stop_type='eos')

        srv, thread, reqs = _start_server(responder)
        try:
            url = f'http://127.0.0.1:{srv.server_port}'
            post = fork_probe._make_http_post(url)
            with tempfile.TemporaryDirectory() as tmp:
                base_out = Path(tmp) / 'base'
                treat_out = Path(tmp) / 'treat'
                base_recs, base_rep = fork_probe.run_forks(
                    [row], _FakeArgs(model='unused', server=url, forks='f.jsonl', out=str(base_out),
                                      arm='base', kind='answer_rewind', samples=1, seed=1, live=1),
                    TOK, IDS, post,
                )
                init_seeds.clear()
                treat_recs, treat_rep = fork_probe.run_forks(
                    [row], _FakeArgs(model='unused', server=url, forks='f.jsonl', out=str(treat_out),
                                      arm='treat', kind='answer_rewind', samples=1, seed=1, live=1),
                    TOK, IDS, post,
                )
                self.assertEqual(base_rep['right'], 0)
                self.assertEqual(treat_rep['right'], 1)
                self.assertTrue(any(e['kind'] == 'answer close' for e in base_recs[0]['events']))
                self.assertFalse(any(e['kind'] == 'answer rewind' for e in base_recs[0]['events']))
                rw = [e for e in treat_recs[0]['events'] if e['kind'] == 'answer rewind']
                self.assertEqual(len(rw), 1)
                self.assertEqual(rw[0]['rewind'], 1)
                self.assertFalse(any(e['kind'] == 'answer close' for e in treat_recs[0]['events']))
                self.assertGreaterEqual(len(reqs), 4)
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=2)

    def test_main_cli_with_mocked_tokenizer_and_server(self):
        row_f = self._factor_row()
        row_r = self._rewind_row()

        def responder(body, _n):
            return dict(tokens=TOK.encode('</think>\n\\boxed{1}') + [SPECIAL['<|im_end|>']], stop_type='eos')

        srv, thread, _ = _start_server(responder)
        try:
            url = f'http://127.0.0.1:{srv.server_port}'
            with tempfile.TemporaryDirectory() as tmp:
                tp = Path(tmp)
                model_dir = tp / 'model'
                model_dir.mkdir()
                (model_dir / 'config.json').write_text(json.dumps({'eos_token_id': SPECIAL['<|im_end|>']}), encoding='utf-8')
                forks_path = tp / 'forks.jsonl'
                forks_path.write_text(json.dumps(row_f) + '\n' + json.dumps(row_r) + '\n', encoding='utf-8')
                out_dir = tp / 'out'
                fake_gen = mock.Mock()
                fake_gen.from_pretrained.side_effect = OSError('no generation_config')
                class _TokWrap:
                    eos_token_id = SPECIAL['<|im_end|>']
                    def __getattr__(self, name):
                        return getattr(TOK, name)
                    def __len__(self):
                        return len(TOK)
                with mock.patch.dict(sys.modules, _transformers_or_stand_in()), \
                        mock.patch('transformers.AutoTokenizer') as m_tok, \
                        mock.patch('transformers.GenerationConfig', fake_gen), \
                        mock.patch('tools.igc.fork_probe.tir4b.Ids', return_value=IDS):
                    m_tok.from_pretrained.return_value = _TokWrap()
                    fork_probe.main([
                        '--model', str(model_dir),
                        '--server', url,
                        '--forks', str(forks_path),
                        '--out', str(out_dir),
                        '--arm', 'treat',
                        '--kind', 'factor_fact',
                        '--samples', '1',
                        '--live', '1',
                    ])
                rep = json.loads((out_dir / 'report.json').read_text(encoding='utf-8'))
                self.assertEqual(rep['rows'], 1)
                self.assertEqual(rep['answers'], 1)
                self.assertEqual(rep['right'], 1)
                recs = json.loads((out_dir / 'records.json').read_text(encoding='utf-8'))
                self.assertEqual(len(recs), 1)
                self.assertEqual(recs[0]['orig_key'], 'dm_div_big-1395#0')
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=2)


if __name__ == '__main__':
    unittest.main()
