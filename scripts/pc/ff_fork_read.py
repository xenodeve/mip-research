"""ff_fork_read.py: read the st-factor-fact fork test (master plan, "st-factor-fact measured apart by a fork test", reading fixed 2026-11-30
14:50 before any fork token): `treat` against `base` paired by (prefix, sample), under the rule and the API reader; the pass rule (lead
>= 2, one-sided sign test p < 0.05, both) and the stop rule (more right answers turned wrong than fixed); the prefixes from missed
answers as a listed slice only; tokens after the cut and finishes per arm; whether the fact landed in every `treat` continuation and in
no `base` one; and, as the base arm was stopped twice and resumed (scripts/pc/fork_resume.py), the result with and without the keys
that were in flight at a stop (their answers were drawn again).

  python scripts/pc/ff_fork_read.py --treat DIR --base DIR --forks FORKS.jsonl --redrawn KEY ... --out OUT.json
"""
import argparse
import json
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ff_fork_bank import reader_right  # noqa: E402


def sign_p(a, b):
    n = a + b
    return 1.0 if n == 0 else sum(comb(n, i) for i in range(a, n + 1)) / 2 ** n


def compare(t, b, keys):
    out = {}
    for name, i in (('rule', 0), ('reader', 1)):
        win = sorted(k for k in keys if t[k][i] and not b[k][i])
        lose = sorted(k for k in keys if b[k][i] and not t[k][i])
        out[name] = dict(treat_only=len(win), base_only=len(lose), p=round(sign_p(len(win), len(lose)), 4),
                         treat_right=sum(t[k][i] for k in keys), base_right=sum(b[k][i] for k in keys),
                         wins=[f'{k[0]}#{k[1]}' for k in win], losses=[f'{k[0]}#{k[1]}' for k in lose])
    r, c = out['rule'], out['reader']
    lead_ok = all(x['treat_only'] - x['base_only'] >= 2 and x['p'] < 0.05 for x in (r, c))
    out['passes'] = lead_ok
    out['stopped'] = c['base_only'] > c['treat_only']
    out['pairs'] = len(keys)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--treat', required=True)
    ap.add_argument('--base', required=True)
    ap.add_argument('--forks', required=True)
    ap.add_argument('--redrawn', nargs='*', default=[])
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    t, b = reader_right(Path(a.treat)), reader_right(Path(a.base))
    rows = {json.loads(ln)['id']: json.loads(ln) for ln in Path(a.forks).read_text(encoding='utf-8').splitlines() if ln.strip()}
    keys = sorted(set(t) & set(b))
    recs = {arm: {(r['id'], r['sample']): r for r in json.loads((Path(d) / 'records.json').read_text(encoding='utf-8'))}
            for arm, d in (('treat', a.treat), ('base', a.base))}
    fact_kinds = ('factor fact', 'factor cut')

    def facts(r):
        return sum(1 for e in r.get('events', []) if e.get('kind') in fact_kinds or e.get('what') == 'factor fact')

    miss = [k for k in keys if rows[k[0]].get('orig_right') is False]
    red = {tuple(x.rsplit('#', 1)) for x in a.redrawn}
    red = {(i, int(s)) for i, s in red}
    res = dict(
        label='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 4070 SUPER); fork at the act, stack\'s flags without the channel',
        prefixes=len(rows), samples=len(keys) // max(1, len(rows)),
        all=compare(t, b, keys),
        without_missed_prefixes=compare(t, b, [k for k in keys if k not in miss]),
        missed_prefixes_slice=compare(t, b, miss) | dict(prefixes=sorted({k[0] for k in miss})),
        without_redrawn=compare(t, b, [k for k in keys if k not in red]) | dict(redrawn=sorted(f'{k[0]}#{k[1]}' for k in red)),
        fact_landed=dict(treat=sum(1 for k in keys if facts(recs['treat'][k]) > 0), base=sum(1 for k in keys if facts(recs['base'][k]) > 0)),
        continuation_tokens={arm: sum(recs[arm][k].get('continuation_tokens', 0) for k in keys) for arm in recs},
        finishes={arm: {f: sum(1 for k in keys if recs[arm][k].get('finish') == f) for f in sorted({recs[arm][k].get('finish') for k in keys})}
                  for arm in recs},
    )
    Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for k in ('all', 'without_missed_prefixes', 'missed_prefixes_slice', 'without_redrawn'):
        x = res[k]
        print(k, 'pairs', x['pairs'], 'rule', x['rule']['treat_only'], '/', x['rule']['base_only'], 'p', x['rule']['p'],
              '| reader', x['reader']['treat_only'], '/', x['reader']['base_only'], 'p', x['reader']['p'],
              '| right t/b', x['reader']['treat_right'], x['reader']['base_right'], '| passes', x['passes'], 'stopped', x['stopped'])
    print('fact landed', res['fact_landed'], 'tokens', res['continuation_tokens'], 'finishes', res['finishes'])


if __name__ == '__main__':
    main()
