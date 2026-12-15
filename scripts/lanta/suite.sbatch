#!/bin/bash
# The unit suite (AGENTS.md "Tests") on LANTA's free CPU partition: the whole suite, its full log, nothing copied back.
#   LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'unit suite on compute-limited' $REPO/scripts/lanta/suite.sbatch
# Output: $RUNS/suite-<job>/ (chmod 700): unittest.log (every test by name, -v), env.txt (what ran: commits, python, packages),
# rc (the suite's exit code). Tests that need a GPU, a model, the PC's files or Windows skip, as they do without them anywhere.
# -t 3 h: the suite is CPU only; the bound is a cost argument (a free partition, and a hang is cut well inside the 1-day wall).
#SBATCH -A pc701123
#SBATCH -p compute-limited
#SBATCH -N 1
#SBATCH -c 16
#SBATCH -t 03:00:00
#SBATCH -J mip-suite
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
OUT=$RUNS/suite-${SLURM_JOB_ID:?not a Slurm job}
mkdir -p "$OUT" && chmod 700 "$OUT"
lanta_modules || exit 3
lanta_activate || exit 3
{
  echo "job $SLURM_JOB_ID on $(hostname), partition ${SLURM_JOB_PARTITION:-?}, $(date -Is)"
  echo "runner $(git -C "$REPO" rev-parse HEAD) clean=$(git -C "$REPO" diff --quiet HEAD && echo yes || echo no)"
  echo "python $(command -v python) $(python -V 2>&1)"
  echo "modules: $LANTA_MODULES"
  echo "MIP_TOK=$TOKDIR (tokenizer files: $(cd "$TOKDIR" 2>/dev/null && ls $TOK_FILES 2>/dev/null | tr '\n' ' '))"
  python -m pip list --format=freeze 2>/dev/null
} > "$OUT/env.txt" 2>&1
cd "$REPO" || exit 3
MIP_TOK=$TOKDIR python -m unittest discover -s tools -p "test_*.py" -t . -v > "$OUT/unittest.log" 2>&1
RC=$?
echo "$RC" > "$OUT/rc"
echo "suite rc $RC; log $OUT/unittest.log; last line: $(tail -n 1 "$OUT/unittest.log")"
exit $RC
