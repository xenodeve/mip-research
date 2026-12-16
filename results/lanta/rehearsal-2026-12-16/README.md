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
- **Not settled:** what in the channel's post-`</think>` step grows with the reply. A CPU re-run of the ban step and the stream push on a 25k-token
  reply gives about 12 ms a token against about 200 observed (PB-46 (i)). How often the slow mode comes: 1 answer in the LANTA ban-arm
  answers on record.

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
  more, held 900 s; or 100 banned answers; or the 1 h wall. `MIP_CHANNEL_TIMING` is not set: the service writes it only at `stop()`, which a
  SIGTERM-stopped runner never reaches.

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
