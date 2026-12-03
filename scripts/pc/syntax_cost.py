"""syntax_cost.py: the per-token cost of MIP-Syntax's check (SY4/SY5, tools/igc/syntax_guard.py) against the channel's 50 ms wait
(MIP_CHANNEL_MS), on the 4B's tokenizer, CPU only (2026-12-02). A measurement; nothing reads it to decide.

  python scripts/pc/syntax_cost.py --tok C:/Users/xenod/mip-work/q4b-hf [--out results/modules-1202/syntax-cost.json]

Per step of a block, over every token of the SY4 gate's generated valid texts (JSON values, calls in the template's form; stdlib Python
snippets), each state visited once:
- `soft step` (what --syntax-soft does at an ask): the token consumed, then 20 candidates checked (the stored next token and 19 others
  fixed by a seeded draw), by llguidance's validate_tokens for JSON and calls, by PyPrefix.fits for Python;
- `full mask` (llguidance's compute_bitmask at the logit row's width, 248,320; what a hard v2 would send): JSON and calls only;
- Python by block length (characters), since the check compiles the text up to the last logical line.
Reported: median, p99 and max in ms, n steps; the socket and the shim's side are not in it."""
import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def stats(xs):
    xs = sorted(xs)
    if not xs:
        return dict(n=0)
    return dict(n=len(xs), median_ms=round(statistics.median(xs), 4), p99_ms=round(xs[min(len(xs) - 1, int(len(xs) * 0.99))], 4),
                max_ms=round(xs[-1], 4))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--tok', required=True)
    ap.add_argument('--out', default='')
    args = ap.parse_args(argv)
    from transformers import AutoTokenizer
    from tools.igc import syntax_guard as SG
    from tools.test_syntax_guard import TOOLS, call_texts, json_texts, python_snippets
    tok = AutoTokenizer.from_pretrained(args.tok)
    t0 = time.perf_counter()
    gr = SG.grammars_for(tok)
    build_s = time.perf_counter() - t0
    rng = random.Random(42)
    nv = len(tok)   # once: len() of a HF tokenizer costs ~100 ms a call
    width = gr.tok.vocab_size
    soft, mask, per_kind = [], [], {}
    spec = SG.call_spec(tok, TOOLS)

    def run(kind, ids, make):
        m = make()
        for k, t in enumerate(ids):
            cands = [t] + [rng.randrange(nv) for _ in range(19)]
            a = time.perf_counter()
            for c in cands:
                m.validate_tokens([c])
            m.consume_token(t)
            b = time.perf_counter()
            m.compute_bitmask()
            c_ = time.perf_counter()
            soft.append((b - a) * 1000)
            mask.append((c_ - b) * 1000)
            per_kind.setdefault(kind, []).append((b - a) * 1000)
    for s in json_texts(150, seed=21):
        ids = tok.encode('\n' + s + '\n```', add_special_tokens=False)
        run('json', ids, lambda: gr.json_block(tok.decode(ids[:1])))
    for t in call_texts(spec):
        ids = tok.encode(t, add_special_tokens=False)[1:]
        run('call', ids, lambda: gr.call(spec))
    # the reader's own step on calls (2026-12-03): BlockReader.fits over the same 20 candidates and feed, so the walk beside the matcher
    # (required keys; a typed value at its close, SY4's fix) is in the cost, not only llguidance's validate_tokens
    from tools.igc.token_trie import vocab_pieces
    pieces_all = vocab_pieces(tok)
    reader_soft = []
    for t in call_texts(spec):
        ids = tok.encode(t, add_special_tokens=False)
        r = SG.BlockReader(pieces_all, tok.decode, tok.convert_tokens_to_ids('</think>'), call=spec, grammars=gr)
        r.feed(ids[0])
        for t_ in ids[1:]:
            cands = [t_] + [rng.randrange(nv) for _ in range(19)]
            a = time.perf_counter()
            for c in cands:
                r.fits(c)
            r.feed(t_)
            reader_soft.append((time.perf_counter() - a) * 1000)
            if r.cur is None:
                break
    py_soft, by_len = [], {}
    for s in python_snippets(120):
        ids = tok.encode(s, add_special_tokens=False)
        p, text = SG.PyPrefix(), ''
        for k in range(len(ids)):
            cands = [ids[k]] + [rng.randrange(nv) for _ in range(19)]
            pieces = [tok.decode([c]) for c in cands]
            a = time.perf_counter()
            for piece in pieces:
                p.fits(piece)
            whole = tok.decode(ids[:k + 1])
            p.feed(whole[len(text):])
            ms = (time.perf_counter() - a) * 1000
            text = whole
            py_soft.append(ms)
            bucket = '<500' if len(text) < 500 else '<2000' if len(text) < 2000 else '>=2000'
            by_len.setdefault(bucket, []).append(ms)
    out = dict(tokenizer=args.tok, width=width, llguidance_tokenizer_build_s=round(build_s, 3),
               soft_step_llguidance=stats(soft), soft_step_by_kind={k: stats(v) for k, v in per_kind.items()},
               full_mask_llguidance=stats(mask), soft_step_call_reader=stats(reader_soft), soft_step_python=stats(py_soft),
               soft_step_python_by_block_chars={k: stats(v) for k, v in sorted(by_len.items())}, wait_ms=50,
               machine='this PC, CPU, one thread, Python 3.11; llguidance %s' % __import__('llguidance').__version__
               if hasattr(__import__('llguidance'), '__version__') else 'this PC, CPU, one thread, Python 3.11; llguidance 1.9.1')
    print(json.dumps(out, indent=1))
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
