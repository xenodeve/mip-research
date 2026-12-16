#!/bin/bash
# replicate-pair.sbatch with a longer wall, for a spec whose two arms do not fit 3 h (A29, the fresh whole bed: 240 q x 2 per arm).
#   REP_SPEC=a29-tlfresh LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'replication A29' $REPO/scripts/lanta/replicate-pair-long.sbatch
# -t 8 h: A29 took 1,877 s (control) and 3,357 s (antiloop) of tir4b on the PC's RTX 5060 Ti (report.json `seconds`, bed4/fp-tlfresh-*),
# 87 min; at the A100's ~1.7x about 52 min; with the stall watcher's 45 min bound per arm and the server's start, 8 h is a wide margin
# inside gpu-limited's 1-day maximum. free-sbatch passes no option to sbatch, so the wall is this file's own directive.
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 08:00:00
#SBATCH -J mip-rep-long
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # the layout, as every job; the body sources it again
exec bash "$REPO/scripts/lanta/replicate-pair.sbatch"   # $REPO: LANTA_REPO at submit (a runner tree), else the shared clone
