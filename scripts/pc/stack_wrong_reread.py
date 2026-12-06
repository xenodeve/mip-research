"""stack_wrong_reread.py: the automatic part of paper 1's Q10 re-read (where each `stack` answer that finished wrong first goes wrong).

It runs T13's own reader (scripts/pc/wrong_answers.py: analyze, propose, the second evaluator on every steered value) over the stored
bed 4 `stack` records, so the classes compare with T13's. The class of each answer is then confirmed or overridden by reading the
text (the `readings` in results/modules-1205/stack-q10-wrong-classes.json); this script only proposes.

Two outputs:
- only when `--progress FILE` is given, outside the repository: the full analysis per wrong answer, which holds answer text and the
  key (never copied into the repository; the 2026-12-06 run wrote ~/mip-work/stack-q10/analysis.jsonl);
- to stdout, ids, proposed classes and counts only (no key, no value, no reply text), and for EVERY stack answer (right or wrong) the
  second evaluator's verdict on each steered value: agree / differ / not read, by the event's `what`.

    python scripts/pc/stack_wrong_reread.py [--bed ~/mip-work/bed4] [--tok ~/mip-work/q4b-hf] [--json OUT]

CPU only; reads records, runs no model.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE.parent))

import wrong_answers as wa  # noqa: E402

# the stages of results/modules-1205/stack-study-bed4-crosstab.json (stack folder, control folders), then bed 4's other stack folders
CROSSTAB = {
    'W6-MATH (arm)': ('cmp-w6-math-5060/stack', ['cmp-w6-math-5060/control']),
    'final CD': ('cmp-final-4070-cd/stack', ['cmp-final-4070-cd/control']),
    'fresh1127 a2': ('cmp-final-4070-fresh1127a2/stack', ['cmp-final-4070-fresh1127a2/control']),
    'fresh1127 b2': ('cmp-final-4070-fresh1127b2/stack', ['cmp-final-4070-fresh1127b2/control']),
    'final FPab': ('cmp-final-5060-fpab/stack', ['fp-a-mixed/control', 'fp-b-linear1d/control']),
    'W4b FPab (arm)': ('cmp-w4b-5060-stack/stack', ['fp-a-mixed/control', 'fp-b-linear1d/control']),
    'final muldiv': ('cmp-final-4070-muldiv/stack', ['fp-a-muldiv/control']),
}
DEV_APART = {   # development rows (optA) and bed 4 stack runs outside the cross-tab: counted apart, never pooled with it
    'optA 4070 (dev rows)': 'cmp-optA-4070/stack',
    'optA 5060 (dev rows)': 'cmp-optA-5060/stack',
    'W4b 4070 stack': 'cmp-w4b-4070-stack/stack',
    'FP-d surd+swr 5060': 'cmp-fpd-surdswr-5060/stack',
    'W5 divbig 5060': 'cmp-w5-5060-divbig/stack',
    'W5b divbig 5060': 'cmp-w5b-5060-divbig/stack',
    'W5c divbig 4070 (partial)': 'cmp-w5c-4070-divbig/stack',
    'W5c divbig 5060': 'cmp-w5c-5060-divbig/stack',
    'W5c2 divbig 5060': 'cmp-w5c2-5060-divbig/stack',
    'confirm divbig 5060': 'cmp-confirm-divbig-5060/stack',
    'confirm fresh 4070': 'cmp-confirm-fresh-4070/stack',
    'confirm fresh 5060': 'cmp-confirm-fresh-5060/stack',
    'final FPE 4070': 'cmp-final-4070-fpe/stack',
    'W6 FPE 4070': 'cmp-w6-fpe-4070/stack',
}


def load(bed, sub, questions):
    d = bed / sub
    arm = json.loads((d / 'arm.json').read_text(encoding='utf-8'))
    prompts = {}
    for ln in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
        if ln.strip():
            x = json.loads(ln)
            prompts.setdefault(x['id'], x['prompt_ids'])
    out = []
    for r in json.loads((d / 'records.json').read_text(encoding='utf-8')):
        qid = wa._qid(r['id'])
        out.append(dict(key=f"{sub}:{r['id']}#{r['sample']}", source=sub, run=sub, rid=r['id'], qid=qid, family=wa.family_of(qid),
                        sample=str(r['sample']), right=bool(r['right']), finish=r.get('finish'), tokens=r.get('tokens'),
                        text=r.get('text') or '', events=r.get('events') or [], gold=str(r.get('answer')),
                        question=questions.decode(prompts[r['id']]) if r['id'] in prompts and not r['right'] else None,
                        arm=arm, suite=r.get('suite'), answer_class=r.get('answer_class')))
    return out


_ORIG_PUTS_CHECKED = wa.puts_checked
_BASE = re.compile(r'(?<![0-9A-Za-z.])([0-9A-Za-z]+)_\{?(\d{1,2})\}?(?![\d}])')


def checked(events):
    """wrong_answers.puts_checked, one event at a time: its approx branch raises Irrational on an irrational `\\approx` value, which
    is then checked by second_eval.check_approx (half a unit of the 10th significant digit, the --approx-put spelling)."""
    from tools.igc.second_eval import check_approx
    out = []
    for e in events or ():
        base = _BASE.search(str(e.get('expr') or ''))
        if base and 'value' in e:   # `n_b` / `n_{b}`, a numeral in base b: neither evaluator reads it (`_` is not in their grammar;
            # plain Python reads `122_5` as 1225), so the numeral is turned into its value first and the rest checked as usual
            try:
                ex = _BASE.sub(lambda m: str(int(m.group(1), int(m.group(2)))), e['expr'])
                out += [(e, v, d + ' (base subscripts read as numerals)') for _e, v, d in _ORIG_PUTS_CHECKED([dict(e, expr=ex)])]
                continue
            except Exception:   # noqa: BLE001
                pass
        try:
            out += _ORIG_PUTS_CHECKED([e])
        except Exception:   # noqa: BLE001
            try:
                v, mine, d = check_approx(e['expr'], e['value'])
                out.append((e, v, f'second evaluator check_approx {mine} ({d})'))
            except Exception as why:   # noqa: BLE001
                out.append((e, 'not read', f'{type(why).__name__}'))
    return out


def set_of(a):
    return 'MATH-500' if a['family'] == 'stdmath' or str(a.get('suite')) == 'stdmath' else 'DeepMind ' + a['family'].replace('dm_', '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bed', default=str(Path.home() / 'mip-work' / 'bed4'))
    ap.add_argument('--tok', default=str(Path.home() / 'mip-work' / 'q4b-hf'))
    ap.add_argument('--progress', default='', help='opt-in: a file OUTSIDE the repository for the full analysis (it holds text and keys)')
    ap.add_argument('--json', default='')
    a = ap.parse_args()
    bed = Path(a.bed)
    questions = wa.Questions(Path(a.tok))
    import os
    summary = dict(stages={}, steered_check={})
    if a.progress:
        Path(a.progress).parent.mkdir(parents=True, exist_ok=True)
    with (open(a.progress, 'w', encoding='utf-8') if a.progress else open(os.devnull, 'w', encoding='utf-8')) as pf:
        for group, table in (('crosstab', {k: v[0] for k, v in CROSSTAB.items()}), ('apart', DEV_APART)):
            for name, sub in table.items():
                if not (bed / sub / 'records.json').exists():
                    summary['stages'][name] = dict(group=group, folder=sub, missing=True)
                    continue
                ans = load(bed, sub, questions)
                sc = Counter()
                sc_what = defaultdict(Counter)
                for x in ans:   # every steered / put value of every stack answer, right or wrong, checked again
                    for e, v, _d in checked(x['events']):
                        sc[v] += 1
                        sc_what[str(e.get('what') or e.get('kind'))][v] += 1
                        if v == 'differ':
                            sc['differ_on_' + ('right' if x['right'] else 'wrong')] += 1
                            sc['differ_two_readings'] += bool(wa.two_readings(e['expr']))
                wrong = [x for x in ans if not x['right']]
                rows = []
                for x in wrong:
                    _orig = wa.puts_checked
                    wa.puts_checked = checked   # analyze() checks the puts too
                    try:
                        res = wa.analyze(x)
                    finally:
                        wa.puts_checked = _orig
                    p, sec, _ev = wa.propose(res)
                    full = dict(res, proposed=p, proposed_secondary=sec, proposed_evidence=_ev, stage=name, set=set_of(x),
                                record_answer_class=x['answer_class'])
                    pf.write(json.dumps(full, ensure_ascii=False, default=str) + '\n')
                    rows.append(dict(key=x['key'].split(':', 1)[1], qid=x['qid'], set=set_of(x), finish=x['finish'], proposed=p,
                                     secondary=sec, n_false=res['n_false'], puts=res['puts'], puts_differ=len(res['puts_differ']),
                                     closes=[c['kind'] for c in res['closes']], final_vs_key=res['final_vs_gold'],
                                     thinking_value_is_key=res['thinking_value_is_gold'],
                                     key_in_thinking=res['gold_in_thinking'] is not None, hedge=bool(res['hedge']),
                                     answer_class=x['answer_class']))
                summary['stages'][name] = dict(group=group, folder=sub, answers=len(ans), questions=len({x['qid'] for x in ans}),
                                               wrong=len(wrong), wrong_questions=len({x['qid'] for x in wrong}),
                                               not_stop=sum(1 for x in ans if x['finish'] != 'stop'), rows=rows)
                summary['steered_check'][name] = dict(total=dict(sc), by_what={k: dict(v) for k, v in sc_what.items()})
                print(name, len(ans), 'answers;', len(wrong), 'wrong;', dict(sc), flush=True)
    if a.json:
        Path(a.json).write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
