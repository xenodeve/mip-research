#!/bin/bash
# The TIMEOUT rehearsal at -t 11 min: smoke-fork-timeout.sbatch's directives with -t 00:11:00 (and its own job name), its body run as
# it is (the same refusals: a new set name only, never fresh-1211 / smoke2b / smoke2b-to, never a run folder that exists). This is the
# form that ran on 2026-12-16 (jobs 6810307, set smoke2b-to2, and 6810311, set smoke2b-to3; then from an edited copy at
# $RUNS/slurm/smoke-fork-timeout-t11.sbatch, now this file): with the lead of 300 s (sent up to 60 s early) the batch shell gets
# SIGTERM 300-360 s after the start, which on those jobs fell between the room bank's two arms (6810307) and inside its banned arm
# at 5 of 10 answers (6810311): results/lanta/rehearsal-2026-12-16/README.md.
# Why a file and not an option: Slurm reads #SBATCH -t from the script, a script cannot change its own directive, and free-sbatch
# passes no option to sbatch (the lanta skill). SBATCH_TIMELIMIT=00:11:00 in the submit environment should override the directive
# (sbatch(1): input environment variables override the script's directives, options override both), but it is NOT tried on LANTA,
# and the guard's ledger line would still record the script's -t; this file is the route that ran.
#   SMOKE_SET=smoke2b-to4 LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'py4f fork TIMEOUT rehearsal -t 11 smoke2b-to4' $REPO/scripts/lanta/smoke-fork-timeout-t11.sbatch
#   the resubmit: SMOKE_SET=smoke2b-to4 ... $REPO/scripts/lanta/smoke-fork.sbatch (it resumes the run folder)
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 00:11:00
#SBATCH -J mip-py4f-timeout11
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
exec bash /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/smoke-fork-timeout.sbatch
