"""bed4_parting.py: W5/W5b parting, deeper (advisor 2026-11-30): prompt ids equal per key; events by kind before the parting point; parting over ALL pairs
(concordant too) as the noise floor; arm-vs-arm parting on the keys where the stack parts from several arms; the token at the stack's
parting point and whether it sits at a span (put) or request boundary."""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, 'scripts/pc')
from ff_fork_bank import reader_right, load_ids  # noqa: E402

B = Path('C:/Users/xenod/mip-work/bed4')
dirs = [B / x for x in sys.argv[1:]] or [B / 'cmp-w5-5060-divbig', B / 'cmp-w5b-5060-divbig']   # run dirs under B as arguments
arms = ['stack', 'st-closing-line', 'st-relation-put', 'st-suppress-wrong']
ids, ver, ev = {a: {} for a in arms}, {a: {} for a in arms}, {a: {} for a in arms}
for d in dirs:
    for a in arms:
        ids[a].update(load_ids(d / a / 'ids.jsonl'))
        ver[a].update(reader_right(d / a))
        for r in json.loads((d / a / 'records.json').read_text(encoding='utf-8')):
            ev[a][(r['id'], r['sample'])] = r.get('events', [])


def part(x, y):
    n = min(len(x), len(y))
    return next((i for i in range(n) if x[i] != y[i]), n)


print('prompt ids differ (arm vs stack):', {a: sum(ids[a][k]['prompt_ids'] != ids['stack'][k]['prompt_ids'] for k in ids[a]) for a in arms[1:]})
for a in arms[1:]:
    conc, disc, kinds = [], [], Counter()
    for k in ids[a]:
        p = part(ids['stack'][k]['out_ids'], ids[a][k]['out_ids'])
        (disc if ver[a][k][1] != ver['stack'][k][1] else conc).append(p)
        for e in ev[a][k]:
            at = e.get('at')
            if isinstance(at, int) and at <= p:
                kinds[e.get('kind')] += 1
        for e in ev['stack'][k]:
            at = e.get('at')
            if isinstance(at, int) and at <= p:
                kinds['(stack) ' + str(e.get('kind'))] += 1
    print(a, f'parting: concordant n {len(conc)} median {statistics.median(conc)} max {max(conc)}; discordant n {len(disc)} median {statistics.median(disc)}; '
          f'identical whole answers {sum(1 for k in ids[a] if ids[a][k]["out_ids"] == ids["stack"][k]["out_ids"])}')
    print('   events at or before parting:', dict(kinds))
for i, a in enumerate(arms[1:]):
    for b in arms[2 + i:]:
        ps = [part(ids[a][k]['out_ids'], ids[b][k]['out_ids']) for k in ids[a]]
        print(f'{a} vs {b}: parting median {statistics.median(ps)}, max {max(ps)}, discordant {sum(ver[a][k][1] != ver[b][k][1] for k in ids[a])}')
tok = None
try:
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained('C:/Users/xenod/mip-work/q4b-hf')
except Exception:
    pass
for key in [] if sys.argv[1:] else (('dm_div_big-764', 0), ('dm_div_big-2306', 0), ('dm_div_big-8230', 1), ('dm_div_big-1510', 0), ('dm_div_big-2797', 0)):
    s = ids['stack'][key]['out_ids']
    pa = {a: part(s, ids[a][key]['out_ids']) for a in arms[1:]}
    aa = {f'{a[3:8]}~{b[3:8]}': part(ids[a][key]['out_ids'], ids[b][key]['out_ids']) for i, a in enumerate(arms[1:]) for b in arms[2 + i:]}
    p = min(pa.values())
    spans = ids['stack'][key].get('spans') or []
    near = [sp[:2] for sp in spans if sp[0] - 5 <= p <= sp[1] + 5]
    ctx = tok.decode(s[max(0, p - 12):p + 3]) if tok else ''
    print(key, 'stack vs arms', pa, '| arm vs arm', aa, '| stack spans near', near, '|', repr(ctx))
