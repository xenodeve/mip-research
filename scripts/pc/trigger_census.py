"""trigger_census.py: where the channel can steer a value, against where the model writes one (the channel gap audit, 2026-11-25).
CPU only, no transformers: the tokenizer is read from its tokenizer.json (tools/igc/vocab_json.py).

The shim asks MIP only after a trigger token (tir4b: ids.equals, ids.approx, and ids.relations under --relation-put). This walks the
thinking of every stored answer of results/token-channel (dev1, dev2, miss1, arms a and b; 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer;
development rows), the model's own tokens only (software's spans skipped), and counts:
1. each trigger set's tokens, and whether the Planner (round 10 CH's put flags) gives a plan there;
2. tokens that hold a `=` and are no trigger, by their text: those that end in `=` (`)=`, `]=`) are a registration away (the planner
   reads a text ending in `=`); those where the value begins inside the token (`=-`, `=$`) need a plan that starts mid-token;
3. other places a value may follow with no trigger: `\\equiv` and the value words (off without --relation-put), arrows (read as no
   equality, by decision), operators (mid-line: no reader), line ends.

python scripts/pc/trigger_census.py --tokenizer-json PATH [--out results/token-channel/trigger-census.txt]
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import tir4b  # noqa: E402
from tools.igc.mip_planner import Planner  # noqa: E402
from tools.igc.vocab_json import VocabTokenizer  # noqa: E402

RUNS = [ROOT / 'results' / 'token-channel' / d / a for d in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')]
CH = dict(inline_calc=True, mathbackend=True, inline_plain=True, inline_style='general', no_digit_join=True, guard_progress=True,
          think_only=True, channel=True, approx_put=True, long_value=True)
ARROWS = ('→', ' →', '⇒', ' ⇒')
LATEX_ARROWS = ('to', 'rightarrow', 'Rightarrow', 'implies', 'mapsto', 'longrightarrow')   # after a backslash token
OPERATORS = ('times', '×', ' ×', 'cdot', 'div', '÷', ' +', '+', ' -', '-', ' /', '/', ' *', '*')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tokenizer-json', required=True)
    ap.add_argument('--out', default=str(ROOT / 'results' / 'token-channel' / 'trigger-census.txt'))
    a = ap.parse_args()
    tok = VocabTokenizer(a.tokenizer_json)
    eos = [tok.convert_tokens_to_ids('<|endoftext|>'), tok.convert_tokens_to_ids('<|im_end|>')]
    ids = tir4b.Ids(tok, eos)
    pieces = [tok.decode([i]) for i in range(len(tok))]
    eq_other = {i for i, p in enumerate(pieces) if '=' in p and i not in ids.equals}
    eq_ends = {i for i in eq_other if pieces[i].rstrip().endswith('=') and pieces[i].strip() not in
               ('==', '<=', '>=', '!=', ':=', '+=', '-=', '*=', '/=', '===', '!==', '%=', '&=', '^=', '=>', '<=>', '~=')}
    arrows = {i for i, p in enumerate(pieces) if p in ARROWS}
    latex_arrows = {i for i, p in enumerate(pieces) if p in LATEX_ARROWS}
    operators = {i for i, p in enumerate(pieces) if p in OPERATORS}
    cs, by_text, mid_text = {}, Counter(), Counter()
    rows = {}
    for run in RUNS:
        rp = run.parent / 'rows.jsonl'
        if rp.exists():
            for line in rp.read_text(encoding='utf-8').splitlines():
                if line.strip():
                    r = json.loads(line)
                    rows[r['id']] = r
    for run in RUNS:
        recs = json.loads((run / 'records.json').read_text(encoding='utf-8'))
        xs = [json.loads(s) for s in (run / 'ids.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
        c = cs.setdefault('text puts (arms a)' if run.name == 'a' else 'channel (arms b)', Counter())
        for rec, x in zip(recs, xs):
            c['answers'] += 1
            row = rows.get(rec['id']) or dict(id=rec['id'], suite='arith', question='', answer=rec.get('answer', ''))
            r = tir4b.Rollout(row, rec['sample'], x['prompt_ids'], tir4b.Arm(**CH), ids, tok, seed=1)
            planner = Planner(r, pieces)
            out, spans = x['out_ids'], x.get('spans') or []
            inside = set()
            for s, e, _ in spans:
                inside.update(range(s, e))
            text = ''
            for i, t in enumerate(out):
                if t == ids.think_close:
                    break
                text += pieces[t]
                if i in inside:
                    continue
                c['thinking tokens'] += 1
                if t in ids.lines:
                    c['line ends'] += 1
                kind = ('= trigger' if t in ids.equals else '\\approx trigger' if t in ids.approx else
                        'relation word / equiv (trigger only under --relation-put)' if t in ids.relations else
                        '`=` at a token end, no trigger' if t in eq_ends else
                        '`=` inside a token (the value begins in it), no trigger' if t in eq_other else
                        'arrow (read as no equality)' if t in arrows or t in latex_arrows and i and pieces[out[i - 1]].endswith('\\') else 'operator (mid-line, no reader)' if t in operators else None)
                if kind is None:
                    continue
                c[kind] += 1
                if t in eq_ends:
                    by_text[pieces[t] + ' seen'] += 1
                elif t in eq_other:
                    mid_text[pieces[t]] += 1
                if t in ids.equals or t in ids.approx or t in eq_ends:
                    r.out = out[:i + 1]
                    r.spans = [s for s in spans if s[1] <= i + 1]
                    plan = planner.on_trigger(text, 'think')
                    c[kind + ': a plan'] += plan is not None
                    if t in eq_ends and plan is not None:
                        by_text[pieces[t] + ' planned'] += 1
                elif t in eq_other and pieces[t].lstrip().startswith('=') and pieces[t].lstrip()[1:2] in ('-', '\\', '('):
                    # the value would begin inside this token: what the `=` reader gives on the text before it, against what began
                    rest = pieces[t].lstrip()[1:]
                    r.out = out[:i + 1]
                    r.spans = [s for s in spans if s[1] <= i + 1]
                    plan = planner.on_trigger(text[:len(text) - len(rest)], 'think')
                    if plan is not None:
                        v = plan.text.lstrip()
                        c[f'`={rest}` inside a token: a plan, its value begins with {rest!r}' if v.startswith(rest) else
                          f'`={rest}` inside a token: a plan, its value begins otherwise'] += 1
    lines = ['trigger census: where the channel asks MIP, against where the thinking writes a relation (the model\'s own tokens only)',
             '(4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; results/token-channel dev1, dev2, miss1, arms a and b; development rows;',
             ' Planner with round 10 CH\'s put flags; the echo guard read in order per answer)']
    for name, c in cs.items():
        lines += [name] + [f'  {k}: {v}' for k, v in sorted(c.items())]
    lines += ['`=` at a token end, no trigger, by token: ' + ', '.join(f'{k!r} {v}' for k, v in sorted(by_text.items())),
              '`=` inside a token, by token: ' + ', '.join(f'{k!r} {v}' for k, v in mid_text.most_common(20))]
    Path(a.out).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
