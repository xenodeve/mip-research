# Where MIP guides reasoning: the lines redrawn, 2026-11-26

Master plan rows G9, G10, M8 (and G1, G7, G8). Evidence: [the MATH question ceiling](../../results/coverage/2026-11-26-math-question-ceiling.md)
(`results/coverage/2026-11-26-math-question-ceiling.json`). Code: `tools/igc/tir4b.py` `--sandbox-available`,
`tools/test_sandbox_available.py`, `scripts/pc/sandbox_rows.py`, `scripts/colab/run_sandbox_available.sh`; rows (ids only)
`results/sandbox-available/rows.json`.

**ภาษาไทย:** ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([ภาษาไทย](#เส้นแบ่งที่-mip-ชี้นำการให้เหตุผล-วาดใหม่-2026-11-26)).

**Status.** The four lines below are **agreed directions** of the developer (2026-11-26), inside the core idea (software computes, the
model reasons). They are not rules yet: `AGENTS.md` and `CLAUDE.md` change only after the measurement in section 3, with the text
in section 2. Section 5 holds three further acts the developer asked about and **ruled allowed on 2026-11-26**; those three rulings
are to go into `AGENTS.md` and `CLAUDE.md` with the text of section 2b (applied on 2026-11-26 by the master agent on the developer's word; earlier the edit of the rules files was refused
to this agent, whose brief forbade editing them; the developer applies it or asks an agent to). Each is still a mechanism under the
usual gates: simulation, fork test, per class; master plan G11-G13, being built by another agent.

## 1. The four lines

### Line 1: for questions that need reasoning, the model chooses the computation and software carries it out

The main path on such questions is the Sandbox as a computation the model asks for. Steering a value at an `=` stays, as the path
for arithmetic inside a line.

Evidence (100 MATH-500 questions, levels 1-4, stratified, seed 20261126; questions, not answers): the question reader sees one fixed
computation in **1 of 100**. A short program computes the gold with no modelling step in **71 of 100** (formula 28, solve 21,
enumerate 22), but nearly every one needs a choice no reader makes (which equation, which set, which named definition). Software
holds that value only when something turns the question into the program; the model choosing the computation does that.

### Line 2: two things that were both called a hint are separated

- **A hint of content** stays forbidden everywhere: naming a method, saying which value is wrong, saying what to think next.
- **Making the tool available** is proposed as allowed in the General Style: the model knows a Sandbox exists and opens a block when
  it chooses, by the LoRA fine-tune already allowed or by a system message that only says the tool exists and how it is called, and
  never says which question needs it or when to use it.
- **A block forced open with a sentence stays a hint** (the 2026-11-25 ruling, unchanged).

Evidence: on the 4B a block opens itself almost never (4B bf16 · vLLM · A100: 2 in 82 rows with no tool offered; `--native-tool`
alone 0 calls in 9 answers; with a system turn that asked for the tool 2 of 9; `docs/sandbox.md`, `docs/failures.md` S1). Whether
availability alone moves this is the measurement of section 3.

### Line 3: a candidate check against the question's own conditions becomes an allowed act

When a value the model wrote is proved false by exact substitution into the question's stated conditions, MIP may step back to
before it and lower that value's tokens. It never states the right value and inserts no text. Reach on the census: **26 of 100**
questions have an exact candidate check without solving (V `yes`; 7 more after a modelling step, which is the model's); each `yes`
was tested (the gold passes, two plausible wrong candidates fail, 33 of 33). Caveat from the census: for a "find all" question,
substitution refuses a wrong value but does not catch a missing one; a convention with two readings (arccot's range) makes the
check refuse to act (`AGENTS.md`: true under every reading).

### Line 4: the part MIP does not aim at is written down

Questions that need a modelling step (a word situation, a figure, an insight) are the model's. Census: **29 of 100** (16 word
situations, 7 figures, 6 method steps; 4 of 12 at L1, 13 of 35 at L4); **4 of 100** have no exact check at all. Every report states
how many of its wrong answers fall there (T13's classes "no false line found" and method / reading).

### What is still forbidden

A hint of content of any kind; a sentence that opens a block; text inserted into the final answer; software writing or rewriting
the final answer (`--exact-answer` withdrawn); a put that is false under some reading of the `=`; any read or write of the hidden
state.

### What stays unchanged

Steer only in the thinking. Nothing writes the final answer. Three classes of answer, never pooled: an answer whose value came from
a run of the model's own program is **guided by software** (`tools/igc/answer_class.py` counts it from tir4b's `output` events).
No tuning to the set: the census ids are development rows. Loops are handled by kind. The CUDAMathBackend is the main computer.

### Open risks

- The census counts **questions, not answers**: it says where software could act, not how often the model goes wrong there or
  whether an act changes an answer.
- **Level 5 was not sampled** (which of its ids are unused cannot be told on this machine).
- **Whether a 4B opens a block itself, and writes a right program, is unmeasured** with availability alone; the record says it
  rarely opens one. The census programs were written by a person with the gold in view, not by a 4B.
- The output of a block comes back as text (an output block in the thinking, or a `<tool_response>` turn); G7's route through the
  channel as steered tokens is not built.

## 2. The rule text proposed for `AGENTS.md` and `CLAUDE.md` (proposed, adopted only after the measurement)

For `AGENTS.md`, "The aim", after "Steer in the thinking, never in the final answer; no hints":

> - **The model chooses the computation, software carries it out** (developer, 2026-11-26, after the Sandbox availability
>   measurement). On a question that needs reasoning, the main path is the Sandbox as a computation the model asks for; steering a
>   value at an `=` stays, as the path for arithmetic inside a line. Two things are kept apart: a **hint of content** (naming a
>   method, saying which value is wrong, saying what to think next) is forbidden everywhere; **making the tool available** (the
>   LoRA fine-tune, or a system message that only says the tool exists and how it is called, never which question needs it or when
>   to use it) is allowed in the General Style. A block forced open with a sentence stays a hint. An answer whose value came from a
>   run of the model's own program is guided by software.
> - **A candidate that substitution proves false may be stepped back** (developer, 2026-11-26). Where a value the model wrote is
>   proved false by exact substitution into the question's own conditions, MIP may go back to before it and lower that value's
>   tokens, in the thinking only; it never states the right value and inserts no text. Every act is counted and checked again.
> - **The part MIP does not aim at:** questions that need a modelling step (a word situation, a figure, an insight) are the model's;
>   every report says how many of its wrong answers fall there.

For `CLAUDE.md`, rule 3, after "A false step in the thinking is stepped back and steered (2026-11-25)":

> **The model chooses the computation, software carries it out** (2026-11-26): a hint of content stays forbidden; making the
> tool available (fine-tune, or a system line that only says it exists) is allowed; a block forced open with a sentence stays a
> hint. A candidate proved false by exact substitution may be stepped back, its tokens lowered, no text. Questions that need a
> modelling step are the model's; every report counts its wrong answers there.

## 2b. The rule text for the three rulings of 2026-11-26 (ruled; to be applied to `AGENTS.md` and `CLAUDE.md` in one commit)

For `AGENTS.md`, "The aim", after "A repeating decimal's notation is a value software computes":

> - **Detection may open the Sandbox** (developer, 2026-11-26). Where the Sandbox gate reads from the token stream that a block the
>   model writes would pay, MIP may open it, by a bias on the fence-opening tokens or by forcing the fence alone, with no sentence:
>   software chooses the moment, the model writes the program. An answer whose value came from the run is guided by software. The
>   2026-11-25 ruling on a block forced open with a sentence stands (a hint, a profile option only).
> - **A verified candidate may close the thinking** (developer, 2026-11-26). When software's exact check says the value the model
>   reached satisfies the question's conditions, MIP may close the thinking so the model answers with its own value: class the
>   model's own, the close counted as a touch.
> - **A path proved false may be named false, with its reason** (developer, 2026-11-26: "not only telling the model: intervene on
>   the next tokens once this path is caught wrong ... better still, insert the reason why it is wrong"). When a candidate or a line
>   is proved false by an exact check, MIP may step back and insert, in the thinking only, a line that says the path is wrong, with
>   the reason. The reason is always a fact software computed and can check again: the question's condition that fails, with both
>   sides' values, or the first false line with its two values. The line never names a method and never states the right value.
>   Only where the check is exact (never on "unknown", never where the notation has two readings); every such line is counted and
>   its facts checked again independently. **This amends "No inserted notes or invitations" for this one case.** Its answers are
>   reported as their own arm until the developer says whether they belong to the General Style arm.
>   Each of the three is still a mechanism under the usual gates (simulation, fork test, per class); master plan G11-G13.

And in the bullet "Steer in the thinking, never in the final answer; no hints", after "No inserted notes or invitations.": "(One
exception, 2026-11-26: the line that names a path proved false, with its computed reason; below.)"

For `CLAUDE.md`, rule 3, after "A repeating decimal's notation is a value software computes (2026-11-25), ...":

> **Three acts ruled allowed** (2026-11-26): detection may open the Sandbox (a bias on the fence or the fence alone, no sentence;
> the model writes the program); a candidate software's exact check verifies may close the thinking (the model's own value); a
> candidate or line proved false by an exact check may be stepped back and named false in the thinking with its reason, a fact
> software computed and checks again (the failing condition or the first false line, with its values), never a method, never the
> right value; this amends "no inserted notes" for that one case, reported as its own arm until the developer says.

## 3. The Sandbox availability measurement (G9), prepared on the PC, not run

**The question.** On MATH questions, with the Sandbox merely available: how often does the 4B open a block itself; how often does
its program print the right value; does the answer change against a paired control.

### 3.1 Which flags give "available, never forced, no hint sentence"

Read in `tools/igc/tir4b.py` (2026-11-26):

| Flag | What it does | Availability only? |
|---|---|---|
| `--execute` | runs every block the model closes (`` ```python `` in the thinking) and puts an output block after it | runs, but the model is never told a block runs: not "available" |
| `--native-tool` | offers `python` in Qwen3.5's own tool format (system turn from the chat template) | the description says "Use it to compute, check or search instead of working numbers out by hand": advice on when to use it |
| `--system TEXT` | any system turn | not fixed or reviewed; any text |
| `--force-after N` | `Need a short Python program here.` and a fence after N thinking tokens | a forced block with a sentence: a hint |
| `--hint-calc`, `--loop-hint`, `--verify-gate` | open a block with a sentence (CoRT's hint, a loop hint, a check before the close) | hints |
| `--loop-block` | steers the fence alone at a loop (channel) | an act of software choosing the moment: see option (a) in section 5 |
| `--close-fit`, `--close-repeat` | close the thinking after a run that printed, or a repeated program | an act after the run |
| `--box` | the AppContainer on this PC | where a block runs, not what the model is told |

**None gave it,** so one flag was added, off by default: **`--sandbox-available fence|tool`** (commit in the master plan's G9 row).

- `tool`: `python` in Qwen3.5's own tool format with the description `Runs Python 3 code in a sandbox and returns what it prints.`
  and the parameter `The program to run.` The chat template adds its own call-format instructions (rendered from the checkpoint's
  `tokenizer_config.json` on this PC: "If you choose to call a function ONLY reply in the following format ...", "If there is no
  function call available, answer the question like normal ..."); they name no method and no question kind. The reply comes back as
  a `<tool_response>` turn and a new thinking, the template's own shape.
- `fence`: the system turn is `A Python 3 sandbox is available. A block written as ```python ... ``` is run when the block is closed,
  and what it prints is shown after it.` Needs `--execute`; the output comes back as an output block in the thinking.
- **Neither text names a method, a question kind, or when to use the tool.** The test checks both against a word list fixed from the
  rule's statement before the texts were written (compute, check, verify, search, solve, enumerate, equation, question, problem,
  answer, hand, instead, should, need, use, try, ...).
- Refused with it: `--force-after`, `--hint-calc`, `--loop-hint`, `--loop-block`, `--verify-gate`, `--close-fit`, `--close-repeat`,
  `--system`.
- Two texts of the existing runner remain and are not hints of content but are for the developer to see: a run that prints nothing
  answers `[it ran and printed nothing: call your function and print the result]`, and a zero-argument function defined and never
  called is called (`auto_call`, recorded on the event).

### 3.2 The rows, fixed before any model output (`scripts/pc/sandbox_rows.py`, seed 20261127)

From the census's 100 ids (development rows), by census class:

| Stage | formula | solve | enumerate | needs-modelling | questions |
|---|---|---|---|---|---|
| pilot | 5 | 5 | 5 | 5 | 20 (L1 5, L2 5, L3 6, L4 4) |
| main | 23 | 16 | 17 | 12 | 68 (L1 6, L2 18, L3 19, L4 25) |
| spare (not run) | | | | 12 | 12 |

Row files (question and gold) are outside the repository: `C:\Users\top00\mip-work\math500\sandbox-rows\pilot.jsonl`, `main.jsonl`.
The needs-modelling slice is the part not expected to move (line 4).

### 3.3 Power (T12), and why a pilot decides

A one-sided exact sign test at p < 0.05 needs, among D discordant pairs, at least: 5 of 5, 7 of 8, 9 of 10, 10 of 12, 12 of 15,
15 of 20, 20 of 30. The availability arm can change an answer only where a block opens, so the expected pairs for and against are
about N (1 - a) o f and N a o b, with a control's accuracy, o the opening rate, f the share of opened misses that turn right, b the
share of opened right answers that turn wrong. **a and o are unknown for this build on MATH levels 1-4** (the only MATH answers on
record for 4B NVFP4 W4A8 are level 5 misses, median 26,200-30,077 tokens). Illustration for the main stage (N = 136 pairs, f = 0.5,
b = 0.05): a 0.8, o 0.4 gives 5.4 for and 2.2 against, which cannot reach p < 0.05; a 0.9, o 0.2 gives 1.4 and 1.2. The prior on o
is low (0 calls in 9 with the tool offered alone; 95 % upper bound 28 %). So:

- **The pilot answers the first two questions** (opening rate per mode, and the share of programs that print the right value), and
  measures control's accuracy on these rows.
- **Stop rule, fixed now:** if a mode opens a block on at most 2 of its 20 answers, that mode does not go to the main stage; if both
  modes do, the main stage is not run, and the result ("availability alone: k of 20 opened") is reported for line 2, with the LoRA
  fine-tune as the remaining route.
- **Go rule, fixed now:** the main stage runs (control and the better mode, 68 questions x 2 seeds) only when the pilot's measured
  a and o, with f taken as the pilot's share of opened blocks whose program printed the gold, give an expected count for at least 9
  with the expected count against small enough that 9 of 10 is reachable; otherwise the main stage runs only on the questions control
  misses in a first pass (`AGENTS.md`: the smallest run that answers the question), with a fresh baseline on the same rows.

### 3.4 Arms, and the class of their answers

| Arm | Flags (beside the common ones) | General Style? | Classes its answers can fall in |
|---|---|---|---|
| control | none (no MIP) | the baseline | the model's own only |
| tool | `--sandbox-available tool` | yes, if line 2 is adopted | the model's own; guided by software (the final value equals a value a run of its program printed) |
| fence | `--execute --sandbox-available fence` | yes, if line 2 is adopted | as tool |
| forced (profile) | `--execute --force-after 512` | **no: a profile option** (a block forced open with a sentence is a hint) | as tool; reported apart, labelled profile |

No arm writes the final answer, so no answer is "written by software". Common flags: `--ids --exact-score --samples S --seed 1
--live L --server URL`.

### 3.5 Where the blocks run

On the Colab VM only (`STRATA_SANDBOX_THROWAWAY=1`, Linux: `exec_bridge.throwaway()`), never bare on this PC. The stage is
`scripts/colab/run_sandbox_available.sh` (same conventions as `run_stage3_fork.sh`: one llama-server with `-kvu -fa on
--no-cache-idle-slots -ctk q8_0 -ctv q8_0 -cram 0 --prio 2`, a slot for every answer in flight; the arms run at once on it; the
server's and rows' sha256 and the commit in `setup-<mode>.txt`). A stage of `scripts/colab/session_driver.py`'s plan:

```json
{"name": "sandbox-smoke", "cmd": "cd /content/mip-research && MODE=pilot ROWS=/content/sandbox-rows/smoke.jsonl ARMS='control tool fence' OUT=/content/sandbox_smoke bash scripts/colab/run_sandbox_available.sh", "out": "/content/sandbox_smoke"},
{"name": "sandbox-pilot", "cmd": "cd /content/mip-research && MODE=pilot ARMS='control tool fence' OUT=/content/sandbox_out bash scripts/colab/run_sandbox_available.sh", "out": "/content/sandbox_out"}
```

with `uploads` `[["C:/Users/top00/mip-work/math500/sandbox-rows", "/content/sandbox-rows"]]` (the smoke file is the first 2 rows of
`pilot.jsonl`, made on the PC before the session). The main stage on the PC layer instead would need `--box` (AppContainer), which
needs the developer's approval for this use (D1 covered the five-layer test).

### 3.6 What was run on this PC (2026-11-26), and what was not

Run by this agent:

- Unit tests: `python -m unittest tools.test_igc_tir4b tools.test_loop_block tools.test_answer_class tools.test_sandbox_available
  tools.test_sandbox_gate tools.test_verified_close tools.test_closing_line tools.test_preflight`: 228 tests OK (2 skipped), on the
  tip after the rebase.
- The preflight's fake-server path (`scripts/pc/preflight.py` `step_end_to_end`, the stand-in tokenizer, 3 stored DeepMind answers
  of `results/token-channel/miss1/a`), through a tir4b wrapper whose kernel refuses to start (no code executed; the stored answers
  hold no fence and no `<tool_call>`): `--execute --sandbox-available fence` alone pass; `--sandbox-available tool` alone pass; the
  `smoke_l4` stack plus each, with the preflight's required events (loop close, answer close, steered value, stream action) pass.
  `arm.json` holds the availability line (fence) or the plain tool (tool) in each.
- The chat template's system turn with the plain tool, rendered with jinja2 from the checkpoint's `tokenizer_config.json` (the
  stand-in tokenizer ignores tools, so the dry run did not show it).
- `bash -n` of the stage script; the row builder; the cost helper.

Not run: any model; any block of model code; the stage on a VM; the integration gate with the new flag (the flag needs a kernel,
so it is left out of `smoke_l4.GATE_FLAGS` as `--loop-block` is); preflight steps a2 and b1 (no llama.cpp checkout, no shim harness
on this machine: skipped, not passed; the stage does not change the patch or the shim).

## 4. The nine-item report, draft (the session is not opened; the developer sees this first)

1. **How many:** smoke 2 rows x 1 seed x 3 arms = 6 answers; pilot 20 questions x 1 seed x 3 arms (control, tool, fence) = 60
   answers. Optional, apart: the forced profile arm on the same 20 = 20 answers; options of section 5, below.
2. **Sets:** MATH-500 test (`HuggingFaceH4/MATH-500`), the ceiling census's ids (development rows since 2026-11-26);
   `C:\Users\top00\mip-work\math500\sandbox-rows\pilot.jsonl`; ids in `results/sandbox-available/rows.json`.
3. **Difficulty:** levels 1-4 (pilot L1 5, L2 5, L3 6, L4 4).
4. **Kind:** Algebra 7, Intermediate Algebra 4, Prealgebra 4, Precalculus 2, Number Theory 1, Counting & Probability 1, Geometry 1;
   by census class formula 5, solve 5, enumerate 5, needs-modelling 5. None is one fixed computation.
5. **Expected time:** tokens per answer on these rows are **not measured** for this build; assumed 5,000 (an assumption, not data;
   the only MATH answers on record are level 5 misses at a median of 26,200-30,077, so the tail can be long; the Sandbox alone cost
   1.50x plain tokens on Flash-Next, `tir4b.py`'s docstring). 300,000 tokens at 3 arms x 2 in flight = 6 answers in flight: 62.9
   tok/s (interpolated between the measured 1 and 8) = **80 min**; at 3,000 tokens 48 min, at 10,000 159 min. Longer if one answer
   runs long (stage 2 of the second L4 session had one at 70,300 tokens after 53 min) or a kernel run takes its time.
6. **Cards:** Colab L4 (sm_89, the build's label). The calculation (`scripts/colab/accelerator_cost.py`): L4 3.09 CU marginal in a
   shared session (+0.42 CU with its own one-build setup of 656 s, 3.51 CU; +0.87 CU with the two-build setup of 1,351 s); T4 and
   A100 have no measurement and are other architectures for the sm_89 W4A8 build (another environment, never pooled), so they do not
   count for this label. Optional forced arm: +0.90 CU (100,000 tokens at 8 in flight).
7. **Engine and build:** llama.cpp at `setup_l4.sh`'s pinned `LLAMA_REV` with the MIP patch, sm_89 (W4A8), MIP channel off (no
   `--channel`, so the patched build serves stock tokens: Gate 1, passed 6 of 6 on 2026-11-26 for the patch at `311e988`);
   `qwen35-4b-nvfp4-axion.gguf`; label **4B NVFP4 W4A8 · llama.cpp · Colab L4**.
8. **What is tested and why:** line 2 (availability only). The pilot answers: opening rate per mode (k of 20), the share of programs
   that print the gold, control's accuracy on these rows; it decides by the rules of 3.3 whether the paired main stage runs. A paired
   comparison on 20 x 1 cannot reach p < 0.05 unless 5 of 5 discordant pairs favour one arm; it is not a gain claim.
9. **Flags:** every arm: `--server URL` (llama-server on the VM), `--samples 1 --seed 1` (one sampled answer per row, the seed per
   row and sample shared by every arm), `--live 2` (answers in flight per arm), `--ids` (token ids recorded), `--exact-score` (the
   exact scorer's verdict beside the rule's; scoring only); T 0.6, top-p 0.95, top-k 20 (the model card's), full context. control:
   nothing else. tool: `--sandbox-available tool` (python offered in the template's tool format with a one-sentence description;
   nothing says when to use it). fence: `--execute` (a block the model closes runs, its output comes back as an output block) and
   `--sandbox-available fence` (the one system line of 3.1). forced, profile: `--execute`, `--force-after 512` (after 512 thinking
   tokens `Need a short Python program here.` and a fence, once).

**What else shares the session** (the rule "one Colab session carries every test that is ready"): item 2's stage 2 again (the full
stack at 8 in flight, cut by the limit on 2026-11-26), Gate 1 only if the patch changed since `311e988`, and the fork tests of
item 3 if their bank is built. Order: build once; Gate 1 if needed; the sandbox smoke (5 minutes: the kernel alive, a block runs,
nothing refused); stage 2; the sandbox pilot; the forced arm last if the session's limits leave room.

**A PC task before the next session** (listed, not built): progressive writing and partial packs. tir4b writes `report.json` and
`signals.jsonl` only at its end, and `vm_stages.py` packs a stage only when it ends, so a stage cut by the limit loses them (the
second L4 session's stage 2, `results/token-channel/session2-l4-2026-11-25.txt`). Both should write as they go, and the driver
should pull a partial pack before the deadline.

## 5. Three further acts: ruled allowed by the developer (2026-11-26)

The developer's answer to each was "yes" (2026-11-26). The text below keeps the analysis written before the ruling, with the ruling
on top of each. One question stays open: whether the answers of (c) are reported inside the General Style arm or as their own arm;
until the developer says, **they are reported as their own arm**.

### (a) Detection opens the Sandbox

**Ruled (2026-11-26): allowed.** Detection may open the Sandbox, by a bias on the fence-opening tokens or by forcing the fence alone
with no sentence; software chooses the moment, the model writes the program; an answer whose value came from the run is guided by
software. The 2026-11-25 ruling on a block forced open with a sentence stands. Master plan G11.

Where the Sandbox gate (G8) reads from the token stream that a block the model writes would pay, MIP opens the block itself:
either a soft bias on the fence-opening tokens at a line start (the model still decides), or the fence forced alone, with no
sentence. Software chooses the moment; the model writes the program.

- **Class:** an answer whose value came from the run is guided by software, as any run. The 2026-11-25 ruling covered a block
  forced open **with a sentence**; a fence with no words, or a bias the model may refuse, was a new case, now ruled allowed.
- **What the repo records about forcing blocks:** forcing every N tokens looped, and the Sandbox alone cost 1.50x plain without a
  close (`tir4b.py` docstring, the Flash-Next engine, #279); on the 4B bf16 the forced block went 56 vs 58 of 82 with 40 of 82
  forced blocks too long (G4). `--loop-block` already steers the fence alone at a loop (token channel phase 4; arm C had a smoke
  run and no result, G2).
- **G8's precision on MATH text is unmeasured:** its replay is on 144 stored DeepMind-heavy answers (`block would pay` 85 on 37
  answers); it has never read a MATH answer of levels 1-4.
- **Needs built:** the gate's `block would pay` output wired to a plan (bias on the fence tokens at a line start, or the fence
  alone), under the channel; a refusal when the model is inside a block or the answer.
- **Test:** first the gate's replay on the pilot's control answers (where it would open, read by hand); then a fork test at those
  points: continuation with the fence (or the bias) against without, same seeds. Extra cost if run in the session: about 20
  continuations x 2 x 3,000 tokens (assumed) = 120,000 tokens, **+1.08 CU** at 8 in flight; not runnable until the wiring exists.

### (b) A verified candidate closes the thinking

**Ruled (2026-11-26): allowed.** When software's exact check says the model's own value satisfies the question's conditions, MIP may
close the thinking so the model answers with its own value; class the model's own, the touch counted. Master plan G12.

When software's exact check says the value the model reached satisfies the question's conditions, MIP closes the thinking so the
model answers with its own value.

- **How it differs from what exists:** `--candidate-close` closes at a reflection starter when `CandidateAnswerTracker` sees the
  same answer from independent methods (agreement of the model with itself, no exact check of the question). `--verified-close`
  acts only when the answer close cuts a loop on a question that is one fixed computation, and puts in the box the model's own
  value equal to the computation (software chooses the box's value: class "written by software"). The option here closes the
  **thinking** (the model writes the answer), on any question with an exact candidate check (V `yes`), at the point the check
  passes, not only at a loop: class **the model's own** for the value (software checked it, chose nothing), with the close counted
  as a touch.
- **Reach on record:** in 11 of the 13 `dm_div_big` wrong answers of token-channel (5 questions) the thinking held the exact value
  before the loop and the model doubted the form (`results/wrong-answers/2026-11-25.md`); 17 of 29 wrong answers there follow a close
  (9 questions). On MATH: V `yes` 26 of 100 census questions (a ceiling of where the check exists). The `div_big` cases are about the
  form, which a close alone may not fix (item 3 of "Next up" tests the closing line with a computed fact).
- **Needs built:** the candidate check as a reader of the question's conditions (G1, G10), a reader of "the value the model
  reached" in the thinking, and the close at the line end where both hold.
- **Test:** a fork test from stored prefixes where the thinking held a checked right value before a loop (T11's bank): close against
  no close, same seeds; per class. About 10 prefixes x 2 arms x 2 seeds x 3,000 tokens = 120,000 tokens, **+1.08 CU**.

### (c) A verdict line when a candidate is exactly false

**Ruled (2026-11-26): allowed, and further.** The developer: not only telling the model; intervene on the next tokens once this path
is caught wrong, inserting a line to the effect of "this way is wrong, try another", better still with the reason why it is wrong.
So when a candidate or a line is proved false by an exact check, MIP may step back and insert, in the thinking only, a line that says
the path is wrong, with the reason. The reason is always a fact software computed and can check again (the question's condition
that fails, with both sides' values, or the first false line with its two values); the line never names a method and never states
the right value; only where the check is exact (never on "unknown", never where the notation has two readings); every such line is
counted and its facts checked again independently. This amends "no inserted notes or invitations" for this one case. Reported as its
own arm until the developer says. Master plan G13. The three variants below stay the fork test's arms (silent, fact only, the
reason line); variant 3 is now the ruled line with its reason, no longer a profile option.

Three variants to compare in one fork test, at a line where substitution proves the model's candidate false:

1. **Silent step back** (line 3 as agreed): go back to before the value, lower its tokens, no text.
2. **A put line of the computed fact only:** the substitution's value, true under every reading, no advice (for example the left
   side's value at the candidate, `f(3) = 7`, where the condition asks 0). Guided by software if the final value follows from it.
3. **A line that says this path is wrong, with the reason** (as ruled): the failing condition or false line with its computed values;
   no method named, no right value stated. Before the ruling it was proposed as profile only; it is now the ruled act, reported as its
   own arm until the developer says.

- **What the repo measured about inserted text on the 4B:** a source note ` (exact)` after a put drew re-checks (`AGENTS.md`, "The
  plain value for every model"); a line vouching for a value raised the re-check word by 22-35 points against a bare new line, and
  a correction that said "Use {right} and go on" was met by redoing the work by hand (dm-check 116 of 160 against base's 121,
  `tir4b.py` comments on `--trust-line` and `--check-hand`); on round 9's loops a settle line alone ended 6 of 38 and the close
  alone 26 of 38 (`docs/plans/2026-11-10-settle-adoption-plan.md`).
- **Needs built:** the candidate check (G10) as a stream reader; the step back exists for D2 (`tools/igc/stream_readers.py`) once D8's
  forms are fixed; the put line of variant 2 through the channel.
- **Test:** a fork test with four arms at each act (nothing, 1, 2, 3), same seeds; the prefixes come from the pilot's answers that
  hold a candidate the check refuses (none on record yet on MATH). About 10 prefixes x 4 x 2 seeds x 3,000 tokens = 240,000 tokens,
  **+2.16 CU**; variant 3 reported as its own arm until the developer says.

The extra costs of (a)-(c) are shown apart and are not part of the pilot's 3.09 CU; none is runnable before its build (another agent
is building them, 2026-11-26).

---

# เส้นแบ่งที่ MIP ชี้นำการให้เหตุผล วาดใหม่ 2026-11-26

แถว G9, G10, M8 ของแผนแม่บท (และ G1, G7, G8) หลักฐาน: [เพดานของโจทย์ MATH](../../results/coverage/2026-11-26-math-question-ceiling.md)
(`results/coverage/2026-11-26-math-question-ceiling.json`) code: `tools/igc/tir4b.py` `--sandbox-available`,
`tools/test_sandbox_available.py`, `scripts/pc/sandbox_rows.py`, `scripts/colab/run_sandbox_available.sh` แถว (id เท่านั้น)
`results/sandbox-available/rows.json`

**สถานะ** เส้นสี่ข้อด้านล่างเป็น **ทิศทางที่ผู้พัฒนาตกลงแล้ว** (2026-11-26) อยู่ภายในแนวคิดหลัก (software คำนวณ model ให้เหตุผล)
ยังไม่ใช่กฎ: `AGENTS.md` และ `CLAUDE.md` เปลี่ยนก็ต่อเมื่อวัดตามหัวข้อ 3 แล้วเท่านั้น โดยใช้ข้อความในหัวข้อ 2 หัวข้อ 5 มีการกระทำอีกสามอย่างที่ผู้พัฒนาถามไว้
ซึ่ง **ผู้พัฒนาตัดสินว่าอนุญาตเมื่อ 2026-11-26** คำตัดสินทั้งสามจะเข้า `AGENTS.md` และ `CLAUDE.md` ด้วยข้อความในหัวข้อ 2b (**ยังไม่ได้ใส่**:
การแก้ไฟล์กฎถูกปฏิเสธสำหรับ agent นี้ ซึ่งคำสั่งงานห้ามแก้ไฟล์เหล่านั้น ผู้พัฒนาใส่เองหรือสั่ง agent) แต่ละข้อยังเป็นกลไกที่ต้องผ่าน gate ตามปกติ:
simulation, fork test, ตามชั้น; แผนแม่บท G11-G13 agent อื่นกำลังสร้าง

## 1. เส้นสี่ข้อ

### ข้อ 1: โจทย์ที่ต้องให้เหตุผล model เลือกการคำนวณ software ลงมือคำนวณ

ทางหลักของโจทย์แบบนี้คือ Sandbox ในฐานะการคำนวณที่ model ขอ การ steer ค่าที่ `=` ยังอยู่ เป็นทางของเลขคณิตภายในบรรทัด

หลักฐาน (โจทย์ MATH-500 100 ข้อ ระดับ 1-4 สุ่มแบบแบ่งชั้น seed 20261126 นับเป็นโจทย์ ไม่ใช่คำตอบ): ตัวอ่านโจทย์เห็นการคำนวณตายตัวหนึ่งเดียว
**1 จาก 100** โปรแกรมสั้นคำนวณ gold ได้โดยไม่ต้องมีขั้นสร้างแบบจำลอง **71 จาก 100** (formula 28, solve 21, enumerate 22) แต่แทบทุกข้อต้องมีการเลือก
ที่ไม่มีตัวอ่านใดทำ (สมการไหน เซตไหน นิยามชื่ออะไร) software จะมีค่านั้นก็ต่อเมื่อมีสิ่งที่แปลงโจทย์เป็นโปรแกรม การที่ model เลือกการคำนวณทำหน้าที่นั้น

### ข้อ 2: แยกสองสิ่งที่เคยเรียกว่า hint เหมือนกัน

- **hint ของเนื้อหา** ยังห้ามทุกที่: บอกชื่อวิธี บอกว่าค่าไหนผิด บอกว่าควรคิดอะไรต่อ
- **การทำให้เครื่องมือพร้อมใช้** เสนอให้อนุญาตใน General Style: model รู้ว่ามี Sandbox และเปิด block เมื่อมันเลือกเอง ผ่าน LoRA fine-tune
  ที่อนุญาตอยู่แล้ว หรือผ่าน system message ที่บอกเพียงว่ามีเครื่องมือและเรียกอย่างไร ไม่บอกว่าโจทย์ไหนต้องใช้หรือใช้เมื่อไร
- **block ที่ถูกบังคับเปิดด้วยประโยคยังเป็น hint** (คำตัดสิน 2026-11-25 ไม่เปลี่ยน)

หลักฐาน: บน 4B แทบไม่เคยเปิด block เอง (4B bf16 · vLLM · A100: 2 ใน 82 แถวเมื่อไม่มีการเสนอเครื่องมือ `--native-tool` อย่างเดียว เรียก 0 ใน 9 คำตอบ
เมื่อ system turn ขอให้ใช้เครื่องมือ 2 ใน 9; `docs/sandbox.md`, `docs/failures.md` S1) การพร้อมใช้อย่างเดียวจะเปลี่ยนตัวเลขนี้หรือไม่คือสิ่งที่หัวข้อ 3 วัด

### ข้อ 3: การตรวจค่าผู้สมัครกับเงื่อนไขของโจทย์เองกลายเป็นการกระทำที่อนุญาต

เมื่อค่าที่ model เขียนถูกพิสูจน์ว่าเท็จด้วยการแทนค่าแบบ exact ลงในเงื่อนไขที่โจทย์ให้ MIP ถอยกลับไปก่อนค่านั้นและลดความน่าจะเป็นของ token ของค่านั้นได้
ไม่บอกค่าที่ถูก ไม่แทรกข้อความ ขอบเขตบนสำมะโน: **26 จาก 100** โจทย์ตรวจค่าผู้สมัครได้แบบ exact โดยไม่ต้องแก้ (V `yes`; อีก 7 หลังขั้นสร้างแบบจำลอง
ซึ่งเป็นของ model) ทุก `yes` ผ่านการทดสอบ (gold ผ่าน ค่าผิดที่เป็นไปได้สองค่าไม่ผ่าน 33 จาก 33) ข้อควรระวังจากสำมะโน: โจทย์ "หาทั้งหมด"
การแทนค่าปฏิเสธค่าผิดได้แต่จับค่าที่ขาดไม่ได้ และสัญกรณ์ที่อ่านได้สองแบบ (ช่วงของ arccot) ทำให้การตรวจไม่ลงมือ (`AGENTS.md`: จริงทุกการอ่าน)

### ข้อ 4: เขียนส่วนที่ MIP ไม่มุ่งไว้ให้ชัด

โจทย์ที่ต้องมีขั้นสร้างแบบจำลอง (สถานการณ์เป็นคำ รูป ความเข้าใจเชิงลึก) เป็นของ model สำมะโน: **29 จาก 100** (สถานการณ์เป็นคำ 16 รูป 7 ขั้นวิธี 6;
ระดับ 1 4 จาก 12 ระดับ 4 13 จาก 35) **4 จาก 100** ไม่มีการตรวจแบบ exact เลย ทุกรายงานบอกว่าคำตอบผิดของมันตกอยู่ที่นี่กี่ข้อ (ชั้นของ T13
"ไม่พบบรรทัดเท็จ" และวิธี / การอ่านโจทย์)

### สิ่งที่ยังห้าม

hint ของเนื้อหาทุกแบบ ประโยคที่เปิด block ข้อความที่แทรกในคำตอบสุดท้าย software เขียนหรือแก้คำตอบสุดท้าย (`--exact-answer` ถอนแล้ว)
การใส่ค่าที่เท็จภายใต้การอ่าน `=` แบบใดแบบหนึ่ง การอ่านหรือเขียน hidden state ใด ๆ

### สิ่งที่ไม่เปลี่ยน

steer เฉพาะในช่วงคิด ไม่มีอะไรเขียนคำตอบสุดท้าย คำตอบสามชั้นไม่รวมกัน: คำตอบที่ค่ามาจากการรันโปรแกรมของ model เองคือ **ได้รับการชี้นำโดย software**
(`tools/igc/answer_class.py` นับจากเหตุการณ์ `output` ของ tir4b) ไม่ปรับให้เข้ากับชุดทดสอบ: id ของสำมะโนเป็นแถวพัฒนา loop จัดการตามชนิด
CUDAMathBackend เป็นตัวคำนวณหลัก

### ความเสี่ยงที่ยังเปิด

- สำมะโนนับ **โจทย์ ไม่ใช่คำตอบ**: บอกว่า software ลงมือได้ที่ไหน ไม่ได้บอกว่า model ผิดที่นั่นบ่อยแค่ไหน หรือการลงมือจะเปลี่ยนคำตอบหรือไม่
- **ระดับ 5 ไม่ได้สุ่ม** (บนเครื่องนี้บอกไม่ได้ว่า id ไหนยังไม่ถูกใช้)
- **4B จะเปิด block เองและเขียนโปรแกรมถูกหรือไม่ เมื่อแค่พร้อมใช้ ยังไม่ได้วัด** บันทึกบอกว่ามันแทบไม่เปิด โปรแกรมในสำมะโนเขียนโดยคนที่เห็น gold
  ไม่ใช่ 4B
- ผลของ block กลับมาเป็นข้อความ (output block ในช่วงคิด หรือ turn `<tool_response>`) ทางของ G7 ที่ส่งกลับเป็น token ที่ steer ผ่าน channel ยังไม่ได้สร้าง

## 2. ข้อความกฎที่เสนอสำหรับ `AGENTS.md` และ `CLAUDE.md` (เสนอ ใช้ก็ต่อเมื่อวัดแล้ว)

ข้อความภาษาอังกฤษที่จะใส่ตรงตามหัวข้อ 2 ฉบับภาษาอังกฤษด้านบน (กฎของ repo เขียนเป็นภาษาอังกฤษ) ใจความ:

> - **model เลือกการคำนวณ software ลงมือคำนวณ** (ผู้พัฒนา 2026-11-26 หลังการวัดความพร้อมใช้ของ Sandbox) บนโจทย์ที่ต้องให้เหตุผล ทางหลักคือ
>   Sandbox ในฐานะการคำนวณที่ model ขอ การ steer ค่าที่ `=` ยังอยู่เป็นทางของเลขคณิตในบรรทัด แยกสองสิ่ง: **hint ของเนื้อหา** (บอกวิธี บอกว่าค่าไหนผิด
>   บอกว่าคิดอะไรต่อ) ห้ามทุกที่ **การทำให้เครื่องมือพร้อมใช้** (LoRA fine-tune หรือ system message ที่บอกเพียงว่ามีเครื่องมือและเรียกอย่างไร
>   ไม่บอกว่าโจทย์ไหนต้องใช้หรือใช้เมื่อไร) อนุญาตใน General Style block ที่ถูกบังคับเปิดด้วยประโยคยังเป็น hint คำตอบที่ค่ามาจากการรันโปรแกรมของ
>   model เองคือได้รับการชี้นำโดย software
> - **ค่าผู้สมัครที่การแทนค่าพิสูจน์ว่าเท็จ ถอยกลับได้** (ผู้พัฒนา 2026-11-26) ที่ค่าที่ model เขียนถูกพิสูจน์ว่าเท็จด้วยการแทนค่าแบบ exact
>   ลงในเงื่อนไขของโจทย์เอง MIP ถอยกลับไปก่อนค่านั้นและลด token ของมันได้ ในช่วงคิดเท่านั้น ไม่บอกค่าที่ถูก ไม่แทรกข้อความ ทุกการกระทำถูกนับและตรวจซ้ำ
> - **ส่วนที่ MIP ไม่มุ่ง:** โจทย์ที่ต้องมีขั้นสร้างแบบจำลอง (สถานการณ์เป็นคำ รูป ความเข้าใจ) เป็นของ model ทุกรายงานบอกว่าคำตอบผิดตกอยู่ที่นี่กี่ข้อ

สำหรับ `CLAUDE.md` ข้อ 3: ข้อความย่อตามฉบับภาษาอังกฤษด้านบน

## 2b. ข้อความกฎของคำตัดสินสามข้อ 2026-11-26 (ตัดสินแล้ว รอใส่ใน `AGENTS.md` และ `CLAUDE.md` ใน commit เดียว)

ข้อความภาษาอังกฤษที่จะใส่ตรงตามหัวข้อ 2b ฉบับภาษาอังกฤษด้านบน ใจความ:

> - **การตรวจจับเปิด Sandbox ได้** (ผู้พัฒนา 2026-11-26) ที่ Sandbox gate อ่านจาก token stream ว่า block ที่ model เขียนจะคุ้ม MIP เปิดได้ ด้วย bias
>   บน token เปิด fence หรือบังคับ fence อย่างเดียว ไม่มีประโยค software เลือกจังหวะ model เขียนโปรแกรม คำตอบที่ค่ามาจากการรันคือได้รับการชี้นำโดย
>   software คำตัดสิน 2026-11-25 เรื่อง block ที่บังคับเปิดพร้อมประโยคคงเดิม (เป็น hint ทางเลือก profile เท่านั้น)
> - **ค่าที่ตรวจแล้วปิดช่วงคิดได้** (ผู้พัฒนา 2026-11-26) เมื่อการตรวจแบบ exact ของ software บอกว่าค่าที่ model ไปถึงสอดคล้องกับเงื่อนไขของโจทย์ MIP
>   ปิดช่วงคิดได้ ให้ model ตอบด้วยค่าของตัวเอง ชั้นของ model เอง การปิดนับเป็นการแตะ
> - **ทางที่พิสูจน์ว่าเท็จบอกได้ว่าเท็จ พร้อมเหตุผล** (ผู้พัฒนา 2026-11-26) เมื่อค่าผู้สมัครหรือบรรทัดถูกพิสูจน์ว่าเท็จด้วยการตรวจแบบ exact MIP ถอยกลับ
>   และแทรกในช่วงคิดเท่านั้นหนึ่งบรรทัดที่บอกว่าทางนี้ผิด พร้อมเหตุผล เหตุผลเป็นข้อเท็จจริงที่ software คำนวณและตรวจซ้ำได้เสมอ: เงื่อนไขของโจทย์ที่ไม่ผ่าน
>   พร้อมค่าทั้งสองข้าง หรือบรรทัดเท็จแรกพร้อมสองค่า ไม่บอกชื่อวิธี ไม่บอกค่าที่ถูก เฉพาะที่การตรวจเป็น exact (ไม่ทำเมื่อ "unknown" หรือสัญกรณ์อ่านได้สองแบบ)
>   ทุกบรรทัดนับและตรวจข้อเท็จจริงซ้ำแยกกัน **นี่แก้ "ไม่แทรกหมายเหตุหรือคำเชิญ" สำหรับกรณีนี้กรณีเดียว** รายงานเป็น arm ของตัวเองจนกว่าผู้พัฒนาจะบอก
>   ทั้งสามข้อยังเป็นกลไกที่ต้องผ่าน gate ตามปกติ (simulation, fork test, ตามชั้น) แผนแม่บท G11-G13

สำหรับ `CLAUDE.md` ข้อ 3: ข้อความย่อตามฉบับภาษาอังกฤษด้านบน

## 3. การวัดความพร้อมใช้ของ Sandbox (G9) เตรียมบน PC ยังไม่รัน

**คำถาม** บนโจทย์ MATH เมื่อ Sandbox แค่พร้อมใช้: 4B เปิด block เองบ่อยแค่ไหน โปรแกรมของมันพิมพ์ค่าที่ถูกบ่อยแค่ไหน คำตอบเปลี่ยนเทียบกับ control
แบบจับคู่หรือไม่

### 3.1 flag ไหนให้ "พร้อมใช้ ไม่บังคับ ไม่มีประโยค hint"

อ่านใน `tools/igc/tir4b.py` (2026-11-26):

| Flag | ทำอะไร | พร้อมใช้อย่างเดียวหรือไม่ |
|---|---|---|
| `--execute` | รันทุก block ที่ model ปิด (`` ```python `` ในช่วงคิด) แล้วใส่ output block ตามหลัง | รันได้ แต่ model ไม่เคยถูกบอกว่า block จะรัน: ไม่ใช่ "พร้อมใช้" |
| `--native-tool` | เสนอ `python` ในรูปแบบ tool ของ Qwen3.5 เอง | คำอธิบายมี "Use it to compute, check or search instead of working numbers out by hand": คำแนะนำว่าใช้เมื่อไร |
| `--system TEXT` | system turn อะไรก็ได้ | ไม่ตายตัว ไม่ผ่านการตรวจ |
| `--force-after N` | `Need a short Python program here.` และ fence หลัง N token | block บังคับเปิดด้วยประโยค: hint |
| `--hint-calc`, `--loop-hint`, `--verify-gate` | เปิด block ด้วยประโยค | hint |
| `--loop-block` | steer fence อย่างเดียวที่ loop (channel) | software เลือกจังหวะ: ดูทางเลือก (a) หัวข้อ 5 |
| `--close-fit`, `--close-repeat` | ปิดช่วงคิดหลังรันที่พิมพ์ผล หรือโปรแกรมซ้ำ | การกระทำหลังรัน |
| `--box` | AppContainer บน PC นี้ | ที่ที่ block รัน ไม่ใช่สิ่งที่ model ถูกบอก |

**ไม่มีตัวไหนให้ได้** จึงเพิ่ม flag หนึ่งตัว ปิดเป็นค่าเริ่มต้น: **`--sandbox-available fence|tool`**

- `tool`: `python` ในรูปแบบ tool ของ Qwen3.5 คำอธิบาย `Runs Python 3 code in a sandbox and returns what it prints.` parameter
  `The program to run.` chat template เติมคำสั่งรูปแบบการเรียกของมันเอง (render จาก `tokenizer_config.json` ของ checkpoint บน PC นี้) ซึ่งไม่ระบุวิธี
  และไม่ระบุชนิดโจทย์ คำตอบของเครื่องมือกลับมาเป็น turn `<tool_response>` แล้วเปิดช่วงคิดใหม่ ตามรูปของ template เอง
- `fence`: system turn คือ `A Python 3 sandbox is available. A block written as ```python ... ``` is run when the block is closed, and
  what it prints is shown after it.` ต้องใช้ `--execute` ผลกลับมาเป็น output block ในช่วงคิด
- **ข้อความทั้งสองไม่ระบุวิธี ชนิดโจทย์ หรือเวลาที่ควรใช้** test ตรวจทั้งสองกับรายการคำที่ตั้งจากข้อความของกฎก่อนเขียนข้อความ
- ปฏิเสธเมื่อใช้ร่วมกับ: `--force-after`, `--hint-calc`, `--loop-hint`, `--loop-block`, `--verify-gate`, `--close-fit`, `--close-repeat`, `--system`
- ข้อความเดิมของ runner สองชิ้นยังอยู่ ไม่ใช่ hint ของเนื้อหาแต่ให้ผู้พัฒนาเห็น: การรันที่ไม่พิมพ์อะไรตอบ `[it ran and printed nothing: call your
  function and print the result]` และฟังก์ชันไม่มีอาร์กิวเมนต์ที่นิยามแต่ไม่เรียกจะถูกเรียกให้ (`auto_call` บันทึกในเหตุการณ์)

### 3.2 แถว ตายตัวก่อนอ่านผลของ model ใด ๆ (`scripts/pc/sandbox_rows.py`, seed 20261127)

จาก 100 id ของสำมะโน (แถวพัฒนา) ตามชั้นของสำมะโน:

| ขั้น | formula | solve | enumerate | needs-modelling | โจทย์ |
|---|---|---|---|---|---|
| pilot | 5 | 5 | 5 | 5 | 20 (L1 5, L2 5, L3 6, L4 4) |
| main | 23 | 16 | 17 | 12 | 68 (L1 6, L2 18, L3 19, L4 25) |
| สำรอง (ไม่รัน) | | | | 12 | 12 |

ไฟล์แถว (โจทย์และ gold) อยู่นอก repository: `C:\Users\top00\mip-work\math500\sandbox-rows\pilot.jsonl`, `main.jsonl` ส่วน needs-modelling
คือส่วนที่ไม่คาดว่าจะขยับ (ข้อ 4)

### 3.3 กำลังของการทดสอบ (T12) และทำไม pilot เป็นตัวตัดสิน

sign test แบบด้านเดียว exact ที่ p < 0.05 ต้องการ ในคู่ที่ต่างกัน D คู่ อย่างน้อย: 5 จาก 5, 7 จาก 8, 9 จาก 10, 10 จาก 12, 12 จาก 15, 15 จาก 20,
20 จาก 30 arm ที่พร้อมใช้เปลี่ยนคำตอบได้เฉพาะที่ block เปิด คู่ที่คาดว่าเข้าข้างและค้านประมาณ N (1 - a) o f และ N a o b โดย a ความแม่นของ control,
o อัตราการเปิด, f สัดส่วนข้อที่พลาดแล้วเปิดและกลายเป็นถูก, b สัดส่วนข้อที่ถูกแล้วเปิดและกลายเป็นผิด **a และ o ไม่รู้สำหรับ build นี้บน MATH ระดับ 1-4**
(คำตอบ MATH ที่มีบันทึกของ 4B NVFP4 W4A8 มีแต่ข้อพลาดระดับ 5 median 26,200-30,077 token) ตัวอย่างสำหรับขั้น main (N = 136 คู่, f = 0.5,
b = 0.05): a 0.8, o 0.4 ได้ 5.4 เข้าข้าง 2.2 ค้าน ไปไม่ถึง p < 0.05; a 0.9, o 0.2 ได้ 1.4 และ 1.2 prior ของ o ต่ำ (0 ใน 9 เมื่อเสนอเครื่องมืออย่างเดียว;
ขอบบน 95 % 28 %) ดังนั้น:

- **pilot ตอบสองคำถามแรก** (อัตราการเปิดต่อโหมด และสัดส่วนโปรแกรมที่พิมพ์ค่าถูก) และวัดความแม่นของ control บนแถวนี้
- **กฎหยุด ตั้งไว้ตอนนี้:** ถ้าโหมดใดเปิด block ไม่เกิน 2 จาก 20 คำตอบ โหมดนั้นไม่ไปขั้น main ถ้าทั้งสองโหมดเป็นแบบนั้น ไม่รันขั้น main
  และรายงานผล ("พร้อมใช้อย่างเดียว: เปิด k จาก 20") สำหรับข้อ 2 โดยมี LoRA fine-tune เป็นทางที่เหลือ
- **กฎไปต่อ ตั้งไว้ตอนนี้:** รันขั้น main (control และโหมดที่ดีกว่า 68 โจทย์ x 2 seed) ก็ต่อเมื่อ a และ o ที่วัดได้ใน pilot กับ f เท่ากับสัดส่วน block ที่เปิดแล้ว
  โปรแกรมพิมพ์ gold ให้จำนวนที่คาดว่าเข้าข้างอย่างน้อย 9 และค้านน้อยพอให้ 9 จาก 10 เป็นไปได้ มิฉะนั้นรันขั้น main เฉพาะโจทย์ที่ control พลาดในรอบแรก
  (`AGENTS.md`: run ที่เล็กที่สุดที่ตอบคำถาม) พร้อม baseline ใหม่บนแถวเดียวกัน

### 3.4 arm และชั้นของคำตอบ

| Arm | Flag (นอกจากชุดร่วม) | General Style? | ชั้นที่คำตอบตกได้ |
|---|---|---|---|
| control | ไม่มี (ไม่มี MIP) | baseline | ของ model เองเท่านั้น |
| tool | `--sandbox-available tool` | ใช่ ถ้ารับข้อ 2 | ของ model เอง; ได้รับการชี้นำโดย software (ค่าสุดท้ายเท่ากับค่าที่การรันโปรแกรมพิมพ์) |
| fence | `--execute --sandbox-available fence` | ใช่ ถ้ารับข้อ 2 | เหมือน tool |
| forced (profile) | `--execute --force-after 512` | **ไม่ใช่: ทางเลือก profile** (block บังคับเปิดด้วยประโยคเป็น hint) | เหมือน tool; รายงานแยก ติดป้าย profile |

ไม่มี arm ใดเขียนคำตอบสุดท้าย จึงไม่มีคำตอบ "เขียนโดย software" flag ร่วม: `--ids --exact-score --samples S --seed 1 --live L --server URL`

### 3.5 block รันที่ไหน

บน Colab VM เท่านั้น (`STRATA_SANDBOX_THROWAWAY=1`, Linux: `exec_bridge.throwaway()`) ไม่รันเปล่าบน PC นี้ ขั้นคือ
`scripts/colab/run_sandbox_available.sh` (แบบเดียวกับ `run_stage3_fork.sh`: llama-server ตัวเดียว `-kvu -fa on --no-cache-idle-slots -ctk q8_0
-ctv q8_0 -cram 0 --prio 2` มี slot ให้ทุกคำตอบที่กำลังรัน arm ทั้งหมดรันพร้อมกันบน server นั้น sha256 ของ server และแถว และ commit อยู่ใน
`setup-<mode>.txt`) stage ในแผนของ `scripts/colab/session_driver.py` ดูตัวอย่าง JSON ในฉบับภาษาอังกฤษ พร้อม `uploads`
`[["C:/Users/top00/mip-work/math500/sandbox-rows", "/content/sandbox-rows"]]` (ไฟล์ smoke คือ 2 แถวแรกของ `pilot.jsonl` ทำบน PC ก่อน session)
ถ้าจะรันขั้น main บน PC layer แทนต้องใช้ `--box` (AppContainer) ซึ่งต้องได้รับอนุมัติจากผู้พัฒนาสำหรับการใช้นี้ (D1 ครอบคลุมการทดสอบห้าชั้น)

### 3.6 สิ่งที่รันบน PC นี้ (2026-11-26) และสิ่งที่ไม่ได้รัน

agent นี้รันเอง:

- unit test: `python -m unittest tools.test_igc_tir4b tools.test_loop_block tools.test_answer_class tools.test_sandbox_available
  tools.test_sandbox_gate tools.test_verified_close tools.test_closing_line tools.test_preflight` 228 test ผ่าน (ข้าม 2) บน tip หลัง rebase
- ทาง fake server ของ preflight (`scripts/pc/preflight.py` `step_end_to_end`, tokenizer ตัวแทน, คำตอบ DeepMind ที่เก็บไว้ 3 คำตอบของ
  `results/token-channel/miss1/a`) ผ่าน wrapper ของ tir4b ที่ kernel ปฏิเสธการเริ่ม (ไม่มี code ใดถูกรัน คำตอบที่เก็บไว้ไม่มี fence และไม่มี
  `<tool_call>`): `--execute --sandbox-available fence` อย่างเดียวผ่าน `--sandbox-available tool` อย่างเดียวผ่าน stack ของ `smoke_l4` บวกแต่ละตัว
  พร้อมเหตุการณ์ที่ preflight ต้องการ (loop close, answer close, steered value, stream action) ผ่าน `arm.json` มีบรรทัดพร้อมใช้ (fence) หรือ tool แบบเรียบ (tool)
- system turn ของ chat template พร้อม tool แบบเรียบ render ด้วย jinja2 จาก `tokenizer_config.json` ของ checkpoint (tokenizer ตัวแทนไม่สนใจ tools
  การรันแห้งจึงไม่แสดง)
- `bash -n` ของสคริปต์ขั้น ตัวสร้างแถว ตัวช่วยคำนวณค่าใช้จ่าย

ไม่ได้รัน: model ใด ๆ block ใด ๆ ของ code ของ model ขั้นบน VM integration gate พร้อม flag ใหม่ (flag ต้องมี kernel จึงไม่อยู่ใน
`smoke_l4.GATE_FLAGS` เช่นเดียวกับ `--loop-block`) ขั้น a2 และ b1 ของ preflight (ไม่มี checkout ของ llama.cpp ไม่มี shim harness บนเครื่องนี้: ข้าม
ไม่ใช่ผ่าน ขั้นนี้ไม่เปลี่ยน patch หรือ shim)

## 4. ร่างรายงานเก้าข้อ (ยังไม่เปิด session ผู้พัฒนาดูก่อน)

1. **จำนวน:** smoke 2 แถว x 1 seed x 3 arm = 6 คำตอบ; pilot 20 โจทย์ x 1 seed x 3 arm (control, tool, fence) = 60 คำตอบ ทางเลือกแยก:
   arm forced (profile) บน 20 ข้อเดียวกัน = 20 คำตอบ; ทางเลือกของหัวข้อ 5 ด้านล่าง
2. **ชุด:** MATH-500 test (`HuggingFaceH4/MATH-500`) id ของสำมะโนเพดาน (แถวพัฒนาตั้งแต่ 2026-11-26);
   `C:\Users\top00\mip-work\math500\sandbox-rows\pilot.jsonl`; id ใน `results/sandbox-available/rows.json`
3. **ความยาก:** ระดับ 1-4 (pilot L1 5, L2 5, L3 6, L4 4)
4. **ชนิด:** Algebra 7, Intermediate Algebra 4, Prealgebra 4, Precalculus 2, Number Theory 1, Counting & Probability 1, Geometry 1;
   ตามชั้นสำมะโน formula 5, solve 5, enumerate 5, needs-modelling 5 ไม่มีข้อใดเป็นการคำนวณตายตัวหนึ่งเดียว
5. **เวลาที่คาด:** token ต่อคำตอบบนแถวนี้ **ยังไม่ได้วัด** สำหรับ build นี้ สมมติ 5,000 (สมมติฐาน ไม่ใช่ข้อมูล คำตอบ MATH ที่มีบันทึกเป็นข้อพลาดระดับ 5
   median 26,200-30,077 หางจึงยาวได้ Sandbox อย่างเดียวใช้ token 1.50 เท่าของ plain บน Flash-Next) 300,000 token ที่ 3 arm x 2 คำตอบ = 6 คำตอบพร้อมกัน:
   62.9 tok/s (ประมาณค่าระหว่าง 1 กับ 8 ที่วัดแล้ว) = **80 นาที** ที่ 3,000 token 48 นาที ที่ 10,000 159 นาที นานขึ้นถ้ามีคำตอบยาว (ขั้น 2 ของ session
   L4 ที่สองมีคำตอบหนึ่ง 70,300 token หลัง 53 นาที) หรือการรัน kernel ใช้เวลา
6. **การ์ด:** Colab L4 (sm_89 ตามป้ายของ build) การคำนวณ (`scripts/colab/accelerator_cost.py`): L4 3.09 CU ส่วนเพิ่มใน session ที่ใช้ร่วม (+0.42 CU
   ถ้า setup build เดียวของตัวเอง 656 s รวม 3.51 CU; +0.87 CU ถ้า setup สอง build 1,351 s) T4 และ A100 ไม่มีการวัด และเป็นสถาปัตยกรรมอื่นสำหรับ
   build W4A8 sm_89 (สภาพแวดล้อมอื่น ไม่รวมกัน) จึงไม่นับสำหรับป้ายนี้ arm forced ทางเลือก: +0.90 CU (100,000 token ที่ 8 คำตอบพร้อมกัน)
7. **engine และ build:** llama.cpp ที่ `LLAMA_REV` ของ `setup_l4.sh` พร้อม patch ของ MIP, sm_89 (W4A8), ปิด channel ของ MIP (ไม่มี `--channel`
   build ที่ patch แล้วจึงให้ token เหมือน stock: Gate 1 ผ่าน 6 จาก 6 เมื่อ 2026-11-26 สำหรับ patch ที่ `311e988`); `qwen35-4b-nvfp4-axion.gguf`;
   ป้าย **4B NVFP4 W4A8 · llama.cpp · Colab L4**
8. **ทดสอบอะไรและทำไม:** ข้อ 2 (พร้อมใช้อย่างเดียว) pilot ตอบ: อัตราการเปิดต่อโหมด (k จาก 20) สัดส่วนโปรแกรมที่พิมพ์ gold ความแม่นของ control
   บนแถวนี้ และตัดสินตามกฎใน 3.3 ว่าจะรันขั้น main แบบจับคู่หรือไม่ การเทียบคู่บน 20 x 1 ไปไม่ถึง p < 0.05 เว้นแต่คู่ที่ต่าง 5 จาก 5 เข้าข้าง arm เดียว
   จึงไม่ใช่การอ้างผลได้
9. **flag:** ทุก arm: `--server URL` (llama-server บน VM), `--samples 1 --seed 1` (หนึ่งคำตอบสุ่มต่อแถว seed ต่อแถวและตัวอย่างใช้ร่วมทุก arm), `--live 2`
   (คำตอบพร้อมกันต่อ arm), `--ids` (บันทึก token id), `--exact-score` (คำตัดสินของตัวให้คะแนนแบบ exact ข้างของกฎ ให้คะแนนเท่านั้น); T 0.6, top-p 0.95,
   top-k 20 (ตาม model card) context เต็ม control: ไม่มีอะไรเพิ่ม tool: `--sandbox-available tool` (เสนอ python ในรูปแบบ tool ของ template
   พร้อมคำอธิบายหนึ่งประโยค ไม่มีอะไรบอกว่าใช้เมื่อไร) fence: `--execute` (block ที่ model ปิดถูกรัน ผลกลับมาเป็น output block) และ
   `--sandbox-available fence` (system line เดียวของ 3.1) forced, profile: `--execute`, `--force-after 512` (หลัง 512 token ของช่วงคิด
   `Need a short Python program here.` และ fence ครั้งเดียว)

**อะไรอีกที่ใช้ session ร่วม** (กฎ "Colab session เดียวพาทุกการทดสอบที่พร้อม"): ขั้น 2 ของรายการที่ 2 อีกครั้ง (stack เต็มที่ 8 คำตอบพร้อมกัน ถูกตัดด้วย
ขีดจำกัดเมื่อ 2026-11-26) Gate 1 เฉพาะถ้า patch เปลี่ยนหลัง `311e988` และ fork test ของรายการที่ 3 ถ้าคลังสร้างเสร็จ ลำดับ: build ครั้งเดียว; Gate 1
ถ้าจำเป็น; sandbox smoke (5 นาที: kernel ทำงาน block รันได้ ไม่มีอะไรถูกปฏิเสธ); ขั้น 2; sandbox pilot; arm forced ท้ายสุดถ้าขีดจำกัดของ session เหลือ

**งานบน PC ก่อน session ถัดไป** (ระบุไว้ ยังไม่สร้าง): เขียนผลเป็นระยะและแพ็กบางส่วน tir4b เขียน `report.json` และ `signals.jsonl` ตอนจบเท่านั้น
และ `vm_stages.py` แพ็กขั้นตอนจบขั้นเท่านั้น ขั้นที่ถูกตัดด้วยขีดจำกัดจึงเสียไฟล์เหล่านั้น (ขั้น 2 ของ session L4 ที่สอง,
`results/token-channel/session2-l4-2026-11-25.txt`) ทั้งสองควรเขียนไปเรื่อย ๆ และ driver ควรดึงแพ็กบางส่วนก่อนถึงเส้นตาย

## 5. การกระทำอีกสามอย่าง: ผู้พัฒนาตัดสินว่าอนุญาต (2026-11-26)

ผู้พัฒนาตอบ "ได้" ทั้งสามข้อ (2026-11-26) ข้อความด้านล่างเก็บการวิเคราะห์ที่เขียนก่อนคำตัดสินไว้ โดยมีคำตัดสินอยู่บนสุดของแต่ละข้อ เหลือคำถามเปิดหนึ่งข้อ:
คำตอบของ (c) รายงานใน arm ของ General Style หรือเป็น arm ของตัวเอง จนกว่าผู้พัฒนาจะบอก **รายงานเป็น arm ของตัวเอง**

### (a) การตรวจจับเปิด Sandbox

**คำตัดสิน (2026-11-26): อนุญาต** การตรวจจับเปิด Sandbox ได้ ด้วย bias บน token เปิด fence หรือบังคับ fence อย่างเดียวไม่มีประโยค software เลือกจังหวะ
model เขียนโปรแกรม คำตอบที่ค่ามาจากการรันคือได้รับการชี้นำโดย software คำตัดสิน 2026-11-25 เรื่อง block ที่บังคับเปิดพร้อมประโยคยังคงเดิม แผนแม่บท G11

ที่ Sandbox gate (G8) อ่านจาก token stream ว่า block ที่ model เขียนจะคุ้ม MIP เปิด block เอง: bias อ่อนบน token เปิด fence ที่ต้นบรรทัด (model
ยังตัดสินเอง) หรือบังคับ fence อย่างเดียวไม่มีประโยค software เลือกจังหวะ model เขียนโปรแกรม

- **ชั้น:** คำตอบที่ค่ามาจากการรันคือได้รับการชี้นำโดย software เหมือนการรันทุกครั้ง การกระทำนี้เป็น hint หรือไม่คือคำตัดสินที่ขอ: คำตัดสิน
  2026-11-25 ครอบคลุม block ที่บังคับเปิด **พร้อมประโยค** fence ที่ไม่มีคำ หรือ bias ที่ model ปฏิเสธได้ เป็นกรณีใหม่
- **สิ่งที่ repo บันทึกเรื่องบังคับ block:** บังคับทุก N token ทำให้ loop และ Sandbox อย่างเดียวใช้ 1.50 เท่าของ plain เมื่อไม่มีการปิด (docstring ของ
  `tir4b.py`, engine Flash-Next, #279) บน 4B bf16 forced block ได้ 56 ต่อ 58 จาก 82 โดย forced block ยาวเกิน 40 จาก 82 (G4) `--loop-block` steer
  fence อย่างเดียวที่ loop อยู่แล้ว (arm C มีแค่ smoke ไม่มีผล G2)
- **ความแม่นของ G8 บนข้อความ MATH ยังไม่ได้วัด:** replay ของมันอยู่บน 144 คำตอบที่เก็บไว้ส่วนใหญ่ DeepMind (`block would pay` 85 บน 37 คำตอบ)
  ไม่เคยอ่านคำตอบ MATH ระดับ 1-4
- **ต้องสร้าง:** output `block would pay` ของ gate ต่อเข้ากับ plan (bias บน token ของ fence ที่ต้นบรรทัด หรือ fence อย่างเดียว) ใต้ channel
  และการปฏิเสธเมื่อ model อยู่ใน block หรือในคำตอบ
- **การทดสอบ:** ก่อนอื่น replay ของ gate บนคำตอบ control ของ pilot (จุดที่มันจะเปิด อ่านด้วยมือ) แล้ว fork test ที่จุดนั้น: ต่อพร้อม fence (หรือ bias)
  เทียบไม่มี seed เดียวกัน ค่าใช้จ่ายเพิ่มถ้ารันใน session: ประมาณ 20 ต่อ x 2 x 3,000 token (สมมติ) = 120,000 token **+1.08 CU** ที่ 8 พร้อมกัน
  รันไม่ได้จนกว่าจะต่อสายเสร็จ

### (b) ค่าผู้สมัครที่ตรวจแล้วปิดช่วงคิด

**คำตัดสิน (2026-11-26): อนุญาต** เมื่อการตรวจแบบ exact ของ software บอกว่าค่าของ model เองสอดคล้องกับเงื่อนไขของโจทย์ MIP ปิดช่วงคิดได้ เพื่อให้ model
ตอบด้วยค่าของตัวเอง ชั้นคือของ model เอง การแตะถูกนับ แผนแม่บท G12

เมื่อการตรวจแบบ exact ของ software บอกว่าค่าที่ model ไปถึงสอดคล้องกับเงื่อนไขของโจทย์ MIP ปิดช่วงคิดเพื่อให้ model ตอบด้วยค่าของมันเอง

- **ต่างจากของที่มีอย่างไร:** `--candidate-close` ปิดที่คำขึ้นต้นการทบทวนเมื่อ `CandidateAnswerTracker` เห็นคำตอบเดียวกันจากหลายวิธี (model เห็นตรงกับตัวเอง
  ไม่มีการตรวจโจทย์แบบ exact) `--verified-close` ทำงานเฉพาะเมื่อ answer close ตัด loop บนโจทย์ที่เป็นการคำนวณตายตัวหนึ่งเดียว และใส่ค่าของ model เองที่เท่ากับ
  การคำนวณลงใน box (software เลือกค่าใน box: ชั้น "เขียนโดย software") ทางเลือกนี้ปิด **ช่วงคิด** (model เขียนคำตอบเอง) บนโจทย์ใดก็ได้ที่ตรวจค่าผู้สมัคร
  ได้แบบ exact (V `yes`) ณ จุดที่การตรวจผ่าน ไม่ใช่แค่ที่ loop: ชั้นของค่าคือ **ของ model เอง** (software ตรวจ ไม่ได้เลือก) การปิดนับเป็นการแตะหนึ่งครั้ง
- **ขอบเขตที่มีบันทึก:** ในคำตอบผิด `dm_div_big` 11 จาก 13 ของ token-channel (5 โจทย์) ช่วงคิดมีค่า exact ก่อน loop และ model สงสัยรูปแบบ
  (`results/wrong-answers/2026-11-25.md`) คำตอบผิดที่นั่น 17 จาก 29 ตามหลังการปิด (9 โจทย์) บน MATH: V `yes` 26 จาก 100 โจทย์ของสำมะโน
  (เพดานของที่ที่การตรวจมีอยู่) กรณี `div_big` เป็นเรื่องรูปแบบ ซึ่งการปิดอย่างเดียวอาจแก้ไม่ได้ (รายการที่ 3 ของ "งานถัดไป" ทดสอบบรรทัดปิดพร้อมข้อเท็จจริงที่คำนวณ)
- **ต้องสร้าง:** การตรวจค่าผู้สมัครในฐานะตัวอ่านเงื่อนไขของโจทย์ (G1, G10) ตัวอ่าน "ค่าที่ model ไปถึง" ในช่วงคิด และการปิดที่ปลายบรรทัดที่ทั้งสองเป็นจริง
- **การทดสอบ:** fork test จาก prefix ที่เก็บไว้ซึ่งช่วงคิดมีค่าถูกที่ตรวจแล้วก่อน loop (คลังของ T11): ปิดเทียบไม่ปิด seed เดียวกัน รายงานตามชั้น ประมาณ
  10 prefix x 2 arm x 2 seed x 3,000 token = 120,000 token **+1.08 CU**

### (c) บรรทัดคำตัดสินเมื่อค่าผู้สมัครเท็จแบบ exact

**คำตัดสิน (2026-11-26): อนุญาต และมากกว่านั้น** ผู้พัฒนา: ไม่ใช่แค่บอก model แต่แทรกแซง token ถัดไปเมื่อจับได้ว่าทางนี้ผิด แทรก token ที่มีความหมายว่า
"ทางนี้ผิด ลองทางอื่น" ดีกว่านั้นคือแทรกเหตุผลว่าทำไมผิด ดังนั้นเมื่อค่าผู้สมัครหรือบรรทัดถูกพิสูจน์ว่าเท็จด้วยการตรวจแบบ exact MIP ถอยกลับและแทรกในช่วงคิดเท่านั้น
หนึ่งบรรทัดที่บอกว่าทางนี้ผิด พร้อมเหตุผล เหตุผลเป็นข้อเท็จจริงที่ software คำนวณและตรวจซ้ำได้เสมอ (เงื่อนไขของโจทย์ที่ไม่ผ่านพร้อมค่าทั้งสองข้าง หรือบรรทัดเท็จแรก
พร้อมสองค่า) บรรทัดนั้นไม่บอกชื่อวิธีและไม่บอกค่าที่ถูก ทำเฉพาะที่การตรวจเป็น exact (ไม่ทำเมื่อ "unknown" ไม่ทำเมื่อสัญกรณ์อ่านได้สองแบบ) ทุกบรรทัดถูกนับและ
ตรวจข้อเท็จจริงซ้ำแยกกัน นี่แก้ "ไม่แทรกหมายเหตุหรือคำเชิญ" สำหรับกรณีนี้กรณีเดียว รายงานเป็น arm ของตัวเองจนกว่าผู้พัฒนาจะบอก แผนแม่บท G13
สามแบบด้านล่างยังเป็น arm ของ fork test (เงียบ ข้อเท็จจริงอย่างเดียว บรรทัดพร้อมเหตุผล) แบบที่ 3 ตอนนี้คือบรรทัดตามคำตัดสินพร้อมเหตุผล ไม่ใช่ทางเลือก profile แล้ว

สามแบบที่จะเทียบใน fork test เดียว ที่บรรทัดที่การแทนค่าพิสูจน์ว่าค่าผู้สมัครของ model เท็จ:

1. **ถอยกลับเงียบ** (ข้อ 3 ตามที่ตกลง): กลับไปก่อนค่า ลด token ของมัน ไม่มีข้อความ
2. **บรรทัดที่ใส่เฉพาะข้อเท็จจริงที่คำนวณ:** ค่าของการแทนค่า จริงทุกการอ่าน ไม่มีคำแนะนำ (เช่นค่าด้านซ้ายที่ค่าผู้สมัคร `f(3) = 7` ในที่ที่เงื่อนไขต้องการ 0)
   เป็นได้รับการชี้นำโดย software ถ้าค่าสุดท้ายตามมาจากมัน
3. **บรรทัดที่บอกว่าทางนี้ผิด พร้อมเหตุผล** (ตามคำตัดสิน): เงื่อนไขที่ไม่ผ่านหรือบรรทัดเท็จพร้อมค่าที่คำนวณ ไม่บอกวิธี ไม่บอกค่าที่ถูก ก่อนคำตัดสินเสนอเป็น
   profile เท่านั้น ตอนนี้คือการกระทำตามคำตัดสิน รายงานเป็น arm ของตัวเองจนกว่าผู้พัฒนาจะบอก

- **สิ่งที่ repo วัดเรื่องข้อความที่แทรกบน 4B:** หมายเหตุแหล่งที่มา ` (exact)` หลังค่าที่ใส่ทำให้ตรวจซ้ำ (`AGENTS.md` "The plain value for every model")
  บรรทัดที่รับรองค่าทำให้คำตรวจซ้ำขึ้น 22-35 จุดเทียบกับบรรทัดใหม่เปล่า และการแก้ที่บอก "Use {right} and go on" ถูกรับด้วยการคำนวณมือซ้ำ (dm-check 116 จาก 160
  เทียบ base 121; comment ของ `--trust-line` และ `--check-hand` ใน `tir4b.py`) บน loop ของรอบ 9 settle line อย่างเดียวจบ 6 จาก 38 การปิดอย่างเดียว
  26 จาก 38 (`docs/plans/2026-11-10-settle-adoption-plan.md`)
- **ต้องสร้าง:** การตรวจค่าผู้สมัคร (G10) เป็นตัวอ่าน stream การถอยกลับมีอยู่สำหรับ D2 (`tools/igc/stream_readers.py`) เมื่อรูปของ D8 แก้แล้ว
  บรรทัดของแบบที่ 2 ผ่าน channel
- **การทดสอบ:** fork test สี่ arm ที่ทุกการกระทำ (ไม่ทำ, 1, 2, 3) seed เดียวกัน prefix มาจากคำตอบของ pilot ที่มีค่าผู้สมัครที่การตรวจปฏิเสธ (ยังไม่มีบน MATH
  ในบันทึก) ประมาณ 10 prefix x 4 x 2 seed x 3,000 token = 240,000 token **+2.16 CU** แบบที่ 3 รายงานเป็น arm ของตัวเองจนกว่าผู้พัฒนาจะบอก

ค่าใช้จ่ายเพิ่มของ (a)-(c) แสดงแยก ไม่รวมใน 3.09 CU ของ pilot และไม่มีตัวใดรันได้ก่อนสร้างเสร็จ (agent อื่นกำลังสร้าง 2026-11-26)
