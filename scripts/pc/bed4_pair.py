"""bed4_pair.py: a pairing folder for an unselected-row comparison (master plan, 2026-11-29 08:20): REF's records (a first pass's own
control) as `<ref>`, and each arm's records merged from several runs of the same card (records.json and triage.json concatenated,
one entry per (id, sample); a later run never overwrites an earlier one). Reads nothing but the JSON files; writes OUT/<name>/.

  python scripts/pc/bed4_pair.py OUT --ref NAME=DIR --arm NAME=DIR[,DIR...] [--arm ...]
"""
import argparse
import json
from pathlib import Path


def merge(dirs):
    recs, tri, seen = [], [], set()
    for d in dirs:
        d = Path(d)
        t = {(x['id'], x['sample']): x for x in json.loads((d / 'triage.json').read_text(encoding='utf-8'))} \
            if (d / 'triage.json').exists() else {}
        for r in json.loads((d / 'records.json').read_text(encoding='utf-8')):
            k = (r['id'], r['sample'])
            if k in seen:
                continue
            seen.add(k)
            recs.append(r)
            if k in t:
                tri.append(t[k])
    return recs, tri


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--ref', required=True)
    ap.add_argument('--arm', action='append', default=[])
    a = ap.parse_args()
    for spec in [a.ref] + a.arm:
        name, dirs = spec.split('=', 1)
        recs, tri = merge(dirs.split(','))
        o = Path(a.out) / name
        o.mkdir(parents=True, exist_ok=True)
        (o / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
        (o / 'triage.json').write_text(json.dumps(tri), encoding='utf-8')
        print(name, len(recs), 'answers', len(tri), 'read')


if __name__ == '__main__':
    main()
