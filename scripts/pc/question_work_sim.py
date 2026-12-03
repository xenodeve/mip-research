"""question_work_sim.py: the replay of `--question-work` on every stored answer of the PC layer (4B NVFP4 W4A8 · llama.cpp(+MIP) · PC
layer, rounds 9 and 10 and their smokes) whose question is one fixed computation.

1. the gate: every working line checked again by gate 3's checker (sympy), per distinct question: lines right / wrong / unchecked;
2. agreement, on control answers only (the plain model, nothing put): of the working's `a op b = c` steps, which the model wrote as a
   whole step (its operands and operation read as numbers by a pattern), per distinct question, and in which form it spelled the value;
3. need: those steps where the model's value differs (leads, each to be read, not classified slips).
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
NUM = r'(?:\(\s*-?\d+(?:\.\d+)?(?:\s*/\s*\d+)?\s*\)|-?\d+(?:\.\d+)?(?:\s*/\s*\d+)?)'   # a number or a fraction, bare or in a whole pair of brackets
# a whole step only: nothing glued before it (a word, a digit, a bracket, an operator) and nothing after its value but the line's end,
# `$`, `,` or `. `: `(1 + 20)/6 = 3` and `-73388 / 36903 = -2 \text{ rem}` are pieces of something else, not a step
STEP = re.compile(rf'(?<![\w.)(/*+\-^=])(?<![\w.)(/*+\-^=] )({NUM})\s*(\+|-|\*|/|\\times|\\cdot|\\div|×|÷)\s*({NUM})\s*=\s*(-?\d+(?:\.\d+)?(?:\s*/\s*\d+)?)'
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

    print('\n== 2, 3. control answers only (the plain model, no value put): the working\'s steps the model wrote as whole steps ==')
    # a step is matched by its operands and operation read as numbers (`-1/24 * 6`, `(-1/24) \times 6`), never by a bare value, which
    # small numbers hit anywhere; the working's gcd and remainder lines are not `a op b` and are counted apart
    steps_of = {}
    for i, (expr, lines) in work.items():
        steps, other = {}, 0
        for ln in lines:
            m = STEP.fullmatch(ln.replace(' ', ''))
            if m:
                steps[(frac(m.group(1)), m.group(2), frac(m.group(3)))] = ln.rsplit(' = ', 1)[1]
            else:
                other += 1
        steps_of[i] = (steps, other)
    per_q = {}   # question -> {step key: Counter of how the model wrote it}
    answers, runs = Counter(), set()
    slips = []
    for rec_file in sorted((W / 'pc').glob('**/records.json')):
        run = rec_file.parent.relative_to(W / 'pc').as_posix()
        if not re.search(r'(?:^|[-/])ctrl$', run):
            continue
        for r in json.loads(rec_file.read_text(encoding='utf-8')):
            if r['id'] not in work:
                continue
            runs.add(run)
            answers[r['id']] += 1
            steps, _ = steps_of[r['id']]
            got = per_q.setdefault(r['id'], {k: Counter() for k in steps})
            think = r['text'].split('</think>')[0]
            for m in STEP.finditer(think):
                try:
                    a, b, written = frac(m.group(1)), frac(m.group(3)), frac(m.group(4))
                except (ValueError, ZeroDivisionError):
                    continue
                op = {'\\times': '*', '\\cdot': '*', '×': '*', '\\div': '/', '÷': '/'}.get(m.group(2), m.group(2))
                k = (a, op, b)
                if k not in steps:
                    continue
                ours = steps[k]
                if written != frac(ours):
                    got[k]['other value'] += 1
                    slips.append(f"  {run} {r['id']}#{r.get('sample', 0)} ({'right' if r['right'] else 'wrong'}): {m.group(0).strip()!r}, "
                                 f"the working: {ours}")
                elif m.group(4).replace(' ', '') == ours:
                    got[k]['same value, same form'] += 1
                else:
                    got[k]['same value, another form'] += 1
                    got[k]['form: ' + m.group(4).replace(' ', '') + ' for ' + ours] += 1
    print(f'  control runs: {sorted(runs)}')
    print(f'  {len(per_q)} distinct questions, {sum(answers.values())} control answers')
    tot = Counter()
    forms = Counter()
    for i, got in sorted(per_q.items()):
        steps, other = steps_of[i]
        written = sum(1 for k in steps if got[k]['same value, same form'] + got[k]['same value, another form'] + got[k]['other value'])
        tot['steps'] += len(steps)
        tot['steps the model wrote in some control answer'] += written
        tot['gcd / remainder lines (not read here)'] += other
        for k in steps:
            for kind, n in got[k].items():
                if kind.startswith('form: '):
                    forms[kind[6:]] += n
                else:
                    tot[kind] += n
        print(f'  {i}: {written} of {len(steps)} steps written as steps ({answers[i]} answers); not written: '
              f'{[f"{a} {o} {b}" for (a, o, b) in steps if not sum(got[(a, o, b)].values())][:6]}')
    print(f'  total: {dict(tot)}')
    print(f'  the model\'s other spellings of the working\'s value (theirs for ours): {dict(forms.most_common(12))}')
    print('  steps with another value (read by the pattern; each is a lead, not a classified slip):')
    print('\n'.join(slips[:40]))


if __name__ == '__main__':
    main()
