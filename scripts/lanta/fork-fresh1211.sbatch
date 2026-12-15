#!/bin/bash
# The PY4f fork stage of fresh-1211 on LANTA's free GPU partition: one job per pair, both banks, both arms and the reference in that
# one job on one card (a paired comparison stays in one environment). The body is smoke-fork.sbatch (the overrides, the environment
# record, py4f_fork.sh --go, pass-check); this file sets the stage's set, banks and record counts and the job's time limit.
#   SMOKE_PAIR=py4fal LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'py4f fork fresh-1211 py4fal' $REPO/scripts/lanta/fork-fresh1211.sbatch
#   then, only after the py4fal job ended (its folders READER-PENDING): SMOKE_PAIR=py4fta ... 'py4f fork fresh-1211 py4fta' (same file)
# The banks must be on LANTA first: $W/modules-cpu/py4f/fresh-1211/bank-room.jsonl and bank-right.jsonl, byte-equal to the PC's
# (bank addendum A5b: room 69 forks / 49 q, sha16 1cc1537171cf86a0; right 20 / 19 q, sha16 73a2fceb36f82400; setup-lanta-*.txt
# records each bank's line count and sha256 prefix, and finish-on-pc.sh refuses a bank that is not the one that ran).
# --live 4 (np 5): py4f_fork.sh sets it for fresh-1211 and refuses another (read rules addendum A7 live_rule; the -c 262144 pool is
# a token count, the same on the 40 GB A100). -t 24 h: gpu-limited's maximum (1 day; OverTimeLimit 0, KillWait 30 s, the lanta skill);
# the estimate from LANTA's own smoke2b (jobs 6809505 / 6809517; scripts/lanta/fork_hours.py, results/lanta/smoke2b-2026-12-15/
# hours-fresh1211.json; not a bound) is 1.5 h (py4fal) and 1.8 h (py4fta) at the smoke's reach, 8.4 h and 10.4 h if every answer
# reaches the ban at the smoke's longest reached time scaled by the bank's longest prefix, 11.5 h and 13.5 h with one runaway. A TIMEOUT is met by py4f_fork.sh's TERM trap: the attempt is
# judged at once and the resubmit (this same file) goes on to -r2 with the hit answers only.
# pass-check: records 138 (room) and 40 (right) per arm over the attempts; no identical-first-reply condition here (RIGHT=none: on
# fresh-1211's right bank every fork is armed, so a ban in the first reply is the arm's own effect, not a port fault).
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
#SBATCH -t 24:00:00
#SBATCH -J mip-py4f-fresh1211
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
case ${SMOKE_PAIR:-py4fal} in py4fal|py4fta) ;; *) echo "fork-fresh1211: SMOKE_PAIR must be py4fal or py4fta"; exit 2 ;; esac
export SMOKE_SET=fresh-1211 SMOKE_LIVE=4 SMOKE_PAIR=${SMOKE_PAIR:-py4fal} SMOKE_RUN=$RUNS/py4f-fresh-1211
export SMOKE_BANKS="$W/modules-cpu/py4f/fresh-1211/bank-room.jsonl $W/modules-cpu/py4f/fresh-1211/bank-right.jsonl"
export EXPECT="bank-room=138 bank-right=40" RIGHT=none
exec bash /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/smoke-fork.sbatch
