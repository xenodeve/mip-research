# LANTA fork smoke2b, 2026-12-15 (the `py4fal` pair and the `py4fta` pair)

**Label: 4B NVFP4 · llama.cpp+MIP · LANTA A100.** These are LANTA's first fork smokes. They are never pooled with, and never
compared against, the PC layer's smoke2b (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer): another environment, the greedy parity of
2026-12-15 was NOT_IDENTICAL ([`AGENTS.md`](../../../AGENTS.md), "The cycle with LANTA").

**This is a smoke on development rows, not a result.** It asks whether the fork stage runs to its end on LANTA (the port works);
the counts below are read as that, not as a measurement of the ban. The sign-test p values are copied for the record of what the
smoke read, with 10 and 4 pairs per bank they cannot support a claim.

## Setup (read by the coordinator on 2026-12-15)

| item | value |
|---|---|
| jobs | 6809505 (`py4fal` pair), 6809517 (`py4fta` pair) |
| partition, billing | `gpu-limited`, billing 0, **0.00 SHr** both |
| elapsed | 00:09:55 (6809505), 00:10:30 (6809517) |
| start | each started at once, although `sbatch --test-only` had said 04:22 |
| card | a node with four A100-SXM4-40GB visible; the job used one (`CUDA_VISIBLE_DEVICES` 3 for 6809505, 2 for 6809517; see the setup files) |
| frozen tree | `run-5317b1b` (`5317b1b9...`), clean |
| runner | `74b0594`, clean |
| server | llama.cpp `mip-channel-2` `8fa1099`, `sm_80` build `build-sm80-pcflags`, sha256 `de6ea8f518ef7166` (recorded, not compared with the PC's) |
| GGUF | equal to the PC's (`fddcfc7a...`) |
| flags | `--live 4`, `-np 5`, `-kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2` (`py4f_fork.sh`) |
| MathBackend | **Fraction** (`FK_EXPR_DEVICE=fraction`): the frozen tree's CUDA backend is Windows-only. The arms steered 0 values (audit: steered 0) |
| set | `smoke2b`, development rows: room bank 10 records per arm, right bank 4 per arm |
| reader | none on LANTA (`FK_READER=0`): the API reader runs on the PC after copy-back (`scripts/lanta/finish-on-pc.sh`); folders end `READER-PENDING`. Missing verdicts: 0 in every folder |

The full setup lines are in [`setup-lanta-py4fal-6809505.txt`](setup-lanta-py4fal-6809505.txt) and
[`setup-lanta-py4fta-6809517.txt`](setup-lanta-py4fta-6809517.txt) (the home path and the login name are placeholders; the project paths
are kept).

## The table

Right answers per arm out of the bank's records (room 10, right 4), then the p the coordinator read (one-sided sign test, the PC layer's pass rule); `ref` is the pair's reference arm, `ban` the arm with the ban.

| pair | bank | rule ref / ban, p | reader ref / ban, p |
|---|---|---|---|
| py4fal | room | 0 / 1, p 0.5 | 0 / 1, p 0.5 |
| py4fal | right | 4 / 4, p 1.0 | 4 / 4, p 1.0 |
| py4fta | room | 0 / 2, p 0.25 | 0 / 3, p 0.125 |
| py4fta | right | 4 / 4, p 1.0 | 4 / 4, p 1.0 |

Bans (how many steps, read by the coordinator):

- `py4fal` room: bans on 4 answers across 2 questions, 242 ban steps; `bans_not_false` 0, `ban_token_taken` 0.
- `py4fta` room: 204 ban steps.
- Right bank, each pair: 12 ban steps.
- Right bank: the first reply is identical in the reference and the ban arm, 4 of 4, in both pairs.

## The pass-check lines

`scripts/lanta/` pass-check, copied whole: [`pass-check-py4fal-6809505.txt`](pass-check-py4fal-6809505.txt) and
[`pass-check-py4fta-6809517.txt`](pass-check-py4fta-6809517.txt). Both end `PASS`. Per pair:

- the driver reached its END line;
- every arm exit 0 (reference and ban, room and right);
- records: room 10 and right 4 per arm;
- each folder `READER-PENDING` and complete (`DONE` comes on the PC, after the API reader);
- `read-ban` exit 0; `read-pair` exit 0 for `py4fta` (n/a for `py4fal`, only the `py4fta` pair reads against `py4fal`);
- KV error lines 0 in every folder;
- right bank identical first reply 4/4;
- no `llama-server` left (ports 39010 and 39034);
- the server sha256 `de6ea8f518ef7166` recorded as `info`, not compared with the PC's `9034b7b6`.

## Not read here

- The answers, the gold and the values are not in this folder; the counts above are the whole of what is recorded.
- What the fresh-1211 fork stage on LANTA still needs before `--go` is in the
  [modules master plan](../../../docs/plans/2026-12-02-modules-master-plan.md), Next up item 1 ("LANTA smoke2b").
