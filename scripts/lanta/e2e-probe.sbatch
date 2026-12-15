#!/bin/bash
# The two channel end-to-end tests that failed in the LANTA suite (jobs 6809504, 6809628), run through scripts/lanta/e2e_probe.py,
# which keeps what the tests throw away: the fake llama-server's log and --timing (each plan's wait, the misses) and each steer's
# not_applied reason, as counts and short fixed reasons only (no record text). CPU only, no engine, the tokenizer folder alone.
#   LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'e2e channel probe on compute-limited' $REPO/scripts/lanta/e2e-probe.sbatch
# Output: $RUNS/e2e-probe-<job>/ (chmod 700): probe.json (the summary), timing-*.jsonl, server-*.log, probe.log.
# -t 15 min: the two tests take ~2-4 min on the PC; the bound is a cost argument (a hang is cut, a free partition).
#SBATCH -A pc701123
#SBATCH -p compute-limited
#SBATCH -N 1
#SBATCH -c 4
#SBATCH -t 00:15:00
#SBATCH -J mip-e2e-probe
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
OUT=$RUNS/e2e-probe-${SLURM_JOB_ID:?not a Slurm job}
mkdir -p "$OUT" && chmod 700 "$OUT"
lanta_modules || exit 3
lanta_activate || exit 3
cd "$REPO" || exit 3
echo "job $SLURM_JOB_ID on $(hostname), runner $(git -C "$REPO" rev-parse HEAD), python $(python -V 2>&1), nproc $(nproc)" > "$OUT/env.txt"
MIP_TOK=$TOKDIR python scripts/lanta/e2e_probe.py "$OUT" > "$OUT/probe.log" 2>&1
RC=$?
echo "$RC" > "$OUT/rc"
echo "e2e probe rc $RC; summary $OUT/probe.json"
exit $RC
