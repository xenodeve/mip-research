#!/bin/sh
# SE2 (modules master plan): the `stack` first pass on the 300 Search rows (chunks rows-f-00..09 of the work dir, 30 rows each), 2 seeds,
# signals on (tokprob,cand k 64, as F), RTX 5060 Ti, through scripts/pc/pc_firstpass.sh with ARM=stack (which takes engine.lock, Q4).
# Same rows, seeds, card, build and signals as F's control, so each answer pairs with F's (llama.cpp repeats a seeded sampled run: S14
# parity A, 4 of 4). No new chunk starts after GUARD_MIN minutes (default 300: the run's estimate is ~270 min, F's 210-minute guard
# cut F's last two chunks); a chunk that ended (tir4b exit 0) is skipped, a dead one is rerun whole under a -r tag. Resumable.
#   sh scripts/pc/se2_stack.sh            CHUNKS="00 01" to run a subset
W=${W:-/c/Users/xenod/mip-work}; cd ${REPO:-/d/Github/mip-research} || exit 1
export READER_ENV=${READER_ENV:-D:/Github/mip-research/.env} NOEXACT=1 SAMPLES=2 LIVE=12 GPU=1 ARM=stack \
  MIP_CHANNEL_SIGNALS=tokprob,cand MIP_CHANNEL_TOKPROB_K=64
GUARD_MIN=${GUARD_MIN:-300}
T0=${T0:-$(date +%s)}; echo "T0 $T0 guard ${GUARD_MIN} min"
for i in ${CHUNKS:-00 01 02 03 04 05 06 07 08 09}; do
  base=search-s2-f$i
  for t in $base $base-r; do
    [ -f $W/bed4/fp-$t/stack.log ] && grep -q "tir4b exit 0" $W/bed4/fp-$t/stack.log && { echo "chunk $i already done ($t)"; continue 2; }
  done
  [ $(( $(date +%s) - T0 )) -gt $((GUARD_MIN * 60)) ] && { echo "GUARD: $GUARD_MIN min passed, chunk $i and later not started"; break; }
  tag=$base; [ -d $W/bed4/fp-$tag ] && tag=$base-r
  m=$(nvidia-smi -i 1 --query-gpu=memory.used --format=csv,noheader,nounits); [ "$m" -gt 1500 ] && { echo "GPU 1 busy ($m MiB) before chunk $i"; exit 9; }
  echo "chunk $i start $(date +%T) tag $tag"
  sh scripts/pc/pc_firstpass.sh $W/search/rows-f-$i.jsonl $tag > $W/search/S2-$i.log 2>&1
  d=$W/bed4/fp-$tag/stack
  for k in 1 2 3; do grep -qE "^reader [^ ]+ [A-Za-z]+Error" $W/bed4/fp-$tag/reader.log || break; echo "chunk $i reader rerun $k"
    PYTHONPATH=. PYTHONIOENCODING=utf-8 python -m tools.igc.answer_check $d --rows $W/search/rows-f-$i.jsonl --env $READER_ENV > $W/bed4/fp-$tag/reader.log 2>&1; done
  echo "chunk $i end $(date +%T): $(grep 'tir4b exit' $W/bed4/fp-$tag/stack.log) answers $(python -c "import json;print(len(json.load(open('$d/records.json',encoding='utf-8'))))" 2>/dev/null) signals $(wc -l < $d/signals.jsonl 2>/dev/null)"
done
echo SE2 DONE
