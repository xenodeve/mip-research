"""question_work_replay.py: the replay gate for `--question-work` (AGENTS.md: zero misreads, every act read, vllm_refused 0) on round 10's
stored B answers (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) of the rows the question line reaches.

Each stored B answer is replayed twice through tir4b's own Rollout (tools/igc/sim_replay.replay, recorded): as arm B, and as arm B +
--question-work. The model "writes" its stored text after the question line in both; the only difference is the working put after the
line. Printed per answer: the events of each arm, where the replay stopped and why, and every event BW has that B has not (what the
working made a detector do). The text was written without the working, so this shows how MIP's own detectors read the working lines
(loop shapes, the echo guard, the quote scan, inline puts), not what the model would write after it.
  python scripts/pc/question_work_replay.py > results/round10/question-work-replay.txt
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

W = Path('C:/Users/xenod/mip-work/a100')
B = dict(inline_calc=True, mathbackend=True, inline_plain=True, inline_style='general', no_digit_join=True, guard_progress=True,
         loop_close=True, answer_close=True, early_cycle=True, shape_cap=1024, cover_cap=32768, think_only=True, question_quote=True,
         approx_put=True, answer_rewind=2, letter_count=True, question_line=True, long_value=True)


def main():
    from transformers import AutoTokenizer
    from tools.igc import tir4b
    from tools.igc.question_read import read_exact
    from tools.igc.question_work import work_lines
    from tools.igc.sim_replay import replay
    tok = AutoTokenizer.from_pretrained('C:/Users/xenod/mip-work/q4b-hf')
    IDS = tir4b.Ids(tok, [tok.convert_tokens_to_ids('<|endoftext|>')])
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
            row = rows[x['id']]
            got = read_exact(row['question'])
            work = work_lines(got[0], got[1])
            head = tok.encode(f'{got[0]} = {tir4b.spelled(got[1])}\n', add_special_tokens=False)
            ids = x['out_ids']
            assert ids[:len(head)] == head, k   # B's stored answer starts with the line it put
            rec = dict(recs[k], question=row['question'])
            res = {}
            for name, kw in (('b', B), ('bw', dict(B, question_work=True))):
                res[name] = replay(rec, ids[len(head):], kw, tok, IDS, recorded=True, given_start=True)
            ev = {n: Counter(e['kind'] if e['kind'] != 'inline value' else 'inline ' + str(e.get('verdict')) for e in res[n]['events'])
                  for n in res}
            extra = ev['bw'] - ev['b']
            total['answers'] += 1
            total['with a working'] += bool(work)
            total['bw events not in b'] += sum(extra.values())
            total['refused'] += sum(len(res[n].get('refused', [])) for n in res)
            stop = {n: (res[n]['stop'] or {}).get('kind') for n in res}
            total['stops differ'] += stop['b'] != stop['bw']
            total['b followed'] += res['b']['followed']
            total['bw followed'] += res['bw']['followed']
            total['tokens'] += len(ids) - len(head)
            print(f"{k[0]}#{k[1]} ({len(work)} working lines): b stop {stop['b']} at {res['b']['followed']}, bw stop {stop['bw']} at "
                  f"{res['bw']['followed']} of {len(ids) - len(head)}; "
                  f"bw events not in b: {dict(extra) or 'none'}")
            for e in res['bw']['events']:
                if e['kind'] not in ('inline value',) and e['kind'] in extra:
                    print(f"    bw {e['kind']} at {e['at']}: {str(e.get('expr'))[:80]!r} {str(e.get('value'))[:60]!r}")
    print(dict(total))


if __name__ == '__main__':
    main()
