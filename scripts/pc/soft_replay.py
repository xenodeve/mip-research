"""soft_replay.py: the simulation gate of --relation-put and --suppress-wrong (token channel phase 2-3, 2026-11-23). CPU only.

Drives tir4b's Rollout and the channel's Planner over stored answers, token by token, as the shim would: at every trigger token in the
thinking (`=` and the relation tokens) the planner is asked on the text so far. For every soft plan:
1. the value checked again independently (an equiv's residue by sympy and the modulus named; any other by gate 3's sympy check);
2. what the stored model wrote there: a word (the plan declines, nothing changes), the same number (steered, nothing changes), or
   another number (the plan would have made it software's value: each is listed to be read).
A replay stops at nothing: soft plans never cut, close or insert, so the stored text stays what the model would write up to the first
`differ` in each answer; later events in that answer are counted apart ("after a differ").

python scripts/pc/soft_replay.py --tokenizer DIR --runs results/token-channel/dev1/a ... --out OUT.json
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
from tools.igc import tir4b  # noqa: E402
from tools.igc.mip_planner import Planner  # noqa: E402

NUMBER = re.compile(r'\s*\$?\s*[-−]?\d')


def value_right(expr, value):
    """Checked again, apart from the planner: an equiv's residue by mathexpr's exact value (sympy if it cannot read it) and the
    modulus; any other value by gate 3's own check of an inline value (`q rem r`, a cut decimal, an exact value by its meaning)."""
    from gate3_values import _sym, value_right as gate3
    from tools.igc.mathexpr import evaluate
    m = re.match(r'^(.*) \\pmod\{(\d+)\}$', expr)
    if m:
        v = evaluate(m.group(1))
        if v is None:
            a = _sym(m.group(1))
            if a is None or a.free_symbols or not a.is_integer:
                return None
            v = int(a)
        if v.denominator != 1 if hasattr(v, 'denominator') else False:
            return None
        return int(v) % int(m.group(2)) == int(value)
    return gate3(dict(what='inline value', expr=expr, value=value), '')


def replay(rec, ids_rec, row, tok, ids, pieces, flags):
    arm = tir4b.Arm(inline_calc=True, inline_plain=True, mathbackend=True, no_digit_join=True, guard_progress=True, think_only=True,
                    channel=True, **flags)
    r = tir4b.Rollout(row, rec['sample'], ids_rec['prompt_ids'], arm, ids, tok, seed=1)
    planner = Planner(r, pieces)
    out = ids_rec['out_ids']
    spans = ids_rec.get('spans') or []
    triggers = ids.equals | (ids.relations if flags.get('relation_put') else set())
    text, events, parted = '', [], False
    for i, t in enumerate(out):
        if t == ids.think_close:
            break
        text += pieces[t]
        if t not in triggers:
            continue
        r.out = out[:i + 1]
        r.spans = [s for s in spans if s[1] <= i + 1]
        p = planner.on_trigger(text, 'think')
        if p is None or not p.soft:
            continue
        nxt = ''.join(pieces[x] for x in out[i + 1:i + 40])
        want = p.text.lstrip(' ')
        if nxt.lstrip(' ').startswith(want) and not nxt.lstrip(' ')[len(want):len(want) + 1].isdigit():
            seen = 'same number'
        elif NUMBER.match(nxt) and not nxt.lstrip(' ').startswith('$'):
            seen = 'another number'
        else:
            seen = 'word (declined)'
        events.append(dict(kind=p.kind, expr=p.expr, value=p.value, seen=seen, after_differ=parted, at=i,
                           right=value_right(p.expr, p.value), before=text[-80:], next=nxt[:60]))
        parted = parted or seen == 'another number'
    return events


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tokenizer', required=True)
    ap.add_argument('--runs', nargs='+', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    from transformers import AutoTokenizer
    from tools.igc.token_trie import vocab_pieces
    tok = AutoTokenizer.from_pretrained(a.tokenizer)
    eos = sorted({x for x in (tok.eos_token_id, tok.convert_tokens_to_ids('<|endoftext|>'), tok.convert_tokens_to_ids('<|im_end|>'))
                  if isinstance(x, int) and x >= 0})
    ids = tir4b.Ids(tok, eos)
    pieces = vocab_pieces(tok)
    allev = []
    for run in a.runs:
        d = Path(run)
        recs = json.loads((d / 'records.json').read_text(encoding='utf-8'))
        irecs = [json.loads(x) for x in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
        rows = {}
        rp = d.parent / 'rows.jsonl'
        if rp.exists():
            rows = {r['id']: r for r in map(json.loads, rp.read_text(encoding='utf-8').splitlines()) if r}
        for rec, irec in zip(recs, irecs):
            assert (rec['id'], rec['sample']) == (irec['id'], irec['sample'])
            row = rows.get(rec['id']) or dict(id=rec['id'], suite='arith', question='', answer=rec.get('answer', ''))
            for ev in replay(rec, irec, row, tok, ids, pieces, dict(relation_put=True, suppress_wrong=True)):
                ev.update(run=run, id=rec['id'], sample=rec['sample'], finished_right=bool(rec.get('right')))
                allev.append(ev)
    Path(a.out).write_text(json.dumps(allev, indent=1, ensure_ascii=False), encoding='utf-8')
    c = Counter((e['kind'], e['seen']) for e in allev if not e['after_differ'])
    print('soft plans', len(allev), 'before any differ', sum(not e['after_differ'] for e in allev))
    for k, n in sorted(c.items()):
        print(f'  {k[0]:28s} {k[1]:18s} {n}')
    rc = Counter((e['right'], e['finished_right']) for e in allev)
    print('values: right/wrong/unread x finished right/wrong', dict(rc))
    for e in allev:
        if e['right'] is False:
            print('  WRONG VALUE', e['id'], e['sample'], e['kind'], e['expr'][-60:], '->', e['value'])
    for e in allev:
        if e['seen'] == 'another number' and not e['after_differ']:
            print('  DIFFER', e['id'], e['sample'], e['kind'], repr(e['before'][-50:]), '| plan', e['value'], '| model', repr(e['next'][:40]))


if __name__ == '__main__':
    main()
