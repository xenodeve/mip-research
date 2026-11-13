"""question_work_sim.py: the replay of `--question-work` on every stored answer of the PC layer (4B NVFP4 W4A8 · llama.cpp(+MIP) · PC
layer, rounds 9 and 10 and their smokes) whose question is one fixed computation.

1. the gate: every working line checked again by gate 3's checker (sympy), per distinct question: lines right / wrong / unchecked;
2. agreement: of the working's intermediate values, how many the model wrote anywhere in its own thinking (does it take the same
   steps), per answer;
3. need: the model's own simple steps `a op b = c` in its thinking (read by a pattern: two numbers or fractions, one operation) whose
   `a op b` is one of the working's steps and whose `c` is wrong: a slip the working would have put the right value in front of.
No model runs; the question line's own value is not counted here (it is round 10's, already gated).
  python scripts/pc/question_work_sim.py > results/round10/question-work-sim.txt
"""
import json
import re
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
sys.stdout.reconfigure(encoding='utf-8')
from gate3_values import value_right   # noqa: E402

W = Path('C:/Users/xenod/mip-work/a100')
NUM = r'(?:\(\s*-?\d+(?:\s*/\s*\d+)?\s*\)|-?\d+(?:\s*/\s*\d+)?)'   # a number or a fraction, bare or in a whole pair of brackets
# a whole step only: nothing glued before it (a word, a digit, a bracket, an operator) and nothing after its value but the line's end,
# `$`, `,` or `. `: `(1 + 20)/6 = 3` and `-73388 / 36903 = -2 \text{ rem}` are pieces of something else, not a step
STEP = re.compile(rf'(?<![\w.)(/*+\-^=])(?<![\w.)(/*+\-^=] )({NUM})\s*(\+|-|\*|/|\\times|\\cdot|\\div|×|÷)\s*({NUM})\s*=\s*(-?\d+(?:\s*/\s*\d+)?)'
                  r'(?=[ \t]*(?:$|\$|,|\.\s|\\\]|\\\)))', re.M)


def frac(s):
    s = s.replace('(', '').replace(')', '').replace(' ', '')
    return Fraction(s)


def main():
    from tools.igc.question_read import read_exact
    from tools.igc.question_work import work_lines
    questions = {}
    for f in W.glob('*.jsonl'):
        for line in f.read_text(encoding='utf-8').splitlines():
            if line.strip():
                x = json.loads(line)
                if x.get('question'):
                    questions[x['id']] = x['question']
    work = {}
    for i, q in questions.items():
        got = read_exact(q)
        if got is not None and isinstance(got[1], Fraction):
            lines = work_lines(got[0], got[1])
            if lines:
                work[i] = (got[0], lines)
    print(f'{len(questions)} questions in the row files; one fixed computation with a working: {len(work)}')

    print('\n== 1. the gate: every working line checked by gate 3 (distinct questions) ==')
    c, bad = Counter(), []
    for i, (expr, lines) in sorted(work.items()):
        for line in lines:
            e, v = line.rsplit(' = ', 1)
            ok = value_right(dict(what='inline value', expr=e, value=v), '')
            c['right' if ok else 'unchecked' if ok is None else 'WRONG'] += 1
            if ok is not True:
                bad.append(f'  {i}: {line} -> {ok}')
    print(f'  {sum(c.values())} lines of {len(work)} questions: {dict(c)}; lines per question: '
          f'{sorted(len(x[1]) for x in work.values())}')
    print('\n'.join(bad))

    print('\n== 2, 3. the stored answers: the working\'s values the model wrote, and its slips on the working\'s own steps ==')
    seen, agg = set(), Counter()
    slips = []
    for rec_file in sorted((W / 'pc').glob('**/records.json')):
        run = rec_file.parent.relative_to(W / 'pc').as_posix()
        for r in json.loads(rec_file.read_text(encoding='utf-8')):
            if r['id'] not in work:
                continue
            seen.add(r['id'])
            expr, lines = work[r['id']]
            think = r['text'].split('</think>')[0]
            values = {ln.rsplit(' = ', 1)[1] for ln in lines}
            wrote = {v for v in values if re.search(rf'(?<![\d./]){re.escape(v)}(?![\d.]|/\d)', think.replace(' ', ''))}
            agg['answers'] += 1
            agg['values'] += len(values)
            agg['values the model wrote'] += len(wrote)
            steps = {}
            for ln in lines:
                e, v = ln.rsplit(' = ', 1)
                m = STEP.fullmatch(ln.replace(" ", ""))
                if m:
                    steps[(frac(m.group(1)), m.group(2), frac(m.group(3)))] = v
            for m in STEP.finditer(think):
                try:
                    a, b, written = frac(m.group(1)), frac(m.group(3)), frac(m.group(4))
                except (ValueError, ZeroDivisionError):
                    continue
                op = {'\\times': '*', '\\cdot': '*', '×': '*', '\\div': '/', '÷': '/'}.get(m.group(2), m.group(2))
                if (a, op, b) in steps:
                    agg['model steps on a working step'] += 1
                    if written != frac(steps[(a, op, b)]):
                        agg['slips'] += 1
                        slips.append(f"  {run} {r['id']}#{r.get('sample', 0)} ({'right' if r['right'] else 'wrong'}): "
                                     f"{m.group(0)!r}, the working: {steps[(a, op, b)]}")
    print(f'  {len(seen)} questions, {dict(agg)}')
    print(f"  the model wrote {agg['values the model wrote']} of the working's {agg['values']} values somewhere in its thinking "
          f"({100 * agg['values the model wrote'] / max(1, agg['values']):.0f} %)")
    print('\n'.join(slips[:60]))


if __name__ == '__main__':
    main()
