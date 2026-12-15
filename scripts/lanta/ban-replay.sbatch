#!/bin/bash
# The ban replay gate at the runner commit, on LANTA's own smoke2b streams (results/lanta/smoke2b-2026-12-15): every step of every
# stored reply of each ban arm (py4fal, py4fal-ref, py4fta, py4fta-ref; room and right banks) asked of the frozen tree's CodeBanRead
# ($W/run-5317b1b) and the runner's (scripts/pc/pb40b_ban_replay.py): `DIFFERENT` must be 0 in every arm, and every recorded `code ban`
# the kept text holds is replayed with the same count of banned ids (`RECORD_DIFFERS` 0); `stale` counts the bans made before a later
# answer rewind or close cut their position (scripts/pc/ban_record.py; job 6809919 compared those and read 21 and 82). What it cannot show: the
# answer acts (rewind, close) are not replayed (their requests' tokens before a cut are in no file); the runner's tools/igc differs
# from the frozen tree only in Rollout.take_stream_action, which no smoke2b record reached (0 stream actions).
#   LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'ban replay gate on compute-limited' $REPO/scripts/lanta/ban-replay.sbatch
# Output: $RUNS/ban-replay-<job>/ (chmod 700): <bank>-<arm>.json (counts and timings only), <bank>-<arm>.log (row ids and step
# counts), summary.txt (one line an arm: steps, identical, DIFFERENT), rc. -t 1 h: a cost argument (the PC replays a bank's arm in
# minutes; a hang is cut on a free partition).
#SBATCH -A pc701123
#SBATCH -p compute-limited
#SBATCH -N 1
#SBATCH -c 4
#SBATCH -t 01:00:00
#SBATCH -J mip-ban-replay
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
OUT=$RUNS/ban-replay-${SLURM_JOB_ID:?not a Slurm job}
mkdir -p "$OUT" && chmod 700 "$OUT"
lanta_modules || exit 3
lanta_activate || exit 3
cd "$REPO" || exit 3
SMOKE=${BAN_REPLAY_RUN:-$RUNS/py4f-smoke2b}
CCF=$W/run-${FROZEN:0:7}/tools/igc/code_check.py
[ -s "$CCF" ] || { echo "missing the frozen code_check $CCF"; exit 3; }
echo "job $SLURM_JOB_ID on $(hostname), runner $(git -C "$REPO" rev-parse HEAD), frozen $FROZEN, smoke $SMOKE" > "$OUT/env.txt"
RC=0; N=0
for B in bank-room bank-right; do
  BANK=$W/modules-cpu/py4f/smoke/$B.jsonl
  for SUF in "" -ta; do
    for D in "$SMOKE"/fork-$B$SUF/py4f*; do
      [ -s "$D/records.json" ] && [ -s "$D/ids.jsonl" ] || continue
      A=$(basename "$D")
      case $A in *-ref|py4fal|py4fta) ;; *) continue ;; esac
      N=$((N + 1))
      MIP_TOK=$TOKDIR python scripts/pc/pb40b_ban_replay.py "$CCF" "$D" "$BANK" "$TOKDIR" "$OUT/$B$SUF-$A.json" > "$OUT/$B$SUF-$A.log" 2>&1
      R=$?
      python - "$OUT/$B$SUF-$A.json" "$B$SUF $A rc $R" >> "$OUT/summary.txt" <<'PY'
import json, sys
try:
    s = json.load(open(sys.argv[1], encoding='utf-8'))['stat']
except Exception as e:   # noqa: BLE001 - no result written: counted as a failure below
    print(sys.argv[2], 'no result', type(e).__name__); sys.exit(0)
print(sys.argv[2], 'steps', s.get('steps', 0), 'identical', s.get('identical', 0), 'DIFFERENT', s.get('DIFFERENT', 0),
      'with a ban', s.get('steps with a ban', 0), 'record bans', s.get('record bans', 0), 'stale', s.get('record bans stale (cut later)', 0), 'kept', s.get('record bans kept', 0),
      'replayed', s.get('record bans replayed', 0),
      'RECORD_DIFFERS', s.get('RECORD DIFFERS', 0))
PY
      [ $R = 0 ] || RC=$R
    done
  done
done
[ $N -gt 0 ] || { echo "no ban arm folder under $SMOKE" >> "$OUT/summary.txt"; RC=4; }
grep -q 'no result' "$OUT/summary.txt" && RC=${RC/#0/5}
awk '{ for (i = 1; i < NF; i++) if (($i == "DIFFERENT" || $i == "RECORD_DIFFERS") && $(i + 1) != 0) bad = 1 } END { exit bad }' "$OUT/summary.txt" || RC=6
echo "$RC" > "$OUT/rc"
echo "ban replay rc $RC; $N arms; summary $OUT/summary.txt"
exit $RC
