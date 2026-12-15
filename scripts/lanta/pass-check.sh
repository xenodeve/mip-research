#!/bin/bash
# pass-check.sh: the fork smoke's pass conditions, as on the PC, adapted for LANTA (no engine-lock line: a Slurm job owns its card;
# the server's sha256 is recorded in the setup line, not compared with the PC's 9034b7b6: the sm_80 build is another binary; DONE is
# READER-PENDING plus the complete check, since the API reader runs on the PC). Reads counts, exit lines and log patterns only:
# never a record's text, a value, a bank or a gold. Run inside the smoke job (smoke-fork.sbatch), so "no server left" means this node.
#   bash pass-check.sh RUN PAIR DRIVER_LOG [PORT]
#   EXPECT ("bank-room=10 bank-right=4": records per arm, per bank), RIGHT ("bank-right": the bank whose first replies must be
#   identical in both arms, all of them)
# Prints one line per condition (PASS / FAIL / n/a) and a last line PASS or FAIL; exit 0 only on PASS.
set -u
RUN=${1:?usage: pass-check.sh RUN PAIR DRIVER_LOG [PORT]}; PAIR=${2:?pair}; LOG=${3:?driver log}; PORT=${4:-}
EXPECT=${EXPECT:-"bank-room=10 bank-right=4"}; RIGHT=${RIGHT:-bank-right}
case $PAIR in py4fal) SUFFIX= ;; py4fta) SUFFIX=-ta ;; *) echo "pair must be py4fal or py4fta"; exit 2 ;; esac
ARMS="$PAIR-ref $PAIR"
BAD=0
ok() { echo "PASS  $*"; }
no() { echo "FAIL  $*"; BAD=1; }
na() { echo "n/a   $*"; }
count() { python -c "import json,sys; print(len(json.load(open(sys.argv[1], encoding='utf-8'))))" "$1" 2>/dev/null || echo none; }

[ -f "$LOG" ] || { no "driver log $LOG missing"; echo FAIL; exit 1; }
grep -q "^PY4F FORK .* --go END$" "$LOG" && ok "driver reached its END line" || no "driver has no END line ($(tail -n 1 "$LOG" | cut -c1-200))"
for E in $EXPECT; do
  NAME=${E%%=*}; N=${E##*=}
  F=; for d in "$RUN/fork-$NAME$SUFFIX" "$RUN/fork-$NAME$SUFFIX"-r[0-9]; do [ -d "$d" ] && F=$d; done   # the last attempt
  [ -n "$F" ] || { no "$NAME: no fork folder in $RUN"; continue; }
  B=$(basename "$F")
  for A in $ARMS; do
    grep -qx "tir4b exit 0" "$F/$A.log" 2>/dev/null && ok "$B $A exit 0" || no "$B $A: no 'tir4b exit 0' in $A.log"
    C=$(count "$F/$A/records.json"); [ "$C" = "$N" ] && ok "$B $A records $C" || no "$B $A records $C, expected $N"
  done
  [ -f "$F/DEAD" ] && no "$B is DEAD ($(cut -c1-200 "$F/DEAD"))"
  if [ -f "$F/DONE" ]; then ok "$B DONE"
  elif [ -f "$F/READER-PENDING" ] && grep -q '"complete": true' "$F/complete.log" 2>/dev/null; then
    ok "$B READER-PENDING + complete (DONE comes on the PC, after the API reader)"
  else no "$B neither DONE nor READER-PENDING with complete.log true"; fi
  grep -q "^read-ban $NAME exit 0$" "$LOG" && [ -s "$F/read-$PAIR.json" ] && ok "$B read-ban exit 0" || no "$B read-ban: no 'read-ban $NAME exit 0' or no read-$PAIR.json"
  if [ $PAIR = py4fal ]; then na "$B read-pair (only the py4fta pair reads against py4fal)"
  else grep -q "^read-pair $NAME .* exit 0$" "$LOG" && ok "$B read-pair exit 0" || no "$B read-pair: no 'read-pair $NAME ... exit 0' line"; fi
  K=$(grep -c -i -E 'purging slot|failed to find|no space|kv cache full' "$F/llama.log" 2>/dev/null); K=${K:-missing}
  [ "$K" = 0 ] && ok "$B KV error lines 0" || no "$B KV error lines $K (purging slot|failed to find|no space|kv cache full)"
  if [ "$NAME" = "$RIGHT" ]; then
    I=$(python -c "import json,sys; d=json.load(open(sys.argv[1], encoding='utf-8')); print(((d.get('parting') or {}).get('identical first reply') or {}).get('answers', 0))" "$F/read-$PAIR.json" 2>/dev/null || echo none)
    [ "$I" = "$N" ] && ok "$B identical first reply $I/$N" || no "$B identical first reply $I/$N"
  fi
  [ -s "$F/setup" ] && echo "info  $B setup: server sha256 $(awk '{print $3}' "$F/setup") (recorded, not compared with the PC's 9034b7b6)"
done
if [ -n "$PORT" ]; then
  L=$(pgrep -f -- "llama-server .*--port $PORT( |$)" | wc -l)
  [ "$L" = 0 ] && ok "no llama-server left (port $PORT)" || no "$L llama-server process(es) still on port $PORT"
else na "no llama-server left: no port given"; fi
[ $BAD = 0 ] && { echo PASS; exit 0; } || { echo FAIL; exit 1; }
