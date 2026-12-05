#!/bin/sh
# PY4e's measurement on the unread py2gen final half (modules master plan, row PY4e: "the measurement rows are the 204 unread
# py2gen-final questions ... then the paired run on them under the pass rule"). 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti
# (GPU 1 under PCI_BUS_ID), frozen tree run-d15edc5 (stamp results/modules-1201/q3-stamp-d15edc5.json, commit 1cbba34).
#
# The design (AGENTS.md "The direction of testing"; the row's pairing: the reference runs at the ban's one-token cadence, which only
# py4d_fork.py's py4eal-ref does, so the arms meet at a fork):
#   rows   CPU  the 204 rows in sha256('py4e-final-1205:'+id) order, 4 chunks (py4e_final_prep.py rows; gen-final's sha256 checked)
#   box    CPU  the box record of each row (the question's own program in the AppContainer box), counts only
#   fp     GPU  the reference's first pass: ARM=antiloop + --code-check (= PY4E_AL less --code-ban), 2 seeds, per chunk, then the reader
#   bank   CPU  the room: every stop answer whose reply states a value the box proves false, forked at its last </think>
#               (py4d_fork.py bank, r2's selection); the safety group: every right stop answer where --code-ban arms (py4e_followup.py
#               bank-right), all of them, so no draw
#   fork   GPU  py4eal-ref then py4eal on each bank x 2 seeds, one llama-server; the reader; read-ban on each pair
# The ban acts only after </think> on an armed answer, so an answer where it cannot arm is the same in both arms by construction (a
# tie). An armed answer can still be in neither bank (a stop-wrong reply with no literal, or one the gate refuses; an armed answer that
# ended stuck): the bank stage counts those (py4e_final_prep.py outside) and the report states them, never as ties. An answer whose ids
# cannot be cut at its last </think> (an empty reply, a second </think>, ids that do not decode to the text) is not banked: each bank
# lists it with its reason in its summary (<bank>.json, not_banked), the bank goes on, and outside counts the armed ones by reason
# (armed_outside_not_banked). Rule written 2026-12-05 before any first-pass answer of the 204 existed; until then such an answer
# aborted the whole bank (an empty reply, a decode mismatch) or was banked cut at its last </think> (a second </think>).
#
#   sh scripts/pc/py4e_final.sh --dry|--go STAGE [final|smoke]       STAGE: rows box fp bank fork all
# The mode is the first argument and nothing else: a DRY (or GO) set in the environment stops the script (2026-12-05: a run started
# because DRY was an environment variable). `smoke` runs every stage on 4 development rows of PY3's bed (r2's wins, read already)
# before a final row is touched. A GPU stage needs the nine-item report (mip-work/py4e-final-nine-item-th.md) and the developer's yes.
# Resumable: a first-pass chunk is skipped when its folder holds `tir4b exit 0` and `reader exit 0`; a folder that holds neither is
# never reused, the chunk runs again under the next free name (<tag>-r2, -r3, ...); the same for a fork folder (marker DONE).
[ -n "${DRY+x}${GO+x}" ] && { echo "DRY or GO is set in the environment: unset it; the mode is the first argument (--dry or --go)"; exit 1; }
MODE=${1:-}; STAGE=${2:-}; SETN=${3:-final}
case $MODE in --dry|--go) ;; *) echo "usage: sh py4e_final.sh --dry|--go rows|box|fp|bank|fork|all [final|smoke]"; exit 1 ;; esac
case $STAGE in rows|box|fp|bank|fork|all) ;; *) echo "STAGE must be rows, box, fp, bank, fork or all"; exit 1 ;; esac
case $SETN in final|smoke) ;; *) echo "the set must be final or smoke"; exit 1 ;; esac

FROZEN=d15edc5d797bfee9e130f6b3ab8e9bf81ab068e5; SHORT=d15edc5
W=C:/Users/xenod/mip-work
WU=/c/Users/xenod/mip-work
TREE=$W/run-$SHORT
REPO=${REPO:-/d/Github/mip-research}          # the runner scripts (py4d_fork.py with the connect retry 9eb45a9, this file, the prep)
GPU=1                                         # RTX 5060 Ti; fixed, as the report states
FP_LIVE=12; FP_CTX=393216                     # the 5060 Ti's first-pass config on this tree (fp-sy7-fp: np 13, -c 393216)
FK_LIVE=6;  FK_CTX=262144                     # r2's fork config (fork-py4eal-main-r2: np 7, -c 262144)
SAMPLES=2
PORT=8093; MIP_PORT=8095                      # pc_firstpass.sh's ports for GPU 1
SRV=C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe
GGUF=$W/gguf/qwen35-4b-nvfp4-axion.gguf
MODEL=$W/q4b-hf
READER_ENV=D:/Github/mip-research/.env        # the path only; nothing here reads it
export MIP_CUDA_DLL=D:/Github/mip-research/build-cuda/mipmath.dll PYTHONIOENCODING=utf-8
P=$W/modules-cpu/py4e-final/$SETN; PU=$WU/modules-cpu/py4e-final/$SETN
if [ $SETN = final ]; then
  ROWS=$W/modules-cpu/py2/rows-py4e-final204.jsonl; BOX=$W/modules-cpu/py4e-final/box-final204.json
  CHUNKS="c00 c01 c02 c03"; TAGBASE=py4ef
else
  ROWS=$P/rows-smoke.jsonl; BOX=$W/modules-cpu/py4/box.json     # PY3's bed: its box records exist
  CHUNKS="smoke"; TAGBASE=py4ef
  # r2's wins (room) and two right answers of the py4e safety bank (fork-bank-py4e-right.jsonl), all development rows already read
  SMOKE_IDS="py2gen-58 py2gen-111 py2gen-7 cruxeval-sample_128 py2gen-388 py2gen-345"
fi
chunk_rows() { [ $SETN = final ] && echo ${ROWS%.jsonl}-$1.jsonl || echo $ROWS; }
FLAGS_OF() { python -c "import importlib.util as u,sys; s=u.spec_from_file_location('s',sys.argv[1]); m=u.module_from_spec(s); s.loader.exec_module(m); print(getattr(m,sys.argv[2]))" $TREE/scripts/colab/smoke_l4.py $1; }

# ---- checks, both modes -------------------------------------------------------------------------------------------------------------
[ "$(git -C $TREE rev-parse HEAD)" = $FROZEN ] || { echo "the tree is not at $FROZEN"; exit 1; }
git -C $TREE diff --quiet HEAD || { echo "the frozen tree has changes"; exit 1; }
python -c "import json,sys; d=json.load(open(sys.argv[1])); s=(d.get('modules') or {}).get('code-check-ban-antiloop') or {}; sys.exit(0 if s.get('status')=='pass' else 1)" \
  $REPO/results/modules-1201/q3-stamp-$SHORT.json || { echo "no stamp with a passed code-check-ban-antiloop set"; exit 1; }
git -C $REPO merge-base --is-ancestor 9eb45a9 HEAD || { echo "the runner repo lacks the connect retry (9eb45a9)"; exit 1; }
git -C $REPO diff --quiet HEAD -- scripts/pc/py4d_fork.py scripts/pc/py4e_followup.py scripts/pc/py4e_final_prep.py scripts/pc/py4e_final.sh \
  || { echo "uncommitted runner scripts in $REPO"; exit 1; }
for X in $SRV $GGUF $MIP_CUDA_DLL $READER_ENV $MODEL/tokenizer.json; do [ -e "$X" ] || { echo "missing $X"; exit 1; }; done   # existence only
REF_FLAGS="$(FLAGS_OF ANTILOOP) --code-check"
python -c "import sys; a=sys.argv[1].split(); b=sys.argv[2].split(); b.remove('--code-ban'); sys.exit(0 if sorted(a)==sorted(b) else 1)" \
  "$REF_FLAGS" "$(FLAGS_OF PY4E_AL)" || { echo "ANTILOOP + --code-check is not PY4E_AL less --code-ban in the frozen tree"; exit 1; }
DRYRUN=0; [ $MODE = --dry ] && DRYRUN=1
say() { echo "$*"; }
[ $DRYRUN = 0 ] && mkdir -p $P

# a folder name not used before: base, base-r2, base-r3, ... (a complete one is returned as is)
pick() {  # $1 base path, $2 completeness test function
  n=1; d=$1
  while [ -e $d ]; do $2 $d && { echo "$d"; return; }; n=$((n + 1)); d=$1-r$n; done
  echo "$d"
}
fp_done() { grep -q "^tir4b exit 0" $1/antiloop.log 2>/dev/null; }      # the generation; the reader is retried apart (fp_reader)
fk_done() { [ -f $1/DONE ]; }
fk_gen() { grep -q "^tir4b exit 0" $1/py4eal-ref.log 2>/dev/null && grep -q "^tir4b exit 0" $1/py4eal.log 2>/dev/null; }   # both arms generated
left_of() { (cd $TREE && PYTHONPATH=$TREE python $REPO/scripts/pc/py4d_fork.py missing $1 2>/dev/null) || echo unknown; }
fp_reader() {  # $1 the chunk folder, $2 its rows: the API reader again while a reply has no verdict, 3 tries; no GPU
  for k in 1 2 3; do
    [ "$(left_of $1/antiloop)" = 0 ] && grep -q "^reader exit 0" $1/reader.log 2>/dev/null && return 0
    say "reader of $1: $(left_of $1/antiloop) replies with no verdict, run again ($k)"
    (cd $TREE && PYTHONPATH=$TREE python -m tools.igc.answer_check $1/antiloop --rows $2 --env $READER_ENV > $1/reader.log 2>&1; echo "reader exit $?" >> $1/reader.log)
  done
  [ "$(left_of $1/antiloop)" = 0 ] || { say "reader of $1: still $(left_of $1/antiloop) with no verdict: stop (the generation is kept)"; return 4; }
}

st_rows() {
  if [ $SETN = final ]; then
    C="python $REPO/scripts/pc/py4e_final_prep.py rows --gen-final $W/modules-cpu/py2/gen-final.jsonl --used $W/modules-cpu/py2/rows-py4c-final40.jsonl --bed-json $REPO/results/modules-1201/py2-bed.json --out $ROWS"
  else
    C="python $REPO/scripts/pc/py4e_final_prep.py smoke-rows --rows $W/modules-cpu/py2/bed-py3.jsonl --ids $SMOKE_IDS --out $ROWS"
  fi
  if [ $DRYRUN = 1 ]; then say "rows: $C"; [ -f $ROWS ] && say "  $ROWS exists ($(wc -l < $ROWS) rows)"; return 0; fi
  [ -f $ROWS ] && { say "rows: $ROWS exists, kept"; return 0; }
  $C
}

st_box() {
  C="python $REPO/scripts/pc/py4e_final_prep.py box --rows $ROWS --cache $BOX --tree $TREE"
  if [ $DRYRUN = 1 ]; then say "box (CPU, the AppContainer box, counts only): $C"; return 0; fi
  (cd $TREE && PYTHONPATH=$TREE $C)
}

st_fp() {
  for c in $CHUNKS; do
    D=$(pick $W/bed4/fp-$TAGBASE-$c fp_done); T=$(basename $D | sed 's/^fp-//'); R=$(chunk_rows $c)
    if fp_done $D; then
      [ $DRYRUN = 1 ] && { say "fp $c: $D generated, skipped (reader checked at --go)"; continue; }
      say "fp $c: $D generated, skipped"; fp_reader $D $R || return 4; continue
    fi
    C="cd $TREE && REPO=$TREE W=$W ARM=antiloop GPU=$GPU LIVE=$FP_LIVE CTX=$FP_CTX SAMPLES=$SAMPLES READER_ENV=$READER_ENV sh scripts/pc/pc_firstpass.sh $R $T --code-check"
    if [ $DRYRUN = 1 ]; then
      say "fp $c -> $D: $C"
      [ -f $R ] && say "  rows $(wc -l < $R) x $SAMPLES seeds = $(( $(wc -l < $R) * SAMPLES )) answers" || say "  rows file not written yet (stage rows)"
      say "  watcher: sh scripts/pc/stall_kill.sh $D antiloop (in $TREE)"
      continue
    fi
    (cd $TREE && sh scripts/pc/stall_kill.sh $D antiloop > $W/modules-cpu/py4e-final/watch-$T.log 2>&1) &
    WP=$!
    say "fp $c start $(date +%T) -> $D"
    (cd $TREE && REPO=$TREE W=$W ARM=antiloop GPU=$GPU LIVE=$FP_LIVE CTX=$FP_CTX SAMPLES=$SAMPLES READER_ENV=$READER_ENV \
      sh scripts/pc/pc_firstpass.sh $R $T --code-check > $W/modules-cpu/py4e-final/$T.log 2>&1)
    wait $WP
    fp_done $D || { say "fp $c: not complete ($(grep -h '^tir4b exit' $D/antiloop.log 2>/dev/null | tr '\n' ' ')): stop"; return 4; }
    say "fp $c end $(date +%T): $(grep -h '^tir4b exit' $D/antiloop.log) $(grep -h '^reader exit' $D/reader.log 2>/dev/null)"
    fp_reader $D $R || return 4
  done
}

fp_dirs() { for c in $CHUNKS; do D=$(pick $W/bed4/fp-$TAGBASE-$c fp_done); fp_done $D && echo $D/antiloop; done; }

st_bank() {
  DIRS=$(fp_dirs); N=$(echo $DIRS | wc -w); NC=$(echo $CHUNKS | wc -w)
  C1="python $REPO/scripts/pc/py4d_fork.py bank --tree $TREE --model $MODEL --arm-dirs <fp dirs> --rows $ROWS --box $BOX --bank $P/bank-room.jsonl --out $P/bank-room.json"
  C2="python $REPO/scripts/pc/py4e_followup.py bank-right --tree $TREE --model $MODEL --arm-dirs <fp dirs> --rows $ROWS --box $BOX --bank $P/bank-right.jsonl --out $P/bank-right.json"
  C3="python $REPO/scripts/pc/py4e_final_prep.py outside --tree $TREE --arm-dirs <fp dirs> --rows $ROWS --box $BOX --banks $P/bank-room.jsonl $P/bank-right.jsonl --out $P/outside.json"
  if [ $DRYRUN = 1 ]; then say "bank ($N of $NC chunks complete): $C1"; say "  $C2"; say "  $C3"; return 0; fi
  [ $N = $NC ] || { say "bank: $N of $NC first-pass chunks complete: stop"; return 4; }
  for D in $DIRS; do [ "$(left_of $D)" = 0 ] || { say "bank: $D has replies with no verdict: stop"; return 4; }; done
  if [ -f $P/bank-room.json ]; then say "bank: room exists, kept"; else
    (cd $TREE && PYTHONPATH=$TREE python $REPO/scripts/pc/py4d_fork.py bank --tree $TREE --model $MODEL --arm-dirs $DIRS --rows $ROWS \
       --box $BOX --bank $P/bank-room.jsonl --out $P/bank-room.json) || { rm -f $P/bank-room.json; return 4; }
  fi
  if [ -f $P/bank-right.json ]; then say "bank: right exists, kept"; else
    (cd $TREE && PYTHONPATH=$TREE python $REPO/scripts/pc/py4e_followup.py bank-right --tree $TREE --model $MODEL --arm-dirs $DIRS \
       --rows $ROWS --box $BOX --bank $P/bank-right.jsonl --out $P/bank-right.json) || { rm -f $P/bank-right.json; return 4; }
  fi
  (cd $TREE && PYTHONPATH=$TREE python $REPO/scripts/pc/py4e_final_prep.py outside --tree $TREE --arm-dirs $DIRS --rows $ROWS --box $BOX \
     --banks $P/bank-room.jsonl $P/bank-right.jsonl --out $P/outside.json) || return 4
  NR=$(wc -l < $P/bank-room.jsonl); NS=$(wc -l < $P/bank-right.jsonl)
  say "bank: room $NR forks, right $NS forks"
  if [ $SETN = smoke ]; then
    [ $((NR + NS)) -gt 0 ] || { say "smoke: both banks empty, the fork stage would not be exercised: the smoke fails"; return 4; }
    [ $NR -gt 0 ] && [ $NS -gt 0 ] || say "smoke: one bank is empty (room $NR, right $NS): its fork is not exercised; say so in the smoke's read"
  fi
}

fork_one() {  # $1 room|right
  BANK=$P/bank-$1.jsonl; ARMS="py4eal-ref py4eal"; F="python $REPO/scripts/pc/py4d_fork.py"
  OUT=$(pick $P/fork-$1 fk_gen)   # a folder whose two arms generated is kept (its reader and read can be run again); else a new one
  if [ $DRYRUN = 1 ]; then
    say "fork $1 -> $OUT (GPU $GPU, np $((FK_LIVE + 1)), -c $FK_CTX, live $FK_LIVE)"
    if [ -s $BANK ]; then
      for ARM in $ARMS; do
        (cd $TREE && PYTHONPATH=$TREE $F run --tree $TREE --model $MODEL --server http://127.0.0.1:$PORT --bank $BANK --out $OUT/$ARM \
          --arm $ARM --samples $SAMPLES --live $FK_LIVE --channel-port $MIP_PORT --dry) || return 1
      done
    else
      say "  bank $BANK not built yet (stage bank): for ARM in $ARMS: py4d_fork.py run --arm \$ARM --bank $BANK --samples $SAMPLES --live $FK_LIVE"
    fi
    say "  reader: python -m tools.igc.answer_check {$OUT/<arm>, $OUT/<arm>/cut} --rows $OUT/rows.jsonl --env <READER_ENV path> (3 tries)"
    say "  read: py4d_fork.py read-ban --ref $OUT/py4eal-ref --ban $OUT/py4eal --out $OUT/read-py4eal.json"
    return 0
  fi
  fk_done $OUT && { say "fork $1: $OUT complete, skipped"; return 0; }
  [ -s $BANK ] || { say "fork $1: the bank is empty or missing, nothing to run"; return 0; }
  if fk_gen $OUT; then say "fork $1: $OUT generated, reader and read only"; else
  mkdir -p $OUT
  echo "server $SRV $(sha256sum $SRV | cut -c1-16) gpu $GPU np $((FK_LIVE + 1)) -c $FK_CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; tree $TREE $FROZEN; runner $(git -C $REPO rev-parse --short HEAD); bank $BANK ($(wc -l < $BANK) forks); samples $SAMPLES; live $FK_LIVE; arms $ARMS" > $OUT/setup
  export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
  python $REPO/scripts/pc/engine_lock.py acquire --gpu "$GPU" --owner "py4e-final-$SETN-$1" --pid "$(cat /proc/$$/winpid)" --need-bytes-of "$GGUF" || return 3
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CHANNEL=127.0.0.1:$MIP_PORT $SRV -m $GGUF -ngl 999 -c $FK_CTX -np $((FK_LIVE + 1)) -kvu -fa on \
    -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
  SP=$!
  trap "kill $SP 2>/dev/null; python $REPO/scripts/pc/engine_lock.py release --gpu $GPU --owner py4e-final-$SETN-$1" EXIT INT TERM
  for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
  RC=0
  curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { say "server did not start"; RC=2; }
  for ARM in $ARMS; do
    [ $RC = 0 ] || break
    PROC='py4d_fork.py run' sh $REPO/scripts/pc/stall_kill.sh $OUT $ARM > $OUT/stall-$ARM.log 2>&1 &
    WP=$!
    (cd $TREE && PYTHONPATH=$TREE MIP_EXPR_DEVICE=cuda MIP_CUDA_RESIDENT=2 CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CUDA_DEVICE=0 \
      $F run --tree $TREE --model $MODEL --server http://127.0.0.1:$PORT --bank $BANK --out $OUT/$ARM --arm $ARM --samples $SAMPLES \
      --live $FK_LIVE --channel-port $MIP_PORT > $OUT/$ARM.log 2>&1)
    RC=$?
    echo "tir4b exit $RC" >> $OUT/$ARM.log
    wait $WP
    [ $RC = 0 ] || say "$ARM exit $RC: the stage stops"
  done
  kill $SP; wait $SP 2>/dev/null
  python $REPO/scripts/pc/engine_lock.py release --gpu "$GPU" --owner "py4e-final-$SETN-$1"
  trap - EXIT INT TERM
  [ $RC = 0 ] || return 4
  fi
  python -c "import json,sys; seen=set(); [print(json.dumps(dict(id=x['id'], suite=x['suite'], question=x['question'], answer=x['answer']))) for x in map(json.loads, open(sys.argv[1], encoding='utf-8')) if not (x['id'] in seen or seen.add(x['id']))]" $BANK > $OUT/rows.jsonl
  for ARM in $ARMS; do
    for D in $OUT/$ARM $OUT/$ARM/cut; do
      [ -f $D/records.json ] || continue
      [ "$(python -c "import json,sys; print(len(json.load(open(sys.argv[1], encoding='utf-8'))))" $D/records.json)" = 0 ] && continue
      N=$ARM-$(basename $D)
      for k in 1 2 3; do
        (cd $TREE && PYTHONPATH=$TREE python -m tools.igc.answer_check $D --rows $OUT/rows.jsonl --env $READER_ENV > $OUT/reader-$N.log 2>&1)
        echo "reader exit $?" >> $OUT/reader-$N.log
        LEFT=$(cd $TREE && PYTHONPATH=$TREE $F missing $D); [ "$LEFT" = 0 ] && break
        say "reader: $LEFT replies with no verdict in $D, run again ($k)"
      done
      say "$D: $(cd $TREE && PYTHONPATH=$TREE $F missing $D) replies with no verdict"
    done
  done
  (cd $TREE && PYTHONPATH=$TREE $F read-ban --tree $TREE --bank $BANK --ref $OUT/py4eal-ref --ban $OUT/py4eal --out $OUT/read-py4eal.json > $OUT/read-py4eal.log 2>&1)
  say "read-ban $1 exit $?"
  for ARM in $ARMS; do grep -h "^REPORT" $OUT/$ARM.log | cut -c1-400; cat $OUT/stall-$ARM.log; done
  for D in $OUT/py4eal-ref $OUT/py4eal $OUT/py4eal-ref/cut $OUT/py4eal/cut; do
    [ -f $D/records.json ] || continue
    [ "$(left_of $D)" = 0 ] || { say "fork $1: $D has replies with no verdict: not DONE (rerun the reader on this folder; the generation is kept)"; return 4; }
  done
  date +%FT%T > $OUT/DONE
}

st_fork() { fork_one room || return $?; fork_one right; }

say "PY4e final measurement, $MODE $STAGE $SETN; tree $TREE ($SHORT); runner $(git -C $REPO rev-parse --short HEAD); GPU $GPU (RTX 5060 Ti)"
say "reference first pass flags (ANTILOOP + --code-check): $REF_FLAGS"
say "fork arms: py4eal-ref = PY4E_AL's flags, the ban computed and withheld, at the ban cadence; py4eal = PY4E_AL: $(FLAGS_OF PY4E_AL)"
case $STAGE in
  all) for s in rows box fp bank fork; do st_$s || { say "stage $s failed: stop"; exit 4; }; done ;;
  *) st_$STAGE || exit $? ;;
esac
say "PY4E FINAL $STAGE $SETN $MODE END"
