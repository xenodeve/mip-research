#!/bin/sh
# SE2 (modules master plan): a first pass on the 300 Search rows (chunks rows-f-00..09 of the work dir, 30 rows each), 2 seeds, signals on
# (tokprob,cand k 64, as F), RTX 5060 Ti, through scripts/pc/pc_firstpass.sh (which takes engine.lock, Q4). ARM: antiloop (default since
# 2026-12-02, smoke_l4.ANTILOOP: the loop acts alone, no computed value put; the room Search has once the anti-loop acts) or stack
# (smoke_l4.STACK: chunk 00 ran it on 2026-12-02, a labelled smoke, never pooled: its inline value misread a Search answer,
# docs/failures.md). Each arm's chunks have their own tag (search-s2-f<i> for stack, as run; search-s2al-f<i> for antiloop).
# Same rows, seeds, card, build and signals as F's control, but NOT token-paired with F: at 12 in flight a batch's other answers change
# the text (results/modules-1201/pairing-check.json), so compare totals. No new chunk starts after GUARD_MIN minutes (default 400: chunk
# 00 of the stack took 41.5 min at ~118 tok/s, so ten chunks are ~6-7 h); a chunk that ended (tir4b exit 0) is skipped, a dead one is rerun whole under a -r tag. Resumable.
#   sh scripts/pc/se2_stack.sh            CHUNKS="00 01" to run a subset; ARM=stack for the stack
W=${W:-/c/Users/xenod/mip-work}; cd ${REPO:-/d/Github/mip-research} || exit 1
ARM=${ARM:-antiloop}
case $ARM in antiloop) PRE=search-s2al ;; stack) PRE=search-s2 ;; *) echo "ARM must be antiloop or stack"; exit 1 ;; esac
export READER_ENV=${READER_ENV:-D:/Github/mip-research/.env} NOEXACT=1 SAMPLES=2 LIVE=12 GPU=1 ARM \
  MIP_CHANNEL_SIGNALS=tokprob,cand MIP_CHANNEL_TOKPROB_K=64
GUARD_MIN=${GUARD_MIN:-400}
T0=${T0:-$(date +%s)}; echo "T0 $T0 guard ${GUARD_MIN} min arm $ARM"
for i in ${CHUNKS:-00 01 02 03 04 05 06 07 08 09}; do
  base=$PRE-f$i
  for t in $base $base-r; do
    [ -f $W/bed4/fp-$t/$ARM.log ] && grep -q "tir4b exit 0" $W/bed4/fp-$t/$ARM.log && { echo "chunk $i already done ($t)"; continue 2; }
  done
  [ $(( $(date +%s) - T0 )) -gt $((GUARD_MIN * 60)) ] && { echo "GUARD: $GUARD_MIN min passed, chunk $i and later not started"; break; }
  tag=$base; [ -d $W/bed4/fp-$tag ] && tag=$base-r
  m=$(nvidia-smi -i 1 --query-gpu=memory.used --format=csv,noheader,nounits); [ "$m" -gt 1500 ] && { echo "GPU 1 busy ($m MiB) before chunk $i"; exit 9; }
  echo "chunk $i start $(date +%T) tag $tag"
  sh scripts/pc/pc_firstpass.sh $W/search/rows-f-$i.jsonl $tag > $W/search/S2-$ARM-$i.log 2>&1
  d=$W/bed4/fp-$tag/$ARM
  for k in 1 2 3; do grep -qE "^reader [^ ]+ [A-Za-z]+Error" $W/bed4/fp-$tag/reader.log || break; echo "chunk $i reader rerun $k"
    PYTHONPATH=. PYTHONIOENCODING=utf-8 python -m tools.igc.answer_check $d --rows $W/search/rows-f-$i.jsonl --env $READER_ENV > $W/bed4/fp-$tag/reader.log 2>&1; done
  echo "chunk $i end $(date +%T): $(grep 'tir4b exit' $W/bed4/fp-$tag/$ARM.log) answers $(python -c "import json,sys;print(len(json.load(open(sys.argv[1],encoding='utf-8'))))" "$(cygpath -m $d/records.json 2>/dev/null || echo $d/records.json)" 2>/dev/null) signals $(wc -l < $d/signals.jsonl 2>/dev/null)"
done
echo SE2 DONE
