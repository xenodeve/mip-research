"""merge_parity.py: the planner's plan at every stored trigger, from one source tree, for a before/after comparison of a merge. CPU only.

Every stored answer of results/token-channel (dev1, dev2, miss1; arms a and b; 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; development
rows) is walked through its thinking; at every `=` and `\\approx` trigger the model wrote (not inside software's text) the Planner of
the tree at --root is asked, in order (the echo guard's history kept), with round 10 CH's put flags, exactly as trigger_census.py asks
it. One line of JSON per trigger: run, answer, position, the plan's text, expression and value (or null). The records and the
tokenizer are the same for both trees; only the code under `tools/` comes from --root.

Also writes, per loop-check function, a hash of its source with the D5 count lines (`self.count(...)`) taken out, so a change to what
a loop check decides shows as a different hash.

    python scripts/pc/merge_parity.py --root <tree> --tokenizer-json PATH --out FILE.jsonl
    (then compare two outputs: python scripts/pc/merge_parity.py --compare A.jsonl B.jsonl)
"""
import argparse
import hashlib
import importlib.util
import inspect
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
RUNS = [HERE / 'results' / 'token-channel' / d / a for d in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')]
CH = dict(inline_calc=True, mathbackend=True, inline_plain=True, inline_style='general', no_digit_join=True, guard_progress=True,
          think_only=True, channel=True, approx_put=True, long_value=True)


def _vocab(path):
    """VocabTokenizer from this tree (the old tree has no vocab_json.py); the decode does not depend on the tree under test."""
    spec = importlib.util.spec_from_file_location('vocab_json_here', HERE / 'tools' / 'igc' / 'vocab_json.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.VocabTokenizer(path)


def run(root, tokenizer_json, out_path):
    sys.path.insert(0, str(Path(root).resolve()))
    from tools.igc import tir4b
    from tools.igc import external_score
    from tools.igc.mip_planner import Planner
    assert Path(tir4b.__file__).resolve().is_relative_to(Path(root).resolve()), tir4b.__file__
    tok = _vocab(tokenizer_json)
    eos = [tok.convert_tokens_to_ids('<|endoftext|>'), tok.convert_tokens_to_ids('<|im_end|>')]
    ids = tir4b.Ids(tok, eos)
    pieces = [tok.decode([i]) for i in range(len(tok))]
    rows = {}
    for r in RUNS:
        rp = r.parent / 'rows.jsonl'
        if rp.exists():
            for line in rp.read_text(encoding='utf-8').splitlines():
                if line.strip():
                    x = json.loads(line)
                    rows[x['id']] = x
    c = Counter()
    with open(out_path, 'w', encoding='utf-8') as f:
        for name, fn in (('tir4b.early_cycle', getattr(tir4b, 'early_cycle', None)), ('external_score.repeating', external_score.repeating),
                         ('tir4b.looping', tir4b.looping), ('Rollout.looping_now', tir4b.Rollout.looping_now), ('Rollout.on_loop', tir4b.Rollout.on_loop)):
            if fn is None:
                continue
            src = re.sub(r'\n\s*self\.count\([^\n]*', '', inspect.getsource(fn))
            f.write(json.dumps(dict(source=name, sha=hashlib.sha256(src.encode()).hexdigest()[:16])) + '\n')
        for r in RUNS:
            recs = json.loads((r / 'records.json').read_text(encoding='utf-8'))
            xs = [json.loads(s) for s in (r / 'ids.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
            for k, (rec, x) in enumerate(zip(recs, xs)):
                row = rows.get(rec['id']) or dict(id=rec['id'], suite='arith', question='', answer=rec.get('answer', ''))
                ro = tir4b.Rollout(row, rec['sample'], x['prompt_ids'], tir4b.Arm(**CH), ids, tok, seed=1)
                planner = Planner(ro, pieces)
                out, spans = x['out_ids'], x.get('spans') or []
                inside = set()
                for s, e, _ in spans:
                    inside.update(range(s, e))
                text = ''
                for i, t in enumerate(out):
                    if t == ids.think_close:
                        break
                    text += pieces[t]
                    if i in inside or not (t in ids.equals or t in ids.approx):
                        continue
                    ro.out = out[:i + 1]
                    ro.spans = [s for s in spans if s[1] <= i + 1]
                    try:
                        plan = planner.on_trigger(text, 'think')
                        got = None if plan is None else [plan.text, plan.expr, plan.value]
                    except Exception as e:   # noqa: BLE001 - a crash is a difference to report
                        got = ['CRASH', type(e).__name__, str(e)[:100]]
                    c['triggers'] += 1
                    c['plans'] += got is not None
                    f.write(json.dumps(dict(run=f'{r.parent.name}/{r.name}', id=rec['id'], sample=rec['sample'], at=i, plan=got,
                                            ctx=text[-90:])) + '\n')
    print(root, dict(c))


def compare(a_path, b_path):
    a = [json.loads(s) for s in Path(a_path).read_text(encoding='utf-8').splitlines()]
    b = [json.loads(s) for s in Path(b_path).read_text(encoding='utf-8').splitlines()]
    sa = {x['source']: x['sha'] for x in a if 'source' in x}
    sb = {x['source']: x['sha'] for x in b if 'source' in x}
    for k in sorted(set(sa) | set(sb)):
        print(f'source {k}: {"same" if sa.get(k) == sb.get(k) else "DIFFERENT"} ({sa.get(k)} / {sb.get(k)})')
    ta = [x for x in a if 'at' in x]
    tb = [x for x in b if 'at' in x]
    print(f'triggers {len(ta)} / {len(tb)}; plans {sum(x["plan"] is not None for x in ta)} / {sum(x["plan"] is not None for x in tb)}')
    kinds = Counter()
    for x, y in zip(ta, tb):
        assert (x['run'], x['id'], x['sample'], x['at']) == (y['run'], y['id'], y['sample'], y['at'])
        if x['plan'] == y['plan']:
            continue
        kind = 'refused now' if y['plan'] is None else 'new plan' if x['plan'] is None else 'other value'
        kinds[kind] += 1
        print(f"- {kind}: {x['run']} {x['id']}#{x['sample']} at {x['at']}: before {x['plan']} after {y['plan']} | ...{x['ctx']!r}")
    print('differences: ' + (', '.join(f'{k} {v}' for k, v in kinds.items()) or 'none'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root')
    ap.add_argument('--tokenizer-json')
    ap.add_argument('--out')
    ap.add_argument('--compare', nargs=2)
    a = ap.parse_args()
    if a.compare:
        compare(*a.compare)
    else:
        run(a.root, a.tokenizer_json, a.out)


if __name__ == '__main__':
    main()
