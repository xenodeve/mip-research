# Greedy parity: PC layer (RTX 5060 Ti, sm_89) vs LANTA A100 (sm_80), 2026-12-15

Rule (AGENTS.md, "The cycle with LANTA"): before a LANTA result is read, the same build's greedy tokens on the A100 are
compared with the PC layer.

- Model: Qwen3.5-4B NVFP4 (AxionML) GGUF `qwen35-4b-nvfp4-axion.gguf` sha256 `fddcfc7a825b0190…`, both places.
- Engine: llama.cpp `mip-channel-2` @ 8fa1099. PC: `build-w4a8-mip` (sm_89, nvcc 13.3, server sha `9034b7b69357887e`), GPU 1.
  LANTA: `build-sm80-pcflags` (sm_80, cuda/13.0, GGML_NATIVE on, job 6808282), job 6808346 on `gpu-limited` (0 SHr).
- Same server flags (`-c 262144 -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2`), 3 prompts x 400
  tokens, temperature 0, top_k 1, seed 1, ignore_eos, n_probs 5 (`greedy_parity.py`).

| prompt | result | PC s / 400 tok | A100 s / 400 tok |
|---|---|---|---|
| What is 17 * 23? | parts at token 261; top1-top2 logprob gap there: PC 0.084, A100 0.0082 | 5.88 | ~3.35 |
| Solve for x: 3x + 5 = 20. | identical 400 tokens | 5.74 | ~3.35 |
| How many prime numbers are less than 30? | identical 400 tokens | 5.76 | ~3.35 |

**Verdict: NOT_IDENTICAL.** 2 of 3 identical; the third parts at a near tie (gap 0.008-0.084 nats), the kind of flip
that floating-point differences between sm_89 and sm_80 kernels give. Under the rule LANTA is **another environment**:
its results carry `4B NVFP4 · llama.cpp · LANTA A100`, are reported apart, never pooled with the PC layer, and a
difference between PC and LANTA results is not read as a mechanism's.

Files: `parity-pc.json`, `parity-a100-6808346.json` (sha256 `2cb55e87c14d1351…`, equal to the copy on LANTA), the script and the PC runner.
