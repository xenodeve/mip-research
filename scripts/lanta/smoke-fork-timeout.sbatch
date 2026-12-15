#!/bin/bash
# The TIMEOUT rehearsal of the fork stage: the smoke2b banks (development rows) under a NEW set name, with a time limit that Slurm
# reaches inside the room bank's banned arm. On LANTA smoke2b py4fal (job 6809505) that arm ran from about 160 s to 440 s after the job
# began (setup 20:20:45, server-wall 20:21:07, the arm's records 139-418 s after the server's start), py4fta (6809517) from about 90 s
# to 455 s; -t 5 min lands in both (OverTimeLimit 0, KillWait 30 s: SIGTERM at 5:00, SIGKILL at 5:30; the lanta skill, read live).
#   SMOKE_SET=smoke2b-to LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'py4f fork TIMEOUT rehearsal smoke2b-to' $REPO/scripts/lanta/smoke-fork-timeout.sbatch
# then the resubmit, with the ordinary smoke job and the same set name (it resumes the run folder):
#   SMOKE_SET=smoke2b-to LANTA_LEDGER=... free-sbatch mip 'py4f fork TIMEOUT rehearsal resubmit smoke2b-to' $REPO/scripts/lanta/smoke-fork.sbatch
# This file only ever starts a rehearsal: it refuses a set whose run folder exists (a resubmit goes through smoke-fork.sbatch), and
# the set names of the real stage and of the first smoke.
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 00:05:00
#SBATCH -J mip-py4f-timeout
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
SETN=${SMOKE_SET:-smoke2b-to}
case $SETN in fresh-1211|smoke2b) echo "smoke-fork-timeout: the set $SETN is not a rehearsal set: use a new name"; exit 2 ;; esac
[ -e "$RUNS/py4f-$SETN" ] && { echo "smoke-fork-timeout: $RUNS/py4f-$SETN exists: a rehearsal starts on a new set (resubmit with smoke-fork.sbatch)"; exit 2; }
export SMOKE_SET=$SETN
exec bash /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/smoke-fork.sbatch
