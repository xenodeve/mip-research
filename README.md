# mip-research

> **Supported by NSTDA ThaiSC** (NSTDA Supercomputer Center): compute on the **LANTA supercomputer**, POC R&D project `pc701123` (MIPDKV), 2026-12-14 to 2027-02-11 ([Acknowledgements](#acknowledgements)).

**MIP (Model Integrated Protocol): the LLM reasons; software computes and handles the rest.** The goal is to merge the two at the
deepest level they can work together: inside the decoding, while the model thinks, software computes exact values, checks the
model's lines and candidates, keeps what it has verified, ends loops, and acts in the token stream in the model's own voice; what
software can do at once, software does; the model analyses the question and forms hypotheses ([What MIP is](#what-mip-is-and-where-it-stands)).
It needs **no weight change and no second model**, and plugs into an engine through one token channel ([No fine-tuning](#no-fine-tuning)).
The result that counts is the merged system's against the plain model. On **60 questions never seen before**, the best config
`stack` answers **118 of 120** right by the rule (**120** by the API reader) against **108** (**109**) for the plain model: **+11 / -0**
pairs by the reader, p = 0.0005, on **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** ([Best config](#best-config) · [Results](#results)).
Beyond mathematics, on the same build ([Modules](#modules-where-each-stands-2026-12-05)): **MIP-Tools with MIP-Antiloop** answers
**474 of 480** right against **464** on a fresh set of 240 tool questions (**+12 / -2** pairs, p = 0.0065, rule and reader, 0 stuck
against 14); **MIP-Search**, a fact steered into the thinking where the model hesitates on a name, confirmed on its final half and on a fresh set nobody had read:
**28 vs 9 of 200** right on the fresh set against MIP-Antiloop alone (**+24 / -5** pairs, p = 2.7e-04; reader +26 / -4, p = 3.0e-05; oracle fact
source); the **Python mini-sandbox**, its box running the question's program, confirmed on its final half: **80 of 80** against
**54 of 80** (**+26 / -0**, p = 1.5e-08).
On other builds: on loop-prone questions the closers raise right
answers from **27 to 37 of 48** and cut answers with no answer from **21 to 1** (4B bf16 · vLLM · A100; [Loop rows on the A100](#loop-rows-on-the-a100)),
shortening right MATH level 5 answers by **40 %** ([Tokens](#tokens)); a calculation question with thinking off goes from **120 to 157 of 160**
right at **95 %** fewer tokens ([Arithmetic mode](#arithmetic-mode-95--fewer-tokens)); inside [Strata-xeno](https://github.com/xenodeve/Strata-xeno)'s decode loop on
**Qwen3.8-Flash-Next**, 5-digit multiplication takes **56 %** less time (**-72 %** tokens) ([Flash-Next in Strata](#on-the-target-model-qwen38-flash-next-in-strata)), and a tool
route saves **~30 %** of tokens on hard reasoning sets ([Tool route](#tool-route-hard-reasoning-sets)); routine math inside the thinking is up to
**33 %** shorter ([Ordinary math](#ordinary-math)); the MoE router sees a calculation coming **2 tokens ahead** at **83 %** ([Seeing a calculation coming](#seeing-a-calculation-coming)).
Software puts **0 wrong values** in **41,176** frozen + **39,046** live puts checked, and in replay its loop closers touch **0 of 1,078**
right answers ([Staying out of the way](#staying-out-of-the-way) · [Accuracy audit](#accuracy-audit) · [Next](#next) · [Repo](#repo) · [ภาษาไทย](#ภาษาไทย)).

**MIP is a protocol, as its name says: Model Integrated Protocol.** Through it anyone can intervene in a model's token stream to fix a problem that software can solve: a computation, a loop, a grammar, a tool call, a fact the model lacks, a program to run. The goal is the finished **MIP Hub**: the modules (MIP-Math, MIP-Antiloop, MIP-Syntax, MIP-Tools / MCP Adapter, MIP-Search, MIP-Sandbox) and anyone's own, plugged into any engine through the same token channel ([where each module stands](#modules-where-each-stands-2026-12-05)).

**From a research bottleneck to an engineering problem.** Most research, nearly all of it, depends heavily on how complete its idea is. MIP turns that dependence, the bottleneck, into an engineering problem that can be built on step by step with no new idea at all, because the LLM can be treated at once as one system inside an architecture: a problem that used to wait for a new discovery in ML (the research bottleneck) becomes an engineering task that keeps improving. Each failure software can fix (a computation, a loop, a grammar, a tool call, a missing fact, a program to run) is a module on the same token channel, built, measured and adopted by the same gates.

**The LLM as one component on a bus.** Most LLM research treats the model as one monolith: a new weakness waits for a new training idea, a new loss function or a bigger model. With the token channel, the arbiter (the decide layer), the trust gate and the rule of voice in place as a central bus, the protocol, the LLM becomes one component of the architecture, its reasoning unit; the other abilities (Math, Antiloop, Syntax, Tools / MCP, Search, Sandbox) become software modules that are plugged in, tested, debugged and upgraded one by one, with no wait for a breakthrough in training and no change to the model.

**Hallucination, caught while the model decodes: a goal several modules share.** A model guesses where it lacks a fact, a value or a result, and the guess is written token by token; MIP sees every token as it comes, so a guess is met at the moment it starts, in the thinking, not filtered after the answer is written. Each module covers one source of guessing: MIP-Search the fact the model does not know (hesitation read from the token probabilities, `tokprob` and the candidate softmax, at the name it is about to guess; MIP steps back to before the name and steers the retrieved fact into the thinking in the model's own voice, software forming the query, never closing the thinking or writing the answer); MIP-Tools / MCP Adapter the call the model does not make, the result it does not trust and the call it repeats without end; MIP-Math the value the model would reach by guess (computed exactly and steered, the trust gate before any close); MIP-Sandbox the output of a program the model would predict (the program run in place); MIP-Syntax the call or block that would not parse. Measured so far: [Modules](#modules-where-each-stands-2026-12-05). Counted apart in every Search and Tools result: a wrong answer given with no hesitation (nothing for the detector to read), a retrieved passage that is itself wrong, and a fact with no exact check (a retrieved fact is evidence, not a verdict, so it never licenses a close or a write by software). ([modules master plan](docs/plans/2026-12-02-modules-master-plan.md))

## At a glance

| Capability / Benchmark | Key Result | Impact & Guarantee | Section |
|---|---|---|---|
| **The best config against the plain model** (fresh set, 60 questions never seen, 2 seeds; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) | **118 / 120** right vs. **108** by the rule (**120 vs. 109** by the API reader) | **+11 / -0** pairs by the reader (p = 0.0005), +11 / -1 by the rule; also passes on every final half it was confirmed on; tokens x1.03 of the plain model's (95 % 0.87-1.21, the same within noise) [^fresh] [^freshtok] | [Best config](#best-config) · [Results](#results) |
| **MIP-Tools + MIP-Antiloop** (fresh set B1F: 240 generated tool questions never seen, 2 seeds; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti) | **474 / 480** right vs. **464** (rule and reader) | **+12 / -2** pairs (p = 0.0065); stuck **0 vs. 14**; also passed on the arm half's and the final half's misses and on the fresh set's misses, with 0 right answers turned wrong in the trade-off [^tools] | [Modules](#modules-where-each-stands-2026-12-05) |
| **MIP-Search: a fact steered at the hesitation** (fresh set, 100 questions never seen, 2 seeds, oracle fact source; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER) | **28 vs. 9 / 200** right by the rule (**32 vs. 10** by the reader), against MIP-Antiloop alone | **+24 / -5** pairs by the rule (p = 2.7e-04), **+26 / -4** by the reader (p = 3.0e-05); 123 of 123 steered facts hold the gold (115 applied) [^search] | [Modules](#modules-where-each-stands-2026-12-05) |
| **Python mini-sandbox: the question's program run in the box** (final half, 40 generated program-output questions, 2 seeds; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER) | **80 / 80** right vs. **54 / 80** (rule and reader) | **+26 / -0** pairs (p = 1.5e-08); every answer written by software, 0 wrong values written [^py4] | [Modules](#modules-where-each-stands-2026-12-05) |
| **Single-step arithmetic** (DeepMind 160, thinking off; 4B bf16 GGUF · llama.cpp · 5060 Ti) | **157 / 160** correct (vs. 120) | **-95% tokens** (`0.046x`: 261,731 -> 12,062) · **85% faster** (`61s -> 8s`) [^cap] | [Arithmetic mode](#arithmetic-mode-95--fewer-tokens) |
| **Native decode-loop execution** (Flash-Next IQ2_XS · Strata-xeno · this PC) | **-72% tokens** · **-56% time** on 5-digit mult | GSM-Hard **-22% tokens / -18% time** · MATH **-18% tokens** · long-number word problems **-46% tokens** at matched accuracy | [Flash-Next in Strata](#on-the-target-model-qwen38-flash-next-in-strata) |
| **Hard reasoning tool route** (MATH long, GPQA, SuperGPQA; Flash-Next IQ2_XS · Strata-xeno · A100) | **~30% fewer tokens** (`0.71x–0.81x`) | Same accuracy (within 1 answer per set) | [Tool route](#tool-route-hard-reasoning-sets) |
| **Loop recovery on hard problems** (48 loop-prone runs; 4B bf16 · vLLM · A100) | **27 -> 37 / 48** right answers | Answers with no answer drop from **21 to 1** · Inline values + closers A, B, V7 [^r7] | [Loop rows on the A100](#loop-rows-on-the-a100) |
| **Runaway thinking & token control** (4B bf16 · vLLM · A100) | **-40% tokens** on MATH Level 5 | `15,260 -> 9,090` median tokens of right answers on MATH L5 · in replay, `cover-cap` stops 12 of 13 loops past 150k at **40k–114k** | [Tokens](#tokens) · [Loops it prevents](#loops-it-prevents) |
| **Routine math inside CoT** (120 ordinary problems; 4B bf16 · vLLM · A100) | Up to **-33% tokens** on identical answers | Polynomials **-33%** (`0.67x`) · Surds **-29%** (`0.71x`) · Units & sequences **-11%** (`0.89x`) | [Ordinary math](#ordinary-math) |
| **Predictive lookahead** (2 tokens before calculation starts) | **83%** recall (3,176 starts) | at **zero compute cost** from Qwen3.6's MoE router (vs. 53% from text alone) | [Seeing a calculation coming](#seeing-a-calculation-coming) |
| **Exact computation** (MathBackend, 387 operations on CPU) | **0 wrong values** in **41,176** + **39,046** puts checked | `0.18 ms` per `=` on CPU · **0 disagreements** in 31,064 cross-checked cases · Strata's CUDA executors byte-exact on **1,271 + 1,403** cases | [Detection points](#detection-points) · [How a value is put](#how-a-value-is-put) · [MathBackend](#mathbackend) |
| **Non-intrusive guardrails** (1,526 frozen + A100 traces) | In replay: **0 / 1,078** (`cover-cap`) · **0 / 915** (`V7`) right answers touched [^lost] | Model doubts MIP values only **4.1%** of the time (vs. **15.2%** for its own) · Reads its tokens from the tokenizer | [Staying out of the way](#staying-out-of-the-way) · [No fine-tuning](#no-fine-tuning) · [Accuracy audit](#accuracy-audit) |

Everything else that was built and measured, including the engine-side mechanisms not in the best config: **[the catalog](docs/INDEX.md)**.

## Modules: where each stands (2026-12-05)

Every module result below is **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** (Qwen3.5-4B NVFP4 as W4A8 on llama-server built with the
token channel), sampled at T 0.6, full context, the rule and the API reader on every written answer. A pair is one question and
seed with both arms on one card; pass: a lead of at least 2 and a one-sided sign test p < 0.05 by the rule and the reader both.
Every question is hash-split before anything is read: an arm half for choosing, a final half for confirming, then a fresh set.
The open work, in order: [modules master plan](docs/plans/2026-12-02-modules-master-plan.md) (Search, Tools / MCP, Syntax, the
Python mini-sandbox) and [math master plan](docs/plans/2026-11-25-math-master-plan.md) (Math, Antiloop).

| Module | What it fixes | Status | Headline result (card) |
|---|---|---|---|
| **MIP-Math** | a value the model would compute by hand or guess: the exact value computed and steered in the thinking | in the best config `stack`; confirmed on every final half and on a fresh set | fresh-1127, 60 q x 2: **118 vs 108** of 120 by the rule, **120 vs 109** by the reader, +11 / -0, p 0.0005 (RTX 4070 SUPER; [Results](#results)) |
| **MIP-Antiloop** | loops, by kind, closed so the model answers | in `stack`; the reference arm Search is measured on (in Tools its acts are the arm) | on the 240 Search questions x 2: **69 vs 33** of 480 right by the rule (69 vs 36 reader), stuck **0 vs 412**, against control's first pass on the same rows and seeds; tokens 2,086,952 vs 2,095,164 (RTX 5060 Ti) [^antiloopsearch] |
| **MIP-Tools / MCP Adapter** | the call the model does not make, the result it does not trust, the call it repeats without end | the tool-livelock read with MIP-Antiloop: passed on the arm half's misses, confirmed on the final half's misses and on a fresh set; opening the call and the call's fixed parts built, not measured | fresh set B1F, 240 q x 2: **474 vs 464** of 480 (rule and reader), +12 / -2, p 0.0065, stuck 0 vs 14 (RTX 5060 Ti) [^tools] |
| **MIP-Search** | the fact the model does not know | the steered fact at the hesitation mark: passed on the arm half and the held-out check side, confirmed on the final half and on a fresh set nobody had read, measured with an **oracle fact source**; the live retriever is still in development | fresh set, 100 q x 2: **28 vs 9** of 200 by the rule against MIP-Antiloop alone, +24 / -5, p 2.7e-04; reader 32 vs 10, +26 / -4, p 3.0e-05 (RTX 4070 SUPER) [^search] |
| **MIP-Sandbox**, first phase: the Python mini-sandbox | the output of a program the model would predict | the question's program run in the box, the answer written by software: confirmed on the final half; **the value-proven-false ban in the reply (PY4e): on the final half's fork stage a stop condition fired (2 answers closed on a value proved false, written in a form the ban's spellings lack), so not a pass; PY4f (the ban's membership test made the scorer's own reading) is built, its replay gates met and its read rules committed; not measured live** | final half, 40 q x 2: **80 vs 54** of 80 (rule and reader), +26 / -0, p 1.5e-08 (RTX 4070 SUPER) [^py4] |
| **MIP-Syntax** | a tool call or JSON block that would not parse | **closed for now (parked), developer 2026-12-06**: beds built and control's first pass read: **no room** on any of the 15 sets measured (fewer than the 5 questions with a parse break the reach rule asks), so no arm is run; the developer's reading, the expected reason and not a measured claim on other models: modern models, trained heavily on tool calls, leave very little or almost no room to intervene here | BFCL 291 q x 2 and SY7's 12 sets (BFCL live and parallel, JSONSchemaBench) 332 q x 2: at most 3 q with a break on any set (RTX 5060 Ti) [^syntax] |

**What the results say, per module.**

- **Tools.** The model calls the row's tools natively (`lookup`, `calc`, answered by `tools/igc/tool_dispatch.py`); with tools
  offered, control is already right on 232 of 240 answers of the arm half, and most of its misses are answers that repeat a call
  until they are cut (a tool livelock: 6 of the 8). MIP reads the livelock and the answer close of MIP-Antiloop ends it, so the model answers. On
  the final half's misses (18 q x 8 seeds) the arm leads +20 / -2 by the rule (p 6.1e-05) and +20 / -1 by the reader (p 1.0e-05),
  stuck 0 against 55; on the fresh set's misses (12 q x 8 seeds) +12 / -0 by the rule (p 0.00024) and +10 / -0 by the reader
  (p 0.00098), stuck 0 against 22; on 40 fresh questions control got right twice, x 8 seeds, the arm is right on 320 of 320
  against 315 (rule) and 316 (reader), 0 right answers turned wrong. Pairs on the 8-seed stages are read on seeds 2-7 (seeds 0-1
  reuse the whole bed's). On the fresh set's whole bed the arm's answers are 383 guided by software (the value came from a tool
  reply) and 97 the model's own.
- **Search.** At the moment the model hesitates on a name (read from the token probabilities), MIP steps back to before the
  name and steers a fact into the thinking in the model's own voice; the model writes the answer. Measured with an oracle fact
  source (a sentence of a frozen English Wikipedia store that names the question's subject and holds the answer), so it measures
  the insertion given a right fact; the questions are those where control hesitated and the subject's own article holds the
  fact. Every step run so far passed: on the arm half live, 17 vs 7 of 84 by the rule (+10 / -0, p 0.001; reader
  +12 / -1, p 0.0017; RTX 5060 Ti); on the held-out check side, 17 vs 1 pairs of 74 answers by the rule (p 7.2e-05; reader
  14 vs 2, p 0.0021; RTX 4070 SUPER); on the final half, 27 vs 9 of 166 (+19 / -1, p 2.0e-05); on a fresh set nobody had read, the table's row. On the fresh set 123 facts were steered (71 q),
  every one holding the gold, 115 of them (69 q) applied; the arm's answers are 30 guided by software (retrieved) and 170 the model's own, none written by
  software; tokens kept 925,197 against 945,840 (-2.2 %, most of the difference on pairs with no act, path noise), tokens generated
  1,503,515 against 1,406,185 (+6.9 %: the step back's cut is written again).
- **Python mini-sandbox.** Every question of this bed is one fixed computation (what a given program prints), so it measures
  software answering: the box runs the question's program twice under two hash seeds, and the answer is written by software
  when they agree. On the final half the model alone stuck on 15 of 80 answers; the box wrote 80 right answers, 0 wrong.
- **Syntax.** On BFCL every tool call the 4B wrote came after `</think>`; of the 710 calls on SY7's BFCL sets none broke the
  call's format and 7 (4 questions) broke the tool's schema; on JSONSchemaBench no reply failed to parse and the schema broke
  in at most 3 questions on any set. Ruling 14 (ban, after `</think>`, only
  the tokens that would make a structure unparseable) is ruled allowed and not yet run live: its ban is built against a test
  server only, and the JSON side needs a schema-bound grammar first; it waits for a bed where the model breaks structure often
  enough to measure. **MIP-Syntax is closed for now (parked, not cancelled; developer, 2026-12-06):** the developer's reading, the
  expected reason and not a measured claim on other models, is that modern models, trained heavily on tool calls, leave very little
  or almost no room to intervene here; the ban stays built for a model that does write unparseable calls.

**The mini-sandbox's PY4e** (after `</think>`, the tokens of a value the box proved false are banned where the reply writes the
answer; never forced, never inserted; ruling 15) **stopped under its rule on the final half's fork stage** (4B NVFP4 W4A8 ·
llama.cpp+MIP · PC layer, RTX 5060 Ti): 2 answers closed with the answer cue on a value proved false, the model writing a tuple
without its parentheses, a form the ban's spellings do not hold. Every other stop condition held. PY4f answers it: the ban's membership
test is the scorer's own reading; built, its replay gates met and its read rules committed, not measured live; until then PY4e has
no result. The paired counts are kept as data in
`results/modules-1205/py4e-final-fork.json`.

## What MIP is, and where it stands

**The principle: the LLM reasons; software computes and handles the rest, the two merged at the deepest level they can work
together.** An LLM can reason but can reason wrongly; software cannot think for itself, but what it computes is exact and comes
out the same every time. MIP joins the two inside the decoding so that each covers the other's weak point, in both directions:
the model gives software the question put into symbols, the choice of what to compute, a program, a candidate; software gives
the model a value, a verdict (true, false with its reason, or unknown), a memory of what was verified that never changes, and the
moment to act. Software acts in the token stream while the model thinks: a value steered at `=`, a false line stepped back with
its reason, a verified candidate that closes the thinking, a loop ended, a block opened at the moment it pays. What software can
do at once, software does: a question that is one fixed computation it reads exactly may be answered by software directly, and a
value the model reached and software verified exactly may be written as the answer; software acts only on an exact reading or an
exact check, never on "unknown". The result that counts is the merged system's (model + MIP) against the plain model; every answer
records which part did what (the model's own, guided by software, written by software), as data on who did what.
**Every intervention reads as the model's own thinking** (first person or plain mathematics, in the notation of the answer in
hand), never as advice, an instruction or a tag from outside, and **no hints at all**: they were measured to draw re-checks.
Nothing is tuned to a test set: a mechanism is built from the case's mathematical statement and measured on rows it was not built
from. **Deep, and still for every model:** it works on a model with no training of its own, reads what depends on the model
(tokenizer, chat template, thinking marks) from the model's own data, and plugs into an engine through one token channel (tokens
in; force, ban and bias out), with no second model.

**How it is tested.** For each point MIP means to fix: a first pass of the plain model finds where it falls short; every
question is split by a hash fixed before anything is read (one half for the arms, one kept for the final); each mechanism runs
where its reference still fails at that point, paired with it on the same card, rows and seeds, and one with no room there is
measured apart on a set chosen for its point; a mechanism that turns right answers wrong is stopped, one that leads beyond
noise (one-sided sign test p < 0.05, by the rule and by an API reader) is kept; the best configuration is chosen from the arm
half and confirmed on the final half and on a fresh set nobody has read.

The name echoes MCP on purpose: the two put software beside a model from opposite sides.

| | MCP (Model Context Protocol) | MIP (Model Integrated Protocol) |
|---|---|---|
| Where the software sits | outside the engine, behind a tool server | inside the inference engine, beside the decode loop |
| Who starts it | the model, by writing a tool call | the engine, which hands MIP the tokens as they are written; the model calls nothing |
| How a result arrives | a tool result added to the context, then the model goes on | steered into the token stream while the model writes: a value after `=`, the close of a loop |

**How it is built.** MIP sits between the engine and the software connected to it. Its core collects everything that software
needs to act accurately: the tokens as they are written, the question, the state of the answer (where a calculation is, whether
it is looping), and, inside an engine, the MoE router. The connected software acts on it, and MIP puts the
result back into the stream. An engine that takes MIP becomes an adaptive inference engine: its decoding responds to what the
model is writing.

| Layer | What it does | Catalog |
|---|---|---|
| Collect (MIP's core) | the `=` stop and expression reader, the question reader, the repeat check, and, inside an engine only, the router | [Detection](docs/detect.md) |
| Decide (MIP's core) | which connected software acts now, or none: by the situation, and silent when unsure. **Built so far:** an arbiter (`tools/igc/stream_detect.py`) takes one act per step, in a fixed order (a verified value written, a step back on a path proved false, a steered value, a loop close); deciding by the situation is the plan | [plan](docs/plans/2026-11-10-decide-layer-design.md) |
| Connected software | **MIP MathBackend** computes exact values (the CUDAMathBackend is the main computer, the Python MathBackend its reference); **MIP Sandbox** runs the coding side's blocks; **MIP Antiloop** ends loops | [Compute](docs/compute.md) · [Sandbox](docs/sandbox.md) · [Anti-loop](docs/antiloop.md) |
| Put back | through the token channel: the General Style value after `=` steered as tokens, a block's printed output, the close of a loop | [Inject](docs/inject.md) |

**The aim:** an engine that intervenes by the situation, with judgment: the right component at the right moment, and nothing when nothing helps. It is measured per touch by three questions: was the value right, was the touch needed, did it help.

- **The end goal: a module any inference engine can plug in** (llama.cpp, vLLM, Strata-xeno and others). Each engine's own
  developers write the calls into it. The protocol is the contract between the engine and the module: what the engine hands
  over, what MIP may answer (nothing, text to put, a close), how fast it must answer, and the state it keeps per request. Scope,
  in order: mathematics first, then coding, then other kinds of software that act on decoding directly.
- **Where it stands (2026-12-05): research.** Mathematics and the anti-loop are settled in `stack`; Tools, Search and the Python
  mini-sandbox have each passed a mechanism and are being confirmed ([Modules](#modules-where-each-stands-2026-12-05)). The
  methods still change from round to round, so there is no protocol spec and no module yet. Every round's numbers come from the reference harness `tools/igc/tir4b.py`, which keeps MIP's logic **outside** the
  engine. On the PC layer it drives llama-server built with the MIP token channel ([design](docs/plans/2026-11-12-mip-token-channel-design.md)):
  the engine hands MIP every token, and MIP forces, bans or biases the tokens of the values it computes. On vLLM (the A100 rounds)
  it stops and resumes the request at each put. The engine code in Strata-xeno (`include/strata/core/igc_*.hpp`) is the first trial
  inside an engine and is still tied to that engine.
- **Two sides, one rule: on Math and the Sandbox the model makes no tool call.** On the mathematics side MIP reads the `=` and puts the exact value, and
  the loop closers end loops. On the coding side is the [sandbox](docs/sandbox.md): the model writes a short program as part of
  its reasoning (or the engine opens the block for it), MIP runs it in an isolation box and puts the printed output back into the
  thinking. Writing code is the model's reasoning, not a call: there is no tool call and no turn round trip. Only the
  [tool route](#tool-route-hard-reasoning-sets) (`run_python`) is a real tool call; it is measured as a comparison, not as MIP.
  MIP-Tools is the side where the model's own native tool calls are answered (`tools/igc/tool_dispatch.py`) and MIP acts on
  what the stream shows around them, such as a call repeated without end.
- **Two ways in.** **Native MIP:** the internal tools (MIP Antiloop, MIP MathBackend, MIP Sandbox) act inside the engine and put
  their result into the stream at once, while the model generates. **MIP Adapter:** external tools (MCP servers) that MIP calls
  itself, with no call decoded by the model; MIP's core picks the tool and its arguments from what it collected, and the result
  enters the stream as a Native put does. *Built so far:* the Adapter reaches MCP servers only from a block the model writes
  (`mcp.<server>.<tool>(...)`, [sandbox](docs/sandbox.md#mip-adapter-mcp-tools-from-a-block)), so the model still decodes the call; a call with no decode needs the decide
  layer above.

## Best config

**The best config is `stack`** (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**: Qwen3.5-4B NVFP4 as W4A8 on llama-server built with the
token channel, RTX 5060 Ti and RTX 4070 SUPER, both arms of a pair on one card; T 0.6, 2 seeds, 262,144-token context). It was
chosen on the arm half of every set only: against control it wins (+21 / -0 on 50 MATH-500 level 3-4 questions, +9 / -0 on 46
DeepMind questions, rule and reader), and neither candidate added to it beat it, so nothing was added. It is then confirmed on
every final half and on a fresh set ([Results](#results)).

| Part | Flags | What it does in the thinking |
|---|---|---|
| **Exact values (General Style)** | `--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress --think-only` | The exact value after `=`, in the thinking only; the model's next digit cannot glue onto it; a trial division by prime after prime is let run |
| **The question's own computation** | `--question-line --question-quote --letter-count` | A question that is one computation gets `expr = value` at the start of the thinking; the question's own words come back once where the model's copy reads to another value; a string's letter counts where the question asks about its letters |
| **Values no step can hold whole** | `--approx-put --long-value --repetend` | After `\approx`, the value to 10 significant digits; an exact value too long for a step, cut and marked `...`; a repeating decimal in its repeating notation |
| **Lines checked as they are written** | `--closed-equation --algorithm-track` | A closed equation false under every reading is stepped back to its slip and the right number steered; a trial division's fact (the factorization) steered once, and the next number of a Euclid or long-division step |
| **Steering only where needed** | `--steer-needed` | A value whose first token is already the model's top choice is left to the model |
| **Loop closers** | `--loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768 --answer-rewind 2` | The closers of [Loop rows on the A100](#loop-rows-on-the-a100); a loop in the answer is cut out and drawn again, up to twice |
| **On every arm, control included** | `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score` | The token channel and the readers, recording only where no acting flag is set |

The flags come from one source, `scripts/colab/smoke_l4.py` (`BEST_STACK`, `PILOT_RECORD_ONLY`); `scripts/pc/pc_compare.sh` runs
an arm and its reference on one server, the same rows and seeds. In `stack` the model writes every final answer itself.
**Confirmed 2026-12-01: `stack` stays the best config.** `stack` + `--closing-line` + `--relation-put` (the two mechanisms that each led `stack` on the arm half[^w5]) was read once against `stack` on 84 new final-half `div_big` questions x 2 seeds: rule +6 / -6, reader +5 / -5 (149 / 168 and 160 / 168 for both), so it does not pass; tokens x0.945 (95 % 0.78-1.17, the same within noise; `stack` had 8 answers past 50,000 tokens, the candidate 3). On the fresh set fresh-1201 (50 questions never seen, 2 seeds) both are 100 / 100 with no pair apart, so nothing was turned wrong. Record `results/bed4/confirm-1201/confirm-read.json`.

## Results

**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer.** Every question was split by sha256 of its id before anything was read: an arm half,
on which the best config was chosen, and a final half kept for the confirmation. A pair is one question and seed, both arms on
one card. Pass: a lead of at least 2 and a one-sided sign test p < 0.05 under the rule and the API reader both; stop: more right
answers turned wrong than fixed. Records: [`results/bed4/live/`](results/bed4/live/); setup: [benchmarks](docs/benchmarks.md#bed-4-each-mechanism-at-its-point-and-the-best-config-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-11-2930).

| Confirmation of `stack` against control | Card | Questions | Control right (rule / reader) | `stack` right (rule / reader) | `stack` only / control only (reader) | p (reader) |
|---|---|---|---|---|---|---|
| **Fresh set fresh-1127** (never seen: 20 MATH-500 L1-4, 40 DeepMind) [^fresh] | RTX 4070 SUPER | 60 | 108 / 109 of 120 | **118 / 120 of 120** | **+11 / -0** (rule +11 / -1) | **0.0005** |
| Final half: MATH-500 L3-4 + DeepMind surds and sequences [^half] | RTX 4070 SUPER | 60 | 91 / 97 of 120 | **111 / 117 of 120** | **+20 / -0** | < 0.0001 |
| Final half: DeepMind `mul_div_longer` [^half] | RTX 4070 SUPER | 23 | 35 / 35 of 46 | **44 / 44 of 46** | **+10 / -1** | 0.006 |
| Final half: DeepMind `gcd_composed` + `div_remainder_composed` [^half] | RTX 4070 SUPER | 30 | 54 / 54 of 60 | **60 / 60 of 60** | **+6 / -0** | 0.016 |
| Final half: DeepMind `linear_1d` + `mixed_longer` [^half] | RTX 5060 Ti | 54 | 99 / 99 of 108 | **107 / 107 of 108** | **+9 / -1** | 0.011 |

By answer class, `stack` on the fresh set: 99 of 120 answers guided by software (the model wrote the answer, its value was steered
in the thinking), 21 the model's own, 0 written by software; every answer ends in a stop.[^tok]


| Earlier measurement on the PC layer | Build | Result |
|---|---|---|
| Frozen set frozen9 (8 DeepMind modules x 10 + MATH-500 level 5 x 40, 2 seeds = 240 pairs): General Style + the closers against control | 4B NVFP4 W4A8 · llama.cpp · PC layer | **215 vs 161** right by the rule (**216 vs 161** by the API reader); General alone right 59, control alone 5, p = 9e-13; tokens 3.45 M vs 3.42 M [^r9] |

## Arithmetic mode: 95 % fewer tokens

| Metric (DeepMind 160; 4B bf16 GGUF · llama.cpp · 5060 Ti; `--no-think`, greedy) | Plain model | Arithmetic mode |
|---|---|---|
| Right | 120 / 160 | **157 / 160 (+38 gained, -1 lost)** |
| Tokens, all answers | 261,731 | **12,062 (0.046x)** |
| Median tokens per answer | 1,191 | **38** |
| Median seconds per answer | 61 | **8 (-85%)** [^time-a] |
| Matched right answers (117 right in both arms) | 1.00x tokens / 1.00x time | **0.042x tokens (-96%) / 0.15x seconds (-85%)** [^cap] |

| Kind (40 questions each) | Right, plain -> MIP | Tokens with MIP / without |
|---|---|---|
| Big multiplication | 21 -> **40** | **0.018** |
| Big addition and subtraction | 33 -> **39** | 0.044 |
| Long multiply-divide chains | 35 -> **40** | 0.047 |
| Big division | 29 -> **37** | 0.072 |

| Step | Flags | What software does |
|---|---|---|
| **1. The whole step** | `--whole-hint --whole-plain` | Opens by asking for the whole calculation as one plain expression in the question's order; computes it exactly (sign and uneven quotient included). |
| **2. Question's own computation** | `--question-value` | Reads the computation directly from the question in symbols or words (`less than`, `take away`, `product of`...). Parses **160 / 160** exactly, catching any number the model copies wrong. |
| **3. The hand-off** | `--hand-off` | Cuts any line that only restates software's value and leads the model to `So the final answer is \boxed{` so the model writes the final answer. |

```sh
python tools/igc/tir4b.py run --model <Qwen3.5-4B> --server http://127.0.0.1:8099 --rows dm-rows.jsonl --no-think --greedy \
  --system "Do every arithmetic step exactly." --inline-calc --inline-plain --whole-hint --whole-plain --question-value --hand-off
```

## On the target model: Qwen3.8-Flash-Next in Strata

| Set (Flash-Next IQ2_XS · Strata-xeno · this PC: Qwen3.8-Flash-Next, Gyro-M Swift 1.5 IQ2_XS, greedy, thinking on, `--igc-result-bridge --igc-inline-exec`) | Right, MIP on / off | Tokens per answer, on / off | Time per answer, on / off |
|---|---|---|---|
| **5-digit multiplication** (40, two rounds each, ABBA) | 39, 39 / 40, 39 | **137, 142 / 491, 522 (-72 %)** | **2.80, 2.82 / 6.25, 6.61 s (-56 %)** |
| **Word problems with long numbers** (48) | 48 / 48 | **249 / 457 (-46 %)** | **4.21 / 6.58 s (-36 %)** |
| **3-digit multiplication** (40, ABBA) | 40 / 40 | **74, 72 / 118, 120 (-39 %)** | — |
| **GSM-Hard** (first 200 positive-integer cases) | 177 / 178 | **571 / 731 (-22 %)** | **decode 1,942 / 2,363 s total (-18 %)** |
| **MATH-500 integer answers** (60, ABBA) | 58, 58 / 58, 57 | **854, 874 / 1,035, 1,085 (-18 %)** | **15.7, 15.3 / 16.6, 17.5 s (-8 %)** |
| **Two-digit `+ - x`**, one call at answer start (120) | 120 / 120 | 14.0 / 35.4, 13.1 / 32.9, 16.4 / 54.8 | 0.91 / 0.98, 0.79 / 0.85, 0.88 / 1.12 s |
| **BigBench 3- and 5-digit arithmetic** (240) | 240 / 240 | **146 / 485** (on 5-digit mult) | — |

Strata's engine reads `A op B =` as the model writes it and injects the exact value directly inside the decode loop: accuracy holds steady while manual digit calculation disappears (the larger the numbers, the larger the cut). [^flash]

## Tool route: hard reasoning sets

| Set (Flash-Next IQ2_XS · Strata-xeno · A100; T 0.6, rule + API reader) | Right, without / with tool | Tokens with / without tool |
|---|---|---|
| **SuperGPQA, calculation questions** (29) | 11 / 10 | **0.71 (-29 %)** |
| **GPQA** (13) | 12 / 11 | **0.73 (-27 %)** |
| **MATH, long problems** (22) | 21 / 21 | **0.81 (-19 %)** (167,743 -> 135,772) |

The tool route (a callable `run_python` and its prompt line) saves **~30% tokens** on hard reasoning sets at the same accuracy (within 1 answer per set). [^tool]

## Loop rows on the A100

The anti-loop closers, measured on the A100 (**4B bf16 · vLLM · A100**) on the 24 questions any arm of the round ended `stuck`.
They are part of `stack` ([Best config](#best-config)).

| Part (Qwen3.5-4B, bf16, vLLM 0.33, Colab A100 80 GB, T 0.6, top-p 0.95, top-k 20, 262,144-token context) | Flags | Role in CoT Reasoning (`thinking` on) |
|---|---|---|
| **Inline values (General Style)** | `--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress` | Exact inline values after `=`, prevents digit gluing, and guards prime-trial progress |
| **A: loop close** | `--loop-close` | Puts `</think>` on a thinking loop so the model writes its answer |
| **B: answer close** | `--answer-close` | Cuts answer-stage loops to 1 round and cues `The final answer is $\boxed{` |
| **V7: early cycle** | `--early-cycle` | Puts `</think>` early on short exact cycles at line ends |
| **Shape cap** | `--shape-cap 1024` | Masks digit runs to close 1,024-round structural cycles with changing number lengths |
| **Cover cap** | `--cover-cap 32768` [^cover] | Closes irregular loops when 97% of the last 32,768 tokens repeat 12-token stretches from the 2,048 before |

```sh
python tools/igc/tir4b.py run --model <Qwen3.5-4B> --rows rows.jsonl --samples 2 --seed 1 --ids --out out/arm \
  --inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress \
  --loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768
```

| Arm (24 looping questions × 2 samples = 48 answers; rule + API reader + manual review) | Arithmetic (17 Qs / 34 runs) | MATH L5 (7 Qs / 14 runs) | All (48 runs) | No answer |
|---|---|---|---|---|
| Plain model | 20 / 34 | 7 / 14 | 27 / 48 | 21 |
| Inline values only | 17 / 34 | 8 / 14 | 25 / 48 | 23 |
| **Inline values + closers A, B, V7** [^r7] | **27 / 34** | **10 / 14** | **37 / 48 (+10)** | **1 (-20)** |
| **3 hardest questions with `shape-cap`** | — | — | **8 / 12** | **1** ran to the context end [^shape8] [^pairing] |

## Tokens

| Metric (4B bf16 · vLLM · A100, the loop rows above) | Plain model / Without closers | With the closers | Impact |
|---|---|---|---|
| **MATH Level 5 median tokens** (right answers) | 15,260 | **9,090** | **40 % shorter** right answers |
| **Long-division loops** (`shape-cap`) | > 200,000 (to context end) | **55,000** | Stops runaway long division early |
| **Loops running past 150k tokens** (`cover-cap`, replay) | 150,000 – 262,144 | **40,000 – 114,000** | Stops 12 of 13 in replay, well before the context limit [^cover] |
| **Previously unanswered runs** | 21 with no answer | **1 with no answer** | **20 answers that had no answer now finish** [^tokens] |

## Ordinary math

| Kind of question (4B bf16 · vLLM · A100; 120 ordinary questions × 2 samples, matched right pairs, same seed) | Pairs | Tokens with MIP / without | Token cut |
|---|---|---|---|
| **Polynomial evaluation** | 17 | **0.67** | **-33 %** |
| **Surds** | 3 | **0.71** | **-29 %** |
| **Unit conversion** | 18 | **0.89** | **-11 %** |
| **Sequences** | 12 | **0.89** | **-11 %** |
| **Big divisions** | 8 | **0.96** | **-4 %** |
| **Division with remainder** | 18 | **0.97** | **-3 %** |

Only answers right in both arms are counted, isolating pure token savings on the exact same right answer. [^ordinary]

## Seeing a calculation coming

| Signal (46 traces of 4B bf16 · vLLM · A100, 1.16 M tokens, read by 4B bf16 · HF transformers and Qwen3.6-35B-A3B; 3 folds by trace, alarms at 1 % of positions) | Calculation start seen **2 tokens ahead** (3,176 places) | Re-check start seen ahead (4,419 places, next-token mass) |
|---|---|---|
| **The MoE router of Qwen3.6** *(costs nothing)* | **83 %** (2,639) | — |
| **The text alone** | 53 % (1,690) | — |

The router lets MIP see a calculation coming before `=` arrives. [^detect]

## Detection points

The detection points work together, each covering another's blind spot: text readers see what is written, the drafter's draft
and the MoE router see what is coming. Not used live yet: the drafter's draft as a reading, and the MoE router, which comes with
the move to Qwen3.6-35B-A3B ([detection](docs/detect.md)).

| # | Where MIP reads | When | What it may do |
|---|---|---|---|
| **1** | **The token `=`** | At each `=`, before the model's next token (through the token channel; on vLLM the request stops there) | Put or steer the exact value (in `stack`, in the thinking only: nothing after `</think>`) |
| **2** | **Token after a digit-ending put** (and trailing `.`) | 1 token | Hold digit tokens down so the model's next digit cannot glue onto the put (`--no-digit-join`) |
| **3** | **Every line end in thinking** | As tokens arrive | **V7:** Close thinking on a short exact cycle |
| **4** | **Thinking since last close, or whole answer** | Every 1,024 tokens and at each request end | Repeat check, `shape-cap`, and `cover-cap`: close thinking (**A**) or answer (**B**) |
| **5** | **Answer after B's cue** | To a line end or 64 tokens | Read one value and end the answer |

## How a value is put

| Step | Stage | Mechanism |
|---|---|---|
| **1** | **Read expression** | Cuts text before `=` to the longest arithmetic expression ending there (`tools/igc/mathexpr.py`: ASCII, LaTeX at any depth, Unicode; `unified_detect`: `\gcd(12, 18)`, `\binom{7}{3}`). |
| **2** | **Compute** | `MathBackend` computes the exact result. |
| **3** | **Format & check** | Spells the value in **General Style** and checks against refusals ([Staying out of the way](#staying-out-of-the-way)). |
| **4** | **Put** | Through the token channel the value's tokens are steered at that point (only where the model's own top token is not already the value, `--steer-needed`); on vLLM ` value` is appended as plain text and decoding resumes. If any step refuses, nothing is put and the model writes its own value. |

| The model wrote | Put (General Style) | Why this form is true under every reading of `=` |
|---|---|---|
| `12 \times 7 =` | `84` | An integer as itself |
| `9/2 =` | `4.5` | A terminating decimal, as the model spells it |
| `6/26 =` | `3/13` | A quotient that reduces: lowest terms are the natural step |
| `34 \div 4 =` (in long division) | `8 \text{ rem } 2` | True both as a quotient and as a division step |
| `1302 / 9 =` (in decimal work) | `144.6666...` | Cut and marked with `...`, never a false equality |
| `7^5 =` (in work mod 11) | The residue | Used only when the model's own last `=` there linked a value to its residue |

## Loops it prevents

Loops are of several kinds, and each kind needs its own handling, not one closer for all ([decide layer](docs/plans/2026-11-10-decide-layer-design.md)).
The table lists the detectors by the shape of the loop; what the model is repeating (a true equation, a doubt about the question,
a form choice, a factor search, a token run, a contradiction) decides what is put before a close, and whether to close at all.

| Loop | Example | Caught by |
|---|---|---|
| **An exact cycle** | The same re-check paragraph again and again | **Repeat check** (20 rounds, 8 past 512 tokens); **V7** sooner (6 rounds, 3 past 512, spanning 500+ tokens) |
| **Counting** | `check 101. No. check 102. No.` | **Counting check** (digits masked); `--guard-progress` lets it go when nearly every round is new (trial division by prime after prime) |
| **A line that keeps coming back** | `So the answer is 24?` between other lines | **Line-back check** |
| **A cycle whose numbers change length** | `$31090 / 10943 = 2.84...$ (Digit 5244: 2)` | **Shape cap:** each digit run read as one token, an exact cycle of **1,024 rounds** |
| **A cycle with odd rounds in it** | Long division where each zero digit makes a shorter round | **Cover cap:** **97 %** of the last 32,768 tokens repeat a 12-token stretch seen in the 2,048 before |
| **Doubt carried into the answer** | `-5511170.918918...` without end, or recounting `19+1` | **Closer B:** cuts cycle to 1 round, puts `The final answer is $\boxed{`, reads 1 value (<= 64 tokens) |
| **Same value put again and again** | `= 15/13 = 15/13 = ...` | **3rd put in a row** of one expression is left to the model |
| **Thinking loop recovery (Closer A)** | Any loop inside `<think>` | **Closer A** puts `</think>` so the model answers from existing work (**13 of 21** closed loops then answered right) |

## MathBackend

| Aspect | Specification | Verification & Performance |
|---|---|---|
| **387 operations in 6 modules** (`tools/igc/mathbackend/`) | `numbers` 100 (gcd, lcm, phi, mod inverse, digits, divisors, primes) · `geometry` 86 · `algebra` 70 · `counting` 70 (C, P, Catalan, derangements) · `search` 43 · `symbolic` 18 | Registry of exact symbolic & numeric operations |
| **Exact only** | Python stdlib `Fraction` (rationals), `Surd` (`p + q*sqrt(d)`), `Decimal` (when decimal requested) | Zero floating point; inexact roots or powers are refused, never rounded |
| **Bounded** | Each operation declares `@op(name, kind, bound=...)` | Past its bound or domain, raises `NotCovered` or `BadInput` -> no put, zero guessing |
| **Checked against independent libraries** | `sim_*.py` compares every op against `SymPy`, `mpmath`, or `NetworkX` (`tools/test_mathbackend_*.py`) | **387 / 387 operations · 31,064 cases · 0 disagreements** |
| **Fast on CPU** | **0.18 ms per `=`** | Matches what the model went on to write in **3,896 places** on 6 unseen arms (most differences are model slips that software got right) |
| **Strata's CUDA executors** (in the engine; separate from MathBackend) | Integer `+ - ×` **0.066 – 0.093 ms** median per call | Byte-exact: **1,271 / 1,271** integer cases (`//`, `mod`, `gcd`, `pow`) and **1,403 / 1,403** rational/decimal cases (`0.1 + 0.2 -> 3/10`) [^cuda] |

## Staying out of the way

| Guardrail | Rule | Measured Behavior |
|---|---|---|
| **Strict trigger** | Only after a model-written `=`, only on exact arithmetic (skips symbols, words, mixed numbers `2\frac{1}{3}`, inexact roots, oversized numbers) | Put values at **19,546 of 19,636** readable `=` across 120 questions (4B bf16 · vLLM · A100); no other text touched |
| **Semantic refusals** (when literal value != model intent) | No put on: standalone numbers (`m=4,512=8*64`), no-op repeats, partial operands still being written, subtraction borrowing columns (`0-9 = 1`), coin counts, redefined operators (`a * b = a - b`), congruences without modulus, or 3rd consecutive repeat | Never overwrites non-standard or partial notation |
| **Loop thresholds above all right answers** | `shape-cap`: right answers reach **805 rounds** (cap is **1,024**) · `cover-cap`: right answers reach **0.92** (cap is **0.97**) | Every closer passed the replay of the stored A100 traces before its A100 run: no act on a right answer, or every act read and understood, and **0 requests refused by vLLM** [^lost] |
| **In the model's own voice, no hints** | A put is plain mathematics on the page, never an instruction, advice or a tag; a close only hands `</think>` or the final-answer cue; software writes a final answer only on an exact reading or an exact check, and every answer records its class | In `stack` the model writes every final answer itself: on the fresh set 99 of 120 answers guided by software, 21 its own, 0 written by software |

## No fine-tuning

| Feature | Detail |
|---|---|
| **Zero weight changes** | Reads the token stream and steers tokens through the channel (force, ban, bias); uses the plain checkpoint with its model-card sampling; a LoRA would be a profile option, reported apart |
| **Tokenizer-agnostic** | Reads digit tokens, `=`, line-end tokens and the thinking marks from the model's own tokenizer and chat template, never by model name, so the mechanisms run on another model's tokenizer; the loop thresholds were set from Qwen3.5-4B traces and are checked again on each new model |

## Accuracy audit

| Check (`scripts/fail_audit.py`, `scripts/put_reject.py`) | Result | How it is counted |
|---|---|---|
| **Wrong values put, frozen test set** | **0 of 41,176** puts | 1,526 stored traces set aside before General Style was written; puts at **94.4 %** of readable `=` (30,194 / 31,996), matching the model's next value **31,621 of 32,812** times |
| **Digits glued onto a put** | **0** *(92 before `--no-digit-join`)* | Model's next token read as a continuation of the number across 17,485 puts (4B bf16 · vLLM · A100) |
| **Wrong values put (live A100)** | **0 of 39,046** puts | Every put re-computed by Python's `Fraction` on a normalized copy, independent of MIP's reader (4B bf16 · vLLM · A100) [^recheck] |
| **Wrong values steered (live PC layer, bed 4)** | **0**: gate 3 passes on every arm of every run | Every steered value checked is right (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) |
| **The model doubting a value** | **4.1 %** (software's) vs. **15.2 %** (model's own) | Doubt words (`wait`, `no,`, `wrong`, `actually`, `let me recheck`) within the next 40 tokens (inspected cases are doubts of a right value) |
| **Loop close: tokens per right answer** | **-35 %** (30,180 -> 19,570) | Loop rows in the same round, with and without Closer A (4B bf16 · vLLM · A100) |
| **V7 on right answers (replay)** | **0 of 915** | Replay of stored 4B bf16 · vLLM · A100 traces; catches **212 of 243** loops sooner, **624k tokens** earlier |
| **Cover cap on right answers (replay)** | **0 of 1,078** | All stored A100 traces replayed; stops **12 of 13** loops past 150k tokens (the 13th at 58k when fed directly) [^cover] |
| **Answers turned right** | **14** | Answer-by-answer against the inline-only arm of the same round (4B bf16 · vLLM · A100) [^lost] |

## Next

| Item | Target |
|---|---|
| **Search's live retriever** | The steered fact at the hesitation mark is confirmed on the final half and on a fresh set with oracle facts; next the live retriever, which must select the subject's article and sentence with no wrong fact before it replaces the oracle |
| **PY4e, the value proven false banned in the reply** (the final half's fork stage stopped under its rule: 2 answer closes on a value proved false, a form the ban's spellings lack; PY4f, the ban reading as the scorer reads, is built, its replay gates met and its read rules committed, not measured live) | Measured on unread final-half questions of the mini-sandbox bed, under ruling 15 (ban only, never force or insert; a right answer turned wrong stops it) |
| **Tools: open the call, trust the result** | Built, not measured: opening the call in the token stream, the call's fixed parts filled by software; measured where control leaves room for them |
| **Syntax on a bed with room** | Closed for now (parked, developer 2026-12-06); ruling 14's ban after `</think>` waits for a set where the model breaks a call or JSON structure in at least 5 questions |
| **One Colab session for every ready module** | Once the NVFP4 work is finished: every ready module in one session, on the card chosen by calculation |
| **Head-to-head baselines** | Published training-free methods as labelled comparison arms beside `stack` and control, on the same rows, seeds and card: an early exit on the model's own confidence, a suppression of re-check words (a comparison arm only), and a Python tool-integrated loop; each rule written from its paper first |
| **Other models and builds** | After the 4B is settled (AGENTS.md, order of models): **Qwen3.6-35B-A3B** (with its MoE router live), **Qwen3.8-Flash-Next**, other families and a larger or unquantized Qwen; the best config on bf16 (**4B bf16 · vLLM · A100**) is not run yet |
| **Beyond the mini-sandbox** | The whole-project, multi-language Sandbox (a later phase); the MCP Adapter run with an engine; the protocol and the plug-in module once the methods stop changing |

## Repo

| Path | What it holds |
|---|---|
| `tools/igc/tir4b.py` | Harness, the reference outside the engine: runs the model in vLLM or `llama-server` (with the token channel), inline values, arithmetic mode, and every closer (`--execute/--box` requires Strata-xeno on `PYTHONPATH`) |
| `tools/igc/sim_replay.py` | Replays stored traces with a mechanism added: where it acts, on how many cut answers, whether on a right one, and what vLLM would refuse |
| `tools/igc/mathbackend/`, `tools/igc/mathexpr.py` | Exact computation engine and expression reader |
| `tools/igc/question_read.py` | Reads the computation stated in a question |
| `tools/igc/answer_check.py` | API reader beside the deterministic rule (key stays local) |
| `tools/qwenputer/` | Native Qwenputer: computation compiled for the engine |
| `third_party/llama.cpp/mip-channel.patch` | The token channel for llama.cpp: the engine hands MIP each token, MIP answers with force, ban or bias |
| `scripts/` | Audits and replay gates behind all reported numbers; `scripts/pc/` runs and reads the PC layer's paired arms |
| [`docs/`](docs/INDEX.md) | The full catalog: every mechanism built or measured, by category (detection, inject, anti-loop, compute, sandbox; learned is cut and kept as a record), engine-only ones included, and every benchmark with its setup |
| `results/arithmetic-mode/` | The records behind the arithmetic-mode numbers (base and pc9) |
| `results/bed4/` | The records behind the best config and the mechanisms on the stack (bed 4) |
| `results/tools-b1/`, `results/modules-1201/`, `results/modules-1202/`, `results/modules-1205/` | The records behind the module results (Tools, Search, the Python mini-sandbox, Syntax): ids, counts and p only, no gold or answer text |
| `tools/igc/tool_dispatch.py`, `tools/igc/search_steer.py`, `tools/igc/code_check.py` | MIP-Tools' dispatcher, MIP-Search's steered fact, the mini-sandbox's box check, close, write and ban |
| [`docs/plans/2026-11-25-math-master-plan.md`](docs/plans/2026-11-25-math-master-plan.md) | The one list of the open work on the mathematics side (MIP-Math, MIP-Antiloop), in order |
| [`docs/plans/2026-12-02-modules-master-plan.md`](docs/plans/2026-12-02-modules-master-plan.md) | The one list of the open work on MIP-Search, MIP-Tools / MCP Adapter, MIP-Syntax and the Python mini-sandbox, in order |
| [`LICENSE`](LICENSE) | MIT |
| [`docs/ERRATA.md`](docs/ERRATA.md) | Claims in the issues that were later withdrawn, corrected, unconfirmed or superseded, each with the current reading |
| [`AGENTS.md`](AGENTS.md) | The research rules: simulate before the A100, the General Style without test tuning, full context, sampled runs, the API reader, how results are reported |
| [`docs/archive/`](docs/archive/README.md) | The 130 MIP / IGC / Qwenputer / sandbox plans and reports written in Strata-xeno, frozen as the record |
| [Strata-xeno](https://github.com/xenodeve/Strata-xeno) (`include/strata/core/igc_*.hpp`, `src/kernels/qwenputer.cu`) | The first MIP trial inside an engine, still tied to Strata's engine, not yet the plug-in module (`tools/test_igc_adapter_artifact.py` checks schema headers against `STRATA_ROOT`; pre-split issues mapped in #22) |

```sh
python -m unittest discover -s tools -p "test_*.py" -t .     # some skip without a GPU, a model or STRATA_ROOT
```

## Acknowledgements

This project is supported by NSTDA ThaiSC (NSTDA Supercomputer Center), which provides compute on the **LANTA supercomputer** under
a POC R&D project: *POC-High-Efficiency LLM Inference Architecture with Mid-Stream Token Intervention and Dynamic Tiered KV-Cache*
(project number `pc701123`, MIPDKV; 2026-12-14 to 2027-02-11).

[^antiloopsearch]: Search rows (PopQA and SimpleQA, chunks 00-07: 240 q x 2 seeds), MIP-Antiloop's acts alone (`smoke_l4.ANTILOOP`, no value put, every answer the model's own) against control's first pass F on the same rows and seeds, an earlier run. At 12 answers in flight runs do not repeat token for token on this build, so the totals are the headline; pairs where one side alone is right, as context: 37 (30 q) vs 1 by the rule (p 1.4e-10), 35 (29 q) vs 2 by the reader (p 5.1e-09); corrected 64 vs 33. F's 412 stuck answers were cut by the repeat check with no reply. Record `results/modules-1201/se2-antiloop.json`. Note, not a result: chunks 08-09, read apart (60 q x 2), 15 vs 9 by the rule, pairs 6 vs 0 (p 0.016), but 4 vs 1 by the reader (p 0.19), so they alone do not meet the pass rule.
[^tools]: Fresh set B1F: 240 generated questions (lookup 80, multi-step 60, calculation 50, no tool needed 50; 26 of them one fixed computation, all calculation), drawn by a new seed after the arm and final halves were used, 0 overlap. Control: the row's tools (`lookup`, `calc`), answered by `tools/igc/tool_dispatch.py`; the arm adds MIP-Antiloop's flags (`--guard-progress --loop-close --answer-close --answer-rewind 2 --early-cycle --shape-cap 1024 --cover-cap 32768`), whose checks read a tool livelock since the harness fix of 2026-12-03. All 12 gains are answers control left stuck; neither loss carries an act (path noise). Tokens 378,873 vs 310,259 (+22.1 %), almost all one arm answer in a long-period livelock (71,664 tokens vs 4,194 for control's stuck answer); without it 307,209 vs 306,065 (+0.4 %). Records `results/tools-b1/tlfresh-wholebed.json` (the whole bed, the misses and the trade-off), `results/tools-b1/tlfinal-confirm.json` (the final half), `results/tools-b1/tlgap-misses.json` (the arm half's misses: 9 q x 8 seeds, +12 / -0 by the rule, p 0.00024; +10 / -0 by the reader, p 0.00098). Note, not a result: over the arm half's whole bed (120 q x 2), where the room was those 9 q, the arm was 236 vs 231 by the rule, pairs 5 vs 1 corrected (p 0.109), not passed; hence the misses were measured apart (ERRATA MR-65, MR-66).
[^search]: Bed: PopQA and SimpleQA, every question hash-split (300 drawn per half). The questions are those where control's first pass hesitated before the guessed name (the mark read from the token probabilities, its threshold fixed on the tune side) and the subject's own article in the store holds the fact: on the fresh set (300 q drawn from the final half's pool less every id read before) 100 q (PopQA 97, SimpleQA 3), on the final half 83 q (PopQA 80, SimpleQA 3); each time both arms fresh on one card, run one after the other, the pass rule committed before any answer. Reference: MIP-Antiloop alone; the arm adds `--search-steer oracle`. The oracle fact is a sentence of a frozen English Wikipedia store (the 2023-11-01 dump) that names the subject and holds a gold alias; the relation is not checked by code. Fresh set: no stop (123 of 123 steered facts hold a gold alias; touched +23 / -3 by the rule, +23 / -2 by the reader; stuck 0 vs 0); PopQA carries every pair; SimpleQA's 3 q had no right answer in either arm; 30 answers guided by software (retrieved), 23 right by the rule; tokens kept -2.2 %. Final half: 27 vs 9 of 166 by the rule (+19 / -1, p 2.0e-05; reader 29 vs 11, +21 / -3, p 1.4e-04); PopQA alone passes (rule +16 / -1, p 0.00014; reader +18 / -3, p 0.00075); SimpleQA's 3 q are too few to pass alone (+3 / -0). Records `results/modules-1205/se3-fresh-pair.json`, `results/modules-1205/se3-final-pair.json`, `results/modules-1201/se3-check-oracle.json`, `results/modules-1201/se3-live-oracle.json`. Note, not a result: where the fact sits in another article, the live run did not pass (9 vs 7 of 52, pairs 3 vs 1, p 0.31); the live retriever's choice of article and sentence, read offline on 76 development questions against a gate of 0 wrong facts, has not met its gate (after its 2026-12-03 revisions 4 gold, 5 wrong, 67 declined; three more passes on 2026-12-05 did not meet it either), so Search runs on the oracle fact source.
[^py4]: Bed PY2: program-output questions (CRUXEval-O and generated, `py2gen`); every question is one fixed computation (what a given program prints), so the bed measures software answering, and every answer of the arm is written by software (sub-label software computation). Final half: 40 `py2gen` questions never read (CRUXEval's final half has no rows yet), control and `--code-answer` on one card; control's 15 stuck answers ended with no reply; control used 745,666 tokens. On the arm half (160 q x 2: 40 CRUXEval-O, 120 generated) the arm was right on 320 of 320 with 320 tokens in all, 0 wrong values written, against control's 226 in another run. Records `results/modules-1201/py4c-final-confirm.json`, `results/modules-1201/py4c-pass.json`. Note, not a result: (a), the model's stated output checked and a verified value closing the thinking, passed its fork test (10 of 28 stuck answers turned right, 0 of 390 right answers turned wrong) but not its live measurement on chunks 02-04 (178 vs 173 of 240, pairs 14 vs 9, p 0.20); (b), the box's value steered where the model writes the output, did not pass its fork test (4 vs 0, p 0.0625); PY4d, a final answer the box proves false sent back to the thinking, failed its fork test (1 vs 0 of 38).
[^syntax]: Control's first passes with `--syntax-count` (record only), RTX 5060 Ti. SY6: BFCL simple (python), multiple and parallel (Apache-2.0), 291 q x 2 = 582 answers, 873 calls; a call that breaks its format in at most 2 q (`results/modules-1202/sy6-bfcl-fp.json`, `sy6-bfcl-fp-followup.json`). SY7: BFCL parallel_multiple and four live sets, and seven JSONSchemaBench subsets, 332 q x 2 = 664 answers; the largest reach 3 q (live_multiple, Github_ultra) (`results/modules-1205/sy7-fp.json`). The reach rule was written before reading: per set, the distinct questions with JSON that does not parse, a schema broken, a call's format broken or a block left unclosed; fewer than 5 is no room. Stuck answers (40 of the 258 JSON answers, 30 q, held by the repeat check in the thinking) are counted apart, as MIP-Antiloop's point; two JSON sets would reach 5 only if every question with no finished answer counted.
[^freshtok]: Tokens on fresh-1127 (`scripts/pc/bed4_tokens.py`, record `results/bed4/live/fresh1127-tokens-stack-vs-control.json`): `stack` 800,468 against the plain model's 774,364 over 120 pairs (x1.034, 95 % 0.87-1.21; medians 4,123 and 4,211; more in 65 pairs, less in 55, p 0.41). Why: the 11 answers only `stack` got right took 31,180 fewer tokens (the plain model ran long on them before a wrong end); the 109 both got right took 57,284 more (median +296 a pair; `stack` closed 29 loops, the plain model none); one `stack` answer went past 50,000 tokens, none of the plain model's.
[^fresh]: fresh-1127: 60 questions drawn after every id seen before was excluded (20 MATH-500 levels 1-4, 40 DeepMind), split in two halves, each pair against its own half's fresh control on the RTX 4070 SUPER. A first run used row files whose DeepMind prompt line held a broken `\boxed` (40 of 60 questions); it is a disclosed record, not a result. Both halves ran again on repaired rows: half b had not been read (`stack` +4 / -0 by the reader; control left only 4 missed answers there, under the 5 a pass needs); half a had been read once under the fault, so its rerun repeats a measurement already seen (+7 / -0, p 0.008). The whole-set reading was fixed after half b was read and before the rerun of half a was read. The -1 by the rule is a reordered fraction the rule misreads (`stdmath-ea43c5a8`). The two other candidates also pass here (`stack` + `--system-route` +10 / -0, `stack` + three points +10 / -1, reader); neither beat `stack` on the arm half.
[^half]: A final half is every question of a first pass whose id falls in the final half (sha256 first hex digit 8-f), right or wrong, never read before the final stage. On the three DeepMind sets each pair is against that first pass's own control answer on the same card (control's right count here is from the pairs); MATH-500 + DeepMind surds and sequences ran with a fresh control on the same card (MATH golds rebuilt after ERRATA MR-56: none changed). No final-half result was used to choose the best config.
[^tok]: Tokens of `stack` against control on the confirmation sets are not counted in the bed 4 records yet; the token comparison on record is the mechanisms' against `stack`, below.
[^w5]: Note, not a result. On the bed 4 arm half (W5: 168 unseen `div_big` questions x 2 = 336 pairs; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti), `--closing-line` (the question's computed line as the last line of the thinking before a loop close) and `--relation-put` (software's value where the model writes a number after `\equiv`, an arrow, or `is` / `equals` / `gives` after an exact expression) each led a paired `stack`: reader +14 / -3 (p 0.006) and +14 / -5 (p 0.032), rule +13 / -2 and +13 / -5, tokens x1.05 and x1.04 (the same within noise); `stack` itself 301 / 336 by the rule, 314 by the reader. The two together, as one candidate, were read once on 84 new final-half `div_big` questions x 2 and were not confirmed (rule +6 / -6, reader +5 / -5), and were not stopped on fresh-1201 (100 / 100 both); neither flag is in the best config, which stays `stack` ([Best config](#best-config)). Four runs (168 questions), each arm against its own run's `stack`; the reading was fixed before W5c's first token (W5c is the last two runs), the third look at these arms, each extension fixed before its tokens; reader errors 0, every answer a stop. The three arms share one `stack` draw: 4 reader wins and 1 loss are the same pair in all three; without them `--closing-line` +10 / -2 and `--relation-put` +10 / -4 (p 0.09) by the reader, and `--relation-put`'s rule result rests on one pair (+12 / -5 is p 0.07). The same seed does not keep one path across arms on this server: the pairs that part (310-313 of 336 per arm; 23-26 are token-identical) part at a median of 80-89 tokens, and in none of the discordant pairs did the arm's own act come before that point, so a lead reads the config in aggregate, not one answer the act changed (ERRATA MR-57, MR-78). Measured beside them, not shown: a known-wrong value's tokens lowered at an `=` (`--suppress-wrong`) +12 / -6 by the reader (p 0.12), +8 / -6 by the rule, not stopped, and 22 % more tokens (95 % 1.07-1.39), +226 k of it in the 80 answers where it acted and +426 k where it never acted, so the extra is not only its act's; the factor fact at a trial division (`--factor-fact`), measured apart by a fork test at the act, reader +3 / -2 (p 0.5) with 13 % fewer tokens after the cut. Stopped on the arm half by the stop rule: a close on a verified candidate (+3 / -10 on `mul_div_longer`) and the check opening on a path proved false (+2 / -5).
[^r9]: 3 of General's answers boxed a rounded decimal of a gold with no finite decimal and are scored wrong with a note (`-1.9886`, `-1.9887` for `-73388/36903`; `0.00456226` for `5647/1237763`; ERRATA MR-51). frozen9 has been read, so it is development rows now.
[^time-a]: Seconds per answer with 16 answers in flight, both arms on the same PC; not an ABBA timing.
[^cap]: The plain model ran with a 4,096-token cap and 20 of its answers reached it; thinking off, greedy. One answer right without MIP was wrong with it (`add_or_sub_big-5409`). The hand-off rules were set while reading these same 160 questions, and two identical plain runs on this PC gave 114 and 118, so a few rows move between runs. This mode is for calculation questions with thinking off; on LiveBench the question reader finds a stated computation in 0 of 568 questions, so it applies where the question is a calculation. Its first step asks for the whole calculation as one expression (`--whole-hint`), a line of the kind the no-hints rule keeps out of the General Style, so the mode stays an option outside `stack`. Scored again on 2026-11-25 by the exact scorer (`tools/igc/exact_score.py`): the run's own rule had scored 3 boxes holding the gold wrong, so the counts are 157 and 120 ([ERRATA](docs/ERRATA.md) MR-42).
[^flash]: Greedy runs on this PC, which does not repeat itself token for token, so the arms are compared as totals, not per question. These runs used the engine build before two later parser fixes (binding tokens, letter adjacency). On GSM8K the tokens were equal and the time per token was about 5 % higher with MIP on. No accuracy gain was measured on these sets: the model's own arithmetic was already right, and what moves is tokens and time.
[^tool]: One sampled answer per question, the arm without the tool on one A100 account and the arm with it on another. HLE (10): 4 / 4 right at 1.05x tokens. Almost every call came after the thinking, so most of the saving comes from the tool route's prompt line rather than from the calls themselves.
[^detect]: These detectors read; they do not act yet. A put still waits for the `=` and an exact parse. The router needs an engine that exposes it. The hidden-state probes were dropped on 2026-11-25 (troublesome and not effective enough).
[^cover]: Cover cap on the A100 is measured only by replaying the stored A100 traces (ERRATA MR-30); live, it runs as part of the closers in frozen9 and in `stack` on the PC layer.
[^r7]: Measured with the inline values and closers A, B and V7 (one round). The shape cap then ran on the 3 hardest questions, and the cover cap on the A100 only in replay; every closer runs together in `stack` on the PC layer.
[^shape8]: In one long division every zero quotient digit made a shorter round, so no exact cycle formed and the shape cap never reached its count; the cover cap was built for this case and stops it in replay.
[^cuda]: Latency was measured on the integer `+ - ×` executor (4 calls per task); the other two executors were checked for exactness, not timed. The model's text reaches 18 of MathBackend's 387 operations; the rest are callable from code.
[^pairing]: The closers arm and the inline-only arm ran in one round on the same questions and seeds; the plain model is another run. vLLM does not repeat an answer across runs (#21), so a difference of 1-2 answers is within run-to-run variation. The plain model's answers are scored by today's rule (27 of 48; the rule stored at its run gave 24, ERRATA MR-69).
[^tokens]: Totals over all answers: plain 631k, inline only 754k, with the closers 936k, because more answers finish and one answer that runs to the context end weighs 210-262k. On arithmetic the median right answer is 8,371 tokens with the closers against 7,191, since 7 more of them now finish. In this harness the closers arm runs at 25.7 tokens/s per answer against 37.9: `tir4b` ends a vLLM request at every `=` and starts the next after the put; inside Strata's engine the put happens in the decode loop (`include/strata/core/igc_inline.hpp`), not timed yet.
[^ordinary]: Other kinds in the same comparison: multiply-divide chains 1.01, long mixed expressions 1.13 (the model checks a value it was given), MATH-500 level 5 0.98; all 170 pairs 0.97 (fewer tokens in 93). Right answers in that round, inline values alone with no closer: 197 of 240 against 209 for the plain model; every miss in both arms was a loop, which is what the closers are for.
[^recheck]: 1,208 more puts (roots, mod, functions) are outside what this re-check can evaluate.
[^lost]: 2 answers right in the inline-only arm were wrong with the closers, both MATH level-5 problems where V7 closed the thinking at 8,433 and 6,582 tokens and the model had finished right at 42,974 and 31,518 without the closers. Of the closes, these ended in a wrong answer: A 8 of 21, V7 6 of 17, B 6 of 6 (B acts only on an answer already looping).

---

## ภาษาไทย

> **ได้รับการสนับสนุนจาก สวทช. โดย ThaiSC** (ศูนย์ทรัพยากรคอมพิวเตอร์เพื่อการคำนวณขั้นสูง / NSTDA Supercomputer Center): ใช้ทรัพยากรประมวลผลบน **ซูเปอร์คอมพิวเตอร์ LANTA** โครงการ POC R&D `pc701123` (MIPDKV) 14 ธ.ค. 2026 ถึง 11 ก.พ. 2027 ([กิตติกรรมประกาศ](#กิตติกรรมประกาศ))

**MIP (Model Integrated Protocol): LLM คิดเหตุผล ซอฟต์แวร์คำนวณและจัดการส่วนที่เหลือ** เป้าหมายคือผสานสองฝ่ายเข้าด้วยกันให้ลึกที่สุด
เท่าที่ทั้งคู่ทำงานร่วมกันได้ คือทำงานอยู่ในขั้น decoding ระหว่างที่โมเดลกำลังคิด ซอฟต์แวร์คำนวณค่าที่แม่นยำ ตรวจบรรทัดและคำตอบที่โมเดล
เสนอ จำสิ่งที่ตรวจแล้ว ตัดจบ loop และลงมือในสายโทเค็นด้วยน้ำเสียงของโมเดลเอง สิ่งที่ซอฟต์แวร์ทำได้ทันที ซอฟต์แวร์ทำเลย ส่วนโมเดล
วิเคราะห์โจทย์และตั้งสมมติฐาน ([MIP คืออะไร](#mip-คืออะไร-และตอนนี้อยู่ตรงไหน)) **ไม่ต้องแก้ weight และไม่ต้องใช้โมเดลตัวที่สอง**
เสียบเข้า engine ผ่าน token channel ช่องเดียว ([ไม่ต้อง fine-tune](#ไม่ต้อง-fine-tune)) ผลที่นับคือผลของระบบที่ผสานกันแล้วเทียบกับ
โมเดลเปล่า บน**โจทย์ 60 ข้อที่ไม่เคยเห็นมาก่อน** best config `stack` ตอบถูก **118 จาก 120** คำตอบตามกฎ (**120** ตาม API reader)
เทียบกับ **108** (**109**) ของโมเดลเปล่า นำ **+11 / -0** คู่ตาม reader, p = 0.0005 บน **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**
([best config](#best-config-1) · [ผลการทดสอบ](#ผลการทดสอบ)) นอกเหนือคณิตศาสตร์ บน build เดียวกัน
([module](#module-แต่ละตัวอยู่ตรงไหน-2026-12-05)): **MIP-Tools คู่กับ MIP-Antiloop** ตอบถูก **474 จาก 480** เทียบ **464** บนโจทย์ tool
ชุดใหม่ 240 ข้อ (นำ **+12 / -2** คู่ p = 0.0065 ทั้งตามกฎและ reader ค้าง 0 เทียบ 14), **MIP-Search** ที่ steer ข้อเท็จจริงเข้าไปในการคิด
ตรงจังหวะที่ model ลังเลก่อนเดาชื่อ ยืนยันแล้วทั้งบนครึ่งสุดท้ายและบนชุดใหม่ที่ไม่มีใครเคยอ่าน: บนชุดใหม่ถูก **28 ต่อ 9 จาก 200** เทียบ MIP-Antiloop อย่างเดียว
(นำ **+24 / -5** คู่ p = 2.7e-04; reader +26 / -4 p = 3.0e-05; แหล่ง fact แบบ oracle) และ **Python mini-sandbox** ที่ให้ box รันโปรแกรมของโจทย์ ยืนยัน
บนครึ่งสุดท้ายแล้ว: ถูก **80 จาก 80** เทียบ **54 จาก 80** (**+26 / -0** p = 1.5e-08) ผลบน build อื่น: บนโจทย์ที่ชอบ
ติด loop ตัวปิด loop เพิ่มคำตอบที่ถูกจาก **27 เป็น 37 จาก 48** และลดคำตอบที่จบแบบไม่มีคำตอบจาก **21 เหลือ 1** (4B bf16 · vLLM · A100;
[โจทย์ที่วนบน A100](#โจทย์ที่วนบน-a100)) โดยคำตอบที่ถูกบน MATH ระดับ 5 **สั้นลง 40%** ([token](#token)), โจทย์คำนวณตอนปิด thinking ตอบถูก
จาก **120 เป็น 157 จาก 160** ด้วย token น้อยลง **95%** ([โหมดเลขคณิต](#โหมดเลขคณิต-token-ลดลง-95)), ใน decode loop ของ
[Strata-xeno](https://github.com/xenodeve/Strata-xeno) บน **Qwen3.8-Flash-Next** คูณเลข 5 หลักใช้เวลาน้อยลง **56%** (token **ลด 72%**)
([บน model เป้าหมาย](#บน-model-เป้าหมาย-qwen38-flash-next-ใน-strata)) และ tool route ประหยัด token **~30%** บนโจทย์เหตุผลยาก
([tool route](#tool-route-โจทย์เหตุผลยาก-ๆ)), งานคำนวณทั่วไปในส่วนคิดสั้นลงสูงสุด **33%** ([โจทย์คณิตทั่วไป](#โจทย์คณิตทั่วไป)), router ของ MoE
เห็นการคำนวณล่วงหน้า **2 token** ได้ **83%** ([เห็นการคำนวณก่อนที่จะมาถึง](#เห็นการคำนวณก่อนที่จะมาถึง)) ซอฟต์แวร์**ใส่ค่าผิด 0 ครั้ง**
จาก **41,176** ครั้งในชุดแช่แข็ง + **39,046** ครั้งตอนรันจริงที่ตรวจ และใน replay ตัวปิด loop ไม่แตะคำตอบที่ถูกเลย (**0 จาก 1,078**)
([ไม่กระทบการทำงานอื่น](#ไม่กระทบการทำงานอื่น) · [ตรวจความแม่นยำ](#ตรวจความแม่นยำ) · [ขั้นต่อไป](#ขั้นต่อไป) · [repo](#repo-1))

**MIP คือ protocol ตามชื่อ: Model Integrated Protocol** ใครก็สามารถแทรกแซง token stream ของ model ผ่าน protocol ของ MIP เพื่อแก้ปัญหาที่ software แก้ได้ ไม่ว่าจะเป็นการคำนวณ loop ไวยากรณ์ การเรียก tool ข้อเท็จจริงที่ model ไม่รู้ หรือโปรแกรมที่ต้องรัน เป้าหมายคือ **MIP Hub** ที่เสร็จสมบูรณ์: module ต่าง ๆ (MIP-Math, MIP-Antiloop, MIP-Syntax, MIP-Tools / MCP Adapter, MIP-Search, MIP-Sandbox) รวมถึง module ของใครก็ได้ เสียบเข้า engine ใดก็ได้ผ่าน token channel เดียวกัน ([แต่ละ module อยู่ตรงไหน](#module-แต่ละตัวอยู่ตรงไหน-2026-12-05))

**จากคอขวดของงานวิจัย สู่โจทย์ engineering** (ผู้พัฒนา, 2026-12-01): "งานวิจัยส่วนมากหรือแทบทั้งหมดพึ่งพาความสมบูรณ์ของแนวคิดสูงมาก แต่ของเราเปลี่ยนการพึ่งพาที่เป็นคอขวดนั้นกลายเป็นปัญหาด้าน Engineering ที่สามารถพัฒนาต่อยอดได้เรื่อยๆแบบไม่ต้องมีแนวคิดใหม่เลยเพราะเราสามารถมอง LLM เป็นระบบหนึ่งใน Architecture ได้ทันที (เปลี่ยนปัญหาที่เคยต้องรอ "การค้นพบทาง ML ใหม่ (Research Bottleneck)" → ให้กลายเป็น "โจทย์ Engineering ที่พัฒนาต่อยอดได้เรื่อย ๆ")" ทุกจุดที่ software แก้ได้ (การคำนวณ loop ไวยากรณ์ การเรียก tool ข้อเท็จจริงที่ขาด โปรแกรมที่ต้องรัน) จึงเป็น module บน token channel เดียวกัน สร้าง วัด และรับเข้าด้วย gate ชุดเดียวกัน

**LLM เป็นคอมโพเนนต์หนึ่งบนบัส** (ผู้พัฒนา, 2026-12-01): งานวิจัย LLM ส่วนใหญ่มองโมเดลเป็นก้อนดำก้อนเดียว (monolith) พอเจอจุดอ่อนใหม่ก็ต้องรอไอเดียเทรนใหม่ loss function ใหม่ หรือรอโมเดลใหญ่ขึ้น แต่พอ MIP วาง token channel + arbiter + trust gate + rule of voice เป็น "บัสกลาง (bus / protocol)" เสร็จแล้ว LLM ถูกลดรูปลงมาเป็น 1 คอมโพเนนต์ใน architecture (ทำหน้าที่เป็น reasoning unit อย่างเดียว) ส่วนความสามารถอื่น ๆ (Math, Antiloop, Syntax, Tools/MCP, Search, Sandbox) กลายเป็น software module ที่เสียบเพิ่ม เทสต์ ดีบัก และอัปเกรดแยกกันได้เรื่อย ๆ โดยไม่ต้องรอปาฏิหาริย์ฝั่ง training และไม่ต้องเปลี่ยนตัวโมเดลเลย

**ลด hallucination ตั้งแต่ตอน model decode: เป้าหมายที่หลาย module ใช้ร่วมกัน** model จะเดาเมื่อขาดข้อเท็จจริง ค่า หรือผลลัพธ์ และการเดานั้นถูกเขียนออกมาทีละ token MIP เห็นทุก token ตอนที่มันออกมา จึงดักการเดาได้ตั้งแต่จังหวะที่เริ่มเดาในการคิด ไม่ใช่ไปกรองหลังเขียนคำตอบเสร็จ แต่ละ module ดูแลต้นเหตุของการเดาคนละแบบ: MIP-Search ดูแลข้อเท็จจริงที่ model ไม่รู้ (อ่านความลังเลจาก token probability คือ `tokprob` และ candidate softmax ตรงชื่อที่ model กำลังจะเดา แล้ว MIP ถอยกลับไปก่อนชื่อนั้นและ steer ข้อเท็จจริงที่ค้นได้เข้าไปในการคิดด้วยน้ำเสียงของ model เอง software เป็นคนตั้ง query และไม่ปิดการคิดหรือเขียนคำตอบเลย); MIP-Tools / MCP Adapter ดูแล tool ที่ model ไม่เรียก ผลของ tool ที่ model ไม่เชื่อ และ call ที่ model เรียกซ้ำไม่จบ; MIP-Math ดูแลค่าที่ model จะได้มาจากการเดา (คำนวณค่าแน่นอนแล้ว steer มี trust gate ก่อนปิดการคิดทุกครั้ง); MIP-Sandbox ดูแลผลรันโปรแกรมที่ model จะเดาเอา (รันโปรแกรมนั้นจริงตรงจุดนั้น); MIP-Syntax ดูแล call หรือ block ที่ parse ไม่ผ่าน ผลที่วัดได้แล้วอยู่ใน [module](#module-แต่ละตัวอยู่ตรงไหน-2026-12-05) ทุกผลของ Search และ Tools นับแยก 3 กรณี: คำตอบผิดที่ model ตอบโดยไม่ลังเลเลย (ตัวตรวจจับไม่มีอะไรให้อ่าน), ข้อความที่ค้นมาแล้วผิดเอง และข้อเท็จจริงที่ไม่มีการตรวจแบบ exact (ข้อเท็จจริงที่ค้นมาเป็นหลักฐาน ไม่ใช่คำตัดสิน จึงไม่อนุญาตให้ software ปิดการคิดหรือเขียนคำตอบ) ([แผนแม่บท module](docs/plans/2026-12-02-modules-master-plan.md))

### สรุปสั้น ๆ

| จุดเด่น / ชุดทดสอบ | ผลลัพธ์สำคัญ | ประสิทธิภาพและความแม่นยำที่ได้ | หัวข้อ |
|---|---|---|---|
| **best config เทียบกับโมเดลเปล่า** (ชุดใหม่ 60 ข้อที่ไม่เคยเห็น 2 seed; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) | ถูก **118 / 120** เทียบ **108** ตามกฎ (**120 เทียบ 109** ตาม API reader) | นำ **+11 / -0** คู่ตาม reader (p = 0.0005), +11 / -1 ตามกฎ และผ่านในทุกครึ่งสุดท้ายที่ใช้ยืนยัน; token x1.03 ของ model ปกติ (95 % 0.87-1.21 เท่ากันในระดับ noise) [^th-fresh] [^th-freshtok] | [best config](#best-config-1) · [ผลการทดสอบ](#ผลการทดสอบ) |
| **MIP-Tools + MIP-Antiloop** (ชุดใหม่ B1F: โจทย์ tool ที่สร้างขึ้น 240 ข้อที่ไม่เคยเห็น 2 seed; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti) | ถูก **474 / 480** เทียบ **464** (กฎและ reader) | นำ **+12 / -2** คู่ (p = 0.0065) ค้าง **0 เทียบ 14** และผ่านบนข้อที่พลาดของครึ่งที่ใช้วัด ครึ่งสุดท้าย และชุดใหม่ด้วย ส่วนการเช็ก trade-off ไม่มีคำตอบถูกกลายเป็นผิดเลย [^th-tools] | [module](#module-แต่ละตัวอยู่ตรงไหน-2026-12-05) |
| **MIP-Search: steer ข้อเท็จจริงตรงจังหวะที่ลังเล** (ชุดใหม่ 100 ข้อที่ไม่เคยเห็นมาก่อน 2 seed แหล่ง fact แบบ oracle; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER) | ถูก **28 ต่อ 9 / 200** ตามกฎ (**32 ต่อ 10** ตาม reader) เทียบ MIP-Antiloop อย่างเดียว | นำ **+24 / -5** คู่ตามกฎ (p = 2.7e-04) และ **+26 / -4** ตาม reader (p = 3.0e-05) ข้อเท็จจริงที่ steer ทั้ง 123 ตัวมีเฉลยอยู่ทุกตัว (ลงไปจริง 115) [^th-search] | [module](#module-แต่ละตัวอยู่ตรงไหน-2026-12-05) |
| **Python mini-sandbox: box รันโปรแกรมของโจทย์** (ครึ่งสุดท้าย โจทย์ผลลัพธ์ของโปรแกรมที่สร้างขึ้น 40 ข้อ 2 seed; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER) | ถูก **80 / 80** เทียบ **54 / 80** (กฎและ reader) | นำ **+26 / -0** คู่ (p = 1.5e-08) software เขียนทุกคำตอบ ค่าผิดที่เขียน 0 [^th-py4] | [module](#module-แต่ละตัวอยู่ตรงไหน-2026-12-05) |
| **โหมดเลขคณิตก้อนเดียวจบ** (DeepMind 160 ข้อ, ปิด thinking; 4B bf16 GGUF · llama.cpp · 5060 Ti) | ตอบถูก **157 / 160** (จากเดิม 120) | **token ลดลง 95%** (`0.046x`: 261,731 เหลือ 12,062) · **เร็วขึ้น 85%** (`61s -> 8s`) [^th-cap] | [โหมดเลขคณิต](#โหมดเลขคณิต-token-ลดลง-95) |
| **รันใน Decode Loop ของ Strata** (Flash-Next IQ2_XS · Strata-xeno · this PC) | คูณเลข 5 หลัก **token ลด 72% · เวลาลด 56%** | GSM-Hard **token ลด 22% / เวลาลด 18%** · MATH **token ลด 18%** · โจทย์เลขยาว **ลด 46%** โดยความแม่นยำเท่าเดิม | [บน model เป้าหมาย](#บน-model-เป้าหมาย-qwen38-flash-next-ใน-strata) |
| **Tool Route บนโจทย์เหตุผลยาก ๆ** (MATH ข้อยาว, GPQA, SuperGPQA; Flash-Next IQ2_XS · Strata-xeno · A100) | **token ลดลง ~30%** (`0.71x–0.81x`) | ความแม่นยำเท่าเดิม (ต่างกันไม่เกิน 1 ข้อต่อชุด) | [tool route](#tool-route-โจทย์เหตุผลยาก-ๆ) |
| **แก้โจทย์ที่โมเดล 4B ชอบคิดวน** (48 รอบที่โมเดลปกติติด loop; 4B bf16 · vLLM · A100) | คำตอบที่ถูกเพิ่มจาก **27 เป็น 37 / 48** | คำตอบที่จบแบบไม่มีคำตอบเลยลดจาก **21 เหลือ 1** ด้วยการใส่ค่าและตัวปิด A, B, V7 [^th-r7] | [โจทย์ที่วนบน A100](#โจทย์ที่วนบน-a100) |
| **หยุดการคิดที่วนไม่จบ & ลด Token** (4B bf16 · vLLM · A100) | คำตอบที่ถูกบน MATH ระดับ 5 **สั้นลง 40%** | มัธยฐาน token ของคำตอบที่ถูกบน MATH L5 ลดจาก `15,260 เหลือ 9,090` · ใน replay `cover-cap` หยุด loop ที่เกิน 150k ได้ 12 จาก 13 ที่ **40k–114k** | [token](#token) · [loop ที่ป้องกันได้](#loop-ที่ป้องกันได้) |
| **ลด Token ในโจทย์คณิตทั่วไป** (เทียบคำตอบที่ถูกเหมือนกัน 120 ข้อ; 4B bf16 · vLLM · A100) | สั้นลงสูงสุด **33%** | แทนค่าในพหุนาม **-33%** (`0.67x`) · จัดรูปราก **-29%** (`0.71x`) · แปลงหน่วยกับลำดับ **-11%** (`0.89x`) | [โจทย์คณิตทั่วไป](#โจทย์คณิตทั่วไป) |
| **เห็นการคำนวณล่วงหน้า 2 Token** (ก่อนโมเดลเริ่มเขียนสมการ) | แม่นยำ **83%** (3,176 จุด) | อ่านจาก MoE router ของ Qwen3.6 ได้ฟรีโดยไม่มีต้นทุน (ดูข้อความอย่างเดียวได้ 53%) | [เห็นการคำนวณก่อนที่จะมาถึง](#เห็นการคำนวณก่อนที่จะมาถึง) |
| **คำนวณแบบตรงเป๊ะ** (MathBackend 387 ฟังก์ชันบน CPU) | **ใส่เลขผิด 0 ครั้ง** จาก **41,176** และ **39,046** ครั้งที่ตรวจ | `0.18 ms` ต่อ `=` บน CPU · เทียบ 31,064 กรณีกับไลบรารีอิสระ **ไม่ต่างกันเลย** · ตัวคำนวณ CUDA ใน engine ของ Strata ตรงทุก byte **1,271 + 1,403** กรณี | [จุดที่ตรวจจับ](#จุดที่ตรวจจับ) · [ใส่ค่ายังไง](#ใส่ค่ายังไง) · [MathBackend](#mathbackend-1) |
| **ไม่กระทบงานอื่น & ไม่ต้อง Fine-tune** (trace แช่แข็ง 1,526 ชุด + trace จาก A100) | ใน replay แตะคำตอบที่ถูก **0 / 1,078** (`cover-cap`) และ **0 / 915** (`V7`) [^th-lost] | โมเดลสงสัยค่าจากซอฟต์แวร์เพียง **4.1%** (เทียบกับคิดเอง **15.2%**) · อ่าน token ที่ใช้จาก tokenizer โดยตรง | [ไม่กระทบการทำงานอื่น](#ไม่กระทบการทำงานอื่น) · [ไม่ต้อง fine-tune](#ไม่ต้อง-fine-tune) · [ตรวจความแม่นยำ](#ตรวจความแม่นยำ) |

กลไกอื่นทั้งหมดที่สร้างและวัดแล้ว รวมถึงตัวที่อยู่ฝั่ง engine และไม่ได้อยู่ใน best config: **[แคตตาล็อก](docs/INDEX.md#ภาษาไทย)**

### module: แต่ละตัวอยู่ตรงไหน (2026-12-05)

ผลของทุก module ด้านล่างอยู่บน **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** (Qwen3.5-4B NVFP4 แบบ W4A8 บน llama-server ที่ build พร้อม
token channel) สุ่มที่ T 0.6 context เต็ม และทุกคำตอบที่เขียนออกมาผ่านทั้งกฎและ API reader หนึ่งคู่คือหนึ่งข้อกับหนึ่ง seed ทั้งสอง arm
อยู่บนการ์ดเดียวกัน ผ่านเมื่อนำอย่างน้อย 2 และ sign test ด้านเดียว p < 0.05 ทั้งตามกฎและ reader ทุกข้อถูกแบ่งด้วย hash ก่อนอ่านอะไร
ทั้งนั้น ครึ่งหนึ่งใช้เลือก อีกครึ่งใช้ยืนยัน แล้วจึงยืนยันซ้ำบนชุดใหม่ งานที่ยังเปิดอยู่เรียงตามลำดับอยู่ใน
[แผนแม่บท module](docs/plans/2026-12-02-modules-master-plan.md) (Search, Tools / MCP, Syntax, Python mini-sandbox) และ
[แผนแม่บทคณิตศาสตร์](docs/plans/2026-11-25-math-master-plan.md) (Math, Antiloop)

| Module | แก้อะไร | สถานะ | ผลหลัก (การ์ด) |
|---|---|---|---|
| **MIP-Math** | ค่าที่ model จะคิดมือหรือเดาเอา: คำนวณค่าที่แม่นยำแล้ว steer ในการคิด | อยู่ใน best config `stack` ยืนยันแล้วในทุกครึ่งสุดท้ายและบนชุดใหม่ | fresh-1127 60 ข้อ x 2: **118 ต่อ 108** จาก 120 ตามกฎ **120 ต่อ 109** ตาม reader +11 / -0 p 0.0005 (RTX 4070 SUPER; [ผลการทดสอบ](#ผลการทดสอบ)) |
| **MIP-Antiloop** | loop แต่ละแบบ ปิดให้ model ตอบได้ | อยู่ใน `stack` และเป็น arm อ้างอิงที่ใช้วัด Search (ใน Tools การลงมือของมันคือตัว arm) | บนโจทย์ Search 240 ข้อ x 2: ถูก **69 ต่อ 33** จาก 480 ตามกฎ (69 ต่อ 36 ตาม reader) ค้าง **0 ต่อ 412** เทียบ first pass ของ control บนข้อและ seed เดียวกัน token 2,086,952 ต่อ 2,095,164 (RTX 5060 Ti) [^th-antiloopsearch] |
| **MIP-Tools / MCP Adapter** | call ที่ model ไม่เรียก ผลที่ model ไม่เชื่อ และ call ที่เรียกซ้ำไม่จบ | ตัวอ่าน tool livelock คู่กับ MIP-Antiloop: ผ่านบนข้อที่พลาดของครึ่งที่ใช้วัด ยืนยันแล้วบนข้อที่พลาดของครึ่งสุดท้ายและบนชุดใหม่ ส่วนการเปิด call และการเติมส่วนที่ตายตัวของ call สร้างแล้วแต่ยังไม่ได้วัด | ชุดใหม่ B1F 240 ข้อ x 2: **474 ต่อ 464** จาก 480 (กฎและ reader) +12 / -2 p 0.0065 ค้าง 0 ต่อ 14 (RTX 5060 Ti) [^th-tools] |
| **MIP-Search** | ข้อเท็จจริงที่ model ไม่รู้ | steer ข้อเท็จจริงตรงจุดที่จับความลังเลได้: ผ่านบนครึ่งที่ใช้วัดและฝั่ง check ที่กันไว้ ยืนยันบนครึ่งสุดท้ายและบนชุดใหม่ที่ไม่มีใครเคยอ่าน โดยวัดกับ**แหล่ง fact แบบ oracle** ส่วน retriever ตัวจริงยังพัฒนาอยู่ | ชุดใหม่ 100 ข้อ x 2: **28 ต่อ 9** จาก 200 ตามกฎ เทียบ MIP-Antiloop อย่างเดียว +24 / -5 p 2.7e-04; reader 32 ต่อ 10, +26 / -4 p 3.0e-05 (RTX 4070 SUPER) [^th-search] |
| **MIP-Sandbox** ระยะแรก: Python mini-sandbox | ผลของโปรแกรมที่ model จะเดาเอา | box รันโปรแกรมของโจทย์แล้ว software เขียนคำตอบ: ยืนยันแล้วบนครึ่งสุดท้าย **การ ban ค่าที่พิสูจน์แล้วว่าผิดในส่วนคำตอบ (PY4e): ขั้น fork บนครึ่งสุดท้ายเจอเงื่อนไขหยุด (2 คำตอบปิดบนค่าที่พิสูจน์แล้วว่าผิด ซึ่งเขียนในรูปที่รูปสะกดของ ban ไม่มี) จึงไม่ผ่าน PY4f (ให้ ban ตัดสินด้วยการอ่านแบบเดียวกับ scorer) สร้างแล้ว ผ่านเกณฑ์ replay แล้ว commit กฎการอ่านไว้แล้ว แต่ยังไม่ได้วัดจริง** | ครึ่งสุดท้าย 40 ข้อ x 2: **80 ต่อ 54** จาก 80 (กฎและ reader) +26 / -0 p 1.5e-08 (RTX 4070 SUPER) [^th-py4] |
| **MIP-Syntax** | tool call หรือ block JSON ที่ parse ไม่ผ่าน | **ปิดไว้ก่อน (พักไว้) ตามผู้พัฒนา 2026-12-06**: สร้าง bed แล้ว อ่าน first pass ของ control แล้ว: **ไม่มีที่ให้วัด** ในทั้ง 15 ชุด (ข้อที่โครงสร้างพังน้อยกว่า 5 ข้อที่กฎ reach กำหนด) จึงไม่รัน arm; การอ่านของผู้พัฒนา เหตุผลที่คาดไว้ ไม่ใช่ข้อที่วัดบน model อื่น: model สมัยใหม่ที่ถูกฝึกกับ tool call มาอย่างหนักเหลือช่องให้แทรกแซงตรงนี้น้อยมากหรือแทบไม่มี | BFCL 291 ข้อ x 2 และ 12 ชุดของ SY7 (BFCL live และ parallel, JSONSchemaBench) 332 ข้อ x 2: ชุดไหนก็มีข้อที่พังไม่เกิน 3 ข้อ (RTX 5060 Ti) [^th-syntax] |

**ผลแต่ละ module บอกอะไร**

- **Tools** model เรียก tool ของแถวนั้นแบบ native เอง (`lookup`, `calc` ตอบโดย `tools/igc/tool_dispatch.py`) พอมี tool ให้ใช้ control
  ก็ถูกอยู่แล้ว 232 จาก 240 คำตอบในครึ่งที่ใช้วัด และที่พลาดส่วนใหญ่คือคำตอบที่เรียก call ซ้ำจนถูกตัด (tool livelock: 6 จาก 8)
  MIP อ่าน livelock นี้ออก แล้วตัวปิดคำตอบของ MIP-Antiloop ก็ปิดให้ model ตอบ บนข้อที่พลาดของครึ่งสุดท้าย (18 ข้อ x 8 seed) arm นำ
  +20 / -2 ตามกฎ (p 6.1e-05) และ +20 / -1 ตาม reader (p 1.0e-05) ค้าง 0 ต่อ 55 บนข้อที่พลาดของชุดใหม่ (12 ข้อ x 8 seed) นำ +12 / -0
  ตามกฎ (p 0.00024) และ +10 / -0 ตาม reader (p 0.00098) ค้าง 0 ต่อ 22 ส่วนบนโจทย์ใหม่ 40 ข้อที่ control ถูกทั้งสอง seed x 8 seed
  arm ถูก 320 จาก 320 เทียบ 315 (กฎ) และ 316 (reader) ไม่มีคำตอบถูกกลายเป็นผิดเลย คู่ในขั้น 8 seed อ่านบน seed 2-7 (seed 0-1
  ใช้ซ้ำจากทั้ง bed) บนทั้ง bed ของชุดใหม่ คำตอบของ arm เป็นแบบ software นำ 383 (ค่ามาจากคำตอบของ tool) และของ model เอง 97
- **Search** ตรงจังหวะที่ model ลังเลก่อนเดาชื่อ (อ่านจาก token probability) MIP ถอยกลับไปก่อนชื่อนั้นแล้ว steer ข้อเท็จจริงเข้าไป
  ในการคิดด้วยน้ำเสียงของ model เอง ส่วนคำตอบ model เขียนเอง ที่วัดนี้ใช้แหล่ง fact แบบ oracle (ประโยคจาก store ของ Wikipedia
  ภาษาอังกฤษที่แช่แข็งไว้ ซึ่งเอ่ยถึงหัวเรื่องของโจทย์และมีคำตอบอยู่) จึงวัดผลของการแทรกเมื่อได้ข้อเท็จจริงที่ถูก โจทย์ที่ใช้คือข้อที่
  control ลังเลและบทความของหัวเรื่องเองมีข้อเท็จจริงนั้น ผ่านทุกขั้นที่รันไปแล้ว: ครึ่งที่ใช้วัดแบบ live ถูก 17 ต่อ 7 จาก 84
  ตามกฎ (+10 / -0 p 0.001; reader +12 / -1 p 0.0017; RTX 5060 Ti) ฝั่ง check ที่กันไว้ได้คู่ 17 ต่อ 1 จาก 74 คำตอบตามกฎ (p 7.2e-05;
  reader 14 ต่อ 2 p 0.0021; RTX 4070 SUPER) ครึ่งสุดท้ายถูก 27 ต่อ 9 จาก 166 (+19 / -1 p 2.0e-05) และชุดใหม่ที่ไม่มีใครเคยอ่านตามแถวในตาราง บนชุดใหม่ steer ข้อเท็จจริง 123 ครั้ง (71 ข้อ)
  มีเฉลยอยู่ครบทุกตัว ลงไปจริง 115 ครั้ง (69 ข้อ) คำตอบของ arm เป็นแบบ software นำ (retrieved) 30 และของ model เอง 170 ไม่มีคำตอบที่ software เขียน token ที่เก็บ
  925,197 ต่อ 945,840 (-2.2% ส่วนต่างส่วนใหญ่อยู่ในคู่ที่ไม่มีการลงมือ จึงเป็น path noise) ส่วน token ที่ generate จริง 1,503,515 ต่อ
  1,406,185 (+6.9% เพราะส่วนที่ถอยกลับถูกเขียนใหม่)
- **Python mini-sandbox** ทุกข้อของ bed นี้เป็นการคำนวณตายตัวข้อเดียว (โปรแกรมที่ให้มาพิมพ์อะไร) จึงวัดการที่ software ตอบ box
  รันโปรแกรมของโจทย์สองรอบด้วย hash seed สองค่า และ software เขียนคำตอบเมื่อสองรอบตรงกัน บนครึ่งสุดท้าย model อย่างเดียวค้าง 15
  จาก 80 คำตอบ ส่วน box เขียนคำตอบถูก 80 ผิด 0
- **Syntax** บน BFCL ทุก tool call ที่ 4B เขียนอยู่หลัง `</think>` ทั้งหมด จาก 710 call บนชุด BFCL ของ SY7 ไม่มี call ไหนรูปแบบพัง
  มี 7 call (4 ข้อ) ที่ผิด schema ของ tool ส่วน JSONSchemaBench ไม่มีคำตอบไหน parse ไม่ผ่าน และ schema พังไม่เกิน 3 ข้อในชุดไหนก็ตาม
  คำตัดสินข้อ 14 (หลัง `</think>` ban ได้เฉพาะ token ที่จะทำให้โครงสร้าง parse ไม่ได้) อนุญาตแล้วแต่ยังไม่ได้รันจริง ตัว ban สร้างไว้กับ
  server ทดสอบเท่านั้น และฝั่ง JSON ต้องมี grammar ที่ผูกกับ schema ก่อน รอ bed ที่ model ทำโครงสร้างพังบ่อยพอให้วัดได้
  **MIP-Syntax ปิดไว้ก่อน (พักไว้ ไม่ได้ยกเลิก; ผู้พัฒนา 2026-12-06):** การอ่านของผู้พัฒนา เหตุผลที่คาดไว้ ไม่ใช่ข้อที่วัดบน model อื่น คือ
  model สมัยใหม่ที่ถูกฝึกกับ tool call มาอย่างหนักเหลือช่องให้แทรกแซงตรงนี้น้อยมากหรือแทบไม่มี การ ban ยังสร้างค้างไว้สำหรับ model ที่เขียน call ที่ parse ไม่ได้จริง

**PY4e ของ mini-sandbox** (หลัง `</think>` ban token ของค่าที่ box พิสูจน์แล้วว่าผิดตรงที่คำตอบเขียนค่าลงไป ไม่บังคับ ไม่แทรก
ตามคำตัดสินข้อ 15) **หยุดตามกฎของมันในขั้น fork บนครึ่งสุดท้าย** (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti):
มี 2 คำตอบที่ปิดด้วย cue ของคำตอบแล้วจบบนค่าที่พิสูจน์แล้วว่าผิด โมเดลเขียน tuple แบบไม่มีวงเล็บ ซึ่งเป็นรูปที่รูปสะกดของ ban ไม่มี
เงื่อนไขหยุดข้ออื่นผ่านหมด PY4f มาแก้ตรงจุดนี้ ให้ ban ตัดสินด้วยการอ่านแบบเดียวกับ scorer ตอนนี้สร้างแล้ว ผ่านเกณฑ์ replay แล้ว
commit กฎการอ่านไว้แล้ว แต่ยังไม่ได้วัดจริง ระหว่างนี้ PY4e ก็ยังไม่มีผล
ตัวเลขของคู่เก็บไว้เป็นข้อมูลใน `results/modules-1205/py4e-final-fork.json`

### MIP คืออะไร และตอนนี้อยู่ตรงไหน

**หลักการ: LLM คิดเหตุผล ซอฟต์แวร์คำนวณและจัดการส่วนที่เหลือ โดยผสานสองฝ่ายให้ลึกที่สุดเท่าที่ทำงานร่วมกันได้** LLM คิดเหตุผลได้
แต่คิดผิดได้ ส่วนซอฟต์แวร์คิดเองไม่ได้ แต่สิ่งที่คำนวณออกมาแม่นยำและได้ค่าเดิมทุกครั้ง MIP เชื่อมสองส่วนนี้ไว้ในขั้น decoding ให้แต่ละฝ่าย
ปิดจุดอ่อนของอีกฝ่ายทั้งสองทาง: โมเดลส่งให้ซอฟต์แวร์คือโจทย์ที่เขียนเป็นสัญลักษณ์ การเลือกว่าจะคำนวณอะไร โปรแกรม และคำตอบที่เสนอ
ซอฟต์แวร์ส่งให้โมเดลคือค่า คำตัดสิน (จริง, เท็จพร้อมเหตุผล หรือไม่รู้) ความจำของสิ่งที่ตรวจแล้วซึ่งไม่เปลี่ยน และจังหวะที่ควรลงมือ
ซอฟต์แวร์ลงมือในสายโทเค็นระหว่างที่โมเดลกำลังคิด เช่น steer ค่าที่ `=` ถอยกลับจากบรรทัดที่เท็จพร้อมเหตุผล ปิดการคิดเมื่อคำตอบของโมเดล
ตรวจแล้วว่าถูก ตัดจบ loop หรือเปิด block โค้ดในจังหวะที่คุ้ม สิ่งที่ซอฟต์แวร์ทำได้ทันที ซอฟต์แวร์ทำเลย โจทย์ที่เป็นการคำนวณตายตัวที่อ่าน
ได้แม่นยำ ซอฟต์แวร์ตอบได้ทันที และค่าที่โมเดลหาได้แล้วซอฟต์แวร์ตรวจแล้วว่าถูกแม่นยำ ซอฟต์แวร์เขียนเป็นคำตอบได้ ซอฟต์แวร์ลงมือเฉพาะ
เมื่ออ่านหรือตรวจได้แม่นยำเท่านั้น ไม่ลงมือเมื่อผลคือ "ไม่รู้" ผลที่นับคือผลของระบบที่ผสานกันแล้ว (model + MIP) เทียบกับโมเดลเปล่า
และทุกคำตอบบันทึกไว้ว่าส่วนไหนทำอะไร (ของโมเดลเอง, ซอฟต์แวร์นำ, ซอฟต์แวร์เขียน) เป็นข้อมูลว่าใครทำอะไร
**การแทรกแซงทุกครั้งอ่านเหมือนโมเดลคิดเอง** (บุรุษที่หนึ่งหรือคณิตศาสตร์ล้วน ในรูปการเขียนของคำตอบนั้น) ไม่ใช่คำแนะนำ คำสั่ง หรือป้าย
จากภายนอก และ**ไม่มี hint เลย** เพราะวัดแล้วว่าทำให้โมเดลตรวจซ้ำมากขึ้น ไม่มีการปรับให้เข้ากับชุดทดสอบ กลไกสร้างจากโจทย์ทางคณิตศาสตร์
ของกรณีนั้น แล้ววัดบนข้อที่ไม่ได้ใช้สร้าง **ลึก แต่ยังใช้ได้กับทุกโมเดล:** ทำงานกับโมเดลที่ไม่ต้อง train เพิ่ม อ่านส่วนที่ขึ้นกับโมเดล
(tokenizer, chat template, เครื่องหมายส่วนคิด) จากข้อมูลของโมเดลเอง และเสียบเข้า engine ผ่าน token channel ช่องเดียว (รับโทเค็นเข้า
ส่งการบังคับ ห้าม และ bias ออก) ไม่ต้องใช้โมเดลตัวที่สอง

**ทดสอบอย่างไร** สำหรับแต่ละจุดที่ MIP ตั้งใจแก้: รันโมเดลเปล่ารอบแรกเพื่อหาว่าพลาดตรงไหน แบ่งทุกข้อด้วย hash ที่ล็อกไว้ก่อนอ่านผล
(ครึ่งหนึ่งใช้วัดแต่ละกลไก อีกครึ่งเก็บไว้ยืนยันตอนท้าย) วัดแต่ละกลไกตรงที่ตัวเทียบยังพลาดในจุดนั้น จับคู่บนการ์ด ข้อ และ seed
เดียวกัน กลไกที่ไม่มีที่ให้วัดจะถูกแยกไปวัดบนชุดที่เลือกมาสำหรับจุดของมันเอง กลไกที่ทำให้คำตอบที่ถูกกลายเป็นผิดถูกหยุด ส่วนกลไก
ที่นำเกินระดับ noise (sign test ด้านเดียว p < 0.05 ทั้งตามกฎและตาม API reader) ได้ไปต่อ แล้วเลือก best config จากครึ่งที่ใช้วัด
และยืนยันบนครึ่งที่เก็บไว้กับชุดใหม่ที่ยังไม่มีใครอ่าน

ชื่อนี้ตั้งให้ล้อกับ MCP โดยตั้งใจ ทั้งสองแบบเอาซอฟต์แวร์มาช่วยโมเดลเหมือนกัน แต่เข้ามาจากคนละฝั่ง

| | MCP (Model Context Protocol) | MIP (Model Integrated Protocol) |
|---|---|---|
| ซอฟต์แวร์อยู่ที่ไหน | นอก engine อยู่หลัง tool server | ใน inference engine อยู่ข้าง decode loop |
| ใครเริ่ม | โมเดล ด้วยการเขียน tool call | engine ส่งโทเค็นให้ MIP ระหว่างที่โมเดลเขียน โมเดลไม่ต้องเรียกอะไรเลย |
| ผลเข้ามายังไง | ผลของ tool ถูกเพิ่มเข้า context แล้วโมเดลค่อยเขียนต่อ | ถูก steer ลงในสายโทเค็นระหว่างที่โมเดลกำลังเขียน เช่น ค่าหลัง `=` หรือการปิด loop |

**โครงสร้าง** MIP อยู่ตรงกลางระหว่าง engine กับซอฟต์แวร์ที่ต่อเข้ามา ส่วนแกนของ MIP รวบรวมข้อมูลทั้งหมดที่ซอฟต์แวร์เหล่านั้นต้องใช้
เพื่อทำงานได้แม่นยำ ได้แก่ โทเค็นที่โมเดลกำลังเขียน ตัวโจทย์ สถานะของคำตอบ (การคำนวณอยู่ตรงไหน กำลังวนอยู่หรือเปล่า) และถ้าอยู่ใน
engine ก็รวมถึง router ของ MoE ด้วย ซอฟต์แวร์ที่ต่อเข้ามาทำงานจากข้อมูลนี้ แล้ว MIP ใส่ผลกลับเข้าไปในสายโทเค็น
engine ที่รับ MIP ไปใช้จึงกลายเป็น adaptive inference engine คือ decoding ปรับตามสิ่งที่โมเดลกำลังเขียน

| ชั้น | ทำอะไร | แคตตาล็อก |
|---|---|---|
| รวบรวมข้อมูล (แกนของ MIP) | จุดหยุดที่ `=` กับตัวอ่านนิพจน์ ตัวอ่านโจทย์ ตัวตรวจการวนซ้ำ และ router ซึ่งใช้ได้เฉพาะใน engine | [Detection](docs/detect.md) |
| ตัดสินใจ (แกนของ MIP) | เลือกว่าซอฟต์แวร์ตัวไหนควรทำงานตอนนี้ หรือไม่ทำเลย ตามสถานการณ์ และเงียบไว้เมื่อไม่แน่ใจ **ที่สร้างแล้วตอนนี้:** arbiter (`tools/igc/stream_detect.py`) เลือกลงมือได้ครั้งเดียวต่อขั้น ตามลำดับที่ตายตัว (เขียนค่าที่ตรวจแล้ว, ถอยกลับจากทางที่พิสูจน์ว่าผิด, steer ค่า, ปิด loop) ส่วนการตัดสินใจตามสถานการณ์ยังเป็นแผน | [แผน](docs/plans/2026-11-10-decide-layer-design.md) |
| ซอฟต์แวร์ที่ต่อเข้ามา | **MIP MathBackend** คำนวณค่าที่แม่นยำ (CUDAMathBackend เป็นตัวคำนวณหลัก MathBackend ของ Python เป็นตัวอ้างอิง) **MIP Sandbox** รัน block ฝั่ง coding **MIP Antiloop** หยุดการวน | [Compute](docs/compute.md) · [Sandbox](docs/sandbox.md) · [Anti-loop](docs/antiloop.md) |
| ใส่ผลกลับ | ผ่าน token channel: ค่าหลัง `=` แบบ General Style ที่ steer เป็นโทเค็น ผลที่ block พิมพ์ออกมา การปิด loop | [Inject](docs/inject.md) |

**เป้าหมาย** คือ engine ที่แทรกแซงตามสถานการณ์อย่างชาญฉลาด เลือกส่วนที่ถูกในจังหวะที่ถูก และไม่ทำอะไรเลยเมื่อไม่มีอะไรช่วยได้ วัดทุกครั้งที่แตะด้วยสามคำถาม คือ ค่าที่ใส่ถูกไหม จำเป็นไหม และช่วยไหม

- **เป้าหมายปลายทางคือ module ที่ inference engine ไหนก็เสียบใช้ได้** (llama.cpp, vLLM, Strata-xeno และตัวอื่น) dev ของแต่ละ
  engine เขียนโค้ดเรียกใช้เอง protocol คือข้อตกลงระหว่าง engine กับ module ว่า engine ส่งอะไรให้ MIP ได้บ้าง MIP ตอบอะไรกลับได้
  (ไม่ทำอะไร แทรกข้อความ หรือปิดคำตอบ) ต้องตอบภายในเวลาเท่าไร และเก็บ state แยกต่อ request อย่างไร ขอบเขตเริ่มจากคณิตศาสตร์
  ต่อด้วย coding แล้วขยายไปยังซอฟต์แวร์ประเภทอื่นที่แทรกแซง decoding ได้โดยตรง
- **ตอนนี้ (2026-12-05) ยังเป็นงานวิจัย** คณิตศาสตร์กับ anti-loop ลงตัวใน `stack` แล้ว ส่วน Tools, Search และ Python mini-sandbox
  ต่างก็มีกลไกที่ผ่านแล้วและกำลังยืนยันอยู่ ([module](#module-แต่ละตัวอยู่ตรงไหน-2026-12-05)) วิธีการยังเปลี่ยนทุกรอบ จึงยังไม่มีสเปก protocol และยังไม่ได้แยกเป็น module ตัวเลขทุกรอบ
  มาจากตัวต้นแบบ `tools/igc/tir4b.py` ซึ่งเก็บตรรกะของ MIP ไว้**นอก** engine บน PC layer มันคุม llama-server ที่ build พร้อม
  token channel ของ MIP ([design](docs/plans/2026-11-12-mip-token-channel-design.md)): engine ส่งทุกโทเค็นให้ MIP และ MIP บังคับ ห้าม หรือ
  bias โทเค็นของค่าที่คำนวณได้ ส่วนบน vLLM (รอบ A100) มันหยุดและต่อ request ทุกครั้งที่ใส่ค่า โค้ดใน engine ของ Strata-xeno
  (`include/strata/core/igc_*.hpp`) เป็นการทดลองฝังใน engine ครั้งแรก และยังผูกกับ engine ตัวนั้นอยู่
- **มีสองฝั่ง แต่ใช้หลักเดียวกัน คือฝั่ง Math กับ Sandbox โมเดลไม่ต้องเรียก tool** ฝั่งคณิตศาสตร์ MIP อ่าน `=` แล้วใส่ค่าที่แม่นยำ และตัวปิด loop
  ช่วยหยุดการวน ฝั่ง coding คือ [sandbox](docs/sandbox.md) โมเดลเขียนโปรแกรมสั้น ๆ เป็นส่วนหนึ่งของการคิด (หรือ engine เปิด block
  ให้) แล้ว MIP รันโปรแกรมนั้นในกล่องที่แยกไว้ และใส่ผลที่พิมพ์ออกมากลับเข้าไปในส่วนคิด การเขียนโค้ดเป็นการคิดของโมเดล ไม่ใช่การเรียก
  tool จึงไม่มี tool call และไม่ต้องจบ turn แล้วรอผล มีแค่
  [tool route](#tool-route-โจทย์เหตุผลยาก-ๆ) (`run_python`) ที่เป็น tool call จริง ซึ่งวัดไว้เป็นตัวเทียบ ไม่ได้นับเป็น MIP
  ส่วน MIP-Tools เป็นฝั่งที่ tool call แบบ native ของ model เองได้รับคำตอบ (`tools/igc/tool_dispatch.py`) และ MIP ลงมือกับสิ่งที่
  สายโทเค็นแสดงรอบ ๆ call นั้น เช่น call ที่เรียกซ้ำไม่จบ
- **ทางเข้ามีสองทาง** **Native MIP** คือเครื่องมือภายใน (MIP Antiloop, MIP MathBackend, MIP Sandbox) ทำงานอยู่ใน engine และใส่ผล
  เข้าไปในสายโทเค็นทันทีระหว่างที่โมเดลกำลัง generate ส่วน **MIP Adapter** คือเครื่องมือภายนอก (MCP server) ที่ MIP เรียกเอง โดยโมเดล
  ไม่ต้อง decode คำสั่งเรียก แกนของ MIP เลือก tool และ argument จากข้อมูลที่รวบรวมไว้ แล้วผลก็เข้าสายโทเค็นแบบเดียวกับ Native
  *ที่สร้างแล้วตอนนี้* Adapter ยังเรียก MCP server ได้เฉพาะจาก block ที่โมเดลเขียน (`mcp.<server>.<tool>(...)`
  [sandbox](docs/sandbox.md#mip-adapter-mcp-tools-from-a-block)) โมเดลจึงยังต้อง decode คำสั่งเรียกอยู่ การเรียกโดยไม่ต้อง decode ต้องรอชั้นตัดสินใจที่อยู่ในตารางด้านบน

### best config

**best config คือ `stack`** (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**: Qwen3.5-4B NVFP4 แบบ W4A8 บน llama-server ที่ build พร้อม
token channel, RTX 5060 Ti และ RTX 4070 SUPER โดยทั้งสองฝั่งของคู่อยู่บนการ์ดเดียวกัน; T 0.6, 2 seed, context 262,144 token)
เลือกจากครึ่งที่ใช้วัดของทุกชุดเท่านั้น: เทียบกับ control มันชนะ (+21 / -0 บน MATH-500 ระดับ 3-4 50 ข้อ, +9 / -0 บน DeepMind 46 ข้อ
ทั้งตามกฎและ reader) และไม่มีตัวเลือกที่เพิ่มบนมันตัวไหนชนะมัน จึงไม่เพิ่มอะไร จากนั้นยืนยันในทุกครึ่งสุดท้ายและบนชุดใหม่
([ผลการทดสอบ](#ผลการทดสอบ))

| ส่วนประกอบ | Flags | หน้าที่ในส่วนคิด |
|---|---|---|
| **ค่าที่แม่นยำ (General Style)** | `--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress --think-only` | ค่าที่ตรงเป๊ะหลัง `=` เฉพาะในส่วนคิด ตัวเลขถัดไปของโมเดลไหลมาติดไม่ได้ และปล่อยให้การไล่หารด้วยจำนวนเฉพาะทีละตัวทำงานต่อ |
| **การคำนวณของตัวโจทย์เอง** | `--question-line --question-quote --letter-count` | โจทย์ที่เป็นการคำนวณเดียวได้ `expr = value` ตอนเริ่มคิด คำในโจทย์กลับมาครั้งหนึ่งเมื่อสิ่งที่โมเดลลอกมาอ่านได้ค่าอื่น และจำนวนตัวอักษรของสตริงเมื่อโจทย์ถามถึงตัวอักษร |
| **ค่าที่ขั้นหนึ่งถือไว้ทั้งหมดไม่ได้** | `--approx-put --long-value --repetend` | หลัง `\approx` ใส่ค่า 10 หลักนัยสำคัญ ค่าที่ตรงเป๊ะแต่ยาวเกินขั้นหนึ่งถูกตัดและใส่ `...` และทศนิยมซ้ำในรูปเขียนแบบซ้ำ |
| **ตรวจบรรทัดระหว่างที่เขียน** | `--closed-equation --algorithm-track` | สมการปิดที่เท็จทุกการอ่านถูกถอยกลับไปที่จุดพลาดแล้ว steer เลขที่ถูก steer ข้อเท็จจริงของการไล่หาร (การแยกตัวประกอบ) ครั้งเดียว และ steer เลขถัดไปของขั้น Euclid หรือการหารยาว |
| **steer เฉพาะที่จำเป็น** | `--steer-needed` | ค่าที่โทเค็นแรกเป็นตัวเลือกอันดับหนึ่งของโมเดลอยู่แล้ว ปล่อยให้โมเดลเขียนเอง |
| **ตัวปิด loop** | `--loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768 --answer-rewind 2` | ตัวปิดใน [โจทย์ที่วนบน A100](#โจทย์ที่วนบน-a100) และ loop ในส่วนคำตอบถูกตัดออกแล้วสุ่มใหม่ได้ไม่เกินสองครั้ง |
| **อยู่ในทุก arm รวม control** | `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score` | token channel กับตัวอ่าน ทำแค่บันทึกเมื่อไม่มี flag ที่ลงมือ |

flags มาจากแหล่งเดียวคือ `scripts/colab/smoke_l4.py` (`BEST_STACK`, `PILOT_RECORD_ONLY`) และ `scripts/pc/pc_compare.sh` รัน arm กับตัวเทียบ
บน server เดียวกัน ข้อและ seed เดียวกัน ใน `stack` โมเดลเป็นคนเขียนคำตอบสุดท้ายเองทุกข้อ
**ยืนยันแล้ว 2026-12-01: best config ยังเป็น `stack`** `stack` + `--closing-line` + `--relation-put` (สองกลไกที่แต่ละตัวนำ `stack` บนครึ่งที่ใช้วัด[^th-w5]) อ่านครั้งเดียวเทียบ `stack` บนโจทย์ `div_big` ใหม่จากครึ่งสุดท้าย 84 ข้อ x 2 seed: กฎ +6 / -6, reader +5 / -5 (ทั้งสองได้ 149 / 168 และ 160 / 168) จึงไม่ผ่าน; token x0.945 (95 % 0.78-1.17 เท่ากันในระดับ noise; `stack` มีคำตอบเกิน 50,000 token 8 คำตอบ ตัวเลือกนี้ 3) บนชุดใหม่ fresh-1201 (50 ข้อที่ไม่เคยเห็น 2 seed) ทั้งสองได้ 100 / 100 ไม่มีคู่ที่ต่างกัน จึงไม่มีคำตอบถูกที่กลายเป็นผิด บันทึก `results/bed4/confirm-1201/confirm-read.json`

### ผลการทดสอบ

**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** ทุกข้อถูกแบ่งด้วย sha256 ของ id ก่อนอ่านอะไรทั้งนั้น: ครึ่งที่ใช้วัด ซึ่งใช้เลือก best config
และครึ่งสุดท้ายที่เก็บไว้ยืนยัน หนึ่งคู่คือหนึ่งข้อกับหนึ่ง seed ทั้งสองฝั่งบนการ์ดเดียวกัน ผ่าน: นำอย่างน้อย 2 และ sign test ด้านเดียว
p < 0.05 ทั้งตามกฎและตาม API reader หยุด: คำตอบที่ถูกกลายเป็นผิดมากกว่าที่แก้ได้ record: [`results/bed4/live/`](results/bed4/live/)
setup: [benchmarks](docs/benchmarks.md#bed-4-each-mechanism-at-its-point-and-the-best-config-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-11-2930)

| การยืนยัน `stack` เทียบกับ control | การ์ด | จำนวนข้อ | control ถูก (กฎ / reader) | `stack` ถูก (กฎ / reader) | `stack` ถูกฝ่ายเดียว / control ถูกฝ่ายเดียว (reader) | p (reader) |
|---|---|---|---|---|---|---|
| **ชุดใหม่ fresh-1127** (ไม่เคยเห็น: MATH-500 L1-4 20 ข้อ, DeepMind 40 ข้อ) [^th-fresh] | RTX 4070 SUPER | 60 | 108 / 109 จาก 120 | **118 / 120 จาก 120** | **+11 / -0** (กฎ +11 / -1) | **0.0005** |
| ครึ่งสุดท้าย: MATH-500 L3-4 + DeepMind จัดรูปรากและลำดับ [^th-half] | RTX 4070 SUPER | 60 | 91 / 97 จาก 120 | **111 / 117 จาก 120** | **+20 / -0** | < 0.0001 |
| ครึ่งสุดท้าย: DeepMind `mul_div_longer` [^th-half] | RTX 4070 SUPER | 23 | 35 / 35 จาก 46 | **44 / 44 จาก 46** | **+10 / -1** | 0.006 |
| ครึ่งสุดท้าย: DeepMind `gcd_composed` + `div_remainder_composed` [^th-half] | RTX 4070 SUPER | 30 | 54 / 54 จาก 60 | **60 / 60 จาก 60** | **+6 / -0** | 0.016 |
| ครึ่งสุดท้าย: DeepMind `linear_1d` + `mixed_longer` [^th-half] | RTX 5060 Ti | 54 | 99 / 99 จาก 108 | **107 / 107 จาก 108** | **+9 / -1** | 0.011 |

แยกตามประเภทคำตอบ `stack` บนชุดใหม่: ซอฟต์แวร์นำ 99 จาก 120 คำตอบ (โมเดลเขียนคำตอบเอง ค่าของมันถูก steer ในส่วนคิด) ของโมเดลเอง 21
ซอฟต์แวร์เขียน 0 และทุกคำตอบจบด้วย stop[^th-tok]


| ผลก่อนหน้าบน PC layer | Build | ผล |
|---|---|---|
| ชุดแช่แข็ง frozen9 (DeepMind 8 module x 10 + MATH-500 ระดับ 5 x 40, 2 seed = 240 คู่): General Style + ตัวปิด loop เทียบกับ control | 4B NVFP4 W4A8 · llama.cpp · PC layer | **215 ต่อ 161** ตามกฎ (**216 ต่อ 161** ตาม API reader) General ถูกฝ่ายเดียว 59 control ถูกฝ่ายเดียว 5, p = 9e-13; token 3.45 M ต่อ 3.42 M [^th-r9] |

### โหมดเลขคณิต: token ลดลง 95%

| ตัวชี้วัด (เลขคณิต DeepMind 160 ข้อ; 4B bf16 GGUF · llama.cpp · 5060 Ti; ปิด thinking, greedy) | โมเดลปกติ | โหมดเลขคณิต (MIP) |
|---|---|---|
| ตอบถูก | 120 / 160 | **157 / 160 (+38 ข้อที่เปลี่ยนจากผิดเป็นถูก, -1 ข้อ)** |
| token รวมทุกคำตอบ | 261,731 | **12,062 (0.046 เท่า)** |
| มัธยฐาน token ต่อคำตอบ | 1,191 | **38** |
| มัธยฐานวินาทีต่อคำตอบ | 61 | **8 (เร็วขึ้น 85%)** [^th-time-a] |
| เทียบเฉพาะ 117 คำตอบที่ถูกทั้งสองฝั่ง | 1.00x token / 1.00x เวลา | **token เหลือ 0.042 เท่า (-96%) / เวลาเหลือ 0.15 เท่า (-85%)** [^th-cap] |

| ประเภทโจทย์ (ประเภทละ 40 ข้อ) | ตอบถูก (โมเดลปกติ -> MIP) | สัดส่วน token (มี MIP / ไม่มี) |
|---|---|---|
| คูณเลขใหญ่ | 21 -> **40** | **0.018** |
| บวกลบเลขใหญ่ | 33 -> **39** | 0.044 |
| คูณหารต่อกันยาว ๆ | 35 -> **40** | 0.047 |
| หารเลขใหญ่ | 29 -> **37** | 0.072 |

| ขั้นตอน (เมื่อโจทย์ทั้งข้อเป็นการคำนวณตายตัว — ดูคำสั่งรันในหัวข้อ [Arithmetic mode](#arithmetic-mode-95--fewer-tokens)) | Flag | การทำงาน |
|---|---|---|
| **1. คำนวณรวบทั้งขั้น** | `--whole-hint --whole-plain` | ให้โมเดลเขียนการคำนวณทั้งหมดเป็นนิพจน์เดียวเรียงตามลำดับโจทย์ แล้วซอฟต์แวร์คำนวณให้ตรงเป๊ะทั้งเครื่องหมายและการหารที่ไม่ลงตัว |
| **2. อ่านสมการจากตัวโจทย์เอง** | `--question-value` | ซอฟต์แวร์อ่านการคำนวณจากโจทย์โดยตรงทั้งแบบสัญลักษณ์และคำพูด (`less than`, `take away`, `product of`...) อ่านถูกครบ **160 / 160 ข้อ** ถ้าโมเดลลอกเลขผิดก็จับได้ทันที |
| **3. การส่งต่อ (Hand-off)** | `--hand-off` | ตัดบรรทัดที่แค่พูดค่าของซอฟต์แวร์ซ้ำ แล้วพาโมเดลไปที่ `So the final answer is \boxed{` เพื่อให้โมเดลเขียนคำตอบสุดท้ายเอง |

### บน model เป้าหมาย: Qwen3.8-Flash-Next ใน Strata

| ชุดทดสอบ (Flash-Next IQ2_XS · Strata-xeno · this PC: Qwen3.8-Flash-Next, Gyro-M Swift 1.5 IQ2_XS, greedy, เปิด thinking, `--igc-result-bridge --igc-inline-exec`) | ตอบถูก เปิด / ปิด MIP | token ต่อคำตอบ เปิด / ปิด | เวลาต่อคำตอบ เปิด / ปิด |
|---|---|---|---|
| **คูณเลข 5 หลัก** (40 ข้อ อย่างละ 2 รอบ ABBA) | 39, 39 / 40, 39 | **137, 142 / 491, 522 (ลด 72%)** | **2.80, 2.82 / 6.25, 6.61 วินาที (ลด 56%)** |
| **โจทย์ประยุกต์ที่มีตัวเลขยาว** (48 ข้อ) | 48 / 48 | **249 / 457 (ลด 46%)** | **4.21 / 6.58 วินาที (ลด 36%)** |
| **คูณเลข 3 หลัก** (40 ข้อ ABBA) | 40 / 40 | **74, 72 / 118, 120 (ลด 39%)** | — |
| **GSM-Hard** (200 ข้อแรกที่ตอบเป็นจำนวนเต็มบวก) | 177 / 178 | **571 / 731 (ลด 22%)** | **เวลา decode รวม 1,942 / 2,363 วินาที (ลด 18%)** |
| **MATH-500 ข้อที่ตอบเป็นจำนวนเต็ม** (60 ข้อ ABBA) | 58, 58 / 58, 57 | **854, 874 / 1,035, 1,085 (ลด 18%)** | **15.7, 15.3 / 16.6, 17.5 วินาที (ลด 8%)** |
| **บวก ลบ คูณ เลข 2 หลัก** เรียกครั้งเดียวตอนเริ่มตอบ (120 ข้อ) | 120 / 120 | 14.0 / 35.4, 13.1 / 32.9, 16.4 / 54.8 | 0.91 / 0.98, 0.79 / 0.85, 0.88 / 1.12 วินาที |
| **เลขคณิต BigBench 3 และ 5 หลัก** (240 ข้อ) | 240 / 240 | **146 / 485** (สำหรับคูณเลข 5 หลัก) | — |

ตัว engine ของ Strata อ่าน `A op B =` ทันทีที่โมเดลเขียนแล้วเติมค่าที่ตรงเป๊ะลงไปใน decode loop โดยตรง: คำตอบยังคงเดิมแต่งานทดเลขด้วยมือหายไป ยิ่งตัวเลขยาวก็ยิ่งลดได้มาก [^th-flash]

### tool route: โจทย์เหตุผลยาก ๆ

| ชุดทดสอบ (Flash-Next IQ2_XS · Strata-xeno · A100; สุ่มที่ T 0.6, ตรวจด้วยกฎคู่กับ API reader) | ตอบถูก ไม่เปิด / เปิด | token เปิด / ไม่เปิด |
|---|---|---|
| **SuperGPQA ข้อคำนวณ** (29 ข้อ) | 11 / 10 | **0.71 (ลด 29%)** |
| **GPQA** (13 ข้อ) | 12 / 11 | **0.73 (ลด 27%)** |
| **MATH ข้อยาว** (22 ข้อ) | 21 / 21 | **0.81 (ลด 19%)** (167,743 เหลือ 135,772) |

tool route (ให้โมเดลเรียก `run_python` ได้ พร้อมบรรทัด prompt) ช่วยลด token ลงประมาณ **30%** โดยตอบถูกเท่าเดิม (ต่างกันไม่เกิน 1 คำตอบต่อชุด) [^th-tool]

### โจทย์ที่วนบน A100

ตัวปิด loop วัดบน A100 (**4B bf16 · vLLM · A100**) กับ 24 ข้อที่ arm ใดก็ตามในรอบนั้นจบแบบ `stuck` ตัวปิดเหล่านี้เป็นส่วนหนึ่งของ `stack`
([best config](#best-config-1))

| ส่วนประกอบ (Qwen3.5-4B, bf16, vLLM 0.33, Colab A100 80 GB, T 0.6, top-p 0.95, top-k 20, context 262,144 token) | Flags (ดูคำสั่งรันในหัวข้อ [Loop rows on the A100](#loop-rows-on-the-a100)) | หน้าที่ในงานคิดเหตุผลยาว ๆ (เปิด `thinking`) |
|---|---|---|
| **ตัวเขียนค่า (General Style)** | `--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress` | เติมค่าที่คำนวณตรงเป๊ะหลัง `=` ป้องกันตัวเลขไหลติดกัน และเปิดทางให้การไล่หารด้วยจำนวนเฉพาะทำงานต่อได้ |
| **A: loop close** | `--loop-close` | ใส่ `</think>` เมื่อคิดวน เพื่อให้โมเดลสรุปคำตอบจากสิ่งที่คิดมาแล้ว |
| **B: answer close** | `--answer-close` | ตัด loop ที่ลามเข้าส่วนคำตอบให้เหลือรอบเดียว แล้วส่งเข้า `\boxed{` |
| **V7: early cycle** | `--early-cycle` | ใส่ `</think>` ทันทีเมื่อเจอ cycle สั้นที่ซ้ำตรงตัวตอนจบบรรทัด |
| **shape-cap** | `--shape-cap 1024` | มองตัวเลขติดกันทั้งก้อนเป็น token เดียว แล้วปิดเมื่อวนซ้ำครบ 1,024 รอบ |
| **cover-cap** | `--cover-cap 32768` [^th-cover] | ปิดเมื่อ 97% ของ 32,768 token ล่าสุดซ้ำท่อน 12 token ที่เคยเห็นใน 2,048 token ก่อนหน้า |

| รูปแบบการทดสอบ (โจทย์ที่โมเดลปกติวนติด 24 ข้อ × 2 คำตอบ = 48 รอบ; กฎ + API reader + คนอ่านเช็กข้อที่ไม่ตรง) | เลขคณิต DeepMind (17 ข้อ / 34 รอบ) | MATH L5 (7 ข้อ / 14 รอบ) | รวมทั้งหมด (48 รอบ) | ไม่มีคำตอบ |
|---|---|---|---|---|
| โมเดลปกติ | 20 / 34 | 7 / 14 | 27 / 48 | 21 |
| ใส่ค่าอย่างเดียว | 17 / 34 | 8 / 14 | 25 / 48 | 23 |
| **ใส่ค่า + ตัวปิด A, B, V7** [^th-r7] | **27 / 34** | **10 / 14** | **37 / 48 (+10)** | **1 (-20)** |
| **3 ข้อที่ยากที่สุดเมื่อเพิ่ม `shape-cap`** | — | — | **8 / 12** | **1** รอบวิ่งจนเต็ม context [^th-shape8] [^th-pairing] |

### token

| ตัวชี้วัด (4B bf16 · vLLM · A100 ชุดโจทย์ที่วนด้านบน) | โมเดลปกติ / ไม่เปิดใช้ตัวปิด loop | เมื่อใช้ตัวปิด loop | ผลลัพธ์ที่ได้ |
|---|---|---|---|
| **มัธยฐาน token ของคำตอบที่ถูกบน MATH ระดับ 5** | 15,260 | **9,090** | คำตอบที่ถูก **สั้นลง 40%** |
| **การตั้งหารยาวที่วนไม่จบ** (`shape-cap`) | เกิน 200,000 (วิ่งจนเต็ม context) | **55,000** | ปิดการหารยาวที่วนซ้ำได้ตั้งแต่เนิ่น ๆ |
| **loop ที่เคยวิ่งเกิน 150k token** (`cover-cap`, replay) | 150,000 – 262,144 | **40,000 – 114,000** | ใน replay หยุดได้ 12 จาก 13 ก่อนชนเพดาน context [^th-cover] |
| **คำตอบที่เคยจบแบบไม่มีคำตอบ** | ไม่มีคำตอบ 21 รอบ | **ไม่มีคำตอบ 1 รอบ** | **20 คำตอบที่เคยไม่มีคำตอบ ตอนนี้ตอบออกมาได้** [^th-tokens] |

### โจทย์คณิตทั่วไป

| ประเภทโจทย์ (4B bf16 · vLLM · A100; โจทย์คณิตทั่วไป 120 ข้อ × 2 คำตอบ, นับเฉพาะคู่ที่ถูกทั้งสองฝั่งด้วย seed เดียวกัน) | จำนวนคู่ | token มี MIP / ไม่มี | ส่วนที่สั้นลง |
|---|---|---|---|
| **แทนค่าในพหุนาม** | 17 | **0.67** | **-33%** |
| **จัดรูปราก** | 3 | **0.71** | **-29%** |
| **แปลงหน่วย** | 18 | **0.89** | **-11%** |
| **ลำดับ** | 12 | **0.89** | **-11%** |
| **หารเลขใหญ่** | 8 | **0.96** | **-4%** |
| **หารมีเศษ** | 18 | **0.97** | **-3%** |

แต่ละคู่คือคำตอบที่ถูกคำตอบเดียวกัน จึงสะท้อนการประหยัด token ล้วน ๆ ในงานคำนวณตายตัวที่ปกติโมเดลต้องทดเลขด้วยมือ [^th-ordinary]

### เห็นการคำนวณก่อนที่จะมาถึง

| สัญญาณ (trace 46 ชุดของ 4B bf16 · vLLM · A100, 1.16 ล้าน token อ่านด้วย 4B bf16 · HF transformers และ Qwen3.6-35B-A3B; แบ่ง 3 fold ตาม trace, ตั้งเตือนที่ 1% ของตำแหน่ง) | เห็นจุดเริ่มคำนวณ **ล่วงหน้า 2 token** (3,176 จุด) | เห็นจุดเริ่มตรวจซ้ำล่วงหน้า (4,419 จุด ด้วย next-token mass) |
|---|---|---|
| **router ของ MoE ใน Qwen3.6** *(ได้มาฟรีไม่มีต้นทุน)* | **83%** (2,639) | — |
| **ข้อความอย่างเดียว** | 53% (1,690) | — |

router ทำให้ MIP เห็นการคำนวณมาก่อนถึง `=` [^th-detect]

### จุดที่ตรวจจับ

จุดตรวจจับทุกจุดต้องใช้ร่วมกัน แต่ละจุดช่วยอุดจุดอ่อนของจุดอื่น ตัวอ่านข้อความเห็นได้แค่สิ่งที่เขียนแล้ว ส่วน draft ของ drafter กับ
router ของ MoE เห็นสิ่งที่กำลังจะมา สิ่งที่ยังไม่ได้ใช้งานจริง คือการอ่าน draft จาก drafter และ router ของ MoE ซึ่งจะทำเมื่อย้ายไป
Qwen3.6-35B-A3B ([detection](docs/detect.md))

| # | จุดที่ MIP อ่านข้อความของโมเดล | จังหวะเวลา | สิ่งที่ MIP ทำ (โดยไม่แตะ prompt, ค่าการสุ่ม หรือน้ำหนักโมเดล) |
|---|---|---|---|
| **1** | **token `=`** | ทุก `=` ก่อนโมเดลเขียน token ถัดไป (ผ่าน token channel; บน vLLM request จะหยุดตรงนั้น) | ใส่หรือ steer ค่าที่คำนวณได้ตรงเป๊ะ (ใน `stack` เฉพาะในส่วนคิด ไม่มีอะไรหลัง `</think>`) |
| **2** | **token ถัดจากค่าที่ใส่ ถ้าลงท้ายด้วยตัวเลข** (รวม `.` ที่ตามมาทันที) | 1 token | กดตัวเลขไว้ 1 จังหวะ (`--no-digit-join`) ไม่ให้ตัวเลขที่โมเดลเขียนต่อไหลไปติดกับค่าที่ใส่ |
| **3** | **ทุกครั้งที่จบบรรทัดตอนคิด** | ทันทีที่ token มาถึง | **V7:** ปิดการคิดเมื่อเจอ cycle สั้นที่ซ้ำตรงตัว |
| **4** | **การคิดตั้งแต่ครั้งล่าสุดที่ปิด หรือส่วนคำตอบทั้งหมด** | ทุก 1,024 token และทุกครั้งที่จบ request | ตัวตรวจการวน, `shape-cap` และ `cover-cap`: ปิดการคิด (**A**) หรือปิดคำตอบ (**B**) |
| **5** | **ส่วนคำตอบหลังประโยคบังคับตอบของ B** | จนจบบรรทัด หรือไม่เกิน 64 token | อ่านค่าเดียวแล้วจบคำตอบ |

### ใส่ค่ายังไง

| ขั้นตอน | การทำงาน | รายละเอียด |
|---|---|---|
| **1. ตัดนิพจน์** | ตัดข้อความก่อน `=` ให้เหลือนิพจน์เลขที่ยาวที่สุดที่จบตรงนั้น | อ่านได้ทุกรูปแบบที่โมเดลเขียน (`mathexpr.py`: ASCII, LaTeX ซ้อนกี่ชั้นก็ได้, Unicode และ `unified_detect`: `\gcd(12, 18)`, `\binom{7}{3}`) |
| **2. คำนวณ** | `MathBackend` คำนวณให้ตรงเป๊ะ | ถ้าขั้นไหนไม่เข้าเกณฑ์ก็จะไม่ใส่อะไรเลย แล้วปล่อยให้โมเดลเขียนค่าเอง |
| **3. จัดรูปแบบ** | เขียนค่าในรูปแบบ **General Style** แล้วเช็กกับเงื่อนไขที่ไม่ให้ใส่ | ดูเงื่อนไขทั้งหมดในหัวข้อ [ไม่กระทบการทำงานอื่น](#ไม่กระทบการทำงานอื่น) |
| **4. ใส่ค่า** | ผ่าน token channel โทเค็นของค่าถูก steer ตรงจุดนั้น (เฉพาะเมื่อโทเค็นอันดับหนึ่งของโมเดลยังไม่ใช่ค่านั้น, `--steer-needed`) ส่วนบน vLLM ต่อ ` value` ท้ายข้อความเป็นข้อความธรรมดา | ถ้าขั้นไหนไม่เข้าเกณฑ์ก็ไม่ใส่อะไร สำหรับโมเดลแล้วค่าที่ใส่ก็คือคำถัดไปบนหน้ากระดาษ |

| สิ่งที่โมเดลเขียน | ค่าที่ใส่ (General Style) | เหตุผลที่ใช้รูปแบบนี้ (ถูกต้องเสมอไม่ว่าจะอ่าน `=` แบบไหน) |
|---|---|---|
| `12 \times 7 =` | `84` | จำนวนเต็มปกติ ใส่เป็นตัวมันเอง |
| `9/2 =` | `4.5` | ทศนิยมที่จบได้ เขียนแบบเดียวกับที่โมเดลเขียน |
| `6/26 =` | `3/13` | เศษส่วนที่ทอนได้ การย่อเป็นเศษส่วนอย่างต่ำคือขั้นถัดไปพอดี |
| `34 \div 4 =` (ระหว่างหารยาว) | `8 \text{ rem } 2` | ถูกทั้งในแง่ผลหารและในแง่การหาร |
| `1302 / 9 =` (ตอนกำลังทำทศนิยม) | `144.6666...` | ตัดทศนิยมแล้วใส่ `...` บอกไว้ชัดเจน ไม่เป็นสมการเท็จ |
| `7^5 =` (ระหว่างทำ mod 11) | เศษเหลือ | ใส่เฉพาะเมื่อ `=` ตัวล่าสุดที่โมเดลเขียนเองบนบรรทัดนั้นหมายถึงเศษเหลือ |

### loop ที่ป้องกันได้

การวนมีหลายประเภท และแต่ละประเภทต้องจัดการด้วยวิธีของตัวเอง ไม่ใช้ตัวปิด loop ตัวเดียวกับทุกแบบแล้วหวังว่าจะช่วยได้ทั้งหมด
([ชั้นตัดสินใจ](docs/plans/2026-11-10-decide-layer-design.md)) ตารางนี้แยกตัวตรวจตามรูปแบบของการวน ส่วนสิ่งที่โมเดลกำลังวนอยู่
(ตรวจสมการที่ถูกซ้ำ สงสัยว่าโจทย์เขียนว่าอะไร ลังเลเรื่องรูปแบบคำตอบ ลองหารหาตัวประกอบ พิมพ์คำเดิมซ้ำ หรือติดข้อขัดแย้ง)
เป็นตัวกำหนดว่าจะใส่อะไรก่อนปิด และควรปิดหรือไม่

| รูปแบบ Loop | ตัวอย่าง | ตัวจับและเกณฑ์การปิด |
|---|---|---|
| **cycle ที่ซ้ำตรงตัว** | ย่อหน้าตรวจคำตอบเดิมซ้ำไปซ้ำมา | **ตัวตรวจการวน** (20 รอบ หรือ 8 รอบเมื่อยาวเกิน 512 token) และ **V7** ที่จับได้เร็วกว่า (6 รอบ หรือ 3 รอบที่ยาว 500+ token) |
| **การนับเลข** | `check 101. No. check 102. No.` | **ตัวตรวจการนับ** (ปิดตัวเลขทิ้ง); `--guard-progress` ปล่อยให้วิ่งต่อถ้าแต่ละรอบเป็นของใหม่เกือบหมด (เช่น ไล่หารด้วยจำนวนเฉพาะทีละตัว) |
| **บรรทัดที่วนกลับมาเรื่อย ๆ** | `So the answer is 24?` แทรกอยู่ระหว่างบรรทัดอื่น | **ตัวตรวจ line-back** |
| **cycle ที่ตัวเลขยาวไม่เท่ากัน** | `$31090 / 10943 = 2.84...$ (Digit 5244: 2)` | **shape-cap:** มองตัวเลขทั้งก้อนเป็น token เดียว แล้วปิดเมื่อเจอ cycle ที่ซ้ำตรงตัวครบ **1,024 รอบ** |
| **cycle ที่มีรอบแปลก ๆ แทรก** | หารยาวที่ทุกหลัก 0 ทำให้รอบนั้นสั้นลง | **cover-cap:** ปิดเมื่อ **97%** ของ 32,768 token ล่าสุด ซ้ำท่อน 12 token ที่เคยเห็นใน 2,048 token ก่อนหน้า |
| **ความสงสัยเดิมที่พาไปวนในส่วนคำตอบ** | ทศนิยมไม่รู้จบ `-5511170.918918...` หรือนับ `19+1` ซ้ำ | **B:** ตัด cycle เหลือรอบเดียว ใส่ `The final answer is $\boxed{` แล้วให้โมเดลเขียนค่าเดียวไม่เกิน 64 token |
| **เติมค่าเดิมซ้ำไปซ้ำมา** | `= 15/13 = 15/13 = ...` | **ครั้งที่ 3 ติดกัน**ของนิพจน์เดียวกันจะปล่อยให้โมเดลเขียนเอง |
| **การปิด loop ในส่วนคิด (A)** | loop ทุกประเภทข้างต้นที่เกิดใน `<think>` | **A** ใส่ `</think>` ให้โมเดลตอบจากสิ่งที่คิดมาแล้ว (จาก 21 ครั้งที่ A ปิด โมเดลตอบถูก **13 ครั้ง**) |

### MathBackend

| คุณสมบัติ | รายละเอียด | ผลการตรวจสอบและความเร็ว |
|---|---|---|
| **387 operation ใน 6 module** (`tools/igc/mathbackend/`) | `numbers` 100 (gcd, lcm, phi, inverse mod, หลักตัวเลข, ตัวหาร, จำนวนเฉพาะ) · `geometry` 86 · `algebra` 70 · `counting` 70 (C, P, Catalan, derangement) · `search` 43 · `symbolic` 18 | คลังคำนวณคณิตศาสตร์แบบแม่นยำ |
| **คำนวณแบบตรงเป๊ะเท่านั้น** | ใช้แค่ standard library ของ Python: `Fraction`, `Surd` (`p + q*sqrt(d)`) และ `Decimal` | ไม่มี floating point อยู่เบื้องหลัง ถ้ารากหรือเลขยกกำลังไม่ลงตัวจะไม่ใส่และไม่ปัดเศษ |
| **มีขอบเขตชัด** | ทุก operation ประกาศขอบเขตตัวเอง (`@op(name, kind, bound=...)`) | ถ้าเกินขอบเขตหรืออยู่นอกโดเมนจะโยน `NotCovered` หรือ `BadInput` แล้วไม่ใส่ค่า (ไม่เดา) |
| **ตรวจกับ library อิสระ** | ทุก module มี `sim_*.py` สุ่มค่าไปเทียบกับ `SymPy`, `mpmath` หรือ `NetworkX` (ซึ่ง backend ไม่ได้ import) | **387 / 387 operation · 31,064 กรณี · ไม่ตรงกัน 0 กรณี** |
| **ความเร็วบน CPU** | **0.18 ms ต่อ `=`** | ค่าที่ให้ตรงกับที่โมเดลเขียนต่อ **3,896 จุด** บน 6 การทดลองที่ไม่ได้ใช้ตอนสร้าง (ส่วนที่ไม่ตรงหลายจุดคือโมเดลคิดพลาดแต่ซอฟต์แวร์คิดถูก) |
| **ตัวคำนวณ CUDA ของ Strata** (อยู่ใน engine แยกจาก MathBackend) | บวก ลบ คูณจำนวนเต็ม เวลามัธยฐาน **0.066 – 0.093 ms ต่อครั้ง** | **ตรงทุก byte** ทั้งจำนวนเต็ม **1,271 / 1,271 กรณี** (หารปัดลง, `mod`, `gcd`, ยกกำลัง) และเศษส่วนกับทศนิยม **1,403 / 1,403 กรณี** (`0.1 + 0.2 -> 3/10`) [^th-cuda] |

### ไม่กระทบการทำงานอื่น

| หลักการป้องกัน | เงื่อนไข / เกณฑ์ที่ใช้ | ผลวัดจากการใช้งานจริง |
|---|---|---|
| **ใส่ค่าเฉพาะจุดที่ชัดเจน** | เฉพาะหลัง `=` ที่โมเดลเขียนเอง และเฉพาะเลขคณิตที่คำนวณได้ตรงเป๊ะ (ถ้ามีตัวแปร คำพูด จำนวนคละ `2\frac{1}{3}` รากที่ไม่ลงตัว หรือเลขใหญ่เกินขั้นหนึ่ง จะไม่ใส่) | ใน 120 ข้อ (4B bf16 · vLLM · A100) ใส่ค่าไป **19,546 จาก 19,636** จุด `=` ที่อ่านได้ โดยไม่แตะข้อความส่วนอื่นเลย |
| **ไม่ใส่ถ้าไม่ใช่สิ่งที่โมเดลหมายถึง** | ไม่ใส่เมื่อเป็น: ตัวเลขเดี่ยว ๆ (`m=4,512=8*64`), ค่าซ้ำนิพจน์เดิมไม่มีอะไรใหม่, ตัวเลขที่เป็นส่วนหนึ่งของนิพจน์ที่ยังเขียนไม่จบ, หลักที่ต้องยืมในการลบแบบตั้งหลัก (`0-9 = 1`), การนับเหรียญ, operator ที่โจทย์นิยามเป็นอย่างอื่น (`a * b = a - b`), congruence ที่ไม่บอก modulus, หรือการใส่ค่าครั้งที่ 3 ติดกันของนิพจน์เดียวกัน | ป้องกันการตีความสมการผิดบริบท |
| **เกณฑ์ตัวปิด loop สูงกว่าคำตอบที่ถูกทุกตัว** | `shape-cap`: คำตอบที่ถูกได้สูงสุด **805 รอบ** (เกณฑ์อยู่ที่ **1,024**) · `cover-cap`: คำตอบที่ถูกได้สูงสุด **0.92** (เกณฑ์อยู่ที่ **0.97**) | ทุกตัวผ่าน replay ของ trace จาก A100 ก่อนรันจริง: ไม่แตะคำตอบที่ถูก หรือถ้าแตะก็อ่านแล้วเข้าใจทุกครั้ง และไม่มี request ที่ vLLM ปฏิเสธ [^th-lost] |
| **ด้วยน้ำเสียงของโมเดลเอง ไม่มี hint** | ค่าที่ใส่เป็นคณิตศาสตร์ล้วนบนหน้ากระดาษ ไม่ใช่คำสั่ง คำแนะนำ หรือป้าย การปิด loop แค่ยื่น `</think>` หรือประโยคบังคับตอบให้ ซอฟต์แวร์เขียนคำตอบสุดท้ายได้เฉพาะเมื่ออ่านหรือตรวจได้แม่นยำ และทุกคำตอบบันทึกประเภทของมัน | ใน `stack` โมเดลเขียนคำตอบสุดท้ายเองทุกข้อ: บนชุดใหม่ ซอฟต์แวร์นำ 99 จาก 120 คำตอบ ของโมเดลเอง 21 ซอฟต์แวร์เขียน 0 |

### ไม่ต้อง fine-tune

| ด้าน | การทำงาน |
|---|---|
| **ไม่แก้น้ำหนักโมเดล** | อ่านสายโทเค็นแล้ว steer โทเค็นผ่าน channel (บังคับ ห้าม bias) ใช้ checkpoint ปกติและค่าการสุ่มตาม model card ส่วน LoRA ถ้ามีจะเป็นตัวเลือกของ profile และรายงานแยก |
| **ใช้กับ tokenizer อื่นได้** | ดึงชุดตัวเลข token `=` token จบบรรทัด และเครื่องหมายส่วนคิดมาจาก tokenizer และ chat template ของโมเดลเอง ไม่ใช่ตามชื่อโมเดล กลไกเดียวกันจึงรันกับ tokenizer ของโมเดลอื่นได้ ส่วนเกณฑ์ของตัวปิด loop ตั้งจาก trace ของ Qwen3.5-4B และต้องตรวจใหม่กับทุกโมเดล |

### ตรวจความแม่นยำ

| ตรวจอะไร (`scripts/fail_audit.py`, `scripts/put_reject.py`) | ผล | นับยังไง |
|---|---|---|
| **ใส่ค่าผิด (ชุดทดสอบที่แช่แข็งไว้)** | **0 จาก 41,176** ครั้ง | วัดจาก trace 1,526 ชุดที่กันไว้ก่อนเขียน General Style ใส่ค่าได้ **94.4%** ของ `=` ที่อ่านได้ (30,194 / 31,996) และค่าที่โมเดลเขียนต่อตรงกับค่าที่ใส่ **31,621 จาก 32,812** ครั้ง |
| **ตัวเลขไปติดกับค่าที่ใส่** | **0** *(ก่อนมี `--no-digit-join` มี 92)* | ตรวจว่า token ถัดไปของโมเดลกลายเป็นตัวเลขต่อกันหรือไม่ นับจาก 17,485 ครั้งที่ใส่ (4B bf16 · vLLM · A100) |
| **ใส่ค่าผิด (รันจริงบน A100)** | **0 จาก 39,046** ครั้ง | คำนวณซ้ำทุกค่าด้วย `Fraction` ของ Python โดยไม่ได้ใช้ตัวอ่านของ MIP เอง (4B bf16 · vLLM · A100) [^th-recheck] |
| **steer ค่าผิด (รันจริงบน PC layer, bed 4)** | **0**: gate 3 ผ่านในทุก arm ของทุกรอบ | ค่าที่ steer ทุกค่าที่ตรวจถูกต้อง (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) |
| **โมเดลสงสัยค่าที่ได้** | ค่าจากซอฟต์แวร์ **4.1%** vs. คิดเอง **15.2%** | นับคำอย่าง `wait`, `no,`, `wrong`, `actually`, `let me recheck` ใน 40 token ถัดไป (กรณีที่อ่านดูเป็นการสงสัยค่าที่ถูกอยู่แล้ว) |
| **loop close: token ต่อคำตอบที่ถูก** | **ลด 35%** (30,180 เหลือ 19,570) | ชุดข้อที่วนในรอบเดียวกัน เทียบระหว่างมีและไม่มีตัวตัดจบ A (4B bf16 · vLLM · A100) |
| **V7 แตะคำตอบที่ถูก (replay)** | **0 จาก 915** | วัดด้วย replay ของ trace 4B bf16 · vLLM · A100; จับ loop ได้เร็วขึ้น **212 จาก 243** เร็วกว่าเดิมรวม **624k token** |
| **cover-cap แตะคำตอบที่ถูก (replay)** | **0 จาก 1,078** | replay trace จาก A100 ทั้งหมด; หยุด loop ที่เกิน 150k ได้ **12 จาก 13** (ส่วนตัวที่ 13 จับได้ที่ 58k เมื่อป้อนเข้าตัวจับตรง ๆ) [^th-cover] |
| **คำตอบที่เปลี่ยนเป็นถูก** | **14** | เทียบทีละคำตอบกับฝั่งใส่ค่าอย่างเดียวในรอบเดียวกัน (4B bf16 · vLLM · A100) [^th-lost] |

### ขั้นต่อไป

| แผนงาน | รายละเอียด |
|---|---|
| **retriever ตัวจริงของ Search** | การ steer ข้อเท็จจริงตรงจุดที่ลังเลยืนยันแล้วบนครึ่งสุดท้ายและบนชุดใหม่ ด้วย fact แบบ oracle ต่อไปคือ retriever ตัวจริง ซึ่งต้องเลือกบทความและประโยคของหัวเรื่องได้โดยไม่มีข้อเท็จจริงผิดเลยก่อนจะใช้แทน oracle |
| **PY4e: ban ค่าที่พิสูจน์แล้วว่าผิดในส่วนคำตอบ** (ขั้น fork บนครึ่งสุดท้ายหยุดตามกฎ: answer close 2 ครั้งจบบนค่าที่พิสูจน์แล้วว่าผิด ในรูปที่รูปสะกดของ ban ไม่มี; PY4f ให้ ban อ่านแบบเดียวกับ scorer สร้างแล้ว ผ่านเกณฑ์ replay แล้ว commit กฎการอ่านแล้ว ยังไม่ได้วัดจริง) | วัดบนข้อของครึ่งสุดท้ายใน bed ของ mini-sandbox ที่ยังไม่มีใครอ่าน ตามคำตัดสินข้อ 15 (ban อย่างเดียว ไม่บังคับ ไม่แทรก ถ้าทำให้คำตอบถูกกลายเป็นผิดก็หยุด) |
| **Tools: เปิด call และให้เชื่อผลของ tool** | สร้างแล้วแต่ยังไม่ได้วัด: เปิด call ผ่านสายโทเค็น และ software เติมส่วนที่ตายตัวของ call จะวัดตรงที่ control ยังเหลือที่ให้กลไกนี้ |
| **Syntax บน bed ที่มีที่ให้วัด** | ปิดไว้ก่อน (พักไว้ ผู้พัฒนา 2026-12-06); การ ban หลัง `</think>` ตามคำตัดสินข้อ 14 รอชุดที่ model ทำ call หรือโครงสร้าง JSON พังอย่างน้อย 5 ข้อ |
| **Colab session เดียวสำหรับทุก module ที่พร้อม** | เมื่องาน NVFP4 เสร็จ: ทุก module ที่พร้อมรันใน session เดียว บนการ์ดที่เลือกด้วยการคำนวณ |
| **เทียบตัวต่อตัวกับวิธีจากงานอื่น** | วิธีที่ไม่ต้อง train ซึ่งตีพิมพ์แล้ว รันเป็น arm เทียบที่ติดป้ายไว้ข้าง `stack` กับ control บนข้อ seed และการ์ดเดียวกัน: การหยุดคิดก่อนตามความมั่นใจของโมเดลเอง การกดคำที่ชวนตรวจซ้ำ (เป็นแค่ arm เทียบ) และ loop แบบ Python ที่โมเดลเรียก tool โดยเขียนกฎของแต่ละวิธีจาก paper ก่อน |
| **โมเดลและ build อื่น** | หลังจาก 4B นิ่งแล้ว (AGENTS.md ลำดับของโมเดล): **Qwen3.6-35B-A3B** (ใช้ router ของ MoE จริง) **Qwen3.8-Flash-Next** โมเดลตระกูลอื่น และ Qwen ที่ใหญ่ขึ้นหรือไม่ quantize ส่วน best config บน bf16 (**4B bf16 · vLLM · A100**) ยังไม่ได้รัน |
| **ต่อจาก mini-sandbox** | Sandbox ระดับทั้ง project หลายภาษา (ระยะถัดไป) MCP Adapter ที่รันกับ engine จริง ส่วน protocol กับ module ที่เสียบได้ ทำเมื่อวิธีการนิ่งแล้ว |

### repo

| พาธ | หน้าที่ |
|---|---|
| `tools/igc/tir4b.py` | เครื่องมือทดสอบหลัก (harness) เป็นตัวต้นแบบที่อยู่นอก engine: รันโมเดลใน vLLM หรือ `llama-server` (พร้อม token channel), ระบบใส่ค่า, โหมดเลขคณิต และตัวปิด loop ทุกตัว (`--execute/--box` ต้องมี Strata-xeno ใน `PYTHONPATH`) |
| `tools/igc/sim_replay.py` | จำลอง replay บน trace ที่เก็บไว้เมื่อเพิ่มกลไกใหม่: ดูจุดที่ทำงาน จำนวนคำตอบที่ตัดจบ การแตะคำตอบที่ถูก และเช็กคำขอที่ vLLM จะปฏิเสธ |
| `tools/igc/mathbackend/`, `tools/igc/mathexpr.py` | ระบบคำนวณคณิตศาสตร์แบบตรงเป๊ะและตัวอ่านนิพจน์ |
| `tools/igc/question_read.py` | อ่านการคำนวณที่ตัวโจทย์ระบุไว้ |
| `tools/igc/answer_check.py` | ตัวตรวจผ่าน API คู่กับกฎตรวจคำตอบ (เก็บ key ไว้บนเครื่องที่รัน) |
| `tools/qwenputer/` | Native Qwenputer: การคำนวณที่คอมไพล์สำหรับรันใน engine |
| `third_party/llama.cpp/mip-channel.patch` | token channel สำหรับ llama.cpp: engine ส่งทุกโทเค็นให้ MIP และ MIP ตอบด้วยการบังคับ ห้าม หรือ bias |
| `scripts/` | สคริปต์ตรวจสอบและ replay gate ที่อยู่เบื้องหลังตัวเลขทั้งหมดในหน้านี้ ส่วน `scripts/pc/` รันและอ่านผล arm ที่จับคู่บน PC layer |
| [`docs/`](docs/INDEX.md) | แคตตาล็อกเต็ม: ทุกกลไกที่สร้างหรือวัดแล้ว แยกตามหมวด (detect ใส่ค่า ปิด loop ตัวคำนวณ sandbox learned) รวมตัวที่มีเฉพาะใน engine และ benchmark ทุกชุดพร้อม setup |
| `results/arithmetic-mode/` | record ที่อยู่เบื้องหลังตัวเลขของโหมดเลขคณิต (base และ pc9) |
| `results/bed4/` | record ที่อยู่เบื้องหลัง best config และกลไกที่เพิ่มบน stack (bed 4) |
| `results/tools-b1/`, `results/modules-1201/`, `results/modules-1202/`, `results/modules-1205/` | record ที่อยู่เบื้องหลังผลของ module (Tools, Search, Python mini-sandbox, Syntax) มีแค่ id จำนวน และค่า p ไม่มีเฉลยหรือข้อความคำตอบ |
| `tools/igc/tool_dispatch.py`, `tools/igc/search_steer.py`, `tools/igc/code_check.py` | dispatcher ของ MIP-Tools, การ steer ข้อเท็จจริงของ MIP-Search, การตรวจ ปิด เขียน และ ban ของ box ใน mini-sandbox |
| [`docs/plans/2026-11-25-math-master-plan.md`](docs/plans/2026-11-25-math-master-plan.md) | รายการเดียวของงานที่ยังเปิดอยู่ฝั่งคณิตศาสตร์ (MIP-Math, MIP-Antiloop) เรียงตามลำดับ |
| [`docs/plans/2026-12-02-modules-master-plan.md`](docs/plans/2026-12-02-modules-master-plan.md) | รายการเดียวของงานที่ยังเปิดอยู่ของ MIP-Search, MIP-Tools / MCP Adapter, MIP-Syntax และ Python mini-sandbox เรียงตามลำดับ |
| [`LICENSE`](LICENSE) | MIT |
| [`docs/ERRATA.md`](docs/ERRATA.md) | ข้ออ้างใน issue ที่ถูกถอน แก้ค่า ยังไม่ยืนยัน หรือถูกแทนที่ พร้อมค่าที่ใช้ได้ตอนนี้ |
| [`AGENTS.md`](AGENTS.md) | กฎการวิจัย: simulate ก่อนใช้ A100, General Style ที่ไม่จูนตามข้อสอบ, context เต็ม, รันแบบ sampled, ตัวตรวจผ่าน API และวิธีรายงานผล |
| [`docs/archive/`](docs/archive/README.md) | แผนและรายงาน 130 ฉบับเรื่อง MIP / IGC / Qwenputer / sandbox ที่เขียนไว้ใน Strata-xeno เก็บไว้เป็นบันทึก |
| [Strata-xeno](https://github.com/xenodeve/Strata-xeno) (`include/strata/core/igc_*.hpp`, `src/kernels/qwenputer.cu`) | การทดลองฝัง MIP ใน engine ครั้งแรก ยังผูกกับ engine ของ Strata ยังไม่ใช่ module ที่เสียบได้ (สคริปต์ test จะเทียบ schema header กับ `STRATA_ROOT` ให้; เลข issue ก่อนแยก repo ดูเทียบได้ที่ #22) |

### กิตติกรรมประกาศ

โครงการนี้ได้รับการสนับสนุนจาก สวทช. โดย ThaiSC (ศูนย์ทรัพยากรคอมพิวเตอร์เพื่อการคำนวณขั้นสูง / NSTDA Supercomputer Center) ซึ่งให้ใช้
ทรัพยากรประมวลผลบน **ซูเปอร์คอมพิวเตอร์ LANTA** ในโครงการ POC R&D: *POC-High-Efficiency LLM Inference Architecture with Mid-Stream Token
Intervention and Dynamic Tiered KV-Cache* (เลขที่โครงการ `pc701123`, MIPDKV; 14 ธ.ค. 2026 ถึง 11 ก.พ. 2027)

[^th-antiloopsearch]: หมายเหตุ: แถว Search (PopQA และ SimpleQA, chunk 00-07: 240 ข้อ x 2 seed) ใช้แค่การลงมือของ MIP-Antiloop (`smoke_l4.ANTILOOP` ไม่ใส่ค่าใด ๆ ทุกคำตอบเป็นของ model เอง) เทียบ first pass F ของ control บนข้อและ seed เดียวกัน ซึ่งเป็นการรันครั้งก่อน ที่ 12 คำตอบพร้อมกัน build นี้รันซ้ำแล้วไม่ได้ token เดิมทุกตัว จึงใช้ยอดรวมเป็นผลหลัก คู่ที่ฝั่งเดียวถูกใช้เป็นบริบท: 37 (30 ข้อ) ต่อ 1 ตามกฎ (p 1.4e-10) และ 35 (29 ข้อ) ต่อ 2 ตาม reader (p 5.1e-09) corrected 64 ต่อ 33 คำตอบค้าง 412 คำตอบของ F ถูกตัวตรวจการวนซ้ำตัดโดยยังไม่มีคำตอบ record `results/modules-1201/se2-antiloop.json` ส่วนที่ไม่ใช่ผล: chunk 08-09 อ่านแยก (60 ข้อ x 2) ได้ 15 ต่อ 9 ตามกฎ คู่ 6 ต่อ 0 (p 0.016) แต่ตาม reader คู่ 4 ต่อ 1 (p 0.19) สองชุดนี้อย่างเดียวจึงไม่ผ่านเกณฑ์
[^th-tools]: หมายเหตุ: ชุดใหม่ B1F คือโจทย์ที่สร้างขึ้น 240 ข้อ (lookup 80, หลายขั้น 60, คำนวณ 50, ไม่ต้องใช้ tool 50; ในนี้ 26 ข้อเป็นการคำนวณตายตัวข้อเดียว ทั้งหมดอยู่ในกลุ่มคำนวณ) สุ่มด้วย seed ใหม่หลังใช้ครึ่งที่ใช้วัดและครึ่งสุดท้ายไปแล้ว ไม่ซ้ำกันเลย control มี tool ของแถวนั้น (`lookup`, `calc`) ตอบโดย `tools/igc/tool_dispatch.py` ส่วน arm เพิ่ม flag ของ MIP-Antiloop (`--guard-progress --loop-close --answer-close --answer-rewind 2 --early-cycle --shape-cap 1024 --cover-cap 32768`) ซึ่งตัวตรวจอ่าน tool livelock ได้ตั้งแต่แก้ harness เมื่อ 2026-12-03 ทั้ง 12 คำตอบที่ได้เพิ่มคือคำตอบที่ control ค้าง ส่วนที่เสียทั้งสองไม่มีการลงมือเลย (path noise) token 378,873 ต่อ 310,259 (+22.1%) เกือบทั้งหมดมาจากคำตอบเดียวของ arm ที่ติด livelock คาบยาว (71,664 token เทียบ 4,194 ของคำตอบที่ค้างของ control) ถ้าตัดคำตอบนี้ออกเป็น 307,209 ต่อ 306,065 (+0.4%) record `results/tools-b1/tlfresh-wholebed.json` (ทั้ง bed ข้อที่พลาด และ trade-off), `results/tools-b1/tlfinal-confirm.json` (ครึ่งสุดท้าย), `results/tools-b1/tlgap-misses.json` (ข้อที่พลาดของครึ่งที่ใช้วัด: 9 ข้อ x 8 seed, +12 / -0 ตามกฎ p 0.00024; +10 / -0 ตาม reader p 0.00098) ส่วนที่ไม่ใช่ผล: บนทั้ง bed ของครึ่งที่ใช้วัด (120 ข้อ x 2) ซึ่งที่ให้วัดมีแค่ 9 ข้อนั้น arm ได้ 236 ต่อ 231 ตามกฎ คู่ corrected 5 ต่อ 1 (p 0.109) ไม่ผ่าน จึงแยกวัดข้อที่พลาดต่างหาก (ERRATA MR-65, MR-66)
[^th-search]: หมายเหตุ: bed คือ PopQA และ SimpleQA ทุกข้อแบ่งด้วย hash (สุ่มครึ่งละ 300 ข้อ) โจทย์ที่ใช้คือข้อที่ first pass ของ control ลังเลก่อนเดาชื่อ (จุดที่อ่านจาก token probability เกณฑ์ล็อกไว้จากฝั่ง tune) และบทความของหัวเรื่องเองใน store มีข้อเท็จจริงนั้น บนชุดใหม่ (300 ข้อที่สุ่มจาก pool ของครึ่งสุดท้ายหลังตัดทุก id ที่เคยอ่านออก) มี 100 ข้อ (PopQA 97, SimpleQA 3) บนครึ่งสุดท้ายมี 83 ข้อ (PopQA 80, SimpleQA 3) ทุกครั้งทั้งสอง arm รันใหม่บนการ์ดเดียวกันต่อกัน และเกณฑ์ผ่าน commit ไว้ก่อนมีคำตอบใด ๆ ตัวเทียบคือ MIP-Antiloop อย่างเดียว ส่วน arm เพิ่ม `--search-steer oracle` fact แบบ oracle คือประโยคจาก store ของ Wikipedia ภาษาอังกฤษที่แช่แข็งไว้ (dump 2023-11-01) ซึ่งเอ่ยถึงหัวเรื่องและมีคำตอบที่ถูกอยู่ โค้ดไม่ได้ตรวจความสัมพันธ์ ชุดใหม่: ไม่มีเงื่อนไขหยุด (ข้อเท็จจริงที่ steer 123 จาก 123 มี gold alias; คู่ที่ถูกแตะ +23 / -3 ตามกฎ +23 / -2 ตาม reader; ค้าง 0 ต่อ 0) คู่ทั้งหมดมาจาก PopQA ส่วน SimpleQA 3 ข้อไม่มีคำตอบถูกเลยทั้งสอง arm คำตอบที่ software นำทาง (retrieved) 30 ถูกตามกฎ 23 token ที่เก็บ -2.2 % ครึ่งสุดท้าย: ถูก 27 ต่อ 9 จาก 166 ตามกฎ (+19 / -1 p 2.0e-05; reader 29 ต่อ 11, +21 / -3 p 1.4e-04) PopQA อย่างเดียวก็ผ่าน (กฎ +16 / -1 p 0.00014; reader +18 / -3 p 0.00075) ส่วน SimpleQA 3 ข้อน้อยเกินกว่าจะผ่านเอง (+3 / -0) record `results/modules-1205/se3-fresh-pair.json`, `results/modules-1205/se3-final-pair.json`, `results/modules-1201/se3-check-oracle.json`, `results/modules-1201/se3-live-oracle.json` ส่วนที่ไม่ใช่ผล: ข้อที่ข้อเท็จจริงอยู่ในบทความอื่น รันจริงแล้วไม่ผ่าน (9 ต่อ 7 จาก 52 คู่ 3 ต่อ 1 p 0.31) และการเลือกบทความกับประโยคของ retriever ตัวจริง ซึ่งอ่านแบบ offline บนข้อ dev 76 ข้อโดยเกณฑ์คือข้อเท็จจริงผิด 0 ยังไม่ผ่านเกณฑ์ (หลังแก้เมื่อ 2026-12-03 ถูก 4 ผิด 5 ปฏิเสธ 67 และอีกสามรอบเมื่อ 2026-12-05 ก็ยังไม่ผ่าน) Search จึงยังใช้แหล่ง fact แบบ oracle
[^th-py4]: หมายเหตุ: bed PY2 คือโจทย์ถามผลลัพธ์ของโปรแกรม (CRUXEval-O และที่สร้างขึ้น `py2gen`) ทุกข้อเป็นการคำนวณตายตัวข้อเดียว (โปรแกรมที่ให้มาพิมพ์อะไร) bed นี้จึงวัดการที่ software ตอบ และทุกคำตอบของ arm เป็นแบบ software เขียน (ป้ายย่อย software computation) ครึ่งสุดท้ายคือโจทย์ `py2gen` 40 ข้อที่ยังไม่เคยถูกอ่าน (ครึ่งสุดท้ายของ CRUXEval ยังไม่มีแถว) control กับ `--code-answer` รันบนการ์ดเดียวกัน คำตอบค้าง 15 คำตอบของ control จบโดยไม่มีคำตอบ control ใช้ 745,666 token บนครึ่งที่ใช้วัด (160 ข้อ x 2: CRUXEval-O 40, ที่สร้างขึ้น 120) arm ถูก 320 จาก 320 ใช้ token รวม 320 เขียนค่าผิด 0 เทียบ control 226 จากอีกรอบหนึ่ง record `results/modules-1201/py4c-final-confirm.json`, `results/modules-1201/py4c-pass.json` ส่วนที่ไม่ใช่ผล: (a) ตรวจผลลัพธ์ที่ model บอกแล้วปิดการคิดด้วยค่าที่ตรวจแล้ว ผ่าน fork test (คำตอบค้าง 10 จาก 28 กลายเป็นถูก คำตอบถูก 0 จาก 390 กลายเป็นผิด) แต่ไม่ผ่านการวัดแบบ live บน chunk 02-04 (178 ต่อ 173 จาก 240 คู่ 14 ต่อ 9 p 0.20); (b) steer ค่าของ box ตรงที่ model เขียนผลลัพธ์ ไม่ผ่าน fork test (4 ต่อ 0 p 0.0625); PY4d ส่งคำตอบสุดท้ายที่ box พิสูจน์ว่าผิดกลับไปในการคิด ไม่ผ่าน fork test (1 ต่อ 0 จาก 38)
[^th-syntax]: หมายเหตุ: first pass ของ control พร้อม `--syntax-count` (บันทึกอย่างเดียว) บน RTX 5060 Ti SY6: BFCL simple (python), multiple และ parallel (Apache-2.0) 291 ข้อ x 2 = 582 คำตอบ 873 call มี call ที่รูปแบบพังไม่เกิน 2 ข้อ (`results/modules-1202/sy6-bfcl-fp.json`, `sy6-bfcl-fp-followup.json`) SY7: BFCL parallel_multiple กับชุด live สี่ชุด และ JSONSchemaBench เจ็ดชุดย่อย 332 ข้อ x 2 = 664 คำตอบ reach สูงสุด 3 ข้อ (live_multiple, Github_ultra) (`results/modules-1205/sy7-fp.json`) กฎ reach เขียนไว้ก่อนอ่าน: ต่อชุด นับข้อที่ไม่ซ้ำกันที่มี JSON parse ไม่ผ่าน schema พัง รูปแบบของ call พัง หรือ block ที่ไม่ปิด ถ้าน้อยกว่า 5 คือไม่มีที่ให้วัด คำตอบที่ค้าง (40 จาก 258 คำตอบ JSON ใน 30 ข้อ ซึ่งตัวตรวจการวนซ้ำหยุดไว้ในการคิด) นับแยก เพราะเป็นจุดของ MIP-Antiloop JSON สองชุดจะถึง 5 ข้อก็ต่อเมื่อนับทุกข้อที่ไม่มีคำตอบที่จบเลย
[^th-freshtok]: หมายเหตุ: token บน fresh-1127 (`scripts/pc/bed4_tokens.py` บันทึก `results/bed4/live/fresh1127-tokens-stack-vs-control.json`): `stack` ใช้ 800,468 เทียบ model ปกติ 774,364 จาก 120 คู่ (x1.034, 95 % 0.87-1.21; ค่ากลาง 4,123 กับ 4,211; มากกว่าใน 65 คู่ น้อยกว่าใน 55 คู่ p 0.41) เพราะ: 11 คำตอบที่ `stack` ถูกฝ่ายเดียวใช้น้อยกว่า 31,180 token (model ปกติคิดยาวก่อนจบผิด) ส่วน 109 คำตอบที่ถูกทั้งคู่ใช้มากกว่า 57,284 token (ค่ากลาง +296 ต่อคู่; `stack` ปิด loop 29 ครั้ง model ปกติไม่มี) คำตอบของ `stack` เกิน 50,000 token หนึ่งคำตอบ ของ model ปกติไม่มี
[^th-fresh]: หมายเหตุ: fresh-1127 คือโจทย์ 60 ข้อที่สุ่มหลังตัด id ทุกตัวที่เคยเห็นออกแล้ว (MATH-500 ระดับ 1-4 20 ข้อ, DeepMind 40 ข้อ) แบ่งเป็นสองครึ่ง แต่ละคู่เทียบกับ control ใหม่ของครึ่งตัวเองบน RTX 4070 SUPER รอบแรกใช้ไฟล์โจทย์ที่บรรทัด prompt ของ DeepMind มี `\boxed` เสีย (40 จาก 60 ข้อ) จึงเป็นแค่ record ที่เปิดเผยไว้ ไม่ใช่ผล ทั้งสองครึ่งรันใหม่บนไฟล์ที่ซ่อมแล้ว: ครึ่ง b ยังไม่เคยถูกอ่าน (`stack` +4 / -0 ตาม reader; control พลาดแค่ 4 คำตอบ น้อยกว่า 5 ที่การผ่านต้องใช้) ครึ่ง a เคยถูกอ่านครั้งหนึ่งตอนไฟล์เสีย รอบใหม่จึงเป็นการวัดซ้ำสิ่งที่เคยเห็นแล้ว (+7 / -0, p 0.008) วิธีอ่านทั้งชุดล็อกไว้หลังอ่านครึ่ง b และก่อนอ่านรอบใหม่ของครึ่ง a ส่วน -1 ตามกฎคือเศษส่วนที่เขียนสลับลำดับซึ่งกฎอ่านผิด (`stdmath-ea43c5a8`) ตัวเลือกอีกสองตัวก็ผ่านที่นี่ด้วย (`stack` + `--system-route` +10 / -0, `stack` + สามจุด +10 / -1 ตาม reader) แต่ไม่มีตัวไหนชนะ `stack` บนครึ่งที่ใช้วัด
[^th-half]: หมายเหตุ: ครึ่งสุดท้ายคือทุกข้อของรอบแรกที่ id อยู่ในครึ่งสุดท้าย (เลขฐานสิบหกตัวแรกของ sha256 เป็น 8-f) ทั้งข้อที่ถูกและผิด และไม่ถูกอ่านก่อนขั้นสุดท้าย ในชุด DeepMind ทั้งสามชุด แต่ละคู่เทียบกับคำตอบของ control รอบแรกนั้นเองบนการ์ดเดียวกัน (จำนวนที่ control ถูกในที่นี้นับจากคู่) ส่วนชุด MATH-500 + DeepMind จัดรูปรากและลำดับรันกับ control ใหม่บนการ์ดเดียวกัน (เฉลย MATH สร้างใหม่หลัง ERRATA MR-56: ไม่มีข้อไหนเปลี่ยน) ไม่มีผลของครึ่งสุดท้ายตัวไหนถูกใช้เลือก best config
[^th-tok]: หมายเหตุ: token ของ `stack` เทียบกับ control บนชุดยืนยันยังไม่ได้นับใน record ของ bed 4 การเทียบ token ที่มีอยู่คือของกลไกที่เพิ่มเทียบกับ `stack` ในตารางถัดไป
[^th-w5]: หมายเหตุ ไม่ใช่ผลการทดสอบ: บนครึ่งที่ใช้วัดของ bed 4 (W5: `div_big` 168 ข้อที่ไม่เคยเห็น x 2 = 336 คู่; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti) `--closing-line` (บรรทัดการคำนวณของโจทย์เป็นบรรทัดสุดท้ายของส่วนคิดก่อนปิด loop) และ `--relation-put` (ค่าของซอฟต์แวร์ตรงที่โมเดลเขียนตัวเลขหลัง `\equiv` ลูกศร หรือ `is` / `equals` / `gives` ต่อจากนิพจน์ที่ตรงเป๊ะ) แต่ละตัวนำ `stack` ที่จับคู่ไว้: reader +14 / -3 (p 0.006) และ +14 / -5 (p 0.032) ตามกฎ +13 / -2 และ +13 / -5 token x1.05 และ x1.04 (เท่ากันในระดับ noise) `stack` เองถูก 301 / 336 ตามกฎ 314 ตาม reader เมื่อรวมสองตัวเป็นตัวเลือกเดียว อ่านครั้งเดียวบน `div_big` ใหม่จากครึ่งสุดท้าย 84 ข้อ x 2 แล้วไม่ได้รับการยืนยัน (กฎ +6 / -6, reader +5 / -5) และไม่ถูกหยุดบน fresh-1201 (100 / 100 ทั้งคู่) ไม่มี flag ใดในสองตัวนี้อยู่ใน best config ซึ่งยังเป็น `stack` ([best config](#best-config-1)) สี่รอบ (168 ข้อ) แต่ละ arm เทียบกับ `stack` ของรอบตัวเอง วิธีอ่านล็อกไว้ก่อนโทเค็นแรกของ W5c (สองรอบสุดท้าย) และนี่เป็นการดูครั้งที่สามของ arm เหล่านี้ โดยการขยายแต่ละครั้งล็อกไว้ก่อนโทเค็นของมัน reader error 0 และทุกคำตอบจบด้วย stop สาม arm ใช้ `stack` ชุดเดียวกัน: ชนะ 4 และแพ้ 1 ตาม reader เป็นคู่เดียวกันในทั้งสาม ถ้าตัดออก `--closing-line` +10 / -2 และ `--relation-put` +10 / -4 (p 0.09) ตาม reader และผลตามกฎของ `--relation-put` ขึ้นกับคู่เดียว (+12 / -5 คือ p 0.07) seed เดียวกันไม่ได้ทำให้ทางเดินเหมือนกันข้าม arm บน server นี้: คู่ที่แยกทาง (310-313 จาก 336 คู่ต่อ arm; อีก 23-26 คู่ได้ token ตรงกันทั้งคำตอบ) แยกกันที่มัธยฐาน 80-89 token และไม่มีคู่ที่ผลต่างกันคู่ไหนที่การลงมือของ arm เกิดก่อนจุดนั้น การนำจึงอ่านเป็นผลของ config โดยรวม ไม่ใช่คำตอบที่การลงมือเปลี่ยน (ERRATA MR-57, MR-78) วัดไว้ข้างกันแต่ยังไม่เห็นผล: การกดโทเค็นของค่าที่รู้ว่าผิดที่ `=` (`--suppress-wrong`) +12 / -6 ตาม reader (p 0.12) +8 / -6 ตามกฎ ไม่ถูกหยุด และใช้ token มากขึ้น 22% (95% 1.07-1.39) โดย +226 k อยู่ใน 80 คำตอบที่มันลงมือ และ +426 k อยู่ในคำตอบที่มันไม่เคยลงมือ ส่วนที่เพิ่มจึงไม่ได้มาจากการลงมือของมันอย่างเดียว ข้อเท็จจริงเรื่องตัวประกอบตอนไล่หาร (`--factor-fact`) วัดแยกด้วย fork test ที่จุดลงมือ ได้ +3 / -2 ตาม reader (p 0.5) และใช้ token น้อยลง 13% หลังจุดตัด ที่ถูกหยุดด้วยกฎหยุดบนครึ่งที่ใช้วัด: การปิดเมื่อคำตอบที่เสนอตรวจแล้วว่าถูก (+3 / -10 บน `mul_div_longer`) และการเปิดการตรวจบนทางที่พิสูจน์ว่าผิด (+2 / -5)
[^th-r9]: หมายเหตุ: 3 คำตอบของ General ใส่กล่องเป็นทศนิยมที่ปัดแล้วของเฉลยที่เป็นทศนิยมจบไม่ได้ จึงนับผิดพร้อมหมายเหตุ (`-1.9886`, `-1.9887` สำหรับ `-73388/36903`; `0.00456226` สำหรับ `5647/1237763`; ERRATA MR-51) frozen9 อ่านผลไปแล้ว ตอนนี้จึงเป็นข้อพัฒนา
[^th-time-a]: หมายเหตุ: วินาทีต่อคำตอบ ตอนที่รันพร้อมกัน 16 คำตอบ ทั้งสองฝั่งรันบนเครื่องเดียวกัน แต่ไม่ได้จับเวลาแบบ ABBA
[^th-cap]: หมายเหตุ: โมเดลปกติรันโดยมีเพดาน 4,096 token และมี 20 คำตอบที่ชนเพดาน ปิด thinking และ greedy คำตอบที่ถูกตอนไม่มี MIP แต่ผิดตอนมี MIP มี 1 คำตอบ (`add_or_sub_big-5409`) กฎ hand-off ตั้งขึ้นระหว่างอ่าน 160 ข้อชุดเดียวกันนี้ และโมเดลปกติรันซ้ำ 2 รอบบนเครื่องนี้ได้ 114 กับ 118 ผลจึงขยับได้ไม่กี่ข้อระหว่างรอบ โหมดนี้ใช้กับโจทย์คำนวณตอนปิด thinking บน LiveBench ตัวอ่านโจทย์เจอการคำนวณที่โจทย์เขียนไว้ 0 จาก 568 ข้อ จึงใช้ได้เฉพาะเมื่อตัวโจทย์เป็นการคำนวณ ขั้นแรกของโหมดนี้ขอให้เขียนการคำนวณทั้งหมดเป็นนิพจน์เดียว (`--whole-hint`) ซึ่งเป็นบรรทัดแบบที่กฎห้าม hint กันไว้นอก General Style โหมดนี้จึงเป็นตัวเลือกที่อยู่นอก `stack` ให้คะแนนใหม่เมื่อ 2026-11-25 ด้วยตัวให้คะแนนแบบแน่นอน (`tools/igc/exact_score.py`): กฎของรอบนั้นนับ 3 คำตอบที่กล่องเป็นค่าเฉลยว่าผิด ตัวเลขจึงเป็น 157 กับ 120 ([ERRATA](docs/ERRATA.md) MR-42)
[^th-flash]: หมายเหตุ: รันแบบ greedy บนเครื่องนี้ ซึ่งให้ token ซ้ำเดิมทุกตัวไม่ได้ จึงเทียบเป็นยอดรวม ไม่ได้เทียบทีละข้อ รอบนี้ใช้ engine รุ่นก่อนแก้ parser อีก 2 จุด (binding token กับตัวอักษรที่ติดกัน) บน GSM8K token เท่าเดิม แต่เวลาต่อ token สูงขึ้นประมาณ 5% เมื่อเปิด MIP ชุดเหล่านี้ไม่มีความแม่นยำที่เพิ่มขึ้น เพราะโมเดลคิดเลขเองถูกอยู่แล้ว ที่ขยับคือ token กับเวลา
[^th-tool]: หมายเหตุ: ข้อละ 1 คำตอบแบบสุ่ม ฝั่งไม่เปิดรันบน A100 บัญชีหนึ่ง ฝั่งเปิดรันอีกบัญชีหนึ่ง HLE (10 ข้อ) ได้ 4 / 4 ที่ 1.05 เท่า การเรียก tool เกือบทั้งหมดเกิดหลังการคิดจบแล้ว token ที่ลดได้ส่วนใหญ่จึงมาจากบรรทัด prompt ของ tool route มากกว่าจากการเรียก tool
[^th-detect]: หมายเหตุ: ตัวตรวจจับเหล่านี้แค่อ่าน ยังไม่ได้ลงมือทำอะไร การใส่ค่ายังรอ `=` และการ parse ที่ตรงเป๊ะ router ต้องใช้ engine ที่เปิดให้อ่าน ส่วน probe ของ hidden state ยกเลิกแล้วเมื่อ 2026-11-25 (ยุ่งยากและได้ผลไม่พอ)
[^th-cover]: หมายเหตุ: `cover-cap` บน A100 วัดจากการ replay trace ที่เก็บจาก A100 อย่างเดียว (ERRATA MR-30) ส่วนตอนรันจริง มันทำงานเป็นส่วนหนึ่งของตัวปิด loop ใน frozen9 และใน `stack` บน PC layer
[^th-r7]: หมายเหตุ: วัดด้วยการใส่ค่ากับตัวปิด A, B และ V7 (รอบเดียว) จากนั้น shape cap รันกับ 3 ข้อที่ยากที่สุด ส่วน cover cap บน A100 มีแค่ผล replay ตัวปิดทุกตัวทำงานพร้อมกันใน `stack` บน PC layer
[^th-shape8]: หมายเหตุ: ในการหารยาวข้อหนึ่ง ทุกครั้งที่ผลหารได้หลัก 0 รอบนั้นจะสั้นลง cycle แบบตรงตัวจึงไม่เกิด และ shape cap นับไม่ถึงเกณฑ์ cover cap สร้างมาเพื่อเคสนี้และหยุดได้ใน replay
[^th-cuda]: หมายเหตุ: เวลาวัดจากตัวคำนวณบวก ลบ คูณจำนวนเต็ม (งานละ 4 ครั้ง) อีกสองตัวตรวจแค่ความถูกต้อง ไม่ได้จับเวลา ข้อความของโมเดลเรียกถึงได้ 18 จาก 387 ฟังก์ชันของ MathBackend ที่เหลือเรียกได้จากโค้ด
[^th-pairing]: หมายเหตุ: ฝั่งตัวปิด loop กับฝั่งใส่ค่าอย่างเดียวรันในรอบเดียวกัน ข้อเดียวกัน seed เดียวกัน ส่วนโมเดลปกติมาจากอีกรอบ เนื่องจาก vLLM ให้คำตอบซ้ำเดิมข้ามรอบไม่ได้ (#21) ต่างกัน 1–2 คำตอบจึงอยู่ในช่วงที่ผลแต่ละรอบแกว่งได้ คำตอบของโมเดลปกติให้คะแนนด้วยกฎปัจจุบัน (27 จาก 48 ส่วนกฎที่เก็บไว้ตอนรันให้ 24 ดู ERRATA MR-69)
[^th-tokens]: หมายเหตุ: token รวมทุกคำตอบ โมเดลปกติ 631k ใส่ค่าอย่างเดียว 754k เมื่อใช้ตัวปิด loop 936k เพราะมีคำตอบที่คิดจนจบมากขึ้น และคำตอบที่วิ่งจนเต็ม context คำตอบเดียวกินไป 210k–262k ส่วนเลขคณิต มัธยฐานของคำตอบที่ถูกอยู่ที่ 8,371 token (เมื่อใช้ตัวปิด loop) เทียบกับ 7,191 token เพราะมีอีก 7 คำตอบที่ตอนนี้คิดจนจบได้ ในเครื่องมือทดสอบ ฝั่งตัวปิด loop ได้ 25.7 token/s ต่อคำตอบ ส่วนโมเดลปกติได้ 37.9 เพราะ `tir4b` ต้องจบ request ทุกครั้งที่เจอ `=` แล้วเริ่ม request ใหม่หลังใส่ค่า ใน engine ของ Strata การใส่ค่าเกิดอยู่ใน decode loop (`include/strata/core/igc_inline.hpp`) และยังไม่ได้จับเวลา
[^th-ordinary]: หมายเหตุ: ประเภทอื่นในการเทียบชุดเดียวกัน คูณหารต่อกัน 1.01 นิพจน์ผสมยาว 1.13 (โมเดลตรวจค่าที่ได้รับซ้ำ) MATH-500 ระดับ 5 0.98 รวมทั้ง 170 คู่ 0.97 (ใช้ token น้อยลง 93 คู่) คะแนนในรอบนั้น แบบใส่ค่าอย่างเดียวไม่มีตัวปิด loop ได้ 197 จาก 240 ส่วนโมเดลปกติได้ 209 ทุกข้อที่ผิดในทั้งสองฝั่งเกิดจากการวน ซึ่งเป็นสิ่งที่ตัวปิด loop มีไว้แก้
[^th-recheck]: หมายเหตุ: อีก 1,208 ครั้ง (ราก mod ฟังก์ชัน) อยู่นอกขอบเขตที่วิธีตรวจซ้ำนี้คำนวณได้
[^th-lost]: หมายเหตุ: มี 2 คำตอบที่ถูกในฝั่งใส่ค่าอย่างเดียว แต่ผิดเมื่อใช้ตัวปิด loop ทั้งสองเป็นโจทย์ MATH ระดับ 5 ที่ V7 ปิดการคิดที่ 8,433 และ 6,582 token ส่วนตอนไม่มีตัวปิด loop โมเดลคิดจนตอบถูกที่ 42,974 และ 31,518 token การปิดที่จบด้วยคำตอบผิด: A 8 จาก 21, V7 6 จาก 17, B 6 จาก 6 (B ทำงานเฉพาะกับคำตอบที่วนอยู่แล้ว)
