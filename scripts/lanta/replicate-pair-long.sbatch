#!/bin/bash
# replicate-pair.sbatch with a longer wall, for a spec whose two arms do not fit 3 h (A29, the fresh whole bed: 240 q x 2 per arm).
#   REP_SPEC=a29-tlfresh LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'replication A29' $REPO/scripts/lanta/replicate-pair-long.sbatch
# -t 8 h, from tokens (2026-12-16). The wall of an arm is the larger of its tokens over the aggregate rate and its longest answer over
# one answer's rate. A4 on LANTA (job 6810877, report.json and records.json): control 147,809 tokens in 597 s (248 tok/s; the PC 199 on
# the same rows), antiloop 178,844 in 1,441 s, of which one answer of 35,210 tokens took 1,325 s (26.6 tok/s for one answer at 12 live).
# A29 on the PC (bed4/fp-tlfresh-*): control 310,259 tokens, 1,877 s (165 tok/s), longest 10,154; antiloop 378,873, 3,357 s (113 tok/s),
# longest 71,664 in 3,209 s (22 tok/s). At A4's LANTA/PC rate (x1.25): control ~1,500 s, antiloop ~2,600 s bulk, and a 71,664-token tail
# at 22-27 tok/s 2,700-3,300 s: about 1.3 h with the server's start. The tail bounds it: one answer to the full 262,144 tokens at 22
# tok/s or slower is 3.3-4.5 h, still inside 8 h, which is inside gpu-limited's 1-day maximum. A job stopped anyway is resubmitted into the
# same folder with REP_RESUME=1 (replicate-pair.sh: the stopped arm goes on with tir4b --resume). free-sbatch passes no option to sbatch,
# so the wall is this file's own directive.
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
