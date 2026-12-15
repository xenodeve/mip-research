#!/bin/bash
# The two channel end-to-end tests that failed in the LANTA suite (jobs 6809504, 6809628), run through scripts/lanta/e2e_probe.py,
# which keeps what the tests throw away: the fake llama-server's log and --timing (each plan's wait, the misses) and each steer's
# not_applied reason, as counts and short fixed reasons only (no record text). CPU only, no engine, the tokenizer folder alone.
#   LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'e2e channel probe on compute-limited' $REPO/scripts/lanta/e2e-probe.sbatch
# Output: $RUNS/e2e-probe-<job>/{nagle,nodelay}/ (chmod 700): probe.json (the summary), timing-*.jsonl, server-*.log, probe.log, rc.
# -t 25 min: one probe took 4 min 58 s on LANTA (job 6809869), two here; the bound is a cost argument (a hang is cut, a free partition).
#SBATCH -A pc701123
#SBATCH -p compute-limited
#SBATCH -N 1
#SBATCH -c 4
#SBATCH -t 00:25:00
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
# twice: the fake shim as it was when the suite failed (--nagle: no TCP_NODELAY, ~40 ms a message on Linux loopback), which shows
# the phase fix alone (de36c14); then as it is now (TCP_NODELAY, as the engine's shim), which shows the lag gone
RC=0
for MODE in nagle nodelay; do
  mkdir -p "$OUT/$MODE"
  E2E_NAGLE=$([ $MODE = nagle ] && echo 1 || echo 0) MIP_TOK=$TOKDIR python scripts/lanta/e2e_probe.py "$OUT/$MODE" > "$OUT/$MODE/probe.log" 2>&1
  R=$?
  echo "$R" > "$OUT/$MODE/rc"
  echo "e2e probe $MODE rc $R; summary $OUT/$MODE/probe.json"
  [ $R = 0 ] || RC=$R
done
exit $RC
