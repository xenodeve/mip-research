"""frozen10, A against B under each scoring (master plan T14). B = A + `--verified-close` by fork at A's answer close, rebuilt from A's
records exactly as the published evaluation did (`f10_eval.py`, kept with the records): where A's events hold an `answer close`, B's
reply is A's text up to the last `The final answer is $\\boxed` and then a box holding the model's own last spelling of the question's
exact value (`tir4b.model_spelling` of `question_read.read_exact`); everywhere else B is A.

    python results/exact-score/f10_pairs.py F10_DIR     (holds a, a2, a3 and rows.jsonl; C:\\Users\\top00\\mip-work\\keep-2026-11-25\\f10res\\f10_full)

Build label: 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4. Prints, per scoring, A right, B right, B alone right, A alone right, the
one-sided sign test, right to wrong, and the answers by class (model's own / guided / written by software).
"""
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.igc import exact_score  # noqa: E402
from tools.igc.answer_class import classify_answer, WRITTEN_BY_SOFTWARE  # noqa: E402
from tools.igc.question_read import read_exact  # noqa: E402
from tools.igc.standard_score import math_right  # noqa: E402
from tools.igc.tir4b import model_spelling  # noqa: E402

CUE = 'The final answer is $\\boxed'


def pairs(d):
    rows = {r['id']: r for r in map(json.loads, (d / 'rows.jsonl').read_text(encoding='utf-8').splitlines()) if r}
    recs = []
    for part in sorted(p for p in d.iterdir() if p.is_dir() and (p / 'records.json').exists()):
        recs += json.loads((part / 'records.json').read_text(encoding='utf-8'))
    out = []
    for r in sorted(recs, key=lambda r: (r['id'], r['sample'])):
        row = rows[r['id']]
        a_text, b_text, forced, act = r['text'], r['text'], False, None
        if 'answer close' in [e['kind'] for e in r.get('events', [])]:
            forced = True
            got = read_exact(row['question'])
            i = r['text'].rfind(CUE)
            own = None
            if got is not None and isinstance(got[1], Fraction) and i >= 0:
                own = model_spelling(r['text'][:i], got[1])
            if own is not None:
                b_text = r['text'][:i] + CUE + '{' + own + '}$.'
                act = own
        a_class = classify_answer(r)
        b_class = WRITTEN_BY_SOFTWARE if act is not None else a_class
        out.append(dict(id=r['id'], sample=r['sample'], gold=row['answer'], forced=forced, act=act, a_class=a_class, b_class=b_class,
                        a_rule=math_right(a_text, row['answer']), b_rule=math_right(b_text, row['answer']),
                        a_exact=exact_score.score(a_text, row['answer'], finish=r.get('finish')),
                        b_exact=exact_score.score(b_text, row['answer'], finish=r.get('finish'))))
    return out


def sign_p(win, loss):
    n = win + loss
    return sum(math.comb(n, i) for i in range(win, n + 1)) / 2 ** n if n else 1.0


def table(out, name, a_of, b_of):
    a = [a_of(x) for x in out]
    b = [b_of(x) for x in out]
    win = sum((not x) and y for x, y in zip(a, b))
    loss = sum(x and not y for x, y in zip(a, b))
    by = {}
    for x, ar, br in zip(out, a, b):
        for arm, cls, right in (('A', x['a_class'], ar), ('B', x['b_class'], br)):
            c = by.setdefault((arm, cls), [0, 0])
            c[0] += 1
            c[1] += bool(right)
    qs_win = sorted({x['id'] for x, ar, br in zip(out, a, b) if br and not ar})
    print(f'{name:28s} A {sum(a):3d}  B {sum(b):3d} of {len(out)}  B alone {win} ({len(qs_win)} questions)  A alone {loss}  '
          f'p = {sign_p(win, loss):.4g}  right to wrong {loss}')
    print('      classes (arm, class: right / answers):', ', '.join(f'{k[0]} {k[1]}: {v[1]}/{v[0]}' for k, v in sorted(by.items())))
    print('      B alone right:', [f"{x['id']}#{x['sample']}" for x, ar, br in zip(out, a, b) if br and not ar])
    return dict(A=sum(a), B=sum(b), b_alone=win, a_alone=loss, p=sign_p(win, loss), b_alone_questions=qs_win,
                classes={f'{k[0]} {k[1]}': v for k, v in by.items()})


def main():
    out = pairs(Path(sys.argv[1]))
    result = {'rule (published)': table(out, 'rule (published)', lambda x: x['a_rule'], lambda x: x['b_rule'])}
    for k in exact_score.SCORES:
        result[f'exact {k}'] = table(out, f'exact {k}', lambda x, k=k: exact_score.scores(x['a_exact'])[k],
                                     lambda x, k=k: exact_score.scores(x['b_exact'])[k])
    print('forced acts:')
    for x in out:
        if x['forced']:
            print(f"   {x['id']}#{x['sample']}  act {x['act']}  gold {x['gold']}  A exact {x['a_exact']['verdict']} ({x['a_exact']['sub']})  "
                  f"B exact {x['b_exact']['verdict']} ({x['b_exact']['sub']})")
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(result, indent=1), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
