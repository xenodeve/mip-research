"""answer_values_replay.py: the replay gate for values put in the final answer too (the developer, 2026-11-15: "we do not want to let
the model get a wrong value when software can compute it, anywhere in the decoding"), i.e. the arm without `--think-only`, on the
stored answers of the 2026-11-15 live run (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; arms B, B + --question-work, B + --question-close).

Each stored answer is replayed through tir4b's own Rollout (sim_replay.replay, recorded, the start puts given) as its own arm with
think_only off. A value the model then writes itself is followed; the replay stops at the first put the stored text does not hold
(where the model wrote another value: the place the mechanism acts). Printed: every put after `</think>`, its value checked again by
gate 3's checker, whether it sits inside `\\boxed{`, and the stop.
  python scripts/pc/answer_values_replay.py > results/round10/answer-values-replay.txt
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
sys.stdout.reconfigure(encoding='utf-8')
from question_work_replay import B   # noqa: E402  round 10's B
from gate3_values import value_right   # noqa: E402

PC = Path('C:/Users/xenod/mip-work/a100/pc')
ARMS = dict(b=B, bw=dict(B, question_work=True), bc=dict(B, question_close=True))
START = ('question line', 'question work', 'question close')


def main():
    from transformers import AutoTokenizer
    from tools.igc import tir4b
    from tools.igc.sim_replay import replay
    tok = AutoTokenizer.from_pretrained('C:/Users/xenod/mip-work/q4b-hf')
    IDS = tir4b.Ids(tok, [tok.convert_tokens_to_ids('<|endoftext|>')])
    close_id = tok.convert_tokens_to_ids('</think>')
    total = Counter()
    for card in ('qw-full-5060', 'qw-full-4070'):
        for arm, kw in ARMS.items():
            base = PC / card / arm
            recs = {(r['id'], r['sample']): r for r in json.loads((base / 'records.json').read_text(encoding='utf-8'))}
            for line in (base / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
                if not line.strip():
                    continue
                x = json.loads(line)
                k = (x['id'], x.get('sample', 0))
                rec = recs[k]
                start = max((s[1] for s in (x.get('spans') or []) if len(s) > 2 and s[2] in START), default=0)
                ids = x['out_ids'][start:]
                full = x['out_ids']   # `</think>` may be one of the start puts (--question-close): the final answer then starts at once
                close = max(0, next((i for i, t in enumerate(full) if t == close_id), len(full)) - start)
                res = replay(rec, ids, dict(kw, think_only=False), tok, IDS, recorded=True, given_start=True)
                total['answers'] += 1
                total['right (rule)'] += bool(rec.get('right'))
                puts = [e for e in res['events'] if e['kind'] in ('inline value', 'approx value') and e.get('verdict') != 'given'
                        and e['at'] > close]
                for e in puts:
                    before = tok.decode(ids[max(close, e['at'] - 60):e['at']])
                    boxed = '\\boxed{' in before[-30:]
                    ok = value_right(dict(what=e['kind'], expr=str(e.get('expr')), value=str(e.get('value'))), '')
                    side = 'right answers' if rec.get('right') else 'wrong answers'
                    total[f'puts in the final answer, {side}'] += 1
                    total[f'value {"right" if ok else "unchecked" if ok is None else "WRONG"}'] += 1
                    total[f'{e["kind"]}: {e.get("verdict") or "stop"}'] += 1
                    total['inside a box'] += boxed
                    print(f"{card} {arm} {k[0]}#{k[1]} ({'right' if rec.get('right') else 'WRONG'}): at {e['at'] - close} after </think>: "
                          f"{str(e.get('expr'))[:60]} = {str(e.get('value'))[:40]} -> value {ok}, {e.get('verdict')}"
                          f"{', IN A BOX' if boxed else ''}; model wrote {e.get('model', '')[:50]!r}")
                base = replay(rec, ids, kw, tok, IDS, recorded=True, given_start=True)   # the arm as it ran: where its own replay stops
                for name, r in (('as run', base), ('final answer too', res)):
                    stop = r['stop']
                    where = 'none' if stop is None else 'thinking' if stop['at'] <= close else 'final answer'
                    total[f'{name}: stop in the {where}'] += 1
                    if name == 'final answer too' and where == 'final answer':
                        total['final answer too: stopped ' + str(stop.get('verdict') or stop['kind'])] += 1
                        print(f"    stop {card} {arm} {k[0]}#{k[1]}: {stop['kind']} {stop.get('verdict')} at {stop['at'] - close} after "
                              f"</think>: {str(stop.get('expr'))[:50]} = {str(stop.get('value'))[:30]}; model wrote {stop.get('model', '')[:50]!r}")
                total['final answer tokens followed (as run)'] += max(0, base['followed'] - close)
                total['final answer tokens followed (final answer too)'] += max(0, res['followed'] - close)
                total['answers with a put in the final answer'] += bool(puts)
                total['answer tokens after </think>'] += len(ids) - close
    print(dict(total))


if __name__ == '__main__':
    main()
