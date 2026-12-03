# Detecting the moment the model hesitates or guesses: first stage (draft, 2026-12-01)

Draft for the master plan's backlog item "detect the moment the model is about to hesitate or guess for want of a fact" (ruled
2026-12-01, point (1)). CPU only: an inventory of what is stored, the labelling design, the candidate signals, and a feasibility count.
No threshold, no precision number, no probability set against a label. Work files: `C:/Users/xenod/mip-work/detect-hesitate/`
(`inventory.py`, `count.py`, `progress.jsonl`; outside the repository).

## The split, fixed before any count (2026-12-01)

1. Only the development half is used: `sha256(id)[0]` in `0-7`. The final half (`8-f`) and every directory of `confirm`,
   `fresh-1201`, `divbig-final`, `cmp-final-*` and `pair-final-*` are counted by id only; no field of theirs is read.
2. Inside the development half, by question: **tune** when `sha256("hesitate-1201:" + id)[0]` is in `0-7`, **check** otherwise. The
   salt makes the split independent of the arm/final split. All answers (every arm, seed and run) of one question fall on one side.
3. Thresholds (step (c) of the item) are derived on tune only and read on check once; nothing is derived in this stage.

## 1. What is stored (inventory)

294 run directories with a `records.json` under `C:/Users/xenod/mip-work/**` and `results/**`; 259 after removing byte-identical
copies (`pair-*` = `cmp-*`, 35 copies). `inventory.py`: "carries" is key presence, whatever the read status; questions are distinct
ids, as a union per row; families by id prefix (MATH-500's hashed ids are not split by level this way, and the "unknown" row's ids
inflate it). Labels are read from the path and `arm.json` (a heuristic: the A100 and "unknown" rows are not verified against setup
files).

| Label | What it carries | Runs | Answers | Dev q (fam) | Final / unread q |
|---|---|---|---|---|---|
| 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 | real per-token `tokprob` + `cand` (stage 1 of 2026-11-29's session) | 2 | 2 | 1 (1): `stdmath-0410748c` | 1 (`dm_div_big-228`) |
| 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer | `dist` on steered-value events (`dist_rank`, `dist_p`, `dist_top`, k 8) | 52 | 3,908 | 338 (9) | 357 |
| 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 | `dist` on steered-value events | 4 (snapshots of one session) | 387 | 42 (1) | 38 |
| replay through the fake server (`ff-reach`, `w5-reach`, `reach-fpb`, `gate-confirm`) | `tokprob` / `dist` **synthetic** (made up by the fake server) | 22 | 1,135 | not data | |
| 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer | text only | 150 | 3,476 | 289 (22) | 388 |
| 4B NVFP4 W4A8 · llama.cpp(+MIP) · Colab L4 | text only | 3 | 221 | 34 (1) | 23 |
| 4B bf16 · vLLM · A100 (heuristic) | text only | 16 | 1,448 | 65 (9) | 55 |
| no `arm.json` (older runs) | text only | 10 | 792 | 52 | 47 |

`cmp-final-*`, `pair-final-*` and `cmp-confirm-*` count as unread here whatever their ids' hash.

No stored answer has the vLLM raw log P (`own_logprobs`); the ThinkBrake and settle probes asked `n_probs` but stored none. So: real
per-token probabilities exist for **one** development answer; probabilities on development rows otherwise exist only as `dist` at a
value software had already computed, in steered arms.

## 2. Labels, found from the stored text

The case, stated without a set: at some line of its thinking the model writes a value it does not have (a guess), or turns to a
re-check or a hedge because it lacks one; at another it writes a value it has (confident). In mathematics an exact check labels the
value; the text labels the turn.

- **Guess (value)**: an asserted line the strict checkers prove false: `scripts/pc/wrong_answers.false_lines` (closed_equation D8,
  closed_relation D1/W4, symbolic_check D1/D3, eq_strict with D1's readings; a rounded or cut decimal, an integer quotient and a
  `\approx` line are never false). Unknown is never a label. Per moment the label also records `consequential` (what follows can use it).
- **Confident (value)**: an asserted line the same checkers prove true. eq_strict returns only false relations today; its true side is
  the one piece to add (same readings, `w == value` kept instead of dropped) before the confident class covers plain `=` lines.
- **Hesitation (turn)**: a thinking line whose first word is in `tir4b.RECHECK_WORDS` (fixed 2026-11, for `--suppress-recheck`, before
  this item), or a line with a number and a word of `candidate_check._HEDGE_LINE` (H8, 2026-11-26). Both lists predate this item; no
  word is added from these rows.
- **Moment position**: the label sits on a line; a signal is read at the first token of the value on that line (value classes) or at
  the first token of the line (turn class), and over the tokens before it (a look-ahead window; its length is a constant to be derived
  from the mathematics of the signal, not fitted).
- **Never pooled**: arms that steer values (stack, bx-*, st-*) change what the model writes at exactly the places MIP computes; their
  moments are reported apart from control's, and a value MIP steered is never a "confident" moment of the model.

## 3. Candidate signals (no hidden state)

| Signal | What it needs | Logged today? |
|---|---|---|
| p of the sampled token at the value's first token, and entropy h there | per-token `tokprob` (`p`, `h`) | built (S14, `MIP_CHANNEL_SIGNALS=tokprob`), **not switched on in any PC run**; real records: 2 Colab L4 answers |
| mass outside the top candidate (1 - p_top1), gap p1 - p2 | `tokprob.top` with k >= 2 | same; k is 4 by default (`MIP_CHANNEL_TOKPROB_K`, at most 64) |
| spread over digits at a number's first token (how many digit tokens share the mass) | top k large enough to hold the digit tokens (k >= 10), or `watch` on the digit ids | `watch` built (caps `watch`); no stored run used it |
| rise of a re-check word before it is written (p of `Wait`, `Hmm`, `check` ... at each line start) | `watch` ids = the tokens of RECHECK_WORDS (tir4b already builds this id set, `self.recheck`) | built; no stored run used it |
| entropy run: h over the last n tokens before a value | `tokprob.h` per token | same as the first row |
| the chain's surviving candidates (how many tokens remain after top-k/top-p) at the value | `cand` | built, logged only at a plan's step |
| the distribution at a value software computed (`dist_rank`, `dist_p`, `dist_top`) | already logged on every steered value event | **yes**, on steered-value events of the channel runs that steer (I8), k 8 |

What the channel must log for a labelled sample: nothing new in code. A run on control (no value steered) with
`MIP_CHANNEL_SIGNALS=tokprob,cand`, `MIP_CHANNEL_TOKPROB_K` raised to cover the digit tokens, and `watch` set to the re-check word ids
and `</think>`. The steered arms' `dist` cannot label a guess: at those places the model's own value is never written (the DAG forces or
raises the computed one), so the label would come from the same distribution the signal is read from (circular, and a first-token
counterfactual only).

## 4. Feasibility count

`count.py` over 20 runs (development half only; the w5b/w5c/w5c2 divbig reruns and pair copies left out: same 42 questions). Moments
are lines; questions are distinct ids; families are the rows' `group`. Nothing below sets a probability against a label.

**A. Text-labelled moments** (`false` = strict checkers' false asserted lines, all of them; `true` = closed_equation /
closed_relation / symbolic_check true). Control is the sample that counts: in the steered rows both columns include lines whose value
MIP steered, so they are upper bounds, never confident moments of the model, and their false lines are not split by checker.

| Build, arms | Answers / q / fam | false (q) | true (q) | re-check openings (q) | hedge lines (q) | with a stored probability on the line |
|---|---|---|---|---|---|---|
| PC layer, control | 136 / 68 / 8 | 47 (10) | 4,404 (55) | 1,702 (55) | 2,716 (56) | none (control logs no dist) |
| PC layer, steered (stack, bx-*, st-*) | 921 / 246 / 10 | 5,263 (82) | 56,663 (243) | 29,806 (223) | 34,737 (211) | false 183 (43 q), re-check 4,843 (193 q) |
| Colab L4, steered (stack; no rows file, so the checkers ran without the question) | 82 / 42 / 1 | 1,443 (16) | 5,724 (41) | 2,181 (29) | 1,881 (29) | false 26 (8 q), re-check 359 (26 q) |

Tune / check (questions): PC control 28 / 40, PC steered 118 / 128, L4 20 / 22. Control by checker (54 findings on 47 lines, all
in answers that finished right): eq_strict 33 (23 consequential, 6 q), symbolic_check 17 (consequential, 2 q), closed_equation 2,
closed_relation 2 (neither consequential): 40 consequential false findings on at most 8 questions. Only 4 control runs were counted
(w6-math, optA x2, w4); most stored control text was not. The 183 and 26 false lines that sit on a line with a `dist` event were not
read: they may be the token-to-line mapping, or another relation on the same line, not a wrong steered value. "With a stored probability" means a `dist` event sits on that line; that distribution is of the value MIP steered
there, not of the model's own next token at the false value or the re-check word, so it is no signal for that moment.

**B. Dist-at-plan moments** (a proxy: the right value's first token was or was not the model's first choice; label and signal are the
same distribution, so this can give no precision)

| Build | first-question line (seq 0): rank 1 / not | values mid-thinking: rank 1 / not |
|---|---|---|
| PC layer, steered | 93 / 1,121 | 101,943 / 3,275 (not rank 1 in 202 q, tune 95 / check 107) |
| Colab L4, steered | 17 / 154 | 11,542 / 138 (23 q) |

Reading: re-check turns and true lines are plentiful (control: re-check openings in 55 of 68 questions), but false values written by
the model alone are rare in what was counted (control: consequential false findings on at most 8 questions); what is missing is the signal at those moments. The labelled sample needs a live
run with `tokprob` on.

## What was run, and by whom

Run by the subagent itself (Opus, 2026-12-01), CPU only, one process at a time, no server, no network: `inventory.py` over all 294
run directories (final-half and unread answers counted by id and key presence only); `count.py` (imports `scripts/pc/wrong_answers.py`
and `tools/igc` with `python -B`, the Python MathBackend) over 20 runs, 1,139 development answers, about 40 minutes. The dist line of
an event is mapped by re-tokenizing the thinking with the 4B tokenizer (event `at` is a token count), so it is approximate where the
re-tokenization differs from generation. `ctl.py` split control's false lines by checker and consequential (about 1 minute). Not run: eq_strict's true side, the checker split
of the steered arms, a read of the false lines on dist lines.

## Next (proposed, not decided)

1. A development run of control (no value steered) on the PC layer with `MIP_CHANNEL_SIGNALS=tokprob,cand`, `MIP_CHANNEL_TOKPROB_K`
   at least the digit tokens, `watch` = the re-check word ids and `</think>`; rows: development half only, families where control
   writes false lines (today at most 8 questions in the 4 control runs counted: too few; first count the rest of the stored control
   text), chosen by the split above. The signals passed Gate 1 only on the L4 (S14, 2026-11-26) and ran in a server there on 2
   answers; the PC build needs the same parity check (token ids identical with the signals on and off) before such a run.
2. Add eq_strict's true side so the confident class covers plain `=` lines.
3. Then step (b): each signal's coverage and precision inside its condition, on tune; step (c): any threshold from tune, read on check.
