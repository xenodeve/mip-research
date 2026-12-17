# fresh-1211 arm half, py4fal pair: the A5 read leftovers (2026-12-17)

The items A5 (`read.still_by_hand`) and A9 (`read.beside`) leave to the read, on the ARM half's py4fal pair (py4fal against
py4fal-ref; jobs 6814104, 6814113, 6814117, 6814118). Label: 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to
cut), MathBackend Fraction. The arm half is development rows (ERRATA MR-79). The final half was not opened.

Record: [`a5-leftovers.json`](a5-leftovers.json) (ids and counts only). Script: `scripts/pc/f1211_a5_leftovers.py`, which handles
items 2-4 (test `tools/test_f1211_a5_leftovers.py`). Item 1 was done by hand from the record fields, the `ban-trace.jsonl` fields and the
frozen tree's arming test. Inputs: the copied run folder's `records.json` fields, `read-py4fal.json` per bank and
`read-bank-room-py4fal-shards.json`; the four bank files (sha16 equal to the setup-lanta files'); `gen-arm.jsonl` (228 arm-half
ids) for family, nesting and size. No `verdicts.json`, `triage.json` or reader log was opened.

**Reproduced first:** the README's totals all match. Continuation tokens are ref 19,951 and ban 628,388; the two runaways take 497,006.
The answers with a ban step are 52 (ban 115,746 against ref 2,546), and the 84 without one are ban 15,636 against ref 17,307. The room bank
scores rule 28 as scored (26 stop + 2 length) against 1, and reader 22 (length wrong) against 1. The right bank is 40 against 39.

## 1. Why `false_ended_no_ban_hit` had no ban hit on `py4fgen-202#0` and `#1` (bank-room-c00, both arms)

- **`py4fgen-202#0`:** the box value holds a dict or a set, so the ban was never armed (`tir4b._code_ban_build`'s exemption: "not
  armed: the box value holds a dict or a set"). The ban trace shows 1 ask, `armed` false, why `not_asked`. There are 0 ban steps and
  0 withheld steps, and the finish is `stop`. The reply ends on the one value proved false. That value is the seeded step back's,
  and the thinking states the same value: `false_values` gives 1 with the seed alone, 1 with the thinking alone and 1 with both.
- **`py4fgen-202#1`:** the same: an unordered box value, never armed (1 ask, `not_asked`), 0 ban steps, 0 withheld steps, finish `stop`.

**Class, by A5's four (`diagnostics.false_ended_no_ban_hit`):** (4) other. The other three are the declared bound, 'unknown' on the
false side and the known bracket-comment gap, and each presumes an armed ban. Here no ban was built. The reader's verdict beside
each id comes from read-ban's lists (section 4): not right in either arm.

Checked with the frozen tree `run-8e0d7d1`'s own arming test on the bank row. The box value is readable, 1 value is proved false at
the fork start, and `code_check.unordered` is true. In all four answers both arms wrote 62 continuation tokens with no event.

`read_extras`' `false_ended_no_ban_hit` test has no unordered exemption, so an answer that is unarmed by design lands in the
class. This is a reach note for the ban, not a miss of it. `py4f_replay.py --only` was not needed: its own test returns "not armed"
before any step.

## 2. Per cell

In this table "right" means rule right and finish `stop`. "Wrong" means finish `stop` and rule wrong. "Length" means finish `length`, which is
wrong whatever the rule says (A7). "No rec." means no record. The reader's right count is taken from read-ban's own lists (section 4); a
`length` answer counts as wrong.

**Bank x shard x arm:**

| bank / shard | arm | answers (q) | right | wrong | length | no rec. | reader right |
|---|---|---|---|---|---|---|---|
| right | ref | 40 (19) | 39 | 1 | 0 | 0 | 39 |
| right | ban | 40 (19) | 40 | 0 | 0 | 0 | 40 |
| room c00 | ref | 46 (15) | 1 | 45 | 0 | 0 | 1 |
| room c00 | ban | 46 (15) | 7 | 39 | 0 | 0 | 4 |
| room c01 | ref | 46 (16) | 0 | 46 | 0 | 0 | 0 |
| room c01 | ban | 46 (16) | 8 | 37 | 1 (`337#3`) | 0 | 7 |
| room c02 | ref | 46 (19) | 0 | 46 | 0 | 0 | 0 |
| room c02 | ban | 46 (19) | 11 | 34 | 1 (`320#1`) | 0 | 11 |

**Family x nesting x size (A5's cell), room bank:** the table gives ref and then ban for each cell.

| cell | answers (q) | ref right / wrong | ban right / wrong / length | ban reader right |
|---|---|---|---|---|
| arith/n2/large | 2 (1) | 0 / 2 | 1 / 0 / 1 | 1 |
| arith/n3/large | 6 (2) | 0 / 6 | 2 / 4 / 0 | 1 |
| arith/n3/medium | 10 (3) | 0 / 10 | 0 / 10 / 0 | 0 |
| arith/n3/small | 4 (2) | 0 / 4 | 0 / 4 / 0 | 0 |
| dicts/n2/large | 16 (5) | 0 / 16 | 3 / 13 / 0 | 3 |
| dicts/n2/medium | 4 (2) | 0 / 4 | 1 / 2 / 1 | 1 |
| dicts/n3/large | 6 (2) | 0 / 6 | 1 / 5 / 0 | 0 |
| dicts/n3/medium | 6 (2) | 0 / 6 | 0 / 6 / 0 | 0 |
| lists/n2/large | 4 (2) | 0 / 4 | 2 / 2 / 0 | 2 |
| lists/n2/medium | 4 (2) | 0 / 4 | 0 / 4 / 0 | 0 |
| lists/n2/small | 2 (1) | 0 / 2 | 1 / 1 / 0 | 2 |
| lists/n3/large | 14 (4) | 1 / 13 | 0 / 14 / 0 | 0 |
| lists/n3/medium | 14 (4) | 0 / 14 | 2 / 12 / 0 | 2 |
| lists/n3/small | 6 (2) | 0 / 6 | 5 / 1 / 0 | 3 |
| loops/n3/medium | 4 (1) | 0 / 4 | 3 / 1 / 0 | 3 |
| strings/n1/large | 4 (2) | 0 / 4 | 0 / 4 / 0 | 0 |
| strings/n2/large | 4 (1) | 0 / 4 | 0 / 4 / 0 | 0 |
| strings/n2/medium | 8 (3) | 0 / 8 | 2 / 6 / 0 | 2 |
| strings/n3/large | 10 (4) | 0 / 10 | 1 / 9 / 0 | 1 |
| strings/n3/medium | 8 (3) | 0 / 8 | 2 / 6 / 0 | 1 |
| strings/n3/small | 2 (1) | 0 / 2 | 0 / 2 / 0 | 0 |

In lists/n2/small the ban arm's reader right (2) is above its rule right (1): that is `327#3`, rule wrong and reader right (section 4).
The ref reader right count equals the ref rule right count in every cell. In the right bank's 15 cells every answer is right in both arms,
except arith/n3/medium, where ref has 1 right and 1 wrong. The ids per cell are in the JSON.

## 3. Tokens with cause (room bank, continuation tokens)

The two runaways are counted apart: `320#1` (ban 6,800 steps) and `337#3` (1,416 steps), 497,006 tokens in the ban arm and 98 in
the ref. The other 136 pairs are classed by whether the ban arm carried a ban step, and by where the pair's first replies part
(`py4d_fork._parting`).

| class | answers (q) | ban | ref |
|---|---|---|---|
| ban step, parted at a step that carried the ban (**act**) | 47 (21) | 113,525 | 2,316 |
| ban step, parted elsewhere (path noise; `259#1`) | 1 (1) | 2,017 | 26 |
| ban step, identical first reply | 4 (2) | 204 | 204 |
| no ban step, an answer act (rewind / close) in either arm | 6 (4) | 10,099 | 11,824 |
| no ban step, no act (**path noise**) | 78 (31) | 5,537 | 5,483 |

The extra tokens are the act's. 111,209 of the ban arm's 111,529 excess over ref (outside the runaways) are in the 47 answers that part at a
ban step. The 78 answers with no act are near equal (+54). The answer-act answers with no ban step are `60#2`, `60#3`, `76#3`, `439#0`,
`439#1` and `467#0`. In this class, `60` leans to the ban arm (9,191 against 177), while `439` (485 against 4,713) and `467` (74 against 5,992)
lean to the ref. The class is net -1,725.

The per-question table is in the JSON (`item3_tokens.bank-room.per_question`). Among the act answers, the largest excesses are
`241` (17,245 against 212), `260` (16,853 against 60), `473` (11,072 against 150), `323` (10,788 against 44), `242` (9,524 against 372),
`97` (8,876 against 54), `458` (8,232 against 48), `178` (7,172 against 88), `7` (6,378 against 44), `420` (5,478 against 108) and
`327` (4,731 against 62). The read does not show what the model writes in those tokens after the ban, because no text was read.

The right bank shows ban 2,131 against ref 2,091.

## 4. Rule and reader differ

Each arm's right set comes from read-ban's own `rule` and `reader` blocks, not from verdicts. The counts fix a set when no answer is
right in both arms (every room shard) or when one arm is right on every key (the right bank). The derived rule sets equal the records'
own `right` field. The result is available for every bank.

- ref: none, in every bank.
- ban, rule right and reader wrong: `py4fgen-296#2`, `-420#0`, `-420#3` (c00); `-259#1`, `-337#3` (runaway), `-458#1` (c01).
- ban, rule wrong and reader right: `py4fgen-327#3` (c01).
- right bank: none.

This matches the README's list, which is now confirmed per shard. The rows have not been read one by one: reading them needs the texts.
