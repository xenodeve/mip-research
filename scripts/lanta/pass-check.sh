#!/bin/bash
# pass-check.sh: the fork smoke's pass conditions, as on the PC, adapted for LANTA (no engine-lock line: a Slurm job owns its card;
# the server's sha256 is recorded in the setup line, not compared with the PC's 9034b7b6: the sm_80 build is another binary; DONE is
# READER-PENDING plus the complete check, since the API reader runs on the PC). Reads counts, exit lines and log patterns only:
# never a record's text, a value, a bank or a gold. Run inside the smoke job (smoke-fork.sbatch), so "no server left" means this node.
#   bash pass-check.sh RUN PAIR DRIVER_LOG [PORT]
#   EXPECT ("bank-room=10 bank-right=4": records per arm, per bank), RIGHT ("bank-right": the bank whose first replies must be
#   identical in both arms, all of them)
# A bank whose first attempt died (a time limit, PB-43's rerun rule) is read over its attempts (fork-<bank>, -r2, -r3): records over the
# chain as py4f_dead.complete counts them, each arm's exit line in the last attempt that ran it, KV lines in every attempt.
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
# records of an arm over a chain of attempts (py4f_dead.complete's rule): the first attempt's records, then each later attempt's
# records of the answers the attempt before named hit (dead.json), replacing them. Keys only (id#sample), never a text.
over() { python - "$@" <<'PY' 2>/dev/null || echo none
import json, sys
from pathlib import Path
arm, att = sys.argv[1], [Path(x) for x in sys.argv[2:]]
got = set()
for i, f in enumerate(att):
    p = f / arm / 'records.json'
    keys = {f"{r['id']}#{r['sample']}" for r in (json.loads(p.read_text(encoding='utf-8')) if p.exists() else [])}
    if i:
        d = json.loads((att[i - 1] / 'dead.json').read_text(encoding='utf-8'))
        named = set(((d.get('arms') or {}).get(arm) or {}).get('hit') or ())
        keys &= named
        got -= named
    got |= keys
print(len(got))
PY
}

[ -f "$LOG" ] || { no "driver log $LOG missing"; echo FAIL; exit 1; }
grep -q "^PY4F FORK .* --go END$" "$LOG" && ok "driver reached its END line" || no "driver has no END line ($(tail -n 1 "$LOG" | cut -c1-200))"
for E in $EXPECT; do
  NAME=${E%%=*}; N=${E##*=}
  CHAIN=; F=; for d in "$RUN/fork-$NAME$SUFFIX" "$RUN/fork-$NAME$SUFFIX"-r[0-9]; do [ -d "$d" ] && { CHAIN="$CHAIN $d"; F=$d; }; done
  [ -n "$F" ] || { no "$NAME: no fork folder in $RUN"; continue; }   # F: the last attempt; CHAIN: every attempt, in order
  B=$(basename "$F"); NA=$(echo $CHAIN | wc -w)
  for c in $CHAIN; do [ "$c" = "$F" ] || { [ -f "$c/DEAD" ] && echo "info  $(basename "$c") DEAD, rerun in a later attempt ($(cut -c1-160 "$c/DEAD"))"; }
    [ -f "$c/TERM" ] && echo "info  $(basename "$c") stopped by SIGTERM at $(cat "$c/TERM") (a time limit or a stop)"; done
  for A in $ARMS; do
    L=; for c in $CHAIN; do grep -q "^no hit answer in .*: not rerun" "$c/$A.log" 2>/dev/null || L=$c; done   # the arm's last run
    if [ -z "$L" ]; then no "$B $A: no attempt ran it"
    elif grep -qx "tir4b exit 0" "$L/$A.log" 2>/dev/null; then [ "$L" = "$F" ] && ok "$B $A exit 0" || ok "$B $A exit 0 (its last run: $(basename "$L"))"
    else no "$B $A: no 'tir4b exit 0' in $(basename "$L")/$A.log"; fi
    if [ "$NA" = 1 ]; then C=$(count "$F/$A/records.json"); [ "$C" = "$N" ] && ok "$B $A records $C" || no "$B $A records $C, expected $N"
    else C=$(over "$A" $CHAIN); [ "$C" = "$N" ] && ok "$B $A records $C over $NA attempts" || no "$B $A records $C over $NA attempts, expected $N"; fi
  done
  [ -f "$F/DEAD" ] && no "$B is DEAD ($(cut -c1-200 "$F/DEAD"))"
  if [ -f "$F/DONE" ]; then ok "$B DONE"
  elif [ -f "$F/READER-PENDING" ] && grep -q '"complete": true' "$F/complete.log" 2>/dev/null; then
    ok "$B READER-PENDING + complete (DONE comes on the PC, after the API reader)"
  else no "$B neither DONE nor READER-PENDING with complete.log true"; fi
  grep -q "^read-ban $NAME exit 0$" "$LOG" && [ -s "$F/read-$PAIR.json" ] && ok "$B read-ban exit 0" || no "$B read-ban: no 'read-ban $NAME exit 0' or no read-$PAIR.json"
  if [ $PAIR = py4fal ]; then na "$B read-pair (only the py4fta pair reads against py4fal)"
  else grep -q "^read-pair $NAME .* exit 0$" "$LOG" && ok "$B read-pair exit 0" || no "$B read-pair: no 'read-pair $NAME ... exit 0' line"; fi
  K=0; for c in $CHAIN; do   # every attempt's server log (a stopped attempt's too)
    k=$(grep -c -i -E 'purging slot|failed to find|no space|kv cache full' "$c/llama.log" 2>/dev/null) || [ -f "$c/llama.log" ] || { K=missing; break; }
    K=$((K + ${k:-0})); done
  [ "$K" = 0 ] && ok "$B KV error lines 0" || no "$B KV error lines $K (purging slot|failed to find|no space|kv cache full; over the attempts)"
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
