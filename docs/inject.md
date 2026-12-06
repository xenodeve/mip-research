# Inject: how a computed value or a note gets into the model

Every way MIP puts something into the text the model reads next: an exact value after the model's `=`, the form that value is spelled in,
the guards that decide when not to put one, notes and hints written around values, the soft and forced alternatives to writing text, and
the engine path that delivers values inside Strata's decode loop. Detection (where an `=` is read), loop closers and the sandbox have their
own pages; this page covers what is written once a value exists.

There are two hosts. `tir4b` ([`../tools/igc/tir4b.py`](../tools/igc/tir4b.py)) ends a vLLM or llama-server request at each `=` and starts
the next with the put appended. The Strata engine (branch `xeno/mip-sandbox` of Strata-xeno, not in `main`) puts the value inside its own
decode loop, as token ids, between MTP draft windows.

## Summary

| Mechanism | What it does (one line) | Runs on | In best config? | Best measured result | Status |
|---|---|---|---|---|---|
| [Inline put, General Style](#inline-put-general-style) | After a model-written `=`, appends the exact value in a form true under every reading of `=` | tir4b (vLLM/llama-server) | yes | H3 (1,526 fresh traces): 94.4 % of plain-arithmetic `=` put, 0 false of 41,176 | in best config |
| [`--inline-plain` and the `(exact)` note](#--inline-plain-and-the-exact-note) | Puts the value alone, with no source note | tir4b | yes | Qwen3.5-4B: a ` (exact)` mark draws a re-check 22-24 points more often than a bare value | in best config |
| [`--no-digit-join`](#--no-digit-join) | Holds digit-led tokens down for one token after a put that ends in a digit | tir4b (vLLM) | yes | Digit joined onto a put: 92 of 21,398 -> 0 of 17,485 (General) | in best config |
| [Echo guard](#echo-guard) | The 3rd value in a row for one expression, each within 64 tokens, is left to the model | tir4b | yes | Echo occurs in 7 of 48 stored answers (replay) | in best config |
| [Refusals](#refusals) | No put where the literal value is not what `=` means there | tir4b; engine has its own | yes | Truth gate 0 false puts on dev and fresh sets | in best config |
| [Model profiles](#model-profiles) | A family layer that picks among the General Style's true forms | tir4b `--inline-style qwen` | no | Wrong-row rerun: 67 -> 79 of 104 (control 73 -> 71) | built, measured, kept as option |
| [Arithmetic mode](#arithmetic-mode) | Asks for the whole step as one expression, reads the question's own computation, hands off to the answer | tir4b (llama-server) | no | DeepMind 160, thinking off: 157 / 160 against 120, 0.05x tokens | built, measured, kept as option |
| [`--exact-answer`](#--exact-answer) | Writes the question's exact value into the answer's box (withdrawn as a model fix 2026-11-11, ERRATA MR-35 to MR-37; the ban on software writing the answer was lifted 2026-11-26, `AGENTS.md` "What software can do at once, software does") | tir4b | no | its replay and live numbers count answers written by software; not measured under the 2026-11-26 line | off, in no arm; software answering a fixed computation at once is `--system-route` (bed 4 `final`: not adopted, 0 / 0 against `stack` with no room) |
| [`--check-hand`](#--check-hand) | Checks each hand value at its line end and writes a correction | tir4b | no | DeepMind 160: 116 against base 121 | built, measured, kept as option |
| [Soft logit override](#soft-logit-override) | No text put; software's next value token gets +8 logit | tir4b (vLLM) | no | 19/48 against 21/48; re-check 37.6 % against 38.5 % | built, measured, kept as option |
| [Re-check hold-down](#re-check-hold-down) | Re-check words held at -30 logit for 60 steps after a put | tir4b (vLLM) | no | lb1 48 rows: median tokens 10-15 % lower, right 19/48 | built, measured, kept as option |
| [Program hints](#program-hints---hint-calc---trust-line) | CoRT's hint opens a python block at tedious arithmetic; a trust line after it | tir4b | no | not counted (the model's own blocks never ran) | built, not measured yet |
| [Prompt hints and few-shot](#prompt-hints-and-few-shot) | Text added to the system turn, after `<think>`, or as GSM8K exemplars | Strata engine bench | no | "marked values are from a calculator" hint: rejected | built, measured, kept as option |
| [Engine token-result bridge](#engine-token-result-bridge) | The executed value is emitted as the answer's own tokens at answer start | Strata engine (xeno/mip-sandbox, not in main) | no | 2-digit + - x: 120/120, 14.0 / 13.1 / 16.4 tokens against 35.4 / 32.9 / 54.8 | engine only |
| [Engine inline execution](#engine-inline-execution) | `A op B =` in generated tokens runs on the GPU executor; the value goes in as one forced draft window | Strata engine (xeno/mip-sandbox, not in main) | no | 5-digit multiplication: tokens -72 %, time -56 % (ABBA); GSM-Hard 200: tokens -22 %, decode time -18 % | engine only |
| [Engine notes: sum, repeat, close](#engine-notes---igc-sum-note---igc-repeat-note---igc-close-repeat) | ` (exact)`, ` (already confirmed, ...)`, a stop on sums, a close on the 3rd repeat | Strata engine | no | Sum note 1: delivered-sum events 13 -> 0 (24 runs) | engine only |
| [Latent output path](#latent-output-path-output-mapper) | A learned mapper adds the result to the head input instead of writing text | Strata engine, diagnostic build | no | functional checks only | cut 2026-11-25 (hidden-state group) |
| [Closed-equation steering (D8) and its policy](#closed-equation-steering-and-the-repeating-decimal-built-2026-11-25-not-wired) | A false closed equation with one fixed number (division algorithm, factor pair, factorization) has one right completion; the policy acts only where the slip changes what follows | tir4b `--closed-equation` (with `--stream-detect`, through the channel) | yes (`stack`) | 144 stored answers: 829 false lines, 2 acts, both values right; no measurement of its own apart from `stack` | in best config |
| [Repeating decimal (I2)](#closed-equation-steering-and-the-repeating-decimal-built-2026-11-25-not-wired) | The pre-period, the repetend and the period of a quotient, in four notations, as a value software computes | tir4b `--repetend` (with `--channel --inline-calc`) | yes (`stack`) | 144 stored answers: 3 acts within the bound; no measurement of its own apart from `stack` | in best config |
| [Two evaluators (I9), `--two-evaluators`](#two-evaluators-i9---two-evaluators-built-2026-11-25-off) | Every value MIP is about to put or steer is computed again by a second evaluator written apart, and used only where the two agree; a disagreement is refused and counted | tir4b + planner + stream readers | no | 25,749 stored puts: lenient refuses 11 (all already refused by the first readers), strict 25; no stored value the two agree on is wrong (sympy) | built, replayed, off (queued) |
| [Token channel](#token-channel---channel) | The engine hands MIP every token; MIP steers the tokens of a value it computes, in the thinking only (`--channel --think-only`) | llama.cpp built with the channel (`mip-channel.patch`) + MIP service | yes (`stack` runs through it on the PC layer) | gates 1-3 pass; every steered value checked right in bed 4 (gate 3); against text puts: see its section | in best config |
| Stack parts with no section on this page yet (master plan I5): `--question-line`, `--question-quote`, `--letter-count`, `--approx-put`, `--long-value`, `--steer-needed` | The question's one computation as `expr = value` at the start of the thinking; the question's own words put back once where the model's copy reads to another value; a string's letter counts; after `pprox`, the value to 10 significant digits; an exact value too long for a step, cut and marked `...`; a value whose first token is already the model's top choice left to the model ([README, best config](../README.md#best-config)) | tir4b (`--channel` for `--steer-needed`) | yes (`stack`) | no measurement of their own apart from `stack` | in best config |
| Soft plans on the stack: `--relation-put`, `--suppress-wrong` ([token channel](#token-channel---channel)) | A value put on a relation line (after `\equiv`, a value word, an echoed `=`); a known-wrong value's tokens lowered at an `=` | tir4b `--channel` | no[^w5] | replay over 144 development answers: 845 soft plans, every value right | built, measured, not in the best config (`stack`)[^w5] |
| [Probabilities with an ask, the soft bias](#probabilities-with-every-ask-and-the-soft-bias-built-2026-11-25-not-in-a-server) | The shim sends the top tokens and their probabilities with an ask; a plan may boost tokens without banning others | llama.cpp shim + service | no | tested against a fake shim and a native harness of the shim's C++ (5 of 5) | built, tested, never built into llama-server; no live result |

## Inline put, General Style

**Trigger.** Every request ends at a `=` token, in thinking and in the answer. The runner reads the text before the `=`
(`inline_found`, [`../tools/igc/tir4b.py`](../tools/igc/tir4b.py) line 302, then `_inline_general` line 322). With `--mathbackend` the
expression comes from `unified_detect.expression_before_with_mathbackend` (roots kept as roots, exact trig and logs, `a^b mod m`, gcd, `C`,
lowest terms); otherwise from `mathexpr.expression_before`. It refuses a symbol, a word, a mixed number, or a root or power that is not
exact.

**What is written.** ` value` as plain text, then decoding resumes. The form is chosen from the notation, never from how often a model
wrote one form in a set (`INLINE_STYLES['general']`, line 241):

| The model wrote | Put | Why it is true under every reading |
|---|---|---|
| an integer result | the integer | it is the value |
| `a/b` that reduces | the reduced fraction | lowest terms |
| an uneven quotient worked as a division (remainder, `÷`, bringing down) | `q rem r` | true as a quotient and as a step |
| an uneven quotient otherwise, `a/b` already in lowest terms | the cut decimal `1.1052...` | cut and marked, never rounded into a false equality |
| a power in a line that works mod m | `V ≡ r` | both the value and the residue |
| a decimal under a root | `\frac{23\sqrt{2}}{2} \approx 16.2635` | exact form with its decimal |
| a cube root or fractional power | the cut decimal | no exact short form exists |

**Flags.** `--inline-calc --mathbackend --inline-plain --inline-style general` (the style is the default).

**Measured** (mip-research#19, H3 section): H3 is 1,526 traces of models and sources no rule was written from (Qwen3-235B-A22B 303,
Gemini s1K-1.1 about 1,000, DeepSeek-R1 s1K-1.1 123, DeepSeek-R1 OpenThoughts science 100), measured once on frozen code `1d573ae3`:

| Measure | 4B dev arms | H1+H2 (dev) | H3 (fresh) |
|---|---|---|---|
| plain-arithmetic `=` put / should put | 96.4 % | 96.0 % | **94.4 %** (30,194 / 31,996) |
| false puts (truth gate) | 0 of 39,253 | 0 of 47,955 | **0 of 41,176** [^h3unchecked] |
| model's next value equals the put | 34,274 / 35,969 | 37,846 / 39,515 | **31,621 / 32,812** |

On the A100 (Qwen3.5-4B bf16, vLLM, T 0.6, 2 samples, full 262,144 context, 162 answers right and finished in all three round-1 arms),
the inline put cut the median tokens to the first right value from 1,068 to 985 (-8 %) and the tokens after it from 5,510 to 5,134
(-7 %); software computed 19,546 of 19,636 `=` (mip-research#19, "Loop round on the A100", part 4). [^generalacc] [^recheckwords]

## `--inline-plain` and the `(exact)` note

**What it does.** Without `--inline-plain`, tir4b writes ` value (exact)`, the engine's form; with it, the value alone.

**Measured** on **4B bf16 · HF transformers · A100** (the probes `tools/igc/probe/htab.py`, `htab2.py`, `htab3.py`; Strata-xeno#298, "Guideline arms at the same points": 42 points from 7 failing items, A100, 3 samples per arm and
point): against a value followed by a bare new line, the ` (exact)` mark raised the re-check word within 300 characters by +24 and +22 points
(41 -> 65 %, 35 -> 57 %), and the sentence `This value is exact and final.` by +27 and +35 points. The model's first word after the mark was
`wait` in 42 of 126 samples, against 12 of 126 without it. The best config therefore writes plain values. [^notemodel]

## `--no-digit-join`

**Trigger.** A plain put whose value ends in a digit. **What is done.** The next request is one token long with every digit-led token at
logit -100; after a trailing `.` only a digit is held (`join_guard`, tir4b line 829, set at line 1017). It never changes a value; it stops
the model running a number on (`-5` then the model's `75` read as `-575`; `8^{34} = ...` followed by zeros without end).

**Measured** (mip-research#19, "Rerun of the wrong rows", **4B bf16 · vLLM · A100**, 52 rows x 2 samples): a digit written straight after a put,
against puts whose value ends in a digit: General 92 of 21,398 -> **0 of 17,485**; Qwen profile 234 of 35,319 -> **0 of 15,282**. [^joinsheld]

## Echo guard

**Trigger.** The 3rd value in a row for the same normalized expression, each within 64 model tokens of the last (`ECHO_RUN = 3`,
`ECHO_GAP = 64`, tir4b lines 89-91; `echoing()` line 1107). **What is done.** No put; the model writes the value itself. It never calls
the loop handler, so a repeated small expression (`2^2`, `180-45`) in a long derivation is not treated as a loop.

**Measured** (mip-research#13, fix `4dc5e546`): replayed on the 48 stored `inlineclose` traces, an echo occurs in 7 of 48 answers;
`livebench-652451e2` has 100 of them on `-1/2`. The record field `echo_skips` counts them. [^echo41]

The engine has a different rule for the same situation: the 3rd sight of an expression in thinking closes the thinking (see
[Engine notes](#engine-notes---igc-sum-note---igc-repeat-note---igc-close-repeat)).

## Refusals

A refusal never writes a wrong value; it only leaves the `=` to the model. In tir4b (`_meant_otherwise`, line 676, plus the reader's own
refusals) there is no put on: a decomposition (`601 = 560 + 41`), an operand of words (`cube root of`, `half of 68 + 10`, mip-research#4),
a count bracket (`18 girls (12+6)`), a borrow in a column (`0-9 = 1`), a lone number (`m=4,512=8*64`), nothing new, a congruence with no
modulus, a redefined operator, coins, the tail of a longer expression (`C(9, 3) + gcd(15, 25)`), bare `C(` / `P(` (point names; only
`\binom`, `comb(`, `perm(` count, mip-research#14), and a function the text defined itself (mip-research#18 audit). Question-shaped ops
(`disphenoid_inradius`, the n-gon rectangle patterns) were taken off the inline path (mip-research#14, `4dc5e546`).

**A decimal glued after what ends an operand** (2026-11-28): a number written with no digit before its point (`.5`) is read only where
an operand may begin (`x = .5`, `3 \cdot .5`, `-.5`, `|.5 - 1|`). Right after a digit, a closing bracket, brace or bar, `\rfloor`, `\rceil`,
a factorial's `!` or a degree sign, with or without a space, `X.5` has no single reading (`(2+3).5`, `10^{-5}.71`, `\sqrt{2}.5`,
`90^\circ.5`), so every value reader refuses it: the `=` reader and inline calc, `--approx-put`, the exact bridge, the closed-relation
reader's evaluation (one shared rule, `mathexpr.point_after_operand`, also in the start scans so no shorter tail such as `.5 + 1` is
read) and the second evaluator (its own copy). Before it, the approx reader put 7.1 x 10^-6 on `10^{-5}.71` and 2.5 on `(2+3).5`, and
the `=` reader read `(2+3).5 =` as 2.5; seen only in a CPU replay (bed 4, `dm_div_big-2783#0`), 0 of 74,552 stored live value events
(`tools/test_igc_glued_point.py`; [bed 4 plan](plans/2026-11-27-per-arm-bed-plan.md) section 11).

The engine's parser refuses after any of 1,010 pack tokens that tie the next number to something earlier (`igc_binding_tokens.hpp`,
generated by [`../tools/igc/binding_tokens.py`](../tools/igc/binding_tokens.py)), a `(` against a word, a letter next to a number, and
unary minus (Strata-xeno#276, "Ladder rung 1"). Detection detail is on the detect page.

**Measured** (mip-research#19, bug gate on `1d573ae3`): sim_replay over every stored trace, 32 of 32 runs exit 0; truth gate 0 false puts
in the seven 4B arms (0 of 39,264), H1+H2 (0 of 48,158) and H3 (0 of 41,176).

## Model profiles

**What a profile is.** A layer on the General Style that only picks among the true forms the General Style already has at a decision point
(`true_forms`, tir4b line 268; `INLINE_STYLES['qwen']`). It never writes a value of its own, and the truth gate applies to it as to General.
Per family, not per model; a rule is written from a tune half of the family's traces (split by question id) and kept only if it also
gains on the check half and on another family member (mip-research#19, "Model profiles, the new approach").

**The Qwen profile** (`--inline-style qwen`, commits `340fa5ef`, `52fa92ac`). `pick_forms.py`'s fixed rule (at least 20 points per key; a
form replaces General only at more than 2 points higher agreement) picked one change: `a/b` already in lowest terms gets no cut decimal.

| Set | points | General agreement | profile agreement | net tokens General -> profile |
|---|---|---|---|---|
| tune (4B) | 5,936 | 77.0 % | 81.8 % | +4,379 -> +7,635 |
| check (4B, held out) | 6,905 | 82.9 % | **87.1 %** | +7,728 -> **+10,801** |
| Qwen3-235B (held out) | 3,797 | 70.4 % | **73.1 %** | -3,439 -> **-2,235** |

**Live** (A100, Qwen3.5-4B bf16, vLLM, T 0.6, 2 samples, seed 1, 262,144 context, 120 fresh rows: 80 DeepMind + 40 MATH-500 level 5):
the rows any arm got wrong (52 rows, 104 answers), rerun with `--no-digit-join --guard-progress`: Qwen profile **67 -> 79**, General 61 -> 73,
control 73 -> 71; loops (`stuck`) Qwen 32 -> 22, General 43 -> 29, control 31 -> 30 (mip-research#19, "Rerun of the wrong rows"). [^profilepair]

**Where it lives / what it takes.** `tir4b.py --inline-style qwen` with the General flags; nothing else. [^oldprofiles] [^cutdecimal]

## Arithmetic mode

For questions where the whole question is a calculation, with thinking off. Three steps:

| Step | Flag | What software does |
|---|---|---|
| Whole step | `--whole-hint --whole-plain` | Opens the reply with `WHOLE_HINT_PLAIN` (tir4b line 68): one plain expression in the question's order; the value is computed exactly (sign and uneven quotient included) and ends its line |
| Question's computation | `--question-value` | [`../tools/igc/question_read.py`](../tools/igc/question_read.py) reads the computation from the question (symbols or words: `less than`, `take away`, `product of`); the whole value given is the question's, catching an operand the model copied wrong |
| Hand-off | `--hand-off` | A line that only restates software's value (`= v`, or a 30+ place expansion) is cut and the model is led to `So the final answer is \boxed{`; when the model restates the value exactly, its answer is closed with that value; an exact fraction closes with the fraction |

**Measured** (Strata-xeno#298, pc4-pc9): DeepMind arithmetic 160 rows, **4B bf16 GGUF · llama.cpp · 5060 Ti** (Qwen3.5-4B base, llama-server), greedy, thinking off:

| Arm | right / 160 | tokens vs base |
|---|---|---|
| base | 120 (118 by the run's rule) | 1.00 |
| `--whole-plain` | 138 | 0.11 |
| + hand-off close (pc8) | 151 | 0.05 |
| **+ fraction close + question value (pc9)** | **157** (156 by the run's rule) | **0.05** |

Base and pc9 scored again by the exact scorer (2026-11-25, [ERRATA](ERRATA.md) MR-42: the run's rule scored 3 boxes holding the gold wrong; pc9 against base +38, -1); the other rows are the run's rule, their records not on record here. pc9 against pc8: +5, lost 0. The question reader matched gold's exact value on 160 of 160 rows offline and fired on all 4 copy-error rows
in pc9. [^arithtuned] [^arithscope]

**What it takes.** `tir4b.py run ... --no-think --greedy --inline-calc --inline-plain --whole-hint --whole-plain --question-value --hand-off`.

## `--exact-answer`

> **Withdrawn as a model fix (2026-11-11; [ERRATA](ERRATA.md) MR-35 to MR-37).** `--exact-answer` writes the answer for the model: at the answer-close cue the value is software's (the model wrote none), and at the end it rewrites the model's last box with the question's exact value. A right answer it makes is software's, not the model's (the reasoning and its loops are unchanged), and it contradicts "software computes, the model decides". Tool-augmented evaluation work makes the same point: final-answer accuracy cannot tell the tool's share from the model's (TIDE-Bench; arXiv 2510.02837). Replaced by `--question-quote` and `--answer-rewind` ([failures](failures.md), P1-P5). The text below is the history of the flag.

**Why.** Round 9's General arm (**4B NVFP4 W4A8 · llama.cpp · PC layer**) lost `dm_div_big` answers to the form, not the value. The model
wrote the exact fraction and then boxed something else on purpose: `-73388/36903 \approx -1.9886`, then `I will provide the decimal
value rounded to 4 decimal places`, `\boxed{-1.9886}` (1395#0); `I will provide the integer quotient`, `\boxed{-10710884}` (4138#0).
Telling it the value did not change the choice: `--loop-value` was adopted on 0 of 2 division rows (A100), and the class-C settle line
with the close was right on 6 of 15 `div_big` loops against 7 for the close alone (settle probes). So software writes the box instead
of telling the model. The pattern is not the 4B's alone: any model asked for "a single number" can choose a decimal over the exact
value (the developer, 2026-11-10: a pattern that can occur is fixed). The bench's own suffix, `Give the final answer as a single number`
(`scripts/a100/frozen_rows.py`), is what 4138#1 quotes; it is left as is, so rounds stay comparable.

**What it does** (`tir4b.py`, `exact_value`, `exact_box`, `close_answer`). Only where
[`question_read.read_exact`](../tools/igc/question_read.py) reads the whole question as one computation (a fullmatch of the question's
first line: any word left, such as `Round to 2 places`, and it reads nothing). Since 2026-11-10 that includes square roots
(`Simplify (...)**2.` read as `884016 - 103680\sqrt{3}`), checked against gold on 84 of 84 rows read
([detection](detect.md#question-reader-catch-point-1)):

1. **At the answer-close cue:** the value after the cue is the question's exact value, and the answer ends there (the developer chose
   this over a form-only cue, 2026-11-10: the question *is* the computation, so its value is the answer, as in arithmetic mode's
   hand-off).
2. **At the answer's end:** when the answer's last box does not hold the question's exact value, the box gets it. The event's `held`
   says what the box held: a *shortening* (the value rounded or cut at the places the box shows, `-1.9886`, `-2`, `0`,
   `10710884.384615...`, or the model's own digits drifting after the first four significant ones, `0.00456226` for `0.0045623759...`)
   or *other value*. A box that already holds the exact value, in any spelling read (`-\frac{73388}{36903}`, `-70,468`), is left alone.
   - *Widened 2026-11-10,* after every wrong General answer of round 9 was read ([plan](plans/2026-11-10-round9-fixes.md)): the first
     version left a different value, a lost sign and every integer value to the model. `dm_mul_div_longer-1505#0` then stayed wrong: the
     model took `(-25)/X*1/(-4)` as `-25/(X/(-4))` and boxed `-12.375`, while `question_read` read the gold `-198`. The rule is the
     developer's: when the question is the computation, its value is the answer.

**Replay on round 9** (`results/exact-answer-r9/replay_exact.py`, rule-scored; stored text, so what the model would write after a live
rewrite is not shown): General, 18 acts. 6 on answers already right (the box unchanged in value), **12 wrong -> right, 0 right -> wrong**:
cue 9 (5070 x2 and 2783#0 a decimal or `0`; 4138#1 and 9977#0 a lost sign; 9951#0 `4694/15` and 9991#1 `-136/3`, wrong values; 9991
x2 two values offered), box 3 (1395 x2, 4138#0). Control: 0 acts (its loops end `stuck`, with no box and no cue). A form-only cue
would have made 6 of the 12. With the widened box rule: 19 acts, **13 wrong -> right** (1505#0 added), 0 right -> wrong. With surd questions read too: 24 acts, **16 wrong -> right** (`simplify_surd` 3480 x2, 9937#0 added), 0 right -> wrong.

**Targeted live run** (2026-11-11, `scripts/pc/pc_target.sh`, code `6c9331e`, round 9's General flags + `--exact-answer`, the 11 rows the replay moved x 2 seeds; `div_big` on the 5060 Ti, the rest on the 4070 SUPER; [#19](https://github.com/xenodeve/mip-research/issues/19#issuecomment-6784674896)): **22 of 22 right** by the rule (API reader 21 same, 1 hedged: `div_big-1395#1` doubts between decimal and fraction, then the cue boxes `-73388/36903`), against 7 of 22 for round 9's stored answers of the same rows and seeds. 13 acts, all 13 values right: 11 at the answer-close cue, 2 on the box (1505#0 `-33` -> `-198`, 1395#0 `-1.98861...` -> `-73388/36903`). All 9 `div_big` answers wrong in round 9 are right, each with an act. 4 other answers moved wrong -> right with no act (9951#0, 9991#1, `simplify_surd-3480` x2): another sample path, not the flag (llama.cpp does not repeat its text, so this is not a paired run). The loops run as long as before (2783#0 70,772 tokens): the flag sets the closing value, not the loop's length.

**Status:** withdrawn as a model fix; the paired live rows and the round on frozen10 with `--exact-answer` that were listed here are cancelled (ERRATA MR-35 to MR-37). The frozen10 run is `--verified-close` (master plan T1). Since the developer's ruling of 2026-11-26 ("What software can do at once, software does", `AGENTS.md`), software writing the final answer is no longer a restriction, only a class ("written by software"); the flag stays off and in no arm, and software answering a fixed computation at once is `--system-route`, which bed 4 did not adopt (`final` against `stack`: 0 / 0 on W4b's rows, no room).

## `--check-hand`

**Trigger.** Every ended line in thinking and in the answer (`check_line`, tir4b line 1338). `mathexpr.wrong_relations` reads every
relation on the line (`=` chains, `\approx`, arrows, congruences); a hand value that differs from the exact one gets a correction line.
Whole-number work written with `=` is exact; `\approx` keeps a slack for the places written.

**Measured.** DeepMind 160 (**4B bf16 · vLLM · L4**, thinking off): 116 right against base 121 at 0.99x tokens; it corrected 22 hand values on 17
rows, mostly right, but the model redid the work by hand after each correction (mip-research#12). On H3 its corrections fell from 432 to 303 after two rounds of misread fixes (mip-research#20). [^checkhand]

**What it takes.** `--check-hand` on any tir4b arm. Not in the best config.

## Soft logit override

**What it does** (`--logit-value 8`, tir4b `start_plan` line 863). At an `=` whose expression is read, nothing is put as text; the value's
tokens are asked one at a time with `logit_bias {token: +8}`, so the model writes the value itself.

**Measured** (Strata-xeno#298): Qwen3.5-4B bf16, thinking on, T 0.6, seed 2, 48 `lb1-rows` (LiveBench + AIME/SMC), vLLM on an A100 40 GB:
19/48 right against ctrl 21/48; re-check word within 300 characters after a computation 37.6 % against 38.5 %; the whole value was written
in 2,895 of 3,439 cases (84 %). Forcing a value's tokens through the sampler and inserting them as text gave the same 48-token greedy
continuation at 25 of 30 points, the same rate as two identical insertions (bf16 noise). [^logit]

## Token channel (`--channel`)

**What it does** ([design](plans/2026-11-12-mip-token-channel-design.md)). A shim in llama.cpp (a sampler at the head of the chain,
[`../third_party/llama.cpp/mip-channel.patch`](../third_party/llama.cpp/mip-channel.patch) on `1deefcca3`, `MIP_CHANNEL=host:port`)
streams every token of a request to MIP's service (`../tools/igc/mip_channel.py`). At an `=` in the thinking whose expression MIP
computes, the next tokens are masked to those that can still spell ` <value>`, in any tokenization the vocabulary has
(`../tools/igc/token_trie.py`); the model picks among them, and nothing is inserted and no request stops. A question that is one fixed
computation gets `<expr> = <value>` steered at the start of the thinking (answers counted apart). With `--think-only`, nothing is steered
or put in the final answer. tir4b registers each request (`mip_id`) and the service plans from tir4b's own readers, so what is steered
is what a text put would have put.

**Gates** (4B NVFP4 W4A8 · llama.cpp · RTX 5060 Ti, 2026-11-12): the patched server with no `mip_id` gives the stock build's tokens, 6 / 6;
replaying round 9's traces, the service plans 29,645 of 29,645 puts with the same text, 0 different; every steered value checked again
independently (`../scripts/pc/gate3_values.py`: exact arithmetic, `q rem r` by its meaning, cut decimals, surds by sympy) is right.

**On development rows** (same build; 10 DeepMind rows, 2 each of `div_big`, `mixed_longer`, `mul_div_longer`, `simplify_surd`,
`swr_p_sequence`, x 2 seeds, T 0.6, full context; both arms `--think-only` on the same patched binary): rule and API reader agree on
every answer, 20 / 20 for text puts and 19 / 20 through the channel. 2,911 values were planned and all are right: 2,910 written as
steered, 1 not (the shim missed 4 of 7,944 asks at its 50 ms wait). The one pair where only one arm is right is path noise: the two
texts part at character 172, before the first steered value, and the slip is in the final answer, which nothing steers. The
fixed-question line was steered on all 12 answers whose question has a rational value, all right in both arms. Records:
[`../results/token-channel/dev2/`](../results/token-channel/dev2/). On 16 rows round 9's General arm missed (x 2 seeds, MATH-500 level 5
and DeepMind), 5,699 values were steered: 5,696 right, 2 wrong (`171 / 2221234 * 10^5` steered as 171/222123400000 and `171/2.221234 * 10^-6` as
85500000000000/1110617, both in `div_big-2783` on answers that finished right, read 2026-11-25; the evaluator that put them read
`x 10^k` after a division as one scientific number, ERRATA MR-39, MR-40), and one, `\sin(45)` read in degrees from its text, true
only in that unit; 34 sat in looping text the loop close later cut and are counted apart. Records:
[`../results/token-channel/miss1/`](../results/token-channel/miss1/). [^channel]

**Round 10, short run** (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, both cards, 2026-11-13; 19 development rows picked for reach x 2 seeds;
[round 10](plans/2026-11-13-round10.md#short-run-result-2026-11-13-4b-nvfp4-w4a8--llamacppmip--pc-layer-both-cards)): round 9's General
(A) against the round 9 fixes put as text (B) and steered through the channel (CH), nothing inserted under the channel. API reader
27 / 35 / 36 of 38 (rule 25 / 34 / 34, MR-51); pairs A vs CH 9 / 0 (p = 0.002), A vs B 10 / 2 (p = 0.019); on the 18 pairs the question line does not reach, no
difference beyond noise (A vs CH 2 / 0, A vs B 3 / 2). 5,789 values steered, none wrong (gate 3). An exact value too long to be a step
(`1.01^{30} =`) is put cut to 10 significant digits with `...` under its own flag, `--long-value` (off in A, so A is round 9's General).

**Beyond `=`: soft plans** (2026-11-23; [design, Phases 2-4](plans/2026-11-12-mip-token-channel-design.md#phases-2-4-2026-11-23-built-replayed-smoke-tested)).
`--relation-put` steers the residue after `\equiv` (modulo the one modulus named nearby) and the `=` reader's own value after a value
word (`is`, `equals`, `gives`) that follows an expression; `--suppress-wrong` steers the value at an `=` the echo guard leaves to the
model. All three are soft: before the value's first character only the tokens that start another number are banned, so the model may
still write a word there (`is incorrect`), and a number it writes is software's value. Arrows are not read (no equality: a quotient
digit, a borrow, a consequence). Replay over 144 development answers: 845 soft plans, every value right; what each would have changed
was read. Live (Colab L4): see the design page. Neither is in the best config, which stays `stack`.[^w5]

[^w5]: หมายเหตุ: not a result. On the bed 4 arm half (W5: 168 unseen `div_big` questions x 2 = 336 pairs against a paired `stack`;
    4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti), `--closing-line` and `--relation-put` each led `stack`: reader +14 / -3
    (p 0.006) and +14 / -5 (p 0.032), rule +13 / -2 and +13 / -5, tokens x1.05 and x1.04 (the same within noise). The two together,
    as one candidate (`stack` + `--closing-line` + `--relation-put`), were read once on 84 new final-half `div_big` questions x 2 and
    were not confirmed (rule +6 / -6, reader +5 / -5), and were not stopped on fresh-1201 (100 / 100 both); neither flag is in the
    best config, which stays `stack` (record `results/bed4/confirm-1201/confirm-read.json`; [benchmarks](benchmarks.md#bed-4-each-mechanism-at-its-point-and-the-best-config-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-11-2930)).
    Measured beside them, not shown: `--suppress-wrong` (reader +12 / -6, not stopped) with 22 % more tokens (x1.22).
[^channel]: หมายเหตุ: 20 answers on development rows find bugs; they do not measure, and A was right on all 20, so a gain could not show.
    Tokens: 259,505 through the channel against 291,156; on the 12 answers with a fixed-question line 108,060 against 163,068 (median
    7,661 against 11,031, shorter on 8 of 12), on the other 8 151,445 against 128,088 (one 81,566-token answer; median 9,857 against
    13,430, shorter on 6 of 8). Too few to read. The first run on the same rows (`../results/token-channel/dev1/`, commit `753b61d`,
    before the character trie and the request-base fix) missed 73 of 5,544 asks and had the same answer wrong in both arms.
    On the missed rows (`miss1`, development rows, 32 answers an arm) the channel shows no gain beyond noise: API reader 21 / 32
    through the channel against 19 / 32 (pairs right in one arm only 7 to 5, one-sided sign test p = 0.39), rule 18 / 32 against 19 / 32
    (7 to 8); the exact scorer (2026-11-25, ERRATA MR-43) gives 17 against 19 (6 to 8) with the 2026-11-11 decimal rule, 17 against 15 (7 to 5) without it. Eight of the reader's 12 such pairs part before the first steered value. The other 4, all the channel's, part at
    character 0 on answers that start with the fixed-question line, which the text arm does not have, so they do not separate the
    question line from the channel. Details: [design, Phase 1 results](plans/2026-11-12-mip-token-channel-design.md#phase-1-results-2026-11-12-4b-nvfp4-w4a8--llamacpp--rtx-5060-ti).

## The working after the question line (`--question-work`)

**Status: built, off in every arm; replay gate passed; live development run 2026-11-15: 0 right -> wrong, 2 wrong -> right (p 0.25, noise)**
([round 10 plan](plans/2026-11-13-round10.md#the-working-after-the-question-line---question-work-2026-11-14-the-developer-send-the-model-the-detailed-working)).
After the question line `expr = value`, software puts the working: every operation in evaluation order as `a op b = c`, and for an
integer division whose value is a fraction `gcd(a, b) = g`, the reduced terms and, for the whole expression's division, the quotient
with its remainder (`19*551216 + 1 = 10473105`). Equations only, put as text (`tools/igc/question_work.py`, Python reference; not
under `--channel`). A single operation with nothing to reduce gets no working (it would be the line again).

- **Gate 3** (sympy): 781 lines of 52 fixed-computation questions in the PC layer's row files, 781 right, 0 wrong.
- **Replay** through tir4b's Rollout on round 10's 20 stored B answers of the rows the line reaches (the start put given, the model's
  stored text after it): B and B + `--question-work` follow the same 156,854 of 165,893 tokens and stop at the same places; the only
  extra event is the working itself (no loop, shape, echo or quote detector fires on its lines), `vllm_refused` 0
  (`results/round10/question-work-replay.txt`).
- **Agreement** on control answers only (the plain model, nothing put; 29 questions, 126 answers): the model writes 221 of the
  working's 339 `a op b` steps as steps of its own; the ones it does not are mostly the reduction steps (`20 / 2`). Where it writes
  the working's value, it spells it the working's way 2,282 times and another way 372 (a fraction for the working's terminating
  decimal: `-1/8` for `-0.125` 79, `1/2` for `0.5` 49): MIP's General spelling (`spelled`) writes a terminating decimal
  (`results/round10/question-work-sim.txt`).
- **Live development run** (2026-11-15, 4B NVFP4 W4A8 · llama.cpp · PC layer, the 10 round 10 rows the line reaches x 2 seeds, both
  arms on one card; `results/round10/question-close-live-5060.txt`, `-4070.txt`): the working's 214 lines right, 0 wrong (gate 3).
  B + working against B: 5060 Ti 9 against 7 right (2 only B + working, 0 only B), 125,953 tokens against 123,624; 4070 SUPER 10
  and 10, 41,468 against 72,700. Rule score only: the API reader refused every call (HTTP 403, the provider's account). These rows
  shaped the working's reduction lines, so it is not a measurement.

## Closing the thinking after the question line (`--question-close`)

**Status: off; failed its pass rule on 2026-11-15** (0 right -> wrong and fewer tokens in all, AGENTS.md). After the question line
(and the working, under `--question-work`), `--question-close` puts `</think>` so the model writes its final answer at once
(developer, 2026-11-15: the answer is already right, no need to think on). Only a question read as one fixed computation with no
requested form. Replay gate: 20 of 20 closed at the start, 0 refused (`results/round10/question-close-replay.txt`).

- **Live** (same run as above, B against B + close): 20 of 20 closed. 5060 Ti 7 and 7 right (`9991#1` only the close, `1395#0` only
  B), 119,176 tokens against 123,624; 4070 SUPER 8 against 10 (`2783#0` and `#1` only B), 35,912 against 72,700. 3 right -> wrong.
- **Why:** the work the thinking did moves into the final answer, where MIP does not steer. `1395#0` spent 38,080 tokens there on long
  division, its quotient digits looping, and boxed `-1.98865` (rounded); `2783` divided by hand in both seeds and boxed a rounded
  decimal; `mixed_longer-926#0` trial-divided 33869 for 35,847 tokens before boxing 120 (failures P17). The boxed value matched the
  put value in 15 of 20; the other 5 boxed a decimal of the put fraction.

## Values in the final answer (arm BA: B without `--think-only`, 2026-11-15)

**Withdrawn 2026-11-29** (the developer: the latest rulings stand, `AGENTS.md`): nothing is steered after `</think>`; the channel's planner and shim no longer act in the final answer, whatever `--think-only` says. Text puts in the answer (`Rollout.value_phases`) are as before the merge: every arm of record runs `--think-only`. The record below stays as history.

**Status: built (the box guard), off; read on stored text only.** The developer, 2026-11-15: in a question that needs reasoning the
model uses software as a calculator anywhere in its decoding, the final answer included; the box stays the model's. The guard
(`tir4b._in_box`): no inline or approximate value is put or steered inside an open `\boxed{`, in any phase (tests in
`tools/test_igc_tir4b.py`).

- **Scan** (`scripts/pc/answer_values_scan.py`, `results/round10/answer-values-scan.txt`): every `=` and `\approx` of the final
  answers of the 2026-11-15 live run's 60 stored answers (B, BW, BC; 4B NVFP4 W4A8 · llama.cpp · PC layer), each read on the
  model's own text (what follows a put is not shown). 4,744 places would get a value, all right by gate 3; 0 inside a box, 0 on
  the line before one. The model's next value: the same 2,056; its own shortening (cut or rounded at the places it writes,
  `374.4` for 2621/7) 2,099; a step the value skips 245; unread 163; the same value in another spelling 5; another value 176 on 9
  distinct questions. Read one by one, the 176 are slips software would fix (`73388/36903 = 1.9886517` for 1.98867301, 17 times
  in `div_big-1395`; `1470 \times 411 = 604023`; `418157112 \div 5934 = 70476`; `209/19 = 10 rem 19`) and forms the model writes
  for the same value (`551216 + 1/19`, `2 - 418/36903`, a step of a fraction). Most places (2,772) are on wrong answers, in long
  hand divisions after `</think>`.
- **A gap it shows:** a long value is put cut (`73388 / 36903 = 1.9886...`, `--long-value`): the model's wrong `1.9886517` agrees
  with its 4 places, so the cut put cannot correct a slip past them.
- **Replay** (`scripts/pc/answer_values_replay.py`, `results/round10/answer-values-replay.txt`): it stops at the first put the
  stored text does not hold, so it followed 17,448 of 231,610 final-answer tokens and reached the end of 2 answers; it shows where
  BA would first act, not what the model would box after it.

## Steering among the model's candidates (arm CS, 2026-11-15)

**Changed 2026-11-29** (the developer: the latest rulings stand): `--steer-box` is removed (nothing is steered after `</think>`); a force plan keeps every token of the value as before the two kinds were recorded, and only records whether a candidate of the model's was among them; a raise plan (`--steer-close`'s offer) keeps only the model's candidates. The run below used the earlier shim.

**Status: built, off; one preliminary run, which fails the pass rule.** The developer, 2026-11-15: two kinds of steering, raising a
candidate the model has, or inserting one it lacks and forcing it; choosing among the model's own candidates is the model's stream,
in the box too. The shim (`third_party/llama.cpp/mip-channel.patch`) finds the candidates the request's sampler could pick (top-k 20,
then top-p 0.95 on their softmax, as llama.cpp's chain does before the temperature). It keeps only those that spell the plan. A value
plan with no such candidate inserts and forces it. A raise plan with none is dropped. Every step is reported. Arm CS is B without
`--think-only`, through the channel (values in the thinking and the final answer), with `--steer-close` (after the fixed-question
line, `</think>` raised at a line end when it is a candidate) and `--steer-box` (the exact value's spellings raised at `\boxed`).

- **Preliminary run** (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, the 10 round 10 rows the question line reaches x 2 seeds, B and CS
  on one card per half; `results/round10/steer-prelim-5060.txt`, `-4070.txt`): B 16 / 20, CS 15 / 20; right -> wrong 2
  (`div_big-2783#1`, `9991#1`), wrong -> right 1 (`1395#0`); tokens 187,524 against 245,369. Rule score only (the API reader
  refused every call). Steered values: gate 3 every one right; 32,436 steps raised, 605 forced (1.8 %).
- **The close:** offered at 7,841 line ends; the shim raised it at 4 (`9977#1` 208 tokens after the line, `mul_div_longer-928#0`
  10,944, `#1` 7,925, `mixed_longer-9951#0` 12,681); 1 more (`1505#1`, at a request's end) went unrecorded, and 2 counted at first
  were the driver's loop close (fixed: an offer is not carried across requests). `</think>` is rarely among the model's candidates.
  **The box:** offered 135 times, taken 16; 119 declined, where the model's candidates spelled a
  decimal.
- **Why the 5 wrong CS answers are wrong:** none from a value; all 5 box a decimal of the exact value, or both forms (`9991#1`:
  `\boxed{-551216.0526...}` or `\boxed{-10473105/19}`: two values on the last box line are a hedge and score no answer, round 9's
  rule). Read one by one: 3 loop on the form ("I'll provide the
  fraction. / Wait, I'll provide the decimal.", reading the question's own `Give the final answer as a single number` as asking for
  a decimal: `1395#1`, `2783#1`, `9991#1`); `2783#0` loops on a long division and `9991#0` on whether 62838630 divides by 114, and the
  answer close then gets a decimal. B's 4 wrong answers: 3 box a decimal, `9991#0` the same divisibility loop with a box left open.
  A raise does not reach a decided form: at the box the model's candidates were the decimal's (119 of 135 offers declined).
- **Noise:** B against B of the earlier run (same rows, seeds and cards) parts on 3 pairs, 2 right -> wrong and 1 wrong -> right,
  the same as CS against B and close to BC's 3 / 1. At 20 pairs "0 right -> wrong" does not tell an arm from noise.
- **Gate 3's `TEXT DIFFERS`** (391 on the 4070, 4 on the 5060), read: 383 are values in text the answer close or rewind then cut
  (their place is past the stored text), 10 the box offer checked without its brace, 2 the answer close's own text; none is a
  steered value the model wrote otherwise.
- **Found and fixed in it:** a cut decimal of a value under 0.001 showed no digit (`171/2221234 = 0.0000...`); it now shows 4
  significant digits (in every stored PC-layer run this changes one question's puts: `div_big-2783`, 448 puts in 8 runs). The box offer missed a `\boxed` the answer close put; it now follows it.

## Closed-equation steering and the repeating decimal (built 2026-11-25, not wired)

Two readers of the stream built so a plan can steer a value at a line start or mid-line, where the `=` reader does not reach (the channel
gap audit, [`plans/2026-11-25-channel-gap-audit.md`](plans/2026-11-25-channel-gap-audit.md), gap 2). **Status (2026-12-01): wired as `--closed-equation` and `--repetend`, both in the best config `stack` (bed 4); no measurement of either apart from `stack`.** (Built 2026-11-25, first tested on generated cases and stored answers.) The
development rows (144 answers, **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**) were used to find bugs, never to set a rule.

- **Closed equation (D8)** (`tools/igc/closed_equation.py`; generated cases `tools/igc/reader_cases.py`; policy test
  `tools/test_closed_equation_policy.py`): the division algorithm (`N = d x q + r`, `0 <= r < d`), a factor pair and a full
  factorization, read from one finished line as true, false or unknown under every reading; an unasserted line (`?`, a hypothesis word, a
  rejection) is unknown. Policy (the developer, 2026-11-25): a trial division is read as asserted when its word agrees with the remainder
  written (`No` beside a nonzero remainder, `Yes` beside zero); every false line is counted, and acted on only where the slip changes what
  follows (a remainder wrong across zero, a factor pair, a factorization). On the 144 stored answers: 829 false lines, 827 counted only,
  **2 acts**, both values right (`2160 = 2^5 x 3^3 x 5` -> `2^4`; `230104 = 16 x 28763` -> `8`, on an answer that finished wrong).
  Generated cases: 0 failures in 3 seeds x 1,000 rounds. Plan items D8, D2.
- **Repeating decimal (I2)** (`tools/igc/repeating_decimal.py`): the pre-period, the repetend and the period exactly (checked against
  `numbers.repeating_decimal` for q < 300), four notations, the digits to come and where the repetend closes; nothing is offered past a
  period of 60. `scripts/reader_sim.py` over the 144 answers: 3 acts within the bound. The loop it answers is a long division written
  digit by digit in the final answer.

## Probabilities with every ask and the soft bias (built 2026-11-25, not in a server)

**Status: built, tested against a fake shim and a native harness of the shim's C++ (`third_party/llama.cpp/shim-harness.cpp`,
`tools/test_mip_shim_harness.py`, 5 of 5), never built into llama-server; no live result.** Source: commit `5733a49`,
`third_party/llama.cpp/README.md`, `tools/igc/mip_channel.py`.

- **S1, probabilities with every ask:** the shim's `open` carries `probs` (the top k, default 8); at the sample a plan is awaited for it
  first sends `dist` (softmax over the raw logits). The service holds a plan to its `dist` (`Planner.on_dist` may keep, replace or
  withhold it) and records `dist_rank`, `dist_p`, `dist_p_allowed`, `dist_top` on the event. A shim that declares nothing gets today's wire.
- **S4, a soft bias:** a plan may carry `bias` per step and `dag_bias` (a boost, no ban); the service refuses them to a shim whose
  `caps` do not name them. The plan's first experiment (force against `--logit-value` +8 at the same positions) is not run.
- **S5, rolling a slot back:** in the protocol and refused by the service. Blocked: a sampler cannot reach the slot's tokens, and the 4B
  is a hybrid model whose state cannot have a suffix removed. The smallest server hook is in `third_party/llama.cpp/README.md`.
- A crash of the shim at a normal server exit (a static's destructor on a joinable thread, `0xC0000409`) was fixed: the connection is
  never destroyed.

## Two evaluators (I9, `--two-evaluators`, built 2026-11-25, off)

**What it does.** Every value MIP is about to put or steer is computed again by a second evaluator written apart from the readers
([`../tools/igc/second_eval.py`](../tools/igc/second_eval.py): standard library only, it imports no code of `mathexpr` or `exactexpr`)
and is used only where the two agree. Its reading is strict: `^` binds tightest (right to left), then the sign, then `*` and `/`
strictly left to right (`a / b \times 10^k` is (a/b) x 10^k), then `+` and `-`; it also reads `\binom`, `C(n, k)`, `P(n, k)`, `\gcd`,
`\operatorname{lcm}`, `X \pmod{m}`, `a mod m` where a and m are each one unit (`-647 mod 7` = 4), a congruence with its modulus,
surds exactly (roots kept as roots, equality never by a float; since 2026-11-26, [compute](compute.md#second-evaluator-i9-what-it-reads)),
and `\sin`, `\cos`, `\tan`, `\cot` in radians unless the angle carries a degree sign. What has two readings or is outside it is "not read", never a guess: an implicit product after a
division, a factorial after a power, `n!!` (double factorial or (n!)!), `\pi(n)` (a product or the prime-counting function), an integer
before `\frac{p}{q}` (a mixed number or a product), `\left(\frac{p}{q}\right)` with q odd >= 3 (a fraction or the Legendre symbol), `%`,
`e` notation, `a + b mod m`, a letter. A comma after a decimal point is never a group separator (`0.51,234` is two numbers).

**Two policies, both off by default.** `--two-evaluators` (lenient): a value is refused only where the two evaluators give different
values. `--two-evaluators strict`: a value is also refused where the second evaluator does not read the notation. A refusal is counted
under the mechanism (`report.json` `detectors`: `declined: two evaluators differ`, `declined: second evaluator does not read it
(strict)`) and recorded as an event `two evaluators refused`. With the flag off nothing is read: against `cuda-mathbackend` 816ecd2 the
stream detectors' and the readers' replays are byte-identical, and the planner's differs in one line, the `\sin(45)` plan below.

**Where it guards.** The `=` reader (text put and channel plan, and through it the relation word put), `--approx-put` (the value must
be within half a unit of the 10th significant digit), `--question-value` (the question's value against the question's expression),
the fixed-question line and `--closing-line` (both read through `fixed_line`), `--relation-put`'s `\equiv` residue,
`--suppress-wrong`'s soft value, `--closed-equation` (the corrected unit must be a true equation; checked where the step back is
found, before any cut), `--algorithm-track`'s fact and step number (`N = d q + r`, 0 <= r < d), and `--factor-fact` under the
channel. Not guarded: the repeating notations `--repetend` adds to a guarded value (the second evaluator does not read `\overline`),
the text-mode-only puts outside the General Style arms (the text-mode question line, `--loop-value`, `--whole-hint`'s line,
`--check-hand`, `--hand-off`, `--logit-value`), and the withdrawn `--exact-answer` / test-only `--verified-close`.

**A first-reader fault it found.** The `=` reader read an angle with no degree sign and no pi in degrees when the text works in
degrees, and put `\sin(45)` as `\frac{\sqrt{2}}{2}`; such an angle has two readings, and `--approx-put` already refused it. The `=`
reader now refuses it too (`\sin 45^\circ` and `\sin(\pi/4)` are still read); on the 144 stored answers 1 plan changes, to refused.

**Replay** (`scripts/pc/two_eval_replay.py`; 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer, every stored put in `results/**/records.json`,
development rows): of 25,749 stored values the two agree on 25,725, differ on 11, the second does not read 13 (2026-11-26, after
surds were read: the value spelled with `\approx` below now agrees). Lenient refuses 11:
10 are `a / b \times 10^k` read as one scientific number, 1 is the `\sin(45)` above; all have two readings, and today's first readers
refuse all 11 already. Strict refuses 13 more: `1\%` (7), `4.18e9 / 5.93e4` (3), `4!/3!1!`, `10^{0.12963}`, a `vmatrix` (and, before 2026-11-26, a value
spelled with `\approx`). The 25,724 agreed values were checked a third way (sympy from a plain-text translation, scratch only): 25,708
right, 16 not read by it and right by hand; no wrong value passes both. Through the planner on the 144 stored answers of
`results/token-channel` (same build): 25,264 plans, lenient removes 0, strict 13 (14 before surds were read, 2026-11-26), no plan changed otherwise; the readers' replay
(`reader_wire_replay.py --two-evaluators`: 2 closed-equation acts, 48 tracker facts, 40 step numbers) is unchanged under both. One
check costs 0.02 ms (mean 0.024, p99 0.09) on this PC's CPU.

## Re-check hold-down

**What it does** (`--suppress-recheck 60`, tir4b line 162). For 60 steps after a value software gave, 45 token ids of the re-check words
(wait, hmm, verify, check, double, again...) get logit -30.

**Measured** (Strata-xeno#298, same 48 `lb1-rows`, A100): with `--inline-calc --inline-plain`, the re-check word within 300 characters fell
from 47.2 % (inline) to 16.1 %; any re-check within 900 characters 78.3 % -> 55.4 %; median tokens 15,973 against 17,758-18,902 in the
two controls. Right 19/48 against 21 (inline) and 21 / 25 (controls). [^suppress]

## Program hints (`--hint-calc`, `--trust-line`)

**What they do.** `--hint-calc`: at an `=` that ends tedious hand arithmetic (a 3-digit number, 3 operators, or a value past 999; at most
once per 1,024 thinking tokens) the runner takes the line back and opens a python block with CoRT's hint `It looks tedious, and we can use
python code to simplify the reasoning.` (tir4b line 53). After a run that printed, `--trust-line` writes CoRT's `We don't need to doubt the
accuracy of python calculations.`, none, or ATTC's positive sentence (lines 54-59). `--loop-hint` cuts a thinking loop to one round and
opens a program. The sandbox page covers block execution. [^hintcalc]

## Prompt hints and few-shot

The engine bench ([`../tools/igc/external_bench.py`](../tools/igc/external_bench.py)) can add text to the prompt:

- `--hint` / `--hint-file`: text added to the system turn (the file form for rules too long for a command line).
- `--think-hint` / `--think-hint-file`: text written after the opening `<think>`.
- `--shots N`: the first N of Wei et al.'s four GSM8K chain-of-thought exemplars before each GSM8K question
  ([`../tools/igc/few_shot.py`](../tools/igc/few_shot.py)).
- [`../tools/igc/rules/`](../tools/igc/rules/): `tool-rules-system.txt` (four mandatory run_python rules) and `tool-rules-think.txt` (the
  same restated as the model's own sentence), used with the two hint files on the sandbox's tool-route arms.

**Measured.** A system line saying marked values come from an external calculator and only the setup needs checking (Strata-xeno#276,
"System line about marked values: rejected", engine `3e85ce835fd800a1`, Gyro-M, 60 selected cases, one run per arm): right after reading
52 without, 49 with; tokens 148,171 against 149,112; re-check sentences 290 against 333; and a new loop where the model copied the note
`(already confirmed)`. The hint stays out. [^prompthints]

## Engine token-result bridge

**What it does** (`--igc-result-bridge`). After the learned controller's first-anchor call executes exactly on the device, the engine
emits the result as fixed answer tokens (`result_tokens`, Strata-xeno xeno/mip-sandbox: include/strata/program/igc_learned_diagnostic.hpp:300:
`The result is N.` then `</think>` and the digits), but only when both operands are written in the prompt
(`written_in`, igc_learned_diagnostic.hpp:291-292). It replaces the learned output mapper.

**Measured** (Strata-xeno#276, "Token-result bridge", commit `72fc51f6`, engine `e5a86f03`, bundle v6, Gyro-M D2x, EleutherAI two-digit
arithmetic, first 40 per task):

| Task | Correct, off / bridge | Tokens per case, off -> bridge | Seconds per case, off -> bridge |
|---|---|---|---|
| Add | 40/40, 40/40 | 35.4 -> 14.0 | 0.98 -> 0.91 |
| Sub | 40/40, 40/40 | 32.9 -> 13.1 | 0.85 -> 0.79 |
| Mul | 40/40, 40/40 | 54.8 -> 16.4 | 1.12 -> 0.88 |

[^bridge]

**What it takes.** As for inline execution below; `--igc-inline-exec` turns the bridge on by itself (generate.cpp:2819).

## Engine inline execution

**Trigger.** After each accepted token, `parse_inline` (Strata-xeno xeno/mip-sandbox: include/strata/core/igc_inline.hpp:362) looks for
`A op B =` (chains, parentheses, percent, integer powers, decimals) at the end of the generated tokens
(igc_learned_diagnostic.hpp:563). Operands come from the model's own text, not from a learned head.

**Compute.** Integer programs run step by step on the GPU exact executor (`execute_exact`; powers on the ABI2 executor); decimals run on
the rational executor and are spelled by long division (`rational_tokens`, igc_inline.hpp:466): a value with no terminating decimal within
12 places is not put, nothing is rounded (igc_learned_diagnostic.hpp:568-631).

**Delivery state** (igc_learned_diagnostic.hpp). The value's token ids, plus the note, go into `bridge_tokens_` with a cursor `bridge_at_`.
`bridged_unread_` counts tokens a window took at once so they are not read back as the model's writing (line 419). `log_inject`
(line 371) writes every injected id with its reason (`strata igc inject: <why> at=<token> ids=...`), so the record says which mechanism
acted (mip-research#11). An end of turn inside thinking after a call is replaced by a newline and `</think>` (line 386). After 256 values in
one thinking the thinking is closed (`kMaxValues`, igc_inline.hpp:159; line 646).

**MTP-aware delivery** (Strata-xeno xeno/mip-sandbox: src/program/generate.cpp). In the serve loop, when a value is pending
(`delivering()`, line 14485) the window length is `min(bridge_left, S_mtp)` (line 14488): the known value goes in as **one forced draft
window of up to S_mtp tokens**, not one round per token. The window's draft slots are filled from the value (`bridge_ahead`, line 14528),
suffix and lookup drafts are skipped while delivering (lines 14495, 14505), and the sampled outputs are replaced by the value's tokens
(`bridge_sample`, lines 14688-14691). Acceptance stops at the token that triggered a call, because the rest of the window followed a value
the model never saw (lines 14697-14704). In `--batch` slots a delivery goes one token a window, and a slot's MTP draft after a forced
token is dropped (`slot_token`, igc_learned_diagnostic.hpp:341; generate.cpp:11960-11965).

**Measured.** All on Qwen3.8-Flash-Next (Gyro-M Swift 1.5 IQ2_XS, D2x profile), greedy, thinking on, this PC.

ABBA, order on1, off1, off2, on2 in one session, `--igc-result-bridge --igc-inline-exec` against the same build with both off (Strata-xeno#276,
"ABBA: inline execution on and off, Gyro-M D2x"):

| Suite | right on1, on2 / off1, off2 | tokens on / off | seconds on / off |
|---|---|---|---|
| 5-digit multiplication (40) | 39, 39 / 40, 39 | 137, 142 / 491, 522 | 2.80, 2.82 / 6.25, 6.61 |
| 3-digit multiplication (40) | 40, 40 / 40, 40 | 74, 72 / 118, 120 | 1.75, 1.68 / 1.87, 1.90 |
| MATH-500 integer answers (60) | 58, 58 / 58, 57 | 854, 874 / 1,035, 1,085 | 15.7, 15.3 / 16.6, 17.5 |
| GSM8K (100) | 94, 93 / 95, 94 | 290, 298 / 297, 298 | 6.14, 5.92 / 5.46, 5.51 |

The issue states: 5-digit multiplication tokens fell 72 %, time 56 %; MATH-500 tokens 18 %, time 8 %. 3- and 5-digit add and subtract were
40/40 in all four arms. [^abbalatency] [^abbabuild]

GSM-Hard, first 200 of 896 positive-integer cases of GSM-Hard v2, engine `3a6373d5119316aa`, full context (Strata-xeno#276, "GSM-Hard 200"):
right after reading disagreements 177 on, 178 off; tokens per case 571 against 731 (**-22 %**); decode time 1,942 against 2,363 s
(**-18 %**). [^gsmhard]

48 word problems with long numbers ([`../tools/igc/natural_problems.py`](../tools/igc/natural_problems.py), not a benchmark): 48 right on and
off; tokens 249 against 457; seconds 4.21 against 6.58 (Strata-xeno#276, "Sidecar in the engine", parser ownership fix arm). [^wordproblems]

BIG-bench 3- and 5-digit add, subtract, multiply, 40 each: 240/240 on and off; 5-digit multiplication 146 tokens per case on against 485
off, 3-digit 68 against 121 (Strata-xeno#276, "Ladder rung 1"). [^ladder]

**What it takes.** A `STRATA_IGC_NATIVE_DIAGNOSTIC` build of `xeno/mip-sandbox`; `--igc-learned-diagnostic-bundle <file>` (the controller
exists only when the bundle path is set, generate.cpp:3872-3882); `--igc-inline-exec`; `--batch-groups 1` when batching
(generate.cpp:12096-12099). The bench drove it with `external_bench.py --bundle <file> --inline`; that arm was removed on 2026-11-26 with the learned controller it needs (cut 2026-11-25, `docs/learned.md`).

## Engine notes: `--igc-sum-note`, `--igc-repeat-note`, `--igc-close-repeat`

What follows a value delivered inside thinking (`after_value`, Strata-xeno xeno/mip-sandbox: include/strata/core/igc_inline.hpp:201):

| Seen before | Default text | Flag |
|---|---|---|
| never | ` (exact)`, with `).` on a top-level sum, `)` otherwise | `--igc-sum-note N` (0 open, 1 stop on sums, 2 no note on sums; default 1) |
| once or more | ` (already confirmed, stop checking)` | `--igc-repeat-note N` (0 stop checking, 1 `(already confirmed)`, 2 `(already confirmed, next step)`; default 0) |
| `close_at - 1` times | `.` newline `</think>` | `--igc-close-repeat N` (default 3, 0 never) |

`--igc-no-note` delivers the value alone; `--igc-no-reply` delivers no value after the thinking closes.

**The delivered-sum rule** (mip-research#1). With the note left open, the model read the value of a whole sum `a + b` as its first term and
added the last term again: `5*8387270 + 8 = 41936358 (exact) + 8 = 41936366`. A closing `.` only when the expression's top level is `+` or
`-` removes it, while products such as `2000*1.05 = 2100 (exact) per week` keep an open note.

| Measured on (Gyro-M, Strata engine) | Mode 0, open | Mode 1, stop on sums | Mode 2, no note on sums |
|---|---|---|---|
| 8 questions the fault reached, 3 rounds each (exe `4912153df3354050`) | 13 events in 10 of 24 runs | **0 events, 0 of 24** | 0 events, 0 of 24 |
| right on those 24 runs | 15 | 15 | 15 |
| 49 questions, 2 rounds (exe `b324679801c45fdc`) | 2 events, 73 of 98 right, 247,162 tokens | **0 events, 77 of 98 right, 245,142 tokens** | — |

10 of 24 against 0 of 24 is a Fisher two-sided p of about 0.0006. On the 49 questions tokens were 0.992x (sign-flip p 0.90) and right
answers net +4 (p 0.29): no measured cost or gain. One sentence was cut by the closed note in 270 closed notes, in a run that was right.
`--igc-sum-note` defaults to 1 since then; `--igc-inline-exec` itself stays opt-in.

**The third-repeat close.** Removing it (Gyro-M, 49 selected questions, one run each) added 43.7 % tokens (117,495 against 168,882; more on
36 questions, fewer on 13); right after reading 40 with the close against 37 without (Strata-xeno#276, "The
third-repeat close stays"). The two arms ran on different exes and parted before the close on most questions, so only the totals
carry and the result is unconfirmed until the same-exe test runs (ERRATA X276). [^closerepeat] [^repeatnote] [^notegyro]

## Latent output path (output mapper)

The activation-side alternative to writing text: the learned output mapper adds the executed result to the final head input, before the
native head quantizes and samples (`--igc-output-diagnostic-artifact`, `--igc-output-diagnostic-fixture`; diagnostic builds only). The
learned-integration page covers the mapper and its training.

- **Controlled output injection** (Strata-xeno xeno/mip-sandbox: docs/reports/2026-10-29-igc-controlled-output-injection.md): a fixture of
  checked results bound to the request prefix; on 2 known prompts the enabled arm gave `92 - 18` -> 74 and `12 * 64 = 768`.
- **Native output forward** (docs/reports/2026-10-29-igc-native-output-forward.md): the Torch-free CUDA mapper matches the frozen Torch
  mapper at all 421 captured positions within 7.63e-6, and all 421 token decisions through the native Q8 head match; memcheck, initcheck,
  synccheck and racecheck report 0 errors after a shared-memory race in the reduction was fixed.
- **Runtime output connection** (docs/reports/2026-10-29-igc-runtime-output-connection.md): the fixture holds a typed `ExactRequest`
  (operands, no answer); the engine runs the exact CUDA execution on the verifier stream and the mapper consumes the device result, with
  no host arithmetic. 30 of 30 typed results match the independently checked bytes; 30 known questions gave consistent correct numbers.

[^latent]

**What it takes.** A diagnostic build of `xeno/mip-sandbox`, single-request serve, no batch, no layer split, and the two artifact/fixture
files; operands still come from a fixture or the learned input heads.

[^h3unchecked]: 289 puts on H3 were not checked: values past the exact field with no float, and puts the checker cannot read.
[^generalacc]: Note: on the same 120 fresh rows the General Style alone did not raise accuracy: 197 of 240 against 209 for the sampled control
    (General right and control wrong 12, the reverse 24, sign test p about 0.07). Every wrong answer in both arms was a loop; the arms part at
    the first put, so this is one unpaired round (mip-research#19, "A100 result"). div_big used 21,142 tokens on average against 12,537.
    The best config adds the loop closers for this reason.
[^recheckwords]: Note: on the same 162 answers the re-check words rose 4,618 -> 5,266 (+14 %), and about 83 % of every right answer comes after
    the right value is first written, a share the put does not shrink.
[^notemodel]: Note: the effect of the note is model-specific. On Gyro-M in the engine the opposite was seen: an unmarked value was distrusted
    (`= 2939885984? Let me compute carefully.` looped to the limit) and a source note fixed 5-digit multiplication (Strata-xeno#276,
    "Calculation inside reasoning"); removing the note on 49 questions added 26.6 % tokens in total (sign-flip p 0.0385, one of four
    comparisons) with the median question unchanged, one run per arm, not paired (Strata-xeno#276, "No-note and effort-medium arms").
    That arm used the engine's early inline delivery (`A op B =` only, before the General Style) and is too weak to carry over: one
    run per arm, 26 questions up and 23 down, three questions hold 30,089 of the net 44,982 tokens. With the General Style the 4B
    doubts a put less than its own values (4.1 % against 15.2 %, [compute](compute.md#audit-of-every-value-put)), so the plain value
    is the rule for every model until a run with the General Style shows otherwise.
[^joinsheld]: `joins_held` in the records counts every time the guard was set, not a digit held; it is not a coverage number.
[^echo41]: Withdrawn: the earlier rule counted repeats over the whole answer and closed or nudged the thinking at the 3rd; on today's code it
    would have acted in 41 of 48 stored rows, so the "inlineclose 41/48" figure and the "0 regressions on 96 traces" claim describe code that
    no longer exists (mip-research#13, #15). Neither is a result.
[^profilepair]: Note: one round each. vLLM on this A100 does not repeat an answer across runs with another row set (mip-research#21): control
    came back token-identical in 2 of 104, so nothing here is paired, and control's own change (-2) is the noise floor. On all 240 answers of
    round 1 the Qwen profile scored 203 against control 209 and General 197.
[^oldprofiles]: The older profiles `qwen3.5-4b`, `deepseek-r1` and `qwq-32b` (residue by habit, bare quotient, rounded decimal) were guesses
    fitted to mixed sets; the residue guess held on the 4B (5 of 6) and failed on R1/QwQ (22 of 61), and two of their forms write false
    equations. They stay in `INLINE_STYLES`, unused.
[^cutdecimal]: Note: dropping the cut decimal was measured as a General change across families and rejected: most models write a decimal of
    their own there, and Qwen3.5-4B's own decimal was wrong at 29 of 449 points (mip-research#19, "The cut decimal on a/b in lowest terms").
[^arithtuned]: Note: the hand-off rules were written while reading failures of earlier arms on these same 160 rows, so they are tuned to them.
    Two greedy base runs on this PC with identical settings gave 114 and 118; base on an L4 gave 121. One base-right row (5409) is still
    wrong in pc9. A rule version in between (pc7, 143/160) was reverted.
[^arithscope]: Note: the question reader finds a stated computation in 0 of 568 LiveBench questions, so this mode applies only where the
    question is the calculation. `--inline-calc` alone at every `=` on the same kind of set was cut: 81 of 105 against base 85 at 0.71x
    tokens (L4), because values arrived in the middle of the model's own method (mip-research#12).
[^checkhand]: Note: false corrections tell the model to replace a right value with a wrong one. A replay found 6 of 6 corrections false
    (tails of longer expressions, parity, `\to`, degrees; mip-research#18); H3 found thousands with spaces, `≈` with e-notation, questions,
    spaced slashes, inverse mod and word operands (mip-research#20). These were fixed with a test each; the remaining 303 H3 corrections were
    still being read. On top of `--whole-plain` it fired once and changed nothing (138 against 138).
[^logit]: Note: one round; the same flags gave 25 and 21 right across two A100 sessions (ctrl, ctrlb), so a difference of a few answers is
    inside the noise. The soft arm took 1,932 s against 687 s for ctrl (about 2.8x), because the runner asks one token per request.
[^suppress]: Note: dropped from the best config. On the 24 loop rows x 2 it was worse alone and with loop-close raised cut answers from 3 to 9;
    tokens per right answer +43 % (mip-research#19, "Loop round on the A100"). The fall in the 300-character re-check rate is by construction
    (the window is about 240 characters). In the 42-point probe the hold-down lowered the re-check word by 9 and 11 points, inside the
    ±15-point noise band (Strata-xeno#298).
[^hintcalc]: Note: on 10 paired rows `--hint-calc` was right on 5 against the control's 3, but the arm ran without `--execute`, so the model's
    own python blocks never ran and their outputs were made up; the numbers are not counted (mip-research#12).
[^prompthints]: Note: `--think-hint`, `--shots` and the tool-rules files were built for queued arms (the mandatory-rules arms of
    mip-research#8, a few-shot arm in the PRD's step 6); no result was found in the tracker. The local queue stopped when testing moved to the
    A100 (Strata-xeno#283).
[^bridge]: Note: one call at answer start, operands up to two digits, not a paired ABBA, the off arm on engine `34885aa6`, and no timing
    counters in that arm. The bridge text is fixed, so it replaces the model's wording for these requests.
[^abbalatency]: Note: added latency. GSM8K took 0.5-0.6 s longer per case (+10 %) with equal tokens, in both pairs; the parser, delivery and
    repeat guard run per token there. Not explained yet. Accuracy did not move: differences are one or two answers and pairs overlap.
[^abbabuild]: Note: this build lacked two later source fixes (`100 - 30%`, EOS in thinking) and the binding-token parser fix, and had no
    natural-language firing: it is the parser path only. This PC does not repeat itself token for token under adaptive swaps, so arms are
    compared as totals.
[^gsmhard]: Note: one run per arm. 20 cases have the same wrong value in both arms where the gold itself is wrong (five computed by hand), so
    scores understate both arms. One case stuck in the on arm (`gsm8k-34`, the model multiplied with a name `C`, which the parser refuses).
    Off's own large products had no error on this sample, so MIP moved tokens and time, not accuracy.
[^wordproblems]: Note: one run per arm on a generated set. The sidecar was loaded and fired 0 times; sidecar results are not claimed. The
    model also writes ` (exact)` after its own wrong value, so the note is not proof that a value came from the device.
[^ladder]: Note: this run also showed a real parser fault on MATH-500 (55 against 59 off): a sign merged into the token before a number, so
    `a+b=-1+5=` got 6. It was fixed in `af41da64` (binding tokens). The sidecar was loaded and fired 0 times.
[^closerepeat]: Note: two different exes and 48 of 49 text pairs diverged before the close, so only the totals carry; the close also cut
    thinking mid-work (`gsm8k-0`; 61 of 294 runs ended on it, 6 wrong runs on answerable questions read, mip-research#5). The same-exe
    3-against-0 A/B (`tl-otra`, `tl-otrb`) did not finish: `otrb1` stopped at 9 of 26 when the queue moved to the A100.
[^repeatnote]: Note: the repeat-note wordings 1 and 2 were built to test `stop checking`, which can end the thinking with work left (10 of 294
    runs ended on the note, 5 with a step to go; mip-research#5). That test was queued, not run.
[^notegyro]: Note: a system line about marked values made the model copy `(already confirmed)` into a new loop (see
    [Prompt hints](#prompt-hints-and-few-shot)).
[^latent]: Note: these are functional checks, not results. Raw-token parity of the build against the pre-hook build failed (3 of 4 prompts in
    the injection smoke; the runtime run also failed on an unmatched Thai control); enabled logits are not bit-identical (1,234,923 entries
    differ, max 0.00784); the frozen one-integer rubric scored the enabled arm 1/2 and 29/30; operands came from oracle fixtures, not learned
    reading. The PRD records the latent output side as plateaued near 65 % whole sequences. No quality, token or speed claim is made.
