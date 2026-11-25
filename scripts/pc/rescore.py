"""rescore.py: score stored records again with the exact scorer (master plan T14), beside the rule's own `right`. No rerun: the records
keep the raw reply (`AGENTS.md`, "A wrong scorer does not cost the run").

    python scripts/pc/rescore.py RUN_DIR_OR_RECORDS [...] [--out FILE.json] [--quiet]

Each argument is a records.json or a folder holding one. The thinking is read as on in the run unless the folder's arm.json says
`no_think` (then the whole text is the reply, as tir4b scored it with the close tag put in front). For every record it prints nothing;
per source it prints the rule's right / wrong, the exact verdicts by answers, distinct questions and families, the four scores (hedge of
equal values counted or not, an agreeing decimal counted by the 2026-11-11 rule or not), and every answer where the rule and the exact
scorer differ, with what the rule took. Suite `stdmath` rows (MATH-500) are listed by id only: their text is never written out.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.igc import exact_score  # noqa: E402

PRIVATE_SUITES = ('stdmath',)   # MATH-500: ids and verdicts only, never the reply or the gold


def question_of(rec):
    """The question a record answers: a fork's original question, else its id."""
    key = rec.get('orig_key') or rec.get('orig_id') or rec['id'].split('__')[-1]
    return key.split('#')[0]


def family_of(rec):
    return question_of(rec).rsplit('-', 1)[0]


def load(path):
    p = Path(path)
    if p.is_dir():
        p = p / 'records.json'
    arm = p.parent / 'arm.json'
    thinking = True
    if arm.exists():
        thinking = not json.loads(arm.read_text(encoding='utf-8')).get('no_think', False)
    return p, json.loads(p.read_text(encoding='utf-8')), thinking


def rule_took(text, thinking):
    from tools.igc.standard_score import math_answer
    try:
        return math_answer(text if thinking else '</think>' + text)
    except Exception:  # noqa: BLE001 - only for the report
        return None


def rule_now(rec, thinking):
    """The rule as it stands in this commit, applied again (a record's `right` is the rule of the day it ran)."""
    from tools.igc.select_rows import right
    return bool(right({'suite': rec.get('suite', 'arith'), 'answer': rec['answer']}, rec['text'] if thinking else '</think>' + rec['text']))


def rescore(records, thinking=True):
    out = []
    for r in records:
        res = exact_score.score(r['text'], r['answer'], thinking=thinking, finish=r.get('finish'))
        out.append(dict(id=r['id'], sample=r.get('sample'), question=question_of(r), family=family_of(r), suite=r.get('suite'),
                        gold=r['answer'], rule=bool(r.get('right')), rule_now=rule_now(r, thinking),
                        rule_took=rule_took(r['text'], thinking), exact=res,
                        scores=exact_score.scores(res)))
    return out


def tables(rows):
    """Counts by answers, distinct questions and families."""
    def three(sel):
        return dict(answers=len(sel), questions=len({x['question'] for x in sel}), families=len({x['family'] for x in sel}))
    t = {'all': three(rows), 'rule right (on record)': three([x for x in rows if x['rule']]),
         'rule wrong (on record)': three([x for x in rows if not x['rule']]),
         'rule right (this commit)': three([x for x in rows if x['rule_now']])}
    for v in (exact_score.RIGHT, exact_score.WRONG, exact_score.UNDECIDED):
        t[f'exact {v}'] = three([x for x in rows if x['exact']['verdict'] == v])
    for k, n in Counter(f"{x['exact']['verdict']}: {x['exact']['sub']}" for x in rows).items():
        t[f'  {k}'] = three([x for x in rows if f"{x['exact']['verdict']}: {x['exact']['sub']}" == k])
    for k in exact_score.SCORES:
        t[f'score {k}'] = three([x for x in rows if x['scores'][k]])
    return t


def differs(x):
    """The rule and the exact scorer disagree: the rule's right against a strict exact verdict that is not right, or the rule's wrong
    against a verdict that is not wrong."""
    v = x['exact']['verdict']
    return (x['rule'] and v != exact_score.RIGHT) or (not x['rule'] and v != exact_score.WRONG)


def show(x):
    e = x['exact']
    now = '' if x['rule_now'] == x['rule'] else f" (this commit: {'right' if x['rule_now'] else 'wrong'})"
    head = f"{x['id']}#{x['sample']}  rule {'right' if x['rule'] else 'wrong'}{now}  exact {e['verdict']} ({e['sub']})"
    if x['suite'] in PRIVATE_SUITES:
        return head + '  [MATH row: text not shown]'
    boxes = ' | '.join(f"{b['text']} -> {b['verdict']}{' (' + b['sub'] + ')' if b['sub'] else ''}" for b in e['boxes'])
    return head + f"\n      gold {x['gold']}   rule took {x['rule_took']!r}\n      boxes: {boxes or '(none)'}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('sources', nargs='+')
    ap.add_argument('--out')
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args(argv)
    everything = {}
    for src in args.sources:
        p, records, thinking = load(src)
        rows = rescore(records, thinking)
        everything['/'.join(p.parts[-4:-1])] = rows   # a short label, no machine path
        print(f'== {p}  ({len(rows)} answers, thinking {"on" if thinking else "off"})')
        for k, c in tables(rows).items():
            print(f"   {k:58s} {c['answers']:4d} answers  {c['questions']:3d} questions  {c['families']:2d} families")
        diff = [x for x in rows if differs(x)]
        print(f'   rule and exact differ on {len(diff)} answers')
        if not args.quiet:
            for x in diff:
                print('    ', show(x))
    if args.out:
        safe = {k: [dict(x, gold=None if x['suite'] in PRIVATE_SUITES else x['gold'],
                         rule_took=None if x['suite'] in PRIVATE_SUITES else x['rule_took'],
                         exact=dict(x['exact'], boxes=[], detail={}) if x['suite'] in PRIVATE_SUITES else x['exact'])
                    for x in v] for k, v in everything.items()}
        Path(args.out).write_text(json.dumps(safe, indent=1, ensure_ascii=False), encoding='utf-8', newline='\n')
    return everything


if __name__ == '__main__':
    main()
