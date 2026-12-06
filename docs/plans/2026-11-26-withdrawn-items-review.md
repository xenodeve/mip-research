# What was taken out, reviewed under the rules of 2026-11-26

The developer (2026-11-26): "we no longer care whether software writes the answer"; "an intervention in the thinking that rests on
an exact computation or check counts as allowed"; "bring back for consideration what was taken out before; if it can be used, take
it". This page lists every mechanism, flag, put form, note and plan item that is withdrawn, off, cancelled, parked, test only,
"decide", not built or profile only; says why it was taken out, whether that reason still holds, and gives a verdict. It proposes
changes to the [master plan](2026-11-25-math-master-plan.md); it does not make them (the master agent does).

Made by a subagent on `cuda-mathbackend` at `adf6037`. What was **run** here is in "What was run"; everything else is **read** from
the documents named beside it. Every count carries its build label and, where the source gives it, its distinct questions and
families; where the source does not give them, this page says so. A replay's "0 wrong values" is never stated as a gain.

**ภาษาไทย:** ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([ภาษาไทย](#ภาษาไทย)).

## The verdicts in one view

Inventory: **62 rows** (table below; #10 SEAL is also inside rows 38-47, and #59 is G2, split into #16-#18). Verdicts: take back
now **1**; take back after a fix or a test **11** (for #7, #49 and #50 only a part: the rest of the item stays out); stays out **44**
(10 superseded by a mechanism built or ruled since, 10 the hidden-state group, 24 a measured harm, a hint, or a design constraint);
the developer's ruling **1** row (L18), within **5** rulings in all (below); not withdrawn **4** (listed because a source lists them
as off).

- **Take back now:** `--two-evaluators` (lenient), as the guard every value software writes into a final answer must pass.
- **Take back after a fix or a test:** `--exact-answer` and `--verified-close` (both: route the question's value through the second
  evaluator, and one integration-gate set; then they are the routing mode's reader and its write at the answer close, not flags of
  their own); `--closing-line` (fork test; its reach shrinks once software answers a fixed computation at once); `--loop-block`
  (merge into `--sandbox-open` as the loop moment; a VM stage); `--close-repeat` (only in an arm that runs model code; no measurement
  on the 4B); `--logit-value` (as the channel's soft bias, S4, never as the vLLM flag); `--check-hand`'s reader (only as a feed for
  D1 / `--wrong-path`, after D16's false flags); D3 bindings and the function a text defines (check-only memory, under the rule on a
  check against the model's own setup); the 4B LoRA (profile, A100); L18's token ban on an exact cycle (after the ruling);
  the engine's token-result bridge idea (route 1 in an engine port, later).
- **Stays out:** every hint that names a method or says what to think (`--force-after`'s sentence, `--hint-calc`, `--trust-line`,
  `--loop-hint`, `--verify-gate`'s sentence, `--whole-hint`, the engine's repeat note, START tool hints, the marked-values system line,
  `--think-hint` / `--shots`, the loop nudge, the settle line); every mechanism with a measured harm (`--suppress-recheck`, the
  ` (exact)` note, `--check-hand` as text, the old profiles, the expansion and substitution puts, the defined-function put, the 0.1 %
  slack, the whole-answer dedup closer, settle-then-wait, the sidecar); the hidden-state group (the reason, portability, holds and
  was re-affirmed); mechanisms superseded since (`--candidate-close` by `--verified-candidate-close`, `--close-fit` and the engine's
  close after a print by the same, `--loop-value` by `--closing-line`, `--verify-gate` by the candidate check, arithmetic mode by
  route 1, the "step back and only ban" question by `--wrong-path silent`).
- **Rulings:** (1) for a question software reads exactly, route 1 (answer at once) or the model thinks and software rewrites or
  returns its box; (2) L18, a ban on the token that would begin another round of an exact cycle; (3) model code in the next VM
  session (`--loop-block`, `--sandbox-open`, G2); (4) confirm that the hint flags stay out; (5) the second evaluator made mandatory
  for every value software writes into a final answer.

## The inventory

Verdicts: **now** = take back now; **after** = take back after a fix or a test; **out** = stays out; **ruling** = needs the
developer's ruling; **n/a** = not withdrawn (listed because a source lists it as off).

### Flags of `tools/igc/tir4b.py`

| # | Item | What it does (code) | Why taken out (source) | Holds today? | Verdict |
|---|---|---|---|---|---|
| 1 | `--exact-answer` | when `question_read.read_exact` reads the question as one computation, the answer-close cue carries its exact value and a last box that does not hold it is rewritten (`Rollout.exact_value`, `exact_box`, `close_answer`) | rule: "nothing writes the final answer for the model" (ERRATA MR-35 to MR-37; `docs/inject.md`) | **no**, the rule is withdrawn (`AGENTS.md`, "What software can do at once") | **after**: its value is not guarded by the second evaluator (`docs/inject.md`, "Two evaluators": "not guarded: the withdrawn `--exact-answer`"); not in any integration-gate set. Then it becomes the routing mode's reader, not a flag (Conflicts) |
| 2 | `--verified-close` | at the answer close of a fixed-computation question, the box gets the model's own spelling of the exact value it wrote (`Rollout.own_exact`, `close_answer`) | "test only" (developer, 2026-11-24): software chose the box | **no** | **after**: same guard as #1 (`read_exact` unguarded); it is in `GATE_FLAGS`. Becomes the routing mode's write at the answer close |
| 3 | `--candidate-close` | closes the thinking at a re-check starter when `CandidateAnswerTracker` (`unified_detect.py`) has a written answer confirmed by a program's print (`check_candidate_line`) | never measured live; replay claims withdrawn (MR-8, MR-9, XS-30, XS-32) | the rule did not take it out; it is a heuristic with no check of the value against the question | **out**: superseded by `--verified-candidate-close` (candidate check design, "How B differs") |
| 4 | Loop nudge (`--candidate-close` with no live candidate) | cuts an exact cycle to one round and writes `Wait, let me rethink this derivation carefully.` (`LOOP_NUDGE`, `on_loop`) | replay: acts on 18 right answers of 538 (7 arms, 4B bf16 · vLLM · A100; distinct questions not stated) (MR-10, `docs/antiloop.md`) | yes: a sentence that tells the model what to do, and it fires on transient repetition | **out** |
| 5 | `--loop-value` | before a close, puts `Computed exactly: $expr = value$` as text (`LOOP_VALUE`, `put_loop_value`) | off: adopted on 0 of 2 division rows (A100 round 5, 5 rows x 4, value put in 12 of 20, all right; 4B bf16 · vLLM · A100) | yes for the text form | **out**: superseded by `--closing-line` (the same line steered, I6) |
| 6 | `--closing-line` | at a thinking loop close on a fixed-computation question, `expr = value` steered as the thinking's last line, then the close (`mip_planner.closing_line`, `Rollout.closing_line_at_loop`) | off, queued for a fork test (master plan I6) | not a withdrawal | **after**: the fork test (T11). Replay only so far: 46 lines on 144 answers, 82 closes (4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; distinct questions not stated), values right; not a gain |
| 7 | `--check-hand` | at a line end, a wrong hand value gets `Correction (computed exactly): ... Use {right} and go on.` (`check_line`, `CORRECTION`) | measured: DeepMind 160 (160 questions, thinking off), 116 vs base 121 at 0.99x, the model redid the work by hand (4B bf16 · vLLM · L4); false corrections 6 of 6 in a replay; D16: 12 of 64 sampled flags not errors | **yes**: the false flags are still open (D16), and the text line is a correction note | **out** as text; its reader only as a feed for D1 / `--wrong-path` after D16 (**after**) |
| 8 | `--logit-value` | at an `=`, the value's next token gets +N by `logit_bias`; nothing put (`start_plan`) | kept as option: 19 vs 21 of 48 (lb1-rows, 48 questions, LiveBench + AIME/SMC, one round; 4B bf16 · vLLM · A100 40 GB), 2.8x wall time | not a rule; vLLM only | **after** as the channel's soft bias (S4: force against +8 at the same positions, built, unrun); the vLLM flag stays out |
| 9 | `--suppress-recheck` | re-check words held at logit -30 for N steps after a value | measured harm: on 24 loop rows x 2, cut answers 3 -> 9 with loop-close, tokens per right answer +43 % (4B bf16 · vLLM · A100) | **yes**, and it presses on reasoning words | **out** |
| 10 | `--seal` | a steering vector added to the residual at every `\n\n` (`install_seal`) | cut 2026-11-25 (hidden-state group) | **yes** (portability, re-affirmed 2026-11-26) | **out** |
| 11 | `--force-after N` | after N thinking tokens, `Need a short Python program here.` and a fence (`OPEN_LINE`) | a hint (ruling 2026-11-25); 4B: 56 vs 58 of 82 (AIME 2025 30, HMMT 30, MATH long 22: 82 questions, 3 sets), 0.931x tokens, 40 of 82 blocks too long (4B bf16 · vLLM · A100) | **yes**, the 2026-11-25 ruling on a sentence stands | **out**; the fence alone is `--sandbox-open force` |
| 12 | `--close-fit` | closes the thinking after a run that printed | engine analogue: math 77 vs 73 of 98 (p 0.29, unconfirmed, Flash-Next IQ2_XS · Strata-xeno · this PC); coding: every close lost (LCB 20, 14 vs 17, Flash-Next · A100) | yes: the close does not check the printed value against the question | **out**: superseded by `--verified-candidate-close` (a printed value becomes a candidate the exact check judges) |
| 13 | `--close-repeat N` | the same program N times closes the thinking | never measured on the 4B or alone in the engine | not a rule | **after**: only in an arm that runs model code, as a loop kind (a loop of whole blocks) |
| 14 | `--hint-calc` | at tedious hand arithmetic, CoRT's sentence and a fence (`HINT_OPEN`) | a hint; its only result is withdrawn (ran without `--execute`, MS-37) | yes | **out** (profile option) |
| 15 | `--trust-line` | after a run, `We don't need to doubt the accuracy of python calculations.` (`TRUST`) | a hint; the 4B re-checked a printed -530 for 12,000 tokens (one answer, lb1, S12) | yes | **out** |
| 16 | `--loop-hint` | a loop cut to one round, then `I keep going around the same idea. Let me test it with python instead.` and a fence (`LOOP_HINT`) | a hint; round 10 arm C has a smoke run and no result (G2) | yes for the sentence | **out**; the fence-alone form is `--loop-block` (#17) |
| 17 | `--loop-block` | at a thinking loop, the fence alone steered through the channel; the model writes and the block runs (needs `--channel --execute`) | G2 "decide" (model code, VM only); live smoke 2026-11-23: fence steered 17 times, code ran 14 times, 7 vs 8 of 10 (5 development rows x 2; 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4), no difference it made | the sentence rule never applied (no words); the VM constraint holds | **after**: merged into `--sandbox-open force` as one of its moments (the loop); a VM stage |
| 18 | `--verify-gate` | when all solutions of a given equation are asked, the first close opens `Before I answer, let me check each solution in the original equation with a short program.` (`GATE_OPEN`) | a hint; reach 11 MATH-500 questions (reader only); round 10 arm C smoke, no result | yes for the sentence | **out**: superseded by the candidate check (G10): software substitutes each candidate itself, no model code |
| 19 | `--whole-hint`, `--whole-plain` | open the reply asking for the whole step as one expression (`WHOLE_HINT_PLAIN`); text mode only (refused with `--channel`) | a hint; part of arithmetic mode, a development result (thinking off) | yes; and route 1 reaches the same questions with no hint | **out**: superseded by route 1 |
| 20 | `--hand-off`, `--question-value` (arithmetic mode) | software's whole value; a line restating it is cut and the answer closed with it | not withdrawn; thinking off only, development rows (157 vs 120 of 160, 4B bf16 GGUF · llama.cpp · 5060 Ti, rules written on the same 160) | its only scope is a question that is one computation (0 of 568 LiveBench) | **out**: superseded by route 1 (the same questions, no model turn) |
| 21 | Old profiles `qwen3.5-4b`, `deepseek-r1`, `qwq-32b` | `--inline-style` forms by habit (residue, bare quotient, rounded decimal) | two of their forms write false equations (MR-17) | **yes** (a put must be true under every reading) | **out** |
| 22 | `--two-evaluators` | every value MIP puts or steers is also computed by `second_eval.py` and used only where the two agree (I9) | off: built 2026-11-25, never in a live arm | not a withdrawal | **now**, lenient, and mandatory for every value software writes into a final answer (#1, #2, the routing mode) |
| 23 | `--native-tool` (with `--system`) | python offered in Qwen3.5's tool format | kept as option; 2 calls in 9 rows (4B bf16 · vLLM · A100) | not withdrawn | **n/a**: `--sandbox-available tool` is its current form |
| 24 | `--steer-needed` | a plan whose first token is the model's top choice leaves that step free | "decide" I8, then done as a measurement | closed | **n/a** |

### Engine mechanisms (Strata-xeno `xeno/mip-sandbox`)

| # | Item | What it does | Why taken out (source) | Holds today? | Verdict |
|---|---|---|---|---|---|
| 25 | The source note ` (exact)` (`--igc-sum-note`, the note in general) | ` value (exact)` after a put | on the 4B it raised the re-check word within 300 characters by +24 and +22 points; first word `wait` in 42 of 126 samples against 12 of 126 (42 points from 7 questions, 3 samples; 4B bf16 · HF transformers · A100; Strata-xeno#298); plan D3 | **yes** | **out** |
| 26 | Repeat note (`--igc-repeat-note`) | ` (already confirmed, stop checking)` on a second sight | says what to think; 10 of 294 runs ended on it, 5 with a step to go (Flash-Next · Strata-xeno; failures I7) | yes | **out** |
| 27 | Third-repeat close (`--igc-close-repeat`) | the 3rd sight of one expression closes the thinking | engine only; unconfirmed (MR-3); cuts work: 61 of 294 runs ended on it, 6 wrong on answerable questions (I8) | yes; tir4b's echo guard covers the case without a close | **out** |
| 28 | Close after a print (`--igc-sandbox-close`) | `</think>` once a program printed | as #12 | yes | **out**: superseded by `--verified-candidate-close` |
| 29 | Hypothesis-loop rules (draft, call, expect, why, gate, pass-close) | coding: run drafts, `Wait, this does not match ... Why?` | coding scope; greedy, 10 LCB rows; "a real mismatch, then a pass" 0 in every arm (MS-15 to MS-19) | yes for mathematics (G3 deferred) | **out** (coding track) |
| 30 | Falsify, verify, brute force (`--igc-sandbox-falsify`, `-verify`, `-brute`) | lines that ask the model to break or verify a draft | no completed arm | coding scope | **out** (coding track) |
| 31 | START tool hints (`--hint-after`, `--hint-at`) | START's words and an open call | a hint; MMLU-Pro long 19: line hint 11 vs 16 with no tool (Flash-Next · A100, greedy; S11) | yes | **out** |
| 32 | System line on marked values | "marked values come from a calculator" | 49 vs 52 of 60 selected cases, re-check sentences 290 -> 333, a new loop copying `(already confirmed)` (Flash-Next · Strata-xeno, one run per arm) | yes | **out** |
| 33 | `--think-hint`, `--shots`, tool-rules files | text after `<think>`, few-shot exemplars, mandatory tool rules | built for queued arms; no result (`docs/inject.md` [^prompthints]) | hints | **out**; **no measurement exists** |
| 34 | Token-result bridge | `The result is N.`, `</think>` and the digits, software's | rests on the learned controller's first-anchor call (cut); X276-10 unconfirmed | the rule against writing is gone; the controller dependency holds | **after** only as an idea: route 1 in a later engine port (S10), from the text reader, not the controller |
| 35 | Sidecar (natural-language firing) | a trained classifier fires a calculation on words | withdrawn results (X276-13, -18, -20): offline precision did not predict live firing | yes; it also needs training per model | **out** |
| 36 | Qwenputer | a compiled circuit computes | about 5 s a call, firmware errors (C5) | yes | **out** (replaced by ABI1-3 and the MathBackend) |
| 37 | Engine `UnifiedDetector` latent fusion | fuses latent signals with the exact parse | its latent inputs are cut; the tir4b wiring is read-only (D6) | the exact gate part lives on in D6 | **n/a** (D6 open) |

### The hidden-state group (cut 2026-11-25)

| # | Item | Verdict |
|---|---|---|
| 38-47 | Residual probes; readiness classifier and head; activation observation; output mapper; controller assembly; adapter artifact and `igc_prefix_probe`; residual read probe; residual write probe; SEAL (#10); `hidpos_probe.py` | **out**. The reason holds: a head per model and an engine that exposes activations, which a module any engine plugs in cannot assume; the developer re-affirmed it on 2026-11-26 ("Deep, and still for every model and easy to plug in": no hook beyond the channel). Two of them have a measured harm besides: the residual write rewrote right values at up to 59 of 60 control points (XS-18); bundle v2 0 of 120 in-scope calls (X276-4). What the readiness head was for (when to close) is served by the token probabilities (S14) and the verified candidate close (G12); ThinkBrake, the token-level version, never fired in 47 doubt loops. |

### Put forms, notes and rules measured and not built

| # | Item | Why taken out (source) | Holds today? | Verdict |
|---|---|---|---|---|
| 48 | Expanding a product at `=` | out of sample, 207 puts would differ from the value the model writes next (`AGENTS.md`, "Every new put form") | yes: a wrong value in the middle of a derivation | **out** as a put |
| 49 | Substituting a value set on the same line | same measurement | yes as a put | **out** as a put; **after** as D3's check-only binding table (a check against the model's own setup may name a contradiction, never close: `AGENTS.md`, 2026-11-26) |
| 50 | The function a text defines (`f(2)` after `f(y) = ...`) | the latest definition put a wrong value at 11 places (MR-12) | yes as a put | **out** as a put; **after** as check-only memory with D3 / D13 |
| 51 | The 0.1 % slack on whole-number `=` | fitted on a development set (MR-16) | yes | **out** |
| 52 | The whole-answer dedup closer (3rd sight of an expression) | would cut or nudge 41 of 48 stored answers (XS-33) | yes | **out** |
| 53 | The question reader off in round 9, no reason recorded | an omission, not a decision (`AGENTS.md`; failures D1) | the reader is on in the stack as `--question-line` (`read_exact`) | **n/a**: close failures D1 and the coverage plan's slot 1 as done |

### Plan items (master plan, decide layer, settle plan)

| # | Item | Why taken out (source) | Holds today? | Verdict |
|---|---|---|---|---|
| 54 | L9, a settle or confirm line | a line alone ended 7 of 49 doubt loops against the close's 31 (settle probe) | yes; the 2026-11-26 exception covers a path proved false, not a confirmation | **out** |
| 55 | L10, wait for a relapse; ThinkBrake | 16 of 49 against 31; ThinkBrake never fired in 47 | yes (measured) | **out** |
| 56 | Decide layer v1, "settle first, close if the loop resumes" | withdrawn by the same probe (16 vs 31) | yes | **out** |
| 57 | L3, close when the value asked for is written and verified | open | superseded by G12 / `--verified-candidate-close` | **out** (close L3 as superseded) |
| 58 | "Waiting on the developer": step back and only ban the wrong continuation | a question to the developer | answered by ruling C: `--wrong-path silent` | **out** (close as superseded) |
| 59 | G2, model-written code (`--loop-block`, `--verify-gate`, `--loop-hint`) | "decide" | split: #16, #17, #18 | see those rows |
| 60 | T5, round 10's full run (73 x 2 x 3, 11-13 h) | "decide" | its arms predate the channel stack and today's routes; frozen10 is read | **out** (close as superseded by the next session's plan) |
| 61 | L18, the ladder of loop acts and the nudge at a line start (a ban on a token that is not a value) | needs the developer's ruling (presses on the reasoning) | partly changed: an exact cycle is an exact fact about the text | **ruling** |
| 62 | The 4B LoRA for block use (`tir4b_train.py`) | built, never measured (no compute units, MS-35) | a profile option by the 2026-11-26 rule | **after** (profile arm; an A100 for training), low in the order |

Deferred and not withdrawn, unaffected by today's rules: S5 (slot rollback), S10 (ports), C3 and C4 (CUDA), G3 (the rest of the
Sandbox track), C5 and T7 (developer questions). The reasons stated in the master plan still hold.

## Hints: every measurement on record

The developer asks whether hints were measured to make the model re-check more, and leans to keeping them out ("we already
intervene on the token stream, so a hint is probably the worse way"). Here is every comparison on record of inserted text against no
text or against a token-level act.

| Text put in | Compared with | Result | Build · n · distinct questions | Source |
|---|---|---|---|---|
| ` (exact)` after a value | a bare new line | re-check word within 300 characters +24 and +22 points (41 -> 65 %, 35 -> 57 %); first word `wait` 42 of 126 against 12 of 126 | 4B bf16 · HF transformers · A100; 42 points from 7 questions, 3 samples per arm and point | Strata-xeno#298; `docs/inject.md` |
| `This value is exact and final.` | a bare new line | re-check +27 and +35 points | same | same |
| ` (exact)` removed | with the note | +26.6 % tokens without it, p 0.0385, one of four comparisons, median unchanged, one run per arm, not paired (the opposite sign) | Flash-Next IQ2_XS · Strata-xeno; 49 questions | X276-34 (unconfirmed) |
| a put value (plain), doubt words within 40 tokens | the model's own values | 4.1 % against 15.2 % | build not named on the README row (the A100 best-config arms by context); distinct questions not stated | README "Accuracy audit", `scripts/put_reject.py` |
| text puts (B) against steered values (CH) | each other, doubt words within 40 tokens | B 26.5 % of 4,117 values, CH 20.2 % of 5,748, A 17.4 % of 8,622; not paired, so not a measure of text against steer | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; round 10 short run, 19 rows x 2 seeds (distinct questions 19, families not stated) | [round 10](2026-11-13-round10.md) |
| the fixed-question line, text (B) and steered (CH) | each other | the thinking closed within 1,000 tokens on 8 of 20 (B) and 6 of 20 (CH); 19 of 20 right in each; mostly not taken as given | same run; distinct questions not stated | round 10 |
| values through the channel | the same values put as text | 21 vs 19 of 32, p = 0.39: no gain beyond noise | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; 16 missed rows x 2 | `docs/INDEX.md` |
| settle line, outside voice (`Checked exactly: ... holds.`) | nothing / the close | ended the loop right 7 of 49 against plain 2 and close 31 | 4B NVFP4 W4A8 · llama.cpp · PC layer; 49 loop prefixes of round 9, seed 1 (distinct questions not stated on the plan page) | [settle plan](2026-11-10-settle-adoption-plan.md); the developer's "6 of 38 against 26 of 38" is the first sample of the same probe |
| the same in the model's voice; with re-check words held down 200 tokens | as above | 6 and 8 of 49 | same | same |
| settle line and the close at once | the close alone | 32 vs 31 (noise), 174k vs 213k tokens | same | same |
| `Computed exactly: $expr = value$` before the close (`--loop-value`) | the close alone | put in 12 of 20, right every time; adopted on 0 of 2 division rows | 4B bf16 · vLLM · A100; 5 rows x 4 | A100 round 5, `docs/antiloop.md` |
| `Correction (computed exactly): ...` (`--check-hand`) | base | 116 vs 121 of 160, 0.99x tokens; the model redid the work by hand after each of 22 corrections on 17 rows | 4B bf16 · vLLM · L4, thinking off; 160 DeepMind questions | mip-research#12 |
| `Wait, let me rethink this derivation carefully.` (loop nudge) | none | replay only: acts on 18 right answers; no effect measured | 4B bf16 · vLLM · A100 stored arms, 538 answers of 7 arms | MR-10 |
| `Need a short Python program here.` + fence every N tokens | once | "forcing every N tokens looped" (no numbers on record) | Flash-Next · Strata-xeno | `tir4b.py` docstring |
| the Sandbox with no forcing and no close | plain | 1.50x plain tokens, 11 vs 11 right | Flash-Next · Strata-xeno · this PC (question count not stated in the row) | MS-1 |
| `Need a short Python program here.` + fence at 512 | base | 56 vs 58 of 82, 0.931x; 40 of 82 blocks too long (reasoning in comments) | 4B bf16 · vLLM · A100; 82 questions, 3 sets | `docs/benchmarks.md`; failures S7 |
| the same + close after a print | plain | 77 vs 73 of 98, p 0.29; coding 14 vs 17 (LCB 20) | Flash-Next · Strata-xeno (PC), · A100 | MS-3, MS-5 |
| CoRT's hint (`--hint-calc`) | control | not counted: the blocks never ran (MS-37) | 4B bf16 · vLLM · A100; 10 rows | **no valid measurement exists** |
| CoRT's trust line | none | the 4B re-checked a printed -530 for 12,000 tokens | one answer (lb1) | failures S12 (an observation, not a comparison) |
| `--loop-hint`, `--verify-gate` sentences | none | round 10 arm C: a smoke run, no result | 4B NVFP4 W4A8 · llama.cpp · PC layer | G2; **no measurement exists** |
| START line hint at 512 tokens | no tool | MATH long 21 vs 21 at 0.65x; MMLU-Pro long 11 vs 16 (the hint cut the reading of the question) | Flash-Next · A100, greedy; 22 and 19 questions | `docs/sandbox.md`; failures S11 |
| system line on marked values | none | 49 vs 52 of 60; re-check sentences 290 -> 333; a new loop copying the note | Flash-Next · Strata-xeno; 60 selected cases, one run per arm | `docs/inject.md` |
| the bench's own suffix `Give the final answer as a single number` | (no arm without it) | quoted by the model as its reason to box a decimal (4138#1) | 4B NVFP4 W4A8 · llama.cpp · PC layer | failures P1, `docs/inject.md` |
| repeat note `(already confirmed, stop checking)` | none | 10 of 294 runs ended on it, 5 with a step to go; the three wordings never compared | Flash-Next · Strata-xeno | failures I7 |
| the question's own words put back (`--question-quote`) | none | replay: 15 of 442 answers, every one a real miscopy; live short run: `simplify_surd-3480` right on both seeds with it (A one of two) | 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; one question live | failures P4, P5 |
| `--think-hint`, `--shots` | none | **no measurement exists** | | `docs/inject.md` |

**What this record says.** Every comparison of an outside sentence that comments on a value or on the work (the note, `This value
is exact and final.`, the marked-values line, the trust line, the repeat note) went the same way where it was measured: more
re-checking, or no gain. No sentence ended a doubt loop by itself (6-8 of 49); what ended them was the close. Sentences that open a
tool or a block on a schedule cost right answers on reading-heavy questions (MMLU-Pro 11 vs 16) or wrote blocks too long (40 of
82). The only text that did its job is text with no advice in it: the question's own words when the model miscopied them, a plain
value, and the short final-answer cue that ends a phase. **No measurement on record compares a hint with a token-level act on the
same positions**: the channel-against-text comparison (21 vs 19 of 32) is a value delivered two ways, not a hint, and the doubt-word
rates of round 10 are not paired. So the developer's lean is supported by the record; it is not proved by a paired test.
**Verdict for every hint that names a method or says what to think: stays out** (profile option at most).

**What the same record implies for today's new text acts** (each settled by its fork test, not by this page):

- `--wrong-path reason` (the fact and `So this value is not the answer, and this path is wrong; another path is to be tried.`): the
  record gives the most reason to distrust it. Its sentence is the kind measured above (an outside voice saying what to think,
  next of kin to the loop nudge and the settle line, which ended 6-8 of 49 loops), and `This value is exact and final.` raised
  re-checks by 27-35 points. Expect more re-checking and a restart of the same path, not a new path.
- `--wrong-path fact` (the failing condition with both values): its nearest record is `--check-hand`'s correction line, which the
  model read and then redid by hand (116 vs 121), and the settle line (7 of 49). Unlike both, it states no right value and no advice,
  only a checkable falsehood; the record does not cover that case. Moderate distrust; the fork test against `silent` decides.
- `--wrong-path silent` (a ban for one step, no text) is the token-level act the record leans toward; it has no measurement either.
- The writing-convention system line: the record's two system lines both changed behaviour in ways not asked for (the marked-values
  line 49 vs 52 and a copied loop; the `single number` suffix, the model's stated reason to box a decimal). A line that states only a
  convention is new, but the record gives reason to expect side effects; the paired-control gate the rule already sets is the
  right one, with the doubt-word rate and the share of answers that copy the line's wording reported beside it.
- Labelled lines (software forces only the label, the model fills it): the closest record is mixed. The final-answer cue is a label
  of this kind and did its job (minus on gold-negative values 41 -> 100 of 112); the forced block with a sentence is the opposite
  case (40 of 82 too long). A label with no words beyond the label's own is nearer the cue; reason to trust it more than the system
  line, not proof.

## Take back now, and after a fix: the evidence on record

**`--two-evaluators` (I9), now.** Replay (`scripts/pc/two_eval_replay.py`, every stored put in `results/**/records.json`; 4B NVFP4
W4A8 · llama.cpp(+MIP) · PC layer, development rows): of 25,749 stored values the two evaluators agree on 25,724, differ on 11, the
second does not read 14; lenient refuses the 11 (10 are `a / b \times 10^k`, 1 `\sin(45)`, all with two readings); through the
planner on the 144 stored answers of `results/token-channel`, lenient removes 0 plans; 0.02 ms a check (`docs/inject.md`). This is a
value check, not a gain; it is the guard the new rule needs ("a wrong answer written by software is the one finding that stops the
mechanism"). Gate still to pass: the integration gate set `two-evaluators` with the rest of the stack (it is in `GATE_FLAGS`).

**`--exact-answer`, after a fix.** Evidence (class written by software, on DeepMind rows only, every question one fixed computation,
so the test bed measures software answering, not guidance): replay on round 9 (4B NVFP4 W4A8 · llama.cpp · PC layer, General arm,
stored text, rule-scored): 24 acts, 16 wrong -> right, 0 right -> wrong, on 10 distinct questions in DeepMind `div_big`,
`mul_div_longer` and `simplify_surd` by the ids `docs/inject.md` names (5070, 2783, 4138, 9977, 9951, 9991, 1395, 1505, 3480, 9937;
the family of 9977 and 9951 not checked here). Targeted live run (2026-11-11, code `6c9331e`, same build, both cards): 22 of 22 by the
rule against 7 of 22 for round 9's stored answers, 11 questions x 2 seeds, 13 acts all values right; not paired (llama.cpp does not
repeat), and 4 answers moved with no act. A replay's 0 wrong values is not a gain; the live 22 vs 7 is unpaired. The fix: the
question's value goes through the second evaluator (and the ambiguity grammar's refusal) before it is written; one integration-gate
set with it on the channel stack (its answer-end path, `exact_box` at an end of turn in the answer phase, is not exercised by any
current set). Its gate after that: a fresh frozen set, paired, a wrong written answer stops it.

**`--verified-close`, after a fix.** Evidence: frozen10 (48 rows x 2 seeds, every question one fixed computation; 4B NVFP4 W4A8 ·
llama.cpp+MIP · Colab L4): A 90 / B 93 of 96 by the rule, 3 vs 0 alone right, p = 0.125, 0 right -> wrong; 5 forced, all `div_big`,
gold boxed on all 5 (distinct questions among the 5 not stated); by the exact scorer A 90 / B 94 strict (p = 0.0625) (master plan T1,
ERRATA MR-41). Not beyond noise. The same fix as `--exact-answer` (`own_exact` reads `read_exact` unguarded).

## What was run (by this subagent, on this PC, at `adf6037`)

- `python -m unittest tools.test_igc_tir4b tools.test_candidate_wiring tools.test_loop_block tools.test_sandbox_available
  tools.test_sim_replay`: **206 tests, OK** (1 skipped). Covers `--exact-answer` (5 tests: the rounded decimal boxed exact, any
  other value, a value already exact left alone, a surd question, the cue carrying the value), `--loop-value`, `--check-hand`,
  `--hint-calc`, `--force-after`, the repeated-program close, `--logit-value`'s bias, the candidate close and the loop nudge,
  `--loop-block`, the refusals of `--sandbox-available`.
- `python -m unittest tools.test_verified_close tools.test_igc_question_read tools.test_loop_class tools.test_closing_line
  tools.test_candidate_check tools.test_igc_round10_fixes tools.test_factor_fact tools.test_loop_trim tools.test_relation_put
  tools.test_answer_class tools.test_integration_gate tools.test_igc_seal tools.test_igc_hidpos_probe`: **127 tests, OK** (1 skipped).
- `python -m unittest tools.igc.test_second_eval tools.igc.test_i9_wiring tools.igc.test_ambiguity tools.test_exact_score`:
  **73 tests, OK**.
- argparse: `tir4b.main` with a stub for `run` accepts every flag reviewed (43 flag forms, from `--exact-answer` to `--greedy`).
- In the integration gate's flag sets (`scripts/colab/smoke_l4.py` `STACK` and `GATE_FLAGS`, read): `--verified-close`,
  `--closing-line`, `--two-evaluators` (both policies), `--factor-fact`, `--loop-trim`, `--relation-put`, `--suppress-wrong`,
  `--verified-candidate-close`, `--wrong-path` are; `--question-line`, `--question-quote`, `--answer-rewind`, `--letter-count`,
  `--approx-put`, `--long-value` are in `STACK`; `--exact-answer`, `--loop-value`, `--check-hand`, `--candidate-close`,
  `--logit-value`, `--whole-hint`, `--hand-off`, `--question-value`, `--close-fit`, `--close-repeat`, `--hint-calc`, `--loop-hint`,
  `--verify-gate`, `--force-after` are not; `--loop-block`, `--sandbox-open` are left out on purpose (they need `--execute`).
- **Not run:** the integration gate with `EXTRA="--exact-answer"`: it stopped at once with `no tokenizer.json in
  C:\Users\top00\mip-work\q4b-hf`; no Qwen3.5-4B tokenizer is on this PC (`~/mip-work` has no `q4b-hf`, the Hugging Face cache has
  no snapshot). So whether `--exact-answer` runs with the channel stack is **not shown**; it is listed as "after a test".

## Conflicts with the mechanisms being built today

| Taken back | Today's mechanism | Relation | Proposal |
|---|---|---|---|
| `--exact-answer`'s cue route | routing mode, route 1 (software answers a fixed computation at once) | both rest on `read_exact`; with route 1 on, the thinking never runs for those questions, so the cue route never fires | duplicate: route 1 takes the reader, the spelling (`spelled`) and the box reading (`_holds`, `model_spelling`); `--exact-answer` is not kept as a flag of its own |
| `--exact-answer`'s box rewrite | routing mode, "returns a false answer to the thinking" | two acts on one finding (the model's box is not the question's value): rewrite it, or send it back | one finding, one act per arm; the ruling (1) chooses the default |
| `--verified-close` | routing mode, "writes a verified value" | the same route, at the answer close, for fixed-computation questions only; the routing mode generalises it through `candidate_check` | merge: `--verified-close` becomes the routing write at the answer close |
| `--verified-close` | `--verified-candidate-close` | different acts: one writes the box (class written by software, the model's verified value), the other closes the thinking and the model answers (the model's own) | both kept; on one answer, the thinking close comes first and the answer close then rarely fires |
| `--closing-line` | route 1 | with route 1 on, no loop closes on a fixed-computation question | keep for arms with route 1 off; its fork test is still the measure |
| `--loop-block` | `--sandbox-open force` | the same act (the fence alone), at a loop against at the gate's `block would pay` point | merge: the loop becomes one of `--sandbox-open`'s moments; one flag |
| `--check-hand`'s reader | D1 strict checker + `--wrong-path` | `--wrong-path fact` is the channel-era successor of the correction line, without the right value | the reader only as an input to D1 where its readings are exact; no text of its own |
| `--logit-value` | S4 soft bias, `--sandbox-open bias` | the same idea on the channel | the S4 experiment, not the vLLM flag |
| `--candidate-close` | `--verified-candidate-close` | the old one closes on agreement of methods, the new one on an exact check against the question | superseded |
| `--verify-gate` | the candidate check (G10) | software substitutes each candidate itself | superseded |
| `--two-evaluators` | every route that writes | the guard | on (lenient) in every arm with route 1 or a write |

## Proposed changes to the master plan (for the master agent)

Reopen or change:
- **I9** (two evaluators): "built, replayed, off" -> "take back: on (lenient) in every arm where software writes a final answer;
  the guard of route 1, `--verified-close` and `--exact-answer`'s reader; gate: the integration-gate set with the stack".
- **I1** (the class of equal forms): its note "no handling since `--exact-answer` was withdrawn" -> "handled by the routing mode
  (route 1 and the write); `--exact-answer`'s reader and spelling reused there".
- **L7** (a close too early): add "`--exact-answer` / `--verified-close` taken back as the routing write (withdrawal rule gone,
  2026-11-26); fix first: `read_exact` through the second evaluator".
- **"Waiting on the developer"**: remove "`--verified-close` (after T1)" (answered by the 2026-11-26 rule); remove "step back and only
  ban" (answered by ruling C, `--wrong-path silent`); add rulings (1)-(5) below.
- **G2** -> split: `--verify-gate` closed, superseded by G10; `--loop-hint` closed, a hint (stays out; profile option);
  `--loop-block` merged into G11 as the loop moment, a VM stage.
- **S4**: note that `--logit-value` stays out as a flag; the experiment is the channel bias.
- **D3**: note the 2026-11-26 rule on a check against the model's own setup as its use (contradiction named, never a close); the
  defined-function reading (MR-12) joins it as check-only memory.
- **L18**: the ruling (2) below.
- New backlog item (not Next up): "`read_exact` through the second evaluator before any written answer" (reach: the 10 distinct
  round-9 questions the `--exact-answer` replay moved, and frozen10's 5 forced answers; a fix of a few lines in `tir4b.py`, owned by
  the agent building the routing mode).

Close as superseded or done:
- **L3** (superseded by G12, `--verified-candidate-close`).
- **T5** (round 10's full run: superseded by the next session's plan).
- **L9, L10** stay cancelled (reasons measured and holding).
- failures **D1** and the coverage plan's slot 1 (the question reader is on as `--question-line`).

Stages for the next Colab session (names only; the plan file may not exist yet):
1. On the PC before any VM: the integration gate with `--exact-answer` (fixed) and `--two-evaluators` in the routing arm's set; it
   needs the Qwen3.5-4B tokenizer on this PC, which is missing today.
2. The routing arm (route 1 + write + return, `--two-evaluators` lenient) against the stack, paired, on a fresh frozen set; report the
   share of questions that are one fixed computation, and the classes.
3. The fork tests of the bank (T11): `--closing-line` at loop closes (with route 1 off), `--wrong-path silent / fact / reason`.
4. Only if ruling (3) allows model code on the VM: `--sandbox-open force` with the loop moment (`--loop-block` merged), `--execute`.

## Rulings needed

1. **A question software reads exactly** (`read_exact`, two evaluators agree, no second reading): answer at once (route 1), or let the
   model think and then rewrite its box, or send a wrong box back to the thinking? Recommendation: route 1 by default (cheapest, the
   same value); return to the thinking where route 1 is off; the rewrite only as its own arm, class "written by software".
2. **L18:** may MIP ban, for one step, the token that would begin another round of an exact cycle (a fact about the text, checked
   exactly), counted and fork-tested? Recommendation: yes, only on an exact cycle, never on a doubt loop's words.
3. **Model code on the next VM** (`--sandbox-open`, `--loop-block`, G2). Recommendation: one stage, last in the session, fence alone.
4. **Hints** (`--force-after`'s sentence, `--hint-calc`, `--trust-line`, `--loop-hint`, `--verify-gate`'s sentence, `--whole-hint`):
   confirm they stay out. Recommendation: stay out; no new hint arm until a paired test against a token-level act at the same
   positions exists.
5. **The second evaluator mandatory** for every value software writes into a final answer. Recommendation: yes (lenient); strict
   where the second evaluator reads the notation.

---

# ภาษาไทย

## ทบทวนสิ่งที่ถูกถอดออก ภายใต้กฎของวันที่ 2026-11-26

ผู้พัฒนา (2026-11-26): "เราไม่สนแล้วว่า software จะเป็นคนเขียนคำตอบ"; "การแทรกแซงในการคิดที่อิงการคำนวณหรือการตรวจที่แม่นยำ
ถือว่าทำได้"; "เอาสิ่งที่เคยถอดออกกลับมาพิจารณา ถ้าใช้ได้ก็เอา" หน้านี้รวบรวมทุกกลไก flag รูปแบบการใส่ค่า note และรายการในแผนที่ถูกถอน
ปิด ยกเลิก พักไว้ ทดสอบเท่านั้น "รอตัดสิน" ยังไม่สร้าง หรือเป็นแค่ตัวเลือก profile บอกว่าถอดออกเพราะอะไร เหตุผลนั้นยังใช้อยู่หรือไม่ และ
ให้คำตัดสิน หน้านี้เสนอการแก้แผนแม่บท ([master plan](2026-11-25-math-master-plan.md)) แต่ไม่แก้เอง (master agent เป็นคนแก้)

ทำโดย subagent บน `cuda-mathbackend` ที่ `adf6037` สิ่งที่ **รันเอง** อยู่ในหัวข้อ "สิ่งที่รัน" ที่เหลือ **อ่าน** จากเอกสารที่ระบุไว้ ทุก
จำนวนมีป้าย build และจำนวนโจทย์ที่ต่างกันกับ family ถ้าแหล่งระบุ ถ้าไม่ระบุก็บอกว่าไม่ระบุ "ค่าผิด 0" ของ replay ไม่นับเป็นผลได้

## คำตัดสินโดยรวม

รายการทั้งหมด **62 แถว** (#10 SEAL อยู่ในแถว 38-47 ด้วย และ #59 คือ G2 ที่แยกเป็น #16-#18) คำตัดสิน: เอากลับตอนนี้ **1**; เอากลับหลังแก้
หรือหลังทดสอบ **11** (#7, #49, #50 เอากลับแค่บางส่วน ที่เหลืออยู่นอก); ยังอยู่นอก **44** (10 มีกลไกใหม่มาแทน 10 เป็นกลุ่ม hidden state 24 มีผลเสีย
ที่วัดได้ เป็น hint หรือติดข้อจำกัดของการออกแบบ); ต้องให้ผู้พัฒนาตัดสิน **1** แถว (L18) ใน ruling ทั้งหมด **5** ข้อ (ข้างล่าง); ไม่ได้ถูกถอน **4**
(ใส่ไว้เพราะมีแหล่งระบุว่าปิดอยู่)

- **เอากลับตอนนี้:** `--two-evaluators` (lenient) เป็นตัวกันที่ทุกค่าที่ software เขียนเป็นคำตอบสุดท้ายต้องผ่าน
- **เอากลับหลังแก้หรือทดสอบ:** `--exact-answer` และ `--verified-close` (ทั้งคู่: ส่งค่าของโจทย์ผ่านตัวประเมินที่สอง และผ่าน integration gate
  หนึ่งชุด จากนั้นเป็นตัวอ่านของ routing mode และการเขียนตอน answer close ไม่ใช่ flag แยก); `--closing-line` (fork test; ขอบเขตแคบลงเมื่อ
  software ตอบโจทย์คำนวณตายตัวทันที); `--loop-block` (รวมเข้า `--sandbox-open` เป็นจังหวะที่ loop; ขั้นบน VM); `--close-repeat` (เฉพาะ arm ที่รัน
  code ของ model; ยังไม่เคยวัดบน 4B); `--logit-value` (ในรูป soft bias ของ channel, S4 ไม่ใช่ flag ของ vLLM); ตัวอ่านของ `--check-hand` (เป็น
  input ให้ D1 / `--wrong-path` หลังแก้ false flag ของ D16); ตาราง binding ของ D3 และฟังก์ชันที่ข้อความนิยาม (หน่วยความจำไว้ตรวจเท่านั้น ตามกฎ
  เรื่องการตรวจเทียบ setup ของ model เอง); LoRA ของ 4B (profile, A100); การ ban token ของ L18 บน exact cycle (หลังผู้พัฒนาตัดสิน); แนวคิด
  token-result bridge ของ engine (route 1 เมื่อพอร์ตเข้า engine ภายหลัง)
- **ยังอยู่นอก:** ทุก hint ที่บอกวิธีหรือบอกว่าให้คิดอะไร (ประโยคของ `--force-after`, `--hint-calc`, `--trust-line`, `--loop-hint`, ประโยคของ
  `--verify-gate`, `--whole-hint`, repeat note ของ engine, tool hint แบบ START, system line เรื่องค่าที่มีเครื่องหมาย, `--think-hint` / `--shots`,
  loop nudge, settle line); ทุกกลไกที่มีผลเสียที่วัดได้ (`--suppress-recheck`, note ` (exact)`, `--check-hand` แบบข้อความ, profile เก่า, การใส่ค่าแบบ
  กระจายผลคูณและแทนค่า, การใส่ค่าฟังก์ชันที่ข้อความนิยาม, slack 0.1 %, ตัวปิดที่นับซ้ำทั้งคำตอบ, settle แล้วรอ, sidecar); กลุ่ม hidden state
  (เหตุผลเรื่องพกพาได้ยังใช้ และผู้พัฒนายืนยันอีกครั้ง); กลไกที่มีของใหม่แทน (`--candidate-close` แทนด้วย `--verified-candidate-close`,
  `--close-fit` และการปิดหลัง print ของ engine ก็เช่นกัน, `--loop-value` แทนด้วย `--closing-line`, `--verify-gate` แทนด้วยตัวตรวจคำตอบ,
  arithmetic mode แทนด้วย route 1, คำถาม "ถอยแล้ว ban อย่างเดียว" ตอบแล้วด้วย `--wrong-path silent`)
- **ต้องตัดสิน:** (1) โจทย์ที่ software อ่านได้แม่นยำ: ตอบทันที (route 1) หรือให้ model คิดแล้ว software เขียนทับหรือส่งกล่องคำตอบกลับไป
  คิดใหม่; (2) L18 การ ban token ที่จะเริ่มรอบใหม่ของ exact cycle; (3) code ของ model ใน VM รอบหน้า (`--loop-block`, `--sandbox-open`, G2);
  (4) ยืนยันว่า flag ที่เป็น hint ยังอยู่นอก; (5) ให้ตัวประเมินที่สองเป็นข้อบังคับสำหรับทุกค่าที่ software เขียนเป็นคำตอบสุดท้าย

## รายการทั้งหมด

คำตัดสิน: **now** = เอากลับตอนนี้; **after** = เอากลับหลังแก้หรือทดสอบ; **out** = ยังอยู่นอก; **ruling** = ต้องให้ผู้พัฒนาตัดสิน; **n/a** = ไม่ได้ถูก
ถอน (ใส่ไว้เพราะมีแหล่งระบุว่าปิดอยู่)

### Flag ของ `tools/igc/tir4b.py`

| # | รายการ | ทำอะไร (code) | ถอดเพราะ (แหล่ง) | ยังใช้อยู่ไหม | คำตัดสิน |
|---|---|---|---|---|---|
| 1 | `--exact-answer` | เมื่อ `question_read.read_exact` อ่านโจทย์เป็นการคำนวณเดียว ประโยคปิดคำตอบใส่ค่าแม่นยำ และกล่องสุดท้ายที่ไม่ใช่ค่านั้นถูกเขียนทับ (`Rollout.exact_value`, `exact_box`, `close_answer`) | กฎ "ไม่มีอะไรเขียนคำตอบสุดท้ายแทน model" (ERRATA MR-35 ถึง MR-37) | **ไม่** กฎถูกถอนแล้ว | **after**: ค่าไม่ได้ผ่านตัวประเมินที่สอง (`docs/inject.md`); ไม่อยู่ในชุด integration gate ใดเลย จากนั้นเป็นตัวอ่านของ routing mode |
| 2 | `--verified-close` | ตอน answer close ของโจทย์คำนวณตายตัว กล่องได้ค่าที่ model เขียนเองในรูปที่ model สะกด (`own_exact`, `close_answer`) | "ทดสอบเท่านั้น" (2026-11-24): software เลือกกล่อง | **ไม่** | **after**: ตัวกันเดียวกับ #1; อยู่ใน `GATE_FLAGS` แล้ว กลายเป็นการเขียนของ routing mode ตอน answer close |
| 3 | `--candidate-close` | ปิดการคิดที่คำเริ่ม re-check เมื่อ `CandidateAnswerTracker` มีคำตอบที่ print ของโปรแกรมยืนยัน | ไม่เคยวัดจริง; ผล replay ถูกถอน (MR-8, MR-9, XS-30, XS-32) | ไม่ได้ถอดเพราะกฎ; เป็น heuristic ไม่ตรวจค่ากับโจทย์ | **out**: แทนด้วย `--verified-candidate-close` |
| 4 | Loop nudge | ตัด cycle เหลือรอบเดียวแล้วเขียน `Wait, let me rethink this derivation carefully.` | replay: ทำงานบนคำตอบถูก 18 จาก 538 (7 arm, 4B bf16 · vLLM · A100; ไม่ระบุจำนวนโจทย์) | ใช่: เป็นประโยคบอกให้ทำ และทำงานกับการซ้ำชั่วคราว | **out** |
| 5 | `--loop-value` | ก่อนปิด ใส่ `Computed exactly: $expr = value$` เป็นข้อความ | ปิด: ใส่ 12 จาก 20 ถูกทุกครั้ง แต่ model ไม่ใช้ใน 2 จาก 2 ข้อหาร (5 ข้อ x 4; 4B bf16 · vLLM · A100) | ใช่สำหรับแบบข้อความ | **out**: แทนด้วย `--closing-line` |
| 6 | `--closing-line` | ตอนปิด loop ของโจทย์คำนวณตายตัว steer `expr = value` เป็นบรรทัดสุดท้ายของการคิด แล้วปิด | ปิด รอ fork test (I6) | ไม่ใช่การถอน | **after**: fork test (T11) ตอนนี้มีแค่ replay: 46 บรรทัดใน 144 คำตอบ 82 ครั้งที่ปิด (4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; ไม่ระบุจำนวนโจทย์) ค่าถูก แต่ไม่ใช่ผลได้ |
| 7 | `--check-hand` | ค่าที่คำนวณมือผิดได้บรรทัด `Correction (computed exactly): ...` | วัดแล้ว: DeepMind 160 ข้อ ปิดการคิด 116 ต่อ base 121 ที่ 0.99x model ทำงานซ้ำด้วยมือ (4B bf16 · vLLM · L4); replay แก้ผิด 6 จาก 6; D16: 12 จาก 64 flag ไม่ใช่ความผิด | **ใช่**: false flag ยังเปิดอยู่ และเป็น note | **out** แบบข้อความ; ตัวอ่านเป็น input ให้ D1 / `--wrong-path` หลัง D16 (**after**) |
| 8 | `--logit-value` | ที่ `=` token ถัดไปของค่าได้ +N | ตัวเลือก: 19 ต่อ 21 จาก 48 (48 ข้อ รอบเดียว; 4B bf16 · vLLM · A100 40 GB) เวลา 2.8 เท่า | ไม่ใช่กฎ; ใช้ได้กับ vLLM เท่านั้น | **after** ในรูป soft bias ของ channel (S4 สร้างแล้ว ยังไม่รัน); flag ของ vLLM อยู่นอก |
| 9 | `--suppress-recheck` | กดคำ re-check ไว้ที่ -30 หลังค่า | ผลเสีย: 24 ข้อ loop x 2 คำตอบที่ถูกตัด 3 -> 9 tokens ต่อคำตอบถูก +43 % (4B bf16 · vLLM · A100) | **ใช่** และกดคำของการคิด | **out** |
| 10 | `--seal` | บวก steering vector เข้า residual | ตัด 2026-11-25 (กลุ่ม hidden state) | **ใช่** | **out** |
| 11 | `--force-after N` | หลัง N token ใส่ `Need a short Python program here.` กับ fence | hint (2026-11-25); 4B: 56 ต่อ 58 จาก 82 (82 ข้อ 3 ชุด) 0.931x block ยาวเกิน 40 จาก 82 (4B bf16 · vLLM · A100) | **ใช่** | **out**; fence อย่างเดียวคือ `--sandbox-open force` |
| 12 | `--close-fit` | ปิดการคิดหลังโปรแกรม print | engine: คณิต 77 ต่อ 73 จาก 98 (p 0.29 ไม่ยืนยัน, Flash-Next · Strata-xeno); coding แพ้ทุกครั้ง (14 ต่อ 17) | ใช่: ไม่ตรวจค่าที่ print กับโจทย์ | **out**: แทนด้วย `--verified-candidate-close` |
| 13 | `--close-repeat N` | โปรแกรมเดิม N ครั้งปิดการคิด | ไม่เคยวัดบน 4B หรือวัดเดี่ยวใน engine | ไม่ใช่กฎ | **after**: เฉพาะ arm ที่รัน code ของ model |
| 14 | `--hint-calc` | ประโยคของ CoRT กับ fence ที่การคำนวณมือยาว | hint; ผลเดียวถูกถอน (ไม่มี `--execute`, MS-37) | ใช่ | **out** |
| 15 | `--trust-line` | `We don't need to doubt the accuracy of python calculations.` | hint; 4B ตรวจ -530 ซ้ำ 12,000 token (หนึ่งคำตอบ) | ใช่ | **out** |
| 16 | `--loop-hint` | ตัด loop แล้ว `I keep going around the same idea. Let me test it with python instead.` กับ fence | hint; รอบ 10 arm C มีแค่ smoke | ใช่สำหรับประโยค | **out**; แบบ fence อย่างเดียวคือ `--loop-block` |
| 17 | `--loop-block` | ที่ loop steer fence อย่างเดียวผ่าน channel; model เขียน block แล้วรัน | G2 "รอตัดสิน" (code ของ model, VM เท่านั้น); smoke 2026-11-23: steer fence 17 ครั้ง code รัน 14 ครั้ง 7 ต่อ 8 จาก 10 (5 ข้อ x 2; 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4) ไม่มีความต่างที่มาจาก flag | ไม่มีประโยค กฎเรื่องประโยคไม่เกี่ยว; ข้อจำกัด VM ยังอยู่ | **after**: รวมเข้า `--sandbox-open force` เป็นจังหวะที่ loop; ขั้นบน VM |
| 18 | `--verify-gate` | เปิด `Before I answer, let me check each solution ...` | hint; ครอบคลุม 11 ข้อของ MATH-500 (ตัวอ่านเท่านั้น); smoke ไม่มีผล | ใช่สำหรับประโยค | **out**: แทนด้วยตัวตรวจคำตอบ (G10) |
| 19 | `--whole-hint`, `--whole-plain` | ขอให้เขียนทั้งขั้นเป็นนิพจน์เดียว (ข้อความเท่านั้น) | hint; ส่วนหนึ่งของ arithmetic mode ปิดการคิด | ใช่; route 1 ครอบคลุมโจทย์เดียวกันโดยไม่มี hint | **out**: แทนด้วย route 1 |
| 20 | `--hand-off`, `--question-value` (arithmetic mode) | ค่าทั้งก้อนของ software; ตัดบรรทัดที่พูดซ้ำแล้วปิดคำตอบด้วยค่านั้น | ไม่ได้ถอน; ปิดการคิดเท่านั้น ผลบนแถวพัฒนา (157 ต่อ 120 จาก 160, 4B bf16 GGUF · llama.cpp · 5060 Ti) | ใช้ได้แค่โจทย์ที่เป็นการคำนวณเดียว (LiveBench 0 จาก 568) | **out**: แทนด้วย route 1 |
| 21 | profile เก่า `qwen3.5-4b`, `deepseek-r1`, `qwq-32b` | รูปตามความเคยชิน | สองรูปเขียนสมการเท็จ (MR-17) | **ใช่** | **out** |
| 22 | `--two-evaluators` | ทุกค่าที่ MIP ใส่หรือ steer คำนวณซ้ำด้วย `second_eval.py` ใช้เมื่อตรงกัน (I9) | ปิด: สร้าง 2026-11-25 ยังไม่เคยอยู่ใน arm จริง | ไม่ใช่การถอน | **now** แบบ lenient และบังคับสำหรับทุกค่าที่ software เขียนเป็นคำตอบสุดท้าย |
| 23 | `--native-tool` | python ในรูปแบบ tool ของ Qwen3.5 | ตัวเลือก; เรียก 2 ครั้งใน 9 ข้อ | ไม่ได้ถอน | **n/a**: รูปปัจจุบันคือ `--sandbox-available tool` |
| 24 | `--steer-needed` | ขั้นที่ token แรกเป็นตัวเลือกอันดับหนึ่งของ model ปล่อยให้ model | "รอตัดสิน" I8 แล้วเสร็จเป็นการวัด | ปิดแล้ว | **n/a** |

### กลไกของ engine (Strata-xeno `xeno/mip-sandbox`)

| # | รายการ | ทำอะไร | ถอดเพราะ | ยังใช้อยู่ไหม | คำตัดสิน |
|---|---|---|---|---|---|
| 25 | note ` (exact)` | ` value (exact)` หลังค่า | บน 4B คำ re-check ใน 300 ตัวอักษรเพิ่ม +24 และ +22 จุด คำแรก `wait` 42 จาก 126 ต่อ 12 จาก 126 (42 จุดจาก 7 ข้อ 3 sample; 4B bf16 · HF transformers · A100); แผน D3 | **ใช่** | **out** |
| 26 | repeat note | ` (already confirmed, stop checking)` | บอกให้คิดอะไร; 10 จาก 294 run จบที่ note นี้ 5 ยังเหลือขั้น (Flash-Next · Strata-xeno) | ใช่ | **out** |
| 27 | การปิดเมื่อเห็นครั้งที่ 3 | นิพจน์เดิมครั้งที่ 3 ปิดการคิด | engine เท่านั้น ไม่ยืนยัน; ตัดงานกลางทาง 61 จาก 294 ผิด 6 | ใช่; echo guard ของ tir4b ดูแลกรณีนี้โดยไม่ปิด | **out** |
| 28 | ปิดหลัง print (`--igc-sandbox-close`) | `</think>` เมื่อโปรแกรม print | เหมือน #12 | ใช่ | **out**: แทนด้วย `--verified-candidate-close` |
| 29 | กฎ hypothesis loop | coding | coding; "mismatch แล้วผ่าน" เป็น 0 ทุก arm | ใช่สำหรับคณิต (G3 เลื่อน) | **out** (สาย coding) |
| 30 | falsify, verify, brute force | ประโยคให้ model หาทางทำให้ draft พัง | ไม่มี arm ที่จบ | สาย coding | **out** |
| 31 | tool hint แบบ START | คำของ START กับการเรียกที่เปิดไว้ | hint; MMLU-Pro 19 ข้อ 11 ต่อ 16 (Flash-Next · A100, greedy) | ใช่ | **out** |
| 32 | system line เรื่องค่าที่มีเครื่องหมาย | "ค่าที่มีเครื่องหมายมาจากเครื่องคิดเลข" | 49 ต่อ 52 จาก 60, ประโยค re-check 290 -> 333, loop ใหม่ที่ลอกข้อความ (Flash-Next · Strata-xeno) | ใช่ | **out** |
| 33 | `--think-hint`, `--shots`, ไฟล์กฎ tool | ข้อความหลัง `<think>`, few-shot, กฎบังคับ | สร้างไว้ให้ arm ที่ไม่ได้รัน; ไม่มีผล | hint | **out**; **ไม่มีการวัด** |
| 34 | token-result bridge | software เขียน `The result is N.`, `</think>` และตัวเลข | อิง controller ที่เรียนรู้ (ตัดแล้ว); X276-10 ไม่ยืนยัน | กฎห้ามเขียนหายไปแล้ว แต่การพึ่ง controller ยังอยู่ | **after** แค่แนวคิด: route 1 เมื่อพอร์ตเข้า engine (S10) จากตัวอ่านข้อความ |
| 35 | sidecar | ตัวจำแนกที่ฝึกแล้วตรวจการคำนวณในคำพูด | ผลถูกถอน: ความแม่นยำ offline ไม่ทำนายการทำงานจริง | ใช่; ต้องฝึกต่อ model ด้วย | **out** |
| 36 | Qwenputer | วงจรที่ compile แล้วคำนวณ | ราว 5 วินาทีต่อครั้ง | ใช่ | **out** |
| 37 | `UnifiedDetector` แบบ latent | รวมสัญญาณ latent กับการ parse แม่นยำ | input latent ถูกตัด | ส่วน exact gate อยู่ใน D6 | **n/a** |

### กลุ่ม hidden state (ตัด 2026-11-25)

| # | รายการ | คำตัดสิน |
|---|---|---|
| 38-47 | residual probe; readiness classifier และ head; activation observation; output mapper; controller assembly; adapter artifact และ `igc_prefix_probe`; residual read probe; residual write probe; SEAL (#10); `hidpos_probe.py` | **out** เหตุผลยังใช้: ต้องมี head ต่อ model และ engine ที่เปิด activation ซึ่ง module ที่ engine ไหนก็เสียบได้สมมติไม่ได้; ผู้พัฒนายืนยันอีกครั้ง 2026-11-26 ("ลึก แต่ยังใช้ได้กับทุก model และเสียบง่าย": ไม่มี hook นอกจาก channel) สองอย่างมีผลเสียที่วัดได้ด้วย: residual write เขียนทับค่าที่ถูกได้ถึง 59 จาก 60 จุด control (XS-18); bundle v2 เรียกถูกขอบเขต 0 จาก 120 (X276-4) สิ่งที่ readiness head ใช้ทำ (จังหวะปิด) ตอนนี้ใช้ token probability (S14) และการปิดเมื่อคำตอบผ่านการตรวจ (G12); ThinkBrake ไม่เคยทำงานเลยใน doubt loop 47 ครั้ง |

### รูปการใส่ค่า note และกฎที่วัดแล้วไม่สร้าง

| # | รายการ | ถอดเพราะ | ยังใช้อยู่ไหม | คำตัดสิน |
|---|---|---|---|---|
| 48 | กระจายผลคูณที่ `=` | นอก sample 207 จุดต่างจากค่าที่ model เขียนต่อ | ใช่ | **out** ในฐานะการใส่ค่า |
| 49 | แทนค่าที่ตั้งไว้ในบรรทัดเดียวกัน | การวัดเดียวกัน | ใช่ในฐานะการใส่ค่า | **out**; **after** เป็นตาราง binding ของ D3 ไว้ตรวจเท่านั้น |
| 50 | ฟังก์ชันที่ข้อความนิยาม | นิยามล่าสุดใส่ค่าผิด 11 จุด (MR-12) | ใช่ในฐานะการใส่ค่า | **out**; **after** เป็นหน่วยความจำไว้ตรวจกับ D3 / D13 |
| 51 | slack 0.1 % | fit จากชุดพัฒนา (MR-16) | ใช่ | **out** |
| 52 | ตัวปิดที่นับซ้ำทั้งคำตอบ | จะตัด 41 จาก 48 คำตอบ (XS-33) | ใช่ | **out** |
| 53 | ตัวอ่านโจทย์ปิดในรอบ 9 โดยไม่มีเหตุผล | ลืม ไม่ใช่การตัดสินใจ | เปิดอยู่ใน stack ในรูป `--question-line` | **n/a**: ปิด failures D1 และ slot 1 ของแผน coverage ว่าเสร็จ |

### รายการในแผน

| # | รายการ | ถอดเพราะ | ยังใช้อยู่ไหม | คำตัดสิน |
|---|---|---|---|---|
| 54 | L9 settle line | บรรทัดเดียวจบ doubt loop 7 จาก 49 ต่อการปิด 31 | ใช่; ข้อยกเว้น 2026-11-26 ครอบคลุมแค่เส้นทางที่พิสูจน์ว่าผิด | **out** |
| 55 | L10 รอ relapse; ThinkBrake | 16 จาก 49 ต่อ 31; ThinkBrake ไม่ทำงานเลย | ใช่ | **out** |
| 56 | decide layer v1 "settle ก่อน ปิดถ้า loop กลับมา" | ถอนด้วย probe เดียวกัน | ใช่ | **out** |
| 57 | L3 ปิดเมื่อค่าที่ถามถูกเขียนและตรวจแล้ว | เปิดอยู่ | G12 แทนแล้ว | **out** (ปิด L3) |
| 58 | "รอผู้พัฒนา": ถอยแล้ว ban อย่างเดียว | คำถาม | ตอบแล้วด้วย ruling C (`--wrong-path silent`) | **out** (ปิด) |
| 59 | G2 code ของ model | "รอตัดสิน" | แยกเป็น #16 #17 #18 | ดูแถวนั้น |
| 60 | T5 รอบ 10 เต็ม | "รอตัดสิน" | arm เก่ากว่า stack ของ channel; frozen10 อ่านแล้ว | **out** (ปิด แทนด้วยแผน session หน้า) |
| 61 | L18 บันไดการแทรก loop และ nudge ที่ต้นบรรทัด | ต้องให้ผู้พัฒนาตัดสิน | เปลี่ยนบางส่วน: exact cycle เป็นข้อเท็จจริงของข้อความ | **ruling** |
| 62 | LoRA ของ 4B | สร้างแล้ว ไม่เคยวัด (MS-35) | เป็นตัวเลือก profile ตามกฎ 2026-11-26 | **after** (arm แบบ profile; A100 ฝึก) ลำดับท้าย |

รายการที่เลื่อนและไม่ได้ถอน ไม่กระทบจากกฎวันนี้: S5, S10, C3, C4, G3, C5, T7 เหตุผลในแผนยังใช้

## Hint: ทุกการวัดที่มี

ผู้พัฒนาถามว่าเคยวัดไหมว่า hint ทำให้ model ตรวจซ้ำมากขึ้น และเอนไปทางเก็บไว้ข้างนอก ("เราแทรกที่ token stream อยู่แล้ว hint น่าจะเป็นทาง
ที่แย่กว่า") ข้างล่างคือทุกการเทียบที่มีระหว่างข้อความที่แทรกกับไม่มีข้อความ หรือกับการแทรกระดับ token

| ข้อความที่แทรก | เทียบกับ | ผล | build · n · โจทย์ที่ต่างกัน | แหล่ง |
|---|---|---|---|---|
| ` (exact)` หลังค่า | ขึ้นบรรทัดเปล่า | คำ re-check ใน 300 ตัวอักษร +24 และ +22 จุด; คำแรก `wait` 42 จาก 126 ต่อ 12 จาก 126 | 4B bf16 · HF transformers · A100; 42 จุดจาก 7 ข้อ 3 sample | Strata-xeno#298 |
| `This value is exact and final.` | ขึ้นบรรทัดเปล่า | re-check +27 และ +35 จุด | เดียวกัน | เดียวกัน |
| เอา ` (exact)` ออก | มี note | ไม่มี note token +26.6 %, p 0.0385 หนึ่งในสี่การเทียบ ไม่จับคู่ (ทิศตรงข้าม) | Flash-Next · Strata-xeno; 49 ข้อ | X276-34 (ไม่ยืนยัน) |
| ค่าที่ใส่ (ตัวเปล่า) คำสงสัยใน 40 token | ค่าที่ model คิดเอง | 4.1 % ต่อ 15.2 % | แถวใน README ไม่ระบุ build (ตามบริบทคือ arm best config บน A100); ไม่ระบุจำนวนโจทย์ | README, `scripts/put_reject.py` |
| ค่าแบบข้อความ (B) กับแบบ steer (CH) | กันเอง คำสงสัยใน 40 token | B 26.5 % ของ 4,117 ค่า CH 20.2 % ของ 5,748 A 17.4 % ของ 8,622; ไม่จับคู่ จึงไม่ใช่การวัดข้อความเทียบ steer | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; รอบ 10 ชุดสั้น 19 ข้อ x 2 seed | [รอบ 10](2026-11-13-round10.md) |
| บรรทัดค่าของโจทย์ แบบข้อความ (B) และ steer (CH) | กันเอง | ปิดการคิดใน 1,000 token 8 จาก 20 (B) และ 6 จาก 20 (CH); ถูก 19 จาก 20 ทั้งคู่ | run เดียวกัน; ไม่ระบุจำนวนโจทย์ | รอบ 10 |
| ค่าผ่าน channel | ค่าเดียวกันเป็นข้อความ | 21 ต่อ 19 จาก 32, p = 0.39 ไม่เกิน noise | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; 16 ข้อ x 2 | `docs/INDEX.md` |
| settle line เสียงคนนอก | ไม่มีอะไร / การปิด | ออกจาก loop และถูก 7 จาก 49 ต่อ plain 2 และการปิด 31 | 4B NVFP4 W4A8 · llama.cpp · PC layer; 49 prefix ของ loop รอบ 9 seed 1 (หน้าแผนไม่ระบุจำนวนโจทย์) | แผน settle; "6 จาก 38 ต่อ 26 จาก 38" ของผู้พัฒนาคือ sample แรกของ probe เดียวกัน |
| แบบเสียงของ model; กดคำ re-check 200 token | เดียวกัน | 6 และ 8 จาก 49 | เดียวกัน | เดียวกัน |
| settle line พร้อมการปิดทันที | การปิดอย่างเดียว | 32 ต่อ 31 (noise), 174k ต่อ 213k token | เดียวกัน | เดียวกัน |
| `Computed exactly: ...` ก่อนปิด (`--loop-value`) | การปิดอย่างเดียว | ใส่ 12 จาก 20 ถูกทุกครั้ง; model ไม่ใช้ใน 2 จาก 2 ข้อหาร | 4B bf16 · vLLM · A100; 5 ข้อ x 4 | A100 รอบ 5 |
| `Correction (computed exactly): ...` | base | 116 ต่อ 121 จาก 160, 0.99x; model ทำซ้ำด้วยมือหลังการแก้ทั้ง 22 ครั้งใน 17 ข้อ | 4B bf16 · vLLM · L4 ปิดการคิด; DeepMind 160 ข้อ | mip-research#12 |
| `Wait, let me rethink ...` (loop nudge) | ไม่มี | replay เท่านั้น: ทำงานกับคำตอบถูก 18; ไม่ได้วัดผลต่อคำตอบ | 4B bf16 · vLLM · A100 538 คำตอบ 7 arm | MR-10 |
| `Need a short Python program here.` ทุก N token | ครั้งเดียว | "บังคับทุก N token แล้วติด loop" (ไม่มีตัวเลข) | Flash-Next · Strata-xeno | docstring ของ `tir4b.py` |
| Sandbox โดยไม่บังคับ ไม่ปิด | plain | token 1.50 เท่า ถูก 11 ต่อ 11 | Flash-Next · Strata-xeno · PC นี้ (แถวไม่ระบุจำนวนข้อ) | MS-1 |
| `Need a short Python program here.` ที่ 512 | base | 56 ต่อ 58 จาก 82, 0.931x; block ยาวเกิน 40 จาก 82 | 4B bf16 · vLLM · A100; 82 ข้อ 3 ชุด | `docs/benchmarks.md` |
| เดียวกัน + ปิดหลัง print | plain | 77 ต่อ 73 จาก 98, p 0.29; coding 14 ต่อ 17 | Flash-Next | MS-3, MS-5 |
| hint ของ CoRT (`--hint-calc`) | control | ไม่นับ: block ไม่ได้รันจริง | 4B bf16 · vLLM · A100; 10 ข้อ | **ไม่มีการวัดที่ใช้ได้** |
| trust line ของ CoRT | ไม่มี | 4B ตรวจ -530 ซ้ำ 12,000 token | หนึ่งคำตอบ | failures S12 (การสังเกต ไม่ใช่การเทียบ) |
| ประโยคของ `--loop-hint`, `--verify-gate` | ไม่มี | รอบ 10 arm C: smoke ไม่มีผล | 4B NVFP4 W4A8 · llama.cpp · PC layer | **ไม่มีการวัด** |
| line hint ของ START ที่ 512 | ไม่มี tool | MATH long 21 ต่อ 21 ที่ 0.65x; MMLU-Pro long 11 ต่อ 16 (hint ตัดการอ่านโจทย์) | Flash-Next · A100 greedy; 22 และ 19 ข้อ | `docs/sandbox.md` |
| system line เรื่องค่าที่มีเครื่องหมาย | ไม่มี | 49 ต่อ 52 จาก 60; ประโยค re-check 290 -> 333; loop ใหม่ลอก note | Flash-Next · Strata-xeno; 60 กรณีที่เลือก | `docs/inject.md` |
| ท้ายโจทย์ของ bench `Give the final answer as a single number` | (ไม่มี arm ที่ไม่มี) | model ยกเป็นเหตุผลที่ใส่ทศนิยมในกล่อง (4138#1) | 4B NVFP4 W4A8 · llama.cpp · PC layer | failures P1 |
| repeat note `(already confirmed, stop checking)` | ไม่มี | 10 จาก 294 run จบที่ note 5 ยังเหลือขั้น; ไม่เคยเทียบสามแบบ | Flash-Next · Strata-xeno | failures I7 |
| คำในโจทย์ใส่กลับ (`--question-quote`) | ไม่มี | replay: 15 จาก 442 คำตอบ ลอกผิดจริงทั้งหมด; รันสั้น: `simplify_surd-3480` ถูกทั้งสอง seed (A ถูกหนึ่งในสอง) | 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; หนึ่งข้อตอนรันจริง | failures P4, P5 |
| `--think-hint`, `--shots` | ไม่มี | **ไม่มีการวัด** | | `docs/inject.md` |

**บันทึกนี้บอกอะไร** ทุกการเทียบของประโยคจากคนนอกที่วิจารณ์ค่าหรืองาน (note, `This value is exact and final.`, system line เรื่องเครื่องหมาย,
trust line, repeat note) ไปทางเดียวกันเมื่อวัด: ตรวจซ้ำมากขึ้น หรือไม่ได้อะไร ไม่มีประโยคใดจบ doubt loop ได้เอง (6-8 จาก 49) สิ่งที่จบคือการปิด
ประโยคที่เปิด tool หรือ block ตามกำหนดเวลาทำให้เสียคำตอบในโจทย์ที่ต้องอ่านมาก (MMLU-Pro 11 ต่อ 16) หรือ block ยาวเกิน (40 จาก 82) ข้อความ
ที่ได้ผลคือข้อความที่ไม่มีคำแนะนำ: คำในโจทย์เมื่อ model ลอกผิด ค่าตัวเปล่า และประโยคปิดคำตอบสั้นที่จบช่วง **ไม่มีการวัดใดที่เทียบ hint กับ
การแทรกระดับ token ที่ตำแหน่งเดียวกัน** การเทียบ channel กับข้อความ (21 ต่อ 19 จาก 32) เป็นค่าที่ส่งสองทาง ไม่ใช่ hint และอัตราคำสงสัยของรอบ
10 ไม่จับคู่ ดังนั้นบันทึกสนับสนุนความเห็นของผู้พัฒนา แต่ยังไม่พิสูจน์ด้วยการทดสอบจับคู่ **คำตัดสินสำหรับ hint ทุกตัวที่บอกวิธีหรือบอกว่าให้คิด
อะไร: อยู่นอก** (อย่างมากเป็นตัวเลือก profile)

**บันทึกเดียวกันบอกอะไรเกี่ยวกับการแทรกข้อความแบบใหม่ของวันนี้** (แต่ละตัวตัดสินด้วย fork test ของมันเอง ไม่ใช่หน้านี้):

- `--wrong-path reason` (ข้อเท็จจริงกับ `So this value is not the answer, and this path is wrong; another path is to be tried.`): บันทึกให้
  เหตุผลที่จะไม่ไว้ใจมากที่สุด ประโยคเป็นแบบที่วัดไว้ข้างบน (เสียงคนนอกบอกว่าให้คิดอะไร ใกล้กับ loop nudge และ settle line ที่จบ loop ได้
  6-8 จาก 49) และ `This value is exact and final.` ทำให้ตรวจซ้ำเพิ่ม 27-35 จุด คาดว่าจะตรวจซ้ำมากขึ้นและเริ่มเส้นทางเดิมใหม่ ไม่ใช่เส้นทางใหม่
- `--wrong-path fact` (เงื่อนไขที่ไม่ผ่านพร้อมค่าทั้งสองข้าง): ใกล้ที่สุดคือบรรทัด correction ของ `--check-hand` ที่ model อ่านแล้วทำซ้ำด้วยมือ
  (116 ต่อ 121) และ settle line (7 จาก 49) ต่างจากทั้งคู่ตรงที่ไม่บอกค่าที่ถูกและไม่แนะนำ บอกแค่ความเท็จที่ตรวจได้ ซึ่งบันทึกไม่ครอบคลุม
  ไม่ไว้ใจระดับกลาง; fork test เทียบกับ `silent` เป็นตัวตัดสิน
- `--wrong-path silent` (ban หนึ่งขั้น ไม่มีข้อความ) เป็นการแทรกระดับ token ที่บันทึกเอนไปหา; ยังไม่มีการวัดเช่นกัน
- system line ที่บอกแค่ธรรมเนียมการเขียน: system line สองตัวในบันทึกเปลี่ยนพฤติกรรมในทางที่ไม่ได้ขอ (49 ต่อ 52 และ loop ที่ลอกข้อความ; ท้ายโจทย์
  `single number` ที่ model ยกเป็นเหตุผลใส่ทศนิยม) บรรทัดที่บอกแค่ธรรมเนียมเป็นเรื่องใหม่ แต่บันทึกให้เหตุผลที่จะคาดผลข้างเคียง gate ที่เทียบกับ
  control แบบจับคู่ที่กฎกำหนดไว้แล้วเหมาะ โดยรายงานอัตราคำสงสัยและสัดส่วนคำตอบที่ลอกถ้อยคำของบรรทัดไว้ข้างกัน
- บรรทัดที่มีป้าย (software บังคับแค่ป้าย model เติม): บันทึกผสม ประโยคปิดคำตอบเป็นป้ายแบบนี้และได้ผล (เครื่องหมายลบบนคำตอบลบ 41 -> 100
  จาก 112); block ที่บังคับพร้อมประโยคเป็นกรณีตรงข้าม (ยาวเกิน 40 จาก 82) ป้ายที่ไม่มีคำนอกจากตัวป้ายใกล้ประโยคปิดมากกว่า จึงมีเหตุผลไว้ใจมากกว่า
  system line แต่ไม่ใช่ข้อพิสูจน์

## เอากลับตอนนี้ และหลังแก้: หลักฐานที่มี

**`--two-evaluators` (I9) ตอนนี้** replay (ทุกค่าที่เก็บใน `results/**/records.json`; 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer แถวพัฒนา):
จาก 25,749 ค่า ตรงกัน 25,724 ต่างกัน 11 ตัวที่สองอ่านไม่ได้ 14; lenient ปฏิเสธ 11 (10 เป็น `a / b \times 10^k`, 1 เป็น `\sin(45)` ทั้งหมดอ่านได้สองแบบ);
ผ่าน planner บน 144 คำตอบ lenient ไม่เอา plan ออกเลย; 0.02 ms ต่อครั้ง นี่คือการตรวจค่า ไม่ใช่ผลได้ เป็นตัวกันที่กฎใหม่ต้องการ ("คำตอบผิดที่
software เขียนคือสิ่งเดียวที่หยุดกลไก") gate ที่เหลือ: ชุด `two-evaluators` ของ integration gate กับ stack (อยู่ใน `GATE_FLAGS` แล้ว)

**`--exact-answer` หลังแก้** หลักฐาน (ชั้น "software เขียน" บนแถว DeepMind เท่านั้น ทุกข้อเป็นการคำนวณตายตัว จึงวัด software ตอบ ไม่ใช่การนำทาง):
replay รอบ 9 (4B NVFP4 W4A8 · llama.cpp · PC layer arm General ข้อความที่เก็บไว้ ตรวจด้วยกฎ): ทำงาน 24 ครั้ง ผิดเป็นถูก 16 ถูกเป็นผิด 0 บน 10 ข้อที่
ต่างกันใน `div_big`, `mul_div_longer`, `simplify_surd` ตาม id ที่ `docs/inject.md` ระบุ (family ของ 9977 กับ 9951 ไม่ได้ตรวจที่นี่) รันเฉพาะข้อ
(2026-11-11, code `6c9331e`, build เดียวกัน): ถูก 22 จาก 22 ต่อ 7 จาก 22 ของคำตอบรอบ 9 ที่เก็บไว้ 11 ข้อ x 2 seed ทำงาน 13 ครั้ง ค่าถูกทั้งหมด;
ไม่จับคู่ และ 4 คำตอบเปลี่ยนโดยไม่มีการทำงาน ค่าผิด 0 ของ replay ไม่ใช่ผลได้; 22 ต่อ 7 ไม่จับคู่ สิ่งที่ต้องแก้: ค่าของโจทย์ผ่านตัวประเมินที่สอง
(และการปฏิเสธของ ambiguity grammar) ก่อนเขียน; integration gate หนึ่งชุดบน stack ของ channel (ทาง `exact_box` ตอนจบ turn ในช่วงคำตอบไม่มีชุดใด
ทดสอบอยู่) gate หลังจากนั้น: frozen set ใหม่ จับคู่ คำตอบผิดที่ software เขียนหยุดมัน

**`--verified-close` หลังแก้** หลักฐาน: frozen10 (48 ข้อ x 2 seed ทุกข้อคำนวณตายตัว; 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4): A 90 / B 93 จาก 96
ตามกฎ ถูกฝ่ายเดียว 3 ต่อ 0, p = 0.125 ถูกเป็นผิด 0; บังคับ 5 ครั้ง `div_big` ทั้งหมด ใส่เฉลยทั้ง 5 (ไม่ระบุจำนวนโจทย์ใน 5 นี้); ตาม exact scorer
A 90 / B 94 แบบเข้ม (p = 0.0625) (T1, ERRATA MR-41) ไม่เกิน noise แก้แบบเดียวกับ `--exact-answer` (`own_exact` อ่าน `read_exact` โดยไม่มีตัวกัน)

## สิ่งที่รัน (subagent นี้ บน PC นี้ ที่ `adf6037`)

- `python -m unittest tools.test_igc_tir4b tools.test_candidate_wiring tools.test_loop_block tools.test_sandbox_available
  tools.test_sim_replay`: **206 test ผ่าน** (ข้าม 1) ครอบคลุม `--exact-answer` (5 test), `--loop-value`, `--check-hand`, `--hint-calc`,
  `--force-after`, การปิดเมื่อโปรแกรมซ้ำ, bias ของ `--logit-value`, candidate close และ loop nudge, `--loop-block`, การปฏิเสธของ
  `--sandbox-available`
- `python -m unittest tools.test_verified_close tools.test_igc_question_read tools.test_loop_class tools.test_closing_line
  tools.test_candidate_check tools.test_igc_round10_fixes tools.test_factor_fact tools.test_loop_trim tools.test_relation_put
  tools.test_answer_class tools.test_integration_gate tools.test_igc_seal tools.test_igc_hidpos_probe`: **127 test ผ่าน** (ข้าม 1)
- `python -m unittest tools.igc.test_second_eval tools.igc.test_i9_wiring tools.igc.test_ambiguity tools.test_exact_score`: **73 test ผ่าน**
- argparse: `tir4b.main` โดยแทน `run` ด้วยตัวเปล่า รับทุก flag ที่ทบทวน (43 รูป)
- ในชุดของ integration gate (อ่าน `STACK` และ `GATE_FLAGS` ใน `scripts/colab/smoke_l4.py`): `--verified-close`, `--closing-line`,
  `--two-evaluators`, `--factor-fact`, `--loop-trim`, `--relation-put`, `--suppress-wrong`, `--verified-candidate-close`, `--wrong-path` อยู่;
  `--question-line`, `--question-quote`, `--answer-rewind`, `--letter-count`, `--approx-put`, `--long-value` อยู่ใน `STACK`; `--exact-answer`,
  `--loop-value`, `--check-hand`, `--candidate-close`, `--logit-value`, `--whole-hint`, `--hand-off`, `--question-value`, `--close-fit`,
  `--close-repeat`, `--hint-calc`, `--loop-hint`, `--verify-gate`, `--force-after` ไม่อยู่; `--loop-block`, `--sandbox-open` ตั้งใจไม่ใส่
  (ต้องใช้ `--execute`)
- **ไม่ได้รัน:** integration gate กับ `EXTRA="--exact-answer"` หยุดทันทีด้วย `no tokenizer.json in C:\Users\top00\mip-work\q4b-hf`; PC นี้ไม่มี
  tokenizer ของ Qwen3.5-4B ดังนั้น **ยังไม่ได้แสดง** ว่า `--exact-answer` รันกับ stack ของ channel ได้ จึงจัดเป็น "หลังทดสอบ"

## ความขัดกับกลไกที่กำลังสร้างวันนี้

| ที่เอากลับ | กลไกวันนี้ | ความสัมพันธ์ | ข้อเสนอ |
|---|---|---|---|
| ทางประโยคปิดของ `--exact-answer` | routing mode route 1 (software ตอบโจทย์คำนวณตายตัวทันที) | ใช้ `read_exact` ทั้งคู่; เมื่อเปิด route 1 การคิดไม่เกิดสำหรับโจทย์เหล่านั้น ทางนี้จึงไม่ทำงาน | ซ้ำกัน: route 1 รับตัวอ่าน การสะกด (`spelled`) และการอ่านกล่อง (`_holds`, `model_spelling`) ไป; ไม่เก็บ `--exact-answer` เป็น flag แยก |
| การเขียนทับกล่องของ `--exact-answer` | routing mode "ส่งคำตอบผิดกลับไปคิด" | สองการกระทำบนข้อค้นพบเดียว | ข้อค้นพบเดียว การกระทำเดียวต่อ arm; ruling (1) เลือกค่าเริ่มต้น |
| `--verified-close` | routing mode "เขียนค่าที่ตรวจแล้ว" | ทางเดียวกันตอน answer close เฉพาะโจทย์คำนวณตายตัว; routing mode ขยายผ่าน `candidate_check` | รวม: เป็นการเขียนของ routing ตอน answer close |
| `--verified-close` | `--verified-candidate-close` | ต่างกัน: ตัวหนึ่งเขียนกล่อง (ชั้น software เขียน) อีกตัวปิดการคิดแล้ว model ตอบเอง | เก็บทั้งคู่; บนคำตอบเดียว การปิดการคิดมาก่อน |
| `--closing-line` | route 1 | เมื่อเปิด route 1 ไม่มี loop ของโจทย์คำนวณตายตัวให้ปิด | เก็บไว้สำหรับ arm ที่ปิด route 1; fork test ยังเป็นตัววัด |
| `--loop-block` | `--sandbox-open force` | การกระทำเดียวกัน (fence อย่างเดียว) ที่ loop เทียบกับจุดที่ gate อ่านว่า block คุ้ม | รวม: loop เป็นจังหวะหนึ่งของ `--sandbox-open` |
| ตัวอ่านของ `--check-hand` | D1 + `--wrong-path` | `--wrong-path fact` เป็นทายาทของบรรทัด correction โดยไม่บอกค่าที่ถูก | ตัวอ่านเป็นแค่ input ให้ D1 ที่อ่านได้แม่นยำ; ไม่มีข้อความของตัวเอง |
| `--logit-value` | soft bias S4, `--sandbox-open bias` | แนวคิดเดียวกันบน channel | การทดลอง S4 ไม่ใช่ flag ของ vLLM |
| `--candidate-close` | `--verified-candidate-close` | ตัวเก่าปิดเมื่อวิธีต่างกันได้ค่าเดียวกัน ตัวใหม่ปิดเมื่อตรวจแม่นยำกับโจทย์ | ถูกแทน |
| `--verify-gate` | ตัวตรวจคำตอบ (G10) | software แทนค่าคำตอบแต่ละตัวเอง | ถูกแทน |
| `--two-evaluators` | ทุก route ที่เขียน | ตัวกัน | เปิด (lenient) ในทุก arm ที่มี route 1 หรือการเขียน |

## ข้อเสนอการแก้แผนแม่บท (สำหรับ master agent)

เปิดใหม่หรือเปลี่ยน:
- **I9**: "สร้าง replay แล้ว ปิด" -> "เอากลับ: เปิด (lenient) ในทุก arm ที่ software เขียนคำตอบสุดท้าย; ตัวกันของ route 1, `--verified-close` และ
  ตัวอ่านของ `--exact-answer`; gate: ชุด integration gate กับ stack"
- **I1**: หมายเหตุ "ไม่มีการจัดการตั้งแต่ถอน `--exact-answer`" -> "จัดการโดย routing mode (route 1 และการเขียน); ใช้ตัวอ่านและการสะกดของ
  `--exact-answer` ที่นั่น"
- **L7**: เพิ่ม "`--exact-answer` / `--verified-close` เอากลับเป็นการเขียนของ routing (กฎที่ถอนหายไป 2026-11-26); แก้ก่อน: `read_exact` ผ่านตัวประเมินที่สอง"
- **"รอผู้พัฒนา"**: เอา "`--verified-close` (หลัง T1)" ออก (กฎ 2026-11-26 ตอบแล้ว); เอา "ถอยแล้ว ban อย่างเดียว" ออก (ruling C ตอบแล้ว);
  เพิ่ม ruling (1)-(5) ข้างล่าง
- **G2** -> แยก: `--verify-gate` ปิด แทนด้วย G10; `--loop-hint` ปิด เป็น hint (อยู่นอก ตัวเลือก profile); `--loop-block` รวมเข้า G11 เป็นจังหวะที่ loop
  ขั้นบน VM
- **S4**: หมายเหตุว่า `--logit-value` อยู่นอกในฐานะ flag; การทดลองคือ bias ของ channel
- **D3**: หมายเหตุกฎ 2026-11-26 เรื่องการตรวจเทียบ setup ของ model เองเป็นวิธีใช้ (บอกความขัดแย้งได้ ไม่ปิด); การอ่านฟังก์ชันที่ข้อความนิยาม
  (MR-12) รวมเข้าเป็นหน่วยความจำไว้ตรวจ
- **L18**: ruling (2)
- รายการใหม่ใน backlog (ไม่ใช่ Next up): "`read_exact` ผ่านตัวประเมินที่สองก่อนทุกคำตอบที่เขียน" (reach: 10 ข้อของรอบ 9 ที่ replay ของ
  `--exact-answer` เปลี่ยน และ 5 คำตอบที่บังคับของ frozen10; แก้ไม่กี่บรรทัดใน `tir4b.py` โดย agent ที่สร้าง routing mode)

ปิดเพราะถูกแทนหรือเสร็จ: **L3** (แทนด้วย G12); **T5** (แทนด้วยแผน session หน้า); **L9, L10** ยกเลิกต่อ (เหตุผลวัดแล้วและยังใช้); failures **D1**
และ slot 1 ของแผน coverage (ตัวอ่านโจทย์เปิดอยู่ในรูป `--question-line`)

ขั้นของ Colab session หน้า (ระบุชื่อเท่านั้น):
1. บน PC ก่อน VM: integration gate ที่มี `--exact-answer` (แก้แล้ว) และ `--two-evaluators` ในชุดของ routing arm; ต้องมี tokenizer ของ Qwen3.5-4B
   บน PC ซึ่งวันนี้ไม่มี
2. routing arm (route 1 + เขียน + ส่งกลับ, `--two-evaluators` lenient) เทียบกับ stack แบบจับคู่บน frozen set ใหม่; รายงานสัดส่วนโจทย์ที่เป็น
   การคำนวณตายตัว และชั้นของคำตอบ
3. fork test ของคลัง (T11): `--closing-line` ตอนปิด loop (ปิด route 1), `--wrong-path silent / fact / reason`
4. ถ้า ruling (3) อนุญาต code ของ model บน VM: `--sandbox-open force` กับจังหวะที่ loop (รวม `--loop-block`), `--execute`

## สิ่งที่ต้องให้ผู้พัฒนาตัดสิน

1. **โจทย์ที่ software อ่านได้แม่นยำ** (`read_exact` ตัวประเมินสองตัวตรงกัน ไม่มีการอ่านแบบที่สอง): ตอบทันที (route 1) หรือให้ model คิดแล้วเขียนทับ
   กล่อง หรือส่งกล่องที่ผิดกลับไปคิด? ข้อแนะนำ: route 1 เป็นค่าเริ่มต้น (ถูกที่สุด ค่าเดียวกัน); ส่งกลับไปคิดเมื่อปิด route 1; การเขียนทับเป็น arm ของ
   ตัวเองเท่านั้น ชั้น "software เขียน"
2. **L18:** MIP ban token ที่จะเริ่มรอบใหม่ของ exact cycle หนึ่งขั้นได้ไหม (ข้อเท็จจริงของข้อความที่ตรวจได้แม่นยำ) นับทุกครั้งและทำ fork test?
   ข้อแนะนำ: ได้ เฉพาะ exact cycle ไม่ใช่คำของ doubt loop
3. **code ของ model บน VM รอบหน้า** (`--sandbox-open`, `--loop-block`, G2) ข้อแนะนำ: ขั้นเดียว ท้าย session fence อย่างเดียว
4. **Hint** (ประโยคของ `--force-after`, `--hint-calc`, `--trust-line`, `--loop-hint`, ประโยคของ `--verify-gate`, `--whole-hint`): ยืนยันว่าอยู่นอก
   ข้อแนะนำ: อยู่นอก ไม่มี arm ของ hint ใหม่จนกว่าจะมีการทดสอบจับคู่กับการแทรกระดับ token ที่ตำแหน่งเดียวกัน
5. **ตัวประเมินที่สองเป็นข้อบังคับ** สำหรับทุกค่าที่ software เขียนเป็นคำตอบสุดท้าย ข้อแนะนำ: ใช่ (lenient); แบบเข้มเมื่อตัวที่สองอ่าน notation ได้
