"""Two arms on the same rows and seeds, paired by (id, sample), under the rule on record, the rule of this commit and the four exact
scores (master plan T14). Build labels are the caller's to state; this script never pools two runs into one number.

    python results/exact-score/pairs.py BASE_DIR ARM_DIR
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.pc.rescore import load, rescore  # noqa: E402
from tools.igc import exact_score  # noqa: E402


def sign_p(win, loss):
    n = win + loss
    return sum(math.comb(n, i) for i in range(win, n + 1)) / 2 ** n if n else 1.0


def main():
    sides = []
    for d in sys.argv[1:3]:
        _, recs, thinking = load(d)
        sides.append({(x['id'], str(x['sample'])): x for x in rescore(recs, thinking)})
    keys = sorted(set(sides[0]) & set(sides[1]))
    ways = {'rule (on record)': lambda x: x['rule'], 'rule (this commit)': lambda x: x['rule_now']}
    for k in exact_score.SCORES:
        ways[f'exact {k}'] = lambda x, k=k: x['scores'][k]
    for name, f in ways.items():
        a = [f(sides[0][k]) for k in keys]
        b = [f(sides[1][k]) for k in keys]
        win = sum((not x) and y for x, y in zip(a, b))
        loss = sum(x and not y for x, y in zip(a, b))
        print(f'{name:22s} base {sum(a):3d}  arm {sum(b):3d} of {len(keys)}  arm alone {win}  base alone {loss}  p = {sign_p(win, loss):.3g}')


if __name__ == '__main__':
    main()
