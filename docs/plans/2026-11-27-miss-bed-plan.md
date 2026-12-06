# Bed 3, the miss bed: a test set made from the misses already on record (2026-11-27)

> **Superseded (2026-11-27) by [bed 4, the per-arm bed](2026-11-27-per-arm-bed-plan.md).** Bed 3 ran every arm on the same rows, drew its trade-off rows at random, did not split loops by kind, dropped arms whose purpose its pool could not show, and took its reach from stored reports; a replay with the arms' exact flags then showed that the trust gate refuses every write, close and wrong-path act on `dm_div_big`, `dm_simplify_surd` and `dm_swr_p_sequence`, so `--verified-close` reaches none of the 10 questions listed below: this page's reach of 10 for `--verified-close` (sections 3 and 7) is superseded (bed 4's replay: 0, the write refused 4 times; the audit of 2026-11-28). The inventory (section 1), the pool (section 2) and the power model (section 7) stay in use; the rows and the arm table below do not. Nothing here was run.

Master plan T27. Why: Colab session 3 ([plan](2026-11-26-colab-session3-plan.md)) drew its MATH pilot (20 MATH-500 rows, levels 1-4)
and bed 2 (40 DeepMind rows) at random. That broke `AGENTS.md`, "Test with the smallest run that answers the question": do not pick a
suite the model nearly aces; run a first pass, then repeat only the misses the feature can reach, with a fresh baseline on the same
rows; then the trade-off on a sample of right answers. Live, session 3 m1's control was right on 21 of 22 pilot answers, so no arm
there can show a gain, only extra tokens (+13 % to +135 % against control on the same pairs). The developer asked to review every
benchmark run on record and design a new test set from the data the earlier rounds tested. This page does that. Nothing here ran a
model: CPU only, on the laptop. Thai mirror below.

Script: [`scripts/pc/bed3_rows.py`](../../scripts/pc/bed3_rows.py) (the rules in its docstring were written before any row was
chosen). Ids, family, level, part and reach: [`results/bed3/ids.json`](../../results/bed3/ids.json); its printed report:
[`results/bed3/report.txt`](../../results/bed3/report.txt). The rows with question and gold stay outside the repository in
`C:\Users\top00\mip-work\bed3\` (`rows.jsonl`, and `rows-A1.jsonl`, `rows-A2.jsonl`, `rows-B.jsonl`).

## 1. Every live run on record, and where it is

Accuracy is the rule score of the records; "exact" is `rule_now` of `results/exact-score/rescore-2026-11-25.json` where it exists (it
equals the rule on every run below except pc4-base, 118 -> 120). Finishes: stop / stuck / length; "closes" counts answers with a loop
close, answer close or rewind. "Status": development = read, rules written from it; measured = a frozen set read once.

| Run | Build | Rows x seeds | Arm(s) | Status | Right (plain control where it exists) | Finishes | Records |
|---|---|---|---|---|---|---|---|
| rounds 1-8 | 4B bf16 · vLLM · A100 | various | best config, control | development | not on this machine | - | developer's PC / Drive (not found here) |
| round 9, frozen9 (8 DM modules x 10 + MATH-500 L5 x 40) | 4B NVFP4 W4A8 · llama.cpp · PC layer | 120 x 2 | General Style + closers, control | measured once, now development | control 161 of 240, General 218 (catalog) | control: 73 answers ended `stuck` in the decide-layer read | developer's PC (`r9{a,b}-{gen,ctrl}`); here only ids: `results/decide-layer-r9` |
| DeepMind 160, pc4-base / pc9-handoff | 4B bf16 GGUF · llama.cpp · 5060 Ti (thinking off, greedy, 4,096 cap) | 160 x 1 | plain / `--question-value` hand-off | development (an old arm) | pc4-base 118 (exact 120) of 160; pc9-handoff 156 | pc4-base 139 / 1 / 20 | `results/arithmetic-mode` (no question text) |
| token-channel dev1, dev2 | 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer | 10 x 2 each | a (text puts), b (channel) | development (T13 read every wrong answer) | no control; a 20 / 20 and 20 / 20, b 19 / 20 and 19 / 20 | all stop; answers with a close 8 / 9 / 8 / 10 | `results/token-channel/dev1`, `dev2` |
| token-channel miss1 (round 9's misses) | same | 16 x 2 | a, b | development | no control; a 19 / 32, b 18 / 32 | all stop; answers with a close 25 / 22 | `results/token-channel/miss1` |
| round 10 short run | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer | 38 answers an arm | A / B / CH | development | rule 25 / 34 / 34 of 38, reader 27 / 35 / 36 (catalog; ERRATA MR-67) | - | analyses only (`results/round10`); records on the developer's PC |
| frozen10 arm CH (a, a2, a3) | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 | 48 x 2 | CH (channel stack) | measured once, now development | no control; 90 of 96 (exact strict 90) | all stop; answers with a close 17 / 15 / 19 | `mip-work/keep-2026-11-25/f10res` |
| frozen10 arm B (`--verified-close` by fork) | same | 48 x 2 | B | development | 93 of 96 (catalog); B alone right 3 (rule) or 4 (exact strict), A alone 0, all three questions `dm_div_big` 535, 565, 9520; 0 against 0 under the hedge + decimal convention | - | per-pair outcomes `results/exact-score/f10-pairs-2026-11-25.json`; the records not on this machine |
| p24 | same | 5 x 2 | CH; CH + relation-put + suppress-wrong; CH + loop-block | development | no control; 8 / 9 / 7 of 10 | all stop | `keep-2026-11-25/p24res` |
| stage-3 forks 3B (rewind), 3C (loop trim) | mixed: prefix PC layer, continuation Colab L4 | 8 and 15 prefixes x 2 | base, treat | development | base 6 / 16 and 15 / 30; treat 7 / 16 and 16 / 30 | all stop | `keep-2026-11-25/stage3bc_full` |
| L4 smoke 2026-11-25, session 2 stages | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 | 2-4 rows | stack smokes | development | 2 / 2, 6 / 8, 2 / 2, 2 / 2, 5 / 7 | all stop | `keep-2026-11-25/l4-*` |
| session 3 card smoke | Colab L4 (sm_89); Colab A100 40 GB (sm_80: another environment) | pilot + bed 2 rows, 12 min a level | 12 arms | development | L4 9 of 9 answers; A100 43 of 44 (control 2 / 2, bx-control 6 / 6) | A100: 1 stuck (convention) | `l4-session3/pull-cs-l4`, `pull-cs-a100` |
| session 3 m1, stage `pc` (the MATH pilot, 19 arms at once) | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 | 20 x 2, cut while running | 19 arms | running at the last backup (21:25) | **control 21 of 22** (11 questions); arms in section 5 | control 21 / 1 / 0 | `backup-s3/s3m1/latest/pc.partial.tar.gz` |
| session 3 m2-m4 (bed 2's 13 arms) | - | - | - | **never ran**: every VM allocation refused (m2 54 tries) | - | - | `l4-session3/pull-m2..m4/driver.log` |
| session 3 m5 (the final stage on `results/fresh-1127`) | - | - | - | not run; its 60 rows stay unread | - | - | - |
| fork bank 1126, candidate-reach gates | no model (dry runs on a fake server) | - | - | not live | - | - | `mip-work/fork-bank-1126*`, `candidate-reach/gate*` |

Plain control on this machine: session 3 m1's control (22 answers), the card smokes (8), pc4-base (bf16, thinking off; another build
and other conditions) and round 9's control through ids only. Every other record is a MIP arm.

Folders looked at that hold no live run: `mip-work/math500/census` (105 MATH-500 questions with the census's reading, no model),
`math500/heldout-1126` (100 ids), `math500/sandbox-rows` (row files: 2 smoke, 20 pilot, 68 main), `review-round2` (the questions file
for the route reach, no model), `gate-cpu-1127` (a CPU-VM gate plan; `pull` is empty), `fork-bank-1126-r2` (20 forks, never run).

## 2. The miss pool

A miss is a wrong answer by the exact scorer, or a `stuck` or `length` finish. Builds are never pooled; MATH-500 level 5 is kept out
of every part (it is the reserve), and so is every id of `results/fresh-1127` (the final stage's unread rows).

**4B NVFP4 W4A8, MIP stack arms (PC layer and Colab L4): 15 distinct questions in 5 families, part A1.**

| Question | Stack misses / answers on record | Mean tokens | One fixed computation | T13 class | T13 reach |
|---|---|---|---|---|---|
| dm_div_big-1395 | 1 / 4 | 39,139 | yes | 5 | I1, I6, I6+fact, L5/G5, verified-close |
| dm_div_big-2783 | 4 / 18 | 31,610 | yes | 4, 5 | I1, I6, I6+fact, L3, verified-close |
| dm_div_big-4138 | 8 / 10 | 12,729 | yes | 4, 5 | I1, I2, I6, I6+fact, L3, verified-close |
| dm_div_big-5070 | 3 / 4 | 22,243 | yes | 4, 5 | I1, I6, I6+fact, L3, verified-close |
| dm_div_big-535 | 2 / 6 | 14,564 | yes | 4 | I1, I6+fact, verified-close |
| dm_div_big-565 | 3 / 5 | 11,058 | yes | 4 | I1, I6, I6+fact, verified-close |
| dm_div_big-7616 | 1 / 2 | 10,475 | yes | 2 | - |
| dm_div_big-9520 | 3 / 6 | 11,209 | yes | 4 | I1, I6, I6+fact, verified-close |
| dm_div_big-9991 | 2 / 4 | 12,310 | yes | 5 | I1, I2, I6, I6+fact, L3, verified-close |
| dm_mixed_longer-9951 | 1 / 4 | 8,419 | yes | 2 | D2, D8, I6, verified-close |
| dm_mul_div_longer-8068 | 1 / 6 | 14,258 | yes | 3 | I6, L4 |
| dm_simplify_surd-3480 | 1 / 4 | 22,666 | yes | 2, 5 | L4, verified-close |
| dm_simplify_surd-9937 | 2 / 14 | 28,997 | yes | 2 | L4 |
| dm_swr_p_sequence-3480 | 2 / 4 | 7,254 | no | 2 | letter-count |
| dm_swr_p_sequence-9951 | 1 / 4 | 12,922 | no | 2 | letter-count |

Also missed by the stack arms but kept out: 5 MATH-500 level-5 questions (token-channel miss1). The forks (mixed build) miss 11
questions, all of them in this list or level 5.

**Are these misses of today's stack?** The token-channel arms (PC layer) ran an older flag set: no `--letter-count`, no
`--answer-rewind`, no `--question-line`, all three in `BEST_STACK`. The Colab L4 CH runs (frozen10, p24, the L4 smokes) carry them.
Missed under the near-current runs: 8 questions (`dm_div_big` 2783 1 of 6, 4138 4 of 6, 535 2 of 6, 565 3 of 5, 7616 1 of 2, 9520 3 of
6; `dm_mul_div_longer-8068` 1 of 6; `dm_simplify_surd-9937` 1 of 6). Missed only under the token-channel arms, never run on the
near-current stack: 7 questions (`dm_div_big` 1395, 5070, 9991; `dm_mixed_longer-9951`; `dm_simplify_surd-3480`; `dm_swr_p_sequence`
3480 and 9951, whose wrong answers came with the letter count off). A fresh `stack` may already get those 7 right; the bed's own
`stack` arm says so, and the power below takes p from the near-current runs where a question ran there.

**Three rows are form misses.** `dm_div_big` 535, 565 and 9520 hold the gold's value in a mixed number or a hedge of two right forms
(T13 class 4). Under the hedge + decimal convention frozen10's arm A gets them right, and `--verified-close`'s three wins there vanish
(`results/exact-score/f10-pairs-2026-11-25.json`). A gain on these rows is a change of form; it is reported under the exact strict
scorer and under the hedge + decimal convention side by side until the developer rules on the conventions.

**4B NVFP4 W4A8, plain control: part A2, 8 questions not already in A1.** Round 9's control (PC layer; ids from
`results/decide-layer-r9`, a partial list: the answers it ended `stuck`, and those it got wrong where a General arm closed) missed 47
distinct questions in 9 families: 31 DeepMind (`dm_div_big` 7, `dm_simplify_surd` 7, `dm_mixed_longer` 5, `dm_swr_p_sequence` 4,
`dm_conversion` 3, `dm_div_remainder` 3, `dm_mul_div_longer` 2) and 16 MATH level 5 (out). Of the 31, 10 are in A1; 7 more have their
text and gold here (`dm_mixed_longer` 1391, 3480, 4125, 5053 and `dm_mul_div_longer` 1395, 5942 from the DeepMind module files with
round 9's prompt rule; `dm_simplify_surd-2773` from token-channel); 14 are not on this machine (`dm_conversion` 3, `dm_div_big` 1505
and 5942, `dm_div_remainder` 3, `dm_simplify_surd` 1391, 5053, 5920, 926, `dm_swr_p_sequence` 5053, 5920: they need the developer's
PC or the DeepMind tarball). Session 3 m1's control missed 1 question (`stdmath-f615384f`, level 2, `stuck` at 8,192 tokens: it had
the answer and repeated `I'll write the response.`, a loop after the answer, not a wrong value).

**Colab L4, misses made by an arm on questions control got right** (session 3 m1, bare arms with no closer): 8 MATH questions (levels
1-3), every one a `stuck` loop. They are not misses of a baseline; four of them were drawn into part B (section 4) as right answers
where a point is known to break.

**4B bf16 GGUF, thinking off (pc4-base):** 40 questions in 4 `dmx_*` families; another build and other conditions, no question text:
reported, never selected.

## 3. Reach per mechanism (on part A, distinct questions and families)

Read from stored reports, never from a new replay: T13's per-answer reach (`results/wrong-answers/2026-11-25.json`), route (a)
(`results/token-channel/route-reach-round2.txt`, `candidate-reach.txt`), bed 2's README. A reach is where an act can land, not a gain.

| Mechanism (session 3 arm) | Rule | Questions | Families |
|---|---|---|---|
| the stack against control (`stack`) | a control miss that is a `stuck` loop | 18 | div_big 5, mixed_longer 5, simplify_surd 3, swr 2, mul_div_longer 2, MATH 1 |
| `--system-route` (`bx-route`, `best-route`) | one fixed computation read exactly (route (a)); writes the answer | 13 | div_big 9, mixed_longer 1, mul_div_longer 1, simplify_surd 2 |
| `--verified-close` (`st-verified-close`) | T13 `verified-close`; writes the answer | 10 | div_big 8, mixed_longer 1, simplify_surd 1 |
| `--closing-line` (`st-closing-line`, I6) | T13 `I6` | 9 | div_big 7, mixed_longer 1, mul_div_longer 1 |
| `--loop-trim` (`st-loop-trim`) | T13 class 5 (the answer follows a close) | 6 | div_big 5, simplify_surd 1 |
| `--verified-candidate-close` (`bx-vcc`; in `best`) | T13 `L3` (superseded by G12) | 4 | div_big 4 |
| `--factor-fact` (`st-factor-fact`) | T13 `L5/G5` | 1 | div_big 1 |
| `--wrong-path` check / fact / silent (`bx-wp-*`; check in `best`) | T13 `D2` / `D8` | 1 | mixed_longer 1 |
| `--stream-act`, `--glued-equals`, `--two-evaluators`, `--relation-put`, `--suppress-wrong` | T13: 0; none reaches a wrong answer on record | **0** | - |
| `--write-convention` think / system, `--sandbox-available` tool / fence, `--sandbox-open`, `--close-repeat` | a MATH level 1-4 miss of method or reading (class 6) or G1 | **0** | - |

Narrow coverage is still coverage (`AGENTS.md`): `--factor-fact` and `--wrong-path` stay built; their one question each is a fork
test's (T11), not a bed's, because 1 question gives at most 2-4 discordant pairs and 5 are the fewest that can pass.

## 4. The bed (rules fixed before any row was chosen)

**Selection** (`scripts/pc/bed3_rows.py`): A1 = every question a MIP stack arm (token-channel a / b, frozen10, p24, the L4 smokes) of the
NVFP4 build missed at least once; A2 = every question a plain control missed at least once, not in A1; B = questions every answer on
record got right with no close, not in A, drawn with `random.Random('bed3-B-1128')`: 12 DeepMind in proportion to frozen10's families
(largest remainder; the four remainders tie at 0.75 and the tie goes in the order the families first appear in the pool: quota
`div_big` 4, `mixed_longer` 4, `mul_div_longer` 4, `simplify_surd` 0; `mul_div_longer` had 3 candidates, so 11 were drawn) and 6 MATH
from the pilot rows session 3 m1's control got right in every finished answer. Never: level 5, the fresh-1127 ids, a question whose
text and gold are not here. The selector was run once to a scratch folder before this page was written (a counting fix to round 9's
list, the power simulation and the cost print followed; no rule changed and the rows are the same).

| Part | Questions | Families | One fixed computation | Arms | Seeds | Answers |
|---|---|---|---|---|---|---|
| A1, stack misses | 15 | div_big 9, simplify_surd 2, swr_p_sequence 2, mixed_longer 1, mul_div_longer 1 | 13 of 15 | 7: `control`, `stack`, `st-closing-line`, `st-verified-close`, `st-loop-trim`, `bx-best`, `bx-best-route` | 2 | 210 |
| A2, control misses | 8 | mixed_longer 4, mul_div_longer 2, simplify_surd 1, MATH L2 1 | 7 of 8 | 2: `control`, `stack` | 2 | 32 |
| B, right answers | 17 | div_big 4, mixed_longer 4, mul_div_longer 3 (its quota 4, 3 candidates), MATH L1-4 6 | 11 of 17 | the 7 of A1 | 2 | 238 |
| **total** | **40** | 6 | **31 of 40** | | | **480** |

What the bed can show: 31 of 40 questions are one fixed computation, so A1's gains are of the classes "guided by software" or
"written by software"; it cannot show MIP guiding a model's reasoning (`AGENTS.md`, "The test bed must be able to show the claim").
The two `swr_p_sequence` questions and the MATH rows are the only reasoning questions.

**The arms.** The comparison for every `st-*` and `bx-best*` arm is `stack` on the same rows and seeds; `stack` against `control` on A1
and A2. Left out: the arms with reach 0 (section 3); `convsys` and `bx-wp-sentence` (hints: cut with T26 after session 3); `st-factor-fact`
and the wrong-path arms (reach 1: a fork test); the bare MATH points `convention`, `tool`, `fence`, `open`, `open-cr` and the control-base
`bx-*` arms (section 5: on a base with no closer they get stuck; a point is measured on the stack base). Two single-point arms on the
stack base do not exist yet and are proposed, not built: `st-vcc` (`BEST_STACK --verified-candidate-close`) and `st-route`
(`BEST_STACK --system-route`); until they are in `smoke_l4.arm_table()` and through the integration gate, `bx-best` and `bx-best-route`
carry those points.

**The prompt.** Each row keeps the prompt it was missed with (round 9's numeric rows end with `Give the final answer as a single number
in \boxed{} at the end.`). T13 found that line behind the form doubt on `dm_div_big` (11 of 13 wrong answers there held the exact value).
Changing the line would be a prompt change, not a mechanism; if the developer wants it, it is a separate arm on the same rows.

## 5. What session 3's partial records already say (m1, the backup of 21:25; I ran the pairing)

Paired with control on (question, seed): `convention` lost 9 of 14 pairs (7 of 8 questions), `fence` 5 of 15 (3 of 8 questions),
`tool` 4 of 17 (3 of 9 questions), `convsys` 2 of 10 (2 of 6 questions); none won a pair. `st-glued-equals` won 1 of 18 pairs (10
questions; `stdmath-f615384f`), every other `st-*`, `stack` (16 pairs, 8 questions), `best` (16, 8), `best-route`, `open`, `open-cr` lost
0 and won 0. Every lost pair is a `stuck` finish: the bare arms run on control's base (no loop close, no answer close) and the loop is a
meta-loop after the answer, the model repeating a sentence about writing its reply (`I will not use python.`, `I will write the
response now.`); control itself had one such loop. `best` (the stack + convention + fence + the two gated points) lost 0 of 16. So the loss belongs to "a point on a base with no
closer", not to the point on the stack; `convention` is the first-person line in the thinking, not a system line. The earlier count
"8 / 5 / 4 / 1" was an earlier snapshot. Tokens on the same pairs, arm against control: 1.13 (`st-glued-equals`) to 2.35 (`convsys`).

## 6. The split: what the bed can find and what it can claim

- **Every row of bed 3 is a development row.** Its questions were read (T13 read every wrong answer; rules were written from
  token-channel and frozen10). The bed finds gains and faults; it cannot claim them.
- **The claim comes from a miss-selected slice nobody has read**, in two stages, the rule written now:
  1. **Stage 1, a first pass.** A new frozen draw with `scripts/a100/frozen_rows.py` (seed 1128; every id seen so far excluded,
     including bed 3's and `results/fresh-1127`'s): DeepMind `dm_div_big` 120, `dm_simplify_surd` 15, `dm_swr_p_sequence` 15 (150
     rows; the families where the stack misses on record), run with `stack` only, 2 seeds. It needs the DeepMind tarball
     (`extrapolate/arithmetic__div_big` and the others are not on this laptop): the draw is made on the developer's PC or after the
     tarball is fetched (the developer's call).
  2. **The selection, mechanical, before any text is opened:** a row enters if the stack's answer is not right by the exact scorer, or
     finishes `stuck` or `length`, in at least one of its 2 seeds. Only the score bit and the finish are read. On frozen10's rate (the
     stack missed 4 of 15 `div_big` questions) about 32 of the 120 `div_big` rows, plus a few of the others: about 35 questions, the
     size section 7 gives for an 80 % chance to pass at f = 0.5. At f = 0.3 about 95 questions are needed (about 350 `div_big` rows in
     stage 1): if bed 3 shows only a small lead, the first pass is widened before stage 2, or the point is not taken to a claim.
  3. **Stage 2, on the selected rows:** a fresh `stack` and the point arms that showed a lead in bed 3 (at most 3, chosen by the rule
     of section 7 before bed 3 is read), two new seeds; plus a trade-off part: 20 rows of stage 1 the stack got right in both seeds,
     drawn with `random.Random('bed3-C-1128')`. Every comparison is against the fresh `stack` on the same rows and seeds, never against
     stage 1 (selected misses regress toward their mean). The rule: `select_best.py`'s (a lead of at least 2 discordant pairs and a
     one-sided sign test p < 0.05, on the rule score and the exact scorer), then the API reader on the PC.
- **MATH level 5 is never opened.** MATH-500 levels 1-4 cannot carry a claim for the MATH points: 146 unseen questions remain (166 less
  fresh-1127's 20), control misses about 1 answer in 22, so a first pass on all 146 at 2 seeds selects about 10 questions, below the 35
  that section 7 needs at f = 0.5. The MATH points (convention, the Sandbox) are therefore measured for their trade-off only (no right answer
  turned wrong), here and in session 3; a claim on reasoning questions needs a harder unseen set, which is the developer's decision.

## 7. Power

The sign test, one-sided, p < 0.05, with a lead of at least 2 (`select_best.py`): the wins needed out of n discordant pairs are 5 of 5,
6 of 6, 7 of 8, 9 of 10, 10 of 12, 12 of 15, 12 of 16, 15 of 20, 18 of 25, 20 of 30, 26 of 40 (`results/bed3/report.txt`).

Fix rates on record: round 9, the stack against control (General alone right 62, control alone 5 of 240 pairs, PC layer); frozen10,
`--verified-close` by fork, B alone right 3 (rule) or 4 (exact strict) against 0, on 3 questions that are form misses, and 0 against 0
under the hedge + decimal convention (Colab L4; class "written by software"); the stage-3 forks, rewind 6 -> 7 of 16 and loop trim
15 -> 16 of 30 (+1 each). The 1126 fork bank never ran, so no single flag of session 3 has a fix rate on record: **f, the share of the
stack's misses a point fixes, is an assumption** (0.3, 0.5, 0.8 below).

The chance to pass, simulated (`bed3_rows.py`; each (question, seed) pair draws the stack's miss with the question's share p and the
arm's with p (1 - f), independently; p = (misses + 1) / (answers + 2) from the near-current runs where the question ran there, else
from all its stack answers):

| Point on A1 | Questions | f = 0.3: 2 / 4 seeds | f = 0.5: 2 / 4 seeds | f = 0.8: 2 / 4 seeds |
|---|---|---|---|---|
| `--system-route` | 13 | 0.16 / 0.33 | 0.39 / 0.71 | 0.82 / 0.99 |
| `st-verified-close` | 10 | 0.13 / 0.27 | 0.30 / 0.64 | 0.73 / 0.98 |
| `st-closing-line` | 9 | 0.10 / 0.26 | 0.26 / 0.58 | 0.66 / 0.96 |
| `st-loop-trim` | 6 | 0.06 / 0.15 | 0.14 / 0.38 | 0.41 / 0.84 |
| `--verified-candidate-close` | 4 | 0.04 / 0.11 | 0.08 / 0.28 | 0.20 / 0.70 |

So bed 3 at 2 seeds finds a strong point (f about 0.8) and faults; a point of moderate strength (f = 0.5) passes there one time in
three or four; 4 seeds on A1 (section 8) bring that to about 0.6-0.7. Bed 3 is not sized to claim and does not need to be.

**The claim slice** (section 6), p drawn from A1's near-current shares (0.25 to 0.63; selected questions regress, so the shares of the
questions selected on one miss in two seeds are taken as they were measured on record, not as 1): for an 80 % chance to pass at 2 seeds,
**about 15 selected questions at f = 0.8, 35 at f = 0.5 and 95 at f = 0.3**. The 150-row first pass is sized for about 35.

## 8. Cost (Colab L4, the card the rule chose)

Tokens per answer from the records (the stack's mean on the question, else its family's mean in frozen10, the same for every arm: an
assumption; control's stuck answers end at the stuck check, and the arms spent 1.1 to 2.4 times control's tokens on the MATH pilot).
The L4 at 36 in flight: 163.7 tok/s, 3.95 CU per million tokens, 2.33 CU an hour (session-3 plan 0b).

| Run | Answers | Tokens | CU | Minutes on one L4 |
|---|---|---|---|---|
| bed 3, as in section 4 (2 seeds) | 480 | 5.32 M (A1 3.64, A2 0.30, B 1.39) | 21.0 | 542 (9.0 h) |
| bed 3 with 4 seeds on A1 | 690 | 8.96 M | 35.4 | 912 |
| claim stage 1 (150 rows x 2 seeds, `stack`) | 300 | about 2.85 M | about 11.3 | about 290 |
| claim stage 2 (35 selected + 20 right, 2 seeds, 4 arms) | 440 | about 5.6 M | about 22 | about 570 |

The longest answer on record in A1 is 81,566 tokens; at about 4.5 tok/s an answer when 36 are in flight it alone takes about 302
minutes, so a stage's wall time is at least the longest answer's, whatever the total. Several L4 sessions at once (session 3's form)
divide the minutes, not the compute units.

## 9. The nine-item report (draft, for the developer's approval before any run)

1. **How many:** 480 answers = A1 15 rows x 2 seeds x 7 arms (210) + A2 8 x 2 x 2 (32) + B 17 x 2 x 7 (238); 40 distinct questions.
2. **Sets:** DeepMind mathematics v1.0 (`dm_div_big` 13, `dm_mixed_longer` 9, `dm_mul_div_longer` 6, `dm_simplify_surd` 3,
   `dm_swr_p_sequence` 2) and MATH-500 (7 questions, levels 1-4); rows `C:\Users\top00\mip-work\bed3\rows.jsonl`, ids
   `results/bed3/ids.json`.
3. **Difficulty:** rows the stack or control missed on record (A), right answers on record (B); DeepMind interpolate / extrapolate
   modules; MATH levels 1-4.
4. **Kind:** arithmetic, 31 of 40 one fixed computation; probability (2); MATH algebra, number theory, precalculus, prealgebra (7).
5. **Expected time:** 542 minutes on one L4 (5.32 M tokens at 163.7 tok/s, the card smoke's measured rate on the MATH pilot), at least
   302 minutes for the longest answer; longer if DeepMind answers run longer than their records or arms add tokens as on the pilot.
6. **Cards:** Colab L4 (sm_89, the W4A8 build), chosen by the card smoke's rule (3.95 against 9.12 CU per million tokens on the A100).
7. **Engine and build:** llama.cpp `1deefcca3` + the MIP channel patch, built for sm_89 only; Qwen3.5-4B NVFP4 (AxionML) GGUF, KV q8_0,
   `-c` by the slot rule, `--no-cache-idle-slots -cram 0 --prio 2`; label **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**; the Python
   MathBackend on the VM (session 3, 0a).
8. **What and why:** whether each point session 3 tests fixes misses it can reach (A1, against a fresh `stack`), whether the stack still
   beats control where control misses (A1, A2), and whether any arm turns right answers wrong (B). A lead in A1 with nothing lost in B
   sends the point to the claim slice (section 6); a loss in B stops it.
9. **Flags of every arm** (every arm also carries the record-only set `--channel --stream-detect --unified-detect --loop-onset
   --sandbox-gate --exact-score`, which only counts):
   - `control`: none (the model alone through the channel).
   - `stack`: `BEST_STACK`: inline values (`--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join
     --guard-progress`), the loop closers (`--loop-close` puts `</think>` on a thinking loop; `--answer-close` ends a loop in the answer;
     `--early-cycle --shape-cap 1024 --cover-cap 32768`), `--think-only` (steer in the thinking only), `--question-quote` and
     `--question-line` (the question's own words and its fixed computation in the thinking), `--approx-put`, `--answer-rewind 2`,
     `--letter-count`, `--long-value`, `--closed-equation`, `--algorithm-track`, `--repetend`, `--steer-needed`.
   - `st-closing-line`: `stack` + `--closing-line` (at a loop close the question's computation and value as the last line of the
     thinking, then the close).
   - `st-verified-close`: `stack` + `--verified-close` (when the answer close cuts a loop on a fixed computation, the box holds the value
     the model wrote that equals it; software chooses the box).
   - `st-loop-trim`: `stack` + `--loop-trim` (trim repeated rounds before `</think>` at a loop close).
   - `bx-best`: `stack` + `--write-convention think` (a first-person convention line at the start of the thinking)
     `--verified-candidate-close` (a verified candidate closes the thinking) `--wrong-path check` (a false path is stepped back, the
     check opened in the model's manner).
   - `bx-best-route`: `bx-best` + `--system-route` (a question that is one fixed computation is answered by software at once; a
     verified value written; a false answer sent back).

## 10. Assumptions (flagged)

1. Round 9's control misses come from a partial list (stuck answers, and wrong answers beside a General close); its other misses are on
   the developer's PC.
2. A2's six DeepMind rows recovered from the module files use round 9's prompt rule (the `single number` line for numeric modules); their
   text matches the module index (checked on `dm_mixed_longer-9951` and `-2773` and `dm_mul_div_longer-1505`, `-8068`).
3. Tokens per answer: the stack's on record, the same for every arm. The L4's 163.7 tok/s was measured on the MATH pilot's workload.
4. Fix rates of single points: unknown (f assumed); the miss share per question is smoothed from 2 to 18 answers.
5. The claim slice's 35 selected questions assume frozen10's `div_big` miss rate (4 of 15 questions) holds on a new draw.
6. Session 3 m1 was still running at the last backup; its pairs in section 5 are partial.
7. 7 of A1's 15 questions were missed only under the older token-channel flag set; the current stack may get them right (section 2).
8. 3 of A1's rows (`dm_div_big` 535, 565, 9520) are form misses that the hedge + decimal convention scores right (section 2).

## 11. What was run, and by whom

I (the subagent writing this page) ran, on the laptop, CPU only: the inventory of every `records.json` under `results/`,
`mip-work/keep-2026-11-25`, the extracted session-3 backups (`backup-s3/s3m1/latest/*.tar.gz`, `pull-cs-l4`, `pull-cs-a100`, into the
scratchpad) and the card smokes; the pairing of m1's arms with control; the reading of the stuck answers' ends; `bed3_rows.py` (pool,
reach from the stored reports, selection, the power simulation, cost). Read, not rerun: T13's report and reach map, the exact-score
rescore and frozen10's pairs, the route and candidate reach reports, bed 2's README, the decide-layer round-9 files. Nothing was
replayed with `sim_replay.py` (the reach above is the stored reports'), and the unit suite was not run (one new script, no library
code changed).

---

# ชุดทดสอบที่ 3 ชุดจากข้อที่พลาด: ชุดทดสอบที่สร้างจากข้อที่พลาดซึ่งมีบันทึกอยู่แล้ว (2026-11-27)

> **ถูกแทนแล้ว (2026-11-27) ด้วย [ชุดทดสอบที่ 4 ชุดแยกตาม arm](2026-11-27-per-arm-bed-plan.md)** ชุดที่ 3 ให้ทุก arm รันบนแถวเดียวกัน สุ่มแถวสำหรับการแลกเปลี่ยน ไม่แยก loop ตามชนิด ตัด arm ที่ชุดนี้แสดงจุดประสงค์ไม่ได้ และเอา reach มาจากรายงานที่เก็บไว้ การ replay ด้วย flag จริงของแต่ละ arm แสดงว่า trust gate ปฏิเสธการเขียน การปิด และ wrong path ทุกครั้งบน `dm_div_big`, `dm_simplify_surd` และ `dm_swr_p_sequence` ดังนั้น `--verified-close` เข้าถึง 10 ข้อที่ระบุด้านล่างไม่ได้เลย: reach 10 ข้อของ `--verified-close` ในหน้านี้ (หมวด 3 และ 7) ถูกแทนแล้ว (replay ของชุดที่ 4: 0 การเขียนถูกปฏิเสธ 4 ครั้ง; audit ของ 2026-11-28) รายการการรัน (หมวด 1) กลุ่มข้อพลาด (หมวด 2) และ แบบจำลอง power (หมวด 7) ยังใช้ต่อ แถวและตาราง arm ด้านล่างไม่ใช้แล้ว ไม่มีการรันใดในหน้านี้

แผนแม่บท T27 เหตุผล: Colab session 3 ([แผน](2026-11-26-colab-session3-plan.md)) สุ่ม pilot ของ MATH (MATH-500 ระดับ 1-4 จำนวน 20 แถว)
และชุดทดสอบที่ 2 (DeepMind 40 แถว) แบบสุ่ม ซึ่งผิดกฎ `AGENTS.md` "Test with the smallest run that answers the question": อย่าเลือกชุดที่
model ทำได้เกือบหมด ให้รันรอบแรก แล้วรันซ้ำเฉพาะข้อที่พลาดซึ่งกลไกเข้าถึงได้ พร้อม baseline ใหม่บนแถวเดียวกัน แล้วจึงดูการแลกเปลี่ยนบน
ตัวอย่างของคำตอบที่ถูก ผลจริง control ของ m1 ใน session 3 ถูก 21 จาก 22 คำตอบของ pilot จึงไม่มี arm ใดแสดงการได้เพิ่มได้ มีแต่ token
ที่เพิ่ม (+13 % ถึง +135 % เทียบ control บนคู่เดียวกัน) ผู้พัฒนาขอให้ทบทวนทุก benchmark ที่รันมา และออกแบบชุดทดสอบใหม่จากข้อมูลที่ทดสอบ
ไปแล้ว หน้านี้ทำสิ่งนั้น ไม่มีการรัน model ใช้ CPU บน laptop เท่านั้น

Script: [`scripts/pc/bed3_rows.py`](../../scripts/pc/bed3_rows.py) (กฎใน docstring เขียนก่อนเลือกแถวใด) id, family, ระดับ, ส่วน และ
reach: [`results/bed3/ids.json`](../../results/bed3/ids.json) รายงานที่พิมพ์: [`results/bed3/report.txt`](../../results/bed3/report.txt)
แถวที่มีโจทย์และเฉลยอยู่นอก repository ที่ `C:\Users\top00\mip-work\bed3\` (`rows.jsonl` และ `rows-A1.jsonl`, `rows-A2.jsonl`, `rows-B.jsonl`)

## 1. ทุกการรันจริงที่มีบันทึก และอยู่ที่ไหน

ความถูกต้องคือคะแนนตามกฎของ records ส่วน "exact" คือ `rule_now` ของ `results/exact-score/rescore-2026-11-25.json` ที่มี (เท่ากับกฎทุก
การรันด้านล่าง ยกเว้น pc4-base 118 -> 120) การจบ: stop / stuck / length; "คำตอบที่มีการปิด" นับคำตอบที่มี loop close, answer close หรือ
rewind สถานะ: development = ถูกอ่านแล้วและเขียนกฎจากมัน; measured = ชุด frozen ที่อ่านครั้งเดียว

| การรัน | Build | แถว x seed | Arm | สถานะ | ถูก (control ล้วนถ้ามี) | การจบ | Records |
|---|---|---|---|---|---|---|---|
| รอบ 1-8 | 4B bf16 · vLLM · A100 | ต่าง ๆ | best config, control | development | ไม่อยู่ในเครื่องนี้ | - | PC / Drive ของผู้พัฒนา (หาไม่พบที่นี่) |
| รอบ 9, frozen9 (DM 8 module x 10 + MATH-500 L5 x 40) | 4B NVFP4 W4A8 · llama.cpp · PC layer | 120 x 2 | General Style + closers, control | วัดครั้งเดียว ตอนนี้เป็น development | control 161 จาก 240, General 218 (catalog) | control: 73 คำตอบจบ `stuck` ตามการอ่านของ decide layer | PC ของผู้พัฒนา (`r9{a,b}-{gen,ctrl}`) ที่นี่มีแค่ id: `results/decide-layer-r9` |
| DeepMind 160, pc4-base / pc9-handoff | 4B bf16 GGUF · llama.cpp · 5060 Ti (ปิด thinking, greedy, cap 4,096) | 160 x 1 | plain / hand-off `--question-value` | development (arm เก่า) | pc4-base 118 (exact 120) จาก 160; pc9-handoff 156 | pc4-base 139 / 1 / 20 | `results/arithmetic-mode` (ไม่มีข้อความโจทย์) |
| token-channel dev1, dev2 | 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer | 10 x 2 ต่อชุด | a (put เป็นข้อความ), b (channel) | development (T13 อ่านทุกคำตอบผิด) | ไม่มี control; a 20/20 และ 20/20, b 19/20 และ 19/20 | stop ทั้งหมด; คำตอบที่มีการปิด 8 / 9 / 8 / 10 | `results/token-channel/dev1`, `dev2` |
| token-channel miss1 (ข้อที่รอบ 9 พลาด) | เดียวกัน | 16 x 2 | a, b | development | ไม่มี control; a 19/32, b 18/32 | stop ทั้งหมด; คำตอบที่มีการปิด 25 / 22 | `results/token-channel/miss1` |
| รอบ 10 แบบสั้น | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer | 38 คำตอบต่อ arm | A / B / CH | development | rule 25 / 34 / 34 จาก 38, reader 27 / 35 / 36 (catalog; ERRATA MR-67) | - | มีแต่การวิเคราะห์ (`results/round10`) records อยู่ PC ของผู้พัฒนา |
| frozen10 arm CH (a, a2, a3) | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 | 48 x 2 | CH (stack ผ่าน channel) | วัดครั้งเดียว ตอนนี้เป็น development | ไม่มี control; 90 จาก 96 (exact strict 90) | stop ทั้งหมด; คำตอบที่มีการปิด 17 / 15 / 19 | `keep-2026-11-25/f10res` |
| frozen10 arm B (`--verified-close` ด้วย fork) | เดียวกัน | 48 x 2 | B | development | 93 จาก 96 (catalog); B ถูกฝ่ายเดียว 3 (rule) หรือ 4 (exact strict), A ฝ่ายเดียว 0 ทั้งสามข้อคือ `dm_div_big` 535, 565, 9520; 0 ต่อ 0 ภายใต้ convention hedge + decimal | - | ผลต่อคู่ `results/exact-score/f10-pairs-2026-11-25.json` ไม่มี records ในเครื่องนี้ |
| p24 | เดียวกัน | 5 x 2 | CH; CH + relation-put + suppress-wrong; CH + loop-block | development | ไม่มี control; 8 / 9 / 7 จาก 10 | stop ทั้งหมด | `keep-2026-11-25/p24res` |
| fork ขั้น 3 (3B rewind, 3C loop trim) | ผสม: prefix จาก PC layer ต่อบน Colab L4 | 8 และ 15 prefix x 2 | base, treat | development | base 6/16 และ 15/30; treat 7/16 และ 16/30 | stop ทั้งหมด | `keep-2026-11-25/stage3bc_full` |
| L4 smoke 2026-11-25, ขั้นของ session 2 | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 | 2-4 แถว | smoke ของ stack | development | 2/2, 6/8, 2/2, 2/2, 5/7 | stop ทั้งหมด | `keep-2026-11-25/l4-*` |
| card smoke ของ session 3 | Colab L4 (sm_89); Colab A100 40 GB (sm_80 อีกสภาพแวดล้อม) | แถว pilot + bed 2, 12 นาทีต่อระดับ | 12 arm | development | L4 9 จาก 9; A100 43 จาก 44 (control 2/2, bx-control 6/6) | A100: stuck 1 (convention) | `l4-session3/pull-cs-l4`, `pull-cs-a100` |
| session 3 m1 ขั้น `pc` (pilot MATH, 19 arm พร้อมกัน) | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 | 20 x 2 ถูกตัดขณะรัน | 19 arm | ยังรันอยู่ที่ backup ล่าสุด (21:25) | **control 21 จาก 22** (11 ข้อ); arm อื่นในหมวด 5 | control 21 / 1 / 0 | `backup-s3/s3m1/latest/pc.partial.tar.gz` |
| session 3 m2-m4 (13 arm ของ bed 2) | - | - | - | **ไม่เคยรัน**: ขอ VM ถูกปฏิเสธทุกครั้ง (m2 54 ครั้ง) | - | - | `l4-session3/pull-m2..m4/driver.log` |
| session 3 m5 (ขั้นสุดท้ายบน `results/fresh-1127`) | - | - | - | ไม่ได้รัน 60 แถวยังไม่มีใครอ่าน | - | - | - |
| fork bank 1126, gate ของ candidate-reach | ไม่มี model (dry run บน server ปลอม) | - | - | ไม่ใช่การรันจริง | - | - | `mip-work/fork-bank-1126*`, `candidate-reach/gate*` |

control ล้วนในเครื่องนี้: control ของ m1 (22 คำตอบ), card smoke (8), pc4-base (bf16 ปิด thinking: อีก build อีกเงื่อนไข) และ control ของรอบ 9
ผ่าน id เท่านั้น records อื่นทั้งหมดเป็น arm ของ MIP

โฟลเดอร์ที่ดูแล้วไม่มีการรันจริง: `mip-work/math500/census` (MATH-500 105 ข้อพร้อมการอ่านของ census ไม่มี model), `math500/heldout-1126`
(100 id), `math500/sandbox-rows` (ไฟล์แถว: smoke 2, pilot 20, main 68), `review-round2` (ไฟล์โจทย์สำหรับ reach ของ route ไม่มี model),
`gate-cpu-1127` (แผน gate บน VM แบบ CPU; `pull` ว่าง), `fork-bank-1126-r2` (20 fork ไม่เคยรัน)

## 2. กลุ่มข้อที่พลาด

ข้อที่พลาดคือคำตอบผิดตาม exact scorer หรือจบแบบ `stuck` หรือ `length` ไม่รวม build ต่างกัน MATH-500 ระดับ 5 ไม่อยู่ในส่วนใดเลย
(เป็นสำรอง) และไม่รวม id ของ `results/fresh-1127` (แถวของขั้นสุดท้ายที่ยังไม่มีใครอ่าน)

**4B NVFP4 W4A8, arm ที่มี stack ของ MIP (PC layer และ Colab L4): 15 ข้อ 5 family = ส่วน A1**

| ข้อ | stack พลาด / คำตอบที่บันทึก | token เฉลี่ย | การคำนวณตายตัวหนึ่งครั้ง | class ของ T13 | reach ของ T13 |
|---|---|---|---|---|---|
| dm_div_big-1395 | 1 / 4 | 39,139 | ใช่ | 5 | I1, I6, I6+fact, L5/G5, verified-close |
| dm_div_big-2783 | 4 / 18 | 31,610 | ใช่ | 4, 5 | I1, I6, I6+fact, L3, verified-close |
| dm_div_big-4138 | 8 / 10 | 12,729 | ใช่ | 4, 5 | I1, I2, I6, I6+fact, L3, verified-close |
| dm_div_big-5070 | 3 / 4 | 22,243 | ใช่ | 4, 5 | I1, I6, I6+fact, L3, verified-close |
| dm_div_big-535 | 2 / 6 | 14,564 | ใช่ | 4 | I1, I6+fact, verified-close |
| dm_div_big-565 | 3 / 5 | 11,058 | ใช่ | 4 | I1, I6, I6+fact, verified-close |
| dm_div_big-7616 | 1 / 2 | 10,475 | ใช่ | 2 | - |
| dm_div_big-9520 | 3 / 6 | 11,209 | ใช่ | 4 | I1, I6, I6+fact, verified-close |
| dm_div_big-9991 | 2 / 4 | 12,310 | ใช่ | 5 | I1, I2, I6, I6+fact, L3, verified-close |
| dm_mixed_longer-9951 | 1 / 4 | 8,419 | ใช่ | 2 | D2, D8, I6, verified-close |
| dm_mul_div_longer-8068 | 1 / 6 | 14,258 | ใช่ | 3 | I6, L4 |
| dm_simplify_surd-3480 | 1 / 4 | 22,666 | ใช่ | 2, 5 | L4, verified-close |
| dm_simplify_surd-9937 | 2 / 14 | 28,997 | ใช่ | 2 | L4 |
| dm_swr_p_sequence-3480 | 2 / 4 | 7,254 | ไม่ | 2 | letter-count |
| dm_swr_p_sequence-9951 | 1 / 4 | 12,922 | ไม่ | 2 | letter-count |

ที่ stack พลาดแต่ไม่นำเข้า: MATH-500 ระดับ 5 อีก 5 ข้อ (token-channel miss1) fork (build ผสม) พลาด 11 ข้อ ทั้งหมดอยู่ในรายการนี้หรือเป็นระดับ 5

**เป็นข้อที่ stack ปัจจุบันพลาดหรือไม่** arm ของ token-channel (PC layer) ใช้ชุด flag ที่เก่ากว่า: ไม่มี `--letter-count`, `--answer-rewind`,
`--question-line` ซึ่งทั้งสามอยู่ใน `BEST_STACK` การรัน CH บน Colab L4 (frozen10, p24, L4 smoke) มีครบ พลาดภายใต้การรันที่ใกล้ปัจจุบัน 8 ข้อ
(`dm_div_big` 2783 1 จาก 6, 4138 4 จาก 6, 535 2 จาก 6, 565 3 จาก 5, 7616 1 จาก 2, 9520 3 จาก 6; `dm_mul_div_longer-8068` 1 จาก 6;
`dm_simplify_surd-9937` 1 จาก 6) พลาดเฉพาะภายใต้ arm ของ token-channel และไม่เคยรันบน stack ที่ใกล้ปัจจุบัน 7 ข้อ (`dm_div_big` 1395, 5070,
9991; `dm_mixed_longer-9951`; `dm_simplify_surd-3480`; `dm_swr_p_sequence` 3480 และ 9951 ซึ่งคำตอบผิดเกิดตอนปิดการนับตัวอักษร) `stack` ใหม่
อาจตอบ 7 ข้อนั้นถูกแล้ว arm `stack` ของชุดนี้จะบอกเอง และการคำนวณ power ด้านล่างใช้ p จากการรันที่ใกล้ปัจจุบันเมื่อข้อนั้นเคยรันที่นั่น

**สามแถวเป็นการพลาดเรื่องรูปแบบ** `dm_div_big` 535, 565 และ 9520 มีค่าของเฉลยอยู่ในจำนวนคละหรือการตอบสองรูปที่ถูกทั้งคู่ (T13 class 4)
ภายใต้ convention hedge + decimal arm A ของ frozen10 ตอบถูก และการชนะสามครั้งของ `--verified-close` ที่นั่นหายไป
(`results/exact-score/f10-pairs-2026-11-25.json`) การได้บนแถวเหล่านี้คือการเปลี่ยนรูปแบบ รายงานทั้งตาม exact strict และตาม convention
hedge + decimal เคียงกันจนกว่าผู้พัฒนาจะตัดสินเรื่อง convention

**4B NVFP4 W4A8, control ล้วน: ส่วน A2 8 ข้อที่ไม่อยู่ใน A1** control ของรอบ 9 (PC layer; id จาก `results/decide-layer-r9` รายการบางส่วน:
คำตอบที่จบ `stuck` และคำตอบที่ผิดตรงที่ arm General ปิด) พลาด 47 ข้อใน 9 family: DeepMind 31 (`dm_div_big` 7, `dm_simplify_surd` 7,
`dm_mixed_longer` 5, `dm_swr_p_sequence` 4, `dm_conversion` 3, `dm_div_remainder` 3, `dm_mul_div_longer` 2) และ MATH ระดับ 5 16 (ไม่นำเข้า)
ใน 31 ข้อ อยู่ใน A1 แล้ว 10 มีโจทย์และเฉลยในเครื่องนี้อีก 7 (`dm_mixed_longer` 1391, 3480, 4125, 5053 และ `dm_mul_div_longer` 1395, 5942
จากไฟล์ module ของ DeepMind ตามกฎ prompt ของรอบ 9; `dm_simplify_surd-2773` จาก token-channel) อีก 14 ไม่อยู่ในเครื่องนี้ (`dm_conversion` 3,
`dm_div_big` 1505 และ 5942, `dm_div_remainder` 3, `dm_simplify_surd` 1391, 5053, 5920, 926, `dm_swr_p_sequence` 5053, 5920: ต้องใช้ PC
ของผู้พัฒนาหรือ tarball ของ DeepMind) control ของ m1 พลาด 1 ข้อ (`stdmath-f615384f` ระดับ 2 จบ `stuck` ที่ 8,192 token: ได้คำตอบแล้วแต่
วนพิมพ์ `I'll write the response.` เป็นการวนหลังได้คำตอบ ไม่ใช่ค่าผิด)

**Colab L4 ข้อที่ arm ทำพลาดเองบนข้อที่ control ถูก** (m1, arm เปล่าที่ไม่มีตัวปิด): MATH 8 ข้อ (ระดับ 1-3) ทุกข้อเป็นการวน `stuck`
ไม่ใช่ข้อที่ baseline พลาด สี่ข้อในนั้นถูกสุ่มเข้าส่วน B (หมวด 4) เป็นคำตอบถูกที่รู้ว่ามี point ทำให้เสีย

**4B bf16 GGUF ปิด thinking (pc4-base):** 40 ข้อใน 4 family `dmx_*` อีก build อีกเงื่อนไข ไม่มีข้อความโจทย์: รายงานไว้ ไม่เลือก

## 3. Reach ของแต่ละกลไก (บนส่วน A นับข้อและ family)

อ่านจากรายงานที่เก็บไว้ ไม่ได้ replay ใหม่: reach ต่อคำตอบของ T13 (`results/wrong-answers/2026-11-25.json`), route (a)
(`results/token-channel/route-reach-round2.txt`, `candidate-reach.txt`), README ของ bed 2 reach คือที่ที่การกระทำลงได้ ไม่ใช่การได้

| กลไก (arm ของ session 3) | กฎ | ข้อ | Family |
|---|---|---|---|
| stack เทียบ control (`stack`) | control พลาดแบบวน `stuck` | 18 | div_big 5, mixed_longer 5, simplify_surd 3, swr 2, mul_div_longer 2, MATH 1 |
| `--system-route` (`bx-route`, `best-route`) | การคำนวณตายตัวที่อ่านได้แน่นอน (route (a)); software เขียนคำตอบ | 13 | div_big 9, mixed_longer 1, mul_div_longer 1, simplify_surd 2 |
| `--verified-close` (`st-verified-close`) | T13 `verified-close`; software เขียนคำตอบ | 10 | div_big 8, mixed_longer 1, simplify_surd 1 |
| `--closing-line` (`st-closing-line`, I6) | T13 `I6` | 9 | div_big 7, mixed_longer 1, mul_div_longer 1 |
| `--loop-trim` (`st-loop-trim`) | T13 class 5 (คำตอบตามหลังการปิด) | 6 | div_big 5, simplify_surd 1 |
| `--verified-candidate-close` (`bx-vcc`; อยู่ใน `best`) | T13 `L3` (ถูกแทนด้วย G12) | 4 | div_big 4 |
| `--factor-fact` (`st-factor-fact`) | T13 `L5/G5` | 1 | div_big 1 |
| `--wrong-path` check / fact / silent (`bx-wp-*`; check อยู่ใน `best`) | T13 `D2` / `D8` | 1 | mixed_longer 1 |
| `--stream-act`, `--glued-equals`, `--two-evaluators`, `--relation-put`, `--suppress-wrong` | T13: 0; ไม่ถึงคำตอบผิดใดที่มีบันทึก | **0** | - |
| `--write-convention` think / system, `--sandbox-available` tool / fence, `--sandbox-open`, `--close-repeat` | MATH ระดับ 1-4 ที่พลาดด้วยวิธีหรือการอ่านโจทย์ (class 6) หรือ G1 | **0** | - |

การครอบคลุมแคบก็ยังเป็นการครอบคลุม (`AGENTS.md`): `--factor-fact` และ `--wrong-path` ยังสร้างไว้ ข้อเดียวของแต่ละตัวเป็นงานของ fork test
(T11) ไม่ใช่ของชุดทดสอบ เพราะ 1 ข้อให้คู่ที่ต่างกันได้มากสุด 2-4 คู่ แต่ต้องมีอย่างน้อย 5

## 4. ชุดทดสอบ (กฎกำหนดก่อนเลือกแถวใด)

**การเลือก** (`scripts/pc/bed3_rows.py`): A1 = ทุกข้อที่ arm stack ของ MIP (token-channel a / b, frozen10, p24, L4 smoke) ของ build NVFP4
พลาดอย่างน้อยหนึ่งครั้ง; A2 = ทุกข้อที่ control ล้วนพลาดอย่างน้อยหนึ่งครั้ง ที่ไม่อยู่ใน A1; B = ข้อที่ทุกคำตอบที่บันทึกถูกโดยไม่มีการปิด
ไม่อยู่ใน A สุ่มด้วย `random.Random('bed3-B-1128')`: DeepMind 12 ตามสัดส่วน family ของ frozen10 (เศษเหลือมากที่สุด; เศษทั้งสี่เท่ากันที่ 0.75
และตัดสินตามลำดับที่ family ปรากฏใน pool ครั้งแรก: โควตา `div_big` 4, `mixed_longer` 4, `mul_div_longer` 4, `simplify_surd` 0;
`mul_div_longer` มีตัวเลือก 3 จึงได้ 11) และ MATH 6 จากแถว pilot ที่ control ของ m1 ถูกทุกคำตอบที่จบ ไม่เคยนำเข้า: ระดับ 5, id ของ
fresh-1127, ข้อที่ไม่มีโจทย์และเฉลยในเครื่องนี้ ตัวเลือกแถวถูกรันหนึ่งครั้งไปที่โฟลเดอร์ scratch ก่อนเขียนหน้านี้ (หลังจากนั้นแก้การนับรายการ
ของรอบ 9 เพิ่มการจำลอง power และการพิมพ์ค่าใช้จ่าย ไม่มีกฎใดเปลี่ยน แถวเหมือนเดิม)

| ส่วน | ข้อ | Family | การคำนวณตายตัว | Arm | Seed | คำตอบ |
|---|---|---|---|---|---|---|
| A1 ข้อที่ stack พลาด | 15 | div_big 9, simplify_surd 2, swr_p_sequence 2, mixed_longer 1, mul_div_longer 1 | 13 จาก 15 | 7: `control`, `stack`, `st-closing-line`, `st-verified-close`, `st-loop-trim`, `bx-best`, `bx-best-route` | 2 | 210 |
| A2 ข้อที่ control พลาด | 8 | mixed_longer 4, mul_div_longer 2, simplify_surd 1, MATH L2 1 | 7 จาก 8 | 2: `control`, `stack` | 2 | 32 |
| B คำตอบที่ถูก | 17 | div_big 4, mixed_longer 4, mul_div_longer 3 (โควตา 4 มีตัวเลือก 3), MATH L1-4 6 | 11 จาก 17 | 7 ตัวเดียวกับ A1 | 2 | 238 |
| **รวม** | **40** | 6 | **31 จาก 40** | | | **480** |

ชุดนี้แสดงได้อะไร: 31 จาก 40 ข้อเป็นการคำนวณตายตัว การได้ใน A1 จึงเป็น class "guided by software" หรือ "written by software"
แสดงการที่ MIP นำการให้เหตุผลของ model ไม่ได้ (`AGENTS.md` "The test bed must be able to show the claim") มีเพียง `swr_p_sequence`
2 ข้อและแถว MATH ที่เป็นโจทย์ต้องให้เหตุผล

**Arm** ทุก `st-*` และ `bx-best*` เทียบกับ `stack` บนแถวและ seed เดียวกัน; `stack` เทียบ `control` บน A1 และ A2 ที่ไม่ใส่: arm ที่ reach 0
(หมวด 3); `convsys` และ `bx-wp-sentence` (hint: ตัดด้วย T26 หลัง session 3); `st-factor-fact` และ arm wrong-path (reach 1: ใช้ fork test);
point ของ MATH แบบเปล่า `convention`, `tool`, `fence`, `open`, `open-cr` และ arm `bx-*` บนฐาน control (หมวด 5: บนฐานที่ไม่มีตัวปิดจะ stuck;
point วัดบนฐาน stack) arm point เดี่ยวบนฐาน stack สองตัวยังไม่มี เสนอไว้แต่ยังไม่สร้าง: `st-vcc` (`BEST_STACK --verified-candidate-close`)
และ `st-route` (`BEST_STACK --system-route`) จนกว่าจะอยู่ใน `smoke_l4.arm_table()` และผ่าน integration gate ให้ `bx-best` และ
`bx-best-route` ถือ point เหล่านั้น

**Prompt** แต่ละแถวใช้ prompt เดิมที่เคยพลาด (แถวตัวเลขของรอบ 9 ลงท้ายด้วย `Give the final answer as a single number in \boxed{} at the
end.`) T13 พบว่าบรรทัดนี้อยู่เบื้องหลังความลังเลเรื่องรูปแบบใน `dm_div_big` (11 จาก 13 คำตอบผิดที่นั่นมีค่าที่แน่นอนอยู่แล้ว) การเปลี่ยนบรรทัด
เป็นการเปลี่ยน prompt ไม่ใช่กลไก ถ้าผู้พัฒนาต้องการให้เป็น arm แยกบนแถวเดียวกัน

## 5. สิ่งที่ records บางส่วนของ session 3 บอกแล้ว (m1, backup 21:25; ผู้เขียนจับคู่เอง)

จับคู่กับ control บน (ข้อ, seed): `convention` เสีย 9 จาก 14 คู่ (7 จาก 8 ข้อ), `fence` 5 จาก 15 (3 จาก 8 ข้อ), `tool` 4 จาก 17 (3 จาก 9 ข้อ),
`convsys` 2 จาก 10 (2 จาก 6 ข้อ) ไม่ชนะคู่ใด `st-glued-equals` ชนะ 1 จาก 18 คู่ (10 ข้อ; `stdmath-f615384f`) ส่วน `st-*` อื่น `stack` (16 คู่
8 ข้อ) `best` (16, 8) `best-route` `open` `open-cr` ไม่เสียและไม่ชนะ ทุกคู่ที่เสียจบ `stuck`: arm เปล่ารันบนฐานของ control (ไม่มี loop close
ไม่มี answer close) และการวนเป็นการวนหลังได้คำตอบ model พิมพ์ประโยคเรื่องการเขียนคำตอบซ้ำ (`I will not use python.`, `I will write the
response now.`) control เองก็มีหนึ่งครั้ง `best` (stack + convention + fence + สอง point ที่ผ่าน gate) เสีย 0 จาก 16 ดังนั้นการเสียเป็นของ
"point บนฐานที่ไม่มีตัวปิด" ไม่ใช่ของ point บน stack และ `convention` คือบรรทัดบุรุษที่หนึ่งใน thinking ไม่ใช่ system line ตัวเลข
"8 / 5 / 4 / 1" ก่อนหน้านี้มาจาก snapshot ที่เก่ากว่า token บนคู่เดียวกัน arm เทียบ control: 1.13 (`st-glued-equals`) ถึง 2.35 (`convsys`) เท่า

## 6. การแบ่ง: ชุดนี้หาอะไรได้ และอ้างอะไรได้

- **ทุกแถวของชุดที่ 3 เป็นแถว development** ข้อเหล่านี้ถูกอ่านแล้ว (T13 อ่านทุกคำตอบผิด; มีกฎเขียนจาก token-channel และ frozen10)
  ชุดนี้หาการได้และข้อบกพร่องได้ แต่อ้างผลไม่ได้
- **การอ้างผลต้องมาจากชุดที่เลือกจากข้อพลาดซึ่งยังไม่มีใครอ่าน** สองขั้น กฎเขียนไว้ตอนนี้:
  1. **ขั้น 1 รอบแรก:** สุ่ม frozen ชุดใหม่ด้วย `scripts/a100/frozen_rows.py` (seed 1128 ตัดทุก id ที่เคยเห็น รวมของชุดที่ 3 และ
     `results/fresh-1127`): DeepMind `dm_div_big` 120, `dm_simplify_surd` 15, `dm_swr_p_sequence` 15 (150 แถว; family ที่ stack พลาดตามบันทึก)
     รัน `stack` อย่างเดียว 2 seed ต้องใช้ tarball ของ DeepMind (`extrapolate/arithmetic__div_big` และตัวอื่นไม่มีใน laptop) สุ่มบน PC ของผู้พัฒนา
     หรือหลังดาวน์โหลด tarball (ผู้พัฒนาตัดสิน)
  2. **การเลือก ทำแบบกลไก ก่อนเปิดข้อความใด:** แถวเข้าเมื่อคำตอบของ stack ไม่ถูกตาม exact scorer หรือจบ `stuck` / `length` ในอย่างน้อย 1 จาก
     2 seed อ่านเพียงบิตคะแนนและการจบ ตามอัตราของ frozen10 (stack พลาด 4 จาก 15 ข้อ `div_big`) ได้ราว 32 จาก 120 แถว `div_big` และอีกเล็กน้อย
     จาก family อื่น: ราว 35 ข้อ ซึ่งเป็นขนาดที่หมวด 7 ให้สำหรับโอกาสผ่าน 80 % ที่ f = 0.5 ที่ f = 0.3 ต้องราว 95 ข้อ (ราว 350 แถว `div_big`
     ในขั้น 1): ถ้าชุดที่ 3 แสดงการนำเพียงเล็กน้อย ให้ขยายรอบแรกก่อนขั้น 2 หรือไม่นำ point นั้นไปอ้างผล
  3. **ขั้น 2 บนแถวที่เลือก:** `stack` ใหม่และ arm point ที่นำในชุดที่ 3 (ไม่เกิน 3 ตัว เลือกด้วยกฎของหมวด 7 ก่อนอ่านชุดที่ 3) สอง seed ใหม่
     พร้อมส่วนแลกเปลี่ยน: 20 แถวของขั้น 1 ที่ stack ถูกทั้งสอง seed สุ่มด้วย `random.Random('bed3-C-1128')` ทุกการเทียบทำกับ `stack` ใหม่บนแถว
     และ seed เดียวกัน ไม่เทียบกับขั้น 1 (ข้อที่เลือกเพราะพลาดจะถอยเข้าหาค่าเฉลี่ย) กฎ: ของ `select_best.py` (นำอย่างน้อย 2 คู่และ sign test
     ด้านเดียว p < 0.05 ทั้งคะแนนตามกฎและ exact scorer) แล้วตามด้วย API reader บน PC
- **MATH ระดับ 5 ไม่เปิดเด็ดขาด** MATH-500 ระดับ 1-4 รับการอ้างผลของ point ฝั่ง MATH ไม่ได้: เหลือ 146 ข้อที่ไม่เคยเห็น (166 ลบ 20 ของ
  fresh-1127) control พลาดราว 1 ใน 22 คำตอบ รอบแรกทั้ง 146 ข้อ 2 seed จะได้ราว 10 ข้อ ต่ำกว่า 35 ที่หมวด 7 ต้องการที่ f = 0.5 point ของ MATH
  (convention, Sandbox) จึงวัดได้เพียงการแลกเปลี่ยน (ไม่มีคำตอบถูกกลายเป็นผิด) ที่นี่และใน session 3 การอ้างผลบนโจทย์ที่ต้องให้เหตุผลต้องใช้
  ชุดที่ยากกว่าและยังไม่เคยเห็น ซึ่งเป็นการตัดสินของผู้พัฒนา

## 7. Power

sign test ด้านเดียว p < 0.05 และนำอย่างน้อย 2 (`select_best.py`): จำนวนชนะที่ต้องการจาก n คู่ที่ต่างกันคือ 5 จาก 5, 6 จาก 6, 7 จาก 8,
9 จาก 10, 10 จาก 12, 12 จาก 15, 12 จาก 16, 15 จาก 20, 18 จาก 25, 20 จาก 30, 26 จาก 40 (`results/bed3/report.txt`)

อัตราการแก้ที่มีบันทึก: รอบ 9 stack เทียบ control (General ถูกฝ่ายเดียว 62, control ฝ่ายเดียว 5 จาก 240 คู่, PC layer); frozen10
`--verified-close` ด้วย fork B ถูกฝ่ายเดียว 3 (rule) หรือ 4 (exact strict) ต่อ 0 บน 3 ข้อที่เป็นการพลาดเรื่องรูปแบบ และ 0 ต่อ 0 ภายใต้
convention hedge + decimal (Colab L4; class "written by software"); fork ขั้น 3 rewind 6 -> 7 จาก 16 และ loop trim 15 -> 16 จาก 30 (+1 ต่อชุด)
fork bank 1126 ไม่เคยรัน จึงไม่มี flag เดี่ยวใดของ session 3 ที่มีอัตราการแก้บันทึกไว้: **f สัดส่วนของข้อที่ stack พลาดซึ่ง point แก้ได้ เป็นสมมติฐาน**
(0.3, 0.5, 0.8 ด้านล่าง)

โอกาสผ่าน จากการจำลอง (`bed3_rows.py`; แต่ละคู่ (ข้อ, seed) สุ่มการพลาดของ stack ด้วยสัดส่วน p ของข้อนั้น และของ arm ด้วย p (1 - f) อย่างอิสระ;
p = (พลาด + 1) / (คำตอบ + 2) จากการรันที่ใกล้ปัจจุบันเมื่อข้อนั้นเคยรันที่นั่น ไม่เช่นนั้นจากคำตอบ stack ทั้งหมดของข้อ):

| Point บน A1 | ข้อ | f = 0.3: 2 / 4 seed | f = 0.5: 2 / 4 seed | f = 0.8: 2 / 4 seed |
|---|---|---|---|---|
| `--system-route` | 13 | 0.16 / 0.33 | 0.39 / 0.71 | 0.82 / 0.99 |
| `st-verified-close` | 10 | 0.13 / 0.27 | 0.30 / 0.64 | 0.73 / 0.98 |
| `st-closing-line` | 9 | 0.10 / 0.26 | 0.26 / 0.58 | 0.66 / 0.96 |
| `st-loop-trim` | 6 | 0.06 / 0.15 | 0.14 / 0.38 | 0.41 / 0.84 |
| `--verified-candidate-close` | 4 | 0.04 / 0.11 | 0.08 / 0.28 | 0.20 / 0.70 |

ชุดที่ 3 ที่ 2 seed จึงหา point ที่แรง (f ราว 0.8) และข้อบกพร่องได้ point ที่แรงปานกลาง (f = 0.5) ผ่านที่นั่นราวหนึ่งในสามหรือสี่ครั้ง 4 seed บน A1
(หมวด 8) ทำให้เป็นราว 0.6-0.7 ชุดที่ 3 ไม่ได้มีขนาดสำหรับอ้างผล และไม่จำเป็นต้องมี

**ชุดอ้างผล** (หมวด 6) p สุ่มจากสัดส่วนที่ใกล้ปัจจุบันของ A1 (0.25 ถึง 0.63; ข้อที่เลือกจะถอยเข้าหาค่าเฉลี่ย จึงใช้สัดส่วนตามที่วัดได้ในบันทึก
ไม่ใช่ 1): เพื่อโอกาสผ่าน 80 % ที่ 2 seed ต้องมี **ข้อที่เลือกราว 15 ที่ f = 0.8, 35 ที่ f = 0.5 และ 95 ที่ f = 0.3** รอบแรก 150 แถวกำหนดไว้สำหรับราว 35

## 8. ค่าใช้จ่าย (Colab L4 การ์ดที่กฎเลือก)

token ต่อคำตอบจาก records (ค่าเฉลี่ยของ stack บนข้อนั้น หรือของ family ใน frozen10 เท่ากันทุก arm: เป็นสมมติฐาน; คำตอบ stuck ของ control
จบที่การตรวจ stuck และบน pilot ของ MATH arm ใช้ token 1.1 ถึง 2.4 เท่าของ control) L4 ที่ 36 คำตอบพร้อมกัน: 163.7 tok/s, 3.95 CU ต่อล้าน
token, 2.33 CU ต่อชั่วโมง (แผน session 3 หมวด 0b)

| การรัน | คำตอบ | Token | CU | นาทีบน L4 หนึ่งเครื่อง |
|---|---|---|---|---|
| ชุดที่ 3 ตามหมวด 4 (2 seed) | 480 | 5.32 M (A1 3.64, A2 0.30, B 1.39) | 21.0 | 542 (9.0 ชม.) |
| ชุดที่ 3 กับ 4 seed บน A1 | 690 | 8.96 M | 35.4 | 912 |
| ชุดอ้างผล ขั้น 1 (150 แถว x 2 seed, `stack`) | 300 | ราว 2.85 M | ราว 11.3 | ราว 290 |
| ชุดอ้างผล ขั้น 2 (ที่เลือก 35 + ถูก 20, 2 seed, 4 arm) | 440 | ราว 5.6 M | ราว 22 | ราว 570 |

คำตอบที่ยาวที่สุดที่บันทึกใน A1 คือ 81,566 token ที่ราว 4.5 tok/s ต่อคำตอบเมื่อมี 36 คำตอบพร้อมกัน ตัวเดียวใช้ราว 302 นาที เวลาจริงของขั้นหนึ่ง
จึงไม่น้อยกว่าคำตอบที่ยาวที่สุด ไม่ว่าผลรวมจะเป็นเท่าใด เปิด L4 หลาย session พร้อมกัน (รูปแบบของ session 3) แบ่งนาทีได้ ไม่ลด CU

## 9. รายงาน 9 ข้อ (ร่าง ให้ผู้พัฒนาอนุมัติก่อนรันใด)

1. **จำนวน:** 480 คำตอบ = A1 15 แถว x 2 seed x 7 arm (210) + A2 8 x 2 x 2 (32) + B 17 x 2 x 7 (238); 40 ข้อ
2. **ชุด:** DeepMind mathematics v1.0 (`dm_div_big` 13, `dm_mixed_longer` 9, `dm_mul_div_longer` 6, `dm_simplify_surd` 3, `dm_swr_p_sequence` 2)
   และ MATH-500 (7 ข้อ ระดับ 1-4); แถว `C:\Users\top00\mip-work\bed3\rows.jsonl`, id `results/bed3/ids.json`
3. **ความยาก:** ข้อที่ stack หรือ control เคยพลาด (A) และคำตอบที่เคยถูก (B); module interpolate / extrapolate ของ DeepMind; MATH ระดับ 1-4
4. **ชนิด:** เลขคณิต 31 จาก 40 เป็นการคำนวณตายตัว; ความน่าจะเป็น 2; MATH algebra, number theory, precalculus, prealgebra 7
5. **เวลาที่คาด:** 542 นาทีบน L4 หนึ่งเครื่อง (5.32 M token ที่ 163.7 tok/s อัตราที่ card smoke วัดได้บน pilot MATH) อย่างน้อย 302 นาทีสำหรับ
   คำตอบที่ยาวที่สุด นานขึ้นถ้าคำตอบ DeepMind ยาวกว่าที่บันทึกหรือ arm เพิ่ม token เหมือนบน pilot
6. **การ์ด:** Colab L4 (sm_89, build W4A8) เลือกตามกฎของ card smoke (3.95 เทียบ 9.12 CU ต่อล้าน token บน A100)
7. **Engine และ build:** llama.cpp `1deefcca3` + patch MIP channel build สำหรับ sm_89 เท่านั้น; Qwen3.5-4B NVFP4 (AxionML) GGUF, KV q8_0,
   `-c` ตามกฎ slot, `--no-cache-idle-slots -cram 0 --prio 2`; ป้าย **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**; MathBackend แบบ Python บน
   VM (session 3 หมวด 0a)
8. **ทดสอบอะไร ทำไม:** แต่ละ point ที่ session 3 ทดสอบแก้ข้อพลาดที่มันเข้าถึงได้หรือไม่ (A1 เทียบ `stack` ใหม่) stack ยังชนะ control ตรงที่
   control พลาดหรือไม่ (A1, A2) และมี arm ใดทำคำตอบถูกให้ผิดหรือไม่ (B) นำใน A1 และไม่เสียใน B ส่ง point ไปชุดอ้างผล (หมวด 6) เสียใน B หยุด point
9. **Flag ของทุก arm** (ทุก arm มีชุดบันทึกอย่างเดียว `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score`
   ซึ่งนับเท่านั้น):
   - `control`: ไม่มี (model ล้วนผ่าน channel)
   - `stack`: `BEST_STACK`: ค่าแทรกในบรรทัด (`--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join
     --guard-progress`), ตัวปิดการวน (`--loop-close` ใส่ `</think>` เมื่อ thinking วน; `--answer-close` จบการวนในคำตอบ; `--early-cycle
     --shape-cap 1024 --cover-cap 32768`), `--think-only` (steer เฉพาะใน thinking), `--question-quote` และ `--question-line` (คำของโจทย์และ
     การคำนวณตายตัวของโจทย์ใน thinking), `--approx-put`, `--answer-rewind 2`, `--letter-count`, `--long-value`, `--closed-equation`,
     `--algorithm-track`, `--repetend`, `--steer-needed`
   - `st-closing-line`: `stack` + `--closing-line` (เมื่อปิดการวน การคำนวณของโจทย์และค่าของมันเป็นบรรทัดสุดท้ายของ thinking แล้วจึงปิด)
   - `st-verified-close`: `stack` + `--verified-close` (เมื่อ answer close ตัดการวนบนการคำนวณตายตัว กล่องคำตอบใส่ค่าที่ model เขียนเองซึ่งเท่ากับ
     การคำนวณนั้น; software เลือกกล่อง)
   - `st-loop-trim`: `stack` + `--loop-trim` (ตัดรอบที่ซ้ำก่อน `</think>` เมื่อปิดการวน)
   - `bx-best`: `stack` + `--write-convention think` (บรรทัด convention บุรุษที่หนึ่งที่ต้น thinking) `--verified-candidate-close` (ค่าที่ตรวจ
     แล้วว่าถูกปิด thinking) `--wrong-path check` (ทางที่ผิดถูกถอยกลับ การตรวจเปิดในลักษณะของ model)
   - `bx-best-route`: `bx-best` + `--system-route` (โจทย์ที่เป็นการคำนวณตายตัวหนึ่งครั้ง software ตอบทันที; ค่าที่ตรวจแล้วถูกเขียน; คำตอบที่ผิดถูก
     ส่งกลับ)

## 10. สมมติฐาน (ระบุไว้)

1. ข้อที่ control ของรอบ 9 พลาดมาจากรายการบางส่วน (คำตอบที่ stuck และคำตอบผิดตรงที่ General ปิด) ที่เหลืออยู่บน PC ของผู้พัฒนา
2. แถว DeepMind หกแถวของ A2 ที่กู้จากไฟล์ module ใช้กฎ prompt ของรอบ 9 (บรรทัด `single number` สำหรับ module ตัวเลข) ข้อความตรงกับ index
   ของ module (ตรวจกับ `dm_mixed_longer-9951` และ `-2773` และ `dm_mul_div_longer-1505`, `-8068`)
3. token ต่อคำตอบเท่ากันทุก arm ตามของ stack ที่บันทึก ความเร็ว 163.7 tok/s ของ L4 วัดบนงานของ pilot MATH
4. อัตราการแก้ของ point เดี่ยวไม่ทราบ (สมมติ f) สัดส่วนการพลาดต่อข้อปรับเรียบจาก 2 ถึง 18 คำตอบ
5. ชุดอ้างผล 35 ข้อสมมติว่าอัตราพลาดของ `div_big` ใน frozen10 (4 จาก 15 ข้อ) คงอยู่ในชุดใหม่
6. m1 ของ session 3 ยังรันอยู่ที่ backup ล่าสุด คู่ในหมวด 5 จึงเป็นบางส่วน
7. 7 จาก 15 ข้อของ A1 พลาดเฉพาะภายใต้ชุด flag เก่าของ token-channel stack ปัจจุบันอาจตอบถูก (หมวด 2)
8. 3 แถวของ A1 (`dm_div_big` 535, 565, 9520) เป็นการพลาดเรื่องรูปแบบที่ convention hedge + decimal นับว่าถูก (หมวด 2)

## 11. ใครรันอะไร

ผู้เขียนหน้านี้ (subagent) รันบน laptop ด้วย CPU: การสำรวจ `records.json` ทุกไฟล์ใต้ `results/`, `mip-work/keep-2026-11-25`, backup ของ
session 3 ที่แตกไว้ (`backup-s3/s3m1/latest/*.tar.gz`, `pull-cs-l4`, `pull-cs-a100` ลงใน scratchpad) และ card smoke; การจับคู่ arm ของ m1 กับ
control; การอ่านท้ายคำตอบที่ stuck; `bed3_rows.py` (pool, reach จากรายงานที่เก็บไว้, การเลือก, การจำลอง power, ค่าใช้จ่าย) ส่วนที่อ่านแต่ไม่ได้
รันใหม่: รายงานและ reach ของ T13, exact-score rescore และคู่ของ frozen10, รายงาน reach ของ route และ candidate, README ของ bed 2, ไฟล์ของ
decide layer รอบ 9 ไม่ได้ replay ด้วย `sim_replay.py` (reach ข้างบนมาจากรายงานที่เก็บไว้) และไม่ได้รัน unit suite (script ใหม่หนึ่งไฟล์ ไม่ได้
แก้โค้ด library)
