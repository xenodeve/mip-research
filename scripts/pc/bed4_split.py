"""bed4_split.py: a first pass's misses and their split (master plan, the unattended run of 2026-11-29, fixed before any miss was read):
a question missed (not right by the rule, any finish) in at least one seed goes to the arm stages when the first hex digit of
sha256(id) is 0-7 and to the final slice when it is 8-f. Reads only each record's id, sample, `right` and `finish`; never a text.

  python scripts/pc/bed4_split.py RUN_DIR [RUN_DIR ...] --out FILE.json
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path


def half(qid):
    return 'arms' if hashlib.sha256(qid.encode('utf-8')).hexdigest()[0] in '01234567' else 'final'


def split(run_dirs):
    out = dict(runs=[str(d) for d in run_dirs], arms=[], final=[], answers=0, right=0, finishes=defaultdict(int), missed_answers=[])
    missed = set()
    for d in run_dirs:
        for r in json.loads((Path(d) / 'records.json').read_text(encoding='utf-8')):
            out['answers'] += 1
            out['right'] += bool(r.get('right'))
            out['finishes'][r.get('finish')] += 1
            if not r.get('right'):
                missed.add(r['id'])
                out['missed_answers'].append(f"{r['id']}#{r['sample']}")
    for q in sorted(missed):
        out[half(q)].append(q)
    out['finishes'] = dict(out['finishes'])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('runs', nargs='+')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    s = split(a.runs)
    Path(a.out).write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(f"answers {s['answers']} right {s['right']} finishes {s['finishes']}; missed questions {len(s['arms']) + len(s['final'])}: "
          f"arms {len(s['arms'])}, final {len(s['final'])}")


if __name__ == '__main__':
    main()
