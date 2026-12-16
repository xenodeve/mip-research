# The fork stage's TIMEOUT rehearsals on LANTA, 2026-12-16

4B NVFP4 W4A8 · llama.cpp+MIP (`sm_80` build) · LANTA A100, free `gpu-limited` (billing 0), the smoke2b banks (development rows: room 5 lines = 10
answers, right 2 lines = 4) under new set names, py4fal pair (`py4fal-ref` then `py4fal`), `--live 4`, Fraction MathBackend, no reader on LANTA.
The master agent ran and read the jobs on LANTA. The subagent read the folders copied back to the PC, sha-checked, under
`C:/Users/xenod/mip-work/modules-cpu/py4f/lanta-back/` (`smoke2b-to2/`, `smoke2b-to3/`; nothing of 6810052 and 6810082 was copied). Only counts,
exits and times were read. No reply text, value or gold.

| Job | Set, attempt | Submitted as | What it showed |
|---|---|---|---|
| 6810052 | `smoke2b-to`, `fork-bank-room` | `smoke-fork-timeout.sbatch` at `-t 00:05:00`, before `term-forward.sh` | Slurm `TIMEOUT` inside the room's banned arm, with **no `TERM` file, no `DEAD`, no `dead.json`**. The batch shell ran the runner in the foreground with no trap, so SIGTERM ended it and slurmstepd killed the rest before the runner's trap ran (PB-46 (h); fixed: `term-forward.sh`, the arm in the background, `--signal=B:TERM@300`). |
| 6810082 | `smoke2b-to`, the resubmit | `smoke-fork.sbatch` | The resubmit judged the unjudged folder (no rerun spent on it) and exited 4, as the runner's rule for a folder that started and has no judgment says. |
| 6810307 | `smoke2b-to2`, `fork-bank-room` | `smoke-fork-timeout.sbatch` (`-t 9`; read from the gap: 205 s from the setup line to TERM lies in `-t 9`'s 180-240 s, not `-t 11`'s 300-360 s) | The lead TERM (`--signal=B:TERM@300`) came **between the arms**, at 02:36:49, 205 s after the setup line (02:33:24). `py4fal-ref` had exit 0 with 10 records, and `py4fal` had not started. `TERM`, `DEAD`, `dead.json` (`stopped_by` TERM) and `rerun-keys-py4fal.json` (10 keys) were written in the same second. Exit 4. pass-check FAIL, as expected for a stopped attempt. |
| 6810310 | `smoke2b-to2`, `fork-bank-room-r2` | `smoke-fork.sbatch` (`-t 1 h`) | This was `py4fal`'s 10 answers alone. 9 of 10 had records by 1,134 s. The 10th (`py2gen-58#2`) was **still in flight at the lead TERM at about 55 min** (TERM 03:32:24): at least 3,236 s in flight, its slot at least 40,200 cells. Judged: hit 1, `begun_no_record` 1, `rerun-keys` 1, tir4b exit 143, exit 4. This is the slow answer of PB-46 (i). |
| 6810311 | `smoke2b-to3`, `fork-bank-room` | the `-t 11` rehearsal (from an edited copy; now `scripts/lanta/smoke-fork-timeout-t11.sbatch`; TERM 327 s after the setup line, inside `-t 11`'s 300-360 s) | The lead TERM came **inside the banned arm** at 5 of 10 answers (TERM 02:43:20; setup 02:37:53). tir4b exit 143. Judged: hit 5 (4 had begun, 1 had not), `rerun-keys` 5, exit 4. pass-check FAIL (stopped attempt). It ran on the same node and at the same time as 6810310, on another card. |
| 6810313 | `smoke2b-to3`, `fork-bank-room-r2` and `fork-bank-right` | `smoke-fork.sbatch` | `-r2` ran the 5 hit answers (exit 0, 18-26 ms a token throughout, replies up to about 8.2k tokens). The right bank ran whole. **pass-check PASS.** Finished on the PC with `finish-on-pc.sh` on 2026-12-16: rc 0. Both folders DONE (`fork-bank-right`: bank equal to the job's, 0 replies with no verdict, read-ban exit 0. `fork-bank-room-r2` read over `fork-bank-room` and `-r2`: 0 with no verdict, read-ban exit 0). |

## What the rehearsals settle, and what they do not

- **The stop path works on LANTA as built.** A lead TERM between arms (6810307) and one inside the banned arm (6810311) were each judged in the
  same second. The resubmit went on to `-r2` with the hit answers only. The chain was finished on the PC (6810313, PASS).
- **A slow answer after `</think>` reaches the wall** (6810310, PB-46 (i)). Its server requests ran alone at 154-231 ms a token, at 32k-40k
  cells. The line fitted to them gives about 167k cells by a 24 h wall: alone, short of the 262,144-cell pool. With the room bank's longest
  co-flyers the shared pool (`-kvu`) fills at about 83k cells, about 18,800 s into the answer. So the end is a TIMEOUT or a pool-full stall, depending on the other slots. While it ran, the other answers of its arm slowed about 7x (seconds per kept token, median, against the same keys' fastest
  LANTA run). The same key finished at normal speed in three other LANTA runs (6809505: 9,870 tokens in 278 s; 6809517; 6810313).
- **The hours are refitted** on every arm above (`hours-fresh1211-refit.json`, `scripts/lanta/fork_hours_refit.py`): low 1.1 h, and 5.0 h a pair
  with no slow answer (pooled maxima, prefixes not scaled; `fork_hours.py`'s scaled 8.4 / 10.4 h stand beside it). With one slow answer, the attempt
  reaches the wall. The old "11.5 / 13.5 h with one runaway" is withdrawn. The shard rule follows from the refit: room in 3 shards of at most
  23 lines, right whole (`shard_rule`); 3 is a lower bound, since the drag 7.19 is a snapshot while the slow answer's per-token time kept rising.
- **Not settled (settled later the same day, job 6810794: the values proved false, rebuild by rebuild; section below):** what in the channel's post-`</think>` step grows with the reply. A CPU re-run of the ban step and the stream push on a 25k-token
  reply gives about 12 ms a token against about 200 observed (PB-46 (i)). How often the slow mode comes: 1 answer in the LANTA ban-arm
  answers on record (now 3 answers, all of one question, `py2gen-58`: 6810310's `#2`, 6810794's `#2` and `#3`; the denominator of rounds run is the master's).

## The ban trace, the PC's ban-arm runs and path (a) (2026-12-16, later; subagent, CPU only, no engine)

- **The trace the runner keeps** (`scripts/pc/py4d_fork.py` `BanTrace`, `MIP_BAN_TRACE=1`; on by default in `smoke-fork.sbatch`, so in every LANTA fork
  job): one line per channel ask after `</think>` in `<arm folder>/ban-trace.jsonl`, flushed every 64 lines or 2 s (a stop loses at most that):
  the answer's key, the ask's index, cells and position, whether the ban was armed, its ids, its answer's code, whether it took the candidate
  walk, the number of values proved false, the slot's kind, length and trailing whitespace run (from the ban's own `slot_of` call), the reply length
  tir4b decoded, and the times: the whole step (`whole_ms`, the fork runner's counter included), tir4b's part, `CodeBanRead.ban`, `slot_of`, the
  decode, the step's CPU time on its thread (`cpu_ms`: whole minus CPU is time waiting, the GIL included), and the wall time since the previous
  ask of the same answer (`dt_ms`, start to start: the token time the answer saw) and since the previous step's end (`gap_ms`: everything outside
  the service step: the shim, the server, the decode on the card, the stream push). Counts, times and fixed codes only (`tools/test_ban_trace.py`).
- **Gate** (`scripts/pc/ban_trace_gate.py`, [`ban-trace-gate-pc.json`](ban-trace-gate-pc.json)): this repository's runner on the frozen tree
  `run-5317b1b`, the trace off against on at every step of the LANTA smoke2b, to2 and to3 copies (75 answers): **38,690 steps, 36,299 armed, 197
  with a ban, as `ban_text_gate.py`'s; 0 differ** in (armed, ids), the pending ban, the counter, the events and the shadow bans; trace lines =
  asks (38,690), armed lines = `ban_step_ms` (36,299). PASS. Its cost: median 0.787 -> 0.816 ms a step.
- **The PC's ban-arm runs** ([`pc-ban-arm-mining.json`](pc-ban-arm-mining.json); `scripts/pc/llama_log_requests.py` on the server logs, records'
  `ban_step_ms`, counts and times only):
  - `devlook-py4e-final` (146 answers) ran tree `run-d4d5820`, which has no channel post-think ban (`channel_code_ban_step` absent): it used the
    one-token HTTP path (`tir4b.code_ban_step`; hence its 438 MB log). Not the path of the slow LANTA answer: not mined for it.
  - No PC run on a tree with the channel ban (8855386, 62a2258, 02fd0be, 5317b1b) has a reply after the last `</think>` longer than 4,779 tokens
    (`fresh94` room `py2gen-97#1`); LANTA's records reach 7,730 (6809505, `py2gen-58#2`), the slow answer about 17-25k.
    The longest answer, `fresh94` room `py2gen-186#2` (run-8855386, 243,573 tokens to `length`), wrote `</think>` 246 times in its reply, so
    tir4b's reply (after the last `</think>`) never passed 2,319 tokens. Run alone from about 40k cells to the pool's end, its server requests ran
    at **25.4 ms a token at 40-60k cells and 35.9 at 160k-262k** (about 0.05 ms per 1k cells), against LANTA's 6.9. So on the PC the cells alone
    do not slow a ban-arm answer; a long reply after `</think>` on the channel path was never reached on the PC, and the PC has no answer to
    replay for the slow mode.
- **Path (a) measured** ([`ban-patha-bench-pc.json`](ban-patha-bench-pc.json), `scripts/pc/ban_patha_bench.py`, the frozen `code_check`): a slot
  'on' a value proved false over a whitespace run costs `CodeBanRead.ban` **8.3 ms + 0.096 ms per character of the run** (8.3 / 102 / 195 / 392 ms
  at 0 / 1k / 2k / 4k for spaces, the same for newlines, indented lines 108 / 207 / 760 at 1k / 2k / 4k); a slot 'off' 0.02-0.2 ms. The slot is everything after the last opener
  (`slot_of`), so while it stays 'on' it grows with every character written. The 4B writes whitespace runs at 20-111 characters a token
  (`'    \n'` 20, `'\n'` 31, `' '` 111). **If the run grows with the reply,** path (a) gives at least 96 ms per 1k reply tokens at one character
  a token on the PC (about 190 on LANTA at its 2x), 14-28 times the 6.9 ms per 1k cells observed, and far more at the 4B's whitespace tokens;
  **if the run is fixed,** a slope of 0 and a level of 8.3 + 0.096 x run ms (LANTA's 154 ms would need a run of about 700 characters). Path (a)
  alone fits the slope only if the run grows about 0.04-0.07 characters a token, which the bench does not show (it varied whitespace runs
  with one value proved false; another slot shape or more false values were not measured). The trace decides:
  `ban_ms` against `ws` and `sl` on the slow answer's lines. The trace file is appended to: a rerun goes to a new folder (`-r2`, `-r3`,
  `py4f_fork.sh`), so one file holds one attempt; a run started again by hand in the same folder adds to it (the lines' `t` tells them apart).
- **The replay of a real reply** (`scripts/pc/ban_reply_replay.py`: the stored ids walked token by token through the frozen `slot_of` and
  `CodeBanRead.ban`, the resume and memo live, a `</think>` in the reply restarting it as tir4b does): ([`ban-reply-replay-pc.json`](ban-reply-replay-pc.json)) the slow key's normal LANTA finish
  (6809505 `py2gen-58#2`, 9,870 tokens): slot 'off' at 9,619 steps, 'no token' 240, a ban 2, trailing whitespace at most 2 characters, `ban` median
  0.06-0.45 ms a step; the PC runaway (243,573 tokens, 246 `</think>`): 'off' at 241,104 steps, `ban` median 0.03-0.05 ms throughout, trailing whitespace
  at most 2. Neither took path (a) over a growing run: their only steps of 100 ms or more (the watcher's slow line) are the first candidate walk after the ban was built (5-6 steps after it, a 'span' slot of length 0, no whitespace): 11 of the runaway's 246 rebuilds at 365-579 ms and one at 849 ms in the LANTA reply, a cold first walk, not a slope. What the lost slow reply did is the trace's to show.
- **The LANTA reproduction job** (`scripts/lanta/ban-trace-repro.sbatch`, `scripts/lanta/ban_trace_watch.py`): rounds of the smoke room bank under
  `smoke2b-tr1-rNN`, the trace on; stop rule fixed before any trace was read: an answer whose last 200 asks have a median wall time of 100 ms or
  more, held 900 s (it never fired in job 6810794's slow mode; replaced by the mean of the last 1,024 asks, section below); or 100 banned answers; or the 1 h wall. `MIP_CHANNEL_TIMING` is not set: the service writes it only at `stop()`, which a
  SIGTERM-stopped runner never reaches.

## The slow mode reproduced with the trace: LANTA job 6810794 (2026-12-16; the master ran the job, the subagent read the copy, CPU only)

4B NVFP4 W4A8 · llama.cpp+MIP · LANTA A100. Round 4 of `smoke2b-tr2` (`scripts/lanta/ban-trace-repro.sbatch`), room bank, `py4fal`, runner `692253f`
on the frozen tree `5317b1b`, stopped by the lead TERM at 55 min (the watcher's rule never fired). Copied back and sha-checked by the master at
`C:/Users/xenod/mip-work/modules-cpu/py4f/lanta-back/smoke2b-tr2-r04/`: `py4fal/ban-trace.jsonl` (45,781 lines), `llama.log`, `dead.json`
(hit and `begun_no_record` `py2gen-58#2` and `#3`, tir4b exit 143), `TERM`. Read with `scripts/pc/ban_trace_read.py` into
[`ban-trace-6810794.json`](ban-trace-6810794.json); counts and times only, no reply text, value or gold (the trace reading opened no records or ids; the carry gate below walked
the stored ids, counts only).

- **The cause (PB-46 (l)):** the two slow answers, the two samples of one bank line, ran in lockstep for about 1,925 s. `#3`'s service step
  took 1,567 s of its 1,922 (CPU 1,489 s), nearly all `CodeBanRead.ban`, on the steps that took the candidate walk: 12.1 ms per value proved
  false 'on' the slot (`#2`: 13.1), and that count rose 1 -> 52 because the reply wrote `</think>` again every 288 asks (median), each a rebuild of
  the ban with one more value and nothing walked kept (`tir4b.py:1392-1398`, `code_check.py:1432`, `:1451-1460` in the frozen tree). Slot
  lengths at most about 190 characters (median per sixth), trailing whitespace at most 2, the decode 0.2-0.4 ms a step: not path (a), not the cells,
  not the reply's decode.
- **The drag (PB-46 (m)):** `#2` waited, its own service 283 s of 1,926: 1,420 s of its 1,637 s gap lie under `#3`'s service steps, its next ask 38 ms
  (median) after `#3`'s step ended, the two alternating at 36,516 of 36,689 adjacent steps: the server samples slot after slot and waits for each
  slot's plan (`common/mip-channel.cpp` `take_plan`), so the slowest plan sets every slot's token time (print_timing's last three 1024-token requests of
  the two busy slots, ids not mapped to answers: 182-225 ms a token, as the trace's mean `dt` over its last sixth).
- **The watcher (PB-46 (n)):** the median rule never fired (median of the last 200 asks about 18-24 ms: 65 % of the asks were under 50 ms; 31.5 % of `#3`'s and 10.8 % of `#2`'s walked). Now the mean
  of the last 1,024 asks at 100 ms or more, held 900 s; `--check` reads traces already written. On this trace: STOP on both slow answers (highest
  1,024-ask mean 248 ms, slow from about 565 s), none on the banned arm's two normal answers (highest 49.3 and 25.6 ms) or the reference arm.
  Not tested here: the normal rounds `smoke2b-tr1` and `tr2` r01-r03 (not copied back): `python scripts/lanta/ban_trace_watch.py --check
  --traces '<runs>/py4f-smoke2b-tr*-r0[1-3]/fork-bank-room/py4fal/ban-trace.jsonl'` on LANTA, exit 0 expected.
- **A fix on main (PB-46 (o)), not in the frozen tree:** `code_check.BanCache`, each value's banned ids at one slot kept across one answer's
  rebuilds. Gate (`scripts/pc/ban_text_gate.py --carry --rounds 4`, [`ban-carry-gate-pc.json`](ban-carry-gate-pc.json)): 66,772 steps (23,555 in the rounds) of the smoke2b, to2, to3 and tr2-r04 copies, 0 differ, PASS (128 bans built, 1,850 cache hits of 4,590 lookups, at most 4 values in one ban). Bench
  ([`ban-carry-bench-pc.json`](ban-carry-bench-pc.json)): 67.9 -> 3.9 ms a step at 41-50 values on the PC. Expected, if the slot texts recur: up to about 1,325 s of `#2`'s
  1,637 s gap (1,391 s of it lie under `#3`'s walked steps, about 95 % of whose time is the re-walk of values already walked) and about 1,450 s of
  `#3`'s own service. Not shown on LANTA: the recurrence is inferred from lengths. The check: `scripts/lanta/ban-carry-repro.sbatch`, set
  `smoke2b-tc1`, on a main tree with the cache (setup.sh tree <SHA>, `REPRO_TREE_SHA`), read with `ban_trace_read.py`: walked `ban_ms` flat
  against `nf` and the gap sum falling. The frozen tree `5317b1b` does not have the fix.
- **The hours:** "with one slow answer, the attempt reaches the wall" stands; the slow-mode line's slope is the rate of rebuilds times about 12 ms
  a value, not the cells; the two slow answers share a bank line, so one shard holds both.

## Files

- `hours-fresh1211-refit.json`: the refit (every arm, the normal and slow terms, the drag, the hours, the shard rule).
- `ban-path-profile-pc.json`: the whole per-token service path of a ban arm after `</think>` on the PC CPU, frozen tree `run-5317b1b`, a synthetic
  41,000-token reply (`scripts/pc/ban_path_profile.py`): 5.2 / 12.8 / 20.7 ms at 10k / 25k / 40k reply tokens, by component (PB-46 (i)).
- `ban-path-profile-pc-fixed.json`: the same on main with the O(reply) decode and `answer_start` fix: 1.6 / 3.3 / 5.1 ms.
- `ban-text-gate-pc.json`: the fix against the old code at every step (`scripts/pc/ban_text_gate.py`): 38,690 steps of the LANTA smoke2b, to2 and
  to3 copies plus 1,642 steps of a 41k synthetic reply, 0 differ.
- `peak-headroom-lanta.json`: the KV peak over LANTA's smoke records and the fit on the room and right banks (`scripts/pc/py4f_peak_headroom.py`):
  longest growth over the fork prefix 11,795 (LANTA job 6809505, `py4fal`, `py2gen-58#2`), live 4 with the idle slot spare 28,498 at it (PB-42).
  **Its `build` line says "PC layer", which is wrong for the LANTA smoke arms it reads** (`py4f-smoke2b`, `-to2`, `-to3`: 4B NVFP4 W4A8 ·
  llama.cpp+MIP · LANTA A100); the numbers are those records'.
- `ban-trace-gate-pc.json`: the ban trace off against on (`scripts/pc/ban_trace_gate.py`): 0 differ, PASS.
- `ban-patha-bench-pc.json`: path (a) on the frozen `code_check` (`scripts/pc/ban_patha_bench.py`).
- `pc-ban-arm-mining.json`: the PC's ban-arm runs, their trees, the longest replies after `</think>`, and the fresh94 runaway's token time against
  cells alone (`scripts/pc/llama_log_requests.py`).
- `ban-reply-replay-pc.json`: real replies walked through the frozen ban (`scripts/pc/ban_reply_replay.py`).
- `ban-trace-6810794.json`: the slow mode's trace read (`scripts/pc/ban_trace_read.py`): per answer sums, six bins, the walk's fit on the values proved false, the rounds, the pair's waits.
- `ban-carry-gate-pc.json`: `code_check.BanCache` carried against not carried at every step (`ban_text_gate.py --carry --rounds N`): 66,772 steps, 0 differ.
- `ban-carry-bench-pc.json`: the step's cost over 50 rebuilds with and without the carry (`scripts/pc/ban_carry_bench.py`).
- `ban-trace-keys-cost-pc.json`: the cost of the trace's key hashes at 52 values (`scripts/pc/ban_trace_cost.py`, PB-46 (p)).
- `ban-trace-gate-keys-pc.json`: the ban trace with the key hashes off against on (`scripts/pc/ban_trace_gate.py`), the tr2-r04 copy included (PB-46 (p)).

## The key hashes and the in-flight ids (PB-46 (p), 2026-12-16, for set smoke2b-tr3)

Whether `code_check.BanCache` gets hits on the slow mode is unmeasured: tr2-r04's trace keeps the slot's length, not its text, and the
slow answers' token ids were lost (tir4b writes `ids.jsonl` only for answers that finished; `py2gen-58#2` and `#3` were stopped by TERM).
From the runner commit that adds them, every trace line where the ban walks carries `rb` (the rebuild index: which ban object of the
answer), `von` (values walked, one BanCache lookup each) and `kh` (a 12-hex sha1 per value of the key BanCache would use: hashes only,
no slot text and no value; the hash is salted per process and the salt is never written, so a hash is comparable only inside one process, and each line carries `ru`, a random per-process run id, that the reader groups by), with `kms` (each value's walk in ms). `scripts/pc/ban_cache_hits.py <ban-trace.jsonl>...` reads them.

**`<arm>/inflight-ids.jsonl` holds token ids, not text.** On SIGTERM (the lead TERM, the watcher's stop, a scancel) a runner with
the trace on flushes `ban-trace.jsonl` and writes one line per answer that began and did not finish: id, sample, `prompt_ids`, `out_ids`
(the ids taken, plus the ids of the request the service had last seen), `taken`, `in_request`. Then it ends by the signal (exit 143) as
before. It is NOT `inflight.jsonl`, another file. Decode it only on the PC, under the same rules as `ids.jsonl`.

## Criterion for the BanCache proof round smoke2b-tc1 (fixed 2026-12-16 before the submit)

Tree a0b0a02 (BanCache carry, PB-46 (o)), trace on. The round is informative only if some ban-arm answer reaches about 19 values proved
false in one ban (the level of py2gen-58#2 in tr2-r04). Then: pass if walked `ban_ms` stays flat against the value count (no ~12 ms per
value growth), with the cache hit share reported; fail if it grows as before. No answer reaching ~19 values: "not shown", run more rounds,
never reported as fixed. The read is accepted only once the unit suite at a0b0a02 on LANTA is rc 0. Recorded beside it: the ban arm's
own behaviour (one reply wrote `</think>` about 52 times, each with a new false value) is a finding apart from the speed.

**Amendment (2026-12-16, before tc1's submit):** the tree is `bb7e4c9` (main with BanCache, the free_port fix and the walled LANTA box), not
`a0b0a02`. Its Q3 gate passed on LANTA (job 6812084, 81 flag sets, walled box: bubblewrap 0.13.1, box python 3.11.9;
`results/modules-1201/q3-stamp-bb7e4c9.json`). Its unit suite on LANTA (6812083) had one failure, in `build-bwrap.sh`'s sha check (a
frontend build script, a locale range); `8e0d7d1` fixes it and is rc 0 (6812169), and `git diff --stat bb7e4c9 8e0d7d1` is that one file
only. The pass still needs an answer reaching about 19 values proved false in one ban; the sbatch header's "one answer that rebuilds is
enough" is not the pass.

## Criterion for smoke2b-tr3 (fixed 2026-12-16 before the submit)

Frozen tree 5317b1b (no cache), runner with the salted key hashes, `rb`, `von`, `kms` and `inflight-ids.jsonl` on TERM. Informative only
if one ban-arm answer shows rebuilds with `von` growing to about 19 (the level of py2gen-58#2 in tr2-r04). Then report, per answer, the
share of lookups seen in an earlier rebuild of the same answer and process (`scripts/pc/ban_cache_hits.py`), per rebuild, and the `kms` that
share would save. A share near 0 on the slow answers stops PB-46 (o)'s claim; a high share makes the Q3 gate of a0b0a02 and tc1 worth
running. No slow answer: "not shown"; an identical resubmit follows. If `inflight-ids.jsonl` comes back, the slow answers are replayed on
the PC CPU at main with and without the cache. The watcher stops ~900 s after the slow mode starts; in tr2-r04 #3 had passed 19 values well
before that point, so the hold is kept. The TERM handler runs live here for the first time; before this runner serves a measured fork, the
TERM rehearsal is rerun with the trace on.

Amendment to the tr3 criterion (2026-12-16, before the trace is opened): the 19 and 52 of tr2-r04 were values proved false (`nf`), not
values walked at the slot (`von`, which can sit lower). The round is informative if one ban-arm answer's `nf` grows to about 19; `von` is
reported beside it.

## Result: smoke2b-tr3 (job 6811273, 2026-12-16), informative

The slow mode came back in round 04 again (py2gen-58#2; tr2 also in round 04). The watcher's mean rule saw it (115-154 ms mean of the last
1,024 asks) but its hold had reached ~432 of 900 s when the wall's lead TERM ended the round (`dead.json` placed_by wall). The TERM path ran live for the first time: tir4b exit 143, DEAD, `dead.json`, `rerun-keys-py4fal.json` (1 key, the
in-flight answer), TERM and `inflight-ids.jsonl` (1 line, py2gen-58 sample 2, 34,622 output ids) all written. py2gen-58#2: 22,058 asks, 51 rebuilds, `nf` and `von` both up to 51 (past the
criterion's ~19). Service 1,427 s, of it ban 1,384 s.

`scripts/pc/ban_cache_hits.py` ([`ban-cache-hits-tr3-r04.json`](ban-cache-hits-tr3-r04.json)): 131,261 lookups, 125,695 (95.8 %) already
seen in an earlier rebuild of the same answer and process; 1,307.6 s of the 1,363.2 s walked would be saved (cap not reached:
`cap_may_clear` false). Per the committed criterion the share is high: PB-46 (o)'s BanCache reaches the slow mode, so the Q3 gate of the
cached tree and the tc1 live proof are worth running. 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100; frozen tree 5317b1b, runner
39023a9.

## Criterion for the carry replay of tr3-r04's slow answer (fixed 2026-12-16 before the submit)

`scripts/lanta/ban-carry-replay.sbatch` (free `compute-limited`, `-c 4`, `-t 3 h`, lead TERM 300 s) runs `scripts/pc/ban_carry_replay.py`
from a main tree `$W/run-<7>` (CPU only, no engine, `MIP_EXPR_DEVICE=fraction`): `py2gen-58#2`'s in-flight ids (prefix 14,329, reply
20,293 tokens with 50 `</think>`) stepped through the tree's own `channel_code_ban_step` at every reply token, twice interleaved, with the
BanCache carried (`Rollout.code_ban_carry` True) and without it (False). Inputs copied into the run folder and checked by sha256 prefix
against the PC copies: `inflight-ids.jsonl` d0394aa6f60062ff, `setup` fd61a95029b59e30, `arm.json` be9e96f46503e6e3 (all from
`$RUNS/py4f-smoke2b-tr3-r04/fork-bank-room`), `bank-room.jsonl` 29aed9827cf432ef.

- **Stop:** one step whose (armed, banned ids, pending ban, harness counter) differs between the passes, or nf per ban unequal, stops the
  cache; it is reported by step, rebuild, nf and kind of difference (armed / ids / pending / counter, and the size of the ids' symmetric
  difference), never a value or an id.
- **Read, if 0 differ:** the steps with a non-empty ban and the non-empty cache hits (how much of the 0 is not empty against empty);
  bans and max nf (the run's rc is non-zero unless nf per ban equals the builds-only sequence); walked `ban_ms` per pass, total and per ban, against nf; value walks per pass; BanCache lookups
  and hits (split into an earlier rebuild and the same one) set beside the trace's prediction (95.8 %, 125,695 of 131,261 lookups,
  1,307.6 of 1,363.2 s walked). The replay's asks are not the live answer's (one per kept reply token against 22,058 live asks, with no
  rewinds), so its counts are set beside the trace's, never equated with them.
- **Depth check, before the run** ([`ban-carry-replay-builds-pc.json`](ban-carry-replay-builds-pc.json), PC CPU): the ban built at each
  `</think>` of the kept reply gives 51 bans with nf 1, 2, ..., 51, the depth of the trace (`rb` 0-50, nf to 51); the tree's parse of
  `py4fal` equals `arm.json`'s flags.
- **PC prefix test** (the first 3 bans, [`ban-carry-replay-prefix3-pc.json`](ban-carry-replay-prefix3-pc.json), PC CPU, the
  script at the commit after 5d68b41, the vocabulary trie built untimed before the loop, 11 s): 2,788 steps, **0 differ**, nf 1-3 equal
  per ban and to the builds-only sequence, the uncached pass holds no cache; only 6 steps had a non-empty ban (the rest compared empty
  against empty; 3 cache hits were non-empty); 263 walked steps in each pass; value walks 264 carried against 523 not; 523 lookups, 259
  hits, all from an earlier rebuild (49.5 %, near the 3-ban ceiling of 261: ban r can serve at most r-1 of its r values); walked
  `ban_ms` 2.75 s carried against 5.55 s not (per walked step 10.4, 10.6, 10.3 ms carried; 11.9, 21.1, 30.3 ms not). This proves the
  code path only; the claim at 51 values, and how many steps carry a non-empty ban there, is the LANTA run's.
- **Also in the job:** `probe.txt`, whether unprivileged user namespaces work on a compute node (`unshare -U true` rc), `command -v bwrap`,
  `/usr/bin/python3 -V` (the Q3 gate's box question); it cannot fail the job.

## Result: the carry replay at 51 values (LANTA compute-limited job 6811796, 2026-12-16)

py2gen-58#2 of tr3-r04 replayed from its in-flight ids (prefix 14,329, reply 20,293 tokens, 50 `</think>`) at tree 56b1add, with the
BanCache carried and without it, step by step: 20,293 steps, 1,275 with a non-empty ban, 51 bans with nf 1..51 equal to the builds-only
sequence, **0 steps differ**; 1,225 cache hits returned a non-empty ban (so the equality is not empty against empty). Cache: 131,312
lookups, 125,745 hits (95.8 %, the trace predicted 95.8 %), no cap clear. Walked ban time 1,560.0 s without the cache against 74.0 s with
it (95.3 % saved); per ban 30.6 s against 1.45 s. Per the committed criterion the cache is kept; next: the Q3 gate of a cached tree, then
tc1 live. Records: [`ban-carry-replay-6811796.json`](ban-carry-replay-6811796.json).

Probe on the compute node ([`ban-carry-replay-6811796-probe.txt`](ban-carry-replay-6811796-probe.txt)): `unshare -U true` rc 0 (user
namespaces work), no `bwrap`, `/usr/bin/python3` 3.6.15. So a user-built `bwrap` can give the walled box on LANTA without a no-wall ruling;
the box's interpreter (the system 3.6 under `_PosixBox`'s PATH) is still to be matched to the PC stamps' Python before a gate there.

## Engine repeat across the repro rounds (read on the frontend, 2026-12-16)

The repro rounds draw the same seeds every round (the round number is in no seed). `scripts/lanta/aa_compare.py` over the ban arm's
`ids.jsonl` of finished answers: tr3 r01 against r02, 10 answers (3 q): 5 identical, 5 part (median token 8,415, min 4,626); tr3 r01 against
r03: the same; tr2 r01 against r02: 6 identical, 4 part; tr2 r01 against tr3 r01: 5 identical, 5 part. So the fork setup does not repeat a
request either (PB-48): about half the answers take another path from the same seed. The slow mode in round 04 of both tr2 and tr3 is two
draws of this kind, not a round-fixed seed; whether round 04 is more than chance (2 of 2 against 0 of 6 in rounds 1-3) is not shown.

## Result: smoke2b-tc2, the BanCache live proof (2026-12-16)

Job 6812585 (set `smoke2b-tc2`; `tc1`'s folder name was taken by 6811020, so the set was renamed, nothing else changed), `gpu-limited`,
billing 0, tree `bb7e4c9` (BanCache, Q3 stamp from LANTA), runner `run-d4029ab`, smoke room bank, py4fal-ref then py4fal, `--live 4`, ban
trace on. Rounds 01-05 exit 0; round 06 was ended by the job's wall (exit 1, TERM). Read with `scripts/pc/ban_trace_read.py` on each round's
`py4fal/ban-trace.jsonl` (counts and times only). Label: 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100.

**By the criterion fixed before the submit (amended to `bb7e4c9`): PASS.** Two answers went far past the ~19 values the criterion asks for:

| round, answer | rounds of rebuild | values proved false (nf) | walked `ban_ms` against nf (fit) | median `ban_ms` at the last nf | mean token time by sixth of the answer |
|---|---|---|---|---|---|
| r04 `py2gen-58#3` | 48 | 48 | 0.07 ms per value, intercept 11.8 ms (4,031 steps) | 13.3 ms | 27.7, 20.0, 18.1, 18.1, 19.1, 24.5 ms |
| r05 `py2gen-58#2` | 66 | 67 | 0.01 ms per value, intercept 13.2 ms (5,528 steps) | 15.8 ms | 28.5, 21.1, 15.0, 13.1, 13.5, 24.0 ms |

On the frozen tree without the cache (6810794, tr2-r04) the same fit gave 12.1 ms per value and a pair's token time near 200 ms. With the
cache the walked ban stays at about one value's walk whatever nf is, and the token time stays at the normal 13-28 ms: the slow mode is gone.
The ban arm's own behaviour stands as a finding apart from the speed: in both rounds `py2gen-58` wrote `</think>` again with a new value proved
false 48 and 66 times (the `--turn-anchor` question, open).

## Correction: the slow mode is tied to later rounds, beyond chance (2026-12-16)

The note above ("round 04 not shown to be more than chance") no longer fits. `nf` max of the ban arm per round, over every set (tr1, tr2,
tr3, tc2; counts from each round's `ban-trace.jsonl`): rounds 01-03, 10 rounds: 2-4 each; rounds 04 and later, 5 rounds: tr2-r04 52, tr3-r04 51,
tc2-r04 48, tc2-r05 67, tc2-r06 3. So 4 of 5 later rounds against 0 of 10 early ones (Fisher's exact, one-sided, p = 5/1365 = 0.0037).
What a round inherits was checked: each round starts its own server (its `llama.log` begins at 0 s; one `setup` line, the same binary
sha256 de6ea8f518ef7166), the rows and seeds are the same, and the finished answers of r01 against r04, r05 and r06 are 6 of 10
token-identical (`aa_compare.py`). So no server state carries between rounds. Not yet checked: what changes with time inside the job (the
GPU's clocks and temperature after about 25 minutes of load, which would change the timing of the asks and so the batch makeup that PB-48
showed moves the tokens). Open; the speed fix does not depend on it (tc2's two slow answers were fast).

## tc2's outcomes (fields `right`, `finish`, `tokens` only; 2026-12-16)

The smoke room bank (rows the reference fails), 10 answers per arm per round, 6 rounds: the reference right 0 of 60 (110,431-110,610 tokens a
round); the ban arm right 9 of 60 (2, 1, 2, 1, 1, 2 by round; 125,424-147,760 tokens a round, +14 to +34 %). `py2gen-58`: the reference
wrong in all 24 (every finish `stop`, 8,426-14,479 tokens); the ban arm right in 1 of 24 (r03 #2, 18,277 tokens). The two answers that rewrote
`</think>` 48 and 66 times (r04 #3, 41,968 tokens; r05 #2, 39,757 tokens) ended wrong: each new value the arm banned was replaced by another
wrong one. No answer was cut (all `stop`). (Corrected 2026-12-16: this repeated-rewrite case is not the one `--turn-anchor` handles; each round carries a new value proved false, so its exact-cycle repeat cannot fire; [fresh-1211 plan](../../../docs/plans/2026-12-16-fresh-1211-go-plan.md), section 2.)
