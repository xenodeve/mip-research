# Interventions: every kind of act MIP has, and why each worked or failed

One entry per kind of act, across all modules. Each entry gives: **what** it does; **where** in the stream (the thinking, or after
`</think>`); its **kind** (force: the value's tokens steered, nothing else allowed; raise: only the model's own candidates that spell the
value kept; ban: tokens removed, nothing forced; cut + put: text cut and a close or cue put; step back: the text cut back to before a
value; write: software writes the final value; count only); the **ruling** that allows it; the **best measured result** with its build
label and record; **why** it worked or failed, at the level of the mechanism; and what **transfers** to other modules. Numbers are
copied from their source (linked); the source wins on any disagreement. Status words as in [INDEX](../INDEX.md#categories).

How to read the "why": a cause is stated only where a record shows it (a fork test at the act, a read of the replies, a probe);
otherwise the entry says the cause is not read. A "why" marked *(a reading)* is an interpretation of the records, not a measured
cause. "Not shown" means no lead beyond noise; it is not a measured harm.

[ภาษาไทย](#ภาษาไทย)

## MIP-Math

### IV-M1 The value put at `=` (General Style)
- **What:** at an `=` the model writes in its thinking, software reads the expression before it and puts the exact value, in a form
  true under every reading of `=`, with no note (`--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join`,
  the echo guard). [inject](../inject.md#inline-put-general-style)
- **Where / kind:** thinking, **at the slot, before the model writes its own value**; a text put on vLLM, a force through the channel
  (IV-M2).
- **Allowed by:** "Software computes, the model reasons" (2026-11-06); "A fixed computation is software's" (2026-11-12).
- **Best measured:** H3 (1,526 fresh traces of 4 other models, offline replay): 94.4 % of plain-arithmetic `=` put, 0 false of 41,176,
  and the value those models wrote next equal to the put 31,621 of 32,812 (software's value agrees with the model's own; a replay, so
  it does not measure a put being believed, PB-11). Audit of every put of the A100 arms: 0 wrong of 39,046 (**4B bf16 · vLLM ·
  A100**). With the closers, round 9's frozen set: 215 vs 161 of 240 by the rule, API reader 216 vs 161, p 9e-13 (**4B NVFP4 W4A8 ·
  llama.cpp · PC layer**; [benchmarks](../benchmarks.md)).
- **Why it works:** *(a reading)* the value enters where the model would write it, before a wrong value exists, so the context never holds a wrong
  value for the model to return to; most of the time the model's own next token was already the value (IV-M2's rank probe). The put
  has no live measurement of its own as a fix: with the closers the arm wins, alone it lost (next line).
- **Why it was not enough alone:** the General Style alone raised re-check words +14 % and lost to control, 197 vs 209 of 240, every
  wrong answer a loop (**4B bf16 · vLLM · A100**, [failures](../failures.md) I10): the gain came with the loop closers (IV-A1, IV-A2).
  A put form true but not in the model's own spelling (`9/2` for `0.9 \times 5`) started a loop ([failures](../failures.md#patterns-mip-itself-caused-fixed-in-the-put)).
- **Re-check words on the current stack (2026-12-06; a paired CPU re-read, descriptive; **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, bed 4, 586 pairs, 293 q; [`stack-q11-recheck.json`](../../results/modules-1205/stack-q11-recheck.json)):** the stack carries no suppression of re-check words. With tir4b's list, per answer 63.3 against control's 63.7 (paired -0.3, 95 % interval by question -6.6 to +5.9); per 1,000 thinking tokens 8.07 against 7.03 (the stack's thinking is shorter). Where neither arm looped (345 pairs, 219 q) level; higher where both finished (499 pairs, 276 q: 56.5 against 45.6 per answer); lower only where control stayed stuck (96.9 against 163.9). A rejection word within 40 tokens after a value at the same kind of slot: 22.3 % after a value MIP steered, 28.1 % after stack's own, 13.0 % after control's own; where neither looped 16.5 %, 12.6 % and 9.9 %. The rate is not below control's.
- **Transfers:** steer each value at its slot as the model writes it, in the model's own spelling, no note; pair it with a loop closer.

### IV-M2 The token channel: force and raise (the two kinds of steering)
- **What:** the engine hands MIP every token; at an `=` whose expression MIP computes, the next tokens are restricted to those that can
  still spell the value in any tokenization (`--channel --think-only`). Two kinds (developer, 2026-11-15): **raise**, keep only the
  model's own candidates (top_k 20, then top_p 0.95) that spell the value, dropped when none does; **force**, insert it when the model
  lacks it. [inject, token channel](../inject.md#token-channel---channel), [arm CS](../inject.md#steering-among-the-models-candidates-arm-cs-2026-11-15)
- **Where / kind:** thinking only; force or raise, recorded per step.
- **Allowed by:** the token channel design (2026-11-12); the two kinds (2026-11-15); nothing after `</think>` (2026-11-29).
- **Best measured:** gates 1-3 pass; round 10 short run, 5,789 steered values, none wrong; on 16 missed rows 5,699 steered, 2 wrong
  (an evaluator read `x 10^k` after a division as one number: ERRATA MR-39, MR-40); against text puts no gain beyond noise (21 vs 19
  of 32, p 0.39); since bed 4 `stack` runs through it (all **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**). Rank probe: the right value's
  first token was already the model's rank 1 at 92.3 % of 300 puts (**4B NVFP4 W4A8 · llama.cpp · RTX 5060 Ti**, stock server, round 9
  General traces; [`rank_probe.txt`](../../results/token-channel/rank_probe.txt)). Raise in arm CS: 32,436 steps raised, 605 forced; the
  box's raise offered 135 times, taken 16 (119 declined: the model's candidates spelled a decimal); `</think>` raised at 4 of 7,841
  offers ([`steer-prelim-5060.txt`](../../results/round10/steer-prelim-5060.txt)).
- **Why:** the 92.3 % has two readings, both on record: `AGENTS.md` reads it as low reach for widening the arithmetic readers (the
  steer seldom changes a token); here it also shows what a steer at the slot is: mostly the model's own next token kept on course,
  cheap and believed. A raise can only move a token that is already a candidate; a decided form or a `</think>` the model does not
  consider is out of its reach (PB-05).
- **Transfers:** force where software knows the value exactly; do not expect a raise to change a decision the model has made.

### IV-M3 The question's computation at the start (`--question-line`)
- **What:** when the question reader reads the whole question as one fixed computation, `expr = value` is steered at the start of the
  thinking; the model writes the answer. Class guided by software. [detect](../detect.md#question-reader-catch-point-1)
- **Where / kind:** thinking, before the model writes anything; force through the channel.
- **Allowed by:** "A fixed computation is software's" (2026-11-12).
- **Best measured:** in `stack`, no measurement of its own apart from `stack`. Round 10 short run (development rows): pairs A vs CH 9 / 0
  (p 0.002), the difference on questions that are one fixed computation, none beyond noise on the 18 pairs the line does not reach
  (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; [inject](../inject.md#token-channel---channel)).
- **Why:** the value is in the context before any chain of the model's exists. The detector was first bound to the test's wording
  (PB-14).
- **A limit seen on the stack (2026-12-06; descriptive):** in 3 of the 10 wrong `stack` answers beyond the scorer in bed 4's cross-tab (3 q; **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**), the line held the key's value, the thinking closed at once, and the model lost the value in its own reply (two sign slips, one factor read twice). The line puts the value first; it does not hold it through the reply. Record: [`stack-q10-wrong-classes.json`](../../results/modules-1205/stack-q10-wrong-classes.json).
- **Transfers:** where software knows the answer's value before the model starts (a program's output, PY4), put it first, not after
  the model has worked its own.

### IV-M4 The question's own words put back (`--question-quote`)
- **What:** where the model's copy of the question's expression reads to another value, the question's words are put back once.
- **Where / kind:** thinking, at the line that copies the question; put.
- **Best measured:** stored text: fires on 15 of 442 answers, all 15 read by hand as real mis-copies; round 10 short run, every quoted
  value right (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; [failures](../failures.md) P4, P5). In `stack`; no measurement of its own.
- **Why:** the slip is fixed at its source (the copy of the input), before the derivation builds on it.
- **Transfers:** check the model's copy of the input (a program, an argument, a name) before checking what it derives from it.

### IV-M5 Values at other slots: letter counts, `\approx`, too-long values
- **What:** `--letter-count` (the string the question asks about, counted, put at the start); `--approx-put` (after `\approx`, the value
  to 10 significant digits); `--long-value` (an exact value too long to be a step, cut and marked `...`).
- **Where / kind:** thinking; put at the slot.
- **Best measured:** letter counts: 14 of 14 fixed wordings right offline; `\approx` replay: of 3,242 read, a model slip 336 (12 %), 0
  misreads in 34 read by hand; long value: 86 puts on 2 questions, 0 misreads ([failures](../failures.md) P7, P11). All in `stack`, no
  measurement of their own.
- **Why:** each extends "the value at its slot" to a slot the `=` reader did not see; the letter count reads the string from the
  question, not from the model's copy (a program that counts the model's misquote counts the misquote).
- **Transfers:** find the slots the model writes values at in the new module (an output line, a trace line, a fact's name), not only the
  one the first reader saw.

### IV-M6 A false closed equation stepped back and steered (D8), and the factor fact
- **What:** a finished line of the division algorithm, a factor pair or a factorization read as true / false / unknown; a false one is
  stepped back and the right completion steered, **only where the slip changes what follows** (`--closed-equation`). The factor fact
  (`st-factor-fact`): the gcd or smallest factor put where the model runs a trial division.
- **Where / kind:** thinking; step back + force.
- **Allowed by:** "A false step in the thinking is stepped back and steered" (2026-11-25).
- **Best measured:** 144 stored answers: 829 false lines, 2 acts, both values right ([inject](../inject.md#closed-equation-steering-and-the-repeating-decimal-built-2026-11-25-not-wired));
  in `stack`. Of 939 false lines after the readings, 870 are `N = p x q + r` whose conclusion stands ([math plan](../plans/2026-11-25-math-master-plan.md) D section).
  Factor fact, fork test at the act: rule +3 / -3, reader +3 / -2 of 64 pairs, not shown (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**,
  [`ff-fork-4070.json`](../../results/bed4/live/ff-fork-4070.json)).
- **Why:** most false lines change no conclusion; acting on them costs a step back for nothing (PB-30). The factor search's cost is
  the search, not its slips (math plan L5).
- **Transfers:** before stepping back on every false line, count how many change the conclusion.

### IV-M7 The repeating decimal (`--repetend`)
- **What:** the pre-period, repetend and period of a quotient, computed and steered like any value. In `stack`; 3 acts within the bound
  on 144 stored answers; no measurement of its own. **Allowed by:** 2026-11-25 ("a value software computes, not a hint").
- **Transfers:** a notation the model struggles to write is a value software computes, not advice.

### IV-M8 Soft plans beyond `=`: `--relation-put`, `--suppress-wrong`
- **What:** a value put after `\equiv` or a value word (`is`, `equals`); a known-wrong value's tokens lowered at an `=` the echo guard
  leaves. Soft: before the first character only another number's start is banned, so a word may still come.
- **Where / kind:** thinking; soft force (relation-put), lower + soft force (suppress-wrong).
- **Best measured:** bed 4 W5, 168 `div_big` q x 2 against a paired `stack` (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 5060 Ti):
  relation-put reader +14 / -5 (p 0.032), rule +13 / -5 (p 0.048), passes on the arm half; suppress-wrong reader +12 / -6 (p 0.12),
  tokens x1.22, not shown. The combination with IV-M9 was not confirmed on the final half (rule +6 / -6). Not in `stack`.
  [benchmarks, bed 4](../benchmarks.md#bed-4-each-mechanism-at-its-point-and-the-best-config-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-11-2930)
- **Why:** the wins are mostly answers that box the exact fraction where `stack` boxed a cut decimal; the discordant pairs part before
  the arm's own act (path noise at the parting point), so the lead reads the configuration in aggregate, not one act's effect
  (ERRATA MR-57).
- **Transfers:** read where arm and reference part before crediting an act.

### IV-M9 The closing line (`--closing-line`, I6)
- **What:** at a thinking loop close on a fixed computation, `expr = value` steered as the thinking's last line, then the close; the
  model writes the answer.
- **Best measured:** replay 46 lines at 82 closes, all right; W5 rule +13 / -2 (p 0.004), reader +14 / -3 (p 0.006), passes on the arm
  half; with IV-M8 not confirmed on the final half (+6 / -6) (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**,
  [`confirm-read.json`](../../results/bed4/confirm-1201/confirm-read.json)). Not in `stack`.
- **Why:** *(a reading)* 5 of 6 wrong answers of frozen10's arm A (**4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**) followed a loop close: the answer turn drifts after a close; a computed line before
  the close keeps the value in front of the answer. That a lead on one half did not hold on the next is the noise the final half
  exists to show.
- **Transfers:** a close is the moment a model is most likely to drift; give the computed value just before it, in the model's voice.

### IV-M10 Software writes the answer: `--exact-answer`, `--verified-close`, `--system-route`, arithmetic mode
- **What:** where the question is one fixed computation software reads exactly (or the model's value is verified exactly), software
  writes the boxed value. **Kind:** write. Class "written by software".
- **Allowed by:** 2026-11-26 ("what software can do at once, software does"); the 2026-11-11 withdrawal of `--exact-answer` as a model fix
  stands for its old numbers ([ERRATA](../ERRATA.md) MR-35 to MR-37).
- **Best measured:** frozen10, `--verified-close`, by the exact scorer: strict B 94 vs A 90 of 96 (B alone 4, p 0.0625); with either
  open convention 94 vs 91 (p 0.125); with both 94 vs 94; B's gains are answer forms, not values, class written by software (**4B NVFP4
  W4A8 · llama.cpp+MIP · Colab L4**; ERRATA MR-41, which corrects the rule's 93 vs 90); bed 4 `final` (`stack` + `--system-route`) against `stack`: 0 / 0, no room; arithmetic mode
  157 vs 120 of 160, thinking off, a development result (**4B bf16 GGUF · llama.cpp · 5060 Ti**, ERRATA MR-42).
- **Why:** exact where the reading is exact; the room it has depends on how much the reference already gets right (on bed 4, `stack`
  left none).
- **Transfers:** PY4 (c) is this entry in the sandbox (IV-P1). Report the class; never call it the model's answer.

### IV-M11 A verified candidate closes the thinking (G12, `--verified-candidate-close`)
- **What:** when software's exact check says the value the model reached satisfies the question, the thinking is closed; the model
  answers its own value. **Kind:** cut + put (`</think>`). Class the model's own.
- **Best measured:** bed 4 arm half, `bx-vcc`: **+3 / -10 on `mul_div_longer`, stopped by the stop rule** (**4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**; [math plan](../plans/2026-11-25-math-master-plan.md), bed 4 section). The cause of the 10 losses is not read in
  the catalog.
- **Transfers:** a close on a verified value is not safe by construction: in PY4 (a) it worked (IV-P2); here it lost. Measure it per
  module, at its point.

### IV-M12 A path proved false, named in the thinking (G13, `--wrong-path`)
- **What:** where an exact check proves a candidate or line false, step back and put a line in the thinking that the path is wrong,
  with its computed reason (never the method, never the right value); variants silent / check / fact / sentence (sentence a labelled
  comparison arm only).
- **Allowed by:** 2026-11-26 (amends "no inserted notes" for this case only).
- **Best measured:** bed 4 arm half, `bx-wp-check`: **+2 / -5, stopped** (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**). The cause is
  not read in the catalog.
- **Transfers:** in PY4 the same act (the false side, `f(x) != stated`, PY4d) did not move the reply either (IV-P5). Stepping back on a
  value the model reached by its own chain has not been shown to help in any module so far.

### IV-M13 A correction after the line (`--check-hand`)
- **What:** each hand value is checked at its line end and a correction written. **Kind:** put after the model's value.
- **Best measured:** DeepMind 160: 116 against base 121; 22 values corrected on 17 rows, **the model redid the work after each**
  ([failures](../failures.md) I11, label as the source gives it: "4B · L4"); false corrections found by replay (D15, D16).
- **Why:** *(a reading)* the correction arrives after the model has written its value and built on it; to the model it reads as a reason to doubt,
  so it re-derives. This is the Math-side instance of PB-01.
- **Transfers:** a check after the line is evidence for a step back, not a fix by itself; prefer the value at the slot (IV-M1).

### IV-M14 Notes, hints and soft overrides (what did not work)
- **What:** the ` (exact)` note; a fixed sentence (`This value is exact and final.`); a system hint ("marked values come from a
  calculator"); a trust line; a block forced open with a sentence; the soft logit override (+8); the re-check hold-down (-30 on
  re-check words).
- **Best measured:** ` (exact)`: re-check words within 300 characters 41 -> 65 % and 35 -> 57 % (**4B bf16 · HF transformers · A100**, failures I1);
  a fixed sentence +27-35 points (`AGENTS.md`, no build label given there); the system hint copied into new loops, re-check sentences 290 -> 333 (Gyro-M, I6); trust
  line ignored, a printed -530 re-checked for 12,000 tokens (S12); logit +8: 19/48 vs 21/48 at 2.8x wall time (I13); hold-down: cut
  answers 3 -> 9, tokens per right answer +43 % (I14).
- **Why:** *(a reading)* text in software's voice is read by the model as a claim to verify; a note on a value draws the check it meant to prevent.
- **Transfers:** no hint, in any module (rule 3c): the value alone, in the model's voice, in the stream (PB-02).

### IV-M15 The working after the question line, and the close after it (`--question-work`, `--question-close`)
- **What:** after the question line `expr = value`, software puts the working (every operation in order, `a op b = c`, the gcd and the
  reduced terms); `--question-close` then puts `</think>` so the model answers at once (developer, 2026-11-15). **Kind:** put; close.
  [inject](../inject.md#the-working-after-the-question-line---question-work)
- **Best measured:** live development run, 10 rows x 2 seeds (**4B NVFP4 W4A8 · llama.cpp · PC layer**, rule score only, the reader
  refused every call): the working's 214 lines right, B + working 9 vs 7 (5060 Ti) and 10 vs 10 (4070 SUPER), noise, and the rows shaped
  the working, so not a measurement. The close: 20 of 20 closed, **3 right -> wrong**, off (failed its pass rule, 2026-11-15).
- **Why** (read, inject.md): the work the thinking did moves into the final answer, where MIP does not steer: `1395#0` spent 38,080 tokens
  there on long division and boxed a rounded decimal; `2783` divided by hand in both seeds. The boxed value matched the put value in
  15 of 20.
- **Transfers:** a close right after a value software steered does not carry the value into the reply when the model still wants to work:
  the Math precedent of PY4b V1 (IV-P4, PB-01, CM-03).

### IV-M16 The writing convention (`--write-convention think`; `system` the comparison)
- **What:** one first-person sentence of the convention (a relation per line in LaTeX, `Let $x$ = ...`) steered at the start of the
  thinking, so the model writes in a form the readers read; the system line is the hint comparison (X8, ruled allowed 2026-11-26). **Kind:**
  a steered opening.
- **Best measured:** session 3 m1 (**4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**): on control's base 9 of 14 pairs lost (stuck, loop
  kinds C / F after the answer); with the stack under it (`best`) 0 of 16 lost; `convsys` against `convention` 5 to 1 on 10 pairs (6 q),
  not beyond noise ([per-arm bed plan](../plans/2026-11-27-per-arm-bed-plan.md)). A coverage and trade-off arm; needs a first pass.
- **Why:** not read beyond the loop kinds; a form the model was not trained on can cost answers, which is why its gate is "no right answer
  turned wrong" against a paired control.
- **Transfers:** a steered opening is measured with the anti-loop under it (IV-A9); alone it adds loops.

### IV-M17 The derivation software computed, steered (X12)
- **What:** where software solved the question (or a restatement it proves equivalent), the derivation steered into the thinking as
  plain equations in the model's voice, then a close the trust gate licenses; on the model's own setup the derivation may be steered but
  nothing closes or writes (developer, 2026-11-26, rule 3c). **Kind:** steered lines; close.
- **Status:** an idea in the math plan's backlog (X12), **not built, not measured**; its reach is unknown until stated on rows.
- **Transfers:** the derivation before a close is the answer to IV-M15's failure (the close after a bare value let the work move into the
  reply); it is the form PY5's trace check would take in the sandbox.

### IV-M18 Values in the final answer (arm BA, `--steer-box`): withdrawn
- **What:** values steered after `</think>`. **Withdrawn 2026-11-29** (the latest rulings stand): nothing is steered after `</think>`,
  except the bans of rulings 14 and 15 (IV-Y1, IV-P6). Its scan read on stored text only (4,744 places, all right by gate 3, 0 inside a
  box) stays in [inject](../inject.md#values-in-the-final-answer-arm-ba-b-without---think-only-2026-11-15) as history.

## MIP-Antiloop

### IV-A1 The loop close (A, `--loop-close`)
- **What:** `</think>` put on a thinking loop so the model answers. **Kind:** cut + put. In `stack`.
- **Best measured:** loop rows on the A100, 24 x 2: 25 -> 37 of 48 (+13 / -1) (**4B bf16 · vLLM · A100**; [antiloop](../antiloop.md#a-loop-close---loop-close)).
- **Why:** a loop with the answer already reached is cost, not reasoning; the close lets the model state what it has. The risk: closing
  too early, an unfinished step boxed (failures L7, P12; 3 answers hurt in round 9).
- **Transfers:** each loop kind its own handling (PB-04); a close is the strongest single act on record when the model is stuck.

### IV-A2 The answer close (B, `--answer-close`)
- **What:** a loop in the answer cut to one round, then the cue `The final answer is $\boxed` and one value. In `stack`.
- **Best measured:** cut answers 3 -> 1 on the A100; replay 0 acts on 370 right answers; the cue ending before `{` (Qwen writes `{-` as
  one token): minus kept on gold-negative values 41 -> 100 of 112 (failures P6).
- **Why:** the cue's last characters decide the tokenization of the value that follows (PB-13).
- **Transfers:** a fixed string ends where the model's next token can be any of its spellings.

### IV-A3 The loop detectors (repeat, counting + guard, line-back, V7, shape cap, cover cap)
- **What:** exact cycle 20 rounds (8 past 512 tokens); digit-masked cycle 64 rounds with progress let through; a line of 12+ tokens 16
  times; V7 6 rounds over 500+ tokens at every line end; digit runs as one token, 1,024 rounds; 97 % of 32,768 tokens repeating a
  12-gram. In `stack`.
- **Best measured:** V7 replay 0 of 915 right answers touched, 212 of 243 loops sooner; cover cap 0 of 1,078 (**4B bf16 · vLLM · A100**).
  V7 closed 2 right answers early (failures I17). Each constant has its source ([constants](../plans/2026-11-25-constants.md)).
- **Why:** a detector is judged inside its own condition; one detector per shape, the union covers.
- **Transfers:** the same counts read a tool livelock (IV-A7) once the harness reads them there (PB-27).

### IV-A4 The answer rewind (`--answer-rewind 2`)
- **What:** a loop in the answer cut out whole and drawn again with another seed, up to twice, before the cue; nothing put. In `stack`.
- **Best measured:** no measurement of its own apart from `stack`; round 10 short run (development rows) P2, P3, P12's answers right.
- **Why:** resampling lets the model write its own value instead of software boxing what a loop left on the page (forced extraction
  fails, arXiv 2604.06613).

### IV-A5 The loop value (D, `--loop-value`)
- **What:** the question's exact computation put before a close. **Best measured:** value right 12 of 20 times, **adopted on none of
  the 2 division rows**: the model read it and restarted its long division (**4B bf16 · vLLM · A100**; failures P14). Kept as option.
- **Why:** *(a reading)* put after the model's own long chain, the value was a claim against its work; the model went back to the work. PB-01.

### IV-A6 Words and holds that did not end loops: the settle line, the nudge, ThinkBrake, the hold-down
- **Best measured:** settle line alone ended 7 of 49 doubt loops; settle then close at once 32, the close alone 31 (**4B NVFP4 W4A8 ·
  llama.cpp · PC layer**, [settle probe](../plans/2026-11-10-settle-adoption-plan.md)); the first sample (38 of 49 keys): settle 6, close 26.
  The voice line 6 of 49 (I15). The nudge (`Wait, let me rethink...`): acted on 30 cut and 18 right answers, dropped. ThinkBrake: `</think>`
  never within 1.0 nat in 47 loops (I16).
- **Why:** wording does not end a doubt loop: after `Checked exactly: ... holds.` the model wrote `Let me re-check ...`. A line goes with
  the close, not in its place.
- **Transfers:** PB-03. Do not try to talk a model out of a loop.

### IV-A7 The tool livelock read + the answer close (TL-gap)
- **What:** a run of calls, each the same tool, arguments and reply as one period back, 20 rounds (8 past 512 tokens a round, only on
  rounds the model wrote alone): the call is cut unanswered and the answer cue ends it. [antiloop](../antiloop.md#tool-livelock-tl-gap-built-2026-12-03)
- **Best measured:** arm half misses (9 q, 8 seeds): pairs rule 12 vs 0 (p 0.00024), reader 10 vs 0, stuck 0 vs 25; **confirmed on the
  final half's misses** (18 q): rule 20 vs 2 (p 6.1e-5), reader 20 vs 1; trade-off on 40 right q: 0 right -> wrong (**4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**, RTX 5060 Ti; [`tlfinal-confirm.json`](../../results/tools-b1/tlfinal-confirm.json)). Over the whole TL3 bed
  it did not pass (5 vs 1, p 0.109; ERRATA MR-66): the livelocks move with the draw.
- **Replication · LANTA A100** (2026-12-16, the arm half misses rerun with the same rows, seeds, flags and client tree; 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100): samples 2-7 rule 8 vs 2 (p 0.055), reader 7 vs 2: same direction. LANTA's control got 36 of 54 right against the PC's 31, the arm 42 against 43, so the room was smaller. The 2 control-only answers parted at tokens 31 and 2 and met the arm's acts thousands of tokens later (touched losses; no act there puts a value). Every pair that parts does so before any act can fire (69 of 72 part, median token 46; 3 identical, MR-77), so the parting test does not discriminate here; 5 of the 8 window gains carry no act anywhere, checked 2026-12-16: no flag changes decoding without an event; they are the engine's draws, the same arm run twice with the same seed parts as early (PB-48). Tokens: the arm +29 % in the window against about -3 % on the PC, mostly three pairs ([record](../../results/lanta/replication-2026-12-16/README.md#result-a4-tools-tl-gap-misses-2026-12-16)).
- **Replication · LANTA A100, Tools fresh whole bed** (2026-12-16, 240 q x 2 seeds rerun with the same rows, seeds, flags and client tree 859c79c; 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100): 480 pairs, rule 14 vs 1 (p 0.00049), reader 13 vs 1 (p 0.00092): replicated (PC 12 vs 2). Control stuck 18 (the PC 14), the arm 0. The 1 control-only answer parted at token 12 and met the arm's loop close later (a touched loss; a loop close puts no value). No pair has an act at or before its parting point, so the parting test does not discriminate here; 11 of the 14 gains carry no act anywhere (3 do), checked 2026-12-16: no flag changes decoding without an event; they are the engine's draws, the same arm run twice with the same seed parts as early (PB-48). Tokens: the arm +6.5 % against +22.1 % on the PC, paired median 0 in both; written by software 0 ([record](../../results/lanta/replication-2026-12-16/README.md#result-a29-tools-fresh-whole-bed-2026-12-16)).
- **Why:** each reply opens a new thinking, so a thinking close lands in a section the next call leaves; the livelock needs its own
  read and the answer close, not A. The harness had never read the loop checks during calls at all (PB-27).
- **Transfers:** a loop that crosses turns is a kind of its own; measure on the misses where the reference leaves room. Reused in
  MIP-Sandbox as PY4f-tc's `--turn-anchor` (2026-12-11, off by default): a loop across a `</think>` the model writes in its reply,
  read from the turn's start instead of the last mark ([`py4f-tc-replay.json`](../../results/modules-1205/py4f-tc-replay.json), PB-37).
  Its fork test at the act (2026-12-12, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, 4 answers, 1 q, a diagnostic): the anchored read
  fired in 4 of 4 and the loop ended (4 of 4 `stop`), rule 1 of 4 right against an off answer that ran to `length`
  ([`py4f-tc-stageA-pc.json`](../../results/modules-1205/py4f-tc-stageA-pc.json)); the wrong ones were the model's own values after the rewind, lost at the ban's reach, not by the rewind (2 of 3 never a stated output; 1 of 3 proved false but the ban key did not re-arm inside a request: PB-39; CPU checks 2026-12-12 in the same file).
- **`--turn-anchor` measured on `fresh-1211`, not adopted (2026-12-16; 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); the `py4fta` pair read apart under A9, [record](../../results/lanta/fresh1211-fork-2026-12-16/README.md)):** A6's anchor stop fired with an anchor act on 3 answers in 3 q (`py4fgen-241#2`, `-320#0`, `-458#0`; each two anchored rewinds and an anchored close) and `py4fta`'s own close-on-false stop fired once (`py4fgen-178#0`, an anchored close; both readings call its value false), so the flag stays out of `stack` and PY4f-tc is closed with this reason. Beside, not a result: `py4fta` against `py4fta-ref`, room, 138 pairs, 49 q, rule 25 vs 1, reader 20 vs 1; right bank 40 vs 39; against `py4fal` (read-pair) rule 25 vs 26 (p 0.5); no runaway (115,481 continuation tokens against `py4fal`'s 628,388). Lesson (PB-48): a loss with no anchor act in that answer is a draw, so a stop reads the arm's act, not the pair's difference.

### IV-A8 A one-step ban of the token that starts the repeat (L18 nudge; TL11 `--tool-repeat-ban`)
- **What:** once a call repeats an earlier one with the same reply, the call-opening token banned for one step. **Kind:** ban.
- **Best measured:** replay on TL3's 240 answers: binds on all 6 livelocked answers, but fires on 27 right answers (22 q) and binds on 6
  (6 q); **not adopted** (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, [`tl-repeat-ban-replay.json`](../../results/tools-b1/tl-repeat-ban-replay.json)).
- **Why:** an identical repeat is also how right answers re-check; the signal is not specific to the stuck ones.

### IV-A9 The anti-loop alone on Search (SE2)
- **What:** `stack`'s loop closers on knowledge questions, nothing put. **Best measured:** chunks 00-07: 69 / 69 / 64 of 480 right
  (rule / reader / corrected) against control F's 33 / 36 / 33, **stuck 0 against 412** (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**,
  RTX 5060 Ti; totals, not token-paired; [`se2-antiloop.json`](../../results/modules-1201/se2-antiloop.json)). Every answer the model's own.
- **Why:** *(a reading)* on questions the model does not know, it loops on candidate names; a close makes it commit, and some commits are right.
- **Transfers:** run the anti-loop first in every new module; it sets the reference the module's own acts must beat.

## MIP-Sandbox (the Python mini-sandbox, and the older sandbox)

### IV-P1 PY4 (c): the program's output answered at once (`--code-answer`)
- **What:** the question's program run in the box (two runs that must agree), the output written as the answer; the thinking closed at
  token 0. **Kind:** write. Class written by software, sub-label `software_computation`.
- **Best measured:** **confirmed on the final half** (40 py2gen q, never read): 80 / 80 against control 54 / 80, pairs 26 vs 0, p 1.5e-8,
  rule and reader (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 4070 SUPER; [`py4c-final-confirm.json`](../../results/modules-1201/py4c-final-confirm.json));
  arm half 320 / 320, 320 tokens against 2,672,047.
- **Why:** the bed is all fixed computations, so it measures software answering (PB-12); exact by construction.

### IV-P2 PY4 (a): the stated output checked (`--code-check`): close on the box value, step back on another
- **What:** the model's stated output read; equal to the box value: the thinking closes (trust gate, form `program output`); not equal:
  a step back and the box value steered.
- **Best measured:** the close, fork test at the act: 10 of 28 stuck answers (7 q) turned right, 0 of 390 right turned wrong
  ([`py4a-fork.json`](../../results/modules-1201/py4a-fork.json)). Live, chunks 02-04 (the measurement): 178 vs 173 of 240, pairs 14 vs 9,
  p 0.2024, **not passed**; 160 closes all on the box value (11 with room, all 11 right); **29 step backs (25 q): 23 (20 q) ended wrong with
  the box value steered** (14 replied another value, 9 stuck) (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 4070 SUPER;
  [`py4a-live-02-04.json`](../../results/modules-1201/py4a-live-02-04.json)). Chunk 01 (development rows): pairs 14 vs 4.
- **Why:** the close acts on the model's own right value, so it is believed; the step back acts on a value the model reached after its
  own whole walk through the program, which stays in the context, and the model goes back to it (PB-01). Two harness faults were found
  on the way: the one-act latch never held and the reader read software's own steered line as the model's (PB-16).
- **Transfers:** close on the model's own verified value; do not expect a late step back to undo a finished chain.

### IV-P3 PY4 (b): the box value steered where the model writes the output (`--code-steer`)
- **What:** at the line where the model states the output, a differing value is stepped back and the box value steered.
- **Best measured:** fork test 4 vs 0 pairs, p 0.0625, not passed ([`py4b-fork.json`](../../results/modules-1201/py4b-fork.json)); read of the
  act: of 42 act answers not right (19 q), **31 (18 q) restated the old value, against 32 of 46 (18 q) with no act**
  ([`py4b-fork-read.json`](../../results/modules-1201/py4b-fork-read.json)). Live on the 20 P1 questions: repeated step backs (up to 14 on
  one answer, every value right) brought the box value into **0 of 9 touched answers** (tree labelled PRE-S21 and PRE-S22, descriptive
  only; [`py4b-p1-live.json`](../../results/modules-1201/py4b-p1-live.json); all **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**).
- **Why:** *(a reading)* "where the model writes the output" is the end of its walk, not the slot where its error was made; the wrong intermediate
  values stay above the steered line, and the model restates the value they lead to about as often as with no act at all.
- **Transfers:** the slot that matters is the first wrong value in the chain (PY5, IV-P7), not the last line.

### IV-P4 PY4b's variants (ruling 13): V1 steer + close, V2 raise at the slot, V3 repeat + lower
- **Best measured** (fork tests, [`py4b-variants-fork.json`](../../results/modules-1201/py4b-variants-fork.json), **4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**, RTX 4070 SUPER): **V1** closed the thinking on the box value in 26 answers (13 q); **the reply wrote the
  pre-steer value in 26 of 26**, while the last thinking line stated the box value and held no trace of the old one; pairs 3 vs 4 against
  `none`. **V2** (raise at the output slot, before anything is written): of 359 raise plans, **1 finished**; 152 declined at the first step
  (the box value's token outside top_k 20 / top_p 0.95), the rest dropped later; 0 vs 1 against `none`. **V3**: stuck doubled (26 against
  14), 6 vs 3 (p 0.25).
- **Why:** V1: the model returns to its earlier value in the reply turn even with the thinking's last line clean: the chain above, not the
  line, carries the value. V2 failed for an engine reason, not a model reason: the shim's raise acts only inside top_k / top_p (PB-05),
  the same limit arm CS met in Math on 2026-11-15. V3: repeating the act on a disbelieved value makes loops.
- **Transfers:** a raise cannot test "steer at the slot"; a force or a ban by logit bias (which the engine applies before top_k / top_p)
  can.

### IV-P5 PY4d: the reply sent back with its false side (`--code-return`)
- **What:** at the end of turn, a reply whose value is not the box value is cut and `f(<input>) != <stated>.` put in the thinking (never
  the box value); at most 2 returns.
- **Best measured:** fork test 1 / 38 against 0 / 38, p 0.5, **failed**; after 71 returns the next reply held the same false value 59
  times (16 q); a return followed by the box value steered reverted 34 of 39, against 25 of 32 with no act
  ([`py4d-fork.json`](../../results/modules-1201/py4d-fork.json), **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**).
- **Why:** PB-01 again: the false side of a value the model's chain produced is weaker than the chain.

### IV-P6 PY4e: the value proven false banned in the reply (`--code-ban`, `py4eal`)
- **What:** after `</think>`, at the reply's answer slot, the tokens that would spell a value proved false (and no spelling of the box
  value) banned by the request's `logit_bias`, which llama.cpp applies before top_k / top_p. **Kind:** ban. **Allowed by:** ruling 15
  (2026-12-04).
- **Best measured:** first look on PY4d's bank (development rows): corrected 8 vs 0 pairs (5 q), p 0.0039, but stuck 13 against 2 and
  3 answers looping at the slot ([`py4e-fork.json`](../../results/modules-1201/py4e-fork.json)); safety bank 22 / 22 both, no harm. The
  final half's fork stage: **a stop condition fired** (2 answers, 2 q: an answer close ended on a value proved false written as a bare
  tuple, a form the ban's spellings lack) ([`py4e-final-fork.json`](../../results/modules-1205/py4e-final-fork.json); all **4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**). Status and next step: the [modules plan](../plans/2026-12-02-modules-master-plan.md) rows PY4e and PY4f.
- **Why:** a ban removes the reverted value but gives the model nothing to go to: finished-wrong turns into stuck (PB-24); the ban's
  spelling list was narrower than the scorer's reading (PB-06).
- **Transfers:** a ban needs an exit (what the model writes instead) and a membership equal to the reader's.

### IV-P10 PY4f: the ban's membership is the scorer's own reading (`--code-ban-read`, `py4fal`)
- **What:** as IV-P6 (after `</think>`, at the reply's answer slot, ban only), but a token is banned when the slot's text after it can
  still be read by the scorer's reading (`ast.literal_eval`, the set's `==`, per slot kind) as a value proved false and cannot be read as
  the box value (`code_check.reach`: 'on', 'off' or 'unknown'; 'unknown' never brings a ban). **Kind:** ban. **Allowed by:** ruling 15
  (2026-12-04).
- **Best measured (`fresh-1211` final half, the `py4fal` fork stage):** **Confirmed on fresh-1211's final half** (A10 `outcomes.pass`, read once 2026-12-18; 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); free `gpu-limited`, jobs 6815880, 6815942-6815945, 6816993; [record](../../results/lanta/fresh1211-final-2026-12-17/README.md)): room bank 102 forks / 64 q / 204 pairs, `py4fal` against `py4fal-ref`: rule with a `length` runaway counted wrong 31 vs 4 (27 only vs 0; 16 q vs 0), reader 27 vs 4 (23 vs 0; 15 q vs 0), corrected 24 vs 4 (20 vs 0; 14 q vs 0); one-sided sign p 7.5e-09, 1.2e-07, 9.5e-07 by answer, 1.5e-05, 3.1e-05, 6.1e-05 by question; pass_bound pass, 0 unmeasured pairs, no stop on either bank. Right bank 12 forks / 10 q / 24 pairs: 24 vs 24, 0 right -> wrong. Classes of `py4fal`'s 33 plain-rule right answers: guided by software 28, model's own 5 (reference: model's own 4). Armed forks (80 pairs / 30 q): rule 27 vs 0; not armed (124 / 44 q): only-one-arm 0 vs 0 (right 4 vs 4). Every touch: 14,843 ban steps over 79 answers / 30 q, 36,890 bans, every one of a value proved false, 0 not, 0 banned token taken. Continuation tokens reference 77,593, ban 710,496: two runaways (`py4fgen-373#3`, `-98#0`) 495,487 (PB-51); the other 202 answers 215,009 vs 77,436, the excess in the answers that part at a ban step (143,644 vs 2,739). fresh-1211 is now wholly development rows; the fresh set nobody has read (A11, `fresh-1217`) is next.
- **Arm half (`fresh-1211` arm half, the `py4fal` fork stage, 2026-12-16; 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); [record](../../results/lanta/fresh1211-fork-2026-12-16/README.md), read rules A5-A8 in [`py4f-fresh-read-rules.json`](../../results/modules-1205/py4f-fresh-read-rules.json)):** **passed, no stop fired.** Room bank (69 forks, 49 q, 138 pairs, `py4fal` against `py4fal-ref`): rule with a `length` runaway counted wrong 26 vs 1 (16 q vs 1 q), reader 22 vs 1 (14 q vs 1), corrected 21 vs 1 (one-sided sign p 2.1e-07, 2.9e-06, 5.5e-06 by answer; 1.4e-04, 4.9e-04, 4.9e-04 by question). Right bank (20 forks, 19 q, 40 pairs): reference 39, ban 40, ban only 1, reference only 0, no right answer lost. The 26 headline right answers are all guided by software, model's own 0. Every touch: 12,679 ban steps over 54 answers / 22 q, every ban on a value proved false, 0 on a value not proved false, 1 `ban_read_unknown` step. The one reference-only answer had no event in either arm: path noise (PB-48). Continuation tokens reference 19,951, ban 628,388, two runaway answers 497,006 (PB-51). `fresh-1211`'s arm half is development rows from here; its final half was then read once (above).
- **Earlier look (PC layer, `fresh94`):** **not measured on the room bank there: the `fresh94` room attempt is a dead arm under the read rules' `d_kv_event`, so its lead is a diagnostic, not a pass (audit 2026-12-11, ERRATA MR-72, [`py4f-fresh94-audit.json`](../../results/modules-1205/py4f-fresh94-audit.json)).** On the 94 unseen `fresh94` arm-half rows (2026-12-07; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen `run-8855386`, Q9 Async MIP Token Channel, stamp `q3-stamp-8855386.json`): Stage 1 reference first pass (`ANTILOOP + --code-check`, 94 q × 2 seeds = 188 answers): 166 right, 22 wrong, 0 stuck, 0 `armed_outside`, banks `room` 22 forks (16 distinct q) and `right` 6 forks (6 distinct q). Stage 2 fork (`py4fal` vs `py4fal-ref`, 0 missing reader verdicts): **`bank-right` (12 pairs, 6 q): rule `12/12 vs 12/12`, API reader `12/12 vs 12/12` (`0` right turned wrong)**, `26` ban steps (`26 bans_false`, `0 bans_not_false`, `0 ban_token_taken`), 0 KV events: counted, with departures (the stamp of `run-8855386` skipped `b1 shim harness`, run afterwards on 2026-12-11: 9 tests OK, `results/modules-1201/q3-b1-harness-8855386.json`; the Q9 channel cadence was not pinned by an addendum; no bank addendum). `bank-room` (44 pairs, 16 q), **diagnostic only:** the `py4fal` server logged 6 "failed to find a memory slot" / "failed to find free space in the KV cache" events and one answer (`py2gen-186#2`) finished `length` at 243,573 continuation tokens, each a dead arm under `d_kv_event`; its read was rule `11 vs 2` (pairs `9 vs 0`, 4 q, `p = 0.002`; `8 vs 0`, `p = 0.0039`, without the `length` answer), API reader `9 vs 2` (pairs `7 vs 0`, 4 q, `p = 0.0078`), `3,148` ban steps (`0 bans_not_false`, `0 ban_token_taken`), no stop fired. The measurement is a rerun in a new folder; fewer answers in flight does not reach the cause, as the KV events came while `py2gen-186#2` alone grew to the context, so a rerun can die the same way while PB-37 is open ([`py4f-fresh94-room.json`](../../results/modules-1205/py4f-fresh94-room.json), [`py4f-fresh94-right.json`](../../results/modules-1205/py4f-fresh94-right.json)). Prior CPU replay on PY4e's stored fork replies (development rows): PY4e's two stop answers banned at the
  first token of the final slot, 0 box-value bans over 18 arm folders, 'unknown' on the false side 118 steps in 8 answers (6 q) with
  0 misses and 0 escapes, 0 of 69 stored answer closes ending on a value proved false it would not ban
  ([`py4f-unknown-and-cost.json`](../../results/modules-1205/py4f-unknown-and-cost.json), [`py4f-exposure.json`](../../results/modules-1205/py4f-exposure.json)). Its fresh set's read rules were committed before any row was drawn
  ([`py4f-fresh-read-rules.json`](../../results/modules-1205/py4f-fresh-read-rules.json)); status: the [modules plan](../plans/2026-12-02-modules-master-plan.md) row PY4f.
- **Why:** reuse of PB-06's lesson: the membership comes from the scorer's own reader, so a form a list of spellings misses (a tuple
  without its parentheses) is covered. The declared bound: exactness bans a value proved false only off the box value's way; one stored
  question (py2gen-341) writes such a value whole and is not banned, with no answer close. The known gap (a string piece followed by a
  comment inside brackets read 'off') is recorded, not patched (PB-06).
- **Transfers:** a membership test built from the scorer's grammar, three-valued ('unknown' never acts), with its bound and known gaps
  named in the read rules before the run.

### IV-P7 PY5: a trace claim checked at its line (open, not built)
- **What:** a line stating a variable's value at a point of the program read as (variable, point), the program run under a tracer, an
  exact mismatch stepped back and the program's value steered: the sandbox's form of "the value at its slot".
- **Reach counted, no mechanism** ([`py5-reach.json`](../../results/modules-1201/py5-reach.json), records of **4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**): a false trace line in 54 of 62 stuck or wrong answers (36 q); in 22 of 26 exact cycles (18 q) the first
  false line comes before the loop's onset. **But the reader also fires on 85 of 178 right answers (62 q)**, so the reach is an upper
  bound until a stratified read.
- **Gate 1 (2026-12-06): failed.** On the PY4e final first pass (development rows, same build label) the reader's exact subset (a
  false claim on a variable whose trace holds one value) counted 28 answers (22 q) of the room bank and fired on 75 right answers
  (58 q); a hand read of 51 of its fires, sample and categories fixed before reading, found 0 real false claims: the name after
  "length of" / "number of" read as the variable's value (44), what-ifs (4), and three single cases (PB-36;
  [`py5-gate1.json`](../../results/modules-1205/py5-gate1.json)). **The reach above and these counts are reader counts, not reach** (ERRATA MR-68).
- **Why it is the candidate:** it acts at the first wrong value, before the model builds its output on it, as IV-M1 does. Not shown
  yet; its gate is the reader's precision first.

### IV-P8 The older sandbox: a forced block, the close after a print, the fence opened, the Sandbox made available
- **What:** the engine opens a block after N thinking tokens with a sentence (`Need a short Python program here.`); the thinking closed
  after a print; `--sandbox-open bias|force` (the fence alone, no sentence); `--sandbox-available` (the tool stated, never forced).
- **Best measured:** 49 questions x 2: 0.508x tokens, 77 vs 73 of 98 (p 0.29) (**Flash-Next IQ2_XS · Strata-xeno**); ported to the 4B (label as
  failures S7 gives it, "4B"): 56 vs 58 of 82, 40 of 82 forced blocks too long; the 4B opened a block itself 2 times in 82 rows (failures S1, S7); the close after a
  print lost on coding (LCB hard 20: 17 vs 13-15, S6). `--sandbox-open`: tests with a fake kernel only.
- **Why:** the sentence is a hint (rule 3c); a small model rarely opens a block on its own, and calls it makes come after the thinking
  (S2: 203 of 205).

### IV-P9 A stated length checked against `len()` (an idea, not built)
- **What:** where the model writes the size of a program variable ("the length of NAME is N", "NAME has N items") at a point where
  the variable takes one value in the whole trace, the claim read as `len(NAME)` and checked against the trace, which is exact there;
  on a mismatch the sandbox's act at its slot (a step back and the computed length steered, in the model's voice).
- **Evidence:** found inside PY5's gate 1 (2026-12-06; records of **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, development rows): of
  the 44 length claims PY5's reader misread as the variable's value, in 4 the stated length is itself false against `len()` (ids in
  [`py5-gate1.json`](../../results/modules-1205/py5-gate1.json)). Reach not counted (no first false line, no distinct-question count), so it is an idea
  (modules plan PY5b).
- **Gate before it is built:** reach on the room counted first (distinct q, at or before the first false line) with its fires on right
  answers; precision by a hand read on a seeded sample fixed before reading; PB-36's refusals (what-if, prose) kept.
- **Transfers:** a size claim is a value at its slot too (IV-M1's form); the binding of PY5's reader is not reused as it is (PB-36).

### IV-P11 First-person MIP token-stream steering to open a Python block in thinking (`--first-person-python {start,onset,loop}`, PY6b)
- **What:** steers `FIRST_PERSON_FENCE` (`"I'll run this in Python to check.\n```python\n"`, registered `GENERAL` in `intervention_texts.py` under the 2026-12-02 DK3 first-person voice ruling) through the token channel in thinking (capped at `FIRST_PERSON_MAX_OPENS = 1`), executing the model's closed block in AppContainer `--box` and returning `output_block` via TOOL-turn `inject` (PB-38). Three trigger modes measured apart: Mode A `start` (start of thinking), Mode B `onset` (`loop_onset.detectors` outside fences), Mode C `loop` (3 consecutive non-blank model-agnostic structural trace lines with repeated LHS variable, index/dotted/augmented assignment, or transition arrow `->`/`→`/`=>`).
- **Best measured (dev look, not a final-half confirmation; 2026-12-07; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, `dev20` = 20 distinct `code_output` dev q x 2 seeds = 40 answers/arm; rule = API reader 160/160; [`py6b-dev20.json`](../../results/modules-1205/py6b-dev20.json)):**
  - `control` (`--execute --box`, `run-ccc10c2`): `21/40` (14/20 q; room `12/30`, right-bank `9/10`), `opened=34`, **`fits=0/40`**, avg `12,794` tok.
  - `mode-a-start` (`run-56575ca`): `8/40` (7/20 q; paired vs control `+2/-15`, **net `-13`**), `fits=3/40` (`1/3` right), `5` stuck, avg `5,560` tok.
  - `mode-b-onset` (`run-56575ca`): `18/40` (12/20 q; paired `+5/-8`, **net `-3`**), `fits=9/40` (`4/9` right), `1` stuck, avg `11,538` tok.
  - **`mode-c-loop`** (`run-56575ca`): **`24/40` (16/20 q; room `16/30`, right-bank `8/10`; paired `+6/-3`, net `+3`)**, `fits=11/40` (**`10/11` = 91 % right when a block printed!**), `0` stuck (`stop: 40`), avg `11,081` tok (`-13.4 %`).
- **Why Mode C worked and Mode A failed:** opening Python at token 0 (Mode A) before the model reads the problem causes it to copy `assert f(...) == ??` verbatim (SyntaxError) and derail; waiting until the model has understood the problem and started tracing 3 state updates by hand (Mode C) lets it write a runnable `print(...)` script, and it trusts the printed output (`10/11` right).
- **Transfers:** mid-trace structural trigger + first-person voice open + TOOL-turn output inject (PB-38); never force a code block at token 0.

## MIP-Search

### IV-S1 SE3 (a): a step back at SE1's mark and a fact steered in the model's voice
- **What:** SE1 marks the guess from the token probabilities; MIP steps back before the guessed name and steers a fact line (oracle
  facts: a sentence naming the subject and holding a gold alias) into the thinking. Class guided by software, sub-label `retrieved`.
  Never a close or a write (ruling 8).
- **Best measured:** **passed and confirmed** on the final half and on a fresh set nobody had read, own-article tier, oracle facts:
  fresh set rule 24 vs 5 (p 2.7e-04), reader 26 vs 4 (p 3.0e-05) (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 4070 SUPER;
  [`se3-fresh-pair.json`](../../results/modules-1205/se3-fresh-pair.json), [`se3-final-pair.json`](../../results/modules-1205/se3-final-pair.json)).
  The other-article tier did not pass (9 vs 4, p 0.133, [INDEX note](../INDEX.md#notes)); the live retriever (SE3d) is not met on dev,
  so nothing is retrieved live.
- **Why it worked:** the step back comes **before** the guessed name is written, so the fact enters where the model was about to commit,
  and no wrong name stands in the context: the same shape as IV-M1, and the opposite of IV-P3 *(a reading)*. On the fresh set the steered
  fact was applied on 115 answers: the 23 right ones each committed the gold alias the atom holds, the 92 wrong ones 0 (the alias
  appears somewhere in the reply on 19), so where the fact landed it was taken or it was not used, never argued with.
- **Transfers:** detect the moment from the probabilities, step back before the value, steer at that slot.
- **The form of what is steered (SE5, 2026-12-18; a development look on read rows, a pass would only have picked a form):** the fact
  line stays the form. Against `fact_line` rerun in the same round, on SE3's tune-side own-article fork bank with oracle facts,
  neither larger form passed and both stopped: `passage` (the article's paragraph, 104 pairs / 36 q) rule 16 vs 17, p 0.636, reader
  16 vs 11, p 0.221; `subject_relation` (the article's sentences naming the subject, BM25 top 5; 76 pairs / 26 q) rule 8 vs 5,
  p 0.291, reader 9 vs 3, p 0.073; right -> wrong by the steer on `passage` popqa-5913311#0/1 and simpleqa-1258#0/1 and on
  `subject_relation` popqa-1787935#1/0 (words of the extract absent from the fact line standing in the wrong reply); no wrong atom
  (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 5060 Ti, client tree `c6d38fe`;
  [`se5-read-se5.json`](../../results/modules-1205/se5-read-se5.json),
  [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json)). A reading: more text beside the fact gives the
  model more to commit to (PB-25); on `passage` the per-pair splits are mostly path noise (PB-48).

### IV-S2 SE3 (b): the call opened (comparison arm)
- **What:** the call's opening tokens alone, the model writes the query, the passage as the tool's plain reply. A labelled comparison
  arm (ruling 12). On record a gated opening opened 0 of 9, and blocks the model opened ended stuck (the modules plan, SE section).

## MIP-Tools / MCP Adapter

### IV-T1 TL4 open the call, TL5 trust the result, TL6 the call's skeleton
- **What:** TL4 a bias or force on the call's opening token where the stream shows a needed quantity and no call; TL5 the result's value
  raised or inserted where the model restates it; TL6 software forces the fixed parts of a call, the model writes the slots.
- **Status:** built 2026-12-02, **not measured**: TL3's first pass shows no room for them (F1 0, F2 0 in the final; every one of 449
  calls written after `</think>`) (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, [`tl3-pass.json`](../../results/tools-b1/tl3-pass.json)).
  **The later beds, counted 2026-12-17** (CPU, `scripts/pc/tools_f123_room.py`, which reproduces TL3's room keys on TL3's records;
  [`tl456-room.json`](../../results/tools-b1/tl456-room.json); same label): at each mechanism's own place on control, none reaches 2
  distinct questions of a wrong answer on the TL-gap whole bed (120 q), the fresh whole bed (240 q) or the B1 final half's control
  (240 q). TL4 (F1, a finished L or M answer with no call at all): 0 on each. TL5, two places apart: in the final (a wrong answer whose
  final differs from the exact result) 0 on TL-gap and fresh, 1 q (N) on the final half; in a thinking (a returned quantity restated
  with another value) 3 q, 4 q and 8 q, all on right answers. TL6 (F3): malformed calls 0 on every later bed, 1 unclosed call (1 q, M)
  on the final half. On the anti-loop arms: TL5 in the final 1 q (N, fresh bed); in a thinking 3 q (TL-gap, all on right answers) and 6 q (fresh, 1 q of them on a wrong answer); TL4 and TL6 0. Calls before
  `</think>`: 2 of 1,652 (fresh anti-loop arm) and 5 of 1,337 (final-half control), where TL4 does not act. The largest count, the
  miscopied lookups (`no entry`, final-half control 5 q), is a call made, not the call TL4 opens.
- **Why:** built on 2026-12-02, the day TL3's first pass was read, and that pass leaves them no room (PB-26). A bias on TL4 offered 0 tokens at first because the
  channel's watch list was replaced by the last answer opened (failures S18, PB-08).

### IV-T2 TL12: a call argument banned after `</think>` (rulings 14, 15)
- **Reach 0 q** on BFCL (CPU study on the SY6 first pass, [modules plan](../plans/2026-12-02-modules-master-plan.md) TL12): the model's own
  call errors there are wrong values no exact check from the question and schema proves false.

## MIP-Syntax

### IV-Y1 Ban the tokens that make a block or call unparseable (SY5; after `</think>` by ruling 14)
- **What:** among the model's candidates, those that break the grammar banned for one step, where llguidance and an independent
  re-check agree; none fits: declined. **Status:** built in the fake server only; **parked 2026-12-06 (ruling 16)**.
- **Measured:** no room: SY6 (BFCL, 291 q) and SY7 (12 sets, 332 q): every call after `</think>`, calls parse and fit, reach under 5 q
  on every set (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**). The developer's reading (not a measured claim on other models): modern
  models, trained heavily on tool calls, leave very little room here.
- **Transfers:** count the room on the model in hand before building (PB-26).

---

## ภาษาไทย

# การแทรกแซง: ทุกแบบที่ MIP มี และทำไมแต่ละแบบได้ผลหรือไม่ได้ผล

หนึ่ง entry ต่อการแทรกแซงหนึ่งแบบ ครบทุก module แต่ละ entry บอก: **ทำอะไร**; **อยู่ตรงไหน**ของ stream (ใน thinking หรือหลัง `</think>`);
**ชนิด** (force: steer token ของค่า ไม่ให้อย่างอื่น; raise: เก็บเฉพาะตัวเลือกของ model เองที่สะกดค่านั้นได้; ban: ตัด token ออก ไม่บังคับอะไร;
cut + put: ตัดข้อความแล้วใส่การปิดหรือ cue; step back: ตัดข้อความกลับไปก่อนค่า; write: software เขียนค่าสุดท้ายเอง; count only);
**คำตัดสิน**ที่อนุญาต; **ผลที่ดีที่สุด**พร้อม build label และ record; **ทำไม**ได้ผลหรือไม่ได้ผลในระดับกลไก; และอะไรที่**ใช้ต่อ**กับ module อื่นได้
ตัวเลขคัดจากต้นทาง (มีลิงก์) ถ้าขัดกันให้ถือต้นทาง คำบอกสถานะตาม [INDEX](../INDEX.md#categories)

อ่าน "ทำไม" อย่างไร: บอกสาเหตุเฉพาะที่มี record แสดง (fork test ที่จุดแทรกแซง การอ่านคำตอบ probe) ถ้าไม่มี entry จะบอกว่ายังไม่ได้อ่านสาเหตุ
"ทำไม" ที่มีป้าย *(การอ่าน)* คือการตีความจาก record ไม่ใช่สาเหตุที่วัดได้ "ไม่เห็นผล" หมายถึงไม่นำเกินระดับ noise ไม่ได้แปลว่าวัดแล้วว่าเสียหาย

## MIP-Math

### IV-M1 ค่าที่ใส่ที่ `=` (General Style)
- **ทำอะไร:** ที่ `=` ที่ model เขียนใน thinking software อ่านนิพจน์ก่อนหน้าแล้วใส่ค่าที่แน่นอน ในรูปที่จริงทุกการอ่านของ `=` ไม่มีหมายเหตุ
  (`--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join`, echo guard) [inject](../inject.md#inline-put-general-style)
- **ตรงไหน / ชนิด:** thinking **ตรงตำแหน่ง ก่อนที่ model จะเขียนค่าของตัวเอง**; บน vLLM เป็นการใส่ข้อความ ผ่าน channel เป็น force (IV-M2)
- **อนุญาตโดย:** "Software computes, the model reasons" (2026-11-06); "A fixed computation is software's" (2026-11-12)
- **ผลที่ดีที่สุด:** H3 (1,526 trace ใหม่ของ model อื่น 4 ตัว, replay offline): ใส่ค่าได้ 94.4 % ของ `=` เลขคณิตธรรมดา ผิด 0 จาก 41,176
  และค่าที่ model เหล่านั้นเขียนถัดไปตรงกับค่าที่ใส่ 31,621 จาก 32,812 (ค่าของ software ตรงกับของ model เอง เป็น replay จึงไม่ได้วัดว่า model
  เชื่อค่าที่ใส่, PB-11) ตรวจค่าที่ใส่ทุกค่าของ arm บน A100: ผิด 0 จาก 39,046 (**4B bf16 · vLLM · A100**)
  เมื่อรวม closer ชุด frozen ของรอบ 9: 215 ต่อ 161 จาก 240 ตาม rule, API reader 216 ต่อ 161, p 9e-13 (**4B NVFP4 W4A8 · llama.cpp · PC
  layer**; [benchmarks](../benchmarks.md))
- **ทำไมได้ผล:** *(การอ่าน)* ค่าเข้าไปตรงที่ model จะเขียนพอดี ก่อนที่ค่าผิดจะเกิด context จึงไม่มีค่าผิดให้ model ย้อนกลับไปหา และส่วนใหญ่ token ถัดไปของ
  model ก็เป็นค่านั้นอยู่แล้ว (rank probe ใน IV-M2) การใส่ยังไม่มีการวัด live แยกของตัวเองว่าแก้ได้: รวมกับ closer arm ชนะ อย่างเดียวแพ้ (บรรทัดถัดไป)
- **ทำไมลำพังยังไม่พอ:** General Style อย่างเดียวทำให้คำ re-check เพิ่ม +14 % และแพ้ control 197 ต่อ 209 จาก 240 คำตอบผิดทุกข้อเป็น loop
  (**4B bf16 · vLLM · A100**, [failures](../failures.md) I10) ผลดีมาพร้อม loop closer (IV-A1, IV-A2) ค่าที่จริงแต่ไม่ใช่วิธีสะกดของ model เอง
  (`9/2` แทน `0.9 \times 5`) ทำให้เกิด loop ([failures](../failures.md#patterns-mip-itself-caused-fixed-in-the-put))
- **คำเช็คซ้ำบน stack ปัจจุบัน (2026-12-06 อ่านซ้ำแบบจับคู่บน CPU เป็นการบรรยาย; **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** bed 4, 586 คู่ 293 ข้อ; [`stack-q11-recheck.json`](../../results/modules-1205/stack-q11-recheck.json)):** stack ไม่ได้กดคำเช็คซ้ำเลย ใช้รายการของ tir4b ได้ต่อคำตอบ 63.3 เทียบ control 63.7 (จับคู่ -0.3 ช่วง 95% ตามข้อ -6.6 ถึง +5.9) ต่อ thinking 1,000 token 8.07 เทียบ 7.03 (thinking ของ stack สั้นกว่า) ตรงที่ไม่มี arm ไหนวน (345 คู่ 219 ข้อ) พอ ๆ กัน ตรงที่จบทั้งคู่ (499 คู่ 276 ข้อ) stack สูงกว่า (56.5 เทียบ 45.6 ต่อคำตอบ) ต่ำกว่าแค่ตรงที่ control ค้าง (96.9 เทียบ 163.9) คำปฏิเสธภายใน 40 token หลังค่าที่ตำแหน่งแบบเดียวกัน: 22.3% หลังค่าที่ MIP steer 28.1% หลังค่าที่ stack เขียนเอง 13.0% หลังค่าที่ control เขียนเอง ตรงที่ไม่มีใครวน 16.5% 12.6% และ 9.9% อัตราไม่ได้ต่ำกว่าของ control
- **ใช้ต่อ:** steer ค่าแต่ละค่าตรงตำแหน่งตอนที่ model กำลังเขียน ในวิธีสะกดของ model ไม่มีหมายเหตุ และจับคู่กับ loop closer

### IV-M2 Token channel: force และ raise (การ steer สองแบบ)
- **ทำอะไร:** engine ส่งทุก token ให้ MIP ที่ `=` ที่ MIP คำนวณนิพจน์ได้ token ถัดไปถูกจำกัดให้เหลือเฉพาะตัวที่ยังสะกดค่านั้นได้ ในทุกวิธีตัด token
  (`--channel --think-only`) สองแบบ (ผู้พัฒนา 2026-11-15): **raise** เก็บเฉพาะตัวเลือกของ model (top_k 20 แล้ว top_p 0.95) ที่สะกดค่าได้
  ถ้าไม่มีก็ทิ้ง; **force** แทรกเมื่อ model ไม่มีตัวเลือกนั้น [inject หัวข้อ token channel](../inject.md#token-channel---channel),
  [arm CS](../inject.md#steering-among-the-models-candidates-arm-cs-2026-11-15)
- **ตรงไหน / ชนิด:** thinking เท่านั้น; force หรือ raise บันทึกทุกขั้น
- **อนุญาตโดย:** การออกแบบ token channel (2026-11-12); การ steer สองแบบ (2026-11-15); ไม่ steer หลัง `</think>` (2026-11-29)
- **ผลที่ดีที่สุด:** gate 1-3 ผ่าน; รอบ 10 ชุดสั้น steer 5,789 ค่า ผิด 0; บน 16 ข้อที่พลาด steer 5,699 ค่า ผิด 2 (ตัวประเมินอ่าน `x 10^k`
  หลังการหารเป็นเลขตัวเดียว: ERRATA MR-39, MR-40); เทียบการใส่เป็นข้อความ ไม่นำเกิน noise (21 ต่อ 19 จาก 32, p 0.39); ตั้งแต่ bed 4 `stack`
  วิ่งผ่าน channel นี้ (ทั้งหมด **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**) rank probe: token แรกของค่าที่ถูกเป็นอันดับ 1 ของ model อยู่แล้ว
  92.3 % ของ 300 จุด (**4B NVFP4 W4A8 · llama.cpp · RTX 5060 Ti**, server ปกติ, trace General ของรอบ 9;
  [`rank_probe.txt`](../../results/token-channel/rank_probe.txt)) raise ใน arm CS: raise 32,436 ขั้น force 605 ขั้น; raise ที่ box เสนอ 135 ครั้ง
  ได้ 16 (ปฏิเสธ 119: ตัวเลือกของ model สะกดเป็นทศนิยม); raise `</think>` ได้ 4 จาก 7,841 ครั้ง
  ([`steer-prelim-5060.txt`](../../results/round10/steer-prelim-5060.txt))
- **ทำไม:** ตัวเลข 92.3 % อ่านได้สองแบบ มีบันทึกทั้งคู่: `AGENTS.md` อ่านว่าการขยายตัวอ่านเลขคณิตมี reach ต่ำ (steer แทบไม่เปลี่ยน token);
  ที่นี่มันยังบอกด้วยว่าการ steer ตรงตำแหน่งคืออะไร คือส่วนใหญ่ช่วยให้ token ถัดไปของ model เองเดินถูกทาง ถูก และ model เชื่อ raise ขยับได้แค่
  token ที่เป็นตัวเลือกอยู่แล้ว รูปแบบที่ model ตัดสินใจไปแล้ว หรือ `</think>` ที่ model ไม่ได้คิดถึง อยู่นอกระยะของมัน (PB-05)
- **ใช้ต่อ:** force เมื่อ software รู้ค่าแน่นอน อย่าหวังให้ raise เปลี่ยนการตัดสินใจที่ model ทำไปแล้ว

### IV-M3 การคำนวณของโจทย์ที่ต้น thinking (`--question-line`)
- **ทำอะไร:** เมื่อตัวอ่านโจทย์อ่านทั้งข้อเป็นการคำนวณตายตัวหนึ่งอย่าง `expr = value` ถูก steer ที่ต้น thinking แล้ว model เขียนคำตอบเอง
  class guided by software [detect](../detect.md#question-reader-catch-point-1)
- **ตรงไหน / ชนิด:** thinking ก่อนที่ model จะเขียนอะไร; force ผ่าน channel
- **อนุญาตโดย:** "A fixed computation is software's" (2026-11-12)
- **ผลที่ดีที่สุด:** อยู่ใน `stack` ยังไม่มีการวัดแยกจาก `stack` รอบ 10 ชุดสั้น (แถวพัฒนา): คู่ A เทียบ CH 9 / 0 (p 0.002) ความต่างอยู่ที่โจทย์ที่เป็น
  การคำนวณตายตัว อีก 18 คู่ที่บรรทัดนี้ไปไม่ถึง ไม่ต่างเกิน noise (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**;
  [inject](../inject.md#token-channel---channel))
- **ทำไม:** ค่าอยู่ใน context ก่อนที่ model จะมีห่วงโซ่ของตัวเอง ตัวตรวจรุ่นแรกผูกกับถ้อยคำของชุดทดสอบ (PB-14)
- **ข้อจำกัดที่เห็นบน stack (2026-12-06 เป็นการบรรยาย):** ใน 3 จาก 10 คำตอบ `stack` ที่ผิดจริงใน cross-tab ของ bed 4 (3 ข้อ; **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**) บรรทัดนี้ถือค่าเฉลยไว้แล้ว thinking ปิดทันที แต่ model ไปทำค่าหายในคำตอบของตัวเอง (เครื่องหมายหลุดสองครั้ง อ่านตัวคูณซ้ำหนึ่งครั้ง) บรรทัดนี้ใส่ค่าไว้ก่อนได้ แต่ไม่ได้ยึดค่าไว้จนจบคำตอบ record: [`stack-q10-wrong-classes.json`](../../results/modules-1205/stack-q10-wrong-classes.json)
- **ใช้ต่อ:** ถ้า software รู้ค่าคำตอบก่อน model เริ่ม (output ของโปรแกรม PY4) ให้ใส่ก่อน ไม่ใช่หลังจาก model ทำเองไปแล้ว

### IV-M4 ใส่ถ้อยคำของโจทย์กลับ (`--question-quote`)
- **ทำอะไร:** ถ้าที่ model ลอกนิพจน์ของโจทย์มาแล้วอ่านได้ค่าอื่น ใส่ถ้อยคำของโจทย์กลับหนึ่งครั้ง
- **ตรงไหน / ชนิด:** thinking ที่บรรทัดที่ลอกโจทย์; put
- **ผลที่ดีที่สุด:** ข้อความที่เก็บไว้: ทำงาน 15 จาก 442 คำตอบ อ่านด้วยมือทั้ง 15 เป็นการลอกผิดจริง; รอบ 10 ชุดสั้น ทุกค่าที่ quote ถูก
  (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; [failures](../failures.md) P4, P5) อยู่ใน `stack` ไม่มีการวัดแยก
- **ทำไม:** แก้ตรงต้นเหตุ (การลอก input) ก่อนที่การคิดจะต่อยอดจากมัน
- **ใช้ต่อ:** ตรวจสิ่งที่ model ลอก input มา (โปรแกรม argument ชื่อ) ก่อนตรวจสิ่งที่มันคิดต่อจากนั้น

### IV-M5 ค่าที่ตำแหน่งอื่น: นับตัวอักษร, `\approx`, ค่าที่ยาวเกินไป
- **ทำอะไร:** `--letter-count` (นับตัวอักษรของ string ที่โจทย์ถาม ใส่ที่ต้น); `--approx-put` (หลัง `\approx` ใส่ค่า 10 หลักนัยสำคัญ);
  `--long-value` (ค่าที่แน่นอนแต่ยาวเกินจะเป็นขั้นหนึ่ง ตัดแล้วกำกับ `...`)
- **ตรงไหน / ชนิด:** thinking; ใส่ตรงตำแหน่ง
- **ผลที่ดีที่สุด:** นับตัวอักษร: offline ถูก 14 จาก 14 ถ้อยคำ; replay `\approx`: จาก 3,242 จุด model พลาด 336 (12 %) อ่านด้วยมือ 34 จุด
  อ่านผิด 0; ค่ายาว: 86 จุดใน 2 โจทย์ อ่านผิด 0 ([failures](../failures.md) P7, P11) อยู่ใน `stack` ทั้งหมด ไม่มีการวัดแยก
- **ทำไม:** แต่ละตัวขยาย "ค่าตรงตำแหน่ง" ไปยังตำแหน่งที่ตัวอ่าน `=` มองไม่เห็น การนับตัวอักษรอ่าน string จากโจทย์ ไม่ใช่จากที่ model ลอก
  (โปรแกรมที่นับสิ่งที่ model ลอกผิด ก็จะนับของที่ผิด)
- **ใช้ต่อ:** ใน module ใหม่ ให้หาทุกตำแหน่งที่ model เขียนค่า (บรรทัด output บรรทัด trace ชื่อของข้อเท็จจริง) ไม่ใช่เฉพาะที่ตัวอ่านแรกเห็น

### IV-M6 สมการปิดที่ผิดถูก step back แล้ว steer (D8) และ factor fact
- **ทำอะไร:** บรรทัดที่จบแล้วของ division algorithm คู่ตัวประกอบ หรือการแยกตัวประกอบ อ่านเป็นจริง / เท็จ / ไม่รู้ ถ้าเท็จ step back แล้ว steer
  ส่วนเติมที่ถูก **เฉพาะเมื่อความผิดนั้นเปลี่ยนสิ่งที่ตามมา** (`--closed-equation`) factor fact (`st-factor-fact`): ใส่ gcd หรือตัวประกอบที่เล็กที่สุด
  ตรงที่ model เริ่มหารทดลอง
- **ตรงไหน / ชนิด:** thinking; step back + force
- **อนุญาตโดย:** "A false step in the thinking is stepped back and steered" (2026-11-25)
- **ผลที่ดีที่สุด:** 144 คำตอบที่เก็บไว้: บรรทัดเท็จ 829 แทรกแซง 2 ครั้ง ค่าถูกทั้งคู่
  ([inject](../inject.md#closed-equation-steering-and-the-repeating-decimal-built-2026-11-25-not-wired)) อยู่ใน `stack` จากบรรทัดเท็จ 939
  หลังอ่านทุกการตีความ 870 เป็น `N = p x q + r` ที่ข้อสรุปไม่เปลี่ยน ([แผน math](../plans/2026-11-25-math-master-plan.md) หมวด D)
  factor fact, fork test ที่จุดแทรกแซง: rule +3 / -3, reader +3 / -2 จาก 64 คู่ ไม่เห็นผล (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**,
  [`ff-fork-4070.json`](../../results/bed4/live/ff-fork-4070.json))
- **ทำไม:** บรรทัดเท็จส่วนใหญ่ไม่เปลี่ยนข้อสรุป แทรกแซงก็เสีย step back ไปเปล่า ๆ (PB-30) ต้นทุนของการหาตัวประกอบคือการค้นเอง ไม่ใช่ความผิดในนั้น
  (แผน math L5)
- **ใช้ต่อ:** ก่อน step back ทุกบรรทัดเท็จ นับก่อนว่ากี่บรรทัดที่เปลี่ยนข้อสรุป

### IV-M7 ทศนิยมซ้ำ (`--repetend`)
- **ทำอะไร:** ส่วนก่อนซ้ำ ส่วนซ้ำ และคาบของผลหาร คำนวณแล้ว steer เหมือนค่าอื่น อยู่ใน `stack` แทรกแซง 3 ครั้งภายในขอบเขตบน 144 คำตอบ
  ไม่มีการวัดแยก **อนุญาตโดย:** 2026-11-25 ("ค่าที่ software คำนวณ ไม่ใช่ hint")
- **ใช้ต่อ:** สัญกรณ์ที่ model เขียนลำบาก คือค่าที่ software คำนวณได้ ไม่ใช่คำแนะนำ

### IV-M8 soft plan นอก `=`: `--relation-put`, `--suppress-wrong`
- **ทำอะไร:** ใส่ค่าหลัง `\equiv` หรือคำบอกค่า (`is`, `equals`); ลด token ของค่าที่รู้ว่าผิดที่ `=` ที่ echo guard ปล่อยไว้ แบบอ่อน: ก่อนตัวอักษรแรก
  ห้ามเฉพาะตัวเริ่มของตัวเลขอื่น จึงยังเขียนคำได้
- **ตรงไหน / ชนิด:** thinking; soft force (relation-put), ลด + soft force (suppress-wrong)
- **ผลที่ดีที่สุด:** bed 4 W5 `div_big` 168 โจทย์ x 2 เทียบ `stack` ที่จับคู่ (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 5060 Ti):
  relation-put reader +14 / -5 (p 0.032), rule +13 / -5 (p 0.048) ผ่านบน arm half; suppress-wrong reader +12 / -6 (p 0.12) token x1.22
  ไม่เห็นผล รวมกับ IV-M9 แล้วไม่ยืนยันบน final half (rule +6 / -6) ไม่อยู่ใน `stack`
  [benchmarks, bed 4](../benchmarks.md#bed-4-each-mechanism-at-its-point-and-the-best-config-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-11-2930)
- **ทำไม:** ข้อที่ชนะส่วนใหญ่คือคำตอบที่ใส่ box เป็นเศษส่วนแน่นอน ขณะที่ `stack` ใส่ทศนิยมตัด คู่ที่ผลต่างกันแยกทางกันก่อนจุดแทรกแซงของ arm
  (path noise ที่จุดแยก) การนำจึงอ่านได้เป็นผลของ config รวม ไม่ใช่ผลของการแทรกแซงครั้งเดียว (ERRATA MR-57)
- **ใช้ต่อ:** ดูว่า arm กับ reference แยกทางกันตรงไหน ก่อนจะยกผลให้การแทรกแซง

### IV-M9 บรรทัดปิด (`--closing-line`, I6)
- **ทำอะไร:** ตอนปิด loop ใน thinking ของโจทย์ที่เป็นการคำนวณตายตัว steer `expr = value` เป็นบรรทัดสุดท้ายของ thinking แล้วปิด model เขียนคำตอบเอง
- **ผลที่ดีที่สุด:** replay 46 บรรทัดที่ 82 การปิด ถูกทั้งหมด; W5 rule +13 / -2 (p 0.004), reader +14 / -3 (p 0.006) ผ่านบน arm half;
  รวมกับ IV-M8 ไม่ยืนยันบน final half (+6 / -6) (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**,
  [`confirm-read.json`](../../results/bed4/confirm-1201/confirm-read.json)) ไม่อยู่ใน `stack`
- **ทำไม:** *(การอ่าน)* คำตอบผิด 5 จาก 6 ของ arm A ใน frozen10 (**4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**) เกิดหลัง loop close: ช่วงเขียนคำตอบไหลออกนอกทางหลังการปิด บรรทัดค่าที่คำนวณก่อนปิดทำให้ค่าอยู่ตรงหน้า
  ก่อนเขียนคำตอบ การนำบน half หนึ่งแล้วไม่คงอยู่บน half ถัดไป คือ noise ที่ final half มีไว้ให้เห็น
- **ใช้ต่อ:** ตอนปิดคือตอนที่ model เสี่ยงไหลออกนอกทางที่สุด ให้ค่าที่คำนวณไว้ก่อนหน้านั้นพอดี ในเสียงของ model

### IV-M10 software เขียนคำตอบ: `--exact-answer`, `--verified-close`, `--system-route`, arithmetic mode
- **ทำอะไร:** เมื่อโจทย์เป็นการคำนวณตายตัวที่ software อ่านได้แน่นอน (หรือค่าของ model ถูกตรวจแน่นอนแล้ว) software เขียนค่าใน box เอง
  **ชนิด:** write class "written by software"
- **อนุญาตโดย:** 2026-11-26 ("สิ่งที่ software ทำได้ทันที software ทำเอง"); การถอน `--exact-answer` ในฐานะการแก้ model เมื่อ 2026-11-11 ยังใช้กับตัวเลขเก่า
  ([ERRATA](../ERRATA.md) MR-35 ถึง MR-37)
- **ผลที่ดีที่สุด:** frozen10 `--verified-close` ตาม exact scorer: แบบเข้ม B 94 ต่อ A 90 จาก 96 (B ถูกฝ่ายเดียว 4, p 0.0625); นับตามแบบแผนที่ยังเปิด
  ข้อใดข้อหนึ่ง 94 ต่อ 91 (p 0.125); นับทั้งสองข้อ 94 ต่อ 94; ข้อที่ B ได้เพิ่มเป็นเรื่องรูปของคำตอบ ไม่ใช่ค่า class written by software (**4B NVFP4
  W4A8 · llama.cpp+MIP · Colab L4**; ERRATA MR-41 ซึ่งแก้ยอด 93 ต่อ 90 ของ rule); bed 4 `final` (`stack` + `--system-route`) เทียบ `stack`: 0 / 0 ไม่มีช่อง; arithmetic mode
  157 ต่อ 120 จาก 160 ปิด thinking เป็นผลของแถวพัฒนา (**4B bf16 GGUF · llama.cpp · 5060 Ti**, ERRATA MR-42)
- **ทำไม:** แน่นอนเมื่อการอ่านแน่นอน ช่องที่มีขึ้นกับว่า reference ถูกอยู่แล้วแค่ไหน (บน bed 4 `stack` ไม่เหลือช่องเลย)
- **ใช้ต่อ:** PY4 (c) คือ entry นี้ในฝั่ง sandbox (IV-P1) รายงาน class เสมอ ห้ามเรียกว่าคำตอบของ model

### IV-M11 candidate ที่ตรวจแล้วปิด thinking (G12, `--verified-candidate-close`)
- **ทำอะไร:** เมื่อการตรวจแบบแน่นอนของ software บอกว่าค่าที่ model ได้ตรงตามโจทย์ ปิด thinking แล้ว model ตอบค่าของตัวเอง **ชนิด:** cut + put
  (`</think>`) class the model's own
- **ผลที่ดีที่สุด:** bed 4 arm half `bx-vcc`: **+3 / -10 บน `mul_div_longer` หยุดตาม stop rule** (**4B NVFP4 W4A8 · llama.cpp+MIP · PC
  layer**; [แผน math](../plans/2026-11-25-math-master-plan.md) หมวด bed 4) สาเหตุของ 10 ข้อที่เสียยังไม่ได้อ่านใน catalog
- **ใช้ต่อ:** การปิดบนค่าที่ตรวจแล้วไม่ได้ปลอดภัยโดยโครงสร้าง ใน PY4 (a) ได้ผล (IV-P2) ที่นี่เสีย ต้องวัดแยกต่อ module ที่จุดของมัน

### IV-M12 ทางที่พิสูจน์ว่าผิด บอกไว้ใน thinking (G13, `--wrong-path`)
- **ทำอะไร:** เมื่อการตรวจแบบแน่นอนพิสูจน์ว่า candidate หรือบรรทัดผิด step back แล้วใส่บรรทัดใน thinking ว่าทางนี้ผิด พร้อมเหตุผลที่คำนวณได้
  (ไม่บอกวิธี ไม่บอกค่าที่ถูก) แบบ silent / check / fact / sentence (sentence เป็น comparison arm ที่มีป้ายเท่านั้น)
- **อนุญาตโดย:** 2026-11-26 (แก้ "no inserted notes" เฉพาะกรณีนี้)
- **ผลที่ดีที่สุด:** bed 4 arm half `bx-wp-check`: **+2 / -5 หยุด** (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**) ยังไม่ได้อ่านสาเหตุใน catalog
- **ใช้ต่อ:** ใน PY4 การแทรกแซงแบบเดียวกัน (ด้านที่ผิด `f(x) != stated` ใน PY4d) ก็ไม่ทำให้คำตอบขยับ (IV-P5) การ step back บนค่าที่ model ได้มา
  จากห่วงโซ่ของตัวเอง ยังไม่เคยแสดงว่าช่วยได้ใน module ไหนเลย

### IV-M13 การแก้หลังบรรทัดจบ (`--check-hand`)
- **ทำอะไร:** ตรวจค่าที่ model คิดเองทุกค่าที่ท้ายบรรทัดแล้วเขียนค่าที่แก้ **ชนิด:** ใส่หลังค่าของ model
- **ผลที่ดีที่สุด:** DeepMind 160: 116 ต่อ base 121; แก้ 22 ค่าใน 17 แถว **model ทำงานซ้ำใหม่หลังทุกครั้งที่แก้** ([failures](../failures.md) I11,
  label ตามต้นทาง: "4B · L4"); replay พบการแก้ที่ผิด (D15, D16)
- **ทำไม:** *(การอ่าน)* การแก้มาถึงหลังจากที่ model เขียนค่าและต่อยอดไปแล้ว สำหรับ model มันอ่านเป็นเหตุให้สงสัย จึงคิดใหม่ทั้งหมด นี่คือ PB-01 ในฝั่ง Math
- **ใช้ต่อ:** การตรวจหลังบรรทัดคือหลักฐานให้ step back ไม่ใช่การแก้ในตัวเอง ให้ใช้ค่าตรงตำแหน่ง (IV-M1) ก่อน

### IV-M14 หมายเหตุ hint และ soft override (สิ่งที่ไม่ได้ผล)
- **ทำอะไร:** หมายเหตุ ` (exact)`; ประโยคตายตัว (`This value is exact and final.`); system hint ("marked values come from a calculator");
  trust line; block ที่บังคับเปิดด้วยประโยค; soft logit override (+8); re-check hold-down (-30 ที่คำ re-check)
- **ผลที่ดีที่สุด:** ` (exact)`: คำ re-check ภายใน 300 ตัวอักษร 41 -> 65 % และ 35 -> 57 % (**4B bf16 · HF transformers · A100**, failures I1);
  ประโยคตายตัว +27-35 จุด (`AGENTS.md` ไม่ได้ให้ build label ไว้); system hint ถูกลอกไปใน loop ใหม่ ประโยค re-check 290 -> 333 (Gyro-M, I6); trust line ถูกเมิน
  -530 ที่ print ออกมาถูกตรวจซ้ำ 12,000 token (S12); logit +8: 19/48 ต่อ 21/48 ใช้เวลา 2.8 เท่า (I13); hold-down: คำตอบที่ถูกตัด 3 -> 9,
  token ต่อคำตอบถูก +43 % (I14)
- **ทำไม:** *(การอ่าน)* ข้อความในเสียงของ software ถูก model อ่านเป็นข้อกล่าวอ้างที่ต้องตรวจ หมายเหตุบนค่าเรียกการตรวจที่มันตั้งใจจะกันไว้
- **ใช้ต่อ:** ไม่มี hint ในทุก module (กฎ 3c): ค่าอย่างเดียว ในเสียงของ model อยู่ใน stream (PB-02)

### IV-M15 การทำงานต่อจากบรรทัดโจทย์ และการปิดหลังจากนั้น (`--question-work`, `--question-close`)
- **ทำอะไร:** หลังบรรทัดโจทย์ `expr = value` software ใส่การทำงาน (ทุก operation ตามลำดับ `a op b = c`, gcd และพจน์ที่ลดแล้ว); `--question-close`
  ใส่ `</think>` ต่อให้ model ตอบทันที (ผู้พัฒนา 2026-11-15) **ชนิด:** put; ปิด [inject](../inject.md#the-working-after-the-question-line---question-work)
- **ผลที่ดีที่สุด:** การรันพัฒนาแบบ live 10 แถว x 2 seed (**4B NVFP4 W4A8 · llama.cpp · PC layer** คะแนน rule อย่างเดียว reader ปฏิเสธทุก call):
  บรรทัดการทำงาน 214 บรรทัดถูกทั้งหมด B + การทำงาน 9 ต่อ 7 (5060 Ti) และ 10 ต่อ 10 (4070 SUPER) เป็น noise และแถวเหล่านี้ใช้ปรับการทำงาน จึงไม่นับเป็นการวัด
  การปิด: ปิด 20 จาก 20 **ถูกกลายเป็นผิด 3** ปิดไว้ (ไม่ผ่านกฎ 2026-11-15)
- **ทำไม** (อ่านแล้ว, inject.md): งานที่ thinking ทำย้ายไปอยู่ในคำตอบสุดท้าย ซึ่ง MIP ไม่ steer: `1395#0` ใช้ 38,080 token หารยาวตรงนั้นแล้วใส่ทศนิยมที่ปัดไว้ใน box;
  `2783` หารมือทั้งสอง seed ค่าใน box ตรงกับค่าที่ใส่ 15 จาก 20
- **ใช้ต่อ:** การปิดทันทีหลังค่าที่ software steer ไม่พาค่าไปถึงคำตอบ ถ้า model ยังอยากทำงานต่อ: นี่คือแบบอย่างฝั่ง Math ของ PY4b V1 (IV-P4, PB-01, CM-03)

### IV-M16 แบบแผนการเขียน (`--write-convention think`; `system` เป็นตัวเทียบ)
- **ทำอะไร:** steer ประโยคบุรุษที่หนึ่งหนึ่งประโยคของแบบแผน (หนึ่งความสัมพันธ์ต่อบรรทัดใน LaTeX, `Let $x$ = ...`) ที่ต้น thinking ให้ model เขียนในรูปที่
  ตัวอ่านอ่านได้; system line เป็นตัวเทียบแบบ hint (X8 ตัดสินอนุญาต 2026-11-26) **ชนิด:** steer การเปิด
- **ผลที่ดีที่สุด:** session 3 m1 (**4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**): บนฐานของ control เสีย 9 จาก 14 คู่ (stuck, loop ชนิด C / F หลังได้คำตอบ);
  มี stack อยู่ข้างใต้ (`best`) เสีย 0 จาก 16; `convsys` เทียบ `convention` 5 ต่อ 1 ใน 10 คู่ (6 โจทย์) ไม่เกิน noise
  ([แผน per-arm bed](../plans/2026-11-27-per-arm-bed-plan.md)) เป็น arm วัดความครอบคลุมและ trade-off ยังต้องมี first pass
- **ทำไม:** ยังไม่ได้อ่านเกินชนิดของ loop; รูปที่ model ไม่ได้ฝึกมาอาจทำให้เสียคำตอบ เกตของมันจึงเป็น "ไม่มีถูกกลายเป็นผิด" เทียบ control ที่จับคู่
- **ใช้ต่อ:** การ steer การเปิดต้องวัดโดยมี anti-loop อยู่ข้างใต้ (IV-A9) ลำพังมันเพิ่ม loop

### IV-M17 การ steer ขั้นตอนที่ software คำนวณ (X12)
- **ทำอะไร:** เมื่อ software แก้โจทย์ได้ (หรือแก้การกล่าวซ้ำที่พิสูจน์ว่าสมมูล) steer ขั้นตอนเข้า thinking เป็นสมการล้วนในเสียงของ model แล้วปิดตามที่
  trust gate อนุญาต; บน setup ของ model เอง steer ขั้นตอนได้แต่ไม่ปิดไม่เขียน (ผู้พัฒนา 2026-11-26, กฎ 3c) **ชนิด:** steer บรรทัด; ปิด
- **สถานะ:** เป็นไอเดียใน backlog ของแผน math (X12) **ยังไม่สร้าง ยังไม่วัด** reach ยังไม่รู้จนกว่าจะนับบนแถว
- **ใช้ต่อ:** ขั้นตอนก่อนปิดคือคำตอบของความล้มเหลวของ IV-M15 (ปิดหลังค่าเปล่า ๆ ทำให้งานย้ายไปอยู่ในคำตอบ) และเป็นรูปที่การตรวจ trace ของ PY5 จะใช้ใน sandbox

### IV-M18 ค่าในคำตอบสุดท้าย (arm BA, `--steer-box`): ถอนแล้ว
- **ทำอะไร:** steer ค่าหลัง `</think>` **ถอน 2026-11-29** (ยึดคำตัดสินล่าสุด): ไม่ steer อะไรหลัง `</think>` ยกเว้น ban ตามคำตัดสิน 14 และ 15
  (IV-Y1, IV-P6) การสแกนบนข้อความที่เก็บไว้ (4,744 จุด ถูกทั้งหมดตาม gate 3, อยู่ใน box 0) ยังอยู่ใน
  [inject](../inject.md#values-in-the-final-answer-arm-ba-b-without---think-only-2026-11-15) เป็นประวัติ

## MIP-Antiloop

### IV-A1 การปิด loop (A, `--loop-close`)
- **ทำอะไร:** ใส่ `</think>` เมื่อ thinking วน loop ให้ model ตอบ **ชนิด:** cut + put อยู่ใน `stack`
- **ผลที่ดีที่สุด:** loop rows บน A100, 24 x 2: 25 -> 37 จาก 48 (+13 / -1) (**4B bf16 · vLLM · A100**;
  [antiloop](../antiloop.md#a-loop-close---loop-close))
- **ทำไม:** loop ที่มีคำตอบอยู่แล้วคือต้นทุน ไม่ใช่การคิด การปิดให้ model บอกสิ่งที่มี ความเสี่ยงคือปิดเร็วไป ใส่ box เป็นขั้นที่ยังไม่จบ
  (failures L7, P12; รอบ 9 เสีย 3 คำตอบ)
- **ใช้ต่อ:** loop แต่ละชนิดจัดการของมันเอง (PB-04) การปิดคือการแทรกแซงเดี่ยวที่แรงที่สุดที่มีบันทึกไว้ เมื่อ model ติด

### IV-A2 การปิดคำตอบ (B, `--answer-close`)
- **ทำอะไร:** loop ในคำตอบถูกตัดเหลือหนึ่งรอบ แล้วใส่ cue `The final answer is $\boxed` กับค่าหนึ่งค่า อยู่ใน `stack`
- **ผลที่ดีที่สุด:** คำตอบที่ถูกตัด 3 -> 1 บน A100; replay แทรกแซง 0 ครั้งบน 370 คำตอบถูก; cue ที่จบก่อน `{` (Qwen เขียน `{-` เป็น token เดียว):
  เครื่องหมายลบอยู่ครบบนค่า gold ติดลบ 41 -> 100 จาก 112 (failures P6)
- **ทำไม:** ตัวอักษรท้ายของ cue กำหนดการตัด token ของค่าที่ตามมา (PB-13)
- **ใช้ต่อ:** ข้อความตายตัวต้องจบตรงที่ token ถัดไปของ model เป็นวิธีสะกดไหนก็ได้

### IV-A3 ตัวตรวจ loop (repeat, counting + guard, line-back, V7, shape cap, cover cap)
- **ทำอะไร:** วงซ้ำตรงตัว 20 รอบ (8 รอบถ้ายาวเกิน 512 token); วงที่ปิดตัวเลข 64 รอบ ปล่อยถ้ามีความคืบหน้า; บรรทัด 12+ token เจอ 16 ครั้ง;
  V7 6 รอบเกิน 500+ token ที่ทุกท้ายบรรทัด; อ่านเลขทั้งชุดเป็น token เดียว 1,024 รอบ; 97 % ของ 32,768 token ซ้ำ 12-gram อยู่ใน `stack`
- **ผลที่ดีที่สุด:** V7 replay ไม่แตะคำตอบถูก 0 จาก 915, จับ loop ได้เร็วขึ้น 212 จาก 243; cover cap 0 จาก 1,078 (**4B bf16 · vLLM · A100**)
  V7 ปิดคำตอบถูกเร็วไป 2 ข้อ (failures I17) ค่าคงที่ทุกตัวมีที่มา ([constants](../plans/2026-11-25-constants.md))
- **ทำไม:** ตัวตรวจถูกตัดสินภายในเงื่อนไขของมันเอง หนึ่งตัวต่อหนึ่งรูปแบบ รวมกันแล้วครอบคลุม
- **ใช้ต่อ:** ค่านับชุดเดียวกันอ่าน tool livelock ได้ (IV-A7) เมื่อ harness อ่านมันตรงนั้นจริง (PB-27)

### IV-A4 การย้อนคำตอบ (`--answer-rewind 2`)
- **ทำอะไร:** loop ในคำตอบถูกตัดออกทั้งหมดแล้วสุ่มใหม่ด้วย seed อื่น ได้สองครั้ง ก่อน cue ไม่ใส่อะไร อยู่ใน `stack`
- **ผลที่ดีที่สุด:** ไม่มีการวัดแยกจาก `stack`; รอบ 10 ชุดสั้น (แถวพัฒนา) คำตอบของ P2, P3, P12 ถูก
- **ทำไม:** การสุ่มใหม่ให้ model เขียนค่าของตัวเอง แทนที่ software จะใส่ box จากสิ่งที่ loop ทิ้งไว้ (การดึงคำตอบแบบบังคับล้มเหลว arXiv 2604.06613)

### IV-A5 ค่าของ loop (D, `--loop-value`)
- **ทำอะไร:** ใส่การคำนวณแน่นอนของโจทย์ก่อนปิด **ผลที่ดีที่สุด:** ค่าถูก 12 จาก 20 ครั้ง **ไม่ถูกรับเลยใน 2 แถวการหาร**: model อ่านแล้วเริ่มหารยาวใหม่
  (**4B bf16 · vLLM · A100**; failures P14) เก็บไว้เป็นตัวเลือก
- **ทำไม:** *(การอ่าน)* ใส่หลังห่วงโซ่ยาวของ model ค่านั้นกลายเป็นข้อกล่าวอ้างที่ขัดกับงานของมัน model จึงกลับไปทำงานเดิม PB-01

### IV-A6 คำและการกดที่ไม่ทำให้ loop จบ: settle line, nudge, ThinkBrake, hold-down
- **ผลที่ดีที่สุด:** settle line อย่างเดียวจบ loop สงสัยได้ 7 จาก 49; settle แล้วปิดทันที 32, การปิดอย่างเดียว 31 (**4B NVFP4 W4A8 · llama.cpp ·
  PC layer**, [settle probe](../plans/2026-11-10-settle-adoption-plan.md)); ตัวอย่างแรก (38 จาก 49 key): settle 6, close 26 voice line 6 จาก 49
  (I15) nudge (`Wait, let me rethink...`): ทำงานบนคำตอบที่ถูกตัด 30 และคำตอบถูก 18 ทิ้งไป ThinkBrake: `</think>` ไม่เคยอยู่ภายใน 1.0 nat ใน 47 loop (I16)
- **ทำไม:** ถ้อยคำไม่ทำให้ loop สงสัยจบ: หลัง `Checked exactly: ... holds.` model เขียน `Let me re-check ...` บรรทัดต้องไปพร้อมการปิด ไม่ใช่แทนที่
- **ใช้ต่อ:** PB-03 อย่าพยายามพูดให้ model ออกจาก loop

### IV-A7 การอ่าน tool livelock + การปิดคำตอบ (TL-gap)
- **ทำอะไร:** ลำดับ call ที่แต่ละ call เป็น tool, argument และ reply เดียวกับหนึ่งคาบก่อน 20 รอบ (8 รอบถ้ารอบยาวเกิน 512 token และเฉพาะรอบที่ model
  เขียนเองล้วน): ตัด call โดยไม่ตอบ แล้ว cue ของคำตอบจบมัน [antiloop](../antiloop.md#tool-livelock-tl-gap-built-2026-12-03)
- **ผลที่ดีที่สุด:** ข้อพลาดของ arm half (9 โจทย์, 8 seed): คู่ rule 12 ต่อ 0 (p 0.00024), reader 10 ต่อ 0, stuck 0 ต่อ 25; **ยืนยันบนข้อพลาดของ
  final half** (18 โจทย์): rule 20 ต่อ 2 (p 6.1e-5), reader 20 ต่อ 1; trade-off บน 40 โจทย์ที่ถูก: ถูก -> ผิด 0 (**4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**, RTX 5060 Ti; [`tlfinal-confirm.json`](../../results/tools-b1/tlfinal-confirm.json)) บน bed TL3 ทั้งชุดไม่ผ่าน
  (5 ต่อ 1, p 0.109; ERRATA MR-66): livelock ย้ายไปตามการสุ่ม
- **ทำซ้ำ (replication) · LANTA A100** (2026-12-16 รันข้อพลาดของ arm half ซ้ำด้วยแถว seed flag และ client tree ชุดเดิม; 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100): sample 2-7 rule 8 ต่อ 2 (p 0.055) reader 7 ต่อ 2: same direction control บน LANTA ตอบถูก 36 จาก 54 เทียบ 31 บน PC ส่วน arm ถูก 42 เทียบ 43 ห้องที่เหลือให้แก้จึงเล็กลง คำตอบที่ control ถูกฝ่ายเดียว 2 คำตอบแยกทางจาก control ที่ token 31 และ 2 แล้วการแทรกของ arm มาทีหลังอีกหลายพัน token (เป็นคำตอบที่ถูกแตะแล้วเสีย แต่ไม่มีการแทรกไหนใส่ค่า) ([record](../../results/lanta/replication-2026-12-16/README.md#result-a4-tools-tl-gap-misses-2026-12-16))
- **ทำซ้ำ (replication) · LANTA A100, Tools fresh whole bed** (2026-12-16 รัน 240 ข้อ x 2 seed ซ้ำด้วยแถว seed flag และ client tree 859c79c เดิม; 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100): 480 คู่ rule 14 ต่อ 1 (p 0.00049) reader 13 ต่อ 1 (p 0.00092): replicated (PC 12 ต่อ 2) control stuck 18 (PC 14) arm 0 คำตอบที่ control ถูกฝ่ายเดียว 1 คำตอบแยกทางที่ token 12 แล้ว loop close ของ arm มาทีหลัง (ถูกแตะแล้วเสีย loop close ไม่ใส่ค่า) ไม่มีคู่ใดมีการแทรกที่หรือก่อนจุดแยก การทดสอบจุดแยกจึงแยกแยะไม่ได้; 11 จาก 14 คำตอบที่ได้เพิ่มไม่มีการแทรกเลย (3 มี) ตรวจแล้ว 2026-12-16: ไม่มี flag ไหนเปลี่ยนการถอดรหัสโดยไม่มี event คำตอบเหล่านี้คือผลการสุ่มของ engine เพราะ arm เดียวกันรันสองครั้งด้วย seed เดียวกันก็แยกเร็วพอกัน (PB-48) token: arm +6.5 % เทียบ +22.1 % บน PC paired median 0 ทั้งสองที่; เขียนโดยซอฟต์แวร์ 0 ([record](../../results/lanta/replication-2026-12-16/README.md#result-a29-tools-fresh-whole-bed-2026-12-16))
- **ทำไม:** reply แต่ละครั้งเปิด thinking ใหม่ การปิด thinking จึงไปตกในช่วงที่ call ถัดไปทิ้ง livelock ต้องมีตัวอ่านของมันเองกับการปิดคำตอบ ไม่ใช่ A
  และ harness ไม่เคยอ่าน loop check ระหว่าง call เลย (PB-27)
- **ใช้ต่อ:** loop ที่ข้าม turn เป็นชนิดของมันเอง วัดบนข้อพลาดที่ reference เหลือช่อง MIP-Sandbox นำไปใช้ต่อแล้วเป็น `--turn-anchor`
  ของ PY4f-tc (2026-12-11 ปิดไว้เป็นค่าเริ่มต้น) คือลูปที่ข้าม `</think>` ซึ่ง model เขียนเองใน reply ก็อ่านจากจุดเริ่มของ turn
  แทนเครื่องหมายตัวสุดท้าย ([`py4f-tc-replay.json`](../../results/modules-1205/py4f-tc-replay.json), PB-37)
  fork test ที่จุดแทรกแซง (2026-12-12, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, 4 คำตอบ 1 ข้อ เป็น diagnostic): การอ่านแบบ anchor ยิง 4 จาก 4
  และลูปจบ (`stop` 4 จาก 4) rule ถูก 1 จาก 4 เทียบคำตอบ off ที่วิ่งจน `length` ([`py4f-tc-stageA-pc.json`](../../results/modules-1205/py4f-tc-stageA-pc.json))
  คำตอบที่ผิดเป็นค่าของ model เองหลัง rewind เสียไปที่ระยะเอื้อมของ ban ไม่ใช่ที่ rewind (2 จาก 3 ไม่เคยเป็น output ที่ระบุ; 1 จาก 3 พิสูจน์แล้วว่าผิด แต่ key ของ ban ไม่ re-arm ภายใน request: PB-39; ตรวจบน CPU 2026-12-12 ในไฟล์เดียวกัน)
- **`--turn-anchor` วัดบน `fresh-1211` แล้วไม่รับ (2026-12-16; 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); คู่ `py4fta` อ่านแยกตาม A9, [บันทึก](../../results/lanta/fresh1211-fork-2026-12-16/README.md)):** stop ของ anchor ตาม A6 ทำงานพร้อม anchor act บน 3 คำตอบใน 3 ข้อ (`py4fgen-241#2`, `-320#0`, `-458#0` แต่ละคำตอบ rewind แบบ anchor สองครั้งและ close แบบ anchor) และ stop แบบ close-on-false ของ `py4fta` เองทำงานหนึ่งครั้ง (`py4fgen-178#0` close แบบ anchor ทั้งสองการอ่านเรียกค่านั้นว่าผิด) flag จึงอยู่นอก `stack` และ PY4f-tc ปิดด้วยเหตุผลนี้ ข้างกัน ไม่ใช่ผลลัพธ์: `py4fta` เทียบ `py4fta-ref` บน room 138 คู่ 49 ข้อ rule 25 เทียบ 1, reader 20 เทียบ 1; right bank 40 เทียบ 39; เทียบ `py4fal` (read-pair) rule 25 เทียบ 26 (p 0.5); ไม่มี runaway (token ต่อเนื่อง 115,481 เทียบ 628,388 ของ `py4fal`) บทเรียน (PB-48): การเสียที่คำตอบนั้นไม่มี anchor act เป็นการสุ่ม stop จึงอ่านจาก act ของ arm ไม่ใช่ความต่างของคู่

### IV-A8 ban token ที่เริ่มการซ้ำหนึ่งขั้น (L18 nudge; TL11 `--tool-repeat-ban`)
- **ทำอะไร:** เมื่อ call ซ้ำ call ก่อนหน้าพร้อม reply เดิม ban token เปิด call หนึ่งขั้น **ชนิด:** ban
- **ผลที่ดีที่สุด:** replay บน 240 คำตอบของ TL3: ผูกทั้ง 6 คำตอบที่ livelock แต่ทำงานบนคำตอบถูก 27 (22 โจทย์) และผูก 6 (6 โจทย์); **ไม่รับเข้า**
  (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, [`tl-repeat-ban-replay.json`](../../results/tools-b1/tl-repeat-ban-replay.json))
- **ทำไม:** การซ้ำตรงตัวก็เป็นวิธีที่คำตอบถูกใช้ตรวจซ้ำด้วย สัญญาณจึงไม่เจาะจงกับคำตอบที่ติด

### IV-A9 anti-loop อย่างเดียวบน Search (SE2)
- **ทำอะไร:** loop closer ของ `stack` บนโจทย์ความรู้ ไม่ใส่อะไร **ผลที่ดีที่สุด:** chunk 00-07: ถูก 69 / 69 / 64 จาก 480 (rule / reader /
  corrected) ต่อ control F 33 / 36 / 33, **stuck 0 ต่อ 412** (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 5060 Ti; ยอดรวม ไม่ได้จับคู่ token;
  [`se2-antiloop.json`](../../results/modules-1201/se2-antiloop.json)) ทุกคำตอบเป็นของ model เอง
- **ทำไม:** *(การอ่าน)* กับโจทย์ที่ model ไม่รู้ มันวนอยู่กับชื่อที่เป็นตัวเลือก การปิดทำให้มันตัดสินใจ และบางครั้งก็ถูก
- **ใช้ต่อ:** รัน anti-loop ก่อนในทุก module ใหม่ มันคือ reference ที่การแทรกแซงของ module ต้องชนะ

## MIP-Sandbox (Python mini-sandbox และ sandbox รุ่นเก่า)

### IV-P1 PY4 (c): ตอบ output ของโปรแกรมทันที (`--code-answer`)
- **ทำอะไร:** รันโปรแกรมของโจทย์ใน box (สองรอบต้องตรงกัน) เขียน output เป็นคำตอบ ปิด thinking ที่ token 0 **ชนิด:** write class written by software
  sub-label `software_computation`
- **ผลที่ดีที่สุด:** **ยืนยันบน final half** (40 โจทย์ py2gen ที่ไม่เคยอ่าน): 80 / 80 ต่อ control 54 / 80, คู่ 26 ต่อ 0, p 1.5e-8 ทั้ง rule และ reader
  (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 4070 SUPER; [`py4c-final-confirm.json`](../../results/modules-1201/py4c-final-confirm.json));
  arm half 320 / 320, 320 token ต่อ 2,672,047
- **ทำไม:** ทั้ง bed เป็นการคำนวณตายตัว จึงวัด software ตอบ (PB-12) แน่นอนโดยโครงสร้าง

### IV-P2 PY4 (a): ตรวจ output ที่ model บอก (`--code-check`): ปิดเมื่อตรงกับ box, step back เมื่อไม่ตรง
- **ทำอะไร:** อ่าน output ที่ model บอก ถ้าเท่ากับค่าจาก box ปิด thinking (trust gate รูป `program output`) ถ้าไม่เท่า step back แล้ว steer ค่าจาก box
- **ผลที่ดีที่สุด:** การปิด fork test ที่จุดแทรกแซง: คำตอบ stuck 10 จาก 28 (7 โจทย์) กลายเป็นถูก ถูกกลายเป็นผิด 0 จาก 390
  ([`py4a-fork.json`](../../results/modules-1201/py4a-fork.json)) live chunk 02-04 (การวัดจริง): 178 ต่อ 173 จาก 240, คู่ 14 ต่อ 9, p 0.2024
  **ไม่ผ่าน**; ปิด 160 ครั้งบนค่าจาก box ทั้งหมด (มีช่อง 11 ถูกทั้ง 11); **step back 29 ครั้ง (25 โจทย์): 23 (20 โจทย์) จบผิดทั้งที่ steer ค่าจาก box แล้ว**
  (ตอบค่าอื่น 14 stuck 9) (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 4070 SUPER;
  [`py4a-live-02-04.json`](../../results/modules-1201/py4a-live-02-04.json)) chunk 01 (แถวพัฒนา): คู่ 14 ต่อ 4
- **ทำไม:** การปิดทำบนค่าที่ถูกของ model เอง model จึงเชื่อ ส่วน step back ทำบนค่าที่ model ได้หลังไล่โปรแกรมเองจนจบ ห่วงโซ่นั้นยังอยู่ใน context
  และ model ก็กลับไปหามัน (PB-01) ระหว่างทางเจอปัญหา harness สองข้อ: latch หนึ่งครั้งต่อคำตอบไม่เคยล็อก และตัวอ่านอ่านบรรทัดที่ software steer เองเป็น
  ของ model (PB-16)
- **ใช้ต่อ:** ปิดบนค่าที่ตรวจแล้วของ model เอง อย่าหวังให้ step back ตอนท้ายลบห่วงโซ่ที่จบไปแล้ว

### IV-P3 PY4 (b): steer ค่าจาก box ตรงที่ model เขียน output (`--code-steer`)
- **ทำอะไร:** ที่บรรทัดที่ model บอก output ถ้าค่าต่าง step back แล้ว steer ค่าจาก box
- **ผลที่ดีที่สุด:** fork test คู่ 4 ต่อ 0, p 0.0625 ไม่ผ่าน ([`py4b-fork.json`](../../results/modules-1201/py4b-fork.json)); อ่านผลของการแทรกแซง:
  จาก 42 คำตอบที่ไม่ถูก (19 โจทย์) **31 (18 โจทย์) กลับไปพูดค่าเดิม เทียบ 32 จาก 46 (18 โจทย์) เมื่อไม่แทรกแซง**
  ([`py4b-fork-read.json`](../../results/modules-1201/py4b-fork-read.json)) live บน 20 โจทย์ P1: step back ซ้ำ (สูงสุด 14 ครั้งในคำตอบเดียว ทุกค่าถูก)
  ไม่ทำให้ค่าจาก box ไปอยู่ในคำตอบเลย **0 จาก 9 คำตอบที่ถูกแตะ** (tree มีป้าย PRE-S21 และ PRE-S22 ใช้บรรยายเท่านั้น;
  [`py4b-p1-live.json`](../../results/modules-1201/py4b-p1-live.json); ทั้งหมด **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**)
- **ทำไม:** *(การอ่าน)* "ตรงที่ model เขียน output" คือปลายทางของการไล่โปรแกรม ไม่ใช่ตำแหน่งที่ความผิดเกิด ค่ากลางทางที่ผิดยังอยู่เหนือบรรทัดที่ steer และ model
  กลับไปพูดค่าที่มันนำไปถึง บ่อยพอ ๆ กับตอนไม่แทรกแซงเลย
- **ใช้ต่อ:** ตำแหน่งที่สำคัญคือค่าผิดตัวแรกในห่วงโซ่ (PY5, IV-P7) ไม่ใช่บรรทัดสุดท้าย

### IV-P4 รูปแบบของ PY4b (คำตัดสิน 13): V1 steer + ปิด, V2 raise ที่ตำแหน่ง, V3 ซ้ำ + ลด
- **ผลที่ดีที่สุด** (fork test, [`py4b-variants-fork.json`](../../results/modules-1201/py4b-variants-fork.json), **4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**, RTX 4070 SUPER): **V1** ปิด thinking บนค่าจาก box ใน 26 คำตอบ (13 โจทย์); **คำตอบเขียนค่าเดิมก่อน steer 26 จาก 26**
  ขณะที่บรรทัดสุดท้ายของ thinking เป็นค่าจาก box และไม่มีร่องรอยค่าเก่า; คู่ 3 ต่อ 4 เทียบ `none` **V2** (raise ที่ตำแหน่ง output ก่อนเขียนอะไร):
  จาก raise plan 359 อัน **สำเร็จ 1**; ถูกปฏิเสธตั้งแต่ขั้นแรก 152 (token ของค่าจาก box อยู่นอก top_k 20 / top_p 0.95) ที่เหลือหลุดทีหลัง; 0 ต่อ 1
  เทียบ `none` **V3**: stuck เพิ่มเป็นสองเท่า (26 ต่อ 14), 6 ต่อ 3 (p 0.25)
- **ทำไม:** V1: model กลับไปหาค่าเดิมในช่วงเขียนคำตอบ แม้บรรทัดสุดท้ายของ thinking จะสะอาด สิ่งที่พาค่าไปคือห่วงโซ่ด้านบน ไม่ใช่บรรทัดนั้น V2 ล้มเพราะ
  engine ไม่ใช่เพราะ model: raise ของ shim ทำได้แค่ใน top_k / top_p (PB-05) ข้อจำกัดเดียวกับที่ arm CS เจอใน Math เมื่อ 2026-11-15 V3: แทรกแซงซ้ำ
  บนค่าที่ model ไม่เชื่อ ทำให้เกิด loop
- **ใช้ต่อ:** raise ทดสอบ "steer ตรงตำแหน่ง" ไม่ได้ ต้องใช้ force หรือ ban ด้วย logit bias (engine ใช้ก่อน top_k / top_p)

### IV-P5 PY4d: ส่งคำตอบกลับพร้อมด้านที่ผิด (`--code-return`)
- **ทำอะไร:** ตอนจบ turn ถ้าค่าในคำตอบไม่ใช่ค่าจาก box ตัดออกแล้วใส่ `f(<input>) != <stated>.` ใน thinking (ไม่บอกค่าจาก box) ได้สูงสุดสองครั้ง
- **ผลที่ดีที่สุด:** fork test 1 / 38 ต่อ 0 / 38, p 0.5 **ไม่ผ่าน**; หลังส่งกลับ 71 ครั้ง คำตอบถัดไปเป็นค่าผิดเดิม 59 ครั้ง (16 โจทย์); ส่งกลับแล้ว steer
  ค่าจาก box ตาม กลับไปค่าเดิม 34 จาก 39 เทียบ 25 จาก 32 เมื่อไม่แทรกแซง ([`py4d-fork.json`](../../results/modules-1201/py4d-fork.json),
  **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**)
- **ทำไม:** PB-01 อีกครั้ง: การบอกว่าค่าที่ห่วงโซ่ของ model ให้มานั้นผิด อ่อนกว่าตัวห่วงโซ่เอง

### IV-P6 PY4e: ban ค่าที่พิสูจน์แล้วว่าผิดในคำตอบ (`--code-ban`, `py4eal`)
- **ทำอะไร:** หลัง `</think>` ที่ตำแหน่งคำตอบ ban token ที่จะสะกดค่าที่พิสูจน์แล้วว่าผิด (และไม่ ban วิธีสะกดใด ๆ ของค่าจาก box) ด้วย `logit_bias`
  ของ request ซึ่ง llama.cpp ใช้ก่อน top_k / top_p **ชนิด:** ban **อนุญาตโดย:** คำตัดสิน 15 (2026-12-04)
- **ผลที่ดีที่สุด:** ดูครั้งแรกบน bank ของ PY4d (แถวพัฒนา): corrected 8 ต่อ 0 คู่ (5 โจทย์), p 0.0039 แต่ stuck 13 ต่อ 2 และ 3 คำตอบวน loop ที่ตำแหน่งคำตอบ
  ([`py4e-fork.json`](../../results/modules-1201/py4e-fork.json)); bank คำตอบถูก 22 / 22 ทั้งคู่ ไม่พบความเสียหาย fork stage ของ final half:
  **เงื่อนไขหยุดทำงาน** (2 คำตอบ 2 โจทย์: การปิดคำตอบจบที่ค่าที่พิสูจน์แล้วว่าผิด เขียนเป็น tuple ไม่มีวงเล็บ ซึ่งรายการวิธีสะกดของ ban ไม่มี)
  ([`py4e-final-fork.json`](../../results/modules-1205/py4e-final-fork.json); ทั้งหมด **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**)
  สถานะและขั้นต่อไป: แถว PY4e และ PY4f ใน[แผน module](../plans/2026-12-02-modules-master-plan.md)
- **ทำไม:** ban เอาค่าที่ model กลับไปหาออก แต่ไม่ได้ให้ทางไปต่อ: จบผิดกลายเป็น stuck (PB-24); รายการวิธีสะกดของ ban แคบกว่าที่ scorer อ่าน (PB-06)
- **ใช้ต่อ:** ban ต้องมีทางออก (สิ่งที่ model จะเขียนแทน) และขอบเขตต้องเท่ากับที่ตัวอ่านอ่าน

### IV-P10 PY4f: ขอบเขตของ ban คือการอ่านของ scorer เอง (`--code-ban-read`, `py4fal`)
- **ทำอะไร:** เหมือน IV-P6 (หลัง `</think>` ที่ตำแหน่งคำตอบ ban อย่างเดียว) แต่ ban token เมื่อข้อความในช่องหลัง token นั้นยังอ่านแบบ scorer
  (`ast.literal_eval` และ `==` ของชุด ตามชนิดของช่อง) ได้เป็นค่าที่พิสูจน์แล้วว่าผิด และอ่านเป็นค่าจาก box ไม่ได้แล้ว (`code_check.reach` ตอบ 'on',
  'off' หรือ 'unknown' และ 'unknown' ไม่ทำให้เกิด ban) **ชนิด:** ban **อนุญาตโดย:** คำตัดสิน 15 (2026-12-04)
- **ผลที่ดีที่สุด (final half ของ `fresh-1211` ขั้น fork `py4fal`):** **ยืนยันแล้วบน final half ของ fresh-1211** (A10 `outcomes.pass` อ่านครั้งเดียว 2026-12-18; 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); `gpu-limited` ฟรี job 6815880, 6815942-6815945, 6816993; [บันทึก](../../results/lanta/fresh1211-final-2026-12-17/README.md)): room bank 102 fork / 64 ข้อ / 204 คู่ `py4fal` เทียบ `py4fal-ref`: rule นับ runaway แบบ `length` เป็นผิด 31 เทียบ 4 (ถูกฝั่งเดียว 27 เทียบ 0; 16 ข้อ เทียบ 0), reader 27 เทียบ 4 (23 เทียบ 0; 15 ข้อ เทียบ 0), corrected 24 เทียบ 4 (20 เทียบ 0; 14 ข้อ เทียบ 0); one-sided sign p 7.5e-09, 1.2e-07, 9.5e-07 ต่อคำตอบ, 1.5e-05, 3.1e-05, 6.1e-05 ต่อข้อ; pass_bound ผ่าน ไม่มีคู่ที่วัดไม่ได้ ไม่มี stop ทั้งสอง bank right bank 12 fork / 10 ข้อ / 24 คู่: 24 เทียบ 24 ไม่มีถูกกลายเป็นผิด class ของคำตอบที่ rule ปกติให้ถูก 33 ข้อของ `py4fal`: guided by software 28, model's own 5 (reference: model's own 4) fork ที่ armed (80 คู่ / 30 ข้อ): rule 27 เทียบ 0; ไม่ armed (124 / 44 ข้อ): ถูกฝั่งเดียว 0 เทียบ 0 (ถูก 4 เทียบ 4) ทุก touch: ban step 14,843 ครั้งใน 79 คำตอบ / 30 ข้อ ban 36,890 ครั้ง ทุกครั้งเป็นค่าที่พิสูจน์แล้วว่าผิด 0 ครั้งที่ไม่ใช่ token ที่ถูก ban ไม่ถูกเลือกเลย token ต่อเนื่อง reference 77,593, ban 710,496: runaway สองคำตอบ (`py4fgen-373#3`, `-98#0`) 495,487 (PB-51); อีก 202 คำตอบ 215,009 เทียบ 77,436 ส่วนเกินอยู่ในคำตอบที่แยกทางกันตรง step ที่มี ban (143,644 เทียบ 2,739) fresh-1211 เป็น development rows ทั้งชุดแล้ว ขั้นต่อไปคือ fresh set ที่ยังไม่มีใครอ่าน (A11, `fresh-1217`)
- **arm half (arm half ของ `fresh-1211` ขั้น fork `py4fal` 2026-12-16; 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut); [บันทึก](../../results/lanta/fresh1211-fork-2026-12-16/README.md), กฎอ่าน A5-A8 ใน [`py4f-fresh-read-rules.json`](../../results/modules-1205/py4f-fresh-read-rules.json)):** **ผ่านเกณฑ์ ไม่มี stop ใดทำงาน** room bank (69 fork, 49 ข้อ, 138 คู่, `py4fal` เทียบ `py4fal-ref`): rule โดยนับ runaway แบบ `length` เป็นผิด 26 เทียบ 1 (16 ข้อ เทียบ 1 ข้อ), reader 22 เทียบ 1 (14 ข้อ เทียบ 1), corrected 21 เทียบ 1 (one-sided sign p 2.1e-07, 2.9e-06, 5.5e-06 ต่อคำตอบ; 1.4e-04, 4.9e-04, 4.9e-04 ต่อข้อ) right bank (20 fork, 19 ข้อ, 40 คู่): reference 39, ban 40, ban อย่างเดียว 1, reference อย่างเดียว 0 ไม่เสียคำตอบถูก คำตอบถูก 26 ข้อของตัวเลขหลักเป็น guided by software ทั้งหมด model's own 0 ทุกครั้งที่แตะ: ban step 12,679 ครั้งใน 54 คำตอบ / 22 ข้อ ทุก ban เป็นค่าที่พิสูจน์แล้วว่าผิด 0 ครั้งที่เป็นค่าที่ไม่ได้พิสูจน์ว่าผิด `ban_read_unknown` 1 step คำตอบเดียวที่ reference ถูกอย่างเดียวไม่มี event ใน arm ใดเลย เป็น path noise (PB-48) token ต่อเนื่อง reference 19,951, ban 628,388 ซึ่ง runaway สองคำตอบ 497,006 (PB-51) arm half ของ `fresh-1211` เป็น development rows นับจากนี้ ส่วน final half ยังไม่ได้อ่านจนกว่าจะถึงการยืนยันของ `py4fal`
- **ดูครั้งก่อน (PC layer, `fresh94`):** **ยังไม่มีผลวัดบน bank room ที่นั่น รอบ `fresh94` ของ room เป็น dead arm ตาม `d_kv_event` ในกฎอ่าน lead ที่ได้จึงเป็นแค่ตัวเลขวินิจฉัย ไม่ใช่การผ่านเกณฑ์** (audit 2026-12-11, ERRATA MR-72, [`py4f-fresh94-audit.json`](../../results/modules-1205/py4f-fresh94-audit.json)) รันบน 94 แถวฝั่ง arm ที่ยังไม่มีใครอ่าน (`fresh94`, 2026-12-07; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen `run-8855386`, Q9 Async MIP Token Channel, stamp `q3-stamp-8855386.json`): Stage 1 first pass ของ reference (`ANTILOOP + --code-check`, 94 ข้อ × 2 seed = 188 คำตอบ) ถูก 166 ผิด 22 stuck 0 `armed_outside: 0` ได้ `bank-room` 22 fork (16 ข้อ) กับ `bank-right` 6 fork (6 ข้อ) ใน Stage 2 fork (`py4fal` เทียบ `py4fal-ref`, verdict ขาด 0) **`bank-right` (12 คู่, 6 ข้อ) ได้ rule `12/12 vs 12/12` และ API reader `12/12 vs 12/12` (ถูกกลายเป็นผิด `0`)** มี `26` ban step (`26 bans_false`, `0 bans_not_false`, `0 ban_token_taken`) และไม่มี KV event ผลส่วนนี้นับได้ แต่มีข้อเบี่ยงเบน (stamp ของ `run-8855386` ข้าม `b1 shim harness` ซึ่งรันตามหลังเมื่อ 2026-12-11 ผ่าน 9 test, `results/modules-1201/q3-b1-harness-8855386.json`; จังหวะ channel ของ Q9 ไม่มี addendum กำหนดไว้; ไม่มี bank addendum) ส่วน `bank-room` (44 คู่, 16 ข้อ) **ใช้เป็นตัวเลขวินิจฉัยเท่านั้น** เพราะ server ของ `py4fal` log "failed to find a memory slot" / "failed to find free space in the KV cache" ไว้ 6 ครั้ง และคำตอบ `py2gen-186#2` จบแบบ `length` ที่ continuation 243,573 token ซึ่งแต่ละอย่างก็ทำให้เป็น dead arm ตาม `d_kv_event` อยู่แล้ว ผลที่อ่านได้คือ rule `11 vs 2` (คู่ `9 vs 0` จาก 4 ข้อ `p = 0.002`; ถ้าตัดคำตอบ `length` ออกเป็น `8 vs 0`, `p = 0.0039`) API reader `9 vs 2` (คู่ `7 vs 0` จาก 4 ข้อ `p = 0.0078`) ban `3,148` step (`0 bans_not_false`, `0 ban_token_taken`) และไม่มีเงื่อนไขหยุดข้อไหนทำงาน ผลวัดจริงต้องมาจากรอบรันใหม่ในโฟลเดอร์ใหม่ แต่การลดจำนวนคำตอบที่รันพร้อมกันไม่ได้แก้ที่ต้นเหตุ เพราะ KV event เกิดตอน `py2gen-186#2` โตจนชน context อยู่คำตอบเดียว รอบใหม่จึงตายแบบเดิมได้ตราบที่ PB-37 ยังเปิดอยู่ ([`py4f-fresh94-room.json`](../../results/modules-1205/py4f-fresh94-room.json), [`py4f-fresh94-right.json`](../../results/modules-1205/py4f-fresh94-right.json)) ผล replay บน CPU ก่อนหน้า (แถว development): คำตอบที่ทำให้ PY4e หยุดทั้งสองถูก ban
  ตั้งแต่ token แรกของช่องสุดท้าย ไม่มี ban ค่าจาก box เลยใน 18 โฟลเดอร์ arm ฝั่งค่าผิดอ่านได้ 'unknown' 118 step ใน 8 คำตอบ (6 ข้อ) ไม่มี miss
  และไม่มีคำตอบหลุด answer close ที่เก็บไว้ 69 ครั้งไม่มีครั้งไหนจบบนค่าผิดที่ ban นี้ปล่อยผ่าน ([`py4f-unknown-and-cost.json`](../../results/modules-1205/py4f-unknown-and-cost.json),
  [`py4f-exposure.json`](../../results/modules-1205/py4f-exposure.json)) กฎอ่านของชุดใหม่ commit
  ไว้ก่อนสุ่มแถวใด ๆ ([`py4f-fresh-read-rules.json`](../../results/modules-1205/py4f-fresh-read-rules.json)) สถานะดูที่แถว PY4f ใน[แผน module](../plans/2026-12-02-modules-master-plan.md)
- **ทำไม:** เอาบทเรียนของ PB-06 มาใช้: ขอบเขตมาจากตัวอ่านของ scorer เอง รูปที่รายการวิธีสะกดพลาด (tuple ไม่มีวงเล็บ) จึงครอบคลุมด้วย ขอบเขตที่ประกาศไว้:
  ความแม่นตรงทำให้ ban ค่าผิดได้เฉพาะตอนที่ค่านั้นออกนอกทางของค่าจาก box แล้ว ใน bank ที่เก็บไว้มี 1 ข้อ (py2gen-341) ที่เขียนค่าแบบนี้ครบโดยไม่ถูก ban
  และไม่มี answer close ส่วนช่องโหว่ที่รู้แล้ว (ชิ้น string ตามด้วย comment ในวงเล็บถูกอ่านเป็น 'off') บันทึกไว้แต่ไม่แก้ (PB-06)
- **ใช้ต่อ:** ตัวทดสอบขอบเขตที่สร้างจากไวยากรณ์ของ scorer ให้คำตอบสามค่า ('unknown' ไม่ลงมือ) และเขียนขอบเขตกับช่องโหว่ที่รู้แล้วลงกฎอ่านก่อนรัน

### IV-P7 PY5: ตรวจข้อความ trace ที่บรรทัดของมัน (เปิดอยู่ ยังไม่สร้าง)
- **ทำอะไร:** บรรทัดที่บอกค่าของตัวแปร ณ จุดหนึ่งของโปรแกรม อ่านเป็น (ตัวแปร, จุด) รันโปรแกรมใต้ tracer ถ้าไม่ตรงแบบแน่นอน step back แล้ว steer
  ค่าของโปรแกรม: "ค่าตรงตำแหน่ง" ในรูปของ sandbox
- **นับ reach แล้ว ยังไม่มีกลไก** ([`py5-reach.json`](../../results/modules-1201/py5-reach.json), record ของ **4B NVFP4 W4A8 ·
  llama.cpp+MIP · PC layer**): มีบรรทัด trace ผิดใน 54 จาก 62 คำตอบที่ stuck หรือผิด (36 โจทย์); ใน 22 จาก 26 วงซ้ำตรงตัว (18 โจทย์)
  บรรทัดผิดบรรทัดแรกมาก่อนจุดเริ่ม loop **แต่ตัวอ่านก็ทำงานบนคำตอบถูก 85 จาก 178 (62 โจทย์)** reach จึงเป็นขอบบน จนกว่าจะอ่านแบบแบ่งชั้น
- **Gate 1 (2026-12-06): ไม่ผ่าน** บน first pass สุดท้ายของ PY4e (แถว development, build label เดียวกัน) ส่วน exact ของตัวอ่าน (claim ผิดบน
  ตัวแปรที่ trace มีค่าเดียว) นับได้ 28 คำตอบ (22 โจทย์) ใน room bank และยิงบนคำตอบถูก 75 ตัว (58 โจทย์) การอ่านด้วยมือ 51 ครั้งที่มันยิง
  โดยกำหนดตัวอย่างและหมวดไว้ก่อนอ่าน ไม่พบ claim ที่ผิดจริงเลย: ชื่อที่ตามหลัง "length of" / "number of" ถูกอ่านเป็นค่าของตัวแปร (44),
  ประโยคสมมติ (4) และกรณีเดี่ยวอีกสาม (PB-36; [`py5-gate1.json`](../../results/modules-1205/py5-gate1.json)) **reach ข้างบนและจำนวนเหล่านี้เป็นจำนวนของ
  ตัวอ่าน ไม่ใช่ reach** (ERRATA MR-68)
- **ทำไมเป็นตัวเลือก:** มันทำที่ค่าผิดตัวแรก ก่อนที่ model จะสร้าง output บนค่านั้น เหมือน IV-M1 ยังไม่เห็นผล gate แรกคือความแม่นของตัวอ่าน

### IV-P8 sandbox รุ่นเก่า: block บังคับ, ปิดหลัง print, เปิด fence, ทำให้ Sandbox พร้อมใช้
- **ทำอะไร:** engine เปิด block หลัง thinking N token ด้วยประโยค (`Need a short Python program here.`); ปิด thinking หลัง print;
  `--sandbox-open bias|force` (fence อย่างเดียว ไม่มีประโยค); `--sandbox-available` (บอกว่ามี tool ไม่บังคับ)
- **ผลที่ดีที่สุด:** 49 โจทย์ x 2: token 0.508 เท่า, 77 ต่อ 73 จาก 98 (p 0.29) (**Flash-Next IQ2_XS · Strata-xeno**); port มา 4B (label ตามที่ failures S7
  ให้ไว้ "4B"): 56 ต่อ 58 จาก 82, block บังคับยาวเกิน 40 จาก 82; 4B เปิด block เอง 2 ครั้งใน 82 แถว (failures S1, S7); ปิดหลัง print แพ้ในงาน coding (LCB hard 20: 17 ต่อ
  13-15, S6) `--sandbox-open`: ทดสอบกับ kernel ปลอมเท่านั้น
- **ทำไม:** ประโยคคือ hint (กฎ 3c) model เล็กแทบไม่เปิด block เอง และ call ที่ทำมักอยู่หลัง thinking (S2: 203 จาก 205)

### IV-P9 ตรวจความยาวที่บอกไว้กับ `len()` (ไอเดีย ยังไม่สร้าง)
- **ทำอะไร:** ตรงที่ model เขียนขนาดของตัวแปรในโปรแกรม ("the length of NAME is N", "NAME has N items") ณ จุดที่ตัวแปรมีค่าเดียวทั้ง trace
  อ่าน claim เป็น `len(NAME)` แล้วตรวจกับ trace ซึ่งตรงนั้นเป็น exact ถ้าไม่ตรง ใช้การแทรกแซงตรงตำแหน่งของ sandbox (step back แล้ว steer
  ความยาวที่คำนวณ ในเสียงของ model)
- **หลักฐาน:** พบระหว่าง gate 1 ของ PY5 (2026-12-06; record ของ **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, แถว development): ใน 44 claim
  ความยาวที่ตัวอ่านของ PY5 อ่านผิดเป็นค่าของตัวแปร มี 4 ตัวที่ความยาวที่บอกเองก็ผิดเมื่อเทียบกับ `len()` (id ใน
  [`py5-gate1.json`](../../results/modules-1205/py5-gate1.json)) ยังไม่ได้นับ reach (ไม่มีบรรทัดผิดบรรทัดแรก ไม่มีจำนวนโจทย์ไม่ซ้ำ) จึงเป็นไอเดีย (แผน module PY5b)
- **gate ก่อนสร้าง:** นับ reach บนช่องก่อน (โจทย์ไม่ซ้ำ ที่หรือก่อนบรรทัดผิดบรรทัดแรก) พร้อมจำนวนที่ยิงบนคำตอบถูก; ความแม่นจากการอ่านด้วยมือบน
  ตัวอย่าง seed ที่กำหนดก่อนอ่าน; คงการปฏิเสธของ PB-36 (ประโยคสมมติ ประโยคธรรมดา)
- **ใช้ต่อ:** claim ขนาดก็เป็นค่าตรงตำแหน่งเหมือนกัน (รูปของ IV-M1); ไม่ใช้การผูกชื่อของตัวอ่าน PY5 ตามที่เป็นอยู่ (PB-36)

### IV-P11 การ steer เสียงบุคคลที่ 1 ผ่าน token stream เพื่อเปิดบล็อก Python ใน thinking (`--first-person-python {start,onset,loop}`, PY6b)
- **ทำอะไร:** steer `FIRST_PERSON_FENCE` (`"I'll run this in Python to check.\n```python\n"`, สถานะ `GENERAL` ภายใต้คำตัดสิน DK3 2026-12-02) ผ่าน token channel ใน thinking (จำกัด `FIRST_PERSON_MAX_OPENS = 1`) แล้วรันโค้ดใน AppContainer `--box` คืนผลผ่าน TOOL-turn `inject` (PB-38) วัดแยก 3 โหมด: A `start` (ต้น thinking), B `onset` (`loop_onset.detectors` นอก fence), C `loop` (manual trace เชิงโครงสร้าง 3 บรรทัดติดกันที่มีตัวแปรซ้ำ/index/dotted/augmented assignment หรือ arrow `->`/`→`/`=>`)
- **ผลที่ดีที่สุด (dev look, ยังไม่ใช่การยืนยันบน final half; 2026-12-07; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, `dev20` = 20 ข้อ `code_output` x 2 seed = 40 คำตอบ/arm; rule = API reader 160/160; [`py6b-dev20.json`](../../results/modules-1205/py6b-dev20.json)):**
  - `control` (`--execute --box`, `run-ccc10c2`): `21/40` (14/20 ข้อ; room `12/30`, right-bank `9/10`), `fits=0/40`, เฉลี่ย `12,794` tok
  - `mode-a-start` (`run-56575ca`): `8/40` (7/20 ข้อ; paired `+2/-15`, **net `-13`**), `fits=3/40` (ถูก `1/3`), `stuck=5`
  - `mode-b-onset` (`run-56575ca`): `18/40` (12/20 ข้อ; paired `+5/-8`, **net `-3`**), `fits=9/40` (ถูก `4/9`), `stuck=1`
  - **`mode-c-loop`** (`run-56575ca`): **`24/40` (16/20 ข้อ; room `16/30`, right-bank `8/10`; paired `+6/-3`, net `+3`)**, `fits=11/40` (**ถูก `10/11` = 91 % เมื่อมีผล print ออกมาจริง**), `stop: 40/40` (`stuck=0`), เฉลี่ย `11,081` tok (`-13.4 %`)
- **ทำไมโหมด C ได้ผลและโหมด A แพ้:** การเปิดบล็อกที่ token 0 (โหมด A) ก่อนโมเดลอ่านโจทย์ทำให้โมเดล copy `assert f(...) == ??` ลงบล็อกแล้วหลุดจังหวะคิด ส่วนโหมด C รอจนโมเดลเข้าใจโจทย์และเริ่มไล่มือ 3 บรรทัดแล้วค่อยเปิดด้วยเสียงบุคคลที่ 1 โมเดลจึงเขียนสคริปต์ที่รันได้และเชื่อผลลัพธ์ (`10/11` ถูก)
- **ใช้ต่อ:** ตัวจับ manual-trace เชิงโครงสร้าง + เสียงบุคคลที่ 1 + TOOL-turn inject (PB-38); ห้ามบังคับเปิดบล็อกที่ token 0

## MIP-Search

### IV-S1 SE3 (a): step back ที่จุด mark ของ SE1 แล้ว steer ข้อเท็จจริงในเสียงของ model
- **ทำอะไร:** SE1 mark การเดาจากความน่าจะเป็นของ token MIP step back ไปก่อนชื่อที่เดา แล้ว steer บรรทัดข้อเท็จจริง (oracle fact: ประโยคที่บอกชื่อ subject
  และมี alias ของ gold) เข้า thinking class guided by software sub-label `retrieved` ไม่ปิด ไม่เขียนคำตอบ (คำตัดสิน 8)
- **ผลที่ดีที่สุด:** **ผ่านและยืนยัน**บน final half และชุดใหม่ที่ไม่มีใครเคยอ่าน ชั้นบทความของตัวเอง oracle facts: ชุดใหม่ rule 24 ต่อ 5 (p 2.7e-04),
  reader 26 ต่อ 4 (p 3.0e-05) (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 4070 SUPER;
  [`se3-fresh-pair.json`](../../results/modules-1205/se3-fresh-pair.json), [`se3-final-pair.json`](../../results/modules-1205/se3-final-pair.json))
  ชั้นบทความอื่นไม่ผ่าน (9 ต่อ 4, p 0.133, [หมายเหตุใน INDEX](../INDEX.md#notes)); ตัวค้นจริง (SE3d) ยังไม่ผ่านบน dev จึงยังไม่มีการค้นแบบ live
- **ทำไมได้ผล:** step back เกิด**ก่อน**ที่ชื่อที่เดาจะถูกเขียน ข้อเท็จจริงจึงเข้าไปตรงที่ model กำลังจะตัดสินใจ และไม่มีชื่อผิดค้างใน context: รูปเดียวกับ
  IV-M1 และตรงข้ามกับ IV-P3 *(การอ่าน)* บนชุดใหม่ข้อเท็จจริงที่ steer ถูกใช้ใน 115 คำตอบ: 23 ข้อที่ถูกตอบด้วย alias ของ gold ที่ atom มีทุกข้อ ส่วน 92 ข้อที่ผิด
  ตอบด้วย alias นั้น 0 ข้อ (alias ปรากฏที่ใดที่หนึ่งในคำตอบ 19 ข้อ)
- **ใช้ต่อ:** จับจังหวะจากความน่าจะเป็น step back ไปก่อนค่า แล้ว steer ตรงตำแหน่งนั้น
- **รูปของสิ่งที่ steer (SE5, 2026-12-18; development look บนแถวที่อ่านแล้ว การผ่านจะแค่เลือกรูปแบบ):** บรรทัดข้อเท็จจริงยังเป็นรูปที่ใช้
  เทียบกับ `fact_line` ที่รันใหม่ในรอบเดียวกัน บน fork bank ชั้นบทความของ subject เองฝั่ง tune ของ SE3 ด้วย oracle fact รูปที่ใหญ่กว่าไม่ผ่านทั้งสองรูปและหยุดทั้งคู่:
  `passage` (ย่อหน้าของบทความ 104 คู่ / 36 ข้อ) rule 16 ต่อ 17 p 0.636, reader 16 ต่อ 11 p 0.221; `subject_relation` (ประโยคในบทความที่ตั้งชื่อ subject
  BM25 top 5; 76 คู่ / 26 ข้อ) rule 8 ต่อ 5 p 0.291, reader 9 ต่อ 3 p 0.073; ถูกกลายเป็นผิดเพราะ steer ใน `passage` popqa-5913311#0/1 และ simpleqa-1258#0/1
  และใน `subject_relation` popqa-1787935#1/0 (คำในส่วนที่สกัดที่ไม่อยู่ในบรรทัดข้อเท็จจริงปรากฏในคำตอบที่ผิด); ไม่มี atom ผิด
  (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 5060 Ti, client tree `c6d38fe`;
  [`se5-read-se5.json`](../../results/modules-1205/se5-read-se5.json),
  [`se5-read-se5-checks.json`](../../results/modules-1205/se5-read-se5-checks.json)) การอ่าน: ข้อความข้างข้อเท็จจริงที่มากขึ้นให้ model มีสิ่งให้ยึดมากขึ้น
  (PB-25); บน `passage` การแยกรายคู่เป็น path noise เป็นส่วนใหญ่ (PB-48)

### IV-S2 SE3 (b): เปิด call (comparison arm)
- **ทำอะไร:** token เปิด call อย่างเดียว model เขียน query เอง passage กลับมาเป็น reply ธรรมดาของ tool เป็น comparison arm ที่มีป้าย (คำตัดสิน 12)
  บันทึกไว้ว่าการเปิดแบบมี gate เปิดได้ 0 จาก 9 และ block ที่ model เปิดเองจบแบบ stuck (แผน module หมวด SE)

## MIP-Tools / MCP Adapter

### IV-T1 TL4 เปิด call, TL5 เชื่อผลลัพธ์, TL6 โครงของ call
- **ทำอะไร:** TL4 bias หรือ force ที่ token เปิด call เมื่อ stream แสดงว่าต้องใช้ค่าแต่ไม่มี call; TL5 raise หรือแทรกค่าผลลัพธ์ตรงที่ model พูดถึงมันอีก;
  TL6 software บังคับส่วนตายตัวของ call ให้ model เขียนเฉพาะช่อง
- **สถานะ:** สร้าง 2026-12-02 **ยังไม่ได้วัด**: first pass ของ TL3 ไม่มีช่องให้ (F1 0, F2 0 ในคำตอบสุดท้าย; call ทั้ง 449 อยู่หลัง `</think>`)
  (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, [`tl3-pass.json`](../../results/tools-b1/tl3-pass.json))
  **bed ที่ตามมา นับวันที่ 2026-12-17** (CPU, `scripts/pc/tools_f123_room.py` ซึ่งนับ room key ของ TL3 บน record ของ TL3 ได้ตรงกัน;
  [`tl456-room.json`](../../results/tools-b1/tl456-room.json); label เดียวกัน): ที่จุดของแต่ละกลไกบน control ไม่มีกลไกใดถึงคำตอบผิด 2 โจทย์
  บน TL-gap ทั้ง bed (120 โจทย์) fresh ทั้ง bed (240 โจทย์) หรือ control ของ final half ของ B1 (240 โจทย์) TL4 (F1 คำตอบ L หรือ M ที่จบแล้วแต่ไม่มี
  call เลย): 0 ทุก bed TL5 แยกสองที่: ในคำตอบสุดท้าย (คำตอบผิดที่ค่าสุดท้ายต่างจากผลลัพธ์ที่แม่นยำ) 0 บน TL-gap และ fresh, 1 โจทย์ (N) บน final
  half; ใน thinking (ค่าที่ tool ส่งกลับถูกพูดซ้ำเป็นค่าอื่น) 3, 4 และ 8 โจทย์ ทั้งหมดอยู่บนคำตอบถูก TL6 (F3): call ผิดรูป 0 ทุก bed ที่ตามมา, call
  ที่ไม่ปิด 1 ครั้ง (1 โจทย์, M) บน final half บน arm anti-loop: TL5 ในคำตอบสุดท้าย 1 โจทย์ (N, fresh bed); ใน thinking 3 โจทย์ (TL-gap ทั้งหมดบนคำตอบถูก) และ 6 โจทย์ (fresh ในนั้น 1 โจทย์อยู่บนคำตอบผิด); TL4 และ TL6 0
  call ก่อน `</think>`: 2 จาก 1,652 (arm anti-loop ของ fresh) และ 5 จาก 1,337 (control ของ final half) ซึ่ง TL4 ไม่ทำงานตรงนั้น ตัวเลขที่มากที่สุด
  คือ lookup ที่คัดชื่อผิด (`no entry`, control ของ final half 5 โจทย์) ซึ่งเป็น call ที่เรียกแล้ว ไม่ใช่ call ที่ TL4 เปิด
- **ทำไม:** สร้างวันที่ 2026-12-02 วันเดียวกับที่อ่าน first pass ของ TL3 และ pass นั้นไม่เหลือช่องให้ (PB-26) bias ของ TL4 ช่วงแรกเสนอ 0 token เพราะ watch list ของ channel ถูกแทนด้วยคำตอบล่าสุด
  (failures S18, PB-08)

### IV-T2 TL12: ban argument ของ call หลัง `</think>` (คำตัดสิน 14, 15)
- **reach 0 โจทย์**บน BFCL (ศึกษาบน CPU จาก first pass ของ SY6, [แผน module](../plans/2026-12-02-modules-master-plan.md) TL12): ความผิดของ call
  ที่ model เขียนเองตรงนั้นเป็นค่าผิดที่การตรวจแน่นอนจากโจทย์และ schema พิสูจน์ไม่ได้

## MIP-Syntax

### IV-Y1 ban token ที่ทำให้ block หรือ call parse ไม่ได้ (SY5; หลัง `</think>` ตามคำตัดสิน 14)
- **ทำอะไร:** ในตัวเลือกของ model ตัวที่ทำให้ไวยากรณ์พัง ถูก ban หนึ่งขั้น เมื่อ llguidance กับตัวตรวจอิสระเห็นตรงกัน ถ้าไม่มีตัวไหนเข้า: ปฏิเสธ
  **สถานะ:** สร้างใน server ปลอมเท่านั้น; **พักไว้ 2026-12-06 (คำตัดสิน 16)**
- **วัดแล้ว:** ไม่มีช่อง: SY6 (BFCL, 291 โจทย์) และ SY7 (12 ชุด, 332 โจทย์): call ทุกตัวอยู่หลัง `</think>` parse ได้และตรง schema reach ต่ำกว่า 5 โจทย์
  ทุกชุด (**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**) การอ่านของผู้พัฒนา (ไม่ใช่ข้อสรุปที่วัดบน model อื่น): model สมัยใหม่ที่ฝึกเรื่อง tool call
  มาหนัก เหลือช่องให้แทรกแซงตรงนี้น้อยมาก
- **ใช้ต่อ:** นับช่องบน model ที่ใช้อยู่ก่อนสร้าง (PB-26)
