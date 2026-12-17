# fresh-1211 FINAL half, fork stage, pair py4fal, on LANTA (2026-12-17)

**State: READ-PENDING (no answer read).** This record was started before any answer of the final half was read. It holds the setup,
the jobs' Slurm states and the runner's health fields only (pass-check, the judge's verdict, record counts, hit keys); no reply,
gold, box value, verdict or right count was read for it, except the one exposure below.

Read rules: `results/modules-1205/py4f-fresh-read-rules.json`, addendum **A10** (commit `a5abc08`: the confirmation of `py4fal` on
fresh-1211's final half; only the rows change, every rule of A1-A9 the arm half ran under holds as written) and the bank addendum
**A10b** (`results/modules-1205/py4f-fresh1211-final-bank-addendum.json`, commit `23aad3a`). Label: 4B NVFP4 W4A8 · llama.cpp+MIP
(8fa1099, sm_80) · LANTA A100 (PC text to cut), MathBackend Fraction (A8's label, unchanged by A10).
Arm half's record: [`../fresh1211-fork-2026-12-16/README.md`](../fresh1211-fork-2026-12-16/README.md).

## Setup

- Set `fresh-1211-final`: 242 questions (ids sha16 `6c292f2f7d01f305`, A10 `pin`), stage 1 on the PC layer (run-62a2258) as the
  arm half's.
- Banks (A10b): room bank 102 forks / 64 q, cut in 4 shards c00-c03 (26 / 26 / 25 / 25 forks); right bank 12 forks / 10 q, whole.
  `--live 4` (= min(4, n 5), np 5, the arm half's batch makeup).
- Trees: fork tree `8e0d7d1` (A8), runner tree `run-23aad3a` on LANTA (the one main commit holding A10, A10b and the runner changes).
- Job script `scripts/lanta/fork-fresh1211-final.sbatch`, partition `gpu-limited` (billing 0), TimeLimit 8:00:00 per job (A8 wall).
- Arms: `py4fal-ref` (reference, runs first in each job) and `py4fal` (A8 order).

## Jobs (Slurm states and health fields, read 2026-12-17 by the master agent)

| job | bank | state | elapsed | pass-check | judge | records |
|---|---|---|---|---|---|---|
| 6815880 | bank-right (12 forks) | COMPLETED | 0:05:44 | 0 fails | not dead, 0 KV lines | not read for this record |
| 6815942 | bank-room-c00 (26 forks) | COMPLETED | 0:37:57 | 0 fails | not dead, 0 KV lines | 52 of 52 |
| 6815943 | bank-room-c01 (26 forks) | COMPLETED | 0:24:55 | 0 fails | not dead, 0 KV lines | 52 of 52 |
| 6815944 | bank-room-c02 (25 forks) | FAILED | 2:11:57 | (job stopped) | livelock stop, below | ref 50 of 50, arm 48 of 50 |
| 6815945 | bank-room-c03 (25 forks) | FAILED (exit 1, pass-check only) | 1:34:46 | 1 fail: KV lines 12 (broad grep) | dead.json: not dead; KV lines 4+4 (+4 purge), 0 context shift / truncated / exceeds; in flight at them at most 1 (the sticky length answer) | 50 of 50 per arm |
| 6816993 | `fork-bank-room-c02-r2` (py4fal's hit keys of c02 only) | FAILED (exit 1, pass-check only) | 1:20:54 | 1 fail: KV lines 542 over the attempts (c02's llama.log 536 = 256 + 277 + 3 purge, plus r2's 6) | dead.json: not dead; r2's KV lines 2+2 (+2 purge), 0 context shift / truncated / exceeds; in flight at them at most 1 (the sticky length answer) | py4fal 3 of 3 (r2); 50 over 2 attempts per arm |

A10's order: the bank-right job first, its pass-check and judge fields read before the room shards.

## c02's death and the rule-d rerun

Job 6815944: the livelock watcher stopped tir4b (exit 137) after the KV pool stayed full for 2,700 s with no answer finishing.
533 `kv retry` lines; no OOM; MaxRSS 5.5 GB. The reference arm `py4fal-ref` finished: 50 of 50 records, no hit.
The arm `py4fal` holds 48 of 50 records; its hit keys are `py4fgen-142#3`, `py4fgen-373#2`, `py4fgen-373#3` (two of
them with no record). Which answer held the pool, and why, is not read.

The rerun is A5 rule d as corrected_2, carried unchanged by A7 and A10 (`fork_stage.rule_d_and_attempts`), pinned before any answer
of the final half existed, so it is the rule's own step and not a rerun to reach a pass: job 6816993 `fork-bank-room-c02-r2`
regenerates only `py4fal`'s hit keys, at `--live 4` (A10b's value). Sticky answers are never rerun; a hit answer is rerun at most
twice. If -r2 dies again, -r3 follows under the same rule; after -r3 an answer that began there with no record is scored `length`
(wrong), and one that never began leaves the pairs and counts in `pass_bound` (A7 cap; outcome "unresolved" if the pass holds as
read but not under `pass_bound`).

**Pairing across jobs (PB-48).** For these keys the arm's answer will come from -r2 and the reference's from the original job
6815944. The engine does not repeat a request across runs (the batch makeup parts the answers), so such a pair is two draws made in
two jobs. A10 reads it as the arm half was read (A7 `rule_d.stands`, A10 `read.where`): `finish-on-pc.sh` per chain with read-ban over the
attempts, where the first attempt's record stands unless a later attempt replaced an answer the attempt before named hit, and a pair
counts only when both arms hold a record of it over the attempts; unmeasured, mixed or never-begun pairs count as ban-arm losses in
`pass_bound` (A7 cap item 4). A pair is two draws (PB-48; A10 `read.stops`), and no per-pair cause is read (A10 CM-15 / PB-48).

## Exposure

The c02 livelock watcher's printed line (seen by the master agent while reading the job's state) included the `py4fal` arm's right
count for shard c02, over the 48 of 50 answers done at that moment. It is a count of the final half's arm in one shard: no value,
no reply, no id beyond the shard. It is recorded here; the read's rules are fixed (A10) and no rule, row or config is chosen from it.

2026-12-17: an A5-leftovers subagent listed the directories modules-cpu/py4f/fresh-1211/ and results/modules-1205/, which showed final-half file names (gen-final.jsonl, py4f-fresh1211-final-*.json); names only, no file opened, no content seen.
2026-12-17: the fresh-1217 driver subagent ran `ls .../modules-cpu/py4f/ | grep -i 1217`, which read the parent folder's entry names (fresh-1211-final among them); nothing printed, nothing opened.
2026-12-17: a plan-editing subagent (TL4-TL6 room, SE5 readiness) ran `ls results/*/ | grep -i "se3\|se5\|bank"`, which scanned every results folder's entry names (results/lanta/ and results/modules-1205/ among them) and printed one final-half file name (`py4f-fresh1211-final-bank-addendum.json`); names only, no file opened, no content seen.

## Why c03 and c02-r2 show FAILED (read 2026-12-17 ~23:20, master agent; Slurm states, pass-check lines and dead.json fields only)

Both jobs ran the fork to `py4f_fork.sh exit 0`; the batch script's exit 1 is pass-check's. Every pass-check line passed (driver END,
both arms exit 0, records complete, READER-PENDING, read-ban exit 0, no server left) except one: `KV error lines`, which greps
`purging slot|failed to find|no space|kv cache full` and fails on any hit. That grep predates the rule that decides a dead attempt
for this set: A5 corrected_2 (carried by A7 and A10) classes the KV retry pair as dead lines that kill an attempt only through an
answer they hit (a line with only the sticky runaway in flight leaves the attempt alive), decided by `scripts/pc/py4f_dead.py`
(dead.json). dead.json for both: `dead: false`, `why` empty, `hit` empty in both arms, `in_flight_at_dead_max_placed` 0 (ref) and 1
(arm: by py4f_dead.py:204-207 `hit` is every answer in flight at a dead line minus the sticky set, so an empty `hit` with one
placed means that one was the sticky answer, finish `length`; dead.json's per-line entries hold counts only, no keys); 0 'context shift', 'truncated = 1' or 'exceeds the available context' lines. So by the
rule both attempts are alive and no -r3 is due (rules read by key 2026-12-17: A5 `corrected_2.rule` items 2, 4, 5; A7 `rule_d.dead_lines`
"a dead line kills an attempt only through an answer it hits"; A10 `fork_stage.rule_d_and_attempts`); the arm half read the same case the
same way (results/lanta/fresh1211-fork-2026-12-16, jobs 6814117 and 6814118: pass-check FAIL on 12 KV lines, not dead, sticky `length`); the job state FAILED is pass-check's stricter grep, recorded here, not the rule's verdict.

Exposure: reading dead.json's `sticky` field printed the two arm keys whose answer finished `length` (c03 one key, c02-r2 one key);
a `length` finish scores wrong by A10's rule d, so this shows two arm answers wrong by finish kind. No value, reply or right count.
The same turn ran grep / regex over committed files in `results/` (this README, `results/lanta/*/README.md` for 'KV error lines', and
`results/modules-1205/py4f-fresh-read-rules.json` for KV and pass-check text) before reading the rules JSON by key; rule texts and
arm-half job lines only, no final-half value seen. From here the rules are read by JSON key.

## Copy-back (2026-12-17 ~23:40-23:55)

`scripts/lanta/pack-back.sh` on LANTA: the whole run folder `py4f-fresh-1211-final` (every chain: right, c00, c01, c02, c02-r2, c03),
12 parts, 576,419,840 bytes, whole sha256 `6bf765572dad0806...`; fetched part by part through the helper, each part's sha256 equal to
the manifest's; `scripts/lanta/unpack-back.sh` into `D:/mip-back/f1211final-py4fal` (whole stream sha = the manifest's). Ledger rows of
6815945 and 6816993 completed (0 SHr; `sbalance` 108.00 before and after). The PC tree for the finish is
`C:/Users/xenod/mip-work/run-8e0d7d1` (an exported tree, no .git): answer_check.py, py4d_fork.py, py4f_dead.py and finish-on-pc.sh
equal 8e0d7d1's with CR stripped, and every file of 8e0d7d1's `tools/` and `scripts/pc/` present there matched. The finish files are
unchanged on main since 23aad3a (`git diff --stat 23aad3a..HEAD` empty).

Exposure: while the fetch ran, a second helper call (the ledger read) received part-000's base64 instead of its own output (the helper
has one shell); the tool kept it in a local tool-output file, of which the first 2 KB were shown (tar header bytes: folder name, owner
fields; no record content). The file was deleted after a `grep -rl` of its name over the repo (which scanned `results/`, final-half
files included, and printed nothing). Since then no other helper call runs while a fetch runs.

## Finish on the PC (2026-12-18 ~00:00)

`scripts/lanta/finish-on-pc.sh D:/mip-back/f1211final-py4fal/py4f-fresh-1211-final py4fal C:/Users/xenod/mip-work/run-8e0d7d1
C:/Users/xenod/mip-work/modules-cpu/py4f/fresh-1211-final`: rc 0; each room bank's sha256 prefix and line count equal the job's
(c00 26 / `2cad053a2da16da5`, c01 26 / `b7710bf164cc8f98`, c02 25 / `6d5f2ea11860c6cf`, c03 25 / `ab068d1ac15b3f3d`); 0 replies with no
verdict in every arm folder of every attempt; read-ban exit 0 per chain; every chain DONE (fork-bank-right included: its status lines
were dropped from the agent's view by a word filter, its DONE and read-py4fal.json are present); read-ban over the 4 room shards exit 0.
dead.json after `--complete`: right, c00, c01, c03 and c02-r2 not dead (sticky: c03 py4fal 1, c02-r2 py4fal 1), c02 dead with 3 py4fal
hit keys (rerun in -r2), as on LANTA.

A8 tripwire (step 4 below): 0 `stream action` and 0 `stream action refused` events in all 12 arm folders' records (457 records; the
event kinds present are `answer close`, `answer rewind`, `code ban`, `code ban withheld`, names only). Nothing to read first.

## The read (A10, once; 2026-12-18 ~00:30, master agent)

Before it: the six setup files name tree `8e0d7d1` clean and runner `23aad3a` clean (A10 `fork_stage.tree` / `runner`); A10's
`outcomes`, `a10_must_hold`, `open`, the rest of `fork_stage` and A7 `cap_2026_12_15.item_4_bound` read by key; the read's printer
`scripts/pc/f1211_final_read.py` written and tried first on the arm half's read files (development rows; it gives the arm half's
recorded outcome, pass, no stop), then run once here. The finish's two gates worded exactly: `py4f_dead.py --complete` is a test
(exit 0 = complete; it writes complete.log, dead.json is LANTA's), and DONE is written only after the bank check, the no-verdict gate,
read-ban exit 0 and `--complete` (finish-on-pc.sh:43-95), which is how the right bank's DONE is known to have passed them.

Record: `results/modules-1205/py4f-fresh1211-final-read.json` (counts and ids). Label: 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80)
· LANTA A100 (PC text to cut).

**Primary, room bank pooled over c00-c03: 204 pairs, 64 questions, py4fal against py4fal-ref, 0 replies without a verdict, 0
unmeasured / never-begun / no-record pairs, 0 flags.**

| score (a `length` answer wrong) | py4fal-ref right | py4fal right | only py4fal | only ref | lead | one-sided p |
|---|---|---|---|---|---|---|
| rule (headline) | 4 | 31 | 27 | 0 | 27 | < 1e-6 |
| API reader (equal weight) | 4 | 27 | 23 | 0 | 23 | < 1e-6 |
| corrected (rule right AND reader AND finish stop), beside | 4 | 24 | 20 | 0 | 20 | < 1e-6 |
| plain rule / plain reader (runaways as scored), beside | 4 / 4 | 33 / 28 | | | | |

pass_bound: `pass` on rule and reader (lead 27 and 23 with 0 extra losses). Stops (A5 / A3 / A8, on both banks): none fired
(right -> wrong with and without a ban step 0, banned spelling equal to the box value 0, banned token taken 0, more than 2 answer
rewinds 0, an answer close on a value proved false 0). Classes of py4fal's right answers (rule): guided by software 28, the model's
own 5 (ref: the model's own 4). Finishes: ref 204 stop; py4fal 202 stop, 2 `length` (sticky, wrong: py4fgen-373#3, py4fgen-98#0).
Continuation tokens: ref 77,593, py4fal 710,496 (the ban arm keeps writing after a ban step where the reference stops on the false
value; the two runaways are inside that total and not split out here). false_ended_no_ban_hit 4 answers / 2 questions in each arm
(PB-52's case, a diagnostic; no verdict changes).

**Trade-off, right bank: 24 pairs, 10 questions: py4fal-ref 24 right, py4fal 24 right, rule and reader; 0 right -> wrong.**

**Outcome (A10 `outcomes.pass`): "py4fal confirmed on fresh-1211's final half"** (4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) ·
LANTA A100 (PC text to cut)), the system's result with its classes. Not yet "confirmed": AGENTS.md step 5's fresh set nobody has read
is a further step (A11, fresh-1217, its own manifest committed in 40e1214). From this read on, fresh-1211's final half is development
rows (fresh-1211 wholly development rows).

### Checks made after the read was printed (advisor, 2026-12-18; none changes the outcome)

- **Banned token taken / `chosen_banned`** (A10 stop): `ban_token_taken` is the sum of `chosen_banned` over `code ban` events
  (tools/igc/code_check.py:2079); counted again on the records directly: 15,334 `code ban` events, 0 with `chosen_banned`. No stop.
- **Shards = the room bank byte for byte** (A10 `read.where`): enforced by finish-on-pc.sh (the shard banks' bytes in name order hashed
  against the whole bank before `read-ban --shard`; the read is held otherwise); it ran, exit 0.
- **A8 open item 5** (an arm the stop kills after its last record, exit 143): not met (exits 0, and 137 for c02's dead attempt).
- **A8 open item 8, the KV peak flag** (growth against 11,264 / 11,795; A10's KV fit for --live 4): **met**, and read after the result
  was printed, not before as `a10_must_hold` asks. Growth by `scripts/pc/py4f_peak_headroom.py`'s own definition (`peak_of`: max(final +
  injected, every act's at + cut_tokens) minus the fork prefix; a first count by retained `continuation_tokens` understated it):
  answers that did not finish `length` grew past 11,264 on every room shard: c00 py4fal 1 (11,930), c01 ref 1 (13,264), c02 ref 2
  (13,567, 12,667) and py4fal 3 (34,949 py4fgen-106#1, 13,627, 12,288), c03 ref 1 (13,014) and py4fal 1 (19,456); right bank 0. So
  the KV fit's peak assumption did not hold. What it can change is health, not answers: no `context shift`, `truncated = 1` or
  over-context line in any server log, and the judge places every KV retry line with only the sticky runaway in flight except c02's dead
  attempt, whose 3 hit answers were rerun in -r2 (A5 rule d). A11 `settled_2026_12_18.kv_growth_term` takes the larger growth (34,949)
  into fresh-1217's KV fit.

## What remains, in order

1. c03 (6815945) and c02-r2 (6816993) run; -r3 for c02 only if -r2 dies (rule d).
2. The LANTA session dropped on 2026-12-17 in the afternoon (connection reset); the jobs continue. The copy-back and the read wait
   for the developer's 2FA.
3. Copy back by A8's draft `copy_back` (A10 `fork_stage.copy_back`: pack-back.sh on LANTA, unpack-back.sh on the PC, into
   `D:/mip-back/f1211final-py4fal`, never C:), then `scripts/lanta/finish-on-pc.sh` per chain (API reader on every attempt,
   read-ban over the attempts, verdict gate, DONE), then read-ban `--shard` over the 4 room shards (A10 `read.where`).
4. Before any result: count `stream action` / `stream action refused` events in every fork record of the stage (A8 tripwire,
   PB-47's restore); the master reads any hit first.
5. One read by A10 (primary: room bank, pass rule lead >= 2, p < 0.05, rule and reader; stops of A8; trade-off on the right bank),
   with the outcome A10 names (confirmed on the final half / stop / no pass / unresolved). No rerun of the stage to reach a pass.
   Once read, the final half is development rows (fresh-1211 then wholly development rows).
