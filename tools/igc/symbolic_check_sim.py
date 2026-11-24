"""symbolic_check_sim.py: the simulation of tools/igc/symbolic_check.py over stored text, no engine.

Two kinds of source:
  --records  records.json files of a run (field `text`: the thinking is the part before `</think>`; field `right`)
  --human    a JSONL of written solutions (field `solution`), read-only. They are right, so every "false" on them is a misread of the
             reader by construction: that is its precision test. Nothing from this file is written into the repository; the output
             holds counts, and the false findings go to --out (a path outside the repository) for reading.

    python -m tools.igc.symbolic_check_sim --records results/token-channel/*/*/records.json --human <math500_test.jsonl> --out <dir>

Counts per source: logical lines with a relation; `=` links; links refused (outside the class or two readings); closed numeric links
(the arithmetic checker's, not this reader's); findings by kind and verdict; and the false findings themselves.
"""
import argparse
import glob
import json
import os
from collections import Counter

from tools.igc.symbolic_check import SymbolicReader


def read_one(text, context=''):
    r = SymbolicReader(context=context)
    found = []
    for i, line in enumerate(text.split('\n')):
        for f in r.feed(line):
            found.append((i, f))
    return r.stats, found


def summarize(name, items):
    """items: [(key, text, right, context)] -> (summary dict, list of false findings)"""
    stats = Counter()
    verdicts = Counter()
    falses = []
    lines_judged = 0
    for key, text, right, context in items:
        st, found = read_one(text, context)
        stats.update(st)
        judged_lines = {i for i, f in found if f.verdict in ('true', 'false')}
        lines_judged += len(judged_lines)
        for i, f in found:
            verdicts[(f.kind, f.verdict)] += 1
            verdicts[('all', f.verdict)] += 1
            if f.verdict == 'false':
                falses.append({'key': key, 'right': right, 'line_index': i, 'kind': f.kind, 'left': f.left, 'right_side': f.right,
                               'line': f.line, 'right_value': f.right_value, 'solutions': f.solutions, 'reason': f.reason})
            if f.verdict == 'unknown':
                verdicts[('unknown_reason', f.reason.split(':')[0].split(';')[0][:40])] += 1
    # logical lines (a display block's rows count one each); text_lines_with_a_verdict counts source lines instead
    out = {'source': name, 'texts': len(items), 'relation_lines': stats['relation_lines'], 'text_lines_with_a_verdict': lines_judged,
           'relation_lines_with_a_letter': stats['symbolic_lines'], 'of_them_with_a_verdict': stats['symbolic_lines_judged'],
           'links': stats['links'], 'refused': stats['refused'], 'closed_numeric': stats['closed'],
           'verdicts': {f'{k}/{v}': n for (k, v), n in sorted(verdicts.items())}}
    return out, falses


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--records', nargs='*', default=[])
    ap.add_argument('--human', default=None)
    ap.add_argument('--out', default=None, help='a directory outside the repository for the false findings')
    a = ap.parse_args(argv)
    paths = []
    for p in a.records:
        paths.extend(sorted(glob.glob(p)))
    report = []
    if paths:
        items = []
        for p in paths:
            for rec in json.load(open(p, encoding='utf-8')):
                text = rec.get('text') or ''
                think = text.split('</think>')[0]
                items.append((f"{os.path.relpath(p)}:{rec.get('id')}#{rec.get('sample')}", think, rec.get('right'), ''))
        s, falses = summarize('model thinking', items)
        report.append(s)
        if a.out:
            os.makedirs(a.out, exist_ok=True)
            json.dump(falses, open(os.path.join(a.out, 'false_model.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    if a.human:
        items = []
        with open(a.human, encoding='utf-8') as fh:
            for k, line in enumerate(fh):
                row = json.loads(line)
                # the question is read first as context (its definitions and conditions), as the prompt is in a live run
                items.append((f'human#{k}', row.get('solution') or '', True, row.get('problem') or ''))
        s, falses = summarize('human solutions', items)
        report.append(s)
        if a.out:
            os.makedirs(a.out, exist_ok=True)
            json.dump(falses, open(os.path.join(a.out, 'false_human.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
