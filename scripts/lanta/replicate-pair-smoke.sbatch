#!/bin/bash
# replicate-pair.sbatch with a short wall for the smoke (SMOKE=1: one row, one seed, both arms), so backfill can place it sooner.
#   REP_SPEC=a4-tlmiss SMOKE=1 LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'replication A4 smoke' $REPO/scripts/lanta/replicate-pair-smoke.sbatch
# -t 1 h: one answer per arm. A4's longest PC answers are a few thousand tokens (149,392 tokens over 72 control answers, report.json), a tool
# livelock ends at 20 rounds, and the server's start on LANTA took under 2 min in the fork smokes; 1 h holds both arms with a wide margin.
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 01:00:00
#SBATCH -J mip-rep-smoke
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # the layout (LANTA_REPO honoured); the body sources it again
[ "${SMOKE:-0}" = 1 ] || { echo "replicate-pair-smoke: SMOKE=1 must be set at submit"; exit 3; }
exec bash "$REPO/scripts/lanta/replicate-pair.sbatch"   # $REPO: LANTA_REPO at submit (a runner tree), else the shared clone
