"""pairing_check.py: does control repeat itself token for token on this build? CPU only, stored ids only.

Every (id, sample) key stored by two or more of the runs below is compared: the prompt ids, and the out ids up to where they first
part (the token index of the first difference; `identical` when one is a prefix of the other and both have the same length). The
runs: first pass F (chunks 00-09, 12 answers in flight), probe P (12 in flight) and the parity runs A1, A2, B (1 in flight); all
control (record only), 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti). Each run's in-flight count and seed are read from
its own arm.json; the sample's seed is tir4b's `seed_of(seed, id, sample)` and each request's seed is that plus the tokens already
out, so two runs of one key ask with the same seeds for as long as their texts agree.

    python scripts/pc/pairing_check.py [--work C:/Users/xenod/mip-work] [--out results/modules-1201/pairing-check.json]

Writes ids, counts and token positions only: no text, no gold.
"""
import argparse
import json
import re
from itertools import combinations
from pathlib import Path

# Written after the summary was read (2026-12-02); the summary itself is recomputed from the stored ids on every run.
READING = dict(
    control_vs_control_token_paired_at_12_in_flight='no, when the batch-mates differ; not settled for a rerun of the same rows',
    why='every shared key whose two runs had 12 answers in flight parts early (24 of 24 keys; 19 of them in two runs of one tir4b '
        'commit, f196c71, and one server config, F chunk 00 against probe P), with the same prompt ids and the same seeds; every '
        'parting token (max 246) lies inside the first request of both runs (requests of up to 1,024 tokens, the loop-check '
        'chunk: answers stop at multiples of 1,024; F chunk 00 made 249 asks for 203,448 tokens), so the per-request reseed '
        '(seed_of + tokens out) is the same at the split and the harness cannot be the cause: the split is on the engine side. '
        'At 1 in flight (np 2) the three parity runs repeat 4 of 4 keys to the last token (12 of 12 pairs; 23 channel asks and 0 '
        'plans in each of A1, A2, B; signals off in A1 and A2, on in B). F and P used different row files, so each answer had '
        'other batch-mates; the 12 vs 1 pairs also differ in np (13 against 2). Consistent with a forward pass that is not '
        'batch-invariant (the token-channel design records the same on Colab L4 at 4 in flight: pairs part within 47-1,599 '
        'characters, identical at one answer per server, docs/plans/2026-11-12-mip-token-channel-design.md "Live run"); the cause '
        'is not established. Beside it, labelled apart: the SE2 stack smoke on chunk 00 (commit 2afd840, a stack arm) parts from F '
        'before any act in 60 of 60 (results/modules-1201/se2-chunk00-stack-smoke.json).',
    asks_made_no_plan_applied='shown live on llama.cpp-mip2 at 1 in flight only (parA1 = parA2 = parB, 23 asks, 0 plans each). '
        'channel_parity.py and plan_parity.py are CPU replays of the planner and detectors over stored tokens (round 9 and '
        'results/token-channel traces), not runs of the engine: they show the software makes the same plans, not that the engine '
        'repeats its tokens.',
    what_would_settle='a control rerun of F chunk 00 (rows-f-00, 2 seeds, live 12, np 13, the same server config and commit '
        'f196c71, signals on) against fp-search-f00: same rows, same batch-mates in kind. If it parts as early, arms at 12 in flight '
        'are never token-paired on this build; if it repeats, pairing holds for the same row file run alike. Until then, SE2 '
        'against F at 12 in flight is compared as totals with a noise floor; a token-paired arm comparison runs at 1 answer per '
        'server (shown here on 4 keys, and on Colab L4) or forks at the act.')

RUNS = [f'fp-search-f{i:02d}' for i in range(10)] + ['fp-search-P', 'fp-search-parA1', 'fp-search-parA2', 'fp-search-parB']


def load(d):
    arm = json.loads((d / 'control/arm.json').read_text(encoding='utf-8'))
    ids = {}
    for line in open(d / 'control/ids.jsonl', encoding='utf-8'):
        x = json.loads(line)
        ids[(x['id'], x['sample'])] = (x.get('prompt_ids'), x['out_ids'])
    commit = (d / 'commit').read_text(encoding='utf-8').strip()[:7] if (d / 'commit').exists() else None
    setup = (d / 'setup').read_text(encoding='utf-8')
    np_ = int(re.search(r' np (\d+) ', setup).group(1))
    return dict(live=arm['live'], np=np_, signals='tokprob,cand k 64' if 'signals tokprob' in setup else 'off',
                seed=arm['seed'], samples=arm['samples'], rows=Path(arm['rows']).name, commit=commit,
                answers=len(ids)), ids


def part(a, b):
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]:
            return i
    return None if len(a) == len(b) else n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--out', default=str(Path(__file__).resolve().parents[2] / 'results/modules-1201/pairing-check.json'))
    a = ap.parse_args()
    bed = Path(a.work) / 'bed4'
    meta, data = {}, {}
    for r in RUNS:
        meta[r], data[r] = load(bed / r)
    pairs = []
    for r1, r2 in combinations(RUNS, 2):
        for k in sorted(set(data[r1]) & set(data[r2])):
            p1, o1 = data[r1][k]
            p2, o2 = data[r2][k]
            i = part(o1, o2)
            pairs.append(dict(id=k[0], sample=k[1], runs=[r1, r2], live=[meta[r1]['live'], meta[r2]['live']],
                              prompt_same=p1 == p2, out_tokens=[len(o1), len(o2)],
                              parts_at=i, identical=i is None))
    def q(xs):
        xs = sorted(xs)
        return dict(n=len(xs), min=xs[0], q1=xs[len(xs) // 4], median=xs[len(xs) // 2], q3=xs[3 * len(xs) // 4], max=xs[-1]) if xs else None
    by_live = {}
    for p in pairs:
        g = by_live.setdefault('%d vs %d in flight' % tuple(sorted(p['live'], reverse=True)), dict(pairs=0, keys=set(), identical=0, parted=[]))
        g['pairs'] += 1
        g['keys'].add((p['id'], p['sample']))
        g['identical'] += p['identical']
        if not p['identical']:
            g['parted'].append(p['parts_at'])
    summary = {k: dict(pairs=g['pairs'], keys=len(g['keys']), identical=g['identical'], parts_at_token=q(g['parted']))
               for k, g in by_live.items()}
    same_commit = [p for p in pairs if p['live'] == [12, 12] and meta[p['runs'][0]]['commit'] == meta[p['runs'][1]]['commit']]
    summary['12 vs 12, same tir4b commit'] = dict(pairs=len(same_commit), identical=sum(p['identical'] for p in same_commit),
                                                  parts_at_token=q([p['parts_at'] for p in same_commit if not p['identical']]))
    res = dict(label='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti), control, llama.cpp-mip2 598a4d9f2 build-w4a8-mip',
               runs=meta, shared_pairs=len(pairs), summary=summary, reading=READING, pairs=pairs)
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(shared_pairs=len(pairs), summary=summary), indent=1))


if __name__ == '__main__':
    main()
