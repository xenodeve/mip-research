# MIP Math: the master plan

Set 2026-11-25 by the developer: "agents forget what comes next, as with the pipeline that is not finished to its plan". This page is
the one list of the open work on the mathematics side. The other plans stay where they are and are linked from here; this page says
what is open in each, in what order, and what the next action is.

**ภาษาไทย:** หน้านี้คือรายการเดียวของงานที่ยังเปิดอยู่ฝั่งคณิตศาสตร์ รวมจากแผนย่อยทุกฉบับ พร้อมลำดับและสิ่งที่ต้องทำต่อ
ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([แผนแม่บท ภาษาไทย](#แผนแม่บท-mip-math-ภาษาไทย)).

## How an agent uses this page

1. **Read it at the start of every session on this repository,** before choosing what to do. Start from "Next up".
2. **Update it in the same turn** as the work: a status, a measured number with its build label, a new item. A result that is only
   in the chat is not known to the next agent.
3. **No item leaves silently.** An item ends as *done* (with the result and where it is recorded) or *cancelled* (with the measured
   or stated reason). A plan that is partly built is listed with what is not built.
4. **A new idea gets an item here before it gets code,** with its statement in mathematics (no module name, set wording or row id),
   its gate, and its sub-plan if it needs one.
5. The rules are `AGENTS.md`; the current state of every mechanism is the catalog (`docs/INDEX.md`); this page is the order of work.

Status words: **done**, **partly** (what is missing is named), **open** (not started), **running**, **blocked** (by what),
**decide** (the developer's decision), **deferred** (with the reason), **cancelled** (with the reason).

## The anchor: mathematics, not a test set or a model

- The unit of design is a mathematical object, an operation on it and a notation for it. Reach is reported as
  object x operation x notation, per family, never as a set's module.
- A mechanism is tested on cases generated from the notation's grammar, with the MathBackend as the oracle; a test set finds bugs
  and gaps, a frozen set measures once (`AGENTS.md`, "The General Style first").
- A verdict "false" means false under every reading of the `=`; anything else is "unknown" and is left alone.
- Decisions of 2026-11-25 (in `AGENTS.md`): a false step in the thinking is stepped back and steered, where the check is exact; a
  repeating decimal's notation is a value software computes.

## Where the work stands (2026-11-25)

| What | State | Build · engine · machine |
|---|---|---|
| General Style + closers against control, frozen9, 240 pairs | 218 vs 161 by the rule, 216 vs 161 by the API reader, p = 1e-13; control alone right 5 | 4B NVFP4 W4A8 · llama.cpp · PC layer |
| Token channel against text puts | gates 1-3 pass; no gain beyond noise (21 vs 19 of 32, p = 0.39) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer |
| Round 10 short run (development rows) | rule 29 / 34 / 36 of 38 (A / B / CH); 5,789 steered values, 0 wrong | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer |
| frozen10, 48 rows x 2 seeds, arm CH; `--verified-close` by fork at the answer close | **done** (rule score only, no API reader): A 90, B 93 of 96; B alone right 3, A alone right 0, sign test p = 0.125, 0 right to wrong; 5 forced (all `div_big`), gold boxed on all 5; the 3 gains are class "written by software". Now development rows | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 |
| Best config against plain on bf16 | not run (compute units) | 4B bf16 · vLLM · A100 |

## Next up, in order

An agent with no other instruction takes the first item that is not blocked.

0. **T10** the PC preflight, before any further Colab session (two sessions were lost today to faults a PC check finds: CRLF in the patch, and an exit 1 with no traceback).
1. **Live smoke of the full 2026-11-25 channel stack** on Colab L4 (Gate 1 **PASS** 6/6 identical on 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4, `results/token-channel/gate1-l4-2026-11-25.txt`; the 2-row smoke exited 1 after ~8 min without stdout capture — re-run with `SKIP_STOCK=1` and streamed logs to inspect `dist`, `needed`, `detectors`, `by_class`).
2. **I6** wire `--closing-line` (off by default) and run a fork test at the loop close (I7 is **done**, `510ad0e`; I8 `--steer-needed` record-only is **done**, `50ef77b`; frozen10 comment posted on issue #25 and C6 bug posted as issue #26).
3. **T1 follow-up:** read the 5 acts and 6 wrong A answers of frozen10 in text; ask developer before posting the bilingual comment on issue #25 and before deciding `--steer-needed` (I8).
4. **Development run of the full system** (with the nine-item report) on rows with real algebra (MATH-500) + arithmetic, against a fresh control on the new build (W2 changed `--approx-put`), with `report.json` `detectors` read (D5). Before it: **I9** and **C8**. In the same session: the fork bank **T11** for I6, D2, L5, I2.
5. **D2** step back and steer on a false line, only on the forms D8 defines (simulation, then a fork test at the act); **L5** the factor search (a fork test at the start of a trial-division run).
6. **I1** the class of equal forms and the form the question asks for.
7. **L4** the doubt about how the question reads (statement, simulation, fork), before the next frozen set is drawn.
8. **Coverage plan W5+** ([coverage plan](2026-11-25-math-coverage-plan.md); W1–W4 built and probed: 41 covered, 89 computed unreachable, 28 not computed, 0 wrong values across 8,860 cases).
9. **C1** measure the reach of the 369 operations no text reaches, on the wrong answers of MATH-500.
10. **G1** the verifier MIP writes itself (roots put back, identity at random points, small cases).
11. **T3** the next frozen set, once at least one of 5 to 7 passes its fork test.

## S. The token stream (the channel)

Sub-plans: [design](2026-11-12-mip-token-channel-design.md), [build plan](2026-11-12-mip-token-channel-plan.md),
[acceptance](2026-11-12-mip-token-channel-prd.md). Code: `tools/igc/mip_channel.py`, `tools/igc/mip_planner.py`,
`third_party/llama.cpp/mip-channel.patch`.

What is true of the channel as built: the shim sees every logit but hands MIP only token ids, and asks MIP only at a trigger token
(`=`, `\approx`, a line end, `\equiv`); a plan can force or ban tokens (a logit set to minus infinity), nothing softer; the loop
detectors still read text by chunk in the driver; a cut ends the request (no rollback of a slot).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| S0 | Phases 0-1: shim, link, service, driver, values through it | done | gates 1-3 passed (design, "Phase 1 results") |
| S1 | Probabilities with every ask: the top tokens and their probabilities at the trigger | partly: built, Gate 1 PASS on Colab L4 (`results/token-channel/gate1-l4-2026-11-25.txt`); live smoke pending (2026-11-25, `5733a49`, `3edef00`) | The shim sends `dist` (softmax over the raw logits, the top k, default 8) before a plan it awaits; the service holds the plan to it (`Planner.on_dist` may keep, replace or withhold) and records `dist_rank`, `dist_p`, `dist_p_allowed`, `dist_top` on the event. Tested against fake shim, native harness (`tools/test_mip_shim_harness.py`, 5 of 5), PC MSVC 19.50 build, and **Gate 1 PASS (6/6 identical)** on 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4. Next: live smoke with streamed logs to inspect `dist` / `no plan for slot` |
| S2 | Detectors inside the service, per token or per line, not per chunk in the driver: the relation checker at a line end first, then the cycle detectors on token ids | partly: built, wired, replayed, acting not run live (2026-11-25, `b19aca4`, `e24f230`) | `tools/igc/stream_detect.py`: `EarlyCycle`, `RepeatCycle`, `LineBack` read per token in the service (`--stream-detect` counts only; `--stream-act` makes the driver act); line-end readers wired in `tools/igc/stream_readers.py` (`--closed-equation`, `--algorithm-track`, `--repetend`, all off by default). Replay parity on 144 stored answers (`results/token-channel/stream-parity.txt`): 0 differences at 105,477 line ends and 267,495 repeat-check points. Checked `miss1/a dm_div_big-5070#1`: the stream's `repeat_cycle` at token 15,041 is the same runaway `5647 * 4562262626...` loop the driver closed at 43,694 (28,653 tokens saved). Next: live development run |
| S3 | Steer only when needed: no plan where the right value's first token is already the model's first choice | partly: wired (`--steer-needed`, `e24f230`); decide I8 | rank probe gave 92.3 % of 300 puts at rank 1; as built `--steer-needed` leaves the first step free when top-1; awaiting developer decision on I8 (record-only vs withhold) |
| S4 | A soft bias beside force and ban; the plan's first experiment, force against `--logit-value` +8 at the same positions | partly: bias built and tested, not in a server (2026-11-25, `5733a49`); the experiment is not run | A plan may carry `bias` per step and `dag_bias` (a boost, no ban); the service refuses them to a shim whose `caps` do not name them. Next: after S1's server build, the experiment: one variable, the same rows and seeds |
| S5 | A server hook to roll a slot back, so a step back needs no new request | blocked (2026-11-25, `5733a49`) | In the protocol and refused by the service: a sampler cannot reach the slot's tokens, and the 4B is a hybrid model whose state cannot have a suffix removed. The smallest server hook is described in `third_party/llama.cpp/README.md`. Until it exists a step back needs a new request (218-277 ms a stop) |
| S6 | The algorithm tracker: a plan with state that holds the whole trace of a known algorithm (long division, Euclid, trial division) and steers its numbers | partly: tracker built, not wired (2026-11-25, `07bd1f9`, `c630abf`) | `tools/igc/algorithm_track.py` (Euclid, trial division, long division; tests in its own file, generated cases `tools/igc/reader_cases.py`). On the 144 stored answers (`scripts/reader_sim.py`, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer): 841 acts; on the 823 lines where D8's reader and the tracker both act they agree on the value. Development rows: used to find bugs, never to set a rule. No live result. See L5 |
| S7 | Phase 2 left: D14 (a name as an operand), D16 (`--check-hand` false flags) | open | D16 is replaced by D1 below |
| S8 | Phase 3 left: P13 has no rule, L7 / P12 (a close too early), I8, I17 | open | see L6, L7 |
| S9 | Phase 4 left: the module interface for sub-models, the rule when two modules want the same step (a value being steered when the anti-loop closes) | partly: the conflict rule built (2026-11-25, `b19aca4`) | `stream_detect.Arbiter`: a read-only detector never acts; findings at one step make one action (by `ORDER`); a value being steered or a queued plan defers the action to the plan's end. Tests `tools/test_stream_detect.py`. The driver's own close still acts without it (1 case in the stored channel answers, harmless). Not built: the module interface for sub-models |
| S10 | Ports: vLLM (a logits processor), Strata-xeno | deferred | after the methods stop changing (`AGENTS.md`, "The aim") |
| S11 | The plan page's checkboxes and the design's header still said nothing is built | done (2026-11-25, `02ebb7b`) | the design's header and the plan's checkboxes were corrected from the code and the records |
| S12 | The trigger gaps the channel audit found ([channel gap audit](2026-11-25-channel-gap-audit.md), section 3): (1) detection not on the stream, (2) no reader mid-line or at a line start (136,126 operator places, 105,477 line ends), (3) no softer plan kind and no "end the request", (4) `\equiv` and value words asked only under `--relation-put` (20,846 places), (5) no conflict rule, (6) no per-detector counts, (7) glued `=` tokens (527 places, 18 where a value is computed) | partly (2026-11-25) | (1) built, acting not run live (S2); (5) built (S9); (6) built (D5); (7) `--glued-equals`, a registration, off by default; (3) S1 and S4 built, no end-the-request plan; (2) needs the readers D8, S6, I2 wired at `LineReader` / `TokenReader`; (4) is decided by a run that can measure it (the simulation says p < 0.05 is out of reach on the rows available). Counts are from 144 stored answers, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer |
| S13 | A lead for S5 (not verified): S5 is blocked because the 4B is a hybrid model whose state cannot have a suffix removed. Newer llama.cpp servers keep context checkpoints for exactly such models (the recurrent state saved at points, the attention cache cut by position). Check whether the pinned commit `1deefcca3` has them or which commit adds them, and whether a checkpoint at each line end (a small state for the recurrent part) lets a step back restore to a line start with no new request | open (2026-11-25, considered by the master agent; not started) | Next: read the server source at the pinned commit; report size and time of one checkpoint on the 4B. A step back is what D2 and D8 act with, so this sets their cost. |

## D. Detection

Sub-plans: [detection coverage](2026-11-10-detection-coverage-plan.md), catalog [detect](../detect.md).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| D1 | The strict relation checker: every `A = B` the model writes, read only where the notation closes it, verdict true / false / unknown | partly (measured 2026-11-25) | On 144 development answers (4B NVFP4 W4A8 · llama.cpp+MIP): 16,311 of 42,867 lines with `=` read; "false" 3,268 at first, 939 after the readings a cut or rounded decimal, a running total, an integer quotient, a rounded operand, a line working mod m and a row of a column sum. Of the 939: 870 are `N = p x q + r` (all with the true remainder nonzero and the model's nonzero: the conclusion stands; 763 have the quotient right). The other 69 (52 distinct, each read in context): about 31 are asked or rejected by the model itself (`? No`, `Maybe`, `If it was`), 5 work mod m with the modulus named on another line, 7 are decimals trailing off with wrong digits, 1 is a digit sum written with `=`, 1 is the evaluator's own misread (C6), and the rest are slips stated as fact, 2 of them on an answer that finished wrong (`604023 = 21 x 86289`, `230104 = 16 x 28763`). What it shows: whether a line is asserted or only tried is the model's reasoning, not notation, so a bare "false" is not enough to act on. Next: the verdict needs "asserted" (no `?`, no hypothesis word on the line), and the act is limited to D8. The old `--check-hand` reader flagged 37 of these lines |
| D2 | Step back and steer on a false line (the developer, 2026-11-25) | open, needs D8 | only on the forms D8 defines; simulation: how many acts, any on a line the model only tried; then a fork test at the act |
| D3 | The table of the model's own bindings (`x = 3`), used to check a later line, never to put a value | open | substitution to put was measured out of sample (207 differ) and is not built; the check must stay exact |
| D4 | The coverage queue: the split of the 621 unput points, the union matrix, one detector per PC run (question reader first) | open (coverage plan, section 6) | CPU items first |
| D5 | Every detector reports its counts inside its own condition in every run (the status table) | partly: built, no live run yet (2026-11-25, `b19aca4`) | `tools/igc/detect_report.py`: `report.json` gains `detectors`, every mechanism of the arm `on` or `off: <reason>` with read / held / acted / declined-by-reason. Next: read it on the first run of the full system (Next up, item 5) |
| D6 | `UnifiedDetector` wired into the runner | partly: wired read-only (2026-11-25, `b19aca4`) | `--unified-detect` (`UnifiedWatch`), off by default, counts only; measured nowhere yet |
| D7 | The drafter's draft, the MoE router, the hidden-state probes as signals | deferred | need an engine that exposes them; the router comes with Qwen3.6-35B-A3B |
| D8 | A closed equation with one number the arithmetic fixes: the division algorithm (`N = d x q + r`, `0 <= r < d`), a factor pair, a full factorization. A false line of these forms has one right completion | partly: reader built (`tools/igc/closed_equation.py`, 2026-11-25), not wired | Generated cases (`tools/igc/reader_cases.py`): 0 failures in 3 seeds x 1,000 rounds. **Policy (the developer's go-ahead, 2026-11-25):** (1) a trial division is read as asserted when its word agrees with the remainder written (`No` beside a nonzero remainder, `Yes` beside zero; on 144 stored answers `No` followed a nonzero remainder 766 of 767 times, `Yes` a zero one 7 of 7, and after `No` the model never tried the same divisor again); (2) every false line is counted, and acted on only where the slip changes what follows (`changes_conclusion`): a remainder wrong across zero, a factor pair, a factorization. On the 144 answers (4B NVFP4 W4A8 · llama.cpp+MIP): 829 false lines, 827 counted only (division, the remainder nonzero both ways), **2 acts**, both values right (`2160 = 2^5 x 3^3 x 5` -> `2^4`; `230104 = 16 x 28763` -> `8`, on an answer that finished wrong). Next: wire at the line-end hook (S2), then D2 |
| D9 | The text arm's `=` stop on a token that ends in `=` with more before it (`)=`, `}=`, `` `= ``, `|=`): the channel audit counts 161 such places in the text arms (366 in the channel arms), 527 in all, **18** where the `=` reader computes a value (`)=` 14, `|=` 4) | open (2026-11-25; channel gap audit, section 1) | Under the channel `--glued-equals` registers these tokens as triggers (off by default; a registration only). The text arm's stop on a glued `=` puts nothing at those places (reported 2026-11-25; the audit gives the counts, the stop itself is to be read in `tir4b` before a fix). Read the 18 values before a rule is written; a value that begins inside a token (`=-`, `=\`, `=(`) is read at 0 of 465 places on these answers and needs no rule. Counts: 144 stored answers, 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer |
| D10 | Operand fidelity: a number the model copies from the question. Software holds the question's numbers; a digit run that follows a long number of the question for k digits and then departs may be a copy slip or a different, derived number. Measure first, record only: on stored answers, how often a departure after a long shared prefix is a slip (the line is then false by D1) and how often it is another number. The question's own words may be steered (`AGENTS.md`), so a rule is allowed if the measurement shows one that is never wrong | open (2026-11-25, considered by the master agent; not started) | Gate: 0 acts on a number that was not a copy. |
| D11 | The model's probability on digits as a record: S1 sends the distribution only at a trigger. Record it at every token of a number run (record only) and ask whether a low probability marks the places where the model's value is wrong and no reader computes. It cannot give a value, so it never acts; it says which unread places to cover first | open (2026-11-25, considered by the master agent; not started) | Next: needs the shim to send `dist` on digit tokens under a flag; then one development run. |
| D12 | One lexer of the stream, and events instead of trigger tokens. Today each reader registers the tokens it wants to be asked at (`=`, `\approx`, a line end, `\equiv`), so a value that starts mid-line, inside a token (`=-`, `)=`) or after an operator is never seen (S12: 136,126 operator places). One incremental lexer in the service reads every token and keeps the state of the text (in or out of math mode, inside `\frac{`, a number run, an operator, a relation sign, a line end) and emits events: number start, number end, relation sign, operand complete, line end, math mode open and close. Every detector subscribes to events; none names a token. Glued tokens (D9), mid-line readers (S12 item 2) and values that begin inside a token become cases of the lexer, not rules of their own | open (2026-11-25, considered by the master agent; not started) | Next: build it beside the triggers, record only; gate: on the 144 stored answers every ask of today's triggers is reproduced as an event (0 missing), then count the new places per event kind. |
| D13 | The derivation state: what the model has established so far, as a store. Each line is parsed into relations in canonical form; the store holds the question's givens, the model's bindings (`x = 3`), its definitions (`f(x) = ...`) and its derived relations. A new line is checked against the store: true / false / unknown. This joins D3 (bindings), M2 (the identity check and solutions) and L2 (a loop is a stretch that adds no new relation) into one object, and is what reaches the lines whose left side is symbolic (69.7 % on MATH, C1). The store is used to check, never to put a symbolic form (measured: 207 differ) | open (2026-11-25, considered by the master agent; not started) | Next: the statement of what enters the store and when a binding ends (a new case, a new variable of the same name); simulation on human solutions first (0 false is the gate, as for `symbolic_check`), then on model text. |
| D17 | The check at the number's end, beside the steer at its start. Where the text before a number names its expression, MIP steers at the first digit (today). Where it does not, the number can still be checked the moment its last digit is written (the lexer's number-end event), against the values the derivation state or M4 makes exact. A false number is then stepped back over one number, not a line, and before the model builds on it | open (2026-11-25, considered by the master agent; not started) | Gate: acts only on a verdict that is exact; the count of numbers checked, true, false and unknown per run; needs D12, and D13 or M4. |
| D18 | Shadow mode: every detector that is built and not adopted runs record only in every live run. A detector that only counts cannot change a token (parity with the flags off is already shown on 144 answers), so each run measures every candidate at no extra cost, and a detector's ladder is mechanical: shadow counts, then replay with 0 misreads, then a fork test, then a frozen set | open (2026-11-25, considered by the master agent; not started) | Next: one flag that turns on every count-only detector; gate: tokens identical with and without it on the same seed (Gate 1's method). |

## I. Putting and steering values

Catalog: [inject](../inject.md). Round 9's fixes: [round 9 fixes](2026-11-10-round9-fixes.md).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| I1 | The class of equal forms (fraction, mixed number, decimal, surd): steer the tokens that spell any true form; read the form the question asks for from the question | open (2026-11-25) | the loop kind "form choice" has no handling since `--exact-answer` was withdrawn |
| I2 | The repeating decimal: the repetend and its period steered in the thinking (the developer, 2026-11-25) | partly: reader built, not wired (2026-11-25, `07bd1f9`) | `tools/igc/repeating_decimal.py`: pre-period, repetend and period exactly (checked against `numbers.repeating_decimal` for q < 300), four notations; nothing offered past a period of 60. On the 144 stored answers (`scripts/reader_sim.py`): 3 acts within the bound. The loop it answers is a long division written digit by digit in the final answer (86 of 92 forked answers cut there). Next: wire it at the line-end hook, then a fork test |
| I3 | An approximation as an interval: every rounding inside it is true | open | extends `--approx-put` |
| I4 | A live paired run of the answer-close cue (ends before `{`) | open ([missed work](2026-11-08-missed-work-plan.md), pick-up 3) | probe only so far: 41 -> 100 of 112 |
| I6 | The closing line: before `</think>` is forced at a loop close, the question's fixed computation and its value steered as one line of the thinking; the model writes the final answer itself. Its answers are the class "guided by software" (the developer, 2026-11-25) | partly: simulated (2026-11-25) | Simulation on frozen10 (96 answers, 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4, now development rows): 49 of 96 had a `loop close`, all 49 have a fixed computation (`question_read.read_exact`), and **5 of the 6 wrong A answers** (`dm_mul_div_longer-8068#0`, `dm_div_big-535#0`, `dm_div_big-565#0`, `dm_div_big-565#1`, `dm_div_big-9520#1`) followed a `loop close` (vs 3 turned by `--verified-close` at `answer close`). Next: wire `--closing-line` (off by default) and run a fork test at the loop close |
| I7 | The three classes of answer in every report: the model's own / guided by software / written by software (`AGENTS.md`) | done (2026-11-25) | `tools/igc/answer_class.py` (`tools/test_answer_class.py`, 6 tests OK): `answer_class` per answer in `records.json` and `by_class` counts in `report.json` (`tir4b.py`). Rescored `results/token-channel/` (144 answers): `dev1` a 7/7 own, 13/13 guided; b 5/6 own, 14/14 guided; `dev2` a 6/6 own, 14/14 guided; b 3/4 own, 16/16 guided; `miss1` a 7/18 own, 12/14 guided; b 2/16 own, 16/16 guided (0 written by software) |
| I8 | Steer only when needed (S3) is a measurement, not an act: a forced token and the same token chosen by the model leave the same context, and at T 0.6 the top token is not always the one sampled, so withholding a plan can only lose. The plan is always applied; the event records whether the right token was the model's first choice and its probability | done (2026-11-25) | `--steer-needed` changed to record-only (`mip_planner.py`, `mip_channel.py`, `test_stream_readers.py`): always enforces the DAG and records `needed: False` / `True` + `dist_rank`/`dist_p` |
| I5 | The inject page has no section for `--question-quote`, `--answer-rewind`, `--letter-count`, `--approx-put`, `--verified-close` | open | docs |
| I9 | Two evaluators at put time: every value is computed by the reader that found it and by a second evaluator written apart (`scripts/pc/value_audit2.py`'s strict reading, moved into `tools/igc/`), and is steered only where both agree; a disagreement is refused and counted. C6 made this rule for three notations; this makes it the rule for every value, which is what "true under every reading" asks | open (2026-11-25, considered by the master agent; not started) | Next: replay on the 25,749 stored events (expected from C7: 14 refusals, each read); gate: 0 right values lost that a reading does not really dispute, cost per put measured. |

## L. Loops

Sub-plans: [decide layer](2026-11-10-decide-layer-design.md), [settle adoption](2026-11-10-settle-adoption-plan.md),
catalog [antiloop](../antiloop.md).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| L1 | The decide layer's gate: step 2 (put-form agreement in and out of sample), 3 (a paired PC run), 4 (a frozen set) | open (decide layer, section 4) | the classifier agrees with hand labels on 55 of 69 |
| L2 | Progress as new facts: each line in canonical form, a loop is a stretch that adds no new relation | open (2026-11-25) | compare with the shape and cover caps on stored loops; needs C2 |
| L3 | Close the thinking when the value the question asks for is written by the model and verified; the model writes the answer | open (2026-11-25) | the form of `--verified-close` that stays in the thinking |
| L4 | The doubt about how the question reads, with the exact value already written | open (channel design, "Before a frozen run") | from the case's statement; 23 of 69 closes in round 9 were this kind |
| L5 | The factor search | open | 827 false trial divisions in the records change no conclusion: the search is the cost, not the slips, so they are not stepped back on (D8). The tracker is built (`tools/igc/algorithm_track.py`: Euclid, trial division, long division; it offers the gcd or the smallest factor in `factor_fact.py`'s form). Next: a fork test at the start of a trial-division run, the gcd fact steered against nothing; `--loop-value` was adopted on 0 of 2 division rows, so this is a hypothesis |
| L6 | P13: loops of 60-70k tokens with the right closing value | partly | measured: 70 % of a long answer's tokens come after a line's third writing; no rule yet (`scripts/pc/p13_tokens.py`) |
| L7 | A close too early, an unfinished step boxed (L7, P12) | open | no signal yet that a boxed value is a step |
| L8 | The cover cap's own live run; a longer V7 span for long derivations | open | replay only so far (0 of 1,078 right touched) |
| L9 | A settle or confirm line | cancelled | a line of text is a hint (channel design); alone it ended 7 of 49 loops |
| L10 | Waiting for the loop to come back before closing; ThinkBrake | cancelled | 16 of 49; never fired in 47 loops |
| L11 | The label of a loop's onset and, per kind, caught / should have caught with the delay in tokens, in every run's report | partly: built, census not run (2026-11-25) | The onset is stated from structure (`tools/igc/loop_onset.py`): relation onset = the first line of a stretch that adds no new number and no new relation; surface onset = the first rewrite of a unit in it; a loop at k >= 2 rewrites, a token run, or a known algorithm past its end. `scripts/pc/loop_census.py` labels every stored answer (kind, phase, end, every detector's first fire), `scripts/pc/loop_study.py` makes the tables; split by question fixed before reading (sha256(id + `\|loop-detection-study-2026-11-25`), even = A). The full census (682 answers, 6.3M tokens) was stopped twice by memory on this PC at 40 answers; no number yet. Next: rerun (resumable), then the study doc `2026-11-25-loop-detection-study.md` |
| L12 | The model's probability inside a loop as a record-only signal (hypothesis) | open (2026-11-25) | Inside a cycle the next token is near-certain for long runs. Stored records hold no probabilities (only `dist` at triggers), so this needs a run that records the chosen token's probability at every token (the shim can send it, as it sends `dist`); measured as the run of tokens with p > 0.9 against the census onsets. Record only |
| L13 | `no_new_fact` (L2 on the stream): a unit written the third time in a stretch that adds no new fact | partly: built, count-only, tests pass (2026-11-25) | `--loop-onset` (with `--stream-detect`, off by default); 0.006 ms a token on this PC. Replay on the census not run yet |
| L14 | `recheck_true`: a relation software evaluates true written the third time with nothing new between | partly: built, count-only, tests pass (2026-11-25) | same flag; 0.021 ms a token |
| L15 | `algorithm_end`: a long division whose partial dividend comes back past the dividend's digits (the period is complete), a trial division past the square root | partly: built, count-only, tests pass (2026-11-25) | same flag; 0.007 ms a token; from the algorithms' own definitions (algorithm_track) |
| L16 | `token_run`: a back-to-back cycle inside one line (period <= 32) at 8 rounds and 32 tokens | partly: built, count-only, tests pass (2026-11-25) | same flag; 0.001 ms a token. One case read in development: `miss1/a dm_div_big-5070#1` runaway at token 13,661, `token_run` fires at 13,690, the repeat check at 15,041, closed at 43,694 (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) |

## M. Coverage of mathematics

The developer's aim (2026-11-25): cover every form of mathematics. Sub-plan: `2026-11-25-math-coverage-plan.md` (being written: a
taxonomy from mathematics, the coverage matrix object x operation x notation, a census on real text, the mechanism for each uncovered
class, the order of work).

What is true today: MIP computes only where the text before an `=` is a closed number expression. A free symbol, a word and a function the text defined are refused;
pi outside an angle and a denestable nested root are read, a nested root that cannot be denested is not; of the backend's 387 operations the model's text reaches 18
(number theory and counting by name, one determinant).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| M1 | The coverage plan: taxonomy, matrix (every "covered" cell run, not copied), census, mechanisms, order | done (2026-11-25, `f474166`, `12a1eb7`) | [2026-11-25-math-coverage-plan.md](2026-11-25-math-coverage-plan.md); W1 matrix/probe (`tools/igc/coverage_matrix.py`, `scripts/coverage_probe.py`), W2 proven decimals after `\approx` (`6ab786d`), W3 notation gaps + ambiguous-notation refusals (`\pi(x)`, standalone `(\frac{a}{n})` odd `n >= 3`), W4 closed relations (`tools/igc/closed_relation.py`, `d1b0f89`). Latest probe (`results/coverage/2026-11-25-probe.md`, 8,860 cases, 158 cells): **41 covered, 89 computed unreachable, 28 not computed, 0 wrong values**. Next: W5+ |
| M2 | Algebra with free symbols: the identity check (true / false / unknown), the table of the model's own bindings used only to check (D3), the exact solutions of an equation the model wrote. No symbolic form is put | partly: reader built (`4936843`), not wired | `tools/igc/symbolic_check.py` + `symbolic_check_cases.py` (identity, bindings, solutions, verdicts only). Next: wire and run on real algebra traces, then D2 on it |
| M3 | Not covered at all today, each to get its item from M1: functions the text defines; inequalities, intervals, sets, systems; geometry (86 operations no text reaches); calculus; complex numbers, units and bases; operands in words (D14); matrices and vectors beyond one determinant; statistics | partly (2026-11-25) | W4 closed relations built (`d1b0f89`); pi outside an angle and denestable nested roots are read today (`docs/compute.md`); remaining areas ordered in [coverage plan](2026-11-25-math-coverage-plan.md) W5–W13 |
| M4 | Values known ahead: when the question is one fixed computation, software can compute every node of its expression tree before the model writes a token; a value the model writes anywhere in the thinking (not only after an `=`) that is one of those nodes can be steered or checked at its first digit. First read what `ValueDag` and the fixed-question line already hold and state it here; build only what is missing | open (2026-11-25, considered by the master agent; not started) | Gate: a node's value is steered only where the text before it names that node's expression (no guess of which node the model means). |
| M5 | The census of the mathematics the model writes, and one number for coverage. Coverage is measured on the model's own text, not on the taxonomy alone: every relation the model writes on a wide corpus (MATH all subjects, GSM8K, the DeepMind modules, the stored answers) is put in its cell (object x operation x notation), and coverage is the share of relations software gives a verdict on (true or false, not unknown), stated per area and weighted two ways: by how often the model writes the cell, and by how often the cell holds the first false line of a wrong answer (T13). Today's figure on arithmetic rows: 16,311 of 42,867 lines with `=` read | open (2026-11-25, considered by the master agent; not started) | Next: needs D12's lexer for the count; the cells are the coverage plan's matrix; gate: the census is of text MIP's rules were not written from, and it orders the work, it sets no threshold. |
| M6 | Three levels of coverage per cell, built in this order because each is wider than the next: (1) **check** a relation the model wrote; (2) **complete** the one number the rest of the line fixes (D8's idea, for every form where it holds); (3) **compute ahead** and steer. Checking is wider than computing: a root is checked by putting it back, a solution set by substitution, an identity of polynomials by canonical form. And **false is provable where true is not**: both sides evaluated in interval arithmetic with outward rounding under the known bindings, disjoint intervals prove the line false, also with roots, logarithms and trigonometric functions; overlapping intervals give unknown, never true. So a "false" verdict reaches almost every closed relation, while a "true" verdict needs an exact method | open (2026-11-25, considered by the master agent; not started) | Next: the interval refutation as a reader over D13's store; gate: 0 false on human solutions, generated near misses stay unknown (T8). |
| M7 | One typed form between the readers and the backend. The backend has 387 operations and the text reaches few of them because each reader goes from notation straight to one evaluator. A typed expression (number, polynomial, rational function, interval or set, vector and matrix, complex number, residue class, point and figure, quantity with unit) that the notation grammar (C8) builds and the backend evaluates makes an operation reachable by adding its node and its notation, and gives the 89 "computed, unreachable" cells one route instead of 89 readers. Words that name an operation (`the gcd of 12 and 18 is`) are notation for the same node (old item D14 in S7) | open (2026-11-25, considered by the master agent; not started) | Next: the design page, with the first three types taken from M5's census, not from a set; the Python backend first, CUDA to match. |
| M8 | The limit, stated: MIP covers calculation, not the model's reasoning. Turning a word problem into mathematics, choosing a method and proving are the model's (`AGENTS.md`: software computes, the model reasons). T13's class "no false line found" measures this limit per set, and it is reported as the ceiling of what software can add there, not as a gap to close | open (2026-11-25, considered by the master agent; not started) | No build; a line in every report that has T13. |

## C. The MathBackend

Sub-plans: [CUDA MathBackend](2026-11-11-cuda-mathbackend-design.md), catalog [compute](../compute.md).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| C1 | Reach: 387 operations, 18 reachable from the model's text. Measure first what the other 369 could have computed in the wrong answers of MATH-500 | open (2026-11-25) | on MATH the left of `=` is 69.7 % symbolic or text, 10.0 % pure numbers (archive, sandbox effectiveness report) |
| C2 | A work budget for `canon`, `count_real_roots`, `sturm_sequence`, `poly_gcd` | done (2026-11-25, `4123c65`, mip-research#17) | an operation may form 400,000 monomial products in all; `canon('(x+y+z+w)^200')` is refused in 0.2 s (it formed 967,527 products in 9-20 s before); the remainder sequences of the three algebra operations are charged to the work budget `isolate_real_roots` already had. The backend's 31,064 cases (`python -m tools.igc.mathbackend.sim`, seed 1, n 60) are unchanged: 0 disagree |
| C3 | Text readers on the device (CUDA design, phase 3) before more operations | deferred | `run()` was reached once in 32 answers against `mathexpr.evaluate` 32,335 times |
| C4 | The other 383 CUDA operations | deferred | CUDA arithmetic adds 0.3-0.5 ms a put and shortens nothing |
| C5 | CUDA design, "Open, for the developer" 1-3; the check on the RTX 4070 SUPER | decide | |
| C6 | **Bug:** `mathexpr` read any number followed by `x 10^k` as one scientific number, also a whole number after a division: `8/4 * 10^2` gave 1/50 (left to right it is 200), `100000/12989 * 10^-5` gave 10000000000/12989; `exactexpr` had the opposite fault. Three more of the kind: a product with no sign after a divisor (`6/2(1+2)`), a factorial after a power (`2^2!`), a degree sign that swallowed the next space | fixed (2026-11-25, `6e78117`); the issue is a draft, not posted | Where `a x 10^k` is the right side of `/` or `mod`, both readers read it both ways and keep the value only where the two agree; the other three are refused or fixed the same way (`docs/compute.md`, "Two readings, one value or none"). Replay over every recorded put (25,749 events in 8 `records.json`, plus 264 in `round10/replay_gate.txt`): 10 change, all to refused, none to another value; by the text around them 6 were the reading the model meant, 4 the other (C7). Left for the developer: the debatable readings in the footnote of `docs/compute.md` (percent after a divisor, `mod` precedence, `2e-3`, a comma between digit groups) |

| C7 | The audit of put values re-evaluated them with the evaluator that made them, so a reader's fault passed: 4 steered values were wrong (`171 / 2221234 \times 10^6` steered as 171/2221234000000, twice; `171 / 2221234 * 10^5` as 171/222123400000; `171/2.221234 * 10^-6` as 85500000000000/1110617), all on answers that finished right (`dm_div_big-2783`; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, `dev1` arm B 2, `miss1` arm B 2; read 2026-11-25) | done (2026-11-25, `5788c13`) | Claims corrected (ERRATA MR-39, MR-40); second evaluator written apart (`scripts/pc/value_audit2.py`, strict left-to-right): 25,749 events in `results/**/records.json`, 25,533 checked, 25,519 agree, 14 differ (10 C6 scientific-number readings now refused by `mathexpr`/`exactexpr`, 4 `--question-value` in `pc9-handoff`), 216 not checked |
| C8 | The ambiguity grammar: a permissive grammar of the notation that returns every parse of an expression (implicit product, `/` followed by a product, a function name against a product of letters such as `\pi(20)`, a bracketed fraction as a symbol, `%`, `mod` with a product, powers with factorial, `e` notation); an expression whose parses give more than one value is refused. Ambiguous notation is then found by enumeration, not one case at a time from a probe | open (2026-11-25, considered by the master agent; not started) | Next: generate from the grammar, compare with `mathexpr`, `exactexpr` and I9's second evaluator; every expression a reader computes while the grammar gives two values is a fault to read. The debatable readings waiting on the developer become rows of its table. |

## G. The Sandbox

Catalog: [sandbox](../sandbox.md).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| G1 | The verifier MIP writes itself: roots put back into the equation, an identity tested at random points, small cases enumerated. No model code runs | open (2026-11-25) | answers P8 (extra roots) and P9 (a maximum guessed) from the mathematics |
| G2 | Model-written code: `--loop-block`, `--verify-gate`, `--loop-hint` | decide | test only; arm C has a smoke run and no result |
| G3 | The rest of the Sandbox track (merge of `xeno/mip-sandbox`, Adapter, workspace) | deferred | not mathematics; listed in the catalog |

## T. Tests and measurements

Sub-plans: [round 10](2026-11-13-round10.md), [missed work](2026-11-08-missed-work-plan.md). Order of a test: simulation, a fork
test at the act, then a frozen set (`AGENTS.md`); the nine-item report before every live run.

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| T1 | frozen10 with `--verified-close` by fork (48 rows where the question is one fixed computation, 2 seeds) | done (2026-11-25; rule score only) | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 (8.64 CU): A 90, B 93 of 96; B alone right 3, A alone right 0, one-sided sign test p = 0.125; 0 right to wrong; 5 forced (all `div_big`), gold boxed on all 5; the 3 gains are class "written by software". Pending: read the 5 acts and 6 wrong A answers in text; post bilingual issue #25 comment after developer approval; adoption is the developer's |
| T2 | frozen10 becomes development rows once T1 is read | done (2026-11-25) | frozen10 has been read and is now development rows; record in `docs/INDEX.md` |
| T3 | The next frozen set (a new seed, every id seen excluded; MATH-500 level 5 has 49 unused questions) | open | drawn only when a mechanism has passed its fork test |
| T4 | Rule and API reader agreement on long cut decimals; the API reader on every written-answer test | blocked | the reader's key (this PC only) |
| T5 | Round 10's full run (73 rows x 2 seeds x 3 arms, 11-13 h) | decide | written for the developer's approval; no result |
| T6 | Best config against plain on bf16 (120 fresh rows) | blocked | compute units; says whether the gain is more than a 4-bit model's |
| T7 | `-cram 0 --prio 2`, an ABBA run | open | adoption is the developer's |
| T8 | A generator of cases per object x operation x notation, the exact arithmetic as the oracle | partly (2026-11-25, `07bd1f9`) | `tools/igc/reader_cases.py`: cases with near misses that must stay unknown; D8's reader, the tracker and the repeating decimal each pass it in their own tests (3 seeds x 1,000 rounds: 0 failures). Every further reader passes it before any set |
| T9 | Colab: a session ends about an hour after the last client exec, even mid-job | done | keep-alive outside the agent, partial records pulled every 30 minutes |
| T10 | The PC preflight: one command that must pass on the PC before any VM is opened: the patch applies to the pinned llama.cpp commit (LF checked), the shim harness passes, and `tir4b` runs end to end against a fake server with every flag of the arm that will run, through the first finished answer, scoring, `answer_class`, `records.json` and `report.json` | open (2026-11-25, considered by the master agent; not started) | Next: make the fake-server run being written for the smoke's exit 1 a kept script and a test; gate: a live launcher refuses to start without a preflight pass of the same commit. |
| T11 | The fork bank: for each mechanism that acts at one place (I6 at a loop close, D2 at a false line, L5 at the start of a trial-division run, I2 at a repeating quotient, L4 at a doubt), the stored prefixes up to the act; a run continues each prefix N times with the act and N times without, same seeds. It costs the tokens after the act, not the whole answer, and several mechanisms share one session | open (2026-11-25, considered by the master agent; not started) | Next: build the bank from development rows (`results/token-channel`, frozen10), one launcher for all; gate: every act's value checked again independently before the run; result stated per class of answer. |
| T12 | Power before a measurement, and the noise floor: frozen10's control was right on 90 of 96, so 3 pairs turned could not reach p < 0.05 (5 pairs with none against are needed). Before a frozen set is drawn, estimate the discordant pairs from the fork tests and choose rows where control has misses the mechanism can reach (the smallest-run rule); an A/A run (the same arm twice, different seeds) on the engine and machine of the measurement gives the noise floor, which no layer has yet | open (2026-11-25, considered by the master agent; not started) | Gate: no frozen set is spent on a run whose expected discordant pairs cannot reach the threshold. |
| T13 | The first false line of every wrong answer, in every run's report: D1's checker gives the first line software can prove false; each wrong answer is then one of: a slip at a place MIP reached (value wrong: a stop), a slip at a place MIP reads but did not act on, a slip at a place nothing reads (by coverage cell), no false line found (method or reading of the question), the answer differs from the value in the thinking, after a loop close | open (2026-11-25, considered by the master agent; not started) | Gives caught / should have caught with its denominator by cause, and orders the coverage work by what wrong answers contain, not by a set's families. Next: a script over `records.json`; run on the 144 stored answers and frozen10. |

## Docs that are stale

`README.md` (state of 2026-11-09, no token channel); `docs/INDEX.md` (control alone 7 in one place and 5 in another; the Thai row for
Compute); `docs/ERRATA.md` (rows X276-19, -21, -22, -24 and MS-38 end mid-row); S11 and I5 above (`docs/failures.md` and `docs/inject.md` no longer list `--exact-answer` as queued, 2026-11-25); `scripts/a100/README.md` describes round 9 only.

## Not now, with the reason

- The latent path: paused by the developer; the input gate never passed.
- Other models (Qwen3.6-35B-A3B, Flash-Next) and the fine-tune: after the 4B is settled (`AGENTS.md`, "Order of models").
- The protocol spec and the module refactor: after the methods stop changing.

## Waiting on the developer

`--verified-close` (after T1); model-written code in the Sandbox (G2); the API reader's key (T4); round 10's full run (T5); CUDA
questions (C5); `-cram 0 --prio 2` (T7). Where a line is proved false and software has no exact right form to steer (a wrong expansion; M6's interval refutation): may MIP step back and only ban the wrong continuation, steering nothing? It is a check, not a value. `sympy` and `mpmath` (BSD) are on this PC: may they be used as the oracle of generators and audits (never the reader, never at run time), beyond today's tests?

---

# แผนแม่บท MIP Math (ภาษาไทย)

ตั้งเมื่อ 2026-11-25 ตามคำสั่งผู้พัฒนา: "Agent มักหลงลืมว่าต้องทำอะไรต่อ เช่น pipeline ที่ยังไม่เสร็จตามแผน" หน้านี้คือรายการเดียวของ
งานที่ยังเปิดอยู่ฝั่งคณิตศาสตร์ แผนย่อยฉบับอื่นยังอยู่ที่เดิมและลิงก์จากหน้านี้ หน้านี้บอกว่าแต่ละแผนเหลืออะไร ลำดับเป็นอย่างไร
และสิ่งที่ต้องทำต่อคืออะไร

## Agent ใช้หน้านี้อย่างไร

1. **อ่านตอนเริ่มทุก session** ก่อนเลือกงาน เริ่มจากหัวข้อ "งานถัดไป"
2. **แก้หน้านี้ในรอบเดียวกับงาน:** สถานะ ตัวเลขที่วัดได้พร้อมป้าย build หรือรายการใหม่ ผลที่อยู่แค่ในแชตถือว่า Agent คนถัดไปยังไม่รู้
3. **ไม่มีรายการไหนหายไปเงียบ ๆ** รายการจบได้สองแบบ คือ *เสร็จ* (พร้อมผลและที่บันทึก) หรือ *ยกเลิก* (พร้อมเหตุผลที่วัดหรือระบุไว้)
   แผนที่สร้างได้บางส่วนต้องเขียนว่าส่วนไหนยังไม่ได้สร้าง
4. **แนวคิดใหม่ต้องมีรายการในหน้านี้ก่อนมีโค้ด** พร้อมคำบรรยายทางคณิตศาสตร์ (ไม่มีชื่อ module ถ้อยคำของชุดทดสอบ หรือ id ของแถว)
   เกณฑ์ผ่าน และแผนย่อยถ้าจำเป็น
5. กฎอยู่ใน `AGENTS.md` สถานะปัจจุบันของทุกกลไกอยู่ใน catalog (`docs/INDEX.md`) หน้านี้คือลำดับของงาน

คำบอกสถานะ: **เสร็จ**, **บางส่วน** (ระบุสิ่งที่ขาด), **เปิด** (ยังไม่เริ่ม), **กำลังรัน**, **ติด** (ระบุว่าติดอะไร),
**รอตัดสิน** (ผู้พัฒนาตัดสิน), **พักไว้** (พร้อมเหตุผล), **ยกเลิก** (พร้อมเหตุผล)

## หลักยึด: คณิตศาสตร์ ไม่ใช่ชุดทดสอบหรือ model

- หน่วยของการออกแบบคือวัตถุทางคณิตศาสตร์ การดำเนินการ และสัญกรณ์ การเอื้อมรายงานเป็น วัตถุ x การดำเนินการ x สัญกรณ์ แยกตามตระกูล
  ไม่รายงานตาม module ของชุดทดสอบ
- กลไกทดสอบด้วยกรณีที่สร้างจากไวยากรณ์ของสัญกรณ์ โดยมี MathBackend เป็นตัวให้ค่าที่ถูก ชุดทดสอบใช้หาจุดบกพร่อง ชุด frozen วัดได้ครั้งเดียว
- คำตัดสิน "เท็จ" หมายถึงเท็จทุกการอ่านของ `=` อย่างอื่นเป็น "ไม่รู้" และไม่แตะ
- คำตัดสินวันที่ 2026-11-25 (อยู่ใน `AGENTS.md`): ขั้นที่เท็จในช่วงคิด ให้ถอยแล้ว steer ได้ เมื่อการตรวจแน่นอน และสัญกรณ์ทศนิยมซ้ำนับเป็น
  ค่าที่ software คำนวณ

## งานอยู่ตรงไหน (2026-11-25)

| เรื่อง | สถานะ | build · engine · เครื่อง |
|---|---|---|
| General Style + ตัวปิด loop เทียบ control, frozen9, 240 คู่ | rule 218 เทียบ 161, API reader 216 เทียบ 161, p = 1e-13; control ถูกฝ่ายเดียว 5 | 4B NVFP4 W4A8 · llama.cpp · PC layer |
| token channel เทียบการใส่เป็นข้อความ | ผ่าน gate 1-3; ไม่มีผลเกิน noise (21 เทียบ 19 จาก 32, p = 0.39) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer |
| รอบ 10 ชุดสั้น (แถวพัฒนา) | rule 29 / 34 / 36 จาก 38 (A / B / CH); steer 5,789 ค่า ผิด 0 | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer |
| frozen10, 48 แถว x 2 seed, arm CH; `--verified-close` แบบ fork ที่ answer close | **เสร็จ** (เฉพาะ rule score ยังไม่มี API reader): A 90, B 93 จาก 96; B ถูกฝ่ายเดียว 3, A ถูกฝ่ายเดียว 0, sign test p = 0.125, ถูกเป็นผิด 0; บังคับตอบ 5 (ทั้งหมด `div_big`) ใส่ค่าถูกทั้ง 5; 3 ข้อที่พลิกเป็นชั้น "software เขียน" กลายเป็นแถวพัฒนาแล้ว | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 |
| best config เทียบ plain บน bf16 | ยังไม่ได้รัน (compute unit) | 4B bf16 · vLLM · A100 |

## งานถัดไป ตามลำดับ

Agent ที่ไม่มีคำสั่งอื่น ให้ทำรายการแรกที่ไม่ติด

0. **T10** preflight บน PC ก่อน Colab session ใดต่อจากนี้ (สอง session เสียวันนี้เพราะข้อผิดพลาดที่การตรวจบน PC หาเจอ: CRLF ใน patch และ exit 1 ที่ไม่มี traceback)
1. **Live smoke ของระบบ channel เต็มปี 2026-11-25** บน Colab L4 (Gate 1 **PASS** 6/6 ตรงทุกตัวบน 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4, `results/token-channel/gate1-l4-2026-11-25.txt`; smoke 2 แถวจบ exit 1 หลัง ~8 นาทีโดยไม่ได้เก็บ stderr — รันซ้ำด้วย `SKIP_STOCK=1` พร้อม stream log เพื่อตรวจ `dist`, `needed`, `detectors`, `by_class`)
2. **I6** ต่อ `--closing-line` (ปิดไว้ตามค่าเริ่มต้น) แล้ว fork test ที่จุดปิด loop (I7 **เสร็จ** `510ad0e`; I8 `--steer-needed` record-only **เสร็จ** `50ef77b`; โพสต์ผล frozen10 บน issue #25 และ issue #26 สำหรับบั๊ก C6 แล้ว)
3. **งานต่อของ T1:** อ่านข้อความของ 5 จุดที่แทรกและ 6 คำตอบที่ A ผิดใน frozen10; ขออนุญาตผู้พัฒนาก่อนโพสต์คอมเมนต์สองภาษาบน issue #25 และรอตัดสินเรื่อง `--steer-needed` (I8)
4. **รันพัฒนาของระบบเต็ม** (พร้อมรายงาน 9 ข้อ) บนแถวที่มีพีชคณิตจริง (MATH-500) + เลขคณิต เทียบ control ใหม่บน build เดียวกัน (W2 เปลี่ยน `--approx-put`) และอ่าน `detectors` ใน `report.json` (D5) ก่อนหน้านั้น: **I9** และ **C8** ใน session เดียวกัน: fork bank **T11** สำหรับ I6, D2, L5, I2
5. **D2** ถอยแล้ว steer บนบรรทัดที่เท็จ เฉพาะรูปที่ D8 กำหนด (simulation แล้ว fork test ที่จุดแทรก); **L5** การค้นหาตัวประกอบ (fork test ที่จุดเริ่มของการลองหาร)
6. **I1** ชั้นของรูปที่เท่ากันกับรูปที่โจทย์ขอ
7. **L4** ข้อสงสัยว่าโจทย์อ่านว่าอย่างไร (คำบรรยาย simulation fork) ก่อนจับชุด frozen ชุดถัดไป
8. **แผนความครอบคลุม W5+** ([แผนความครอบคลุม](2026-11-25-math-coverage-plan.md); สร้างและ probe W1–W4 แล้ว: ครอบคลุม 41, คำนวณได้แต่เอื้อมไม่ถึง 89, ยังไม่คำนวณ 28, ค่าผิด 0 จาก 8,860 กรณี)
9. **C1** วัดการเอื้อมของ 369 operation ที่ข้อความยังเอื้อมไม่ถึง บนคำตอบที่ผิดของ MATH-500
10. **G1** ตัวตรวจที่ MIP เขียนเอง (แทนรากกลับ ทดสอบเอกลักษณ์ด้วยค่าสุ่ม ไล่กรณีเล็ก)
11. **T3** ชุด frozen ชุดถัดไป เมื่อข้อ 5 ถึง 7 อย่างน้อยหนึ่งข้อผ่าน fork test

## S. token stream (channel)

แผนย่อย: [design](2026-11-12-mip-token-channel-design.md), [แผนสร้าง](2026-11-12-mip-token-channel-plan.md),
[เกณฑ์รับ](2026-11-12-mip-token-channel-prd.md)

สภาพจริงของ channel ที่สร้างแล้ว: shim เห็น logit ทุกตัว แต่ส่งให้ MIP เฉพาะ token id และถาม MIP เฉพาะที่ token กระตุ้น (`=`,
`\approx`, จบบรรทัด, `\equiv`) plan ทำได้แค่บังคับหรือห้าม token ตัวตรวจจับ loop ยังอ่านข้อความเป็นช่วงในตัวขับ และการตัดข้อความต้องจบ
request (ยังถอย slot ไม่ได้)

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| S0 | ระยะ 0-1: shim, link, service, driver, ค่าผ่าน channel | เสร็จ | ผ่าน gate 1-3 |
| S1 | ส่งความน่าจะเป็นมากับทุกคำถาม: token อันดับต้นและความน่าจะเป็น ณ จุดกระตุ้น | บางส่วน: สร้างแล้ว, Gate 1 PASS บน Colab L4 (`results/token-channel/gate1-l4-2026-11-25.txt`); รอ live smoke (2026-11-25, `5733a49`, `3edef00`) | shim ส่ง `dist` (softmax ของ logit ดิบ, k อันดับแรก ค่าเริ่มต้น 8) ก่อน plan ที่รออยู่ service ผูก plan กับ dist (`Planner.on_dist` เก็บ แทน หรือระงับได้) และบันทึก `dist_rank`, `dist_p`, `dist_p_allowed`, `dist_top` ลง event ทดสอบกับ shim ปลอม, native harness (`tools/test_mip_shim_harness.py` 5/5), build บน PC (MSVC 19.50) และผ่าน **Gate 1 PASS (6/6 ตรงทุกตัว)** บน 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 ต่อไป: live smoke พร้อม stream log เพื่อตรวจ `dist` / `no plan for slot` |
| S2 | ย้ายตัวตรวจเข้า service ทำงานทีละ token หรือทีละบรรทัด: ตัวตรวจความสัมพันธ์ที่จบบรรทัดก่อน แล้วตัวตรวจ cycle บน token id | บางส่วน: สร้าง ต่อ และ replay แล้ว ยังไม่เคยให้ลงมือจริง (2026-11-25, `b19aca4`, `e24f230`) | `tools/igc/stream_detect.py`: `EarlyCycle`, `RepeatCycle`, `LineBack` อ่านทีละ token ใน service (`--stream-detect` นับอย่างเดียว; `--stream-act` ให้ตัวขับลงมือ); ต่อตัวอ่านจบบรรทัดแล้วใน `tools/igc/stream_readers.py` (`--closed-equation`, `--algorithm-track`, `--repetend` ปิดไว้ตามค่าเริ่มต้น) replay เทียบ 144 คำตอบ (`results/token-channel/stream-parity.txt`): ต่าง 0 ที่ท้ายบรรทัด 105,477 จุด และจุดตรวจการซ้ำ 267,495 จุด ตรวจ `miss1/a dm_div_big-5070#1` แล้ว: `repeat_cycle` ที่ token 15,041 เป็น loop `5647 * 4562262626...` เดียวกับที่ตัวขับปิดที่ 43,694 (ประหยัด 28,653 token) ต่อไป: รันพัฒนาจริง |
| S3 | steer เฉพาะเมื่อจำเป็น: ไม่ออก plan ถ้า token แรกของค่าที่ถูกเป็นตัวเลือกแรกของ model อยู่แล้ว | บางส่วน: ต่อแล้ว (`--steer-needed`, `e24f230`); รอตัดสิน I8 | rank probe ได้ 92.3 % ของ 300 จุดเป็นอันดับ 1 ปัจจุบัน `--steer-needed` ปล่อยขั้นแรกเป็นอิสระเมื่อเป็นอันดับ 1 รอผู้พัฒนาตัดสิน I8 (บันทึกอย่างเดียวเทียบงด plan) |
| S4 | bias แบบอ่อนเคียงกับบังคับและห้าม และการทดลองแรกของแผน: บังคับเทียบ `--logit-value` +8 ที่ตำแหน่งเดียวกัน | บางส่วน: bias สร้างและทดสอบแล้ว ยังไม่อยู่ใน server (2026-11-25, `5733a49`) ยังไม่ได้รันการทดลอง | plan ใส่ `bias` ต่อขั้นและ `dag_bias` (ยก ไม่ห้าม) ได้ service ปฏิเสธถ้า `caps` ของ shim ไม่ระบุ ต่อไป: หลังสร้าง server ของ S1 ทำการทดลอง ตัวแปรเดียว แถวและ seed เดิม |
| S5 | hook ใน server ให้ถอย slot ได้ การถอยจะไม่ต้องเปิด request ใหม่ | ติด (2026-11-25, `5733a49`) | อยู่ใน protocol แต่ service ปฏิเสธ: sampler เข้าถึง token ของ slot ไม่ได้ และ 4B เป็น model แบบ hybrid ที่ state ตัด suffix ออกไม่ได้ hook ที่เล็กที่สุดอธิบายใน `third_party/llama.cpp/README.md` จนกว่าจะมี การถอยต้องเปิด request ใหม่ (218-277 ms ต่อครั้ง) |
| S6 | ตัวตามอัลกอริทึม: plan แบบมีสถานะ เก็บสายค่าทั้งหมดของอัลกอริทึมที่รู้จัก (หารยาว, Euclid, ลองหาร) แล้ว steer ตัวเลขในสาย | บางส่วน: สร้างตัวตามแล้ว ยังไม่ต่อเข้าตัวรัน (2026-11-25, `07bd1f9`, `c630abf`) | `tools/igc/algorithm_track.py` (Euclid, ลองหาร, หารยาว; test ในไฟล์ของมันเอง กรณีที่สร้างขึ้น `tools/igc/reader_cases.py`) บน 144 คำตอบที่เก็บไว้ (`scripts/reader_sim.py`, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer): ลงมือ 841 ครั้ง ใน 823 บรรทัดที่ตัวอ่านของ D8 กับตัวตามลงมือทั้งคู่ ค่าตรงกัน แถวพัฒนา: ใช้หาบั๊ก ไม่ใช้ตั้งกฎ ยังไม่มีผลรันจริง ดู L5 |
| S7 | ที่เหลือของระยะ 2: D14 (ชื่อที่เป็นตัวถูกดำเนินการ), D16 (ธงผิดของ `--check-hand`) | เปิด | D16 ถูกแทนด้วย D1 ข้างล่าง |
| S8 | ที่เหลือของระยะ 3: P13 ยังไม่มีกฎ, L7 / P12 (ปิดเร็วเกิน), I8, I17 | เปิด | ดู L6, L7 |
| S9 | ที่เหลือของระยะ 4: ส่วนต่อประสาน module ย่อย และกฎเมื่อสอง module ต้องการขั้นเดียวกัน | บางส่วน: สร้างกฎเมื่อขัดกันแล้ว (2026-11-25, `b19aca4`) | `stream_detect.Arbiter`: ตัวตรวจที่อ่านอย่างเดียวไม่เคยลงมือ สิ่งที่พบในขั้นเดียวกันรวมเป็นการลงมือเดียว (ตาม `ORDER`) ค่าที่กำลัง steer หรือ plan ที่รอคิวเลื่อนการลงมือไปหลัง plan จบ test `tools/test_stream_detect.py` การปิดของตัวขับเองยังลงมือโดยไม่ผ่านกฎ (1 กรณีในคำตอบ channel ที่เก็บไว้ ไม่เป็นอันตราย) ยังไม่ได้สร้าง: ส่วนต่อประสาน module ย่อย |
| S10 | port ไป vLLM และ Strata-xeno | พักไว้ | หลังวิธีการหยุดเปลี่ยน |
| S11 | checkbox ของหน้าแผนและหัวเอกสาร design เคยเขียนว่ายังไม่ได้สร้าง | เสร็จ (2026-11-25, `02ebb7b`) | แก้หัวเอกสาร design และ checkbox ของหน้าแผนจากโค้ดและบันทึกแล้ว |
| S12 | ช่องว่างของ trigger ที่การตรวจช่องว่างของ channel พบ ([channel gap audit](2026-11-25-channel-gap-audit.md) หัวข้อ 3): (1) การตรวจจับยังไม่อยู่บน stream (2) ไม่มีตัวอ่านกลางบรรทัดหรือต้นบรรทัด (ตัวดำเนินการ 136,126 จุด จบบรรทัด 105,477 จุด) (3) ไม่มี plan แบบอ่อนและไม่มี "จบ request" (4) `\equiv` และคำบอกค่าถามเฉพาะเมื่อมี `--relation-put` (20,846 จุด) (5) ไม่มีกฎเมื่อขัดกัน (6) ไม่มีจำนวนต่อตัวตรวจ (7) token `=` ที่ติดกับอักษรอื่น (527 จุด คำนวณค่าได้ 18 จุด) | บางส่วน (2026-11-25) | (1) สร้างแล้ว ยังไม่เคยลงมือจริง (S2); (5) สร้างแล้ว (S9); (6) สร้างแล้ว (D5); (7) `--glued-equals` เป็นแค่การลงทะเบียน ปิดไว้ตามค่าเริ่มต้น; (3) S1 และ S4 สร้างแล้ว ยังไม่มี plan จบ request; (2) ต้องต่อตัวอ่านของ D8, S6, I2 ที่ `LineReader` / `TokenReader`; (4) ตัดสินด้วยรอบที่วัดได้ (simulation บอกว่า p < 0.05 เกินกำลังของแถวที่มี) จำนวนมาจาก 144 คำตอบที่เก็บไว้ 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer |
| S13 | เบาะแสสำหรับ S5 (ยังไม่ยืนยัน): S5 ติดเพราะ 4B เป็น model แบบ hybrid ที่ตัดส่วนท้ายของ state ออกไม่ได้ server llama.cpp รุ่นใหม่เก็บ context checkpoint สำหรับ model แบบนี้โดยตรง (เก็บ recurrent state เป็นจุด ๆ ตัด attention cache ตามตำแหน่ง) ตรวจว่า commit ที่ปักไว้ `1deefcca3` มีหรือไม่ หรือ commit ไหนเพิ่มเข้ามา และ checkpoint ที่ท้ายทุกบรรทัด (state เล็กของส่วน recurrent) ทำให้การถอยกลับไปต้นบรรทัดได้โดยไม่ต้องส่ง request ใหม่หรือไม่ | เปิด (2026-11-25, master agent พิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: อ่านซอร์สของ server ที่ commit ที่ปักไว้; รายงานขนาดและเวลาของ checkpoint หนึ่งอันบน 4B การถอยคือสิ่งที่ D2 และ D8 ใช้ลงมือ ข้อนี้จึงกำหนดต้นทุนของทั้งสอง |

## D. การตรวจจับ

แผนย่อย: [detection coverage](2026-11-10-detection-coverage-plan.md), catalog [detect](../detect.md)

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| D1 | ตัวตรวจความสัมพันธ์แบบเข้ม: ทุก `A = B` ที่ model เขียน อ่านเฉพาะที่สัญกรณ์ปิดครบ ตัดสิน จริง / เท็จ / ไม่รู้ | บางส่วน (วัด 2026-11-25) | บน 144 คำตอบชุดพัฒนา (4B NVFP4 W4A8 · llama.cpp+MIP): อ่านได้ 16,311 จาก 42,867 บรรทัดที่มี `=`; ตัดสินเท็จ 3,268 ในตอนแรก เหลือ 939 หลังเพิ่มการอ่าน ทศนิยมตัดหรือปัด ผลรวมสะสม ผลหารจำนวนเต็ม ตัวถูกดำเนินการที่ปัดมาแล้ว บรรทัดที่ทำงานใน mod m และแถวของการบวกแนวตั้ง ใน 939 จุด: 870 เป็นรูป `N = p x q + r` (ทุกจุดเศษจริงไม่เป็นศูนย์และ model ก็เขียนไม่เป็นศูนย์ ข้อสรุปไม่เปลี่ยน; 763 จุดผลหารถูก) อีก 69 จุด (52 แบบ อ่านบริบทครบทุกแบบ): ราว 31 แบบ model ถามหรือปฏิเสธเอง (`? No`, `Maybe`, `If it was`), 5 แบบทำงานใน mod m ที่ระบุไว้บรรทัดอื่น, 7 แบบเป็นทศนิยมที่ลงท้าย `...` และหลักผิด, 1 แบบเป็นผลบวกเลขโดดที่เขียนด้วย `=`, 1 แบบตัวคำนวณอ่านผิดเอง (C6) ที่เหลือเป็นความผิดที่เขียนเป็นข้อเท็จจริง โดย 2 แบบอยู่ในคำตอบที่จบผิด (`604023 = 21 x 86289`, `230104 = 16 x 28763`) สิ่งที่ได้: บรรทัดนั้นถูกยืนยันหรือแค่ลองดู เป็นการให้เหตุผลของ model ไม่ใช่สัญกรณ์ คำตัดสิน "เท็จ" อย่างเดียวจึงยังไม่พอให้แทรก งานต่อ: คำตัดสินต้องมีเงื่อนไข "ถูกยืนยัน" (ไม่มี `?` และไม่มีคำตั้งสมมติฐานในบรรทัด) และการแทรกจำกัดอยู่ที่ D8 ตัวอ่านเดิมของ `--check-hand` ติดธงบรรทัดกลุ่มนี้ 37 บรรทัด |
| D2 | ถอยแล้ว steer บนบรรทัดที่เท็จ (ผู้พัฒนา 2026-11-25) | เปิด ต้องมี D8 | เฉพาะรูปที่ D8 นิยาม simulation: ถอยกี่ครั้ง มีครั้งไหนถอยบนบรรทัดที่ model แค่ลองดูหรือไม่ แล้ว fork test |
| D3 | ตารางค่าที่ model กำหนดเอง (`x = 3`) ใช้ตรวจบรรทัดถัดไป ไม่ใช้ใส่ค่า | เปิด | การแทนค่าเพื่อใส่ค่าวัดนอกตัวอย่างแล้วต่าง 207 จุด จึงไม่สร้าง |
| D4 | คิวของแผน coverage: แยกสาเหตุของ 621 จุดที่ไม่ได้ใส่ค่า ตาราง union และ PC run ทีละตัวตรวจ | เปิด | งาน CPU ก่อน |
| D5 | ตัวตรวจทุกตัวรายงานจำนวนภายในเงื่อนไขของตัวเองในทุกรอบ | บางส่วน: สร้างแล้ว ยังไม่เคยรันจริง (2026-11-25, `b19aca4`) | `tools/igc/detect_report.py`: `report.json` มี `detectors` เพิ่ม ทุกกลไกของ arm เป็น `on` หรือ `off: <เหตุผล>` พร้อมจำนวน read / held / acted / declined แยกตามเหตุผล ต่อไป: อ่านจากรอบแรกของระบบเต็ม (งานถัดไป ข้อ 5) |
| D6 | ต่อ `UnifiedDetector` เข้าตัวรัน | บางส่วน: ต่อแบบอ่านอย่างเดียวแล้ว (2026-11-25, `b19aca4`) | `--unified-detect` (`UnifiedWatch`) ปิดไว้ตามค่าเริ่มต้น นับอย่างเดียว ยังไม่เคยวัด |
| D7 | สัญญาณจาก drafter, MoE router, probe | พักไว้ | ต้องใช้ engine ที่เปิดข้อมูลนี้ router มาพร้อม Qwen3.6-35B-A3B |
| D8 | สมการปิดที่เลขคณิตกำหนดตัวเลขหนึ่งตัวไว้แน่นอน: ขั้นตอนวิธีการหาร (`N = d x q + r`, `0 <= r < d`), คู่ตัวประกอบ, การแยกตัวประกอบครบ บรรทัดที่เท็จในรูปเหล่านี้มีวิธีเติมที่ถูกแบบเดียว | บางส่วน: สร้างตัวอ่านแล้ว (`tools/igc/closed_equation.py`, 2026-11-25) ยังไม่ได้ต่อเข้าระบบ | กรณีที่สร้างขึ้น (`tools/igc/reader_cases.py`): ล้มเหลว 0 ใน 3 seed x 1,000 รอบ **นโยบาย (ผู้พัฒนาอนุมัติ 2026-11-25):** (1) บรรทัดลองหารถือว่าถูกยืนยันเมื่อคำสอดคล้องกับเศษที่เขียน (`No` คู่กับเศษไม่เป็นศูนย์, `Yes` คู่กับศูนย์; บน 144 คำตอบ `No` ตามหลังเศษไม่เป็นศูนย์ 766 จาก 767 ครั้ง `Yes` ตามหลังศูนย์ 7 จาก 7 และหลัง `No` model ไม่เคยลองตัวหารเดิมซ้ำ) (2) นับทุกบรรทัดที่เท็จ แต่แทรกเฉพาะเมื่อความผิดเปลี่ยนสิ่งที่ตามมา (`changes_conclusion`): เศษผิดข้ามศูนย์ คู่ตัวประกอบ การแยกตัวประกอบ บน 144 คำตอบ (4B NVFP4 W4A8 · llama.cpp+MIP): บรรทัดเท็จ 829 นับอย่างเดียว 827 (รูปหาร เศษไม่เป็นศูนย์ทั้งสองทาง) **แทรก 2 ครั้ง** ค่าถูกทั้งคู่ (`2160 = 2^5 x 3^3 x 5` -> `2^4`; `230104 = 16 x 28763` -> `8` ในคำตอบที่จบผิด) งานต่อ: ต่อที่ hook จบบรรทัด (S2) แล้ว D2 |
| D9 | การหยุดที่ `=` ของ arm ข้อความ บน token ที่ลงท้ายด้วย `=` และมีอักษรนำหน้า (`)=`, `}=`, `` `= ``, `|=`): การตรวจช่องว่างของ channel นับได้ 161 จุดใน arm ข้อความ (366 ใน arm channel) รวม 527 จุด **18** จุดที่ตัวอ่าน `=` คำนวณค่าได้ (`)=` 14, `|=` 4) | เปิด (2026-11-25; channel gap audit หัวข้อ 1) | ใต้ channel `--glued-equals` ลงทะเบียน token เหล่านี้เป็น trigger (ปิดไว้ตามค่าเริ่มต้น เป็นแค่การลงทะเบียน) การหยุดที่ `=` ติดอักษรของ arm ข้อความไม่ใส่อะไรเลยที่จุดเหล่านั้น (รายงาน 2026-11-25; การตรวจช่องว่างให้จำนวน ตัวการหยุดเองต้องอ่านใน `tir4b` ก่อนแก้) ให้อ่านค่า 18 จุดก่อนเขียนกฎ ค่าที่เริ่มกลาง token (`=-`, `=\`, `=(`) อ่านได้ 0 จาก 465 จุดในคำตอบเหล่านี้ ไม่ต้องมีกฎ จำนวน: 144 คำตอบที่เก็บไว้ 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer |
| D10 | ความตรงของตัวถูกดำเนินการ: ตัวเลขที่ model คัดลอกจากโจทย์ Software ถือตัวเลขของโจทย์ ชุดตัวเลขที่ตามเลขยาวของโจทย์ไป k หลักแล้วเบี่ยงออก อาจเป็นการคัดลอกพลาด หรือเป็นอีกตัวเลขที่ได้มา วัดก่อน บันทึกอย่างเดียว: บนคำตอบที่เก็บไว้ การเบี่ยงหลัง prefix ร่วมยาวเป็นการพลาดกี่ครั้ง (บรรทัดนั้นเท็จตาม D1) และเป็นอีกตัวเลขกี่ครั้ง ถ้อยคำของโจทย์เองอนุญาตให้ steer ได้ (`AGENTS.md`) จึงมีกฎได้ถ้าการวัดพบกฎที่ไม่เคยผิด | เปิด (2026-11-25, master agent พิจารณาแล้ว ยังไม่เริ่ม) | เกณฑ์: ไม่ลงมือกับตัวเลขที่ไม่ใช่การคัดลอกเลย |
| D11 | ความน่าจะเป็นของ model บนตัวเลขเป็นบันทึก: S1 ส่งการกระจายเฉพาะที่ trigger บันทึกทุก token ของชุดตัวเลข (บันทึกอย่างเดียว) แล้วถามว่าความน่าจะเป็นต่ำบอกจุดที่ค่าของ model ผิดและไม่มีตัวอ่านใดคำนวณได้หรือไม่ มันให้ค่าไม่ได้ จึงไม่เคยลงมือ แต่บอกว่าควรครอบคลุมจุดที่ยังไม่มีตัวอ่านจุดไหนก่อน | เปิด (2026-11-25, master agent พิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: ต้องให้ shim ส่ง `dist` บน token ตัวเลขภายใต้ flag; แล้วรันพัฒนาหนึ่งครั้ง |
| D12 | Lexer เดียวของ stream และ event แทน trigger token ทุกวันนี้ reader แต่ละตัวลงทะเบียน token ที่อยากให้ถามที่นั่น (`=`, `\approx`, ท้ายบรรทัด, `\equiv`) ค่าที่เริ่มกลางบรรทัด ภายใน token (`=-`, `)=`) หรือหลัง operator จึงไม่เคยถูกเห็น (S12: 136,126 ตำแหน่ง operator) lexer แบบ incremental ตัวเดียวใน service อ่านทุก token และถือสถานะของข้อความ (อยู่ในหรือนอกโหมดคณิตศาสตร์ ภายใน `\frac{` ช่วงตัวเลข operator เครื่องหมายความสัมพันธ์ ท้ายบรรทัด) แล้วส่ง event: ตัวเลขเริ่ม ตัวเลขจบ เครื่องหมายความสัมพันธ์ ตัวถูกดำเนินการครบ ท้ายบรรทัด เปิดและปิดโหมดคณิตศาสตร์ ตัวตรวจทุกตัว subscribe event ไม่มีตัวใดระบุชื่อ token token ที่ติดกัน (D9) reader กลางบรรทัด (S12 ข้อ 2) และค่าที่เริ่มภายใน token กลายเป็นกรณีของ lexer ไม่ใช่กฎของตัวเอง | เปิด (2026-11-25, ตัวแทนหลักพิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: สร้างข้างตัว trigger บันทึกอย่างเดียว เกณฑ์: บน 144 คำตอบที่เก็บไว้ ทุกการถามของ trigger ปัจจุบันถูกสร้างซ้ำเป็น event (ขาด 0) แล้วนับตำแหน่งใหม่ต่อชนิด event |
| D13 | สถานะการอนุมาน: สิ่งที่ model พิสูจน์ได้แล้วจนถึงตอนนี้ ในรูปของ store แต่ละบรรทัดถูก parse เป็นความสัมพันธ์ในรูปแบบมาตรฐาน store เก็บข้อมูลที่โจทย์ให้ การกำหนดค่าของ model (`x = 3`) นิยามของมัน (`f(x) = ...`) และความสัมพันธ์ที่อนุมานได้ บรรทัดใหม่ถูกตรวจกับ store: จริง / เท็จ / ไม่รู้ สิ่งนี้รวม D3 (การกำหนดค่า) M2 (การตรวจเอกลักษณ์และคำตอบ) และ L2 (loop คือช่วงที่ไม่เพิ่มความสัมพันธ์ใหม่) เป็นวัตถุเดียว และเป็นสิ่งที่เอื้อมถึงบรรทัดที่ฝั่งซ้ายเป็นสัญลักษณ์ (69.7 % บน MATH, C1) store ใช้ตรวจ ไม่เคยใช้ใส่รูปสัญลักษณ์ (วัดแล้ว: ต่างกัน 207) | เปิด (2026-11-25, ตัวแทนหลักพิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: ข้อความว่าอะไรเข้า store และเมื่อไรที่การกำหนดค่าสิ้นสุด (กรณีใหม่ ตัวแปรใหม่ชื่อเดิม) simulation บนเฉลยของมนุษย์ก่อน (เท็จ 0 คือเกณฑ์ เหมือน `symbolic_check`) แล้วค่อยบนข้อความของ model |
| D17 | การตรวจที่ท้ายตัวเลข ควบคู่กับการ steer ที่ต้นตัวเลข เมื่อข้อความก่อนตัวเลขระบุนิพจน์ของมัน MIP steer ที่หลักแรก (วันนี้) เมื่อไม่ระบุ ก็ยังตรวจตัวเลขได้ทันทีที่เขียนหลักสุดท้าย (event ตัวเลขจบของ lexer) เทียบกับค่าที่สถานะการอนุมานหรือ M4 ทำให้แน่นอน ตัวเลขที่เท็จจะถูกถอยหนึ่งตัวเลข ไม่ใช่หนึ่งบรรทัด และก่อนที่ model จะสร้างต่อบนมัน | เปิด (2026-11-25, ตัวแทนหลักพิจารณาแล้ว ยังไม่เริ่ม) | เกณฑ์: ลงมือเฉพาะเมื่อคำตัดสินแน่นอน จำนวนตัวเลขที่ตรวจ จริง เท็จ และไม่รู้ ต่อรอบ ต้องมี D12 และ D13 หรือ M4 |
| D18 | Shadow mode: ตัวตรวจทุกตัวที่สร้างแล้วแต่ยังไม่รับเข้า รันแบบบันทึกอย่างเดียวในทุกรอบจริง ตัวตรวจที่แค่นับเปลี่ยน token ไม่ได้ (ความเท่ากับตอนปิด flag แสดงแล้วบน 144 คำตอบ) ดังนั้นทุกรอบวัดผู้สมัครทุกตัวโดยไม่มีต้นทุนเพิ่ม และบันไดของตัวตรวจเป็นกลไก: shadow นับ แล้ว replay ที่อ่านผิด 0 แล้ว fork test แล้วชุด frozen | เปิด (2026-11-25, ตัวแทนหลักพิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: flag เดียวที่เปิดตัวตรวจแบบนับอย่างเดียวทุกตัว เกณฑ์: token เหมือนกันทั้งเปิดและไม่เปิดบน seed เดียวกัน (วิธีของ Gate 1) |

## I. การใส่และ steer ค่า

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| I1 | ชั้นของรูปที่เท่ากัน (เศษส่วน จำนวนคละ ทศนิยม กรณฑ์): steer token ที่สะกดรูปใดก็ได้ที่จริง และอ่านรูปที่โจทย์ขอจากโจทย์ | เปิด (2026-11-25) | loop ชนิดเลือกรูปยังไม่มีกลไกตั้งแต่ถอน `--exact-answer` |
| I2 | ทศนิยมซ้ำ: steer ส่วนซ้ำและคาบในช่วงคิด (ผู้พัฒนา 2026-11-25) | บางส่วน: สร้างตัวอ่านแล้ว ยังไม่ต่อเข้าตัวรัน (2026-11-25, `07bd1f9`) | `tools/igc/repeating_decimal.py`: ส่วนก่อนซ้ำ ส่วนซ้ำ และคาบแน่นอน (ตรวจเทียบ `numbers.repeating_decimal` สำหรับ q < 300) สี่สัญกรณ์ ไม่เสนออะไรเมื่อคาบเกิน 60 บน 144 คำตอบที่เก็บไว้ (`scripts/reader_sim.py`): ลงมือ 3 ครั้งภายในขอบเขต loop ที่มันตอบคือหารยาวทีละหลักในคำตอบสุดท้าย (86 จาก 92 คำตอบที่ fork ถูกตัดตรงนั้น) ต่อไป: ต่อที่ hook จบบรรทัด แล้ว fork test |
| I3 | ค่าประมาณเป็นช่วง: ทุกการปัดในช่วงถือว่าจริง | เปิด | ต่อยอด `--approx-put` |
| I4 | รันจริงแบบจับคู่ของ cue ปิดคำตอบ (จบก่อน `{`) | เปิด ([missed work](2026-11-08-missed-work-plan.md)) | มีแค่ probe: 41 -> 100 จาก 112 |
| I6 | บรรทัดปิดช่วงคิด: ก่อนบังคับ `</think>` ตอนปิด loop ให้ steer การคำนวณตายตัวของโจทย์กับค่าของมันเป็นหนึ่งบรรทัดในช่วงคิด model เขียนคำตอบสุดท้ายเอง คำตอบแบบนี้อยู่ในชั้น "ได้รับการชี้นำโดย software" (ผู้พัฒนา 2026-11-25) | บางส่วน: จำลองแล้ว (2026-11-25) | Simulation บน frozen10 (96 คำตอบ, 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4, แถวพัฒนาแล้ว): 49 จาก 96 มี `loop close`, ทั้ง 49 เป็นการคำนวณตายตัว (`question_read.read_exact`), และ **5 จาก 6 คำตอบที่ A ผิด** (`dm_mul_div_longer-8068#0`, `dm_div_big-535#0`, `dm_div_big-565#0`, `dm_div_big-565#1`, `dm_div_big-9520#1`) เกิดหลัง `loop close` (เทียบ 3 ข้อที่ `--verified-close` พลิกที่ `answer close`) ต่อไป: ต่อ `--closing-line` (ปิดไว้ตามค่าเริ่มต้น) แล้ว fork test ที่จุดปิด loop |
| I7 | สามชั้นของคำตอบในทุกรายงาน: ของ model เอง / ได้รับการชี้นำโดย software / software เขียน (`AGENTS.md`) | เสร็จ (2026-11-25) | `tools/igc/answer_class.py` (`tools/test_answer_class.py`, ผ่าน 6): เพิ่ม `answer_class` ต่อคำตอบใน `records.json` และ `by_class` ใน `report.json` (`tir4b.py`) จัดชั้น `results/token-channel/` (144 คำตอบ): `dev1` a own 7/7, guided 13/13; b own 5/6, guided 14/14; `dev2` a own 6/6, guided 14/14; b own 3/4, guided 16/16; `miss1` a own 7/18, guided 12/14; b own 2/16, guided 16/16 (written 0) |
| I8 | steer เฉพาะเมื่อจำเป็น (S3) เป็นการวัด ไม่ใช่การแทรก: token ที่ถูกบังคับกับ token เดียวกันที่ model เลือกเองให้บริบทเหมือนกัน และที่ T 0.6 token อันดับหนึ่งไม่ได้ถูกสุ่มเสมอ การงด plan จึงมีแต่เสีย ให้ใช้ plan เสมอ และบันทึกใน event ว่า token ที่ถูกเป็นตัวเลือกแรกของ model หรือไม่ พร้อมความน่าจะเป็น | เสร็จ (2026-11-25) | ปรับ `--steer-needed` เป็นบันทึกอย่างเดียวแล้ว (`mip_planner.py`, `mip_channel.py`, `test_stream_readers.py`): บังคับ DAG เสมอและบันทึก `needed: False` / `True` + `dist_rank`/`dist_p` |
| I5 | หน้า inject ไม่มีหัวข้อของ `--question-quote`, `--answer-rewind`, `--letter-count`, `--approx-put`, `--verified-close` | เปิด | เอกสาร |
| I9 | ตัวประเมินสองตัวตอนใส่ค่า: ทุกค่าถูกคำนวณโดยตัวอ่านที่พบมัน และโดยตัวประเมินที่สองที่เขียนแยกกัน (การอ่านแบบเข้มของ `scripts/pc/value_audit2.py` ย้ายเข้า `tools/igc/`) และ steer เฉพาะที่ทั้งสองตรงกัน ถ้าไม่ตรงจะปฏิเสธและนับ C6 ตั้งกฎนี้ให้สามสัญกรณ์ ข้อนี้ทำให้เป็นกฎของทุกค่า ซึ่งเป็นสิ่งที่ "จริงภายใต้ทุกการอ่าน" ต้องการ | เปิด (2026-11-25, master agent พิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: replay บน 25,749 เหตุการณ์ที่เก็บไว้ (C7 คาดว่าปฏิเสธ 14 รายการ อ่านทุกรายการ); เกณฑ์: ไม่เสียค่าที่ถูกซึ่งการอ่านอื่นไม่ได้โต้แย้งจริงเลย วัดต้นทุนต่อ put |

## L. Loop

แผนย่อย: [decide layer](2026-11-10-decide-layer-design.md), [settle adoption](2026-11-10-settle-adoption-plan.md)

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| L1 | gate ของ decide layer: ขั้น 2, 3, 4 | เปิด | ตัวจำแนกตรงกับป้ายที่ติดด้วยมือ 55 จาก 69 |
| L2 | ความคืบหน้าคือข้อเท็จจริงใหม่: แปลงแต่ละบรรทัดเป็นรูปมาตรฐาน loop คือช่วงที่ไม่มีความสัมพันธ์ใหม่ | เปิด (2026-11-25) | เทียบกับ shape cap และ cover cap บน loop ที่เก็บไว้ ต้องมี C2 |
| L3 | ปิดช่วงคิดเมื่อค่าที่โจทย์ถามถูก model เขียนและตรวจแล้ว model เขียนคำตอบเอง | เปิด (2026-11-25) | รูปของ `--verified-close` ที่อยู่ในช่วงคิด |
| L4 | ข้อสงสัยว่าโจทย์อ่านว่าอย่างไร ทั้งที่มีค่าถูกแล้ว | เปิด (channel design) | จากคำบรรยายของกรณี 23 จาก 69 การปิดในรอบ 9 เป็นชนิดนี้ |
| L5 | การค้นหาตัวประกอบ | เปิด | การลองหารที่เท็จ 827 จุดไม่เปลี่ยนข้อสรุป ต้นทุนคือการค้นหา ไม่ใช่ความผิด จึงไม่ถอยบนจุดเหล่านี้ (D8) ตัวตามอัลกอริทึมสร้างแล้ว (`tools/igc/algorithm_track.py`: Euclid ลองหาร หารยาว เสนอ gcd หรือตัวประกอบเล็กสุดในรูปของ `factor_fact.py`) งานต่อ: fork test ที่จุดเริ่มลองหาร ให้ค่า gcd เทียบกับไม่ให้ `--loop-value` เคยถูกรับไปใช้ 0 จาก 2 แถวหาร ข้อนี้จึงเป็นสมมติฐาน |
| L6 | P13: loop 60-70k token ทั้งที่ค่าปิดถูก | บางส่วน | วัดแล้ว: 70 % ของ token อยู่หลังการเขียนบรรทัดครั้งที่สาม ยังไม่มีกฎ |
| L7 | ปิดเร็วเกิน ขั้นที่ยังไม่จบถูกใส่กล่อง (L7, P12) | เปิด | ยังไม่มีสัญญาณบอกว่าค่าในกล่องเป็นแค่ขั้นหนึ่ง |
| L8 | รันจริงของ cover cap และช่วง V7 ที่ยาวขึ้น | เปิด | มีแค่ replay |
| L9 | บรรทัด settle หรือ confirm | ยกเลิก | ข้อความหนึ่งบรรทัดคือ hint และใช้อย่างเดียวจบได้ 7 จาก 49 loop |
| L10 | รอ loop กลับมาก่อนปิด และ ThinkBrake | ยกเลิก | 16 จาก 49 และไม่ทำงานเลยใน 47 loop |
| L11 | ป้ายจุดเริ่มของ loop และ caught / should have caught ต่อชนิดพร้อมความล่าช้าเป็น token ในรายงานของทุกการรัน | บางส่วน: สร้างแล้ว ยังไม่ได้รัน census (2026-11-25) | จุดเริ่มนิยามจากโครงสร้าง (`tools/igc/loop_onset.py`): จุดเริ่มเชิงความสัมพันธ์ = บรรทัดแรกของช่วงที่ไม่เพิ่มตัวเลขหรือความสัมพันธ์ใหม่ จุดเริ่มเชิงผิว = การเขียนซ้ำครั้งแรกในช่วงนั้น loop คือ k >= 2, token run หรืออัลกอริทึมที่เลยจุดจบ `scripts/pc/loop_census.py` ติดป้ายทุกคำตอบ `scripts/pc/loop_study.py` ทำตาราง แบ่งครึ่งตามโจทย์ก่อนอ่าน census เต็ม (682 คำตอบ 6.3M token) ถูกหยุดสองครั้งเพราะหน่วยความจำของเครื่องนี้ที่ 40 คำตอบ ยังไม่มีตัวเลข ต่อไป: รันใหม่ (ทำต่อได้) แล้วเขียนเอกสาร study |
| L12 | ความน่าจะเป็นของ model ภายใน loop เป็นสัญญาณบันทึกอย่างเดียว (สมมติฐาน) | เปิด (2026-11-25) | ใน cycle token ถัดไปเกือบแน่นอนเป็นช่วงยาว บันทึกที่เก็บไว้ไม่มีความน่าจะเป็น (มีแค่ `dist` ที่ trigger) ต้องรันที่บันทึกความน่าจะเป็นของ token ที่เลือกทุก token แล้ววัดช่วง p > 0.9 เทียบจุดเริ่มใน census บันทึกอย่างเดียว |
| L13 | `no_new_fact` (L2 บน stream): unit ที่ถูกเขียนครั้งที่สามในช่วงที่ไม่เพิ่มข้อเท็จจริงใหม่ | บางส่วน: สร้างแล้ว นับอย่างเดียว test ผ่าน (2026-11-25) | `--loop-onset` (ต้องมี `--stream-detect` ปิดไว้ตามค่าเริ่มต้น) 0.006 ms ต่อ token ยังไม่ได้ replay บน census |
| L14 | `recheck_true`: ความสัมพันธ์ที่ software ประเมินว่าจริงถูกเขียนครั้งที่สามโดยไม่มีอะไรใหม่คั่น | บางส่วน: สร้างแล้ว นับอย่างเดียว test ผ่าน (2026-11-25) | flag เดียวกัน 0.021 ms ต่อ token |
| L15 | `algorithm_end`: หารยาวที่ตัวตั้งย่อยกลับมาหลังหมดหลักของตัวตั้ง (ครบคาบ) การลองหารที่เลยรากที่สอง | บางส่วน: สร้างแล้ว นับอย่างเดียว test ผ่าน (2026-11-25) | flag เดียวกัน 0.007 ms ต่อ token จากนิยามของอัลกอริทึมเอง |
| L16 | `token_run`: cycle ติดกันในบรรทัดเดียว (คาบ <= 32) ที่ 8 รอบและ 32 token | บางส่วน: สร้างแล้ว นับอย่างเดียว test ผ่าน (2026-11-25) | flag เดียวกัน 0.001 ms ต่อ token กรณีที่อ่านหนึ่งกรณี: `miss1/a dm_div_big-5070#1` เริ่มที่ token 13,661 `token_run` ทำงานที่ 13,690 การตรวจซ้ำที่ 15,041 ปิดจริงที่ 43,694 |

## M. ความครอบคลุมของคณิตศาสตร์

เป้าหมายของผู้พัฒนา (2026-11-25): ครอบคลุมคณิตศาสตร์ทุกรูปแบบ แผนย่อย: `2026-11-25-math-coverage-plan.md` (กำลังเขียน: อนุกรมวิธานจาก
คณิตศาสตร์ ตารางความครอบคลุม วัตถุ x การดำเนินการ x สัญกรณ์ การสำรวจบนข้อความจริง กลไกของแต่ละชั้นที่ยังไม่ครอบคลุม และลำดับงาน)

สภาพจริงวันนี้: MIP คำนวณเฉพาะเมื่อข้อความก่อน `=` เป็นนิพจน์ตัวเลขปิด ตัวแปรอิสระ คำ และฟังก์ชันที่ข้อความนิยามเองถูกปฏิเสธ pi นอกมุมและรากซ้อนที่ยุบได้อ่านได้ รากซ้อนที่ยุบไม่ได้ยังไม่อ่าน
จาก 387 operation ของ backend ข้อความของ model เอื้อมได้ 18 (ทฤษฎีจำนวนและการนับตามชื่อ กับ determinant หนึ่งตัว)

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| M1 | แผนความครอบคลุม: อนุกรมวิธาน ตาราง (ทุกช่อง "ครอบคลุม" ต้องรันจริง ไม่คัดลอก) การสำรวจ กลไก ลำดับ | เสร็จ (2026-11-25, `f474166`, `12a1eb7`) | [2026-11-25-math-coverage-plan.md](2026-11-25-math-coverage-plan.md); สร้าง W1 ตาราง/probe (`tools/igc/coverage_matrix.py`, `scripts/coverage_probe.py`), W2 ทศนิยมพิสูจน์ได้หลัง `\approx` (`6ab786d`), W3 ช่องว่างสัญกรณ์ + ปฏิเสธสัญกรณ์กำกวม (`\pi(x)`, `(\frac{a}{n})` เดี่ยวที่ `n >= 3` คี่), W4 ความสัมพันธ์ปิด (`tools/igc/closed_relation.py`, `d1b0f89`) ผล probe ล่าสุด (`results/coverage/2026-11-25-probe.md`, 8,860 กรณี, 158 ช่อง): **ครอบคลุม 41, คำนวณได้แต่เอื้อมไม่ถึง 89, ยังไม่คำนวณ 28, ค่าผิด 0** ต่อไป: W5+ |
| M2 | พีชคณิตที่มีตัวแปรอิสระ: ตรวจเอกลักษณ์ (จริง / เท็จ / ไม่รู้) ตารางค่าที่ model กำหนดเองใช้ตรวจเท่านั้น (D3) และคำตอบแน่นอนของสมการที่ model เขียน ไม่ใส่รูปสัญลักษณ์ | บางส่วน: สร้างตัวอ่านแล้ว (`4936843`) ยังไม่ได้ต่อ | `tools/igc/symbolic_check.py` + `symbolic_check_cases.py` (เอกลักษณ์ ตารางค่า คำตอบ ตัดสินอย่างเดียว) ต่อไป: ต่อและรันบน trace พีชคณิตจริง แล้ว D2 |
| M3 | ยังไม่ครอบคลุมเลย แต่ละข้อจะได้รายการจาก M1: ฟังก์ชันที่ข้อความนิยาม อสมการ ช่วง เซต ระบบสมการ เรขาคณิต (86 operation ที่ข้อความเอื้อมไม่ถึง) แคลคูลัส จำนวนเชิงซ้อน หน่วยและฐาน ตัวถูกดำเนินการที่เป็นคำ (D14) เมทริกซ์และเวกเตอร์ สถิติ | บางส่วน (2026-11-25) | W4 ความสัมพันธ์ปิดสร้างแล้ว (`d1b0f89`); pi นอกมุมและรากซ้อนที่ยุบได้อ่านได้แล้ววันนี้ (`docs/compute.md`); ที่เหลือเรียงลำดับไว้ใน [แผนความครอบคลุม](2026-11-25-math-coverage-plan.md) W5–W13 |
| M4 | ค่าที่รู้ล่วงหน้า: เมื่อโจทย์เป็นการคำนวณคงที่หนึ่งเดียว software คำนวณทุก node ของต้นไม้นิพจน์ได้ก่อนที่ model เขียน token แรก ค่าที่ model เขียนที่ไหนก็ได้ในช่วงคิด (ไม่ใช่แค่หลัง `=`) ซึ่งเป็นหนึ่งใน node เหล่านั้น steer หรือตรวจได้ที่หลักแรก อ่านก่อนว่า `ValueDag` และบรรทัดของโจทย์คงที่เก็บอะไรไว้แล้วและบันทึกที่นี่ สร้างเฉพาะที่ขาด | เปิด (2026-11-25, master agent พิจารณาแล้ว ยังไม่เริ่ม) | เกณฑ์: ค่าของ node ถูก steer เฉพาะเมื่อข้อความก่อนหน้าระบุนิพจน์ของ node นั้น (ไม่เดาว่า model หมายถึง node ไหน) |
| M5 | สำมะโนคณิตศาสตร์ที่ model เขียน และตัวเลขเดียวของความครอบคลุม ความครอบคลุมวัดบนข้อความของ model เอง ไม่ใช่แค่อนุกรมวิธาน: ทุกความสัมพันธ์ที่ model เขียนบน corpus กว้าง (MATH ทุกวิชา GSM8K โมดูล DeepMind คำตอบที่เก็บไว้) ถูกใส่ในช่องของมัน (วัตถุ x การดำเนินการ x สัญกรณ์) และความครอบคลุมคือสัดส่วนความสัมพันธ์ที่ software ตัดสินได้ (จริงหรือเท็จ ไม่ใช่ไม่รู้) รายงานต่อสาขา และถ่วงน้ำหนักสองทาง: ตามความถี่ที่ model เขียนช่องนั้น และตามความถี่ที่ช่องนั้นเป็นบรรทัดเท็จแรกของคำตอบที่ผิด (T13) ตัวเลขวันนี้บนแถวเลขคณิต: 16,311 จาก 42,867 บรรทัดที่มี `=` อ่านได้ | เปิด (2026-11-25, ตัวแทนหลักพิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: ต้องใช้ lexer ของ D12 สำหรับการนับ ช่องคือตารางของแผน coverage เกณฑ์: สำมะโนทำบนข้อความที่กฎของ MIP ไม่ได้เขียนจาก และมันเรียงลำดับงาน ไม่กำหนดเกณฑ์ |
| M6 | ความครอบคลุมสามระดับต่อช่อง สร้างตามลำดับนี้เพราะแต่ละระดับกว้างกว่าระดับถัดไป: (1) **ตรวจ** ความสัมพันธ์ที่ model เขียน (2) **เติม** ตัวเลขหนึ่งตัวที่ส่วนที่เหลือของบรรทัดกำหนด (แนวคิดของ D8 สำหรับทุกรูปที่ใช้ได้) (3) **คำนวณล่วงหน้า** และ steer การตรวจกว้างกว่าการคำนวณ: รากตรวจด้วยการแทนกลับ เซตคำตอบด้วยการแทนค่า เอกลักษณ์ของพหุนามด้วยรูปแบบมาตรฐาน และ **เท็จพิสูจน์ได้ในที่ที่จริงพิสูจน์ไม่ได้**: คำนวณสองฝั่งด้วยเลขคณิตช่วงปัดออกด้านนอกภายใต้ค่าที่กำหนดแล้ว ช่วงที่ไม่ซ้อนกันพิสูจน์ว่าบรรทัดเท็จ รวมถึงราก ลอการิทึม และฟังก์ชันตรีโกณมิติ ช่วงที่ซ้อนกันให้ไม่รู้ ไม่เคยให้จริง ดังนั้นคำตัดสิน "เท็จ" เอื้อมถึงเกือบทุกความสัมพันธ์ปิด ส่วนคำตัดสิน "จริง" ต้องใช้วิธีแน่นอน | เปิด (2026-11-25, ตัวแทนหลักพิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: การหักล้างด้วยช่วงเป็น reader เหนือ store ของ D13 เกณฑ์: เท็จ 0 บนเฉลยมนุษย์ กรณีเกือบถูกที่สร้างขึ้นยังเป็นไม่รู้ (T8) |
| M7 | รูปแบบมีชนิดหนึ่งเดียวระหว่าง reader กับ backend backend มี 387 operation และข้อความเอื้อมถึงน้อยตัว เพราะ reader แต่ละตัวไปจากสัญกรณ์ตรงไปยัง evaluator หนึ่งตัว นิพจน์มีชนิด (ตัวเลข พหุนาม ฟังก์ชันตรรกยะ ช่วงหรือเซต เวกเตอร์และเมทริกซ์ จำนวนเชิงซ้อน ชั้นเศษเหลือ จุดและรูป ปริมาณพร้อมหน่วย) ที่ไวยากรณ์สัญกรณ์ (C8) สร้างและ backend คำนวณ ทำให้ operation เอื้อมถึงได้ด้วยการเพิ่ม node และสัญกรณ์ของมัน และให้ 89 ช่อง "คำนวณได้แต่เอื้อมไม่ถึง" มีเส้นทางเดียวแทน reader 89 ตัว คำที่ระบุ operation (`the gcd of 12 and 18 is`) เป็นสัญกรณ์ของ node เดียวกัน (รายการเดิม D14 ใน S7) | เปิด (2026-11-25, ตัวแทนหลักพิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: หน้าออกแบบ โดยสามชนิดแรกมาจากสำมะโนของ M5 ไม่ใช่จากชุดใดชุดหนึ่ง backend Python ก่อน CUDA ให้ตรงกัน |
| M8 | ขีดจำกัด ระบุไว้ชัด: MIP ครอบคลุมการคำนวณ ไม่ใช่การให้เหตุผลของ model การแปลงโจทย์เป็นคณิตศาสตร์ การเลือกวิธี และการพิสูจน์เป็นของ model (`AGENTS.md`: software computes, the model reasons) คลาส "ไม่พบบรรทัดเท็จ" ของ T13 วัดขีดจำกัดนี้ต่อชุด และรายงานเป็นเพดานของสิ่งที่ software เพิ่มได้ตรงนั้น ไม่ใช่ช่องว่างที่ต้องปิด | เปิด (2026-11-25, ตัวแทนหลักพิจารณาแล้ว ยังไม่เริ่ม) | ไม่ต้องสร้าง; หนึ่งบรรทัดในทุกรายงานที่มี T13 |

## C. MathBackend

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| C1 | การเอื้อม: 387 operation เอื้อมจากข้อความได้ 18 วัดก่อนว่าอีก 369 ตัวคำนวณอะไรได้บ้างในคำตอบที่ผิดของ MATH-500 | เปิด (2026-11-25) | บน MATH ฝั่งซ้ายของ `=` เป็นสัญลักษณ์หรือข้อความ 69.7 % เลขล้วน 10.0 % |
| C2 | งบการทำงานของ `canon`, `count_real_roots`, `sturm_sequence`, `poly_gcd` | เสร็จ (2026-11-25, `4123c65`, mip-research#17) | หนึ่ง operation สร้างผลคูณ monomial ได้รวม 400,000 ครั้ง `canon('(x+y+z+w)^200')` ถูกปฏิเสธใน 0.2 วินาที (ก่อนหน้านี้สร้าง 967,527 ผลคูณใน 9-20 วินาที) ลำดับเศษของ operation พีชคณิตสามตัวคิดเข้างบที่ `isolate_real_roots` มีอยู่แล้ว กรณี 31,064 กรณีของ backend (`python -m tools.igc.mathbackend.sim`, seed 1, n 60) ไม่เปลี่ยน: ไม่ตรงกัน 0 |
| C3 | ตัวอ่านข้อความบน device ก่อนเพิ่ม operation | พักไว้ | `run()` ถูกเรียกครั้งเดียวใน 32 คำตอบ เทียบ `mathexpr.evaluate` 32,335 ครั้ง |
| C4 | CUDA อีก 383 operation | พักไว้ | เพิ่ม 0.3-0.5 ms ต่อ put และไม่ทำให้อะไรสั้นลง |
| C5 | คำถามถึงผู้พัฒนาข้อ 1-3 ของ CUDA design และการตรวจบน RTX 4070 SUPER | รอตัดสิน | |
| C6 | **bug:** `mathexpr` เคยอ่านตัวเลขใดก็ตามที่ตามด้วย `x 10^k` เป็นเลขวิทยาศาสตร์หนึ่งตัว รวมถึงจำนวนเต็มหลังเครื่องหมายหาร: `8/4 * 10^2` ได้ 1/50 (ซ้ายไปขวาได้ 200), `100000/12989 * 10^-5` ได้ 10000000000/12989; `exactexpr` ผิดในทางตรงข้าม อีกสามกรณีแบบเดียวกัน: ผลคูณที่ไม่มีเครื่องหมายหลังตัวหาร (`6/2(1+2)`), แฟกทอเรียลหลังเลขชี้กำลัง (`2^2!`), เครื่องหมายองศาที่กินช่องว่างถัดไป | แก้แล้ว (2026-11-25, `6e78117`) issue ยังเป็นร่าง ยังไม่โพสต์ | เมื่อ `a x 10^k` อยู่ด้านขวาของ `/` หรือ `mod` ตัวอ่านทั้งสองอ่านทั้งสองแบบและเก็บค่าเฉพาะเมื่อตรงกัน อีกสามกรณีปฏิเสธหรือแก้แบบเดียวกัน (`docs/compute.md` "Two readings, one value or none") replay ทุกค่าที่เคยบันทึก (25,749 เหตุการณ์ใน `records.json` 8 ไฟล์ กับอีก 264 ใน `round10/replay_gate.txt`): เปลี่ยน 10 ทั้งหมดเป็นปฏิเสธ ไม่มีค่าที่เปลี่ยนเป็นค่าอื่น ตามข้อความรอบข้าง 6 ค่าคือการอ่านที่ model ตั้งใจ อีก 4 เป็นแบบอื่น (C7) ที่เหลือให้ผู้พัฒนาตัดสิน: การอ่านที่เถียงได้ในหมายเหตุของ `docs/compute.md` (เปอร์เซ็นต์หลังตัวหาร ลำดับของ `mod` `2e-3` เครื่องหมายจุลภาคระหว่างกลุ่มตัวเลข) |

| C7 | การตรวจค่าที่ใส่ ใช้ตัวคำนวณตัวเดียวกับที่สร้างค่า ความผิดของตัวอ่านจึงผ่านไปได้: ค่าที่ steer ผิด 4 ค่า (`171 / 2221234 \times 10^6` ถูก steer เป็น 171/2221234000000 สองครั้ง; `171 / 2221234 * 10^5` เป็น 171/222123400000; `171/2.221234 * 10^-6` เป็น 85500000000000/1110617) ทั้งหมดอยู่ในคำตอบที่จบถูก (`dm_div_big-2783`; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, `dev1` arm B 2 ค่า, `miss1` arm B 2 ค่า; อ่าน 2026-11-25) | เสร็จ (2026-11-25, `5788c13`) | แก้ข้ออ้างแล้ว (ERRATA MR-39, MR-40); ตัวคำนวณตัวที่สองที่เขียนแยก (`scripts/pc/value_audit2.py` ซ้ายไปขวาแบบเข้ม): ตรวจ 25,749 เหตุการณ์ใน `results/**/records.json` ตรวจได้ 25,533 ตรงกัน 25,519 ต่าง 14 (10 เป็น C6 เลขวิทยาศาสตร์ซึ่งตอนนี้ `mathexpr`/`exactexpr` ปฏิเสธแล้ว, 4 เป็น `--question-value` ใน `pc9-handoff`) ไม่ได้ตรวจ 216 |
| C8 | ไวยากรณ์ความกำกวม: ไวยากรณ์ของสัญกรณ์แบบกว้างที่คืนทุกการ parse ของนิพจน์ (ผลคูณโดยปริยาย, `/` ตามด้วยผลคูณ, ชื่อฟังก์ชันเทียบกับผลคูณของตัวอักษรเช่น `\pi(20)`, เศษส่วนในวงเล็บที่เป็นสัญลักษณ์, `%`, `mod` กับผลคูณ, เลขยกกำลังกับแฟกทอเรียล, สัญกรณ์ `e`); นิพจน์ที่การ parse ให้ค่ามากกว่าหนึ่งค่าจะถูกปฏิเสธ สัญกรณ์กำกวมจึงถูกพบด้วยการไล่ทุกรูปแบบ ไม่ใช่ทีละกรณีจาก probe | เปิด (2026-11-25, master agent พิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: สร้างจากไวยากรณ์ เทียบกับ `mathexpr`, `exactexpr` และตัวประเมินที่สองของ I9; ทุกนิพจน์ที่ตัวอ่านคำนวณได้ขณะที่ไวยากรณ์ให้สองค่าคือข้อผิดพลาดที่ต้องอ่าน การอ่านที่ถกเถียงได้ซึ่งรอผู้พัฒนากลายเป็นแถวในตารางของมัน |

## G. Sandbox

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| G1 | ตัวตรวจที่ MIP เขียนเอง: แทนรากกลับ ทดสอบเอกลักษณ์ด้วยค่าสุ่ม ไล่กรณีเล็ก ไม่มี code ของ model รัน | เปิด (2026-11-25) | ตอบ P8 (รากเกิน) และ P9 (เดาค่าสูงสุด) จากคณิตศาสตร์ |
| G2 | code ที่ model เขียน: `--loop-block`, `--verify-gate`, `--loop-hint` | รอตัดสิน | ทดสอบเท่านั้น arm C มีแค่ smoke run |
| G3 | ส่วนอื่นของ Sandbox (merge, Adapter, workspace) | พักไว้ | ไม่ใช่คณิตศาสตร์ อยู่ใน catalog |

## T. การทดสอบและการวัด

ลำดับของการทดสอบ: simulation, fork test ที่จุดแทรก, แล้วชุด frozen และรายงาน 9 ข้อก่อนทุก live run

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| T1 | frozen10 กับ `--verified-close` แบบ fork (48 แถวที่โจทย์เป็นการคำนวณตายตัว 2 seed) | เสร็จ (2026-11-25; เฉพาะ rule score) | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 (8.64 CU): A 90, B 93 จาก 96; B ถูกฝ่ายเดียว 3, A ถูกฝ่ายเดียว 0, one-sided sign test p = 0.125; ถูกเป็นผิด 0; บังคับตอบ 5 (ทั้งหมด `div_big`) ใส่ค่าถูกทั้ง 5; 3 ข้อที่พลิกเป็นชั้น "software เขียน" ค้าง: อ่านข้อความของ 5 จุดที่แทรกและ 6 คำตอบที่ A ผิด; ขออนุญาตผู้พัฒนาก่อนโพสต์คอมเมนต์สองภาษาบน issue #25; การนำไปใช้ผู้พัฒนาตัดสิน |
| T2 | frozen10 กลายเป็นแถวพัฒนาเมื่ออ่าน T1 แล้ว | เสร็จ (2026-11-25) | อ่านผล frozen10 แล้วและกลายเป็นแถวพัฒนาแล้ว บันทึกใน `docs/INDEX.md` |
| T3 | ชุด frozen ชุดถัดไป (seed ใหม่ ตัด id ที่เคยเห็นออก MATH-500 ระดับ 5 เหลือ 49 ข้อ) | เปิด | จับเมื่อมีกลไกผ่าน fork test แล้วเท่านั้น |
| T4 | rule กับ API reader ต้องตรงกันเรื่องทศนิยมยาวที่ถูกตัด และ API reader ของทุกการทดสอบ | ติด | key ของ reader (บน PC นี้เท่านั้น) |
| T5 | รอบ 10 เต็ม (73 แถว x 2 seed x 3 arm, 11-13 ชั่วโมง) | รอตัดสิน | ยังไม่มีผล |
| T6 | best config เทียบ plain บน bf16 (120 แถวใหม่) | ติด | compute unit ผลนี้บอกว่าได้มากกว่าการช่วย model 4-bit หรือไม่ |
| T7 | `-cram 0 --prio 2` แบบ ABBA | เปิด | การนำไปใช้ผู้พัฒนาตัดสิน |
| T8 | ตัวสร้างกรณีตาม วัตถุ x การดำเนินการ x สัญกรณ์ มีเลขคณิตแน่นอนเป็นตัวให้ค่าที่ถูก | บางส่วน (2026-11-25, `07bd1f9`) | `tools/igc/reader_cases.py`: กรณีพร้อมกรณีเกือบถูกที่ต้องยังเป็น "ไม่รู้" ตัวอ่านของ D8 ตัวตามอัลกอริทึม และทศนิยมซ้ำ ผ่านในการทดสอบของตัวเอง (3 seed x 1,000 รอบ: ผิด 0) ตัวอ่านต่อไปต้องผ่านก่อนใช้กับชุดใด |
| T9 | Colab: session ถูกปิดราวหนึ่งชั่วโมงหลังคำสั่งสุดท้าย แม้งานยังรัน | เสร็จ | keep-alive นอก Agent และดึงผลบางส่วนทุก 30 นาที |
| T10 | preflight บน PC: คำสั่งเดียวที่ต้องผ่านบน PC ก่อนเปิด VM ทุกครั้ง: patch ใช้กับ llama.cpp commit ที่ปักไว้ได้ (ตรวจ LF) ชุดทดสอบ shim ผ่าน และ `tir4b` รันตั้งแต่ต้นจนจบกับ server ปลอมด้วยทุก flag ของ arm ที่จะรันจริง ไปจนถึงคำตอบแรกที่จบ การให้คะแนน `answer_class` `records.json` และ `report.json` | เปิด (2026-11-25, master agent พิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: ทำการรันกับ server ปลอมที่กำลังเขียนเพื่อหาสาเหตุ exit 1 ของ smoke ให้เป็น script ที่เก็บไว้และเป็นการทดสอบ; เกณฑ์: launcher จริงปฏิเสธการเริ่มถ้าไม่มี preflight ที่ผ่านบน commit เดียวกัน |
| T11 | fork bank: สำหรับแต่ละกลไกที่ลงมือ ณ จุดเดียว (I6 ตอนปิด loop, D2 ที่บรรทัดเท็จ, L5 ตอนเริ่มช่วงลองหาร, I2 ที่ผลหารซ้ำ, L4 ที่ข้อสงสัย) เก็บ prefix จนถึงจุดลงมือ; รันต่อจากแต่ละ prefix N ครั้งแบบลงมือและ N ครั้งแบบไม่ลงมือ ด้วย seed เดียวกัน ค่าใช้จ่ายคือ token หลังจุดลงมือ ไม่ใช่ทั้งคำตอบ และหลายกลไกใช้ session เดียวกันได้ | เปิด (2026-11-25, master agent พิจารณาแล้ว ยังไม่เริ่ม) | ต่อไป: สร้าง bank จากแถวพัฒนา (`results/token-channel`, frozen10) ใช้ launcher เดียวกับทุกกลไก; เกณฑ์: ค่าของทุกการลงมือถูกตรวจซ้ำอย่างอิสระก่อนรัน; รายงานผลแยกตามชั้นของคำตอบ |
| T12 | กำลังของการทดสอบก่อนวัด และระดับ noise: control ของ frozen10 ถูก 90 จาก 96 ดังนั้นการพลิก 3 คู่จึงไม่มีทางถึง p < 0.05 (ต้องพลิก 5 คู่โดยไม่มีคู่ที่กลับข้าง) ก่อนสุ่มชุด frozen ให้ประมาณจำนวนคู่ที่ผลต่างกันจากการทดสอบแบบ fork แล้วเลือกแถวที่ control พลาดและกลไกเอื้อมถึง (กฎการรันที่เล็กที่สุด); การรัน A/A (arm เดียวกันสองครั้ง คนละ seed) บน engine และเครื่องของการวัดให้ระดับ noise ซึ่งยังไม่มีในชั้นไหนเลย | เปิด (2026-11-25, master agent พิจารณาแล้ว ยังไม่เริ่ม) | เกณฑ์: ไม่ใช้ชุด frozen กับการรันที่จำนวนคู่ที่ผลต่างกันซึ่งคาดไว้ไม่มีทางถึงเกณฑ์ |
| T13 | บรรทัดเท็จบรรทัดแรกของทุกคำตอบที่ผิด ในรายงานของทุกการรัน: ตัวตรวจของ D1 ให้บรรทัดแรกที่ software พิสูจน์ได้ว่าเท็จ แล้วแต่ละคำตอบที่ผิดจัดเป็นอย่างใดอย่างหนึ่ง: พลาดที่จุดที่ MIP เอื้อมถึง (ค่าผิด: หยุด), พลาดที่จุดที่ MIP อ่านแต่ไม่ได้ลงมือ, พลาดที่จุดที่ไม่มีอะไรอ่าน (ตามช่อง coverage), ไม่พบบรรทัดเท็จ (วิธีคิดหรือการอ่านโจทย์), คำตอบต่างจากค่าในช่วงคิด หลังปิด loop | เปิด (2026-11-25, master agent พิจารณาแล้ว ยังไม่เริ่ม) | ให้ caught / should have caught พร้อม denominator แยกตามสาเหตุ และเรียงงาน coverage ตามสิ่งที่คำตอบผิดมี ไม่ใช่ตามตระกูลของชุดทดสอบ ต่อไป: script บน `records.json`; รันกับคำตอบที่เก็บไว้ 144 ข้อและ frozen10 |

## เอกสารที่ล้าสมัย

`README.md` (สถานะ 2026-11-09 ไม่มี token channel); `docs/INDEX.md` (control ถูกฝ่ายเดียวเป็น 7 ที่หนึ่งและ 5 อีกที่หนึ่ง แถว Compute
ภาษาไทย); `docs/ERRATA.md` (แถว X276-19, -21, -22, -24 และ MS-38 ขาดกลางแถว); S11 และ I5 ข้างบน (`docs/failures.md` กับ `docs/inject.md` เลิกเขียนว่า `--exact-answer` รอคิวแล้ว 2026-11-25); `scripts/a100/README.md` อธิบายแค่รอบ 9

## ยังไม่ทำตอนนี้ พร้อมเหตุผล

- latent path: ผู้พัฒนาพักไว้ gate ฝั่ง input ไม่เคยผ่าน
- model อื่นและ fine-tune: หลัง 4B นิ่ง
- protocol spec และการจัด module ใหม่: หลังวิธีการหยุดเปลี่ยน

## รอผู้พัฒนา

`--verified-close` (หลัง T1); code ที่ model เขียนใน Sandbox (G2); key ของ API reader (T4); รอบ 10 เต็ม (T5); คำถามของ CUDA (C5);
`-cram 0 --prio 2` (T7) ที่ที่บรรทัดถูกพิสูจน์ว่าเท็จและ software ไม่มีรูปที่ถูกแน่นอนให้ steer (การกระจายที่ผิด การหักล้างด้วยช่วงของ M6): MIP ถอยแล้วแค่ห้ามทางต่อที่ผิดได้หรือไม่ โดยไม่ steer อะไร นี่คือการตรวจ ไม่ใช่ค่า `sympy` และ `mpmath` (BSD) อยู่บนเครื่องนี้: ใช้เป็น oracle ของตัวสร้างและ audit ได้หรือไม่ (ไม่เป็น reader ไม่ใช้ตอนรัน) เกินกว่าการทดสอบวันนี้
