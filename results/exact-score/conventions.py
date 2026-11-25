"""How many answers and distinct questions each open convention moves, per source (master plan T14). Reads rescore-2026-11-25.json.

A convention "moves" an answer when choosing it one way or the other changes whether the answer counts right:
- hedge of equal values: more than one box, every box equal to the gold (counted right only with `hedge`);
- hedge: right and agrees: boxes right or agreeing decimals (counted right only with `hedge` and `decimal` both);
- a decimal that agrees: one box, a cut or rounded decimal of the gold's value (counted right by the 2026-11-11 rule when it has 3 or
  more significant digits and the gold has no finite decimal; never right otherwise);
- quotient and remainder consistent with the gold (never counted right by any score here; the developer's to state);
- a mixed number read as a number (counted right in every score; listed because the product reading is the other reading).

    python results/exact-score/conventions.py
"""
import json
from pathlib import Path

D = json.loads((Path(__file__).parent / 'rescore-2026-11-25.json').read_text(encoding='utf-8'))


def kind(x):
    e = x['exact']
    subs = [b['sub'] for b in e['boxes']]
    out = []
    if e['sub'] == 'hedge of equal values':
        out.append('hedge of equal values')
    if e['sub'] == 'hedge: right and agrees':
        out.append('hedge: right and agrees')
    if e['verdict'] == 'cannot decide' and e['sub'].startswith('agrees to'):
        out.append('decimal that agrees (counted by the 2026-11-11 rule)' if x['scores']['decimal'] else
                   'decimal that agrees (not counted: under 3 significant digits or a gold with a finite decimal)')
    if e['sub'].startswith('box never closed; agrees'):
        out.append('decimal in a box never closed (never counted)')
    if e['sub'] == 'quotient and remainder':
        out.append('quotient and remainder consistent with the gold')
    if any(s == 'mixed number' for s in subs):
        out.append('mixed number read as a number')
    return out


def main():
    for src, rows in D.items():
        tally = {}
        for x in rows:
            for k in kind(x):
                t = tally.setdefault(k, [0, set()])
                t[0] += 1
                t[1].add(x['question'])
        if tally:
            print(src)
            for k, (n, qs) in sorted(tally.items()):
                print(f'   {k}: {n} answers, {len(qs)} questions')


if __name__ == '__main__':
    main()
