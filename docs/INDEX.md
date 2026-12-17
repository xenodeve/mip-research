# MIP research catalog

Everything built and measured in this research, by category, with every solid benchmark in one place. The
[README](../README.md) tells the best config's story; this catalog lists **every** mechanism, including the many that are built and
measured but not part of the best config, and says where each lives and what it takes to use it. What MIP (Model Integrated
Protocol) is, how it differs from MCP, and why every result so far comes from the reference outside the engine:
[README](../README.md#what-mip-is-and-where-it-stands).

The goal (developer, 2026-12-01, translated from the Thai): "MIP = Model Integrated Protocol, as the name says: anyone can intervene in the token stream to
fix a problem software can solve, through MIP's protocol; that is the goal: the finished MIP Hub." Its six modules (MIP-Math,
MIP-Antiloop, MIP-Syntax, MIP-Tools / MCP Adapter, MIP-Search, MIP-Sandbox), each with the problem it fixes and its status:
[master plan, modules table](plans/2026-11-25-math-master-plan.md#mips-modules-as-the-developer-defined-them-2026-12-01).

**The best config is `stack`** (bed 4, chosen on the arm half and confirmed on every final half and on the fresh set fresh-1127;
**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; flags `scripts/colab/smoke_l4.py` `BEST_STACK`; [README](../README.md#best-config)).
On every page "in best config" means in `stack`. The closers' result on bf16 is "loop rows on the A100" (**4B bf16 · vLLM · A100**),
whose closers all run inside `stack`.

Claims in the issues that were later withdrawn, corrected or never confirmed: [ERRATA](ERRATA.md). Check it before quoting an issue.

Every pattern that made the model wrong, read by hand, with its fix and whether the fix was tested: [failure patterns](failures.md).

What every kind of intervention did and why, the problems met with their lessons, and the checklist to run before designing or measuring a mechanism in any module (developer, 2026-12-06): [knowledge](knowledge/README.md). Where MIP stands among other people's published work, with every paper to cite: [references](knowledge/references.md). The outline of paper 1 (the token intervention, with what worked and what did not; MIP-Math and MIP-Antiloop as demonstrations): [paper 1 outline](papers/paper1-outline.md). Its open work, gates and order: [paper 1 plan](plans/2026-12-06-paper1-plan.md).

The open work on the mathematics side, in order, with a link to every sub-plan: [master plan](plans/2026-11-25-math-master-plan.md). The open work on MIP-Search, MIP-Tools / MCP Adapter, MIP-Syntax and the Python mini-sandbox, since 2026-12-02: [modules master plan](plans/2026-12-02-modules-master-plan.md). The developer's Dynamic Knowledge System RFC sits under MIP-Search: [DKS RFC](plans/2026-12-02-dks-rfc.md), its items in the plan's [section DK](plans/2026-12-02-modules-master-plan.md#dk-dynamic-knowledge-system-under-mip-search).

[ภาษาไทย](#ภาษาไทย)

## Categories

| Page | What it covers | Mechanisms | In best config | Engine only | Kept as option | Not measured yet / spec | Paused |
|---|---|---|---|---|---|---|---|
| [Detection](detect.md) | Where a calculation is or is about to be: the `=` stop and reader, the question reader, the engine's token parser and MTP-draft interception, natural-language levels, router, readiness | 20 | 6 | 3 | 3 | 6 | 2 |
| [Inject](inject.md) | How a value or note gets into the model: the General Style put, refusals, digit-join hold, echo guard, arithmetic mode, check-hand, logit override, hints, the engine's result bridge and inline execution, notes | 24 | 9 | 3 | 7 | 3 | 2 |
| [Anti-loop](antiloop.md) | Loop detectors and closers: repeat check, counting guard, line-back, A, B, V7, shape cap, cover cap, the engine's own closes | 22 | 10 | 6 | 2 | 3 | 1 |
| [Compute](compute.md) | What computes the exact value: MathBackend, CUDAMathBackend (its usage: `cuda/mathbackend/README.md`), the inline bridge, the audit, the engine's CUDA executors ABI1-3, Qwenputer, oracles | 13 | 2 | 5 | 4 | 2 | 0 |
| [Sandbox and tools](sandbox.md) | Code run inside the reasoning: the C1 interpreter, forced block and close, hypothesis loop, tool route, real-Python box, workspace, MCP adapter, 4B port | 16 | 0 | 2 | 7 | 7 | 0 |
| [Learned and latent](learned.md) (cut 2026-11-25, a record only) | Heads on the hidden state: observation, input readout, readiness, output mapper, controller, residual read/write, SEAL | 10 | 0 | 0 | 0 | 0 | 10 |
| [Benchmarks and method](benchmarks.md) | Every set and result with its setup (master table), and the runners, gates, readers and pairing rules | 16 | 5 | 3 | 6 | 2 | 0 |

Status words, used on every page: **in best config**; **engine only** (Strata-xeno branch `xeno/mip-sandbox`, not in `main`);
**built, measured, kept as option**; **built, not measured yet**; **spec only**; **built, measured, paused**.
The counts (recounted 2026-12-01 from each page's summary table, one row a mechanism): "In best config" is in `stack`;
"Not measured yet / spec" takes every row built but with no measurement of its own (built and tested, replayed, off, count only,
in development); "Paused" takes every row cut, dropped, deferred or off in every arm.

The whole Learned and latent page is **cut** (developer, 2026-11-25: nothing reads or writes the model's hidden state; reasons on that page). Its 10 mechanisms stay counted in the "Paused" column as a record; none is a current capability.

## Model builds

A result holds only for the build it ran on; every result row names one of these labels, which give the weights, the engine (vLLM,
llama.cpp's llama-server, Strata-xeno, or HF transformers) and the machine. Two builds are never pooled in one
number, and a run that mixes them (one build's text continued by another) says so where its number is.

| Label | Weights and format | Runner, machine | Used for |
|---|---|---|---|
| **4B bf16 · vLLM · A100** | Qwen3.5-4B official weights, bf16 | `tir4b` on vLLM 0.33, Colab A100 80 GB (one round on an L4, labelled where it is) | every A100 round 1-8, the loop rows, the replay gate's stored arms |
| **4B bf16 GGUF · llama.cpp · 5060 Ti** | Qwen3.5-4B converted to GGUF, bf16 (8.67 GB; the file was in a scratch folder and is gone, the launch lines name it) | `tir4b --server`, llama-server, RTX 5060 Ti | DeepMind 160 (pc4-pc9), the PC smoke runs before 2026-11-08 |
| **4B NVFP4 W4A8 · llama.cpp · PC layer** | AxionML/Qwen3.5-4B-NVFP4 (ModelOpt), converted to GGUF (3.5 GB); activations q8_1 (W4A8) on both cards through a build for sm_89 only (llama.cpp `1deefcca3`) | `tir4b --server`, llama-server, RTX 5060 Ti and RTX 4070 SUPER, `-c 262144 -kvu --no-cache-idle-slots`, a slot for every answer in flight, KV q8_0 (round 9 ran `-np 4` without the flag) | the PC layer between the simulation and the A100, from round 9 (2026-11-08) |
| **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** | the same weights and GGUF | the same llama.cpp built with the MIP token channel (`build-w4a8-mip`, `third_party/llama.cpp/mip-channel.patch`; a request without `mip_id` gives the stock tokens), one KV pool sized per run (`CTX`: 524,288 on the 5060 Ti, 196,608 on the 4070 SUPER in round 10) | the token channel's runs and round 10 (2026-11-12 on) |
| **4B Q8_0 GGUF · llama.cpp · 5060 Ti** | Qwen3.5-4B GGUF, Q8_0 | llama-server, RTX 5060 Ti | speed sweeps only (slots, context); no accuracy result |
| **4B Q8_0 · Strata-xeno · 5060 Ti** | Qwen3.5-4B as `qwen35dense` (Q8_0) | Strata engine, RTX 5060 Ti | the engine port's decode speed only; no MIP run |
| **4B bf16 · HF transformers** | Qwen3.5-4B official weights, bf16 | Hugging Face transformers (A100, or this PC) | the probes, SEAL, residual read/write |
| **Flash-Next IQ2_XS · Strata-xeno** | Qwen3.8-Flash-Next, Gyro-M Swift 1.5 IQ2_XS | Strata engine (D2x on this PC, or one Colab A100) | the engine pipeline's results; they predate the current interventions (token channel, steering at the slot, rewinds, bans) and are not a baseline for the cross-model phase (developer, 2026-12-11; modules plan Q10) |

NVFP4 loops more often than bf16, so the PC layer is the harder test of the anti-loop software and the result a user with one
consumer card gets; a PC-layer number is not an A100 number, and the other way round.

## Two pipelines

MIP runs in two places that share the rules but not the code:

| | Reference harness (`tir4b`): the best config `stack` and every 4B result | Strata engine |
|---|---|---|
| Model | Qwen3.5-4B: **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** (the best config `stack`, bed 4), **4B NVFP4 W4A8 · llama.cpp · PC layer** (round 9), **4B bf16 · vLLM · A100** (rounds 1-8, the loop rows), **4B bf16 GGUF · llama.cpp · 5060 Ti** ([builds](#model-builds)) | Qwen3.8-Flash-Next (Gyro-M Swift 1.5 IQ2_XS) |
| Runner | [`tir4b.py`](../tools/igc/tir4b.py) on llama-server built with the MIP token channel (`stack`: RTX 5060 Ti and RTX 4070 SUPER), plain llama-server, or vLLM (Colab A100) | `strata.exe` built from Strata-xeno `xeno/mip-sandbox`, driven by [`external_bench.py`](../tools/igc/external_bench.py) |
| Detect | at each `=`, before the model's next token: through the token channel the engine hands MIP every token (`stack`); on vLLM the request stops there; Python reads the text ([detect](detect.md#the--stop-and-the-expression-reader)) | `parse_inline` on token ids inside the decode loop; the token after `=` is replaced before it enters the KV cache and the MTP draft after it is dropped ([detect](detect.md#engine-interception-before-the-kv-cache-and-the-mtp-draft)) |
| Put | through the channel the value's tokens are steered in the thinking only (`stack`, [token channel](inject.md#token-channel---channel)); on vLLM, General Style text and a new request goes on from it ([inject](inject.md#inline-put-general-style)) | the value's tokens go in as one forced draft window of up to the MTP window size ([inject](inject.md#engine-inline-execution)) |
| Compute | CPU Python: `mathexpr`, `exactexpr`, MathBackend ([compute](compute.md#mathbackend)) | three CUDA executors, integer / power / rational-decimal ([compute](compute.md#abi1-integer-----on-cuda)) |
| Loops | repeat, counting, line-back, A, B, V7, shape cap, cover cap, the answer rewind ([anti-loop](antiloop.md)) | `in_cycle` to period 4,096, counting, line, value-count, third-repeat close, repeat note ([anti-loop](antiloop.md)) |
| Sandbox | port built (`--force-after --execute --box`), not in `stack`; `stack`'s arms record the Sandbox gate only (`--sandbox-gate`, count only) | C1 interpreter, forced block, close after a print, tool route ([sandbox](sandbox.md)) |

The [README numbers](../README.md#results) of `stack` and of the loop rows on the A100 come from the first column only. The second column carries the
[Flash-Next results](#headline-results). Moving `stack` onto Strata's engine means porting the General Style, its refusals, the
channel's readers and the closers A, B, V7, shape cap and cover cap into the decode loop, and setting their thresholds again on engine traces.[^port]

## Headline results

Only solid rows; each links to the page that holds its setup, and the [master table](benchmarks.md#master-results-table) has the rest.

| Set | Model, machine | Mechanism | Result | Page |
|---|---|---|---|---|
| DeepMind arithmetic, 160 rows, thinking off, greedy | 4B bf16 GGUF · llama.cpp · 5060 Ti | arithmetic mode | **157 vs 120** right (exact scorer; 156 vs 118 by the run's rule, ERRATA MR-42); **12,062 vs 261,731** tokens (0.046x)[^dm160] | [inject](inject.md#arithmetic-mode) |
| Loop rows on the A100, 24 x 2, T 0.6, full context | 4B bf16 · vLLM · A100 | the closers A + B + V7 (all part of `stack`) | **37 vs 27** of 48 right; answers with no answer **1 vs 21**[^loop48] | [anti-loop](antiloop.md) |
| Same rows, median tokens of right answers | same | same | MATH L5 **15,260 → 9,090** | [benchmarks](benchmarks.md#master-results-table) |
| Bed 4 final half (8-f, never read before the final stage): FP-c + FP-d, 60 q x 2, T 0.6, full context | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 4070 SUPER) | best config `stack` (chosen on the arm half) vs a fresh control | **117 vs 97** of 120 by the reader (rule 111 vs 91); `stack` alone right 20, control alone 0; also passes on the final halves of `mul_div_longer` (+10 / -1), FP-e (+6 / -0) and FP-a + FP-b (+9 / -1); and on the fresh set fresh-1127 (60 q never seen; half a read once before on faulted rows, see [benchmarks](benchmarks.md)): `stack` 120 vs 109 of 120 by the reader (+11 / -0, p 0.0005; rule 118 vs 108)[^w5] | [benchmarks](benchmarks.md#bed-4-each-mechanism-at-its-point-and-the-best-config-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-11-2930) |
| Round 9 frozen set (frozen9: 8 DeepMind modules x 10 + MATH-500 L5 x 40) x 2 seeds, T 0.6, full context | **4B NVFP4 W4A8 · llama.cpp · PC layer** | General Style + the closers (round 9's arm), against control | **215 vs 161** of 240 paired answers by the rule (API reader **216 vs 161**); General alone right 59, control alone 5, sign test p = 9e-13; 3 of General's boxed a rounded decimal of a gold with no finite decimal, scored wrong with a note (`-1.9886`, `-1.9887` for `-73388/36903`; `0.00456226` for `5647/1237763`; MR-51); tokens 3.45 M vs 3.42 M[^r9] | [benchmarks](benchmarks.md#4b-nvfp4-w4a8--llamacpp--pc-layer-rtx-5060-ti--rtx-4070-super) |
| Rerun of the 52 rows any arm got wrong, 104 answers | 4B bf16 · vLLM · A100 | Qwen profile + `--no-digit-join` + `--guard-progress` | **67 → 79** right (control 73 → 71)[^unpaired] | [inject](inject.md#model-profiles) |
| 5-digit multiplication, 40, ABBA | Flash-Next IQ2_XS · Strata-xeno · this PC (D2x) | `--igc-result-bridge --igc-inline-exec` | tokens **137, 142 vs 491, 522**; seconds **2.80, 2.82 vs 6.25, 6.61**; right 39, 39 vs 40, 39 | [inject](inject.md#engine-inline-execution) |
| GSM-Hard, first 200 | same | same | 177 vs 178 right; **571 vs 731** tokens; decode **1,942 vs 2,363 s** | [benchmarks](benchmarks.md#master-results-table) |
| Long-number word problems, 48 | same | same | 48 / 48 both; **249 vs 457** tokens; 4.21 vs 6.58 s | [detect](detect.md#engine-parser-parse_inline) |
| BIG-bench 3- and 5-digit + − ×, 240 | same | same | 240 / 240 both; 5-digit × **146 vs 485** tokens[^bigbench] | [compute](compute.md#engine-inline-execution---igc-inline-exec) |
| Two-digit + − × (EleutherAI), 120 | same | token-result bridge | 120 / 120 both; **14.0 / 13.1 / 16.4 vs 35.4 / 32.9 / 54.8** tokens | [inject](inject.md#engine-token-result-bridge) |
| 49 questions (29 GSM8K + 20 MATH) x 2 rounds | same | forced block at 512 + close after a print | **77 vs 73** of 98 right; **125,608 vs 247,162** tokens (0.508x)[^q49] | [sandbox](sandbox.md#forced-block--close-after-a-print) |
| MATH long 22 / GPQA 13 / SuperGPQA calc 29, T 0.6 | Flash-Next IQ2_XS · Strata-xeno · A100 | tool route + MIP | right 21/21, 11/12, 10/11; tokens **0.81x / 0.73x / 0.71x**[^tool] | [sandbox](sandbox.md#tool-route-the-models-own-run_python) |
| LiveCodeBench hard 20, paired, greedy | same | MIP values + loop checks | **18 vs 17** right at **0.40x** tokens[^lcb] | [benchmarks](benchmarks.md#master-results-table) |
| H3 frozen fresh set, 1,526 traces of 4 other models | offline replay | General Style put | `=` caught **94.4 %**; **0 false of 41,176** puts; next value = put 31,621 / 32,812 | [inject](inject.md#inline-put-general-style) |
| A100 arms of rounds 1-8 (General Style + closers) | 4B bf16 · vLLM · A100 | audit of every put | **0 wrong of 39,046** checked puts | [compute](compute.md#audit-of-every-value-put) |
| MathBackend against SymPy / mpmath / NetworkX | none | 387 operations | **31,064 cases, 0 disagreements** | [compute](compute.md#mathbackend) |
| CUDA executors ABI2 / ABI3 corpora | none | engine executors | **1,271 / 1,271** and **1,403 / 1,403** byte-exact, sanitizers clean | [compute](compute.md#abi2-floor-division-mod-gcd-power-on-cuda) |
| 46 traces, 3,176 computation starts, 2 tokens ahead | traces 4B bf16 · vLLM · A100; read by 4B bf16 · HF transformers / Qwen3.6-35B-A3B | MoE router | **83 %** router, text alone 53 % | [detect](detect.md#predictive-probes-and-the-moe-router) |
| Replay of stored A100 traces | 4B bf16 · vLLM · A100 | V7 / cover cap gates | **0 of 915** / **0 of 1,078** right answers touched | [anti-loop](antiloop.md) |
| HumanEval held-out half | C1 interpreter vs CPython 3.11.9 | sandbox | **78 of 82** match, **0 mismatch** | [sandbox](sandbox.md#c1-bounded-python-interpreter) |

### Modules (2026-12-02/05)

MIP-Tools, the Python mini-sandbox, MIP-Search and MIP-Syntax on **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, arm-half rows except where a row says otherwise (Tools TL-gap on its final half and on a fresh set; PY4 (c) on the final half, 40 py2gen questions; SE3 (a) on the final half's and a fresh set's own-article tier; the PY4e final half's fork stage, where a stop condition fired: an answer close ended on a value proved false in a form the ban's spellings lack, 2 answers, so not a pass), T 0.6, 2
seeds, full context; the full tables and every record: [benchmarks](benchmarks.md#modules-on-the-pc-layer-tools-the-python-mini-sandbox-search-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-12-0205).

| Set | Card | Arm | Result | Page |
|---|---|---|---|---|
| PY2 bed: 160 program-output questions (40 CRUXEval-O, 120 generated), each one fixed computation | RTX 4070 SUPER | PY4 (c) `--code-answer`: the box runs the question's program, the answer written by software; PY4 (a) `--code-check`'s close, fork test | **320 vs 226** of 320 right (rule; reader 320 vs 223); 59 q gained, 0 lost; **PY4 (c) confirmed on the final half (py2gen, 40 q never read, 2026-12-04): 80 / 80 against control's 54 / 80, rule and reader, pairs 26 vs 0, p 1.5e-8**; **320 vs 2,672,047** tokens (totals; the bed measures software answering). (a)'s close at its point: 10 of 28 stuck answers (7 q) turned right against none, 0 of 390 right answers turned wrong; **(a) live, chunk 01, fixed tree (development rows, not the measurement): 63 / 63 against control 53 / 53 of 80, pairs 14 vs 4 p 0.0154, 47 closes all on the box value, 4 of 9 step backs reverted, tokens -82,765**; **(a) live, chunks 02-04 (the measurement): 178 / 178 against 173 / 173 of 240, pairs 14 vs 9, p 0.2024, not passed; 160 closes all right (control right on 149), 23 of 29 step backs ended wrong with the box value steered; tokens -409,975**[^py4d] | [sandbox](sandbox.md#python-mini-sandbox-on-the-4b-the-programs-output-py1-py4-2026-12-0203) |
| PY4f: 242 generated program-output questions of `fresh-1211` (final half; 102 room forks in 64 q, 12 right forks in 10 q) | LANTA A100 (free `gpu-limited`) | `py4fal` (`--code-ban-read`, ruling 15) against `py4fal-ref`, fork stage, read once by A10 | **4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut): confirmed on fresh-1211's final half (A10 `outcomes.pass`): room, `length` runaways counted wrong: rule 31 vs 4 (16 q vs 0), reader 27 vs 4 (15 q vs 0), corrected 24 vs 4, pass_bound pass, no stop; right bank 24 vs 24, no right answer lost; classes of the 33 plain-rule right answers: guided by software 28, model's own 5; continuation tokens 710,496 vs 77,593 (two runaway answers 495,487)** | [benchmarks](benchmarks.md#modules-on-the-pc-layer-tools-the-python-mini-sandbox-search-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-12-0205), [record](../results/lanta/fresh1211-final-2026-12-17/README.md) |
| PY4f: 228 generated program-output questions of `fresh-1211` (arm half; 69 room forks in 49 q, 20 right forks in 19 q) | LANTA A100 (free `gpu-limited`) | `py4fal` (`--code-ban-read`, ruling 15) against `py4fal-ref` (the ban computed and withheld), fork stage | **4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut): room, `length` runaways counted wrong: rule 26 vs 1 (16 q vs 1), reader 22 vs 1 (14 q vs 1), corrected 21 vs 1, passed, no stop; right bank 40 vs 39, no right answer lost; the 26 right answers guided by software; continuation tokens 628,388 vs 19,951 (two runaway answers 497,006)**[^py4fta] | [benchmarks](benchmarks.md#modules-on-the-pc-layer-tools-the-python-mini-sandbox-search-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-12-0205), [record](../results/lanta/fresh1211-fork-2026-12-16/README.md) |
| Tools B1: 120 generated questions (lookup, multi-step, calculation, no tool needed) | RTX 5060 Ti | control with the row's tools (TL3) | **232 of 240** right (rule = reader); on C + N against no tools: tools alone right 11 (10 q), no tools alone 1, p 0.0032; median tokens 456 vs 3,785 (C), 390 vs 660 (N) | [sandbox](sandbox.md#mip-tools-on-the-4b-controls-first-pass-with-tools-tl3-2026-12-02) |
| Tools B1: the tool-livelock read + MIP-Antiloop (TL-gap) | RTX 5060 Ti | `--answer-close` after a livelock cut, against a fresh control | **On the misses (9 q with a stuck answer, 8 seeds, 72 answers per arm): 57 / 57 vs 45 / 47 right (rule / reader), samples 2-7 pairs rule 12 vs 0 (p 0.00024), reader 10 vs 0 (p 0.001), 5 q; stuck 0 vs 25; tokens -11 %; 6 gains carry the act, 0 losses: passed.** Replication · LANTA A100 (same rows, seeds, flags; 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100): samples 2-7 rule 8 vs 2 (p 0.055), reader 7 vs 2, same direction ([record](../results/lanta/replication-2026-12-16/README.md#result-a4-tools-tl-gap-misses-2026-12-16)). **Confirmed on the final half's misses (18 q where control left a stuck answer, 8 seeds, 144 answers per arm, frozen 859c79c): samples 2-7 pairs rule 20 vs 2 (p 6.1e-5), reader 20 vs 1 (p 1.0e-5), 9 q; right 102 / 104 vs 78 / 79; stuck 0 vs 55; tokens +25 %; touched 4-5 gains vs 1 loss: passed.** **Trade-off on right answers (40 final-half q control got right on both seeds, arm x 2 seeds, 80 answers): 80 / 80 right by rule and reader, 0 right -> wrong, stop 80, 43,664 tokens; 3 acts, all on right answers: passed on the sample (first attempt: 159 of 160 answers right-and-finished across the two attempts; 1 answer never finished, ~30 min then a CUDA out-of-memory while C: was full, id and cause open). 8-seed stage, same 40 q, both arms fresh x 8 seeds (computed from records and verdicts): arm rule 320 / 320, reader 320 / 320, stop 320, 139,014 tokens vs control 316 / 320 (reader 317), stop 317, stuck 3, 148,801; samples 2-7 pairs rule 3 vs 0 (p 0.125); right -> wrong 0 in 400 arm answers: the trade-off holds.** **Confirmed on a fresh set (B1F, 240 new q, frozen 859c79c, every stage passed):** whole bed 240 q x 2 seeds 474 / 480 vs 464 / 480 (rule and reader), pairs 12 vs 2 (p 0.0065), stuck 0 vs 14, both losses untouched; replication · LANTA A100 (same rows, seeds, flags and client tree 859c79c; 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100): 480 pairs, rule 14 vs 1 (p 0.00049), reader 13 vs 1 (p 0.00092), **replicated**, right 473 vs 460 ([record](../results/lanta/replication-2026-12-16/README.md#result-a29-tools-fresh-whole-bed-2026-12-16)); its misses (12 q x 8 seeds) samples 2-7 pairs rule 12 vs 0 (p 0.00024), reader 10 vs 0 (p 0.00098), stuck 0 vs 22, touched 2 gains vs 0 losses; trade-off on 40 right-twice q x 8 seeds: arm 320 / 320 vs control 315 / 316, 0 right -> wrong, 7 touched answers all right; replication · LANTA A100 of that trade-off (same 40 rows, seeds, flags and client tree 859c79c; 4B NVFP4 W4A8 · llama.cpp · LANTA A100, job 6811975): arm 320 vs control 314 right, 0 right -> wrong, samples 2-7 pairs 5 vs 0 (p 0.031), **replicated** ([record](../results/lanta/replication-2026-12-16/README.md#result-a9-tools-fresh-trade-off-on-right-rows-2026-12-16)). Whole bed, 120 q x 2 seeds: 236 vs 231 rule, 236 vs 232 corrected, pairs 5 vs 1 corrected (p 0.109), stuck 0 vs 8: not passed (the room is the 9 q) | [benchmarks](benchmarks.md#modules-on-the-pc-layer-tools-the-python-mini-sandbox-search-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-12-0205) |
| Search: 300 PopQA + SimpleQA questions | RTX 5060 Ti | control's first pass F; SE2 `antiloop` (the anti-loop alone, chunks 00-09); SE1 (offline); DK1 (software only) | **SE2, chunks 00-07: 69 / 69 / 64 of 480** right (rule / reader / corrected) against F's 33 / 36 / 33, **stuck 0** against 412, tokens 2,086,952 against 2,095,164; on 00-03 against control's two draws 37 / 39 / 34 vs 19 / 21 / 19 and 22 / 24 / 22; chunks 08-09 apart 15 / 12 / 11 of 120 vs 9 / 9 / 8 (totals, not token-paired; every answer the model's own); F 00-07: 412 of 480 answers stuck, PopQA 36 right by the reader (24 q), SimpleQA 0; SE1 marks 75-96 of 107 stuck check answers at the guessed name; DK1 ceiling at the live arm's k 1 / 5: PopQA 24 / 52 of 200 (an upper bound); **SE3 (a), the steered fact at SE1's step back, fork test on SE2's arm (oracle retrieval, tune-side forks): own-article tier 28 / 28 / 24 of 110 against none's 6 / 6 / 6, pairs rule 23 vs 1 (13 q) p 1.5e-06, reader 22 vs 0 (14 q) p 2.4e-07, no wrong atom steered; live paired run on the oracle fact source: own article 17 vs 7 of 84 by rule, pairs 10 vs 0 p 0.001 (reader 12 vs 1 p 0.0017), tokens -164,170; other article 9 vs 7, p 0.31, not passed; held-out check side, own tier, oracle facts (both arms fresh, RTX 4070 SUPER): 17 vs 1 of 74 by rule, pairs 17 vs 1 p 7.2e-05 (reader 14 vs 2 p 0.0021), no wrong atom; replication · LANTA A100 (same rows, seeds, flags and client tree 859c79c; 4B NVFP4 W4A8 · llama.cpp · LANTA A100, job 6811991): pairs rule 11 vs 1 (p 0.0032), reader 10 vs 0 (p 0.00098), **replicated**, 49 of 74 arm answers steered with 0 wrong atoms, 3 steers not applied (no plan in time, PB-50; [record](../results/lanta/replication-2026-12-16/README.md#result-a10-search-se3-check-side-own-article-tier-2026-12-16)); confirmed on the final half (83 q, both arms fresh): 27 vs 9 of 166 by rule, pairs 19 vs 1 p 2.0e-05 (reader 21 vs 3 p 1.4e-04), no wrong atom, no stop; and confirmed on a fresh set nobody had read (100 q: PopQA 97, SimpleQA 3; both arms fresh, RTX 4070 SUPER): 28 vs 9 of 200 by rule, pairs 24 vs 5 (19 vs 5 q) p 2.7e-04 (reader 32 vs 10, pairs 26 vs 4, 21 vs 4 q, p 3.0e-05), 123 of 123 steered atoms holding a gold alias, no stop**; **SE3d, the live retriever's article selection (offline, dev 76 q, gate 0 wrong): `dk1` wrong 62 of 76, `dk1-select` gold 4, wrong 5, declined 67 after 3 revisions: not met, held-out not replayed; Search stays on the oracle fact source**[^se3other][^se5] | [benchmarks](benchmarks.md#modules-on-the-pc-layer-tools-the-python-mini-sandbox-search-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-12-0205), [detect](detect.md#mip-search-the-moment-of-a-guessed-name-se1-read-offline-2026-12-02) |
| Syntax (closed for now, parked, developer 2026-12-06: modern models, trained heavily on tool calls, leave very little or almost no room to intervene here, the developer's reading and not a measured claim on other models): BFCL bed (SY6 / TL8), built; control first pass run 2026-12-03/04, no room; SY7 first pass run 2026-12-05, no room on 12 sets | none (software only) | the gold calls of the arm half in the 4B's call format, read by `--syntax-count`'s reader | arm half 382 rows (380 usable), final half 418, first pass 291 q (100 / 98 / 93), probe 30; every arm row's gold reads 0 broken, 0 unclosed over 527 calls, 380 of 380 right by the suite's rule; as the template renders it, 0 S2 and 46 template literals (33 q), counted apart. **Control first pass (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti):** 291 q = 582 answers, all stop, 873 calls in 290 q; S1 / S2 / S4 / S5 none, S3 in at most 2 q (parallel), 100 template literals (33 q) apart; under the 5 q the reach rule asks = no room for Syntax on BFCL. **Follow-up 2026-12-04:** the 4 marks on valid calls (parallel_142) were llguidance's fixed key order, fixed; ruling 14's replay over 873 calls: 0 marks on calls that parse and fit, 4 on the S3 calls (1 q); the model's own call errors 26 answers in 19 q (wrong argument value 12 q); PY3's python blocks (S4 in 123 q, every mark confirmed by parse/compile, notes no arm runs) are not reach ([`sy6-bfcl-fp-followup.json`](../results/modules-1202/sy6-bfcl-fp-followup.json)); **SY7 control first pass (2026-12-05; BFCL parallel_multiple + four live sets and JSONSchemaBench's 7 subsets = 12 sets; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti):** 332 q x 2 seeds = 664 answers (tool calls 203 q, JSON 129 q), 1,692,752 tokens; reach under the 5 q the rule asks on every set (largest 3 q) = **no room for Syntax on any of the 12 sets**; every call was written after `</think>`, so thinking-only arms reach 0 q, and the one candidate, ruling 14's ban after `</think>`, reaches 4 q by the rule (3 marked by `--syntax-count`); 40 stuck JSON answers (30 q) are the anti-loop's point ([`sy7-fp.json`](../results/modules-1205/sy7-fp.json)) | [benchmarks](benchmarks.md#modules-on-the-pc-layer-tools-the-python-mini-sandbox-search-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-12-0205) |

## Built, measured, not in the best config

The mechanisms most worth carrying over, with what each needs. Every one has its section on its page.

| Mechanism | Page | Measured | What it takes |
|---|---|---|---|
| Engine detect + MTP draft drop + one-window put | [detect](detect.md#engine-interception-before-the-kv-cache-and-the-mtp-draft), [inject](inject.md#engine-inline-execution) | Flash-Next rows above | merge `xeno/mip-sandbox` into Strata-xeno `main`; CUDA build with the IGC option |
| Engine CUDA executors ABI1-3 | [compute](compute.md#abi1-integer-----on-cuda) | byte-exact corpora, 0.066-0.093 ms per ABI1 call | same build; only `+ − ×`, power, rationals and decimals are reached from text |
| Arithmetic mode | [inject](inject.md#arithmetic-mode) | 157 vs 120 | a calculation question with thinking off; `--whole-hint --whole-plain --question-value --hand-off` |
| Question reader | [detect](detect.md#question-reader-catch-point-1) | 160 / 160 read | part of arithmetic mode (`--question-value`) |
| Qwen model profile | [inject](inject.md#model-profiles) | 67 → 79 on the rerun rows | `--inline-style qwen`; a profile per family on top of the General Style |
| Forced block + close after a print | [sandbox](sandbox.md#forced-block--close-after-a-print) | 0.508x tokens on 49 questions | engine `--igc-sandbox --igc-sandbox-after 512 --igc-sandbox-close`; off for coding |
| Tool route (`run_python`) | [sandbox](sandbox.md#tool-route-the-models-own-run_python) | 0.71-0.81x tokens at equal right answers | engine or `external_bench --tool-loop` |
| MoE router (hidden-state probes dropped 2026-11-25) | [detect](detect.md#predictive-probes-and-the-moe-router) | 83 % seen 2 tokens ahead | needs an engine that exposes the router (Qwen3.6-35B-A3B); signals may only arm, the exact parse acts |
| Token channel (llama.cpp shim + MIP service); since bed 4 the path `stack` runs on, so in the best config (this row keeps its own measurement against text puts) | [inject](inject.md#token-channel---channel) | gates 1-3 pass; development rows 19 / 20 through the channel against 20 / 20 text puts (rule and API reader; the one differing pair is path noise), 2,911 steered values all right; on 16 missed rows 5,699 steered values, 2 wrong (read 2026-11-25, ERRATA MR-39), no gain beyond noise (footnote); round 10 short run: 5,789 steered values, none wrong ([round 10](plans/2026-11-13-round10.md))[^r10short] | the patched llama.cpp (`third_party/llama.cpp/mip-channel.patch`), `MIP_CHANNEL`, tir4b `--channel --think-only`; phases 2-4 built 2026-11-23 ([design](plans/2026-11-12-mip-token-channel-design.md#phases-2-4-2026-11-23-built-replayed-smoke-tested)) |
| Soft plans beyond `=` (`--relation-put`, `--suppress-wrong`) | [inject](inject.md#token-channel---channel) | neither is in the best config, which stays `stack`[^w5] ([benchmarks](benchmarks.md#bed-4-each-mechanism-at-its-point-and-the-best-config-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-11-2930)); replay: 845 soft plans over 144 development answers, every value right[^p24] | `--channel`; a number written after `\equiv`, a value word or an echoed `=` is software's value, a word stays free |
| `--loop-block` (the Sandbox on the channel) | [design](plans/2026-11-12-mip-token-channel-design.md#phases-2-4-2026-11-23-built-replayed-smoke-tested) | live: the fence steered 17 times, the model's code ran 14 times; no difference it made (as above)[^p24] | `--channel --execute`; runs model code: the VM only, the developer decides its use |
| Engine closes (`in_cycle` 4,096, third-repeat close, repeat note) | [anti-loop](antiloop.md) | threshold scans of 7,000-12,000 stored runs | part of the engine build; not timed with the closers of `stack` |


[^w5]: หมายเหตุ: on the bed 4 arm half (W5: 168 unseen `div_big` q x 2 = 336 pairs, T 0.6, full context; 4B NVFP4 W4A8 · llama.cpp+MIP ·
    PC layer, RTX 5060 Ti), `st-closing-line` and `st-relation-put` each led a paired `stack` (reader +14 / -3, p 0.006, and +14 / -5,
    p 0.032; rule +13 / -2 and +13 / -5; tokens x1.05 and x1.04, the same within noise). The two together, as one candidate
    (`stack` + `--closing-line` + `--relation-put`), were read once on 84 new final-half `div_big` q x 2 and were not confirmed (rule
    +6 / -6, reader +5 / -5), and were not stopped on fresh-1201 (100 / 100 both); neither flag is in the best config, which stays
    `stack` (record `results/bed4/confirm-1201/confirm-read.json`). Measured beside them, not shown: `st-suppress-wrong` (reader
    +12 / -6) with 22 % more tokens.
[^p24]: หมายเหตุ: 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4, 5 development rows x 2 seeds, 2026-11-23: right A (round 10's CH) 8, A +
    `--relation-put --suppress-wrong` 9, A + `--execute --loop-block` 7 of 10 (6 if a hedge of two boxes that both hold the gold is no answer: the exact scorer, ERRATA MR-43); every pair where one arm alone is right parts before the
    tested flag's first act (4 answers in flight per server break the seeded repeat), so these are path noise, not a result. A paired test
    on llama.cpp runs one answer per server ([design](plans/2026-11-12-mip-token-channel-design.md#phases-2-4-2026-11-23-built-replayed-smoke-tested)).
[^r10short]: หมายเหตุ: round 10's short run is 19 development rows picked for reach (round 9's misses a mechanism reaches), so its scores are no
    measurement: API reader round 9's General 27 / 38, the fixes put as text 35, through the channel 36 (by the rule 25 / 34 / 34, a
    rounded decimal scored wrong with a note, MR-51); the difference is on questions that
    are one fixed computation, none beyond noise on the 18 pairs the question line does not reach (where A was right on 15).

## Notes

[^py4fta]: หมายเหตุ: the `py4fta` pair of the same stage (`py4fal` + `--turn-anchor`, read apart under A9; 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); jobs 6814765, 6814783, 6814784, 6814785; [record](../results/lanta/fresh1211-fork-2026-12-16/README.md)): `--turn-anchor` not adopted (its stops fired): A6's anchor stop fires with an anchor act on 3 answers in 3 q, and `py4fta`'s own close-on-false stop fires once (`py4fgen-178#0`, an anchored close). `py4fta` against `py4fta-ref`, room, 138 pairs, 49 q: rule 25 vs 1, reader 20 vs 1; right bank 40 vs 39. The primary `py4fal` result above stands.
[^py4d]: หมายเหตุ: PY4d, the reply-side send-back (`--code-return`), failed its fork test at the end of turn (2026-12-04; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER; 19 stored wrong replies in 17 q x 2 seeds): 1 / 38 right against 0 / 38 without it, p 0.5; 6 answers ended stuck; off ([`py4d-fork.json`](../results/modules-1201/py4d-fork.json)).
[^se3other]: หมายเหตุ: SE3 (a)'s other-article tier (28 forks in 20 q x 2, RTX 4070 SUPER), measured apart, did not pass: rule 9 vs 4 pairs, p 0.133; reader 9 vs 2, p 0.0327 ([`se3-fork-se2.json`](../results/modules-1201/se3-fork-se2.json)). ชั้นบทความอื่นของ SE3 (a) วัดแยก ไม่ผ่าน: rule 9 ต่อ 4 คู่ p 0.133; reader 9 ต่อ 2 p 0.0327
[^se5]: หมายเหตุ: SE5, the form of the steered fact (2026-12-18; a development look on SE3's read tune-side own-article fork bank, oracle facts; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`; [`se5-read-se5.json`](../results/modules-1205/se5-read-se5.json), [`se5-read-se5-checks.json`](../results/modules-1205/se5-read-se5-checks.json)): no form passes against `fact_line` rerun in the same round; the right -> wrong-by-steer stop was first read from the reader's word-level lead and withdrawn on a value-level recheck (no stop shown; [ERRATA](ERRATA.md) MR-80); `passage` 104 pairs / 36 q: rule 16 vs 17, p 0.636, reader 16 vs 11, p 0.221; `subject_relation` 76 pairs / 26 q: rule 8 vs 5, p 0.291, reader 9 vs 3, p 0.073; no wrong atom. The fact line stays the form. SE5 รูปของข้อเท็จจริงที่ steer (development look): ไม่มีรูปไหนผ่านเมื่อเทียบ `fact_line` ที่รันใหม่ในรอบเดียวกัน; การหยุดแบบถูกกลายเป็นผิดเพราะ steer อ่านครั้งแรกจากตัวนำระดับคำของตัวอ่าน และถูกถอนเมื่อตรวจซ้ำระดับค่า (ไม่พบการหยุด; ERRATA MR-80); `passage` 104 คู่ / 36 ข้อ: rule 16 ต่อ 17 p 0.636, reader 16 ต่อ 11 p 0.221; `subject_relation` 76 คู่ / 26 ข้อ: rule 8 ต่อ 5 p 0.291, reader 9 ต่อ 3 p 0.073; ไม่มี atom ผิด บรรทัดข้อเท็จจริงยังเป็นรูปที่ใช้
[^port]: หมายเหตุ: the closers' thresholds were set from vLLM traces of Qwen3.5-4B; no engine run with them exists yet. vLLM runs do
    not repeat token for token across runs (mip-research#21); the A100 Strata engine repeated 49/49 greedy (Strata-xeno#283),
    and whether it repeats a sampled run with the same seed is not measured yet.
[^dm160]: หมายเหตุ: thinking off, 4,096-token cap; the hand-off rules were set while reading these 160 rows, so 156 is a development
    result. Records: [`results/arithmetic-mode`](../results/arithmetic-mode/).
[^r9]: หมายเหตุ: 4B NVFP4 W4A8 only, not an A100 number. Each card ran both arms on its own half of the rows (half A on the 5060 Ti, half B on the 4070 SUPER); 4 of half A's MATH-500 rows (8 pairs, a3) moved to the 4070 and finished there: General 8 of 8, control 4 of 8 (4 `stuck`). Scored by the rule as fixed 2026-11-10/11 (`96cf412`: a `? No` box, a hedge, `0.2` for `1/5`, an inequality for an interval; `2fcfbb9`: a set in set braces); the first count, 204 vs 157 of 232, was the older rule. Control alone right: 5 under the current rule (7 under the rule before `96cf412` and `2fcfbb9`, which made `stdmath-2aff3e30#0` and `dm_div_big-9977#0` right on both sides; [benchmarks](benchmarks.md) footnote `r9b`); among the 5, `stdmath-fbf10ed4#1` is the answer close boxing an unfinished step (58, a cross-product component); see [ERRATA](ERRATA.md).
[^loop48]: หมายเหตุ: the plain arm (27 / 48 by today's rule; 24 by the rule stored at its run, ERRATA MR-69) is round 1's control, a different run from the closer arms; the inline-only arm of the
    same round had 25 / 48 and 23 with no answer. Two answers were lost to V7 closing too early ([anti-loop](antiloop.md)).
[^unpaired]: หมายเหตุ: a rerun of rows chosen because some arm got them wrong; not paired token for token across runs (mip-research#21).
[^bigbench]: หมายเหตุ: measured on a build before the parser fix that refuses a number written against a letter; the same comment
    records 2 wrong delivered values ([compute](compute.md#engine-inline-execution---igc-inline-exec)).
[^q49]: หมายเหตุ: +4 right is p 0.29, so the result is "no loss" at half the tokens; one plain run was stopped by the bench on a 2-token
    cycle before the engine's own close could act, so the plain arm's tokens are slightly low and one of its answers is unknown
    (mip-research#6); the close stays off by default because it cut
    coding short ([sandbox](sandbox.md#forced-block--close-after-a-print)).
[^tool]: หมายเหตุ: the saving comes mostly from the tool's prompt line; no call was made inside the thinking on these sets
    ([sandbox](sandbox.md#tool-route-the-models-own-run_python)).
[^lcb]: หมายเหตุ: greedy, one paired run; every sandbox close lost on the same 20 rows (14, 15, 13 right) ([benchmarks](benchmarks.md#master-results-table)).

## ภาษาไทย

งานที่ยังเปิดอยู่ฝั่งคณิตศาสตร์ เรียงตามลำดับ พร้อมลิงก์ไปทุกแผนย่อย: [แผนแม่บท](plans/2026-11-25-math-master-plan.md#แผนแม่บท-mip-math-ภาษาไทย) งานที่ยังเปิดอยู่ของ MIP-Search, MIP-Tools / MCP Adapter, MIP-Syntax และ Python mini-sandbox ตั้งแต่ 2026-12-02: [แผนแม่บท module](plans/2026-12-02-modules-master-plan.md) RFC ของ Dynamic Knowledge System ของผู้พัฒนาอยู่ใต้ MIP-Search: [RFC ของ DKS](plans/2026-12-02-dks-rfc.md) รายการของมันอยู่ใน[หัวข้อ DK](plans/2026-12-02-modules-master-plan.md#dk-th)

แคตตาล็อกนี้รวมทุกอย่างที่สร้างและวัดผลในงานวิจัยนี้ แยกตามหมวด และรวม benchmark ที่ยืนยันได้ไว้ในที่เดียว
[README](../README.md) เล่าเรื่องของ best config ส่วนแคตตาล็อกนี้ลิสต์**ทุก**กลไก รวมถึงตัวที่สร้างและวัดแล้วแต่ไม่ได้อยู่ใน best config
พร้อมบอกว่าแต่ละตัวอยู่ที่ไหนและต้องทำอะไรถึงจะใช้ได้ หน้าหมวดย่อยเขียนเป็นภาษาอังกฤษ MIP (Model Integrated Protocol) คืออะไร
ต่างจาก MCP ตรงไหน และทำไมผลทุกรอบตอนนี้มาจากตัวต้นแบบที่อยู่นอก engine อ่านได้ที่ [README](../README.md#mip-คืออะไร-และตอนนี้อยู่ตรงไหน)

เป้าหมาย (ผู้พัฒนา, 2026-12-01): "MIP = Model Integrated Protocol ตามชื่อเลย ใครก็สามารถทำการแทรกแซง token stream เพื่อแก้ปัญหาที่ software ทำได้ด้วย Protocol ของ MIP นั่นคือเป้าหมาย MIP Hub ที่เสร็จแล้ว" module ทั้งหกตัว (MIP-Math, MIP-Antiloop, MIP-Syntax,
MIP-Tools / MCP Adapter, MIP-Search, MIP-Sandbox) พร้อมปัญหาที่แต่ละตัวแก้และสถานะ อยู่ใน
[ตาราง module ของแผนแม่บท](plans/2026-11-25-math-master-plan.md#mips-modules-as-the-developer-defined-them-2026-12-01)

**best config คือ `stack`** (bed 4 เลือกจากครึ่ง arm แล้วยืนยันบนทุกครึ่ง final และบนชุดใหม่ fresh-1127;
**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; flag อยู่ใน `scripts/colab/smoke_l4.py` `BEST_STACK`; [README](../README.md#best-config-1))
ทุกหน้าที่เขียนว่า "in best config" หมายถึงอยู่ใน `stack` ส่วนผลของตัวปิด loop บน bf16 คือ "loop rows บน A100"
(**4B bf16 · vLLM · A100**) ซึ่งตัวปิดทั้งหมดของมันรันอยู่ใน `stack`

การแทรกแซงแต่ละแบบทำอะไรและทำไม ปัญหาที่เจอพร้อมบทเรียน และ checklist ที่ต้องไล่ก่อนออกแบบหรือวัดกลไกใน module ใดก็ตาม (ผู้พัฒนา 2026-12-06): [knowledge](knowledge/README.md) MIP อยู่ตรงไหนเมื่อเทียบกับงานตีพิมพ์ของคนอื่น พร้อม paper ทุกชิ้นที่ต้องอ้าง: [references](knowledge/references.th.md) โครงของ paper แรก (การแทรกแซง token พร้อมสิ่งที่ได้ผลและไม่ได้ผล โดยมี MIP-Math กับ MIP-Antiloop เป็นตัวอย่าง): [โครง paper แรก](papers/paper1-outline.th.md) งานที่ยังเปิดอยู่ เกณฑ์ผ่านและลำดับของ paper แรก: [แผน paper แรก](plans/2026-12-06-paper1-plan.md#แผน-paper-แรก-ภาษาไทย)

### หมวด

| หน้า | ครอบคลุม | กลไก | ใน best config | เฉพาะ engine | เก็บเป็นตัวเลือก | ยังไม่วัด / spec | พักไว้ |
|---|---|---|---|---|---|---|---|
| [Detect](detect.md) | หาว่าการคำนวณอยู่ตรงไหนหรือกำลังจะมา: หยุดที่ `=` ตัวอ่านโจทย์ parser ใน engine ที่ดักก่อน KV และทิ้ง MTP draft ระดับภาษาพูด router readiness | 20 | 6 | 3 | 3 | 6 | 2 |
| [ใส่ค่า](inject.md) | ค่าหรือหมายเหตุเข้าไปใน model ยังไง: put แบบ General Style กฎปฏิเสธ กันเลขต่อกัน echo guard arithmetic mode check-hand logit hint result bridge และ inline exec ของ engine | 24 | 9 | 3 | 7 | 3 | 2 |
| [ปิด loop](antiloop.md) | ตัวจับและตัวปิด loop: repeat counting line-back A B V7 shape cap cover cap และตัวปิดของ engine เอง | 22 | 10 | 6 | 2 | 3 | 1 |
| [ตัวคำนวณ](compute.md) | ใครคำนวณค่าที่แม่น: MathBackend, CUDAMathBackend (วิธีใช้: `cuda/mathbackend/README.md`) สะพาน inline การตรวจทุก put ตัวคำนวณ CUDA ABI1-3 ของ engine Qwenputer oracle | 13 | 2 | 5 | 4 | 2 | 0 |
| [Sandbox และเครื่องมือ](sandbox.md) | รันโค้ดในส่วนคิด: ตัวแปลภาษา C1 บังคับเปิด block แล้วปิด hypothesis loop tool route กล่อง Python จริง workspace MCP adapter และพอร์ตสำหรับ 4B | 16 | 0 | 2 | 7 | 7 | 0 |
| [Learned และ latent](learned.md) (ยกเลิก 2026-11-25 เก็บเป็นบันทึก) | head ที่อ่าน hidden state: observation readout readiness output mapper controller การอ่านเขียน residual SEAL | 10 | 0 | 0 | 0 | 0 | 10 |
| [Benchmark และวิธีทดสอบ](benchmarks.md) | ทุกชุดทดสอบและผลพร้อม setup (ตารางรวม) ตัวรัน gate ตัวอ่านคำตอบ และกฎการจับคู่ | 16 | 5 | 3 | 6 | 2 | 0 |

จำนวนนับใหม่เมื่อ 2026-12-01 จากตารางสรุปของแต่ละหน้า (หนึ่งแถวคือหนึ่งกลไก): "ใน best config" คืออยู่ใน `stack`; "ยังไม่วัด / spec" รวมทุกแถวที่สร้างแล้วแต่ยังไม่มีผลวัดของตัวเอง (ทดสอบแล้ว replay แล้ว ปิดไว้ นับอย่างเดียว หรือยังพัฒนาอยู่); "พักไว้" รวมทุกแถวที่ตัดทิ้ง เลิกใช้ เลื่อนออกไป หรือปิดในทุก arm

### รุ่นของโมเดล

ผลแต่ละตัวใช้ได้กับรุ่นและ engine ที่รันจริงเท่านั้น (vLLM, llama.cpp หรือ Strata-xeno) ทุกแถวของผลบอกชื่อรุ่นตามตาราง [Model builds](#model-builds) ด้านบน ไม่รวมสองรุ่นเป็นตัวเลขเดียว
และถ้ารันแบบผสม (ข้อความของรุ่นหนึ่งให้อีกรุ่นเขียนต่อ) ต้องบอกไว้ตรงตัวเลขนั้น

- **4B bf16 · vLLM · A100:** น้ำหนักทางการ bf16 รันบน vLLM ใน Colab A100 ผลรอบ 1-8 ทั้งหมด
- **4B bf16 GGUF · llama.cpp · 5060 Ti:** GGUF แบบ bf16 บน llama-server ในเครื่องนี้ ผล DeepMind 160 ข้อ
- **4B NVFP4 W4A8 · llama.cpp · PC layer:** AxionML NVFP4 แปลงเป็น GGUF รันบน 5060 Ti + 4070 SUPER ด้วย build สำหรับ sm_89 เพื่อให้ทั้งสองการ์ดเป็น W4A8 เหมือนกัน เริ่มที่รอบ 9
- **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer:** น้ำหนักเดียวกัน บน llama.cpp ที่ patch token channel แล้ว (`build-w4a8-mip`) ใช้กับ channel และรอบ 10
- **4B Q8_0:** บน llama.cpp และบน Strata-xeno (port `qwen35dense`) ใช้วัดความเร็วอย่างเดียว ไม่มีผลความแม่น
- **Flash-Next IQ2_XS · Strata-xeno:** ผลทั้งหมดของฝั่ง engine วัดก่อนการแทรกแซงชุดปัจจุบัน (token channel, steer ที่ช่องของค่า, rewind, ban) จึงไม่ใช่ baseline ของ phase ข้าม model (ผู้พัฒนา, 2026-12-11; แผน modules Q10)

NVFP4 วนบ่อยกว่า bf16 จึงเป็นบททดสอบที่หนักกว่าสำหรับระบบกันวน และเป็นผลที่ผู้ใช้การ์ดทั่วไปได้จริง ตัวเลขของชั้น PC จึงเอาไปแทนตัวเลขของ A100 ไม่ได้ และกลับกันก็ไม่ได้

### สอง pipeline

MIP รันอยู่สองที่ ใช้กฎชุดเดียวกันแต่โค้ดคนละชุด

- **ตัวต้นแบบ (`tir4b`): best config `stack` และผลทุกตัวของ 4B:** Qwen3.5-4B รันผ่าน `tir4b.py` บน llama-server ที่ build พร้อม token channel
  (`stack`, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer บน RTX 5060 Ti และ RTX 4070 SUPER) หรือ llama-server ธรรมดา หรือ vLLM (A100)
  ที่ `=` แต่ละตัว ก่อน token ถัดไปของ model: ผ่าน channel engine ส่งทุก token ให้ MIP แล้ว MIP steer ค่าในส่วนคิดเท่านั้น (`stack`)
  บน vLLM request หยุดที่ `=` แล้ว Python ต่อค่าเป็นข้อความ คำนวณด้วย MathBackend และปิด loop ด้วย A B V7 shape cap cover cap
  กับ answer rewind ตัวเลขใน README มาจากฝั่งนี้ทั้งหมด
- **Engine ของ Strata:** Flash-Next บน branch `xeno/mip-sandbox` ยังไม่เข้า `main` parser อ่าน token id ใน decode loop
  ดัก token หลัง `=` ก่อนเข้า KV แล้วทิ้ง MTP draft ที่ตามมา ใส่ค่าเป็น window เดียวยาวสุดเท่า window ของ MTP
  คำนวณด้วย CUDA 3 ตัว และมีตัวปิด loop กับ sandbox ของตัวเอง

ถ้าจะใช้ `stack` บน engine ของ Strata ต้องย้าย General Style กฎปฏิเสธ ตัวอ่านของ channel และตัวปิด A B V7 shape cap cover cap ลงไปใน decode loop
แล้วตั้งเกณฑ์ใหม่จาก trace ของ engine[^th-port]

### ผลเด่น

ตารางผลเด่นด้านบน (Headline results) ใช้ได้กับทั้งสองภาษา สรุปสั้นๆ:

- **Arithmetic mode (4B bf16 GGUF · llama.cpp · 5060 Ti):** ถูก 157 จาก 160 เทียบ 120 (ตัวให้คะแนนแบบแน่นอน ERRATA MR-42) ใช้ token 12,062 เทียบ 261,731 (0.046 เท่า)
- **Loop rows บน A100 (4B bf16 · vLLM · A100; ตัวปิดทั้งหมดเป็นส่วนหนึ่งของ `stack`):** ถูก 37 เทียบ 27 จาก 48 คำตอบที่ไม่มีคำตอบลดจาก 21 เหลือ 1
- **รอบ 9 ชุดแช่แข็ง (4B NVFP4 W4A8 · llama.cpp · PC layer):** ครบ 240 คู่ ตามกฎ General ถูก 215 เทียบ control 161 ตัวอ่านคำตอบ (API) ให้ 216 เทียบ 161 General ถูกฝ่ายเดียว 59 ข้อ control ถูกฝ่ายเดียว 5 ข้อ p = 9e-13 (3 ข้อตอบเป็นทศนิยมที่ปัดแล้ว นับผิดพร้อมหมายเหตุว่าตอบปัดเศษ, MR-51)
- **Bed 4 ครึ่ง final (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, 4070 SUPER):** best config `stack` (เลือกจากครึ่ง arm) เทียบ control ใหม่ บน FP-c + FP-d 60 ข้อ x 2 ตาม reader ถูก 117 เทียบ 97 จาก 120 (ตามกฎ 111 เทียบ 91) `stack` ถูกฝ่ายเดียว 20 control ถูกฝ่ายเดียว 0 ผ่านบนครึ่ง final ของ `mul_div_longer` (+10/-1), FP-e (+6/-0), FP-a + FP-b (+9/-1) ด้วย และบนชุดใหม่ fresh-1127 (60 ข้อที่ไม่เคยเห็น) ตาม reader `stack` ถูก 120 เทียบ control 109 จาก 120 (+11/-0, p 0.0005; ตามกฎ 118 เทียบ 108) best config `stack` ได้รับการยืนยัน[^th-w5]
- **Flash-Next บน engine:**
  - คูณ 5 หลัก token ลด 72% เวลาลด 56%
  - GSM-Hard token 571 เทียบ 731
  - บังคับเปิด block แล้วปิดหลังพิมพ์ผล ใช้ token 0.508 เท่า ถูก 77 เทียบ 73 จาก 98
  - tool route ใช้ token 0.71–0.81 เท่า ถูกเท่ากันภายใน 1 ข้อ
- **Module อื่น (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, 2026-12-02/05; [benchmarks](benchmarks.md#modules-on-the-pc-layer-tools-the-python-mini-sandbox-search-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-12-0205)):**
  - Python mini-sandbox PY4 (a) live บน chunk 01 ที่แก้แล้ว (4070 SUPER, แถว development ไม่ใช่การวัด): ถูก 63 / 63 เทียบ control 53 / 53 จาก 80 คู่ 14 ต่อ 4 p 0.0154; ปิด 47 ครั้งอยู่บนค่าของ box ทั้งหมด step back 9 ครั้ง จบผิด 4 ทั้งที่ steer ค่าถูก; token -82,765; stuck 13 เทียบ 23
  - Python mini-sandbox PY4 (a) live บน chunk 02-04 (4070 SUPER, การวัด): **ไม่ผ่าน** ถูก 178 / 178 เทียบ control 173 / 173 จาก 240 คู่ 14 ต่อ 9 p 0.2024; ปิด 160 ครั้งถูกทั้งหมด (control ถูกอยู่แล้ว 149) step back 29 ครั้ง จบผิด 23 ทั้งที่ steer ค่าของ box; token -409,975; stuck 43 เทียบ 47[^th-py4d]
  - Python mini-sandbox PY4 (c) (4070 SUPER): กล่องรันโปรแกรมของโจทย์แล้ว software เขียนคำตอบ ถูก 320 จาก 320 เทียบ control 226 (reader 320 เทียบ 223) ได้เพิ่ม 59 ข้อ เสีย 0; ยืนยันบน final half (40 ข้อ py2gen ที่ไม่เคยอ่าน, 4070 SUPER, 2026-12-04): 80 / 80 เทียบ control 54 / 80 คู่ 26 ต่อ 0 p 1.5e-8 ทั้ง rule และ reader; ใช้ token 320 เทียบ 2,672,047 ทุกข้อของ bed นี้เป็นการคำนวณตายตัวข้อเดียว จึงวัดการที่ software ตอบ; fork test ของการปิดของ PY4 (a): คำตอบ stuck กลายเป็นถูก 10 จาก 28 (7 ข้อ) เทียบ none, คำตอบถูก 390 คำตอบกลายเป็นผิด 0
  - Python mini-sandbox PY4f ขั้น fork บน final half ของ `fresh-1211`: **ยืนยันแล้วบน final half ของ fresh-1211** (A10 `outcomes.pass` อ่านครั้งเดียว 2026-12-18; 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); `gpu-limited` ฟรี job 6815880, 6815942-6815945, 6816993; [บันทึก](../results/lanta/fresh1211-final-2026-12-17/README.md)): room bank 102 fork / 64 ข้อ / 204 คู่ `py4fal` เทียบ `py4fal-ref`: rule นับ runaway แบบ `length` เป็นผิด 31 เทียบ 4 (ถูกฝั่งเดียว 27 เทียบ 0; 16 ข้อ เทียบ 0), reader 27 เทียบ 4 (23 เทียบ 0; 15 ข้อ เทียบ 0), corrected 24 เทียบ 4 (20 เทียบ 0; 14 ข้อ เทียบ 0); one-sided sign p 7.5e-09, 1.2e-07, 9.5e-07 ต่อคำตอบ, 1.5e-05, 3.1e-05, 6.1e-05 ต่อข้อ; pass_bound ผ่าน ไม่มีคู่ที่วัดไม่ได้ ไม่มี stop ทั้งสอง bank right bank 12 fork / 10 ข้อ / 24 คู่: 24 เทียบ 24 ไม่มีถูกกลายเป็นผิด class ของคำตอบที่ rule ปกติให้ถูก 33 ข้อของ `py4fal`: guided by software 28, model's own 5 (reference: model's own 4) fork ที่ armed (80 คู่ / 30 ข้อ): rule 27 เทียบ 0; ไม่ armed (124 / 44 ข้อ): ถูกฝั่งเดียว 0 เทียบ 0 (ถูก 4 เทียบ 4) ทุก touch: ban step 14,843 ครั้งใน 79 คำตอบ / 30 ข้อ ban 36,890 ครั้ง ทุกครั้งเป็นค่าที่พิสูจน์แล้วว่าผิด 0 ครั้งที่ไม่ใช่ token ที่ถูก ban ไม่ถูกเลือกเลย token ต่อเนื่อง reference 77,593, ban 710,496: runaway สองคำตอบ (`py4fgen-373#3`, `-98#0`) 495,487 (PB-51); อีก 202 คำตอบ 215,009 เทียบ 77,436 ส่วนเกินอยู่ในคำตอบที่แยกทางกันตรง step ที่มี ban (143,644 เทียบ 2,739) fresh-1211 เป็น development rows ทั้งชุดแล้ว ขั้นต่อไปคือ fresh set ที่ยังไม่มีใครอ่าน (A11, `fresh-1217`)
  - Python mini-sandbox PY4f ขั้น fork ของ `fresh-1211` (4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut), `gpu-limited` ฟรี; [บันทึก](../results/lanta/fresh1211-fork-2026-12-16/README.md)): `py4fal` เทียบ `py4fal-ref` บน room bank (69 fork, 49 ข้อ) นับ runaway แบบ `length` เป็นผิด: rule 26 เทียบ 1 (16 ข้อ เทียบ 1), reader 22 เทียบ 1 (14 ข้อ เทียบ 1), corrected 21 เทียบ 1 **ผ่านเกณฑ์ ไม่มี stop**; right bank 40 เทียบ 39 ไม่เสียคำตอบถูก; คำตอบถูก 26 ข้อเป็น guided by software ทั้งหมด; token ต่อเนื่อง 628,388 เทียบ 19,951 (runaway สองคำตอบ 497,006) หมายเหตุ: คู่ `py4fta` (`--turn-anchor`) ของขั้นเดียวกันอ่านแยกตาม A9 ไม่ใช่ผลลัพธ์: ไม่รับ `--turn-anchor` (stop ของมันทำงาน) stop ของ anchor ตาม A6 ทำงานพร้อม anchor act บน 3 คำตอบใน 3 ข้อ และ stop แบบ close-on-false ของ `py4fta` เองทำงานหนึ่งครั้ง (`py4fgen-178#0`); `py4fta` เทียบ `py4fta-ref` บน room 138 คู่ 49 ข้อ rule 25 เทียบ 1, reader 20 เทียบ 1; right bank 40 เทียบ 39; ผลหลักของ `py4fal` ยังอยู่
  - Tools TL3 (5060 Ti, control ที่มี tool): ถูก 232 จาก 240 บน C + N เทียบไม่มี tool: มี tool ถูกฝ่ายเดียว 11 (10 ข้อ) ไม่มี tool ถูกฝ่ายเดียว 1, p 0.0032
  - Tools TL-gap (5060 Ti, ตัวอ่าน tool livelock + MIP-Antiloop เทียบ control ใหม่): บนข้อที่พลาด (9 ข้อที่มีคำตอบ stuck, 8 seed, 72 คำตอบต่อ arm) ถูก 57 / 57 เทียบ 45 / 47 (rule / reader) คู่ sample 2-7 rule 12 ต่อ 0 (p 0.00024) reader 10 ต่อ 0 (p 0.001) 5 ข้อ; stuck 0 เทียบ 25; token -11 %; 6 คำตอบที่ได้เพิ่มมีการแทรก ที่เสียไม่มี: ผ่าน ทำซ้ำ (replication) · LANTA A100 (แถว seed flag เดิม; 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100): sample 2-7 rule 8 ต่อ 2 (p 0.055) reader 7 ต่อ 2 same direction ([record](../results/lanta/replication-2026-12-16/README.md#result-a4-tools-tl-gap-misses-2026-12-16)) ยืนยันบนข้อที่พลาดของ final half (18 ข้อที่ control มีคำตอบ stuck, 8 seed, 144 คำตอบต่อ arm, frozen 859c79c): คู่ sample 2-7 rule 20 ต่อ 2 (p 6.1e-5) reader 20 ต่อ 1 (p 1.0e-5) 9 ข้อ; ถูก 102 / 104 เทียบ 78 / 79; stuck 0 เทียบ 55; token +25 %; คู่ที่ถูกแตะได้ 4-5 เสีย 1: ผ่าน trade-off บนคำตอบที่ถูก (40 ข้อของ final half ที่ control ตอบถูกทั้งสอง seed, arm x 2 seed, 80 คำตอบ): ถูก 80 / 80 ทั้ง rule และ reader, ถูกแล้วกลายเป็นผิด 0, stop 80, 43,664 token; แทรก 3 ครั้ง ทั้งหมดบนคำตอบที่ถูก: ผ่านบนตัวอย่าง (ความพยายามแรก: ถูกและจบ 159 จาก 160 คำตอบรวมสองความพยายาม; 1 คำตอบไม่จบ ~30 นาทีแล้ว CUDA out-of-memory ขณะ C: เต็ม ยังไม่ทราบ id และสาเหตุ) ขั้น 8 seed 40 ข้อเดิม ทั้งสอง arm รันใหม่ x 8 seed (คำนวณจาก records และ verdicts): arm rule 320 / 320, reader 320 / 320, stop 320, 139,014 token เทียบ control 316 / 320 (reader 317), stop 317, stuck 3, 148,801; คู่ sample 2-7 rule 3 เทียบ 0 (p 0.125); ถูกแล้วกลายเป็นผิด 0 ใน 400 คำตอบ arm: trade-off ยังคงอยู่ ยืนยันบนชุดใหม่ (B1F, 240 ข้อใหม่, frozen 859c79c, ผ่านทุกขั้น): ทั้ง bed 240 ข้อ x 2 seed ถูก 474 / 480 เทียบ 464 / 480 (rule และ reader) คู่ 12 ต่อ 2 (p 0.0065) stuck 0 เทียบ 14 ที่เสียทั้งสองไม่ถูกแตะ; ทำซ้ำ (replication) · LANTA A100 (แถว seed flag และ client tree 859c79c เดิม; 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100): 480 คู่ rule 14 ต่อ 1 (p 0.00049) reader 13 ต่อ 1 (p 0.00092) **replicated** ถูก 473 เทียบ 460 ([record](../results/lanta/replication-2026-12-16/README.md#result-a29-tools-fresh-whole-bed-2026-12-16)); ข้อที่พลาด (12 ข้อ x 8 seed) คู่ sample 2-7 rule 12 ต่อ 0 (p 0.00024) reader 10 ต่อ 0 (p 0.00098) stuck 0 เทียบ 22 คู่ที่ถูกแตะได้ 2 เสีย 0; trade-off บน 40 ข้อที่ถูกสองครั้ง x 8 seed: arm 320 / 320 เทียบ control 315 / 316 ถูกแล้วกลายเป็นผิด 0 คำตอบที่ถูกแตะ 7 คำตอบถูกทั้งหมด; ทำซ้ำ (replication) · LANTA A100 ของ trade-off นี้ (40 ข้อ seed flag และ client tree 859c79c เดิม; 4B NVFP4 W4A8 · llama.cpp · LANTA A100, job 6811975): arm ถูก 320 เทียบ control 314 ถูกแล้วกลายเป็นผิด 0 คู่ sample 2-7 5 ต่อ 0 (p 0.031) **replicated** ([record](../results/lanta/replication-2026-12-16/README.md#result-a9-tools-fresh-trade-off-on-right-rows-2026-12-16)) ทั้ง bed 120 ข้อ x 2 seed: 236 เทียบ 231 ตาม rule, 236 เทียบ 232 corrected, คู่ 5 ต่อ 1 corrected (p 0.109), stuck 0 เทียบ 8: ไม่ผ่าน (ห้องที่มีให้แก้คือ 9 ข้อนั้น)
  - Search (5060 Ti): SE2 ใช้ anti-loop อย่างเดียวบนแถวของ Search: chunk 00-07 ถูก 69 / 69 / 64 จาก 480 (rule / reader / corrected) เทียบ F 33 / 36 / 33 ค้าง 0 เทียบ 412 token 2,086,952 เทียบ 2,095,164; บน chunk 00-03 เทียบ control สองรอบ 37 / 39 / 34 กับ 19 / 21 / 19 และ 22 / 24 / 22; chunk 08-09 อ่านแยก 15 / 12 / 11 จาก 120 เทียบ 9 / 9 / 8 (ยอดรวม ไม่ token-paired; ทุกคำตอบเป็นของ model เอง); first pass ของ control ค้าง 412 จาก 480 คำตอบ PopQA ถูก 36 ตาม reader (24 ข้อ) SimpleQA 0; **SE3 (a) steer ข้อเท็จจริงที่ step back ของ SE1 ด้วย fork test บน arm ของ SE2 (การดึงแบบ oracle, fork ฝั่ง tune): ชั้นบทความของ subject เอง ถูก 28 / 28 / 24 จาก 110 เทียบ none 6 / 6 / 6 คู่ rule 23 ต่อ 1 (13 ข้อ) p 1.5e-06 reader 22 ต่อ 0 (14 ข้อ) p 2.4e-07 ไม่มี atom ผิด; รันจริงแบบจับคู่ด้วยแหล่งข้อเท็จจริงแบบ oracle (5060 Ti): ชั้นบทความของ subject เอง ถูก 17 เทียบ 7 จาก 84 ตาม rule คู่ 10 ต่อ 0 p 0.001 (reader 12 ต่อ 1 p 0.0017) token -164,170; ชั้นบทความอื่น 9 เทียบ 7 p 0.31 ไม่ผ่าน; ฝั่ง check ที่กันไว้ ชั้นบทความของ subject เอง ข้อเท็จจริงแบบ oracle (ทั้งสอง arm รันใหม่ RTX 4070 SUPER): ถูก 17 เทียบ 1 จาก 74 ตาม rule คู่ 17 ต่อ 1 p 7.2e-05 (reader 14 ต่อ 2 p 0.0021) ไม่มี atom ผิด; ทำซ้ำ (replication) · LANTA A100 (แถว seed flag และ client tree 859c79c เดิม; 4B NVFP4 W4A8 · llama.cpp · LANTA A100, job 6811991): คู่ rule 11 ต่อ 1 (p 0.0032) reader 10 ต่อ 0 (p 0.00098) **replicated** คำตอบของ arm 49 จาก 74 ถูก steer atom ผิด 0 steer ที่ไม่ถูกใช้ 3 (no plan in time, PB-50; [record](../results/lanta/replication-2026-12-16/README.md#result-a10-search-se3-check-side-own-article-tier-2026-12-16)); ยืนยันบนครึ่ง final (83 ข้อ ทั้งสอง arm รันใหม่): ถูก 27 เทียบ 9 จาก 166 ตาม rule คู่ 19 ต่อ 1 p 2.0e-05 (reader 21 ต่อ 3 p 1.4e-04) ไม่มี atom ผิด; และยืนยันบนชุดใหม่ที่ไม่มีใครเคยอ่าน (100 ข้อ: PopQA 97, SimpleQA 3; ทั้งสอง arm รันใหม่ RTX 4070 SUPER): ถูก 28 เทียบ 9 จาก 200 ตาม rule คู่ 24 ต่อ 5 (19 ต่อ 5 ข้อ) p 2.7e-04 (reader 32 เทียบ 10 คู่ 26 ต่อ 4, 21 ต่อ 4 ข้อ p 3.0e-05) atom ที่ steer 123 จาก 123 มี gold alias ไม่มีเงื่อนไขหยุด**[^se3other][^se5]
  - Search SE3d การเลือกบทความของ retriever จริง (offline, dev 76 ข้อ, เกณฑ์ผิด 0): `dk1` ผิด 62 จาก 76, `dk1-select` gold 4 ผิด 5 ปฏิเสธ 67 หลังแก้ 3 รอบ: ไม่ผ่านเกณฑ์ ไม่ได้ replay held-out; Search ยังใช้แหล่ง fact แบบ oracle
  - Syntax (ปิดไว้ก่อน พักไว้ ผู้พัฒนา 2026-12-06: model สมัยใหม่ที่ถูกฝึกกับ tool call มาอย่างหนักเหลือช่องให้แทรกแซงตรงนี้น้อยมากหรือแทบไม่มี เป็นการอ่านของผู้พัฒนา ไม่ใช่ข้อที่วัดบน model อื่น) bed BFCL (SY6 / TL8) สร้างแล้ว; first pass ของ control รันแล้ว 2026-12-03/04: 291 ข้อ 582 คำตอบ จบที่ stop ทั้งหมด call 873 ใน 290 ข้อ S1 / S2 / S4 / S5 ไม่มี S3 อย่างมาก 2 ข้อ (parallel) template literal 100 (33 ข้อ) นับแยก น้อยกว่า 5 ข้อที่กฎ reach กำหนด = ไม่มีที่ว่างสำหรับ Syntax บน BFCL (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) bed ที่สร้าง: ครึ่ง arm 382 แถว (ใช้ได้ 380) ครึ่ง final 418 first pass 291 ข้อ (100 / 98 / 93) probe 30; gold ของทุกแถวใน arm อ่านได้เสีย 0 ไม่ปิด 0 (527 call) ถูก 380 จาก 380 ตามกฎของ suite ตามที่ template render: S2 0 และ template literal 46 (33 ข้อ) นับแยก; ตามต่อ 2026-12-04: มาร์ก 4 จุดบน call ที่ถูกต้อง (parallel_142) มาจากลำดับ key ที่ llguidance ตรึงไว้ แก้แล้ว; replay ตามคำตัดสินข้อ 14 บน 873 call: มาร์กบน call ที่ parse ได้และตรง schema 0 บน call S3 4 (1 ข้อ); ความผิดของ call ของ model เอง 26 คำตอบใน 19 ข้อ; block python ของ PY3 (S4 ใน 123 ข้อ ทุกมาร์กยืนยันด้วย parse/compile เป็นโน้ตที่ไม่มี arm ไหนรัน) ไม่ใช่ reach; first pass SY7 ของ control (2026-12-05; BFCL parallel_multiple กับ live สี่ชุด และ 7 subset ของ JSONSchemaBench = 12 ชุด; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti): 332 ข้อ x 2 seed = 664 คำตอบ (tool call 203 ข้อ, JSON 129 ข้อ) 1,692,752 token reach ต่ำกว่า 5 ข้อที่กฎกำหนดทุกชุด (มากสุด 3 ข้อ) = **ไม่มีที่ว่างสำหรับ Syntax ทั้ง 12 ชุด**; ทุก call เขียนหลัง `</think>` arm ที่ทำงานในการคิดอย่างเดียวจึง reach 0 ข้อ ตัวเลือกเดียวคือ ban หลัง `</think>` ตามคำตัดสินข้อ 14 reach 4 ข้อตามกฎ (`--syntax-count` มาร์ก 3); คำตอบ JSON ที่ stuck 40 (30 ข้อ) เป็นจุดของ anti-loop ([`sy7-fp.json`](../results/modules-1205/sy7-fp.json))
- **ความแม่นของค่า:**
  - ใส่ค่าผิด 0 จาก 41,176 ครั้งบนชุด H3 และ 0 จาก 39,046 ครั้งบน A100 (4B bf16)
  - MathBackend ไม่ขัดกับ SymPy เลยใน 31,064 เคส
- **เห็นการคำนวณล่วงหน้า 2 token:** router 83% ข้อความล้วน 53%

### สร้างและวัดแล้ว แต่ยังไม่อยู่ใน best config

ตาราง "Built, measured, not in the best config" ด้านบนบอกว่าแต่ละตัวต้องใช้อะไร ตัวที่ควรเอามาใช้ก่อนมีดังนี้

- **ตัวดักและใส่ค่าของ engine ที่ทำงานร่วมกับ MTP:** ต้อง merge `xeno/mip-sandbox` เข้า `main`
- **ตัวคำนวณ CUDA:** มากับ build เดียวกัน
- **Arithmetic mode และตัวอ่านโจทย์:** ใช้กับโจทย์คำนวณที่ปิดการคิด
- **Qwen profile:** ซ้อนบน General Style
- **Forced block และ tool route:** ใช้ใน engine
- **Router:** ต้องใช้ engine ที่เปิดให้อ่าน (probe ของ hidden state ยกเลิกแล้วเมื่อ 2026-11-25)
- **ตัวปิด loop ของ engine**
- **Token channel:** (ตั้งแต่ bed 4 เป็นทางที่ `stack` รัน จึงอยู่ใน best config แล้ว แถวนี้เก็บผลวัดของมันเองเทียบกับ put ข้อความ) llama.cpp ที่ patch แล้วส่งทุก token ให้ MIP แล้ว MIP บังคับค่าที่คำนวณได้ในส่วนคิด ผ่าน gate 1-3 แล้ว บน development rows
  ผ่าน channel ได้ 19 / 20 ส่วน put ข้อความได้ 20 / 20 (ทั้งตามกฎและ API reader) คู่ที่ต่างกันคู่เดียวเป็น path noise และค่าที่บังคับลงไปถูกทั้ง 2,911 ค่า
  บน 16 ข้อที่โมเดลเคยพลาด บังคับไป 5,699 ค่า ผิด 2 ค่า (อ่านใหม่ 2026-11-25, ERRATA MR-39) ส่วนจำนวนข้อที่ตอบถูกยังไม่ต่างจาก put ข้อความเกินระดับ noise (อยู่ในหมายเหตุ)
  รอบ 10 ชุดสั้น: ค่าที่ steer 5,789 ค่าไม่มีค่าไหนผิด ([รอบ 10](plans/2026-11-13-round10.md)) คะแนนอยู่ในหมายเหตุ เพราะเป็นข้อที่คัดมาว่ากลไกเข้าถึงได้
- **Soft plan นอก `=` (`--relation-put`, `--suppress-wrong`, 2026-11-23):** หลัง `\equiv` ใช้เศษ mod ของ modulus ที่ระบุไว้ใกล้ ๆ หลังคำบอกค่า
  (`is`, `equals`, `gives`) ใช้ค่าจากตัวอ่าน `=` และใช้ค่าเดียวกันที่ `=` ซึ่ง echo guard ปล่อยให้ model เขียนเอง ถ้า model เขียนตัวเลขต้องเป็นค่าที่ถูก
  ถ้าเขียนคำก็เขียนได้อิสระ ไม่อ่านลูกศรเพราะลูกศรไม่ได้หมายถึงเท่ากับ replay บน 144 คำตอบ: soft plan 845 ครั้ง ค่าถูกทุกค่า
  ไม่มีตัวใดอยู่ใน best config ซึ่งยังเป็น `stack`[^th-w5]
  ([design](plans/2026-11-12-mip-token-channel-design.md#phases-2-4-2026-11-23-built-replayed-smoke-tested))
- **`--loop-block` (Sandbox ผ่าน channel):** เมื่อส่วนคิดติด loop ตัด loop แล้ว steer เฉพาะ fence ของ code block ไม่มีคำแนะนำ รันโค้ดของ model
  จึงใช้ได้บน VM เท่านั้น และคุณเป็นผู้ตัดสินว่าจะนำไปใช้หรือไม่

[^th-w5]: หมายเหตุ: บนครึ่ง arm ของ bed 4 (W5: `div_big` 168 ข้อที่ไม่เคยเห็น x 2 = 336 คู่, T 0.6, full context; 4B NVFP4 W4A8 · llama.cpp+MIP ·
    PC layer, RTX 5060 Ti) `st-closing-line` และ `st-relation-put` แต่ละตัวนำ `stack` ที่จับคู่ไว้ (reader +14/-3, p 0.006 และ +14/-5,
    p 0.032; ตามกฎ +13/-2 และ +13/-5; token x1.05 และ x1.04 เท่ากันในระดับ noise) เมื่อรวมสองตัวเป็นตัวเลือกเดียว
    (`stack` + `--closing-line` + `--relation-put`) อ่านครั้งเดียวบน `div_big` ใหม่จากครึ่งสุดท้าย 84 ข้อ x 2 แล้วไม่ได้รับการยืนยัน (ตามกฎ
    +6/-6, reader +5/-5) และไม่ถูกหยุดบน fresh-1201 (100/100 ทั้งคู่) ไม่มี flag ใดในสองตัวนี้อยู่ใน best config ซึ่งยังเป็น
    `stack` (record `results/bed4/confirm-1201/confirm-read.json`) วัดไว้ข้างกันแต่ยังไม่เห็นผล: `st-suppress-wrong` (reader +12/-6)
    ใช้ token มากกว่า 22%
[^th-py4d]: หมายเหตุ: PY4d การส่งกลับฝั่งคำตอบ (`--code-return`) ไม่ผ่าน fork test ตอนจบ turn (2026-12-04; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER; คำตอบผิดที่เก็บไว้ 19 ตัวใน 17 ข้อ x 2 seed): ถูก 1 / 38 เทียบ 0 / 38 เมื่อไม่ใช้ p 0.5; คำตอบ 6 ตัวกลายเป็น stuck; ปิดไว้ ([`py4d-fork.json`](../results/modules-1201/py4d-fork.json))
[^th-port]: หมายเหตุ: เกณฑ์ของตัวปิดตั้งจาก trace ของ Qwen3.5-4B บน vLLM ยังไม่เคยรันบน engine และ vLLM ไม่ให้ผลซ้ำแบบ token ต่อ token
    ข้ามรอบ (mip-research#21) ส่วน engine ของ Strata บน A100 ให้ผลซ้ำ 49/49 ตอนรันแบบ greedy (Strata-xeno#283) แต่ยังไม่ได้วัดว่ารันแบบ sampled
    ด้วย seed เดิมแล้วซ้ำไหม
