# The third Colab session: plan (2026-11-26, not opened)

Master plan, "Next up" item 2 (its open part) and item 4 (G9, the Sandbox availability pilot), as decided by the master agent on
2026-11-26 after the mutual-support plan (`docs/plans/2026-11-26-mutual-support-plan.md`, sections 2, 9.2, 9.3): the session's centre
is the MATH pilot with a writing-convention arm; a router stage if the routing mode is merged; one fork stage as a behaviour test
only. Rules: `AGENTS.md` "One Colab session carries every test that is ready", "The accelerator is chosen by calculation", "How a
test is run" (the nine-item report), "Evidence before mechanisms", and the developer's rulings of 2026-11-26 (`AGENTS.md` at
`adf6037`, "What software can do at once, software does" to "The model may be led to write its mathematics in a form MIP reads").
Nothing here has run: the session is the developer's to open. Thai mirror below.

## 1. What changed on the PC since the second session (built and tested here, 2026-11-26)

The second L4 session's stage 2 was cut by the session's limit with 7 of 8 answers finished; its `report.json` and `signals.jsonl`
were lost, the 8th answer (`dm_div_big-565#0`, about 70,300 tokens) left no text, and the stage was pulled by hand
(`results/token-channel/session2-l4-2026-11-25.txt`). Now (commit on `worktree-agent-a6e6a66132244ed3c`, see the report):

- **tir4b writes as it goes** (`tools/igc/run_writer.py`). Every write is atomic (a temporary file, then a rename). `records.json`
  and `ids.jsonl` are written as answers end, as before. Every `SNAPSHOT_S` = 60 s (two per driver poll of 120 s) and on SIGTERM:
  `report.partial.json` (the final report's own body, built by the same function, plus `partial`, `in_flight`, `waiting` and, on a
  cut, `cut`), `signals.partial.jsonl` (every answer's signals so far, each line with `finished`), `inflight.jsonl` (each unfinished
  answer's tokens and text so far; under the channel the shim's streamed tokens are used when they are ahead of the driver, since
  one request can run tens of thousands of tokens). The partial files are removed when `report.json` is written: a finished run's
  folder holds the same files as before. They have names of their own because the existence of `report.json` means "the run ended"
  to `tools/igc/answer_check.py`, `scripts/a100/watch9.sh` and `scripts/colab/run_sandbox_available.sh`.
- **The VM side cuts and packs** (`scripts/colab/vm_stages.py`). A stage may carry `budget_min`: when it ends, the stage is cut
  (`cut: budget`), packed, and the next stage starts. The session's limit (`session_s`, sent by the driver, or a file `CUT` the
  driver writes at its deadline) cuts the stage running (`cut: session`), packs it, and starts nothing after it (`DONE` reads
  `cut <stage>`). A cut is SIGTERM to the stage's process group (tir4b writes what it has), then SIGKILL after `CUT_GRACE_S` = 60 s.
  A running stage's partial pack (`<name>.partial.tar.gz`) is rewritten every `PARTIAL_PACK_S` = 300 s (the driver's 5-minute
  margin), so a pack at most one margin old exists even if the driver's cut is lost.
- **The driver pulls a cut stage before the stop** (`scripts/colab/session_driver.py`). At its deadline it writes `CUT`, waits up to
  `CUT_WAIT_S` = 150 s (read every 30 s) for the stage to end and be packed, pulls it as it is (its pack or its partial pack, and
  `<name>.cut`), and only then stops the VM. Its final report names every stage cut (budget or session) or still running, with the
  files pulled for it; a cut stage's tokens come from `report.partial.json`, marked partial.

Checked on the PC (the fake llama-server, the stand-in tokenizer; I ran it): the old tree (`cab765c`) and this one on the
integration gate's `base` and `all` flag sets and the signals set give the same files; `ids.jsonl` and `signals.jsonl`
byte-identical; `records.json` and `report.json` identical apart from the gate's timing keys (`seconds`, `tool_seconds`, `slot`).
With 1 s snapshots the partial files appear mid-run and are gone at the end, the final files still the same. A cut after 20 s left
`records.json` (2 finished), `report.partial.json` (53 detector rows, the channel counts, the classes) and `inflight.jsonl` (the 3
answers in flight, 9,486 to 15,224 tokens of text each).
The integration gate passed on this branch's commit `b4a5e26` (I ran it: 1,429 s, every step a1, a2, b0, b1, c8, the determinism
step and 20 flag sets; five flags run but not exercised on the stored answers: `--closed-equation`, `--factor-fact`, `--sandbox-gate`,
`--wrong-path` in its three values).

## 2. The runaway answer: options for the developer (nothing built that ends an answer)

The case: `dm_div_big-565#0` ran to about 70,300 tokens in 53 minutes (alone in flight at the end, 29 tok/s with 70k of context);
the same answer ended at 10,685 tokens the afternoon before, and the other sample of the row at 4,365. Its text was not recorded,
so what it was doing is not known (`inflight.jsonl` will show it next time). `AGENTS.md`: full context every round, never
`--max-tokens` (a cap turns "would have answered at 90k" and "loops forever" into the same finish).

| Option | What it does | Cost | Fits "never --max-tokens"? |
|---|---|---|---|
| (a) The stage budget (built now) | The stage is cut at its `budget_min`; every answer of the stage still in flight is cut with it; the text of each is kept (`inflight.jsonl`), the finished ones counted (`report.partial.json`) | Answers in flight at the cut have no end; in a paired stage both arms are cut at the same wall time, so the pairs lost are not the same rows in each arm; nothing in tir4b changes | Yes: no answer is capped, the stage is; the cut is recorded as a cut, not as `length` |
| (b) Report only | tir4b prints and records (in `report.partial.json`) any answer past a multiple of the longest tokens on record for its row (a bound fixed before the run, e.g. 4x, its source the records) | None; saves no time | Yes |
| (c) A per-answer bound with a finish of its own | An answer past that multiple of its row's record ends as `runaway` (not `length`), its text kept, scored wrong, reported apart | It is a cap by another name: "would have answered at 90k" becomes `runaway`; the bound depends on the rows' history (a new row has none); a gain or loss on such rows is then not the model's | No: needs the developer's ruling |
| (d) Treat it as a loop kind | If the text shows a token run (e.g. a repetend written out digit by digit, as `9520` ended inside its repeating digits), the loop detectors' `token_run` (count-only today, `tools/igc/loop_onset.py`) and the repetend's period (known from the division, I2) give a loop of its own kind with its own closer (`AGENTS.md`: each loop kind gets its own handling) | Building, a replay and a fork test; reach unknown until `inflight.jsonl` shows what the 70k tokens were | Yes: it acts on a detected loop, as the loop close does |
| (e) Continue the cut answer later | The cut answer's text (`inflight.jsonl`) becomes a fork prefix and is continued in a later stage (fork_probe) | Another run's continuation (path noise from the cut on), labelled so | Yes |

The plan below takes (a) only, with (b) as a reading of `inflight.jsonl` after the session; (c) waits for the developer; (d) waits
for the text.

## 3. What the session is for (the master agent's decision of 2026-11-26)

The mutual-support plan (`docs/plans/2026-11-26-mutual-support-plan.md`, sections 2, 9.2, 9.3) found that every wrong answer on
record that a model-side mechanism reaches is on a question that is one fixed computation, which the router (tier 0: software
answers at once, before any thinking) now takes first. On such rows the reach of the closing line, the verified-candidate close and
the wrong-path line falls to 0; the evidence that matters must come from MATH questions. So:

- **The centre of the session is the MATH pilot** (G9 and P2): 20 MATH-500 questions of levels 1-4, four arms (control, `--sandbox-
  available tool`, `--sandbox-available fence`, the writing-convention line), each arm at 8 in flight with the channel and the
  engine's signals on, so the pilot also does the mechanical job the stage 2 rerun was for (the service under 8 in flight, the
  progressive records on the VM, `no plan for slot` against a counted denominator of asks).
- **The stage 2 rerun on `div_big` rows is dropped as a stage of its own.** Reason: its 4 questions are fixed computations the
  router now answers before any thinking, so what it would show about the closing line or the two evaluators no longer reaches a
  wrong answer; its mechanical purpose is carried by the pilot at 8 in flight. The repeat of 1a (`s1c`) is dropped too: the second
  session already showed 1a repeat itself across two VMs.
- **A router stage**, only if the routing mode is merged and passed by the integration gate by then: the fixed-computation rows
  answered by software at once, against control.
- **One small fork stage, a behaviour test only** (not a measurement of gain; its cost shown apart so the developer can strike it):
  does the model accept a verified-candidate close, and does the wrong-path line in its three variants draw re-checks or loops.
- **The pilot's thinking is the first source** for the reach of reading the model's setup, software solving that setup, anchors and
  the Sandbox gate's precision on MATH (section 6 lists what the PC reads afterwards and what the records must keep).

**How every stage is reported** (the 2026-11-26 rulings): the result is the system's (model + MIP), never called the model's; each
answer's class (the model's own; guided by software; written by software, split into "the model's verified value" and "software's
own computation") is given beside it as a diagnostic of which part did what, not as a limit; and the cost, tokens and seconds, is
given beside the right answers (per arm: right answers, total tokens, median tokens per answer, wall seconds, seconds per answer).
A wrong answer written by software stops the mechanism that wrote it.

## 4. Readiness: what must be true on the PC before the VM opens

1. **The merged tip passes the integration gate** with each new flag alone and all together (`scripts/pc/integration_gate.py`; a2
   "patch applies" and b1 "harness" run, not skipped). The other agents' tir4b changes (the candidate checker and its flags, the
   availability arm without the runner's "printed nothing" hint and auto-call, the routing mode when it exists) and this branch are
   merged first; the gate runs on the merge. The gate's sets must include **every arm's exact flag set** of this plan (section 5),
   or `smoke_l4`-style launchers refuse them (on 2026-11-26 stage 2 needed `SMOKE_NO_PREFLIGHT=1`; this plan uses no override).
2. **Patch unchanged, so no Gate 1 and one build.** `git log 311e988..HEAD -- third_party/llama.cpp/mip-channel.patch` is empty
   (checked on `cab765c`): the patch is the one Gate 1 passed 6 of 6 on 2026-11-26 (sha256 prefix `5d9fe2cc2d7f9abf`). Stage `s0`
   builds the MIP build only (`SKIP_STOCK=1`). Check again on the merged tip; if the patch changed, Gate 1 comes back (the stock build
   too: setup 1,351 s measured instead of 656 s, plus Gate 1 92 s).
3. **Builds not merged yet** (a stage or arm whose build is not merged and gated is left out, never run with a stand-in):
   - **The pilot with the channel** (`scripts/colab/run_sandbox_available.sh`): today it runs the arms at once on one server with the
     channel off. A server reaches one MIP service (`MIP_CHANNEL` is one host:port), so arms with the channel run one after another,
     each on its own server start with `MIP_CHANNEL` set and `--channel-port`, each a stage of its own (so a budget cut is per arm and
     equal across arms). Needs: the script's channel mode (an `ARM` per call, `MIP_CHANNEL`, the signals env, `--channel-port`) and a
     `convention` case whose text is passed quoted (`$flags` is unquoted today and cannot carry a sentence). Not built here.
   - **The convention arm's flag:** until a dedicated tir4b flag exists (to be added by the agent holding tir4b's flags), the arm is
     `--system` with the fixed text of section 5.
   - **The fence's probability at line starts:** `SandboxGate` has no `watch` ids (`tools/igc/sandbox_gate.py`, another agent's
     file); without them the per-token record (`tokprob`, top 4) holds the fence's tokens only when they are among the top 4. Needs:
     the fence-opening token ids in a detector's `watch` (read from the tokenizer, never written per model), so every token carries
     their probability. Not built here.
   - **The router** (tier 0, the mutual-support plan's X9): not merged; its stage is left out until it is gated.
   - **The fork stage:** the bank and launcher (another agent), with the B and C flags already merged at `e543223`.
4. **A record-only channel changes nothing the model writes:** checked on the fake server (section 9).
5. **The stage command lines dry-run:** `python scripts/colab/session_driver.py PLAN.json --dry-run`; `bash -n` of every stage script;
   each arm's flags checked against the stamp (`preflight_stamp.check`).
6. **The upload files exist and are not empty** (the driver refuses a missing or empty file and a folder, exit 3, no VM): the bundle
   (`bundle.tar.gz` with `out/preflight-stamp.json` and `BUNDLE_COMMIT`); `pilot.jsonl` (`C:\Users\top00\mip-work\math500\sandbox-
   rows\`, 5,497 bytes, present) and `smoke.jsonl` (its first 2 rows: **not made yet**), each uploaded alone; the router's rows
   (frozen10's 48 rows, outside the repository) and the fork bank, when their stages are in.
7. **The balance** read with `colab usage` and told to the developer before the VM opens (154.61 CU on record, 2026-11-26).

## 5. The session, stage by stage

| # | Stage | What | Budget | Go on when | Stop the session when |
|---|---|---|---|---|---|
| s0 | setup | bundle unpacked; `SKIP_STOCK=1 MIP_PATCH=... bash scripts/colab/setup_l4.sh` (the MIP build, the GGUF, the tokenizer) | 25 min | exit 0; `bin-mip/llama-server --version` printed; the patch's sha256 prefix `5d9fe2cc2d7f9abf` | any failure |
| rt | router (only if merged and gated) | frozen10's 48 fixed-computation rows x 2 seeds = 96 answers written by software at once, no generation | 10 min | always | a value written by software that is wrong (it stops the router) |
| rc | router's control (only with `rt`) | 16 of the 48 rows (the first 16 by id, fixed now) x 1 seed, the model alone, 8 in flight | 50 min | always | - |
| sx | pilot smoke | the 4 arms one after another on `smoke.jsonl` (2 rows), channel and signals on | 30 min | 4 `report.json`, no traceback, nothing refused, `service errors` absent | any failure: the pilot would fail the same way |
| p1 | pilot, control | 20 rows x 1 seed, 8 in flight | 35 min | always (a budget cut is not a failure) | tir4b exits non-zero by itself |
| p2 | pilot, tool | the same, `--sandbox-available tool` | 35 min | as p1 | as p1 |
| p3 | pilot, fence | the same, `--execute --sandbox-available fence` | 35 min | as p1 | as p1 |
| p4 | pilot, convention | the same, `--system "<the fixed text>"` | 35 min | always | - |
| fb | fork behaviour (strikeable; only if the bank exists) | B: 4 prefixes x 2 continuations with the close; C: 2 prefixes x 3 variants x 2 continuations | 30 min | - | - |

Order: the setup can stop everything; the router stage takes a minute and its one stop concerns only itself; its control is
partly measured; the smoke can stop the pilot; the pilot's arms each have the same budget, so a cut treats every arm alike; the
fork behaviour stage is last so striking it changes nothing before it.

**Every pilot arm's flags** (beside the harness's: `--rows`, `--samples 1 --seed 1`, `--live 8`, `--ids`, `--exact-score`,
`--channel-port`): the record-only channel, `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate`, and nothing that
puts or steers; the server with `MIP_CHANNEL`, `MIP_CHANNEL_SIGNALS=tokprob,cand`, `MIP_CHANNEL_TOKPROB_K=4`. So control stays "the
model alone" in what it reads and writes (checked on the fake server: section 9), and the four arms differ only in G9's or P2's own
change. Whether the put/steer stack should ride on every arm instead is the master agent's call; this plan does not, because then
control is no longer the model alone and the pilot's question (does availability, or the convention line, change the answer) mixes
with the stack's.

**The convention line** (the ruling "The model may be led to write its mathematics in a form MIP reads"), fixed before any output:

> Write each mathematical relation on its own line in LaTeX. Introduce each unknown as `Let $x$ = ...` and state a candidate
> value as `$x = v$`.

It names no method and no kind of question. Its gate: against control on the same rows and seed, no right answer turned wrong
beyond noise, the readers' coverage on the thinking reported beside it; 20 x 1 can show a loss of several rows, not a small one.

**The router** (`rt`, `rc`): software answers each fixed computation at once (class: written by software, "software's own
computation"). Compared with `rc` (the model alone, the same rows, fresh) and with frozen10's stored arm A answers (4B NVFP4 W4A8 ·
llama.cpp+MIP · Colab L4: 96 answers, 905,169 tokens, median 9,858, 90 right by the rule; another run and another arm, so totals
only). Reported: right answers, tokens and seconds of each, what software saved, every written value checked again independently;
a question software refuses goes to the model and is counted.

**The fork behaviour stage** (`fb`, labelled "behaviour test, not a gain"): B: 4 prefixes cut after a verified line (from the bank's
wrong and right answers, 2 each), 2 continuations each with `--verified-candidate-close`: does the model answer with its own verified
value, re-open the work, or loop. C: 2 prefixes, the variants `silent`, `fact`, `reason`, 2 continuations each: does the false value
come back within 20 lines, does the line draw re-checks or a loop. 20 continuations; no "nothing" arm, no rate. These prefixes are
`div_big` fixed computations, which the router takes first: the stage says only how the model behaves after the act.

Session limits: `max_minutes` 285, `max_cu` 11.0 (the high case below with `fb`, 10.68 CU, plus server starts); the driver's deadline
is min(285, 11.0 / 2.33 x 60 = 283.3) - 5 = 278 minutes after the VM opens; `poll_s` 120; `new_wait_total_s` 3600.

## 6. What the PC reads from the pilot afterwards, and what the records must keep

Read on the PC after the session (no model; the mutual-support plan 9.3, item 3), from the four arms' records:

1. **X2, reading the model's setup:** the lines where the thinking puts the question into symbols (equations, a finite set), how many
   per answer and per question, read by the stream readers and `SymbolicReader` on the full text.
2. **X10, setups software can solve:** of those, how many software solves (the solution set, the enumeration), and whether the
   solution matches the gold; a ceiling, not a gain.
3. **X3, anchors:** the values the thinking settles on and keeps, and where it doubts one.
4. **X5, completeness:** "find all" questions where the model's set is missing a member software finds.
5. **Hand algorithms (upgrade 4):** tokens spent on an algorithm the model works by hand after its start.
6. **G8's precision on MATH:** every `block would pay` / verifier / executor point the gate recorded, read by hand (its precision
   there is unmeasured); and, with the watch ids, the fence's probability at those line starts (for `--sandbox-open`).
7. **The P2 gate:** the readers' coverage on the thinking, convention against control, beside the rows turned right to wrong.
8. **G9:** the opening rate per mode (k of 20), the programs that print the gold, control's accuracy; its stop rule, fixed before
   any output: a mode that opens a block on at most 2 of 20 does not go on; the main stage only if the rates give an expected 9
   discordant pairs for.
9. **The service under load:** asks, plans, `no plan for slot`, `service errors`, `stream sync late` at 8 in flight.

What the records must keep for those readings, and where (all written by tir4b as it goes, so a budget cut keeps them):
- the **full thinking text** of every answer: `records.json` `text` (the decoded output from the opened `<think>`, thinking and
  answer) for finished answers, `inflight.jsonl` `text` for one cut;
- the **token ids**: `ids.jsonl` (`--ids`) with the spans software put (none in a record-only arm);
- the **per-token probabilities**: `signals.jsonl` (`tokprob` top 4 at every token, `cand`), `signals.partial.jsonl` on a cut; at
  line starts the fence's own probability only once the watch ids exist (section 4, item 3);
- the **detectors' rows and the channel counts**: `report.json` (`detectors`, `channel`), or `report.partial.json` on a cut;
- the **blocks** (fence arm): `records.json` `events` (`output` with the code and what it printed).
About 41 bytes a token of `signals.jsonl` (measured on 2026-11-26): 80 answers x 5,000 tokens is about 16 MB; the pack carries it.

## 7. The nine-item report

1. **How many:** `rt` 48 rows x 2 seeds = 96 answers (software's, no generation); `rc` 16 x 1 x 1 = 16; `sx` 2 rows x 1 seed x 4 arms
   = 8; `p1`-`p4` 20 rows x 1 seed x 4 arms = 80; `fb` 8 + 12 = 20 continuations. Generated: 104 answers and 20 continuations
   (88 answers without the router stages).
2. **Sets:** `rt`, `rc`: frozen10's 48 DeepMind rows (development rows since frozen10 was read). The pilot: MATH-500 test, the
   census's ids (development rows since 2026-11-26), `pilot.jsonl` (ids in `results/sandbox-available/rows.json`; text outside the
   repository). `fb`: the fork bank (development rows of token-channel, frozen10, the first L4 look, stage3).
3. **Difficulty:** the pilot MATH levels 1-4 (L1 5, L2 5, L3 6, L4 4); `rt` / `rc` the frozen10 rows (DeepMind modules as drawn).
4. **Kind:** the pilot: Algebra 7, Intermediate Algebra 4, Prealgebra 4, Precalculus 2, Number Theory 1, Counting & Probability 1,
   Geometry 1; by census class formula 5, solve 5, enumerate 5, needs-modelling 5; **none is one fixed computation (0 of 20)**.
   `rt`, `rc`, `fb`: every question is one fixed computation (48 of 48, `read_exact`), so they measure software answering or the
   model's behaviour after an act, never MIP guiding a model's reasoning.
5. **Expected time,** from `scripts/colab/accelerator_cost.py` with the measured L4 numbers only (2.33 CU/h; setup with one build 656
   s, measured 2026-11-25; 40.1 tok/s at 1 in flight, 72 tok/s total at 8; at 2 in flight 44.7 tok/s interpolated, an estimate).
   Tokens: `rc` low 9,429 an answer **measured** (frozen10 arm A, 905,169 / 96; an arm with MIP, so near, not equal, to control),
   middle 12,499 **measured** (2026-11-25, 8 answers on 4 of the hardest of these rows), high 20,000 **assumed**; the pilot and its
   smoke 3,000 / 5,000 / 10,000 an answer **assumed** (no MATH answer of levels 1-4 is on record for this build); `fb` assumed (B
   continuations are answers only: 300 / 500 / 1,000; C continuations to the end: 3,000 / 8,000 / 15,000).

   | Stage | Low | Middle | High |
   |---|---|---|---|
   | s0 setup | 10.9 min, 0.42 CU (measured) | same | same |
   | rt router | about 1 min, 0.04 CU | same | 10 min (budget), 0.39 CU |
   | rc control | 34.9 min, 1.36 CU | 46.3 min, 1.80 CU | 50 min (budget; 74 uncut), 1.94 CU |
   | sx smoke (4 arms in turn, 2 in flight, +1 min a server start) | 13.0 min, 0.50 CU | 18.9 min, 0.73 CU | 30 min (budget; 33.9 uncut), 1.17 CU |
   | p1-p4 (4 x 20 answers, 8 in flight, +1 min a server start each) | 59.6 min, 2.31 CU | 96.6 min, 3.75 CU | 144 min (4 budgets of 35 + 4; 189 uncut), 5.59 CU |
   | **the session without `fb`** | **119.4 min, 4.64 CU** | **173.7 min, 6.75 CU** | **244.9 min, 9.51 CU** |
   | without the router stages (if not merged) | 83.5 min, 3.24 CU | 126.4 min, 4.91 CU | 184.9 min, 7.18 CU |
   | `fb`, apart (strikeable) | 8.9 min, 0.35 CU | 23.2 min, 0.90 CU | 30 min (budget; 43.6 uncut), 1.17 CU |

   Add up to 2.5 minutes for a cut at the deadline. What could make it longer: one long answer (each budget bounds it), a kernel run
   that takes its time (fence arm), `colab new` waiting for a card (no cost).
6. **Cards:** Colab L4 (sm_89, the build's label). `accelerator_cost.py --card L4 T4 A100 H100 G4`: L4 as above; the others print
   "no measurement" and are other architectures for the sm_89 W4A8 build (another environment, never pooled), so they do not count
   for this label. Memory: the 4B and 8 slots' KV cache at full context fit the L4 (23,034 MiB; 8 in flight ran with `-c 262144` on
   2026-11-26). CPU: 12 vCPU served 8 in flight with MIP's host work on 2026-11-26.
7. **Engine and build:** llama.cpp `1deefcca395743049c3820ab8f9b15043f3e9446` (`setup_l4.sh`'s `LLAMA_REV`) with
   `third_party/llama.cpp/mip-channel.patch` (sha256 prefix `5d9fe2cc2d7f9abf`), sm_89, W4A8; `qwen35-4b-nvfp4-axion.gguf`. Label of
   every stage: **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4** (the channel on, record only in the pilot; `rt` uses no engine).
8. **What is tested and why:** the pilot (G9 and P2): whether the Sandbox merely available (tool, fence) or one writing-convention line
   changes the system's answers on questions that need reasoning, the opening rate, the convention's coverage and right to wrong; and
   the first records of the 4B's thinking on such questions for the readings of section 6; with the service at 8 in flight. `rt` /
   `rc`: the router's right answers and its saving against the model alone. `fb`: the model's behaviour after a verified-candidate
   close and after each wrong-path variant. Development rows, pilots: no gain is claimed from any stage.
9. **Every flag of every arm** (read from `tools/igc/tir4b.py`'s argparse and code and the stage scripts):
   - **Harness, every arm:** `--model /content/mip-work/q4b-hf` (tokenizer and chat template); `--server http://127.0.0.1:8093`
     (llama-server on the VM); `--rows FILE`; `--samples 1` (one answer per row); `--seed 1` (each row and sample's seed, shared by
     every arm); `--live 8` (answers in flight; 2 in the smoke); `--ids` (token ids recorded); `--exact-score` (the exact scorer's
     verdict beside the rule's `right`; scoring only); `--out DIR`; `--channel-port 8095` (the MIP service's port, the server's
     `MIP_CHANNEL`). Sampling T 0.6, top-p 0.95, top-k 20 (the model card's); full context, no `--max-tokens`.
   - **Server:** `-ngl 999 -c 262144 -np 9 -kvu -fa on --no-cache-idle-slots -ctk q8_0 -ctv q8_0 -cram 0 --prio 2` (a slot for each
     of the 8 answers and a spare); `MIP_CHANNEL=127.0.0.1:8095`; `MIP_CHANNEL_SIGNALS=tokprob,cand` and `MIP_CHANNEL_TOKPROB_K=4`
     (record only: each token's top-4 probabilities and the chain's candidates; they changed no token on 2026-11-26).
   - **The record-only channel, every pilot arm:** `--channel` (the shim streams every token to the MIP service in tir4b; with no
     put flag it steers nothing); `--stream-detect` (the loop detectors read every token in the service; counted, never act here);
     `--unified-detect` (UnifiedDetector read-only at every `=`); `--loop-onset` (the loop study's detectors, count-only);
     `--sandbox-gate` (the Sandbox gate reads every line and records where a verifier, executor or enumerator would open, and where a
     block would pay; count only).
   - **p1 control:** nothing else. **p2 tool:** `--sandbox-available tool` (python offered in Qwen3.5's own tool format with a
     one-sentence description; nothing says when to use it). **p3 fence:** `--execute` (a ```python block the model closes runs on
     the VM's throwaway kernel, its output comes back as an output block) and `--sandbox-available fence` (one system line says a
     ```python block runs); model-written code runs on the VM only (`STRATA_SANDBOX_THROWAWAY=1`). **p4 convention:** `--system
     "<the fixed text>"` (a system turn before the question holding only the writing convention; a dedicated flag replaces it when
     added).
   - **rt:** the router's flag (not merged; named when it exists): a question that is one fixed computation, read exactly by two
     readers that agree, with one reading and its asked form read, is answered at once with no thinking; any refusal sends it to the
     model. **rc:** the harness flags only (no channel): the model alone.
   - **fb:** the smoke stack (`smoke_l4.STACK`: `--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join
     --guard-progress --loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768 --think-only --question-quote
     --approx-put --answer-rewind 2 --letter-count --question-line --long-value --channel --stream-detect --closed-equation
     --algorithm-track --repetend --steer-needed`; each flag's line is in the first draft of this plan, unchanged in the code) plus
     `--closing-line`; B adds `--verified-candidate-close` (a candidate the model states in the thinking that the exact candidate
     check judges true and the whole answer closes the thinking; the model answers itself); C adds `--wrong-path silent|fact|reason`
     (a stated candidate or a closed-equation line proved false is stepped back on: its first tokens lowered for one step; the fact
     line with both values; the fact and a fixed sentence that this path is wrong).

## 8. One session or two, by the numbers

**One session.** With the `div_big` stage 2 rerun dropped and the fork tests reduced to a behaviour stage, everything ready fits one
L4 session: 119-245 minutes and 4.6-9.5 CU at the three assumptions without `fb` (84-185 minutes, 3.2-7.2 CU if the router is not
merged), plus 0.35-1.17 CU for `fb`. A single session ran 89 minutes on 2026-11-26; the budgets now bound every stage, so one long
answer cannot eat the session. Two sessions would pay the setup twice (656 s, 0.42 CU) for no stage that is waiting on another.
Balance: 154.61 CU on record; the session at most 11.0 CU by its limits.

Left for later sessions, and why: the measurements of B (`--verified-candidate-close`, the three arms nothing / closes only / closes
and writes) and C on MATH prefixes, which need the pilot's thinking first; the Sandbox main stage (only if the pilot's stop rule says
go); `--sandbox-open bias|force` (needs the fence's probability at line starts, from this pilot once the watch ids exist); the forced
profile arm (a hint, outside the General Style); the A/A run of T12; the API reader runs after the session on the PC only.

## 9. Checked on the PC for this plan

- A record-only channel arm (`--channel --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score`, with and without
  `--sandbox-available tool`, the signals `tokprob,cand` on the fake server) on the preflight's 3 stored answers: without `--sandbox-available`: 3 answers, 32,921 tokens, **0 events, 0 injected tokens, plans 0, steered 0** (asks 596, dists 596, `signal tokprob` 32,921, `signal cand` 596): the record-only channel steers nothing. With `--sandbox-available tool` the run is refused on the PC (`a block runs only on a throwaway VM, or in the isolation box`), as it must be; the G9 note's dry run with a kernel that refuses to start covered the tool arm without the channel. I ran both.
- `accelerator_cost.py` for every figure of section 7, item 5.
- Not checked: any stage on a VM; the stage scripts' channel mode and the router (not built); the bank.

---

# Colab session ที่สาม: แผน (2026-11-26 ยังไม่เปิด)

แผนแม่บท "งานถัดไป" ข้อ 2 (ส่วนที่ยังเปิด) และข้อ 4 (G9 pilot ความพร้อมใช้ของ Sandbox) ตามที่ master agent ตัดสินเมื่อ 2026-11-26 หลังแผนการช่วยกันสองฝ่าย
(`docs/plans/2026-11-26-mutual-support-plan.md` หมวด 2, 9.2, 9.3): ศูนย์กลางของ session คือ MATH pilot พร้อม arm ธรรมเนียมการเขียน ขั้น router ถ้า routing
mode merge แล้ว และ fork หนึ่งขั้นเป็นการทดสอบพฤติกรรมเท่านั้น กฎ: `AGENTS.md` "One Colab session carries every test that is ready", "The accelerator is
chosen by calculation", "How a test is run" (รายงาน 9 ข้อ), "Evidence before mechanisms" และคำตัดสินของผู้พัฒนา 2026-11-26 (`AGENTS.md` ที่ `adf6037`
ตั้งแต่ "What software can do at once, software does" ถึง "The model may be led to write its mathematics in a form MIP reads") ไม่มีอะไรในนี้ได้รันแล้ว
การเปิด session เป็นของผู้พัฒนา

## 1. สิ่งที่เปลี่ยนบน PC ตั้งแต่ session ที่สอง (สร้างและทดสอบที่นี่ 2026-11-26)

ขั้น 2 ของ session L4 ที่สองถูกตัดด้วยขีดจำกัดของ session เมื่อจบ 7 จาก 8 คำตอบ `report.json` และ `signals.jsonl` หายไป คำตอบที่ 8
(`dm_div_big-565#0` ราว 70,300 token) ไม่เหลือข้อความเลย และขั้นนั้นต้องดึงด้วยมือ (`results/token-channel/session2-l4-2026-11-25.txt`)
ตอนนี้ (commit บน `worktree-agent-a6e6a66132244ed3c` ดูรายงาน):

- **tir4b เขียนผลไประหว่างทาง** (`tools/igc/run_writer.py`) ทุกการเขียนเป็นแบบ atomic (ไฟล์ชั่วคราวแล้ว rename) `records.json` และ
  `ids.jsonl` เขียนเมื่อคำตอบจบเหมือนเดิม ทุก `SNAPSHOT_S` = 60 วินาที (สองครั้งต่อการ poll ของ driver ที่ 120 วินาที) และเมื่อได้ SIGTERM:
  `report.partial.json` (เนื้อ report สุดท้ายเอง สร้างด้วยฟังก์ชันเดียวกัน บวก `partial`, `in_flight`, `waiting` และเมื่อถูกตัด `cut`),
  `signals.partial.jsonl` (สัญญาณของทุกคำตอบจนถึงตอนนั้น แต่ละบรรทัดมี `finished`), `inflight.jsonl` (token และข้อความจนถึงตอนนั้นของแต่ละ
  คำตอบที่ยังไม่จบ ใต้ channel ใช้ token ที่ shim สตรีมมาเมื่อมันนำหน้า driver เพราะ request เดียวยาวได้หลายหมื่น token) ไฟล์ partial ถูกลบเมื่อ
  เขียน `report.json` แล้ว โฟลเดอร์ของ run ที่จบจึงมีไฟล์ชุดเดิม มีชื่อของตัวเองเพราะการมีอยู่ของ `report.json` แปลว่า "run จบแล้ว" สำหรับ
  `tools/igc/answer_check.py`, `scripts/a100/watch9.sh` และ `scripts/colab/run_sandbox_available.sh`
- **ฝั่ง VM ตัดและแพ็ก** (`scripts/colab/vm_stages.py`) ขั้นหนึ่งมี `budget_min` ได้ เมื่อหมด ขั้นนั้นถูกตัด (`cut: budget`) แพ็ก และขั้นถัดไป
  เริ่ม ขีดจำกัดของ session (`session_s` ที่ driver ส่งมา หรือไฟล์ `CUT` ที่ driver เขียนเมื่อถึง deadline) ตัดขั้นที่กำลังรัน (`cut: session`)
  แพ็ก และไม่เริ่มขั้นใดหลังจากนั้น (`DONE` เป็น `cut <stage>`) การตัดคือ SIGTERM ไปที่ process group ของขั้น (tir4b เขียนสิ่งที่มี) แล้ว
  SIGKILL หลัง `CUT_GRACE_S` = 60 วินาที แพ็กบางส่วนของขั้นที่กำลังรัน (`<name>.partial.tar.gz`) เขียนใหม่ทุก `PARTIAL_PACK_S` = 300 วินาที
  (margin 5 นาทีของ driver) จึงมีแพ็กที่เก่าไม่เกินหนึ่ง margin เสมอแม้คำสั่งตัดของ driver จะหาย
- **driver ดึงขั้นที่ถูกตัดก่อนหยุด VM** (`scripts/colab/session_driver.py`) เมื่อถึง deadline มันเขียน `CUT` รอได้ถึง `CUT_WAIT_S` = 150
  วินาที (อ่านทุก 30 วินาที) ให้ขั้นจบและแพ็ก ดึงตามสภาพ (แพ็กหรือแพ็กบางส่วน และ `<name>.cut`) แล้วจึงหยุด VM รายงานสุดท้ายระบุทุกขั้นที่ถูก
  ตัด (budget หรือ session) หรือยังรันอยู่ พร้อมไฟล์ที่ดึงมา token ของขั้นที่ถูกตัดมาจาก `report.partial.json` และระบุว่าเป็น partial

ตรวจบน PC (llama-server ปลอม tokenizer แทน; ผมรันเอง): tree เก่า (`cab765c`) กับ tree นี้บนชุด flag `base` และ `all` ของ integration gate
และชุดสัญญาณ ได้ไฟล์ชุดเดียวกัน `ids.jsonl` และ `signals.jsonl` เท่ากันทุก byte `records.json` และ `report.json` เท่ากันยกเว้นคีย์เวลาของ
gate (`seconds`, `tool_seconds`, `slot`) เมื่อ snapshot ทุก 1 วินาที ไฟล์ partial ปรากฏระหว่าง run และหายไปตอนจบ ไฟล์สุดท้ายยังเหมือนเดิม
การตัดหลัง 20 วินาทีเหลือ `records.json` (จบ 2) `report.partial.json` (แถว detector 53 แถว จำนวนของ channel ชั้นคำตอบ) และ
`inflight.jsonl` (3 คำตอบที่กำลังรัน ข้อความ 9,486 ถึง 15,224 token ต่อคำตอบ)
integration gate ผ่านบน commit `b4a5e26` ของ branch นี้ (ผมรันเอง: 1,429 วินาที ทุกขั้น a1, a2, b0, b1, c8, ขั้น determinism และ 20 ชุด flag;
ห้า flag รันแต่ไม่ถูกกระตุ้นบนคำตอบที่เก็บไว้: `--closed-equation`, `--factor-fact`, `--sandbox-gate`, `--wrong-path` ทั้งสามค่า)

## 2. คำตอบที่วิ่งไม่หยุด: ทางเลือกให้ผู้พัฒนา (ไม่ได้สร้างอะไรที่จบคำตอบ)

กรณี: `dm_div_big-565#0` วิ่งถึงราว 70,300 token ใน 53 นาที (ตอนท้ายรันอยู่คนเดียว 29 tok/s ที่ context 70k) คำตอบเดียวกันจบที่ 10,685
token เมื่อบ่ายวันก่อน และ sample อีกตัวของแถวเดียวกันจบที่ 4,365 ข้อความของมันไม่ถูกบันทึก จึงไม่รู้ว่ามันทำอะไรอยู่ (`inflight.jsonl` จะ
แสดงในครั้งหน้า) `AGENTS.md`: context เต็มทุกรอบ ห้าม `--max-tokens` (เพดานทำให้ "จะตอบได้ที่ 90k" กับ "loop ตลอดไป" กลายเป็นการจบแบบเดียวกัน)

| ทางเลือก | ทำอะไร | ต้นทุน | เข้ากับ "ห้าม --max-tokens" ไหม |
|---|---|---|---|
| (ก) budget ของขั้น (สร้างแล้ว) | ขั้นถูกตัดที่ `budget_min` ทุกคำตอบของขั้นที่ยังรันถูกตัดด้วย ข้อความแต่ละคำตอบเก็บไว้ (`inflight.jsonl`) คำตอบที่จบนับไว้ (`report.partial.json`) | คำตอบที่รันอยู่ตอนตัดไม่มีตอนจบ ในขั้นแบบคู่ ทั้งสอง arm ถูกตัดที่เวลาเดียวกัน คู่ที่เสียจึงไม่ใช่แถวเดียวกันในแต่ละ arm ไม่มีอะไรใน tir4b เปลี่ยน | ได้: ไม่มีคำตอบใดถูกจำกัด ขั้นต่างหากที่ถูกจำกัด การตัดบันทึกเป็นการตัด ไม่ใช่ `length` |
| (ข) รายงานอย่างเดียว | tir4b พิมพ์และบันทึก (ใน `report.partial.json`) คำตอบที่เกินจำนวนเท่าของ token ยาวสุดในบันทึกของแถวนั้น (ค่าที่กำหนดก่อน run เช่น 4 เท่า ที่มาคือบันทึก) | ไม่มี ไม่ประหยัดเวลา | ได้ |
| (ค) ขอบต่อคำตอบที่มีการจบของตัวเอง | คำตอบที่เกินจำนวนเท่านั้นจบเป็น `runaway` (ไม่ใช่ `length`) ข้อความเก็บไว้ ให้คะแนนผิด รายงานแยก | เป็นเพดานในอีกชื่อ: "จะตอบได้ที่ 90k" กลายเป็น `runaway` ขอบขึ้นกับประวัติของแถว (แถวใหม่ไม่มี) ผลบวกหรือลบบนแถวเหล่านั้นจึงไม่ใช่ของ model | ไม่: ต้องให้ผู้พัฒนาตัดสิน |
| (ง) ถือเป็น loop ชนิดหนึ่ง | ถ้าข้อความเป็น token run (เช่นทศนิยมซ้ำที่เขียนออกมาทีละหลัก แบบที่ `9520` จบกลางหลักที่ซ้ำ) ตัวตรวจ `token_run` (นับอย่างเดียววันนี้ `tools/igc/loop_onset.py`) กับคาบของทศนิยมซ้ำ (รู้จากการหาร I2) ให้ loop ชนิดของตัวเองพร้อมตัวปิดของตัวเอง (`AGENTS.md`: loop แต่ละชนิดมีการจัดการของตัวเอง) | การสร้าง replay และ fork test ขอบเขตยังไม่รู้จนกว่า `inflight.jsonl` จะแสดงว่า 70k token นั้นคืออะไร | ได้: ทำเมื่อตรวจพบ loop เหมือนการปิด loop |
| (จ) ต่อคำตอบที่ถูกตัดทีหลัง | ข้อความของคำตอบที่ถูกตัด (`inflight.jsonl`) เป็น prefix ของ fork และต่อในขั้นหลัง (fork_probe) | เป็นการต่อของอีก run (path noise จากจุดตัด) ระบุไว้ | ได้ |

แผนด้านล่างใช้ (ก) อย่างเดียว และ (ข) เป็นการอ่าน `inflight.jsonl` หลัง session (ค) รอผู้พัฒนา (ง) รอข้อความ

## 3. session นี้มีไว้ทำอะไร (การตัดสินของ master agent 2026-11-26)

แผนการช่วยกันสองฝ่าย (`docs/plans/2026-11-26-mutual-support-plan.md` หมวด 2, 9.2, 9.3) พบว่าคำตอบผิดทุกข้อในบันทึกที่กลไกฝั่ง model เข้าถึงได้
อยู่บนโจทย์ที่เป็นการคำนวณตายตัวเดียว ซึ่งตอนนี้ router (ชั้น 0: software ตอบทันทีก่อนการคิด) รับไปก่อน บนแถวเหล่านั้นขอบเขตของบรรทัดปิด การปิดเมื่อค่า
ผู้สมัครผ่านการตรวจ และบรรทัดทางผิด ลดเป็น 0 หลักฐานที่สำคัญต้องมาจากโจทย์ MATH ดังนั้น:

- **ศูนย์กลางของ session คือ MATH pilot** (G9 และ P2): MATH-500 ระดับ 1-4 จำนวน 20 ข้อ สี่ arm (control, `--sandbox-available tool`,
  `--sandbox-available fence`, บรรทัดธรรมเนียมการเขียน) แต่ละ arm 8 คำตอบพร้อมกัน เปิด channel และสัญญาณของ engine pilot จึงทำงานเชิงกลไกที่การรัน
  ขั้น 2 ใหม่ตั้งใจทำไปด้วย (service ภายใต้ 8 คำตอบพร้อมกัน การเขียน records ระหว่างทางบน VM และ `no plan for slot` เทียบกับจำนวน ask ที่นับได้)
- **ตัดการรันขั้น 2 ใหม่บนแถว `div_big` ออกจากการเป็นขั้นของตัวเอง** เหตุผล: 4 โจทย์ของมันเป็นการคำนวณตายตัวที่ router ตอบก่อนการคิดแล้ว สิ่งที่มัน
  จะแสดงเรื่องบรรทัดปิดหรือตัวคำนวณสองตัวจึงไม่ไปถึงคำตอบผิดใดอีก และงานเชิงกลไกของมัน pilot ที่ 8 คำตอบพร้อมกันรับไปแล้ว การทำซ้ำ 1a (`s1c`) ก็ตัด
  ด้วย: session ที่สองแสดงแล้วว่า 1a ซ้ำตัวเองข้าม VM สองเครื่อง
- **ขั้น router** เฉพาะถ้า routing mode merge และผ่าน integration gate ทันเวลา: แถวการคำนวณตายตัวที่ software ตอบทันที เทียบ control
- **fork หนึ่งขั้นเล็ก เป็นการทดสอบพฤติกรรมเท่านั้น** (ไม่ใช่การวัดผลได้ ต้นทุนแยกให้ผู้พัฒนาขีดทิ้งได้): model ยอมรับการปิดเมื่อค่าผู้สมัครผ่านการตรวจ
  หรือไม่ และบรรทัดทางผิดทั้งสามแบบทำให้เกิดการตรวจซ้ำหรือ loop หรือไม่
- **ช่วงคิดของ pilot คือแหล่งแรก** ของขอบเขตการอ่าน setup ของ model, software แก้ setup นั้น, anchor และความแม่นของประตู Sandbox บน MATH (หมวด 6
  ระบุว่า PC อ่านอะไรหลังจากนั้น และ records ต้องเก็บอะไร)

**การรายงานทุกขั้น** (คำตัดสิน 2026-11-26): ผลคือของระบบ (model + MIP) ไม่เรียกว่าของ model; ชั้นของแต่ละคำตอบ (ของ model เอง; software นำ;
software เขียน แยกเป็น "ค่าของ model ที่ตรวจแล้ว" กับ "การคำนวณของ software เอง") ให้ไว้ข้าง ๆ เป็นการวินิจฉัยว่าส่วนไหนทำอะไร ไม่ใช่ข้อจำกัด; และ
ต้นทุน token และวินาที ให้ไว้ข้างคำตอบถูก (ต่อ arm: คำตอบถูก token รวม มัธยฐาน token ต่อคำตอบ วินาทีจริง วินาทีต่อคำตอบ) คำตอบผิดที่ software
เขียนหยุดกลไกที่เขียนมัน

## 4. ความพร้อม: สิ่งที่ต้องเป็นจริงบน PC ก่อนเปิด VM

1. **tip ที่ merge แล้วผ่าน integration gate** ทั้งแต่ละ flag ใหม่เดี่ยว ๆ และทั้งหมดพร้อมกัน (`scripts/pc/integration_gate.py`; a2 "patch applies" และ
   b1 "harness" ต้องรัน ไม่ข้าม) การเปลี่ยน tir4b ของ agent อื่น (ตัวตรวจค่าผู้สมัครและ flag ของมัน arm ความพร้อมใช้ที่ไม่มีข้อความใบ้ "printed nothing"
   และการเรียกอัตโนมัติ routing mode เมื่อมี) และ branch นี้ merge ก่อน gate รันบน merge ชุดของ gate ต้องมี **ชุด flag ตรงตัวของทุก arm** ในแผนนี้ (หมวด 5)
   ไม่เช่นนั้น launcher แบบ `smoke_l4` จะปฏิเสธ (เมื่อ 2026-11-26 ขั้น 2 ต้องใช้ `SMOKE_NO_PREFLIGHT=1`; แผนนี้ไม่ใช้ทางเลี่ยง)
2. **patch ไม่เปลี่ยน จึงไม่มี Gate 1 และ build ครั้งเดียว** `git log 311e988..HEAD -- third_party/llama.cpp/mip-channel.patch` ว่าง (ตรวจบน `cab765c`):
   patch คือตัวที่ Gate 1 ผ่าน 6 จาก 6 เมื่อ 2026-11-26 (sha256 ขึ้นต้น `5d9fe2cc2d7f9abf`) ขั้น `s0` build เฉพาะ MIP (`SKIP_STOCK=1`) ตรวจอีกครั้งบน
   tip ที่ merge ถ้า patch เปลี่ยน Gate 1 กลับมา (build stock ด้วย: setup 1,351 วินาทีที่วัดได้แทน 656 วินาที บวก Gate 1 92 วินาที)
3. **build ที่ยังไม่ merge** (ขั้นหรือ arm ที่ build ยังไม่ merge และไม่ผ่าน gate ถูกเว้นออก ไม่รันด้วยตัวแทน):
   - **pilot ที่เปิด channel** (`scripts/colab/run_sandbox_available.sh`): วันนี้รัน arm พร้อมกันบน server เดียวโดยปิด channel server หนึ่งตัวต่อ MIP
     service ได้ตัวเดียว (`MIP_CHANNEL` เป็น host:port เดียว) arm ที่เปิด channel จึงรันทีละ arm แต่ละ arm เริ่ม server ของตัวเองพร้อม `MIP_CHANNEL` และ
     `--channel-port` และแต่ละ arm เป็นขั้นของตัวเอง (budget ตัดต่อ arm และเท่ากันทุก arm) ต้องมี: โหมด channel ของสคริปต์ (`ARM` ต่อการเรียก
     `MIP_CHANNEL` env ของสัญญาณ `--channel-port`) และ case `convention` ที่ส่งข้อความในเครื่องหมายคำพูด (`$flags` วันนี้ไม่ใส่เครื่องหมายคำพูด
     พาประโยคไม่ได้) ยังไม่ได้สร้างที่นี่
   - **flag ของ arm ธรรมเนียม:** จนกว่าจะมี flag เฉพาะของ tir4b (ให้ agent ที่ถือ flag ของ tir4b เพิ่ม) arm นี้คือ `--system` ด้วยข้อความตายตัวในหมวด 5
   - **ความน่าจะเป็นของ fence ที่ต้นบรรทัด:** `SandboxGate` ไม่มี id ใน `watch` (`tools/igc/sandbox_gate.py` ไฟล์ของ agent อีกตัว) ถ้าไม่มี บันทึกราย
     token (`tokprob` top 4) จะมี token ของ fence เฉพาะเมื่ออยู่ใน top 4 ต้องมี: token id ที่เปิด fence ใน `watch` ของตัวตรวจ (อ่านจาก tokenizer
     ไม่เขียนตามชื่อ model) ให้ทุก token พาความน่าจะเป็นของมัน ยังไม่ได้สร้างที่นี่
   - **router** (ชั้น 0, X9 ของแผนการช่วยกัน): ยังไม่ merge ขั้นของมันเว้นไว้จนกว่าจะผ่าน gate
   - **ขั้น fork:** คลังและ launcher (agent อีกตัว) โดย flag ของ B และ C merge แล้วที่ `e543223`
4. **channel แบบบันทึกอย่างเดียวไม่เปลี่ยนสิ่งที่ model เขียน:** ตรวจบน server ปลอมแล้ว (หมวด 9)
5. **คำสั่งของแต่ละขั้น dry-run แล้ว:** `python scripts/colab/session_driver.py PLAN.json --dry-run`; `bash -n` ของทุกสคริปต์ขั้น; flag ของแต่ละ arm
   ตรวจกับ stamp (`preflight_stamp.check`)
6. **ไฟล์ที่ upload มีอยู่และไม่ว่าง** (driver ปฏิเสธไฟล์ที่หาย ว่าง หรือเป็นโฟลเดอร์ exit 3 ไม่เปิด VM): bundle (`bundle.tar.gz` ที่มี
   `out/preflight-stamp.json` และ `BUNDLE_COMMIT`); `pilot.jsonl` (`C:\Users\top00\mip-work\math500\sandbox-rows\` 5,497 byte มีอยู่) และ
   `smoke.jsonl` (2 แถวแรกของมัน: **ยังไม่ได้ทำ**) upload แยกไฟล์; แถวของ router (48 แถวของ frozen10 อยู่นอก repository) และคลัง fork เมื่อขั้นของมันอยู่
7. **ยอดคงเหลือ** อ่านด้วย `colab usage` และแจ้งผู้พัฒนาก่อนเปิด VM (154.61 CU ในบันทึก 2026-11-26)

## 5. session ทีละขั้น

| # | ขั้น | อะไร | budget | ไปต่อเมื่อ | หยุด session เมื่อ |
|---|---|---|---|---|---|
| s0 | setup | แตก bundle; `SKIP_STOCK=1 MIP_PATCH=... bash scripts/colab/setup_l4.sh` (build MIP, GGUF, tokenizer) | 25 นาที | exit 0; `bin-mip/llama-server --version` พิมพ์ออกมา; sha256 ของ patch ขึ้นต้น `5d9fe2cc2d7f9abf` | ล้มเหลวใด ๆ |
| rt | router (เฉพาะถ้า merge และผ่าน gate) | 48 แถวการคำนวณตายตัวของ frozen10 x 2 seed = 96 คำตอบที่ software เขียนทันที ไม่ generate | 10 นาที | เสมอ | ค่าที่ software เขียนผิด (หยุด router) |
| rc | control ของ router (เฉพาะเมื่อมี `rt`) | 16 จาก 48 แถว (16 แถวแรกตาม id กำหนดแล้ว) x 1 seed model อย่างเดียว 8 พร้อมกัน | 50 นาที | เสมอ | - |
| sx | pilot smoke | 4 arm ทีละ arm บน `smoke.jsonl` (2 แถว) เปิด channel และสัญญาณ | 30 นาที | `report.json` 4 ไฟล์ ไม่มี traceback ไม่มีอะไรถูกปฏิเสธ ไม่มี `service errors` | ล้มเหลวใด ๆ: pilot จะล้มแบบเดียวกัน |
| p1 | pilot, control | 20 แถว x 1 seed, 8 พร้อมกัน | 35 นาที | เสมอ (การตัดด้วย budget ไม่ใช่ความล้มเหลว) | tir4b exit ไม่เป็นศูนย์เอง |
| p2 | pilot, tool | เหมือนกัน `--sandbox-available tool` | 35 นาที | เหมือน p1 | เหมือน p1 |
| p3 | pilot, fence | เหมือนกัน `--execute --sandbox-available fence` | 35 นาที | เหมือน p1 | เหมือน p1 |
| p4 | pilot, convention | เหมือนกัน `--system "<ข้อความตายตัว>"` | 35 นาที | เสมอ | - |
| fb | พฤติกรรมหลัง fork (ขีดทิ้งได้; เฉพาะถ้ามีคลัง) | B: 4 prefix x ต่อ 2 ครั้งพร้อมการปิด; C: 2 prefix x 3 แบบ x ต่อ 2 ครั้ง | 30 นาที | - | - |

ลำดับ: setup หยุดทุกอย่างได้; ขั้น router ใช้หนึ่งนาทีและการหยุดเดียวของมันเกี่ยวกับตัวมันเอง; control ของมันวัดได้บางส่วน; smoke หยุด pilot ได้; arm ของ pilot
มี budget เท่ากัน การตัดจึงปฏิบัติต่อทุก arm เหมือนกัน; ขั้นพฤติกรรม fork อยู่ท้ายสุด การขีดทิ้งจึงไม่เปลี่ยนอะไรก่อนหน้า

**flag ของทุก arm ของ pilot** (นอกจากของ harness: `--rows`, `--samples 1 --seed 1`, `--live 8`, `--ids`, `--exact-score`, `--channel-port`): channel
แบบบันทึกอย่างเดียว `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate` และไม่มีอะไรที่ใส่หรือ steer; server มี `MIP_CHANNEL`,
`MIP_CHANNEL_SIGNALS=tokprob,cand`, `MIP_CHANNEL_TOKPROB_K=4` control จึงยังเป็น "model อย่างเดียว" ในสิ่งที่มันอ่านและเขียน (ตรวจบน server ปลอม: หมวด 9)
และสี่ arm ต่างกันเฉพาะการเปลี่ยนของ G9 หรือ P2 เอง ควรให้ stack ที่ใส่/steer ค่าไปกับทุก arm แทนหรือไม่ เป็นการตัดสินของ master agent แผนนี้ไม่ใส่ เพราะ
ถ้าใส่ control จะไม่ใช่ model อย่างเดียวอีก และคำถามของ pilot (ความพร้อมใช้หรือบรรทัดธรรมเนียมเปลี่ยนคำตอบหรือไม่) จะปนกับของ stack

**บรรทัดธรรมเนียม** (คำตัดสิน "The model may be led to write its mathematics in a form MIP reads") กำหนดก่อนเห็นผลใด ๆ ใช้ข้อความภาษาอังกฤษตรงตัว:

> Write each mathematical relation on its own line in LaTeX. Introduce each unknown as `Let $x$ = ...` and state a candidate
> value as `$x = v$`.

ไม่ระบุวิธีและชนิดโจทย์ gate ของมัน: เทียบ control บนแถวและ seed เดียวกัน ไม่มีคำตอบถูกที่กลายเป็นผิดเกินระดับ noise และรายงานความครอบคลุมของตัวอ่านบน
ช่วงคิดข้าง ๆ 20 x 1 แสดงการเสียหลายแถวได้ ไม่ใช่การเสียเล็กน้อย

**router** (`rt`, `rc`): software ตอบการคำนวณตายตัวแต่ละข้อทันที (ชั้น: software เขียน "การคำนวณของ software เอง") เทียบกับ `rc` (model อย่างเดียว
แถวเดียวกัน รันใหม่) และกับคำตอบ arm A ของ frozen10 ที่เก็บไว้ (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4: 96 คำตอบ 905,169 token มัธยฐาน 9,858 ถูก 90
ตาม rule; อีก run และอีก arm จึงเทียบผลรวมเท่านั้น) รายงาน: คำตอบถูก token และวินาทีของแต่ละฝั่ง สิ่งที่ software ประหยัด ทุกค่าที่เขียนตรวจซ้ำอย่าง
อิสระ โจทย์ที่ software ปฏิเสธส่งให้ model และนับไว้

**ขั้นพฤติกรรม fork** (`fb` ระบุว่า "ทดสอบพฤติกรรม ไม่ใช่ผลได้"): B: 4 prefix ตัดหลังบรรทัดที่ตรวจแล้ว (จากคำตอบผิดและถูกในคลัง อย่างละ 2) ต่อ 2 ครั้งด้วย
`--verified-candidate-close`: model ตอบด้วยค่าที่ตรวจแล้วของตัวเอง เปิดงานใหม่ หรือ loop C: 2 prefix แบบ `silent`, `fact`, `reason` ต่อแบบละ 2 ครั้ง:
ค่าเท็จกลับมาภายใน 20 บรรทัดหรือไม่ บรรทัดทำให้เกิดการตรวจซ้ำหรือ loop หรือไม่ รวม 20 การต่อ; ไม่มี arm "ไม่ทำ" ไม่มีอัตรา prefix เหล่านี้เป็นการคำนวณ
ตายตัว `div_big` ที่ router รับไปก่อน ขั้นนี้บอกได้เพียงว่า model ทำตัวอย่างไรหลังการกระทำ

ขีดจำกัดของ session: `max_minutes` 285, `max_cu` 11.0 (กรณีสูงด้านล่างรวม `fb` 10.68 CU บวกการเริ่ม server) deadline ของ driver คือ min(285, 11.0 / 2.33
x 60 = 283.3) - 5 = 278 นาทีหลังเปิด VM; `poll_s` 120; `new_wait_total_s` 3600

## 6. สิ่งที่ PC อ่านจาก pilot หลังจากนั้น และสิ่งที่ records ต้องเก็บ

อ่านบน PC หลัง session (ไม่มี model; แผนการช่วยกัน 9.3 ข้อ 3) จาก records ของสี่ arm:

1. **X2 การอ่าน setup ของ model:** บรรทัดที่ช่วงคิดแปลงโจทย์เป็นสัญลักษณ์ (สมการ เซตจำกัด) ต่อคำตอบและต่อโจทย์ อ่านด้วยตัวอ่าน stream และ `SymbolicReader`
   บนข้อความเต็ม
2. **X10 setup ที่ software แก้ได้:** ในนั้น software แก้ได้กี่อัน (เซตคำตอบ การนับ) และคำตอบตรงกับเฉลยหรือไม่; เป็นเพดาน ไม่ใช่ผลได้
3. **X3 anchor:** ค่าที่ช่วงคิดลงตัวและเก็บไว้ และตรงที่มันสงสัยค่าหนึ่ง
4. **X5 ความครบ:** โจทย์ "หาทั้งหมด" ที่เซตของ model ขาดสมาชิกที่ software หาได้
5. **อัลกอริทึมมือ (การยกระดับข้อ 4):** token ที่ใช้กับอัลกอริทึมที่ model ทำด้วยมือหลังเริ่มมัน
6. **ความแม่นของ G8 บน MATH:** ทุกจุด `block would pay` / verifier / executor ที่ประตูบันทึก อ่านด้วยมือ (ความแม่นตรงนั้นยังไม่ได้วัด); และเมื่อมี id ของ
   watch ความน่าจะเป็นของ fence ที่ต้นบรรทัดเหล่านั้น (สำหรับ `--sandbox-open`)
7. **gate ของ P2:** ความครอบคลุมของตัวอ่านบนช่วงคิด ธรรมเนียมเทียบ control ข้างแถวที่ถูกกลายเป็นผิด
8. **G9:** อัตราการเปิดต่อโหมด (k จาก 20) โปรแกรมที่พิมพ์เฉลย ความแม่นของ control; กฎหยุดที่กำหนดก่อนเห็นผล: โหมดที่เปิดบล็อกไม่เกิน 2 จาก 20 ไม่ไปต่อ;
   ขั้นหลักเฉพาะเมื่ออัตราให้คู่ไม่ตรงกันที่คาดว่าเป็นฝ่ายบวก 9 คู่
9. **service ภายใต้ภาระ:** ask, plan, `no plan for slot`, `service errors`, `stream sync late` ที่ 8 พร้อมกัน

สิ่งที่ records ต้องเก็บสำหรับการอ่านเหล่านั้น และอยู่ที่ไหน (tir4b เขียนทั้งหมดระหว่างทาง การตัดด้วย budget จึงเก็บไว้ได้):
- **ข้อความช่วงคิดเต็ม** ของทุกคำตอบ: `text` ใน `records.json` (ผลลัพธ์ที่ถอดรหัสตั้งแต่ `<think>` ที่เปิด ทั้งช่วงคิดและคำตอบ) สำหรับคำตอบที่จบ และ `text`
  ใน `inflight.jsonl` สำหรับคำตอบที่ถูกตัด
- **token id:** `ids.jsonl` (`--ids`) พร้อม span ที่ software ใส่ (ไม่มีใน arm บันทึกอย่างเดียว)
- **ความน่าจะเป็นราย token:** `signals.jsonl` (`tokprob` top 4 ทุก token, `cand`), `signals.partial.jsonl` เมื่อถูกตัด; ที่ต้นบรรทัด ความน่าจะเป็นของ fence
  เองเฉพาะเมื่อมี id ของ watch (หมวด 4 ข้อ 3)
- **แถวของตัวตรวจและจำนวนของ channel:** `report.json` (`detectors`, `channel`) หรือ `report.partial.json` เมื่อถูกตัด
- **บล็อก** (arm fence): `events` ใน `records.json` (`output` พร้อมโค้ดและสิ่งที่พิมพ์)
ราว 41 byte ต่อ token ของ `signals.jsonl` (วัด 2026-11-26): 80 คำตอบ x 5,000 token ราว 16 MB แพ็กพาไปได้

## 7. รายงาน 9 ข้อ

1. **จำนวน:** `rt` 48 แถว x 2 seed = 96 คำตอบ (ของ software ไม่ generate); `rc` 16 x 1 x 1 = 16; `sx` 2 แถว x 1 seed x 4 arm = 8; `p1`-`p4` 20 แถว x 1
   seed x 4 arm = 80; `fb` 8 + 12 = 20 การต่อ generate 104 คำตอบและ 20 การต่อ (88 คำตอบถ้าไม่มีขั้น router)
2. **ชุด:** `rt`, `rc`: 48 แถว DeepMind ของ frozen10 (development rows ตั้งแต่อ่าน frozen10) pilot: MATH-500 test, id ของ census (development rows ตั้งแต่
   2026-11-26), `pilot.jsonl` (id ใน `results/sandbox-available/rows.json` ข้อความอยู่นอก repository) `fb`: คลัง fork (development rows ของ token-channel,
   frozen10, การดูครั้งแรกบน L4, stage3)
3. **ความยาก:** pilot MATH ระดับ 1-4 (L1 5, L2 5, L3 6, L4 4); `rt` / `rc` แถวของ frozen10 (module DeepMind ตามที่สุ่ม)
4. **ชนิด:** pilot: Algebra 7, Intermediate Algebra 4, Prealgebra 4, Precalculus 2, Number Theory 1, Counting & Probability 1, Geometry 1; ตามชั้นของ
   census สูตร 5 แก้สมการ 5 นับ 5 ต้องสร้างแบบจำลอง 5; **ไม่มีข้อใดเป็นการคำนวณตายตัวเดียว (0 จาก 20)** `rt`, `rc`, `fb`: ทุกโจทย์เป็นการคำนวณตายตัวเดียว
   (48 จาก 48, `read_exact`) จึงวัด software ที่ตอบ หรือพฤติกรรมของ model หลังการกระทำ ไม่ใช่ MIP นำการให้เหตุผลของ model
5. **เวลาที่คาด** จาก `scripts/colab/accelerator_cost.py` ด้วยตัวเลข L4 ที่วัดได้เท่านั้น (2.33 CU ต่อชั่วโมง; setup build เดียว 656 วินาที วัด 2026-11-25;
   40.1 tok/s ที่ 1 คำตอบ 72 tok/s รวมที่ 8; ที่ 2 คำตอบ 44.7 tok/s ประมาณเชิงเส้น) token: `rc` ต่ำ 9,429 ต่อคำตอบ **วัดได้** (arm A ของ frozen10 905,169 /
   96; เป็น arm ที่มี MIP จึงใกล้แต่ไม่เท่ากับ control) กลาง 12,499 **วัดได้** (2026-11-25, 8 คำตอบบน 4 แถวที่ยากที่สุดในชุดนี้) สูง 20,000 **สมมติ**; pilot
   และ smoke 3,000 / 5,000 / 10,000 ต่อคำตอบ **สมมติ** (ไม่มีคำตอบ MATH ระดับ 1-4 ของ build นี้ในบันทึก); `fb` สมมติ (การต่อของ B เป็นคำตอบอย่างเดียว:
   300 / 500 / 1,000; การต่อของ C ถึงจบ: 3,000 / 8,000 / 15,000)

   | ขั้น | ต่ำ | กลาง | สูง |
   |---|---|---|---|
   | s0 setup | 10.9 นาที 0.42 CU (วัดได้) | เท่ากัน | เท่ากัน |
   | rt router | ราว 1 นาที 0.04 CU | เท่ากัน | 10 นาที (budget) 0.39 CU |
   | rc control | 34.9 นาที 1.36 CU | 46.3 นาที 1.80 CU | 50 นาที (budget; ไม่ตัด 74) 1.94 CU |
   | sx smoke (4 arm ทีละ arm, 2 พร้อมกัน, +1 นาทีต่อการเริ่ม server) | 13.0 นาที 0.50 CU | 18.9 นาที 0.73 CU | 30 นาที (budget; ไม่ตัด 33.9) 1.17 CU |
   | p1-p4 (4 x 20 คำตอบ, 8 พร้อมกัน, +1 นาทีต่อการเริ่ม server) | 59.6 นาที 2.31 CU | 96.6 นาที 3.75 CU | 144 นาที (budget 35 สี่ครั้ง + 4; ไม่ตัด 189) 5.59 CU |
   | **session ไม่มี `fb`** | **119.4 นาที 4.64 CU** | **173.7 นาที 6.75 CU** | **244.9 นาที 9.51 CU** |
   | ไม่มีขั้น router (ถ้ายังไม่ merge) | 83.5 นาที 3.24 CU | 126.4 นาที 4.91 CU | 184.9 นาที 7.18 CU |
   | `fb` แยก (ขีดทิ้งได้) | 8.9 นาที 0.35 CU | 23.2 นาที 0.90 CU | 30 นาที (budget; ไม่ตัด 43.6) 1.17 CU |

   บวกอีกถึง 2.5 นาทีสำหรับการตัดที่ deadline สิ่งที่อาจทำให้นานขึ้น: คำตอบยาวคำตอบเดียว (budget แต่ละขั้นจำกัดไว้) การรัน kernel ที่ใช้เวลา (arm fence)
   `colab new` ที่รอการ์ด (ไม่มีต้นทุน)
6. **การ์ด:** Colab L4 (sm_89 ป้ายของ build) `accelerator_cost.py --card L4 T4 A100 H100 G4`: L4 ตามด้านบน; การ์ดอื่นพิมพ์ "no measurement" และเป็น
   สถาปัตยกรรมอื่นสำหรับ build sm_89 W4A8 (อีกสภาพแวดล้อม ไม่รวมกัน) จึงไม่นับสำหรับป้ายนี้ หน่วยความจำ: 4B และ KV cache ของ 8 slot ที่ context เต็มพอดีกับ
   L4 (23,034 MiB; 8 พร้อมกันรันด้วย `-c 262144` เมื่อ 2026-11-26) CPU: 12 vCPU รองรับ 8 พร้อมกันพร้อมงาน host ของ MIP เมื่อ 2026-11-26
7. **engine และ build:** llama.cpp `1deefcca395743049c3820ab8f9b15043f3e9446` (`LLAMA_REV` ของ `setup_l4.sh`) กับ `third_party/llama.cpp/mip-channel.patch`
   (sha256 ขึ้นต้น `5d9fe2cc2d7f9abf`), sm_89, W4A8; `qwen35-4b-nvfp4-axion.gguf` ป้ายของทุกขั้น: **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4** (เปิด channel
   แบบบันทึกอย่างเดียวใน pilot; `rt` ไม่ใช้ engine)
8. **ทดสอบอะไรและทำไม:** pilot (G9 และ P2): Sandbox ที่แค่พร้อมใช้ (tool, fence) หรือบรรทัดธรรมเนียมการเขียนบรรทัดเดียวเปลี่ยนคำตอบของระบบบนโจทย์ที่ต้อง
   ให้เหตุผลหรือไม่ อัตราการเปิด ความครอบคลุมของธรรมเนียมและถูกกลายเป็นผิด และ records ช่วงคิดชุดแรกของ 4B บนโจทย์แบบนี้สำหรับการอ่านในหมวด 6 พร้อม service
   ที่ 8 พร้อมกัน `rt` / `rc`: คำตอบถูกของ router และการประหยัดเทียบ model อย่างเดียว `fb`: พฤติกรรมของ model หลังการปิดเมื่อค่าผู้สมัครผ่านการตรวจ และหลัง
   บรรทัดทางผิดแต่ละแบบ development rows และ pilot: ไม่อ้างผลได้จากขั้นใด
9. **ทุก flag ของทุก arm** (อ่านจาก argparse และโค้ดของ `tools/igc/tir4b.py` และสคริปต์ของขั้น):
   - **harness ทุก arm:** `--model /content/mip-work/q4b-hf` (tokenizer และ chat template); `--server http://127.0.0.1:8093` (llama-server บน VM); `--rows FILE`;
     `--samples 1` (คำตอบเดียวต่อแถว); `--seed 1` (seed ของแต่ละแถวและ sample ใช้ร่วมทุก arm); `--live 8` (คำตอบพร้อมกัน; 2 ใน smoke); `--ids` (บันทึก token
     id); `--exact-score` (คำตัดสินของตัวให้คะแนน exact ข้าง `right` ของ rule; ให้คะแนนอย่างเดียว); `--out DIR`; `--channel-port 8095` (port ของ MIP service,
     `MIP_CHANNEL` ของ server) sampling T 0.6, top-p 0.95, top-k 20 (ของ model card); context เต็ม ไม่มี `--max-tokens`
   - **server:** `-ngl 999 -c 262144 -np 9 -kvu -fa on --no-cache-idle-slots -ctk q8_0 -ctv q8_0 -cram 0 --prio 2` (slot สำหรับแต่ละคำตอบจาก 8 และสำรอง
     หนึ่ง); `MIP_CHANNEL=127.0.0.1:8095`; `MIP_CHANNEL_SIGNALS=tokprob,cand` และ `MIP_CHANNEL_TOKPROB_K=4` (บันทึกอย่างเดียว: ความน่าจะเป็น top-4 ของแต่ละ token
     และตัวเลือกของ chain; ไม่เปลี่ยน token เมื่อ 2026-11-26)
   - **channel แบบบันทึกอย่างเดียว ทุก arm ของ pilot:** `--channel` (shim สตรีมทุก token ไปที่ MIP service ใน tir4b; ไม่มี flag ใส่ค่าจึงไม่ steer อะไร);
     `--stream-detect` (ตัวตรวจ loop อ่านทุก token ใน service; นับ ไม่กระทำที่นี่); `--unified-detect` (UnifiedDetector อ่านอย่างเดียวที่ทุก `=`);
     `--loop-onset` (ตัวตรวจของการศึกษา loop นับอย่างเดียว); `--sandbox-gate` (ประตู Sandbox อ่านทุกบรรทัดและบันทึกว่าตัวตรวจ ตัวรัน หรือตัวนับจะเปิดที่ไหน และ
     ที่ไหนบล็อกคุ้ม; นับอย่างเดียว)
   - **p1 control:** ไม่มีอะไรอื่น **p2 tool:** `--sandbox-available tool` (เสนอ python ในรูปแบบ tool ของ Qwen3.5 เองพร้อมคำอธิบายประโยคเดียว ไม่มีอะไรบอกว่า
     ควรใช้เมื่อไร) **p3 fence:** `--execute` (บล็อก ```python ที่ model ปิดรันบน kernel ทิ้งได้ของ VM ผลกลับมาเป็นบล็อก output) และ `--sandbox-available
     fence` (บรรทัด system หนึ่งบรรทัดบอกว่าบล็อก ```python รันได้); โค้ดที่ model เขียนรันบน VM เท่านั้น (`STRATA_SANDBOX_THROWAWAY=1`) **p4 convention:**
     `--system "<ข้อความตายตัว>"` (turn system ก่อนโจทย์ที่มีแต่ธรรมเนียมการเขียน; flag เฉพาะมาแทนเมื่อเพิ่มแล้ว)
   - **rt:** flag ของ router (ยังไม่ merge ชื่อระบุเมื่อมี): โจทย์ที่เป็นการคำนวณตายตัวเดียว อ่านได้แม่นตรงด้วยตัวอ่านสองตัวที่ตรงกัน มีการอ่านเดียวและอ่านรูปที่ถาม
     ได้ ถูกตอบทันทีโดยไม่คิด ปฏิเสธเมื่อใดส่งให้ model **rc:** flag ของ harness อย่างเดียว (ไม่มี channel): model อย่างเดียว
   - **fb:** smoke stack (`smoke_l4.STACK` คำอธิบายรายตัวอยู่ในร่างแรกของแผนนี้ โค้ดไม่เปลี่ยน) บวก `--closing-line`; B เพิ่ม `--verified-candidate-close`
     (ค่าผู้สมัครที่ model ระบุในช่วงคิดที่ตัวตรวจแบบแม่นตรงตัดสินว่าจริงและเป็นคำตอบทั้งหมด ปิดช่วงคิด model ตอบเอง); C เพิ่ม `--wrong-path silent|fact|reason`
     (ค่าผู้สมัครหรือบรรทัดสมการปิดที่พิสูจน์ว่าเท็จถูกถอยกลับ: token แรกลดลงหนึ่งขั้น; บรรทัดข้อเท็จจริงพร้อมค่าทั้งสองข้าง; ข้อเท็จจริงและประโยคตายตัวว่าทางนี้ผิด)

## 8. session เดียวหรือสอง ตามตัวเลข

**session เดียว** เมื่อตัดการรันขั้น 2 ใหม่บน `div_big` และลด fork test เหลือขั้นพฤติกรรม ทุกอย่างที่พร้อมใส่ใน session L4 เดียวได้: 119-245 นาที 4.6-9.5 CU
ที่สามสมมติฐานไม่รวม `fb` (84-185 นาที 3.2-7.2 CU ถ้า router ยังไม่ merge) บวก 0.35-1.17 CU สำหรับ `fb` session เดียวเมื่อ 2026-11-26 รัน 89 นาที; budget
จำกัดทุกขั้นแล้ว คำตอบยาวคำตอบเดียวจึงกิน session ไม่ได้ สอง session จะจ่าย setup สองครั้ง (656 วินาที 0.42 CU) โดยไม่มีขั้นใดที่รออีกขั้น ยอด: 154.61 CU ใน
บันทึก; session ไม่เกิน 11.0 CU ตามขีดจำกัด

เว้นไว้สำหรับ session ถัดไป และเหตุผล: การวัด B (`--verified-candidate-close` สาม arm ไม่ทำ / ปิดอย่างเดียว / ปิดและเขียน) และ C บน prefix ของ MATH ซึ่งต้องมี
ช่วงคิดของ pilot ก่อน; ขั้นหลักของ Sandbox (เฉพาะถ้ากฎหยุดของ pilot บอกให้ไป); `--sandbox-open bias|force` (ต้องมีความน่าจะเป็นของ fence ที่ต้นบรรทัด จาก
pilot นี้เมื่อมี id ของ watch); arm profile แบบบังคับ (เป็นคำใบ้ อยู่นอก General Style); การรัน A/A ของ T12; API reader รันหลัง session บน PC เท่านั้น

## 9. ตรวจบน PC สำหรับแผนนี้

- arm channel แบบบันทึกอย่างเดียว บน 3 คำตอบที่เก็บไว้ของ preflight: ไม่มี `--sandbox-available`: 3 คำตอบ 32,921 token **event 0, token ที่ใส่ 0, plan 0, steer 0** (ask 596, dist 596, `signal tokprob` 32,921, `signal cand` 596): channel แบบบันทึกอย่างเดียวไม่ steer อะไร มี `--sandbox-available tool` run ถูกปฏิเสธบน PC (`a block runs only on a throwaway VM, or in the isolation box`) ตามที่ควร; dry run ในบันทึกของ G9 ที่ใช้ kernel ที่ปฏิเสธการเริ่มครอบคลุม arm tool ที่ไม่มี channel ผมรันทั้งสอง
- `accelerator_cost.py` สำหรับทุกตัวเลขในหมวด 7 ข้อ 5
- ไม่ได้ตรวจ: ขั้นใดบน VM; โหมด channel ของสคริปต์ขั้นและ router (ยังไม่สร้าง); คลัง
