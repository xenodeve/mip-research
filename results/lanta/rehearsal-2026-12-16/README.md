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

## Files

- `hours-fresh1211-refit.json`: the refit (every arm, the normal and slow terms, the drag, the hours, the shard rule).
