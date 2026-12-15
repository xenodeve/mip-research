"""Greedy token parity probe: same 3 prompts, 400 tokens, temperature 0 / top_k 1, against one llama-server.
Usage: python greedy_parity.py <server_url> <out.json>   (stdlib only, Python 3.6+)
       python greedy_parity.py --compare <a.json> <b.json>
Fails (exit 1) unless every row has exactly 400 tokens, so an ignored return_tokens cannot pass as "identical"."""
import json, sys, time, urllib.request

PROMPTS = [
    "What is 17 * 23?",
    "Solve for x: 3x + 5 = 20.",
    "How many prime numbers are less than 30?",
]
N = 400

def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read().decode())

def run(url, out):
    rows, ok = [], True
    for q in PROMPTS:
        prompt = "<|im_start|>user\n" + q + "<|im_end|>\n<|im_start|>assistant\n<think>\n"
        t = time.time()
        r = post(url + "/completion", {"prompt": prompt, "n_predict": N, "temperature": 0.0, "top_k": 1, "top_p": 1.0,
                                        "min_p": 0.0, "seed": 1, "cache_prompt": False, "return_tokens": True,
                                        "n_probs": 5, "ignore_eos": True})
        toks = r.get("tokens") or []
        probs = [[(c.get("id"), c.get("logprob")) for c in (p.get("top_logprobs") or p.get("probs") or [])]
                 for p in (r.get("completion_probabilities") or [])]
        rows.append({"q": q, "tokens": toks, "n": len(toks), "content": r.get("content"), "stop_type": r.get("stop_type"),
                     "top5": probs, "sec": round(time.time() - t, 2), "timings": r.get("timings")})
        print(q, "->", len(toks), "tokens,", r.get("stop_type"), ",", rows[-1]["sec"], "s", flush=True)
        ok = ok and len(toks) == N
    with open(out, "w") as f:
        json.dump(rows, f)
    print("ALL_400" if ok else "NOT_400: parity cannot be read")
    return 0 if ok else 1

def compare(a, b):
    A, B = json.load(open(a)), json.load(open(b))
    same = True
    for ra, rb in zip(A, B):
        ta, tb = ra["tokens"], rb["tokens"]
        if len(ta) != N or len(tb) != N:
            print(ra["q"], ": not 400 tokens on both sides:", len(ta), len(tb)); same = False; continue
        k = next((i for i in range(N) if ta[i] != tb[i]), None)
        if k is None:
            print(ra["q"], ": identical", N, "tokens"); continue
        same = False
        def gap(rows, i):
            p = rows["top5"][i] if i < len(rows["top5"]) else []
            return round(p[0][1] - p[1][1], 4) if len(p) >= 2 and p[0][1] is not None and p[1][1] is not None else None
        print(ra["q"], ": part at token", k, "of", N, "| top1-top2 logprob gap A", gap(ra, k), "B", gap(rb, k))
    print("IDENTICAL" if same else "NOT_IDENTICAL")
    return 0 if same else 1

if __name__ == "__main__":
    if sys.argv[1] == "--compare":
        sys.exit(compare(sys.argv[2], sys.argv[3]))
    sys.exit(run(sys.argv[1].rstrip("/"), sys.argv[2]))
