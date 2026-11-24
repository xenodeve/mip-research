"""plan_parity.py: the channel planner's and the stream detectors' output on the stored answers, one line each, for a before / after
comparison of a change (run once with the old tools/, once with the new, and compare the files). CPU only.

Every stored answer of results/token-channel (dev1, dev2, miss1; arms a and b; 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer;
development rows), with a Rollout built from that run's own arm.json (only flags the Arm takes; the new flags of 2026-11-25 are off,
since they are not in the stored arms): the Planner at the first request (at_start), at every `=` / `\\approx` token of the thinking the
model wrote, in order (the echo guard carried), each plan's text, kind, after_ban, soft nodes, DAG and alts written, and on_dist with the
plan's own first token as the model's top token (the plan back unchanged, or what came back); and a Stream of the arm's loop detectors
fed the answer (software's spans as context), each finding written.

python scripts/pc/plan_parity.py --root <repo or archive whose tools/ to import> --out FILE [--gguf PATH]
"""
import argparse
import hashlib
import inspect
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
RUNS = [(d, a) for d in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')]


def h(x):
    return hashlib.sha1(json.dumps(x, sort_keys=True).encode('utf-8')).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--results', default=str(HERE.parents[2] / 'results' / 'token-channel'))
    ap.add_argument('--gguf', default='D:/models/qwen36/Qwen3.6-35B-A3B-NVFP4.gguf')
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.root).resolve()))
    sys.path.insert(1, str(HERE.parent))
    from tools.igc import tir4b
    from tools.igc.mip_planner import Planner
    from tools.igc.stream_detect import Stream, loop_detectors
    from tools.igc.token_trie import vocab_pieces
    import gguf_tok
    assert Path(tir4b.__file__).resolve().is_relative_to(Path(a.root).resolve()), tir4b.__file__
    tok, how = gguf_tok.load(gguf=a.gguf)
    ids = tir4b.Ids(tok, [tok.convert_tokens_to_ids('<|endoftext|>')])
    pieces = vocab_pieces(tok)
    takes = set(inspect.signature(tir4b.Arm.__init__).parameters) - {'self'}
    out = [f'# plan parity, tools from {a.root}; tokenizer: {how}']
    n_ask = n_plan = n_find = 0
    for d, arm_name in RUNS:
        run = Path(a.results) / d / arm_name
        armj = json.loads((run / 'arm.json').read_text(encoding='utf-8'))
        arm = tir4b.Arm(**{k: v for k, v in armj.items() if k in takes})
        for line in (run / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            x = json.loads(line)
            prompt = tok.decode(x['prompt_ids'])
            question = prompt.split('<|im_start|>user\n')[-1].split('<|im_end|>')[0]
            row = dict(id=x['id'], suite='arith', question=question, answer='')
            out_ids, spans = x['out_ids'], x.get('spans') or []
            inside = set()
            for s, e, _ in spans:
                inside.update(range(s, e))
            r = tir4b.Rollout(row, x['sample'], x['prompt_ids'], arm, ids, tok, seed=1)
            p = Planner(r, pieces)
            tag = f"{d}/{arm_name} {x['id']}#{x['sample']}"
            st = p.at_start(question)
            out.append(f'{tag} start {st.text if st else None!r} {st.kind if st else ""}')
            for i, t in enumerate(out_ids):
                if t == ids.think_close:
                    break
                if i in inside or t not in (ids.equals | ids.approx):
                    continue
                r.out = out_ids[:i + 1]
                r.spans = [[s, e, k] for s, e, k in spans if e <= i + 1]
                plan = p.on_trigger(r.text(), 'think')
                n_ask += 1
                if plan is None:
                    out.append(f'{tag} {i} -')
                    continue
                n_plan += 1
                dist = p.on_dist(plan, [(plan.dag.allowed(0)[0], 0.9)]) if plan.dag is not None else plan
                same = 'same' if dist is plan else f'changed {h(dist._asdict()) if dist is not None else None}'
                out.append(f'{tag} {i} {plan.text!r} {plan.kind} ban {h(sorted(plan.after_ban))} soft {list(plan.soft)} '
                           f'dag {h(plan.dag.to_json()) if plan.dag else None} alts {list(getattr(plan, "alts", ()))} dist {same}')
            stream = Stream(ids.lines, ids.think_close, loop_detectors(arm), decode=tok.decode)
            for i, t in enumerate(out_ids):
                for f in stream._enter(t, i not in inside):
                    n_find += 1
                    out.append(f'{tag} find {f.detector} {f.at} {f.kind}')
    out.append(f'# asks {n_ask}, plans {n_plan}, stream findings {n_find}')
    Path(a.out).write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(out[-1])


if __name__ == '__main__':
    main()
