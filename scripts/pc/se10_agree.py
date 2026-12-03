"""SE10 (modules master plan, backlog idea): does agreement across the two seeds separate right from wrong among answers that ended on
their own? CPU, first pass F (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, control), TUNE SIDE ONLY (the row's `side`).

FIXED BEFORE ANY ANSWER WAS READ for this count (2026-12-02):
  unit        a question whose two seeds both ended with a reply the API reader judged (label of se1_detect: stopped right, stopped
              wrong, hedged, declined; stuck and no reply excluded).
  the value   the reader's extracted value of each seed (verdicts.json `value`), compared after suite_score.normalize_answer; equal
              strings = agree. Nothing else (no alias table: two different strings naming the same entity count as disagree, which
              makes agreement a lower bound).
  classes     both right, both wrong, one right; within each: agree / disagree.
  reading     agreement is useful only if wrong-wrong pairs disagree more often than right-right pairs; with the counts this small the
              result is a direction, stated with its denominators, never a threshold.
Writes counts only (no value, no name, no gold): results/modules-1201/se10-agree.json.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.pc.se1_detect import label  # noqa: E402
from tools.igc.suite_score import normalize_answer  # noqa: E402

ENDED = ('stopped right', 'stopped wrong', 'hedged', 'declined')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--out', default='results/modules-1201/se10-agree.json')
    a = ap.parse_args()
    W = Path(a.work)
    rows = {}
    for i in range(8):
        for line in open(W / f'search/rows-f-{i:02d}.jsonl', encoding='utf-8'):
            x = json.loads(line)
            rows[x['id']] = x
    per_q = {}
    for i in range(8):
        d = W / f'bed4/fp-search-f0{i}/control'
        verdicts = json.loads((d / 'verdicts.json').read_text(encoding='utf-8'))
        for r in json.loads((d / 'records.json').read_text(encoding='utf-8')):
            row = rows[r['id']]
            if row['side'] != 'tune':
                continue
            v = verdicts.get(f"{r['id']}#{r['sample']}")
            per_q.setdefault((row['set'], r['id']), {})[r['sample']] = (label(r, v), normalize_answer(str((v or {}).get('value') or '')))
    out = {}
    for (s, qid), seeds in per_q.items():
        o = out.setdefault(s, Counter())
        o['questions on tune'] += 1
        if len(seeds) != 2 or any(l not in ENDED for l, _ in seeds.values()):
            continue
        (l0, v0), (l1, v1) = seeds.values()
        o['both ended'] += 1
        cls = 'both right' if l0 == l1 == 'stopped right' else ('one right' if 'stopped right' in (l0, l1) else 'both not right')
        o[f'{cls} | {"agree" if v0 and v0 == v1 else "disagree"}'] += 1
    res = dict(what='SE10 count: agreement of the two seeds among questions both of whose seeds ended with a reply; tune side of F only',
               build='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti), first pass F, control', unit='distinct questions',
               by_set={k: dict(sorted(v.items())) for k, v in sorted(out.items())})
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(res['by_set'], indent=1))


if __name__ == '__main__':
    main()
