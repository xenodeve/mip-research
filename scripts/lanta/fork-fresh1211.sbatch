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
# reaches the ban at the smoke's longest reached time scaled by the bank's longest prefix; its 11.5 h and 13.5 h "with one runaway"
# are withdrawn (2026-12-16): a slow answer after </think> does not fill the pool inside 24 h, so it ends in a TIMEOUT (refit:
# results/lanta/rehearsal-2026-12-16/hours-fresh1211-refit.json, every LANTA arm: low 1.1 h, high 5.0 h unscaled, a slow answer: the wall).
# A TIMEOUT is met by py4f_fork.sh's TERM trap: the attempt is judged at once and the resubmit (this same file) goes on to -r2 with
# the hit answers only.
# Shards (2026-12-16, results/lanta/rehearsal-2026-12-16/hours-fresh1211-refit.json shard_rule; PB-46 (i)): a slow answer after
# </think> (job 6810310) runs to the wall in a TIMEOUT and drags its co-flyers about 7x, so the room bank is cut in line order into
# 3 shards (scripts/lanta/shard_bank.py: bank-room-c00..c02, 23 lines = 46 answers each; the right bank stays whole) and each runs as
# its own job, the pair's two arms and the reference in it, by FRESH_BANKS (unset: both whole banks, as before):
#   FRESH_BANKS=bank-room-c00 SMOKE_PAIR=py4fal LANTA_LEDGER=... free-sbatch mip 'py4f fork fresh-1211 py4fal room c00' $REPO/scripts/lanta/fork-fresh1211.sbatch
#   (c01, c02 and FRESH_BANKS=bank-right the same; EXPECT is two records a line of each named bank). The shards share the run folder,
#   each in its own fork-<shard> chain; finish-on-pc.sh finishes each and then reads the whole bank once over the shards.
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
if [ -n "${FRESH_BANKS:-}" ]; then   # the shard rule (2026-12-16): one job per shard, its pair's two arms and reference in it
  D=$W/modules-cpu/py4f/fresh-1211; SMOKE_BANKS=; EXPECT=
  for b in $FRESH_BANKS; do
    case $b in bank-room-c[0-9][0-9]|bank-right-c[0-9][0-9]|bank-room|bank-right) ;; *) echo "fork-fresh1211: FRESH_BANKS names bank-room[-cNN] / bank-right[-cNN], not '$b'"; exit 2 ;; esac
    [ -s "$D/$b.jsonl" ] || { echo "fork-fresh1211: missing $D/$b.jsonl (shard_bank.py on the PC, copied and sha-checked)"; exit 3; }
    SMOKE_BANKS="$SMOKE_BANKS $D/$b.jsonl"; EXPECT="$EXPECT $b=$((2 * $(wc -l < "$D/$b.jsonl")))"   # two samples a line
  done
  export SMOKE_BANKS EXPECT
fi
exec bash /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/smoke-fork.sbatch
