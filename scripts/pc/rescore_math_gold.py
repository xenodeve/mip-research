"""rescore_math_gold.py: MATH-500 golds built again with the fixed `normalize_math` (ERRATA MR-56), and the rule's `right` scored again on
the stored records. No rerun: the records keep the raw reply (`AGENTS.md`, "A wrong scorer does not cost the run").

    python scripts/pc/rescore_math_gold.py RUN_DIR [RUN_DIR ...] --rows ROWS.jsonl [--math500 test.jsonl] [--out DIR] [--report FILE.json]
    python scripts/pc/rescore_math_gold.py --fix-rows IN.jsonl OUT.jsonl [--math500 test.jsonl]

A row's gold was `normalize_math(answer)` of its MATH-500 problem (`bed4_rows.py`, `bed4_fp_rows.py`, `fresh_rows.py`, `frozen_rows.py`,
`tir4b`'s stdmath loader). The defect: `\\frac9{19}` became `\\frac{9}{{}19}` and an equation answer (a plane) was cut to its right
side `0`. Here each stdmath gold is rebuilt from the MATH-500 source, matched by id (`question_id('stdmath', problem)`), and each
record is scored by the harness's own rule (`select_rows.right`, as tir4b scores `right`) against the stored gold and the rebuilt one.

Writes, per run dir, `records.rescored.json` (the records with `answer` rebuilt, `right` rescored, and `right_on_record`,
`gold_on_record` kept beside them) into --out/<arm name> (default: the run dir itself); records.json is never overwritten. Prints and
writes a report: rows whose gold changed, records whose verdict flipped (on record -> rebuilt gold), the rule now on the stored gold
(changes of the rule alone), and the API reader's verdict on each flipped record when the run has a verdicts.json.

Only MATH-500 problems of level 3 and 4 are read: every other level is skipped before its text is kept (level 5 is held out). A record
whose id has no level-3/4 problem keeps its stored gold and is counted as `not rebuilt`. MATH rows are listed by id only: no question,
reply or gold text is printed (as `rescore.py`).
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.igc.external_score import question_id  # noqa: E402
from tools.igc.select_rows import right  # noqa: E402
from tools.igc.standard_score import normalize_math  # noqa: E402

MATH500 = 'C:/Users/xenod/mip-work/math500/test.jsonl'
LEVELS = (3, 4)   # level 5 is held out: never read past its level field


def math_golds(path):
    """id -> the rebuilt gold, for MATH-500 problems of level 3 and 4 only."""
    out = {}
    for line in open(path, encoding='utf-8'):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get('level') not in LEVELS:
            continue
        out[question_id('stdmath', r['problem'])] = normalize_math(str(r['answer']))
    return out


def question_of(rec):
    """The question a record answers: a fork's original question, else its id (as rescore.py)."""
    key = rec.get('orig_key') or rec.get('orig_id') or rec['id'].split('__')[-1]
    return key.split('#')[0]


def load_run(path):
    p = Path(path)
    rec_path = p / 'records.json' if p.is_dir() else p
    run = rec_path.parent
    thinking = True
    if (run / 'arm.json').exists():
        thinking = not json.loads((run / 'arm.json').read_text(encoding='utf-8')).get('no_think', False)
    verdicts = {}
    if (run / 'verdicts.json').exists():
        verdicts = json.loads((run / 'verdicts.json').read_text(encoding='utf-8'))
    return run, json.loads(rec_path.read_text(encoding='utf-8')), thinking, verdicts


def rescore_run(records, golds, thinking, verdicts, row_golds=None):
    out, rows = [], dict(changed=set(), not_rebuilt=set(), row_file_differs=set())
    flips, rule_moved, reread = [], [], []
    for r in records:
        r = dict(r)
        text = r['text'] if thinking else '</think>' + r['text']
        q = question_of(r)
        if r.get('suite') != 'stdmath':
            out.append(r)
            continue
        if row_golds is not None and q in row_golds and row_golds[q] != r['answer']:
            rows['row_file_differs'].add(q)
        gold = golds.get(q)
        if gold is None:
            rows['not_rebuilt'].add(q)
            gold = r['answer']
        elif gold != r['answer']:
            rows['changed'].add(q)
        before = bool(r.get('right'))
        now_stored = bool(right({'suite': 'stdmath', 'answer': r['answer']}, text))
        now = bool(right({'suite': 'stdmath', 'answer': gold}, text))
        key = f"{r['id']}#{r.get('sample')}"
        if now_stored != before:
            rule_moved.append(dict(record=key, on_record=before, rule_now_stored_gold=now_stored))
        v = verdicts.get(key)
        v = v.get('verdict') if isinstance(v, dict) else None
        if now != before:
            flips.append(dict(record=key, before=before, after=now, gold_changed=gold != r['answer'], reader=v))
        if gold != r['answer']:   # the reader read this record against the stored gold: its verdict needs a new read
            exact_after = None
            if 'exact' in r:   # --exact-score (tir4b.add_exact) scored it against the stored gold: scored again, as add_exact does
                from tools.igc import exact_score
                res = exact_score.score(r['text'], gold, thinking=thinking, finish=r.get('finish'))
                r['exact_on_record'], r['exact'] = r['exact'], dict(res, scores=exact_score.scores(res))
                exact_after = r['exact']['verdict']
            reread.append(dict(record=key, rule_after=now, reader_on_stored_gold=v,
                               exact_before=(r.get('exact_on_record') or {}).get('verdict'), exact_after=exact_after))
        r['right_on_record'], r['gold_on_record'] = before, r['answer']
        r['answer'], r['right'] = gold, now
        out.append(r)
    return out, rows, flips, rule_moved, reread


def fix_rows(src, dst, golds):
    changed, not_rebuilt, n = [], [], 0
    lines = []
    for line in open(src, encoding='utf-8'):
        if not line.strip():
            continue
        row = json.loads(line)
        n += 1
        if row.get('suite') == 'stdmath':
            gold = golds.get(row['id'])
            if gold is None:
                not_rebuilt.append(row['id'])
            elif gold != row['answer']:
                changed.append(row['id'])
                row['answer'] = gold
        lines.append(json.dumps(row, ensure_ascii=False))
    Path(dst).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'{src} -> {dst}: {n} rows, gold changed {len(changed)} {sorted(changed)}, not rebuilt (no level-3/4 problem) '
          f'{len(not_rebuilt)}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('runs', nargs='*', help='run dirs (or records.json files)')
    ap.add_argument('--rows', help='the row file the runs used: its stdmath golds are checked against the records')
    ap.add_argument('--math500', default=MATH500)
    ap.add_argument('--out', help='write records.rescored.json under OUT/<run name> (default: in the run dir)')
    ap.add_argument('--report', help='the report as JSON')
    ap.add_argument('--fix-rows', nargs=2, metavar=('IN', 'OUT'), help="rewrite a row file's stdmath golds")
    args = ap.parse_args()
    golds = math_golds(args.math500)
    if args.fix_rows:
        if Path(args.fix_rows[0]).resolve() == Path(args.fix_rows[1]).resolve():
            raise SystemExit('--fix-rows: OUT must differ from IN')
        fix_rows(*args.fix_rows, golds)
        if not args.runs:
            return
    if not args.runs:
        ap.error('no run dirs')
    row_golds = None
    if args.rows:
        row_golds = {}
        for line in open(args.rows, encoding='utf-8'):
            if line.strip():
                row = json.loads(line)
                row_golds[row['id']] = row['answer']
    report = {}
    for path in args.runs:
        run, records, thinking, verdicts = load_run(path)
        out, rows, flips, rule_moved, reread = rescore_run(records, golds, thinking, verdicts, row_golds)
        dest = Path(args.out) / run.name if args.out else run
        dest.mkdir(parents=True, exist_ok=True)
        (dest / 'records.rescored.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
        math = [r for r in out if r.get('suite') == 'stdmath']
        before = sum(r['right_on_record'] for r in math)
        after = sum(r['right'] for r in math)
        rep = dict(run=str(run), records=len(math), questions=len({question_of(r) for r in math}), right_on_record=before,
                   right_rebuilt_gold=after, gold_changed=sorted(rows['changed']), not_rebuilt=sorted(rows['not_rebuilt']),
                   row_file_differs=sorted(rows['row_file_differs']), flips=flips, rule_moved_on_stored_gold=rule_moved,
                   reader_to_reread=reread, written=str(dest / 'records.rescored.json'))
        report[run.name] = rep
        print(f"{run.name}: {before} -> {after} right of {len(math)} answers ({rep['questions']} questions); gold changed on "
              f"{len(rows['changed'])} questions {sorted(rows['changed'])}; not rebuilt {len(rows['not_rebuilt'])}")
        if rows['row_file_differs']:
            print(f"  the row file's gold differs from the record's on {sorted(rows['row_file_differs'])}")
        for f in flips:
            print(f"  flip {f['record']}: {'right' if f['before'] else 'wrong'} -> {'right' if f['after'] else 'wrong'}"
                  f"{'' if f['gold_changed'] else ' (gold unchanged: the rule moved)'}; reader {f['reader']}")
        for m in rule_moved:
            print(f"  the rule alone moved {m['record']} on the stored gold: {m['on_record']} -> {m['rule_now_stored_gold']}")
        if reread:
            print(f"  the reader read {len(reread)} records against the stored gold (a new read is needed): "
                  + ', '.join(f"{x['record']} rule {'right' if x['rule_after'] else 'wrong'} / reader {x['reader_on_stored_gold']}"
                              f" / exact {x['exact_before']} -> {x['exact_after']}" for x in reread))
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
