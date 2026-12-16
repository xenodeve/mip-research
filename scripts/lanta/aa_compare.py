"""aa_compare.py: does the engine repeat a request? The engine-repeat A/A read (results/lanta/replication-2026-12-16/README.md, "Engine
repeat: batch or prompt cache"; docs/knowledge/problems.md PB-48): two arm folders that ran the same rows, seeds and flags, compared on
their token ids alone.

  python scripts/lanta/aa_compare.py --pair LABEL DIR_A DIR_B [--pair ...] [--out FILE.json]

Each DIR is an arm folder holding ids.jsonl (tir4b --ids: id, sample, prompt_ids, out_ids per answer); nothing else is opened, so no
text, value, gold, record, reader file or in-flight file is read. A (row id, sample) key is compared when both folders hold it with equal
prompt_ids (the request seed is seed_of(seed, row id, sample) + len(out), so equal prompts and keys mean equal seeds). Per pair: how many
are token-identical; how many part, the first token index where they differ (a stream that is a prefix of the other parts at its own end)
with the median over the pairs that part only (an identical pair has no parting point: ERRATA MR-77), min and max; how many part at
token 0; and the first compared key in DIR_A's file order, identical or its parting token (tir4b writes ids.jsonl in the order of its
rollouts, rows then samples, which at live 1 is the order the answers ran: on a fresh server that answer met no cache and no batch mate).
One line per pair on stdout, the full numbers in --out.
Written for LANTA's frontend, whose system Python is 3.6.15 (results/lanta/login-survey-2026-12-15.md): the standard library only,
no statistics call newer than 3.4 (median), no assignment expressions.
"""
import argparse
import json
import statistics
from pathlib import Path


def load(d):
    out, order = {}, []
    for line in (Path(d) / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
        if line.strip():
            x = json.loads(line)
            k = (x['id'], x['sample'])
            out[k] = (x['prompt_ids'], x['out_ids'])
            order.append(k)
    return out, order


def part(x, y):
    n = min(len(x), len(y))
    for i in range(n):
        if x[i] != y[i]:
            return i
    return n


def compare(label, a_dir, b_dir):
    (a, order), (b, _) = load(a_dir), load(b_dir)
    common = sorted(set(a) & set(b))
    keys = [k for k in common if a[k][0] == b[k][0]]
    first = next((k for k in order if k in b and a[k][0] == b[k][0]), None)
    first_part = None if first is None or a[first][1] == b[first][1] else part(a[first][1], b[first][1])
    parts, same = [], 0
    for k in keys:
        x, y = a[k][1], b[k][1]
        if x == y:
            same += 1
        else:
            parts.append(part(x, y))
    return dict(label=label, a=str(a_dir), b=str(b_dir), keys_a=len(a), keys_b=len(b), common=len(common),
                prompt_differs=len(common) - len(keys), compared=len(keys), compared_q=len(set(k[0] for k in keys)),
                identical=same, parted=len(parts), parted_at_token_0=sum(1 for p in parts if p == 0),
                part_median=statistics.median(parts) if parts else None,
                part_min=min(parts) if parts else None, part_max=max(parts) if parts else None,
                first_key=None if first is None else '{}#{}'.format(*first), first_part=first_part)


def brief(r):
    med = '-' if r['part_median'] is None else r['part_median']
    fp = '-' if r['first_key'] is None else 'identical' if r['first_part'] is None else 'parts at {}'.format(r['first_part'])
    return ('{label}: compared {compared} ({compared_q} q), identical {identical}, parted {parted}, median {med} '
            '(min {mn}, max {mx}), at token 0: {parted_at_token_0}; keys {keys_a}/{keys_b}, prompt differs {prompt_differs}; first {first_key} {fp}').format(
                med=med, fp=fp, mn='-' if r['part_min'] is None else r['part_min'], mx='-' if r['part_max'] is None else r['part_max'], **r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pair', nargs=3, action='append', required=True, metavar=('LABEL', 'DIR_A', 'DIR_B'))
    ap.add_argument('--out')
    a = ap.parse_args()
    res = [compare(*p) for p in a.pair]
    for r in res:
        print(brief(r))
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
