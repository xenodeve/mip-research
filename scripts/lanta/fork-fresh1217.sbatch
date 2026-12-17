#!/bin/bash
# The PY4f fork stage of the fresh set fresh-1217 (read rules addendum A11, 2026-12-17/18: the fresh set of AGENTS.md step 5, the
# confirmation of py4fal; only the rows change) on LANTA's free GPU partition: fork-fresh1211-final.sbatch for the new set, one job per
# bank or shard, the pair's two arms and the reference in that one job on one card. The body is smoke-fork.sbatch (the overrides, the
# environment record, py4f_fork.sh --go, pass-check). What differs from fork-fresh1211-final.sbatch: the set and its folders
# (SMOKE_SET=fresh-1217, the banks under $W/modules-cpu/py4f/fresh-1217/, the run folder $RUNS/py4f-fresh-1217, so nothing chains onto
# fresh-1211's fork folders), --live (required at submit: A11b's `live`, A11 settled_2026_12_18.kv_growth_term's H 34,949;
# py4f_fork.sh checks it against A11b) and the banks (FRESH_BANKS required: the shards and the right bank as A11b names them); EXPECT
# from each named bank's line count; py4fal only.
#   SBATCH_TIMELIMIT=08:00:00 FRESH_LIVE=<A11b live> FRESH_BANKS=bank-right LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv \
#     free-sbatch mip 'py4f fork fresh-1217 py4fal right' $REPO/scripts/lanta/fork-fresh1217.sbatch
#   then, only after that job ended and its pass-check and judge's fields are read: FRESH_BANKS=bank-room-c00 (c01, ...) the same.
# The wall: 08:00:00 per job by SBATCH_TIMELIMIT at submit (A8 wall, unchanged: free-sbatch forwards no option; the job's TimeLimit is
# read after each submit). The banks must be on LANTA first, byte-equal to the PC's and sha-checked against A11b; setup-lanta-*.txt
# records each bank's line count and sha256 prefix.
# pass-check: two records a line of each named bank per arm over the attempts; RIGHT=none as fork-fresh1211-final.sbatch (A11b's
# partition says whether every fork of the right bank is armed, read before the right job).
# --signal=B:TERM@300: as fork-fresh1211-final.sbatch (SIGTERM to the batch shell alone, 300 s before the time limit; scripts/lanta/term-forward.sh).
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 24:00:00
#SBATCH -J mip-py4f-fresh1217
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
case ${SMOKE_PAIR:-py4fal} in py4fal) ;; *) echo "fork-fresh1217: py4fal only (read rules addendum A11), not '${SMOKE_PAIR}'"; exit 2 ;; esac
case ${FRESH_LIVE:-} in [1-4]) ;; *) echo "fork-fresh1217: FRESH_LIVE (1-4, A11b's live) is required"; exit 2 ;; esac
[ -n "${FRESH_BANKS:-}" ] || { echo "fork-fresh1217: FRESH_BANKS is required (bank-right, bank-room-cNN as A11b names them)"; exit 2; }
export SMOKE_SET=fresh-1217 SMOKE_LIVE=$FRESH_LIVE SMOKE_PAIR=py4fal SMOKE_RUN=$RUNS/py4f-fresh-1217 RIGHT=none
D=$W/modules-cpu/py4f/fresh-1217; SMOKE_BANKS=; EXPECT=
for b in $FRESH_BANKS; do
  case $b in bank-room-c[0-9][0-9]|bank-right-c[0-9][0-9]|bank-room|bank-right) ;; *) echo "fork-fresh1217: FRESH_BANKS names bank-room[-cNN] / bank-right[-cNN], not '$b'"; exit 2 ;; esac
  [ -s "$D/$b.jsonl" ] || { echo "fork-fresh1217: missing $D/$b.jsonl (shard_bank.py on the PC, copied and sha-checked)"; exit 3; }
  SMOKE_BANKS="$SMOKE_BANKS $D/$b.jsonl"; EXPECT="$EXPECT $b=$((2 * $(wc -l < "$D/$b.jsonl")))"   # two samples a line
done
export SMOKE_BANKS EXPECT
exec bash /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/smoke-fork.sbatch
