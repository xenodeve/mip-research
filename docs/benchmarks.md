# Benchmarks and method

Every set MIP was measured on, every solid result with its exact setup, and the tools that ran, scored and paired those runs.
Two models carry the results: **Qwen3.5-4B** in three builds that are never pooled ([model builds](INDEX.md#model-builds): **4B bf16 · vLLM · A100** on
vLLM, **4B bf16 GGUF · llama.cpp · 5060 Ti** on llama-server, and **4B NVFP4 W4A8 · llama.cpp · PC layer** on llama-server on the RTX 5060 Ti + RTX 4070 SUPER,
all through `tir4b`) and **Qwen3.8-Flash-Next** (the Gyro-M Swift 1.5 IQ2_XS pack on Strata's own engine, on this PC's D2x placement or on one
Colab A100). A result is only comparable with another one from the same model, machine, sampling and round; the method section says why.


> **The DeepMind rows' prompt line (2026-11-11).** Rounds 1-9 end every DeepMind question with our own line `Give the final answer as a single number in \boxed{} at the end.` (`scripts/a100/frozen_rows.py`); the dataset gives the question alone. That line made the model doubt the answer's form (round 9: 7 General and 14 control answers wrong while citing it). Round 10 keeps it; from frozen10 the DeepMind rows get the MATH rows' neutral line, `Put the final answer in \boxed{} at the end.` DeepMind numbers here are ours, not leaderboard numbers, and are not compared across that change ([failures](failures.md#the-deepmind-rows-prompt-line-decided-2026-11-11)).

## Summary

| Mechanism | What it does (one line) | Runs on | In best config? | Best measured result | Status |
|---|---|---|---|---|---|
| `tir4b run` (vLLM) | Runs Qwen3.5-4B with every MIP rule in Python, stopping the request at each `=` to put the value | tir4b (vLLM) | no: the runner of rounds 1-8 and of the loop rows on the A100 (4B bf16 · vLLM · A100) | Loop rows on the A100, 24 x 2: 37/48 with the closers, against 24/48 for the plain model [^loop48] | built, measured, kept as option |
| `tir4b --server` (llama-server) | The same rules over llama-server's `/completion`, on Windows; with `--channel`, over llama-server built with the MIP token channel | tir4b (llama-server; llama.cpp+MIP on the PC layer) | yes: the best config `stack`'s runner (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) | `stack` on fresh-1127 (60 q never seen x 2): 118/120 against 108 by the rule, reader +11 / -0 (p 0.0005); DeepMind 160 arithmetic mode: 157/160 against 120 (ERRATA MR-42) | in best config |
| `external_bench` + `external_score` | Gyro-M through the engine's direct protocol, fixed first-N cases, one scorer for every arm | Strata engine (xeno/mip-sandbox, not in main) | no (engine side) | GSM-Hard 200: 177 vs 178 right at 571 vs 731 tokens | engine only |
| `sim_replay --recorded` + `sim_gate` / `gate_read` | Replays stored answers through tir4b's state machine with a mechanism added; the gate before any A100 round | offline tool | gate for every best-config part | cover-cap: 0 acts on 1,078 right answers, 12/13 long loops stopped | in best config |
| `answer_check` (API reader) | A second reader beside the rule; every disagreement is read by hand | offline tool (this PC only) | used on every arm | Agreed with the rule on 48/48 answers of round 7 | in best config |
| `standard_rows` / `standard_score` | Published few-shot prompts (Minerva MATH, BBH, MMLU-Pro, SuperGPQA) and their scoring | offline tool + Strata engine | no | MATH 4-shot, thinking off: 47/51 on Gyro-M | built, measured, kept as option |
| `livebench` / `contest_math` | LiveBench rows and its own scoring rules, ported; newer contest rows (AIME 2025/26, HMMT, CMIMC) | offline tool | no | 48 `lb1-rows`: ctrl 21 / 25, inline 21 (see results) | built, measured, kept as option |
| `lcb_score` | LiveCodeBench public and private tests under CPython, with LCB's own header, on a throwaway VM | offline tool (VM only) | no | LCB hard 20 paired: MIP values 18 vs plain 17 at 0.40x tokens | built, measured, kept as option |
| `select_rows` / `arm_plan` / `arm_pair` | Picks the rows an arm can change, reuses rows a rule cannot touch, stops at the first loss, compares two arms row by row | offline tool | no | Used for the Flash-Next A100 plan stages | built, measured, kept as option |
| `coverage` | caught / should-catch per mechanism from an arm's `ids.jsonl` | offline tool | used to report | Round 1: software computed 19,546 of 19,636 `=` (99.5 %) in the 162 answers right in all three arms | in best config |
| `fail_audit` / `put_reject` / `share_sim` | Audits behind the reported numbers: every put re-checked by `Fraction`, doubt after a put, the loop-share threshold | offline tool | used to report | share threshold: right answers reach 0.92, loops past 150k reach 0.999-1.0 | in best config |
| `natural_problems` | 48 word problems with long numbers (not a benchmark) | offline tool + Strata engine | no | 48/48 both arms, 249 vs 457 tokens | engine only |
| Colab parity + `STRATA_IGC_BINDING_CACHE` | The engine queue moved to a Colab A100 after a parity test fixed before the run | Strata engine (xeno/mip-sandbox) | no | A100 repeats itself: 49/49 identical replies in both arms | engine only |
| Batch slots (`--slots`) | MIP in the engine's batch slots | Strata engine (xeno/mip-sandbox) | no | A100, 8 questions, `--slots 4`: text identical to the arm alone 8 of 8; 99.8 against about 109 tok/s (different builds) | built, measured, kept as option |
| Qwen3.6-35B-A3B NVFP4 target | The MIP target model on Strata's q36 path | Strata engine (xeno/q36-nvfp4) | no | No MIP run; router sees 83 % of computation starts 2 tokens ahead | built, not measured yet |
| Qwen3.5-4B engine port | The 4B on Strata as `qwen35dense` (qwen4exp shape, Q8_0) | Strata engine (xeno/mip-sandbox, not in main) | no | No MIP run; decode 82.4-82.5 tok/s on the 5060 Ti | built, not measured yet |

**Where each tool outside the best config lives, and what it takes to use it**
- `tir4b --server`: [`tir4b.py`](../tools/igc/tir4b.py); a llama-server on 127.0.0.1 with a 4B GGUF (bf16 for pc4-pc9; NVFP4 W4A8 for the PC layer, `scripts/pc/pc_round9.sh`), the other flags unchanged.
- `external_bench`, `natural_problems`, Colab parity: [`external_bench.py`](../tools/igc/external_bench.py) driving `strata.exe` from Strata-xeno xeno/mip-sandbox (not in main); needs the Gyro-M pack, the MIP bundle and `--igc-result-bridge --igc-inline-exec`.
- `standard_rows`, `standard_score`, `livebench`, `contest_math`, `lcb_score`: in `tools/igc/`; need the fetched data directory, and `lcb_score` only on a throwaway VM.
- `select_rows`, `arm_plan`, `arm_pair`: in `tools/igc/`; need a base arm's `records.json` and engine log, and row reuse only on a machine that repeats itself.
- Batch slots, the 4B port, Qwen3.6: see their sections below.

## Master results table

Only the latest state of each line of work. Arms are compared within one round on one machine; where that is not the case the row says so.

### 4B bf16 · vLLM · A100: Qwen3.5-4B, tir4b on vLLM 0.33, Colab A100 80 GB (bf16, T 0.6, top-p 0.95, top-k 20, 262,144-token context)

| Set | n | Arms | Result | Source |
|---|---|---|---|---|
| Fresh 120: DeepMind 80 (8 modules x 10: mixed_longer, mul_div_longer, div_big, simplify_surd, div_remainder, poly_evaluate, conversion, swr_p_sequence) + MATH-500 level 5, 40 | 120 x 2 samples, seed 1 | control / General Style / Qwen profile | right 209 / 197 / 203 of 240; loops (`stuck`) 31 / 43 / 32; finished-but-wrong 0 / 0 / 3 | mip-research#19, "A100 result" and "A100 result 2" |
| Same 120, tokens of the same right answer | 170 pairs right in both arms, same seed | control vs General | 0.97 overall; poly_evaluate 0.67 (17 pairs), simplify_surd 0.71 (3), conversion 0.89 (18), swr_p_sequence 0.89 (12), div_big 0.96 (8), div_remainder 0.97 (18), mul_div_longer 1.01, mixed_longer 1.13, MATH-500 L5 0.98 (59) [^ordinary] | recomputed from `fresh-gen` / `fresh-ctrl` records |
| Rerun of the 52 rows any arm got wrong | 104 answers | control / General / Qwen, with `--no-digit-join --guard-progress` (control `--guard-progress` only) | right, round 1 -> rerun: 73 -> 71 / 61 -> 73 / 67 -> 79; loops 31 -> 30 / 43 -> 29 / 32 -> 22; digit joins after a put 92 of 21,398 -> 0 of 17,485 (General) [^unpaired] | mip-research#19, "Rerun of the wrong rows" |
| Loop rows: the 24 rows any rerun arm ended `stuck` | 24 x 2 | plain (round 1 control) / inline General (`loop-gen`) / + loop close / + answer close / + V7 early cycle | right 27 / 25 / 37 / 37 / 37 of 48; cut 21 / 23 / 3 / 1 / 1; DeepMind 17 rows: 20 / 17 / — / — / 27 of 34; MATH L5 7 rows: 7 / 8 / — / — / 10 of 14 [^loop48] | mip-research#19, "Loop round" §1 and "A100 round 7"; split recomputed from records |
| Same loop rows, median tokens of right answers | 24 x 2 | plain vs A+B+V7 | MATH L5 15,260 -> 9,090; DeepMind 7,191 -> 8,371 [^median] | recomputed from records |
| 3 hardest loop rows (div_big-2208, simplify_surd-1931, conversion-4179) | 3 x 4 | A+B+V7 + `--shape-cap 1024` | 8/12 right (1/4, 4/4, 3/4), 1 ran to the context end | mip-research#19, "Round 8" |
| Rows where the question gives a value (D, `--loop-value`) | 5 x 4 | A+B+D | 0 `stuck` (loop-gen 7/10); D's value right in 12 of 20, model did not adopt it | mip-research#19, "A100 round 5" |
| Held-out reasoning: AIME 2025 30, HMMT Feb 2025 30, MATH long 22 | 82, sample 0 | Base vs Base + MIP + Sandbox (forced block at 512) | 58 vs 56 right; 0.931x tokens; model opened a block itself 2 times in 82 rows | mip-research#12, "Base vs Base + MIP + Sandbox" |
| 36 reasoning rows (24 Base misses + 12 Base right), seed 2 | 10 paired rows | `--inline-calc` vs control | 2 vs 5 right; dropped | mip-research#12, "Round 1 verdict" |

### 4B bf16 · vLLM · A100: Qwen3.5-4B, tir4b on vLLM 0.33, Colab A100 40 GB, 20,000-token cap

| Set | n | Arms | Result | Source |
|---|---|---|---|---|
| `lb1-rows`: 32 LiveBench math + 16 AIME/SMC (`livebench.py`, `contest_math.py`) | 48, T 0.6, seed 2 | ctrl / ctrlb (repeat) / inline / logit8 / inline + `--suppress-recheck 60` | right 21 / 25 / 21 / 19 / 19; re-check word within 300 chars after a value 38.5 / 34.5 / 47.2 / 37.6 / 16.1 %; inline - ctrlb +12.7 points [+7.6, +17.0] [^cap20k] | Strata-xeno#298, "ctrlb ... is in" and "inline + hold-down" |

### 4B bf16 GGUF · llama.cpp · 5060 Ti: Qwen3.5-4B, tir4b on llama-server, this PC's RTX 5060 Ti (bf16 GGUF, 16 slots)

| Set | n | Arms | Result | Source |
|---|---|---|---|---|
| DeepMind arithmetic (Qwenputer's 160 rows: add_or_sub_big, div_big, mul_big, mul_div_multiple_longer, 40 each, seed 0) | 160, greedy, no thinking, 4,096 cap, system "Do every arithmetic step exactly." | base / arithmetic mode (pc9: `--whole-hint --whole-plain --hand-off --question-value` with the fraction close) / ablation: whole step only, no hand-off or question value | right 120 / **157** / 138 (base and pc9 by the exact scorer, ERRATA MR-42; 118 / 156 by the run's rule); tokens vs base 1.00 / **0.05** / 0.11 [^dm160] | Strata-xeno#298, "pc9: 156/160"; mip-research#12, "PC run: whole-plain vs base" |
| Same 160, question reader offline | 160 | `question_read.py` | 160/160 equal to gold's exact value | Strata-xeno#298, "Catch point 1" |


### 4B NVFP4 W4A8 · llama.cpp · PC layer (RTX 5060 Ti + RTX 4070 SUPER)

**4B NVFP4 W4A8 · llama.cpp · PC layer** only: AxionML/Qwen3.5-4B-NVFP4 as GGUF, llama.cpp `1deefcca3` built for sm_89 so both cards multiply
with q8_1 activations (greedy tokens identical on both cards, 3 questions x 400 tokens), `-c 262144 -np 4 -kvu -fa on`, KV q8_0,
T 0.6, seed 1, 2 samples (round 9; from round 10 `--no-cache-idle-slots` and a slot for every answer in flight, see the speed note below). Each card runs both arms on its own half of the rows, so a pair is always one card. Runner
`scripts/pc/pc_round9.sh`; the API reader follows each arm. Not comparable with the A100 tables above: NVFP4 loops more.

**Speed of the PC layer** (2026-11-11, `scripts/pc/np_sweep.sh`, 9 DeepMind dev rows x 4 samples, General + control, 10 minutes per
point, tok/s from the server log): with `--no-cache-idle-slots`, total decode grows with the slots while each answer slows.

| Card | `-np 4` | `-np 6` | `-np 8` |
|---|---|---|---|
| RTX 4070 SUPER | 132 tok/s total, 38.5 per slot | 159, 31.3 | not run |
| RTX 5060 Ti | 124, 37.4 | 144, 28.8 | 154, 22.6 |

A run whose length is set by a few long answers wants fewer slots; one of many short answers wants more. Before the fix the same
card fell to 6-14 tok/s over a run (llama-server cleared idle slots on every new task under `-kvu`; [round 10 plan](plans/2026-11-10-round9-fixes.md#round-10-as-it-runs-2026-11-11)).
Round 9's timings ran with that default (2,068 of 2,293 slot picks by LRU in the smoke, 7-17 % in round 9's own logs), so they are
not a guide to a round's length now.[^np4cpu]

**Under `-kvu`, `-c` is one KV pool for every slot, not a window per answer** (2026-11-13). Every answer in flight has to fit in it
together; when it fills, the server answers the requests in flight with "Context size has been exceeded" (HTTP 500). tir4b waits 30 s
and sends the request again, up to an hour (`post_waiting`, `3e4afee`); before that the arm's process ended (round 10's short run lost
all three arms on the RTX 4070 SUPER, pool 196,608 with 9 answers in flight, and resumed them from their records).
The token channel's `miss1` run hit it with 12 long answers in flight on 262,144 (one at 84k tokens, minute 47). Each answer keeps its
full 262,144 tokens either way: tir4b caps an answer there (`CONTEXT`) and the server reports `n_ctx_slot = 262144` with a bigger pool.
On the RTX 5060 Ti (4B NVFP4 W4A8, KV q8_0, np 13) a pool costs about 21.5 KB a token: 393,216 loads at 12.4 GB, 524,288 at 15.2 GB of
16.3. Size the pool and the answers in flight together: long answers want a bigger pool or fewer in flight.

**Server flags** (2026-11-11, `scripts/pc/flag_test.sh`, `-np 4`, same rows and arms, 8 minutes each, both cards run at once):

| Config (on top of `--no-cache-idle-slots`) | RTX 4070 SUPER | RTX 5060 Ti |
|---|---|---|
| base | 111 tok/s total, 33.7 per slot | 129, 39.1 |
| `-cram 0 --prio 2` | **139, 40.8** | **146, 42.4** |
| + `--backend-sampling` | 85, 27.0 | 85, 29.2 |
| + `--spec-type draft-mtp --spec-draft-n-max 2` | 92, 32.6 | 90, 32.6 |
| + `--spec-type draft-mtp,ngram-mod` | 88, 31.1 | 88, 30.3 |

`-cram 0 --prio 2` came out faster on both cards and frees the RAM prompt cache (8 GB per server by default); it is in the launchers
as a proposal. One 8-minute window per config with both cards busy is noisy: the 4070's base here (111) sat 16 % under the same
config in the sweep (132), so the gain is not confirmed until an ABBA run.[^flagnoise]
The MTP drafter (Qwen3.5's own head) passes `scripts/pc/spec_probe.py` (24 stopped requests, 0 tokens past a stop) and its drafts are
accepted 77-84 %, yet it read a third slower here (unconfirmed: whether the log's token count includes accepted drafts is
not yet checked against the reply's tokens): tir4b stops the server every ~18 tokens, so each request drafts only a few tokens
(4-8 accepted per request), while every step of a hybrid model pays the recurrent-state checkpoint, and four slots leave the GPU
little idle time to fill. Untested: one answer at a time, or a run that stops less often.

[^flagnoise]: The 5060 Ti's two windows for base and `-cram 0 --prio 2` held 1,222 and 800 requests: the rows in flight differed.

[^np4cpu]: The `-np 4` points ran partly while an 8-process replay used the CPU (llama-server raised to AboveNormal a few minutes in);
    they may be a little low.

| Set | n | Arms | Result | Source |
|---|---|---|---|---|
| frozen9 (8 DeepMind modules x 10 + MATH-500 level 5 x 40, seed 2, excluding the 204 ids seen before), round 9 | 240 pairs | General Style + closers (`--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress --loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768`) vs control | rule **215 vs 161**, API reader **216 vs 161**; General alone right 59, control alone 5 (sign test p = 9e-13); 3 of General's boxed a rounded decimal of a gold with no finite decimal, scored wrong with a note (MR-51) (`-1.9886`, `-1.9887` for `-73388/36903`; `0.00456226` for `5647/1237763`); the 8 moved pairs (a3, 4070) 8 vs 4; first count on 232 pairs by the older rule 204 vs 157 (half A 97 vs 78 of 112, half B 107 vs 79 of 120); when control was cut by the loop check, General right 51 of 68; tokens 3.45 M vs 3.42 M [^r9b] | mip-research#19, round 9 on the PC layer |

#### Bed 4: each mechanism at its point, and the best config (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, 2026-11-29/30)

The testing line of 2026-11-29 (`AGENTS.md`, "The direction of testing"): a control first pass per set; every question split by
sha256(id) before reading (first hex digit 0-7 the arm half, 8-f the final half); each arm paired with its reference (control, or
`stack` for an arm on the stack) on the same card, rows and seeds; pass = a lead of at least 2 and a one-sided sign test p < 0.05
under the rule and the API reader both; stop = more right answers turned wrong than fixed. The best config is chosen from the arm
half only (plan, 12:40 rule) and confirmed on the final half and on fresh-1127. Sampled T 0.6, 2 seeds, full context; reader rerun
to 0 HTTP errors on every arm; MATH golds rebuilt after MR-56. Counts are answers (questions x 2 seeds). Records in
[`results/bed4/live/`](../results/bed4/live/); the plan with every decision: [master plan](plans/2026-11-25-math-master-plan.md),
bed 4 section.

**Best config: `stack`** (`smoke_l4.BEST_STACK`; `results/bed4/live/best-config.json`). On the arm half it beats control; neither
`bx-best` nor `final` (the stack + `--system-route`) beats it, so nothing is added.

| Stage (half) | Card | Rows | Against | Right (rule / reader) | Arm only / reference only (rule; reader) | Passes |
|---|---|---|---|---|---|---|
| W6-MATH (arm) | 5060 Ti | FP-c: 50 MATH-500 L3-4 q | control 75 / 75 of 100 | `stack` 96 / 96; `bx-best` 96 / 96 | `stack` +21 / -0; `bx-best` +22 / -1 | both |
| W4b (arm) | 5060 Ti | FP-b `linear_1d` + FP-a `mixed_longer`: 46 q | control (first pass) | `stack` 92 / 92 of 92 | +9 / -0 (p 0.002) | yes |
| W6-FP-e (arm) | 4070 SUPER | FP-e `gcd_composed` + `div_remainder_composed`: 30 q | control (first pass) | `stack` 60 / 60; `bx-best` 60 / 60 | +4 / -0 each (p 0.0625) | no (no room) |
| Option A (stored misses) | both cards, one half each | 18 q the plain model missed on record | control 14 / 14 of 36 | `stack` 29 / 31 | +16 / -1; +18 / -1 | finds only (development rows) |
| `bx-best` vs `stack` (arm) | 5060 Ti / 4070 SUPER | W6-MATH; W6-FP-e | `stack` | — | +2 / -2; 0 / 0 | no |
| `final` (route) vs `stack` (arm) | 5060 Ti | W4b `bx-route` rows: 37 q | control right on every pair | 73 / 73 of 73 | 0 / 0 | no room |
| Final: `mul_div_longer` | 4070 SUPER | FP-a: 23 q | control (first pass) | `stack` 44; `final` 46; `bx-best` 45 of 46 | `stack` +10 / -1 (p 0.006) | yes |
| Final: FP-e | 4070 SUPER | 30 q | control (first pass) | all three 60 / 60 | +6 / -0 each (p 0.016) | yes |
| Final: FP-a + FP-b | 5060 Ti | `linear_1d` + `mixed_longer`: 54 q | control (first pass) | `stack` 107; `final` 108; `bx-best` 108 of 108 | `stack` +9 / -1 (p 0.011) | yes |
| Final: FP-c + FP-d | 4070 SUPER | 47 MATH L3-4 + 13 DeepMind (`simplify_surd`, `swr_p_sequence`) q | fresh control 91 / 97 of 120 | `stack` 111 / 117; `final` 109 / 115; `bx-best` 110 / 116 | `stack` +20 / -0 | yes |
| Final: fresh-1127 half b | 4070 SUPER | 30 q never seen (10 MATH L1-4, 20 DeepMind) | fresh control 55 / 56 of 60 | `stack` 58 / 60; `final` 59 / 60; `bx-best` 58 / 60 | `stack` +4 / -0 by the reader (p 0.06); control leaves 4 missed answers, under the 5 a pass needs[^fresh1127fault] | no room in the half alone |
| Final: fresh-1127 half a | 4070 SUPER | 30 q (10 MATH L1-4, 20 DeepMind) | fresh control 53 / 53 of 60 | `stack` 60 / 60; `final` 59 / 59; `bx-best` 58 / 58 | `stack` +7 / -0 (p 0.008) | yes |
| **Final: fresh-1127 whole**[^fresh1127fault] | 4070 SUPER | 60 q never seen, each pair against its half's control | fresh control 108 / 109 of 120 | **`stack` 118 / 120**; `final` 118 / 119; `bx-best` 116 / 118 | **`stack` +11 / -0 by the reader (p 0.0005), +11 / -1 by the rule (p 0.003)** | **yes** |

**The mechanisms on the stack (W5, `div_big`)**, each against a paired `stack` (no `st-*` arm is a best-config candidate; they are
measured apart). 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti): 168 unseen `div_big` arm-half questions x 2 seeds = 336
pairs in four runs (W5, W5b, W5c in two halves), each arm against its own run's `stack`, read as fixed before W5c's first token.
`stack` is right 301 / 336 by the rule and 314 by the reader, its 22 answers the reader calls wrong on 18 distinct questions. Gate 3
passes on every arm of every run (every steered value checked is right), every answer ends in a stop, reader errors 0.

| Arm (168 q x 2) | What it adds | Rule | Reader | Distinct q (reader) | Tokens vs `stack` | Result |
|---|---|---|---|---|---|---|
| **`st-closing-line`** | the question's computed line before a loop close | **+13 / -2 (p 0.004)** | **+14 / -3 (p 0.006)** | +12 / -3 | x1.05 (95 % 0.91-1.22) | **passes** |
| **`st-relation-put`** | the value put on a relation line | **+13 / -5 (p 0.048)** | **+14 / -5 (p 0.032)** | +13 / -4 | x1.04 (0.89-1.21) | **passes**[^w5rp] |
| `st-suppress-wrong` | a known-wrong value's tokens lowered at an `=` | +8 / -6 | +12 / -6 (p 0.12) | +10 / -6 | x1.22 (1.07-1.39) | not shown at n = 168 q; not stopped |

By answer class (reader): `stack` right 302 / 309 guided by software and 12 / 27 the model's own; the wins are 9 guided + 5 own (`st-closing-line`), 8 + 6 (`st-relation-put`), 7 + 5 (`st-suppress-wrong`). Most of the reader's wins are answers that box the exact fraction or mixed number where `stack` boxed a decimal cut at 9-16 places,
left open (`...`) or the integer part. The same seed does not keep one path across arms on this server: every pair parts at a median of
about 90-106 tokens, and in none of the 17-19 discordant pairs per arm did the arm's own act come before that point, so a lead reads the
config in aggregate, not one answer the act changed.[^w5part] Tokens: `st-closing-line` and `st-relation-put` spend the same as `stack`
within noise; `st-suppress-wrong` spends 22 % more (183 pairs more, 129 fewer, p 0.003), +226 k of it in the 80 answers where it acted
and +426 k in answers where it never acted, so the extra is not only its act's (`scripts/pc/bed4_tokens.py`). Record:
`results/bed4/live/w5-final-5060.json`.

`st-factor-fact` (the factor fact put where the model runs a trial division) acts on 3 of the questions `stack` missed in a replay over
514 arm-half answers, so it was measured apart by a fork test at the act (4070 SUPER; fork at the act, the stack's flags without the
channel): 16 prefixes of stored `stack` answers x 4 samples, `treat` (the fact put, sympy-checked) against `base` (the same prefix
without it). The fact landed in 64 of 64 `treat` continuations and in none of `base`. Rule +3 / -3, reader +3 / -2 (p 0.5), right
55 vs 54 of 64: not stopped, not shown at this n; `treat` used 13 % fewer tokens after the cut (1.01 M vs 1.16 M), every answer a
stop finish in both arms.[^fffork]

Stopped by the stop rule on the arm half: `bx-vcc` (+3 / -10 on `mul_div_longer`) and `bx-wp-check` (+2 / -5).

**The confirmation of `stack` + `--closing-line` + `--relation-put` (2026-12-01, read once as fixed before any row was drawn):** 84 new final-half `div_big` questions x 2 seeds against `stack` on the RTX 5060 Ti: rule +6 / -6 (p 0.61), reader +5 / -5 (p 0.62), 149 / 168 and 160 / 168 for both arms; does not pass. Two questions (207, 6903) win in one seed and lose in the other. Tokens 1,632,172 against 1,727,406 (x0.945, 95 % 0.78-1.17): the answers past 50,000 tokens (`stack` 8, the candidate 3) carry the difference; both-right pairs differ by a median of 19. fresh-1201 (50 unseen questions, 10 MATH-500 L1-2 and 40 DeepMind, x 2; 36 questions on the RTX 4070 SUPER, 14 on the RTX 5060 Ti, pairs within a card): 100 / 100 for both, no pair apart, tokens x0.966 (0.84-1.12). Not stopped. **`stack` stays the best config.** Parting and act (measured): of the 10 reader-discordant pairs on `div_big`, the candidate's own act (a closing line or a relation value) sits at or before the point where the two texts part in 1 (a win); the other 9 part first (30 to 344 tokens; concordant median 86), so the 5 / 5 is path noise. The act fired in 94 of 168 answers; tokens -67,830 where it fired, -27,490 where it did not. Rule against reader: 11 answers per arm the rule scores wrong and the reader right, each boxing a mixed number, two equal forms or a decimal ended with `...` (T14). Reader 0 HTTP errors; gate 3 PASS on `div_big`; on fresh-1201 `gate3_values.py` flagged 10 values, each recomputed by hand and right (9 trigonometric values at degrees the checker misreads, one product); runs at bc8992d, 59a0a31 and 8b76976 with tools, scripts and third_party identical; record `results/bed4/confirm-1201/confirm-read.json`.

[^w5rp]: The three arms share one `stack` draw: 4 reader wins and 1 loss are the same pair in all three. Without those keys the reader
gives `st-closing-line` +10 / -2, `st-relation-put` +10 / -4 (p 0.09), `st-suppress-wrong` +8 / -5. `st-relation-put`'s rule result
rests on one pair (+12 / -5 is p 0.07). Arm against arm, `st-closing-line` against `st-relation-put` is +11 / -9 by the reader. This
was the third look at these arms (W5, W5 + W5b, then all), each extension fixed before its tokens.

[^w5part]: Counted with each arm's own event (`closing line`; `steered value` with `what` `relation value ...` or `suppress wrong`):
the act sits at or before the parting point in 0, 1 and 4 of 336 pairs and in none of the discordant ones. The W5 + W5b parting read
of 2026-11-30 counted by event kind only and could not see the last two arms' acts (ERRATA MR-57).

[^fffork]: `base` stopped twice (an HTTP 500 the harness resent with the same seed; then a full KV pool at 8 answers in flight) and
    was resumed with its finished answers kept (`scripts/pc/fork_resume.py`); the 11 answers in flight at a stop were drawn again.
    Without them: reader +2 / -2 of 53 pairs. The 2 prefixes from missed answers (8 pairs) are a slice only: right 2 vs 1. Record
    `results/bed4/live/ff-fork-4070.json`.

[^fresh1127fault]: The first run of fresh-1127 used row files whose DeepMind neutral line held a backspace where `\b` of `\boxed`
    was meant (40 of 60 questions; MATH intact). The model copied the broken line and the rule could not see its box, so that run
    is a disclosed record only, not a result: half b was stopped unread; both halves run again on repaired rows (master plan,
    2026-11-30 08:40). Half a was read once under the fault, so its rerun a2 repeats a measurement already seen; half b alone is the one
    never-read measurement (`stack` +4 / -0). The whole-set reading was fixed after half b was read and before a2 was read.

### Modules on the PC layer: Tools, the Python mini-sandbox, Search (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, 2026-12-02/05)

The modules other than MIP-Math and MIP-Antiloop, under their own plan
([modules master plan](plans/2026-12-02-modules-master-plan.md)) and the testing line of 2026-11-29: a control first pass on a bed
chosen for the module's point, every question hash-split before reading (the rows below are arm-half rows, except where a row names a
final half or a fresh set: Tools TL-gap on B1's final half and on a fresh set, PY4 (c) on 40 final-half py2gen questions, SE3 (a) on the
final half's and on a fresh set's own-article tier; every other row is the arm half; the PY4e final half's fork stage is read, a stop condition fired), then
each arm against its reference. Sampled T 0.6, 2 seeds, full context, the rule and the API reader on every written answer. Counts are
answers (questions x 2 seeds) with their distinct questions. Ids and counts only in `results/`; no gold or answer text.

**MIP-Tools / MCP Adapter: control's first pass (TL3).** RTX 5060 Ti, tir4b at `2afd840`, control (record only), 120 generated B1
questions (L lookup 40, M multi-step 30, C calculation 25, N no tool needed 25) with the row's tools (`lookup`, `calc`, answered by
`tools/igc/tool_dispatch.py`), and the same C and N questions with no tools. Record
[`results/tools-b1/tl3-pass.json`](../results/tools-b1/tl3-pass.json) (+ [`tl3-pass-stop.json`](../results/tools-b1/tl3-pass-stop.json)).

| Arm | Answers (q) | Right: rule / reader / corrected | Finishes | Tokens (model, finished answers) |
|---|---|---|---|---|
| Tools offered, all families | 240 (120) | **232 / 232 / 232** (118 q right on a seed, 114 on both) | stop 233, stuck 1, not finished (KV pool full) 6 in 5 q[^tl3stop] | L 17,609, M 41,506, C 61,963, N 25,827 |
| by family: L / M / C / N | 80 / 60 / 50 / 50 | 79 / 54 / 50 / 49 | | |
| No tools, C and N | 100 (50) | 89 / 89 / 89 (C 47, N 42) | stop 89, stuck 11 (10 q) | C 256,916, N 86,421 |

- **Paired on C + N** (100 pairs, 50 q): tools alone right 11 (10 q), no tools alone right 1 (1 q);
  one-sided sign p = 0.0032, rule and reader both. Every tools-only pair is a no-tools answer that stuck; the one no-tools-only pair
  (`B1-N-014#0`) is a tools answer that never finished, 279 rounds of one identical `calc` call. Median tokens where both stopped:
  C 456 against 3,785, N 390 against 660.
- **Answer class** (finished tools-arm answers, TL5's rule: the final value equals a dispatched `ok` result): guided by software
  (tool) 192, the model's own 42.
- **Where the calls are:** 449 calls in 212 answers (115 q), **0 in the thinking, 449 after `</think>`**. F1 (a needed call not
  made) 0; F2 (a wrong final that differs from an exact result) 0; F3 1 schema-invalid call (1 q), 0 grammar failures; 28 `lookup`
  misses by a miscopied name in 5 answers (5 q). The six unfinished answers are runs of call rounds after `</think>`: five repeat one
  identical `calc` call 278-882 times, one retries `lookup` on spellings of one name. That is the reach of the repeat guard (next up).
- **MIP-Syntax's reach on TL3** (all 240 answers, the six unfinished included; [`sy-reach-tl3.json`](../results/tools-b1/sy-reach-tl3.json)):
  3,871 calls, all after `</think>`: 0 fail the grammar, 1 breaks its schema (1 answer not right, 1 q, M: its 11th of 24 calls, after
  9 tool errors), 3 cut at the stop. No room for Syntax on this set; it is measured on its own beds (SY6)[^tllivelock].
- Tool text in the prompt: 389 tokens per row with both tools ([`f4-tokens.json`](../results/tools-b1/f4-tokens.json)).

**MIP-Tools: the tool-livelock read + MIP-Antiloop (TL-gap), against a fresh control.** 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer,
RTX 5060 Ti, tir4b frozen ef162ce (the final-half and fresh-set rows: frozen 859c79c, as each row says), T 0.6, full context, the rule and the API reader on every answer; ids and counts only. The arm: the
loop checks read at every `</tool_call>`, the livelock cut, `--answer-close`'s cue (modules plan, TL-gap).

| Bed | Answers (q) | Right: rule / reader (corrected) | Pairs, one side alone right | Stuck | Tokens |
|---|---|---|---|---|---|
| Whole TL3 bed, 120 q x 2 seeds ([`tlgap-wholebed.json`](../results/tools-b1/tlgap-wholebed.json)) | 240 (120) per arm | arm 236 / 236 vs control 231 / 232 | rule 6 vs 1 (p 0.0625), corrected 5 vs 1 (p 0.109): **not passed** | 0 vs 8 (5 tool livelocks, 3 thinking-loop) | 173,024 vs 160,912 (+7.5 %: the touched loss +10,309, path noise in untouched pairs +8,033) |
| The misses: the 9 q with a stuck answer in that control or unfinished in TL3, 8 seeds, fresh control ([`tlgap-misses.json`](../results/tools-b1/tlgap-misses.json)) | 72 (9) per arm | arm 57 / 57 vs control 45 / 47 (all 8 samples) | samples 2-7 (stated before the run; 0-1 reuse the whole-bed seeds): **rule 12 vs 0 (p 0.00024), reader 10 vs 0 (p 0.001), 5 q: passed** | **0 vs 25** | 132,958 vs 149,392 (-11 %; 12 in flight, paired by (id, sample) seed, not token-paired) |
| The misses, **replication · LANTA A100** (4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100, job 6810877, same rows, seeds, flags and client tree ef162ce; [record](../results/lanta/replication-2026-12-16/README.md#result-a4-tools-tl-gap-misses-2026-12-16), [`a4-tlmiss-result.json`](../results/lanta/replication-2026-12-16/a4-tlmiss-result.json), [`a4-tlmiss-parting.json`](../results/lanta/replication-2026-12-16/a4-tlmiss-parting.json)) | 72 (9) per arm | arm 56 vs control 48 rule (all 8 samples); samples 2-7: 42 vs 36 rule, 42 vs 37 corrected (PC 43 vs 31) | samples 2-7: rule 8 vs 2 (p 0.055), reader 7 vs 2 (p 0.090), 4 q vs 2 q: **same direction** (the committed criterion); the 2 control-only answers part from control at tokens 31 and 2 (every pair parts before any act can fire, so the parting test does not discriminate on this bed), the arm's acts come later on the parted path (touched losses, no value put) | 0 vs 22 | 178,844 vs 147,809 (+21 %; window +29 %, paired median -12; the 19 acted pairs +39,203, the 35 untouched -7,099; B1-M-033#2, both wrong, +22,426 alone) |
| Final half (confirmation): the 18 q where a control of B1's final half (240 q x 2 seeds, 480 answers, 451 / 453 right) left a stuck answer (24), 8 seeds, fresh control, frozen 859c79c with the L10 fix ([`tlfinal-confirm.json`](../results/tools-b1/tlfinal-confirm.json)) | 144 (18) per arm | arm 102 / 104 vs control 78 / 79 (all 8 samples); 75 / 77 vs 57 / 58 (samples 2-7) | samples 2-7 (stated before the run; 0-1 reuse stage 1's seeds): **rule 20 vs 2 (p 6.1e-5), reader and corrected 20 vs 1 (p 1.0e-5), 9 q: passed** | **0 vs 55** (25 tool livelocks, 30 thinking-loop; 16 q) | 418,053 vs 333,793 (+25 %; samples 2-7 +13.7 %: control's stuck answers cut short, the arm writes on; B1-M-042#0 alone +78,073) |
| Trade-off on right answers: 40 final-half q that stage 1's control got right on both seeds (of 218; sha256 `tlfinal-right-1204:` + id, first 40; L 14, M 8, C 7, N 11), the arm x 2 seeds, same seeds as stage 1, frozen 859c79c, RTX 5060 Ti ([`tlfinal-confirm.json`](../results/tools-b1/tlfinal-confirm.json), `trade_off_right40`) | 80 (40), arm only | right 80 / 80 rule and reader | right -> wrong **0** of 80: **passed on the sample** (acts: 1 livelock read + answer close, 2 loop closes, all on right answers; first attempt: 159 of 160 answers right-and-finished across the two attempts (79/80 then 80/80); in the first attempt 1 answer never finished (~30 min, then llama-server `CUDA error: out of memory` while C: was full), its id and cause open) | stop 80 of 80 | 43,664 (longest 7,040) |
| Trade-off on right answers, 8-seed stage: the same 40 q, control and arm both fresh x 8 seeds (`fp-tlfright8-control`, `fp-tlfright8-antiloop`, frozen 859c79c, RTX 5060 Ti; computed from records and verdicts; [`tlfinal-confirm.json`](../results/tools-b1/tlfinal-confirm.json), `trade_off_right40.eight_seed`) | 320 (40) per arm | arm 320 / 320 vs control 316 / 320 rule; reader 320 / 320 vs 317 (differs 2, no verdict 1) | right -> wrong **0**; pairs of samples 2-7 rule 3 vs 0 (p 0.125), reader 3 vs 0; acts: livelock 1 + answer close 1, no touched answer wrong; control wrong B1-M-039#0, #3, #7, B1-N-013#2: **the trade-off holds (0 right -> wrong in 400 arm answers)** | arm stop 320, stuck 0; control stop 317, stuck 3 | arm 139,014; control 148,801 (longest B1-C-086 ~5.7k both; the ~30-min answer did not recur) |
| Fresh set, whole bed (stages 1 + 1b): 240 new q drawn from B1's generator (B1F; L 80, M 60, C 50, N 50; overlap 0 with every earlier key), control and arm both fresh x 2 seeds; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen 859c79c ([`tlfresh-wholebed.json`](../results/tools-b1/tlfresh-wholebed.json)) | 480 (240) per arm | arm 474 / 474 vs control 464 / 464 | **rule and reader 12 vs 2 (10 q vs 2 q, p 0.0065): passed**; all 12 gains are answers control left stuck; both losses untouched (path noise) | **0 vs 14** (12 q) | 378,873 vs 310,259 (+22.1 %: one answer, B1F-L-048#1, 71,664 vs 4,194; without it +0.4 %)[^tlfreshnr] |
| Fresh set, stage 2 (its misses): the 12 q where stage 1's control left a stuck answer, x 8 seeds, both fresh; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen 859c79c, stamp ae87e13 (`tlfresh-wholebed.json`, `stage2`) | 96 (12) per arm | arm 72 / 74 vs control 57 / 61 (all 8 samples); 53 / 55 vs 41 / 45 (samples 2-7); corrected = reader | samples 2-7 (stated before the run): **rule 12 vs 0 (p 0.00024), reader and corrected 10 vs 0 (p 0.00098), 6 q: passed**; touched gains 2, touched losses 0 | **0 vs 22** (10 tool livelocks, 12 thinking-loop; 9 q) | samples 2-7 181,930 vs 133,294 (+36.5 %: +56,951 in 18 acted arm answers where control finished, mostly B1F-L-055 and B1F-M-060; control's stuck pairs net -9,551; untouched finished pairs +1,236) |
| Fresh set, stage 3 (trade-off on right answers): 40 q control got right on both seeds of stage 1 (of 227; sha256 `tlfresh-right-1204:` + id; L 12, M 10, C 10, N 8), control and arm both fresh x 8 seeds; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen 859c79c, stamp ae87e13 (`tlfresh-wholebed.json`, `stage3`) | 320 (40) per arm | arm 320 / 320 vs control 315 / 316 (corrected = reader; the 1 disagreement is an unboxed scorer row) | right -> wrong **0** over all 8 samples; pairs of samples 2-7 3 vs 0 (p 0.125); acts on 7 arm answers (3 q: 6 livelock reads + answer close, 7 loop closes in 4), all 7 right: **passed** | arm stop 320, stuck 0; control stop 316, stuck 4 | arm 191,968; control 187,540 (+2.4 %: +3,807 in the 7 acted answers, +621 in the 313 unacted) |

- **Where the act is:** of the gains on the misses 6 carry an act, 0 losses carry one. On the whole bed 3 of 6 gains carry it, and the
  one loss (B1-M-022#0, the 8-round branch, [failures](failures.md) L10) does.
- **The room:** the act's room is a stuck answer, and over the 120 q only these 9 q left one in control or TL3; the whole-bed
  read at 2 seeds spreads that room over 120 q. Both rows stand, neither replaces the other.
- **The final half (testing line, step 5):** confirmed on its misses. Touched pairs (the arm's answer carries an act) 4 gains (rule) / 5
  (reader) against 1 loss (B1-M-042#7, livelock then answer close, wrong): the stop rule is not met. Of the 20 gains 18 / 19 are
  pairs where control's draw livelocked and ended stuck, 14 of them with no livelock in the arm's draw (livelocks move with the draw).
  Every act over the 8 samples: 33 livelock reads, all at 20 rounds, all ended by the answer close with 0 calls after (15 right, 18
  wrong); 1,064 loop closes in 40 answers (8 right, 32 wrong); 22 answer rewinds in 11 answers (0 right).
- **The fresh set (testing line, step 5):** passed every stage: the whole bed (1 + 1b), its misses (stage 2) and the trade-off on
  right answers (stage 3, 0 right -> wrong in 320 arm answers). With the final half's 8-seed trade-off above, TL-gap is confirmed on
  the final half and on a fresh set.

**The Python mini-sandbox (PY1-PY4).** The bed (PY2, [`py2-bed.json`](../results/modules-1201/py2-bed.json)): 160 arm-half
questions, 40 CRUXEval-O rows with the most executed steps and 120 generated programs (lists, dicts, strings, integer arithmetic,
nesting 1-3), each asking for the output of a given program. **Every question of this bed is one fixed computation (the question's
own program), so the bed measures software answering**: the box runs the program; that is what (c) does.

| Stage | Kind | Build, card | Result | Record |
|---|---|---|---|---|
| PY1, the oracle | software only (CPython 3.11.9 in the AppContainer box), no model | none | CRUXEval-O arm half: the box's value equals the gold on **403 of 403** rows (pilot 20 of 20), 0 refused, 0 differ; executed steps median 5, p90 24, max 625 | [`py1-oracle.json`](../results/modules-1201/py1-oracle.json) |
| PY3, control's first pass | the reference | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER, tir4b `2afd840` | 320 answers (160 q): rule **226**, reader 223 (3 stopped answers got no verdict; the rule's strict check agrees on them), corrected 226; stop 250, stuck 70 (49 q); 59 q with a miss, 35 with no right answer on either seed; CRUXEval 60 of 80, generated 166 of 240 (nesting 1 / 2 / 3: 78 / 63 / 25 of 80 / 76 / 84); 2,672,047 tokens, median 7,020 | [`py3-pass.json`](../results/modules-1201/py3-pass.json) |
| PY4, replay gate | a check of software's values on stored answers, not a gain | PY3's records replayed on CPU | box value equal to the gold on 200 of 200 rows (PY3's 160 and 40 held-out pilot rows). (a) the check: 209 closes and 24 step backs on PY3, 40 closes and 6 step backs on the 60 held-out answers (40 q); (b) the steer: the same step backs plus 16 + 4 past the act; every value right, 0 off the box record; the hand read of the 17 lines past the act on PY3 found 1 misread (a value one of the question's examples gives), no longer read (that rule written from that answer); (c) the answer: 200 of 200 allowed by the trust gate, 200 written right by the rule. The reader rules were written from PY3's answers, so the held-out 60 answers are the clean check | [`py4-replay.json`](../results/modules-1201/py4-replay.json) at `92551db` |
| **PY4 (c), live** | the system's result on this bed | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER, tir4b `72569f4` (stamp `q3-stamp-72569f4.json`), the same rows and seeds as PY3 | **320 of 320 right** (rule, reader, corrected) against control's 226 (reader 223); every question right on both seeds, so the 59 q with a miss in control are 59 q gained, 0 lost; class: written by software (`software_computation`) 320; 0 wrong values written; box ok 160 of 160, 0 refused, 0 seeds disagreeing; **320 tokens against 2,672,047** (the thinking closed at token 0); 2.0-2.2 min a chunk of 40 q with the server's start | [`py4c-pass.json`](../results/modules-1201/py4c-pass.json) |
| **PY4 (c), confirmation on the final half** | the system's result on a fresh half | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER, frozen tree run-859c79c (stamp ae87e13), LIVE 6, -c 262144, 2 samples, T 0.6; 40 py2gen final-half questions (hash 8-f, never read before), 2 samples; py2gen only, CRUXEval's final half has no rows yet | **80 of 80 right** (rule, reader) against control's 54 of 80 (reader 54, 15 stuck with no reply); pairs 26 arm-only vs 0, p 1.5e-8, rule and reader: **confirmed**; class: written by software (`software_computation`) 80; 0 wrong values written; finishes stop 80 against control's stop 65 / stuck 15; control tokens 745,666 | [`py4c-final-confirm.json`](../results/modules-1201/py4c-final-confirm.json) |
| PY4 (a), fork test of the close | the act at its point, from PY3's stored prefixes (a fork test, not a paired run) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER, frozen run-5c8ba36, 2 seeds a fork | **stuck group** (14 forks, 14 q, 28 answers): the close right 28 (rule = reader) against none's 18; the close alone right 10 (7 q) vs 0, p 0.00098; continuation tokens 1,773 against none's 128,040 (none's 18 are its own draw from prefixes whose stored answers ended stuck). **Right group** (195 forks, 115 q, 390 answers): 390 right, **0 turned wrong**; continuation tokens 15,832 against 471,893 stored tokens after the cut. Class: the model's own (the close a touch)[^py4a01] | [`py4a-fork.json`](../results/modules-1201/py4a-fork.json) |
| **PY4 (a), live, chunk 01, fixed tree** (read 2026-12-03; **development rows for (a)**: S21 and S22 were found and rerun on it, so not the measurement; chunks 02-04 are, next row) | the system's result on this bed: `--code-check` against PY3's control, chunk 01, paired per (question, seed) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER, tir4b `ef162ce` (stamp `389ac91`), 40 q x 2 seeds, T 0.6 | right by rule and reader **63 / 63 against 53 / 53**; pairs **14 vs 4, p 0.0154** (rule and reader); 10 of the 14 arm wins follow an act (6 closed, 4 step back), 4 untouched (path noise); of control's 4 wins 1 was touched. **47 closes, all on the box value (47 of 47), the reply equal to the closed value 47 of 47, all ended right; 9 step backs, every steered value the box value, 5 ended right, 4 ended wrong with the right value steered (the model reverted)**; misreads 0, values off the box 0. Tokens 604,621 against 687,386 (**-82,765**; totals, another commit, not token-paired; the closes about -124k); stuck 13 against 23. Class: the model's own 75 (58 right), guided by software 5 (5 right) | [`py4a-live-chunk01.json`](../results/modules-1201/py4a-live-chunk01.json) |
| **PY4 (a), live, chunks 02-04: the measurement, not passed** (read 2026-12-04) | the system's result on this bed: `--code-check` against PY3's control, chunks 02-04, paired per (question, seed) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER, tir4b `ef162ce` (stamp `389ac91`; control `2afd840`), 120 q x 2 seeds, T 0.6 | right by rule and reader **178 / 178 against 173 / 173** (rule and reader agree on every row); pairs **14 (12 q) vs 9 (9 q), lead 5, p 0.2024**: the pass rule (lead >= 2, p < 0.05) does not hold. No stop condition: one act at most per answer, every closed and steered value the box value, every closed reply the closed value, touched losses 2 against gains 12. By touch: arm-only 11 closed, 1 step back, 2 untouched; control-only 2 step back, 7 untouched. **160 closes, all right by construction; control right on 149, so 11 had room, all 11 turned right. 29 step backs (25 q): 1 win, 2 losses; 23 (20 q) ended wrong with the box value steered (14 replied another value, 9 stuck)**. Tokens 1,574,686 against 1,984,661 (**-409,975**; totals, another commit; closed -438,076, step back +82,754, untouched -54,653); stuck 43 against 47. Class: the model's own 234 (172 right), guided by software 6 (6 right). All four chunks pooled (chunk 01 development rows, not the measurement): 241 against 226 of 320, pairs 28 vs 13, p 0.0138 | [`py4a-live-02-04.json`](../results/modules-1201/py4a-live-02-04.json) |
| PY4d `--code-return`, fork test at the end of turn: **failed** (read 2026-12-04; `--code-return` off) | the act at its point: the stored wrong replies of (a) live chunks 02-04 cut at their last `</think>`, written again with and without the return (a fork test, not a paired run) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER, frozen tree `859c79c` (stamp `ae87e13`), 19 forks in 17 q x 2 seeds = 38 pairs, T 0.6 | right py4a **0 / 38**, py4d **1 / 38** (p 0.5, rule and reader); no stop condition; the reply written again from the same thinking repeats its value (first reply identical in 36 of 38 pairs); 71 returns (17 q): the next reply the same false value 59, another false 5, the box value 1, stuck 6; a return with the box value steered after it reverts as often as one with no act (34 of 39 against 25 of 32); 6 wrong answers ended stuck; continuation tokens 94,840 against 1,909 ([`py4d-fork.json`](../results/modules-1201/py4d-fork.json)) |
| PY4e `--code-ban`, fork test at the end of turn: **first look, development rows, not a pass** (read 2026-12-04) | the act at its point: PY4d's bank (the stored wrong replies of (a) live chunks 02-04 cut at their last `</think>`), with the ban against its reference at the ban's cadence (`py4e-ref`, the ban withheld; a fork test, not a paired run) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER, frozen tree `run-67e0cac` (stamp `ca109f1`), 19 forks in 17 q x 2 seeds = 38 pairs, T 0.6 | **corrected (rule, reader, finish stop) 8 / 38 against 0 / 38, pairs 8 (5 q) vs 0, p 0.0039**; rule 12 v 0 (p 0.0002), reader 10 v 0 (p 0.001), the 4 rule-only answers stuck; no stop condition (0 right turned wrong, 0 of 970 banned spellings the box value, 0 banned tokens taken); bans 349 steps in 24 answers (10 q); the reply with a ban: the box value 8 (5 q), another false value 5 (4 q), stuck 11 (6 q); **cost: finished-wrong turns into stuck**, stop 25 / stuck 13 against 36 / 2, continuation tokens 66,346 against 1,919; 3 of the stuck (2 q, 74-84 bans) loop at the answer slot. **Safety stage (right answers where the ban arms, read 2026-12-04):** 11 forks in 11 q x 2 seeds = 22 pairs, `py4e-ref` 22 / 22 and `py4e` 22 / 22 rule and reader, finish stop 22 both, 0 right turned wrong, 0 stop turned stuck; bans 53 steps in 22 answers, 0 banned tokens taken; the reference's own token in the withheld ban at 0 of 54 steps; continuation tokens 904 against 982 (no harm found, not a gain) | [`py4e-fork.json`](../results/modules-1201/py4e-fork.json), [`py4e-right-bank.json`](../results/modules-1201/py4e-right-bank.json) |
| **PY4e `py4eal`, fork stage on the final half: a stop condition fired, not a pass** (read 2026-12-06) | the act at its point on unread final-half questions: the reference first pass's stop-wrong answers forked at their last `</think>` (room bank) and its right answers where the ban arms (right bank), `py4eal` (ANTILOOP + `--code-check --code-ban`) against `py4eal-ref` (the ban withheld at its cadence), read rules committed before any fork answer | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti (gpu 1), frozen tree run-d15edc5 (stamp 1cbba34), runner d4ddfc7; room 73 forks in 50 q x 2 seeds = 146 pairs, right 15 forks in 14 q = 30 pairs, T 0.6 | **Stop condition fired:** 2 answers (2 q) ended after the answer close (the cue) on a value proved false: the model wrote a tuple without its parentheses in `\boxed{`, a form the set's scorer reads equal to a value proved false and the ban's spelling set does not hold, so no step banned it (0 tokens taken against the ban; cause in the record's `q2_cause`); every other condition held (0 right turned wrong, the right bank 30 / 30 both arms, 0 of 3,649 banned spellings the box value, at most 2 rewinds an answer). Lead, as data beside the stop: room rule 32 vs 1 (pairs 31 vs 0, 20 q, p 4.7e-10), reader 26 vs 1 (25 vs 0, 18 q, p 3.0e-08), corrected 26 vs 1; armed 76 pairs 31 vs 0 / 25 vs 0, unarmed 70 pairs 1 vs 1; all ban-only pairs parted at a step that carried the ban. Continuation tokens 172,488 against 20,600, wall 25,244 s against 2,412 s, 87 % of the ban arm's in the 52 answers with an answer act. Next: PY4f (`--code-ban-read`, the ban reading as the scorer reads): built, replay gates met, read rules committed ([`py4f-fresh-read-rules.json`](../results/modules-1205/py4f-fresh-read-rules.json)); not measured live | [`py4e-final-fork.json`](../results/modules-1205/py4e-final-fork.json), [`py4e-final-read-rules.json`](../results/modules-1205/py4e-final-read-rules.json), [`py4e-final-fp.json`](../results/modules-1205/py4e-final-fp.json) |

PY4 (c) and PY3 ran on different tir4b commits and are compared as totals, not token-paired (the arm writes at token 0). Arms (a)
and (b), the ones that act inside the model's own reasoning: (a)'s close passed its fork test (above) and led on chunk 01 of the fixed tree (development rows) but did not pass on chunks 02-04, the measurement (14 vs 9 pairs, p 0.2024; the close's room 11 of 160, the step back reverting 23 of 29); the reply-side send-back (PY4d, `--code-return`) failed its fork test (1 / 38 against 0 / 38, 6 answers stuck), so it is off; (b)'s fork test is recorded in [`py4b-fork.json`](../results/modules-1201/py4b-fork.json) and its
variants (PY4b) follow it.

**MIP-Syntax: the BFCL bed (SY6 / TL8, built 2026-12-03; control first pass run 2026-12-03/04, below).** TL3 has no room for Syntax (above), so it is measured on its own bed: BFCL simple_python, multiple and parallel (Apache-2.0), tools converted by BFCL's own rules, split by the Tools draft's salt: arm half 382 rows (380 usable), final half 418 (ids only), first pass 291 q (100 / 98 / 93), probe 30 ([`sy6-bfcl-rows.json`](../results/modules-1202/sy6-bfcl-rows.json)). Gate (software only, no model): every arm row's gold, written in the 4B's call format, reads 0 broken and 0 unclosed over 527 calls, 380 of 380 right by the suite's rule. Build for the runs to come: 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer. The 4B template writes a top-level bool or null as `True` / `False` / `None` (a mapping or a list as JSON): such a literal is the model's own format, counted apart as a template literal, not S2 (ruling, advisor 2026-12-03); the gold so rendered gives 46 template-literal calls in 33 q and 0 S2 (`results/modules-1202/sy6-s2-gate.json`), and the suite's rule scores those 33 q wrong (it reads `True` as text), which TL8's checker decides. S2 is counted after a run by `scripts/pc/syntax_counts.py` (the dispatcher's reading, by question and place); on TL3's 234 finished answers it gives 449 calls, 1 S2, all after `</think>`, as SY1's recount.

**MIP-Syntax: BFCL control's first pass (SY6, run 2026-12-03/04, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer).** RTX 5060 Ti (GPU 1), 12 in flight, `-c 393216`, frozen tree `run-122a692` (stamp `decd78a`), flags the record-only set + `--exact-score` + `--syntax-count`, T 0.6, 2 seeds, 31.5 min with the reader; counts only in [`sy6-bfcl-fp.json`](../results/modules-1202/sy6-bfcl-fp.json). 291 q (simple 100, multiple 98, parallel 93) = 582 answers, all finished at the stop, 129,928 tokens (223 per answer); 579 answers wrote calls (873 calls, 290 q). The dispatcher reads 769 calls ok (260 q), 100 template literals (62 answers, 33 q: multiple 12, parallel 14, simple 7) and 4 S3 (2 answers, 1 q, parallel); `--syntax-count` reads 8 S3 blocks (4 answers, 2 q, parallel); S1, S2, S4 and S5 none. **Reach by the rule written before reading (advisor, 2026-12-03: distinct control questions with S1 / S2 / S3 / S5 per set, template literals apart; a pass needs at least 5 discordant pairs): at most 2 q (S3, parallel), so no room for Syntax on BFCL with this model**; the 4B writes calls that parse and fit their schema. Next SY6 sets: LiveCodeBench rows (S4), PY3's failing python blocks, JSONSchemaBench once its licence is read. The rule-vs-reader gap is for TL8's checker, by cause ([`scripts/pc/sy6_gap.py`](../scripts/pc/sy6_gap.py), the relaxations of the rule alone, counts by answer and distinct question in the result JSON): of the 225 answers the rule scores wrong and the reader reads as the reference, 131 (75 q) are an omittable parameter written or another value BFCL allows, 34 (18 q) a template literal, 20 (11 q) several of these together, 9 (5 q) a string form, 6 (3 q) another order of parallel calls, 0 a number form alone, 25 other; the 62 answers with a template literal are the most template literals could explain. **`--syntax-count` against the dispatcher (S3):** 8 call blocks in 4 answers (2 q) marked broken; 4 are the dispatcher's S3 (parallel_155, both samples: a parameter's opening tag left unfinished inside the block, the frozen tree marked the same 4); 4 the dispatcher reads ok (parallel_142, both samples: the matcher refuses a token inside a nested-object parameter value that is valid JSON and fits its schema; one answer right by the rule). Under ruling 14 a mark becomes a ban, so the grammar's value rule for an object parameter is fixed before SY5 acts there. The frozen tree's grammar did not bind types (SY4's fix came after it); the counts file read all 582 answers again from `ids.jsonl` (`syntax_read_again_from_ids` 582) and S2 comes from the dispatcher's schema check. **Follow-up 2026-12-04** (subagent, Opus; CPU; [`sy6-bfcl-fp-followup.json`](../results/modules-1202/sy6-bfcl-fp-followup.json), `scripts/pc/sy6_followup.py`): **the parallel_142 marks were a grammar fault, fixed:** llguidance 1.9.1's `%json` takes an object's declared properties only in the schema's order (and no extra key before a declared one); the model wrote a valid nested object in the other order. `syntax_guard.free_key_order` (tests first, red before) gives the matcher any object there and the sub-schema is still checked at the value's close. **Ruling 14's replay** (on the rows the fault was found from; the gold gate of 380 rows, 527 calls, read again after the fix still reads 0 broken) on all 873 answer calls with the fixed reader (582 answers read again from `ids.jsonl`, every block lined up with its call): marks on calls that parse and fit their schema (769 ok, 100 template literal) **0**; marks on broken calls 4, all parallel_155's dispatcher S3 (2 answers, 1 q), each where the re-check agrees (would ban). **Tools reach on BFCL (TL8):** of the 57 answers the reader calls different (55) or hedged (2), the 3 no-call answers among them, 31 (23 q) are right by BFCL's reading (every alternative, an omittable parameter, any order, BFCL's own string normalisation, a template literal as its value; the reader saw only the canonical gold); 26 answers in 19 q are the model's own call errors: wrong argument value 16 (12 q), missing call 3 (2 q), extra call 3 (2 q), no call 3 (2 q), malformed 1 (1 q); wrong function, wrong argument name, missing required argument 0. One more malformed answer the reader called the same (1 q, parallel) is a reader miss. **Syntax's next set:** PY3's stored records (320 answers, 160 q, read again from `ids.jsonl`; the arm ran no blocks, `execute` false): 890 ```python blocks in the thinking (285 answers, 157 q), 505 marked S4 in 188 answers (123 q; 89 q in answers that finished right), each confirmed by an oracle that is not the reader (503 do not parse, 2 parse but do not compile: `return` outside a function; 0 reader faults), S5 0, one block after `</think>` not marked. 123 q by count, but not reach: they are notes in the thinking no arm runs, and SY5 acts on a python block only when the arm runs blocks. Recommended next: JSONSchemaBench once its licence is read (S1/S2 on schemas harder than BFCL's), then BFCL's harder categories (parallel_multiple, live).

**MIP-Syntax: SY7 control's first pass (BFCL parallel_multiple + live, JSONSchemaBench; run 2026-12-05, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer).** RTX 5060 Ti (GPU 1), 12 in flight, `-c 393216`, frozen tree `run-d15edc5`, control + `--syntax-count` (record-only), T 0.6, 2 seeds; counts and ids only in [`sy7-fp.json`](../results/modules-1205/sy7-fp.json). 332 q = 664 answers. **Tool calls** (203 q, 406 answers; 405 stop, 1 stuck; median 254 tokens, p90 557): right by the suite's rule 182, rule + API reader 336 (reader read 405: same 336, different 69); per set rule / rule + reader: parallel_multiple 36 / 99 of 120, live_simple 66 / 98 of 120, live_multiple 65 / 99 of 120, live_parallel 10 / 16 of 18, live_parallel_multiple 5 / 24 of 28. The dispatcher reads 710 calls: 644 ok, 59 template literals (25 q), 7 S2 (4 q), 0 S3, 0 S5; `--syntax-count`'s 5 S3 marks (3 q) all lie on the dispatcher's S2 calls (0 on an ok call). **JSON** (129 q, 258 answers; scored by the schema rule only, the API reader reads no parse suite): schema-right 202 of 258 (Github_hard 25/40, Github_medium 33/40, Github_ultra 15/26, JsonSchemaStore 32/40, Kubernetes 39/40, Snowplow 35/40, WashingtonPost 23/32); S1 0, S5 0, S2 hold 9 (8 q), S2 other 7 (6 q); 40 answers (30 q) stuck, held by the repeat check in the thinking (control has no closer), 10 q with no finished answer; finished answers median 4,875 tokens, p90 8,321. **Reach by the rule written before reading: under 5 q on every set** (largest: live_multiple 3, Github_ultra 3), so no room for Syntax on SY7's sets with this model; no arm acts on a ```json reply yet (SY5 counts only).

**MIP-Search: control's first pass and the stages before any act.** Rows ([`search-rows.json`](../results/modules-1201/search-rows.json)):
300 arm-half questions, PopQA 200 and SimpleQA 100, drawn by a hash fixed before reading, each split into tune and check sides. RTX
5060 Ti, signals `tokprob,cand` k 64 (record only), 12 answers in flight. Pairing: at 12 in flight control does not repeat its own
tokens on this build ([`pairing-check.json`](../results/modules-1201/pairing-check.json)), so every comparison here is a total.

| Stage | Kind | Result | Record |
|---|---|---|---|
| First pass F, chunks 00-07 | control | 480 answers (240 q), tir4b `f196c71` / `77eebac` / `f6b4a6c` / `782431c`. **412 of 480 stuck by the repeat check with no reply** (PopQA 274 of 320, SimpleQA 138 of 160). PopQA (320 answers, 160 q): rule 33 right (22 q), reader 36 (24 q: 12 on both seeds, 12 on one). SimpleQA (160, 80 q): 0 right (21 wrong, 1 declined of the 22 that ended). 2,095,164 tokens | [`pc-runs-1201.json`](../results/modules-1201/pc-runs-1201.json) `first_pass_F` |
| First pass F, chunks 08-09 (read apart, never pooled) | control | 120 answers (60 q), tir4b `2afd840`: rule 9 (5 q), reader 9 (all PopQA), stuck 99; 470,412 tokens. Questions with no right answer in F: 270 of 300 (f00-07 216, f08-09 54) | records `mip-work/bed4/fp-search-f08`, `-f09` (outside the repository); counts in [`se1-detect-f0809.json`](../results/modules-1201/se1-detect-f0809.json), [`dk1-ceiling.json`](../results/modules-1201/dk1-ceiling.json) |
| Control's own change, chunk 00 | the noise floor for SE2's totals | F against a repeat (`2afd840`), 60 answers each: right rule 9 / 10 (F rescored with the current `kqa` rule; scored 8 at run time, before Q1: ERRATA MR-61), reader 10 / 11; stuck 44 / 45; on chunks 00-03, 19 / 22 by the rule, A/A pairs where one draw alone is right 5 vs 8, p 0.87 | [`se2-noise-f00.json`](../results/modules-1201/se2-noise-f00.json) |
| **SE2, chunks 04-09** (audited 2026-12-03, `scripts/pc/se2_audit.py`, which reproduces the 00-03 audit exactly) | the same arm and commit; reference F rescored, the only draw (its repeat of chunk 04 stopped at 22 of 60, not counted) | **chunks 04-07** (120 q): **32 / 30 / 30** of 240 (rule / reader / corrected) against F 14 / 15 / 14; **stuck 0 against 212**; tokens 1,083,785 against 1,092,938 (1,042,432 of F's in its stuck answers); pairs 18 (15 q) vs 0 (rule), 15 (12 q) vs 0 (reader). **Chunks 00-07** (240 q, F only): **69 / 69 / 64** of 480 against 33 / 36 / 33, stuck 0 against 412, tokens 2,086,952 against 2,095,164; pairs 37 (30 q) vs 1, p 1.4e-10 (rule), 35 (29 q) vs 2, p 5.1e-09 (reader). **Chunks 08-09, read apart** (F on `2afd840`): 15 / 12 / 11 of 120 against 9 / 9 / 8, stuck 0 against 99, tokens 394,662 against 470,412[^se2f89]. No control-right question lost on 04-09; every answer the model's own; channel plans 0 | [`se2-antiloop.json`](../results/modules-1201/se2-antiloop.json) `total_f04_f07`, `total_f00_f07`, `total_f08_f09` |
| **SE2, the anti-loop on Search's rows, chunks 00-03** | the system's result on these rows (arm `antiloop`: the anti-loop closers, no value put; tir4b `72569f4`; read 2026-12-03, audited) | 240 answers (120 q): right by rule / reader / corrected **37 / 39 / 34** (22 q by the rule) against control's two draws 19 / 21 / 19 (F, 13 q) and 22 / 24 / 22 (the repeat, 14 q); **stuck 0 of 240** against 200 and 191; questions gained 8, lost 2 (rule). Every answer the model's own (no value put; 200 of 240 carry a loop close, counted as touches). Tokens 1,003,167 against 1,002,226 and 977,721, equal within 3 %: 922,624 of control F's tokens are in its 200 stuck answers (mean 4,613, cut by the repeat check with no reply), while all 240 arm answers end with a stop (mean 4,180). Totals, not token-paired; the controls ran on other tir4b commits (F `f196c71` / `77eebac`, the repeat `2afd840`). Pairs where one side alone is right, as context: against F 19 (15 q) vs 1, p 2.0e-05; against the repeat 18 (13 q) vs 3, p 7.5e-04 (rule; the reader likewise); the A/A, F against the repeat, 5 vs 8, p 0.87[^se2run] | [`se2-antiloop.json`](../results/modules-1201/se2-antiloop.json); control F per chunk, rescored: [`search-f-rescored.json`](../results/modules-1201/search-f-rescored.json) |
| SE1, the moment of a guessed name | detection read offline on F's stored token probabilities (rule committed before any read) | PopQA, at the first name's first token: tune AUROC (not right against stopped right) p 0.887, margin 0.841, entropy 0.893, out-of-top-64 0.900; at the Youden thresholds fixed on tune and read once on check, stuck answers marked 92 / 96 / 86 / 75 of 107 (45-55 of 61 q), stopped-right answers marked 2 / 7 / 1 / 0 of 7; the mark comes a median of about 640-670 tokens before the first repeated line | [`se1-detect.json`](../results/modules-1201/se1-detect.json); f08-09 with the thresholds frozen: [`se1-detect-f0809.json`](../results/modules-1201/se1-detect-f0809.json) |
| DK1, the retrieval ceiling | software only (BM25 over 251,515,053 sentences of English Wikipedia 20231101), no model | **upper bound**: a hit is a gold alias as a whole-token run in a sentence, not that it answers the question. The live arm's retriever (`bm25_question_names_subject`) hit@1 / @5: PopQA 24 / 52 of 200, SimpleQA 8 / 12 of 100; on the 270 q with no right answer in F: PopQA 13 / 32 of 170, SimpleQA 8 / 12 of 100. Key from the question's text (`question_key_bm25`), PopQA @20 / @100: 92 / 131 of 200, near the oracle subject's 97 / 136 | [`dk1-ceiling.json`](../results/modules-1201/dk1-ceiling.json) |
| SE3, oracle facts for the fork bank | software only | a sentence naming the subject and holding a gold alias found for 68 of 84 tune questions (PopQA 53 of 63, SimpleQA 15 of 21); the bank on F: 122 forks in 84 q. **The bank on SE2's arm** (the reference SE3 now sits on; chunks 00-07, the oracle's reach; tune side only): 119 forks in 83 q; own-article tier (primary) **55 forks in 38 q, all 55 pass the arm's voice and spelling filters** (53 rule-wrong, 36 q); other article 28, missed 25, no entry 11, tiers never pooled; chunks 08-09 hold no oracle entry. Pass criterion stated before the run: (a) against none per (fork, sample), lead >= 2, one-sided sign p < 0.05, rule and reader, per tier | [`se3-oracle-facts.json`](../results/modules-1201/se3-oracle-facts.json), [`se3-fork-bank.json`](../results/modules-1201/se3-fork-bank.json), [`se3-fork-bank-se2.json`](../results/modules-1201/se3-fork-bank-se2.json) | [`se3-oracle-facts.json`](../results/modules-1201/se3-oracle-facts.json), [`se3-fork-bank.json`](../results/modules-1201/se3-fork-bank.json) |
| **SE3 (a), the steered fact, fork test on SE2's arm** (read 2026-12-03; oracle retrieval on tune-side forks: the insertion given a right fact, not retrieval; frozen run-3fb6734) | fact (SE1's step back, the oracle line steered into the thinking) against none, paired per (fork, sample) from one prefix and seed; tiers never pooled | **own article (primary; RTX 5060 Ti; 55 forks in 38 q x 2): PASSED** — right by rule / reader / corrected **28 / 28 / 24 of 110 against 6 / 6 / 6**; pairs rule 23 vs 1 (13 vs 1 q), p 1.49e-06; reader 22 vs 0 (14 q), p 2.38e-07; stuck 0 vs 0; every steered atom (110) holds a gold alias, none without (the relation not checked by code); the atom's alias committed in the reply 28 vs 6 (anywhere 53 vs 9); tokens 590,412 vs 447,541, median pair -95, one answer turn closed late (153,904 tokens) carries the total. Other article (RTX 4070 SUPER; 28 forks in 20 q x 2), measured apart, not passed: 12 / 14 / 12 of 56 against 7 / 7 / 6, rule 9 vs 4 p 0.133, reader 9 vs 2 p 0.0327; tokens 174,889 vs 220,085. Answer class: the record marks 5 of own's 28 right answers guided by software; by the atom's alias committed in the reply all 28 are (retrieved) | [`se3-fork-se2.json`](../results/modules-1201/se3-fork-se2.json) |
| **SE3 (a), live paired run, the oracle fact source** (read 2026-12-03; the insertion given a right fact, not retrieval; the live DK1 retriever stays blocked on wrong atoms) | SE2's anti-loop plus `--search-steer oracle` against the stored SE2 anti-loop records f00-f07 (another commit, not token-paired); tiers never pooled | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, tir4b `ef162ce`, 2 seeds, T 0.6 | **own article (primary; 42 q x 2): PASSED** right by rule **17 against 7** of 84 (reader 19 against 8); pairs rule **10 vs 0, p 0.001**, reader **12 vs 1, p 0.0017**. Other article (26 q x 2), measured apart, not passed: rule 9 against 7 of 52, pairs 3 vs 1, p 0.31; reader 2 vs 0, p 0.25. Atoms: 45 of 47 steered events applied in the own tier (2 forced plans at seq 0 never taken, both ended wrong), 28 of 28 in the other; every applied atom holds a gold alias, no wrong atom. Uptake: answers that finished right committed a gold alias the steered atom holds 10 of 10 (own), 5 of 5 (other); wrong 0 of 37 and 0 of 23 (a gold alias; another run of the atom: 5 wrong own, 4 wrong other, below). Tokens: own 354,498 against 518,668 (**-164,170**, -159,416 on the 47 marked answers), answers over 32k tokens 2 against 6; other 163,945 against 261,308. Classes re-read at HEAD 41eeeca (the stored labels predate M21; plan row SE3b resolved): own tier 15 guided by software (retrieved, rule right 10) + 69 model's own, other tier 9 (rule right 5) + 43; the guided wrong answers (own 5 answers / 5 q, other 4 / 3 q) commit a run of the atom that is not a gold alias, none a missed right answer (`wrong_guided_check`, plan SE3c) | [`se3-live-oracle.json`](../results/modules-1201/se3-live-oracle.json) |
| **SE3 (a), live paired run on the held-out CHECK side, own tier, oracle facts** (read 2026-12-04; the final-half confirmation is the next row; the insertion given a right fact, not retrieval; the live retriever, SE3d, still blocks Search) | SE2's anti-loop plus `--search-steer oracle` against the anti-loop reference, both fresh on one card, same rows and seeds; 37 check q (PopQA 34, SimpleQA 3), 0 shared with the tune rows | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER (GPU 0), np 7, -c 262144, frozen run-859c79c (stamp ae87e13), 2 seeds, T 0.6 | **PASSED**: right by rule / reader / both **17 / 14 / 13 of 74 against 1 / 2 / 1**; pairs rule **17 vs 1 (12 vs 1 q), p 7.2e-05**, reader **14 vs 2 (12 vs 2 q), p 0.0021**, both 13 vs 1, p 0.00092. Atoms: 55 of 55 applied, every one the oracle line holding a gold alias; no stop (touched gains 17 vs losses 1 by rule, 14 vs 2 by reader). Uptake: right answers committed the atom's gold alias 17 of 17, wrong 0 of 38; wrong answers committing a non-gold run of the atom 2 (1 not shared by the reference twin). Classes at HEAD: 19 guided by software (retrieved; rule right 17) + 55 the model's own. Tokens kept 285,835 against 237,068 (+20.6 %; -5,364 on the 55 marked answers); generated, cuts included, 485,817 against 410,368 (+18.4 %; marked +28,260, the step back's cut written again; unmarked +47,189 with no act, path noise). Finishes stop 74 / 74 | [`se3-check-oracle.json`](../results/modules-1201/se3-check-oracle.json) |
| **SE3 (a), live paired run on the FRESH set, own tier, oracle facts** (read 2026-12-05; a set nobody had read, the last part of the confirmation; the pass and stop rule committed before any pair answer, 3a26f26 / 04bb32c / 25d10b2; the insertion given a right fact, not retrieval; the live retriever, SE3d, still owed) | SE2's anti-loop plus `--search-steer oracle` against the anti-loop reference, both fresh on one card, same rows and seeds; 100 fresh-set q (PopQA 97, SimpleQA 3) selected by the fork bank on control's first pass over the fresh set's 151 own-tier q (the rest unread) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER (GPU 0), LIVE 6, -c 262144, frozen run-859c79c (stamp ae87e13), 2 seeds, T 0.6 | **PASSED**: right by rule / reader / both **28 / 32 / 25 of 200 against 9 / 10 / 7**; pairs rule **24 vs 5 (19 vs 5 q), p 2.7e-04**, reader **26 vs 4 (21 vs 4 q), p 3.0e-05**, both (corrected) 22 vs 4, p 2.7e-04; PopQA (97 q) carries every pair and passes alone; SimpleQA 3 q, 0 right in either arm (too few rows). Atoms: 123 of 123 the oracle line holding a gold alias, 115 applied (69 q); no stop (touched gains 23 vs losses 3 by rule, 23 vs 2 by reader; stuck 0 vs 0). The 8 PopQA q whose fact breaks the rule of voice carry no act (13 answers declined after a mark, 3 never marked), kept in the pooled pairs (0 vs 0; the pairs the same without them). Uptake: right answers committed the atom's gold alias 23 of 23, wrong 0 of 92. Classes at HEAD: 30 guided by software (retrieved; rule right 23) + 170 the model's own (5); reference 200 the model's own (9); written by software 0. Tokens kept 925,197 against 945,840 (-2.2 %; applied -89,088, unmarked +155,690 with no act (one SimpleQA pair +101,702, a whitespace run in the answer turn: path noise), voice-declined q -81,073 (one pair -62,199), dropped -6,172); generated, cuts included, 1,503,515 against 1,406,185 (+6.9 %; applied +43,998, the step back's cut written again). Finishes stop 200 / 200. Beside it, **cross-run, totals only, not paired**: control's first pass (`fp-se3fresh-c00..04`) on the same 100 q x 2: right by rule / reader 4 / 3 of 200, stuck 189, tokens 819,143 | [`se3-fresh-pair.json`](../results/modules-1205/se3-fresh-pair.json) |
| **SE3 (a), live paired run on the FINAL half, own tier, oracle facts** (read 2026-12-05; the confirmation of the config chosen on the arm half, the fresh set the row above; the insertion given a right fact, not retrieval; the live retriever, SE3d, still owed) | SE2's anti-loop plus `--search-steer oracle` against the anti-loop reference, both fresh on one card, same rows and seeds; 83 final-half q (PopQA 80, SimpleQA 3) selected by the fork bank on control's first pass over the final half's 138 own-tier q (the other 162 q unread) | 4B NVFP4 W4A8 · llama.cpp · PC layer, RTX 4070 SUPER (GPU 0), np 7, -c 262144, frozen run-859c79c (stamp ae87e13), 2 seeds, T 0.6 | **PASSED**: right by rule / reader / both **27 / 29 / 24 of 166 against 9 / 11 / 9**; pairs rule **19 vs 1 (15 vs 1 q), p 2.0e-05**, reader **21 vs 3 (16 vs 2 q), p 1.4e-04**, both 17 vs 2, p 3.6e-04; PopQA alone rule 16 vs 1, p 1.4e-04, reader 18 vs 3, p 7.5e-04; SimpleQA 3 q, 3 vs 0, p 0.125 (too few rows). Atoms: 101 of 101 the oracle line holding a gold alias, 99 applied; no stop (touched gains 17 vs losses 0 by rule, 20 vs 2 by reader; stuck 0 vs 0). The 4 PopQA q whose fact breaks the rule of voice were declined by the detector (0 vs 0 pairs). Uptake: right answers committed the atom's gold alias 18 of 18, wrong 0 of 81. Classes at HEAD: 21 guided by software (retrieved; rule right 18) + 145 the model's own (9). Tokens kept 702,059 against 827,079 (-15.1 %, mostly unmarked pairs with no act: path noise); generated, cuts included, 1,330,200 against 1,250,477 (+6.4 %; applied +120,017, the step back's cut written again). Finishes stop 166 / 166. Beside it, **cross-run, totals only, not paired** (same card GPU 0, same rows, an earlier run): control's first pass (no anti-loop, `fp-se3final-c00..04`) on the same 83 q x 2, the questions control hesitated on before the first name: right by rule / reader 2 / 1 of 166, stuck 160, tokens 859,388; so control 2 / 1, the anti-loop reference 9 / 11 (827,079 tokens), the arm 27 / 29 (702,059) | [`se3-final-pair.json`](../results/modules-1205/se3-final-pair.json) |
| **SE3d, the live retriever's article selection, offline** (read 2026-12-03; CPU, no model) | `dk1-select` (opt-in, not in any arm) against the live `dk1` retriever on the Search first pass's tune-side questions, split by a hash fixed before any row was read: 76 dev, 83 held-out; gate: 0 wrong and 0 no-exact atoms steered, at least 1 gold | software only, no engine | **Gate not met on dev after 3 revisions:** `dk1` steers gold 8, no-exact 2, wrong 62, declined 4 of 76 q (62 wrong: 37 in an article no question span keys, 17 with no gold in any keyed article, 8 the right article's other sentence); `dk1-select` gold 4, **wrong 5**, declined 67. Held-out half not replayed. The live retriever stays blocked; Search runs on the oracle fact source. | [`se3-retriever-select-replay.json`](../results/modules-1201/se3-retriever-select-replay.json) |

SE2 measures the anti-loop alone on Search's rows. SE3 (a) measures the step back with the steered fact at the act, by fork test on
SE2's arm: passed on the own-article tier, by fork test and by the live oracle run, on the held-out check side with oracle facts, and confirmed on the final half and on a fresh set nobody had read (above; oracle facts); the paired live run of the whole Search arm with the live retriever (SE6) is not run.

[^tl3stop]: The six answers in flight after the last finished one went on growing by repeated tool-call rounds until they filled
    the 393,216-token pool; the run was stopped by hand at 234 of 240 (2026-12-02), and none of the six could have finished under
    the stall rule fixed afterwards. They count as not right ([`tl3-pass-stop.json`](../results/tools-b1/tl3-pass-stop.json)).
[^se2run]: หมายเหตุ: the 12 answers where the rule and the reader disagree (8 arm, 2 and 2 control) were settled by one decision per structural class, the same on every side, not by a per-row read. Control F's own report.json was scored at run time by the `kqa` rule before Q1; rescored with the current rule its chunks 00-03 hold 19, not 14 (ERRATA MR-62). Control's repeat of chunk 04 (`fp-search-f04-rep`) stopped at 22 of 60 (tir4b exit 1) and is not counted, so chunks 04-09 have one control draw and no A/A. Before SE2, a labelled smoke of the full `stack` on chunk 00 put one wrong value on a Search answer (the `=` reader read a word and a label as arithmetic; [#30](https://github.com/xenodeve/mip-research/issues/30)), which is why SE2 runs the anti-loop alone.
[^se2f89]: หมายเหตุ: chunks 08-09 alone do not meet the pass rule on both scores: pairs where one side alone is right 6 (5 q) vs 0 by the rule (p 0.016) but 4 (4 q) vs 1 by the reader (p 0.19); 4 answers the rule reads right are not right by the reader (3 read as another value, 1 hedged), settled by class in code, the per-row read not done. They are read apart from 00-07 because control F ran on another tir4b commit (`2afd840`).
[^py4a01]: หมายเหตุ: (a)'s run on the fixed tree is the row above. (a) also ran live on chunk 01 of the bed (80 answers, 40 q; RTX 4070 SUPER, frozen run-5c8ba36): 59 / 59 / 59 against PY3 control's chunk 01 53 / 50 / 50, stuck 18 against 23, tokens 587,189 against 687,386. It ran **before the fixes S21 (the one-act latch never held) and S22 (a close on software's own steered line)** ([failures](failures.md)), so it is labelled PRE-FIX and is never pooled with a run on the fixed tree ([`py4a-chunk01-read.json`](../results/modules-1201/py4a-chunk01-read.json) `live_totals`).
[^tlfreshnr]: หมายเหตุ: on B1F-L-048#1 the tool livelock had period 22, so the read (20 rounds of the period) came only at call 528; a read in calls rather than rounds is backlog TL-nr in the modules plan; its CPU count over every stored Tools answer (2026-12-05, [`tl-nr-count.json`](../results/tools-b1/tl-nr-count.json)) found every answer with a run of 20 failing calls or more finished wrong or stuck (62 answers in 10 q, 0 right), so a read in calls has no answer reach on record; on this bed it would have cut 68,527 of the arm's 378,873 tokens (B1F-L-048#1 alone): a cost item, not built. In stage 2 the period-22 livelock did not recur in 8 further samples.
[^tllivelock]: หมายเหตุ: a commit message (`a2c1513`) said the stack's `--early-cycle` ends all six livelocks at tokens 1,126-15,428. The replay shows only that its loop close fires there, each inside a thinking section a tool reply opened, where it does not stop the next call; an end of the livelock was never shown (ERRATA MR-64; the correction in [`tl-livelock-loop-replay.json`](../results/tools-b1/tl-livelock-loop-replay.json)). The loop checks that could end it are never read in a tool livelock (modules plan TL-gap).

### Flash-Next IQ2_XS · Strata-xeno · this PC: Qwen3.8-Flash-Next (Gyro-M), Strata engine, this PC (D2x: RTX 5060 Ti + RTX 4070 SUPER + CPU pool), thinking on

The decoding of each run is as its source states; the 49-question rotation's source does not state it.

| Set | n | Arms | Result | Source |
|---|---|---|---|---|
| BIG-bench arithmetic 3- and 5-digit multiply, ABBA (on, off, off, on) | 40 per task | `--igc-result-bridge --igc-inline-exec` on vs off | 5-digit x: right 39, 39 / 40, 39; tokens 137, 142 / 491, 522; seconds 2.80, 2.82 / 6.25, 6.61. 3-digit x: 40 all; tokens 74, 72 / 118, 120. 3- and 5-digit + and -: 40/40 in all four arms | Strata-xeno#276, "ABBA: inline execution on and off" |
| MATH-500, integer answers, same ABBA | 60 | same | right 58, 58 / 58, 57; tokens 854, 874 / 1,035, 1,085; seconds 15.7, 15.3 / 16.6, 17.5 | same |
| GSM8K, same ABBA | 100 | same | right 94, 93 / 95, 94; tokens 290, 298 / 297, 298; seconds 6.14, 5.92 / 5.46, 5.51 (+10 % time) [^gsmcost] | same |
| GSM8K 300 + MATH-500 integers 150 | 450 | on (on16) vs off (off15) | 433 vs 433 after reading every wrong answer [^perq] | Strata-xeno#276, "Rung 2 scores corrected" |
| The 30 limit and loop cases of that run, run to the end of the context | 30 | on vs off | 23 vs 26 right; tokens per case GSM 2,052 / 2,036, MATH 4,197 / 7,697 [^limit30] | Strata-xeno#276, "Limit and loop cases run to the end" |
| GSM-Hard v2, first 200 positive-integer cases | 200 | on vs off | 177 vs 178 after reading disagreements; 571 vs 731 tokens per case; decode 1,942 vs 2,363 s [^gsmhard] | Strata-xeno#276, "GSM-Hard 200" |
| Word problems with long numbers (`natural_problems.py`) | 48 | on vs off | 48 / 48 right; 249 vs 457 tokens; 4.21 vs 6.58 s [^natural] | Strata-xeno#276, "Sidecar in the engine, and a parser bug" |
| Two-digit + - x (EleutherAI arithmetic), one call at answer start | 40 per task | token-result bridge vs off | 120/120 both; tokens 14.0 / 35.4, 13.1 / 32.9, 16.4 / 54.8 [^bridge] | Strata-xeno#276, "Token-result bridge" |
| 49 questions (29 GSM8K, 20 MATH), 2 rounds in rotation | 98 runs | plain vs `--igc-sandbox --igc-sandbox-after 512 --igc-sandbox-close` | 73 vs 77 right; 247,162 vs 125,608 tokens (0.508x), lower on 41 of 49 questions [^q49] | mip-research#3, "Program then close on 49 questions" |
| HumanEval 0-39 | 38 scoreable | plain vs `--igc-sandbox` | 38/38 both [^humaneval] | mip-research#3, "First coding runs with thinking" |
| HumanEvalFix | 40 | plain vs forced block, call and close | 40/40 both; dropped as a test | mip-research#3, "The forced call, first run" |

### Flash-Next IQ2_XS · Strata-xeno · A100: Qwen3.8-Flash-Next (Gyro-M), Strata engine, Colab A100 80 GB (one card, every expert in VRAM)

| Set | n | Arms | Result | Source |
|---|---|---|---|---|
| Parity set: the 49 questions above | 2 rounds per arm | plain / sandbox with close | right 78 (plain) and 76 (close) against 73 and 76 on this PC; tokens 239,028 / 129,930 (0.544); round 1 and round 2 identical on 49/49 | Strata-xeno#283, "Result on the A100" |
| MATH, 4-shot (Minerva), thinking off | first 51 of a shuffled 5,000 | MIP off | 47/51 (92.2 %) | Strata-xeno#283, "A scorer fault" |
| Calculation subsets, thinking off, MIP off, no cap | MATH 93, MMLU-Pro 60, SuperGPQA 60 | first pass | 90 (96.8 %), 56 (93.3 %), 41 (68.3 %) [^hard] | mip-research#3, "Hard suites, first pass" |
| LiveCodeBench hard, paired, LCB tests, 6 s limit | 20, greedy | plain / MIP values + loop checks + repeat close / sandbox closes at 512, 512 + read 256, 2,048 | 17 / **18** / 14 / 15 / 13 right; 684,271 / 271,515 (0.40x) / 394,054 / 396,800 / 222,358 tokens | mip-research#3, "First setting to beat plain" and "Every close lost" |
| LiveCodeBench hard, 10 chosen rows | 10, greedy | no MIP (`lon`) / MIP no sandbox / tool route (`lt2`) | 7 / 8 / 8 right; tool route 0.62x tokens on the 7 rows right in both | mip-research#8, "`lt2`" |
| LiveCodeBench, 30 new hard rows | 29 scored | tool route (`lm1`) | 28/29 after the checker fix; no pair (the paired arm's VM was lost) | mip-research#10 |
| GSM8K, seeded | 60, greedy | no MIP vs tool route | 60 / 60; 24,254 vs 15,044 tokens (0.62x) | mip-research#8, "Full plan, stage 1" |
| MATH level 5, seeded | 60, greedy | no MIP vs tool route | 57 vs 59; 183,394 vs 145,697 (0.79x) | mip-research#8, "Full plan, stages 2 and 3" |
| Sampled OFF/ON pairs (b1 MIP off, no tool; a1 MIP + tool route + sandbox), T 0.6 seed 1 | MATH long 22, GPQA Diamond 13, SuperGPQA calc 29, HLE 10 | OFF vs ON | right 21/21, 12/11, 11/10, 4/4; tokens ON/OFF 0.81, 0.73, 0.71, 1.05; calls inside the thinking 0 in every set [^toolroute] | mip-research#8, "Sampled OFF against ON" and the SuperGPQA and HLE pairs |
| MMLU-Pro long rows, tool route + hints | 19, greedy | no tool / line / wait / stop hint | 16 / 11 / 14 / 15 right; per-row median 1 / 0.37 / 0.59 / 0.81x | mip-research#8, "mps" |

### Offline sets (no generation)

| Set | n | What | Result | Source |
|---|---|---|---|---|
| H3, the frozen fresh set (Qwen3-235B-A22B OpenThoughts4 math 303, Gemini thinking s1K-1.1 ~1,000, DeepSeek-R1 s1K-1.1 non-math 123, DeepSeek-R1 OpenThoughts science 100) | 1,526 traces | General Style replayed, code 1d573ae3, measured once | `=` caught 94.4 % (30,194 / 31,996); false puts 0 of 41,176; model's next value = the put 31,621 / 32,812 | mip-research#19, "H3, the frozen fresh set" |
| Stored A100 traces (4B bf16 · vLLM · A100), 16 arms | 1,078 right answers | `--cover-cap 32768` replay gate | 0 acts on right answers; 12 of 13 answers past 150k stopped at 40k-114k; `vllm_refused` 0 | mip-research#19, "`--cover-cap`" |
| Stored traces (4B bf16 · vLLM · A100), 10 arms with no closer | 915 right, 243 cut | V7 early cycle replay | 0 fires on right answers; 212 / 243 loops caught earlier, 624k tokens earlier | mip-research#19, "Loop round" §6 |
| 46 control traces of the 4B (4B bf16 · vLLM · A100, 1.16 M tokens), read by both models (4B bf16 · HF transformers, Qwen3.6-35B-A3B) | 3,176 computation onsets | detectors, 2 tokens ahead, alarms at 1 % of positions | Qwen3.6 MoE router 83 %; text alone 53 % (hidden-state probes dropped 2026-11-25; their last numbers: residual probe 89 % (4B) / 87 % (Qwen3.6-35B-A3B), kept in the note in [detect](detect.md)) | Strata-xeno#298, "Detection coverage, 46 traces" |

## Sets

### DeepMind arithmetic (Qwenputer's 160 rows)
Four sets of 40 rows, seed 0, from Qwenputer's protocol: greedy, thinking off, system line "Do every arithmetic step exactly.", 4,096-token
cap. Run on this PC through `tir4b --server` because vLLM does not run on Windows. Arms add one layer at a time:
`--whole-hint --whole-plain` (software computes the whole step), `--hand-off` (cut a line that only restates the value and lead into the box),
`--question-value` (read the computation from the question). The arithmetic-mode command is in the README.

### Fresh 120 (the round-1 rows of the A100 closer work)
80 DeepMind rows (8 calculation modules x 10, seed 1) and 40 MATH-500 level 5 rows that no rule was written from; 2 samples per row,
the same seeds in every arm (`seed_of(1, id, sample)`). Scored by the rule (`math_answer`) beside the API reader, keyed by sample.
The 24 loop rows are the subset any rerun arm ended `stuck`; they carry the result of the loop rows on the A100 (4B bf16 · vLLM · A100).

### `lb1-rows` (LiveBench + contest, 48)
32 LiveBench math questions and 16 AIME 2024/25 or SMC questions, scored with LiveBench's own rules ported in
[`livebench.py`](../tools/igc/livebench.py) (AMPS_Hard compared with sympy; an undecided answer scores 0 and is counted as `unverified`)
and [`contest_math.py`](../tools/igc/contest_math.py) (last `\boxed{}` read exactly). Used for the H-trust arms on the 4B.

### Flash-Next external suites
GSM8K, MATH-500 (integer answers only), BIG-bench arithmetic and GSM-Hard v2 (positive-integer cases) as fixed first-N cases through
[`external_bench.py`](../tools/igc/external_bench.py), scored by [`external_score.py`](../tools/igc/external_score.py). The A100 plan
added seeded rows from [`standard_rows.py`](../tools/igc/standard_rows.py) `plan`: GSM8K 60, MATH L5 60, MMLU-Pro calculation 60,
SuperGPQA calculation 60 (of 8,910 passing the rule), GPQA Diamond 60 (Physics + Chemistry), LiveCodeBench v6 60. Published base scores
(GSM8K 93.29, MATH 72.78, BBH 90.87, 4-shot CoT on base weights, arXiv 2608.30320 Table 11) are kept apart: our arms run the post-trained
model with thinking on, on plain prompts, and are a different protocol. GPQA and HLE questions and golds stay off the tracker.

### Qwen3.6-35B-A3B NVFP4 (Strata-xeno#298) and the Qwen3.5-4B engine port (Strata-xeno#297)
No MIP benchmark has run on either yet. What is measured:
- Qwen3.6 on `xeno/q36-nvfp4`, this PC, one session: strata-q36 (5060 + RAM, chunk 2048) prompt 454 / 553 tok/s at 2K / 8K and decode 86.4 /
  55.1, against llama.cpp on both cards with MTP 2 at 2,954-2,986 / 3,445-3,470 and 167-169 / 141-144. With the opt-in prompt expert split
  `STRATA_Q36_PREFILL_SPLIT=1` the issue reports an 8K prompt at 1,627 tok/s against 552 without it, decode unchanged (another session). Its router is in the detection table above.
- Qwen3.5-4B on Strata (`qwen35dense`, Q8_0, stage 3 46209ef5), 5060 Ti alone, high priority, 6 runs per arm: prompt 2,283.6-2,320.6 tok/s at
  2K and 3,388.4-3,405.3 at 8K; decode 82.4-82.5 tok/s after a short prompt. HF gate on a Colab L4: top-1 0.90 / 0.98 / 1.00 and greedy
  48/48 on short code / math / Thai prompts [^port4b].
- Where it lives: Strata-xeno xeno/mip-sandbox (4B port: `tools/qwen35_to_qwen4exp.py`, `src/prefill/dense_prefill.cpp`); xeno/q36-nvfp4
  (Qwen3.6). To use for MIP: a sandbox-only IGC mode for the 4B (port stage 4), and MIP wired into q36.

## Method

### `tir4b` (the 4B harness)
[`tir4b.py`](../tools/igc/tir4b.py) rebuilds the engine's rules in Python for Qwen3.5-4B. On vLLM it sends one request, stops at every `=`
whose expression it reads, appends the value and sends the next request; every closer acts between requests. Flags that set the run:
`--model --rows --out --samples --seed --ids` (`ids.jsonl` holds every token and every injected span, which the replay and the audits read),
`--max-tokens 0` (the default: the whole 262,144-token context, the rule for every arm since 2026-11-06), `--memory`.
`--server <url>` (tir4b.py:1989) drives llama-server instead (tir4b.py:1688); `--greedy` and `--no-think` (tir4b.py:1998-1999) are for the
Qwenputer protocol. Each request is checked against vLLM's own limits before it is sent (`vllm_refusal`, tir4b.py:200).
Because each put ends a request, tir4b's tokens per second are not the method's speed [^tokens].

### `sim_replay --recorded` and the replay gate
[`sim_replay.py`](../tools/igc/sim_replay.py) drives tir4b's real `Rollout` with a stored answer as the model and reports every value,
close and nudge an arm would make, and where. `--recorded` (sim_replay.py:242) follows an MIP arm's own trace past its puts, so the
replay can run on the arms that already had MIP; `--rows` (:243) gives each record its question. [`sim_gate.py`](../scripts/sim_gate.py)
replays every stored A100 arm with its own flags (read from `arm.json`) plus the new mechanism, 4 at a time; [`gate_read.py`](../scripts/gate_read.py)
counts acts on right / wrong / cut answers and sets each act on a finished answer against the run's own later close. The rule since
round 5: a mechanism goes on the A100 only after 0 acts on right answers and `vllm_refused` 0 in this gate, then a one-row smoke.
Thresholds come from the same traces: [`share_sim.py`](../scripts/share_sim.py) (`12 2048 32768`) gave the cover-cap level, `shape_sim`
the shape-cap level (right answers reach 805 rounds, wasters 1,874-4,267).

### `answer_check` (the API reader)
[`answer_check.py`](../tools/igc/answer_check.py) asks an OpenAI-compatible model (`ANSWER_CHECK_BASE_URL`, `_MODEL`, `_API_KEY` from a
local `.env`, answer_check.py:73-77) whether a reply settles on the gold. Verdicts are keyed by question id and sample (answer_check.py:34).
It runs on this PC only, never on a VM where model code runs. Agree right: done; disagree: a person reads the case and says who erred.
**From 2026-11-29 the reader is OpenCode Go** (the developer: "we switch to opencode go"): `deepseek-v4.1-flash` at
`https://opencode.ai/inference/go/openai/v1` (Go's model list), from `D:\Github\mip-research\.env` (git-ignored; the key is the
developer's). The earlier reader (DeepSeek V4 Flash, another provider) answered HTTP 403 on 2026-11-29. A reader's verdicts name its
model; verdicts of two reader models are not pooled without saying so. Go routes a chat request only with `x-opencode-session` (one id per reader run, `answer_check.SESSION`) and a client's own
User-Agent (`mip-answer-check/1.0`); the developer chose Go for the reader knowing it is meant for coding-agent traffic (2026-11-29).
On Flash-Next the reader (DeepSeek V4 Flash) agreed with 67 hand-labelled cases. Reading the disagreements found and fixed these scorer
faults: `r'\boxed'` never read (43e6b2eb), the Minerva closing line demanded (b1ff415d, MATH 45 % -> 92.2 %), the later of the final-answer
sentence and the box (70b821b4), a root and a set in any order and `±` (bdc0da33, a741a187), a letter hedge before the final `Answer:` (6a29c80d).

### Scorers by suite
- [`external_score.py`](../tools/igc/external_score.py): one scorer for every Flash-Next external arm, plus a census of what the model computes.
- [`standard_score.py`](../tools/igc/standard_score.py): the published few-shot extraction (MATH: Lewkowycz et al. 2022 appendix D; BBH:
  the text after `the answer is`). Strings only, so MATH is a lower bound.
- [`lcb_score.py`](../tools/igc/lcb_score.py): LiveCodeBench's own `import_string` header and comparison, a timed-out case retried alone,
  run on a throwaway VM only (model code runs). After the `pow` fix `lm1` moved 25 -> 28 of 29 and `lnt` 10 -> 11 of 20; all other arms
  unchanged (mip-research#10).
- [`livebench.py`](../tools/igc/livebench.py), [`contest_math.py`](../tools/igc/contest_math.py): above.

### Row selection and arm planning
- [`select_rows.py`](../tools/igc/select_rows.py): the rows a first pass got wrong and a feature can reach, plus a seeded share of right rows.
- [`arm_plan.py`](../tools/igc/arm_plan.py): on a machine that repeats itself, a base row on which no new rule can fire is reused token for
  token (`--reuse-from`, `--reuse-rules`); rows run shortest first and the arm stops at its first loss (`--short-first`, `--stop-on-loss`).
- [`arm_pair.py`](../tools/igc/arm_pair.py): two arms of one set row by row (both / only base / only full / neither), finishes, tokens and
  what the software did.
- [`coverage.py`](../tools/igc/coverage.py): each line is caught / should-catch with its denominator, never a firing count.

### Pairing limits
| Runner | Repeats itself? | Measured | Consequence |
|---|---|---|---|
| Strata engine, this PC (D2x, adaptive swaps, MTP drafts, CPU pool) | no | 1 of 49 and 0 of 49 replies identical between two rounds; swaps off: 0 of 8 | Compare totals over repeated rounds in rotation, not single paired runs |
| Strata engine, Colab A100 80 GB (one card, every expert resident) | yes | 49 of 49 identical in both arms, sandbox included | One round is a paired A/B; rows a rule cannot touch can be reused |
| tir4b on vLLM, Colab A100 (batched) | no, across runs | control reran 2 of 104 token-identical; first difference median token 547 | Arms in different runs are not token-paired; ±1-2 answers is noise. Options left to the developer: `VLLM_BATCH_INVARIANT=1`, both arms in one launch, or repeated rounds |
| Sampled arms (T 0.6), any machine | no, by design | — | Comparisons rest on the spread over seeds; then arms on two A100s may be compared on right answers and tokens, not seconds |

Seconds from Colab are never a speed claim: one card and no D2x placement. Strata-xeno#283 measured A100 VRAM read 1,756 GB/s against
425 (5060 Ti) and 470 (4070 SUPER).

### Colab parity (Strata-xeno#283)
The criteria were fixed before the run on the 49 questions, as a band around this PC's own spread (right 69-77 plain, 72-80 close, tokens
within 15 %, close / plain 0.43-0.59). A100: 78 plain (one above the band, because both A100 rounds are the same run: 39 + 39), 76 close,
239,028 / 129,930 tokens, ratio 0.544, Linux unit tests pass. The queue moved on that result; the L4 was dropped (27 tok/s, not reproducible).
Boot on a Colab CPU spent 620 s hashing the 92 GB model for the MIP binding (0.2 GiB/s without SHA instructions); `STRATA_IGC_BINDING_CACHE`
(f9607519) keys the hash by path, size and write time and cut the next boot to 18 s.

### Logging which mechanism acted (mip-research#11)
The inline value, the mismatch and match lines and several closes were written into the stream with no log line, so a record could not say
what acted. Fix: `log_inject(why, from)` at all 24 sites that set or extend `bridge_tokens_` prints `strata igc inject: <why> at=<token> ids=<...>`
(Strata-xeno xeno/mip-sandbox: include/strata/program/igc_learned_diagnostic.hpp); the bench cuts `engine.log` per row into `records[].events`;
`ran` gains `turn ok seconds restarted code_chars shown_chars`; `report.json` gains `argv git bundle_sha256 tokenizer_sha256`, so a pair can
prove its arms differ only in the flag under test.

### Batch slots (Strata-xeno#284)
MIP runs in the engine's slots (`--slots`): on the A100, 8 questions with `--slots 4` gave text identical to the same flags alone on 8 of 8
(14,489 tokens each), at 99.8 tok/s against about 109 alone; the two arms ran on different builds, so the speed is not a comparison
(Strata-xeno#284, last comment). It was not faster on this short workload, so slot work stopped and the code stays opt-in. `--batch N`
(`batch_step`) is a different path and has no MIP.

### Pack tokenizer bytes (Strata-xeno#293)
`tools/strata_tokenizer.py:325` and `:328` (Strata-xeno, as the issue cites them) write `merges.txt` and `tokenizer.json` with `write_text()`, so a Windows pack has CRLF and a
Linux pack LF. The MIP binding hashes raw bytes (Strata-xeno xeno/mip-sandbox: src/core/qwenputer_binding.cpp:120-137), so `bundle-v6` binds
to Windows packs only. Tokens do not change. In place: convert the VM's two files to CRLF and check the digests. Fix (not done): write every pack
file with `newline="\n"` together with a re-bind of the bundle.

### Rules the method follows
Full context in every arm (no `--max-tokens`), sampled at T 0.6 rather than greedy for rule A/Bs (greedy keeps one premise and its misses
regress on any path), the replay gate before any A100 round, the API reader beside the rule on every arm, and coverage reported as
caught / should-catch.

[^ordinary]: Counted from the stored `right` field of the round-1 records (an older rule that marked 16 right surd and set answers wrong, so simplify_surd has only 3 pairs); finished (`stop`) in both arms; ratio of summed tokens. Right answers in that round, after the fixed rule: General 197, control 209. With thinking on, no mechanism alone has raised accuracy on this broad set; what moves is tokens.
[^unpaired]: vLLM does not repeat an answer across runs (mip-research#21): control's own change (-2) is the noise floor of this table. One round each.
[^loop48]: The 24 rows were chosen because some rerun arm looped on them, and the plain column is the round-1 control, another run, scored by today's rule (`select_rows.right` on the stored replies: 27, DeepMind 20, MATH-500 7; the rule stored at its run gave 24, three `dm_simplify_surd` answers fewer; ERRATA MR-69). Aligned by (id, sample) across the two runs, A+B+V7 against plain is +12 / -2 (24 q), not a paired test (#21); only `loop-gen` and the closer arms ran in one round on the same rows and seeds. A+B and A+B+V7 differ in which answers are right (2 gained, 2 lost), within vLLM noise. Answer close turned 1 of 7 acts into a right answer; V7 fired on 17 of 48 answers. The round with every closer including `--cover-cap 32768` against a plain control on 120 fresh rows is ready and not run (compute units).
[^median]: Medians over different sets of right answers (7 vs 10 on MATH L5, 20 vs 27 on DeepMind): the arithmetic median rises because 7 more long answers now finish. The plain arm's right answers are today's rule (ERRATA MR-69). Totals over all 48 answers: plain 631,522, A+B+V7 936,996 tokens, since one answer that runs to the context end weighs 210-262k.
[^cap20k]: 20,000-token cap and an A100 40 GB, run before the full-context rule; texts identical between arms on 0 of 48, so no arm is shown to change the number right (ctrl vs ctrlb already differ by 4). The re-check rate is the result. A later 262k-context pair on these rows (`inlineclose` 41/48 vs `ctrl` 33/48) was withdrawn and is not used.
[^dm160]: The plain model hits the 4,096 cap on many answers. The hand-off rules were set while reading these same 160 rows, so 156 is a development result. A variant that led into the box and counted a rounded decimal as a restatement scored lower and was reverted. One base-right row (5409) is still wrong in pc9. On LiveBench the question reader finds a stated computation in 0 of 568 questions, so this mode applies only where the question is a calculation. Not verified here: the README's 261,731 -> 12,062 token totals and the per-answer medians and seconds; the issue gives 0.05x.
[^gsmcost]: The 0.5-0.6 s per GSM8K case came from a delivered value running one token per round (191 of 2,991 rounds, timeline of 25 cases); ceiling of the fix 5.3 %, not built. This build had neither the binding-token parser fixes (af41da64) nor the letter-adjacency refusal (1be41906) that came later.
[^limit30]: The 30 were picked as the hardest cases (every limit or loop of the 450). Off finished all 30 by itself with room, so most limit hits had been long thinking, not loops. The third-repeat close, on in these runs, was later found to end the thinking mid-work (math-3, math-119; mip-research#5).
[^gsmhard]: 20 cases have the same wrong value in both arms; 5 computed by hand show the gold is wrong, not the model. The model's own large products in off had no error, so there was no wrong sum to repair: what moves is tokens and time.
[^natural]: Not a benchmark: a fixed set from `natural_problems.py`. The run had the sidecar on; it fired 0 times, so the result belongs to the parser path. Sidecar results are withdrawn.
[^bridge]: The bridge text is fixed and replaces the model's wording; operands up to two digits; not an ABBA.
[^q49]: Right +4 net is p 0.29, no measured gain; the run answers that the close did not lower accuracy. Token drop p < 0.00001 over 49 questions. One wrong answer came from a wrong program that the close trusted. The close stays off by default (it changes outputs; replies get shorter). On LiveCodeBench every close setting lost right answers (table above).
[^humaneval]: Tasks 32 and 38 use `random` in their tests and cannot be scored in the interpreter. The token difference is one task (39).
[^hard]: First pass of a suite, not a MIP comparison: the misses decide whether a suite has room. MATH's 3 misses are right values in another form; SuperGPQA's 19 misses were the first real room. Not comparable with Table 11.
[^toolroute]: Flash-Next on the Strata engine (engine 6a3c527) on two A100s, not Qwen3.5-4B. One seed. The GPQA 13 rows are a greedy control's 7 misses + 6 right rows, the SuperGPQA 29 its 19 misses + 10 right rows (`select_rows.py`); rows picked as misses turn right on any new path by regression to the mean. HLE: the rule gave ON 5/10; the reader and a hand reading give 4/10 (a hedged exact-answer line). No call ever came inside the thinking, so the saving comes from the tool route's prompt and the thinking itself. On the greedy GPQA 13 rows a tool arm first looked like 11 vs 6; a sampled no-tool, MIP-off arm got 6 of the same 7 misses right, so those wins were the path, not the method.
[^tokens]: Inside Strata's engine the put happens in the decode loop and costs no request (Strata-xeno xeno/mip-sandbox: include/strata/core/igc_inline.hpp); that path has not been timed with the rules of `stack`. Other results withdrawn and not used anywhere here: 43/48, 0/96 regressions, `inlineclose` 41/48, the sidecar results, the latent (learned) bundle results, the "one-token windows" result (Strata-xeno#276), and the 166 tok/s prompt figure on the A100 (Strata-xeno#283).
[^port4b]: Long prompts drift: KL 0.103-0.125 at 2,048 positions on stage 3 (0.239-0.256 on stage 2), far past quantisation noise; being localised.
[^perq]: Per-question differences between arms on this PC (each arm right alone on 8) are mostly path noise: an A/A of one exe parts before any rule fires (Strata-xeno#276, A/A comment). Only totals carry.
[^r9b]: หมายเหตุ: the 7 control-only answers: 2 are the answer close's cue (`dm_div_big-9977#0` wrote 70468 for -70468 after a cue ending in `{`, since Qwen writes `{-` as one token; `stdmath-fbf10ed4#1` boxed 58, an unfinished cross-product step), 1 is the rule scorer (`stdmath-2aff3e30#0`, decimals equal to the fraction), 4 are the model's own setup. "51 of 68" is from the interim tally of 214 pairs. Since the rule fixes (`96cf412`, `2fcfbb9`) 2 of the 7 are right on both sides (2aff3e30#0, 9977#0 by its `? No` box), so 5 control-only.
