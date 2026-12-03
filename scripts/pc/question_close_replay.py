"""question_close_replay.py: the replay gate for `--question-close` (AGENTS.md: zero misreads, every act read, vllm_refused 0) on round
10's stored B answers (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) of the rows the question line reaches.

Under --question-close the thinking is closed right after the question line (and, with --question-work, its working), so the model
writes its final answer at once. A replay cannot show what it would write there; it shows how MIP's answer-phase detectors (the answer
close, the answer rewind, the question quote) read a final answer that follows the closed line. Each stored B answer's final answer
(its text after `</think>`) is replayed through tir4b's own Rollout as arm B + --question-close and as BW + --question-close, the start
puts recorded as given. Printed per answer: where the replay stopped and why, every event past the start, and any refused request.
  python scripts/pc/question_close_replay.py > results/round10/question-close-replay.txt
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
sys.stdout.reconfigure(encoding='utf-8')
from question_work_replay import B, W   # noqa: E402  round 10's B, the arm both run on


def main():
    from transformers import AutoTokenizer
    from tools.igc import tir4b
    from tools.igc.sim_replay import replay
    tok = AutoTokenizer.from_pretrained('C:/Users/xenod/mip-work/q4b-hf')
    IDS = tir4b.Ids(tok, [tok.convert_tokens_to_ids('<|endoftext|>')])
    close_id = tok.convert_tokens_to_ids('</think>')
    tail = tok.encode(tir4b.LOOP_CLOSE, add_special_tokens=False)[2:]   # what the close puts after `</think>`
    rows = {}
    for line in (W / 'qw-rows.jsonl').read_text(encoding='utf-8').splitlines():
        if line.strip():
            x = json.loads(line)
            rows[x['id']] = x
    total = Counter()
    for card in ('r10-q-5060', 'r10-q-4070'):
        base = W / 'pc' / card / 'b'
        recs = {(r['id'], r['sample']): r for r in json.loads((base / 'records.json').read_text(encoding='utf-8'))}
        for line in (base / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            x = json.loads(line)
            k = (x['id'], x.get('sample', 0))
            if x['id'] not in rows:
                continue
            ids = x['out_ids']
            at = ids.index(close_id) + 1
            if ids[at:at + len(tail)] == tail:
                at += len(tail)
            answer = ids[at:]
            rec = dict(recs[k], question=rows[x['id']]['question'])
            for name, kw in (('bc', dict(B, question_close=True)), ('bwc', dict(B, question_work=True, question_close=True))):
                res = replay(rec, answer, kw, tok, IDS, recorded=True, given_start=True)
                start = [e['kind'] for e in res['events'] if e.get('verdict') == 'given']
                past = [e for e in res['events'] if e.get('verdict') != 'given']
                stop = (res['stop'] or {}).get('kind')
                total[f'{name} answers'] += 1
                total[f'{name} closed at the start'] += 'question close' in start
                total[f'{name} events past the start'] += len(past)
                total[f'{name} refused'] += len(res.get('refused', []))
                total[f'{name} stopped early'] += stop is not None
                total[f'{name} followed'] += res['followed']
                total[f'{name} tokens'] += len(answer)
                print(f"{name:3} {k[0]}#{k[1]}: start {start}; stop {stop} at {res['followed']} of {len(answer)}; past the start: "
                      f"{[(e['kind'], str(e.get('value'))[:40]) for e in past] or 'none'}; refused {len(res.get('refused', []))}")
    print(dict(total))


if __name__ == '__main__':
    main()
