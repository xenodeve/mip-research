#!/bin/bash
# finish-on-pc.sh: the PC's end of a fork stage that ran on LANTA (smoke-fork.sbatch, FK_READER=0: each fork folder READER-PENDING).
# On the PC, over the copied run folder, it does what scripts/pc/py4f_fork.sh does after an arm generates, minus the judge: the API
# reader on each arm folder and its cut/ (3 tries, as the runner), read-ban (and for py4fta read-pair) over the attempts, the verdict
# gate (no reply without a verdict), both on every attempt of the chain (fork-<bank>, -r2, -r3), py4f_dead.py --complete, then DONE in place of READER-PENDING.
# Not done again: the judge (py4f_dead.py FOLD --write). Its dead.json was written on LANTA from the server log (llama.log, not
# copied back), and a judge here would read arm.json's bank path, a LANTA path; dead.json stands as LANTA wrote it, and the copied
# records are not touched (arm.json keeps the path where it ran). The bank given here must be the bank that ran: its sha256 prefix and
# line count are checked against the job's setup-lanta-<pair>-<job>.txt before anything runs.
#   bash scripts/lanta/finish-on-pc.sh RUN PAIR TREE BANKDIR
#   RUN      the copied run folder (fork-<bank>[-ta][-rN] inside, setup-lanta-<pair>-*.txt beside them)
#   PAIR     py4fal | py4fta
#   TREE     the frozen tree on the PC (C:/Users/xenod/mip-work/run-5317b1b): the reader and the reads run from it
#   BANKDIR  the folder of the banks on the PC (<bank>.jsonl)
# Env: REPO (the runner repo, default this file's), READER_ENV (the reader's .env path, only passed on, never read here), FORK_PY
# (tests only). Never prints a record, a verdict or a gold; the reader's and the reads' output go to their logs in the fork folder.
set -u
RUN=${1:?usage: finish-on-pc.sh RUN PAIR TREE BANKDIR}; PAIR=${2:?pair}; TREE=${3:?tree}; BANKDIR=${4:?bank folder}
REPO=${REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
READER_ENV=${READER_ENV:-D:/Github/mip-research/.env}
F="python ${FORK_PY:-$REPO/scripts/pc/py4d_fork.py}"
export PYTHONIOENCODING=utf-8
case $PAIR in py4fal) SUFFIX= ;; py4fta) SUFFIX=-ta ;; *) echo "pair must be py4fal or py4fta"; exit 2 ;; esac
ARMS="$PAIR-ref $PAIR"; SAMPLES=2
[ -e "$READER_ENV" ] || { echo "missing $READER_ENV (existence only)"; exit 1; }
SETUPS=$(ls "$RUN"/setup-lanta-$PAIR-*.txt 2>/dev/null) || { echo "no setup-lanta-$PAIR-*.txt in $RUN"; exit 1; }
RC=0
for BASE in "$RUN"/fork-*$SUFFIX; do
  case $BASE in *-r[0-9]) continue ;; esac
  [ -d "$BASE" ] || continue
  NAME=$(basename "$BASE"); NAME=${NAME#fork-}; NAME=${NAME%$SUFFIX}
  [ $PAIR = py4fal ] && case $NAME in *-ta) continue ;; esac
  CHAIN=$BASE; for n in 2 3; do [ -d "$BASE-r$n" ] && CHAIN="$CHAIN $BASE-r$n"; done
  OUT=${CHAIN##* }
  BANK=$BANKDIR/$NAME.jsonl
  echo "== $(basename "$OUT") (attempts: $(for c in $CHAIN; do basename "$c"; done | tr '\n' ' '))"
  [ -f "$OUT/DONE" ] && { echo "already DONE, skipped"; continue; }
  [ -f "$OUT/READ-CAPPED" ] && { echo "already READ-CAPPED, skipped"; continue; }
  CAP=0   # the cap: -r3 dead too (the runner's -r4 branch reads and returns 4, no READER-PENDING): read over the three, never DONE
  case $OUT in *-r3) [ -f "$OUT/DEAD" ] && [ ! -f "$OUT/READER-PENDING" ] && CAP=1 ;; esac
  [ $CAP = 1 ] && echo "-r3 is DEAD: the cap (A5 rule d, at most 2 reruns); read over the three attempts, an answer that began in -r3 with no record scored length (A7 cap_2026_12_15); never DONE"
  [ $CAP = 1 ] || [ -f "$OUT/READER-PENDING" ] || { echo "not READER-PENDING: not a LANTA folder ready for the reader"; RC=1; continue; }
  [ -s "$BANK" ] || { echo "missing bank $BANK"; RC=1; continue; }
  WANT=$(grep -h -o "$NAME.jsonl [0-9]* lines sha256 [0-9a-f]*" $SETUPS | sort -u)
  GOT="$NAME.jsonl $(wc -l < "$BANK") lines sha256 $(sha256sum "$BANK" | cut -c1-16)"
  [ "$(echo "$WANT" | wc -l)" = 1 ] && [ "$WANT" = "$GOT" ] || { echo "the bank here is not the bank that ran (setup: '$WANT', here: '$GOT')"; RC=1; continue; }
  echo "bank $GOT = the job's"
  # the reader's rows, as the runner writes them (py4f_fork.sh, after a judgment that lived): an attempt stopped or dead has none,
  # so a chain dead at -r3 gets them here from the bank that ran (one row per id; never printed)
  [ -s "$OUT/rows.jsonl" ] || python -c "import json,sys; seen=set(); [print(json.dumps(dict(id=x['id'], suite=x['suite'], question=x['question'], answer=x['answer']))) for x in map(json.loads, open(sys.argv[1], encoding='utf-8')) if not (x['id'] in seen or seen.add(x['id']))]" "$BANK" > "$OUT/rows.jsonl"
  # the reader, as py4f_fork.sh runs it: each arm folder and its cut/, 3 tries while replies lack a verdict; on EVERY attempt of the
  # chain (no attempt got verdicts on LANTA, FK_READER=0, and read-ban --attempts reads the first attempt's kept records too)
  for C in $CHAIN; do
  for ARM in $ARMS; do
    for D in "$C/$ARM" "$C/$ARM/cut"; do
      [ -f "$D/records.json" ] || continue
      [ "$(python -c "import json,sys; print(len(json.load(open(sys.argv[1], encoding='utf-8'))))" "$D/records.json")" = 0 ] && continue
      N=$ARM-$(basename "$D")
      for k in 1 2 3; do
        (cd "$TREE" && PYTHONPATH=$TREE python -m tools.igc.answer_check "$D" --rows "$OUT/rows.jsonl" --env "$READER_ENV" > "$C/reader-$N.log" 2>&1)
        echo "reader exit $?" >> "$C/reader-$N.log"
        LEFT=$(cd "$TREE" && PYTHONPATH=$TREE $F missing "$D"); [ "$LEFT" = 0 ] && break
        echo "reader: $LEFT replies with no verdict in $D, run again ($k)"
      done
      echo "$D: $(cd "$TREE" && PYTHONPATH=$TREE $F missing "$D") replies with no verdict"
    done
  done
  done
  (cd "$TREE" && PYTHONPATH=$TREE $F read-ban --tree "$TREE" --bank "$BANK" --ref "$OUT/$PAIR-ref" --ban "$OUT/$PAIR" --attempts $CHAIN \
    --out "$OUT/read-$PAIR.json" > "$OUT/read-$PAIR.log" 2>&1)
  RB=$?; echo "read-ban $NAME exit $RB"
  [ $RB = 0 ] || { RC=1; continue; }
  if [ $PAIR = py4fta ]; then
    PB=$RUN/fork-$NAME; for n in 2 3; do [ -d "$RUN/fork-$NAME-r$n" ] && PB="$PB $RUN/fork-$NAME-r$n"; done
    PLAST=${PB##* }
    if [ -f "$PLAST/DONE" ]; then
      (cd "$TREE" && PYTHONPATH=$TREE $F read-pair --tree "$TREE" --bank "$BANK" --base "$PLAST/py4fal" --new "$OUT/py4fta" --base-attempts $PB \
        --new-attempts $CHAIN --out "$OUT/read-py4fta-vs-py4fal.json" > "$OUT/read-py4fta-vs-py4fal.log" 2>&1)
      RP=$?; echo "read-pair $NAME exit $RP"; [ $RP = 0 ] || { RC=1; continue; }
    else echo "read-pair $NAME: the py4fal folder $PLAST is not DONE: finish py4fal first"; RC=1; continue; fi
  fi
  GATE=0
  for D in $(for C in $CHAIN; do echo "$C/$PAIR-ref $C/$PAIR $C/$PAIR-ref/cut $C/$PAIR/cut"; done); do   # every attempt
    [ -f "$D/records.json" ] || continue
    L=$(cd "$TREE" && PYTHONPATH=$TREE $F missing "$D" 2>/dev/null || echo unknown)
    [ "$L" = 0 ] || { echo "$D has $L replies with no verdict: not DONE"; GATE=1; }
  done
  [ $GATE = 0 ] || { RC=1; continue; }
  if [ $CAP = 1 ]; then   # not complete by construction (the unmeasured and no-record pairs are in read-<pair>.json's attempts block)
    date +%FT%T > "$OUT/READ-CAPPED"; echo "READ-CAPPED (read over the three attempts; not DONE)"; continue
  fi
  python "$REPO/scripts/pc/py4f_dead.py" --complete $CHAIN --arms $ARMS --bank "$BANK" --samples $SAMPLES > "$OUT/complete.log" 2>&1 || {
    echo "not complete over the attempts ($(cut -c1-300 "$OUT/complete.log")): not DONE"; RC=1; continue; }
  rm -f "$OUT/READER-PENDING"
  date +%FT%T > "$OUT/DONE"
  echo "DONE"
done
# ---- shards: a bank cut in line order (scripts/lanta/shard_bank.py: <bank>-cNN.jsonl), each shard its own fork folder, chain and job.
# Once every shard's chain is finished (DONE, or READ-CAPPED at the cap), the whole bank is read once over the shards' chains (py4d_fork
# read-ban --shard, one per shard; the pass rule is over the whole bank): read-<bank><suffix>-<pair>-shards.json in the run folder. Held
# when a shard is not finished, when a shard bank on the PC has no fork folder, or when the shard banks in order are not the bank
# byte for byte. read-pair over shards is not built (py4fta: per shard only).
for B in $(for d in "$RUN"/fork-*-c[0-9][0-9]$SUFFIX; do [ -d "$d" ] && n=$(basename "$d") && n=${n#fork-} && n=${n%$SUFFIX} && echo ${n%-c[0-9][0-9]}; done | sort -u); do
  [ $PAIR = py4fal ] && case $B in *-ta) continue ;; esac
  WHOLE=$BANKDIR/$B.jsonl; ARGS=; NS=0; OK=1
  for SB in "$BANKDIR/$B"-c[0-9][0-9].jsonl; do
    [ -f "$SB" ] || continue
    S=$(basename "$SB" .jsonl); BASE=$RUN/fork-$S$SUFFIX
    [ -d "$BASE" ] || { echo "$B: shard $S has no fork folder in $RUN: the whole read waits"; OK=0; continue; }
    CH=$BASE; for n in 2 3; do [ -d "$BASE-r$n" ] && CH="$CH $BASE-r$n"; done
    L=${CH##* }
    [ -f "$L/DONE" ] || [ -f "$L/READ-CAPPED" ] || { echo "$B: shard $(basename "$L") is not finished (neither DONE nor READ-CAPPED): the whole read waits"; OK=0; }
    ARGS="$ARGS --shard $CH"; NS=$((NS + 1))
  done
  [ $OK = 1 ] || { RC=1; continue; }
  [ -s "$WHOLE" ] || { echo "$B: missing the whole bank $WHOLE"; RC=1; continue; }
  CAT=$(python -c "import hashlib,sys; h=hashlib.sha256(); [h.update(open(f,'rb').read()) for f in sys.argv[1:]]; print(h.hexdigest()[:16])" \
    "$BANKDIR/$B"-c[0-9][0-9].jsonl)   # the shards' bytes in name order, hashed (never printed)
  [ "$CAT" = "$(sha256sum "$WHOLE" | cut -c1-16)" ] || {
    echo "$B: the shards are not the bank ($WHOLE) byte for byte: no read over the shards"; RC=1; continue; }
  O=$RUN/read-$B$SUFFIX-$PAIR-shards.json
  (cd "$TREE" && PYTHONPATH=$TREE $F read-ban --tree "$TREE" --bank "$WHOLE" --ref "$PAIR-ref" --ban "$PAIR" $ARGS --out "$O" \
    > "${O%.json}.log" 2>&1)
  R=$?; echo "read-ban $B over $NS shards exit $R"; [ $R = 0 ] || RC=1
done
exit $RC
