# Replicating PC-layer results on LANTA (2026-12-16)

The developer's rule (2026-12-16, `AGENTS.md`, "The cycle with LANTA"): each PC-layer result the catalog presents as current is rerun on
LANTA free with the same rows, seeds and flags, so only the environment changes. Arm and reference both run on LANTA, the criterion
below is fixed before the run, and the result is labelled a replication (its rows were already read). It is read beside the PC result as
a reference. LANTA records carry `4B NVFP4 · llama.cpp+MIP · LANTA A100`.

**State: nothing has run on LANTA yet.** The runner, the A4 and A29 specs, the check, the paired read and the PC finish are built and
tested on the PC (`tools/test_lanta_replicate.py`). `--dry` of both specs passes against the PC's own trees, rows and register.

## The list, in order

Group A runs in this order. Each row gets a spec under `scripts/lanta/replicate/specs/` before it runs.

| # | Result | PC record | PC result (the pairs the criterion reads) | Spec | Status |
|---|---|---|---|---|---|
| A4 | Tools TL-gap misses: 9 q x 8 seeds, control vs antiloop | [`tlgap-misses.json`](../../tools-b1/tlgap-misses.json) | samples 2-7: rule 12 vs 0, reader 10 vs 0 (5 q); right 57/57 vs 45/47 of 72 | `a4-tlmiss.env` | built; smoke first |
| A29 | Tools fresh whole bed: 240 q x 2 | [`tlfresh-wholebed.json`](../../tools-b1/tlfresh-wholebed.json) | all 480 pairs: rule 12 vs 2, corrected 12 vs 2 (10 q) | `a29-tlfresh.env` | built; after A4 |
| A9 | Tools fresh trade-off on right answers: 40 right-twice q x 8 seeds | `tlfresh-wholebed.json`, `stage3` | 0 right -> wrong over 320 arm answers (rule and reader); samples 2-7 3 vs 0 | to write | after A29 |
| A10 | Search SE3 (a), own-article tier, check side | `results/modules-1201/se3-*.json` (the exact record is named in its spec) | as its record | to write | after A9 |
| Bed 4 | Bed 4 final half, `stack` vs control (FP-c + FP-d, 60 q x 2) | `docs/INDEX.md` headline row, `results/` record named in its spec | reader 117 vs 97 of 120, `stack` alone right 20, control alone 0 | to write | last of group A |

Not replicated, with the reason:
- **A1:** no trend to confirm.
- **Control-only rows** (SY6, SY7, the F first passes): there is no arm, so there is no lead to replicate.
- **Box rows A18 and A33:** they wait for a port of the stored-box path.
- **Ban rows:** they wait for PB-46 (i), the slow answer after `</think>` on LANTA.

## Criterion (committed before any LANTA run)

For each scorer (the rule, and the API reader's corrected score), on the PC record's own read window, the verdict is one of:

- **same direction:** the lead (arm-only right pairs minus reference-only right pairs) has the PC's sign;
- **replicated:** same direction, and the pass rule holds (lead >= 2, one-sided sign test p < 0.05);
- **not replicated:** the sign is opposite, the lead is 0, or more right -> wrong than fixed.

The pair is **replicated** when both scorers replicate, and **not replicated** when either is not replicated; otherwise it is the same
direction. `scripts/lanta/replicate_read.py` computes this. Pairs outside the window are counted as information only.

Windows: A4 reads samples 2-7, as the PC did (samples 0-1 reuse the whole bed's seeds, the draws its rows were selected on); all 8 are
information. A29 reads samples 0-1, every pair. A9's criterion, when its spec is written, stays the PC's: 0 right -> wrong (reference-only
pairs 0, rule and reader) is replicated; any reference-only pair beyond the arm-only pairs is not replicated.

**On miss-selected sets a smaller lead is expected.** A4's rows are the questions where the PC's control had a stuck answer. LANTA's
control is a different draw in a different environment, so it misses fewer of them and leaves the arm less room. A smaller lead there
with the same sign is "same direction". It is not read as the mechanism failing.

## What differs from the PC run, besides the card

1. **The server is one commit ahead.** The PC ran llama.cpp `598a4d9f2` (`llama-server.exe` sha256 `94ea6fbd...`). LANTA runs
   `mip-channel-2 @ 8fa1099`, built for sm_80. `598a4d9f2` is the direct parent of `8fa1099` (checked in `C:/AI/llama.cpp-mip2`), and the
   one commit is the Q9 post-`</think>` ban-only support, which these arms do not use. The greedy parity of 2026-12-15 was NOT_IDENTICAL
   ([parity](../parity-2026-12-15/README.md)), so LANTA is another environment.
2. **The MathBackend is Fraction, not CUDA.** `MIP_EXPR_DEVICE` is unset. The frozen trees' CUDA path opens a Windows DLL.
3. **One server for both arms.** The PC started one server per arm (one `pc_firstpass.sh` each). Here both arms run on one server, in
   turn: control first, then antiloop.
4. **No API reader on LANTA.** The folder ends `READER-PENDING`. The reader runs on the PC after copy-back (`finish-pair-on-pc.sh`), from
   the PC's tree at the same SHA.
5. **The same in both places:** the client tree (`run-ef162ce`, `run-859c79c`), every flag, `--samples`, `--seed 1`, `--live 12`, np 13,
   `-c 393216`, KV `q8_0`, `-kvu -fa on --no-cache-idle-slots -cram 0 --prio 2`, signals `tokprob,cand` at k 64, and the stall watcher
   (`stall_kill.sh` from the runner repo, which works on Linux, 2,700 s).

**The tree, and its fallback (written, not switched on).** The rule asks for the round's own client tree. `run-ef162ce` and `run-859c79c`
predate LANTA's server by one server commit, so the smoke has to show the old client speaks to the new server. If it does not (a refused
request, no signals, or an error at the channel's `hello`/`open`), the fallback is **both arms at one current tree**: a spec copy with
`REP_TREE` set to the current `main` commit. Its flags are checked again against that tree's `smoke_l4.py` by the same test, and the
record says so. That is the developer's or master agent's call after the smoke; the runner does not switch on its own.

## Commands on LANTA, in order

Run them from the frontend, as the `lanta` skill says.

1. The runner repo at the commit that holds this runner, then the per-SHA tree:
   `bash $REPO/scripts/lanta/setup.sh runner <this commit>`, then `bash $REPO/scripts/lanta/setup.sh tree ef162ce320cd6449fcd0379cee957de192044c77`.
2. The rows and the register into `$W/tools-b1/` (chmod 700). Both files are copied from the PC; nothing prints them.
3. Dry inside the job (cheap): `REP_SPEC=a4-tlmiss REP_DRY=1 SMOKE=1 free-sbatch mip '...' $REPO/scripts/lanta/replicate-pair.sbatch`.
4. The smoke: `REP_SPEC=a4-tlmiss SMOKE=1 free-sbatch ...`.
5. A4: `REP_SPEC=a4-tlmiss free-sbatch ...`.
6. A29 (after A4): `setup.sh tree 859c79c36b3151ecc305c4b25ca104e3cdfe84ff`, then `REP_SPEC=a29-tlfresh free-sbatch ... replicate-pair-long.sbatch`.

**After the smoke,** `$RUNS/rep-a4-tlmiss-smoke-<job>/check-<job>.txt` must say PASS on every line:
- each arm `tir4b exit 0` with 1 record;
- `refused 0`;
- `signal tokprob` > 0 and `signal cand` > 0;
- `signals.jsonl` with one line, not synthetic, tokprob k 64;
- KV error lines 0.

Act events are information only: one row and one seed may draw no loop at all, so the smoke does not show the act path.

**Copy back and finish on the PC:** `pack-back.sh $RUNS/rep-a4-tlmiss <new folder>` on LANTA, then `unpack-back.sh` on the PC, then
`bash scripts/lanta/finish-pair-on-pc.sh <copied rep-a4-tlmiss> C:/Users/xenod/mip-work/run-ef162ce scripts/lanta/replicate/specs/a4-tlmiss.env`.

**A known-answer check of the read** (on the PC, not yet run): `replicate_read.py --ref bed4/fp-tlmiss-control/control --arm
bed4/fp-tlmiss-antiloop/antiloop --window 2-7 --pc-rule "12 0" --pc-reader "10 0"` should give rule 12 vs 0 and reader 10 vs 0. That is the
PC record itself, read back by the new script. The agent did not run it, because it reads the arms' `triage.json`.

## Exposure

On 2026-12-16, while it was locating the runners, the agent that built this printed the first ~600 bytes of
`C:/Users/xenod/mip-work/tools-b1/register.json`. That file is the Tools `lookup` tool's data, from which the Tools answers come. The
agent used none of it and read no row, gold, reply text or verdict. Everything else here was read as flag strings, counts, key names
and sha256 prefixes.
