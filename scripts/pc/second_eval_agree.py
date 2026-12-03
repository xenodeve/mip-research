"""second_eval_agree.py: the second evaluator before and after a change, on every value the first evaluator put or steered (I9).

Part 1, the stored puts: every event with `expr` and `value` in the records given (as scripts/pc/two_eval_replay.py part 1 reads them,
the `--question-value` whole values read apart) goes through `confirm` of the old second evaluator (a copy of the file, `--old`) and of
today's (tools/igc/second_eval.py). Counted: the verdicts before and after, every change of verdict listed with the reason, and how
each `agree` was reached now (exact, or 60-digit decimals for pi and trig), by distinct question and family.

Part 2, the surd questions on record (DeepMind `simplify_surd` rows in the rows files given): the question's expression read by the
first evaluator (tools.igc.exactexpr.evaluate, spelled by exactexpr.spell, as tir4b writes it) and the second evaluator's verdict on
that value and on the row's gold, before and after. The question text is not written out (ids only).

python scripts/pc/second_eval_agree.py --old PATH [--records GLOB ...] [--rows GLOB ...] [--out FILE]
"""
import argparse
import glob
import importlib.util
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import second_eval as new  # noqa: E402


def load_old(path):
    spec = importlib.util.spec_from_file_location('second_eval_old', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def how_of(e):
    return 'approx' if 'approx' in (e.get('what') or e.get('kind') or '') else 'value'


def family(qid):
    return re.sub(r'-[0-9a-f]+$', '', qid)


def part1(old, files, say):
    tot = Counter()
    by_q = defaultdict(Counter)
    changes = []
    for f in files:
        rows = json.loads(Path(f).read_text(encoding='utf-8'))
        for r in rows:
            qv = {e.get('at'): e for e in r.get('events') or [] if e.get('kind') == 'question value'}
            for e in r.get('events') or []:
                if 'expr' not in e or 'value' not in e:
                    continue
                value = e['value']
                if e.get('whole') and e.get('at') in qv and qv[e['at']].get('copied') is not None:
                    value = qv[e['at']]['copied']
                h = how_of(e)
                a = old.confirm(e['expr'], value, h)
                b = new.confirm(e['expr'], value, h)
                tot['events'] += 1
                tot[f'before {a[0]}'] += 1
                tot[f'after {b[0]}'] += 1
                way = ''
                if a[0] == 'agree' and h == 'value':
                    try:
                        if 'numeric' in old.check(e['expr'], value)[2]:
                            tot['before agree by 60-digit decimals'] += 1
                            if b[0] == 'agree' and not new._transcendental(new.parse(e['expr'])):
                                tot['before agree by 60-digit decimals, now agree exactly'] += 1
                    except Exception:   # noqa: BLE001
                        pass
                if b[0] == 'agree':
                    try:
                        node = new.parse(e['expr'])
                        way = 'numeric (pi, trig)' if new._transcendental(node) else 'exact'
                    except new.NotRead:
                        way = 'exact'
                    tot[f'agree {way}'] += 1
                    if re.search(r'\\sqrt|sqrt\(|√', e['expr'] + str(value)):
                        tot['agree with a root'] += 1
                        by_q[r['id']]['root agree'] += 1
                by_q[r['id']][f'{a[0]} -> {b[0]}'] += 1
                if a[0] != b[0]:
                    changes.append((f, r['id'], r.get('sample'), e.get('at'), e['expr'], value, a, b))
    say(f"events {tot['events']} in {len(files)} records files")
    for k in sorted(tot):
        say(f'  {k}: {tot[k]}')
    qs = [q for q in by_q if by_q[q]['root agree']]
    say(f'values with a root that agree now: {tot["agree with a root"]} in {len(qs)} distinct questions, '
        f'{len({family(q) for q in qs})} families: ' + ', '.join(sorted({family(q) for q in qs})))
    say(f'{len(changes)} verdicts changed:')
    for f, qid, s, at, expr, value, a, b in changes:
        say(f'- {Path(f).as_posix()[-60:]} {qid}#{s} at {at}: `{expr}` = {value!r}: {a[0]} ({a[1]}) -> {b[0]} ({b[1]})')


def part2(old, files, say):
    from tools.igc import exactexpr
    seen = {}
    for f in files:
        for line in Path(f).read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if 'simplify_surd' in r.get('id', '') and r['id'] not in seen:
                seen[r['id']] = r
    say(f'surd questions on record: {len(seen)} distinct (dm_simplify_surd), from {len(files)} rows files')
    c = Counter()
    for qid, r in sorted(seen.items()):
        m = re.match(r'\s*Simplify\s+(.*?)\.?\s*(?:\n|$)', r['question'])
        if not m:
            say(f'- {qid}: no expression read from the question')
            continue
        expr = m.group(1).strip().rstrip('.')
        try:
            first = exactexpr.evaluate(expr)
        except Exception as why:   # noqa: BLE001
            first = None
            say(f'- {qid}: exactexpr raised {why!r}')
        spelled = exactexpr.spell(first) if first is not None else None
        out = []
        for name, value in (('first evaluator value', spelled), ('gold', str(r.get('answer')))):
            if value is None:
                out.append(f'{name}: none')
                continue
            a, b = old.confirm(expr, value), new.confirm(expr, value)
            c[f'{name}: {a[0]} -> {b[0]}'] += 1
            out.append(f'{name} `{value}`: {a[0]} ({a[1][:40]}) -> {b[0]} ({b[1][:60]})')
        say(f'- {qid}: ' + '; '.join(out))
    for k in sorted(c):
        say(f'  {k}: {c[k]}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--old', required=True)
    ap.add_argument('--records', nargs='*', default=[str(ROOT / 'results' / '**' / 'records.json')])
    ap.add_argument('--rows', nargs='*', default=[])
    ap.add_argument('--out')
    a = ap.parse_args()
    lines = []
    say = lines.append
    old = load_old(a.old)
    files = sorted({f for g in a.records for f in glob.glob(g, recursive=True)})
    say('# part 1: the stored puts')
    part1(old, files, say)
    if a.rows:
        rows = sorted({f for g in a.rows for f in glob.glob(g, recursive=True)})
        say('')
        say('# part 2: the surd questions on record')
        part2(old, rows, say)
    text = '\n'.join(lines)
    sys.stdout.buffer.write((text + '\n').encode('utf-8'))
    if a.out:
        Path(a.out).write_text(text + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
