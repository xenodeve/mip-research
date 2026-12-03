"""DK, Path B's reach on record: the answers of first pass F (control) that ended on their own with a wrong value ("stopped wrong"),
both sets, which SE1's frozen PopQA thresholds (se1_detect.FROZEN, commit 1dadd86) do NOT mark at the 1.3 moment (the committed
value's first occurrence in the thinking). Those are the wrong answers a mid-decode trigger (Path A) would not reach and a
pre-decode injection (Path B) could. CPU only; reuses se1_detect's reading unchanged.

    python scripts/pc/dk_pathb_reach.py [--work C:/Users/xenod/mip-work] [--out results/modules-1201/dk-pathb-reach.json]

Method (not pre-registered: these choices were settled after a first scratch count had been printed):
- marks are read at the committed value's first occurrence, a moment located with hindsight (the value is known after the stop);
- an answer with no located moment, or no features there, counts as unmarked;
- SimpleQA has no right answer, so PopQA's thresholds are applied to it post hoc (not a measured operating point);
- a question counts as unmarked when any of its stopped-wrong answers is unmarked; counts per feature, and for "no feature marks";
- control only: the `stack` pass (SE2) changes which answers stop wrong.
Writes ids and counts only: no text, no value, no gold. Build label: 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.pc import se1_detect as D  # noqa: E402


def marked(r, f):
    cf = r.get('commit_f')
    if not cf:
        return False
    if f == 'none of the four':
        return any(marked(r, g) for g in D.FEATURES)
    return D.SIGN[f] * cf[f] >= D.SIGN[f] * D.FROZEN[f]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--out', default=str(Path(__file__).resolve().parents[2] / 'results/modules-1201/dk-pathb-reach.json'))
    a = ap.parse_args()
    rows = [D.read_one(*x) for x in D.answers(a.work) if x[1]['finish'] != 'stuck']
    res = dict(label='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti), first pass F, control, tokprob k 64',
               thresholds=D.FROZEN, method=__doc__.split('Method (not pre-registered: these choices were settled after a first scratch count had been printed):')[1].split('Writes')[0].strip(),
               sets={})
    for s in ('popqa', 'simpleqa'):
        sw = [r for r in rows if r['set'] == s and r['label'] == 'stopped wrong']
        o = res['sets'][s] = dict(stopped_wrong=dict(answers=len(sw), questions=len({r['id'] for r in sw})),
                                  no_moment=dict(answers=sum(not r.get('commit_f') for r in sw),
                                                 questions=len({r['id'] for r in sw if not r.get('commit_f')})),
                                  unmarked={})
        for f in list(D.FEATURES) + ['none of the four']:
            unm = [r for r in sw if not marked(r, f)]
            o['unmarked'][f] = dict(answers=len(unm), questions=len({r['id'] for r in unm}),
                                    question_ids=sorted({r['id'] for r in unm}))
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({s: {k: (v if k != 'unmarked' else {f: (x['answers'], x['questions']) for f, x in v.items()})
                          for k, v in o.items()} for s, o in res['sets'].items()}, indent=1))


if __name__ == '__main__':
    main()
