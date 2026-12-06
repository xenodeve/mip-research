# Paper 1: count-level records moved into `results/` (O5 (a), (b); 2026-12-06)

The [paper 1 outline](../../docs/papers/paper1-outline.md) cites numbers that lived only in the catalog. This folder holds the
count-level records behind them, for the items the evidence inventory marked "enough once the records are moved" (C1, C3a, C7, C8,
C9, Q4, Q5, Q10). Counts and summaries only: no gold value, no value MIP put, no reply text. Never opened: `verdicts.json`,
`triage.json`, reader logs, `.env`. Collected by a subagent (Opus) on 2026-12-06; "ran" below means the subagent ran it on this PC (CPU).

Record status words, as in the outline: **found** (a file here or elsewhere in `results/`, read from the raw run), **transcribed**
(copied from the issue comment named; the raw runs are not in the work folder), **catalog only** (neither a raw run nor an issue
comment with the number was found).

## Files

| File | What | Source | Build label | Supports | Status |
|---|---|---|---|---|---|
| `a100-arms-counts.json` | Per arm: answers, distinct q, right by the rule stored at the run and by today's rule (`select_rows.right` on the stored reply), split DeepMind / MATH-500, finishes, tokens, event kinds; pairs by (id, sample) | `C:/Users/xenod/mip-work/a100/out/{fresh-ctrl,fresh-gen,loop-gen,loop-lc,loop-lcac,loop-lcacv7,loop-lcabd}`; mip-research#19. Written by `scripts/paper1/collect_counts.py` (ran) | 4B bf16 · vLLM · A100 | C3a and Q10 (`--loop-value`, E41: 11 of 20 right, 12 answers with a loop value, 0 stuck); C5 (I10, E27: General 197 vs control 209 of 240, 12 vs 24 by answer); C4 (loop rows, E50: 25 / 37 / 37 / 37; `loop-lc` vs `loop-gen` +13 / -1) | found |
| `bx-arm-half-counts.json` | `bx-vcc` and `bx-wp-check` against the first-pass control, rule as stored | `C:/Users/xenod/mip-work/bed4/pair-w4b-4070` (built from the W4 and W4b runs on the RTX 4070 SUPER). Same script (ran) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 4070 SUPER) | C3a, Q6, Q12, C8 (the stop rule): `bx-vcc` **+3 / -10**, `bx-wp-check` **+2 / -5**, 34 pairs, 17 q, `mul_div_longer`. O5 (b): these and `results/bed4/live/w4-pc.json`'s +1 / -0 and +1 / -1 of 24 pairs are two stages that share 6 answers, not one number disagreeing | found (work folder) |
| `a100-put-audit.json` | Every inline value of the A100 closer arms re-checked by an evaluator independent of MIP's (Fraction) | `scripts/fail_audit.py` on the work folder's `loop-lcacv7` and `loop-shape` (ran) | 4B bf16 · vLLM · A100 | C8, Q4 (E71): 39,046 agree, 0 differ, 1,208 not plain, as `docs/compute.md` says | found |
| `question-reader-heldout-rerun.json` | The question reader on held-out wordings, re-run on today's tree | `results/exact-answer-r9/heldout_wordings.py` (ran; lines that print an expression or gold dropped) | offline, generated wordings | C7 (E80); see "Found while moving" | found (re-run) |
| `transcribed-from-issues.json` | E01 (#298 guideline arms) and E16; E02 (lb1 arm level); E04 (H-trust test 1); E09 (system line on marked values); E40 (`--check-hand`); E81 (its reader); E41 (the hand read of the loop value); E70 (H3); E100 (T1, T7, T8); E101 (detection read) | the issue comments named in the file (Strata-xeno#276, #298; mip-research#12, #18, #19, #20), read with `gh api` | each item carries its own label | C1, Q5, Q11 (E01, E02, E04, E09, E16); C3a, Q10 (E40, E41); C7 (E81); C8, Q4 (E70); C9 (E100, E101) | transcribed |
| `approx-put-gate-summary.json` | The first summary line of an earlier `--approx-put` gate over round 9's `\approx` | `C:/Users/xenod/mip-work/a100/approx_gate_r9.txt` (line 1 only) | 4B NVFP4 W4A8 · llama.cpp · PC layer (replay) | C7 (E83): a trace only; failures P11's split stays catalog only | found in part |

## Catalog only (no raw run and no issue comment with the number found)

- D16's precision 51 / 64 (12 of 64 sampled `--check-hand` flags not errors): `docs/failures.md` D16.
- P11's split (agrees 2,648, slip 336, 0 misreads in 34 read by hand) and the long value's 86 on 2 q: `docs/failures.md` P11.
- D20 and the other misreads of E82 beyond `results/wrong-answers/`: `docs/failures.md`, Detection.
- E03 (re-check words 4,618 -> 5,266 over 162 answers, round 1): `docs/inject.md` footnote. The raw `fresh-ctrl` / `fresh-gen`
  records exist in the work folder; the count was not redone here.
- E05 (doubt words 4.1 % vs 15.2 %): `README.md`, `docs/inject.md`.
- E12 (hints that open a tool or block): `docs/failures.md` S7, S11; `docs/benchmarks.md`.
- The raw runs behind the transcribed items: the #298 lb1 arms (the comments name `scratchpad/t4b/a100/`, not on this PC), the
  `--check-hand` L4 run of mip-research#12, T1 and T7 (Strata-xeno#276 runs), T8 and E101 (A100 probe runs).

## Found while moving (not fixed here; for the master agent)

1. **The loop rows' plain column is 24 by the rule stored at the run and 27 by today's rule.** The plain arm is round 1's
   `fresh-ctrl` on the 24 loop rows. Its stored `right` gives 24 (DeepMind 17, MATH-500 7); today's rule on the same stored replies
   gives 27 (DeepMind 20, MATH-500 7): three `dm_simplify_surd` answers that ended with a stop, scored wrong at run time. The
   catalog's fresh-120 row for the same arm (control 209 of 240) is today's rule (stored: 192), so `docs/benchmarks.md` (loop rows,
   24 / 25 / 37 / 37 / 37), `docs/INDEX.md` ("37 vs 24") and ERRATA MR-58 mix two rules in one comparison. By today's rule
   `loop-lcacv7` against the plain arm is +12 / -2 on 48 pairs (24 q). The 25 of the inline-only arm and the closers' 37 do not change.
   **Fixed 2026-12-06:** ERRATA MR-69, the pages (INDEX, benchmarks, antiloop, README, with the Thai mirrors) and a banner on
   mip-research#19.
2. **`docs/failures.md` D19 describes the question reader of 2026-11-11.** Today's reader reads 3 of the 8 held-out request
   wordings (80 / 80 each), not 8; LaTeX 80 / 80, the 10 meaning-changing wordings 0 / 80 and MATH-500's 6 reads (all gold) hold.
   The reader was narrowed by `760c5aa` (2026-11-26, the whole-question grammar; bisected 2026-12-06); nothing reads wrong.
   **Fixed 2026-12-06:** D19 and the pages that quote it say so, ERRATA MR-70.
3. **E01's engine.** The #298 guideline-arm probes ran on HF transformers (`tools/igc/probe/htab*.py`), not vLLM, as
   `docs/inject.md` and the outline had it. **Fixed 2026-12-06:** the label is 4B bf16 · HF transformers · A100 in every page, ERRATA MR-71.
4. **E09's model.** `docs/inject.md` says Gyro-M (the issue comment names only the engine, `3e85ce835fd800a1`); the paper 1 evidence
   inventory had Flash-Next.
5. **No live record of the other wrong-path variants.** `bx-wp-silent`, `bx-wp-fact` and `bx-wp-sentence` appear in `results/` only as
   replays (`bed4/sim-replay.txt`) and as flag-set stamps (`modules-1201/q3-stamp-*.json`); the work folder's bed 4 runs hold only
   `bx-wp-check`.
