# The Python mini-sandbox: draft plan (2026-12-01)

> **Correction (master agent, 2026-12-01):** the Sandbox arms did run live once on this build, on Colab L4: session 3 m1 (`results/bed4/m1-final.txt`, 11 MATH-500 L1-4 q): `tool` and `fence` lost 4 and 5 pairs to control (stuck meta-loops), `open` opened 0 of 9, `open-cr` 0 / 0. Statements below that no Sandbox arm ran live are wrong; the mechanism order starts from these losses (a block the model opens can end in a loop of programs).

Status: **draft**, written by a subagent for the master agent; nothing in it is built or run. Scope ruled by the developer on
2026-12-01: "Sandbox ให้ทำแค่ minisandbox สำหรับ python ก่อนใน phase แรกเท่านั้น" (in this first phase the Sandbox is only a
mini-sandbox for Python); the focus of the phase goes to the other modules (Search, Tools, MCP Adapter, Syntax). The aim the
developer gave MIP-Sandbox as a whole (master plan, "MIP's modules") stays the final goal; this plan covers only its first, Python,
single-answer part. Binding rules: `AGENTS.md` (evidence before mechanisms, the testing line of 2026-11-29, the rule of voice, no
hints, model code only on a VM or in `--box`, every constant sourced, the PC layer first).

**The mini-sandbox, defined for this plan:** inside one answer, short Python runs where the model reasons about a program: a program
the question gives, or a block the model writes in its thinking. It runs in an isolated kernel (the box on this PC, or a throwaway
VM), and what software computes from the run (a printed value, a verdict on a claim, an error) comes back into the thinking under the
rules that hold for MIP-Math. No project, no files of the user's, no other language, no state across turns.

## 1. What exists today, and what does not

Each result carries its build label (`docs/INDEX.md`, "Model builds"). **No coding result exists on 4B NVFP4 W4A8 · llama.cpp+MIP ·
PC layer**, the build the next measurement runs on.

| What | Where | Measured | Build · engine · machine |
|---|---|---|---|
| Real-Python kernel and the isolation box (AppContainer + Job Object, no network, 2 GB / 3,600 s for the server's box) | `serve/sandbox/exec_bridge.py`, `isolation.py`, `kernel_main.py`, `serve/reasoning_tool.py` (`box_factory`), **in this repo** | box start 13.0 ms mean; 101 escape tests pass (mechanics only, our own programs; mip-research#7) | the developer's PC, Windows 26300, no model |
| tir4b's block rules: `--execute` (every block runs, output block cut at `SHOWN = 1024` bytes, the engine's `kShownOutput`), `--box`, `--native-tool`, `--force-after`, `--close-fit`, `--close-repeat` | `tools/igc/tir4b.py` (`run()` refuses `--execute` without `--box` unless on a throwaway VM) | `--native-tool --system`: called on 2 of 9 rows; forced block + close 56 vs 58 of 82 (base), the model opened a block itself 2 times in 82 rows; none beat its control | 4B bf16 · vLLM · A100 (mip-research#12) |
| `--sandbox-available tool|fence` (G9: the Sandbox only made available, no hint) | `tools/igc/tir4b.py`, `scripts/colab/run_sandbox_available.sh` | prepared, **not run**: Colab session 3, which carried it, was never opened (its plan's title); the bed 4 Colab sessions of 2026-11-27 ran mathematics arms only, `--sandbox-open` "off: not set in this arm" in their reports | none |
| `--sandbox-open bias|force` (G11: the fence opened alone where the gate reads a block would pay) | `tools/igc/tir4b.py` | tests with a fake kernel only | none |
| `--sandbox-gate` (G8, count only, never acts) | `tools/igc/sandbox_gate.py` | replay of 144 stored answers; on in the record-only set of every bed 4 arm (`block would pay` read 2 times under `bx-best`, 7 under `stack`, W6-MATH) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (mathematics only) |
| Answer class of a run's output (`guided by software` when the final value is a printed line) | `tools/igc/answer_class.py` | counts only | — |
| LiveCodeBench test scorer (its own `grade_call_based` / `grade_stdio`, under CPython; "never on the developer's PC") | `tools/igc/lcb_score.py` | used on the Flash-Next LCB runs | — |
| Offline checkers: CPython against the interpreter, hypothesis reader | `tools/igc/sandbox_oracle.py`, `hypothesis_read.py` | 577 programs, 0 mismatches | — |
| Forced block at 512 tokens + close after a print | Strata-xeno xeno/mip-sandbox (engine) | 0.508x tokens, 77 vs 73 of 98 (p 0.29: no accuracy gain); on LCB hard the close **loses** (17 -> 14 of 20) and was ruled out for coding | Flash-Next IQ2_XS · Strata-xeno (the developer's PC); LCB: Flash-Next IQ2_XS · Strata-xeno (Colab A100) |
| Hypothesis-loop rules (draft, expect, why, gate, pass-close), tool route | Strata-xeno xeno/mip-sandbox | LCB hard 10, greedy: 8-9 vs 7 of 10; "a real mismatch, then a pass" 0 in every arm | Flash-Next IQ2_XS · Strata-xeno (Colab A100) |
| C1 bounded interpreter (Python subset in the engine) | Strata-xeno xeno/mip-sandbox, **not on this disk** | HumanEval held-out half 78 of 82 match CPython, 0 mismatch | engine only |

Built 2026-12-01: the scorer for a program's output, suite `code_output` in `tools/igc/suite_score.py` (CRUXEval's own `==`), and
the CRUXEval-O row builder `scripts/pc/cruxeval_rows.py` (ids and counts: `results/modules-1201/cruxeval-rows.json`).
Not built: a row builder for any other coding set in tir4b's row format; a checker of a trace claim the model writes in its thinking; any
mechanism that runs **the question's** program (every tir4b path runs only blocks the model wrote); a run of any kind on the PC
layer on code. From the docs only, not read here (not on this disk): the project workspace and `sandbox_*` tools, the MIP Adapter
(both Strata-xeno branches). A doc fault found: `docs/sandbox.md` says `--execute` / `--box` need Strata-xeno on `PYTHONPATH`;
`serve/sandbox/` is in this repo now and its imports are its own (`serve.sandbox.*` and the standard library; read here), so that line is stale (fix it with the next docs commit).

Every hint-carrying string of the engine's sandbox is outside the General Style (`AGENTS.md`, "no hints at all"; master plan T26):
`Need a short Python program here.` (`tir4b.OPEN_LINE`, `kOpenBlock`), the why line, the gate line, the falsify, verify and brute
lines, `--hint-calc`'s CoRT hint and trust line, `--loop-hint`. They return only as labelled comparison arms, and the close after a
print is out for coding (ruled on LCB hard, above). What stays allowed: the fence alone (`--sandbox-open`), a line that only states
the tool exists and how it is called (`AVAILABLE_FENCE`, `PYTHON_TOOL_PLAIN`), the runner's plain reply.

## 2. The failure cases, stated without any set's wording

Each case is stated from the structure of the task. How a control first pass counts it is given beside it; every count is written
as answers **and** distinct questions and families.

| Case | Statement | How control's first pass counts it |
|---|---|---|
| P1 | The model is given a program and an input and states what the program returns or prints, and the value is wrong | final answer against the program's true output: wrong answers, distinct questions |
| P2 | While tracing a program by hand, the model writes an intermediate value (a variable after a step, a loop's count, a list's state) that the program does not reach at that point, and goes on from it | needs the trace-line checker (M2, not built): first false trace line per wrong answer, as T13 does for mathematics; until it exists, read by hand on a sample, stated as such |
| P3 | The model writes a program that does not run: it does not parse, or it raises on the inputs the question states | each final program parsed (`ast.parse`, runs nothing) and, in the box or on a VM, run on the question's own examples: parse failures and exceptions by class |
| P4 | The model writes a program that runs but returns a wrong value on an input the question states (its own examples) | the question's examples run against the final program: failing examples; then the set's hidden tests (pass / fail) |
| P5 | Given a failing program, the model changes it without having found the cause, and the change does not make the failing case pass | repair set: final program against the tests that failed before the change: fixed / not fixed / something that passed now fails |
| P6 | The model re-traces or re-checks the same program again and again (a loop) | the loop census the PC layer already records (`--loop-onset`, `--unified-detect` in the record-only set) on these answers |

Losing state across turns is not a mini-sandbox case (one answer, one turn); it belongs to the later phase (section 7).

## 3. The test beds

Checked on 2026-12-01 from each set's Hugging Face card (licence tag, rows, columns); nothing was downloaded. "Fixed computation"
is `AGENTS.md`'s test-bed rule: a set where each question is one fixed computation measures software answering, not MIP guiding
the model's reasoning, so it is reported as such and is never the only bed.

| Set | Cases | Licence | Size | Scoring | Model code to score? | Fixed computations | Split key |
|---|---|---|---|---|---|---|---|
| CRUXEval-O (`cruxeval-org/cruxeval`) | P1, P2, P6 | MIT (card tag) | 800 functions, columns `code, input, output, id` | the predicted output parsed as a Python literal (`ast.literal_eval`, executes nothing) against the gold `output`; compared by Python `==` as the set's own harness does (`assert {output} == {prediction}`, read in its `evaluation/utils_general.py`, commit 190faf16, 2026-12-01), so `1`, `1.0` and `True` match there and here; the harness evaluates the model's text, the literal read does not; the type-strict compare is recorded beside the score as `code_output_strict`; **plus the API reader** (a written answer, rule 7) | no | 100 % | `id` |
| LiveCodeBench code execution (`livecodebench/execution-v2`) | P1, P2 (the held-out wording: written from other sources) | "cc", the variant **unchecked** | 479 rows, with `question_id`, `difficulty`, `numsteps` | as CRUXEval-O, plus the reader | no | 100 % | `question_id` (whether several rows share one question is **unchecked**; keyed by it either way) |
| HumanEval+ (`evalplus/humanevalplus`) | P3, P4, P6 | Apache-2.0 (card tag) | 164 tasks, extended tests | by tests, no reader needed | **yes** (box or VM) | 0 % | the HumanEval task number |
| HumanEvalFix, Python split (`bigcode/humanevalpack`, columns `buggy_solution`, `bug_type`, `test`) | P5 (and P3, P4) | MIT (card tag) | 164 per language (6 languages, only Python in this phase) | by tests, no reader needed | **yes** | 0 % | the HumanEval task number (shared with HumanEval+, so one task never sits in two halves) |
| LiveCodeBench test output prediction (`livecodebench/test_generation`) | P1 on a stated input of a described function | "cc", variant **unchecked** | 442 rows | literal compare, plus the reader | no | each row one fixed computation given a correct program, but no program is shown | `question_id` |
| Not used: DebugBench (`Rtian/DebugBench`, Apache-2.0, 4,253 rows, C++/Java/Python) | P5 | | | its schema has no test column; by its paper it is judged by LeetCode's online judge (**unchecked**) | — | — | — |

**The split, fixed before any row is read:** the rule of `scripts/pc/bed4_split.py`, `half(key)`: the first hex digit of
`sha256(key)` in 0-7 goes to the arm half, 8-f to the final half. The key is the **problem**, not the row: the HumanEval task number
across HumanEval+, HumanEvalFix and every language; LiveCodeBench's `question_id`; CRUXEval's `id`, salted (`sha256("cruxeval-" + id)`, the row id `cruxeval-<id>`; 2026-12-01, before any row was read). A fresh set nobody has read is
held back for the confirmation (the testing line, step 5): LiveCodeBench rows dated after every row already used, or the
generated programs below.

**Rows already read are development rows, never in a measured half:** HumanEval tasks 0-39 and its even half, the 14 long HumanEval
tasks, the 40 HumanEvalFix tasks of the forced-call run, and every LiveCodeBench hard row of mip-research#3, #8 and #12 (10, 20 and
30 rows). Their ids are listed in the rows file before the split; they are dropped from both halves.

**Generated programs (T17's rule carried over):** small Python programs drawn from a grammar (loops, lists, dicts, strings, integer
arithmetic), with the difficulty stated by the structure (number of steps executed, nesting depth), the oracle being CPython in the
box, which is not the code under test. They give P1 and P2 on rows no set's wording wrote, and the fresh set of the confirmation.
A generator is code we write, so running its programs is not model code; it is still run in the box.

## 4. The first measurement

The testing line of 2026-11-29, step 1: control's first pass finds where the plain model falls short. It needs only the fetch of
the set from the developer (section 6), no program run: **CRUXEval-O, arm half, control only, scored by the literal compare and the
API reader.** Prerequisites (none built by this plan; `tools/` and `scripts/` untouched), each fixed before any row is read:
(1) the question template: the set's own task (the function, the input, the request for the output), no added sentence, written
down with its source; (2) the answer-extraction rule, written before reading: the last fenced or boxed Python expression of the reply
after the thinking, else the right-hand side of the last `== ...` or `returns ...` line, read by `ast.literal_eval`, anything else
unread (wrong by the rule, then the reader decides); (3) a row builder (`scripts/pc/cruxeval_rows.py`: the set's rows to tir4b rows,
suite `code_output`, the split applied, the development ids dropped) and the scorer in `select_rows.right` for that suite, with unit
tests on generated literals (the oracle: CPython's own `repr` round trip); (4) a check that `tools/igc/answer_check.py` handles the
new suite (a code output is not a number); (5) the whole unit suite and the PC preflight on the changed tree. Stage 0 also gates the
scorer on real replies: every answer where rule and reader disagree is read before stage 1.

**Sizing.** No tokens-per-answer is measured for this build on code. A proxy only: Flash-Next spent 63,392 tokens on 38 HumanEval
tasks (about 1,700 a task; another model, engine and task kind). So the run starts with a **stage 0 pilot** that measures it:

- Stage 0: 20 questions of the arm half (the first 20 in hash order) x 2 seeds = 40 answers. Minutes = tokens / total tok/s. The
  RTX 5060 Ti measured 124 / 144 / 154 tok/s at `-np 4 / 6 / 8` (`docs/benchmarks.md`, 2026-11-11); with 12 in flight (`pc_compare.sh`
  default) the total is unmeasured, so 144 is used. At 2,000-8,000 tokens an answer (an **assumed** range, not a measurement): 80k-320k tokens, 9-37 minutes; one answer of
  50,000 tokens at about 23 tok/s per slot alone is 36 minutes, so the stage is capped at 60 minutes, and stopped then.
- Stage 1, only after stage 0 is read: the rest of the arm half (about 400 questions; the exact count is `half()` over the 800 ids)
  x 2 seeds. Minutes = 800 x the pilot's mean tokens / 144 / 60 (at 3,000 tokens: about 4.6 h). Its size is cut to what the
  power rule (T12) needs, once the pilot gives control's accuracy: no stage is spent where the expected discordant pairs cannot
  reach p < 0.05.

**The nine-item report, draft for stage 0** (to be filled with the real numbers before the start):

1. **How many:** 40 answers = 20 questions x 2 seeds x 1 arm (control).
2. **From which sets:** CRUXEval-O (`cruxeval-org/cruxeval`, MIT), arm half by `sha256("cruxeval-" + id)[0]` in 0-7; rows file
   `C:\Users\xenod\mip-work\sets-rows\cruxeval\cruxeval-pilot.jsonl` (outside the repo; built by `scripts/pc/cruxeval_rows.py`).
3. **Difficulty:** as the set states none, the program's executed steps are reported per row (counted after the run, in the box,
   only once the developer allows the set's code to run; else not reported).
4. **Kind:** output prediction of short Python functions (strings, lists, dicts, integer arithmetic); every question one fixed
   computation.
5. **Expected time:** 9-37 minutes, cap 60 (the proxy and the measured 144 tok/s above); longer with another program on the 5060 Ti
   or an answer that loops.
6. **Graphics card:** RTX 5060 Ti alone (GPU 1); the 4070 SUPER free for the desktop.
7. **Engine and build:** llama.cpp `1deefcca3` + the MIP patch, `C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe` (sm_89),
   `qwen35-4b-nvfp4-axion.gguf`; label **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; server `-np 13 -c 393216 -kvu -fa on -ctk q8_0
   -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2` (`scripts/pc/pc_compare.sh`, GPU 1 defaults).
8. **What is tested and why:** no mechanism. The purpose is step 1 of the testing line: how often, and on which programs, the plain
   model mis-predicts an output (P1), how many tokens it spends, how often it loops (P6); and the measured tokens per answer that
   size stage 1. A result near 100 % right means no room on this set for P1, and the bed moves to the harder rows (LiveCodeBench
   execution, generated programs with more steps).
9. **Flags** (`pc_compare.sh`, arm `control`): `tir4b.py run --model q4b-hf --server ... --rows ... --samples 2 --seed 1 --ids
   --live 12` (sampling T 0.6, top-p 0.95, top-k 20: `tir4b.SAMPLING`, the model card's); no `--max-tokens` (full context); the
   record-only set `--channel` (the token channel open, nothing steered), `--stream-detect` (the stream readers record, never act),
   `--unified-detect` (the unified detector counts), `--loop-onset` (records where a loop starts), `--sandbox-gate` (records where a
   block would pay; never acts), `--exact-score` (the three-valued exact scorer beside the rule; for mathematics, records only here).
   No `--execute`, no `--box`, no `--sandbox-*` acting flag. Then the API reader on every answer.

## 5. The mechanisms, in order of the cases they reach

**No wrong coding answer is on record for this build, so every reach number is "unknown until the first pass", and this order is
provisional.** The first pass fixes it: each mechanism's reach is the number of wrong answers (distinct questions, families) whose
first false line or final value it could have changed, counted on the arm half only. A mechanism with reach 0 on the first pass is
measured apart on a set chosen for its case, never dropped (narrow coverage is still coverage).

Every mechanism acts only where software's result is exact (a run that finished, deterministically); it refuses a program that
reads the clock, randomness, hashing order of a `set` of strings, the environment, files, the network or stdin it was not given;
every value it puts is checked again independently (CPython outside the run that produced it, on the VM or in a second box), and
every act is reported by class of answer.

| # | Mechanism | Case | Engine points | Model-dependent parts, read from | Without optional signals | Voice | Gate |
|---|---|---|---|---|---|---|---|
| M1 | **The question's program is software's fixed computation.** Where the question gives a program and an input, software runs it in the box and holds the result. Three uses, measured as three arms: (a) the model's stated output checked against it, a verified candidate closing the thinking (G12's rule); (b) the value steered where the model writes the output (as an inline value); (c) answered at once with no thinking (X9's rule, class written by software) | P1 | token stream; logits before the sampler (the bias of a steered value); finish reason | tokenizer and chat template; thinking marks (read from the template, as `thinking_open` does) | text only: (a) and (c) need no signal; (b) needs the logits, else a text put | the value alone, as the model's own token; no word, no tag | 0 wrong values on the arm half's replay; refusal on every nondeterministic program (tested on generated cases); fork test at the act; then a paired run, pass rule (lead >= 2, p < 0.05, rule and reader). Needs the developer's word on running the set's code (section 6) |
| M2 | **A trace claim checked.** A line of the thinking that states a variable's value at a point of the program (`after the second pass, total = 7`) is read as (variable, point); software runs the program under a tracer to that point; on an exact mismatch it steps back to before the value and steers the program's value (the rule of 2026-11-25, a false step stepped back), or, where the point is ambiguous (which iteration), refuses | P2 | token stream; logits; slot state (the step back is a continuation from a cut text) | none beyond the tokenizer; the reader is built from Python's notation, not from a model's phrasing | text only | the value alone; where only falsity is known, the check opened in the model's own manner and its values steered (G13's rule) | the reader's precision on a stratified read sample, fires on right answers 0 (or each read), tested on wordings it was not written from (LiveCodeBench execution, generated programs); then as M1 |
| M3 | **The model's own block run** (existing: `--execute`, and `--sandbox-available fence` / `tool`, G9): measured first as how often the 4B opens a block on code questions unforced; the run's output comes back as the runner's plain reply (the tool's turn) | P1, P3, P4 | token stream; finish reason (the closing fence) | the tool format (Qwen's `<tool_call>`, read from the chat template) | text only | the runner's reply stays plain; no instruction (`[the run printed nothing]` is the current text) | G9's stop rule: a mode that opens a block on at most 2 of 20 answers does not go on; model code: box or VM |
| M4 | **The fence opened alone** (existing: `--sandbox-open bias|force`, G11) where the gate reads that a block would pay; the model writes the program | P1, P3, P4 | logits (the bias on the fence tokens at a line start, +ln(H/C), one step) or a forced fence | the fence's tokens, from the tokenizer | `force` needs no signal; `bias` needs the logits | the fence only, no sentence | G8's precision on code answers read by hand first (unmeasured); fork test fence against none; per class |
| M5 | **The model's draft run on the question's own examples.** When a block the model wrote defines the function the question asks for, software runs it on the examples the question states (inputs and their stated outputs: a check against the question, exact); on a failing example it steps back and names the path false with the failing input and both values (G13's rule: the condition that fails, with both sides); on all passing, **nothing closes** (the close after a print is out for coding; examples passing proves nothing) | P4, P5 | token stream; logits; slot state | the examples' reader works on the docstring notation (`>>> f(x)` / `f(x) == y`), read from Python's notation | text only | the fact alone (`f([3, 1]) gives [1, 3], not [3, 1]` in plain notation), measured as silent / fact / fact with a sentence (the G13 arms), the sentence a comparison arm | model code: box or VM; 0 acts on a draft that passes the hidden tests (or each read); paired run on HumanEval+ / HumanEvalFix by tests |
| M6 | **A block that does not parse**, found by `ast.parse` (runs nothing, so it needs no box); stepped back at the first failing line with its error as a fact | P3 | token stream; slot state | none | text only | the fact alone (the line and the parser's error), same three G13 arms | 0 false flags on generated valid programs (the oracle: CPython's own compile); overlaps MIP-Syntax (grammar constraint inside a code block), so the two are measured apart before either is kept |

The antiloop (P6) needs no new mechanism first: the loop kinds of MIP-Antiloop are measured on these answers by the record-only set,
and a code-specific kind (the same trace repeated) is added only if the census shows it, per "loops are of several kinds".

**Isolation.** Nothing in M1-M5 runs bare CPython on this PC. The set's programs (CRUXEval's were generated by Code Llama 34B, by its
card, so they are code from outside) and the model's blocks run only in the AppContainer box (`--box`) or on a throwaway VM; the
box's known gaps stand (`docs/sandbox.md`, note `box`: a deny ACE does nothing against an AppContainer on 26300, the disk limit is a
poll, a box can read `C:\Windows`). M6 is the one act that runs no code.

## 6. What waits on the developer

1. **The network fetch of the sets** into `C:\Users\xenod\mip-work\minisandbox\` (outside the repo): CRUXEval (82.8 KB) for stage 0;
   later LiveCodeBench execution-v2, HumanEval+, HumanEvalPack.
2. **Running the set's own programs on this PC in the box** (CRUXEval's functions, generated by a model; the generated programs of
   section 3): needed for M1, M2, the trace analysis of P2 and the difficulty count; without it these move to a VM stage.
3. **Running model-written code on this PC in `--box`** (D1: approved once, 2026-11-04, for the five-layer test only): needed for
   M3-M5 and for scoring HumanEval+ / HumanEvalFix by tests; without it those stages wait for the next Colab session (rule 1b, one
   session for every ready test).

The order of the mechanisms, the arms and the gates are the advisor's call, not the developer's.

## 7. The later phase (not in this plan)

The whole-project, multi-language Sandbox (the developer's final goal: the trial edit, compile, test run and bug hunt of a whole
project moved into the thinking before the real edit, and the state kept across turns) follows once the mini-sandbox and the other
modules of this phase are measured. It needs the workspace and isolation design of 2026-11-02 brought up to the rules of 2026-11-26
and later, and its own test beds (SWE-bench Verified, SWE-bench Multilingual); it is not planned here.

---

# Python mini-sandbox: แผนร่าง (2026-12-01)

สถานะ: **ร่าง** subagent เขียนให้ master agent ยังไม่ได้สร้างหรือรันอะไรในแผนนี้ ขอบเขตตามที่ผู้พัฒนาตัดสินเมื่อ 2026-12-01: "Sandbox
ให้ทำแค่ minisandbox สำหรับ python ก่อนใน phase แรกเท่านั้น" ส่วนน้ำหนักของ phase นี้ไปอยู่ที่ module อื่น (Search, Tools, MCP Adapter,
Syntax) เป้าหมายที่ผู้พัฒนาให้ MIP-Sandbox ทั้งก้อน (master plan หัวข้อ "MIP's modules") ยังเป็นเป้าสุดท้าย แผนนี้ครอบแค่ส่วนแรกของมัน
คือ Python ภายในคำตอบเดียว กฎที่ผูกพัน: `AGENTS.md` (หลักฐานมาก่อนกลไก, แนวการทดสอบของ 2026-11-29, กฎเรื่องน้ำเสียง, ไม่มี hint,
code ของ model รันได้แค่บน VM หรือใน `--box`, ค่าคงที่ทุกตัวมีที่มา, PC layer ก่อน)

**นิยาม mini-sandbox ในแผนนี้:** ภายในคำตอบเดียว Python สั้น ๆ ได้รันตรงจุดที่ model คิดเกี่ยวกับโปรแกรม จะเป็นโปรแกรมที่โจทย์ให้มา หรือ
block ที่ model เขียนเองในช่วงคิดก็ได้ รันใน kernel ที่ถูกกั้น (box บน PC นี้ หรือ VM ที่ทิ้งได้) แล้วสิ่งที่ software คำนวณได้จากการรัน
(ค่าที่พิมพ์ คำตัดสินต่อข้ออ้าง หรือ error) กลับเข้าช่วงคิดตามกฎเดียวกับ MIP-Math ไม่มี project ไม่มีไฟล์ของผู้ใช้ ไม่มีภาษาอื่น
ไม่มี state ข้าม turn

## 1. สิ่งที่มีวันนี้ และสิ่งที่ยังไม่มี

ทุกผลมีป้าย build ของมัน (`docs/INDEX.md` หัวข้อ "Model builds") **ยังไม่มีผลด้าน coding เลยบน 4B NVFP4 W4A8 · llama.cpp+MIP · PC
layer** ซึ่งเป็น build ที่การวัดครั้งถัดไปจะใช้

| อะไร | อยู่ที่ไหน | วัดแล้ว | Build · engine · เครื่อง |
|---|---|---|---|
| kernel Python จริงและ box กั้น (AppContainer + Job Object ไม่มี network, box ของ server 2 GB / 3,600 วินาที) | `serve/sandbox/exec_bridge.py`, `isolation.py`, `kernel_main.py`, `serve/reasoning_tool.py` (`box_factory`) **อยู่ใน repo นี้แล้ว** | เปิด box เฉลี่ย 13.0 ms; escape test ผ่าน 101 ข้อ (กลไกเท่านั้น โปรแกรมของเราเอง; mip-research#7) | PC ของผู้พัฒนา Windows 26300 ไม่มี model |
| กฎ block ของ tir4b: `--execute` (ทุก block ได้รัน output ถูกตัดที่ `SHOWN = 1024` ไบต์ ตาม `kShownOutput` ของ engine), `--box`, `--native-tool`, `--force-after`, `--close-fit`, `--close-repeat` | `tools/igc/tir4b.py` (`run()` ปฏิเสธ `--execute` ที่ไม่มี `--box` เว้นแต่อยู่บน VM ที่ทิ้งได้) | `--native-tool --system`: เรียก 2 จาก 9 แถว; บังคับเปิด block + ปิด 56 เทียบ 58 จาก 82 (base), model เปิด block เอง 2 ครั้งใน 82 แถว; ไม่มีอันไหนชนะ control | 4B bf16 · vLLM · A100 (mip-research#12) |
| `--sandbox-available tool|fence` (G9: บอกแค่ว่ามี Sandbox ไม่มี hint) | `tools/igc/tir4b.py`, `scripts/colab/run_sandbox_available.sh` | เตรียมแล้ว **ยังไม่รัน**: Colab session 3 ที่จะรันมันไม่เคยเปิด (ตามชื่อแผนของมัน); Colab session ของ bed 4 เมื่อ 2026-11-27 รันแค่แขนคณิตศาสตร์ ใน report ของมัน `--sandbox-open` เป็น "off: not set in this arm" | ไม่มี |
| `--sandbox-open bias|force` (G11: เปิด fence อย่างเดียวตรงที่ gate อ่านว่า block จะคุ้ม) | `tools/igc/tir4b.py` | ทดสอบกับ kernel ปลอมเท่านั้น | ไม่มี |
| `--sandbox-gate` (G8 นับอย่างเดียว ไม่กระทำ) | `tools/igc/sandbox_gate.py` | replay คำตอบที่เก็บไว้ 144 คำตอบ; เปิดอยู่ในชุดบันทึกอย่างเดียวของทุกแขน bed 4 (`block would pay` อ่านได้ 2 ครั้งใต้ `bx-best`, 7 ครั้งใต้ `stack` บน W6-MATH) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (คณิตศาสตร์เท่านั้น) |
| class ของคำตอบที่ค่ามาจาก output ของการรัน (`guided by software` เมื่อค่าสุดท้ายคือบรรทัดที่พิมพ์) | `tools/igc/answer_class.py` | นับอย่างเดียว | — |
| ตัวให้คะแนนตาม test ของ LiveCodeBench (`grade_call_based` / `grade_stdio` ของมันเอง ใต้ CPython; "ห้ามบน PC ของผู้พัฒนา") | `tools/igc/lcb_score.py` | ใช้กับรอบ LCB ของ Flash-Next | — |
| ตัวตรวจ offline: CPython เทียบตัวแปลภาษา, ตัวอ่านสมมติฐาน | `tools/igc/sandbox_oracle.py`, `hypothesis_read.py` | 577 โปรแกรม ไม่ตรงกัน 0 | — |
| บังคับเปิด block ที่ 512 token + ปิดหลัง print | Strata-xeno xeno/mip-sandbox (engine) | token 0.508x, 77 เทียบ 73 จาก 98 (p 0.29: ความแม่นไม่เพิ่ม); บน LCB hard การปิด **เสีย** (17 -> 14 จาก 20) และถูกตัดสินว่าไม่ใช้กับ coding | Flash-Next IQ2_XS · Strata-xeno (PC ของผู้พัฒนา); LCB: Flash-Next IQ2_XS · Strata-xeno (Colab A100) |
| กฎ hypothesis loop (draft, expect, why, gate, pass-close) และทาง tool | Strata-xeno xeno/mip-sandbox | LCB hard 10 ข้อ greedy: 8-9 เทียบ 7 จาก 10; "ไม่ตรงจริง แล้วผ่าน" เป็น 0 ทุกแขน | Flash-Next IQ2_XS · Strata-xeno (Colab A100) |
| ตัวแปลภาษาแบบจำกัด C1 (Python subset ใน engine) | Strata-xeno xeno/mip-sandbox **ไม่อยู่บน disk นี้** | ครึ่งที่กันไว้ของ HumanEval ตรงกับ CPython 78 จาก 82 ไม่ตรง 0 | engine เท่านั้น |

สร้างแล้ว 2026-12-01: ตัวให้คะแนน output ของโปรแกรม suite `code_output` ใน `tools/igc/suite_score.py` (`==` แบบของ CRUXEval เอง) และ
ตัวสร้างแถว CRUXEval-O `scripts/pc/cruxeval_rows.py` (id และจำนวน: `results/modules-1201/cruxeval-rows.json`)
ยังไม่ได้สร้าง: ตัวสร้างแถวของชุด coding อื่นในรูปแถวของ tir4b; ตัวตรวจข้ออ้างเรื่อง trace ที่ model เขียนในช่วงคิด; กลไกใด ๆ ที่รันโปรแกรม**ของโจทย์**
(ทุกทางของ tir4b รันแค่ block ที่ model เขียน); การรันใด ๆ บน PC layer กับ code จากเอกสารเท่านั้น ไม่ได้อ่านที่นี่ (ไม่อยู่บน disk นี้):
project workspace กับ tool `sandbox_*` และ MIP Adapter (ทั้งสองอยู่บน branch ของ Strata-xeno) พบความผิดในเอกสาร: `docs/sandbox.md`
บอกว่า `--execute` / `--box` ต้องมี Strata-xeno บน `PYTHONPATH` แต่ตอนนี้ `serve/sandbox/` อยู่ใน repo นี้แล้ว และ import ของมันเป็นของมันเอง (`serve.sandbox.*` กับ standard library; อ่านที่นี่แล้ว) บรรทัดนั้นจึงเก่า
(แก้ใน commit เอกสารครั้งถัดไป)

ทุกข้อความของ sandbox ใน engine ที่มี hint อยู่นอก General Style (`AGENTS.md` "ไม่มี hint เลย"; master plan T26): `Need a short Python
program here.` (`tir4b.OPEN_LINE`, `kOpenBlock`), บรรทัด why, บรรทัด gate, บรรทัด falsify, verify และ brute, hint กับบรรทัด trust ของ CoRT
ใน `--hint-calc`, `--loop-hint` สิ่งเหล่านี้กลับมาได้แค่เป็นแขนเปรียบเทียบที่ติดป้าย และการปิดหลัง print ไม่ใช้กับ coding (ตัดสินจาก LCB
hard ข้างบน) สิ่งที่ยังทำได้: fence อย่างเดียว (`--sandbox-open`), บรรทัดที่บอกแค่ว่ามีเครื่องมือและเรียกอย่างไร (`AVAILABLE_FENCE`,
`PYTHON_TOOL_PLAIN`), คำตอบเรียบ ๆ ของตัวรัน

## 2. กรณีที่ล้มเหลว เขียนโดยไม่ใช้ถ้อยคำของชุดใด

แต่ละกรณีเขียนจากโครงสร้างของงาน วิธีที่ first pass ของ control นับอยู่ข้าง ๆ ทุกการนับเขียนเป็นจำนวนคำตอบ**และ**จำนวนโจทย์ที่ไม่ซ้ำกับจำนวนตระกูล

| กรณี | ข้อความ | first pass ของ control นับอย่างไร |
|---|---|---|
| P1 | model ได้โปรแกรมกับ input แล้วบอกว่าโปรแกรมคืนหรือพิมพ์อะไร แต่ค่าผิด | คำตอบสุดท้ายเทียบกับ output จริงของโปรแกรม: คำตอบผิด, โจทย์ไม่ซ้ำ |
| P2 | ระหว่างไล่โปรแกรมด้วยมือ model เขียนค่ากลางทาง (ตัวแปรหลังขั้นหนึ่ง, จำนวนรอบ, สถานะของ list) ที่โปรแกรมไม่ได้มีค่านั้น ณ จุดนั้น แล้วคิดต่อจากค่านั้น | ต้องมีตัวตรวจบรรทัด trace (M2 ยังไม่สร้าง): บรรทัด trace ที่เท็จบรรทัดแรกของแต่ละคำตอบผิด แบบที่ T13 ทำกับคณิตศาสตร์; ระหว่างที่ยังไม่มี อ่านด้วยมือเป็นตัวอย่าง และบอกไว้ว่าอ่านด้วยมือ |
| P3 | model เขียนโปรแกรมที่รันไม่ได้: parse ไม่ผ่าน หรือ raise บน input ที่โจทย์ให้ | parse โปรแกรมสุดท้ายแต่ละอัน (`ast.parse` ไม่รันอะไร) และรันบนตัวอย่างของโจทย์ใน box หรือบน VM: parse ไม่ผ่านและ exception แยกตามชนิด |
| P4 | model เขียนโปรแกรมที่รันได้แต่คืนค่าผิดบน input ที่โจทย์ให้เอง (ตัวอย่างของโจทย์) | รันตัวอย่างของโจทย์กับโปรแกรมสุดท้าย: ตัวอย่างที่ไม่ผ่าน; แล้วจึง hidden test ของชุด (ผ่าน / ไม่ผ่าน) |
| P5 | ได้โปรแกรมที่ล้ม model แก้มันโดยยังไม่พบสาเหตุ และการแก้ไม่ทำให้กรณีที่ล้มผ่าน | ชุดซ่อม: โปรแกรมสุดท้ายเทียบกับ test ที่ล้มก่อนแก้: แก้ได้ / แก้ไม่ได้ / ของที่เคยผ่านกลับล้ม |
| P6 | model ไล่หรือตรวจโปรแกรมเดิมซ้ำแล้วซ้ำอีก (loop) | สำมะโน loop ที่ PC layer บันทึกอยู่แล้ว (`--loop-onset`, `--unified-detect` ในชุดบันทึกอย่างเดียว) บนคำตอบเหล่านี้ |

การลืม state ข้าม turn ไม่ใช่กรณีของ mini-sandbox (คำตอบเดียว turn เดียว) ไปอยู่ใน phase ถัดไป (หัวข้อ 7)

## 3. ชุดทดสอบ

ตรวจเมื่อ 2026-12-01 จากการ์ดบน Hugging Face ของแต่ละชุด (ป้าย licence, จำนวนแถว, คอลัมน์) ไม่ได้ดาวน์โหลดอะไร "การคำนวณตายตัว" คือกฎ
เรื่องชุดทดสอบใน `AGENTS.md`: ชุดที่ทุกโจทย์เป็นการคำนวณตายตัวหนึ่งอย่างวัดการที่ software ตอบ ไม่ได้วัดการที่ MIP ชี้นำการให้เหตุผลของ
model จึงรายงานตามนั้น และไม่เป็นชุดเดียวที่ใช้

| ชุด | กรณี | Licence | ขนาด | การให้คะแนน | ต้องรัน code ของ model เพื่อให้คะแนนไหม | การคำนวณตายตัว | key ของการแบ่ง |
|---|---|---|---|---|---|---|---|
| CRUXEval-O (`cruxeval-org/cruxeval`) | P1, P2, P6 | MIT (ป้ายบนการ์ด) | 800 ฟังก์ชัน คอลัมน์ `code, input, output, id` | อ่าน output ที่ทำนายเป็น literal ของ Python (`ast.literal_eval` ไม่รันอะไร) เทียบกับ `output` ที่เป็นเฉลย; เทียบด้วย `==` ของ Python แบบที่ harness ของชุดทำ (`assert {output} == {prediction}` อ่านใน `evaluation/utils_general.py` commit 190faf16 เมื่อ 2026-12-01) `1`, `1.0` และ `True` จึงตรงกันทั้งที่นั่นและที่นี่; harness eval ข้อความของ model แต่การอ่าน literal ไม่ eval; การเทียบแบบเข้มเรื่องชนิดบันทึกไว้ข้างคะแนนเป็น `code_output_strict`; **บวก API reader** (คำตอบที่เขียน, กฎข้อ 7) | ไม่ | 100 % | `id` |
| LiveCodeBench code execution (`livecodebench/execution-v2`) | P1, P2 (ถ้อยคำที่กันไว้: เขียนจากแหล่งอื่น) | "cc" ยัง**ไม่ได้ตรวจ**ว่าแบบไหน | 479 แถว มี `question_id`, `difficulty`, `numsteps` | แบบ CRUXEval-O บวก reader | ไม่ | 100 % | `question_id` (หลายแถวเป็นโจทย์เดียวกันไหม **ยังไม่ได้ตรวจ**; ใช้ key นี้ทั้งสองกรณี) |
| HumanEval+ (`evalplus/humanevalplus`) | P3, P4, P6 | Apache-2.0 (ป้ายบนการ์ด) | 164 งาน test ที่ขยายแล้ว | ตาม test ไม่ต้องใช้ reader | **ใช่** (box หรือ VM) | 0 % | หมายเลขงานของ HumanEval |
| HumanEvalFix ส่วน Python (`bigcode/humanevalpack` คอลัมน์ `buggy_solution`, `bug_type`, `test`) | P5 (และ P3, P4) | MIT (ป้ายบนการ์ด) | ภาษาละ 164 (6 ภาษา phase นี้ใช้แค่ Python) | ตาม test ไม่ต้องใช้ reader | **ใช่** | 0 % | หมายเลขงานของ HumanEval (ใช้ร่วมกับ HumanEval+ งานเดียวจึงไม่อยู่สองครึ่ง) |
| LiveCodeBench test output prediction (`livecodebench/test_generation`) | P1 บน input ที่ให้ของฟังก์ชันที่บรรยายไว้ | "cc" **ยังไม่ได้ตรวจ**ว่าแบบไหน | 442 แถว | เทียบ literal บวก reader | ไม่ | แต่ละแถวเป็นการคำนวณตายตัวหนึ่งอย่างถ้ามีโปรแกรมที่ถูก แต่ไม่มีโปรแกรมให้ดู | `question_id` |
| ไม่ใช้: DebugBench (`Rtian/DebugBench`, Apache-2.0, 4,253 แถว, C++/Java/Python) | P5 | | | schema ไม่มีคอลัมน์ test; ตาม paper ตัดสินด้วย online judge ของ LeetCode (**ยังไม่ได้ตรวจ**) | — | — | — |

**การแบ่ง กำหนดก่อนอ่านแถวใด:** กฎของ `scripts/pc/bed4_split.py` คือ `half(key)`: ตัวแรกของ hex ของ `sha256(key)` เป็น 0-7 ไปครึ่งของแขน
8-f ไปครึ่งสุดท้าย key คือ**โจทย์** ไม่ใช่แถว: หมายเลขงานของ HumanEval ข้าม HumanEval+, HumanEvalFix และทุกภาษา; `question_id` ของ
LiveCodeBench; `id` ของ CRUXEval ใส่ salt (`sha256("cruxeval-" + id)` คือ id ของแถว `cruxeval-<id>`; 2026-12-01 ก่อนอ่านแถวใด) ชุดใหม่ที่ยังไม่มีใครอ่านเก็บไว้สำหรับการยืนยัน (แนวการทดสอบ ขั้น 5): แถวของ LiveCodeBench ที่ลงวันที่หลัง
ทุกแถวที่เคยใช้ หรือโปรแกรมที่สร้างขึ้นตามข้างล่าง

**แถวที่เคยอ่านแล้วเป็นแถวพัฒนา ไม่อยู่ในครึ่งที่วัด:** งาน 0-39 ของ HumanEval กับครึ่งเลขคู่ของมัน, งานยาว 14 ข้อของ HumanEval, 40 งานของ
HumanEvalFix ในรอบบังคับเรียก, และทุกแถว LiveCodeBench hard ของ mip-research#3, #8 และ #12 (10, 20 และ 30 แถว) id ของแถวเหล่านี้อยู่ในไฟล์
แถวก่อนการแบ่ง และถูกตัดออกจากทั้งสองครึ่ง

**โปรแกรมที่สร้างขึ้น (ยกกฎของ T17 มาใช้):** โปรแกรม Python เล็ก ๆ จาก grammar (loop, list, dict, string, เลขจำนวนเต็ม) ระบุความยากด้วย
โครงสร้าง (จำนวนขั้นที่รัน, ความลึกของการซ้อน) oracle คือ CPython ใน box ซึ่งไม่ใช่ code ที่กำลังทดสอบ ให้ P1 และ P2 บนแถวที่ไม่มีถ้อยคำ
ของชุดใดเขียน และเป็นชุดใหม่ของการยืนยัน generator เป็น code ที่เราเขียน การรันโปรแกรมของมันจึงไม่ใช่ code ของ model แต่ก็ยังรันใน box

## 4. การวัดครั้งแรก

แนวการทดสอบของ 2026-11-29 ขั้น 1: first pass ของ control หาว่า model เปล่าพลาดตรงไหน ต้องการจากผู้พัฒนาแค่การดึงชุด (หัวข้อ 6)
ไม่รันโปรแกรมใด: **CRUXEval-O ครึ่งของแขน control อย่างเดียว ให้คะแนนด้วยการเทียบ literal และ API reader** สิ่งที่ต้องมีก่อน (แผนนี้ไม่ได้สร้าง
ไม่แตะ `tools/` และ `scripts/`) แต่ละอย่างกำหนดก่อนอ่านแถวใด: (1) template ของโจทย์: งานของชุดเอง (ฟังก์ชัน input และการขอ output) ไม่เพิ่ม
ประโยค เขียนไว้พร้อมที่มา; (2) กฎดึงคำตอบ เขียนก่อนอ่าน: นิพจน์ Python ใน fence หรือ box ตัวสุดท้ายของคำตอบหลังช่วงคิด ถ้าไม่มี ใช้ด้านขวาของ
บรรทัด `== ...` หรือ `returns ...` บรรทัดสุดท้าย อ่านด้วย `ast.literal_eval` นอกนั้นไม่อ่าน (ผิดตามกฎ แล้วให้ reader ตัดสิน); (3) ตัวสร้างแถว
(`scripts/pc/cruxeval_rows.py`: แถวของชุดเป็นแถวของ tir4b, suite `code_output`, ใช้การแบ่ง, ตัด id ของแถวพัฒนา) และตัวให้คะแนนใน
`select_rows.right` สำหรับ suite นั้น พร้อม unit test บน literal ที่สร้างขึ้น (oracle: การวน `repr` ของ CPython เอง); (4) ตรวจว่า
`tools/igc/answer_check.py` รับ suite ใหม่ได้ (output ของ code ไม่ใช่ตัวเลข); (5) unit suite ทั้งหมดและ preflight ของ PC บน tree ที่เปลี่ยน
ขั้น 0 ยังเป็นด่านของตัวให้คะแนนบนคำตอบจริงด้วย: ทุกคำตอบที่กฎกับ reader ไม่ตรงกันถูกอ่านก่อนขั้น 1

**การกะขนาด** ยังไม่มีการวัด token ต่อคำตอบของ build นี้บน code มีแค่ตัวแทน: Flash-Next ใช้ 63,392 token กับ 38 งานของ HumanEval (ราว 1,700
ต่องาน; คนละ model, engine และชนิดงาน) การรันจึงเริ่มด้วย **pilot ขั้น 0** ที่วัดค่านี้:

- ขั้น 0: 20 โจทย์จากครึ่งของแขน (20 ข้อแรกตามลำดับ hash) x 2 seed = 40 คำตอบ นาที = token / tok/s รวม RTX 5060 Ti วัดได้ 124 / 144 / 154
  tok/s ที่ `-np 4 / 6 / 8` (`docs/benchmarks.md`, 2026-11-11); ที่ 12 คำตอบพร้อมกัน (ค่าเริ่มต้นของ `pc_compare.sh`) ยังไม่ได้วัดค่ารวม
  จึงใช้ 144 ที่ 2,000-8,000 token ต่อคำตอบ (ช่วงที่**สมมติ** ไม่ใช่ค่าที่วัด): 80k-320k token, 9-37 นาที; คำตอบเดียวที่ยาว 50,000 token ที่ราว 23 tok/s ต่อ slot ใช้ 36 นาที
  เอง จึงตั้งเพดานขั้นนี้ไว้ 60 นาที แล้วหยุด
- ขั้น 1 หลังอ่านขั้น 0 แล้วเท่านั้น: ส่วนที่เหลือของครึ่งของแขน (ราว 400 โจทย์ จำนวนจริงคือ `half()` บน 800 id) x 2 seed นาที = 800 x token
  เฉลี่ยของ pilot / 144 / 60 (ที่ 3,000 token: ราว 4.6 ชั่วโมง) ตัดขนาดลงเหลือเท่าที่กฎ power (T12) ต้องการ เมื่อ pilot ให้ความแม่นของ control
  แล้ว: ไม่ใช้ขั้นใดที่คู่ที่ต่างกันที่คาดไว้ไปไม่ถึง p < 0.05

**รายงานเก้าข้อ ร่างสำหรับขั้น 0** (เติมตัวเลขจริงก่อนเริ่ม):

1. **จำนวน:** 40 คำตอบ = 20 โจทย์ x 2 seed x 1 แขน (control)
2. **จากชุดไหน:** CRUXEval-O (`cruxeval-org/cruxeval`, MIT) ครึ่งของแขนตาม `sha256("cruxeval-" + id)[0]` เป็น 0-7; ไฟล์แถว
   `C:\Users\xenod\mip-work\sets-rows\cruxeval\cruxeval-pilot.jsonl` (นอก repo; สร้างด้วย `scripts/pc/cruxeval_rows.py`)
3. **ความยาก:** ชุดไม่ได้ระบุ จึงรายงานจำนวนขั้นที่โปรแกรมรันต่อแถว (นับหลังรัน ใน box และเฉพาะเมื่อผู้พัฒนาอนุญาตให้รัน code ของชุด; ไม่อย่าง
   นั้นไม่รายงาน)
4. **ชนิด:** ทำนาย output ของฟังก์ชัน Python สั้น ๆ (string, list, dict, เลขจำนวนเต็ม); ทุกโจทย์เป็นการคำนวณตายตัวหนึ่งอย่าง
5. **เวลาที่คาด:** 9-37 นาที เพดาน 60 (ตัวแทนกับ 144 tok/s ที่วัดได้ข้างบน); นานขึ้นถ้ามีโปรแกรมอื่นบน 5060 Ti หรือมีคำตอบที่ loop
6. **การ์ดจอ:** RTX 5060 Ti ใบเดียว (GPU 1); 4070 SUPER ว่างไว้ให้ desktop
7. **Engine และ build:** llama.cpp `1deefcca3` + patch ของ MIP, `C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe` (sm_89),
   `qwen35-4b-nvfp4-axion.gguf`; ป้าย **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; server `-np 13 -c 393216 -kvu -fa on -ctk q8_0 -ctv
   q8_0 --no-cache-idle-slots -cram 0 --prio 2` (ค่าเริ่มต้น GPU 1 ของ `scripts/pc/pc_compare.sh`)
8. **ทดสอบอะไรและทำไม:** ไม่มีกลไก จุดประสงค์คือขั้น 1 ของแนวการทดสอบ: model เปล่าทำนาย output ผิดบ่อยแค่ไหนและบนโปรแกรมแบบไหน (P1),
   ใช้ token เท่าไร, loop บ่อยแค่ไหน (P6); และ token ต่อคำตอบที่วัดได้เพื่อกะขนาดขั้น 1 ถ้าถูกเกือบ 100 % แปลว่าชุดนี้ไม่มีที่ให้ P1 และชุด
   ทดสอบย้ายไปแถวที่ยากกว่า (LiveCodeBench execution, โปรแกรมที่สร้างขึ้นที่มีขั้นมากกว่า)
9. **Flag** (`pc_compare.sh` แขน `control`): `tir4b.py run --model q4b-hf --server ... --rows ... --samples 2 --seed 1 --ids --live 12`
   (sampling T 0.6, top-p 0.95, top-k 20: `tir4b.SAMPLING` ตามการ์ดของ model); ไม่มี `--max-tokens` (context เต็ม); ชุดบันทึกอย่างเดียว
   `--channel` (เปิด token channel ไม่ steer อะไร), `--stream-detect` (ตัวอ่าน stream บันทึก ไม่กระทำ), `--unified-detect` (ตัวตรวจรวมนับ),
   `--loop-onset` (บันทึกจุดเริ่ม loop), `--sandbox-gate` (บันทึกจุดที่ block จะคุ้ม ไม่กระทำ), `--exact-score` (ตัวให้คะแนนแบบ exact สามค่า
   ข้างกฎ สำหรับคณิตศาสตร์ ที่นี่บันทึกอย่างเดียว) ไม่มี `--execute` ไม่มี `--box` ไม่มี flag `--sandbox-*` ที่กระทำ แล้ว API reader
   กับทุกคำตอบ

## 5. กลไก เรียงตามกรณีที่เข้าถึง

**ยังไม่มีคำตอบ coding ที่ผิดในบันทึกของ build นี้ ตัวเลขขอบเขตทุกตัวจึงเป็น "ไม่รู้จนกว่าจะมี first pass" และลำดับนี้เป็นลำดับชั่วคราว**
first pass จะกำหนดมัน: ขอบเขตของกลไกคือจำนวนคำตอบผิด (โจทย์ไม่ซ้ำ, ตระกูล) ที่บรรทัดเท็จแรกหรือค่าสุดท้ายถูกมันเปลี่ยนได้ นับบนครึ่งของ
แขนเท่านั้น กลไกที่ขอบเขตเป็น 0 บน first pass วัดแยกบนชุดที่เลือกให้กรณีของมัน ไม่ทิ้ง (ขอบเขตแคบก็ยังเป็นขอบเขต)

ทุกกลไกกระทำเฉพาะเมื่อผลของ software เป็น exact (การรันที่จบแล้ว แบบกำหนดได้แน่นอน) ปฏิเสธโปรแกรมที่อ่านนาฬิกา ค่าสุ่ม ลำดับ hash ของ `set`
ของ string, environment, ไฟล์, network หรือ stdin ที่ไม่ได้ให้ ทุกค่าที่ใส่ถูกตรวจซ้ำแบบอิสระ (CPython นอกการรันที่ให้ค่านั้น บน VM หรือใน
box ที่สอง) และทุกการกระทำรายงานตาม class ของคำตอบ

| # | กลไก | กรณี | จุดของ engine | ส่วนที่ขึ้นกับ model อ่านจาก | เมื่อไม่มีสัญญาณที่เป็นทางเลือก | น้ำเสียง | เกณฑ์ |
|---|---|---|---|---|---|---|---|
| M1 | **โปรแกรมของโจทย์เป็นการคำนวณตายตัวของ software** ตรงที่โจทย์ให้โปรแกรมกับ input มา software รันมันใน box แล้วเก็บผลไว้ ใช้สามแบบ วัดเป็นสามแขน: (a) ตรวจ output ที่ model บอกเทียบกับผล ค่าที่ตรวจแล้วปิดช่วงคิด (กฎของ G12); (b) steer ค่าตรงที่ model เขียน output (แบบค่า inline); (c) ตอบทันทีไม่ต้องคิด (กฎของ X9, class เขียนโดย software) | P1 | token stream; logits ก่อน sampler (bias ของค่าที่ steer); finish reason | tokenizer กับ chat template; เครื่องหมายช่วงคิด (อ่านจาก template แบบที่ `thinking_open` ทำ) | ข้อความอย่างเดียว: (a) กับ (c) ไม่ต้องใช้สัญญาณ; (b) ต้องใช้ logits ไม่อย่างนั้นใส่เป็นข้อความ | ค่าอย่างเดียว เป็น token ของ model เอง ไม่มีคำ ไม่มีป้าย | ค่าผิด 0 ใน replay ของครึ่งของแขน; ปฏิเสธทุกโปรแกรมที่ไม่แน่นอน (ทดสอบบนกรณีที่สร้างขึ้น); fork test ที่จุดกระทำ; แล้วรันคู่ ตามกฎผ่าน (นำ >= 2, p < 0.05, กฎและ reader) ต้องมีคำของผู้พัฒนาเรื่องรัน code ของชุด (หัวข้อ 6) |
| M2 | **ตรวจข้ออ้างของ trace** บรรทัดในช่วงคิดที่บอกค่าของตัวแปร ณ จุดหนึ่งของโปรแกรม (`after the second pass, total = 7`) ถูกอ่านเป็น (ตัวแปร, จุด); software รันโปรแกรมใต้ tracer ไปถึงจุดนั้น; ถ้าไม่ตรงแบบ exact ถอยไปก่อนค่านั้นและ steer ค่าของโปรแกรม (กฎของ 2026-11-25 ขั้นที่เท็จถูกถอยกลับ) หรือปฏิเสธถ้าจุดกำกวม (รอบไหน) | P2 | token stream; logits; สถานะ slot (การถอยคือการต่อจากข้อความที่ตัด) | ไม่มีนอกจาก tokenizer; ตัวอ่านสร้างจากสัญกรณ์ของ Python ไม่ใช่จากสำนวนของ model | ข้อความอย่างเดียว | ค่าอย่างเดียว; ถ้ารู้แค่ว่าเท็จ เปิดการตรวจในแบบของ model เองแล้ว steer ค่าของมัน (กฎของ G13) | ความแม่นของตัวอ่านบนตัวอย่างที่อ่านแบบแบ่งชั้น, กระทำบนคำตอบถูก 0 (หรืออ่านทุกครั้ง), ทดสอบบนถ้อยคำที่ไม่ได้ใช้เขียนมัน (LiveCodeBench execution, โปรแกรมที่สร้างขึ้น); แล้วตาม M1 |
| M3 | **รัน block ของ model เอง** (มีแล้ว: `--execute` และ `--sandbox-available fence` / `tool`, G9): วัดก่อนว่า 4B เปิด block เองบนโจทย์ code บ่อยแค่ไหนโดยไม่บังคับ; output ของการรันกลับมาเป็นคำตอบเรียบ ๆ ของตัวรัน (turn ของ tool) | P1, P3, P4 | token stream; finish reason (fence ปิด) | รูปแบบ tool (`<tool_call>` ของ Qwen อ่านจาก chat template) | ข้อความอย่างเดียว | คำตอบของตัวรันเรียบ ๆ ไม่มีคำสั่ง (`[the run printed nothing]` คือข้อความปัจจุบัน) | กฎหยุดของ G9: แบบที่เปิด block ไม่เกิน 2 จาก 20 คำตอบไม่ไปต่อ; code ของ model: box หรือ VM |
| M4 | **เปิด fence อย่างเดียว** (มีแล้ว: `--sandbox-open bias|force`, G11) ตรงที่ gate อ่านว่า block จะคุ้ม; model เขียนโปรแกรมเอง | P1, P3, P4 | logits (bias บน token ของ fence ที่ต้นบรรทัด +ln(H/C) หนึ่งขั้น) หรือบังคับ fence | token ของ fence จาก tokenizer | `force` ไม่ต้องใช้สัญญาณ; `bias` ต้องใช้ logits | fence อย่างเดียว ไม่มีประโยค | ความแม่นของ G8 บนคำตอบ code อ่านด้วยมือก่อน (ยังไม่ได้วัด); fork test fence เทียบไม่มี; ตาม class |
| M5 | **รัน draft ของ model บนตัวอย่างของโจทย์เอง** เมื่อ block ที่ model เขียนนิยามฟังก์ชันที่โจทย์ขอ software รันมันบนตัวอย่างที่โจทย์ให้ (input กับ output ที่บอกไว้: ตรวจกับโจทย์ แบบ exact); ถ้าตัวอย่างไม่ผ่าน ถอยกลับและบอกว่าทางนี้เท็จพร้อม input ที่ไม่ผ่านและค่าทั้งสอง (กฎของ G13: เงื่อนไขที่ไม่ผ่านพร้อมค่าทั้งสองข้าง); ถ้าผ่านหมด **ไม่ปิดอะไร** (การปิดหลัง print ไม่ใช้กับ coding; ตัวอย่างผ่านไม่ได้พิสูจน์อะไร) | P4, P5 | token stream; logits; สถานะ slot | ตัวอ่านตัวอย่างทำงานบนสัญกรณ์ใน docstring (`>>> f(x)` / `f(x) == y`) อ่านจากสัญกรณ์ของ Python | ข้อความอย่างเดียว | ข้อเท็จจริงอย่างเดียว (`f([3, 1]) gives [1, 3], not [3, 1]` เป็นสัญกรณ์ธรรมดา) วัดเป็นเงียบ / ข้อเท็จจริง / ข้อเท็จจริงกับประโยค (แขนของ G13) ประโยคเป็นแขนเปรียบเทียบ | code ของ model: box หรือ VM; กระทำ 0 ครั้งบน draft ที่ผ่าน hidden test (หรืออ่านทุกครั้ง); รันคู่บน HumanEval+ / HumanEvalFix ตาม test |
| M6 | **block ที่ parse ไม่ผ่าน** หาด้วย `ast.parse` (ไม่รันอะไร จึงไม่ต้องมี box); ถอยกลับที่บรรทัดแรกที่ไม่ผ่านพร้อม error ของมันเป็นข้อเท็จจริง | P3 | token stream; สถานะ slot | ไม่มี | ข้อความอย่างเดียว | ข้อเท็จจริงอย่างเดียว (บรรทัดกับ error ของ parser) สามแขนของ G13 เหมือนกัน | ชี้ผิด 0 บนโปรแกรมถูกต้องที่สร้างขึ้น (oracle: การ compile ของ CPython เอง); ทับกับ MIP-Syntax (ข้อจำกัด grammar ใน code block) จึงวัดแยกทั้งคู่ก่อนเก็บอันใด |

antiloop (P6) ยังไม่ต้องมีกลไกใหม่: ชนิดของ loop ใน MIP-Antiloop ถูกวัดบนคำตอบเหล่านี้ผ่านชุดบันทึกอย่างเดียว และเพิ่มชนิดเฉพาะของ code (ไล่
trace เดิมซ้ำ) ก็ต่อเมื่อสำมะโนแสดงว่ามี ตามหลัก "loop มีหลายชนิด"

**การกั้น** ไม่มีอะไรใน M1-M5 รัน CPython เปล่าบน PC นี้ โปรแกรมของชุด (ของ CRUXEval สร้างโดย Code Llama 34B ตามการ์ด จึงเป็น code จาก
ภายนอก) และ block ของ model รันเฉพาะใน box AppContainer (`--box`) หรือบน VM ที่ทิ้งได้; ช่องโหว่ที่รู้แล้วของ box ยังอยู่ (`docs/sandbox.md`
หมายเหตุ `box`: deny ACE ไม่มีผลกับ AppContainer บน 26300, เพดานดิสก์เป็นการ poll, box อ่าน `C:\Windows` ได้) M6 เป็นการกระทำเดียวที่ไม่รัน
code

## 6. สิ่งที่รอผู้พัฒนา

1. **การดึงชุดผ่าน network** ลง `C:\Users\xenod\mip-work\minisandbox\` (นอก repo): CRUXEval (82.8 KB) สำหรับขั้น 0; ภายหลัง LiveCodeBench
   execution-v2, HumanEval+, HumanEvalPack
2. **รันโปรแกรมของชุดเองบน PC นี้ใน box** (ฟังก์ชันของ CRUXEval ที่ model สร้าง; โปรแกรมที่สร้างขึ้นในหัวข้อ 3): ต้องใช้กับ M1, M2, การวิเคราะห์
   trace ของ P2 และการนับความยาก; ถ้าไม่อนุญาต ส่วนนี้ย้ายไปขั้นบน VM
3. **รัน code ที่ model เขียนบน PC นี้ใน `--box`** (D1: อนุญาตครั้งเดียว 2026-11-04 สำหรับการทดสอบห้าชั้นเท่านั้น): ต้องใช้กับ M3-M5 และการให้
   คะแนน HumanEval+ / HumanEvalFix ตาม test; ถ้าไม่อนุญาต ขั้นเหล่านั้นรอ Colab session ถัดไป (กฎ 1b: session เดียวสำหรับทุกการทดสอบที่พร้อม)

ลำดับของกลไก แขน และเกณฑ์ เป็นเรื่องที่ advisor ตัดสิน ไม่ใช่ผู้พัฒนา

## 7. phase ถัดไป (ไม่อยู่ในแผนนี้)

Sandbox ระดับทั้ง project หลายภาษา (เป้าหมายสุดท้ายของผู้พัฒนา: การลองแก้ compile รัน test และไล่ bug ของทั้ง project ย้ายเข้าช่วงคิดก่อน
แก้ของจริง และเก็บ state ข้าม turn) ตามมาหลังจาก mini-sandbox และ module อื่นของ phase นี้วัดแล้ว ต้องนำแบบ workspace และการกั้นของ 2026-11-02
มาปรับให้ตรงกฎของ 2026-11-26 เป็นต้นมา และต้องมีชุดทดสอบของมันเอง (SWE-bench Verified, SWE-bench Multilingual) ไม่ได้วางแผนไว้ที่นี่
