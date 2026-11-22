"""Unit tests for --loop-trim (trimming duplicate thinking-loop rounds before </think>) and fork_probe loop_trim mode."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.igc import fork_probe, sim_replay as sr, tir4b
from tools.test_fork_probe import _FakeArgs, _start_server
from tools.test_igc_tir4b import IDS, SPECIAL, TOK


class LoopTrimTests(unittest.TestCase):
    def test_trims_duplicate_rounds_before_loop_close_keeping_round_one(self):
        prefix = 'Step 1: x = 42!\n'
        unit = 'Wait, let me recheck the whole calculation carefully from the very beginning again.\n'
        r = tir4b.Rollout(
            dict(id='q', suite='arith', question='Find x.', answer='42'),
            0, [1], tir4b.Arm(loop_close=True, early_cycle=True, loop_trim=True), IDS, TOK, seed=1,
        )
        r.take(TOK.encode(prefix + unit * 6))
        self.assertEqual(r.phase, 'answer')
        lc = [e for e in r.events if e['kind'] == 'loop close']
        self.assertEqual(len(lc), 1)
        self.assertEqual(lc[0]['cut_tokens'], len(TOK.encode(unit * 5)) + 1)  # trailing '\n' shared with prefix
        self.assertEqual(TOK.decode(r.out), prefix + unit.rstrip('\n') + tir4b.LOOP_CLOSE)

    def test_prunes_inline_spans_inside_trimmed_loop_tail(self):
        prefix = 'Setup done!\n'
        unit = 'Wait, check 6*7 ='
        val = ' 42'
        tail_txt = ' again carefully.\n'
        r = tir4b.Rollout(
            dict(id='q', suite='arith', question='Find x.', answer='42'),
            0, [1], tir4b.Arm(inline_calc=True, inline_plain=True, loop_close=True, early_cycle=True, loop_trim=True),
            IDS, TOK, seed=1,
        )
        r.take(TOK.encode(prefix))
        for _ in range(20):
            if r.phase != 'think':
                break
            r.take(TOK.encode(unit))
            if r.phase != 'think':
                break
            if not TOK.decode(r.out).endswith(val):
                r.take(TOK.encode(val))
            r.take(TOK.encode(tail_txt))
        self.assertEqual(r.phase, 'answer')
        for s, e, _ in r.spans:
            self.assertLessEqual(e, len(r.out))
            self.assertLess(s, e)
        self.assertTrue(TOK.decode(r.out).endswith(tir4b.LOOP_CLOSE))

    def test_no_effect_on_clean_non_looping_answer(self):
        text = 'Step 1: $6 \\times 7 = 42$.\n</think>\n\\boxed{42}<|im_end|>'
        out = sr.replay(
            dict(id='q', right=True, answer='42'), TOK.encode(text),
            sr.arm_kwargs('inline_calc,inline_plain,loop_close,early_cycle,loop_trim'), TOK, IDS, recorded=True,
        )
        self.assertTrue(out['to_end'])
        self.assertNotIn('refused', out)

    def test_sim_replay_stops_at_trimmed_loop_close_with_zero_refusals(self):
        unit = 'Wait, let me recheck the sum of the two parts again, the first part and the second part, carefully now.\n'
        ids = TOK.encode('Result = 42!\n' + unit * 7 + tir4b.LOOP_CLOSE + '\\boxed{42}<|im_end|>')
        arm = sr.arm_kwargs('loop_close,early_cycle,loop_trim')
        out = sr.replay(dict(id='q', right=True, answer='42'), ids, arm, TOK, IDS, recorded=True)
        self.assertNotIn('refused', out)
        self.assertIsNotNone(out['stop'])
        self.assertEqual(out['stop']['kind'], 'loop close')
        self.assertEqual(out['stop']['cut_tokens'], len(TOK.encode(unit * 5)) + 1)

    def test_fork_probe_loop_trim_base_vs_treat(self):
        prompt = TOK.encode('Find x.')
        unit = 'Wait, check again.\n'
        base_pre = TOK.encode('x = 42.\n' + unit * 6 + tir4b.LOOP_CLOSE)
        treat_pre = TOK.encode('x = 42.\n' + unit + tir4b.LOOP_CLOSE)
        row = dict(
            id='miss1_a__stdmath-fbf10ed4#1',
            orig_id='stdmath-fbf10ed4',
            orig_sample=1,
            orig_seed=1,
            orig_key='stdmath-fbf10ed4#1',
            fork_kind='loop_trim',
            suite='stdmath',
            answer='42',
            question='Find x.',
            orig_right=False,
            api_verdict='different',
            orig_tokens=17000,
            arm_kw=dict(loop_close=True, answer_close=True, early_cycle=True, shape_cap=1024, cover_cap=32768),
            prompt_ids=prompt,
            prefix_ids=base_pre,
            prefix_spans=[[len(base_pre) - len(TOK.encode(tir4b.LOOP_CLOSE)), len(base_pre), 'loop close']],
            treat_prefix_ids=treat_pre,
            treat_prefix_spans=[[len(treat_pre) - len(TOK.encode(tir4b.LOOP_CLOSE)), len(treat_pre), 'loop close']],
        )

        def responder(body, _n):
            trimmed = body['prompt'] == prompt + treat_pre
            ans = '\\boxed{42}.' if trimmed else '\\boxed{0}.'
            return dict(tokens=TOK.encode(ans) + [SPECIAL['<|im_end|>']], stop_type='eos')

        srv, thread, reqs = _start_server(responder)
        try:
            url = f'http://127.0.0.1:{srv.server_port}'
            post = fork_probe._make_http_post(url)
            with tempfile.TemporaryDirectory() as tmp:
                _, brep = fork_probe.run_forks(
                    [row], _FakeArgs(model='u', server=url, forks='f.jsonl', out=str(Path(tmp) / 'b'),
                                     arm='base', kind='loop_trim', samples=1, seed=1, live=1),
                    TOK, IDS, post,
                )
                _, trep = fork_probe.run_forks(
                    [row], _FakeArgs(model='u', server=url, forks='f.jsonl', out=str(Path(tmp) / 't'),
                                     arm='treat', kind='loop_trim', samples=1, seed=1, live=1),
                    TOK, IDS, post,
                )
                self.assertEqual(reqs[0]['prompt'], prompt + base_pre)
                self.assertEqual(reqs[1]['prompt'], prompt + treat_pre)
                self.assertEqual((brep['right'], trep['right']), (0, 1))
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=2)


if __name__ == '__main__':
    unittest.main()
