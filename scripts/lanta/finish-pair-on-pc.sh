#!/bin/bash
# finish-pair-on-pc.sh: the PC's end of a replication pair that ran on LANTA (scripts/lanta/replicate-pair.sh: the folder ends READER-PENDING,
# since the API reader's key stays on the PC). The sibling of finish-on-pc.sh for a plain first-pass pair (no fork, no bank, no judge).
# On the PC, over the run folder copied back (scripts/lanta/pack-back.sh on LANTA, unpack-back.sh here):
#   1. the rows here must be the rows that ran: the line count and sha256 prefix in the job's `setup` line `rows <path> <n> lines sha256 <16>`
#      against $PC_W/<REP_ROWS>, and against the spec, before anything runs;
#   2. the API reader (tools.igc.answer_check, run from the PC's frozen tree TREE, as pc_firstpass.sh runs it) on each arm, up to 3 tries
#      while replies lack a verdict (py4d_fork.py missing: the count, as finish-on-pc.sh);
#   3. the paired read (scripts/lanta/replicate_read.py: rule and reader, the window, the sign test, the criterion's verdict) of each arm
#      against the reference: read-pair.json (read-pair-<arm>.json when the spec has more than one arm besides the reference);
#   4. DONE in place of READER-PENDING.
#   bash scripts/lanta/finish-pair-on-pc.sh RUN TREE SPEC
#   RUN   the copied run folder (rep-<id>, with setup, <arm>/ and <arm>.log inside)
#   TREE  the PC's frozen tree at the spec's SHA (C:/Users/xenod/mip-work/run-<7>)
#   SPEC  the arm spec the job ran (scripts/lanta/replicate/specs/<id>.env)
# Env: REPO (default this file's repo), PC_W (the PC's work folder, default C:/Users/xenod/mip-work), READER_ENV (the reader's .env: its
# existence is checked, it is never read here), FORK_PY (tests only), PY. Prints counts and verdicts only: the reader's output goes to
# reader-<arm>.log in RUN, never to the screen; no record, row or gold is printed.
set -u
RUN=${1:?usage: finish-pair-on-pc.sh RUN TREE SPEC}; TREE=${2:?tree}; SPEC=${3:?spec}
REPO=${REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
PC_W=${PC_W:-C:/Users/xenod/mip-work}
READER_ENV=${READER_ENV:-D:/Github/mip-research/.env}
PY=${PY:-python}
F="$PY ${FORK_PY:-$REPO/scripts/pc/py4d_fork.py}"
export PYTHONIOENCODING=utf-8
fail() { echo "finish-pair: $*"; exit 1; }
[ -f "$SPEC" ] || fail "no spec $SPEC"
. "$SPEC"
[ -e "$READER_ENV" ] || fail "missing $READER_ENV (existence only)"
[ -d "$TREE" ] || fail "no tree $TREE"
[ -f "$RUN/DONE" ] && { echo "already DONE: nothing to do"; exit 0; }
[ -f "$RUN/READER-PENDING" ] || fail "$RUN is not READER-PENDING (an arm did not finish, or a TERM): not a folder ready for the reader"
ROWS=$PC_W/$REP_ROWS
[ -s "$ROWS" ] || fail "missing rows $ROWS"
WANT=$(grep -o "^rows $REP_ROWS [0-9]* lines sha256 [0-9a-f]*" "$RUN/setup" 2>/dev/null | sort -u)
GOT="rows $REP_ROWS $(wc -l < "$ROWS") lines sha256 $(sha256sum "$ROWS" | cut -c1-16)"
[ "$(echo "$WANT" | grep -c .)" = 1 ] && [ "$WANT" = "$GOT" ] && [ "$GOT" = "rows $REP_ROWS $REP_ROWS_LINES lines sha256 $REP_ROWS_SHA16" ] ||
  fail "the rows here are not the rows that ran (setup: '$WANT', here: '$GOT', spec: $REP_ROWS_LINES lines $REP_ROWS_SHA16)"
echo "rows = the job's and the spec's ($REP_ROWS_LINES lines)"
for a in $REP_ARMS; do
  D=$RUN/$a
  [ -f "$D/records.json" ] || fail "no $D/records.json"
  for k in 1 2 3; do
    (cd "$TREE" && PYTHONPATH=$TREE $PY -m tools.igc.answer_check "$D" --rows "$ROWS" --env "$READER_ENV" > "$RUN/reader-$a.log" 2>&1)
    echo "reader exit $?" >> "$RUN/reader-$a.log"
    LEFT=$(cd "$TREE" && PYTHONPATH=$TREE $F missing "$D"); [ "$LEFT" = 0 ] && break
    echo "reader: $LEFT replies with no verdict in $a, run again ($k)"
  done
  LEFT=$(cd "$TREE" && PYTHONPATH=$TREE $F missing "$D" 2>/dev/null || echo unknown)
  [ "$LEFT" = 0 ] || fail "$a has $LEFT replies with no verdict: not DONE"
  [ -f "$D/triage.json" ] || fail "$a: the reader wrote no triage.json"
  echo "$a: every reply has a verdict"
done
OTHERS=$(for a in $REP_ARMS; do [ "$a" = "$REP_REF" ] || echo "$a"; done)
for a in $OTHERS; do
  O=$RUN/read-pair.json; [ "$(echo "$OTHERS" | wc -w)" -gt 1 ] && O=$RUN/read-pair-$a.json
  $PY "$REPO/scripts/lanta/replicate_read.py" --ref "$RUN/$REP_REF" --arm "$RUN/$a" --window "$REP_WINDOW" --pc-rule "$REP_PC_RULE" \
    --pc-reader "$REP_PC_READER" --out "$O" > "${O%.json}.log" 2>&1 || fail "the read of $a failed (${O%.json}.log)"
  echo "$a against $REP_REF: $(tail -n 1 "${O%.json}.log")"
done
rm -f "$RUN/READER-PENDING"
date +%FT%T > "$RUN/DONE"
echo DONE
