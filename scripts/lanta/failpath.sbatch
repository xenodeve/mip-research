#!/bin/bash
# The fork runner's failure-path tests alone (tools/test_py4f_fork_failpath.py) on LANTA's free CPU partition: the Linux check of
# SlurmJobEnd, whose wait on the batch shell is Linux-specific (a test's exited child stays a zombie until reaped; job 6810671 failed
# both its tests on that). Same env as suite.sbatch; nothing copied back.
#   LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'fork failpath tests on compute-limited' $REPO/scripts/lanta/failpath.sbatch
# Output: $RUNS/failpath-<job>/ (chmod 700): unittest.log (-v), env.txt, rc. -t 20 min: the module ran in about 1 min on the PC
# (fake arms, no engine); the bound is a cost argument, a hang cut well inside it.
#SBATCH -A pc701123
#SBATCH -p compute-limited
#SBATCH -N 1
#SBATCH -c 4
#SBATCH -t 00:20:00
#SBATCH -J mip-failpath
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
OUT=$RUNS/failpath-${SLURM_JOB_ID:?not a Slurm job}
mkdir -p "$OUT" && chmod 700 "$OUT"
lanta_modules || exit 3
lanta_activate || exit 3
{
  echo "job $SLURM_JOB_ID on $(hostname), partition ${SLURM_JOB_PARTITION:-?}, $(date -Is)"
  echo "runner $(git -C "$REPO" rev-parse HEAD) clean=$(git -C "$REPO" diff --quiet HEAD && echo yes || echo no)"
  echo "python $(command -v python) $(python -V 2>&1); bash $BASH_VERSION; sh $(readlink -f "$(command -v sh)")"
} > "$OUT/env.txt" 2>&1
cd "$REPO" || exit 3
python -m unittest tools.test_py4f_fork_failpath -v > "$OUT/unittest.log" 2>&1
RC=$?
echo "$RC" > "$OUT/rc"
echo "failpath rc $RC; log $OUT/unittest.log; last line: $(tail -n 1 "$OUT/unittest.log")"
exit $RC
