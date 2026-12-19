# Problems met, and how not to meet them again

One entry per problem, across all modules and the harness. Each gives: **the case**, stated without a set's wording or a row id (as
[failures.md](../failures.md#how-a-pattern-is-fixed-the-situation-not-the-test-set) asks); **evidence**, with distinct questions and the
build label; **cause**; **fix or status**; and **how not to repeat it**. The rows of [failures.md](../failures.md) (ids P, L, D, I, C, S,
T, M) and [ERRATA](../ERRATA.md) (ids MR, MS, XS) hold the detail; these entries cite them. PB-01 is the lesson that made this folder.

[ภาษาไทย](#ภาษาไทย)

### PB-01 A value steered after the model's own wrong chain is written is reverted (the lead lesson)
- **Case:** the model works a computation out step by step on its own and reaches a wrong value; software then puts or steers the right
  value at the end (the output line, a close, the reply), or names the old value false. The wrong chain stays in the context above the
  act, and the model goes back to the value the chain leads to.
- **Evidence (the Python mini-sandbox, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer):** PY4 (a) live, 23 of 29 step backs (20 q) ended
  wrong with the box value steered; PY4 (b) fork, 31 of 42 act answers not right (18 q) restated the old value, **against 32 of 46 (18 q)
  with no act**; PY4b V1, the reply wrote the pre-steer value in 26 of 26 closed answers (13 q) while the thinking's last line held the
  box value; PY4d, after a return then the box value steered, the same false value 34 of 39, **against 25 of 32 with no act**; PY4 (b)
  live on the 20 P1 questions, 0 of 9 touched answers right after up to 14 step backs (a PRE-S21/S22 tree, descriptive only).
  Records: [interventions](interventions.md) IV-P2 to IV-P5.
- **Evidence (MIP-Math, the same shape weeks earlier):** `--check-hand`, a correction after the line: the model redid the work after each
  of 22 corrections, 116 against base 121 (failures I11, "4B · L4" as the source gives it); `--loop-value`, the exact value before a
  close: right 12 of 20 times, adopted on 0 of 2 division rows, the model restarted its long division (**4B bf16 · vLLM · A100**, P14);
  a settle line `Checked exactly: ... holds.` followed by `Let me re-check ...` (I15); a printed value re-checked for 12,000 tokens (S12).
- **What Math kept, by contrast:** the value at its slot, steered as the model writes each `=`, before a wrong value exists
  (IV-M1, IV-M2). What its records show is narrower than "the put is believed": on fresh traces (an offline replay) software's value
  is right (0 false of 41,176) and agrees with what those models wrote next (31,621 of 32,812), which shows the value right, not taken
  (PB-11); live, the General Style with the closers won (215 vs 161 of 240, **4B NVFP4 W4A8 · llama.cpp · PC layer**) and alone it lost
  (197 vs 209, **4B bf16 · vLLM · A100**, I10), so the put at the slot has no live measurement of its own as a fix. A close right after a
  steered value already failed in Math too: `--question-close`, 3 right -> wrong of 20 pairs, the work moved into the reply (IV-M15). On the stored
  round 9 traces the right value's first token was already the model's first choice at 92.3 % of 300 puts (a rank probe; AGENTS.md
  reads the same number as low reach for widening the readers: both readings stand). In Search the passing act has the same shape:
  the step back comes before the guessed name is written (IV-S1; a reading).
- **The stack study (2026-12-06; CPU, descriptive, not an ablation):** on bed 4 (586 pairs, 293 q, rule score; **4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**) `stack` was right where control was not on 80 answers: 79 (65 q) where control ended stuck, 1 (1 q) of
  the 8 (5 q) where control finished wrong; `stack` never ended stuck, and turned 3 right answers (3 q) into finished-wrong ones. The
  events of those 80 do not separate the parts: a closer or step back in 40 (34 q; in 200 of all 586 `stack` answers), a needed steer
  (its first token not the model's top-1) in 64 (56 q; in 490 of 586), neither in 7 (6 q). So the gain on record is on answers control left stuck; that the closers made it is the
  reading the ablations support (the puts alone lost, I10, another build), not something this cross-tab shows; whether the value at its
  slot fixes a finished-wrong answer has no evidence either way (8 answers, 5 q). PY4e already runs the closers (stuck 0 of 408, `py4e-final-fp.json`), so
  its room is finished-wrong answers only (73 answers, 50 q). The General Style `=` puts ported to PY4's program text as they are fail
  the simulation gate: the first act lands at a value the model did not write on 34 right answers (29 q) and 21 wrong (19 q); the
  study subagent reports, under the program trace oracle, at least 11 misread answers (11 q), `^` read as power in 1 q (17 puts), and
  reach at or before the first false trace line of 3 answers (3 q). Not built. PY5, the sandbox's form of the value at its slot,
  fails gate 1 as its reader reads today (PB-36). Records: [`stack-study-bed4-crosstab.json`](../../results/modules-1205/stack-study-bed4-crosstab.json),
  [`stack-study-py4-replay-backtick.json`](../../results/modules-1205/stack-study-py4-replay-backtick.json) (modules plan PY4s).
- **The stack's own wrong answers (2026-12-06; a CPU re-read of the stored texts, descriptive):** of the 18 `stack` answers the rule scores wrong in bed 4's cross-tab (12 q; **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**), 8 (4 q) are scorer errors; in 5 of the other 10 (4 q) a right value of software's was in the context and was not kept: the model recopied the question's string over MIP's right letter count (2 answers, 1 q), or closed after software's question line and lost the value in its own reply (3 answers, 3 q). The order is the reverse of the case above (the right value came first); it is noted here as a right value in the context not kept, 5 answers, no general claim. Record: [`stack-q10-wrong-classes.json`](../../results/modules-1205/stack-q10-wrong-classes.json) (paper 1, Q10).
- **Cause (as far as measured):** the reverts are measured; the contrast is measured in both modules. That steering at the first wrong
  value fixes it **in the sandbox** is not measured yet: PY4b V2 (a raise at the output slot) never got to test it because of an engine
  limit (PB-05), and PY5 (a trace line checked where it is written, IV-P7) is not built; its reader fires on 85 of 178 right answers, and read by hand on 2026-12-06 it fails gate 1: 0 real false claims in 51 fires (PB-36).
- **Status:** PY4 (c) (software answers) is confirmed; (a) and (b) not passed; PY4d failed; PY4e stopped on the final half; PY4f (`py4fal`) measured live on fresh-1211 and passed on both halves, no stop (arm half 2026-12-16, final half 2026-12-18, **4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut)**; plan row PY4f-1211, [`py4f-fresh1211-final-read.json`](../../results/modules-1205/py4f-fresh1211-final-read.json)); the fresh set `fresh-1217` (A11) is not yet run (modules plan).
- **How not to repeat it:** reuse first (CM-00): Math's answer to this problem was on record before PY4 was designed. Before designing
  an act, ask where the model's first wrong value is written, and act there, before the model builds on it (CM-01). An act after the chain is finished (a correction, a value before a close, a false-side line, a return) is
  measured against the same act's reference with no act, not against nothing: on record it reverts about as often as no act at all.
- **Literature:** 2305.13534, 2604.08281, 2505.13143, 2608.14588, 2511.09980 (counter-position: 2508.05282); Answer Engineering
  (2606.21121), independent and outside mathematics: "the model repeatedly returns to premature SSNHL commitment despite successive
  rewrites". Adopted or reverted is split: tampered result tokens given in the prompt are adopted (2503.19326), inserted arithmetic
  errors are overridden at the answer (2603.16331, 2506.15894); none inserts a correct value ([references](references.md), R20).

### PB-02 Text in software's voice draws the check it was meant to prevent
- **Case:** a note on a value, a sentence that a value is exact, a system line that guides, a block forced open with a sentence.
- **Evidence:** ` (exact)`: re-check words 41 -> 65 % and 35 -> 57 % (**4B bf16 · HF transformers · A100**, I1); a fixed sentence +27-35 points; a
  system hint copied into new loops (290 -> 333 re-check sentences, Gyro-M, I6); a line hint lost 5 rows on MMLU-Pro (S11).
- **Cause:** the model reads an outside claim as something to verify.
- **Fix:** the plain value (`--inline-plain`); the rule of voice and "no hints at all" (rules 3b, 3c, developer 2026-11-26).
- **How not to repeat it:** every fixed string a mechanism can put is listed with a test against the rule of voice; first person or plain
  mathematics only (CM-04).
- **Literature:** partial support, each with a caveat ([references](references.md), "PB-02" and R20): 2611.08811 (text in the
  target's own reasoning style succeeds where user voice never does; input-side injection, compliance rather than re-checks, effects
  specific to the model), 2606.12747 (a style mismatch drives flagging inserted text as foreign; assistant turns, frontier models),
  2510.27484 (off-policy edits have small, unstable effects), 2603.04582 (one's own framing judged more leniently; monitoring). Against
  or beside it: 2602.07470 (doubt triggered by an intervention aids recovery there; in MIP the inserted value is correct, so doubt is a
  cost), 2606.22085 (models rarely detect edits to their chain of thought, so a voice effect cannot act through detection). No paper
  found compares the two voices on the same correct content inside the thinking.

### PB-03 Wording does not end a doubt loop
- **Case:** the model re-checks a value it has already found; a line saying the value holds is put.
- **Evidence:** settle line alone 7 of 49, settle then close 32, close alone 31 (**4B NVFP4 W4A8 · llama.cpp · PC layer**, settle probe);
  first sample 6 vs 26 of 38; the nudge `Wait, let me rethink...` acted on 18 right answers and was dropped; ThinkBrake never fired (I16).
- **Fix:** the line goes with the close, never in its place (math plan L9, L10 cancelled).
- **How not to repeat it:** end a loop with an act (a close, a cut, a ban), not with words.

### PB-04 One closer for every loop, and the close that comes too early
- **Case:** loops differ by what the model repeats (a true equation, the question's reading, a form choice, a factor search, a token
  run, a contradiction); one closer applied to all closes some too early and boxes an unfinished step.
- **Evidence:** round 9's 69 closes by kind (LA-LF, failures); the close too early (L7): 25 answers, 3 hurt; P12, a cross-product
  component boxed. A tool livelock crosses turns, so the thinking close does not end it (IV-A7).
- **Fix:** each kind its own handling (developer, 2026-11-10); the answer rewind for a loop in the answer; the livelock read for calls.
- **How not to repeat it:** a new loop rule names the kind it handles and is measured per kind.

### PB-05 A raise can move only a token the sampler already keeps
- **Case:** a raise plan keeps the model's candidates that spell the value (top_k then top_p); where the value's token is outside them,
  the plan is declined and the model is left alone.
- **Evidence:** Math arm CS (2026-11-15): the box's raise taken 16 of 135, `</think>` raised at 4 of 7,841 offers; PY4b V2 (2026-12-03):
  1 of 359 raise plans finished, 152 declined at the first step, every one of the 67 rank 2-8 declines outside top_p 0.95
  (both **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; [`py4b-variants-fork.json`](../../results/modules-1201/py4b-variants-fork.json)).
- **Cause:** the shim's raise acts inside the sampler's cut (`mip-channel.patch`); an engine limit, not a model property. The request's
  `logit_bias` is applied before top_k / top_p in llama.cpp, so a ban (or bias) there has no such limit (PY4e).
- **How not to repeat it:** the same miss happened twice, 18 days apart (2026-11-15 and 2026-12-03), in two modules (CM-05). Before a raise is the arm, read its
  rank and top_p mass at the slot from `tokprob`, or use force or a logit bias.

### PB-06 A ban's (or a reader's) membership narrower than the scorer's reading
- **Case:** the act enumerates the spellings of a value; the scorer reads equal values from more forms than the act knows.
- **Evidence:** PY4e's final fork stage: 2 answers (2 q) closed on a value proved false written as a tuple without parentheses inside
  `\boxed{}`, which the scorer reads by `ast.literal_eval`; the ban's list lacked it; a stop condition (**4B NVFP4 W4A8 · llama.cpp+MIP ·
  PC layer**, [`py4e-final-fork.json`](../../results/modules-1205/py4e-final-fork.json)). Earlier, the box side's exemption had failed 65
  equal spellings made outside `code_check` before any run (an outside review, fixed).
- **Fix / status:** PY4f, built 2026-12-06, measured live on fresh-1211 (`--code-ban-read`, IV-P10, modules plan row PY4f-1211; **4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut)**): `py4fal` against `py4fal-ref` on the room bank, rule with a `length` answer wrong 26 vs 1 on the arm half (138 pairs, 49 q; 16 q vs 1 q) and 31 vs 4 on the final half (204 pairs, 64 q; 16 q vs 0), the reader 22 vs 1 and 27 vs 4, the pass rule held on both, no stop fired on either bank (on the final half 0 bans of a value not proved false and 0 banned tokens taken; [`py4f-fresh1211-final-read.json`](../../results/modules-1205/py4f-fresh1211-final-read.json)); the fresh set `fresh-1217` (A11) is not yet run. The ban's membership is the
  scorer's own reading (`code_check.reach` walks `ast.literal_eval`'s grammar, the set's `==`), not a list of spellings. Replay on PY4e's
  stored fork replies: both stop answers banned at the first token of the final slot, 0 box-value bans in 18 folders, 'unknown' on the
  false side 118 steps in 8 answers (6 q) with 0 misses and 0 escapes, 0 of 69 stored answer closes ending on a value proved false it
  would not ban ([`py4f-unknown-and-cost.json`](../../results/modules-1205/py4f-unknown-and-cost.json), [`py4f-exposure.json`](../../results/modules-1205/py4f-exposure.json); records
  **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, CPU replay). The declared bound, the price of exactness: a value proved false that can
  still be read on the box value's way (a base prefix, an exponent, a rounding tail) is not banned, and once written whole its end is
  kept (1 q in the stored banks, py2gen-341, no answer close). A known gap, recorded and not patched: inside brackets a closed string
  piece followed by a comment is read 'off', though `ast.literal_eval` can carry the string across the comment and a new line; no stored
  reply used it; the fresh-set read rules ([`py4f-fresh-read-rules.json`](../../results/modules-1205/py4f-fresh-read-rules.json)) count such replies apart.
- **How not to repeat it:** generate the act's membership from the same reader the scorer uses, and test both sides against spellings
  made outside the code under test (CM-08); name the bound the exact reading leaves, and any known gap, in the read rules before the run.

### PB-07 A record keyed by question where it should be keyed by fork
- **Case:** a question with more than one fork (or seed) read with the last fork's data.
- **Evidence:** `read_ban` keyed the bank by question, so the 46 forks of the 23 questions with more than one fork were read with the last
  fork's step backs; the ban's counts and stop list were the same under either keying (`py4e-final-fork.json`
  `read_ban_keying_defect`). Fixed in `13b1fd2` with the test first.
- **How not to repeat it:** key every record by its own unit (id, sample, fork); a lookup that can find two rows for one key raises.

### PB-08 Shared harness state, last writer wins
- **Case:** one state per connection or per reader that every answer in flight sets in full; a request's base read when the reader got
  it, not when the driver posted it.
- **Evidence:** S18: the shim kept one watch list per connection; under `--tool-open bias` the last answer opened replaced the others,
  so the bias offered 0 (gate `tool-open-bias`, #31); S19: a late `open` counted a request twice (26 != 13 under load).
- **Fix:** the union of every answer's ids (`6e212fe`); the base taken at `register` on the driver's thread.
- **How not to repeat it:** the integration gate runs two rows at once with different watched ids; a test holds the lock until the
  driver took the reply.

### PB-09 Rules fitted on rows many agents replay
- **Case:** several pieces of work each fixed until they pass on the same stored answers; the answers have been fitted.
- **Evidence:** pc9 156/160 with rules set while reading the same rows, base 114-121 (M18); arithmetic mode's 156 is a development
  result (ERRATA MR-42); PY4's reader `stated` was fitted on PY3 and one refusal written from one answer (S20).
- **Fix:** the hash split fixed before reading (arm half, final half), a fresh set nobody has read, held-out wordings; a rule written from
  rows is measured on rows it was not built from.
- **How not to repeat it:** say which rows are development rows in every report; a lead on the arm half is a candidate until the final
  half and a fresh set confirm it (bed 4: `--closing-line` + `--relation-put` led on the arm half and were not confirmed, +6 / -6).

### PB-10 Branches that pass alone fail together
- **Case:** merged flags or code paths meet for the first time in a live run.
- **Evidence:** the L4 smoke's exit 1 was two flags meeting (`AGENTS.md`, "Evidence before mechanisms"); a preflight step that was skipped
  is not passed and blocks the run (`AGENTS.md`; guarded by `tools/test_preflight.py`).
- **Fix:** the merged tree checked whole before any live run: the unit suite, parity, the preflight with each new flag alone and all
  together; a stamped frozen tree per run (`results/modules-1201/q3-stamp-*.json`).

### PB-11 "0 wrong values in a replay" reported as a gain
- **Case:** a replay shows the software computed right; it cannot show what the model writes after the act.
- **Evidence:** `--exact-answer`'s replay "16 wrong -> right, 0 right -> wrong" and its targeted run were withdrawn (ERRATA MR-35, MR-36);
  the channel's gates pass while its live comparison shows no gain beyond noise (IV-M2).
- **How not to repeat it:** three questions, never merged: did the software work (value right), was the act needed, did it help (a fork
  test or a paired live run only).

### PB-12 A bed of fixed computations cannot show guidance
- **Case:** every question of a bed is one computation software can do; the bed measures software answering.
- **Evidence:** PY2 (every question a program's output): PY4 (c) 320 of 320 and 80 of 80; DeepMind arithmetic rows.
- **How not to repeat it:** every set's report states the share of its questions that are one fixed computation; a claim about guiding
  the model's reasoning needs questions that are not (CM-10).

### PB-13 Engine and tokenizer limits the simulation cannot see
- **Case:** a request the engine refuses, a server setting that clears state, a token that joins two characters, a pool or a wait.
- **Evidence:** a logit bias of 1,106 tokens (vLLM's cap 1,024) killed all four arms of a round (2026-11-07; now `vllm_refused` in the
  replay); `--cache-idle-slots` cleared idle slots: 6-9 tok/s, 107 once fixed (2026-11-11, MR-38); the cue ending in `{` lost minus signs
  because Qwen writes `{-` as one token (P6); the shim's 50 ms wait missed 73 of 5,544 asks before the request-base fix, 4 of 7,944 after;
  a full KV pool left 6 TL3 answers unfinished.
- **How not to repeat it:** every limit met is added to the replay's checks first; the cap per step (`BIAS_MAX` 1,024) is stated where a
  ban is built; a fixed string ends where any spelling of the next value can follow.

### PB-14 A detector bound to the test's wording
- **Evidence:** the question reader read "one computation" 80 of 80 in DeepMind's wording and 0 of 80 for `{e} = ?` and three other
  wordings (D19). Widened from the case's statement: 8 new wordings 80/80 (the reader of 2026-11-11; today's tree reads 3 of the 8, narrowed by `760c5aa`, ERRATA MR-70), meaning-changing wordings 0/80, GSM8K 0 of 1,319.
- **How not to repeat it:** state the case without the set, build from the statement, test on wordings fixed before the run.

### PB-15 Our own prompt line steering the form
- **Evidence:** the DeepMind rows' `as a single number` line (ours, not the dataset's): answers citing it while choosing a decimal or an
  integer quotient, General 7 wrong, control 14 wrong (round 9; failures, "The DeepMind rows' prompt line").
- **Fix:** from frozen10 the neutral line of the MATH rows. **How not to repeat it:** read every line the harness adds as a possible cause.

### PB-16 Software reading its own act as the model's, and an act latch that never held
- **Evidence:** S22, PY4 (a) closed on the line the step back had just steered, a value the model never stated; S21, the one-act latch
  committed at the next rebuild, so every applied act was dropped first (5 of 7 touched answers with more than one act).
- **Fix:** the line an applied steer is on is not read (`software_line`); the driver commits an act where it applies it.
- **How not to repeat it:** every reader skips software's tokens (known from the record, never from the text); a test drives the request
  past the offered act before the driver takes it.

### PB-17 Path noise read as an act's effect
- **Evidence:** vLLM's control was token-identical on 2 of 104 (M3); a PC result reversed when paired (M4); on bed 4 the pairs that part
  (310-313 of 336 per arm; 23-26 token-identical) part at a median of 80-89 tokens and no discordant pair's act came before that point
  (MR-57, MR-78); PY4e's one-token cadence parts from a
  plain reference at the first token, so its reference runs at the same cadence.
- **How not to repeat it:** read where arm and reference first part; a parting before the act is path noise.

### PB-18 Greedy, unpaired or single-seed results
- **Evidence:** "the engine repeats 27/27" while 48 of 49 text pairs diverge (M2); greedy wins matched by sampled controls (M5); rows
  picked as misses turn right on any new path (M6); the engine's 49/49 repeat was greedy only (MR-32).
- **How not to repeat it:** T 0.6 with two or more seeds, a fresh paired baseline on the same rows, the sign test on pairs.

### PB-19 A scorer or labeller that reads otherwise than meant
- **Evidence:** scorer faults (M7: `I hope it is correct.`, roots); round 9's six (P16); the answer class that needed every word of a
  statement in the atom (M21); a rule miss on an unboxed final line, so "the reader agrees" was false (MR-65); a rounded decimal counted
  right, then ruled wrong with a note (MR-51).
- **How not to repeat it:** the API reader beside the rule on every written answer; read every row where they differ; records keep the
  raw reply so a scorer fix rescoring costs no run.

### PB-20 Token caps that cut answers
- **Evidence:** a 20,000-token cap cut 24 of 48 control answers (M14). **Rule:** full context every test; a runaway answer is handled by
  the loop kinds, not a cap.

### PB-21 Software's answer reported as the model's
- **Evidence:** `--exact-answer` wrote the answer for the model and was counted as a model fix (withdrawn, ERRATA MR-35 to MR-37).
- **Now:** software may write (2026-11-26), the result is the system's, and every answer carries its class: the model's own, guided by
  software, written by software. Never present the class as a caveat (developer, 2026-11-29).

### PB-22 The hidden-state path
- **Evidence:** input heads 0/12 on new templates (T1), bundle v2 0/120 in scope (T7), a residual write rewrote right values at up to
  59/60 control points (T8); none passed its gate. **Cut 2026-11-25** ([learned](../learned.md)): a head per model and an engine that
  exposes activations cannot be assumed by a module any engine plugs in.
- **How not to repeat it:** signals come from the token stream, the token probabilities, the drafter and the MoE router on MoE models.

### PB-23 A wrong value from software itself
- **Evidence:** an evaluator read `x 10^k` after a division as one scientific number: 2 wrong steered values of 5,699 (MR-39, MR-40);
  ops behind an earlier "0 disagreements" claim were wrong (C1); a word before a spaced minus read as arithmetic (D20); point names read
  as functions (D5).
- **Fix:** each misread a test; two evaluators written apart (I9, built, off); gate 3 re-checks every steered value. **A wrong value
  software puts is the one finding that stops a mechanism.**
- **Checked again on the stack (2026-12-06):** every value MIP steered or put in bed 4's `stack` records, checked again by the second evaluator: 0 wrong of 163,478 (2,766 not read); in the cross-tab 0 of 52,721 (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; [`stack-q10-wrong-classes.json`](../../results/modules-1205/stack-q10-wrong-classes.json)). The 91 first read as differing were numerals with a base subscript (`n_b`) the evaluator does not read; turned into their value first, all agree.

### PB-24 A ban with no exit
- **Case:** the tokens of the value the model would write are banned, and it has nothing else it believes.
- **Evidence:** PY4e's first look: finished-wrong turned into stuck, 13 against 2; 3 answers looped at the slot, reopening it and being
  banned again (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, development rows; [`py4e-fork.json`](../../results/modules-1201/py4e-fork.json)).
- **How not to repeat it:** a ban is paired with what the model can write instead (a steered value at an earlier slot, the answer
  acts); count stop -> stuck as a cost beside the gains.

### PB-25 More retrieved atoms, more wrong atoms; and a stale store
- **Evidence:** in the live retriever's selection study, every cell that gave 2 or more atoms held a wrong or unchecked atom; the clean
  cells gave 1 (modules plan SE3d). An atom steered faithfully from a store whose value is old is the data's fault, not the mechanism's
  (ruling 17, 2026-12-06), counted with a note; an atom that drifts in meaning is wrong.
- **How not to repeat it:** steer the smallest unit that answers; check each atom against the gold (an alias match) and count the stale
  ones apart.
- **Measured on the extract's form (SE5, 2026-12-18; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`;
  [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json)):** with every extract holding a gold alias
  (`passage` 104 / 104, `subject_relation` 76 / 76; no wrong atom), neither form that steers more text than the fact line passed.
  A right -> wrong caused by the larger extract was first read on 3 pairs from a word-level lead and withdrawn on a value-level
  recheck (no stop shown; ERRATA MR-80, PB-55), so this round shows no harm from the larger extract, only no gain; the fact line stays
  SE3's form (IV-S1).

### PB-26 Built before the room was counted
- **Case:** a mechanism built before the first pass shows where the model falls short at its point.
- **Evidence:** SY1's census (2026-12-01) found 0 tool calls and 2 Python parse failures (1 answer) in stored answers; Syntax's count and
  soft ban were built after it (2026-12-02/03), and the BFCL bed built to measure them apart then showed reach under 5 q on every set
  (SY6 / SY7). TL4-TL6 were built on 2026-12-02, the day TL3's first pass was read; that pass shows F1 0, F2 0 and every call after
  `</think>`, so they stay unmeasured. Counted again on the later Tools beds 2026-12-17 (the TL-gap whole bed, the fresh whole bed and
  the B1 final half's control; [`tl456-room.json`](../../results/tools-b1/tl456-room.json), **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**):
  at each one's own place on control none of TL4-TL6 reaches 2 q of a wrong answer (TL4 0; TL5 in the final 0 on TL-gap and fresh,
  1 q on the final half, in a thinking 3 / 4 / 8 q all on right answers; TL6 0 malformed, 1 unclosed call), so the room did not appear
  on the later beds either (IV-T1).
- **Rule:** "a mechanism's place in the order comes from the wrong answers it can reach" (AGENTS.md); the first pass comes first.

### PB-27 A harness path never exercised
- **Evidence:** in `tir4b` a request ending at `</tool_call>` or `</think>` returned before the loop checks, so no loop check ever ran
  during a run of tool calls (TL-gap, found 2026-12-03); the line-back read only when the window was a multiple of 4,096 (L9).
- **How not to repeat it:** a gate fixture per path a request can end on; prove from a log that the path ran.

### PB-28 A stale number or label read as current
- **Evidence:** control F's chunk scores written before a rule change (MR-62); "rule 22 right" for 33 answers (MR-63); SE3's live records
  labelled before the class fix, to be read through the current `classify_answer` (M21); the math plan's round 10 row kept the pre-MR-51
  rule count 29 / 34 / 36 after the catalog moved to 25 / 34 / 34 (MR-67, fixed 2026-12-06).
- **How not to repeat it:** never quote a number without checking the catalog and the errata; rescore stored records with the current
  rule before reading them.

### PB-29 The small model does not open blocks or calls in its thinking
- **Evidence:** the 4B opened a block itself 2 times in 82 rows (S1); spontaneous calls after the thinking, 203 of 205 (S2); TL3, 449 of
  449 calls after `</think>`; forced blocks too long, 40 of 82 (S7).
- **How not to repeat it:** do not build on a behaviour the model in hand cannot exercise; count it on a first pass (G9's stop rule: a
  mode that opens a block on at most 2 of 20 answers does not go on).

### PB-30 Acting on every false line, though most change nothing
- **Evidence:** of 939 false lines after the readings, 870 are `N = p x q + r` whose conclusion stands (math plan, D section); D8 on 144
  answers: 829 false lines, 2 acts; the factor search's cost is the search, not its slips (L5). 92.3 % of steered values were already the
  model's first choice (AGENTS.md).
- **How not to repeat it:** before acting on false lines, count those that change the conclusion; act only there.

### PB-31 A count of events quoted without its distinct questions
- **Evidence:** `25,749 events` came from 25 questions in 6 families (AGENTS.md, "Evidence before mechanisms").
- **How not to repeat it:** every event or answer count is written with the distinct questions and families behind it.

### PB-32 A subagent's report taken as verified
- **Evidence:** a rule written after the review of 2026-11-25 (AGENTS.md: "A subagent's report is a claim until the master agent has run
  or read the thing"); a recent instance: a commit message cited `scripts/pc/py4d_fork.py:925` for `read_ban`'s keying, which is at `:922`
  (`087c21b` records the correction).
- **How not to repeat it:** every report separates "I ran it" from "the subagent reports"; a merge message never says "reviewed" for a
  spot check.

### PB-33 Plan sprawl: work ordered by ideas, not by the wrong answers
- **Evidence:** one day (2026-11-25): 39 commits, about 25 new plan items, two Colab sessions lost, and an order that did not follow
  where the wrong answers came from (AGENTS.md).
- **How not to repeat it:** "Next up" holds at most five items, each with its reach number; a new idea goes to the backlog first.

### PB-34 A constant with no source
- **Case:** a number in a detector or reader (a repeat count, a length, a bound) set by hand from the rows in view.
- **How not to repeat it:** every constant is derived from the mathematics, the notation or a cost argument, written where the number is,
  or listed as fixed before any data was read (AGENTS.md); a bound on repeated acts (ruling 13) states its source too.

### PB-35 A long job stopped by memory and dropped
- **Evidence:** two censuses and two parity runs were stopped by the harness when memory ran low (2026-11-25, AGENTS.md).
- **How not to repeat it:** a long replay, census or build writes its progress as it goes and can restart from where it stopped; a
  stopped job is restarted, not dropped. Memory does not limit the number of subagents (the PC pages).

### PB-36 A reader that binds a name to a value reads a length, a what-if or a prose word as the variable's value
- **Case:** a reader of the model's thinking binds a program variable's name to the literal written beside it (`NAME =`, `is`,
  `becomes`, `is now`) and calls the line false when the literal is no value the variable takes in the run. The same name also stands
  in other roles: after "the length of" or "the number of" (the literal is a size, not the variable's value); in a what-if (the name
  set to a value the run never gives, or a branch the run never takes); as a plain word in a count; with an element of the variable as
  the true subject; as the last operand of an expression whose value is the one stated.
- **Evidence (PY5's reader, gate 1, 2026-12-06; records of 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, the PY4e final first pass,
  development rows):** on the reader's exact subset (a false claim on a variable whose trace holds one value) the count was 28
  answers (22 q) of the room bank, 24 (18 q) at or before the first false line, and it fired on 75 right answers (58 q). A hand read by
  a subagent in its own context (the developer's ruling of 2026-12-06: counts and ids only), with the categories and a seeded sample
  fixed before reading: **0 real false claims in 51 fires read** (all 31 of right (b), a seeded 10 of the 44 of right (a), a seeded 10
  of the 24 room answers at or before the first false line), every one a misread. By pattern: length / number of 44, what-if 4, a prose
  word 1, an element as subject 1, the last operand of an expression 1 ([`py5-gate1.json`](../../results/modules-1205/py5-gate1.json),
  [`py5-gate1-rules.json`](../../results/modules-1205/py5-gate1-rules.json), [`py5-exact-reach.json`](../../results/modules-1205/py5-exact-reach.json)).
- **Cause:** the reader keys on the name and the literal, not on what the sentence says of the name, so any mismatch reads as a slip.
  The exact subset (one value in the whole trace) gathers these misreads, since a size or a supposed value is almost never the
  variable's one value.
- **Status:** PY5 not built. Its reach numbers on record (2026-12-04 and 2026-12-06) are reader counts, not reach (ERRATA MR-68). Next:
  the reader fixed from the patterns' statements, reach recounted, gate 1 again on a fresh seeded sample (modules plan PY5). Side
  finding: in 4 of the 44 length fires the stated length is itself false against `len()` of the single-valued variable, a candidate
  exact reader of its own (IV-P9).
- **How not to repeat it:** a reader that binds a name to a value refuses the name after "length of", "number of" or "size of", in a
  conditional or what-if clause, and in prose that states no assignment or state of that name; its precision is read by hand on a
  seeded sample fixed before reading, and reported, before any of its counts is quoted as reach (CM-09, CM-16; PB-11).

### PB-37 Non-exact drifting / paraphrasing answer-turn loop escapes `--early-cycle`, `--shape-cap` and `--cover-cap 32768`
- **Case:** in the answer turn (after `</think>`), especially after a post-`</think>` ban blocks the model's preferred false value, the
  model enters a long non-exact loop (paraphrasing, re-explaining, or cycling through varied text whose 12-gram overlap stays below
  `--cover-cap 32768`'s 97 % threshold and which forms no exact token cycle). `--answer-close` never fires, and with `--max-tokens 0`
  the answer grows past 100k-190k+ tokens toward the 262,144 context ceiling. Under 1-token HTTP polling (`--code-ban-read` before Q9),
  each step re-decodes and re-scans the growing reply on CPU while GPU utilization drops to ~8-30 % (~4 tok/s wall).
- **Evidence (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen `run-d4d5820`, stamp `b86bf53`; 2026-12-07):**
  - `PY4f` development look attempt 1 on `bank-room` (`C:/Users/xenod/mip-work/modules-cpu/py4f/devlook-py4e-final/fork-bank-room`, dead
    arm under `c_arm_dies`, diagnostic only, never pooled): `py4fal` finished 145 of 146 answers in 21,625 s (all 145 `stop`, 31 right by
    rule against `py4fal-ref`'s 1 of 146, 1,862 ban events, 0 `chosen_banned`, 0 rewinds > 2; both PY4e stop answers `py2gen-4#1` and
    `py2gen-456#3` banned and ended right). The single remaining answer `py2gen-40#1` ran alone for > 8.5 hours past `191,007` tokens
    (`truncated = 0`) without triggering `--answer-close`, and was stopped by the developer as a loop (2026-12-07: "จดไว้ก่อนเลยว่า Loop
    แบบนี้เรายังจับไม่ได้แล้วจะมาพัฒนา antiloop ต่อจากข้อมูลนี้ | ทำการหยุดไปเลยเพราะมันวนแล้ว ตีเป็น loop ซะ").
  - Prior related instance: SE3 fresh set (`simpleqa-468#0`, unmarked, `141,634` kept tokens, a whitespace run in the answer turn before
    the answer close; `results/modules-1205/se3-fresh-pair.json`).
  - **Stored instances of the drifting shape (counted 2026-12-17, [`se3-open-reach.json`](../../results/modules-1205/se3-open-reach.json); 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer):** this entry's earlier line that the drifting shape is not on record is corrected: `popqa-4090925#0` (the SE3 fork, fact arm, `--cover-cap 32768` on) and `simpleqa-468#0` (above) are 2 answers in 2 q that ran past every answer-turn read until line_back at 100k+ tokens, both wrong in both arms; no exact or counting cycle, shape rounds <= 10, Cover share <= 0.925 (< 0.97), no `</think>` in the reply (`--turn-anchor` moves nothing). No build. A near neighbour, B2 (same count): `--guard-progress` lets the counting check go in the answer turn (`tools/igc/tir4b.py:1982`), 27 answers in 26 q, 706,273 answer-turn tokens before the shape, Cover or line_back read fires, 25 wrong and 2 right, every wrong one already ending in a close: a token reach, 0 answers changed expected, backlog [Q13](../plans/2026-12-02-modules-master-plan.md).
  - Another shape on Q9's build (counts read 2026-12-11): `PY4f` on `fresh94`, room bank, `py4fal` (`run-8855386`, 2026-12-07):
    `py2gen-186#2` finished `length` at 243,573 continuation tokens. The ban acted from token 5, the answer rewound once (token
    3,125), then the reply repeated one block of about 1,504 characters that itself writes `</think>`: 246 repeats, 2 distinct
    texts, the ban firing all through (1,235 steps); cover, shape and early-cycle counters all 0. The reference on the same fork
    and seed stopped, wrong, after 20 tokens. So it is ban-related and an exact repeat whose period holds a think-close mark, not
    the drifting kind; its 6 KV-slot failures make the attempt a dead arm under `d_kv_event` (ERRATA MR-72,
    `results/modules-1205/py4f-fresh94-audit.json`).
- **Cause:** MIP-Antiloop's current answer-turn detectors rely on exact token cycles (`--early-cycle`), fixed-shape repeats
  (`--shape-cap 1024`), or >= 97 % 12-gram overlap over a 32,768-token window (`--cover-cap 32768`). A drifting or paraphrasing loop
  in the reply stays below 97 % 12-gram cover and never trips `--answer-close`.
- **Cause of the second shape (read 2026-12-11, code at `9497ef4`, [`py4f-tc-reach.json`](../../results/modules-1205/py4f-tc-reach.json)):**
  not the thresholds but where the reads start. `Rollout.answer_start` is the place after the **last** `</think>`, and every
  answer-turn read is anchored there: the repeat / counting / line-back window, `Cover`'s base (it starts afresh when the start
  moves), and the floors of the rewind and the close. A reply that writes `</think>` once a round (981 tokens a round in
  `py2gen-186#2`, an exact token cycle of 245 rounds) restarts them all each round, so none ever sees two rounds. `--early-cycle`
  and `--loop-close` read the thinking only; `--shape-cap` cannot reach a round past 128 collapsed tokens; L18's ban exists only
  for tool calls. The ban's state is keyed on the same place (rebuilt 236 times in that answer). Replayed on the stored tokens at
  `CHUNK` cadence with the reads anchored at the turn's first `</think>`, the existing repeat check fires at answer-turn token
  10,240 instead of never. The precursor, a `</think>` the model writes in its reply, is ban-related: ban arms 49 answers / 27 q
  against their references' 4 / 3 on the same forks (per folder up to 13 vs 1, p 0.00092); the full loop is 1 q on record.
  Fix proposed as modules plan PY4f-tc (reuse of TL-gap's cross-boundary read, IV-A7): no new act, constant or ruling.
- **Status:** open (recorded 2026-12-07 for future MIP-Antiloop development). Meanwhile, Q9 (ruling 18, PR #35) moves post-`</think>`
  ban-only onto the async MIP Token Channel to remove the 1-token HTTP bottleneck. The `PY4f` dev look was cancelled on 2026-12-11 (the
  `fresh94` measurement had already been made); the room bank of `fresh94` waits for a rerun, which this answer-turn loop can kill again while it is open.
  The second shape (exact repeat across a written `</think>`) is built as PY4f-tc's `--turn-anchor` (2026-12-11, off by default):
  the answer-turn reads start where the phase last became `answer`. Replay over every stored answer (`mip-work`, 1,926 folders;
  [`py4f-tc-replay.json`](../../results/modules-1205/py4f-tc-replay.json)): the first fire moves on 8 answers, 2 right (the case
  answer `py2gen-186#2` none -> 10,240, finished `length`; `py2gen-159#0` sooner, stuck either way) and 6 wrong (math, 4 q, a model
  `</think>` a few tokens after a runner loop close, so the line-back read samples at another 4,096 crossing); no new fire on an
  answer that finished `stop`.
  Live use (`-r2`) is the main session's call; the drifting shape stays open (`py2gen-40#1` itself is not in the stored records; the shape has stored instances since 2026-12-17, above).
  **Scope (2026-12-11):** the flag is for PY4f's arms only (`smoke_l4.PY4F_AL_TA`, the `py4fta` pair) and stays out of `stack`
  until measured there: the replay moved the first fire on 6 math wrong answers (4 q) too. A rerun on `fresh94` is diagnostic only (the
  flag was built from its case answer); PY4f's measurement is the new pre-registered set `fresh-1211`
  ([`py4f-fresh1211-manifest.json`](../../results/modules-1205/py4f-fresh1211-manifest.json)). `fresh94`'s bank addendum
  ([`py4f-fresh94-bank-addendum.json`](../../results/modules-1205/py4f-fresh94-bank-addendum.json), written after attempt 1): at
  243,573 continuation tokens one answer fills the 262,144-cell pool alone, so no `--live` bounds this loop; catching it does.
  **Cut at the act (2026-12-11, CPU; `62a2258`; [`py4f-cut-check.json`](../../results/modules-1205/py4f-cut-check.json)):** `-r2`'s
  stage A is no longer a whole-reply re-roll. `py2gen-186#2` is cut at out token 27,363 (answer-turn 9,216; the turn starts at out
  token 18,147, indices into the stored `out_ids`, prompt excluded) with the off arm's state rebuilt (one rewind spent, the ban from
  the text and the stored step back, the reader latched; `scripts/pc/py4f_cut.py`, `py4d_fork.py` `build_cut` / `fire_cut`), and the
  stored request to 28,387 is taken on CPU: with `--turn-anchor` the repeat check fires there (answer-turn 10,240, window from 18,147,
  `answer_start` 28,315, the last mark at 28,314) and makes the second rewind (7,942 tokens cut, back to 20,445, before the reply's first mark); without it
  nothing fires there nor on the whole stored continuation to 261,720 (`length`), as the replay; `vllm_refused` 0, here and over the
  whole replay rerun (13,576 / 13,271 requests off / on). Every answer act now logs `anchor`, `answer_start` and `before_last_mark`
  (flag on only). The GPU run is `py4fta` alone from after the act, 4 seeds. The state at the cut is the off arm's: the reply's first
  mark (20,466) precedes the off arm's rewind (21,272), so the cut tests the anchored read at this loop, not the on arm's whole path.
  `py2gen-159#0` stays a whole-reply re-roll (its record is PY4e's: no `py4fal` state at its cut).
  **Stage A ran (2026-12-12, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti; 4 answers, 1 q, 1 family, a diagnostic;
  [`py4f-tc-stageA-pc.json`](../../results/modules-1205/py4f-tc-stageA-pc.json)):** the anchored read fired at the act in 4 of 4
  seeds and the loop ended: 4 of 4 `stop` at 22,000-23,523 out tokens (the off answer: 261,720, `length`); rule 1 of 4 right, 1 gain
  and 0 losses against the off answer (wrong under A5); the reader's counts not yet read. The 3 wrong are not the close's: the second
  rewind cut back to 20,445 text with 9 marks and 9 text matches each of the box value and the stepped-back value (token-boundary matches, not stated outputs), and the redraws went to three
  distinct wrong values (one matched as text in the model's trace before the cut); two of them (`#103`, `#107`) then looped with no reply mark,
  and the existing answer close (`before_last_mark` false) ended them on that value, which the model had written 8 and 23 times
  before the close; the round kept before the close held no box value; the rounds the close discarded are not stored (inferred: repeats of it, the read being an exact repeat); the runner's after-close class is "another false value" for both. So the stop "a close on a value proved false" is 0 of 3 by the
  runner's definition (a stepped-back value) and 2 of 3 by the box. **Read again on CPU (2026-12-12, `cpu_checks_2026_12_12` in
  [`py4f-tc-stageA-pc.json`](../../results/modules-1205/py4f-tc-stageA-pc.json); 1 q, 1 family):** by the `--code-check` stated-output reader every mark interval the second rewind cut (9) and every one
  of the off arm after the fire (237) states the box value once and nothing else (the stepped-back value never: its 738 text-match lines are
  all 'no statement of the output'); `#103` and `#107` end on values the reader never
  states, so no reading proves them false and the ban's armed set (`false_values`) never holds them; `#102` ends on a value stated 5 times and proved
  false, which the live ban never held (PB-39). The loss sits in the ban's reach, not in the rewind. A Colab L4 attempt before it (3.41 CU) gave no answer: a
  `libcuda.so.1` path on the `--version` gate and a GGUF sha mismatch from converting on the VM.
- **How not to repeat it:** (1) treat any answer-turn loop that escapes `--cover-cap 32768` as an Antiloop detection gap to measure and
  close with a lower-overlap / semantic-or-progress-based answer-turn guard (with a stated bound and zero right-turned-wrong safety gate);
  (2) never run post-`</think>` bans over 1-token HTTP polling (ruling 18, Q9); (3) a read anchored at "the last mark" breaks when
  the model writes the mark itself: anchor an answer-turn read at the turn's start, and give every such path a gate fixture (PB-27); (4) a harness that
  loads a cut prefix holding reply-side marks sets the phase while the text ends at the turn's `</think>` and only then appends the
  reply: set the other way round, the phase setter keeps the last mark and `--turn-anchor` silently does nothing (`py4d_fork.check_cut_anchor`
  refuses it; `tools/test_py4f_cut.py`).
  (5) a read rule that makes an answer running to the context a dead arm, with the whole bank rerun, lets a rerun-until-clean drop
  the very loops the arm misses (selection on the arm's own outcome): pin before the run that such an answer is wrong for its arm on
  rule and reader and stays in the pairs, that only infrastructure failures kill an attempt, and how many reruns are allowed
  (`fresh-1211`'s rule d amendment, read rules addendum A5, 2026-12-12). And a rerun of the whole bank is the same hole one step
  later: the death strings (context shift, `truncated = 1`, over the context, the KV retry pair) are what the runaway itself causes
  when it fills the shared pool, so the attempt's death correlates with its outcome. The runaway is sticky (wrong / `length` in every
  attempt, never rerun), only the other answers in flight at a dead line are rerun, the read runs over the attempts, hit pairs left
  after the rerun cap are reported unmeasured, and DEAD is written by a script from the log, never by hand (A5 `corrected_2`,
  `scripts/pc/py4f_dead.py`). A log line classed harmless needs a case where another answer was in flight and survived it: on
  `fresh94` none was, so the KV retry lines are classed dead
  ([`py4f-fresh94-dead.json`](../../results/modules-1205/py4f-fresh94-dead.json)). (6) a fork test that continues a stored loop needs
  a stop of its own for a loop no read catches, counted from the last act and never from the answer's start: stage A stops an
  answer at 65,536 tokens since its last act (two `--cover-cap 32768` windows) as `loop uncaught`, wrong, its ids kept.
  (7) a rewind on an exact answer-turn loop cuts every round it covers, a round that holds the box value included: at this loop the
  second rewind cut text with 9 marks and 9 text matches of the box value, and 3 of 4 redraws ended on other wrong values (stage A, 2026-12-12; by the stated-output reader the 9 cut rounds each state the box value once, and the 3 wrong values were lost at the ban's reach, not made by the rewind: `cpu_checks_2026_12_12`, PB-39). Count, for every rewind, whether
  the text it cut held the box value (by the set's `==`), beside the act's reason, so that cost of the rewind is read and not assumed.
- **Met again (2026-12-14; fork smoke2, the `py4fal` pair, frozen tree `run-02fd0be`, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti;
  development rows, a smoke, not a measurement; `read-py4fal.json` in `mip-work`):** every answer the ban reached lengthened: 4 of 4 answers (2 q) at
  2,518-5,512 continuation tokens against 25-150 for the reference, all `stop`, no runaway; each took 2 answer rewinds then an answer close, and 3 of
  the 4 hold 2-3 extra model-written `</think>` marks in the answer turn (the second shape, `--turn-anchor`'s case; the `py4fta` pair on the same
  banks is queued to read whether the 4 shorten). The lengthening is ban-related again (the reference's continuations stayed 25-150), and a ban step
  on these long turns costs about 50 ms (673-687 s an answer), so the arm is bound by the serial ban step. Counts and the time estimate for
  `fresh-1211`'s fork stage: modules plan, PY4f block.
- **Met again, the turn anchor read (2026-12-14; fork smoke2, the `py4fta` pair, same frozen tree `run-02fd0be`, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti;
  development rows, a smoke; `read-py4fta.json` in `mip-work`):** `--turn-anchor` did not shorten the 4 banned answers: continuation 2,821-4,607 tokens against
  25-150 for the reference (total 15,606 against 759), all `stop`. The answer acts' `before_last_mark` (set in `tir4b.py` `anchor_fields()` as `anchor < answer_start`:
  the repeat check's window held a mark the model wrote in its reply) was true in 6 of the 7 acts, so the anchored window fired as designed. In `py2gen-58#2` the model
  wrote extra `</think>` at 17,062 and 25,142; the first rewind took the 25,142 mark with it and landed 353 tokens after the 17,062 mark, the second 769 after it:
  the rewinds land after the model's earlier extra mark, never before the reply's first round, so the redraw writes on from inside the reply and the turn still runs
  3,659 tokens; the flag moves where the read starts, not where the rewind lands. Open for the fork stage (the cut's landing point is not what the flag sets).

### PB-38 Channel-steered `output_block` collides with `stops |= ids.fence` and drops printed Python output; quoted code snippets in `code_output` yield `fits = 0`
- **Case:** (a) When `--execute` runs a model-written Python block in thinking and returns `output_block` (`\n```output\n...\n```\n`) via `Rollout.queue_steer` instead of plain TOOL-turn `Rollout.inject`, `Rollout.request()` has `stops |= self.ids.fence`, so the opening backticks of `output_block` immediately terminate the request and drop the steered `block output` plan (`done=False, dropped=True`); the model never sees the computed output and reverts to manual tracing. (b) On `code_output` rows under plain `--execute --box` (without steering), the model opens markdown ```` ```python ```` fences to quote the problem's function definition or indented loop snippets without calling `print(...)`, producing `fits = 0` (empty stdout or `IndentationError`); a permanent `seen_fence` guard then disables mid-trace triggers.
- **Evidence (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, `dev20` = 20 distinct `code_output` dev q x 2 seeds = 40 answers/arm; 2026-12-07; [`py6b-dev20.json`](../../results/modules-1205/py6b-dev20.json)):**
  - `run-ccc10c2` `mode-a-start` (before PR #37): `0/12` right; on `py2gen-322#0`, AppContainer executed `f(7)` and computed gold `1401`, then `steered value block output` was dropped (`done=False, dropped=True`) and the model traced by hand to `235`.
  - `run-ccc10c2` `control` (`--execute --box`): `21/40` right (14/20 q), `34/40` opened fences (165 runs), **`fits = 0/40`** (0 printed outputs).
  - After PR #37 (`run-56575ca`, TOOL-turn inject + `in_fence`-only guard): `mode-c-loop` reached `24/40` right (16/20 q, rule = API reader 40/40), `fits = 11/40`, **`10/11 (91 %)` of printed-output answers ended right**.
- **Cause:** `output_block` contains triple backticks, which are in `ids.fence` when `--execute` is active; steering it through the channel hits `stops |= ids.fence`. In `code_output`, quoting the question's code uses ```` ```python ```` without executing a call.
- **Status:** fixed for `--first-person-python` in PR #37 (`56575ca`, 55/55 unit tests OK).
- **How not to repeat it:** (1) return `output_block` via plain TOOL-turn `inject` (status `TOOL` in `intervention_texts.py`), never via `queue_steer` while `stops |= ids.fence` is active; (2) never permanently disable a mid-trace trigger on `seen_fence` — use `in_fence` + `FIRST_PERSON_MAX_OPENS` so quoted snippets do not block later intervention.

### PB-39 A post-`</think>` ban whose key moves only between requests misses a value proved false inside the request
- **Case:** a ban after `</think>` holds the values proved false that it read when its key last moved. The key is the answer's start
  over the text already taken (`Rollout._code_ban_build`, keyed on `(answer_start(), code_returns)` over `self.out`). When the model
  writes a `</think>` in its reply and then the answer, inside one in-flight request, the key does not move until the request ends:
  a value the model stated as the program's output in the reply before that mark (proved false by the scorer's own reading once
  the mark makes that stretch thinking) is never added, and the ban lets the model write it in the slot.
- **Evidence (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti; PY4f-tc stage A, 1 answer of 4, 1 q, 1 family; CPU read
  2026-12-12, `cpu_checks_2026_12_12` in [`py4f-tc-stageA-pc.json`](../../results/modules-1205/py4f-tc-stageA-pc.json)):** `py2gen-186#102` (`py4fta`): the `--code-check` stated-output reader
  states the final value 5 times after the second rewind, 4 before the reply-side mark at out 22,052; `py4f_replay.py` (reading the
  values proved false before the last mark) arms 2 values and its ban takes the token the model wrote at 22,066-22,067. The live
  record: `code ban: armed: 1 values proved false` once, 16 bans, every one the stepped-back value's spelling (3 of them in the final
  reply), `chosen_banned` 0; the answer ended wrong. The other two wrong seeds of stage A end on values never stated as an output,
  so never in the ban's armed set (`false_values`: stated in the thinking, stepped back, returned; not this problem).
- **Cause:** the key reads `self.out`, which a request extends only when it ends; `channel_code_ban_step` already holds the
  request's own reply tokens for the ban's reading but not for its key. That the mark and the final reply lay in one request is
  inferred from `CHUNK` 1,024 counted from the rewind at 20,445 (the request log is not stored); the single arming is a fact.
- **Made a fact on the fake server (2026-12-12, CPU; [`pb39-ban-key.json`](../../results/modules-1205/pb39-ban-key.json),
  `tools/test_pb39_ban_key.py`):** the fake server's Channel, Shim and Replay in process against the real `ChannelService` and a
  `--code-ban-read` Rollout; a reply that states a new false output, writes `</think>`, then writes that value in the slot (synthetic
  values). Fed as ONE request, the slot's bans never hold the new value (armed once, as `#102`'s record); SPLIT at the mark, they do.
  A second face: with nothing armed at the turn's start, ONE request is never armed at all (the plan says `post_think_ban` false and
  the shim asks again only at the mark, where the key did not move). The reader control passes (the new value is stated before the
  reply-side mark, not before the turn's start). **Reach on record:** 2 answers, 2 q of the ban arms (`py2gen-16#2` on `fresh94`,
  `py2gen-186#102` in stage A), both with the mark and the slot in one request (inferred from `CHUNK`; no request log), 0 where a
  boundary fell between them; 0 on PY4e final (HTTP, 176 answers, 61 q); the `-ref` arms (ban withheld) 2 answers, 1 q on
  `fresh94`, 0 on PY4e final. Of the ban arms' other wrong finals not proved false at the turn's start, the reader states the value
  only in the final reply with no mark after it in 3 answers / 3 q (`fresh94`) and 10 / 8 q (PY4e final): not thinking, so no key
  fix reaches them; it never states it in 26 / 10 q and 89 / 37 q (`#103` / `#107`'s shape).
- **Status:** fixed on the channel path (2026-12-12, CPU; on the subagent's branch, not yet on `main`): `Rollout.channel_code_ban_step`
  (for `--code-ban-read` only) moves the key to after a `</think>` among the request's own tokens, in the coordinates `answer_start()` takes after `take()` (one
  rebuild per mark, the armed counts equal to the split feed's), with the request's base from the service (`mip_channel` passes
  `s['base']`), so an ask the reader handles after the driver took the reply (or after a take that cut the text) keeps `answer_start()`. No new engine point (the shim already asks at
  every `</think>`). Planner parity identical (`merge_parity.py`: 51,871 triggers, 26,695 plans, no difference; it never calls the ban
  step, so it shows the planner unchanged, not the ban); the new branch is gated on `arm.code_ban_read` (a `--code-ban` channel arm
  keeps the old key, tested). Rebuild cost 37.8 ms at `#102`'s mark, about 0.41 s at 261,720 tokens (plan wait 30,000 ms).
  **Open:** the HTTP path (`code_ban_step`, no channel) when nothing is armed at the turn's start (a stop at `</think>` in phase
  answer would be needed); a new frozen tree and a Q3 stamp with nothing skipped before any live run with it (it ends
  `fresh-1211`'s "diff since `62a2258` empty" for the fork stage).
- **How not to repeat it:** a state keyed on a mark must read the mark wherever the text that holds it lives (taken or in
  flight); a replay that reads the stored text whole (the replay's `false_values` before the last mark) does not show this gap, so
  compare the replay's arming with the record's `armed` count, answer by answer, whenever they can part.

### PB-40 The ban's candidate walk re-read the whole slot for every trie node; its host cost per token grew with the slot's length
- **Case:** after `</think>`, `--code-ban-read` (`CodeBanRead.ban` -> `_cands`) walks the vocabulary's character trie and asks
  `reach(s + p, value, kind)` for every node p it visits (about 11,500 readings a step on the 4B's pieces, 8,219 first characters),
  and each reading parsed the slot text s from its first character. A slot that holds a long tuple or list therefore cost
  (nodes x slot length) per token, and the ban runs on every token of the reply.
- **Evidence (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; fresh-1211 smoke, 2026-12-12, stopped at 9/10, not read):** a fork smoke ran
  at about 0.3 tok/s with the GPU idle; py-spy on the live fork put 437 of 561 samples in `_cands` / `reach` and its readers
  (`_reach`, `_seq`, `_elem`, `_number`, `_lit`), `ban_step_ms` 8-10 s a token on a long tuple/list slot (the master agent's
  measurement).
- **Cause:** the reading was correct but not incremental: the items already written were read again for each of the ~11,500
  extensions of the same slot text, and again at the next token.
- **Fix (2026-12-12, CPU; branch `pb40-ban-speed`, not yet on `main`):** `code_check._Resume` reads, once per slot text, the
  sequence items that read equal to their value and end at a comma inside s (`_commit`); every reader looks past a finished item
  only across white space to its next character (the comma), so those items read the same in every s + p, and the walk of each
  s + p resumes at that state (`_seq(..., start=)`); the other paths of `_reach` are walked as before. The state moves on when the
  next slot text extends the last. Where the old walk could pass the interpreter's recursion limit (one frame per item: it answers
  'unknown' there) the old `reach` is asked. `_lit` is memoised (its value, or its error raised again). The old code is kept as
  `CodeBanRead._ban_reference` / `_cands_reference`, the oracle. **Same answer:** `tools/test_pb40_ban_speed.py` compares
  (ids, targets, reason) with the oracle on every character prefix of seeded generated replies (ints, floats, negatives, strings
  with commas, quotes, braces and escapes, bytes, bools, None, tuples, nested lists, tuples and lists of 40-300 items, in
  `\boxed{}`, `[ANSWER]`, `==`, `returns`, fences; 1-4 false values each) and `_Resume.reach(p)` with `reach(s + p)` itself:
  full size (`MIP_PB40_LONG=1`) 23,683 ban calls and 517,736 readings equal, 0 different; the 4B's own pieces at every token
  boundary of short and medium replies plus 3 sampled boundaries of a 200-item tuple and a 100-item nested list, 699 ban calls
  equal. **Measured (host CPU, the 4B's real vocabulary, one process; seconds per `ban` call, before -> after):** a 200-item
  tuple box with 120 items written 15.34 -> 0.195; with 150 written where the false value parts (bans 2 ids) 17.39 -> 0.192; a list
  of 100 two-item lists with 50 written 8.61 -> 0.074; a short int 0.108 -> 0.038; a short tuple 0.353 -> 0.139. The cost per call
  no longer grows with the slot's length; what remains is the trie's breadth (one reading per first character).
- **The floor after the fix (PB-40b, 2026-12-14, CPU; worktree branch, not yet on `main`, not in a frozen tree):** the smoke2 fork pair on
  `run-02fd0be` was still bound by the ban step (`py4fta` `py2gen-58#2`: 1,273 s in 19,540 steps, median 1.35 ms, max 1,955 ms; `py4fal`
  1,403 s in 45,263 steps). Cause, read on the stored streams with the frozen tree's `code_check` as the oracle (`scripts/pc/pb40b_ban_replay.py`):
  not the slot's length (the slow steps' slot texts are 0-105 characters) but the trie's breadth: every step where a value proved false is
  live walks ~11,500 readings (8,219 first characters), ~80-110 ms a step on one thread, times the number of live values. Fix:
  `code_check._char_class`: where a character is the text's last, the readers see it only through its identity when it is ASCII or a
  character of a value's string, `isalnum` / `isalpha` / `isdigit`, its case maps and its category, so `_cands` reads one character per class
  at each trie node (`_groups`) and shares the reading; `CodeBanRead.ban` keeps the answer of a slot that took the walk
  (`BAN_MEMO_CHARS` bound). **Same answer:** `tools/test_pb40b_ban_classes.py` (every character of a code-space sample and the 4B's first
  characters, on its own against its class, in every grammar context), `test_pb40_ban_speed` at full size with the 4B's pieces, and the
  stored streams step by step against the frozen 02fd0be `code_check`: `py4fta` 15,201 steps, `py4fal` 13,516, each reference 354, all
  identical (ids, targets, reason), 0 different. **Measured (one thread, the same process, old then new per step; ms):** `py4fal` p95
  244.3 -> 0.42, total 433.9 s -> 24.0 s; `py4fta` p95 89.6 -> 8.6, total 233.5 s -> 43.4 s; each reference median 83.4 -> 17.1, total
  21.1 s -> 5.2 s. The replay covers the kept tokens only (`py4fta` 15,201 of 40,887 live steps, `py4fal` 13,516 of 45,263; the
  references 354 of 354, their 50 shadow bans matched): tokens a live run rewound are in no file.
- **How not to repeat it:** a test run inside a per-token loop is timed on the longest slot it can meet before a live run (a smoke
  that runs at a fraction of the card's tok/s with the GPU idle is a host-side cost, read with a profiler before anything else).

### PB-41 A transient client-side socket abort mid-run kills the whole `tir4b` run; `send()` has no retry
- **Case:** a long `tir4b` run is one process that sends every request through `send()` (urllib; `sendall` on the connection, no retry
  on a connection error). A socket abort on the client side, even one the server did not cause, raises out of `send()` and ends the run
  with exit 1, however many answers were already done and however healthy the server is.
- **Evidence (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti; frozen tree `run-62a2258`, runner `scripts/pc/py4f_stage1.sh`,
  `fresh-1211` stage 1 first pass, 2026-12-14):** the first pass runs one chunk per heavy-queue ticket. `c00` finished as
  `bed4/fp-py4fg-c00-r3` (07:55-08:52; tir4b exit 0, reader exit 0, 0 replies without a verdict, 0 KV-pressure lines by `np_sweep.sh`'s
  patterns `purging slot|failed to find|no space|kv cache full`). `c01` (`bed4/fp-py4fg-c01`, started 09:07) stopped at 18 of 90
  answers (about 20 min), tir4b exit 1: the client's `sendall` in `send()` (`tools/igc/tir4b.py` about line 4446 in the frozen tree)
  raised `ConnectionAbortedError` WinError 10053. The server log shows no refused request (no 4xx / 5xx line); the last request
  finished normally, then the channel line "the service closed the connection". The stage runner stopped with exit 4 as designed; the
  engine lock was released and no llama-server was left. The string 10053 also appears in older `llama.log` files of `bed4/cmp-*` runs
  (server side; not investigated).
- **Rule fixed before anything is read:** the complete re-run (`fp-py4fg-c01-r2`) counts as the whole chunk; the 18 partial answers
  stay on disk and are never pooled or counted (the bank's `fp_dirs` takes only folders that pass `fp_done`). One re-run was queued; if
  it fails the same way, the stage stops and the cause goes to an Opus subagent, since a retry in `send()` means a new frozen tree and a
  new stamp (a decision, not a quick fix).
- **Cause:** not established; the client side aborted a connection the server had answered normally. Whether it is the host (Windows
  network stack, a firewall or security product, a keep-alive socket reused after the server's idle close) is open.
- **Fix options to weigh later (none built):** (a) retry `send()` on `ConnectionAbortedError` / `URLError` when the request is
  idempotent (a retry changes tir4b, so a new frozen tree and stamp); (b) have the stage runner use tir4b's `--resume` (the code
  mentions `--resume goes on` after a drain) in place of a fresh `-rN` folder, so a stopped chunk continues instead of restarting.
- **Fix (2026-12-14, CPU; worktree branch, not yet on `main`, not in a frozen tree):** option (a), narrowed to the requests the server
  cannot have taken: `tir4b.http_send` sends urllib's same request with http.client, and sends it again after `SEND_WAITS` (the fork
  runner's `CONNECT_WAITS` schedule, ~4 min) only when connect() failed or the write of the request raised a `ConnectionError` (10053,
  10054, a broken pipe): the server's HTTP layer calls the `/completion` handler only after the whole body is read (cpp-httplib
  `Server::dispatch_request` in `C:/AI/llama.cpp-mip2`), so no slot started and the channel saw no `open`. A failure once the request was
  written whole is raised as before (the channel's planner and the post-`</think>` ban may have taken its tokens into the rollout); a
  time-out is not retried. `tools/test_pb41_send_retry.py`.
- **The fork path shares the fix (2026-12-15, CPU; worktree branch, not yet on `main`):** the fork stage posts through
  `scripts/pc/py4d_fork.py` (the runner repo's copy) `tree_post`, which hands `connect_retry_post` the frozen tree's `tir4b.http_send`
  when that tree has one, so the fork and tir4b's own runs follow one rule from one source (a write abort resent with the same body and
  seed, a reply-read error never, a refusal before any answer raised at once, a time-out never retried, the tree's `SEND_WAITS`). A
  tree without `http_send`, `run-02fd0be` among them (A7's fork tree until the new tree passes its gates), keeps the old policy
  unchanged: a failed connect retried, a write abort still raised. `tools/test_py4d_fork_post.py` (19 tests; 5 failed with only the
  hooks added, `ab6b2af`).
- **Note: what the fork path loses and keeps against the old policy (2026-12-15, read from the code):** on a tree with `http_send`, a
  connect TIME-OUT is no longer retried: `http_send` raises it at once as a `URLError` wrapping the `TimeoutError`
  (`tools/igc/tir4b.py:4008`), where the old `connect_retry_post` retried every `OSError` at connect, the time-out included
  (`scripts/pc/py4d_fork.py:126`, the path a tree without `http_send`, `run-02fd0be` among them, still takes).
  WinError 10055 (WSAENOBUFS) at connect is an `OSError` that is neither a time-out nor a refusal, so it is still resent. `SEND_WAITS`
  equals the old `CONNECT_WAITS`: (1, 2, 4, 8, 16, 32, 60, 60, 60) s (`tir4b.py:3961`, `py4d_fork.py:79`). Tests:
  `tools/test_py4d_fork_post.py` `test_a_connect_time_out_is_raised_at_once`, `test_a_connect_failure_is_sent_again` (ENOBUFS).
- **Seen again (fresh-1217 stage 1, 2026-12-19; same build, tree `run-62a2258`, RTX 5060 Ti):** `c05` (`bed4/fp-pyf17-c05`, started
  11:49) stopped at 66 of 86 answers after about 80 minutes, tir4b exit 1, the same signature (`ConnectionAbortedError` WinError
  10053 out of `send()`; the server log's last line the channel's "the service closed the connection"). `c00`-`c04` (430 answers)
  had finished without it. The frozen tree has no `http_send`, so the chunk runs again whole as `fp-pyf17-c05-r2` under A11's
  stage-1 rule ("a chunk that fails runs again under the next free name"); the 66 partial answers stay on disk, never counted. If
  `-r2` fails the same way the stage stops and comes back for a decision.
- **Status:** fix built (above); open until it is in a frozen tree.
- **How not to repeat it:** a first pass split into chunks is planned with a whole-chunk re-run rule written before the run (what counts,
  what is kept and never pooled); a stage that cannot survive one dropped connection is a known cost per chunk, not a surprise.

### PB-42 The KV headroom was sized on the retained continuation, not on the peak of the answer
- **Case:** a fork stage sizes its pool as the n longest (prompt + prefix) plus a per-answer headroom against `-c` with `-kvu`. The headroom was the longest *retained*
  continuation of a smoke (10,509, PY4e final). A rewind cuts text the model already wrote, and while it stood it held cells of the shared pool, so the retained length
  understates what an answer needs at its peak.
- **Evidence (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti; `fresh-1211` room bank 69 forks / 49 q, fork smoke2 on development rows, 2026-12-14;
  [`py4f-fresh1211-peak-headroom.json`](../../results/modules-1205/py4f-fresh1211-peak-headroom.json)):** the smoke's longest retained continuation 5,512; its longest peak growth over the
  fork prefix 11,264 (`py4fta`, `py2gen-58#2`: the text stood at 25,593 before the first rewind and kept 3,659). On the room bank (prompt + prefix up to 41,305) six live answers fit at the
  retained 5,512 (spare 24,808) and not at 10,509 (short 5,174) nor at the peak (short 9,704); five fit at the peak (spare 29,228). The fresh94 addendum's "six fit" had come from that
  set's shorter lengths.
- **Fix:** the headroom is measured as the peak (`at + cut_tokens` of each answer act, over the smoke records) and the fit is computed on the real bank by `scripts/pc/py4f_peak_headroom.py`;
  the registered rule (10,509) gave `--live 5` here. Counting also the idle slot of np = live + 1 (with `--no-cache-idle-slots` it may hold its last finished answer: the
  next-longest answer plus the retained 5,512), five are short by 3,952 and four fit with 34,980 spare at the peak (38,000 at 10,509).
- **Status:** closed for `fresh-1211` at **`--live 4` (np 5)**, decided by the master agent and the advisor on 2026-12-14 and pinned in the read rules' addendum A7 (its live_rule:
  n longest + n x 11,264 + the idle slot); `py4f_fork.sh` sets it for that set and refuses another value. The observed peak is the largest of 7 acted answers on 2 q, not a bound,
  and a fork-stage answer that loops has no cap.
- **How not to repeat it:** size a shared pool on the longest point an answer reaches before a cut, not on what it keeps; recompute the fit on each set's own lengths.
- **Update 2026-12-16, the peak on LANTA's own smoke (4B NVFP4 W4A8 · llama.cpp+MIP · LANTA A100, job 6809505, smoke2b room bank `py4fal`; [`peak-headroom-lanta.json`](../../results/lanta/rehearsal-2026-12-16/peak-headroom-lanta.json), whose `build` line names the PC layer: wrong for that arm, which is LANTA's; its retained 9,870 is the LANTA record's):** the longest growth over the fork prefix is **11,795** (`py2gen-58#2`: prompt 330, prefix 14,329, the text at 26,124 before a rewind, 9,870 kept), above the PC smoke2's 11,264 (`py4fta`, another environment and arm). At 11,795 with the idle slot the room bank holds **live 4 with 28,498 spare** (233,646 cells); live 5 is short by 10,965. So `--live 4` holds for answers that reach a peak and rewind. **It does not hold for a slow answer** (PB-46 (i)): job 6810310's `py2gen-58#2` stood at 40,200 cells or more (about 25,500 over its prompt and prefix) and, on its fitted line, keeps growing until the shared pool fills; no `--live` covers that, it is a stop case. 11,264 -> 11,795 in A7 is proposed to the master in the A8 DRAFT (`live.peak_growth_PROPOSAL_2026_12_16`), not adopted.

### PB-43 A fork stage's rerun rule kept partial answers, and an arm that never started or a folder with only its setup ended as a DONE folder
- **Case:** a stage that reruns only the answers a dead attempt names (`--keys`) assumes every dead arm wrote an `arm.json` and a record list. An arm that exits non-zero keeps and counts
  its finished answers; an arm that never started has no key list, so nothing is rerun for it; a folder that holds only `setup` (the lock was refused, or the server did not start) is
  judged dead with no keys.
- **Evidence (code read at `60017ad`, the `py4f_dead.py` verdicts reproduced on scratch folders on CPU, no engine, the `fork_one` steps after them read from the code, 2026-12-14):** with the reference arm dead, `py4f_dead.py` gives the banned arm `hit` 0 and
  no rerun-keys file; `-r2` then writes an empty record list and a `tir4b exit 0` line for it, `read-ban` raises (its exit is not checked) and `DONE` is still written. A setup-only folder
  (lock refused) judged by `py4f_dead.py --write` gets `DEAD` and no keys, and the next run spends `-r2` on two arms that are not run; a server that did not start falls through to the same
  `DEAD` without anyone judging.
- **Rule (A5 rule d as corrected 2026-12-12, which stands; decided by the master agent and the advisor 2026-12-14, pinned in addendum A7 before any fork answer of `fresh-1211` exists):**
  a rerun (`-r2`, `-r3`, at most two) regenerates only the answers with no complete record that were hit, never a sticky answer; a dead arm's finished answers stand; the stage is read
  over its attempts; a pair counts only when both arms have it. The 2026-12-14 text "a dead arm is re-run whole, its partial answers never counted" and the hand procedure (move the
  folder aside as `<folder>-deadN`) are withdrawn: they would have re-rolled the sticky answers ([modules plan, PY4f, "The fork stage's failure path"](../plans/2026-12-02-modules-master-plan.md)).
- **Fix (runner on main, 2026-12-14; `tools/test_py4f_fork_failpath.py`, 18 tests, 15 of them failed on `4141d51`'s runner with only the test hooks added):** `py4f_dead.py` expects an arm with no `arm.json` whole
  (`--bank`, or the attempt before's rerun keys of it), so it is hit and runs in full; an arm with nothing to rerun gets an empty record list and no written exit line; a refused lock
  (exit 3) or a server that did not start leaves a folder no arm started, never judged and reused with no rerun spent; `DONE` only when the last attempt is judged alive, every
  answer of the bank has a record in each arm over the attempts (`py4f_dead.py --complete`), each arm's last run ended `tir4b exit 0`, and `read-ban` / `read-pair` exit 0;
  `dead.json` counts each arm's answers at each dead line (placed in flight by wall time, and with no record apart), with the bound min(live, missing) at an exit death; `py4d_fork.load_chain` reads an arm that never started in a dead attempt as no record.
- **Status:** closed in the runner (no fork answer of `fresh-1211` exists yet). The two questions left open beside it were decided by the advisor on 2026-12-15 and pinned in
  A7 `decided_2026_12_15`, with no code change: (a) an arm that wrote every record and then exited non-zero still stops the runner; the master reads its log only, never the
  answers, and the arm counts (exit noted, no rerun spent; `read-ban` / `read-pair` must still exit 0) only if the exit is placed after the last record (its last `M/M done` line before the
  traceback) and every record is complete (`missing` empty in `dead.json`; `--complete` exits 1 on such an arm by design, so only its reasons are read), else it comes back;
  who then runs the reads (the runner runs none and writes no `DONE`) is not decided; (b) a time-limit stop is taken by the clock alone and is a dead line: the answers in flight have no record, so they are hit and regenerated in
  `-r2`, the runaway stays wrong, and after it the engine lock is released and no llama-server is left. The runaway's test is `py4f_dead.py`'s sticky test only (a record
  finished `length` / `loop uncaught`, or the pool filler); it cannot name an answer still generating at the stop (no record; `RUNAWAY_TOKENS` is armed on cut rows only), so a
  looping answer in flight at a clock stop is hit: that gap is recorded, not decided, and no threshold was added.
- **Clock stop, replaced (advisor, 2026-12-15, later the same day; A7 `clock_stop_2026_12_15`, which names the sentences it supersedes,
  (b)'s "taken by the clock alone ... a dead line" among them; the text above is kept as written):** no stop by the clock while the arm's
  `M/M done` or its token progress still moves; the 22 h / 24 h marks are a look, not a stop. Only `stall_kill.sh`'s own rule stops an arm
  (tir4b logged "the KV pool is full" and no answer finished for 2,700 s from the first such line after the last finished answer;
  `stall_kill.sh:19-21`, 45 min fixed before any arm was read, `:6`): a dead line with no runaway by definition, every answer in flight hit.
  Read from the code, not a run: a runaway at `--live 4` (np 5), `-c 262144`, `-kvu` gets a `length` record only when it is left alone in
  the pool (`tir4b.py:1559-1561`, `:1632-1634`); with other answers in flight the shared pool fills first and llama-server errors EVERY
  processing slot with "Context size has been exceeded." (`C:/AI/llama.cpp-mip2` `tools/server/server-context.cpp:3603-3635`, after the
  KV retry pair `src/llama-context.cpp:1766` and `server-context.cpp:3644`); tir4b resends after 30 s, up to 120 times
  (`tir4b.py:3955-3988` in the fork tree `run-02fd0be`, whose `left()` and `_request` are at the lines above), and if `stall_kill` stops the arm first the runaway has no record: the pool-filler path. There `judge` named the
  longest RECORDED answer in flight as the filler, so a finished bystander could be fixed wrong; now (`py4f_dead.py`, `964830d`, `1c7d052`)
  no recorded answer is named when an answer in flight has no record, and the longest recorded one still is when every answer in flight has
  a record (`tools/test_py4f_dead.py`: `test_a_pool_filler_with_no_record_makes_no_recorded_answer_sticky`, red on `7ec2bd5`;
  `test_every_answer_recorded_and_none_reaching_the_count_names_the_longest`). At the peak sizing the three other answers can hold
  149,561 cells, so the runaway may hold 112,583 when the pool fills, under the majority line (131,072): then no filler is named at all. Pin (a)
  (`a_exit_after_every_record`, `a_how_read`) stands unchanged. A hand stop (one a person or the coordinator makes; not an arm that dies on
  its own), if one still happens: an answer with no record after `-r3` is scored as a `length` answer, for either arm, its pair kept in the count and reported apart; `read-ban` does not do this
  yet (it reports such pairs unmeasured).
- **No record after `-r3`, every stop (advisor, 2026-12-15; A7 `no_record_2026_12_15`, which names the sentences it supersedes, the hand-stop-only scope and "`read-ban` does
  not do this yet" above among them):** whatever stopped the attempt (`stall_kill`, `post_waiting`'s 120 tries, a hand stop, a crash, anything), an answer with no record after
  `-r3` is scored `length` in its arm, its pair kept in the counts and in the right->wrong stop check and listed apart (`attempts.no_record_pairs`); built in `py4d_fork.load_chain`
  / `read_ban` / `read_pair`, test-first (`tools/test_py4f_dead.py` Chain, red on `37f8488`). A hit answer that HAS a record in a dead last attempt stays unmeasured (not ruled),
  and a no-record key whose other arm is such an answer leaves the pairs with it (listed in `attempts.no_record_with_unmeasured_partner`; not ruled).
  Progress for the clock rule: `<attempt>/<arm>/records.json`'s mtime advancing with a new `N/M done` line (`py4d_fork.py:761-771`; finished answers only, at most once per 30 s;
  an answer finished inside the 30 s is written at the next finish, so a stop before then leaves it with no record).
- **Narrowed and ruled (advisor, 2026-12-15, later; A7 `cap_2026_12_15`, which names what it supersedes, the "whatever stopped" scope and the 30 s clauses above
  among them):** the lost finish is PB-44, fixed; the `length` placeholder only for an answer that began in its arm's `-r3` run (`begun.json`, `dead.json`'s
  `begun_no_record`) and only on a chain at `-r3`, else refused; an arm that started in no attempt is refused; a never-begun key leaves the pairs, listed; no score is
  invented for an unmeasured or mixed pair: `pass_bound` counts them as ban-arm losses ('unresolved' if only that fails, never a stop), and a ban-side mixed pair is
  flagged for the master.
- **How not to repeat it:** every arm of a rerun must be expected from the stage's plan, not from what the dead attempt happened to write; a `DONE` mark is written only after the read exits 0.

### PB-44 A fork run wrote its finished answers at most once per 30 s, so an answer that finished inside the window had no record when the arm then stopped
- **Case:** a run that saves its finished answers on a timer (or only when it ends cleanly) loses every answer that finished since the last save when it is stopped
  (a raise, a kill); the rerun rule then treats that answer as one with no record (hit, rerun, and after the last rerun scored `length`).
- **Evidence (code read and a CPU test, 2026-12-15, no run):** `py4d_fork.py` `cmd_run`'s save returned unless 30 s had passed since its last write (copied from
  `tir4b`'s run save, `90b7a64`, into `095481c`; no reason recorded), and its last save ran after the `finally`, so a drive that raised skipped it;
  `tools/test_py4f_dead.py` RunSave, on `bdc756c` (the save taken out with no behaviour change): two answers finished inside the window, then the drive raised, left
  1 of 2 records on disk.
- **Fix (advisor, 2026-12-15; A7 `cap_2026_12_15` item 1; `py4d_fork.fork_saver` / `drive_saving`):** the records are written at every finish, each file through
  `run_writer.write_atomic`, and the last save runs in a `finally` with the service closed even if it raises; a `taskkill //F` runs no `finally`, so the write at each
  finish is what covers `stall_kill`'s stop. `tir4b.py`'s run save and `fork_resume.py` keep their window (not touched).
- **How not to repeat it:** a run whose records decide a score writes each finished answer when it finishes, atomically; a timer only for what can be rebuilt.

### PB-45 UNEXPLAINED: `tools.test_code_check.EndToEnd.test_run` failed once in the full suite on `37f8488` and passed alone and on `5317b1b`
- **Case:** a test that runs `tir4b run --server --channel --stream-detect` against the fake llama-server and the real box can fail inside the full suite and pass
  when run alone, on code whose `tools/igc` did not change.
- **Evidence (reported by the coordinator, 2026-12-15; the diff checked by this entry's author):** the full suite on `37f8488` (ticket `mip-suite-main-b01cb01`)
  failed once at `tools/test_code_check.py:1274`, `(ev['stated'], ev['box'], ev['applied']) == ("'cab'", BOX, True)` (`BOX` = `"'bca'"`), with `applied` False; the
  same test passed alone right after (78.7 s) and in the suite on `5317b1b`; `git diff 5317b1b 37f8488 -- tools/igc` is empty (checked: the ten files that differ are
  docs, results, `scripts/pc` and two test files).
- **Cause:** NOT FOUND. A timing cause (the channel's step landing late under the suite's load) is a guess, not a finding; nothing read so far shows it.
- **Shape against PB-47 (checked 2026-12-15 in `modules-cpu/suite/suite-b01cb01.log`, the assertion block alone):** the same shape as LANTA's `test_search_steer` failure: the act's event exists and its `applied` is False, `("'cab'", "'bca'", False)`; the test's stored thinking writes the wrong line, one more line, then `</think>`, so a service that lags the shim under the suite's load would take that `</think>` before the step back, the PB-47 path. **Consistent with PB-47, not shown:** the log holds the assertion only, not the event's `not_applied` reason (`no plan: the service made none` would be PB-47; `no plan in time` or `dropped` a plan wait).
- **Status:** UNEXPLAINED, open. **Rule until it is explained:** the suite run before a fork `--go` must be clean, or each failure read and named (its assertion,
  whether it repeats alone and in the suite, and the diff of the code it runs); a failure that does not repeat is recorded here, never dropped as a flake.
- **How not to repeat it:** a test whose outcome depends on a live channel step records, on failure, what it saw (the event and its timing), so a single failure can be read.

### PB-46 LANTA is a new environment: a stage written and gated on the PC layer meets another OS, another MathBackend, another card and another place for the reader
- **Case:** a stage that was built, tested and gated on the PC layer (Windows with Git Bash, two consumer cards, the CUDA MathBackend, the API reader on the same machine) is moved to a
  supercomputer (Linux, an A100 `sm_80` build, a queue, a free partition, the reader kept off the machine). Anything the stage assumed about the PC, in the code, the tests or the label,
  is now a place it can fail or mislead.
- **Evidence (2026-12-15; 4B NVFP4 · llama.cpp+MIP · LANTA A100; coordinator's reading, [record](../../results/lanta/smoke2b-2026-12-15/README.md)):** the fork smoke2b ran on LANTA's
  free `gpu-limited` (jobs 6809505 and 6809517, 0.00 SHr, about 10 min each), `pass-check` PASS for both pairs, all arms exit 0, records complete, KV error lines 0: **the port works**. What
  it needed: (a) **the port:** the frozen tree's CUDA MathBackend is Windows-only, so the arms ran the Fraction backend (`FK_EXPR_DEVICE=fraction`; the PC runs `MIP_EXPR_DEVICE=cuda`);
  the smoke steered 0 values, so it did not compare the two backends' values; the server is its own `sm_80` build (sha256 `de6ea8f518ef7166`), the GGUF equal to the PC's; (b) **the reader
  finish:** the API reader and its key stay on the PC, so a LANTA folder ends `READER-PENDING` and `scripts/lanta/finish-on-pc.sh` copies it back and runs the reader on the PC, where `DONE` is
  written; (c) **PC-only tests that fail on Linux:** `tools.test_pc_launchers` `FirstPassLauncher`, 19 failures (18 written here before, corrected 2026-12-15 from the coordinator's count of the LANTA log), which depend on `/proc/winpid` and `engine_lock.py` (the Windows engine
  lock); `tools/test_stall_kill.py` already guards its pid lookup with `skipUnless(os.name == 'nt')`. (d) **Two `EndToEnd` tests failed in LANTA suite job 6809504**
  (`test_py4_fork.EndToEnd.test_arms` and `test_search_steer.EndToEnd.test_run`); **cause found (PB-47):** the fake shim's channel had no `TCP_NODELAY`, so on Linux loopback each message waited ~40 ms (34-48 ms an ask in probe job 6809869, against <= 1.1 ms on the PC) and the service read a finding in the thinking after the driver had taken the reply that wrote `</think>`; the cut then left the phase `answer` (search: `no plan: the service made none`; V1: no `verified candidate close`). Fixed on the branch at `9e61059`, the LANTA confirmation (probe job 6809904, nagle and nodelay): 2 ran and 0 failures each ([gates README](../../results/lanta/gates-2026-12-15/README.md), job row 6809904; updated 2026-12-16).
- **Cause:** the PC layer is not "the environment": it is one environment, and its Windows pieces (the pid lookup, the engine lock, the CUDA backend) sit inside tests and scripts that read as
  general. The greedy parity of 2026-12-15 was NOT_IDENTICAL, so LANTA's tokens are not the PC's.
- **Fix or status:** the smoke recorded; the PC-only tests are listed above, not yet guarded or skipped for Linux (open: the master's call: guard them as `test_stall_kill` does, or run
  the LANTA suite with them excluded and say so); the two `EndToEnd` failures have their cause (PB-47), the fix's LANTA confirmation pending; what the `fresh-1211` fork stage on LANTA still needs before `--go` (shard
  rule, hours, the class of a Slurm `TIMEOUT`, the Fraction backend, the label, the reader finish) is in the [modules plan](../plans/2026-12-02-modules-master-plan.md), Next up item 1.
- **Update 2026-12-16 (CPU, subagent; read from the code and tested hermetically, nothing run on LANTA):** three more PC assumptions found on the fork stage's path to LANTA, each fixed test-first. (e) **A Slurm `TIMEOUT` reaches the runner as SIGTERM** (SIGKILL 30 s later): `py4f_fork.sh`'s trap killed the server and went on, so a TERM that fell between the arms (the stall watcher's 60 s poll) started the banned arm inside the 30 s, leaving an unjudged folder; now the trap marks the attempt (`TERM`, `dead.json` `stopped_by`) and no further arm or bank starts, the attempt is judged at once (`tools/test_py4f_fork_failpath.py` SlurmStop). (f) **The reader finish read the last attempt only:** `finish-on-pc.sh` ran the API reader and the no-verdict gate on the last folder of a chain, but on LANTA no attempt has verdicts, so after a `-r2` the first attempt's kept records had none; it now reads every attempt (and `pass-check.sh` counts records over the chain). (g) **The ban step does not bind on LANTA** (true for the answers of 2026-12-15 only, up to about 10k reply tokens; the mechanism stated at its end is withdrawn: see (i)): A7's hours assumed the banned arm is bound by its serial ban steps (the PC's 351-389 s a reached answer); LANTA's smoke spent 43 s and 67 s of ban step in room arms of 278 s and 363 s, so the hours were recomputed from LANTA's own arm seconds (`scripts/lanta/fork_hours.py`). Also: `FirstPassLauncher` now skips off Windows (c), and `lark` is on neither machine (the two livebench tests skip on both).
- **Update 2026-12-16, the first TIMEOUT rehearsal (LANTA job 6810052, set `smoke2b-to`, TIMEOUT 00:05:22 inside the room's banned arm; read on LANTA by the master agent):** no `TERM`, `DEAD` or `dead.json` was written, and the batch shell's own line after the runner (`smoke-fork.sbatch` `py4f_fork.sh exit`) never printed. (h) **Cause, from the code:** the batch shell ran the runner in the foreground with no trap (`scripts/lanta/smoke-fork.sbatch`, the `bash .../py4f_fork.sh --go` line), so SIGTERM ended it at once; the batch step then ended and slurmstepd killed every process left, while the runner's own trap was held back by bash until its foreground arm (`py4f_fork.sh`, the `( ... $F run ... )` subshell) had ended. The hermetic test (e) signalled the runner alone, so it could not see this. **Fix (test-first, `tools/test_py4f_fork_failpath.py` SlurmJobEnd, which plays the job's end as slurmstepd does: SIGTERM to every process or to the batch shell alone, SIGKILL at once when the batch shell ends):** the batch shell runs the runner through `scripts/lanta/term-forward.sh` (background, trap, forward, wait until it ended); the runner runs its arm in the background and `wait`s (a trapped signal ends `wait` at once) and its trap stops the arm; a second SIGTERM after the stop is ignored while it judges; the fork jobs ask `#SBATCH --signal=B:TERM@300` (the judge measured 5.2 s on a 146-answer room bank with a 438 MB server log, PC). **How not to repeat it:** a signal test sends the signal the way the scheduler does (to every process, and to the batch shell), never to one chosen process.
- **Update 2026-12-16, the `-t 9` / `-t 11` rehearsals and a slow answer (LANTA jobs 6810307 at `-t 9`, its `-r2` 6810310, 6810311 at `-t 11`, its `-r2` 6810313; [record](../../results/lanta/rehearsal-2026-12-16/README.md); the master agent ran the jobs, the subagent read the copied folders, counts and times only):** the stop path works as built: a lead TERM between the arms and one inside the banned arm were each judged in the same second, and `-r2` PASSed. (i) **A slow answer after `</think>`.** In job 6810310 (`-r2` of the room's banned arm), `py2gen-58#2` was still in flight at the lead TERM after at least 3,236 s. Its own server requests, run alone, took 154 ms a token at 32k cells and 231 ms at 40k. The line fitted to them reaches about 167k cells by a 24 h wall: alone it does not fill the 262,144-cell pool. Under `-kvu` the pool is shared, though. With the room bank's longest co-flyers (A7 live_rule's arithmetic: three prefixes, 3 x 11,264 peak growth and the idle slot, 178,953 cells) the pool fills at about 83k cells, about 18,800 s into the answer at the line. So the end is a TIMEOUT (the answer `hit`, rerun) or a pool-full stall and `stall_kill` (the answer a pool filler, sticky), depending on what the other slots hold at the time (`hours-fresh1211-refit.json` `slow_mode`). While it ran, the other answers of its arm slowed in lockstep: a median of about 7x per kept token, against the same keys' fastest LANTA run. **Decode is not the cost.** The server log's one-token prompt evals stayed at 29-45 ms at 16k-40k cells, and `-r2` of job 6810313 decoded at 18-26 ms a token. The cost is the wait before each token is sampled: after `</think>`, with the post-think ban on, the shim asks the service on every token and blocks sampling until the plan comes (`common/mip-channel.cpp`: `shim_accept_impl` sends the ask when `think_closed && post_think_ban`; `take_plan` waits up to `post_think_ban_ms` = 30000; `shim_apply_impl` calls it before each sample). The server samples its slots one after another on its one thread (`tools/server/server-context.cpp` `post_decode`: `iterate(slots, ...)`, then `common_sampler_sample`), so one slot's wait is every slot's. **It is not one HTTP request per token.** `drive_http` sends non-streaming requests of `n_predict` 1024, and the server log shows 1024-token requests. The one-token HTTP path (`tir4b.code_ban_step`) runs only when the channel's post-think ban is off. **What grows with the reply was not found** (found later the same day, LANTA job 6810794: the number of values proved false, through the ban's rebuilds; (l) below, ERRATA MR-76). On the PC's CPU, `ForkRollout.channel_code_ban_step` on a 25k-token reply (the slot open and growing, `reach` on its cheap path) took 11.2 ms a token, and the stream push about 0.5 ms: about 12 ms in all, against about 200 observed. The ban steps recorded on LANTA were at most 10 % of each arm's wall, and the lost answer's own `ban_step_ms` went with its record. The same key finished at normal speed in three other LANTA runs. So (g)'s closing clause, "the wall is the decode at the ban's one-token cadence", is wrong as a mechanism, and its "does not bind" holds only for the answers seen then. (j) **The hours, refitted** on every LANTA arm (`scripts/lanta/fork_hours_refit.py`, `hours-fresh1211-refit.json`): low 1.1 h; 5.0 h a pair with no slow answer (pooled maxima, prefixes not scaled); and with one slow answer, the attempt reaches the wall. The "11.5 / 13.5 h with one runaway" of 2026-12-15 is withdrawn (ERRATA MR-74). **The shard rule:** a bank is cut in line order, byte for byte (`scripts/lanta/shard_bank.py`, `<bank>-cNN.jsonl`), so that a shard's banned arm still fits in half the wall with every answer at the longest reached time and dragged 7x. That gives the room bank 3 shards of at most 23 lines; the right bank stays whole. Each shard is one job holding its pair's two arms and the reference (`fork-fresh1211.sbatch` `FRESH_BANKS`). `finish-on-pc.sh` finishes each shard's chain, then reads the whole bank once over the shards (`py4d_fork.py read-ban --shard`, one per shard, keys disjoint). (k) **A chain dead at `-r3`.** The runner's `-r4` branch reads and returns 4, leaving no `READER-PENDING`, and `finish-on-pc.sh` refused such a chain, so its `length` placeholder was never read with verdicts. It now gets the reader on all three attempts, read-ban over them and the verdict gate, then `READ-CAPPED`, never `DONE` (`tools/test_lanta_scripts.py`). **A runaway in flight at a TIMEOUT is not sticky** (one that filled the shared pool is: a pool filler). `py4f_dead.py` marks sticky only a `length` / `loop uncaught` finish or a recorded pool filler. A slow answer stopped by the wall is `hit` and `begun_no_record`, like any answer in flight, so it is rerun in `-r2` and `-r3`, each up to the wall, and only then scored `length`. A7 `b_time_limit_stop`'s "never rerun" does not hold for it; that is for the master. **The KV peak:** that answer's slot stood at 40,200 cells or more at the stop, over 25,000 above its prompt, against the 11,264 peak growth that A7's live rule counts (PB-42). Flagged for the master; `--live` unchanged.
- **Update 2026-12-16, (i) profiled on the whole service path (PC CPU, subagent; `scripts/pc/ban_path_profile.py`, frozen tree `run-5317b1b`, arm py4fal with all its flags; ChannelService, `stream_service`, `drive_http` and the fake shim in one process, the shim waiting for the plan before each sample as the real one does; `py2gen-58#3`'s prefix, then 41,000 tokens of the smoke banks' thinking, then its kept reply; counts and times only; [record](../../results/lanta/rehearsal-2026-12-16/ban-path-profile-pc.json)):** the shim's wait for the plan, median per token, was **5.2 / 12.8 / 20.7 ms at 10k / 25k / 40k reply tokens** (about 0.5 ms per 1k). By component at 40k: the ban step 20.4 ms (tir4b's part 11.1, the fork runner's untimed `ban_read_unknown` counter the rest), `tok.decode` 6.5 ms a call at about 2.1 calls a token (`tir4b.py:1449`, and the counter's `py4d_fork.py:467`: the whole reply decoded each time; most of it is transformers' `to_py_obj`, a Python `all(...)` over every id, `transformers/utils/generic.py:328`), `code_check.slot_of` 1.8 ms x 2 (`code_check.py:1253`, `_OPENER` over the whole reply), `CodeBanRead.ban` 1.8 ms, `answer_start` 0.8 ms x 4 (`tir4b.py:2031`, a Python loop over all of `out`); the stream push 0.03 ms median (RepeatCycle's p95 7.7 ms), the reader thread 0.01 ms. **The PC does not reproduce LANTA's 154-231 ms at 17-25k reply** (about 9 ms per 1k, 18x the PC's slope); the components that grow are all O(reply) per token and sum to the PC figure, so either LANTA's CPU or Python is that much slower or the slow answer took a content path the synthetic reply does not [(l) below, job 6810794: a content path, but neither of the two guessed: the candidate walk once per value proved false, the values growing round by round] (a slot left 'on' a false value over a long whitespace run costs `CodeBanRead.ban` about 100 ms per 1k slot characters a step, `_skip` re-run per trie candidate, `code_check.py:626`; whether the lost answer was on it is not known, its record went). `scripts/lanta/ban-path-profile.sbatch` runs the same replay on a `compute-limited` node (and a micro timing of one decode and one Python loop) to settle which. **Fix of the O(reply) part (test-first on main, `tools/test_reply_text_cache.py`):** `answer_start()` by the list's reverse search (the same index); `Rollout.reply_text` / `tir4b.ReplyText`, the last step's decoded text reused when the ids extend it, only for a plain ByteLevel decoder (read from the tokenizer) and only when the kept text does not end in U+FFFD; the counter's decode through its own cache. **Gate** (`scripts/pc/ban_text_gate.py`, the old code beside the new at every step): smoke2b, to2 and to3, room and right banks, banned arms and references, 75 answers, 38,690 steps (36,299 armed, 197 with a ban; the turn-anchor arms py4fta, cut kind, not replayed), plus 1,642 steps of a 41k synthetic reply: **0 steps differ** in (armed, banned ids), the pending ban and the counter. The fix changes no ban, act or record; it removes the decode's and the scan's growth, not `slot_of`'s or the reader's. The same replay on main with the fix ([record](../../results/lanta/rehearsal-2026-12-16/ban-path-profile-pc-fixed.json)): the shim's wait 1.6 / 3.3 / 5.1 ms at 10k / 25k / 40k (from 5.2 / 12.8 / 20.7), what is left being `slot_of` and `CodeBanRead.ban`, about 1.8 ms each at 40k.
- **Update 2026-12-16, later: (i)'s cause split by a trace, the PC mined, path (a) measured (subagent, CPU only, no engine; [record](../../results/lanta/rehearsal-2026-12-16/README.md), section "The ban trace ..."):** **A trace the runner keeps** (`py4d_fork.BanTrace`, `MIP_BAN_TRACE=1`, on by default in every LANTA fork job through `smoke-fork.sbatch`): one line per channel ask after `</think>` in `<arm folder>/ban-trace.jsonl`, flushed every 64 lines or 2 s (what a stop may lose: about 0.3-0.4 s at the normal 18-26 ms a token with `--live 4`, 2 s in the slow mode), with the step's time by part (whole, tir4b's, `CodeBanRead.ban`, `slot_of`, the decode), its CPU time on the thread, the slot's kind, length and trailing whitespace run from the ban's own `slot_of` call, and the wall time since the previous ask of the same answer (`dt_ms`) and since the previous step's end (`gap_ms`): `dt_ms` against `whole_ms` splits the token time into service time and everything else (shim, server, card, stream push), `whole_ms` against `cpu_ms` the GIL. It reads only what the step computed. **Gate** (`scripts/pc/ban_trace_gate.py`, the runner on `run-5317b1b`, LANTA's smoke2b, to2 and to3 copies, 75 answers): 38,690 steps, 36,299 armed, 197 with a ban, **0 differ** with the trace on; trace lines = asks, armed lines = `ban_step_ms`. **The PC mined:** `devlook-py4e-final` ran tree `run-d4d5820`, which has no channel post-think ban (the one-token HTTP path): not this path. No PC run on a channel-ban tree has a reply after the last `</think>` over 4,779 tokens (LANTA's records 7,730; the slow answer about 17-25k), so the PC has no slow answer to replay. Its longest answer (`fresh94` `py2gen-186#2`, `run-8855386`, 243,573 tokens) wrote `</think>` 246 times (replies of at most 2,319) and ran alone at 25.4 ms a token at 40-60k cells and 35.9 at 160-262k: **the cells alone cost about 0.05 ms per 1k on the PC**, against LANTA's 6.9. **The real replies replayed** (`scripts/pc/ban_reply_replay.py`, the frozen `slot_of` and `CodeBanRead.ban` at every token, a `</think>` restarting the reply as tir4b does): the slow key's normal LANTA finish (6809505 `py2gen-58#2`, 9,870 tokens) had its slot 'off' at 9,619 steps, 'no token' 240, a ban 2, trailing whitespace at most 2 characters, `ban` median 0.06-0.45 ms; the PC runaway (243,573 tokens) 'off' at 241,104 steps, `ban` median 0.03-0.05 ms throughout, trailing whitespace at most 2. Neither took path (a) over a growing run: their only steps of 100 ms or more are the first candidate walk after the ban was built (5-6 steps after, a 'span' slot of length 0, no whitespace; 11 of the runaway's 246 rebuilds at 365-579 ms, one at 849 ms in the LANTA reply), a cold first walk, not a slope; what the lost slow reply did is the trace's to show. **Path (a) measured** on the frozen `code_check` (`scripts/pc/ban_patha_bench.py`): a slot 'on' a value proved false over a whitespace run costs `CodeBanRead.ban` 8.3 ms + 0.096 ms per character of the run (392 ms at 4k for spaces and newlines, 760 for indented lines), a slot 'off' 0.02-0.2 ms. The slot is everything after the last opener, so while 'on' it grows with every character, and the 4B writes whitespace at 20-111 characters a token: **with the run growing, at least 96 ms per 1k reply tokens on the PC (about 190 at LANTA's 2x), 14-28 times the 6.9 observed; with the run fixed, a slope of 0** (a level of 8.3 + 0.096 x run: LANTA's 154 ms is a run of about 700 characters). Path (a) alone does not give the slope on the shapes measured (whitespace runs, one value proved false); it could give the level. Decided by the trace's `ban_ms` against `ws` and `sl` on a slow answer. **LANTA reproduction** (`scripts/lanta/ban-trace-repro.sbatch`, for the master to submit): the smoke room bank in rounds under `smoke2b-tr1-rNN`, the trace on; stop: an answer with a median of 100 ms or more over its last 200 asks, held 900 s (`ban_trace_watch.py`), or 100 banned answers, or the 1 h wall. `MIP_CHANNEL_TIMING` is left off: the service writes it only at `stop()`.
- **Update 2026-12-16, the slow mode reproduced with the trace on (4B NVFP4 W4A8 · llama.cpp+MIP · LANTA A100; LANTA job 6810794, round 4 of `smoke2b-tr2`, room bank, `py4fal`, runner `692253f` on the frozen tree `5317b1b`, stopped by the lead TERM at 55 min; the master agent ran the job and read the first counts; the subagent read the copied `ban-trace.jsonl` (45,781 lines) and `llama.log`, counts and times only; `scripts/pc/ban_trace_read.py`, [`ban-trace-6810794.json`](../../results/lanta/rehearsal-2026-12-16/ban-trace-6810794.json), [record](../../results/lanta/rehearsal-2026-12-16/README.md)):** (l) **What grows is the number of values proved false, and the time is `CodeBanRead`'s candidate walk, once per value 'on' the slot.** Two samples of one bank line, `py2gen-58#2` and `#3`, ran in lockstep for about 1,925 s (18,369 and 18,321 asks). `#3` spent 1,567 s of its 1,922 s inside the service step (`whole_ms`), 1,489 s of it CPU on its thread: work, not a wait. Per sixth of its asks the mean step went 1.9 / 16 / 61 / 103 / 149 / 182 ms, nearly all `CodeBanRead.ban`, while `slot_of` stayed at 0.03-0.07 ms, the decode at 0.2-0.4 ms, the trailing whitespace at most 2 characters (not path (a)) and the slot's median length at 97-190 characters. The slow steps are the ones that took the candidate walk: walked 'no token' steps cost (median) 65 / 176 / 292 / 401 / 531 ms at 1-10 / 11-20 / 21-30 / 31-40 / 41-50 values proved false, a fit of **12.1 ms per value** (`#2`: 13.1), with no growth inside one count; the steps that did not walk ('off') 0.2-3 ms. The count (`nf`) went 1 -> 52 in `#3` and 1 -> 19 in `#2`: the reply wrote `</think>` again every 288 asks (median; `#2` every 649), and each `</think>` gives the ban a new key (`tir4b.py:1429-1440`, PB-39) and a rebuild with the values stated before it (`tir4b.py:1392-1398`, `_code_ban_build`), one more each round. A new `CodeBanRead` starts with empty `_memo`, `_resumes` and `_node_groups` (`code_check.py:1432`, `:1350`, `:1388`), and `_ban_slot` walks the vocabulary's trie once for every value 'on' the slot (`code_check.py:1451-1460`). Each round of `#3` had 54-137 walked steps (median 112), on slot lengths 0, 1, 2, ... one character a step, the lengths of the round before plus one; bans per round equalled `nf` in 47 of 52 rounds (a count, not read further). So the step costs about 12 ms per value 'on' on the asks that walk (31.5 % of `#3`'s asks walked, 10.8 % of `#2`'s; in both, 65 % of the asks had a token time under 50 ms), and the number of values grows by one a round: not the cells, not the reply's length, not the decode. The main fix of (i) (`ReplyText`, `answer_start`) does not reach it. (m) **The co-flyer waits on the server, not on its own service.** `#2`'s own service was 283 s of its 1,926; of its 1,637 s of gap, 1,420 s lie under `#3`'s service steps (890 of the 917 s in its gaps of 300 ms or more), and its next ask came 28 / 38 / 43 ms (p10 / p50 / p90) after `#3`'s step ended, about one decode; their steps alternated at 36,516 of 36,689 adjacent pairs and overlapped 142 s in all. The server samples its slots one after another and the shim waits in `take_plan` for each slot's plan before sampling it (`common/mip-channel.cpp:681-685`, `:874`; the server's `iterate(slots, ...)` at `tools/server/server-context.cpp:3716` with `common_sampler_sample` at `:3767`; the PC's `mip-channel-2` tree), so the slowest slot's plan sets every slot's token time: print_timing's last three 1024-token requests of each of the two busy slots (slot ids not mapped to answers) gave 182-225 ms a token, as the trace's mean `dt` over its last sixth (about 204 ms). The GIL is a small part. This is (i)'s "about 7x" drag on co-flyers. A lock, a wait or the order of plan delivery cannot remove it: the time is CPU in one slot's step. (n) **The watcher's stop rule never fired:** the median of the last 200 asks stayed at about 18-24 ms because most asks were fast (31.5 % of `#3`'s asks walked, 10.8 % of `#2`'s; in both, 65 % of the asks had a token time under 50 ms). Replaced (`scripts/lanta/ban_trace_watch.py`, tested in `tools/test_ban_trace.py`): the **mean** of the last **1,024** asks (drive_http's `n_predict`, one request: the figure print_timing reports for it) at **100 ms** or more, held 900 s; `--check` reads traces already written and signals nothing. On this trace it stops on both answers (slow from about 565 s after each one's first ask, at a highest mean of 248 ms, held 1,361 s at the end, so it would have stopped about 1,470 s after their first ask instead of at the 55 min TERM); on the banned arm's two normal answers it does not (the highest 1,024-ask mean 49.3 and 25.6 ms) nor on the reference arm (25-150 asks an answer, the window never full); the highest per-request mean of a normal LANTA round in print_timing is 44.2 ms (6810311, requests of 512 tokens or more). The `tr1` and `tr2` r01-r03 traces were not copied back: `--check` over them on LANTA is the master's. (o) **A fix proposed on main, test-first, changing no ban, act or record:** `code_check.BanCache`, each value's banned ids at one slot keyed by (slot kind, slot text, recursion headroom, the value, the box value), held by the Rollout and handed to every `CodeBanRead` it builds for the answer (`tir4b.Rollout.code_ban_carry`, `_code_ban_build`), so a rebuilt ban walks only for a value or a slot text it has not seen; bounded at `BAN_MEMO_CHARS` as `_memo` is. Tests (`tools/test_ban_cache_carry.py`, red before): the same (armed, ids, pending) at every step with and without the carry on replies that rebuild with a growing set of values and recurring slot texts (352 -> 84 walks), the same ids as `_ban_reference` at every step, the key keeps values and box values apart, the bound; and the PB-40 generator's cases (ints, floats, strings, None and bools, tuples, lists, nested), 6 groups of 5 cases each sharing one vocabulary and ONE BanCache, each case rebuilt value by value, every prefix against `_ban_reference`: 3,504 ban calls, 959 lookups, 427 hits, 0 differ (`CarryOverThePB40Corpus`). `tools/test_pb40_ban_speed.py`, real pieces included (`MIP_TOK`), still passes; it attaches no cache, so it only shows nothing else moved. Gate (`scripts/pc/ban_text_gate.py --carry --rounds N`, the carry off as the reference, every step): 66,772 steps (23,555 of them in the rounds) of the LANTA smoke2b, to2, to3 and tr2-r04 copies, **0 differ** (128 bans built, 4,590 lookups of the cache, 1,850 hits; the stored replies reach at most 4 values in one ban, so they check equality, not the 50-value case) ([`ban-carry-gate-pc.json`](../../results/lanta/rehearsal-2026-12-16/ban-carry-gate-pc.json)). Bench (`scripts/pc/ban_carry_bench.py`, [`ban-carry-bench-pc.json`](../../results/lanta/rehearsal-2026-12-16/ban-carry-bench-pc.json), PC CPU, the q4b pieces, values made by the script): 67.9 -> 3.9 ms a step at 41-50 values, flat with the carry. **What it is expected to remove, in seconds (from the trace):** `#2`'s gap was 1,637 s of its 1,926, and 1,391 s of it lie under `#3`'s walked steps; `#3`'s walked steps took 1,532 s of service, of which about 1,450 s is the walk of values already walked in an earlier round (all but one value's walk, about 12.5 ms, a step: 5,765 steps). If the slot texts recur, the fix removes up to about 1,325 s of `#2`'s gap (1,391 x 1,450 / 1,532) and about 1,450 s of `#3`'s own service, and 225 s of `#2`'s own service (`#3`'s gap under `#2`'s walks: 121 s); the pair would run at about the normal token time. A 0-differ replay shows only that nothing else changed; **the proof is a LANTA round on a main tree with the cache and the trace** (`scripts/lanta/ban-carry-repro.sbatch`, set `smoke2b-tc1`): the walked steps' `ban_ms` flat against `nf` (about 12.5 ms, against 12.1 ms per value on `5317b1b`), and the gap sum of a pair that rebuilds falling. **Whether it removes the slow mode is not shown:** the trace holds the slot's length, not its text, so that the slot texts recur from round to round is inferred from their lengths (0..N, then 0..N+1), not seen; if they do not recur, the carry saves nothing there. The frozen tree `5317b1b` keeps the old code; moving the stage's tree is the master's call, and a LANTA round on main with the trace is the check. (i)'s "what grows with the reply was not found" and the profile's "LANTA's CPU or Python is that much slower" are superseded by (l) (ERRATA MR-76). **The hours (j):** the refit's slow-mode line stays as a fit of token time on position, with its mechanism now the rounds (values proved false per 1k tokens) times about 12 ms a value 'on', not the cells; with the carry it would be one value's walk a step, if the slot texts recur. Both slow answers were the two samples of one bank line, so a shard that holds one holds both, and they drag each other and every co-flyer; "with one slow answer, the attempt reaches the wall" stands.
- **Update 2026-12-16, how the recurrence gets measured (PB-46 (p); CPU only, no LANTA; a subagent wrote and ran it; [record](../../results/lanta/rehearsal-2026-12-16/README.md)):** (p) **Whether `code_check.BanCache` gets hits on the slow mode was unmeasured; it is now predicted at 95.8 % from tr3's trace, not yet measured with the cache** (job 6811273, smoke2b-tr3 round 04, `py2gen-58#2`: 51 rebuilds, `nf` up to 51; `ban_cache_hits.py`: 125,695 of 131,261 lookups seen in an earlier rebuild, 1,307.6 of 1,363.2 s walked would be saved; [README, "Result: smoke2b-tr3"](../../results/lanta/rehearsal-2026-12-16/README.md)). The measurement with the cache is the carry replay of that answer's in-flight ids (`scripts/pc/ban_carry_replay.py`, `scripts/lanta/ban-carry-replay.sbatch`; PC prefix of 3 bans: 2,788 steps, 0 differ) and then the tc1 live round. (o) assumes the slot texts recur from round to round, but that was inferred from their lengths. The tr2-r04 copy cannot settle it, for two reasons. Its trace keeps the slot's length, not its text. And the slow answers' token ids were lost: tir4b writes `ids.jsonl` only for answers that finished, and `py2gen-58#2` and `#3` were stopped by TERM, so they cannot be replayed through `ban_text_gate.py --carry`.

  **How set `smoke2b-tr3` measures it** (the frozen tree `5317b1b`, which has no cache, with this runner):
  - **New fields.** On every line where the ban walks, the trace (`scripts/pc/py4d_fork.py`, `MIP_BAN_TRACE=1`) now also writes:
    - `rb`, the rebuild index: which ban object of the answer this is;
    - `von`, the values walked: one BanCache lookup each, with values written whole excluded, as BanCache does;
    - `kh`, one 12-hex sha1 per value of the exact key BanCache would use: (id of the pieces list, slot kind, slot text, recursion headroom, (type, repr) of the value, (type, repr) of the box value). Hashes only, never the text or the value; **the key hash is salted per process (sha1 of a random 16-byte salt plus the key, the salt made once per process and never written anywhere), so a hash can be compared only with hashes of the same process, and every trace line carries `ru`, a random per-process run id, which `ban_cache_hits.py` groups by;**
    - `kms`, each value's walk in ms.
  - **Where the keys come from.** They come from the walk's own `_resume(('false', n), F, kind, s)` call, with the headroom read from `_ban_slot`'s own `limit`. So the hook makes no new reading and adds no frame under the walk. On a tree that has the cache, the keys come from what `BanCache.get` receives.
  - **Tests** (`tools/test_ban_trace.py` `BanKeys`, red before):
    - On main, the hashes equal those of the keys `BanCache.get` receives, line by line. A cache-less rollout gives the same hashes.
    - `scripts/pc/ban_cache_hits.py`, run on the cache-less trace, gives exactly the number of hits the cache had on the same reply.
    - Its synthetic cases are in `tools/test_ban_cache_hits.py`. A trace with no `kh` field is reported `unmeasured`, never 0 %.
  - **The in-flight ids.** On SIGTERM a runner with the trace on flushes the trace and writes `<arm>/inflight-ids.jsonl`, then ends by the signal (exit 143) as before. The file holds token ids only, never text, and is named apart from `inflight.jsonl`. Each line has the ids taken plus the ids of the request the service had last seen.
    - The dump and the handler are tested as functions. The signal wiring itself is not verified live: it cannot run on Windows. The tr3 job is its first live run.
  - **Cost at 52 values** (`scripts/pc/ban_trace_cost.py`, ban_text_gate's replay style, a case made by the script, [`ban-trace-keys-cost-pc.json`](../../results/lanta/rehearsal-2026-12-16/ban-trace-keys-cost-pc.json)):
    - Measured, paired by step (12 repetitions, 96 walked steps of about 300 ms, 52 keys each): with the keys minus without them, median +2.8 ms, quartiles -3.5 to +9.1 ms. That is inside the step's own noise; the arms' medians are 306.5 (trace off), 303.7 (on, no keys) and 290.7 ms (on, keys).
    - Bound: the 52 sha1s alone take 0.09 ms a walked step (0.11 ms at a 200-character slot), plus 0.01 ms for the `limit` reads. That is about 0.03 % of the step.
  - **Gate** (`scripts/pc/ban_trace_gate.py` on `run-5317b1b`, the trace off against on at every step, now also failing a walked line with no hashes or a hash count unequal to `von`; [`ban-trace-gate-keys-pc.json`](../../results/lanta/rehearsal-2026-12-16/ban-trace-gate-keys-pc.json)): 93 answers (the tr2-r04 copy included: its 10 finished answers, the two slow ones having left no ids), 44,717 steps, **0 differ**, 2,132 walked lines with 2,583 key hashes, 0 walked lines without hashes, 0 counts unequal to `von` (the stored replies reach at most 2 values walked in a line), PASS. The trace on tr2-r04 as copied: every answer `unmeasured`.
  - **The read after tr3.** Run `ban_cache_hits.py` on each round's `py4fal/ban-trace.jsonl` and look at the slow answers.
    - `share_earlier_rebuild` and `saved_ms` against `walked_ban_ms` say how much of the walk the carry would remove.
    - If the share is near 0, (o) removes nothing on the slow mode and its claim stops there.
    - A round with no slow answer is no evidence either way: the shares of answers that rebuild are still read, labelled so.
- **How not to repeat it:** treat LANTA as its own environment, labelled `· LANTA A100` and never pooled with the PC layer or Colab; run the unit suite there before a stage and name each
  failure with its cause or "under investigation" (a skipped or excluded test is not a pass); a test that needs Windows says so and skips; state the MathBackend in every LANTA record;
  keep both arms of a pair and their reference in one job; the reader finish is a step of the stage, not an afterthought. (CM-12: does the harness actually run the new path.)

- **The fix shown live on LANTA (2026-12-16, job 6812585, `smoke2b-tc2`, tree `bb7e4c9`):** two answers rebuilt the ban 48 and 66 times (nf to
  48 and 67); the walked `ban_ms` against nf fit 0.07 and 0.01 ms per value (12.1 without the cache), and the token time stayed at 13-28 ms
  (`results/lanta/rehearsal-2026-12-16/README.md`, "Result: smoke2b-tc2").
  **Two reads of the same rounds, later the same day** (4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100; counts from each round's
  `ban-trace.jsonl` and the records' `right`, `finish`, `tokens` fields only): (1) **the slow mode is tied to later rounds, beyond
  chance:** the ban arm's `nf` max per round over every set (tr1, tr2, tr3, tc2) is 2-4 in rounds 01-03 (10 rounds) and 52, 51, 48, 67, 3
  in rounds 04 and later (5 rounds): 4 of 5 against 0 of 10 (Fisher's exact, one-sided, p 0.0037). Each round starts its own server and the
  finished answers of r01 against r04, r05 and r06 are 6 of 10 token-identical, so no server state carries between rounds; what changes
  with time inside the job (the GPU's clocks and temperature after about 25 minutes) is not checked and stays open. The speed fix does not
  depend on it (tc2's two slow answers were fast). (2) **tc2's outcomes** (the smoke room bank, development rows, not a result): the
  reference right 0 of 60, the ban arm 9 of 60 (tokens +14 to +34 % a round); `py2gen-58` the reference wrong in all 24, the ban arm right
  in 1 of 24; the two answers that rewrote `</think>` 48 and 66 times ended wrong, each new value banned replaced by another wrong one, none
  cut. (Corrected 2026-12-16: this repeated-rewrite case is not the one `--turn-anchor` handles; each round carries a new value proved false, so its exact-cycle repeat cannot fire; [fresh-1211 plan](../plans/2026-12-16-fresh-1211-go-plan.md), section 2.)
### PB-47 A stream act read after the driver took the `</think>` that followed it left the answer in phase `answer`: its steer never planned, its close skipped
- **Case:** a reader in the channel's service finds an act in the thinking (a step back with a steered value, a close) but the service reads the tokens later than the driver
  takes the reply (the service lags the shim), and the reply already holds the model's `</think>`. The driver applies the act at its next take: the cut removes that `</think>`,
  and the answer is in its thinking again, but the Rollout's phase stays `answer`. The service plans a queued steer only in the thinking, and the driver's close is for the thinking
  only, so the steer is never planned and the close is skipped.
- **Evidence (2026-12-15; fake llama-server, no model; the LANTA suite jobs 6809504 and 6809628 and probe job 6809869 at `ef0c3f7`, read by the author from probe.log):**
  `test_search_steer.EndToEnd.test_run`: the step back taken, then `retrieved` with `applied` False, `not_applied` `no plan: the service made none`, and no `steered value`;
  `test_py4_fork.EndToEnd.test_arms`, arm v1: the step back applied, the steered value done, the close taken as a `stream action`, and no `verified candidate close`. The same
  tests at the same commit on the PC: both pass, with those events present. Every plan arrived (0 misses), but each ask after the first waited 34-48 ms on LANTA against
  <= 1.1 ms on the PC: the fake shim's socket had no `TCP_NODELAY` (the engine's shim and the service set it), so on Linux loopback each small message waited for the last one's
  ACK. The same flake was found for `--tool-open` on 2026-12-02 and fixed for that act alone (`2ed1e47`, a step back that removes `</think>` returns the answer to its thinking).
- **Cause:** `Rollout.take_stream_action` restored the phase only for `act.by == 'tool_open'`.
- **Fix or status:** on the branch, `de36c14` and `9e61059`: the phase goes back to `think` for any stream act whose cut removes the `</think>` and leaves none, when the answer has a
  thinking of its own (`Rollout.thinking`; under `--no-think` a `</think>` the reply writes is answer text); the fake shim sets `TCP_NODELAY` (`--nagle` keeps the old socket as a
  diagnostic). Tests red before: `test_search_steer.Driver.test_a_finding_applied_after_the_driver_took_the_close`, `test_code_check.V1SteerClose.test_the_close_applied_after_the_driver_took_the_models_close`
  and `...test_no_think_a_cut_past_a_close_the_reply_wrote_stays_in_the_answer`, `test_q9_channel_ban.NoDelay`. LANTA confirmation: probe job 6809904 (`$OUT/nagle` must pass with the lag,
  `$OUT/nodelay` must show it gone): 2 ran and 0 failures each ([gates README](../../results/lanta/gates-2026-12-15/README.md), job row 6809904; updated 2026-12-16). **Reach in real runs:** the fork continuations of PY4F_AL and PY4F_AL_TA cannot reach it (they start in phase `answer` after the bank's
  `</think>`, the code reader acts in the thinking only, and the answer rewind and close cut from the answer's anchor, not through this path); LANTA's smoke2b records hold no stream
  action; the PC's fresh-1211 stage-1 records (5 folders, 456 records) hold 341 stream actions, 292 `code_check` closes and as many `verified candidate close` events (a total, not matched one by one), and 49 code outputs
  (46 applied, 2 dropped, 1 `no plan in time`), none `no plan: the service made none`. The frozen tree `5317b1b` keeps the old condition; whether to move the fork stage's tree is the
  master's call.
- **How not to repeat it:** a fix for one act's path is checked for every act that takes the same path (here every stream act, not `--tool-open` alone); a fake that stands in for
  the engine copies the engine's socket options, or its timing hides or makes a race; an end-to-end test that fails records what it saw (PB-45).

### PB-48 The engine does not repeat a request: a pair is two draws, not one path
- **Case:** an arm and its reference run with the same rows, seeds and prompt ids on one server, and the arm's requests are the same as
  the reference's until its first act; yet the two texts part a few dozen tokens in, before any act, and most of the arm's gains carry no
  act. Read as one path with and without an act, those gains look like a flag that changes decoding without an event.
- **Evidence (2026-12-16; token ids and record counts only, no engine run; `results/lanta/replication-2026-12-16/README.md`, "Open read:
  parting before any act"):** the same arm run twice with the same seed (PC runs, one llama-server binary, RTX 5060 Ti; another rows file
  each time, so other slot mates): control 238 answers (119 questions) over 6 run pairs, 25 token-identical, the rest part at a median token
  57; the antiloop arm 202 answers (101 questions) over 5 run pairs, 28 identical, median 45; all before token 1,024, 2 + 2 at the first token. The arm against
  control: LANTA A29 412 of 480 part (68 identical), median 53; PC A29 425 of 480, median 53; A4 69 of 72 both places. The flags add no
  parting. No flag changes a request before an act (`tir4b.py` 859c79c: `drive_http` `:3804-3807`, `request` `:1467-1526`, `bias`
  `:1340-1354`, `seed_of` `:3476`; the same at ef162ce); `--guard-progress`, the one flag that changes the flow with a count and no event
  (`:1822-1830`), declined 0 times in the four runs; arm answers with no act have no held count. llama-server makes a new sampler per
  request with its seed (`server-context.cpp:1725`, `common/sampling.cpp:413` at 8fa1099), so the draw repeats and the logits differ;
  its documentation names the route (`tools/server/README.md:580`: logits not bit-identical across batch sizes, prompt cache).
- **Cause:** inferred, not measured: the logits of one request depend on the prompt cache and the slots decoded with it under continuous
  batching (`cache_prompt=True`, `-np 13`, `-kvu`); which of the two dominates was open here; measured on LANTA in the next bullet.
- **Cause, measured on LANTA (2026-12-16, A/A jobs 6811789-91, A4's control, 72 answers a copy, one server binary):** serial (one answer
  at a time, a fresh server per copy) 72 of 72 token-identical; batch 1 of 72; batch on a fresh server per copy 0 of 72. The batch makeup
  causes the parting, and the concurrency alone is enough. A per-pair cause needs its pairs run serially on a fresh server
  (`results/lanta/replication-2026-12-16/README.md`, "Result: the A/A runs").
- **Fix or status:** nothing to fix in MIP. The paired sign test stays valid as a test of outcome rates (under no effect the two draws of
  a pair are exchangeable); per-pair causality and the parting test cannot be read on this configuration. The arm's effect is read in
  rates: on LANTA A29 control's 18 stuck answers are 0 right, the arm's 20 looped answers (acted) 15 right; 12 of the acted pairs end
  right in both, so the arm's effect shows as losses that do not occur, while the 11 rule gains with no act are draws where control's
  path looped and the arm's did not. That test was run (the developer approved it
  2026-12-16; specs `a4-aa-batch`, `a4-aa-fresh`, `a4-aa-serial`, the criterion committed before any run in the replication README,
  "Engine repeat: batch or prompt cache"; read with `scripts/lanta/aa_compare.py` on the token ids): the cause above. The run with
  `cache_prompt` off was skipped (tir4b sends `cache_prompt=True` in every request and the request overrides the server's default), so
  the prompt cache is not told apart from the batch makeup inside one answer's own history; what the serial result shows is that with
  one answer at a time from a fresh server the engine repeats.
- **How not to repeat it:** before reading a per-pair cause, put the arm-against-reference parting beside an A/A of the same arm
  (`scripts/pc/aa_parting.py`); a gain with no act is a draw, not a silent act, unless a flag's counts say otherwise; check every flag that
  changes the flow without an event (here `--guard-progress`) by its count. Extends PB-17 (path noise) and CM-15; on llama-server the
  noise floor of parting is the engine's, not the arm's. Two token-identical answers have no parting point: count them apart and leave
  them out of the median and of "acts at or before the parting point" (MR-77, MR-78; `part()` in `replicate_parting.py`, `bed4_parting.py`).
- **Applied to a stop (2026-12-16, read rules addendum A8, before any fork answer of fresh-1211):** a right answer of the reference
  turned wrong in the ban arm stops PY4f only when the ban arm's answer carries a ban step (a `code ban` event); one with none is a draw,
  listed in read-ban's `right_to_wrong_no_ban_step` and counted in the sign test (`py4d_fork.turned_wrong_split`). An answer with no record
  stays on the stop side until its ban trace is read.
- **Applied to a stop, the anchor pair (2026-12-16, read rules addendum A9, before any `py4fta` answer of `fresh-1211`):** `read-pair` compares `py4fta` (a later job) with `py4fal` (another job), so a right answer of `py4fal` turned wrong in `py4fta` is two draws unless the `py4fta` answer carries an anchor act. It stops adopting the anchor only with an anchor act, an `answer rewind` or `answer close` event whose `before_last_mark` is true (the answer-turn read's window started before a `</think>` the model wrote), or when the act cannot be told (the field absent, no record after `-r3`, a key not among the arm's records, a `stuck` finish after an answer close); any other loss is listed by id in `right_to_wrong_no_anchor_act` (keys `rule`, `reader`, `rule, length wrong`, `reader, length wrong`) and counted in the sign test as usual, with A6's counter as written kept beside it (`right_to_wrong_as_written`). Not shown: a read the anchored window would make fire that `py4fal`'s shorter window would not leaves no event, so such a loss is listed as a draw; the channel path's writing of the field was read from the code at `8e0d7d1`, not run ([`py4f-fresh-read-rules.json`](../../results/modules-1205/py4f-fresh-read-rules.json), `addenda[8]`).
- **An A/A inside a paired round (SE5, 2026-12-18; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`;
  [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json), `noise_floor_identical_extract`):** pairs whose
  steered text is the same string in both arms (same prefix, seed and text) are an A/A inside the round. On `passage` they part as often as the
  pairs whose text differs (24 identical pairs, rule 2 vs 4, reader 4 vs 2, against 80 differing, rule 14 vs 13; one pair in four
  either way); `subject_relation` 22 identical, rule 1 vs 1, reader 2 vs 1, against 54 differing, rule 7 vs 4, reader 7 vs 2, with
  no reading attached. Tokens: the form
  arm spent less on identical text by a like share (`passage` -10 % identical, -18 % differing; `subject_relation` -26 %, -29 %), so
  a token gap there is not the form's effect (each form ran on its own server start). Where two arms can steer the same text, count
  those pairs apart as the round's own noise floor beside the headline.

### PB-49 A Linux box spawns with its own PATH: a user-built bwrap or a non-system python is not used, and LANTA's system python is 3.6
- **Case:** the Linux box (`_PosixBox`) calls `subprocess.Popen` with its own `env=`, whose PATH is `/usr/local/bin:/usr/bin:/bin`, and
  Popen searches a bare name on that PATH, not the job's. So (a) a bwrap built by the user and put first on the job's PATH passes
  `BubblewrapBackend.available()` (`shutil.which` on the job's PATH) and then fails to spawn with file-not-found; (b) `python` in the
  box is the system's (`/usr` bound read-only), not the interpreter of the PC's box.
- **Evidence (2026-12-16, read from the code and hermetic tests on the PC; nothing run on LANTA; probe job 6811796, run by the master
  agent):** LANTA has no `bwrap`, `/usr/bin/python3` is 3.6.15, `unshare -U true` rc 0 (kernel 6.4.0, SLES 15-SP7:
  `results/lanta/login-survey-2026-12-15.md`). The PC's AppContainer box runs a copy of the CPython that opens it (`build_runtime` copies
  `sys.base_prefix`): 3.11.9 (`requirements-lanta.txt`: "pip list on the developer's PC, 2026-12-15, Python 3.11.9"); the Q3 stamps hold
  no python field. Under 3.6 code_check's values would differ from the PC's: a program with 3.8+ syntax passes the host's (3.11) check
  and raises `SyntaxError` in the box, and py1_oracle's `steps` are not comparable; the gate's own fixture (`s[n:] + s[:n]`) likely gives
  the same value (read, not run).
- **Cause:** the Linux box was written for the Colab VM, where bwrap and the system python were the ones wanted, so it never had to
  choose its executables.
- **Fix or status:** fixed test-first (`tools/test_box_python.py`, `tools/test_lanta_gate.py`): `bwrap_argv` passes bwrap by its
  absolute path; `MIP_BOX_PYTHON` names the box's interpreter (absolute only, never a fallback to the system's), its prefix bound
  read-only; `scripts/lanta/build-bwrap.sh` builds bubblewrap 0.13.1 (the sha256 an argument), `setup.sh boxpy` a 3.11.9 prefix with the
  PC box's packages; `integration-gate.sbatch` probes with `--want-python 3.11.9` and records bwrap and python in the stamp's `lanta`.
  Open: a frozen tree from before this commit cannot use it (the gate imports the tree's own `isolation.py`), so a new frozen tree was
  needed (`bb7e4c9`, below; [plan](../../results/lanta/q3-gate-plan.md)).
- **Live, the process cap (2026-12-16, Q3 gate box smoke, job 6811990, tree c506a76, compute-limited · LANTA A100 node):** the probe at
  job start passed (bubblewrap 0.13.1, python 3.11.9, the user's tasks on the node 4); then set `code-check-ban-read-antiloop` failed with
  `IsolationError: bwrap did not start: b'bwrap: Creating new namespace failed: Resource temporarily unavailable\n'`. Cause, read in the
  Linux v6.4 source (upstream, not SLES's 6.4.0 build): `_limits` set `RLIMIT_NPROC` 32 on bwrap itself, before its `clone(CLONE_NEWUSER)`.
  `create_user_ns` (kernel/user_namespace.c) gives the new namespace a parent-level NPROC max equal to the creator's rlimit
  (`enforced_nproc_rlimit`), and `copy_process` (kernel/fork.c) runs `is_rlimit_overlimit` (kernel/ucount.c), which walks up from the
  child's (namespace, uid) count to the user's count in the initial namespace and compares it with that max. So the user's every task,
  threads included (the gate's own processes), was checked against 32: EAGAIN once past it. "Past 32" is inferred (the probe saw 4).
  **Fixed test-first** (`tools/test_box_python.py`, `ProcessCap`): bwrap is spawned with no process cap (the other rlimits stay on it);
  the box's first process is `NPROC_LAUNCHER` (`python -I -S -c`, the box's python, else the system's python3) which sets
  `RLIMIT_NPROC` 32 (soft = hard, never above the hard limit) inside the namespaces and execs the target by a PATH search, as bwrap's
  execvp did. There the check's first level is the box namespace's own count, so the cap counts only the box's tasks (bwrap's pid 1
  among them, so a program has about 30); a nested user namespace is still charged upward to it. The none backend and the Windows
  AppContainer are unchanged. The smoke rerun and the gate were then run (the next bullet); a fork loop in
  the box that stops near 32 while the gate's other tasks do not count is still owed.
- **Status, later the same day (read from `results/lanta/rehearsal-2026-12-16/README.md`; the Q3 gate has no model output, LANTA CPU side):**
  the new frozen tree is `bb7e4c9` (this change, BanCache, the free_port fix). The EAGAIN was fixed by setting `RLIMIT_NPROC` inside the
  box (in `bb7e4c9`) and **the smoke then passed (job 6812054)**. **The full Q3 gate passed on LANTA: job 6812084, 81 flag sets, walled box
  (bubblewrap 0.13.1, box python 3.11.9), stamp `results/modules-1201/q3-stamp-bb7e4c9.json`.** The unit suite at `bb7e4c9` (job 6812083)
  failed only in `build-bwrap.sh`'s hex-range locale test (a frontend build script); `8e0d7d1` fixes it and the suite there is rc 0
  (job 6812169). **Still owed:** a live probe that the 32-process cap holds inside the box. The fork rounds read box values from the bank
  and never start the box, so this gate does not cover them.
- **How not to repeat it:** a box passes its executables by absolute path, never through anyone's PATH, and the box's probe runs a
  program and checks the version it got against the one wanted, not only which backend exists (CM-12). A per-box limit is applied
  inside the box's own namespace: an rlimit set on the wall's launcher is the launcher's, counted against everything its user runs.

### PB-50 A retrieved steer marked and queued but not applied ("no plan in time"): 3 of 49 on LANTA; on the PC 55 of 55 applied on SE3's check side, 1 per form not applied in SE5's fork round
- **Case:** a stream detector marks a moment and queues a steer (here SE3 (a): a step back before the guessed name and a retrieved fact
  steered in the model's voice), and the event is recorded with `applied` False and the reason `no plan in time`: the steer did not
  act and the answer went on as the model's own. It is not PB-47 (reason `no plan: the service made none`: a plan never made). The
  candidate class is the one Q11 of the [modules plan](../plans/2026-12-02-modules-master-plan.md) names (steers lost to the shim's 50 ms
  wait, PB-13); that the plan arrived after the wait is the reason's wording, not something read here.
- **Evidence (2026-12-16; 4B NVFP4 W4A8 · llama.cpp · LANTA A100; the A10 replication, job 6811991, client tree 859c79c,
  rows `rows-se3check-own`, 37 q x 2 seeds = 74 arm answers; read by `scripts/pc/se3_check_read.py`, counts and ids only;
  [record](../../results/lanta/replication-2026-12-16/README.md#result-a10-search-se3-check-side-own-article-tier-2026-12-16),
  [`a10-se3chk-check-read.json`](../../results/lanta/replication-2026-12-16/a10-se3chk-check-read.json)):** 49 of 74 arm answers carry a
  `retrieved` steer (the PC's run of the same rows and spec: 55 of 74); 49 of 49 equal the oracle line and hold a gold alias (0 wrong
  atoms); 46 were applied and **3 were not (`no plan in time`), all three rule-wrong**. The PC applied 55 of 55
  ([`se3-check-oracle.json`](../../results/modules-1201/se3-check-oracle.json); 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER).
  The 3 of 49 here and the 3 of 49 of Q11 (the PC's fresh-1211 stage-1 code outputs, PB-47) are different sets.
  **On the PC too (2026-12-18, SE5's fork round; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`;
  [`se5-read-se5.json`](../../results/modules-1205/se5-read-se5.json) `stop_wrong_atom.not_applied`):** one `no plan in time` per
  form: `passage` 103 of 104 applied (popqa-6205548#1/1 not), `subject_relation` 75 of 76 (popqa-1693517#1/1 not); `fact_line`'s
  reference side applied 104 of 104 and 76 of 76 on those pairs. So the PC is not free of it; both answers stayed in their pairs.
- **Cause:** NOT FOUND; the timing is open. The event says the plan was late, not why. Not read: the time from each ask to its plan for the
  three answers. Candidates, not tested: the service lagging the shim under the job's load, LANTA's CPU or Python being slower than the
  PC's, the shim's 50 ms wait (PB-13) being short for a step that runs there at this speed. Nothing read says the fault is LANTA's, the
  mechanism's or the wait's.
- **Fix or status:** open, no fix. The replication's verdict (replicated: rule 11 vs 1, reader 10 vs 0) was read with the three inside
  it. An unapplied steer is a steer that did not act, and under PB-48 a pair cannot say what it would have done. Next, from Q11: read the
  three by the channel's timing (counts and times only).
- **How not to repeat it:** a replication in another environment reports the applied count beside the lead, with the reason of every
  unapplied steer (the lead can pass while an act was missed); a reason that names lateness is read against the shim's wait and the
  environment's CPU before the environment or the mechanism is blamed or cleared.

### PB-51 The runaway under the ban: an armed answer that keeps writing after ban steps until the context window ends it
- **Case:** after `</think>` the ban withholds the tokens of a value proved false at the reply's answer slot. An armed answer can then go on writing, each time another value proved false with the ban acting again, and not finish before the 262,144-token window: finish `length`. It is counted wrong (A7), and while it runs it is the only answer in flight in its shard and fills the pool.
- **Evidence (2026-12-16; 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); the `py4fal` fork stage of `fresh-1211`, room bank, 69 forks, 49 q; [record](../../results/lanta/fresh1211-fork-2026-12-16/README.md); ids and counts only):** two answers of the ban arm, `py4fgen-320#1` and `py4fgen-337#3` (2 q), both armed, both wrong, finish `length`; ban steps 6,800 and 1,416; continuation tokens 252,938 and 244,068, together 497,006 of the arm's 628,388 (the reference's whole is 19,951). Each was the only key in flight at every KV line of its shard (jobs 6814118 and 6814117; slots at 208,821 and 177,745 tokens; 8 `kv retry` lines each), which is what failed `pass-check`'s KV condition there (not dead, no rerun owed under A7). Beside them, development rows: the two answers of the tc2 smoke that rewrote `</think>` 48 and 66 times ended wrong (modules plan, Next up item 1). That is 4 answers on 3 questions.
- **Reach note (2026-12-16, the `py4fta` pair of the same stage, 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); [record](../../results/lanta/fresh1211-fork-2026-12-16/README.md); ids and counts only):** `py4fta` (`py4fal` + `--turn-anchor`) answered both runaway forks, `py4fgen-320#1` and `py4fgen-337#3`, at finish `stop` (4,027 and 3,418 continuation tokens; 84 and 15 ban steps; no anchor act), and had no runaway on the room bank (115,481 continuation tokens against `py4fal`'s 628,388). A different draw of the same fork (PB-48), not the anchor's doing: a reach note for PY4f-rw, not a gain, and it does not say what the model writes between ban steps.
- **Final-half note (2026-12-17, the `py4fal` fork stage of `fresh-1211`'s final half, same label; [record](../../results/lanta/fresh1211-final-2026-12-17/README.md); job states and counts only, no answer read):** a KV-pool livelock killed one fork job (room shard c02, job 6815944): 533 `kv retry` lines, the livelock watcher stopped tir4b (exit 137) after the pool stayed full 2,700 s with no answer finishing; no OOM. Which answer held the pool is not read, so whether it was a runaway of this kind is open. Handled by A5 rule d as pinned: only `py4fal`'s 3 hit keys rerun (job 6816993, `-r2`, `--live 4`).
- **Cause:** NOT FOUND. What the model writes between the ban steps of these answers is unread, and so is why the ban leaves no way out for it.
- **Fix or status:** open, no mechanism; backlog row PY4f-rw of the [modules plan](../plans/2026-12-02-modules-master-plan.md), gate to be set. It did not stop PY4f: the headline counts a `length` runaway wrong, so the lead 26 vs 1 does not rest on it.
- **How not to repeat it:** report runaway answers apart in every token total (here 497,006 of 628,388) and count a `length` answer wrong in the headline; read what the model writes between ban steps before proposing an act on it. Neighbours: CM-07 (an act repeated after the model rejects it), PB-37 (the reply that escapes the closers).

### PB-52 A box value that is a dict or set is never armed by the ban, but read-ban's false_ended test has no such exemption
- **Case:** `--code-ban` never arms an answer whose box value is a dict or a set (tir4b `_code_ban_build` exempts that type), while read-ban's `false_ended` test has no such exemption, so such answers land in `false_ended_no_ban_hit` although the ban could not have acted on them.
- **Evidence (2026-12-17; 4B NVFP4 W4A8 · llama.cpp+MIP · LANTA A100 (PC text to cut); `fresh-1211` arm half, question 202, room bank `bank-room-c00`, both arms; [record](../../results/lanta/fresh1211-fork-2026-12-16/A5-LEFTOVERS.md), commit 6015642; ids and counts only):** `202#0` and `202#1`: 1 ask, armed false, why `not_asked`, 0 ban steps, finish `stop`.
- **Cause:** the exemption lives in the ban's build step and the reading side does not know it.
- **Fix or status:** a reach note for the ban, not a miss. Open: read-ban should list these answers apart (for example `not_armed_box_type`), not under `false_ended_no_ban_hit`.
- **How not to repeat it:** an exemption in a mechanism's build step is mirrored in the reader that counts its misses, so a reach limit is not read as a miss. Neighbour: PB-51 (the ban's reach).

### PB-53 A reader that checks the source line, not the steered text: the stop on a wrong atom cannot fire for a new form
- **Case:** a mechanism gains new forms of what it steers (SE5: `passage`, `subject_relation` beside `fact_line`), while the reader that checks every steered atom against the gold still reads the line the old form steered, so the new forms' extracts are never checked and "a wrong atom stops the form" cannot fire.
- **Evidence (2026-12-17; code read, CPU, no run):** the steered value is the form's line (`tools/igc/fork_probe.py:306`, `tools/igc/search_steer.py:384-399`); the fork reader checks the oracle line `o['fact']` (`scripts/pc/se3_fork_read.py:141-147`), which holds a gold alias by the oracle's construction, so it reads `exact` for every form and `steered_text_is_oracle_line` (line 144) reads 0 for the two new forms; the live reader checks the steered `value` (`scripts/pc/se3_check_read.py:114-116`). Ruling 17's mechanical stale-store check (subject id and property) is built for no form (DK1 holds sentences only).
- **Cause:** the fork reader was written when the steered text and the oracle line were the same string.
- **Fix or status:** SE5's criterion ([`se5-criterion.json`](../../results/modules-1205/se5-criterion.json)) stated the stop as not able to fire until the fork reader checks the steered value.
  **Fixed for SE5's read (2026-12-18):** `se5_fork_read.wrong_atoms` checks each `steered value` event's own value (the form's line) for a gold alias as a whole-token run, so the stop can fire; on the SE5 round `passage` 104 / 104 and `subject_relation` 76 / 76 hold one, `STOP_wrong_atom` empty on both (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`; [`se5-read-se5.json`](../../results/modules-1205/se5-read-se5.json), [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json)).
- **How not to repeat it:** a check of what was steered reads the steered event's own value, never the source it was cut from. Neighbours: CM-16 (every steered extract checked again), PB-52 (a reader that does not mirror the mechanism).

### PB-54 The API reader left a finished record without a verdict, and the read still said the reader was complete
- **Case:** the API reader (`tools/igc/answer_check.py`) is run over a round's finished records and the read joins its verdicts to the pairs; one finished record gets no verdict entry, and the read reports the reader complete while it counts that answer under the form's "no verdict, counted wrong".
- **Evidence (2026-12-18; SE5 round, tag `se5`; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`; [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json), `reader_fix`; ids and counts only):** `passage` popqa-1121512#1, sample 1: a finished record (3,921 characters, `</think>` present) with no verdict after the first `answer_check` pass. The master agent's read of that first pass showed `reader_complete` true beside the record listed in `form_no_verdict_counted_wrong`. `answer_check` was rerun on the PC (it reuses `verdicts.json`) and gave it one (104 verdicts); the read rerun moved `passage`'s reader from 15 vs 11 (lead 4, p 0.279) to 16 vs 11 (lead 5, p 0.221), with `form_no_verdict_counted_wrong` empty ([`se5-read-se5.json`](../../results/modules-1205/se5-read-se5.json)). The verdict did not change the outcome (no pass either way).
- **Cause:** NOT FOUND. Why the first pass left that record out is not read; by what it showed, the read's completeness flag did not cover form-side answers left without a verdict (inferred from the two fields side by side, the code not read here).
- **What the code says (`tools/igc/answer_check.py`, read 2026-12-18, nothing run):** the script has no exit code of its own. Exit 1 comes from Python itself: either `SystemExit` with a message when the env file lacks `ANSWER_CHECK_BASE_URL`, `_API_KEY` or `_MODEL` (raised before any reading, so it cannot be the rerun that filled the verdict), or an uncaught exception. Verdicts are written to `verdicts.json` one by one as they arrive (`read_all`), before `records.json` is read again, `triage.json` written and the non-agreed rows printed; so an exception in that last part (a record file met half written, a row the triage cannot take, a print the console's encoding cannot take) ends with exit 1 while the verdicts it got stay saved. Which one ended the rerun is not read here (its log not opened). The code also shows a candidate for the first pass's gap: `read_one` gives up after 4 tries on a network or parse error or an unparsed reply, prints only the id and the error type, and returns no verdict, and the run still ends 0; a rerun asks again for every key `verdicts.json` lacks.
- **Fix or status:** the gap filled by a rerun of `answer_check` (it exited 1, and the missing verdict was saved, as the code above allows) and the read rerun; the flag itself is open.
- **How not to repeat it:** before a read is believed, compare the count of verdicts with the count of finished records on each side, and treat any answer in a "no verdict" list as an incomplete reader whatever the completeness flag says; rerun the reader before the read, so a finished answer is never counted wrong for want of a verdict. Neighbours: PB-19 (a scorer that reads otherwise than meant), PB-44 (a finished answer with no record).

### PB-55 A word-overlap lead taken as a stop verdict without its base rate
- **Case:** a stop rule asks whether a right answer turned wrong because of what was steered (the wrong value stands in the steered text and not in the reference's). A cheap proxy marks pairs where some word of the reply also stands in the arm's steered text and not in the reference's; the pairs it marks are written as stops, though the proxy was never measured on the pairs that did not turn wrong.
- **Evidence (2026-12-18; SE5 round, tag `se5`; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`; [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json) `stop_right_to_wrong_by_steer`; counts and ids only):** the word-level lead (`se5_fork_read.narrow`, whose docstring calls it "a lead for the read of the wide list, not a verdict") named 3 `passage` pairs and 1 `subject_relation` pair; 3 were written as stops (`passage` popqa-5913311#0/1, simpleqa-1258#0/1; `subject_relation` popqa-1787935#1/0) and recorded so in commits ab11a42 and 299e589. The recheck (`recheck_2026_12_18`) measured the lead's base rate on the pairs whose extracts differ, by the reader: `passage` right -> wrong 2 / 9, wrong -> right 5 / 12, both right 11 / 16, both wrong 11 / 42; `subject_relation` 1 / 2, 1 / 7, 3 / 7, 6 / 38, so it fires at least as often where the form did not hurt. At value level (the reply's committed answer words, less the question's and the gold's), the words only in the form's extract were 2 of 26, 2 of 31, 6 of 10 and 2 of 10, `all_in_form_value` false on all four: no committed answer stands in the extract. The stops were withdrawn; both forms `no_pass` (ERRATA MR-80).
- **Cause:** the proxy's own docstring said it was a lead; the first read used its marks as the verdict and did not count how often it fires on pairs that did not turn wrong.
- **Fix or status:** withdrawn in the docs (plan SE5 row and Next up item 4, IV-S1, PB-25, INDEX and benchmarks `[^se5]`); SE5 closes as `no_pass` with `fact_line` kept, as the criterion's "none passing" follow-up says.
- **How not to repeat it:** before a proxy's mark becomes a stop, measure the proxy on every outcome class of the pairs (right -> wrong, wrong -> right, both right, both wrong) and check the criterion's own condition at value level (the committed answer, not any shared word). A proxy that fires as often where nothing went wrong is no evidence of harm. Neighbours: PB-17 (path noise read as an act's effect), PB-48 (a pair is two draws), PB-53 (a reader that checks the wrong text).

---

## ภาษาไทย

# ปัญหาที่เจอ และวิธีไม่ให้เจอซ้ำ

หนึ่ง entry ต่อหนึ่งปัญหา ครบทุก module และ harness แต่ละ entry บอก: **กรณี** เขียนโดยไม่อ้างถ้อยคำของชุดหรือ id ของแถว (ตามที่
[failures.md](../failures.md#how-a-pattern-is-fixed-the-situation-not-the-test-set) กำหนด); **หลักฐาน** พร้อมจำนวนโจทย์และ build label;
**สาเหตุ**; **การแก้หรือสถานะ**; และ**วิธีไม่ให้ซ้ำ** รายละเอียดอยู่ในแถวของ [failures.md](../failures.md) (id P, L, D, I, C, S, T, M) และ
[ERRATA](../ERRATA.md) (id MR, MS, XS) ซึ่ง entry เหล่านี้อ้างถึง PB-01 คือบทเรียนที่ทำให้มีโฟลเดอร์นี้

### PB-01 ค่าที่ steer หลังจาก model เขียนห่วงโซ่ผิดของตัวเองจบแล้ว ถูก model ย้อนกลับ (บทเรียนหลัก)
- **กรณี:** model คิดทีละขั้นเองจนได้ค่าผิด แล้ว software ค่อยใส่หรือ steer ค่าที่ถูกตอนท้าย (บรรทัด output การปิด ช่วงตอบ) หรือบอกว่าค่าเดิมผิด
  ห่วงโซ่ที่ผิดยังอยู่ใน context เหนือจุดแทรกแซง และ model กลับไปหาค่าที่ห่วงโซ่นั้นพาไป
- **หลักฐาน (Python mini-sandbox, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer):** PY4 (a) live, step back 23 จาก 29 (20 โจทย์) จบผิดทั้งที่ steer
  ค่าจาก box แล้ว; PY4 (b) fork, 31 จาก 42 คำตอบที่ไม่ถูก (18 โจทย์) กลับไปพูดค่าเดิม **เทียบ 32 จาก 46 (18 โจทย์) เมื่อไม่แทรกแซง**; PY4b V1
  คำตอบเขียนค่าเดิมก่อน steer 26 จาก 26 (13 โจทย์) ทั้งที่บรรทัดสุดท้ายของ thinking เป็นค่าจาก box; PY4d ส่งกลับแล้ว steer ค่าจาก box ได้ค่าผิดเดิม
  34 จาก 39 **เทียบ 25 จาก 32 เมื่อไม่แทรกแซง**; PY4 (b) live บน 20 โจทย์ P1 ถูก 0 จาก 9 คำตอบที่ถูกแตะ หลัง step back สูงสุด 14 ครั้ง (tree PRE-S21/S22
  ใช้บรรยายเท่านั้น) record: [interventions](interventions.md) IV-P2 ถึง IV-P5
- **หลักฐาน (MIP-Math รูปเดียวกัน หลายสัปดาห์ก่อน):** `--check-hand` แก้หลังบรรทัด: model ทำงานซ้ำหลังการแก้ทั้ง 22 ครั้ง ได้ 116 ต่อ base 121
  (failures I11, label "4B · L4" ตามต้นทาง); `--loop-value` ใส่ค่าแน่นอนก่อนปิด: ค่าถูก 12 จาก 20 ครั้ง แต่ถูกรับ 0 จาก 2 แถวการหาร model เริ่มหารยาวใหม่
  (**4B bf16 · vLLM · A100**, P14); settle line `Checked exactly: ... holds.` ตามด้วย `Let me re-check ...` (I15); ค่าที่ print ออกมาถูกตรวจซ้ำ
  12,000 token (S12)
- **สิ่งที่ Math เก็บไว้ เทียบกัน:** ค่าตรงตำแหน่ง steer ตอนที่ model เขียน `=` แต่ละตัว ก่อนที่ค่าผิดจะเกิด (IV-M1, IV-M2) แต่ record แสดงได้แคบกว่า
  "model เชื่อค่าที่ใส่": บน trace ใหม่ (replay offline) ค่าของ software ถูก (ผิด 0 จาก 41,176) และตรงกับที่ model เหล่านั้นเขียนถัดไป (31,621 จาก 32,812)
  ซึ่งแสดงว่าค่าถูก ไม่ได้แสดงว่าถูกรับ (PB-11); แบบ live General Style รวมกับ closer ชนะ (215 ต่อ 161 จาก 240, **4B NVFP4 W4A8 · llama.cpp · PC layer**)
  อย่างเดียวแพ้ (197 ต่อ 209, **4B bf16 · vLLM · A100**, I10) การใส่ตรงตำแหน่งจึงยังไม่มีการวัด live แยกของตัวเองว่าแก้ได้ การปิดทันทีหลังค่าที่ steer ก็เคยล้มใน
  Math มาแล้ว: `--question-close` ถูกกลายเป็นผิด 3 จาก 20 คู่ งานย้ายไปอยู่ในคำตอบ (IV-M15) บน trace รอบ 9 token แรกของค่าที่ถูกเป็นตัวเลือกแรกของ model อยู่แล้ว 92.3 % ของ 300
  จุด (rank probe; AGENTS.md อ่านตัวเลขเดียวกันว่าการขยายตัวอ่านมี reach ต่ำ ทั้งสองการอ่านใช้ได้) ใน Search การแทรกแซงที่ผ่านก็มีรูปเดียวกัน คือ step
  back ก่อนที่ชื่อที่เดาจะถูกเขียน (IV-S1; เป็นการอ่าน)
- **การศึกษา stack (2026-12-06; CPU ใช้บรรยาย ไม่ใช่ ablation):** บน bed 4 (586 คู่ 293 โจทย์ คะแนน rule; **4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**) `stack` ถูกในจุดที่ control ไม่ถูก 80 คำตอบ: 79 (65 โจทย์) เป็นจุดที่ control ค้าง (stuck) และ 1 (1 โจทย์)
  จาก 8 (5 โจทย์) ที่ control ตอบจบแต่ผิด; `stack` ไม่เคยค้าง และทำให้คำตอบถูก 3 ตัว (3 โจทย์) กลายเป็นตอบจบแต่ผิด event ของ 80 ตัวนั้น
  แยกส่วนกันไม่ออก: มี closer หรือ step back 40 (34 โจทย์; มีใน 200 จากคำตอบ `stack` ทั้งหมด 586) มี steer ที่จำเป็น (token แรกไม่ใช่ top-1 ของ model) 64 (56 โจทย์; มีใน 490 จาก 586) ไม่มีทั้งสองอย่าง
  7 (6 โจทย์) ผลดีที่มีบันทึกจึงอยู่ที่คำตอบที่ control ค้าง ส่วนที่ว่า closer เป็นตัวทำนั้นเป็นการอ่านที่ ablation สนับสนุน (การใส่ค่าอย่างเดียวแพ้,
  I10, build อื่น) ไม่ใช่สิ่งที่ตารางนี้แสดง; ค่าตรงตำแหน่งแก้คำตอบที่ตอบจบแต่ผิดได้หรือไม่ ยังไม่มีหลักฐานทั้งสองทาง (8 คำตอบ 5 โจทย์) PY4e เปิด
  closer อยู่แล้ว (ค้าง 0 จาก 408, `py4e-final-fp.json`) ช่องของมันจึงเป็นคำตอบที่ตอบจบแต่ผิดเท่านั้น (73 คำตอบ 50 โจทย์) การยกการใส่ `=` ของ General Style
  มาใช้กับข้อความโปรแกรมของ PY4 ตามที่เป็นอยู่ ไม่ผ่าน gate ของ simulation: การแทรกแซงครั้งแรกตกที่ค่าที่ model ไม่ได้เขียน ในคำตอบถูก 34 ตัว
  (29 โจทย์) และคำตอบผิด 21 ตัว (19 โจทย์); subagent ที่ศึกษารายงานว่า เมื่อเทียบกับ trace ของโปรแกรม อ่านผิดอย่างน้อย 11 คำตอบ (11 โจทย์)
  อ่าน `^` เป็นยกกำลังใน 1 โจทย์ (17 ครั้ง) และ reach ที่หรือก่อนบรรทัด trace ผิดบรรทัดแรก 3 คำตอบ (3 โจทย์) ไม่สร้าง PY5 ซึ่งเป็นรูปของ
  ค่าตรงตำแหน่งใน sandbox ไม่ผ่าน gate 1 ตามที่ตัวอ่านอ่านอยู่ตอนนี้ (PB-36) record: [`stack-study-bed4-crosstab.json`](../../results/modules-1205/stack-study-bed4-crosstab.json),
  [`stack-study-py4-replay-backtick.json`](../../results/modules-1205/stack-study-py4-replay-backtick.json) (แผน module PY4s)
- **คำตอบผิดของ stack เอง (2026-12-06 อ่านข้อความที่เก็บไว้ซ้ำบน CPU เป็นการบรรยาย):** คำตอบ `stack` ที่ rule ให้ผิดใน cross-tab ของ bed 4 มี 18 คำตอบ (12 ข้อ; **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**) ในนี้ 8 คำตอบ (4 ข้อ) scorer ผิดเอง ส่วนอีก 10 คำตอบ มี 5 คำตอบ (4 ข้อ) ที่ค่าถูกของ software อยู่ใน context แล้วแต่ model ไม่ได้ใช้ต่อ คือคัดสตริงของโจทย์ใหม่ทับจำนวนตัวอักษรที่ MIP steer ไว้ถูก (2 คำตอบ 1 ข้อ) หรือปิด thinking หลังบรรทัดโจทย์ของ software แล้วทำค่าหายในคำตอบของตัวเอง (3 คำตอบ 3 ข้อ) ลำดับกลับกับกรณีข้างบน (ค่าถูกมาก่อน) จึงบันทึกไว้แค่ว่าค่าถูกใน context ไม่ถูกเก็บไว้ 5 คำตอบ ไม่ได้สรุปเป็นข้อทั่วไป record: [`stack-q10-wrong-classes.json`](../../results/modules-1205/stack-q10-wrong-classes.json) (paper 1 Q10)
- **สาเหตุ (เท่าที่วัดได้):** การย้อนกลับวัดแล้ว และการเทียบกันวัดแล้วทั้งสอง module แต่การ steer ที่ค่าผิดตัวแรกจะแก้ได้**ใน sandbox**หรือไม่ ยังไม่ได้วัด:
  PY4b V2 (raise ที่ตำแหน่ง output) ไม่เคยได้ทดสอบเพราะข้อจำกัดของ engine (PB-05) และ PY5 (ตรวจบรรทัด trace ตรงที่เขียน, IV-P7) ยังไม่สร้าง
  ตัวอ่านของมันทำงานบนคำตอบถูก 85 จาก 178 และเมื่ออ่านด้วยมือวันที่ 2026-12-06 ก็ไม่ผ่าน gate 1: ไม่มี claim ที่ผิดจริงเลยใน 51 ครั้งที่อ่าน (PB-36)
- **สถานะ:** PY4 (c) (software ตอบ) ยืนยันแล้ว; (a) และ (b) ไม่ผ่าน; PY4d ไม่ผ่าน; PY4e หยุดที่ final half; PY4f (`py4fal`) วัดแบบ live บน fresh-1211 แล้วผ่านทั้งสองครึ่ง ไม่มีเงื่อนไขหยุดทำงาน (arm half 2026-12-16, final half 2026-12-18, **4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut)**; แถว PY4f-1211 ในแผน, [`py4f-fresh1211-final-read.json`](../../results/modules-1205/py4f-fresh1211-final-read.json)); fresh set `fresh-1217` (A11) ยังไม่ได้รัน (แผน module)
- **วิธีไม่ให้ซ้ำ:** ใช้ของเดิมก่อน (CM-00): คำตอบของ Math ต่อปัญหานี้มีบันทึกอยู่แล้วก่อนออกแบบ PY4 ก่อนออกแบบการแทรกแซง ถามว่าค่าผิดตัวแรกของ model
  ถูกเขียนตรงไหน แล้วแทรกแซงตรงนั้น ก่อนที่ model จะต่อยอดจากมัน (CM-01)
  การแทรกแซงหลังห่วงโซ่จบ (การแก้ ค่าก่อนปิด บรรทัดบอกด้านที่ผิด การส่งกลับ) ต้องวัดเทียบกับ reference ที่ไม่แทรกแซงในจุดเดียวกัน ไม่ใช่เทียบกับความว่าง
  ตามบันทึก มันย้อนกลับบ่อยพอ ๆ กับไม่แทรกแซงเลย
- **งานตีพิมพ์ที่เกี่ยวข้อง:** 2305.13534, 2604.08281, 2505.13143, 2608.14588, 2511.09980 (งานที่แย้ง: 2508.05282) และ Answer Engineering
  (2606.21121) ซึ่งเป็นหลักฐานอิสระนอกคณิตศาสตร์: "the model repeatedly returns to premature SSNHL commitment despite successive rewrites"
  ส่วนเรื่องว่า model รับค่าที่ใส่หรือย้อนกลับ งานยังแบ่งเป็นสองฝั่ง model รับผลคำนวณที่ถูกแก้แล้วยื่นให้ใน prompt ไปใช้ (2503.19326) แต่ความผิดเลขคณิตที่แทรกใน
  thinking model แก้กลับได้ตอนตอบ (2603.16331, 2506.15894) และไม่มีงานไหนใส่ค่าที่ถูก ([references](references.th.md))

### PB-02 ข้อความในเสียงของ software เรียกการตรวจที่มันตั้งใจจะกัน
- **กรณี:** หมายเหตุบนค่า ประโยคว่าค่านี้แน่นอน system line ที่ชี้นำ block ที่บังคับเปิดด้วยประโยค
- **หลักฐาน:** ` (exact)`: คำ re-check 41 -> 65 % และ 35 -> 57 % (**4B bf16 · HF transformers · A100**, I1); ประโยคตายตัว +27-35 จุด; system hint ถูกลอกไปใน
  loop ใหม่ (ประโยค re-check 290 -> 333, Gyro-M, I6); line hint ทำให้เสีย 5 แถวบน MMLU-Pro (S11)
- **สาเหตุ:** model อ่านข้อกล่าวอ้างจากภายนอกเป็นสิ่งที่ต้องตรวจ
- **การแก้:** ค่าอย่างเดียว (`--inline-plain`); กฎเรื่องเสียงและ "ไม่มี hint เลย" (กฎ 3b, 3c, ผู้พัฒนา 2026-11-26)
- **วิธีไม่ให้ซ้ำ:** ข้อความตายตัวทุกอันที่กลไกใส่ได้ ต้องอยู่ในรายการพร้อม test ตามกฎเรื่องเสียง ใช้บุรุษที่หนึ่งหรือคณิตศาสตร์ล้วนเท่านั้น (CM-04)
- **งานตีพิมพ์ที่เกี่ยวข้อง:** มีหลักฐานสนับสนุนบางส่วน แต่ละชิ้นมีข้อแม้ ([references](references.th.md)) 2611.08811 พบว่าข้อความในสไตล์การคิดของ
  model เป้าหมายได้ผล ขณะที่เสียงของผู้ใช้ไม่เคยได้ผลเลย แต่ใส่ทาง input ไม่ได้ใส่ใน thinking วัดการทำตาม ไม่ได้วัดการตรวจซ้ำ และผลขึ้นกับ model;
  2606.12747 พบว่าสไตล์ที่ไม่เข้ากันทำให้ model ชี้ว่าเป็นข้อความแทรก (ใน turn ของ assistant บน frontier model); 2510.27484 พบว่าการแก้แบบ
  off-policy ให้ผลน้อยและไม่นิ่ง; 2603.04582 พบว่า model ตัดสินสิ่งที่บอกว่าเป็นของตัวเองเบามือกว่า (งาน monitoring) ส่วนงานที่ชี้อีกทางคือ
  2602.07470 ที่ความสงสัยซึ่งการแทรกแซงกระตุ้นช่วยให้ model ฟื้น แต่ใน MIP ค่าที่ใส่ถูกอยู่แล้ว ความสงสัยจึงเป็นต้นทุน และ 2606.22085 ที่
  model แทบจับไม่ได้ว่า chain of thought ถูกแก้ ผลของเสียงจึงไม่ได้มาทางการจับได้ ยังไม่เจองานที่เทียบสองเสียงด้วยเนื้อหาที่ถูกชุดเดียวกันใน thinking

### PB-03 ถ้อยคำไม่ทำให้ loop สงสัยจบ
- **กรณี:** model ตรวจค่าที่หาได้แล้วซ้ำ แล้วมีบรรทัดบอกว่าค่านั้นถูก
- **หลักฐาน:** settle line อย่างเดียว 7 จาก 49, settle แล้วปิด 32, ปิดอย่างเดียว 31 (**4B NVFP4 W4A8 · llama.cpp · PC layer**, settle probe);
  ตัวอย่างแรก 6 ต่อ 26 จาก 38; nudge `Wait, let me rethink...` ทำงานบนคำตอบถูก 18 ข้อ จึงทิ้งไป; ThinkBrake ไม่เคยทำงาน (I16)
- **การแก้:** บรรทัดต้องไปพร้อมการปิด ไม่ใช่แทนที่ (แผน math L9, L10 ยกเลิก)
- **วิธีไม่ให้ซ้ำ:** จบ loop ด้วยการกระทำ (ปิด ตัด ban) ไม่ใช่ด้วยคำพูด

### PB-04 closer ตัวเดียวสำหรับทุก loop และการปิดที่เร็วเกินไป
- **กรณี:** loop ต่างกันตามสิ่งที่ model ทำซ้ำ (สมการที่จริงอยู่แล้ว การอ่านโจทย์ การเลือกรูปแบบ การหาตัวประกอบ token ซ้ำ ความขัดแย้ง) ใช้ closer
  ตัวเดียวกับทุกแบบจะปิดบางอันเร็วไปและใส่ box เป็นขั้นที่ยังไม่จบ
- **หลักฐาน:** การปิด 69 ครั้งของรอบ 9 แยกชนิด (LA-LF, failures); ปิดเร็วไป (L7): 25 คำตอบ เสีย 3; P12 ใส่ box เป็นองค์ประกอบของ cross product
  tool livelock ข้าม turn การปิด thinking จึงไม่จบมัน (IV-A7)
- **การแก้:** loop แต่ละชนิดจัดการของมันเอง (ผู้พัฒนา 2026-11-10); answer rewind สำหรับ loop ในคำตอบ; ตัวอ่าน livelock สำหรับ call
- **วิธีไม่ให้ซ้ำ:** กฎ loop ใหม่ต้องบอกชนิดที่มันจัดการ และวัดแยกตามชนิด

### PB-05 raise ขยับได้เฉพาะ token ที่ sampler เก็บไว้แล้ว
- **กรณี:** raise plan เก็บตัวเลือกของ model ที่สะกดค่าได้ (top_k แล้ว top_p) ถ้า token ของค่าอยู่นอกนั้น plan ถูกปฏิเสธและปล่อย model ไป
- **หลักฐาน:** Math arm CS (2026-11-15): raise ที่ box ได้ 16 จาก 135, raise `</think>` ได้ 4 จาก 7,841; PY4b V2 (2026-12-03): raise plan สำเร็จ 1 จาก
  359 ถูกปฏิเสธตั้งแต่ขั้นแรก 152 การปฏิเสธที่อันดับ 2-8 ทั้ง 67 ครั้งอยู่นอก top_p 0.95 (ทั้งคู่ **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**;
  [`py4b-variants-fork.json`](../../results/modules-1201/py4b-variants-fork.json))
- **สาเหตุ:** raise ของ shim ทำงานภายในการตัดของ sampler (`mip-channel.patch`) เป็นข้อจำกัดของ engine ไม่ใช่คุณสมบัติของ model `logit_bias` ของ request
  ถูกใช้ก่อน top_k / top_p ใน llama.cpp ดังนั้น ban (หรือ bias) ตรงนั้นไม่มีข้อจำกัดนี้ (PY4e)
- **วิธีไม่ให้ซ้ำ:** พลาดแบบเดียวกันสองครั้ง ห่างกัน 18 วัน (2026-11-15 และ 2026-12-03) ในสอง module (CM-05) ก่อนใช้ raise เป็น arm ให้อ่านอันดับและมวล top_p ที่ตำแหน่งนั้นจาก
  `tokprob` ก่อน หรือใช้ force หรือ logit bias

### PB-06 ขอบเขตของ ban (หรือตัวอ่าน) แคบกว่าที่ scorer อ่าน
- **กรณี:** การแทรกแซงไล่วิธีสะกดของค่า แต่ scorer อ่านค่าที่เท่ากันได้จากรูปมากกว่าที่การแทรกแซงรู้จัก
- **หลักฐาน:** fork stage ของ final half ใน PY4e: 2 คำตอบ (2 โจทย์) ปิดบนค่าที่พิสูจน์แล้วว่าผิด เขียนเป็น tuple ไม่มีวงเล็บใน `\boxed{}` ซึ่ง scorer อ่าน
  ด้วย `ast.literal_eval` แต่รายการของ ban ไม่มี เงื่อนไขหยุดทำงาน (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**,
  [`py4e-final-fork.json`](../../results/modules-1205/py4e-final-fork.json)) ก่อนหน้านั้น การยกเว้นฝั่งค่าจาก box พลาด 65 วิธีสะกดที่สร้างนอก
  `code_check` ก่อนรันใด ๆ (review จากภายนอก แก้แล้ว)
- **การแก้ / สถานะ:** PY4f สร้างแล้ว 2026-12-06 วัดแบบ live บน fresh-1211 แล้ว (`--code-ban-read`, IV-P10, แถว PY4f-1211 ในแผน module; **4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut)**): `py4fal` เทียบ `py4fal-ref` บน room bank, rule ที่นับคำตอบ `length` เป็นผิด 26 ต่อ 1 ใน arm half (138 คู่, 49 ข้อ; 16 ข้อต่อ 1 ข้อ) และ 31 ต่อ 4 ใน final half (204 คู่, 64 ข้อ; 16 ข้อต่อ 0) reader 22 ต่อ 1 และ 27 ต่อ 4 ผ่านเกณฑ์ทั้งสองครึ่ง ไม่มีเงื่อนไขหยุดทำงานบน bank ไหนเลย (ใน final half ไม่มี ban ค่าที่ไม่ได้พิสูจน์ว่าผิด และไม่มี token ที่ถูก ban ถูกเลือก; [`py4f-fresh1211-final-read.json`](../../results/modules-1205/py4f-fresh1211-final-read.json)); fresh set `fresh-1217` (A11) ยังไม่ได้รัน ขอบเขตของ ban มาจากการอ่านของ
  scorer เอง (`code_check.reach` เดินตามไวยากรณ์ของ `ast.literal_eval` และ `==` ของชุด) ไม่ใช่รายการวิธีสะกดอีกต่อไป replay บน reply ที่เก็บไว้จาก fork
  ของ PY4e: คำตอบที่ทำให้หยุดทั้งสองถูก ban ตั้งแต่ token แรกของช่องสุดท้าย ไม่มี ban ค่าจาก box เลยใน 18 โฟลเดอร์ ฝั่งค่าผิดอ่านได้ 'unknown' 118 step
  ใน 8 คำตอบ (6 ข้อ) ไม่มี miss และไม่มีคำตอบหลุด ส่วน answer close ที่เก็บไว้ 69 ครั้ง ไม่มีครั้งไหนจบบนค่าผิดที่ ban นี้ปล่อยผ่าน
  ([`py4f-unknown-and-cost.json`](../../results/modules-1205/py4f-unknown-and-cost.json), [`py4f-exposure.json`](../../results/modules-1205/py4f-exposure.json); record
  **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, replay บน CPU) ขอบเขตที่ประกาศไว้ซึ่งเป็นราคาของความแม่นตรง: ค่าผิดที่ยังอ่านไปทางค่าจาก box ได้
  (prefix ของฐาน, exponent, หางปัดเศษ) จะไม่ถูก ban และพอเขียนครบแล้วตัวจบก็ไม่ถูก ban ด้วย (1 ข้อใน bank ที่เก็บไว้ คือ py2gen-341 ไม่มี answer close)
  ช่องโหว่ที่รู้แล้ว บันทึกไว้แต่ไม่แก้: ในวงเล็บ ชิ้น string ที่ปิดแล้วตามด้วย comment ถูกอ่านเป็น 'off' ทั้งที่ `ast.literal_eval` ต่อ string ข้าม comment
  กับบรรทัดใหม่ได้ ยังไม่มี reply ที่เก็บไว้ใช้รูปนี้ กฎอ่านของชุดใหม่ ([`py4f-fresh-read-rules.json`](../../results/modules-1205/py4f-fresh-read-rules.json)) นับ reply แบบนี้แยกไว้
- **วิธีไม่ให้ซ้ำ:** สร้างขอบเขตของการแทรกแซงจากตัวอ่านเดียวกับที่ scorer ใช้ และทดสอบทั้งสองฝั่งกับวิธีสะกดที่สร้างนอกโค้ดที่กำลังทดสอบ (CM-08)
  ขอบเขตที่การอ่านแบบแม่นตรงเหลือไว้ และช่องโหว่ที่รู้แล้ว ต้องเขียนลงกฎอ่านก่อนรัน

### PB-07 record ที่ใช้โจทย์เป็น key ทั้งที่ควรใช้ fork
- **กรณี:** โจทย์ที่มีมากกว่าหนึ่ง fork (หรือ seed) ถูกอ่านด้วยข้อมูลของ fork สุดท้าย
- **หลักฐาน:** `read_ban` ใช้โจทย์เป็น key ของ bank จึงอ่าน 46 fork ของ 23 โจทย์ที่มีหลาย fork ด้วย step back ของ fork สุดท้าย; ยอดและรายการหยุดของ ban
  ออกมาเท่ากันทั้งสองแบบ (`py4e-final-fork.json` `read_ban_keying_defect`) แก้ใน `13b1fd2` โดยเขียน test ก่อน
- **วิธีไม่ให้ซ้ำ:** ใช้หน่วยของ record เองเป็น key (id, sample, fork) การค้นที่เจอสองแถวต่อหนึ่ง key ต้อง raise

### PB-08 state ที่ใช้ร่วมกันใน harness ผู้เขียนคนสุดท้ายชนะ
- **กรณี:** state หนึ่งชุดต่อ connection หรือต่อตัวอ่าน ที่ทุกคำตอบที่กำลังรันเขียนทับทั้งชุด; base ของ request อ่านตอนที่ตัวอ่านได้รับ ไม่ใช่ตอนที่ driver ส่ง
- **หลักฐาน:** S18: shim มี watch list เดียวต่อ connection; ภายใต้ `--tool-open bias` คำตอบล่าสุดเขียนทับของคนอื่น bias จึงเสนอ 0 (gate
  `tool-open-bias`, #31); S19: `open` ที่มาช้านับ request ซ้ำสองครั้ง (26 != 13 ตอนเครื่องหนัก)
- **การแก้:** ใช้ union ของ id ของทุกคำตอบ (`6e212fe`); เก็บ base ตอน `register` บน thread ของ driver
- **วิธีไม่ให้ซ้ำ:** integration gate รันสองแถวพร้อมกันที่ watch id ต่างกัน; test ถือ lock ไว้จนกว่า driver จะได้ reply

### PB-09 กฎที่ fit กับแถวที่หลาย agent replay ซ้ำ
- **กรณี:** งานหลายชิ้นแก้กันจนผ่านบนคำตอบที่เก็บไว้ชุดเดียวกัน คำตอบชุดนั้นจึงถูก fit ไปแล้ว
- **หลักฐาน:** pc9 156/160 ด้วยกฎที่ตั้งตอนอ่านแถวเดียวกัน base 114-121 (M18); 156 ของ arithmetic mode เป็นผลของแถวพัฒนา (ERRATA MR-42);
  ตัวอ่าน `stated` ของ PY4 fit บน PY3 และมีการปฏิเสธข้อหนึ่งที่เขียนจากคำตอบเดียว (S20)
- **การแก้:** hash split ที่กำหนดก่อนอ่าน (arm half, final half) ชุดใหม่ที่ไม่มีใครอ่าน ถ้อยคำที่กันไว้ กฎที่เขียนจากแถวไหนต้องวัดบนแถวที่ไม่ได้ใช้สร้าง
- **วิธีไม่ให้ซ้ำ:** ทุกรายงานต้องบอกว่าแถวไหนเป็นแถวพัฒนา การนำบน arm half เป็นแค่ตัวเลือกจนกว่า final half และชุดใหม่จะยืนยัน (bed 4:
  `--closing-line` + `--relation-put` นำบน arm half แต่ไม่ยืนยัน +6 / -6)

### PB-10 branch ที่ผ่านแยกกัน พังเมื่อรวมกัน
- **กรณี:** flag หรือเส้นทางโค้ดที่ merge แล้วเจอกันครั้งแรกใน live run
- **หลักฐาน:** smoke บน L4 exit 1 เพราะสอง flag มาเจอกัน (`AGENTS.md` หัวข้อ "Evidence before mechanisms"); ขั้น preflight ที่ถูกข้ามไม่นับว่าผ่าน
  และ block การรัน (`AGENTS.md`; มี `tools/test_preflight.py` เฝ้าไว้)
- **การแก้:** ตรวจ tree ที่ merge แล้วทั้งก้อนก่อน live run: unit suite ทั้งหมด parity และ preflight ทีละ flag ใหม่และทุกตัวพร้อมกัน; ใช้ tree ที่ freeze
  พร้อม stamp ต่อการรัน (`results/modules-1201/q3-stamp-*.json`)

### PB-11 "replay ผิด 0 ค่า" ถูกรายงานเป็นผลดี
- **กรณี:** replay บอกว่า software คำนวณถูก แต่บอกไม่ได้ว่า model จะเขียนอะไรหลังการแทรกแซง
- **หลักฐาน:** replay ของ `--exact-answer` "ผิด -> ถูก 16, ถูก -> ผิด 0" และการรันเฉพาะจุดของมันถูกถอน (ERRATA MR-35, MR-36); gate ของ channel ผ่าน
  แต่การเทียบแบบ live ไม่นำเกิน noise (IV-M2)
- **วิธีไม่ให้ซ้ำ:** สามคำถาม ห้ามรวมกัน: software ทำงานถูกไหม (ค่าถูก) จำเป็นต้องแทรกแซงไหม ช่วยไหม (fork test หรือ paired live run เท่านั้น)

### PB-12 bed ที่เป็นการคำนวณตายตัวทั้งหมด แสดงการชี้นำไม่ได้
- **กรณี:** ทุกโจทย์ใน bed เป็นการคำนวณหนึ่งอย่างที่ software ทำได้ bed จึงวัด software ตอบ
- **หลักฐาน:** PY2 (ทุกข้อเป็น output ของโปรแกรม): PY4 (c) 320 จาก 320 และ 80 จาก 80; แถวเลขคณิตของ DeepMind
- **วิธีไม่ให้ซ้ำ:** รายงานของทุกชุดต้องบอกสัดส่วนโจทย์ที่เป็นการคำนวณตายตัว ข้อกล่าวอ้างเรื่องการชี้นำการคิดของ model ต้องใช้โจทย์ที่ไม่ใช่แบบนั้น (CM-10)

### PB-13 ข้อจำกัดของ engine และ tokenizer ที่ simulation มองไม่เห็น
- **กรณี:** request ที่ engine ปฏิเสธ การตั้งค่า server ที่ล้าง state token ที่รวมสองตัวอักษร pool หรือการรอ
- **หลักฐาน:** logit bias 1,106 token (cap ของ vLLM คือ 1,024) ทำให้ทั้งสี่ arm ของรอบหนึ่งตาย (2026-11-07; ตอนนี้เป็น `vllm_refused` ใน replay);
  `--cache-idle-slots` ล้าง slot ที่ว่าง: 6-9 tok/s, 107 เมื่อแก้ (2026-11-11, MR-38); cue ที่จบด้วย `{` ทำเครื่องหมายลบหายเพราะ Qwen เขียน `{-` เป็น
  token เดียว (P6); การรอ 50 ms ของ shim พลาด 73 จาก 5,544 ครั้งก่อนแก้ base ของ request, 4 จาก 7,944 หลังแก้; KV pool เต็มทำให้คำตอบ TL3 ไม่จบ 6 ข้อ
- **วิธีไม่ให้ซ้ำ:** ข้อจำกัดที่เจอทุกข้อต้องเพิ่มเข้าการตรวจของ replay ก่อน; cap ต่อขั้น (`BIAS_MAX` 1,024) ต้องเขียนไว้ตรงที่สร้าง ban; ข้อความตายตัวต้อง
  จบตรงที่วิธีสะกดใดก็ได้ของค่าถัดไปตามมาได้

### PB-14 ตัวตรวจที่ผูกกับถ้อยคำของชุดทดสอบ
- **หลักฐาน:** ตัวอ่านโจทย์อ่าน "การคำนวณหนึ่งอย่าง" ได้ 80 จาก 80 ในถ้อยคำของ DeepMind และ 0 จาก 80 สำหรับ `{e} = ?` กับอีกสามถ้อยคำ (D19)
  ขยายจากคำอธิบายกรณี: ถ้อยคำใหม่ 8 แบบ 80/80 (ตัวอ่านของ 2026-11-11 ส่วน tree วันนี้อ่านได้ 3 จาก 8 แบบ เพราะ `760c5aa` ดู ERRATA MR-70), ถ้อยคำที่เปลี่ยนความหมาย 0/80, GSM8K 0 จาก 1,319
- **วิธีไม่ให้ซ้ำ:** เขียนกรณีโดยไม่อ้างชุด สร้างจากคำอธิบาย ทดสอบกับถ้อยคำที่กำหนดก่อนรัน

### PB-15 บรรทัด prompt ของเราเองชี้นำรูปแบบคำตอบ
- **หลักฐาน:** บรรทัด `as a single number` ของแถว DeepMind (ของเรา ไม่ใช่ของ dataset): คำตอบที่อ้างบรรทัดนี้ตอนเลือกทศนิยมหรือผลหารจำนวนเต็ม General
  ผิด 7 control ผิด 14 (รอบ 9; failures หัวข้อ "The DeepMind rows' prompt line")
- **การแก้:** ตั้งแต่ frozen10 ใช้บรรทัดกลางแบบเดียวกับแถว MATH **วิธีไม่ให้ซ้ำ:** อ่านทุกบรรทัดที่ harness เติมว่าอาจเป็นสาเหตุ

### PB-16 software อ่านการแทรกแซงของตัวเองเป็นของ model และ latch ที่ไม่เคยล็อก
- **หลักฐาน:** S22, PY4 (a) ปิดบนบรรทัดที่ step back เพิ่ง steer ไป เป็นค่าที่ model ไม่เคยบอก; S21 latch หนึ่งครั้งต่อคำตอบ commit ตอน rebuild ถัดไป
  การแทรกแซงที่ใช้แล้วทุกครั้งจึงถูกทิ้งก่อน (5 จาก 7 คำตอบที่ถูกแตะมีการแทรกแซงมากกว่าหนึ่งครั้ง)
- **การแก้:** ไม่อ่านบรรทัดที่มี steer ที่ใช้แล้ว (`software_line`); driver commit การแทรกแซงตรงที่มันใช้
- **วิธีไม่ให้ซ้ำ:** ตัวอ่านทุกตัวข้าม token ของ software (รู้จาก record ไม่ใช่จากข้อความ); test ต้องให้ request วิ่งเลยจุดที่เสนอการแทรกแซงก่อนที่ driver จะรับ

### PB-17 path noise ถูกอ่านเป็นผลของการแทรกแซง
- **หลักฐาน:** control ของ vLLM ได้ token ตรงกันแค่ 2 จาก 104 (M3); ผลบน PC กลับทิศเมื่อจับคู่ (M4); บน bed 4 คู่ที่แยกทาง (310-313 จาก 336 คู่ต่อ arm;
  อีก 23-26 คู่ได้ token ตรงกันทั้งคำตอบ) แยกที่ค่ากลาง 80-89 token และไม่มีคู่ที่ผลต่างกันคู่ไหนที่การแทรกแซงมาก่อนจุดนั้น (MR-57, MR-78); จังหวะทีละ token ของ PY4e แยกจาก reference ธรรมดาตั้งแต่ token แรก reference จึงต้องรัน
  ที่จังหวะเดียวกัน
- **วิธีไม่ให้ซ้ำ:** ดูว่า arm กับ reference แยกกันครั้งแรกตรงไหน การแยกก่อนจุดแทรกแซงคือ path noise

### PB-18 ผลแบบ greedy ไม่จับคู่ หรือ seed เดียว
- **หลักฐาน:** "engine ซ้ำได้ 27/27" ขณะที่คู่ข้อความ 48 จาก 49 แยกกัน (M2); ชัยชนะแบบ greedy ถูกตามทันด้วย control แบบสุ่ม (M5); แถวที่เลือกเพราะพลาด
  กลายเป็นถูกบนทางใหม่ใดก็ได้ (M6); การซ้ำ 49/49 ของ engine วัดแบบ greedy เท่านั้น (MR-32)
- **วิธีไม่ให้ซ้ำ:** T 0.6 อย่างน้อยสอง seed baseline ใหม่ที่จับคู่บนแถวเดียวกัน และ sign test บนคู่

### PB-19 scorer หรือตัวติดป้ายที่อ่านไม่ตรงกับที่ตั้งใจ
- **หลักฐาน:** scorer ผิด (M7: `I hope it is correct.`, ราก); หกข้อของรอบ 9 (P16); answer class ที่ต้องการทุกคำของประโยคอยู่ใน atom (M21); rule พลาด
  บรรทัดสุดท้ายที่ไม่มี box ทำให้ "reader เห็นด้วย" ไม่จริง (MR-65); ทศนิยมปัดเคยนับถูก แล้วตัดสินให้ผิดพร้อมหมายเหตุ (MR-51)
- **วิธีไม่ให้ซ้ำ:** API reader คู่กับ rule ทุกคำตอบที่เขียนออกมา; อ่านทุกแถวที่สองตัวไม่ตรงกัน; record เก็บคำตอบดิบ การแก้ scorer จึงให้คะแนนใหม่ได้โดยไม่ต้องรันใหม่

### PB-20 cap ของ token ที่ตัดคำตอบ
- **หลักฐาน:** cap 20,000 token ตัดคำตอบของ control 24 จาก 48 (M14) **กฎ:** context เต็มทุกการทดสอบ คำตอบที่ยาวไม่หยุดจัดการด้วยชนิดของ loop ไม่ใช่ cap

### PB-21 คำตอบของ software ถูกรายงานเป็นของ model
- **หลักฐาน:** `--exact-answer` เขียนคำตอบแทน model และถูกนับเป็นการแก้ model (ถอนแล้ว ERRATA MR-35 ถึง MR-37)
- **ตอนนี้:** software เขียนได้ (2026-11-26) ผลเป็นของระบบ และทุกคำตอบมี class: ของ model เอง, guided by software, written by software ห้ามนำเสนอ class
  เป็นข้อแม้ (ผู้พัฒนา 2026-11-29)

### PB-22 เส้นทาง hidden state
- **หลักฐาน:** input head 0/12 บน template ใหม่ (T1), bundle v2 0/120 ในขอบเขต (T7), การเขียน residual เขียนทับค่าที่ถูกได้ถึง 59/60 จุดของ control (T8);
  ไม่มีตัวไหนผ่าน gate **ตัด 2026-11-25** ([learned](../learned.md)): head ต่อ model และ engine ที่เปิด activation ให้ เป็นสิ่งที่ module ที่ engine ไหนก็เสียบได้
  สมมติไม่ได้
- **วิธีไม่ให้ซ้ำ:** สัญญาณมาจาก token stream ความน่าจะเป็นของ token drafter และ MoE router บน model ที่เป็น MoE

### PB-23 ค่าผิดจาก software เอง
- **หลักฐาน:** ตัวประเมินอ่าน `x 10^k` หลังการหารเป็นเลขวิทยาศาสตร์ตัวเดียว: steer ผิด 2 จาก 5,699 (MR-39, MR-40); op ที่เคยอ้างว่า "ไม่ขัดกัน 0"
  กลับผิด (C1); คำก่อนเครื่องหมายลบที่เว้นวรรคถูกอ่านเป็นเลขคณิต (D20); ชื่อจุดถูกอ่านเป็นฟังก์ชัน (D5)
- **การแก้:** การอ่านผิดทุกครั้งกลายเป็น test; ตัวประเมินสองตัวที่เขียนแยกกัน (I9, สร้างแล้ว ปิดอยู่); gate 3 ตรวจค่าที่ steer ทุกค่าใหม่ **ค่าผิดที่ software
  ใส่ คือสิ่งเดียวที่หยุดกลไก**
- **ตรวจซ้ำบน stack (2026-12-06):** ทุกค่าที่ MIP steer หรือใส่ใน record `stack` ของ bed 4 เมื่อให้ตัวประเมินที่สองตรวจใหม่ ผิด 0 จาก 163,478 (อ่านไม่ได้ 2,766) ใน cross-tab ผิด 0 จาก 52,721 (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; [`stack-q10-wrong-classes.json`](../../results/modules-1205/stack-q10-wrong-classes.json)) ส่วน 91 ค่าที่ตอนแรกขึ้นว่าไม่ตรง เป็นเลขที่มีฐานห้อยท้าย (`n_b`) ซึ่งตัวประเมินอ่านไม่ได้ พอแปลงเป็นค่าก่อนก็ตรงทั้งหมด

### PB-24 ban ที่ไม่มีทางออก
- **กรณี:** token ของค่าที่ model จะเขียนถูก ban และ model ไม่มีค่าอื่นที่มันเชื่อ
- **หลักฐาน:** ดูครั้งแรกของ PY4e: จบผิดกลายเป็น stuck 13 ต่อ 2; 3 คำตอบวน loop ที่ตำแหน่งคำตอบ เปิดตำแหน่งใหม่แล้วโดน ban ซ้ำ (**4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**, แถวพัฒนา; [`py4e-fork.json`](../../results/modules-1201/py4e-fork.json))
- **วิธีไม่ให้ซ้ำ:** ban ต้องจับคู่กับสิ่งที่ model เขียนแทนได้ (ค่าที่ steer ไว้ที่ตำแหน่งก่อนหน้า การแทรกแซงช่วงตอบ); นับ stop -> stuck เป็นต้นทุนคู่กับข้อที่ได้

### PB-25 atom ที่ค้นมามากขึ้น atom ผิดก็มากขึ้น และ store ที่ค้าง
- **หลักฐาน:** ในการศึกษาการเลือกของตัวค้นจริง ทุกช่องที่ให้ atom ตั้งแต่ 2 ตัวมี atom ที่ผิดหรือตรวจไม่ได้ ช่องที่สะอาดให้ 1 ตัว (แผน module SE3d)
  atom ที่ steer ตรงตาม store ซึ่งค่าเก่า เป็นความผิดของข้อมูล ไม่ใช่กลไก (คำตัดสิน 17, 2026-12-06) นับพร้อมหมายเหตุ ส่วน atom ที่ความหมายคลาดเคลื่อนนับผิด
- **วิธีไม่ให้ซ้ำ:** steer หน่วยที่เล็กที่สุดที่ตอบได้; ตรวจ atom ทุกตัวกับ gold (alias match) และนับตัวที่ค้างแยกไว้
- **วัดกับรูปของส่วนที่สกัด (SE5, 2026-12-18; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`;
  [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json)):** แม้ส่วนที่สกัดทุกตัวมี gold alias (`passage` 104 / 104,
  `subject_relation` 76 / 76; ไม่มี atom ผิด) สองรูปที่ steer ข้อความมากกว่าบรรทัดข้อเท็จจริงไม่ผ่านทั้งคู่ การถูกกลายเป็นผิดเพราะส่วนที่สกัดที่ใหญ่กว่า
  อ่านครั้งแรกใน 3 คู่จากตัวนำระดับคำ และถูกถอนเมื่อตรวจซ้ำระดับค่า (ไม่พบการหยุด; ERRATA MR-80, PB-55) รอบนี้จึงไม่แสดงความเสียหายจากส่วนที่สกัดที่ใหญ่กว่า
  แสดงเพียงว่าไม่ได้ผลดี; บรรทัดข้อเท็จจริงยังเป็นรูปของ SE3 (IV-S1)

### PB-26 สร้างก่อนนับช่อง
- **กรณี:** สร้างกลไกก่อนที่ first pass จะบอกว่า model พลาดตรงไหนที่จุดของมัน
- **หลักฐาน:** census ของ SY1 (2026-12-01) พบ tool call 0 และ Python parse ไม่ผ่าน 2 (1 คำตอบ) ในคำตอบที่เก็บไว้; ตัวนับและ soft ban ของ Syntax สร้างหลังจากนั้น
  (2026-12-02/03) และ bed BFCL ที่สร้างมาวัดแยกก็แสดง reach ต่ำกว่า 5 โจทย์ทุกชุด (SY6 / SY7) TL4-TL6 สร้างวันที่ 2026-12-02 วันเดียวกับที่อ่าน first pass ของ TL3
  ซึ่งแสดง F1 0, F2 0 และ call ทุกตัวอยู่หลัง `</think>` จึงยังไม่ได้วัด นับซ้ำบน bed ของ Tools ที่ตามมาวันที่ 2026-12-17 (TL-gap ทั้ง bed, fresh
  ทั้ง bed และ control ของ final half ของ B1; [`tl456-room.json`](../../results/tools-b1/tl456-room.json), **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**):
  ที่จุดของแต่ละตัวบน control ไม่มี TL4-TL6 ตัวใดถึงคำตอบผิด 2 โจทย์ (TL4 0; TL5 ในคำตอบสุดท้าย 0 บน TL-gap และ fresh, 1 โจทย์บน final half,
  ใน thinking 3 / 4 / 8 โจทย์ ทั้งหมดอยู่บนคำตอบถูก; TL6 ผิดรูป 0, call ที่ไม่ปิด 1) ช่องจึงไม่ปรากฏบน bed ที่ตามมาเช่นกัน (IV-T1)
- **กฎ:** "ลำดับของกลไกมาจากคำตอบผิดที่มันเข้าถึงได้" (AGENTS.md); first pass มาก่อน

### PB-27 เส้นทางของ harness ที่ไม่เคยถูกใช้
- **หลักฐาน:** ใน `tir4b` request ที่จบที่ `</tool_call>` หรือ `</think>` return ก่อน loop check จึงไม่มี loop check ทำงานเลยระหว่าง tool call ต่อเนื่อง
  (TL-gap, พบ 2026-12-03); line-back อ่านเฉพาะตอนที่ความยาว window หารด้วย 4,096 ลงตัว (L9)
- **วิธีไม่ให้ซ้ำ:** gate fixture ต่อทุกเส้นทางที่ request จบได้; พิสูจน์จาก log ว่าเส้นทางนั้นทำงานจริง

### PB-28 ตัวเลขหรือป้ายที่ค้าง ถูกอ่านเป็นของปัจจุบัน
- **หลักฐาน:** คะแนน chunk ของ control F เขียนก่อนเปลี่ยนกฎ (MR-62); "rule 22 right" ทั้งที่เป็น 33 คำตอบ (MR-63); record live ของ SE3 ติดป้ายก่อนแก้ class
  ต้องอ่านผ่าน `classify_answer` ปัจจุบัน (M21); แถวรอบ 10 ในแผน math ยังเป็นยอด rule ก่อน MR-51 คือ 29 / 34 / 36 ทั้งที่ catalog เปลี่ยนเป็น
  25 / 34 / 34 แล้ว (MR-67 แก้ 2026-12-06)
- **วิธีไม่ให้ซ้ำ:** ห้ามยกตัวเลขโดยไม่ตรวจ catalog และ errata; ให้คะแนน record เก่าใหม่ด้วยกฎปัจจุบันก่อนอ่าน

### PB-29 model เล็กไม่เปิด block หรือ call ใน thinking
- **หลักฐาน:** 4B เปิด block เอง 2 ครั้งใน 82 แถว (S1); call ที่ทำเองอยู่หลัง thinking 203 จาก 205 (S2); TL3 call 449 จาก 449 อยู่หลัง `</think>`;
  block บังคับยาวเกิน 40 จาก 82 (S7)
- **วิธีไม่ให้ซ้ำ:** อย่าสร้างบนพฤติกรรมที่ model ที่ใช้อยู่ทำไม่ได้; นับใน first pass ก่อน (stop rule ของ G9: โหมดที่เปิด block ได้ไม่เกิน 2 จาก 20 คำตอบไม่ไปต่อ)

### PB-30 แทรกแซงทุกบรรทัดที่ผิด ทั้งที่ส่วนใหญ่ไม่เปลี่ยนอะไร
- **หลักฐาน:** จากบรรทัดเท็จ 939 หลังอ่านทุกการตีความ 870 เป็น `N = p x q + r` ที่ข้อสรุปไม่เปลี่ยน (แผน math หมวด D); D8 บน 144 คำตอบ: บรรทัดเท็จ 829
  แทรกแซง 2; ต้นทุนของการหาตัวประกอบคือการค้น ไม่ใช่ความผิดในนั้น (L5) ค่าที่ steer 92.3 % เป็นตัวเลือกแรกของ model อยู่แล้ว (AGENTS.md)
- **วิธีไม่ให้ซ้ำ:** ก่อนแทรกแซงบรรทัดเท็จ นับก่อนว่ากี่บรรทัดเปลี่ยนข้อสรุป แล้วทำเฉพาะตรงนั้น

### PB-31 ยกจำนวน event โดยไม่บอกจำนวนโจทย์ที่ไม่ซ้ำ
- **หลักฐาน:** `25,749 events` มาจาก 25 โจทย์ใน 6 family (AGENTS.md หัวข้อ "Evidence before mechanisms")
- **วิธีไม่ให้ซ้ำ:** จำนวน event หรือคำตอบทุกตัวต้องเขียนพร้อมจำนวนโจทย์ที่ไม่ซ้ำและ family ที่อยู่เบื้องหลัง

### PB-32 รายงานของ subagent ถูกถือว่าตรวจแล้ว
- **หลักฐาน:** กฎที่เขียนหลังการทบทวนงานวันที่ 2026-11-25 (AGENTS.md: "A subagent's report is a claim until the master agent has run or read the
  thing"); ตัวอย่างล่าสุด: ข้อความ commit หนึ่งอ้าง `scripts/pc/py4d_fork.py:925` ว่าเป็นที่ key ของ `read_ban` แต่จริงอยู่ที่ `:922` (`087c21b` บันทึกการแก้)
- **วิธีไม่ให้ซ้ำ:** รายงานทุกฉบับแยก "ฉันรันเอง" กับ "subagent รายงาน"; ข้อความ merge ไม่เขียนว่า "reviewed" สำหรับการตรวจแบบสุ่มดู

### PB-33 แผนบวม: เรียงงานตามไอเดีย ไม่ใช่ตามคำตอบที่ผิด
- **หลักฐาน:** วันเดียว (2026-11-25): 39 commit, item ใหม่ในแผนราว 25, เสีย Colab session ไปสอง และลำดับงานไม่ได้ตามแหล่งของคำตอบผิด (AGENTS.md)
- **วิธีไม่ให้ซ้ำ:** "Next up" มีไม่เกินห้า item แต่ละ item มีตัวเลข reach; ไอเดียใหม่เข้า backlog ก่อน

### PB-34 ค่าคงที่ที่ไม่มีที่มา
- **กรณี:** ตัวเลขในตัวตรวจหรือตัวอ่าน (จำนวนการซ้ำ ความยาว ขอบเขต) ตั้งด้วยมือจากแถวที่เห็นอยู่
- **วิธีไม่ให้ซ้ำ:** ค่าคงที่ทุกตัวต้องได้มาจากคณิตศาสตร์ สัญกรณ์ หรือเหตุผลเรื่องต้นทุน เขียนไว้ตรงที่ตัวเลขอยู่ หรือระบุว่าตั้งไว้ก่อนอ่านข้อมูลใด ๆ (AGENTS.md);
  ขอบเขตของการแทรกแซงซ้ำ (คำตัดสิน 13) ก็ต้องบอกที่มาเช่นกัน

### PB-35 งานยาวที่ถูกหยุดเพราะหน่วยความจำ แล้วถูกทิ้ง
- **หลักฐาน:** census สองครั้งและ parity run สองครั้งถูก harness หยุดตอนหน่วยความจำเหลือน้อย (2026-11-25, AGENTS.md)
- **วิธีไม่ให้ซ้ำ:** replay census หรือ build ที่ยาวต้องเขียนความคืบหน้าไปเรื่อย ๆ และเริ่มต่อจากจุดที่หยุดได้; งานที่ถูกหยุดต้องเริ่มใหม่ ไม่ใช่ทิ้ง
  หน่วยความจำไม่ได้จำกัดจำนวน subagent (เครื่องใช้ page)

### PB-36 ตัวอ่านที่ผูกชื่อกับค่า อ่านความยาว สมมติฐาน หรือคำในประโยคธรรมดา เป็นค่าของตัวแปร
- **กรณี:** ตัวอ่าน thinking ผูกชื่อตัวแปรของโปรแกรมกับ literal ที่เขียนอยู่ข้าง ๆ (`NAME =`, `is`, `becomes`, `is now`) แล้วถือว่าบรรทัดนั้นผิด
  เมื่อ literal ไม่ใช่ค่าใดเลยที่ตัวแปรมีตอนรัน แต่ชื่อเดียวกันยังใช้ในบทบาทอื่นด้วย: ตามหลัง "the length of" หรือ "the number of" (literal เป็น
  ขนาด ไม่ใช่ค่าของตัวแปร); ในประโยคสมมติ (ตั้งชื่อนั้นเป็นค่าที่การรันไม่เคยให้ หรือ branch ที่ไม่เคยเข้า); เป็นคำธรรมดาในการนับ; มีสมาชิกตัวหนึ่ง
  ของตัวแปรเป็นประธานจริง; หรือเป็น operand ตัวสุดท้ายของนิพจน์ที่ค่าที่บอกเป็นค่าของทั้งนิพจน์
- **หลักฐาน (ตัวอ่านของ PY5, gate 1, 2026-12-06; record ของ 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, first pass สุดท้ายของ PY4e, แถว
  development):** บนส่วน exact ของตัวอ่าน (claim ผิดบนตัวแปรที่ trace มีค่าเดียว) นับได้ 28 คำตอบ (22 โจทย์) ใน room bank, 24 (18 โจทย์)
  ที่หรือก่อนบรรทัดผิดบรรทัดแรก และยิงบนคำตอบถูก 75 ตัว (58 โจทย์) subagent อ่านด้วยมือใน context ของตัวเอง (คำตัดสินของผู้พัฒนา 2026-12-06:
  รายงานเฉพาะจำนวนและ id) โดยกำหนดหมวดและตัวอย่างแบบ seed ไว้ก่อนอ่าน: **ไม่มี claim ที่ผิดจริงเลยใน 51 ครั้งที่อ่าน** (right (b) ทั้ง 31,
  right (a) แบบ seed 10 จาก 44, room แบบ seed 10 จาก 24 ตัวที่อยู่ที่หรือก่อนบรรทัดผิดบรรทัดแรก) ทุกตัวเป็นการอ่านผิด แยกตามรูปแบบ: ความยาว /
  จำนวนของ 44, สมมติ 4, คำธรรมดา 1, สมาชิกเป็นประธาน 1, operand ตัวสุดท้ายของนิพจน์ 1 ([`py5-gate1.json`](../../results/modules-1205/py5-gate1.json),
  [`py5-gate1-rules.json`](../../results/modules-1205/py5-gate1-rules.json), [`py5-exact-reach.json`](../../results/modules-1205/py5-exact-reach.json))
- **สาเหตุ:** ตัวอ่านจับที่ชื่อกับ literal ไม่ได้ดูว่าประโยคพูดอะไรเกี่ยวกับชื่อนั้น ค่าที่ไม่ตรงทุกตัวจึงถูกอ่านเป็น slip ส่วน exact (ค่าเดียวทั้ง trace)
  รวมการอ่านผิดพวกนี้ไว้ เพราะขนาดหรือค่าสมมติแทบไม่เคยเป็นค่าเดียวของตัวแปร
- **สถานะ:** PY5 ยังไม่สร้าง ตัวเลข reach ของมันที่มีบันทึก (2026-12-04 และ 2026-12-06) เป็นจำนวนของตัวอ่าน ไม่ใช่ reach (ERRATA MR-68)
  ขั้นต่อไป: แก้ตัวอ่านจากข้อความของรูปแบบ นับ reach ใหม่ แล้วทำ gate 1 อีกครั้งบนตัวอย่าง seed ชุดใหม่ (แผน module PY5) สิ่งที่พบข้างทาง:
  ใน 4 จาก 44 ครั้งที่เป็นความยาว ความยาวที่บอกเองก็ผิดเมื่อเทียบกับ `len()` ของตัวแปรค่าเดียว เป็นตัวเลือกของตัวอ่าน exact อีกตัว (IV-P9)
- **วิธีไม่ให้ซ้ำ:** ตัวอ่านที่ผูกชื่อกับค่าต้องปฏิเสธชื่อที่ตามหลัง "length of", "number of" หรือ "size of" ชื่อในประโยคเงื่อนไขหรือประโยคสมมติ
  และชื่อในประโยคธรรมดาที่ไม่ได้บอกการกำหนดค่าหรือสถานะของชื่อนั้น ความแม่นของมันต้องอ่านด้วยมือบนตัวอย่าง seed ที่กำหนดก่อนอ่าน และรายงาน
  ก่อนจะยกจำนวนใดของมันเป็น reach (CM-09, CM-16; PB-11)

### PB-37 ลูปแบบวนเปลี่ยนคำ/เลื่อนไปเรื่อย ๆ ในช่องคำตอบหลุดรอด `--early-cycle`, `--shape-cap` และ `--cover-cap 32768`
- **กรณี:** ในช่วงคำตอบ (หลัง `</think>`) โดยเฉพาะหลังตัวห้ามหลัง `</think>` บล็อกค่าผิดที่ model อยากตอบ model อาจเข้าสู่ลูปที่ไม่ซ้ำเป๊ะ
  (เปลี่ยนถ้อยคำ อธิบายวนซ้ำ หรือไล่ลองค่าไปเรื่อย ๆ จน 12-gram overlap ต่ำกว่าเกณฑ์ 97 % ของ `--cover-cap 32768` และไม่เป็น exact token cycle)
  `--answer-close` จึงไม่ทำงาน และเมื่อ `--max-tokens 0` คำตอบจะยาวทะลุ 100k-190k+ token มุ่งหน้าสู่เพดาน context 262,144 ยิ่งเมื่อรันผ่าน
  HTTP ทีละ 1 token (`--code-ban-read` ก่อน Q9) CPU ต้อง decode และ scan คำตอบยาวซ้ำทุก token ทำให้ GPU utilization ตกเหลือ ~8-30 % (~4 tok/s wall)
- **หลักฐาน (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen `run-d4d5820`, stamp `b86bf53`; 2026-12-07):**
  - `PY4f` dev look รอบที่ 1 บน `bank-room` (`C:/Users/xenod/mip-work/modules-cpu/py4f/devlook-py4e-final/fork-bank-room`, arm ตายตามกฎ
    `c_arm_dies`, ใช้เป็น diagnostic เท่านั้น ไม่นำไปรวมผล): `py4fal` จบ 145 จาก 146 คำตอบใน 21,625 วินาที (จบ `stop` ทั้ง 145, ถูก 31 ตาม rule
    เทียบ `py4fal-ref` 1 จาก 146, มี `code ban` 1,862 ครั้ง, `chosen_banned` 0, rewind เกิน 2 เท่ากับ 0; เคสหยุดของ PY4e ทั้งสองตัวคือ
    `py2gen-4#1` และ `py2gen-456#3` โดนห้ามและจบถูกทั้งคู่) เหลือคำตอบสุดท้ายตัวเดียวคือ `py2gen-40#1` ที่วิ่งลำพังนานกว่า 8.5 ชม. ทะลุ `191,007`
    token (`truncated = 0`) โดย `--answer-close` ไม่ตัด ผู้พัฒนาจึงสั่งหยุดและนับเป็นลูป (2026-12-07: "จดไว้ก่อนเลยว่า Loop แบบนี้เรายังจับไม่ได้แล้วจะมาพัฒนา antiloop ต่อจากข้อมูลนี้ | ทำการหยุดไปเลยเพราะมันวนแล้ว ตีเป็น loop ซะ")
  - กรณีก่อนหน้าที่คล้ายกัน: ชุด fresh ของ SE3 (`simpleqa-468#0`, unmarked, `141,634` kept tokens, วนช่องว่างในช่องคำตอบก่อนโดนปิด;
    `results/modules-1205/se3-fresh-pair.json`)
  - **ตัวอย่างที่เก็บไว้ของรูปแบบเลื่อนไปเรื่อย ๆ (นับ 2026-12-17, [`se3-open-reach.json`](../../results/modules-1205/se3-open-reach.json); 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer):** แก้บรรทัดก่อนหน้าของ entry นี้ที่บอกว่ารูปแบบเลื่อนไปเรื่อย ๆ ไม่มีใน record: `popqa-4090925#0` (fork ของ SE3 ฝั่ง fact arm เปิด `--cover-cap 32768`) กับ `simpleqa-468#0` (ข้างบน) รวม 2 คำตอบ 2 ข้อ วิ่งผ่านทุก read ของช่วงคำตอบจน line_back ที่ 100k+ token ผิดทั้งสอง arm; ไม่มี exact หรือ counting cycle, shape rounds <= 10, Cover share <= 0.925 (< 0.97), ไม่มี `</think>` ใน reply (`--turn-anchor` ไม่ขยับอะไร) ไม่สร้าง ส่วนที่ใกล้เคียงคือ B2 (นับครั้งเดียวกัน): `--guard-progress` ปล่อยให้ counting check ผ่านไปในช่วงตอบ (`tools/igc/tir4b.py:1982`) 27 คำตอบ 26 ข้อ 706,273 token ของ turn ก่อน read ของ shape, Cover หรือ line_back ทำงาน ผิด 25 ถูก 2 คำตอบผิดทุกข้อจบด้วยการปิดอยู่แล้ว: reach ระดับ token คาดว่าไม่มีคำตอบที่เปลี่ยน อยู่ backlog [Q13](../plans/2026-12-02-modules-master-plan.md)
  - อีกรูปแบบหนึ่งบน build ของ Q9 (นับจาก record เมื่อ 2026-12-11): `PY4f` บน `fresh94` bank room ฝั่ง `py4fal` (`run-8855386`,
    2026-12-07) คำตอบ `py2gen-186#2` จบแบบ `length` ที่ continuation 243,573 token ban เริ่มทำงานตั้งแต่ token ที่ 5 คำตอบ rewind หนึ่งครั้ง
    (token ที่ 3,125) แล้ว reply ก็วนเขียนก้อนข้อความยาวราว 1,504 ตัวอักษรซึ่งมี `</think>` อยู่ในตัวซ้ำ 246 รอบ มีข้อความต่างกันแค่ 2 แบบ
    ban ทำงานตลอดทาง (1,235 step) แต่ตัวนับ cover, shape และ early cycle เป็น 0 ทั้งหมด ฝั่ง reference ที่ fork และ seed เดียวกันจบแบบ stop
    หลัง 20 token และตอบผิด กรณีนี้จึงเกี่ยวกับ ban และเป็นการวนซ้ำเป๊ะที่มีเครื่องหมายปิดการคิดอยู่ในรอบ ไม่ใช่แบบเลื่อนไปเรื่อย ๆ
    KV slot ที่หาไม่ได้ 6 ครั้งระหว่างนั้นทำให้รอบนี้เป็น dead arm ตาม `d_kv_event` (ERRATA MR-72, `results/modules-1205/py4f-fresh94-audit.json`)
- **สาเหตุ:** ตัวจับลูปช่วงคำตอบของ MIP-Antiloop ปัจจุบันพึ่ง exact token cycle (`--early-cycle`), ซ้ำรูปเดิม (`--shape-cap 1024`), หรือ 12-gram
  ซ้ำ >= 97 % ในหน้าต่าง 32,768 token (`--cover-cap 32768`) ลูปที่เปลี่ยนถ้อยคำหรือเลื่อนไปเรื่อย ๆ จึงไม่ถึงเกณฑ์ 97 % และไม่สั่ง `--answer-close`
- **สาเหตุของรูปที่สอง (อ่านเมื่อ 2026-12-11 โค้ดที่ `9497ef4`, [`py4f-tc-reach.json`](../../results/modules-1205/py4f-tc-reach.json)):**
  ปัญหาไม่ได้อยู่ที่เกณฑ์ แต่อยู่ที่จุดเริ่มอ่าน `Rollout.answer_start` คือตำแหน่งหลัง `</think>` **ตัวสุดท้าย** และตัวอ่านช่วงคำตอบทุกตัว
  ตั้งต้นจากตรงนั้น ทั้งหน้าต่างของ repeat / counting / line-back ฐานของ `Cover` (เริ่มใหม่ทุกครั้งที่จุดเริ่มขยับ) และพื้นของ rewind กับ close
  พอ reply เขียน `</think>` รอบละครั้ง (`py2gen-186#2` รอบละ 981 token เป็น exact token cycle 245 รอบ) ทุกตัวก็เริ่มใหม่ทุกรอบ ไม่มีตัวไหน
  เห็นถึงสองรอบเลย `--early-cycle` กับ `--loop-close` อ่านแค่ thinking `--shape-cap` เอื้อมไม่ถึงรอบที่ยาวเกิน 128 token หลังยุบตัวเลข ส่วน ban
  แบบ L18 มีแค่สำหรับ tool call state ของ ban เองก็ผูกกับตำแหน่งเดียวกัน (ในคำตอบนั้นถูกสร้างใหม่ 236 ครั้ง) ลอง replay บน token ที่เก็บไว้
  ตามจังหวะ `CHUNK` โดยให้ตัวอ่านเริ่มที่ `</think>` ตัวแรกของ turn แล้ว repeat check ตัวเดิมก็ทำงานที่ token 10,240 ของช่วงคำตอบ แทนที่จะไม่ทำงานเลย
  สัญญาณตั้งต้น คือ model เขียน `</think>` ใน reply ของตัวเอง ผูกกับ ban: arm ที่มี ban 49 คำตอบ / 27 ข้อ เทียบ reference 4 / 3 บน fork
  เดียวกัน (รายโฟลเดอร์สูงสุด 13 vs 1, p 0.00092) ส่วนลูปเต็มรูปมีใน record แค่ 1 ข้อ วิธีแก้ที่เสนออยู่ใน modules plan แถว PY4f-tc
  (ใช้การอ่านข้ามรอยต่อของ TL-gap ซ้ำ, IV-A7) ไม่มีการแทรกแซงใหม่ ไม่มีค่าคงที่ใหม่ และไม่ต้องขอคำตัดสิน
- **สถานะ:** เปิดไว้สำหรับพัฒนา MIP-Antiloop ต่อจากข้อมูลนี้ (บันทึก 2026-12-07) ระหว่างนี้ Q9 (คำตัดสินข้อ 18, PR #35) ย้ายการห้ามหลัง `</think>`
  ไปวิ่งบน Async MIP Token Channel เพื่อตัดคอขวด HTTP 1-token ส่วน dev look ของ `PY4f` ยกเลิกไปเมื่อ 2026-12-11 (เพราะวัด `fresh94` ไปแล้ว)
  bank room ของ `fresh94` รอรันใหม่ และลูปในช่องคำตอบแบบนี้ก็ทำให้รอบใหม่ตายได้อีกตราบที่ยังไม่ได้แก้
  รูปที่สอง (ซ้ำเป๊ะข้าม `</think>` ที่ model เขียนเอง) สร้างแล้วเป็น `--turn-anchor` ของ PY4f-tc (2026-12-11 ปิดไว้เป็นค่าเริ่มต้น)
  ตัวอ่านช่วงคำตอบเริ่มที่จุดที่ phase กลายเป็น `answer` ครั้งล่าสุด พอ replay บนทุกคำตอบที่เก็บไว้ (`mip-work` 1,926 โฟลเดอร์,
  [`py4f-tc-replay.json`](../../results/modules-1205/py4f-tc-replay.json)) จุดทำงานครั้งแรกขยับ 8 คำตอบ เป็นคำตอบถูก 2 (คำตอบที่เป็นกรณีนี้
  `py2gen-186#2` จากไม่ทำงานเป็น 10,240 จบ `length` กับ `py2gen-159#0` ที่เร็วขึ้น stuck ทั้งสองแบบ) และคำตอบผิด 6 (math ทั้งหมด 4 ข้อ
  model เขียน `</think>` เองไม่กี่ token หลังการปิดลูปของ runner line-back จึงอ่านที่จุดข้าม 4,096 อีกจุด) ไม่มีจุดทำงานใหม่บนคำตอบที่จบ
  `stop` เลย จะใช้แบบ live ใน `-r2` หรือไม่ ให้ main session ตัดสิน ส่วนรูปแบบเลื่อนไปเรื่อย ๆ ยังเปิดอยู่ (`py2gen-40#1` เองไม่มีใน record แต่รูปแบบนี้มีตัวอย่างที่เก็บไว้แล้วตั้งแต่ 2026-12-17 ข้างบน)
  **ขอบเขต (2026-12-11):** flag นี้ใช้กับ arm ของ PY4f เท่านั้น (`smoke_l4.PY4F_AL_TA` คู่ `py4fta`) และอยู่นอก `stack` จนกว่าจะวัดที่นั่น
  เพราะ replay ขยับจุดทำงานครั้งแรกบนคำตอบผิดของ math ด้วย 6 คำตอบ (4 ข้อ) การรันซ้ำบน `fresh94` เป็น diagnostic เท่านั้น (flag สร้างจากคำตอบกรณีนั้น)
  การวัดของ PY4f คือชุดใหม่ที่ลงทะเบียนล่วงหน้า `fresh-1211`
  ([`py4f-fresh1211-manifest.json`](../../results/modules-1205/py4f-fresh1211-manifest.json)) bank addendum ของ `fresh94`
  ([`py4f-fresh94-bank-addendum.json`](../../results/modules-1205/py4f-fresh94-bank-addendum.json) เขียนหลังรอบแรก): ที่ continuation
  243,573 token คำตอบเดียวก็กิน pool 262,144 เซลล์หมด จึงไม่มี `--live` ไหนคุมลูปนี้ได้ ต้องจับลูปให้ได้
  **ตัดที่จุดแทรกแซง (2026-12-11, CPU; `62a2258`; [`py4f-cut-check.json`](../../results/modules-1205/py4f-cut-check.json)):** stage A ของ `-r2`
  ไม่ใช่การสุ่มคำตอบใหม่ทั้งหมดอีกแล้ว `py2gen-186#2` ถูกตัดที่ out token 27,363 (token ที่ 9,216 ของช่วงคำตอบ turn เริ่มที่ out token 18,147 เป็น index ใน
  `out_ids` ที่เก็บไว้ ไม่รวม prompt) สร้างสถานะของ arm ปิดขึ้นใหม่ (ใช้ rewind ไปแล้วหนึ่งครั้ง ban จากข้อความและ step back ที่เก็บไว้ reader ถูก latch;
  `scripts/pc/py4f_cut.py`, `build_cut` / `fire_cut` ใน `py4d_fork.py`) แล้วป้อน request ที่เก็บไว้จนถึง 28,387 บน CPU: เมื่อเปิด `--turn-anchor` repeat check
  ยิงที่นั่น (token ที่ 10,240 ของช่วงคำตอบ หน้าต่างเริ่มที่ 18,147 `answer_start` 28,315 คือเครื่องหมายสุดท้ายที่ 28,314) และ rewind ครั้งที่สอง (ตัด 7,942 token กลับไปที่ 20,445 ก่อนเครื่องหมาย
  แรกของคำตอบ) เมื่อปิดไม่มีอะไรยิงที่นั่นและตลอด continuation ที่เก็บไว้จนถึง 261,720 (`length`) ตรงกับ replay; `vllm_refused` 0 ทั้งที่นี่และใน replay ทั้งชุดที่รันใหม่
  (13,576 / 13,271 request ปิด / เปิด) ทุกการแทรกแซงช่วงคำตอบบันทึก `anchor`, `answer_start` และ `before_last_mark` (เฉพาะเมื่อเปิด flag) งาน GPU เหลือ
  `py4fta` อย่างเดียวหลังการแทรกแซง 4 seed สถานะ ณ จุดตัดเป็นของ arm ปิด: เครื่องหมายแรกของคำตอบ (20,466) มาก่อน rewind ของ arm ปิด (21,272) การตัดนี้จึงทดสอบ
  การอ่านแบบ anchor ที่ลูปนี้ ไม่ใช่เส้นทางทั้งหมดของ arm เปิด `py2gen-159#0` คงเป็นการสุ่มใหม่ทั้งคำตอบ (record เป็นของ PY4e ไม่มีสถานะ `py4fal` ณ จุดตัด)
  **รัน stage A แล้ว (2026-12-12, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti; 4 คำตอบ 1 ข้อ 1 family เป็น diagnostic;
  [`py4f-tc-stageA-pc.json`](../../results/modules-1205/py4f-tc-stageA-pc.json)):** การอ่านแบบ anchor ยิงที่จุดแทรกแซงครบ 4 จาก 4 seed และลูปจบ:
  `stop` 4 จาก 4 ที่ out 22,000-23,523 token (คำตอบ off: 261,720 `length`) rule ถูก 1 จาก 4 gain 1 loss 0 เทียบคำตอบ off (ผิดตาม A5)
  ยังไม่ได้อ่านจำนวนของ reader 3 คำตอบที่ผิดไม่ได้มาจากการปิด: rewind ครั้งที่สองตัด 9 รอบที่แต่ละรอบมีค่าของ box (และค่าที่ถูก step back) อย่างละครั้ง
  กลับไปที่ 20,445 (เครื่องหมาย 9 ตัว จับคู่ตามข้อความที่ขอบ token ไม่ใช่ output ที่ระบุ) แล้วการสุ่มใหม่ไปจบที่ค่าผิดสามค่าที่ต่างกัน (ค่าหนึ่งตรงตามข้อความใน trace ของ model ก่อนจุดตัด) สองคำตอบ (`#103`, `#107`) วนต่อโดยไม่มี
  เครื่องหมายในคำตอบ แล้วการปิดคำตอบที่มีอยู่เดิม (`before_last_mark` เป็นเท็จ) ปิดลงบนค่านั้น ซึ่ง model เขียนไว้แล้ว 8 และ 23 ครั้งก่อนการปิด รอบที่เก็บไว้ก่อนการปิดไม่มีค่าของ box
  ส่วนรอบที่การปิดตัดทิ้งไม่ได้เก็บไว้ (อนุมาน: ซ้ำรอบนั้น) คลาสหลังการปิดของ runner เป็น "another false value" ทั้งสอง กฎหยุด "การปิดจบบนค่าที่พิสูจน์แล้วว่าผิด" จึงเป็น 0 จาก 3 ตามนิยามของ runner (ค่าที่ถูก step back) และ 2 จาก 3 ตาม box
  **อ่านใหม่บน CPU (2026-12-12, `cpu_checks_2026_12_12` ใน [`py4f-tc-stageA-pc.json`](../../results/modules-1205/py4f-tc-stageA-pc.json); 1 ข้อ 1 family):** ตามตัวอ่าน output ที่ระบุของ `--code-check` ทุกช่วงระหว่างเครื่องหมายที่
  rewind ครั้งที่สองตัด (9) และของ arm off หลังจุดยิง (237) ระบุค่าของ box หนึ่งครั้งและไม่ระบุค่าอื่น (ค่าที่ถูก step back ไม่เคย: 738 บรรทัดที่มีข้อความของมันอ่านเป็น 'no statement of the output' ทั้งหมด) `#103` และ `#107` จบบนค่าที่ตัวอ่านไม่เคยระบุ
  จึงไม่มีการอ่านใดพิสูจน์ว่าผิดและชุดค่าที่ ban arm (`false_values`) ไม่เคยถือค่านั้น `#102` จบบนค่าที่ระบุ 5 ครั้งและพิสูจน์แล้วว่าผิด ซึ่ง ban ตอนรันจริงไม่เคยถือ (PB-39)
  ความเสียหายอยู่ที่ระยะเอื้อมของ ban ไม่ใช่ที่ rewind
  ก่อนหน้านั้น Colab L4 หนึ่งรอบ (3.41 CU) ไม่ได้คำตอบ: path ของ `libcuda.so.1` ที่ gate `--version` และ sha ของ GGUF ไม่ตรงเพราะแปลงบน VM
- **วิธีไม่ให้ซ้ำ:** (1) นับลูปช่วงคำตอบที่หลุด `--cover-cap 32768` เป็นช่องว่างของ Antiloop เพื่อออกแบบตัวตรวจจับช่วงคำตอบที่ไม่ต้องพึ่ง overlap 97 %
  (พร้อมที่มาของเพดานและ safety gate 0 คำตอบถูกกลายเป็นผิด); (2) ห้ามรันการห้ามหลัง `</think>` ผ่าน HTTP ทีละ 1 token (คำตัดสินข้อ 18, Q9);
  (3) ตัวอ่านที่ตั้งต้นที่ "เครื่องหมายตัวสุดท้าย" พังเมื่อ model เขียนเครื่องหมายนั้นเอง ให้ตัวอ่านช่วงคำตอบตั้งต้นที่จุดเริ่มของ turn และทุกเส้นทางแบบนี้ต้องมี gate fixture (PB-27); (4) harness ที่โหลด prefix ที่ตัดแล้วซึ่งมี
  เครื่องหมายฝั่งคำตอบ ต้องตั้ง phase ตอนที่ข้อความจบที่ `</think>` ของ turn แล้วค่อยต่อคำตอบ ถ้าทำกลับลำดับ setter ของ phase จะเก็บเครื่องหมายสุดท้ายไว้และ
  `--turn-anchor` ไม่ทำอะไรเลยโดยไม่มีสัญญาณ (`py4d_fork.check_cut_anchor` ปฏิเสธกรณีนี้; `tools/test_py4f_cut.py`)
  (5) กติกาที่ให้คำตอบที่วิ่งจนเต็ม context เป็น dead arm แล้วรันทั้ง bank ใหม่ ทำให้การรันซ้ำจนสะอาดตัดลูปที่ arm จับไม่ได้ทิ้งไปเอง (เลือกจากผลของ arm เอง)
  ให้ปักไว้ก่อนรันว่าคำตอบแบบนั้นนับว่าผิดใน arm ของมันทั้ง rule และ reader และอยู่ในคู่ต่อไป attempt ตายได้เฉพาะจากความล้มเหลวของโครงสร้าง และรันซ้ำได้กี่ครั้ง
  (การแก้กติกา d ของ `fresh-1211`, addendum A5 ของ read rules, 2026-12-12) และการรันทั้ง bank ใหม่ก็เป็นช่องเดียวกันในอีกขั้น: ข้อความที่ทำให้ตาย
  (context shift, `truncated = 1`, เกิน context, คู่บรรทัด KV retry) คือสิ่งที่คำตอบที่วิ่งไม่หยุดก่อขึ้นเองเมื่อกิน pool ที่ใช้ร่วมกันจนเต็ม การตายของ attempt
  จึงสัมพันธ์กับผล คำตอบที่วิ่งไม่หยุดเป็น sticky (ผิด/`length` ทุก attempt ไม่รันซ้ำ) รันซ้ำเฉพาะคำตอบอื่นที่กำลังสร้าง ณ บรรทัดที่ตาย อ่านข้าม attempt
  คู่ที่ยัง hit หลังครบจำนวนรันซ้ำรายงานเป็น 'ยังไม่ได้วัด' และ DEAD เขียนโดยสคริปต์จาก log ไม่ใช่ด้วยมือ (A5 `corrected_2`, `scripts/pc/py4f_dead.py`)
  บรรทัด log ที่จะจัดว่าไม่เป็นอันตรายต้องมีกรณีที่คำตอบอื่นกำลังสร้างและรอดมาได้ บน `fresh94` ไม่มีกรณีนั้น บรรทัด KV retry จึงจัดว่าตาย
  (6) fork test ที่ต่อจากลูปที่เก็บไว้ต้องมีการหยุดของตัวเองสำหรับลูปที่ไม่มีตัวอ่านใดจับได้ นับจากการแทรกแซงล่าสุด ไม่ใช่จากต้นคำตอบ: stage A หยุดคำตอบที่
  65,536 token นับจากการแทรกแซงล่าสุด (สองหน้าต่างของ `--cover-cap 32768`) เป็น `loop uncaught` ผิด และเก็บ ids ไว้
  (7) rewind บนลูปช่วงคำตอบที่ซ้ำเป๊ะตัดทุกรอบที่มันครอบ รวมรอบที่มีค่าของ box ด้วย: ที่ลูปนี้ rewind ครั้งที่สองตัดข้อความที่มีเครื่องหมาย 9 ตัวและค่าของ box ตรงตามข้อความ 9 ครั้ง และการสุ่มใหม่ 3 จาก 4
  จบที่ค่าผิดอื่น (stage A, 2026-12-12; ตามตัวอ่าน output ที่ระบุ 9 รอบที่ถูกตัดแต่ละรอบระบุค่าของ box หนึ่งครั้ง และค่าผิด 3 ค่าเสียไปที่ระยะเอื้อมของ ban
  ไม่ได้เกิดจาก rewind: `cpu_checks_2026_12_12`, PB-39) ให้นับทุก rewind ว่าข้อความที่ตัดออกมีค่าของ box หรือไม่ (ตาม `==` ของชุด) ไว้ข้างเหตุผลของการแทรกแซง
  เพื่อให้ต้นทุนของ rewind ถูกอ่าน ไม่ใช่ถูกสมมติ
- **เจออีกครั้ง (2026-12-14; fork smoke2 คู่ `py4fal`, tree ที่แช่แข็ง `run-02fd0be`, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti;
  development rows เป็น smoke ไม่ใช่การวัด; `read-py4fal.json` ใน `mip-work`):** ทุกคำตอบที่ ban เข้าถึงยาวขึ้น: 4 จาก 4 คำตอบ (2 ข้อ) continuation
  2,518-5,512 token เทียบกับ 25-150 ของ reference จบ `stop` ทั้งหมด ไม่มี runaway แต่ละคำตอบ rewind คำตอบ 2 ครั้งแล้วปิดคำตอบ และ 3 จาก 4 มี
  `</think>` ที่ model เขียนเพิ่ม 2-3 ตัวในช่วงคำตอบ (รูปที่สอง คือเคสของ `--turn-anchor`; คู่ `py4fta` บน bank เดิมอยู่ในคิว เพื่ออ่านว่า 4
  คำตอบนั้นสั้นลงหรือไม่) การที่ยาวขึ้นเกี่ยวกับ ban อีกครั้ง (continuation ของ reference ยังอยู่ที่ 25-150) และ step ของ ban บนช่วงยาวเหล่านี้ใช้ราว
  50 ms (673-687 วินาทีต่อคำตอบ) arm จึงถูกจำกัดด้วย step ของ ban ที่ทำทีละอัน ตัวเลขและการประมาณเวลาของขั้น fork ใน `fresh-1211`: modules plan บล็อก
  PY4f
- **เจออีกครั้ง การอ่านของ turn anchor (2026-12-14; fork smoke2 คู่ `py4fta`, tree ที่แช่แข็งเดิม `run-02fd0be`, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti;
  development rows เป็น smoke; `read-py4fta.json` ใน `mip-work`):** `--turn-anchor` ไม่ทำให้ 4 คำตอบที่ถูก ban สั้นลง: continuation 2,821-4,607 token เทียบกับ
  25-150 ของ reference (รวม 15,606 เทียบกับ 759) จบ `stop` ทั้งหมด `before_last_mark` ของการแทรกแซงช่วงคำตอบ (ตั้งใน `tir4b.py` `anchor_fields()` เป็น `anchor < answer_start`:
  หน้าต่างของ repeat check มีเครื่องหมายที่ model เขียนในคำตอบอยู่) เป็นจริงใน 6 จาก 7 ครั้ง หน้าต่างแบบ anchor จึงทำงานตามที่ออกแบบ ใน `py2gen-58#2` model เขียน
  `</think>` เพิ่มที่ 17,062 และ 25,142; rewind แรกพาตัว 25,142 ไปด้วยและลงที่ 353 token หลังตัว 17,062 ครั้งที่สองลงที่ 769 หลังมัน: rewind ลงหลัง
  เครื่องหมายเพิ่มตัวก่อนของ model ไม่เคยก่อนรอบแรกของคำตอบ การเขียนใหม่จึงเขียนต่อจากในคำตอบและ turn ยังยาว 3,659 token; แฟล็กเปลี่ยนที่ที่การอ่านเริ่ม ไม่ใช่ที่ที่ rewind ลง
  ยังเปิดอยู่สำหรับขั้น fork (จุดลงของการตัดไม่ใช่สิ่งที่แฟล็กตั้ง)

### PB-38 การ steer `output_block` ผ่าน channel ชน `stops |= ids.fence` จน output หาย และการ quote โค้ดโจทย์ใน `code_output` ได้ `fits = 0`
- **กรณี:** (a) เมื่อ `--execute` รันบล็อก Python แล้วส่ง `output_block` (`\n```output\n...\n```\n`) กลับผ่าน `queue_steer` แทน `inject` ของ TOOL turn ตัว `Rollout.request()` ที่มี `stops |= self.ids.fence` จะตัดคำขอทันทีที่ backtick เปิดของ `output_block` ทำให้แผน `block output` ถูก drop (`done=False, dropped=True`) โมเดลไม่เคยเห็นผลรันแล้วกลับไปไล่มือผิดเอง (b) บนโจทย์ `code_output` ภายใต้ `--execute --box` เปล่า โมเดลเปิด ```` ```python ```` เพื่อ quote โค้ดโจทย์โดยไม่เรียก `print(...)` ได้ `fits = 0` ทำให้ guard `seen_fence` แบบถาวรปิดการทำงานของโหมด B/C โดยไม่จำเป็น
- **หลักฐาน (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, `dev20` = 20 ข้อ `code_output` x 2 seed = 40 คำตอบ/arm; 2026-12-07; [`py6b-dev20.json`](../../results/modules-1205/py6b-dev20.json)):**
  - `run-ccc10c2` `mode-a-start` (ก่อน PR #37): ถูก `0/12`; บน `py2gen-322#0` AppContainer รัน `f(7)` ได้ `1401` ตรง gold แล้วถูก drop โมเดลเลยไล่มือตอบผิดเป็น `235`
  - `run-ccc10c2` `control`: ถูก `21/40` (14/20 ข้อ), เปิดบล็อก `34/40` (165 runs), **`fits = 0/40`**
  - หลัง PR #37 (`run-56575ca`): `mode-c-loop` ถูก `24/40` (16/20 ข้อ, rule = API reader 40/40), `fits = 11/40`, **ถูก `10/11 (91 %)` ในข้อที่ print ผลออกมาจริง**
- **สาเหตุ:** `output_block` มี backtick สามตัวที่อยู่ใน `ids.fence` เมื่อเปิด `--execute`
- **สถานะ:** แก้แล้วสำหรับ `--first-person-python` ใน PR #37 (`56575ca`, 55/55 unit tests OK)
- **วิธีไม่ให้ซ้ำ:** (1) ส่ง `output_block` ผ่าน TOOL-turn `inject` (status `TOOL` ใน `intervention_texts.py`) ไม่ใช้ `queue_steer` ขณะมี `stops |= ids.fence`; (2) ใช้ `in_fence` + `FIRST_PERSON_MAX_OPENS` แทน `seen_fence` แบบถาวรเพื่อไม่ให้ snippet ที่ quote ปิดตัวจับ mid-trace

### PB-39 ban หลัง `</think>` ที่ key ขยับเฉพาะระหว่าง request พลาดค่าที่พิสูจน์แล้วว่าผิดภายใน request
- **กรณี:** ban หลัง `</think>` ถือค่าที่พิสูจน์แล้วว่าผิดที่มันอ่านไว้ตอน key ขยับครั้งล่าสุด key คือจุดเริ่มคำตอบบนข้อความที่รับเข้ามาแล้ว
  (`Rollout._code_ban_build` ใช้ key `(answer_start(), code_returns)` บน `self.out`) เมื่อ model เขียน `</think>` ในคำตอบแล้วเขียนคำตอบต่อภายใน request
  เดียวที่ยังสร้างอยู่ key จะไม่ขยับจน request จบ ค่าที่ model ระบุเป็น output ของโปรแกรมในคำตอบก่อนเครื่องหมายนั้น (พิสูจน์แล้วว่าผิดตามการอ่านของ scorer เอง
  เมื่อเครื่องหมายทำให้ช่วงนั้นกลายเป็น thinking) จึงไม่ถูกเพิ่มเข้าไป และ ban ปล่อยให้ model เขียนค่านั้นในช่องคำตอบ
- **หลักฐาน (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti; stage A ของ PY4f-tc 1 จาก 4 คำตอบ 1 ข้อ 1 family; อ่านบน CPU 2026-12-12
  `cpu_checks_2026_12_12` ใน [`py4f-tc-stageA-pc.json`](../../results/modules-1205/py4f-tc-stageA-pc.json)):** `py2gen-186#102` (`py4fta`): ตัวอ่าน output ที่ระบุของ `--code-check` ระบุค่าสุดท้าย 5 ครั้งหลัง
  rewind ครั้งที่สอง 4 ครั้งก่อนเครื่องหมายในคำตอบที่ out 22,052; `py4f_replay.py` (อ่านค่าที่พิสูจน์แล้วว่าผิดก่อนเครื่องหมายตัวสุดท้าย) arm 2 ค่า และ ban
  ของมันตัด token ที่ model เขียนที่ 22,066-22,067 record ตอนรันจริง: `code ban: armed: 1 values proved false` ครั้งเดียว ban 16 ครั้ง ทุกครั้งเป็นการสะกด
  ของค่าที่ถูก step back (3 ครั้งในคำตอบสุดท้าย) `chosen_banned` 0 คำตอบจบผิด อีกสอง seed ที่ผิดของ stage A จบบนค่าที่ไม่เคยถูกระบุเป็น output
  จึงไม่เคยอยู่ในชุดค่าที่ ban arm (`false_values`: ระบุใน thinking, ถูก step back, ถูก return; ไม่ใช่ปัญหานี้)
- **สาเหตุ:** key อ่าน `self.out` ซึ่ง request ต่อให้ยาวขึ้นเฉพาะตอนจบ `channel_code_ban_step` ถือ reply token ของ request เองไว้แล้วสำหรับการอ่านของ ban
  แต่ไม่ใช้กับ key การที่เครื่องหมายและคำตอบสุดท้ายอยู่ใน request เดียวกันเป็นการอนุมานจาก `CHUNK` 1,024 นับจาก rewind ที่ 20,445 (ไม่ได้เก็บ log
  ของ request) ส่วนการ arm ครั้งเดียวเป็นข้อเท็จจริง
- **ยืนยันเป็นข้อเท็จจริงบน fake server (2026-12-12, CPU; [`pb39-ban-key.json`](../../results/modules-1205/pb39-ban-key.json),
  `tools/test_pb39_ban_key.py`):** ใช้ Channel, Shim และ Replay ของ fake server ใน process เดียวกับ `ChannelService` ตัวจริงและ Rollout ที่เปิด
  `--code-ban-read` คำตอบระบุ output ผิดค่าใหม่ เขียน `</think>` แล้วเขียนค่านั้นในช่องคำตอบ (ค่าสังเคราะห์) ป้อนเป็น request เดียว ban ที่ช่องคำตอบ
  ไม่เคยถือค่าใหม่ (arm ครั้งเดียว ตรงกับ record ของ `#102`) ป้อนแบบแยกที่เครื่องหมาย ban ถือค่านั้น อีกด้านหนึ่ง: ถ้าตอนเริ่ม turn ยังไม่มีอะไร arm
  request เดียวจะไม่ arm เลย (plan บอก `post_think_ban` false และ shim ถามอีกครั้งเฉพาะที่เครื่องหมาย ซึ่ง key ไม่ขยับ) ตัวควบคุมของตัวอ่านผ่าน
  (ค่าใหม่ถูกระบุก่อนเครื่องหมายในคำตอบ ไม่ใช่ก่อนจุดเริ่ม turn) **ระยะเอื้อมที่มีบันทึก:** 2 คำตอบ 2 ข้อของ arm ที่มี ban (`py2gen-16#2` บน `fresh94`,
  `py2gen-186#102` ใน stage A) ทั้งสองมีเครื่องหมายและช่องคำตอบใน request เดียว (อนุมานจาก `CHUNK` ไม่มี log ของ request) 0 คำตอบที่มีขอบ request
  คั่นกลาง; PY4e final 0 (HTTP, 176 คำตอบ 61 ข้อ); arm `-ref` (ban ถูกกักไว้) 2 คำตอบ 1 ข้อบน `fresh94` และ 0 บน PY4e final ส่วนคำตอบผิดอื่นของ arm ที่มี ban ที่ไม่ได้ถูกพิสูจน์ว่าผิดตอนเริ่ม turn: ตัวอ่านระบุค่าเฉพาะในคำตอบสุดท้ายโดยไม่มี
  เครื่องหมายตามหลัง 3 คำตอบ / 3 ข้อ (`fresh94`) และ 10 / 8 ข้อ (PY4e final) ซึ่งไม่ใช่ thinking การแก้ key จึงไปไม่ถึง และไม่เคยระบุเลย 26 / 10 ข้อ และ 89 / 37 ข้อ
  (รูปแบบเดียวกับ `#103` / `#107`)
- **สถานะ:** แก้แล้วบนเส้นทาง channel (2026-12-12, CPU; อยู่บน branch ของ subagent ยังไม่เข้า `main`): `Rollout.channel_code_ban_step` (เฉพาะ `--code-ban-read`) ขยับ key ไป
  หลัง `</think>` ที่อยู่ใน token ของ request เอง ในพิกัดเดียวกับที่ `answer_start()` จะได้หลัง `take()` (rebuild ครั้งเดียวต่อเครื่องหมาย จำนวน armed
  เท่ากับแบบแยก) โดยรับฐานของ request จาก service (`mip_channel` ส่ง `s['base']`) ask ที่ reader อ่านหลัง driver รับคำตอบไปแล้ว (หรือหลัง take ที่ตัดข้อความ) ใช้ `answer_start()` ตามเดิม
  ไม่มีจุดใหม่ใน engine (shim ถามทุกครั้งที่เจอ `</think>` อยู่แล้ว) parity ของ planner เหมือนเดิม (`merge_parity.py`: trigger 51,871 plan 26,695
  ไม่ต่าง; มันไม่เรียกขั้น ban จึงแสดงว่า planner ไม่เปลี่ยน ไม่ใช่ ban) branch ใหม่ผูกกับ `arm.code_ban_read` (arm `--code-ban` บน channel
  ใช้ key เดิม มี test) ค่า rebuild 37.8 ms ที่เครื่องหมายของ `#102` ราว 0.41 s ที่ 261,720 token (plan รอได้ 30,000 ms)
  **ยังเปิด:** เส้นทาง HTTP (`code_ban_step` ไม่มี channel) เมื่อไม่มีอะไร arm ตอนเริ่ม turn (ต้องหยุดที่ `</think>` ใน phase answer) และต้องมี
  frozen tree ใหม่กับ Q3 stamp ที่ไม่ข้ามขั้นใดก่อน live run ใด ๆ ที่ใช้มัน (ทำให้ "diff ตั้งแต่ `62a2258` ว่าง" ของ `fresh-1211` สิ้นสุดสำหรับขั้น fork)
- **วิธีไม่ให้ซ้ำ:** state ที่ผูก key กับเครื่องหมายต้องอ่านเครื่องหมายไม่ว่าข้อความที่มีมันจะอยู่ที่ไหน (รับเข้ามาแล้วหรือยังสร้างอยู่) replay ที่อ่านข้อความ
  ที่เก็บไว้ทั้งก้อน (`false_values` ของ replay ก่อนเครื่องหมายตัวสุดท้าย) มองไม่เห็นช่องนี้ จึงต้องเทียบการ arm ของ replay กับจำนวน `armed` ใน record
  ทีละคำตอบเมื่อใดที่ทั้งสองแยกกันได้

### PB-40 การเดิน trie หา candidate ของ ban อ่าน slot ใหม่ทั้งก้อนทุก node; ต้นทุนฝั่ง host ต่อ token โตตามความยาว slot
- **กรณี:** หลัง `</think>` `--code-ban-read` (`CodeBanRead.ban` -> `_cands`) เดิน trie ตัวอักษรของ vocabulary และเรียก `reach(s + p, value, kind)`
  ทุก node p ที่ผ่าน (ราว 11,500 ครั้งต่อขั้นบน pieces ของ 4B ตัวอักษรแรก 8,219 ตัว) และแต่ละครั้ง parse ข้อความ slot s ตั้งแต่ตัวแรก slot ที่ถือ tuple
  หรือ list ยาวจึงมีต้นทุน (จำนวน node x ความยาว slot) ต่อ token และ ban ทำงานทุก token ของคำตอบ
- **หลักฐาน (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; smoke ของ fresh-1211 2026-12-12 หยุดที่ 9/10 ยังไม่อ่าน):** fork smoke วิ่งราว 0.3 tok/s
  โดย GPU ว่าง py-spy บน fork ที่รันอยู่: 437 จาก 561 sample อยู่ใน `_cands` / `reach` และตัวอ่านของมัน `ban_step_ms` 8-10 s ต่อ token บน slot
  ของ tuple/list ยาว (วัดโดย master agent)
- **สาเหตุ:** การอ่านถูกต้องแต่ไม่ต่อยอด: item ที่เขียนไปแล้วถูกอ่านซ้ำสำหรับทุกส่วนต่อ ~11,500 แบบของข้อความ slot เดียวกัน และซ้ำอีกที่ token ถัดไป
- **การแก้ (2026-12-12, CPU; branch `pb40-ban-speed` ยังไม่เข้า `main`):** `code_check._Resume` อ่าน item ของ sequence ที่อ่านได้เท่าค่าของมันและจบที่
  comma ภายใน s ครั้งเดียวต่อข้อความ slot (`_commit`); ตัวอ่านทุกตัวมองเลย item ที่จบแล้วเพียงข้าม white space ไปถึงตัวอักษรถัดไป (comma) item เหล่านั้น
  จึงอ่านได้เหมือนกันในทุก s + p และการเดินของแต่ละ s + p เริ่มต่อจาก state นั้น (`_seq(..., start=)`) เส้นทางอื่นของ `_reach` เดินเหมือนเดิม state
  ขยับต่อเมื่อข้อความ slot ถัดไปต่อจากอันก่อน ที่ซึ่งการเดินเดิมอาจเกิน recursion limit ของ interpreter (หนึ่ง frame ต่อ item: ตรงนั้นมันตอบ 'unknown')
  จะถาม `reach` เดิม `_lit` ถูก memoise (ค่า หรือ error ที่ raise ซ้ำ) โค้ดเดิมเก็บไว้เป็น `CodeBanRead._ban_reference` / `_cands_reference` เป็น oracle
  **คำตอบเท่าเดิม:** `tools/test_pb40_ban_speed.py` เทียบ (ids, targets, reason) กับ oracle ทุก prefix ระดับตัวอักษรของคำตอบที่สร้างแบบ seeded (int, float,
  ค่าลบ, string ที่มี comma quote วงเล็บปีกกา escape, bytes, bool, None, tuple, list ซ้อน, tuple/list 40-300 item ใน `\boxed{}`, `[ANSWER]`, `==`,
  `returns`, fence; ค่าผิด 1-4 ค่าต่อกรณี) และเทียบ `_Resume.reach(p)` กับ `reach(s + p)` โดยตรง: ขนาดเต็ม (`MIP_PB40_LONG=1`) ban 23,683 ครั้ง
  การอ่าน 517,736 ครั้งเท่ากัน ต่างกัน 0; pieces ของ 4B เองทุกขอบ token ของคำตอบสั้นและกลาง กับ 3 ขอบที่สุ่มของ tuple 200 item และ list ซ้อน 100 item
  ban 699 ครั้งเท่ากัน **วัดได้ (CPU ของ host, vocabulary จริงของ 4B, process เดียว; วินาทีต่อการเรียก `ban` ก่อน -> หลัง):** box tuple 200 item
  เขียนไป 120 item 15.34 -> 0.195; เขียนไป 150 item ตรงที่ค่าผิดแยกทาง (ban 2 id) 17.39 -> 0.192; list ของ list 2 item 100 ตัวเขียนไป 50 8.61 -> 0.074;
  int สั้น 0.108 -> 0.038; tuple สั้น 0.353 -> 0.139 ต้นทุนต่อครั้งไม่โตตามความยาว slot อีก ที่เหลือคือความกว้างของ trie (หนึ่งการอ่านต่อตัวอักษรแรก)
- **พื้นที่เหลือหลังการแก้ (PB-40b, 2026-12-14, CPU; branch ของ worktree ยังไม่เข้า `main` ยังไม่อยู่ใน frozen tree):** คู่ fork ของ smoke2 บน
  `run-02fd0be` ยังติดที่ขั้น ban (`py4fta` `py2gen-58#2`: 1,273 s ใน 19,540 ขั้น median 1.35 ms max 1,955 ms; `py4fal` 1,403 s ใน 45,263 ขั้น)
  สาเหตุ อ่านบน stream ที่เก็บไว้โดยใช้ `code_check` ของ frozen tree เป็น oracle (`scripts/pc/pb40b_ban_replay.py`): ไม่ใช่ความยาว slot (ข้อความ slot
  ของขั้นที่ช้ายาว 0-105 ตัวอักษร) แต่เป็นความกว้างของ trie: ทุกขั้นที่ค่าที่พิสูจน์ว่าผิดยัง live ต้องอ่านราว 11,500 ครั้ง (ตัวอักษรแรก 8,219 ตัว) ราว
  80-110 ms ต่อขั้นบน thread เดียว คูณจำนวนค่าที่ live การแก้: `code_check._char_class`: เมื่อตัวอักษรเป็นตัวสุดท้ายของข้อความ ตัวอ่านเห็นมันผ่าน
  ตัวตนของมันเมื่อเป็น ASCII หรือเป็นตัวอักษรใน string ของค่า, `isalnum` / `isalpha` / `isdigit`, case map และ category เท่านั้น `_cands` จึงอ่าน
  ตัวอักษรหนึ่งตัวต่อหนึ่ง class ในแต่ละ node ของ trie (`_groups`) แล้วใช้ผลร่วมกัน; `CodeBanRead.ban` เก็บคำตอบของ slot ที่ต้องเดิน trie
  (จำกัดด้วย `BAN_MEMO_CHARS`) **คำตอบเท่าเดิม:** `tools/test_pb40b_ban_classes.py` (ทุกตัวอักษรของตัวอย่างจาก code space และตัวอักษรแรกของ 4B
  อ่านทีละตัวเทียบกับ class ของมัน ในทุกบริบทของไวยากรณ์), `test_pb40_ban_speed` ขนาดเต็มกับ pieces ของ 4B และ stream ที่เก็บไว้ทีละขั้นเทียบกับ
  `code_check` ของ 02fd0be: `py4fta` 15,201 ขั้น `py4fal` 13,516 ขั้น reference แต่ละอัน 354 ขั้น เหมือนกันทั้งหมด (ids, targets, reason)
  ต่างกัน 0 **วัดได้ (thread เดียว process เดียวกัน เก่าแล้วใหม่ทุกขั้น; ms):** `py4fal` p95 244.3 -> 0.42 รวม 433.9 s -> 24.0 s; `py4fta` p95
  89.6 -> 8.6 รวม 233.5 s -> 43.4 s; reference แต่ละอัน median 83.4 -> 17.1 รวม 21.1 s -> 5.2 s replay ครอบเฉพาะ token ที่เก็บไว้ (`py4fta`
  15,201 จาก 40,887 ขั้นของ live `py4fal` 13,516 จาก 45,263; reference 354 จาก 354 และ shadow ban 50 ตรงกัน): token ที่ live run rewind ไป
  ไม่มีอยู่ในไฟล์ใด
- **วิธีไม่ให้ซ้ำ:** การตรวจที่อยู่ในลูปต่อ token ต้องจับเวลาบน slot ที่ยาวที่สุดที่มันจะเจอก่อน live run (smoke ที่วิ่งได้เศษเสี้ยวของ tok/s ของการ์ดโดย GPU
  ว่าง คือต้นทุนฝั่ง host ให้อ่านด้วย profiler ก่อนอย่างอื่น)

### PB-41 socket ฝั่ง client ถูก abort ชั่วคราวระหว่างรัน ทำให้ `tir4b` ทั้งรันตาย; `send()` ไม่มี retry
- **กรณี:** `tir4b` ที่รันนานเป็น process เดียวที่ส่งทุก request ผ่าน `send()` (urllib; `sendall` บน connection ไม่มี retry เมื่อ connection error)
  socket ที่ถูก abort ฝั่ง client แม้ server ไม่ได้เป็นต้นเหตุ จะ raise ออกจาก `send()` และจบรันด้วย exit 1 ไม่ว่าจะเสร็จไปกี่คำตอบและ server จะปกติดีแค่ไหน
- **หลักฐาน (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti; frozen tree `run-62a2258`, runner `scripts/pc/py4f_stage1.sh`,
  `fresh-1211` stage 1 first pass, 2026-12-14):** first pass รันหนึ่ง chunk ต่อหนึ่ง ticket ของคิว heavy `c00` เสร็จเป็น
  `bed4/fp-py4fg-c00-r3` (07:55-08:52; tir4b exit 0, reader exit 0, คำตอบที่ไม่มี verdict 0, บรรทัด KV-pressure 0 ตามแพตเทิร์นของ `np_sweep.sh`
  `purging slot|failed to find|no space|kv cache full`) `c01` (`bed4/fp-py4fg-c01`, เริ่ม 09:07) หยุดที่ 18 จาก 90 คำตอบ (ราว 20 นาที) tir4b exit 1:
  `sendall` ของ client ใน `send()` (`tools/igc/tir4b.py` ราวบรรทัด 4446 ใน frozen tree) raise `ConnectionAbortedError` WinError 10053 log ของ server
  ไม่มี request ที่ถูกปฏิเสธ (ไม่มีบรรทัด 4xx / 5xx) request สุดท้ายจบปกติ แล้วตามด้วยบรรทัดของ channel "the service closed the connection" runner ของ stage หยุดด้วย
  exit 4 ตามที่ออกแบบ; engine lock ถูกปล่อย และไม่เหลือ llama-server สตริง 10053 ยังพบใน `llama.log` เก่าของรัน `bed4/cmp-*` (ฝั่ง server ยังไม่ได้ตรวจ)
- **กฎที่ตรึงก่อนอ่านอะไร:** การรันซ้ำที่ครบทั้ง chunk (`fp-py4fg-c01-r2`) นับเป็นทั้ง chunk; 18 คำตอบที่ได้มาครึ่งทางเก็บไว้บนดิสก์ ไม่รวมและไม่นับ (`fp_dirs` ของ bank
  รับเฉพาะโฟลเดอร์ที่ผ่าน `fp_done`) รันซ้ำไว้หนึ่งครั้งในคิว ถ้าพังแบบเดิมให้หยุดและส่งสาเหตุให้ Opus subagent เพราะการเพิ่ม retry ใน `send()` หมายถึง frozen tree ใหม่และ
  stamp ใหม่ (เป็นการตัดสินใจ ไม่ใช่การแก้เร็ว)
- **สาเหตุ:** ยังไม่ยืนยัน; ฝั่ง client abort connection ที่ server ตอบปกติไปแล้ว ว่าเป็นของ host (network stack ของ Windows, firewall หรือโปรแกรมความปลอดภัย,
  socket keep-alive ที่ถูกใช้ซ้ำหลัง server ปิดเพราะ idle) หรือไม่ ยังเปิดอยู่
- **ทางแก้ที่ควรชั่งต่อไป (ยังไม่สร้าง):** (a) retry `send()` เมื่อเจอ `ConnectionAbortedError` / `URLError` โดยที่ request เป็น idempotent (การ retry เปลี่ยน tir4b จึงต้องมี
  frozen tree และ stamp ใหม่); (b) ให้ runner ของ stage ใช้ `--resume` ของ tir4b (โค้ดกล่าวถึง `--resume goes on` หลัง drain) แทนโฟลเดอร์ `-rN` ใหม่
  เพื่อให้ chunk ที่หยุดไปทำต่อได้แทนที่จะเริ่มใหม่
- **การแก้ (2026-12-14, CPU; branch ของ worktree ยังไม่เข้า `main` ยังไม่อยู่ใน frozen tree):** ทางเลือก (a) จำกัดเฉพาะ request ที่ server รับไป
  ไม่ได้: `tir4b.http_send` ส่ง request เดียวกับของ urllib ด้วย http.client และส่งซ้ำหลัง `SEND_WAITS` (ตารางเดียวกับ `CONNECT_WAITS` ของ fork
  runner ราว 4 นาที) เฉพาะเมื่อ connect() ล้มเหลว หรือการเขียน request raise `ConnectionError` (10053, 10054, broken pipe): ชั้น HTTP ของ server
  เรียก handler ของ `/completion` หลังอ่าน body ครบเท่านั้น (cpp-httplib `Server::dispatch_request` ใน `C:/AI/llama.cpp-mip2`) จึงไม่มี slot เริ่ม
  และ channel ไม่เห็น `open` ความล้มเหลวหลังเขียน request ครบแล้ว raise เหมือนเดิม (planner ของ channel และ ban หลัง `</think>` อาจรับ token ของมัน
  เข้า rollout ไปแล้ว); time-out ไม่ retry `tools/test_pb41_send_retry.py`
- **ทาง fork ใช้การแก้เดียวกัน (2026-12-15, CPU; branch ของ worktree ยังไม่เข้า `main`):** stage ของ fork ส่งผ่าน `tree_post` ของ
  `scripts/pc/py4d_fork.py` (สำเนาใน runner repo) ซึ่งส่ง `tir4b.http_send` ของ frozen tree ให้ `connect_retry_post` เมื่อ tree นั้นมี ทาง fork และการรันของ
  tir4b เองจึงใช้กฎเดียวจากแหล่งเดียว (การเขียนที่ถูก abort ส่งซ้ำด้วย body และ seed เดิม, error ระหว่างอ่าน reply ไม่ส่งซ้ำ, ถูกปฏิเสธก่อนได้คำตอบใดให้ raise ทันที,
  time-out ไม่ retry, ใช้ `SEND_WAITS` ของ tree) tree ที่ไม่มี `http_send` รวมถึง `run-02fd0be` (tree ของขั้น fork ตาม A7 จนกว่า tree ใหม่จะผ่าน gate) ใช้นโยบายเดิม
  ไม่เปลี่ยน: connect ที่ล้มเหลว retry, การเขียนที่ถูก abort ยัง raise `tools/test_py4d_fork_post.py` (19 test; 5 test fail เมื่อเพิ่มแค่ hook, `ab6b2af`)
- **หมายเหตุ: ทาง fork เสียอะไรและยังได้อะไรเทียบกับนโยบายเดิม (2026-12-15 อ่านจากโค้ด):** บน tree ที่มี `http_send` connect ที่ TIME-OUT
  ไม่ถูก retry แล้ว: `http_send` raise ทันทีเป็น `URLError` ที่ห่อ `TimeoutError` (`tools/igc/tir4b.py:4008`) ขณะที่ `connect_retry_post` เดิม retry
  ทุก `OSError` ตอน connect รวม time-out (`scripts/pc/py4d_fork.py:126` ทางที่ tree ที่ไม่มี `http_send` รวมถึง `run-02fd0be` ยังใช้) WinError 10055
  (WSAENOBUFS) ตอน connect เป็น `OSError` ที่ไม่ใช่ time-out และไม่ใช่การปฏิเสธ จึงยังส่งซ้ำ `SEND_WAITS` เท่ากับ `CONNECT_WAITS` เดิม:
  (1, 2, 4, 8, 16, 32, 60, 60, 60) วินาที (`tir4b.py:3961`, `py4d_fork.py:79`) test: `tools/test_py4d_fork_post.py`
  `test_a_connect_time_out_is_raised_at_once`, `test_a_connect_failure_is_sent_again` (ENOBUFS)
- **พบอีก (fresh-1217 stage 1, 2026-12-19; build เดียวกัน, tree `run-62a2258`, RTX 5060 Ti):** `c05` (`bed4/fp-pyf17-c05`, เริ่ม 11:49)
  หยุดที่ 66 จาก 86 คำตอบหลังราว 80 นาที tir4b exit 1 ลักษณะเดียวกัน (`ConnectionAbortedError` WinError 10053 จาก `send()`; บรรทัดสุดท้ายของ
  log ฝั่ง server คือ "the service closed the connection" ของ channel) `c00`-`c04` (430 คำตอบ) จบโดยไม่เจอ frozen tree ไม่มี `http_send`
  จึงรัน chunk ใหม่ทั้งหมดเป็น `fp-pyf17-c05-r2` ตามกฎ stage 1 ของ A11 ("chunk ที่ล้มเหลวรันใหม่ใต้ชื่อว่างถัดไป"); 66 คำตอบที่ได้ครึ่งทาง
  เก็บไว้บนดิสก์ ไม่นับ ถ้า `-r2` ล้มแบบเดียวกัน stage หยุดแล้วกลับมาให้ตัดสินใจ
- **สถานะ:** สร้างการแก้แล้ว (ด้านบน); เปิดจนกว่าจะอยู่ใน frozen tree
- **วิธีไม่ให้ซ้ำ:** first pass ที่แบ่งเป็น chunk ต้องเขียนกฎการรันซ้ำทั้ง chunk ก่อนรัน (อะไรนับ อะไรเก็บไว้และไม่รวม) stage ที่รอด connection หลุดครั้งเดียวไม่ได้
  เป็นต้นทุนที่รู้ล่วงหน้าต่อ chunk ไม่ใช่เรื่องเซอร์ไพรส์

### PB-42 headroom ของ KV ถูกคิดจาก continuation ที่เก็บไว้ ไม่ใช่ peak ของคำตอบ
- **กรณี:** ขั้น fork คิดขนาด pool เป็น n คำตอบ (prompt + prefix) ที่ยาวสุดบวก headroom ต่อคำตอบ เทียบกับ `-c` ที่ใช้ `-kvu` headroom คือ continuation ที่ *เก็บไว้* ยาวสุดของ smoke (10,509, PY4e final)
  rewind ตัดข้อความที่ model เขียนไปแล้ว และระหว่างที่ข้อความนั้นยังอยู่ มันกินเซลล์ของ pool ที่ใช้ร่วมกัน ความยาวที่เก็บไว้จึงต่ำกว่าที่คำตอบต้องใช้ที่ peak
- **หลักฐาน (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti; room bank ของ `fresh-1211` 69 fork / 49 ข้อ, fork smoke2 บน development rows, 2026-12-14;
  [`py4f-fresh1211-peak-headroom.json`](../../results/modules-1205/py4f-fresh1211-peak-headroom.json)):** continuation ที่เก็บไว้ยาวสุดของ smoke 5,512; การโตสูงสุดเหนือ prefix ของ fork 11,264
  (`py4fta`, `py2gen-58#2`: ข้อความยาว 25,593 ก่อน rewind แรกและเก็บไว้ 3,659) บน room bank (prompt + prefix สูงสุด 41,305) หกคำตอบพอดีที่ 5,512 ที่เก็บไว้ (เหลือ 24,808) และไม่พอที่ 10,509 (ขาด 5,174) หรือที่ peak (ขาด 9,704);
  ห้าพอที่ peak (เหลือ 29,228) "หกพอ" ใน addendum ของ fresh94 มาจากความยาวที่สั้นกว่าของชุดนั้น
- **ทางแก้:** วัด headroom เป็น peak (`at + cut_tokens` ของแต่ละ answer act บน record ของ smoke) และคำนวณการพอดีบน bank จริงด้วย `scripts/pc/py4f_peak_headroom.py`; กฎที่ลงทะเบียนไว้ (10,509) ให้ `--live 5` ที่นี่ เมื่อนับ idle slot ของ np = live + 1 ด้วย (ภายใต้ `--no-cache-idle-slots` อาจยังถือคำตอบล่าสุดที่จบ: คำตอบยาวถัดไปบวก 5,512 ที่เก็บไว้)
  ห้าขาด 3,952 และสี่พอ เหลือ 34,980 ที่ peak (38,000 ที่ 10,509)
- **สถานะ:** ปิดสำหรับ `fresh-1211` ที่ **`--live 4` (np 5)** master agent และ advisor ตัดสิน 2026-12-14 ปักใน addendum A7 ของ read rules (live_rule: n ยาวสุด + n x 11,264 + idle slot);
  `py4f_fork.sh` ตั้งค่านี้ให้ชุดนั้นและปฏิเสธค่าอื่น peak ที่สังเกตได้เป็นค่ามากสุดของ 7 คำตอบที่มี act บน 2 ข้อ ไม่ใช่ขอบเขต และคำตอบของขั้น fork ที่วนไม่มี cap
- **วิธีไม่ให้ซ้ำ:** คิดขนาด pool ที่ใช้ร่วมกันจากจุดที่ยาวสุดที่คำตอบไปถึงก่อนถูกตัด ไม่ใช่จากที่มันเก็บไว้; คำนวณการพอดีใหม่บนความยาวของแต่ละชุดเอง
- **อัปเดต 2026-12-16, peak จาก smoke ของ LANTA เอง (4B NVFP4 W4A8 · llama.cpp+MIP · LANTA A100, job 6809505, `py4fal` ของ room bank smoke2b; [`peak-headroom-lanta.json`](../../results/lanta/rehearsal-2026-12-16/peak-headroom-lanta.json) ซึ่งบรรทัด `build` เขียนว่า PC layer: ผิดสำหรับ arm นี้ ซึ่งเป็นของ LANTA; ค่าที่เก็บไว้ 9,870 เป็นของ record บน LANTA):** การโตเหนือ prefix ของ fork ยาวสุดคือ **11,795** (`py2gen-58#2`: prompt 330, prefix 14,329, ข้อความยาว 26,124 ก่อน rewind เก็บไว้ 9,870) สูงกว่า 11,264 ของ smoke2 บน PC (`py4fta` คนละสภาพแวดล้อมและคนละ arm) ที่ 11,795 รวม idle slot room bank ยังรับ **live 4 ได้ เหลือ 28,498** (233,646 cell) live 5 ขาด 10,965 `--live 4` จึงยังใช้ได้กับคำตอบที่ขึ้นถึง peak แล้ว rewind **แต่ใช้ไม่ได้กับคำตอบที่ช้า** (PB-46 (i)): `py2gen-58#2` ของ job 6810310 ใช้ไปแล้วอย่างน้อย 40,200 cell (เกิน prompt และ prefix ราว 25,500) และตามเส้นที่ fit ไว้จะโตต่อจน pool ที่ใช้ร่วมกันเต็ม ไม่มี `--live` ค่าไหนครอบกรณีนี้ได้ ต้องเป็นกรณีหยุด การเปลี่ยน 11,264 -> 11,795 ใน A7 เสนอให้ master ใน A8 DRAFT (`live.peak_growth_PROPOSAL_2026_12_16`) ยังไม่รับใช้

### PB-43 กฎรันซ้ำของขั้น fork เก็บคำตอบที่ได้มาครึ่งทาง และ arm ที่ไม่เคยเริ่มหรือโฟลเดอร์ที่มีแต่ setup จบเป็นโฟลเดอร์ DONE
- **กรณี:** stage ที่รันซ้ำเฉพาะคำตอบที่ attempt ที่ตายระบุ (`--keys`) สมมติว่าทุก arm ที่ตายเขียน `arm.json` และ list ของ record arm ที่ exit ไม่ใช่ 0 เก็บและนับคำตอบที่จบไปแล้ว; arm ที่ไม่เคยเริ่มไม่มี list ของ key
  จึงไม่มีอะไรให้รันซ้ำ; โฟลเดอร์ที่มีแต่ `setup` (ล็อกถูกปฏิเสธ หรือ server ไม่ขึ้น) ถูกตัดสินว่าตายโดยไม่มี key
- **หลักฐาน (อ่านโค้ดที่ `60017ad`, คำตัดสินของ `py4f_dead.py` reproduced บนโฟลเดอร์ scratch บน CPU ไม่มี engine ส่วนขั้นของ `fork_one` ต่อจากนั้นอ่านจากโค้ด, 2026-12-14):** เมื่อ arm อ้างอิงตาย `py4f_dead.py` ให้ arm ที่ถูก ban มี `hit` 0 และไม่มีไฟล์ rerun-keys; `-r2` จึงเขียน list record ว่าง
  กับบรรทัด `tir4b exit 0` ให้มัน `read-ban` raise (ไม่ตรวจ exit) และ `DONE` ยังถูกเขียน โฟลเดอร์ที่มีแต่ setup (ล็อกถูกปฏิเสธ) ที่ตัดสินด้วย `py4f_dead.py --write` ได้ `DEAD` และไม่มี key และการรันถัดไปเสีย `-r2` กับสอง arm ที่ไม่ถูกรัน; server ที่ไม่ขึ้นตกไปที่ `DEAD` เดียวกันโดยไม่มีใครตัดสิน
- **กฎ (rule d ของ A5 ตามที่แก้ 2026-12-12 ยังใช้; master agent และ advisor ตัดสิน 2026-12-14 ปักใน addendum A7 ก่อนมีคำตอบ fork ใดของ `fresh-1211`):** การรันซ้ำ (`-r2`, `-r3` ไม่เกินสองครั้ง)
  สร้างใหม่เฉพาะคำตอบที่ไม่มี record ครบและถูก hit ไม่รันคำตอบ sticky ซ้ำ; คำตอบที่จบแล้วของ arm ที่ตายยืนอยู่; อ่าน stage รวมทุก attempt; คู่นับก็ต่อเมื่อทั้งสอง arm มีคู่นั้น ข้อความ 2026-12-14
  "arm ที่ตายถูกรันซ้ำทั้งก้อน คำตอบครึ่งทางไม่นับ" และขั้นตอนมือ (ย้ายโฟลเดอร์ไปเป็น `<folder>-deadN`) ถอนแล้ว เพราะจะสุ่มคำตอบ sticky ใหม่
  ([แผน modules, PY4f, "The fork stage's failure path"](../plans/2026-12-02-modules-master-plan.md))
- **การแก้ (runner บน main, 2026-12-14; `tools/test_py4f_fork_failpath.py` 18 test, 15 test fail บน runner ของ `4141d51` ที่เพิ่มแค่ hook ของ test):** `py4f_dead.py` คาดหวัง arm ที่ไม่มี `arm.json` ทั้งก้อน
  (`--bank` หรือ rerun keys ของมันจาก attempt ก่อน) มันจึงเป็น hit และรันครบ; arm ที่ไม่มีอะไรให้รันซ้ำได้ record ว่างและไม่มีบรรทัด exit ที่เขียนเอง; ล็อกถูกปฏิเสธ (exit 3) หรือ server ไม่ขึ้น
  ทิ้งโฟลเดอร์ที่ไม่มี arm ใดเริ่ม ไม่ตัดสิน และใช้ซ้ำโดยไม่เสียสิทธิ์รันซ้ำ; `DONE` เมื่อ attempt สุดท้ายถูกตัดสินว่าไม่ตาย ทุกคำตอบของ bank มี record ในแต่ละ arm รวมทุก attempt
  (`py4f_dead.py --complete`) การรันครั้งสุดท้ายของแต่ละ arm จบ `tir4b exit 0` และ `read-ban` / `read-pair` exit 0 เท่านั้น; `dead.json` นับคำตอบของแต่ละ arm ที่บรรทัดตายแต่ละบรรทัด
  (ที่วางกลางทางได้ด้วยเวลา wall แยกจากที่ไม่มี record) และขอบ min(live, ที่ขาด) เมื่อตายด้วย exit;
  `py4d_fork.load_chain` อ่าน arm ที่ไม่เคยเริ่มใน attempt ที่ตายว่าไม่มี record
- **สถานะ:** ปิดใน runner (ยังไม่มีคำตอบ fork ใดของ `fresh-1211`) สองคำถามที่เปิดไว้ข้างกัน advisor ตัดสินแล้ว 2026-12-15 ปักใน A7 `decided_2026_12_15` โดยไม่แก้โค้ด:
  (a) arm ที่เขียน record ครบแล้ว exit ไม่ใช่ 0 ยังทำให้ runner หยุด; master อ่านเฉพาะ log ของมัน ไม่เปิดคำตอบ และ arm นั้นนับ (บันทึก exit ไม่เสียสิทธิ์รันซ้ำ; `read-ban` / `read-pair` ยังต้อง exit 0)
  ก็ต่อเมื่อ exit อยู่หลัง record สุดท้าย (บรรทัด `M/M done` สุดท้ายมาก่อน traceback) และทุก record ครบ (`missing` ว่างใน `dead.json`; `--complete` exit 1 กับ arm แบบนี้โดยออกแบบ
  จึงอ่านแค่เหตุของมัน) นอกนั้นนำกลับมา; ใครรันการอ่านต่อ (runner ไม่รันและไม่เขียน `DONE`) ยังไม่ได้ตัดสิน; (b) การหยุดเมื่อถึงเวลาจำกัดใช้นาฬิกาอย่างเดียวและเป็นบรรทัดตาย: คำตอบกลางทางไม่มี record จึงเป็น hit และถูกสร้างใหม่ใน `-r2`
  runaway ยังผิด และหลังหยุดปล่อย engine lock และไม่เหลือ llama-server การทดสอบ runaway คือการทดสอบ sticky ของ `py4f_dead.py` เท่านั้น (record ที่จบ `length` / `loop uncaught` หรือผู้กิน pool)
  ซึ่งชี้คำตอบที่ยังสร้างอยู่ตอนหยุดไม่ได้ (ไม่มี record; `RUNAWAY_TOKENS` ตั้งเฉพาะ cut row) คำตอบที่วนอยู่กลางทางตอนนาฬิกาหยุดจึงเป็น hit: บันทึกช่องว่างนี้ไว้ ไม่ได้ตัดสิน และไม่เพิ่ม threshold
- **การหยุดด้วยนาฬิกา แทนที่แล้ว (advisor, 2026-12-15 ช่วงหลังของวันเดียวกัน; A7 `clock_stop_2026_12_15` ซึ่งระบุประโยคที่ถูกแทน รวมถึง "ใช้นาฬิกาอย่างเดียว ...
  เป็นบรรทัดตาย" ของ (b); ข้อความข้างบนคงตามที่เขียน):** ไม่หยุดด้วยนาฬิกาตราบที่ `M/M done` หรือ token ของ arm ยังขยับ เวลา 22 / 24 ชั่วโมงเป็นจุดดู ไม่ใช่จุดหยุด
  ที่หยุด arm ได้มีแค่กฎของ `stall_kill.sh` เอง (tir4b เขียน "the KV pool is full" แล้วไม่มีคำตอบใดจบนาน 2,700 วินาทีนับจากบรรทัดแรกแบบนั้นหลังคำตอบที่จบล่าสุด;
  `stall_kill.sh:19-21` 45 นาทีที่ตั้งก่อนอ่าน arm ใด `:6`): เป็นบรรทัดตายที่ไม่มี runaway โดยนิยาม ทุกคำตอบกลางทางเป็น hit อ่านจากโค้ด ไม่ใช่การรัน: runaway ที่
  `--live 4` (np 5), `-c 262144`, `-kvu` ได้ record `length` ก็ต่อเมื่อเหลืออยู่ลำพังใน pool (`tir4b.py:1559-1561`, `:1632-1634`); เมื่อมีคำตอบอื่นกลางทาง pool ที่ใช้ร่วมเต็มก่อน
  และ llama-server ส่ง error "Context size has been exceeded." ให้ทุก slot ที่ทำงาน (`C:/AI/llama.cpp-mip2` `tools/server/server-context.cpp:3603-3635` หลังคู่ KV retry
  `src/llama-context.cpp:1766` และ `server-context.cpp:3644`); tir4b ส่งใหม่หลัง 30 วินาที ไม่เกิน 120 ครั้ง (`tir4b.py:3955-3988` ใน fork tree `run-02fd0be`) และถ้า `stall_kill` หยุด arm ก่อน runaway
  ไม่มี record: คือทางผู้กิน pool ตรงนั้น `judge` เคยระบุคำตอบกลางทางที่มี record ยาวสุดเป็นผู้กิน pool คำตอบข้างเคียงที่จบแล้วจึงอาจถูกตรึงว่าผิด ตอนนี้ (`py4f_dead.py`,
  `964830d`, `1c7d052`) ไม่ระบุคำตอบที่มี record ใดเมื่อมีคำตอบกลางทางที่ไม่มี record และยังระบุตัวที่ยาวสุดเมื่อทุกคำตอบกลางทางมี record (`tools/test_py4f_dead.py`:
  `test_a_pool_filler_with_no_record_makes_no_recorded_answer_sticky` fail บน `7ec2bd5`; `test_every_answer_recorded_and_none_reaching_the_count_names_the_longest`)
  ที่ขนาด peak คำตอบอื่นสามอันถือได้ 149,561 เซลล์ runaway จึงอาจถือแค่ 112,583 ตอน pool เต็ม ต่ำกว่าเส้นเกินครึ่ง (131,072): บรรทัดนั้นจึงไม่ระบุผู้กิน pool เลย
  pin (a) (`a_exit_after_every_record`, `a_how_read`) คงเดิมไม่เปลี่ยน ถ้ายังมีการหยุดด้วยมือ (ที่คนหรือ coordinator ทำ ไม่ใช่ arm ที่ตายเอง): คำตอบที่ไม่มี record หลัง `-r3` ให้คะแนนแบบคำตอบ `length` ไม่ว่า arm ใด
  คู่ของมันอยู่ในการนับและรายงานแยก; `read-ban` ยังไม่ทำแบบนี้ (ยังรายงานคู่แบบนี้เป็น unmeasured)
- **ไม่มี record หลัง `-r3` ทุกการหยุด (advisor, 2026-12-15; A7 `no_record_2026_12_15` ซึ่งระบุประโยคที่ถูกแทน รวมถึงขอบเขตเฉพาะการหยุดด้วยมือและ "`read-ban` ยังไม่ทำแบบนี้" ข้างบน):**
  ไม่ว่าอะไรหยุด attempt (`stall_kill`, `post_waiting` ครบ 120 ครั้ง, การหยุดด้วยมือ, crash หรืออื่นใด) คำตอบที่ไม่มี record หลัง `-r3` ให้คะแนนเป็น `length` ใน arm ของมัน คู่ของมันอยู่ในการนับ
  และใน stop check right->wrong และ list แยก (`attempts.no_record_pairs`); สร้างใน `py4d_fork.load_chain` / `read_ban` / `read_pair` แบบ test ก่อน (`tools/test_py4f_dead.py` Chain fail บน `37f8488`)
  hit answer ที่มี record ใน attempt สุดท้ายที่ตายยังเป็น unmeasured (ยังไม่ได้ตัดสิน) และ key ที่ไม่มี record ซึ่งอีก arm เป็นคำตอบแบบนั้นออกจากคู่ไปด้วย (list ใน
  `attempts.no_record_with_unmeasured_partner`; ยังไม่ได้ตัดสิน) ความคืบหน้าสำหรับกฎนาฬิกา: mtime ของ `<attempt>/<arm>/records.json` ที่ขยับคู่กับบรรทัด `N/M done` ใหม่
  (`py4d_fork.py:761-771`; เฉพาะคำตอบที่จบ ไม่เกินครั้งละ 30 วินาที; คำตอบที่จบภายใน 30 วินาทีนั้นถูกเขียนเมื่อมีคำตอบจบถัดไป การหยุดก่อนหน้านั้นจึงทิ้งมันไว้โดยไม่มี record)
- **แคบลงและตัดสิน (advisor, 2026-12-15 ช่วงหลัง; A7 `cap_2026_12_15` ซึ่งระบุสิ่งที่ถูกแทน รวมถึงขอบเขต "ไม่ว่าอะไรหยุด" และข้อ 30 วินาทีข้างบน):** คำตอบที่หายคือ PB-44 แก้แล้ว;
  placeholder `length` เฉพาะคำตอบที่เริ่มแล้วใน `-r3` ของ arm นั้น (`begun.json`, `begun_no_record` ของ `dead.json`) และเฉพาะ chain ที่ `-r3` นอกนั้นปฏิเสธ; arm ที่ไม่เริ่มใน attempt ใดถูกปฏิเสธ;
  key ที่ไม่เคยเริ่มออกจากคู่และ list; ไม่สร้างคะแนนให้คู่ unmeasured หรือคู่ผสม: `pass_bound` นับเป็นการแพ้ของ arm ที่ ban ('unresolved' ถ้าไม่ผ่านแค่ข้อนี้ ไม่ใช่ stop) และคู่ผสมฝั่ง ban ถูก flag ให้ master
- **วิธีไม่ให้ซ้ำ:** ทุก arm ของการรันซ้ำต้องคาดหวังจากแผนของ stage ไม่ใช่จากที่ attempt ที่ตายบังเอิญเขียนไว้; เขียนเครื่องหมาย `DONE` หลังการอ่านจบด้วย exit 0 เท่านั้น

### PB-44 การรัน fork เขียนคำตอบที่จบแล้วไม่เกินครั้งละ 30 วินาที คำตอบที่จบในหน้าต่างนั้นจึงไม่มี record เมื่อ arm ถูกหยุดต่อมา
- **กรณี:** การรันที่บันทึกคำตอบที่จบแล้วตามเวลา (หรือเฉพาะตอนจบปกติ) ทำคำตอบที่จบหลังการบันทึกครั้งล่าสุดหายเมื่อถูกหยุด (raise หรือ kill) กฎรันซ้ำจึงถือว่าคำตอบนั้นไม่มี record
  (hit, รันซ้ำ และหลังการรันซ้ำครั้งสุดท้ายถูกให้คะแนน `length`)
- **หลักฐาน (อ่านโค้ดและ test บน CPU, 2026-12-15 ไม่มีการรัน):** save ของ `cmd_run` ใน `py4d_fork.py` คืนค่าทันทีถ้ายังไม่ครบ 30 วินาทีจากครั้งก่อน (คัดลอกจาก save ของ `tir4b`
  `90b7a64` มาไว้ใน `095481c` ไม่มีเหตุผลบันทึก) และ save สุดท้ายอยู่หลัง `finally` drive ที่ raise จึงข้ามมัน; RunSave ใน `tools/test_py4f_dead.py` บน `bdc756c`: สองคำตอบจบในหน้าต่าง
  แล้ว drive raise เหลือ record บนดิสก์ 1 จาก 2
- **การแก้ (advisor, 2026-12-15; A7 `cap_2026_12_15` ข้อ 1; `py4d_fork.fork_saver` / `drive_saving`):** เขียน record ทุกครั้งที่มีคำตอบจบ แต่ละไฟล์ผ่าน `run_writer.write_atomic`
  และ save สุดท้ายอยู่ใน `finally` โดยปิด service ได้แม้ save raise; `taskkill //F` ไม่รัน `finally` การเขียนทุกครั้งที่จบจึงเป็นสิ่งที่ครอบการหยุดของ `stall_kill` save ของ `tir4b.py`
  และ `fork_resume.py` ยังมีหน้าต่างเดิม (ไม่แตะ)
- **วิธีไม่ให้ซ้ำ:** การรันที่ record ของมันใช้ตัดสินคะแนน เขียนคำตอบแต่ละตัวทันทีที่จบ แบบ atomic; ใช้ตัวจับเวลาเฉพาะกับสิ่งที่สร้างใหม่ได้

### PB-45 ยังอธิบายไม่ได้: `tools.test_code_check.EndToEnd.test_run` fail หนึ่งครั้งใน suite เต็มบน `37f8488` แต่ผ่านเมื่อรันเดี่ยวและบน `5317b1b`
- **กรณี:** test ที่รัน `tir4b run --server --channel --stream-detect` กับ fake llama-server และ box จริง อาจ fail ใน suite เต็มแต่ผ่านเมื่อรันเดี่ยว บนโค้ดที่ `tools/igc` ไม่เปลี่ยน
- **หลักฐาน (coordinator รายงาน 2026-12-15; ผู้เขียน entry นี้ตรวจ diff เอง):** suite เต็มบน `37f8488` (ticket `mip-suite-main-b01cb01`) fail หนึ่งครั้งที่ `tools/test_code_check.py:1274`
  `(ev['stated'], ev['box'], ev['applied']) == ("'cab'", BOX, True)` (`BOX` = `"'bca'"`) ได้ `applied` เป็น False; test เดียวกันผ่านเมื่อรันเดี่ยวทันทีหลังจากนั้น (78.7 วินาที) และผ่านใน suite บน `5317b1b`;
  `git diff 5317b1b 37f8488 -- tools/igc` ว่าง (ตรวจแล้ว: สิบไฟล์ที่ต่างเป็น docs, results, `scripts/pc` และไฟล์ test สองไฟล์)
- **สาเหตุ:** ยังไม่พบ สาเหตุเรื่องเวลา (step ของ channel มาช้าเมื่อ suite โหลดหนัก) เป็นการเดา ไม่ใช่ข้อค้นพบ; ยังไม่มีสิ่งที่อ่านแล้วแสดงเช่นนั้น
- **รูปเทียบกับ PB-47 (ตรวจ 2026-12-15 ใน `modules-cpu/suite/suite-b01cb01.log` เฉพาะบล็อก assertion):** รูปเดียวกับที่ `test_search_steer` fail บน LANTA:
  event ของการกระทำมีอยู่ แต่ `applied` เป็น False `("'cab'", "'bca'", False)`; thinking ที่เก็บไว้ของเทสต์เขียนบรรทัดผิด ตามด้วยอีกหนึ่งบรรทัด แล้วจึง `</think>`
  ถ้า service ตาม shim ไม่ทันเพราะ suite โหลดหนัก driver จะรับ `</think>` นั้นก่อน step back ซึ่งคือเส้นทางของ PB-47 **สอดคล้องกับ PB-47 แต่ยังไม่ได้แสดง:** log มีแค่ assertion
  ไม่มีเหตุผล `not_applied` ของ event (`no plan: the service made none` จะเป็น PB-47; `no plan in time` หรือ `dropped` จะเป็นเรื่องการรอ plan)
- **สถานะ:** ยังอธิบายไม่ได้ เปิดอยู่ **กฎจนกว่าจะอธิบายได้:** suite ที่รันก่อน fork `--go` ต้องสะอาด หรืออ่านและระบุทุก failure (assertion ของมัน, ซ้ำหรือไม่เมื่อรันเดี่ยวและใน suite, และ diff ของโค้ดที่มันรัน);
  failure ที่ไม่ซ้ำบันทึกไว้ที่นี่ ไม่ทิ้งว่าเป็น flake
- **วิธีไม่ให้ซ้ำ:** test ที่ผลขึ้นกับ step ของ channel ที่ทำงานจริง ควรบันทึกสิ่งที่เห็นเมื่อ fail (event และเวลา) เพื่อให้ failure ครั้งเดียวอ่านได้

### PB-46 LANTA เป็นสภาพแวดล้อมใหม่: stage ที่เขียนและผ่านเกณฑ์บน PC layer เจอ OS อื่น MathBackend อื่น การ์ดอื่น และที่วางของ reader อื่น
- **กรณี:** stage ที่สร้าง ทดสอบ และผ่านเกณฑ์บน PC layer (Windows กับ Git Bash การ์ดผู้บริโภคสองใบ CUDA MathBackend API reader อยู่เครื่องเดียวกัน) ถูกย้ายไปซูเปอร์คอมพิวเตอร์ (Linux, build `sm_80` ของ A100, คิว,
  partition ฟรี, reader ไม่อยู่บนเครื่องนั้น) ทุกอย่างที่ stage สมมติไว้เกี่ยวกับ PC ในโค้ด ในเทสต์ หรือใน label กลายเป็นจุดที่พังหรือชี้ผิดได้
- **หลักฐาน (2026-12-15; 4B NVFP4 · llama.cpp+MIP · LANTA A100; coordinator อ่าน, [บันทึก](../../results/lanta/smoke2b-2026-12-15/README.md)):** fork smoke2b รันบน `gpu-limited` ฟรีของ LANTA (job 6809505
  และ 6809517, 0.00 SHr, ราว 10 นาทีต่อ job) `pass-check` PASS ทั้งสองคู่ ทุก arm exit 0 record ครบ บรรทัด KV error 0: **การย้ายใช้ได้** สิ่งที่ต้องมี: (a) **การย้าย:** CUDA MathBackend ของ frozen tree ใช้ได้เฉพาะ Windows
  arm จึงรัน backend Fraction (`FK_EXPR_DEVICE=fraction`; PC รัน `MIP_EXPR_DEVICE=cuda`) smoke steer 0 ค่า จึงไม่ได้เทียบค่าของสอง backend; server เป็น build `sm_80` ของตัวเอง (sha256 `de6ea8f518ef7166`) GGUF เท่ากับของ PC;
  (b) **ขั้นจบด้วย reader:** API reader และ key อยู่บน PC เท่านั้น โฟลเดอร์ของ LANTA จึงจบที่ `READER-PENDING` และ `scripts/lanta/finish-on-pc.sh` copy กลับแล้วรัน reader บน PC ซึ่งเป็นที่เขียน `DONE`;
  (c) **เทสต์ที่ใช้ได้เฉพาะ PC และ fail บน Linux:** `tools.test_pc_launchers` `FirstPassLauncher` fail 19 ตัว (ก่อนหน้านี้เขียนไว้ 18 แก้เมื่อ 2026-12-15 ตามที่ coordinator นับจาก log ของ LANTA) ซึ่งพึ่ง `/proc/winpid` และ `engine_lock.py` (engine lock ของ Windows); `tools/test_stall_kill.py` กันการหา pid ไว้แล้วด้วย
  `skipUnless(os.name == 'nt')` (d) **เทสต์ `EndToEnd` สองตัว fail ใน suite job 6809504 ของ LANTA** (`test_py4_fork.EndToEnd.test_arms` และ `test_search_steer.EndToEnd.test_run`) **พบสาเหตุแล้ว (PB-47):** socket ของ channel ใน fake shim ไม่ได้ตั้ง `TCP_NODELAY` บน loopback ของ Linux ทุกข้อความจึงรอราว 40 ms
  (ask ละ 34-48 ms ใน probe job 6809869 เทียบกับไม่เกิน 1.1 ms บน PC) service จึงอ่านเจอการกระทำใน thinking หลังจาก driver รับ reply ที่เขียน `</think>` ไปแล้ว และการตัดทิ้ง phase ไว้ที่ `answer`
  (search: `no plan: the service made none`; V1: ไม่มี `verified candidate close`) แก้แล้วบน branch ที่ `9e61059` ยืนยันบน LANTA แล้ว (probe job 6809904 แบบ nagle และ nodelay: รัน 2 ตัว ล้ม 0 ทั้งสองแบบ ([gates README](../../results/lanta/gates-2026-12-15/README.md), แถว job 6809904; อัปเดต 2026-12-16))
- **สาเหตุ:** PC layer ไม่ใช่ "สภาพแวดล้อม" แต่เป็นสภาพแวดล้อมหนึ่ง และชิ้นส่วน Windows ของมัน (การหา pid, engine lock, CUDA backend) อยู่ในเทสต์และสคริปต์ที่อ่านเหมือนใช้ได้ทั่วไป parity แบบ greedy ของ 2026-12-15 เป็น NOT_IDENTICAL
  token ของ LANTA จึงไม่ใช่ของ PC
- **การแก้หรือสถานะ:** บันทึก smoke แล้ว; เทสต์ที่ใช้ได้เฉพาะ PC อยู่ในรายการข้างบน ยังไม่ได้กันหรือ skip บน Linux (เปิดอยู่: master ตัดสิน: กันแบบ `test_stall_kill` หรือรัน suite บน LANTA โดยตัดมันออกแล้วบอกไว้);
  fail ของ `EndToEnd` สองตัวพบสาเหตุแล้ว (PB-47) รอผลยืนยันการแก้บน LANTA; สิ่งที่ขั้น fork ของ `fresh-1211` บน LANTA ยังต้องมีก่อน `--go` (กฎ shard จำนวนชั่วโมง การจัดชั้นของ Slurm `TIMEOUT` backend Fraction label ขั้นจบด้วย reader)
  อยู่ใน [แผน modules](../plans/2026-12-02-modules-master-plan.md) Next up ข้อ 1
- **อัปเดต 2026-12-16 (CPU, subagent; อ่านจากโค้ดและทดสอบแบบปิด ไม่ได้รันอะไรบน LANTA):** พบสมมติฐานของ PC อีกสามข้อบนทางของขั้น fork ไป LANTA แต่ละข้อแก้แบบ test ก่อน (e) **`TIMEOUT` ของ Slurm มาถึง runner เป็น SIGTERM** (SIGKILL ตามใน 30 วินาที): trap ของ `py4f_fork.sh` ฆ่า server แล้วทำงานต่อ TERM ที่ตกระหว่าง arm (การวนเช็กทุก 60 วินาทีของ stall watcher) จึงเริ่ม arm ที่มี ban ภายใน 30 วินาทีนั้น ทิ้งโฟลเดอร์ที่ยังไม่ถูกตัดสิน; ตอนนี้ trap ทำเครื่องหมาย attempt (`TERM`, `stopped_by` ใน `dead.json`) ไม่เริ่ม arm หรือ bank ถัดไป และตัดสิน attempt ทันที (`tools/test_py4f_fork_failpath.py` SlurmStop) (f) **ขั้นจบด้วย reader อ่านแค่ attempt สุดท้าย:** `finish-on-pc.sh` รัน API reader และ gate ว่าไม่มี reply ที่ขาด verdict เฉพาะโฟลเดอร์สุดท้ายของสาย แต่บน LANTA ไม่มี attempt ใดมี verdict หลัง `-r2` record ที่เก็บไว้ของ attempt แรกจึงไม่มี verdict; ตอนนี้อ่านทุก attempt (และ `pass-check.sh` นับ record ทั้งสาย) (g) **ban step ไม่ได้เป็นตัวจำกัดบน LANTA** (จริงเฉพาะคำตอบของ 2026-12-15 ที่ reply ยาวไม่เกินราว 10k token; กลไกที่ประโยคท้ายข้อนี้บอกไว้ถูกถอน ดู (i)): ชั่วโมงของ A7 สมมติว่า arm ที่มี ban ถูกจำกัดด้วย ban step ที่ทำทีละอัน (351-389 วินาทีต่อคำตอบที่ถึง ban บน PC); smoke ของ LANTA ใช้ ban step 43 และ 67 วินาทีใน arm ของ room ที่ยาว 278 และ 363 วินาที จึงคำนวณชั่วโมงใหม่จากวินาทีของ arm บน LANTA เอง (`scripts/lanta/fork_hours.py`) และ: `FirstPassLauncher` ข้ามเมื่อไม่ใช่ Windows (c) ส่วน `lark` ไม่มีทั้งสองเครื่อง (test livebench สองตัวข้ามทั้งคู่)
- **อัปเดต 2026-12-16, rehearsal ของ TIMEOUT ครั้งแรก (LANTA job 6810052, ชุด `smoke2b-to`, TIMEOUT 00:05:22 กลาง arm ที่มี ban ของ room; master agent อ่านบน LANTA):** ไม่มี `TERM`, `DEAD` หรือ `dead.json` และบรรทัดของ batch shell หลัง runner (`py4f_fork.sh exit` ใน `smoke-fork.sbatch`) ไม่ถูกพิมพ์ (h) **สาเหตุจากโค้ด:** batch shell รัน runner แบบ foreground โดยไม่มี trap (`scripts/lanta/smoke-fork.sbatch` บรรทัด `bash .../py4f_fork.sh --go`) SIGTERM จึงจบมันทันที batch step จบ แล้ว slurmstepd ฆ่าทุก process ที่เหลือ ขณะที่ trap ของ runner ถูก bash เลื่อนไว้จนกว่า arm ที่รันแบบ foreground (subshell `( ... $F run ... )` ใน `py4f_fork.sh`) จะจบ test แบบปิดของ (e) ส่งสัญญาณให้ runner ตัวเดียว จึงมองไม่เห็นข้อนี้ **การแก้ (test ก่อน, `tools/test_py4f_fork_failpath.py` SlurmJobEnd ซึ่งเล่นการจบ job แบบ slurmstepd: SIGTERM ไปทุก process หรือไป batch shell ตัวเดียว และ SIGKILL ทันทีเมื่อ batch shell จบ):** batch shell รัน runner ผ่าน `scripts/lanta/term-forward.sh` (background, trap, ส่งต่อ, รอจนจบจริง); runner รัน arm แบบ background แล้ว `wait` (สัญญาณที่มี trap ตัด `wait` ทันที) และ trap หยุด arm; SIGTERM ครั้งที่สองหลังหยุดแล้วถูกละไว้ระหว่างตัดสิน; job ของ fork ขอ `#SBATCH --signal=B:TERM@300` (การตัดสินวัดได้ 5.2 วินาทีบน room bank 146 คำตอบที่มี server log 438 MB บน PC) **วิธีไม่ให้ซ้ำ:** test สัญญาณส่งสัญญาณแบบที่ scheduler ส่ง (ไปทุก process และไป batch shell) ไม่ใช่ไป process ที่เลือกไว้ตัวเดียว
- **อัปเดต 2026-12-16, rehearsal แบบ `-t 9` / `-t 11` และคำตอบที่ช้า (LANTA job 6810307 ที่ `-t 9`, `-r2` ของมัน 6810310, 6810311 ที่ `-t 11`, `-r2` ของมัน 6810313; [บันทึก](../../results/lanta/rehearsal-2026-12-16/README.md); master agent รัน job เอง subagent อ่านโฟลเดอร์ที่คัดลอกกลับมา อ่านแค่จำนวนและเวลา):** ทางหยุดทำงานตามที่สร้างไว้: TERM ล่วงหน้าที่มาตกระหว่าง arm และที่มาตกกลาง arm ที่มี ban ถูกตัดสินภายในวินาทีเดียวกันทั้งคู่ และ `-r2` ผ่าน PASS (i) **คำตอบที่ช้าหลัง `</think>`:** ใน job 6810310 (`-r2` ของ arm ที่มี ban ของ room) คำตอบ `py2gen-58#2` ยังไม่จบตอน TERM ล่วงหน้ามาถึง ทั้งที่ผ่านไปแล้วอย่างน้อย 3,236 วินาที request ของมันเองที่รันอยู่ slot เดียว ใช้ 154 ms ต่อ token ที่ 32k cell และ 231 ms ที่ 40k เส้นที่ fit จากค่าเหล่านี้ไปถึงราว 167k cell เมื่อครบ 24 ชั่วโมง ถ้าอยู่ลำพังก็ยังไม่เต็ม pool 262,144 cell แต่ภายใต้ `-kvu` pool ใช้ร่วมกัน ถ้า slot อื่นถือคำตอบที่ยาวที่สุดของ bank room (เลขคณิตของกฎ live ใน A7: prefix สามอัน การเติบโต 3 x 11,264 และ slot ว่าง รวม 178,953 cell) pool จะเต็มที่ราว 83k cell คือราว 18,800 วินาทีหลังคำตอบเริ่ม ตามเส้นนั้น ตอนจบจึงเป็นได้ทั้ง TIMEOUT (คำตอบเป็น `hit` ถูกรันใหม่) หรือ pool เต็มแล้ว `stall_kill` (คำตอบเป็นตัวทำ pool เต็ม เป็น sticky) แล้วแต่ว่า slot อื่นถืออะไรอยู่ในตอนนั้น ระหว่างนั้นคำตอบอื่นของ arm เดียวกันช้าลงพร้อมกันไปด้วย ค่ากลางราว 7 เท่าต่อ token ที่เก็บไว้ เทียบกับรอบที่เร็วที่สุดของ key เดียวกันบน LANTA **ต้นทุนไม่ได้อยู่ที่ decode:** prompt eval ทีละ token ใน log ของ server ยังอยู่ที่ 29-45 ms ที่ 16k-40k cell และ `-r2` ของ job 6810313 decode ได้ 18-26 ms ต่อ token ต้นทุนอยู่ที่การรอก่อน sample แต่ละ token: หลัง `</think>` เมื่อเปิด post-think ban อยู่ shim จะถาม service ทุก token และหยุดการ sample ไว้จนกว่า plan จะมา (`common/mip-channel.cpp`: `shim_accept_impl` ส่งคำถามเมื่อ `think_closed && post_think_ban`; `take_plan` รอได้ถึง `post_think_ban_ms` = 30000; `shim_apply_impl` เรียกมันก่อน sample ทุกครั้ง) server sample slot ทีละ slot บน thread เดียวของมัน (`tools/server/server-context.cpp` `post_decode`: `iterate(slots, ...)` แล้ว `common_sampler_sample`) การรอของ slot หนึ่งจึงกลายเป็นการรอของทุก slot **ไม่ได้เป็น HTTP request หนึ่งครั้งต่อ token:** `drive_http` ส่ง request แบบไม่ stream ครั้งละ `n_predict` 1024 และ log ของ server ก็แสดง request ขนาด 1024 token ทาง HTTP ทีละ token (`tir4b.code_ban_step`) ใช้ก็ต่อเมื่อปิด post-think ban ของ channel เท่านั้น **ยังหาไม่พบว่าอะไรโตตามความยาวของ reply:** (พบภายหลังในวันเดียวกันจาก LANTA job 6810794: จำนวนค่าที่พิสูจน์แล้วว่าผิด ผ่านการสร้าง ban ใหม่; ดู (l) ข้างล่าง, ERRATA MR-76) บน CPU ของ PC `ForkRollout.channel_code_ban_step` กับ reply ยาว 25k token (slot เปิดอยู่และยาวขึ้นเรื่อยๆ `reach` เดินทางถูก) ใช้ 11.2 ms ต่อ token และ stream push ราว 0.5 ms รวมราว 12 ms เทียบกับที่เห็นจริงราว 200 ms ban step ที่บันทึกบน LANTA ไม่เกิน 10 % ของ wall ของแต่ละ arm และ `ban_step_ms` ของคำตอบที่หายไปก็หายไปพร้อม record ของมัน key เดียวกันนี้จบด้วยความเร็วปกติใน LANTA อีกสามรอบ ประโยคท้ายของ (g) ที่ว่า "wall คือ decode ตามจังหวะ token ละครั้งของ ban" จึงผิดในฐานะกลไก และคำว่า "ไม่ได้เป็นตัวจำกัด" จริงเฉพาะคำตอบที่เห็นในตอนนั้น (j) **ชั่วโมงที่ fit ใหม่** จากทุก arm บน LANTA (`scripts/lanta/fork_hours_refit.py`, `hours-fresh1211-refit.json`): ต่ำสุด 1.1 ชั่วโมง; 5.0 ชั่วโมงต่อคู่ถ้าไม่มีคำตอบที่ช้า (ค่าสูงสุดรวมทุก arm ยังไม่ปรับตาม prefix); ถ้ามีคำตอบที่ช้าหนึ่งคำตอบ attempt จะวิ่งจนชน wall ตัวเลข "11.5 / 13.5 ชั่วโมงเมื่อมี runaway หนึ่งคำตอบ" ของ 2026-12-15 ถูกถอน (ERRATA MR-74) **กฎ shard:** ตัด bank ตามลำดับบรรทัด ไบต์ต่อไบต์ (`scripts/lanta/shard_bank.py`, `<bank>-cNN.jsonl`) ให้ arm ที่มี ban ของ shard หนึ่งยังอยู่ในครึ่ง wall แม้ทุกคำตอบจะใช้เวลาเท่าคำตอบที่ถึง ban นานที่สุดและถูกลากช้าลง 7 เท่า ได้ room 3 shard ไม่เกิน shard ละ 23 บรรทัด ส่วน right ไม่ตัด แต่ละ shard เป็น job เดียวที่มี arm ทั้งสองของคู่และ reference อยู่ในนั้น (`fork-fresh1211.sbatch` `FRESH_BANKS`) `finish-on-pc.sh` ปิด chain ของแต่ละ shard ก่อน แล้วอ่านทั้ง bank ครั้งเดียวข้ามทุก shard (`py4d_fork.py read-ban --shard` shard ละครั้ง key ไม่ซ้ำกัน) (k) **chain ที่ตายถึง `-r3`:** สาขา `-r4` ของ runner อ่านแล้วคืน 4 โดยไม่เขียน `READER-PENDING` และ `finish-on-pc.sh` เคยปฏิเสธ chain แบบนี้ placeholder `length` ของมันจึงไม่เคยถูกอ่านพร้อม verdict ตอนนี้ chain แบบนี้ได้ reader ครบทั้งสาม attempt ได้ read-ban ข้ามทั้งสาม และผ่าน gate ของ verdict แล้วจึงเขียน `READ-CAPPED` ไม่เขียน `DONE` เด็ดขาด (`tools/test_lanta_scripts.py`) **runaway ที่ยังไม่จบตอน TIMEOUT ไม่ได้เป็น sticky** (ตัวที่ทำ pool ร่วมเต็มเป็น sticky): `py4f_dead.py` ให้ sticky เฉพาะคำตอบที่จบแบบ `length` / `loop uncaught` หรือที่บันทึกไว้ว่าทำ pool เต็ม คำตอบที่ช้าและถูก wall หยุดไว้จึงเป็น `hit` และ `begun_no_record` เหมือนคำตอบที่ค้างอยู่คำตอบอื่น มันจึงถูกรันใหม่ใน `-r2` และ `-r3` รอบละไม่เกิน wall แล้วค่อยนับเป็น `length` คำว่า "ไม่รันใหม่" ใน A7 `b_time_limit_stop` จึงไม่จริงสำหรับกรณีนี้ (ส่งให้ master ตัดสิน) **KV peak:** ตอนหยุด slot ของคำตอบนั้นใช้ไปแล้วอย่างน้อย 40,200 cell เกิน prompt ของมันมากกว่า 25,000 เทียบกับการเติบโตสูงสุด 11,264 ที่กฎ live ของ A7 นับไว้ (PB-42) แจ้ง master แล้ว `--live` ยังไม่เปลี่ยน
- **อัปเดต 2026-12-16, profile ของ (i) บนเส้นทาง service ทั้งเส้น (CPU ของ PC, subagent; `scripts/pc/ban_path_profile.py`, frozen tree `run-5317b1b`, arm py4fal ครบทุก flag; ChannelService, `stream_service`, `drive_http` และ shim ปลอมใน process เดียว shim รอ plan ก่อน sample ทุกครั้งเหมือนของจริง; prefix ของ `py2gen-58#3` ตามด้วย thinking ของ smoke bank 41,000 token แล้วจึง reply ที่เก็บไว้; นับและจับเวลาเท่านั้น; [บันทึก](../../results/lanta/rehearsal-2026-12-16/ban-path-profile-pc.json)):** เวลาที่ shim รอ plan ค่ากลางต่อ token คือ **5.2 / 12.8 / 20.7 ms ที่ reply 10k / 25k / 40k token** (ราว 0.5 ms ต่อ 1k) แยกส่วนที่ 40k: ban step 20.4 ms (ส่วนของ tir4b 11.1 ที่เหลือคือตัวนับ `ban_read_unknown` ของ fork runner ที่ไม่ได้จับเวลา), `tok.decode` 6.5 ms ต่อครั้ง ราว 2.1 ครั้งต่อ token (`tir4b.py:1449` และของตัวนับ `py4d_fork.py:467`: decode reply ทั้งก้อนทุกครั้ง ส่วนใหญ่คือ `to_py_obj` ของ transformers ที่วน `all(...)` ใน Python ทุก id, `transformers/utils/generic.py:328`), `code_check.slot_of` 1.8 ms x 2 (`code_check.py:1253`), `CodeBanRead.ban` 1.8 ms, `answer_start` 0.8 ms x 4 (`tir4b.py:2031` วน Python ทั้ง `out`); stream push ค่ากลาง 0.03 ms (p95 ของ RepeatCycle 7.7 ms), thread reader 0.01 ms **PC ไม่ได้ทำซ้ำ 154-231 ms ที่ reply 17-25k ของ LANTA** (ราว 9 ms ต่อ 1k, ชันกว่า PC 18 เท่า) ส่วนที่โตทั้งหมดเป็น O(reply) ต่อ token และรวมได้เท่าตัวเลขของ PC ดังนั้น CPU หรือ Python ของ LANTA ช้ากว่ามากขนาดนั้น หรือคำตอบที่ช้าเดินเส้นทางเนื้อหาที่ reply สังเคราะห์ไม่ได้เดิน [(l) ข้างล่าง, job 6810794: เป็นเส้นทางเนื้อหา แต่ไม่ใช่สองแบบที่เดาไว้: การเดิน candidate หนึ่งครั้งต่อค่าที่ผิด และจำนวนค่าโตขึ้นทุกรอบ] (slot ที่ค้าง 'on' ค่าที่ผิดบน whitespace ยาว ทำให้ `CodeBanRead.ban` ราว 100 ms ต่อ 1k ตัวอักษรของ slot ต่อ step เพราะ `_skip` วนใหม่ต่อ candidate ของ trie, `code_check.py:626`; คำตอบที่หายไปอยู่บนเส้นนั้นหรือไม่ ไม่รู้ record ของมันหายไป) `scripts/lanta/ban-path-profile.sbatch` รัน replay เดียวกันบน node `compute-limited` (พร้อมจับเวลา decode หนึ่งครั้งและ loop Python หนึ่งรอบ) เพื่อตัดสิน **การแก้ส่วน O(reply) (test-first บน main, `tools/test_reply_text_cache.py`):** `answer_start()` ใช้ reverse search ของ list (index เดิม); `Rollout.reply_text` / `tir4b.ReplyText` ใช้ข้อความที่ decode ไว้ของ step ก่อนซ้ำเมื่อ id ต่อจากเดิม เฉพาะ ByteLevel decoder ล้วน (อ่านจาก tokenizer) และเฉพาะเมื่อข้อความที่เก็บไม่ลงท้ายด้วย U+FFFD; decode ของตัวนับผ่าน cache ของมันเอง **Gate** (`scripts/pc/ban_text_gate.py` โค้ดเดิมคู่กับโค้ดใหม่ทุก step): smoke2b, to2, to3 ทั้ง room และ right bank ทั้ง arm ที่ ban และ reference 75 คำตอบ 38,690 step (armed 36,299, มี ban 197; arm turn-anchor py4fta แบบ cut ไม่ได้ replay) บวก 1,642 step ของ reply สังเคราะห์ 41k: **ต่างกัน 0 step** ใน (armed, id ที่ ban), ban ที่ค้าง และตัวนับ การแก้ไม่เปลี่ยน ban, act หรือ record ใด ๆ ตัดการโตของ decode และ scan ออก แต่ไม่ใช่ของ `slot_of` หรือ reader replay เดียวกันบน main ที่แก้แล้ว ([บันทึก](../../results/lanta/rehearsal-2026-12-16/ban-path-profile-pc-fixed.json)): shim รอ 1.6 / 3.3 / 5.1 ms ที่ 10k / 25k / 40k (จาก 5.2 / 12.8 / 20.7) ที่เหลือคือ `slot_of` และ `CodeBanRead.ban` ราว 1.8 ms ต่อตัวที่ 40k
- **อัปเดต 2026-12-16 ช่วงหลัง: แยกสาเหตุของ (i) ด้วย trace, ขุดข้อมูลของ PC, วัด path (a) (subagent, CPU เท่านั้น ไม่มี engine; [บันทึก](../../results/lanta/rehearsal-2026-12-16/README.md) หัวข้อ "The ban trace ..."):** **trace ที่ runner เก็บไว้** (`py4d_fork.BanTrace`, `MIP_BAN_TRACE=1` เปิดเป็นค่าตั้งต้นในทุก job fork บน LANTA ผ่าน `smoke-fork.sbatch`): ทุกครั้งที่ channel ถามหลัง `</think>` เขียนหนึ่งบรรทัดลง `<arm folder>/ban-trace.jsonl` flush ทุก 64 บรรทัดหรือทุก 2 วินาที (สิ่งที่การหยุดจะทำหายได้: ราว 0.3-0.4 วินาทีที่ความเร็วปกติ 18-26 ms ต่อ token กับ `--live 4` และ 2 วินาทีในโหมดช้า) มีเวลาของ step แยกตามส่วน (ทั้งหมด, ส่วนของ tir4b, `CodeBanRead.ban`, `slot_of`, decode) เวลา CPU บน thread นั้น ชนิด ความยาว และช่องว่างท้าย slot ที่อ่านจากการเรียก `slot_of` ของ ban เอง และเวลา wall นับจากการถามครั้งก่อนของคำตอบเดียวกัน (`dt_ms`) และจากจบ step ก่อน (`gap_ms`): `dt_ms` เทียบ `whole_ms` แยกเวลาต่อ token เป็นเวลาของ service กับส่วนอื่นทั้งหมด (shim, server, การ์ด, stream push) `whole_ms` เทียบ `cpu_ms` บอก GIL อ่านเฉพาะสิ่งที่ step คำนวณอยู่แล้ว **gate** (`scripts/pc/ban_trace_gate.py`, runner บน `run-5317b1b`, สำเนา smoke2b, to2, to3 ของ LANTA, 75 คำตอบ): 38,690 step, armed 36,299, มี ban 197 **ต่างกัน 0** เมื่อเปิด trace; จำนวนบรรทัด = จำนวนการถาม, บรรทัด armed = `ban_step_ms` **ขุดข้อมูล PC:** `devlook-py4e-final` รันบน tree `run-d4d5820` ซึ่งไม่มี post-think ban ของ channel (ทาง HTTP ทีละ token): ไม่ใช่ทางนี้ ไม่มีรอบไหนบน PC ที่ใช้ tree ที่มี channel ban แล้วมี reply หลัง `</think>` ตัวสุดท้ายยาวเกิน 4,779 token (record ของ LANTA 7,730; คำตอบที่ช้าราว 17-25k) PC จึงไม่มีคำตอบที่ช้าให้ replay คำตอบที่ยาวสุดของ PC (`fresh94` `py2gen-186#2`, `run-8855386`, 243,573 token) เขียน `</think>` 246 ครั้ง (reply ยาวไม่เกิน 2,319) และรันลำพังที่ 25.4 ms ต่อ token ที่ 40-60k cell และ 35.9 ที่ 160-262k: **จำนวน cell อย่างเดียว เพิ่มเวลาราว 0.05 ms ต่อ 1k บน PC** เทียบกับ 6.9 ของ LANTA **replay ของ reply จริง** (`scripts/pc/ban_reply_replay.py`, `slot_of` และ `CodeBanRead.ban` ของ tree ที่ freeze ทุก token, `</think>` ทำให้ reply เริ่มใหม่ แบบที่ tir4b ทำ): รอบที่จบปกติบน LANTA ของ key ที่ช้า (6809505 `py2gen-58#2`, 9,870 token) slot 'off' 9,619 step, 'no token' 240, ban 2, ช่องว่างท้ายไม่เกิน 2 ตัวอักษร, ค่ากลางของ `ban` 0.06-0.45 ms; runaway ของ PC (243,573 token) 'off' 241,104 step, ค่ากลางของ `ban` 0.03-0.05 ms ตลอด ช่องว่างท้ายไม่เกิน 2 ไม่มีรอบไหนเข้า path (a) บนช่องว่างที่ยาวขึ้น step ที่ใช้ 100 ms ขึ้นไปมีแค่การเดิน candidate ครั้งแรกหลังสร้าง ban (5-6 step หลังสร้าง, slot แบบ 'span' ยาว 0, ไม่มีช่องว่าง; 11 จาก 246 ครั้งที่สร้างใหม่ของ runaway ที่ 365-579 ms, หนึ่งครั้ง 849 ms ใน reply ของ LANTA) เป็นการเดินครั้งแรกตอนยังเย็น ไม่ใช่ความชัน reply ที่ช้าซึ่งหายไปทำอะไรอยู่ ต้องให้ trace เป็นตัวบอก **วัด path (a)** บน `code_check` ของ tree ที่ freeze (`scripts/pc/ban_patha_bench.py`): slot ที่ 'on' ค่าที่พิสูจน์แล้วว่าผิดบนช่องว่างยาวๆ ทำให้ `CodeBanRead.ban` ใช้ 8.3 ms + 0.096 ms ต่อหนึ่งตัวอักษรของช่องว่าง (392 ms ที่ 4k สำหรับช่องว่างและขึ้นบรรทัด, 760 สำหรับบรรทัดที่ย่อหน้า) slot ที่ 'off' 0.02-0.2 ms slot คือทุกอย่างหลัง opener ตัวสุดท้าย ระหว่างที่ 'on' จึงยาวขึ้นทุกตัวอักษร และ 4B เขียนช่องว่างได้ 20-111 ตัวอักษรต่อ token: **ถ้าช่องว่างยาวขึ้นตาม reply ได้อย่างน้อย 96 ms ต่อ 1k token ของ reply บน PC (ราว 190 บน LANTA ที่ช้ากว่า 2 เท่า) 14-28 เท่าของ 6.9 ที่เห็น ถ้าช่องว่างยาวคงที่ ความชันเป็น 0** (ระดับ 8.3 + 0.096 x ความยาว: 154 ms ของ LANTA เท่ากับช่องว่างราว 700 ตัวอักษร) path (a) อย่างเดียวให้ความชันนี้ไม่ได้บนรูปแบบที่วัด (ช่องว่างยาว ค่าที่พิสูจน์ว่าผิดหนึ่งค่า) ให้ได้แค่ระดับ ตัดสินด้วย `ban_ms` เทียบ `ws` และ `sl` ใน trace ของคำตอบที่ช้า **job ทำซ้ำบน LANTA** (`scripts/lanta/ban-trace-repro.sbatch` ให้ master submit): room bank ของ smoke เป็นรอบๆ ใต้ชื่อ `smoke2b-tr1-rNN` เปิด trace; หยุดเมื่อมีคำตอบที่ค่ากลางของ 200 การถามล่าสุดถึง 100 ms และคงอยู่ 900 วินาที (`ban_trace_watch.py`) หรือครบ 100 คำตอบของ arm ที่มี ban หรือชน wall 1 ชั่วโมง ไม่เปิด `MIP_CHANNEL_TIMING`: service เขียนมันตอน `stop()` เท่านั้น
- **อัปเดต 2026-12-16, ทำ slow mode ซ้ำได้โดยเปิด trace (4B NVFP4 W4A8 · llama.cpp+MIP · LANTA A100; LANTA job 6810794 รอบที่ 4 ของ `smoke2b-tr2` room bank `py4fal` runner `692253f` บน frozen tree `5317b1b` หยุดด้วย lead TERM ที่ 55 นาที; master agent รัน job และอ่านตัวเลขชุดแรก subagent อ่าน `ban-trace.jsonl` (45,781 บรรทัด) และ `llama.log` ที่ copy กลับมา เฉพาะจำนวนและเวลา; `scripts/pc/ban_trace_read.py`, [`ban-trace-6810794.json`](../../results/lanta/rehearsal-2026-12-16/ban-trace-6810794.json), [บันทึก](../../results/lanta/rehearsal-2026-12-16/README.md)):** (l) **สิ่งที่โตคือจำนวนค่าที่พิสูจน์แล้วว่าผิด และเวลาคือการเดิน candidate ของ `CodeBanRead` หนึ่งครั้งต่อหนึ่งค่าที่ 'on' slot** สอง sample ของ bank line เดียวกัน `py2gen-58#2` และ `#3` เดินไปพร้อมกันราว 1,925 s (18,369 และ 18,321 ask) `#3` ใช้ 1,567 s จาก 1,922 s อยู่ใน service step (`whole_ms`) เป็น CPU บน thread ของมัน 1,489 s: ทำงานจริง ไม่ใช่รอ ทุกหนึ่งในหกของ ask ค่าเฉลี่ยของ step เป็น 1.9 / 16 / 61 / 103 / 149 / 182 ms เกือบทั้งหมดคือ `CodeBanRead.ban` ขณะที่ `slot_of` อยู่ที่ 0.03-0.07 ms decode 0.2-0.4 ms whitespace ท้ายไม่เกิน 2 ตัวอักษร (ไม่ใช่ path (a)) และความยาว slot ค่ากลาง 97-190 ตัวอักษร step ที่ช้าคือ step ที่เดิน candidate: step 'no token' ที่เดินใช้ (ค่ากลาง) 65 / 176 / 292 / 401 / 531 ms ที่ค่าที่ผิด 1-10 / 11-20 / 21-30 / 31-40 / 41-50 ค่า fit ได้ **12.1 ms ต่อค่า** (`#2`: 13.1) และไม่โตภายในจำนวนค่าเดียวกัน; step ที่ไม่เดิน ('off') 0.2-3 ms จำนวนค่า (`nf`) ขึ้นจาก 1 เป็น 52 ใน `#3` และ 1 เป็น 19 ใน `#2`: reply เขียน `</think>` ใหม่ทุก 288 ask (ค่ากลาง; `#2` ทุก 649) แต่ละ `</think>` ให้ key ใหม่กับ ban (`tir4b.py:1429-1440`, PB-39) และสร้าง ban ใหม่จากค่าที่เขียนไว้ก่อนหน้า (`tir4b.py:1392-1398`, `_code_ban_build`) เพิ่มทีละหนึ่งค่าต่อรอบ `CodeBanRead` ตัวใหม่เริ่มด้วย `_memo`, `_resumes` และ `_node_groups` ว่าง (`code_check.py:1432`, `:1350`, `:1388`) และ `_ban_slot` เดิน trie ของ vocabulary หนึ่งครั้งต่อทุกค่าที่ 'on' slot (`code_check.py:1451-1460`) แต่ละรอบของ `#3` มี step ที่เดิน 54-137 (ค่ากลาง 112) บน slot ยาว 0, 1, 2, ... ทีละหนึ่งตัวอักษร คือความยาวของรอบก่อนบวกหนึ่ง; จำนวน ban ต่อรอบเท่ากับ `nf` ใน 47 จาก 52 รอบ (เป็นจำนวน ไม่ได้อ่านต่อ) ดังนั้น step ใช้ราว 12 ms ต่อค่าที่ 'on' บน ask ที่เดิน (31.5 % ของ ask ของ `#3`, 10.8 % ของ `#2`; ทั้งสองตัวมี ask 65 % ที่เวลาต่อ token ต่ำกว่า 50 ms) และจำนวนค่าโตทีละหนึ่งต่อรอบ: ไม่ใช่ cell ไม่ใช่ความยาว reply ไม่ใช่ decode การแก้หลักของ (i) (`ReplyText`, `answer_start`) ไปไม่ถึงตรงนี้ (m) **คำตอบที่บินร่วมรอ server ไม่ได้รอ service ของตัวเอง** service ของ `#2` เองคือ 283 s จาก 1,926; gap 1,637 s ของมันอยู่ใต้ service step ของ `#3` 1,420 s (890 จาก 917 s ใน gap ที่ยาว 300 ms ขึ้นไป) และ ask ถัดไปของมันมาหลัง step ของ `#3` จบ 28 / 38 / 43 ms (p10 / p50 / p90) ราวหนึ่ง decode; step ของทั้งสองสลับกัน 36,516 จาก 36,689 คู่ที่ติดกัน และซ้อนกันรวม 142 s server sample slot ทีละตัว และ shim รอ plan ของแต่ละ slot ใน `take_plan` ก่อน sample (`common/mip-channel.cpp:681-685`, `:874`; `iterate(slots, ...)` ของ server ที่ `tools/server/server-context.cpp:3716` และ `common_sampler_sample` ที่ `:3767`; tree `mip-channel-2` ของ PC) plan ของ slot ที่ช้าที่สุดจึงกำหนดเวลาต่อ token ของทุก slot: request 1024 token สามตัวสุดท้ายของสอง slot ที่ทำงานอยู่ใน print_timing (ยังไม่ได้จับคู่ id ของ slot กับคำตอบ) ให้ 182-225 ms ต่อ token เท่ากับ `dt` เฉลี่ยในหนึ่งในหกสุดท้ายของ trace (ราว 204 ms) GIL เป็นส่วนน้อย นี่คือการลากราว 7 เท่าของ (i) lock การรอ หรือลำดับการส่ง plan เอาออกไม่ได้: เวลาคือ CPU ใน step ของ slot เดียว (n) **กฎหยุดของ watcher ไม่เคยทำงาน:** ค่ากลางของ 200 ask สุดท้ายอยู่ราว 18-24 ms เพราะ ask ส่วนใหญ่เร็ว (65 % ต่ำกว่า 50 ms) แทนที่แล้ว (`scripts/lanta/ban_trace_watch.py` ทดสอบใน `tools/test_ban_trace.py`): **ค่าเฉลี่ย** ของ **1,024** ask สุดท้าย (`n_predict` ของ drive_http หนึ่ง request: ตัวเลขที่ print_timing รายงาน) ตั้งแต่ **100 ms** ขึ้นไป ค้าง 900 s; `--check` อ่าน trace ที่เขียนแล้วโดยไม่ส่ง signal บน trace นี้กฎหยุดทั้งสองคำตอบ (ช้าตั้งแต่ราว 565 s หลัง ask แรกของแต่ละตัว ค่าเฉลี่ยสูงสุด 248 ms ค้าง 1,361 s ตอนจบ จึงจะหยุดราว 1,470 s หลัง ask แรก แทนที่จะเป็น TERM ที่ 55 นาที); ไม่หยุดบนคำตอบปกติสองตัวของ arm ที่มี ban (ค่าเฉลี่ย 1,024 ask สูงสุด 49.3 และ 25.6 ms) และบน arm อ้างอิง (25-150 ask ต่อคำตอบ window ไม่เคยเต็ม); ค่าเฉลี่ยต่อ request สูงสุดของรอบปกติบน LANTA ใน print_timing คือ 44.2 ms (6810311, request ตั้งแต่ 512 token) trace ของ `tr1` และ `tr2` r01-r03 ไม่ได้ copy กลับ: รัน `--check` บน LANTA เป็นของ master (o) **การแก้ที่เสนอบน main เขียน test ก่อน ไม่เปลี่ยน ban การกระทำ หรือ record ใด:** `code_check.BanCache` เก็บ id ที่ถูก ban ของแต่ละค่าที่ slot หนึ่ง โดย key คือ (ชนิด slot, ข้อความ slot, recursion headroom, ค่านั้น, ค่าใน box) Rollout ถือไว้และส่งให้ทุก `CodeBanRead` ที่สร้างให้คำตอบนั้น (`tir4b.Rollout.code_ban_carry`, `_code_ban_build`) ban ที่สร้างใหม่จึงเดินเฉพาะค่าหรือข้อความ slot ที่ยังไม่เคยเห็น; มีขอบเขตที่ `BAN_MEMO_CHARS` เหมือน `_memo` test (`tools/test_ban_cache_carry.py` แดงก่อนแก้): (armed, ids, pending) เท่ากันทุก step ทั้งมีและไม่มี carry บน reply ที่สร้าง ban ใหม่ด้วยชุดค่าที่โตขึ้นและข้อความ slot ที่ซ้ำ (เดิน 352 -> 84 ครั้ง), id เท่ากับ `_ban_reference` ทุก step, key แยกค่าและค่าใน box ออกจากกัน, ขอบเขต; และกรณีจากตัวสร้างของ PB-40 (int, float, string, None และ bool, tuple, list, ซ้อนกัน) 6 กลุ่ม กลุ่มละ 5 กรณีที่ใช้ vocabulary เดียวกันและ BanCache ตัวเดียวกัน แต่ละกรณีสร้าง ban ใหม่ทีละค่า ทุก prefix เทียบกับ `_ban_reference`: เรียก ban 3,504 ครั้ง ค้น 959 ครั้ง เจอ 427 ต่างกัน 0 (`CarryOverThePB40Corpus`) `tools/test_pb40_ban_speed.py` รวม piece จริง (`MIP_TOK`) ยังผ่าน แต่ไม่ได้ใส่ cache จึงแสดงแค่ว่าส่วนอื่นไม่ขยับ gate (`scripts/pc/ban_text_gate.py --carry --rounds N` ใช้แบบไม่มี carry เป็นตัวอ้างอิง ทุก step): 66,772 step (ในรอบ 23,555) จากสำเนา smoke2b, to2, to3 และ tr2-r04 ของ LANTA **ต่างกัน 0** (สร้าง ban 128 ครั้ง ค้น cache 4,590 ครั้ง เจอ 1,850; reply ที่เก็บไว้มีค่าที่ผิดในหนึ่ง ban ไม่เกิน 4 ค่า จึงตรวจความเท่ากัน ไม่ใช่กรณี 50 ค่า) ([`ban-carry-gate-pc.json`](../../results/lanta/rehearsal-2026-12-16/ban-carry-gate-pc.json)) bench (`scripts/pc/ban_carry_bench.py`, [`ban-carry-bench-pc.json`](../../results/lanta/rehearsal-2026-12-16/ban-carry-bench-pc.json), CPU ของ PC, piece ของ q4b, ค่าที่ script สร้างเอง): 67.9 -> 3.9 ms ต่อ step ที่ 41-50 ค่า และคงที่เมื่อมี carry **สิ่งที่คาดว่าจะเอาออก เป็นวินาที (จาก trace):** gap ของ `#2` คือ 1,637 s จาก 1,926 และ 1,391 s อยู่ใต้ step ที่เดินของ `#3`; step ที่เดินของ `#3` ใช้ service 1,532 s ในนั้นราว 1,450 s เป็นการเดินค่าที่เคยเดินแล้วในรอบก่อน (ทุกค่ายกเว้นหนึ่งค่า ราว 12.5 ms ต่อ step: 5,765 step) ถ้าข้อความ slot ซ้ำ การแก้จะเอา gap ของ `#2` ออกได้ถึงราว 1,325 s (1,391 x 1,450 / 1,532) service ของ `#3` เองราว 1,450 s และ service ของ `#2` เอง 225 s (gap ของ `#3` ใต้การเดินของ `#2`: 121 s) คู่นี้จะเดินที่เวลาต่อ token ปกติ replay ที่ต่างกัน 0 แสดงแค่ว่าส่วนอื่นไม่เปลี่ยน **การพิสูจน์คือรอบบน LANTA ด้วย tree ของ main ที่มี cache และเปิด trace** (`scripts/lanta/ban-carry-repro.sbatch` ชุด `smoke2b-tc1`): `ban_ms` ของ step ที่เดินคงที่เทียบกับ `nf` (ราว 12.5 ms เทียบกับ 12.1 ms ต่อค่าบน `5317b1b`) และผลรวม gap ของคู่ที่สร้าง ban ใหม่ลดลง **ยังไม่ได้แสดงว่ามันเอา slow mode ออกได้:** trace เก็บความยาว slot ไม่ใช่ข้อความ การที่ข้อความ slot ซ้ำจากรอบสู่รอบจึงอนุมานจากความยาว (0..N แล้ว 0..N+1) ไม่ได้เห็นจริง; ถ้าไม่ซ้ำ carry ก็ไม่ช่วยตรงนั้น frozen tree `5317b1b` ยังเป็นโค้ดเดิม การย้าย tree ของ stage เป็นของ master และรอบบน LANTA ด้วย main ที่เปิด trace คือการตรวจ ประโยค "ยังหาไม่พบว่าอะไรโตตามความยาวของ reply" ของ (i) และ "CPU หรือ Python ของ LANTA ช้ากว่ามาก" ของ profile ถูกแทนด้วย (l) (ERRATA MR-76) **ชั่วโมง (j):** เส้น slow mode ของ refit ยังเป็น fit ของเวลาต่อ token กับตำแหน่ง แต่กลไกตอนนี้คือจำนวนรอบ (ค่าที่ผิดต่อ 1k token) คูณราว 12 ms ต่อค่าที่ 'on' ไม่ใช่ cell; ถ้ามี carry จะเหลือการเดินของค่าเดียวต่อ step ถ้าข้อความ slot ซ้ำ คำตอบที่ช้าทั้งสองเป็นสอง sample ของ bank line เดียวกัน shard ที่มีตัวหนึ่งจึงมีทั้งคู่ และทั้งคู่ลากกันเองและลากทุกตัวที่บินร่วม "ถ้ามีคำตอบช้าหนึ่งตัว attempt จะชน wall" ยังเป็นจริง
- **อัปเดต 2026-12-16 วิธีวัดว่าข้อความ slot ซ้ำจริงไหม (PB-46 (p); ใช้ CPU อย่างเดียว ไม่ใช้ LANTA; subagent เป็นคนเขียนและรัน; [บันทึก](../../results/lanta/rehearsal-2026-12-16/README.md)):** (p) **เดิมยังไม่ได้วัดว่า `code_check.BanCache` จะ hit บน slow mode หรือไม่ ตอนนี้ trace ของ tr3 คาดไว้ที่ 95.8 % แต่ยังไม่ได้วัดโดยเปิด cache จริง** (job 6811273, smoke2b-tr3 รอบ 04, `py2gen-58#2`: สร้าง ban ใหม่ 51 ครั้ง `nf` ขึ้นถึง 51; `ban_cache_hits.py`: lookup 125,695 จาก 131,261 เคยเห็นใน rebuild ก่อนหน้า เวลาเดิน 1,307.6 จาก 1,363.2 s จะประหยัดได้; [README หัวข้อ "Result: smoke2b-tr3"](../../results/lanta/rehearsal-2026-12-16/README.md)) การวัดโดยเปิด cache คือ replay ของ id ที่ค้างของคำตอบนั้นแบบพกและไม่พก cache (`scripts/pc/ban_carry_replay.py`, `scripts/lanta/ban-carry-replay.sbatch`; prefix 3 ban บน PC: 2,788 step ต่างกัน 0) แล้วตามด้วยรอบ live tc1 ข้อ (o) ตั้งอยู่บนสมมติว่าข้อความ slot ซ้ำทุกรอบ ซึ่งเดาเอาจากความยาวเท่านั้น สำเนา tr2-r04 ตอบเรื่องนี้ไม่ได้ ด้วยสองเหตุผล ข้อแรก trace เก็บแค่ความยาวของ slot ไม่ได้เก็บข้อความ ข้อสอง token id ของคำตอบที่ช้าหายไปแล้ว: tir4b เขียน `ids.jsonl` ให้เฉพาะคำตอบที่จบ แต่ `py2gen-58#2` กับ `#3` ถูก TERM หยุดไปก่อน จึงเอามา replay ด้วย `ban_text_gate.py --carry` ไม่ได้

  **ชุด `smoke2b-tr3` จะวัดอย่างนี้** (tree ที่ freeze ไว้ `5317b1b` ซึ่งไม่มี cache รันกับ runner ตัวนี้):
  - **field ใหม่** ทุกบรรทัดที่ ban เดิน trace (`scripts/pc/py4d_fork.py`, `MIP_BAN_TRACE=1`) จะเขียนเพิ่ม:
    - `rb` ลำดับการสร้าง ban ใหม่ (ban object ตัวที่เท่าไรของคำตอบ)
    - `von` จำนวนค่าที่เดิน (ค่าละหนึ่ง lookup ของ BanCache ไม่นับค่าที่เขียนครบแล้ว เหมือนที่ BanCache ทำ)
    - `kh` sha1 ยาว 12 hex ค่าละหนึ่งตัว จาก key ตัวเดียวกับที่ BanCache จะใช้: (id ของ list pieces, ชนิด slot, ข้อความ slot, headroom ของ recursion, (type, repr) ของค่า, (type, repr) ของค่าใน box) เก็บแต่ hash ไม่มีข้อความหรือค่า **hash ของ key ถูก salt ต่อ process (sha1 ของ salt สุ่ม 16 ไบต์ต่อด้วย key, salt สร้างครั้งเดียวต่อ process และไม่เขียนไว้ที่ใดเลย) จึงเทียบ hash ได้เฉพาะกับ hash ของ process เดียวกัน และทุกบรรทัดของ trace มี `ru` เป็น run id สุ่มต่อ process ซึ่ง `ban_cache_hits.py` ใช้จัดกลุ่ม**
    - `kms` เวลาที่เดินแต่ละค่า หน่วย ms
  - **key มาจากไหน** มาจาก call `_resume(('false', n), F, kind, s)` ที่การเดินเรียกอยู่แล้ว ส่วน headroom อ่านจาก `limit` ของ `_ban_slot` เอง hook จึงไม่อ่าน slot ใหม่และไม่เพิ่ม frame ใต้การเดิน ถ้า tree มี cache key จะมาจากที่ `BanCache.get` ได้รับ
  - **test** (`tools/test_ban_trace.py` `BanKeys` แดงก่อน):
    - บน main hash ตรงกับ hash ของ key ที่ `BanCache.get` ได้รับ ทีละบรรทัด และ rollout ที่ไม่มี cache ให้ hash ชุดเดียวกัน
    - `scripts/pc/ban_cache_hits.py` อ่าน trace ที่ไม่มี cache แล้วได้จำนวน hit เท่ากับที่ cache ได้จริงบน reply เดียวกันพอดี
    - กรณีสังเคราะห์อยู่ใน `tools/test_ban_cache_hits.py` ถ้า trace ไม่มี field `kh` จะรายงานว่า `unmeasured` ไม่รายงานเป็น 0 %
  - **token id ที่ค้างอยู่** เมื่อได้ SIGTERM runner ที่เปิด trace จะ flush trace แล้วเขียน `<arm>/inflight-ids.jsonl` จากนั้นจบด้วย signal (exit 143) เหมือนเดิม ไฟล์นี้มีแต่ token id ไม่มีข้อความ และตั้งชื่อไม่ให้ซ้ำกับ `inflight.jsonl` แต่ละบรรทัดมี id ที่ take แล้ว ต่อด้วย id ของ request ล่าสุดที่ service เห็น
    - dump กับ handler ทดสอบในรูปฟังก์ชัน ส่วนการผูกเข้ากับ signal จริงยังไม่ได้ตรวจตอนรัน เพราะ Windows รันไม่ได้ job tr3 จะเป็นครั้งแรกที่ได้รันจริง
  - **ต้นทุนที่ 52 ค่า** (`scripts/pc/ban_trace_cost.py` replay แบบ ban_text_gate บนกรณีที่ script สร้างเอง, [`ban-trace-keys-cost-pc.json`](../../results/lanta/rehearsal-2026-12-16/ban-trace-keys-cost-pc.json)):
    - วัดแบบจับคู่ทีละ step (12 รอบ, 96 step ที่เดิน step ละราว 300 ms, step ละ 52 key): เปิด key ลบปิด key ได้ median +2.8 ms, quartile -3.5 ถึง +9.1 ms ซึ่งอยู่ใน noise ของ step เอง median ของแต่ละ arm คือ 306.5 (ปิด trace), 303.7 (เปิด ไม่มี key) และ 290.7 ms (เปิด มี key)
    - ขอบบน: sha1 52 ตัวอย่างเดียวใช้ 0.09 ms ต่อ step ที่เดิน (0.11 ms เมื่อ slot ยาว 200 ตัวอักษร) บวกการอ่าน `limit` 0.01 ms รวมราว 0.03 % ของ step
  - **gate** (`scripts/pc/ban_trace_gate.py` บน `run-5317b1b` เทียบ trace ปิดกับเปิดทุก step และตอนนี้ fail ด้วยถ้าบรรทัดที่เดินไม่มี hash หรือจำนวน hash ไม่เท่ากับ `von`; [`ban-trace-gate-keys-pc.json`](../../results/lanta/rehearsal-2026-12-16/ban-trace-gate-keys-pc.json)): 93 คำตอบ (รวมสำเนา tr2-r04: 10 คำตอบที่จบ ส่วนสองคำตอบที่ช้าไม่เหลือ id), 44,717 step, **ต่างกัน 0**, 2,132 บรรทัดที่เดินมี hash รวม 2,583 ตัว, บรรทัดที่เดินแต่ไม่มี hash 0, จำนวนไม่เท่า `von` 0 (reply ที่เก็บไว้เดินสูงสุด 2 ค่าต่อบรรทัด) ผ่าน trace ของ tr2-r04 ตามที่คัดลอกมา: ทุกคำตอบเป็น `unmeasured`
  - **อ่านผลหลัง tr3** รัน `ban_cache_hits.py` กับ `py4fal/ban-trace.jsonl` ของทุกรอบ แล้วดูคำตอบที่ช้า
    - `share_earlier_rebuild` และ `saved_ms` เทียบกับ `walked_ban_ms` บอกว่าการพก cache ข้ามรอบจะตัดการเดินออกได้แค่ไหน
    - ถ้า share ใกล้ 0 ข้อ (o) ไม่ช่วย slow mode เลย และข้อเสนอหยุดตรงนั้น
    - รอบที่ไม่มีคำตอบช้าไม่ใช่หลักฐานทั้งสองทาง แต่ยังอ่าน share ของคำตอบที่สร้าง ban ใหม่ โดยติดป้ายบอกไว้
- **วิธีไม่ให้ซ้ำ:** ถือ LANTA เป็นสภาพแวดล้อมของตัวเอง ติด label `· LANTA A100` และไม่รวมกับ PC layer หรือ Colab; รัน unit suite บนนั้นก่อน stage และระบุทุก fail พร้อมสาเหตุหรือ "กำลังสอบสวน" (เทสต์ที่ skip หรือตัดออก
  ไม่นับว่าผ่าน); เทสต์ที่ต้องใช้ Windows ให้บอกและ skip; ระบุ MathBackend ในทุก record ของ LANTA; เก็บ arm ทั้งสองของคู่และ reference ไว้ใน job เดียว; ขั้นจบด้วย reader เป็นขั้นหนึ่งของ stage ไม่ใช่เรื่องที่ตามมาทีหลัง
  (CM-12: harness รันเส้นทางใหม่จริงหรือไม่)

- **ยืนยันด้วยการรันจริงบน LANTA (2026-12-16, job 6812585, `smoke2b-tc2`, tree `bb7e4c9`):** สองคำตอบสร้าง ban ใหม่ 48 และ 66 ครั้ง (nf ถึง 48 และ 67)
  เวลา `ban_ms` เทียบ nf โตเพียง 0.07 และ 0.01 ms ต่อค่า (ไม่มี cache 12.1) และเวลาต่อ token อยู่ที่ 13-28 ms ตามปกติ
  **อ่านรอบเดิมอีกสองอย่าง ช่วงหลังของวันเดียวกัน** (4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100; นับจาก `ban-trace.jsonl` ของแต่ละรอบ
  และ field `right`, `finish`, `tokens` ของ record เท่านั้น): (1) **slow mode ผูกกับรอบหลัง ๆ เกินกว่าความบังเอิญ:** `nf` สูงสุดของ arm ที่มี ban ต่อรอบ
  ในทุกชุด (tr1, tr2, tr3, tc2) คือ 2-4 ในรอบ 01-03 (10 รอบ) และ 52, 51, 48, 67, 3 ในรอบ 04 เป็นต้นไป (5 รอบ): 4 จาก 5 เทียบ 0 จาก 10
  (Fisher's exact ทางเดียว p 0.0037) แต่ละรอบเริ่ม server ของตัวเอง และคำตอบที่จบแล้วของ r01 เทียบ r04, r05 และ r06 token ตรงกัน 6 จาก 10
  จึงไม่มีสถานะของ server ที่ตกค้างข้ามรอบ; สิ่งที่เปลี่ยนตามเวลาภายใน job (clock และอุณหภูมิของการ์ดหลังรันราว 25 นาที) ยังไม่ได้ตรวจ เปิดอยู่
  การแก้เรื่องความเร็วไม่ขึ้นกับข้อนี้ (สองคำตอบช้าของ tc2 เร็ว) (2) **ผลของ tc2** (room bank ของ smoke ซึ่งเป็นแถว development ไม่ใช่ผลวัด):
  reference ถูก 0 จาก 60 arm ที่มี ban ถูก 9 จาก 60 (token +14 ถึง +34 % ต่อรอบ); `py2gen-58` reference ผิดทั้ง 24 arm ที่มี ban ถูก 1 จาก 24;
  สองคำตอบที่เขียน `</think>` ใหม่ 48 และ 66 ครั้งจบด้วยคำตอบผิด ทุกค่าใหม่ที่ ban ถูกแทนด้วยค่าผิดอีกค่า ไม่มีคำตอบถูกตัด
  (แก้ 2026-12-16: กรณีเขียนทับซ้ำแบบนี้ไม่ใช่กรณีที่ `--turn-anchor` จัดการ เพราะแต่ละรอบมีค่าใหม่ที่ถูกพิสูจน์ว่าผิด การจับรอบที่ซ้ำแบบตรงทุก token จึงไม่ทำงาน; แผน fresh-1211 ข้อ 2)

### PB-47 การกระทำของ stream ที่ถูกอ่านหลังจาก driver รับ `</think>` ที่ตามมาแล้ว ทิ้งคำตอบไว้ใน phase `answer`: steer ไม่เคยถูกวาง plan และ close ถูกข้าม
- **กรณี:** ตัวอ่านใน service ของ channel เจอการกระทำใน thinking (step back พร้อมค่าที่ steer หรือ close) แต่ service อ่าน token ช้ากว่าที่ driver รับ reply (service ตาม shim ไม่ทัน)
  และ reply นั้นมี `</think>` ของ model แล้ว driver ใช้การกระทำนั้นตอน take ครั้งถัดไป การตัดเอา `</think>` นั้นออก คำตอบจึงกลับไปอยู่ใน thinking แต่ phase ของ Rollout ยังเป็น `answer`
  service วาง plan ให้ steer ที่รอคิวเฉพาะใน thinking และ close ของ driver ทำเฉพาะใน thinking steer จึงไม่ถูกวาง plan และ close ถูกข้าม
- **หลักฐาน (2026-12-15; fake llama-server ไม่มี model; suite บน LANTA job 6809504 และ 6809628 และ probe job 6809869 ที่ `ef0c3f7` ผู้เขียนอ่านจาก probe.log):**
  `test_search_steer.EndToEnd.test_run`: step back ถูกรับ แล้ว `retrieved` มี `applied` เป็น False `not_applied` เป็น `no plan: the service made none` และไม่มี `steered value`;
  `test_py4_fork.EndToEnd.test_arms` arm v1: step back ถูกใช้ ค่าที่ steer จบครบ close ถูกรับเป็น `stream action` แต่ไม่มี `verified candidate close` เทสต์เดียวกันที่ commit เดียวกันบน PC
  ผ่านทั้งคู่และมี event เหล่านั้นครบ ทุก plan มาถึง (พลาด 0) แต่ทุก ask หลังตัวแรกรอ 34-48 ms บน LANTA เทียบกับไม่เกิน 1.1 ms บน PC: socket ของ fake shim ไม่ได้ตั้ง `TCP_NODELAY`
  (shim ของ engine และ service ตั้งไว้) บน loopback ของ Linux ข้อความเล็กแต่ละอันจึงรอ ACK ของอันก่อน flake แบบเดียวกันเคยเจอกับ `--tool-open` เมื่อ 2026-12-02 และแก้ไว้เฉพาะการกระทำนั้น
  (`2ed1e47`: step back ที่เอา `</think>` ออกให้คำตอบกลับไปอยู่ใน thinking)
- **สาเหตุ:** `Rollout.take_stream_action` คืน phase ให้เฉพาะ `act.by == 'tool_open'`
- **การแก้หรือสถานะ:** บน branch ที่ `de36c14` และ `9e61059`: phase กลับเป็น `think` สำหรับการกระทำของ stream ทุกตัวที่การตัดเอา `</think>` ออกจนไม่เหลือ เมื่อคำตอบมี thinking ของตัวเอง
  (`Rollout.thinking`; ภายใต้ `--no-think` `</think>` ที่ reply เขียนเป็นข้อความของคำตอบ); fake shim ตั้ง `TCP_NODELAY` (`--nagle` เก็บ socket แบบเดิมไว้ใช้วินิจฉัย) เทสต์ที่แดงก่อนแก้:
  `test_search_steer.Driver.test_a_finding_applied_after_the_driver_took_the_close`, `test_code_check.V1SteerClose.test_the_close_applied_after_the_driver_took_the_models_close`
  และ `...test_no_think_a_cut_past_a_close_the_reply_wrote_stays_in_the_answer`, `test_q9_channel_ban.NoDelay` ผลยืนยันบน LANTA: probe job 6809904 (`$OUT/nagle` ต้องผ่านทั้งที่มี lag
  `$OUT/nodelay` ต้องแสดงว่า lag หายไป): รัน 2 ตัว ล้ม 0 ทั้งสองแบบ ([gates README](../../results/lanta/gates-2026-12-15/README.md), แถว job 6809904; อัปเดต 2026-12-16) **ผลต่อการรันจริง:** continuation ของ fork ใน PY4F_AL และ PY4F_AL_TA ไปไม่ถึงเส้นทางนี้ (เริ่มใน phase `answer` หลัง `</think>` ของ bank
  ตัวอ่านโค้ดทำงานเฉพาะใน thinking และ answer rewind กับ answer close ตัดจาก anchor ของคำตอบ ไม่ได้ผ่านเส้นทางนี้); record ของ smoke2b บน LANTA ไม่มี stream action เลย; record ของ stage 1
  ของ fresh-1211 บน PC (5 โฟลเดอร์ 456 record) มี stream action 341 ครั้ง close ของ `code_check` 292 ครั้ง และ `verified candidate close` 292 ครั้งเท่ากัน (นับรวม ไม่ได้จับคู่ทีละอัน) และ code output 49 ครั้ง (ใช้ได้ 46, dropped 2,
  `no plan in time` 1) ไม่มี `no plan: the service made none` เลย frozen tree `5317b1b` ยังเป็นเงื่อนไขเดิม การย้าย tree ของขั้น fork เป็นการตัดสินของ master
- **วิธีไม่ให้ซ้ำ:** การแก้เส้นทางของการกระทำหนึ่ง ต้องตรวจกับทุกการกระทำที่ผ่านเส้นทางเดียวกัน (ที่นี่คือทุกการกระทำของ stream ไม่ใช่แค่ `--tool-open`); fake ที่ใช้แทน engine ต้องลอก
  option ของ socket จาก engine ไม่อย่างนั้นจังหวะเวลาของมันจะซ่อนหรือสร้าง race ขึ้นมาเอง; เทสต์ end-to-end ที่ fail ต้องบันทึกสิ่งที่เห็น (PB-45)

### PB-48 engine ไม่ทำ request ซ้ำได้เหมือนเดิม: คู่หนึ่งคือการสุ่มสองครั้ง ไม่ใช่เส้นทางเดียว
- **กรณี:** arm กับ reference รันด้วยแถว seed และ prompt id เดียวกันบน server เดียวกัน และ request ของ arm เหมือนของ reference ทุกตัวจนถึงการกระทำแรก
  แต่ข้อความของทั้งสองแยกกันตั้งแต่ไม่กี่สิบ token แรก ก่อนการกระทำใด ๆ และคำตอบที่ arm ได้เพิ่มส่วนใหญ่ไม่มีการกระทำเลย ถ้าอ่านเป็นเส้นทางเดียวที่มีกับไม่มีการกระทำ
  คำตอบเหล่านั้นจะดูเหมือน flag เปลี่ยนการ decode โดยไม่เขียน event
- **หลักฐาน (2026-12-16; อ่านเฉพาะ token id และตัวนับใน record ไม่ได้รัน engine; `results/lanta/replication-2026-12-16/README.md` หัวข้อ "Open read:
  parting before any act"):** arm เดียวกันรันสองครั้งด้วย seed เดียวกัน (รันบน PC ใช้ llama-server binary ตัวเดียว RTX 5060 Ti; แต่ละครั้งใช้ไฟล์แถวต่างกัน
  slot ที่ batch ร่วมจึงต่างกัน): control 238 คำตอบ (119 ข้อ) จาก 6 คู่รัน เหมือนกันทุก token 25 ที่เหลือแยกที่ token มัธยฐาน 57; arm antiloop 202 คำตอบ (101 ข้อ)
  จาก 5 คู่รัน เหมือนกัน 28 มัธยฐาน 45; ทุกคู่แยกก่อน token 1,024 และ 2 + 2 คู่แยกตั้งแต่ token แรก arm เทียบ control: LANTA A29 แยก 412 จาก 480 (เหมือนกัน 68)
  มัธยฐาน 53; PC A29 425 จาก 480 มัธยฐาน 53; A4 69 จาก 72 ทั้งสองที่ flag ไม่ได้เพิ่มการแยก ไม่มี flag ไหนเปลี่ยน request ก่อนการกระทำ (`tir4b.py`
  859c79c: `drive_http` `:3804-3807`, `request` `:1467-1526`, `bias` `:1340-1354`, `seed_of` `:3476`; ที่ ef162ce ก็เหมือนกัน); `--guard-progress`
  flag เดียวที่เปลี่ยนการไหลโดยมีแค่ตัวนับไม่มี event (`:1822-1830`) ปฏิเสธ 0 ครั้งในทั้งสี่รัน; คำตอบของ arm ที่ไม่มีการกระทำไม่มีตัวนับ held เลย llama-server
  สร้าง sampler ใหม่ทุก request ด้วย seed ของ request (`server-context.cpp:1725`, `common/sampling.cpp:413` ที่ 8fa1099) การสุ่มจึงซ้ำได้ ที่ต่างคือ logit;
  เอกสารของ server เองบอกทางไว้ (`tools/server/README.md:580`: logit ไม่เหมือนกันทุก bit เมื่อขนาด batch ต่างกัน และ prompt cache)
- **สาเหตุ:** อนุมาน ยังไม่ได้วัด: logit ของ request หนึ่งขึ้นกับ prompt cache และ slot ที่ถูก decode ไปพร้อมกันใน continuous batching (`cache_prompt=True`,
  `-np 13`, `-kvu`) ยังไม่รู้ว่าตัวไหนมีผลมากกว่า (วัดแล้วบน LANTA ในข้อถัดไป)
- **สาเหตุ วัดแล้วบน LANTA (2026-12-16, A/A job 6811789-91, control ของ A4, 72 คำตอบต่อชุด, server binary เดียวกัน):** รันทีละคำตอบบน
  server ใหม่ token ตรงกัน 72 จาก 72; batch ตรง 1 จาก 72; batch บน server ใหม่ทุกชุด ตรง 0 จาก 72 การ batch คำตอบพร้อมกันเป็นสาเหตุ และการรันพร้อมกันอย่างเดียวก็พอ
  จะอ่านสาเหตุรายคู่ได้ต้องรันคู่นั้นทีละคำตอบบน server ใหม่
- **การแก้หรือสถานะ:** ไม่มีอะไรต้องแก้ใน MIP sign test แบบจับคู่ยังใช้ได้ในฐานะการทดสอบอัตราของผลลัพธ์ (ถ้าไม่มีผล การสุ่มสองครั้งในคู่สลับกันได้)
  แต่อ่านเหตุรายคู่และการทดสอบจุดแยกไม่ได้บน config นี้ ผลของ arm อ่านจากอัตรา: บน LANTA A29 คำตอบ stuck ของ control 18 ข้อถูก 0 คำตอบที่วนของ arm
  (มีการกระทำ) 20 ข้อถูก 15 คู่ที่ arm กระทำ 12 คู่จบถูกทั้งสองฝั่ง ผลของ arm จึงปรากฏเป็นคำตอบที่ไม่เสีย ส่วน 11 คู่ที่ arm ได้เพิ่มตาม rule โดยไม่มีการกระทำ
  คือการสุ่มที่เส้นทางของ control วนแต่ของ arm ไม่วน การทดสอบที่ขอไว้รันแล้ว (developer อนุมัติ 2026-12-16:
  specs `a4-aa-batch`, `a4-aa-fresh`, `a4-aa-serial` และเกณฑ์ที่เขียนไว้ก่อนรันอยู่ใน `results/lanta/replication-2026-12-16/README.md`
  หัวข้อ "Engine repeat: batch or prompt cache"; อ่านด้วย `scripts/lanta/aa_compare.py` บน token id): ผลคือสาเหตุข้างบน
  ส่วนการรันที่ปิด `cache_prompt` ข้ามไป (tir4b ส่ง `cache_prompt=True` ในทุก request และ request ชนะค่าตั้งต้นของ server)
  จึงแยก prompt cache ออกจาก batch ภายในประวัติของคำตอบหนึ่งไม่ได้ สิ่งที่ผลแบบ serial แสดงคือเมื่อรันทีละคำตอบบน server ใหม่ engine ทำซ้ำได้
- **วิธีไม่ให้ซ้ำ:** ก่อนอ่านเหตุรายคู่ ให้วางจุดแยกของ arm เทียบ reference ไว้ข้าง A/A ของ arm เดียวกัน (`scripts/pc/aa_parting.py`); คำตอบที่ได้เพิ่มโดยไม่มีการกระทำ
  คือผลการสุ่ม ไม่ใช่การกระทำที่เงียบ เว้นแต่ตัวนับของ flag จะบอกเป็นอย่างอื่น; ตรวจทุก flag ที่เปลี่ยนการไหลโดยไม่มี event (ที่นี่คือ `--guard-progress`) จากตัวนับของมัน
  ต่อยอดจาก PB-17 (path noise) และ CM-15; บน llama-server ระดับ noise ของจุดแยกมาจาก engine ไม่ใช่จาก arm คำตอบสองคำตอบที่ token ตรงกันทั้งหมดไม่มีจุดแยก:
  ให้นับแยกไว้ และไม่เอาไปคิดค่ากลางหรือนับ "การกระทำที่จุดแยกหรือก่อนหน้า" (MR-77, MR-78; `part()` ใน `replicate_parting.py` และ `bed4_parting.py`)
- **นำไปใช้กับ stop (2026-12-16, addendum A8 ของ read rules ก่อนมีคำตอบ fork ใดของ fresh-1211):** คำตอบที่ถูกของ reference ที่กลายเป็นผิดใน
  arm ที่มี ban จะหยุด PY4f เฉพาะเมื่อคำตอบของ arm มี ban step (event `code ban`); ที่ไม่มีคือการสุ่ม ระบุไว้ใน `right_to_wrong_no_ban_step` ของ read-ban
  และนับใน sign test (`py4d_fork.turned_wrong_split`) คำตอบที่ไม่มี record อยู่ฝั่ง stop จนกว่าจะอ่าน ban trace ของมัน
- **นำไปใช้กับ stop ของคู่ anchor (2026-12-16, addendum A9 ของกฎอ่าน ก่อนมีคำตอบ `py4fta` ใดของ `fresh-1211`):** `read-pair` เทียบ `py4fta` (job หลัง) กับ `py4fal` (อีก job) คำตอบที่ `py4fal` ถูกแต่ `py4fta` ผิดจึงเป็นการสุ่มสองครั้ง เว้นแต่คำตอบ `py4fta` นั้นมี anchor act การรับ anchor หยุดเฉพาะเมื่อมี anchor act คือ event `answer rewind` หรือ `answer close` ที่ `before_last_mark` เป็น true (หน้าต่างของ read ในช่วงคำตอบเริ่มก่อน `</think>` ที่ model เขียน) หรือเมื่อบอกไม่ได้ว่ามีหรือไม่ (ไม่มี field, ไม่มี record หลัง `-r3`, id ไม่อยู่ใน record ของ arm, จบ `stuck` หลัง answer close); การสูญเสียอย่างอื่นลงรายการตาม id ใน `right_to_wrong_no_anchor_act` (key `rule`, `reader`, `rule, length wrong`, `reader, length wrong`) และนับใน sign test ตามปกติ โดยเก็บตัวนับของ A6 ตามที่เขียนไว้ข้างกัน (`right_to_wrong_as_written`) ยังไม่แสดง: read ที่หน้าต่างแบบ anchor จะยิงแต่หน้าต่างสั้นของ `py4fal` ไม่ยิง ไม่ทิ้ง event การสูญเสียแบบนั้นจึงถูกลงเป็นการสุ่ม; การเขียน field ของทาง channel อ่านจากโค้ดที่ `8e0d7d1` ยังไม่ได้รัน ([`py4f-fresh-read-rules.json`](../../results/modules-1205/py4f-fresh-read-rules.json), `addenda[8]`)
- **A/A ภายในรอบที่จับคู่ (SE5, 2026-12-18; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`;
  [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json), `noise_floor_identical_extract`):** คู่ที่ข้อความที่ steer
  เป็นสตริงเดียวกันทั้งสอง arm (prefix, seed และข้อความเดียวกัน) คือ A/A ภายในรอบ บน `passage` แยกกันบ่อยพอ ๆ กับคู่ที่ข้อความต่าง (คู่เหมือน 24 คู่
  rule 2 ต่อ 4, reader 4 ต่อ 2 เทียบคู่ต่าง 80 คู่ rule 14 ต่อ 13; หนึ่งในสี่ทั้งสองแบบ); `subject_relation` คู่เหมือน 22 คู่ rule 1 ต่อ 1, reader 2 ต่อ 1 เทียบคู่ต่าง 54 คู่
  rule 7 ต่อ 4, reader 7 ต่อ 2 โดยไม่สรุปอะไร token: arm ของรูปแบบใช้น้อยกว่าบนข้อความที่เหมือนกันในสัดส่วนใกล้กัน (`passage` -10 % คู่เหมือน, -18 % คู่ต่าง;
  `subject_relation` -26 %, -29 %) ส่วนต่างของ token ตรงนั้นจึงไม่ใช่ผลของรูปแบบ (แต่ละรูปรันบน server ที่เปิดของตัวเอง) เมื่อสอง arm steer
  ข้อความเดียวกันได้ ให้นับคู่เหล่านั้นแยกเป็น noise floor ของรอบเองไว้ข้างตัวเลขหลัก

### PB-49 กล่องบน Linux spawn ด้วย PATH ของตัวเอง: bwrap ที่ build เองหรือ python ที่ไม่ใช่ของระบบจะไม่ถูกใช้ และ python ของระบบ LANTA คือ 3.6
- **กรณี:** กล่องที่รันโปรแกรมใน Linux (`_PosixBox`) เรียก `subprocess.Popen` โดยส่ง `env=` ของกล่องเอง ซึ่ง PATH เป็น `/usr/local/bin:/usr/bin:/bin` Popen จะค้นชื่อเปล่า ๆ ใน PATH นั้น ไม่ใช่ PATH ของ job
  ดังนั้น (a) bwrap ที่ build เองแล้ววางไว้หน้า PATH ของ job ผ่าน `BubblewrapBackend.available()` (`shutil.which` บน PATH ของ job) แต่ตอน spawn จะ file-not-found
  (b) `python` ในกล่องคือ python ของระบบ (bind `/usr` แบบอ่านอย่างเดียว) ไม่ใช่ interpreter รุ่นเดียวกับกล่องของ PC
- **หลักฐาน (2026-12-16, อ่านจากโค้ดและเทสต์แบบปิดบน PC; ยังไม่ได้รันอะไรบน LANTA; probe job 6811796 ที่ master agent รัน):** LANTA ไม่มี `bwrap` และ `/usr/bin/python3` เป็น 3.6.15 ส่วน `unshare -U true` ได้ rc 0
  กล่อง AppContainer ของ PC รันสำเนาของ CPython ตัวที่เปิดกล่อง (`build_runtime` copy จาก `sys.base_prefix`) ซึ่งคือ 3.11.9; stamp ของ Q3 ไม่มี field ของ python
  ถ้ากล่องรัน 3.6 ค่าที่ code_check ได้จะต่างจาก PC: โปรแกรมที่ใช้ syntax 3.8+ ผ่านการตรวจของ host (3.11) แต่ `SyntaxError` ในกล่อง และจำนวน `steps` ของ py1_oracle เทียบกันไม่ได้
  fixture ของ gate เอง (`s[n:] + s[:n]`) น่าจะให้ค่าเท่ากัน (อ่านจากโค้ด ไม่ได้รัน)
- **สาเหตุ:** โค้ดของกล่อง Linux เขียนไว้สำหรับ VM ของ Colab ที่มี bwrap และ python ของระบบตรงกับที่ต้องการ จึงไม่เคยต้องเลือก executable เอง
- **การแก้หรือสถานะ:** แก้แบบ test ก่อน (`tools/test_box_python.py`, `tools/test_lanta_gate.py`)
  `bwrap_argv` ส่ง bwrap เป็น path เต็ม; `MIP_BOX_PYTHON` เลือก interpreter ของกล่อง (path เต็มเท่านั้น ไม่ fallback ไปตัวของระบบ) และ bind prefix ของมันแบบอ่านอย่างเดียว
  `scripts/lanta/build-bwrap.sh` build bubblewrap 0.13.1 (sha256 เป็น argument), `setup.sh boxpy` ทำ prefix 3.11.9 กับ package ของกล่อง PC, `integration-gate.sbatch` probe ด้วย `--want-python 3.11.9` และบันทึก bwrap กับ python ลง `lanta` ของ stamp
  เปิดอยู่: tree แช่แข็งที่ก่อน commit นี้ใช้กล่องนี้ไม่ได้ (gate import `isolation.py` ของ tree เอง) จึงต้อง freeze tree ใหม่ (ได้ `bb7e4c9` ดูข้างล่าง; [แผน](../../results/lanta/q3-gate-plan.md))
- **เจอจริง เรื่องเพดานจำนวน process (2026-12-16, smoke ของกล่องใน Q3 gate, job 6811990, tree c506a76, compute-limited · LANTA A100 node):** probe ตอนเริ่ม job ผ่าน
  (bubblewrap 0.13.1, python 3.11.9, task ของ user บน node มี 4) แล้วชุด `code-check-ban-read-antiloop` ล้มด้วย
  `IsolationError: bwrap did not start: b'bwrap: Creating new namespace failed: Resource temporarily unavailable\n'`
  สาเหตุ (อ่านจาก source ของ Linux v6.4 ตัว upstream ไม่ใช่ build 6.4.0 ของ SLES): `_limits` ตั้ง `RLIMIT_NPROC` 32 ให้ตัว bwrap เองก่อนที่มันจะ `clone(CLONE_NEWUSER)`
  `create_user_ns` (kernel/user_namespace.c) ตั้งเพดาน NPROC ระดับแม่ของ namespace ใหม่ให้เท่ากับ rlimit ของผู้สร้าง (`enforced_nproc_rlimit`) และ `copy_process` (kernel/fork.c)
  เรียก `is_rlimit_overlimit` (kernel/ucount.c) ซึ่งไล่จากตัวนับ (namespace, uid) ของลูกขึ้นไปถึงตัวนับของ user ใน namespace แรก แล้วเทียบกับเพดานนั้น
  task ทุกตัวของ user รวม thread (process ของ gate เอง) จึงถูกเทียบกับ 32 และได้ EAGAIN เมื่อเกิน ข้อที่ว่า "เกิน 32" เป็นการอนุมาน (probe เห็น 4)
  **แก้แบบ test ก่อน** (`tools/test_box_python.py`, `ProcessCap`): spawn bwrap โดยไม่ตั้งเพดาน process (rlimit อื่นยังตั้งที่ bwrap เหมือนเดิม)
  process แรกในกล่องคือ `NPROC_LAUNCHER` (`python -I -S -c` ด้วย python ของกล่อง ถ้าไม่มีใช้ python3 ของระบบ) ซึ่งตั้ง `RLIMIT_NPROC` 32 (soft = hard ไม่เกิน hard limit เดิม)
  ภายใน namespace แล้ว exec โปรแกรมเป้าหมายด้วยการค้น PATH แบบเดียวกับ execvp ของ bwrap ที่นั่นระดับแรกของการตรวจคือตัวนับของ namespace ของกล่องเอง
  เพดานจึงนับเฉพาะ task ของกล่อง (รวม pid 1 ของ bwrap โปรแกรมจึงได้ราว 30) และ user namespace ที่ซ้อนข้างในก็ยังถูกนับขึ้นมาที่ระดับนี้
  backend none และ AppContainer บน Windows ไม่เปลี่ยน smoke ใหม่และ gate ถูกรันแล้ว (ข้อถัดไป) ที่ยังต้องตรวจจริงบน LANTA คือ fork วนในกล่องต้องหยุดราว 32 โดย task อื่นของ gate ไม่ถูกนับ
- **สถานะ ช่วงหลังของวันเดียวกัน (อ่านจาก `results/lanta/rehearsal-2026-12-16/README.md`; Q3 gate ไม่มี output ของ model เป็นฝั่ง CPU ของ LANTA):**
  tree แช่แข็งใหม่คือ `bb7e4c9` (การแก้นี้ BanCache และการแก้ free_port) EAGAIN ถูกแก้ด้วยการตั้ง `RLIMIT_NPROC` ข้างในกล่อง (อยู่ใน `bb7e4c9`)
  และ **smoke ผ่านหลังจากนั้น (job 6812054)** **Q3 gate เต็มผ่านบน LANTA: job 6812084, 81 flag set, กล่องมีกำแพง (bubblewrap 0.13.1, python ของกล่อง 3.11.9),
  stamp `results/modules-1201/q3-stamp-bb7e4c9.json`** unit suite ที่ `bb7e4c9` (job 6812083) ล้มเฉพาะเทสต์ช่วง hex ตาม locale ของ `build-bwrap.sh`
  (สคริปต์ build ฝั่ง frontend); `8e0d7d1` แก้แล้ว และ suite ที่นั่น rc 0 (job 6812169) **ยังค้างอยู่:** probe จริงว่าเพดาน 32 process ยังอยู่ข้างในกล่อง
  รอบ fork อ่านค่าจากกล่องที่เก็บไว้ใน bank และไม่เคยเริ่มกล่อง gate นี้จึงไม่ครอบรอบเหล่านั้น
- **วิธีไม่ให้ซ้ำ:** executable ที่กล่องใช้ส่งเป็น path เต็มเสมอ ไม่พึ่ง PATH ของใคร และ probe ของกล่องรันโปรแกรมจริงแล้วตรวจรุ่นที่ได้กับรุ่นที่ต้องการ ไม่ใช่แค่ถามว่ามี backend ไหม (CM-12)
  เพดานรายกล่องต้องตั้งข้างใน namespace ของกล่องเอง rlimit ที่ตั้งให้ตัวที่สร้างกำแพงเป็นของตัวนั้น และถูกนับรวมกับทุกอย่างที่ user ของมันรัน

### PB-50 steer ที่ retrieve มา ถูก mark และเข้าคิวแล้วแต่ไม่ถูกใช้ ("no plan in time"): 3 จาก 49 บน LANTA; บน PC ใช้ครบ 55 จาก 55 ฝั่ง check ของ SE3 แต่ไม่ถูกใช้รูปละ 1 ในรอบ fork ของ SE5
- **กรณี:** stream detector mark จังหวะหนึ่งและใส่ steer เข้าคิว (ที่นี่คือ SE3 (a): step back ก่อนชื่อที่เดา แล้ว steer ข้อเท็จจริงที่ retrieve มาในเสียงของ model)
  และ event ถูกบันทึกเป็น `applied` False เหตุผล `no plan in time`: steer ไม่ได้ทำงานและคำตอบไปต่อเป็นของ model เอง
  ไม่ใช่ PB-47 (เหตุผล `no plan: the service made none`: ไม่เคยมี plan) ชนิดที่น่าจะเป็นคือที่ Q11 ใน [แผน modules](../plans/2026-12-02-modules-master-plan.md)
  เรียกไว้ (steer ที่หายเพราะ shim รอแค่ 50 ms, PB-13); ว่า plan มาหลังการรอเป็นถ้อยคำของเหตุผลนั้น ไม่ใช่สิ่งที่อ่านได้ที่นี่
- **หลักฐาน (2026-12-16; 4B NVFP4 W4A8 · llama.cpp · LANTA A100; การทำซ้ำ A10 job 6811991 client tree 859c79c แถว `rows-se3check-own`
  37 ข้อ x 2 seed = 74 คำตอบของ arm; อ่านด้วย `scripts/pc/se3_check_read.py` เฉพาะจำนวนและ id;
  [บันทึก](../../results/lanta/replication-2026-12-16/README.md#result-a10-search-se3-check-side-own-article-tier-2026-12-16),
  [`a10-se3chk-check-read.json`](../../results/lanta/replication-2026-12-16/a10-se3chk-check-read.json)):** คำตอบของ arm 49 จาก 74 มี steer แบบ `retrieved`
  (การรันแถวและ spec เดียวกันบน PC: 55 จาก 74); 49 จาก 49 ตรงกับบรรทัดของ oracle และมี alias ของเฉลย (atom ผิด 0); ใช้แล้ว 46 และ **ไม่ได้ใช้ 3
  (`no plan in time`) ทั้งสามผิดตาม rule** PC ใช้ครบ 55 จาก 55 ([`se3-check-oracle.json`](../../results/modules-1201/se3-check-oracle.json);
  4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER) 3 จาก 49 ตรงนี้กับ 3 จาก 49 ของ Q11 (code output ของ stage 1 ใน fresh-1211 บน PC, PB-47)
  เป็นคนละชุดกัน
  **บน PC ก็เกิด (2026-12-18 รอบ fork ของ SE5; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`;
  [`se5-read-se5.json`](../../results/modules-1205/se5-read-se5.json) `stop_wrong_atom.not_applied`):** `no plan in time` รูปละหนึ่ง:
  `passage` ใช้ 103 จาก 104 (popqa-6205548#1/1 ไม่ถูกใช้), `subject_relation` 75 จาก 76 (popqa-1693517#1/1 ไม่ถูกใช้); ฝั่งอ้างอิง `fact_line` ใช้
  104 จาก 104 และ 76 จาก 76 บนคู่เหล่านั้น PC จึงไม่ได้ปลอดจากมัน ทั้งสองคำตอบยังอยู่ในคู่
- **สาเหตุ:** ยังไม่พบ เรื่องเวลายังเปิดอยู่ event บอกว่า plan มาช้า ไม่ได้บอกว่าทำไม ที่ยังไม่ได้อ่าน: เวลาจาก ask ถึง plan ของสามคำตอบนั้น
  ที่เป็นตัวเลือกแต่ยังไม่ได้ทดสอบ: service ตามหลัง shim ภายใต้โหลดของ job, CPU หรือ Python ของ LANTA ช้ากว่าของ PC, การรอ 50 ms ของ shim (PB-13) สั้นเกินไป
  สำหรับ step ที่รันที่นั่นด้วยความเร็วนี้ ยังไม่มีอะไรที่อ่านแล้วบอกว่าความผิดเป็นของ LANTA ของกลไก หรือของการรอ
- **การแก้หรือสถานะ:** เปิดอยู่ ยังไม่มีการแก้ ผลของการทำซ้ำ (replicated: rule 11 ต่อ 1, reader 10 ต่อ 0) อ่านโดยนับสามตัวนี้รวมอยู่ด้วย
  steer ที่ไม่ถูกใช้คือ steer ที่ไม่ได้ทำงาน และตาม PB-48 คู่หนึ่งบอกไม่ได้ว่ามันจะทำอะไร ถัดไป ตาม Q11: อ่านสามตัวนี้จาก timing ของ channel (นับและเวลาเท่านั้น)
- **วิธีไม่ให้ซ้ำ:** การทำซ้ำในสภาพแวดล้อมอื่นรายงานจำนวนที่ถูกใช้ไว้ข้าง lead พร้อมเหตุผลของ steer ที่ไม่ถูกใช้ทุกตัว (lead ผ่านได้ทั้งที่การกระทำพลาด);
  เหตุผลที่บอกว่ามาช้าให้อ่านเทียบกับการรอของ shim และ CPU ของสภาพแวดล้อมก่อน แล้วค่อยโทษหรือล้างความผิดของสภาพแวดล้อมหรือของกลไก

### PB-51 runaway ภายใต้ ban: คำตอบที่ armed เขียนต่อหลัง ban step เรื่อย ๆ จน context window ตัดจบ
- **กรณี:** หลัง `</think>` ban กันไม่ให้ token ของค่าที่พิสูจน์แล้วว่าผิดออกที่ช่องคำตอบของ reply คำตอบที่ armed เขียนต่อไปได้ ทุกครั้งเป็นค่าผิดค่าใหม่และ ban ทำงานอีก และไม่จบก่อน window 262,144 token: finish `length` นับเป็นคำตอบผิด (A7) และระหว่างที่รันมันเป็นคำตอบเดียวที่ค้างอยู่ใน shard และใช้ pool เต็ม
- **หลักฐาน (2026-12-16; 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); ขั้น fork `py4fal` ของ `fresh-1211` room bank 69 fork 49 ข้อ; [บันทึก](../../results/lanta/fresh1211-fork-2026-12-16/README.md); id และจำนวนเท่านั้น):** สองคำตอบของ arm ที่ ban คือ `py4fgen-320#1` และ `py4fgen-337#3` (2 ข้อ) armed ทั้งคู่ ผิดทั้งคู่ finish `length`; ban step 6,800 และ 1,416; token ต่อเนื่อง 252,938 และ 244,068 รวม 497,006 จาก 628,388 ของ arm (reference ทั้งหมด 19,951) แต่ละคำตอบเป็น key เดียวที่ค้างอยู่ทุกบรรทัด KV ของ shard (job 6814118 และ 6814117; slot ที่ 208,821 และ 177,745 token; `kv retry` 8 บรรทัดต่อ job) ซึ่งเป็นสิ่งที่ทำให้เงื่อนไข KV ของ `pass-check` fail ที่นั่น (ไม่ dead ไม่ต้อง rerun ตาม A7) ข้างกัน development rows: สองคำตอบของ smoke tc2 ที่เขียน `</think>` ใหม่ 48 และ 66 ครั้งจบผิด (แผน module Next up ข้อ 1) รวม 4 คำตอบจาก 3 ข้อ
- **บันทึก reach (2026-12-16, คู่ `py4fta` ของขั้นเดียวกัน, 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); [บันทึก](../../results/lanta/fresh1211-fork-2026-12-16/README.md); id และจำนวนเท่านั้น):** `py4fta` (`py4fal` + `--turn-anchor`) ตอบ fork runaway ทั้งสอง `py4fgen-320#1` และ `py4fgen-337#3` ที่ finish `stop` (token ต่อเนื่อง 4,027 และ 3,418; ban step 84 และ 15; ไม่มี anchor act) และไม่มี runaway บน room bank (token ต่อเนื่อง 115,481 เทียบ 628,388 ของ `py4fal`) เป็นการสุ่มคนละครั้งของ fork เดียวกัน (PB-48) ไม่ใช่ผลของ anchor เป็นบันทึก reach ไม่ใช่ผลได้ และไม่ได้บอกว่า model เขียนอะไรระหว่าง ban step
- **บันทึก final half (2026-12-17, ขั้น fork `py4fal` ของ final half ของ `fresh-1211`, label เดียวกัน; [บันทึก](../../results/lanta/fresh1211-final-2026-12-17/README.md); สถานะ job และจำนวนเท่านั้น ยังไม่ได้อ่านคำตอบ):** KV pool ติด livelock จน fork job หนึ่งตาย (room shard c02, job 6815944): `kv retry` 533 บรรทัด watcher หยุด tir4b (exit 137) หลัง pool เต็มค้าง 2,700 วินาทีโดยไม่มีคำตอบไหนจบ; ไม่มี OOM ยังไม่ได้อ่านว่าคำตอบไหนกิน pool จึงยังไม่รู้ว่าเป็น runaway แบบนี้หรือไม่ จัดการตาม A5 rule d ที่ pin ไว้: rerun เฉพาะ hit key 3 ตัวของ `py4fal` (job 6816993, `-r2`, `--live 4`)
- **สาเหตุ:** ยังไม่พบ ยังไม่ได้อ่านว่า model เขียนอะไรระหว่าง ban step ของคำตอบเหล่านี้ และทำไม ban จึงไม่เหลือทางออกให้มัน
- **การแก้หรือสถานะ:** เปิดอยู่ ยังไม่มีกลไก แถว backlog PY4f-rw ใน[แผน module](../plans/2026-12-02-modules-master-plan.md) ต้องตั้ง gate ไม่ได้หยุด PY4f: ตัวเลขหลักนับ runaway แบบ `length` เป็นผิดอยู่แล้ว lead 26 เทียบ 1 จึงไม่ได้พึ่งมัน
- **วิธีไม่ให้ซ้ำ:** รายงาน runaway แยกในทุกผลรวม token (ที่นี่ 497,006 จาก 628,388) และนับคำตอบ `length` เป็นผิดในตัวเลขหลัก อ่านว่า model เขียนอะไรระหว่าง ban step ก่อนเสนอ act กับมัน ที่ใกล้เคียง: CM-07 (act ที่ถูกซ้ำหลัง model ปฏิเสธ), PB-37 (reply ที่หลุด closer)

### PB-52 ค่าใน box ที่เป็น dict หรือ set ไม่เคยถูก armed โดย ban แต่การทดสอบ false_ended ของ read-ban ไม่มีข้อยกเว้นนี้
- **กรณี:** `--code-ban` ไม่ arm คำตอบที่ค่าใน box เป็น dict หรือ set (tir4b `_code_ban_build` ยกเว้นชนิดนี้) แต่การทดสอบ `false_ended` ของ read-ban ไม่มีข้อยกเว้น คำตอบแบบนี้จึงไปอยู่ใน `false_ended_no_ban_hit` ทั้งที่ ban ทำอะไรกับมันไม่ได้
- **หลักฐาน (2026-12-17; 4B NVFP4 W4A8 · llama.cpp+MIP · LANTA A100 (PC text to cut); arm half ของ `fresh-1211` ข้อ 202 room bank `bank-room-c00` ทั้งสอง arm; [บันทึก](../../results/lanta/fresh1211-fork-2026-12-16/A5-LEFTOVERS.md), commit 6015642; id และจำนวนเท่านั้น):** `202#0` และ `202#1`: ask 1 ครั้ง armed false, why `not_asked`, ban step 0, finish `stop`
- **สาเหตุ:** ข้อยกเว้นอยู่ที่ขั้น build ของ ban ส่วนฝั่งอ่านไม่รู้
- **การแก้หรือสถานะ:** เป็นบันทึก reach ของ ban ไม่ใช่การพลาด เปิดอยู่: read-ban ควรแยกรายการคำตอบพวกนี้ (เช่น `not_armed_box_type`) ไม่ใช่ใส่ใน `false_ended_no_ban_hit`
- **วิธีไม่ให้ซ้ำ:** ข้อยกเว้นในขั้น build ของกลไกต้องสะท้อนในตัวอ่านที่นับการพลาดของมัน เพื่อไม่ให้ขีดจำกัด reach ถูกอ่านเป็นการพลาด ที่ใกล้เคียง: PB-51 (reach ของ ban)

### PB-53 ตัวอ่านที่ตรวจบรรทัดต้นทาง ไม่ใช่ข้อความที่ steer จริง: การหยุดเมื่อ atom ผิดทำงานไม่ได้กับรูปแบบใหม่
- **กรณี:** กลไกได้รูปแบบใหม่ของสิ่งที่ steer (SE5: `passage`, `subject_relation` ข้าง `fact_line`) แต่ตัวอ่านที่ตรวจ atom ที่ steer ทุกตัวกับ gold ยังอ่านบรรทัดที่รูปแบบเดิม steer ส่วนที่สกัดของรูปแบบใหม่จึงไม่เคยถูกตรวจ และ "atom ผิดหยุดรูปนั้น" ทำงานไม่ได้
- **หลักฐาน (2026-12-17; อ่านโค้ด, CPU, ไม่ได้รัน):** ค่าที่ steer คือบรรทัดของรูปนั้น (`tools/igc/fork_probe.py:306`, `tools/igc/search_steer.py:384-399`); ตัวอ่าน fork ตรวจบรรทัด oracle `o['fact']` (`scripts/pc/se3_fork_read.py:141-147`) ซึ่งมี gold alias ตามวิธีสร้าง oracle จึงอ่านได้ `exact` ทุกรูป และ `steered_text_is_oracle_line` (บรรทัด 144) อ่านได้ 0 สำหรับสองรูปใหม่; ตัวอ่านสดตรวจ `value` ที่ steer (`scripts/pc/se3_check_read.py:114-116`) การตรวจ store ค้างแบบกลไกตามคำตัดสินข้อ 17 (subject id และ property) ไม่ได้สร้างไว้สำหรับรูปใด (DK1 มีแต่ประโยค)
- **สาเหตุ:** ตัวอ่าน fork เขียนตอนที่ข้อความที่ steer กับบรรทัด oracle เป็นสตริงเดียวกัน
- **การแก้หรือสถานะ:** เกณฑ์ของ SE5 ([`se5-criterion.json`](../../results/modules-1205/se5-criterion.json)) ระบุไว้ว่าการหยุดนี้ทำงานไม่ได้จนกว่าตัวอ่าน fork จะตรวจค่าที่ steer
  **แก้แล้วสำหรับการอ่านของ SE5 (2026-12-18):** `se5_fork_read.wrong_atoms` ตรวจค่าของ event `steered value` แต่ละตัวเอง (บรรทัดของรูปนั้น) ว่ามี gold alias เป็น run ทั้ง token การหยุดจึงทำงานได้; ในรอบ SE5 `passage` มี 104 / 104 และ `subject_relation` 76 / 76 `STOP_wrong_atom` ว่างทั้งสองรูป (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`; [`se5-read-se5.json`](../../results/modules-1205/se5-read-se5.json), [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json))
- **วิธีไม่ให้ซ้ำ:** การตรวจสิ่งที่ steer อ่านค่าใน event ที่ steer เอง ไม่ใช่ต้นทางที่ตัดมา เพื่อนบ้าน: CM-16 (ทุกส่วนที่ steer ตรวจซ้ำ), PB-52 (ตัวอ่านที่ไม่สะท้อนกลไก)

### PB-54 API reader ไม่ให้ verdict กับ record ที่จบแล้วหนึ่งตัว แต่การอ่านยังบอกว่า reader ครบ
- **กรณี:** API reader (`tools/igc/answer_check.py`) รันบน record ที่จบแล้วของรอบหนึ่ง และการอ่านนำ verdict มาจับกับคู่; record ที่จบแล้วตัวหนึ่งไม่มี verdict และการอ่านรายงานว่า reader ครบ ขณะที่นับคำตอบนั้นไว้ใน "ไม่มี verdict นับเป็นผิด" ของฝั่งรูปแบบ
- **หลักฐาน (2026-12-18; รอบ SE5 tag `se5`; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`; [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json), `reader_fix`; id และจำนวนเท่านั้น):** `passage` popqa-1121512#1 sample 1: record ที่จบแล้ว (3,921 ตัวอักษร มี `</think>`) ไม่มี verdict หลัง `answer_check` รอบแรก การอ่านของ master agent บนรอบแรกนั้นแสดง `reader_complete` เป็น true ข้างกับ record ที่อยู่ใน `form_no_verdict_counted_wrong` รัน `answer_check` ใหม่บน PC (ใช้ `verdicts.json` เดิมต่อ) ได้ verdict ครบ (104 verdict) อ่านใหม่แล้ว reader ของ `passage` เปลี่ยนจาก 15 ต่อ 11 (นำ 4 p 0.279) เป็น 16 ต่อ 11 (นำ 5 p 0.221) และ `form_no_verdict_counted_wrong` ว่าง ([`se5-read-se5.json`](../../results/modules-1205/se5-read-se5.json)) verdict นี้ไม่เปลี่ยนผล (ไม่ผ่านทั้งก่อนและหลัง)
- **สาเหตุ:** ยังไม่พบ ยังไม่ได้อ่านว่าทำไมรอบแรกจึงข้าม record นั้น; จากที่เห็น flag ความครบของการอ่านไม่ครอบคำตอบฝั่งรูปแบบที่ไม่มี verdict (อนุมานจากสอง field ที่อยู่ข้างกัน ยังไม่ได้อ่านโค้ด)
- **สิ่งที่โค้ดบอก (`tools/igc/answer_check.py` อ่าน 2026-12-18 ไม่ได้รัน):** script ไม่มี exit code ของตัวเอง exit 1 มาจาก Python เอง: `SystemExit` พร้อมข้อความเมื่อไฟล์ env ไม่มี `ANSWER_CHECK_BASE_URL`, `_API_KEY` หรือ `_MODEL` (เกิดก่อนอ่านใด ๆ จึงไม่ใช่การรันซ้ำที่เติม verdict) หรือ exception ที่ไม่มีใครจับ verdict ถูกเขียนลง `verdicts.json` ทีละตัวเมื่อได้มา (`read_all`) ก่อนจะอ่าน `records.json` อีกครั้ง เขียน `triage.json` และพิมพ์แถวที่ไม่ตรงกัน exception ในส่วนท้ายนั้น (ไฟล์ record ที่เขียนไม่เสร็จ แถวที่ triage รับไม่ได้ หรือการพิมพ์ที่ encoding ของ console รับไม่ได้) จึงจบด้วย exit 1 โดย verdict ที่ได้มายังถูกบันทึก ยังไม่ได้อ่านว่าการรันซ้ำจบด้วยข้อไหน (ไม่ได้เปิด log) โค้ดยังชี้ตัวเลือกสาเหตุของช่องว่างรอบแรก: `read_one` เลิกหลังลอง 4 ครั้งเมื่อเจอ error ของเครือข่ายหรือการ parse หรือคำตอบที่ parse ไม่ได้ พิมพ์เพียง id กับชนิด error แล้วไม่คืน verdict และการรันยังจบด้วย 0; การรันซ้ำถามใหม่ทุก key ที่ `verdicts.json` ยังไม่มี
- **การแก้หรือสถานะ:** เติมช่องว่างด้วยการรัน `answer_check` ใหม่ (จบด้วย exit 1 และ verdict ที่ขาดถูกบันทึก ตามที่โค้ดข้างบนเปิดให้เป็นได้) และอ่านใหม่; ตัว flag ยังเปิด
- **วิธีไม่ให้ซ้ำ:** ก่อนเชื่อการอ่าน เทียบจำนวน verdict กับจำนวน record ที่จบแล้วทั้งสองฝั่ง และถือว่าคำตอบใดในรายการ "ไม่มี verdict" แปลว่า reader ไม่ครบ ไม่ว่า flag จะบอกอะไร; รัน reader ใหม่ก่อนอ่าน คำตอบที่จบแล้วจึงไม่ถูกนับผิดเพียงเพราะไม่มี verdict เพื่อนบ้าน: PB-19 (scorer ที่อ่านต่างจากที่ตั้งใจ), PB-44 (คำตอบที่จบแล้วแต่ไม่มี record)

### PB-55 ตัวนำจากคำที่ซ้อนกันถูกใช้เป็นคำตัดสินการหยุด โดยไม่ดู base rate ของมัน
- **กรณี:** กฎหยุดถามว่าคำตอบที่ถูกกลายเป็นผิดเพราะสิ่งที่ steer หรือไม่ (ค่าผิดอยู่ในข้อความที่ steer และไม่อยู่ในของตัวอ้างอิง) ตัวแทนราคาถูกชี้คู่ที่มีคำบางคำในคำตอบอยู่ในข้อความที่ arm steer และไม่อยู่ในของตัวอ้างอิง; คู่ที่มันชี้ถูกเขียนเป็นการหยุด ทั้งที่ไม่เคยวัดตัวแทนนี้บนคู่ที่ไม่ได้กลายเป็นผิด
- **หลักฐาน (2026-12-18; รอบ SE5 tag `se5`; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, client tree `c6d38fe`; [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json) `stop_right_to_wrong_by_steer`; จำนวนและ id เท่านั้น):** ตัวนำระดับคำ (`se5_fork_read.narrow` ซึ่ง docstring เรียกว่า "a lead for the read of the wide list, not a verdict") ชี้ `passage` 3 คู่ และ `subject_relation` 1 คู่; 3 คู่ถูกเขียนเป็นการหยุด (`passage` popqa-5913311#0/1, simpleqa-1258#0/1; `subject_relation` popqa-1787935#1/0) และบันทึกเช่นนั้นใน commit ab11a42 และ 299e589 การตรวจซ้ำ (`recheck_2026_12_18`) วัด base rate ของตัวนำบนคู่ที่ส่วนที่สกัดต่างกัน ตาม reader: `passage` ถูกกลายเป็นผิด 2 / 9, ผิดกลายเป็นถูก 5 / 12, ถูกทั้งคู่ 11 / 16, ผิดทั้งคู่ 11 / 42; `subject_relation` 1 / 2, 1 / 7, 3 / 7, 6 / 38 มันจึงยิงบ่อยอย่างน้อยเท่ากันในที่ที่รูปแบบไม่ได้ทำให้แย่ลง ในระดับค่า (คำของคำตอบที่ยืนยัน หักคำของคำถามและของ gold) คำที่อยู่เฉพาะในส่วนที่สกัดของรูปคือ 2 จาก 26, 2 จาก 31, 6 จาก 10 และ 2 จาก 10 `all_in_form_value` เป็น false ทั้งสี่: ไม่มีคำตอบที่ยืนยันตัวใดอยู่ในส่วนที่สกัด การหยุดถูกถอน ทั้งสองรูปเป็น `no_pass` (ERRATA MR-80)
- **สาเหตุ:** docstring ของตัวแทนบอกเองว่าเป็นตัวนำ การอ่านครั้งแรกใช้เครื่องหมายของมันเป็นคำตัดสิน และไม่ได้นับว่ามันยิงบ่อยแค่ไหนบนคู่ที่ไม่ได้กลายเป็นผิด
- **การแก้หรือสถานะ:** ถอนใน docs แล้ว (แถว SE5 และรายการ 4 ของ Next up ในแผน, IV-S1, PB-25, `[^se5]` ใน INDEX และ benchmarks); SE5 ปิดเป็น `no_pass` โดยคง `fact_line` ตามที่เกณฑ์เขียนไว้สำหรับกรณีไม่มีรูปใดผ่าน
- **วิธีไม่ให้ซ้ำ:** ก่อนให้เครื่องหมายของตัวแทนกลายเป็นการหยุด วัดตัวแทนบนทุกชนิดผลของคู่ (ถูกกลายเป็นผิด ผิดกลายเป็นถูก ถูกทั้งคู่ ผิดทั้งคู่) และตรวจเงื่อนไขของเกณฑ์เองในระดับค่า (คำตอบที่ยืนยัน ไม่ใช่คำใดก็ได้ที่ซ้ำกัน) ตัวแทนที่ยิงบ่อยเท่ากันในที่ที่ไม่มีอะไรผิด ไม่ใช่หลักฐานของความเสียหาย เพื่อนบ้าน: PB-17 (path noise ที่ถูกอ่านเป็นผลของ act), PB-48 (คู่หนึ่งคือการสุ่มสองครั้ง), PB-53 (ตัวอ่านที่ตรวจข้อความผิดตัว)
