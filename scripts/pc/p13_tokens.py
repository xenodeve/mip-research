"""P13: in long answers, where do the tokens go? Split each answer's tokens into: thinking before the first loop signal, the loop
(first repeat of a line seen 3+ times to the loop close), the answer before an answer loop, the answer loop. Reads token-channel runs.
python p13_tokens.py REPO"""
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(sys.argv[1])


def first_repeat_char(text, times=3, min_len=12):
    """The character offset where a line that the thinking writes `times` or more times is first written."""
    seen = Counter()
    pos = {}
    at = 0
    for line in text.split('\n'):
        key = line.strip()
        if len(key) >= min_len:
            seen[key] += 1
            pos.setdefault(key, at)
            if seen[key] == times:
                return pos[key]
        at += len(line) + 1
    return None


rows = []
for sp in ('dev1', 'dev2', 'miss1'):
    for arm in ('a', 'b'):
        d = REPO / 'results/token-channel' / sp / arm
        for r in json.loads((d / 'records.json').read_text(encoding='utf-8')):
            if r['tokens'] < 30000:
                continue
            text = r['text']
            think, _, ans = text.partition('</think>')
            rep = first_repeat_char(think)
            ev = Counter(e['kind'] for e in r.get('events', []))
            n = len(text)
            rows.append(dict(key=f"{sp}/{arm} {r['id']}#{r['sample']}", tokens=r['tokens'], right=r['right'],
                             think=len(think) / n, before_repeat=(rep if rep is not None else len(think)) / n, answer=len(ans) / n,
                             loop_close=ev['loop close'], answer_close=ev['answer close'], finish=r['finish']))
rows.sort(key=lambda x: -x['tokens'])
print(f'{len(rows)} answers over 30k tokens')
print('key tokens right | share: thinking before a line repeats 3x | thinking after | answer | loop close, answer close')
for x in rows:
    print(f"{x['key']:42s} {x['tokens']:6d} {str(x['right']):5s} | {x['before_repeat']:.2f} {x['think'] - x['before_repeat']:.2f} "
          f"{x['answer']:.2f} | {x['loop_close']} {x['answer_close']}")
tot = sum(x['tokens'] for x in rows)
w = lambda k: sum(x[k] * x['tokens'] for x in rows) / tot
print(f"weighted: before repeat {w('before_repeat'):.2f}, thinking after the first 3x line {w('think') - w('before_repeat'):.2f}, "
      f"answer {w('answer'):.2f}")
