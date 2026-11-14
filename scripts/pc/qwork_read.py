"""qwork_read.py: the read of the --question-work run (scripts/pc/pc_qwork.sh; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer).

1. every working line BW put, checked again by gate 3's checker (sympy), split by answers that finished right and wrong;
2. per answer of both arms: thinking tokens after what was put at the start (the line, and in BW its working), a close within 1,000
   tokens, a doubt word in the 40 tokens after it (put_reject.py's words), the result;
3. pairs B vs BW (and B vs BC, --question-close, when the run has it) by the rule and by the API reader's corrected verdict, on every pair and on the pairs whose row gets a working
   (`div_big-928` and `9977` are integer quotients: no working, the two arms are the same there), with the one-sided sign test.
  python scripts/pc/qwork_read.py C:/Users/xenod/mip-work/a100/pc/qw-TAG ROWS
"""
import json
import re
import sys
from collections import Counter
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
sys.stdout.reconfigure(encoding='utf-8')
from gate3_values import value_right   # noqa: E402

REJECT = re.compile(r"\bwait\b|\bno,|\bno\.|\bnot right\b|\bincorrect\b|\bmistake\b|\bwrong\b|\bactually\b|"
                    r"let me (?:re-?compute|re-?check|recalculate|double|verify)", re.I)


def sign_p(wins, losses):
    n = wins + losses
    return sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n if n else 1.0


def main():
    out, rows_file = Path(sys.argv[1]), Path(sys.argv[2])
    from transformers import AutoTokenizer
    from tools.igc.select_rows import right
    from tools.igc.standard_score import form_note
    tok = AutoTokenizer.from_pretrained('C:/Users/xenod/mip-work/q4b-hf')
    close_id = tok.convert_tokens_to_ids('</think>')
    rows = {json.loads(x)['id']: json.loads(x) for x in rows_file.read_text(encoding='utf-8').splitlines() if x.strip()}
    got = {}
    arms = [a for a in ('b', 'bw', 'bc') if (out / a / 'records.json').exists()]
    for arm in arms:
        recs = json.loads((out / arm / 'records.json').read_text(encoding='utf-8'))
        ids = {}
        for line in (out / arm / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if line.strip():
                x = json.loads(line)
                ids[(x['id'], x.get('sample', 0))] = x
        tri = {}
        p = out / arm / 'triage.json'
        if p.exists():
            tri = {(t['id'], t['sample']): t for t in json.loads(p.read_text(encoding='utf-8'))}
        for r in recs:
            k = (r['id'], r.get('sample', 0))
            t = tri.get(k)
            rule = right(rows[r['id']], r['text'])
            corrected = (t['verdict'] or {}).get('verdict') == 'same' if t and t.get('verdict') else rule
            o = ids[k]['out_ids']
            spans = [s for s in (ids[k].get('spans') or []) if len(s) > 2 and s[2] in ('question line', 'question work')]
            start = max((s[1] for s in spans), default=0)
            close = next((i for i, x in enumerate(o) if x == close_id), len(o))
            work = next((e for e in r['events'] if e['kind'] == 'question work'), None)
            got[(arm,) + k] = dict(rule=rule, corrected=corrected, note=form_note(r['text'], rows[r['id']]['answer']), work=work,
                                   after=close - start, doubt=bool(REJECT.search(tok.decode(o[start:start + 40]))),
                                   next=tok.decode(o[start:start + 14]), tokens=r['tokens'] + r['injected'])

    print('== 1. the working, checked by gate 3 ==')
    c = Counter()
    for k, g in sorted(got.items()):
        if k[0] == 'bw' and g['work']:
            for line in g['work']['lines']:
                e, v = line.rsplit(' = ', 1)
                ok = value_right(dict(what='inline value', expr=e, value=v), '')
                c[('right answers' if g['rule'] else 'wrong answers', 'right' if ok else 'unchecked' if ok is None else 'WRONG')] += 1
                if ok is not True:
                    print(f'  {k[1]}#{k[2]}: {line} -> {ok}')
    print(f'  {dict(c)}')

    print('\n== 2. after the start: thinking tokens, a close within 1,000, a doubt, the result ==')
    for arm in arms:
        s = Counter()
        for k, g in sorted(got.items()):
            if k[0] != arm:
                continue
            s['answers'] += 1
            s['closed within 1,000'] += g['after'] <= 1000
            s['doubt after it'] += g['doubt']
            s['right (rule)'] += g['rule']
            s['right (corrected)'] += g['corrected']
            s['tokens'] += g['tokens']
            print(f"  {arm} {k[1]}#{k[2]}{' (working)' if g['work'] else ''}: {g['after']:,} thinking tokens after it, doubt "
                  f"{'yes' if g['doubt'] else 'no'}, rule {'right' if g['rule'] else 'WRONG'}, corrected "
                  f"{'right' if g['corrected'] else 'WRONG'}{'; ' + g['note'] if g['note'] else ''}; next: {g['next']!r}")
        print(f'  {arm}: {dict(s)}')

    keys = sorted({k[1:] for k in got})
    worked = {k for k in keys if any(got.get((a,) + k, {}).get('work') for a in arms)}
    for other in [a for a in arms if a != 'b']:
        print(f'\n== 3. pairs, B vs {other.upper()} ==')
        for score in ('rule', 'corrected'):
            for name, sub in (('every pair', keys), ('pairs with a working', [k for k in keys if k in worked])):
                w = [k for k in sub if ('b',) + k in got and (other,) + k in got]
                win = [k for k in w if got[(other,) + k][score] and not got[('b',) + k][score]]
                lose = [k for k in w if got[('b',) + k][score] and not got[(other,) + k][score]]
                print(f'  {score}, {name} ({len(w)}): {other} only right {len(win)}, b only right {len(lose)}, '
                      f'p = {sign_p(len(win), len(lose)):.3g}; right -> wrong: {lose}')
        sub = [k for k in keys if k in worked]
        cl = {a: sum(got[(a,) + k]['after'] <= 1000 for k in sub if (a,) + k in got) for a in ('b', other)}
        pair = [k for k in keys if ('b',) + k in got and (other,) + k in got]
        tk = {a: sum(got[(a,) + k]['tokens'] for k in pair) for a in ('b', other)}
        print(f'  closes within 1,000 tokens on the {len(sub)} answers with a working: b {cl["b"]}, {other} {cl[other]}; '
              f'tokens on the {len(pair)} paired answers (with what MIP put): b {tk["b"]:,}, {other} {tk[other]:,}')


if __name__ == '__main__':
    main()
