"""steer_read.py: the read of a pc_steer.sh run (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer): B (text, --think-only) against CS (the
token channel, values in the final answer too, --steer-close, --steer-box).

1. per answer of both arms: the rule's verdict, tokens (with what MIP put), tokens after `</think>`, the boxed value, and for CS where
   the thinking closed (a steered close or the model's own) and how far after the question line;
2. CS's touches by kind and place: every steered value and its steps (raise / force / declined), in the thinking, in the final answer,
   in a box; the close offers and those taken; the box offers and those taken; answers whose box holds a value steered in their final
   answer (counted apart, AGENTS.md);
3. pairs B vs CS by the rule, right -> wrong named, the one-sided sign test, total tokens.
  python scripts/pc/steer_read.py C:/Users/xenod/mip-work/a100/pc/st-TAG ROWS
"""
import json
import re
import sys
from collections import Counter
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

BOX = re.compile(r'\\boxed\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}')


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
    got, touches = {}, Counter()
    for arm in ('b', 'cs'):
        recs = json.loads((out / arm / 'records.json').read_text(encoding='utf-8'))
        ids = {}
        for line in (out / arm / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if line.strip():
                x = json.loads(line)
                ids[(x['id'], x.get('sample', 0))] = x
        for r in recs:
            k = (r['id'], r.get('sample', 0))
            o = ids[k]['out_ids']
            close = next((i for i, t in enumerate(o) if t == close_id), len(o))
            boxes = BOX.findall(r['text'])
            g = dict(rule=right(rows[r['id']], r['text']), note=form_note(r['text'], rows[r['id']]['answer']),
                     tokens=r['tokens'] + r['injected'], after=len(o) - close - 1 if close < len(o) else 0, close=close,
                     box=boxes[-1] if boxes else None, events=r['events'])
            if arm == 'cs':
                line_end = next((e['at'] for e in r['events'] if e.get('what') and 'question line' in e['what']), None)
                # taken by the model: the shim raised it (a close the driver put is no take)
                steered_close = [e for e in r['events'] if e['kind'] == 'steered close' and 'raise' in (e.get('kinds') or [])]
                g['closed_by'] = 'steered' if steered_close else 'model' if close < len(o) else 'none'
                g['close_after_line'] = close - (line_end or 0)
                box_vals = []
                for e in r['events']:
                    if e['kind'] not in ('steered value', 'steered close'):
                        continue
                    place = 'box' if e.get('what') == 'box value' else 'thinking' if e['at'] < close else 'final answer'
                    if e.get('what') == 'close offer':
                        place = 'close'
                    touches[f'{place}: plans'] += 1
                    touches[f'{place}: done'] += bool(e.get('done'))
                    for kind in e.get('kinds', []):
                        touches[f'{place}: step {kind}'] += 1
                    if place == 'final answer' and e.get('done'):
                        box_vals.append(str(e.get('value')))
                g['box_from_answer_value'] = bool(g['box'] and any(g['box'].replace(' ', '') == v.replace(' ', '') for v in box_vals))
                g['channel'] = r.get('channel')
            got[(arm,) + k] = g

    print('== 1. per answer ==')
    for arm in ('b', 'cs'):
        s = Counter()
        for k, g in sorted(got.items()):
            if k[0] != arm:
                continue
            s['answers'] += 1
            s['right'] += g['rule']
            s['tokens'] += g['tokens']
            s['after </think>'] += g['after']
            extra = ''
            if arm == 'cs':
                s[f"closed by {g['closed_by']}"] += 1
                s['box holds a value steered in its final answer'] += g['box_from_answer_value']
                extra = f", closed by {g['closed_by']} {g['close_after_line']:,} tokens after the line start"
            print(f"  {arm} {k[1]}#{k[2]}: {'right' if g['rule'] else 'WRONG'}{'; ' + g['note'] if g['note'] else ''}; {g['tokens']:,} tokens, "
                  f"{g['after']:,} after </think>; box {str(g['box'])[:40]!r}{extra}")
        print(f'  {arm}: {dict(s)}')

    print('\n== 2. CS touches by place and kind ==')
    for k in sorted(touches):
        print(f'  {k}: {touches[k]}')
    stats = Counter()
    for arm_dir in ('cs',):
        rep = json.loads((out / arm_dir / 'report.json').read_text(encoding='utf-8'))
        stats.update(rep.get('channel', {}))
    print(f'  service counts: {dict(stats)}')

    print('\n== 3. pairs, B vs CS (rule) ==')
    keys = sorted({k[1:] for k in got if ('b',) + k[1:] in got and ('cs',) + k[1:] in got})
    win = [k for k in keys if got[('cs',) + k]['rule'] and not got[('b',) + k]['rule']]
    lose = [k for k in keys if got[('b',) + k]['rule'] and not got[('cs',) + k]['rule']]
    tb = sum(got[('b',) + k]['tokens'] for k in keys)
    tc = sum(got[('cs',) + k]['tokens'] for k in keys)
    print(f'  {len(keys)} pairs: cs only right {len(win)}, b only right {len(lose)}, p = {sign_p(len(win), len(lose)):.3g}; '
          f'right -> wrong: {lose}; wrong -> right: {win}; tokens b {tb:,}, cs {tc:,}')


if __name__ == '__main__':
    main()
