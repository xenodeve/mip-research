"""bed4_parting.py: W5/W5b parting, deeper (advisor 2026-11-30): prompt ids equal per key; events by kind before the parting point; parting over ALL pairs
(concordant too) as the noise floor; arm-vs-arm parting on the keys where the stack parts from several arms; the token at the stack's
parting point and whether it sits at a span (put) or request boundary.

Two token-identical answers have no parting point (ERRATA MR-77, PB-48): they are counted apart (`identical`) and left out of every median
and of the events "at or before the parting point". A strict prefix parts at its own end.

  python scripts/pc/bed4_parting.py [RUN ...] [--rule]

RUN: run folders under C:/Users/xenod/mip-work/bed4 (default the W5 and W5b runs). The concordant / discordant split is by the API reader
(triage.json, through ff_fork_bank.reader_right) unless --rule, which splits by the records' own `right` and opens no reader file."""
import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ff_fork_bank import reader_right, load_ids  # noqa: E402

B = Path('C:/Users/xenod/mip-work/bed4')
ARMS = ['stack', 'st-closing-line', 'st-relation-put', 'st-suppress-wrong']


def part(x, y):
    """The first token index where the two streams differ; a strict prefix parts at its own end; None for identical streams."""
    if x == y:
        return None
    n = min(len(x), len(y))
    return next((i for i in range(n) if x[i] != y[i]), n)


def summary(a, b):
    """a, b: {key: out_ids}; over the keys both hold: pairs, identical, parted, and the median / min / max over the pairs that part."""
    ps = [part(a[k], b[k]) for k in sorted(a.keys() & b.keys())]
    pp = [p for p in ps if p is not None]
    return dict(pairs=len(ps), identical=len(ps) - len(pp), parted=len(pp), median=statistics.median(pp) if pp else None,
                min=min(pp) if pp else None, max=max(pp) if pp else None)


def rule_right(run):
    """(id, sample) -> (rule, rule, tokens): the records' own verdict, no reader file opened."""
    return {(r['id'], r['sample']): (bool(r.get('right')), bool(r.get('right')), r.get('tokens'))
            for r in json.loads((run / 'records.json').read_text(encoding='utf-8'))}


def med(v):
    return statistics.median(v) if v else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('runs', nargs='*')
    ap.add_argument('--rule', action='store_true', help='split concordant / discordant by the rule, not the reader (opens no triage)')
    a = ap.parse_args(argv)
    dirs = [B / x for x in a.runs] or [B / 'cmp-w5-5060-divbig', B / 'cmp-w5b-5060-divbig']
    verdict = rule_right if a.rule else reader_right
    arms = ARMS
    ids, ver, ev = {x: {} for x in arms}, {x: {} for x in arms}, {x: {} for x in arms}
    for d in dirs:
        for x in arms:
            ids[x].update(load_ids(d / x / 'ids.jsonl'))
            ver[x].update(verdict(d / x))
            for r in json.loads((d / x / 'records.json').read_text(encoding='utf-8')):
                ev[x][(r['id'], r['sample'])] = r.get('events', [])

    print('split by', 'rule' if a.rule else 'reader')
    print('prompt ids differ (arm vs stack):', {x: sum(ids[x][k]['prompt_ids'] != ids['stack'][k]['prompt_ids'] for k in ids[x]) for x in arms[1:]})
    out = lambda m: {k: v['out_ids'] for k, v in m.items()}   # noqa: E731
    for x in arms[1:]:
        conc, disc, kinds = [], [], Counter()
        for k in ids[x]:
            p = part(ids['stack'][k]['out_ids'], ids[x][k]['out_ids'])
            if p is None:
                continue   # identical: no parting point, no event before it
            (disc if ver[x][k][1] != ver['stack'][k][1] else conc).append(p)
            for e in ev[x][k]:
                at = e.get('at')
                if isinstance(at, int) and at <= p:
                    kinds[e.get('kind')] += 1
            for e in ev['stack'][k]:
                at = e.get('at')
                if isinstance(at, int) and at <= p:
                    kinds['(stack) ' + str(e.get('kind'))] += 1
        s = summary(out(ids['stack']), out(ids[x]))
        print(x, f"parting: all pairs {s['pairs']}, identical {s['identical']}, parted {s['parted']} median {s['median']} "
                 f"(min {s['min']}, max {s['max']}); concordant parted n {len(conc)} median {med(conc)}; "
                 f"discordant parted n {len(disc)} median {med(disc)}")
        print('   events at or before parting:', dict(kinds))
    for i, x in enumerate(arms[1:]):
        for y in arms[2 + i:]:
            s = summary(out(ids[x]), out(ids[y]))
            print(f"{x} vs {y}: identical {s['identical']}, parting median {s['median']}, max {s['max']}, "
                  f"discordant {sum(ver[x][k][1] != ver[y][k][1] for k in ids[x])}")
    tok = None
    try:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained('C:/Users/xenod/mip-work/q4b-hf')
    except Exception:
        pass
    for key in [] if a.runs else (('dm_div_big-764', 0), ('dm_div_big-2306', 0), ('dm_div_big-8230', 1), ('dm_div_big-1510', 0), ('dm_div_big-2797', 0)):
        s = ids['stack'][key]['out_ids']
        pa = {x: part(s, ids[x][key]['out_ids']) for x in arms[1:]}
        aa = {f'{x[3:8]}~{y[3:8]}': part(ids[x][key]['out_ids'], ids[y][key]['out_ids']) for i, x in enumerate(arms[1:]) for y in arms[2 + i:]}
        parted = [v for v in pa.values() if v is not None]
        if not parted:
            print(key, 'stack identical to every arm')
            continue
        p = min(parted)
        spans = ids['stack'][key].get('spans') or []
        near = [sp[:2] for sp in spans if sp[0] - 5 <= p <= sp[1] + 5]
        ctx = tok.decode(s[max(0, p - 12):p + 3]) if tok else ''
        print(key, 'stack vs arms', pa, '| arm vs arm', aa, '| stack spans near', near, '|', repr(ctx))


if __name__ == '__main__':
    main()
