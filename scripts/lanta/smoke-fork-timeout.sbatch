#!/bin/bash
# The TIMEOUT rehearsal of the fork stage: the smoke2b banks (development rows) under a NEW set name, stopped by the lead signal
# inside the room bank's banned arm. On LANTA smoke2b py4fal (job 6809505) that arm ran from about 160 s to 440 s after the job began
# (setup 20:20:45, server-wall 20:21:07, the arm's records 139-418 s after the server's start), py4fta (6809517) from about 90 s to
# 455 s; in the first rehearsal (6810052, py4fal) from about 160 s (the reference's report.json 00:38:32, the job began 00:35:52).
# -t 9 min with the lead of 300 s (sent up to 60 s early): the batch shell gets SIGTERM 180-240 s after the start, inside that arm in all three; the limit's
# own SIGTERM (9:00) and SIGKILL (9:30, KillWait 30, the lanta skill, read live) come only if the stop did not end the job.
# The first rehearsal (6810052, set smoke2b-to, -t 5 min, before term-forward.sh) wrote no TERM, DEAD or dead.json: a new set name.
#   SMOKE_SET=smoke2b-to2 LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'py4f fork TIMEOUT rehearsal smoke2b-to2' $REPO/scripts/lanta/smoke-fork-timeout.sbatch
# then the resubmit, with the ordinary smoke job and the same set name (it resumes the run folder):
#   SMOKE_SET=smoke2b-to2 LANTA_LEDGER=... free-sbatch mip 'py4f fork TIMEOUT rehearsal resubmit smoke2b-to2' $REPO/scripts/lanta/smoke-fork.sbatch
# This file only ever starts a rehearsal: it refuses a set whose run folder exists (a resubmit goes through smoke-fork.sbatch), and
# the set names of the real stage and of the first smoke.
# --signal=B:TERM@300: SIGTERM to the batch shell alone, 300 s before the time limit (Slurm may send it up to 60 s earlier: its event
# resolution, sbatch(1)); the batch shell forwards it to the runner (scripts/lanta/term-forward.sh), which stops its arm and judges the
# attempt (TERM, DEAD, dead.json) before the limit's own SIGTERM and SIGKILL. 300 s, a cost argument from a measurement: py4f_dead.py on a
# 146-answer room bank with its 438 MB server log took 5.2 s on the PC (3 runs, 2026-12-16; the judge's only long read is that log), so
# with a log 4 times that, the server's stop and pass-check the stop needs under 60 s; 300 s is 5 times that, 0.35 % of a 24 h wall.
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 00:09:00
#SBATCH -J mip-py4f-timeout
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
SETN=${SMOKE_SET:-smoke2b-to2}
case $SETN in fresh-1211|fresh-1211-final|fresh-1217|smoke2b|smoke2b-to) echo "smoke-fork-timeout: the set $SETN is not a rehearsal set: use a new name"; exit 2 ;; esac
[ -e "$RUNS/py4f-$SETN" ] && { echo "smoke-fork-timeout: $RUNS/py4f-$SETN exists: a rehearsal starts on a new set (resubmit with smoke-fork.sbatch)"; exit 2; }
export SMOKE_SET=$SETN
exec bash /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/smoke-fork.sbatch
