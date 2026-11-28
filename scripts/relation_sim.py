"""Simulation of the closed-relation reader (tools/igc/closed_relation.py; coverage plan W4 / M3) on stored text.

python scripts/relation_sim.py [--show N] [--human PATH]

Model text: results/token-channel/{dev1,dev2,miss1}/{a,b}/records.json (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; thinking is the text
before `</think>`, every line read with the next line as `after`). Development rows: the simulation finds bugs and counts; it never sets
a rule.

Human text (`--human`, read only, nothing is written): a JSONL file of reference solutions (field `solution`). A human solution states
true relations, so every 'false' there is the reader's misread by construction.

Printed: per kind, the relations found, read (both sides closed), what the arithmetic says (true / false / unknown), and the verdict
after the asserted test (true / false / unknown); the reasons a relation was not read; every false verdict with its line, the line before
and after, and whether the answer finished right; the arithmetic-false relations the asserted test left unknown, by reason.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tools.igc.closed_relation import changes_conclusion, check_line  # noqa: E402

SPLITS = ('dev1', 'dev2', 'miss1')


def model_texts():
    for sp in SPLITS:
        for arm in ('a', 'b'):
            for r in json.loads((REPO / 'results/token-channel' / sp / arm / 'records.json').read_text(encoding='utf-8')):
                yield f'{sp}/{arm} {r["id"]} s{r["sample"]}', r['text'].split('</think>')[0], r['right'] in (True, 'True', 'true', 1)


def human_texts(path):
    for ln in Path(path).read_text(encoding='utf-8').splitlines():
        if ln.strip():
            j = json.loads(ln)
            yield j.get('unique_id', '?'), j['solution'], True


def simulate(texts, show, label):
    c, reasons, unasserted = Counter(), Counter(), Counter()
    falses, arith_false = [], []
    for tag, text, right in texts:
        lines = text.split('\n')
        for at, ln in enumerate(lines):
            nxt = next((x for x in lines[at + 1:] if x.strip()), '')
            for v in check_line(ln, after=nxt, context='\n'.join(lines[max(0, at - 6):at])):
                k = v.kind
                c[(k, 'found')] += 1
                if v.read:
                    c[(k, 'read')] += 1
                    c[(k, 'arith ' + v.arith)] += 1
                else:
                    reasons[(k, v.reason.split(';')[0][:90])] += 1
                c[(k, 'status ' + v.status)] += 1
                if v.read and v.asserted is None:
                    c[(k, 'asserted')] += 1
                if v.status == 'false':
                    prev = lines[at - 1] if at else ''
                    falses.append((tag, right, prev, ln, nxt, v))
                    if v.step_back is not None:
                        c[(k, 'step back')] += 1
                    if changes_conclusion(v):
                        c[(k, 'changes conclusion')] += 1
                elif v.arith == 'false':
                    arith_false.append((tag, right, ln, v))
                    unasserted[v.asserted.split('(')[0].strip()[:70]] += 1
    kinds = sorted({k for k, _ in c})
    cols = ['found', 'read', 'arith true', 'arith false', 'arith unknown', 'asserted', 'status true', 'status false', 'status unknown',
            'step back', 'changes conclusion']
    print(f'== {label}')
    print('  ' + 'kind'.ljust(12) + ''.join(x.rjust(15) for x in cols))
    tot = Counter()
    for k in kinds:
        print('  ' + k.ljust(12) + ''.join(str(c[(k, x)]).rjust(15) for x in cols))
        for x in cols:
            tot[x] += c[(k, x)]
    print('  ' + 'all'.ljust(12) + ''.join(str(tot[x]).rjust(15) for x in cols))
    print('  not read, by reason:')
    for (k, why), n in reasons.most_common(40):
        print(f'    {n:6} {k:12} {why}')
    print('  arithmetic false, left unknown by the asserted test:', len(arith_false))
    for why, n in unasserted.most_common(25):
        print(f'    {n:6} {why}')
    for tag, right, ln, v in arith_false[:show]:
        print(f'    AF {tag} {"R" if right else "W"} [{v.kind} {v.rel}] {v.asserted[:60]} | {ln.strip()[:150]}')
    print(f'  every false verdict ({len(falses)}):')
    for tag, right, prev, ln, nxt, v in falses:
        sb = f' STEP {v.step_back.num.text} -> {v.step_back.text}' if v.step_back else ''
        print(f'   FALSE {tag} {"R" if right else "W"} [{v.kind} {v.rel}] `{v.left.text}` {v.rel} `{v.right.text}`: {v.reason[:80]}{sb}')
        print(f'      before: {prev.strip()[:200]}')
        print(f'      line:   {ln.strip()[:300]}')
        print(f'      after:  {nxt.strip()[:200]}')
    return c, falses


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--show', type=int, default=30)
    ap.add_argument('--human', default='')
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    simulate(model_texts(), a.show, 'model thinking (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer), 144 answers')
    if a.human:
        simulate(human_texts(a.human), a.show, 'human reference solutions (every false is a misread)')


if __name__ == '__main__':
    main()
