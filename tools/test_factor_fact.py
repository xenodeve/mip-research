"""Unit tests for tools.igc.factor_fact and --factor-fact integration in tools.igc.tir4b."""
import math
import re
import sys
import unittest
from pathlib import Path

import sympy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.igc import factor_fact as ff, sim_replay as sr, tir4b
from tools.igc.mip_planner import Planner
from tools.test_igc_tir4b import TOK, IDS, SPECIAL


def _roll(**arm):
    defaults = dict(inline_calc=True, inline_plain=True, mathbackend=True, factor_fact=True)
    defaults.update(arm)
    return tir4b.Rollout(dict(id='q', suite='arith', question='Simplify 5647/1237763.', answer='5647/1237763'),
                         0, [1], tir4b.Arm(**defaults), IDS, TOK, seed=1)


class BpeLineTok:
    """Minimal tokenizer with merged `.\n` and `.\nSo` tokens to verify BPE newline-boundary safety."""
    def __init__(self):
        self.vocab = {**SPECIAL, '.\n': 272, '.\nSo': 273}
        self.inv = {v: k for k, v in self.vocab.items()}

    def encode(self, text, add_special_tokens=False):
        out, i = [], 0
        keys = sorted(self.vocab, key=len, reverse=True)
        while i < len(text):
            for s in keys:
                if text.startswith(s, i):
                    out.append(self.vocab[s])
                    i += len(s)
                    break
            else:
                out.append(1000 + ord(text[i]))
                i += 1
        return out

    def decode(self, ids):
        return ''.join(self.inv[i] if i in self.inv else chr(i - 1000) if i >= 1000 else '' for i in ids)

    def convert_tokens_to_ids(self, s):
        return self.vocab[s]

    def __len__(self):
        return 1200


class FactorFactDetectTests(unittest.TestCase):
    def _assert_fact_true(self, n, fact, gcd_pair=None):
        if sympy.isprime(n):
            self.assertTrue(fact.startswith(f'${n}$ is prime'), fact)
        else:
            fac = sympy.factorint(n)
            parts = [f'{p}^{{{e}}}' if e > 1 else str(p) for p, e in sorted(fac.items())]
            rhs = ' \\times '.join(parts)
            self.assertTrue(fact.startswith(f'${n} = {rhs}$'), fact)
        m = re.search(r'\\gcd\((\d+),\s*(\d+)\)\s*=\s*(\d+)', fact)
        if gcd_pair is not None:
            self.assertIsNotNone(m, fact)
            a, b, g = int(m.group(1)), int(m.group(2)), int(m.group(3))
            self.assertEqual((a, b), tuple(gcd_pair))
            self.assertEqual(g, math.gcd(a, b))
        else:
            self.assertIsNone(m, fact)

    def test_prime_trial_division_with_slash_and_div(self):
        lines = [
            '12301 / 2 = 6150.5',
            '12301 / 3 = 4100.333',
            r'12301 \div 5 = 2460.2',
            '12301 ÷ 7 = 1757.285',
            r'\frac{12301}{11} = 1118.27',
        ]
        got = ff.detect('\n'.join(lines))
        self.assertIsNotNone(got)
        n, fact, divs, gcd_pair = got
        self.assertEqual(n, 12301)
        self.assertEqual(divs, [2, 3, 5, 7, 11])
        self.assertIsNone(gcd_pair)
        self.assertEqual(fact, '$12301$ is prime.')
        self._assert_fact_true(n, fact, gcd_pair)

    def test_composite_euclid_product_avoids_quotient_double_count(self):
        # 2221234 = 2 * 1110617; trial-checking 3, 5, 7 + 4 (only 3 distinct primes so far -> None).
        four_only = [
            '2221234 = 2 * 1110617',
            '2221234 = 3 * 740411 + 1',
            r'2221234 = 4 \times 555308 + 2',
            r'2221234 = 5 \cdot 444246 + 4',
        ]
        self.assertIsNone(ff.detect('\n'.join(four_only)))
        # Adding a 4th prime (7) reaches 5 distinct divisors, 4 primes, 4 non-divisors.
        lines = four_only + ['2221234 = 7 * 317319 + 1']
        got = ff.detect(lines)
        self.assertIsNotNone(got)
        n, fact, divs, gcd_pair = got
        self.assertEqual(n, 2221234)
        self.assertEqual(divs, [2, 3, 4, 5, 7])
        self.assertEqual(fact, r'$2221234 = 2 \times 1110617$.')
        self._assert_fact_true(n, fact, gcd_pair)

    def test_latex_mod_mid_verbal_and_thousands_commas(self):
        lines = [
            'Check if 1,237,763 is prime:',
            r'Is it divisible by 7, 11? No.',
            r'1{,}237{,}763 \pmod{13} = 7',
            r'17 \nmid 1237763',
            r'1237763 \bmod 19 = 11',
        ]
        got = ff.detect(lines)
        self.assertIsNotNone(got)
        n, fact, divs, gcd_pair = got
        self.assertEqual(n, 1237763)
        self.assertEqual(divs, [7, 11, 13, 17, 19])
        self._assert_fact_true(n, fact, gcd_pair)

    def test_paired_gcd_included_and_small_or_trial_divisors_not_paired(self):
        # Earlier line wrote fraction 5647 / 1237763; later 1237763 is trial-divided by large primes > 100.
        lines = [
            r'We need to simplify \frac{5647}{1237763}.',
            '1237763 / 101 = 12255.07',
            '1237763 / 103 = 12017.11',
            '1237763 / 107 = 11567.87',
            '1237763 / 109 = 11355.62',
            '1237763 / 113 = 10953.65',
        ]
        got = ff.detect(lines)
        self.assertIsNotNone(got)
        n, fact, _, gcd_pair = got
        self.assertEqual(n, 1237763)
        self.assertEqual(gcd_pair, (5647, 1237763))
        self.assertEqual(fact, r'$1237763$ is prime; $\gcd(5647, 1237763) = 1$.')
        self._assert_fact_true(n, fact, gcd_pair)

    def test_clean_reductions_and_thresholds_do_not_trigger(self):
        # Clean fraction reduction: exact divisors only (non_divs == 0).
        self.assertIsNone(ff.detect([
            '2160 / 2 = 1080',
            '2160 / 3 = 720',
            '2160 / 5 = 432',
            '2160 / 6 = 360',
            '2160 / 9 = 240',
        ]))
        # Composite trial divisors only (only 2 primes: 2, 3 < 4).
        self.assertIsNone(ff.detect([
            '12301 / 2', '12301 / 3', '12301 / 4', '12301 / 6', '12301 / 8', '12301 / 9',
        ]))
        # Too few non-divisors: 210 = 2*3*5*7 has only 2 non-divisors (11, 13) among 6 checks.
        self.assertIsNone(ff.detect([
            '210 / 2', '210 / 3', '210 / 5', '210 / 7', '210 / 11', '210 / 13',
        ]))
        # Below MIN_N or above MAX_N or ignored.
        self.assertIsNone(ff.detect([f'97 / {d}' for d in (2, 3, 5, 7, 11)]))
        huge = 10 ** 15 + 3
        self.assertIsNone(ff.detect([f'{huge} / {d}' for d in (2, 3, 5, 7, 11)]))
        self.assertIsNone(ff.detect([f'12301 / {d}' for d in (2, 3, 5, 7, 11)], ignore={12301}))
        # Decimals ignored.
        self.assertIsNone(ff.detect([
            '123.01 / 2', '123.01 / 3', '123.01 / 5', '123.01 / 7', '123.01 / 11',
        ]))

    def test_window_limit_24_non_empty_lines(self):
        early = ['12301 / 2 = 6150.5', '12301 / 3 = 4100.3']
        filler = [f'step {k}: ok' for k in range(22)]
        late = ['12301 / 5 = 2460.2', '12301 / 7 = 1757.28', '12301 / 11 = 1118.27']
        # Only 3 divisors fall inside the last 24 non-empty lines -> does not trigger.
        self.assertIsNone(ff.detect(early + filler + late))
        # One more trial inside window: 4 in window < 5 -> None; fifth in window -> triggers.
        self.assertIsNone(ff.detect(early + filler[:-1] + ['12301 / 13 = 946.23'] + late))
        got = ff.detect(early + filler[:-2] + ['12301 / 13 = 946.23', '12301 / 17 = 723.58'] + late)
        self.assertIsNotNone(got)
        self.assertEqual(got[0], 12301)


class Tir4bFactorFactTests(unittest.TestCase):
    def test_injects_once_in_thinking_and_records_event(self):
        r = _roll()
        for ln in ('12301 / 2 = 6150.5\n', '12301 / 3 = 4100.33\n', '12301 / 5 = 2460.2\n', '12301 / 7 = 1757.28\n'):
            r.take(TOK.encode(ln))
        self.assertEqual([e for e in r.events if e['kind'] == 'factor fact'], [])
        cont = r.take(TOK.encode('12301 / 11 = 1118.27\n'))
        self.assertFalse(cont)
        ev = [e for e in r.events if e['kind'] == 'factor fact']
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]['num'], 12301)
        self.assertIn('$12301$ is prime.', TOK.decode(r.out))
        # Continuing with more divisors of the same 12301 never re-triggers.
        for d in (13, 17, 19, 23, 29, 31):
            r.take(TOK.encode(f'12301 / {d} = x\n'))
        self.assertEqual(len([e for e in r.events if e['kind'] == 'factor fact']), 1)

    def test_never_fires_in_answer_or_across_think_close(self):
        r = _roll()
        for ln in ('12301 / 2\n', '12301 / 3\n', '12301 / 5\n', '12301 / 7\n'):
            r.take(TOK.encode(ln))
        # Closing </think> at end of the 5th line skips intervention; phase transitions to answer.
        r.take(TOK.encode('12301 / 11\n</think>'))
        self.assertEqual(r.phase, 'answer')
        self.assertEqual([e for e in r.events if e['kind'] == 'factor fact'], [])
        for ln in ('12301 / 13\n', '12301 / 17\n', '12301 / 19\n', '12301 / 23\n', '12301 / 29\n'):
            r.take(TOK.encode(ln))
        self.assertEqual([e for e in r.events if e['kind'] == 'factor fact'], [])

    def test_chunk_cut_rewinds_thought_and_early_dropped(self):
        r = _roll()
        chunk = (
            '12301 / 2\n'
            '12301 / 3\n'
            '12301 / 5\n'
            '12301 / 7\n'
            '12301 / 11\n'
            '12301 / 13\n'
            '12301 / 17\n'
        )
        r.take(TOK.encode(chunk))
        dropped_text = '12301 / 13\n12301 / 17\n'
        ev = [e for e in r.events if e['kind'] == 'factor fact']
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]['cut_tokens'], len(TOK.encode(dropped_text)))
        self.assertEqual(r.early_dropped, len(TOK.encode(dropped_text)))
        self.assertEqual(r.thought, r.model_tokens())

    def test_merged_bpe_newline_tokens(self):
        tok = BpeLineTok()
        ids = tir4b.Ids(tok, [tok.convert_tokens_to_ids('<|im_end|>')])
        r = tir4b.Rollout(dict(id='q', suite='arith', question='?', answer='1'), 0, [1],
                          tir4b.Arm(inline_calc=True, inline_plain=True, factor_fact=True), ids, tok, seed=1)
        r.take(tok.encode('12301 / 2.\n12301 / 3.\n12301 / 5.\n12301 / 7.\n12301 / 11.\nSo'))
        # Must NOT cut mid-token inside `.\nSo`; waits cleanly until next newline ending.
        self.assertEqual([e for e in r.events if e['kind'] == 'factor fact'], [])
        r.take(tok.encode(' check.\n'))
        ev = [e for e in r.events if e['kind'] == 'factor fact']
        self.assertEqual(len(ev), 1)
        self.assertTrue(tok.decode(r.out).endswith('$12301$ is prime.\n'))

    def test_channel_queues_steer_plan(self):
        r = _roll(channel=True)
        for ln in ('12301 / 2\n', '12301 / 3\n', '12301 / 5\n', '12301 / 7\n', '12301 / 11\n'):
            r.take(TOK.encode(ln))
        ev = [e for e in r.events if e['kind'] == 'factor cut']
        self.assertEqual(len(ev), 1)
        self.assertEqual([e for e in r.events if e['kind'] == 'factor fact'], [])
        pieces = [TOK.decode([i]) for i in range(len(TOK))]
        plan = Planner(r, pieces).pending()
        self.assertIsNotNone(plan)
        self.assertEqual((plan.text, plan.kind, plan.expr), ('$12301$ is prime.\n', 'factor fact', '12301'))
        self.assertIsNone(Planner(r, pieces).pending())

    def test_sim_replay_and_arm_kwargs(self):
        arm_kw = sr.arm_kwargs('inline_calc,inline_plain,mathbackend,factor_fact')
        self.assertTrue(arm_kw.get('factor_fact'))
        five = (
            '12301 = 2 * 6150 + 1\n'
            '12301 = 3 * 4100 + 1\n'
            '12301 = 5 * 2460 + 1\n'
            '12301 = 7 * 1757 + 2\n'
            '12301 = 11 * 1118 + 3\n'
        )
        text = five + '12301 = 13 * 946 + 3\n</think>\n\\boxed{1}<|im_end|>'
        ids = TOK.encode(text)
        out = sr.replay(dict(id='q', right=False, answer='1'), ids, arm_kw, TOK, IDS, recorded=True)
        self.assertNotIn('refused', out)
        self.assertIsNotNone(out['stop'])
        self.assertEqual(out['stop']['kind'], 'factor fact')
        self.assertEqual(out['stop']['expr'], '12301')
        self.assertEqual(out['stop']['value'], '$12301$ is prime.')
        self.assertEqual(TOK.decode(ids[:out['stop']['at']]), five)

    def test_short_trace_ending_directly_in_think_close_is_not_interrupted(self):
        arm_kw = sr.arm_kwargs('inline_calc,inline_plain,mathbackend,factor_fact')
        text = '12301 / 2\n12301 / 3\n12301 / 5\n12301 / 7\n12301 / 11\n</think>\n\\boxed{12301}<|im_end|>'
        out = sr.replay(dict(id='q', right=True, answer='12301'), TOK.encode(text), arm_kw, TOK, IDS, recorded=True)
        self.assertTrue(out['to_end'])
        self.assertEqual(out['events'], [])


if __name__ == '__main__':
    unittest.main()
