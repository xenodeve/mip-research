"""search_bound_sim.py: the replay of `--search-bound` (tools/igc/search_bound.py) on stored records, no model.

For every answer, the thinking and the final answer are read line by line as the model wrote them; at each line end the detector reads
the phase's text so far. The first fire in each phase is reported: where (tokens into the answer), what software would state, the
tokens the phase still ran after it (what the close would stop; the model's text after a close is unknown, so it is an upper bound),
how the answer finished (rule), and whether the model had already written the fact itself (`N is prime`, or N's factorization).
Every fire on an answer that finished right is printed, to be read. tir4b's own check runs at request ends, not at every line, so the
live fire comes up to one request later.
  python scripts/pc/search_bound_sim.py LABEL=DIR[,DIR...] ...
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')


def main():
    from transformers import AutoTokenizer
    from tools.igc.search_bound import past_root_search, search_fact
    from tools.igc.select_rows import right
    tok = AutoTokenizer.from_pretrained('C:/Users/xenod/mip-work/q4b-hf')
    close_id = tok.convert_tokens_to_ids('</think>')
    for spec in sys.argv[1:]:
        label, dirs = spec.split('=', 1)
        c, fires = Counter(), []
        for d in dirs.split(','):
            d = Path(d)
            arm = json.loads((d / 'arm.json').read_text(encoding='utf-8'))
            rows = {}
            rows_path = Path(arm['rows'])
            if not rows_path.is_absolute():   # the A100 arms name their rows file relative to the round's folder (a100/)
                rows_path = d.parent.parent / rows_path
            for x in rows_path.read_text(encoding='utf-8').splitlines():
                if x.strip():
                    x = json.loads(x)
                    rows[x['id']] = x
            recs = {(r['id'], r.get('sample', 0)): r for r in json.loads((d / 'records.json').read_text(encoding='utf-8'))}
            for x in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
                if not x.strip():
                    continue
                x = json.loads(x)
                k = (x['id'], x.get('sample', 0))
                r, out = recs[k], x['out_ids']
                ok = right(rows[r['id']], r['text'])
                c['answers'] += 1
                c['right'] += ok
                close = next((i for i, t in enumerate(out) if t == close_id), len(out))
                for phase, a, b in (('think', 0, close), ('answer', close + 1, len(out))):
                    if b <= a:
                        continue
                    lines, start = [], a
                    for i in range(a, b):
                        if out[i] in (198, 271) or i == b - 1:
                            if i > start:
                                lines.append(tok.decode(out[start:i + 1]))
                                lines = lines[-80:]
                                got = past_root_search(''.join(lines))
                                if got:
                                    n = got[0]
                                    fact = search_fact(n)
                                    before = tok.decode(out[:i + 1])
                                    own = bool(re.search(rf'\b{n}\b[^\n]{{0,20}}\bis (?:a )?prime\b', before)) or \
                                        (fact is not None and '=' in fact and fact.split('=')[1].strip(' $.').replace('^{', '^').replace('}', '') in before)
                                    fires.append(dict(key=f'{k[0]}#{k[1]}', phase=phase, at=i, left=b - i - 1, total=len(out), ok=ok,
                                                      n=n, d=got[1], fact=fact, own=own, finish=r['finish'],
                                                      ctx=' | '.join(l.strip() for l in lines[-3:])[:220]))
                                    break
                            start = i + 1
        print(f'\n## {label}: {c["answers"]} answers, {c["right"]} right (rule)')
        for ph in ('think', 'answer'):
            f = [x for x in fires if x['phase'] == ph]
            print(f"  {ph}: fires {len(f)} (answers that finished right {sum(x['ok'] for x in f)}, wrong {sum(not x['ok'] for x in f)}); "
                  f"tokens the phase ran after the fire {sum(x['left'] for x in f):,}; the model had written the fact itself on {sum(x['own'] for x in f)}")
        for x in sorted(fires, key=lambda x: (not x['ok'], -x['left'])):
            print(f"    {'RIGHT' if x['ok'] else 'wrong'} {x['key']} {x['phase']} at {x['at']:,} of {x['total']:,} (ran {x['left']:,} more): "
                  f"{x['n']} / {x['d']}; puts {x['fact']}; own {x['own']}; finish {x['finish']}\n        text: {x['ctx']}")


if __name__ == '__main__':
    main()
