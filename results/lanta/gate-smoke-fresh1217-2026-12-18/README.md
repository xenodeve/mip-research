# The gate smoke before fresh-1217, on LANTA (2026-12-18)

**State: gate PASSED 2026-12-18.** Stage 1 ran on the PC and the fork leg on LANTA (job 6819400, pass-check PASS on every line, KV error
lines 0 at live 4). No fresh-1217 row was used and no fresh-1217 answer exists. Counts, exit codes, Slurm states and judge fields were
read; no reply text, no right count and no REPORT line.

Read rules: `results/modules-1205/py4f-fresh-read-rules.json`, addendum **A11** (keys `smoke_folders_2026_12_18`,
`gate_smoke_2026_12_18` with `fork_leg` and `result`, `gate_scope_and_stage1_pin_2026_12_18`). Label of the fork leg: 4B NVFP4 ·
llama.cpp sm_80 · LANTA A100 (PC text to cut), MathBackend Fraction. The two unit-suite jobs below run no model.

## Setup

- Gate: the smoke on development rows runs at the runner commit holding the fresh-1217 wiring, before any fresh-1217 row is used
  (A11 `smoke_gate`). Rows: the smoke set's six development ids.
- Stage 1 on the PC layer (heavy ticket `py4f-smoke-g1217`, 04:30:22 -> 04:44:12, rc 0): 12 records = 6 rows x 2 seeds, every finish
  `stop`; banks `bank-room` 5 forks and `bank-right` 2 forks. The 2026-12-12 smoke's folders were renamed aside first (suffix
  `-a5-20261212`, nothing deleted or edited; A11 `smoke_folders_2026_12_18`), so `pick()` could not reuse the old first pass.
- Fork leg: `scripts/lanta/smoke-fork.sbatch` with `SMOKE_SET=smoke-g1217`, `SMOKE_RUN=$RUNS/py4f-smoke-g1217`, `SMOKE_PAIR=py4fal`,
  `RIGHT=none` (as `fork-fresh1217.sbatch` sets it), `EXPECT="bank-room=10 bank-right=4"`, `--live 4`, frozen tree `run-8e0d7d1`
  (`LANTA_FROZEN=8e0d7d1`), LANTA clone at `40a05c5`, clean.
- Live 4 both ways: `py4f_peak_headroom.py` without `--set` gives the room bank's largest live that fits with the idle slot 6 at the
  smoke's peak growth 11,264, so min(4, 6) = 4; with `--set fresh-1217` the live rule gives 4 (room bank n 4 at H 34,949). Equal.
- A tree change on the way: `f6e1186` (`py4f_peak_headroom`: a bank with fewer answers than live + 1 no longer indexes past its end),
  found when the first run died with an IndexError on the 2-fork right bank. Shown inert on fresh-1211's banks (the same live numbers as
  before) and 70 wiring tests OK (skipped 1). The fork leg runs from the LANTA clone and the frozen tree and does not use this script.

## Jobs of this series

| job | what | partition | state | time | result |
|---|---|---|---|---|---|
| 6819073 | whole unit suite at `40a05c5` | `compute-limited` | COMPLETED | 00:29:10 | `Ran 3004 tests in 1690 s`, OK, skipped=123, rc 0; `sbalance` 108.00, unchanged |
| 6819400 | the gate smoke's fork leg, `smoke-fork.sbatch`, `SMOKE_SET=smoke-g1217`, `py4fal`, `--live 4`, clone `40a05c5`, frozen tree `8e0d7d1` | `gpu-limited` (billing 0) | COMPLETED, exit 0:0 | 00:21:51 | submitted 05:08, started 05:11; AllocTRES cpu=16, gres/gpu:a100=1, mem=124000M, no billing term; `sbalance` 108.00 before and after; ledger line 112 completed |
| 6819412 | whole unit suite at `ec30de2` (the stage-1 runner pin) | `compute-limited` | COMPLETED 00:28:41, exit 0:0 | 0 (no billing term; sbalance 108.00 unchanged) | Ran 3005 tests in 1663.7 s, OK (skipped=123), rc 0: the stage-1 pin holds |

## 6819400: what pass-check and the copy-back showed

- **pass-check PASS on every line:** driver END; both banks, both arms exit 0; records `bank-room` 10/10 and `bank-right` 4/4 per arm;
  READER-PENDING and complete; `read-ban` exit 0; **KV error lines 0 on both banks**; no llama-server left. Server sha256
  `de6ea8f518ef7166` (sm_80 build).
- **Copy-back:** `pack-back` 2 parts (56,842,240 bytes, whole sha256 `4d92153f...`), `unpack-back` OK, to
  `D:/mip-back/smoke-g1217/py4f-smoke-g1217`.
- **Finish on the PC:** `bash scripts/lanta/finish-on-pc.sh <copy> py4fal D:/mip-work-d/run-8e0d7d1 C:/Users/xenod/mip-work/modules-cpu/py4f/smoke`:
  rc 0; bank sha prefixes equal the job's (room `033704924b019cfd`, 5 lines; right `d9c619f1603a33ca`, 2 lines); 0 replies with no verdict in
  all four arm folders; `read-ban` exit 0 on both banks; DONE both.
- **Information, not a gate:** identical first reply on `bank-right` 4/4 (the default RIGHT gate would also have passed); on `bank-room`
  the identical first reply 4 and parted at a step that carried the ban 6.
- **Gate verdict:** every stage ran to its end with exit 0 and records for every row x seed, at live 4 with no KV error line.

How a KV-grep-only FAIL would have been read (A11 `kv_grep_alone`, written before the job): not passed at that live; one more run at
live - 1 in a new folder; a second KV FAIL stops the fork leg. It did not arise.

## What the gate covers and what it does not (A11 `gate_scope_and_stage1_pin_2026_12_18`)

- **Covered live:** stage 1 at the fresh-1217 runner (`py4f_stage1.sh`, set `smoke`); the fork through `smoke-fork.sbatch` ->
  `py4f_fork.sh` (set `smoke-g1217`) with the `py4fal` pair, `RIGHT=none`, live 4, the frozen client tree; the copy-back and the finish
  on the PC.
- **Not exercised live:** `fork-fresh1217.sbatch`'s input checks and its `EXPECT` build; `py4f_fork.sh`'s fresh-1217 branch (the `--live`
  range 1-4 and its equality with A11b's live); stage 1's fresh-1217 literals (`TAGBASE pyf17`, the six chunks). Accepted: the batch file
  only checks its inputs and then execs `smoke-fork.sbatch`, and the fresh-1217 branches refuse before any answer when a check fails.
  They are covered by the stage-1 `--dry` below and, once A11b exists, by a `--dry` of `py4f_fork.sh` for fresh-1217 before the fork submit.
- **What live 4 on 14 smoke answers shows:** the wiring runs without a KV error. It does not show that fresh-1217's banks fit the pool;
  that is A11b's live rule.
- **Stage 1 pinned:** the `--dry` at runner `ec30de2` (`sh scripts/pc/py4f_stage1.sh --dry all 62a2258... fresh-1217`): rc 0, ends
  `PY4F STAGE1 all fresh-1217 --dry END`; chunks c00..c05 to new folders `bed4/fp-pyf17-cNN`; 86 answers per chunk (43 rows x 2 seeds) x 6;
  LIVE=12, CTX=393216; 0 fresh-1211 paths; the reference first-pass flags line md5 `296525975f43` equals fresh-1211 final's. Fresh-1217
  stage 1 runs at runner tree `ec30de2` over `scripts/` and `tools/` (`ec30de21c5f636be25bb923621e1e4c7715f6468`): at `--go`,
  `git diff ec30de2..HEAD -- scripts tools` must be empty, and nothing is committed under `scripts/` or `tools/` until fresh-1217's read.
  **Met:** job 6819412 returned rc 0 (3005 tests OK, skipped=123, the same 123 skipped test names as 6819073, diffed by name, plus f6e1186's one new test).

## Exposure

2026-12-18 01:38: an `ls -la` on LANTA printed the LANTA account name in a tool result. It was run to check a stray empty file left by a
quoting slip in a ledger command; the file was removed. The name is not written in this repository. Plain `ls` is used on LANTA since.
