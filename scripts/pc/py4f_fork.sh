#!/bin/sh
# PY4f's fork stage (modules master plan, row PY4f: "its own arm (PY4F_AL against its reference at the ban's cadence) on a NEW fresh
# draw"). 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti (GPU 1 under PCI_BUS_ID). The fork stage of py4e_final.sh with the
# PY4f pair: py4fal-ref then py4fal on each bank x 2 seeds, one llama-server; the API reader; py4d_fork.py read-ban on each pair.
#   py4fal      smoke_l4.PY4F_AL = PY4E_AL with --code-ban-read in place of --code-ban (code_check.CodeBanRead)
#   py4fal-ref  the same flags and code, the CodeBanRead ban computed and withheld at the same one-token cadence (CadenceRollout)
# This script draws no rows and builds no bank: the fresh draw, its reference first pass (ANTILOOP + --code-check, as PY4e's) and
# its banks (py4d_fork.py bank, py4e_followup.py bank-right) are their own stages, with read rules committed before the draw.
#
#   sh scripts/pc/py4f_fork.sh --dry|--go SHA SET [--pair py4fal|py4fta] [--live N] BANK...
# --live N (default 6, FK_LIVE, PY4e's fork config): the answers in flight, 1-6, as a bank addendum's KV sizing fixes it (read rules
# addendum A5's live_rule: the largest n <= 6 whose n longest answers plus n x 10,509 fit the 262,144 pool); np is N + 1.
# --pair (default py4fal, every name and check as before): py4fta runs py4fta-ref then py4fta (smoke_l4.PY4F_AL_TA = PY4F_AL with
# --turn-anchor, PY4f-tc), needs the stamp's code-check-ban-read-antiloop-turn-anchor set too, and writes to fork-<bank>-ta, so a py4fal
# folder of the same bank is never taken for it (nor rolled to -r2 as a dead-arm rerun); its read-ban is read-py4fta.json, and when
# the py4fal folder of the same bank is DONE, read-pair (py4d_fork.py: py4fta read against py4fal) is written beside it. On fresh-1211
# the py4fta pair runs only after the read rules addendum that adds it (A5 says what that addendum holds).
# SHA the frozen tree's full commit ($W/run-<7>, clean, at SHA), with a stamp results/modules-1201/q3-stamp-<7>.json whose
# code-check-ban-read-antiloop set passed; SET a name for the outputs ($W/modules-cpu/py4f/SET/fork-<bank name>); BANK one or more
# bank files (.jsonl). The mode is the first argument and nothing else: a DRY (or GO) set in the environment stops the script.
# A --go stage needs its nine-item report posted and the advisor's go (read rules addendum A4: the standing grant, the developer,
# 2026-12-02: "คุณมีสิทธิในการใช้งาน 2 GPU นี้ได้อิสระเต็มที่โดยทำการถาม advisor ก่อน run ด้วย"). The same script runs the development look
# (addendum A1) on PY4e final's stored banks: SET devlook-py4e-final, BANK .../py4e-final/final/bank-room.jsonl .../bank-right.jsonl. Resumable as py4e_final.sh: a fork folder whose two arms generated
# is kept (its reader and read run again); a complete one (DONE) is skipped; a folder that holds neither is never reused (-r2, -r3).
# Dead attempts (read rules addendum A5, rule d as corrected 2026-12-12): after both arms generate (or stop), scripts/pc/py4f_dead.py
# judges the folder from the server log's own strings and the records' wall times (server-wall is the launcher's clock at the server's
# start) and writes dead.json, and DEAD with rerun-keys-<arm>.json when an answer other than the runaway was in flight at a dead line
# (or an arm exited non-zero, or records are short). Nothing sets DEAD by hand. The next --go reruns ONLY those answers (-r2, then
# -r3: py4d_fork.py run --keys; an arm with none writes an empty record list), never the runaway (sticky: it stays wrong / `length`);
# after -r3 no further rerun: the stage is read over its attempts with the answers still hit reported unmeasured. read-ban (and
# read-pair) read over the attempts (--attempts: the first attempt's record stands unless a later one replaced a hit answer).
[ -n "${DRY+x}${GO+x}" ] && { echo "DRY or GO is set in the environment: unset it; the mode is the first argument (--dry or --go)"; exit 1; }
MODE=${1:-}; SHA=${2:-}; SETN=${3:-}
USAGE="usage: sh py4f_fork.sh --dry|--go SHA SET [--pair py4fal|py4fta] [--live N] BANK..."
case $MODE in --dry|--go) ;; *) echo "$USAGE"; exit 1 ;; esac
echo "$SHA" | grep -Eq '^[0-9a-f]{40}$' || { echo "SHA must be the frozen tree's full commit (40 hex): $USAGE"; exit 1; }
echo "$SETN" | grep -Eq '^[A-Za-z0-9._-]+$' || { echo "SET must be a plain name: $USAGE"; exit 1; }
shift 3
PAIR=py4fal; LIVE_ARG=6
while :; do
  case "${1:-}" in
    --pair) PAIR=${2:-}; shift 2 2>/dev/null || shift $# ;;
    --live) LIVE_ARG=${2:-}; shift 2 2>/dev/null || shift $# ;;
    *) break ;;
  esac
done
case $PAIR in py4fal|py4fta) ;; *) echo "--pair must be py4fal or py4fta: $USAGE"; exit 1 ;; esac
case $LIVE_ARG in [1-6]) ;; *) echo "--live must be 1 to 6: $USAGE"; exit 1 ;; esac
[ $# -ge 1 ] || { echo "no bank: $USAGE"; exit 1; }
BANKS="$*"
for B in $BANKS; do case $B in *.jsonl) ;; *) echo "a bank is a .jsonl file: $B"; exit 1 ;; esac; done

FROZEN=$SHA; SHORT=$(echo $SHA | cut -c1-7)
W=C:/Users/xenod/mip-work
TREE=$W/run-$SHORT
REPO=${REPO:-/d/Github/mip-research}          # the runner scripts (py4d_fork.py with the py4fal pair, this file)
GPU=1                                         # RTX 5060 Ti; fixed, as the report states
FK_LIVE=$LIVE_ARG;  FK_CTX=262144             # r2's fork config (fork-py4eal-main-r2: np 7, -c 262144), as py4e_final.sh; --live N
SAMPLES=2
PORT=8093; MIP_PORT=8095                      # pc_firstpass.sh's ports for GPU 1
SRV=C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe
GGUF=$W/gguf/qwen35-4b-nvfp4-axion.gguf
MODEL=$W/q4b-hf
READER_ENV=D:/Github/mip-research/.env        # the path only; nothing here reads it
ARMS="$PAIR-ref $PAIR"                        # the reference first, as PY4e's fork stage
if [ $PAIR = py4fal ]; then FLAGSET=PY4F_AL; SUFFIX=; else FLAGSET=PY4F_AL_TA; SUFFIX=-ta; fi
export MIP_CUDA_DLL=D:/Github/mip-research/build-cuda/mipmath.dll PYTHONIOENCODING=utf-8
P=$W/modules-cpu/py4f/$SETN
FLAGS_OF() { python -c "import importlib.util as u,sys; s=u.spec_from_file_location('s',sys.argv[1]); m=u.module_from_spec(s); s.loader.exec_module(m); print(getattr(m,sys.argv[2]))" $TREE/scripts/colab/smoke_l4.py $1; }

# ---- checks, both modes -------------------------------------------------------------------------------------------------------------
[ "$(git -C $TREE rev-parse HEAD 2>/dev/null)" = $FROZEN ] || { echo "the tree $TREE is not at $FROZEN"; exit 1; }
git -C $TREE diff --quiet HEAD || { echo "the frozen tree has changes"; exit 1; }
python -c "import json,sys; d=json.load(open(sys.argv[1])); s=(d.get('modules') or {}).get('code-check-ban-read-antiloop') or {}; sys.exit(0 if s.get('status')=='pass' else 1)" \
  $REPO/results/modules-1201/q3-stamp-$SHORT.json || { echo "no stamp with a passed code-check-ban-read-antiloop set"; exit 1; }
grep -q "'$PAIR-ref': '$FLAGSET'" $REPO/scripts/pc/py4d_fork.py || { echo "the runner repo's py4d_fork.py has no $PAIR pair"; exit 1; }
if [ $PAIR = py4fta ]; then
  python -c "import json,sys; d=json.load(open(sys.argv[1])); s=(d.get('modules') or {}).get('code-check-ban-read-antiloop-turn-anchor') or {}; sys.exit(0 if s.get('status')=='pass' else 1)" \
    $REPO/results/modules-1201/q3-stamp-$SHORT.json || { echo "no stamp with a passed code-check-ban-read-antiloop-turn-anchor set"; exit 1; }
fi
git -C $REPO diff --quiet HEAD -- scripts/pc/py4d_fork.py scripts/pc/py4f_fork.sh || { echo "uncommitted runner scripts in $REPO"; exit 1; }
for X in $SRV $GGUF $MIP_CUDA_DLL $READER_ENV $MODEL/tokenizer.json; do [ -e "$X" ] || { echo "missing $X"; exit 1; }; done   # existence only
# the pair differs from PY4e's by the one flag: PY4F_AL is PY4E_AL with --code-ban-read in place of --code-ban, in the frozen tree
python -c "import sys; a=sys.argv[1].split(); b=sys.argv[2].split(); b[b.index('--code-ban')]='--code-ban-read'; sys.exit(0 if sorted(a)==sorted(b) else 1)" \
  "$(FLAGS_OF PY4F_AL)" "$(FLAGS_OF PY4E_AL)" || { echo "PY4F_AL is not PY4E_AL with --code-ban-read in place of --code-ban in the frozen tree"; exit 1; }
if [ $PAIR = py4fta ]; then   # and PY4F_AL_TA is PY4F_AL with the one flag --turn-anchor added
  python -c "import sys; a=sys.argv[1].split(); b=sys.argv[2].split()+['--turn-anchor']; sys.exit(0 if sorted(a)==sorted(b) else 1)" \
    "$(FLAGS_OF PY4F_AL_TA)" "$(FLAGS_OF PY4F_AL)" || { echo "PY4F_AL_TA is not PY4F_AL with --turn-anchor added in the frozen tree"; exit 1; }
fi
DRYRUN=0; [ $MODE = --dry ] && DRYRUN=1
say() { echo "$*"; }

pick() {  # $1 base path, $2 completeness test function: base, base-r2, ... (a complete one is returned as is)
  n=1; d=$1
  while [ -e $d ]; do $2 $d && { echo "$d"; return; }; n=$((n + 1)); d=$1-r$n; done
  echo "$d"
}
fk_done() { [ -f $1/DONE ]; }
# a folder py4f_dead.py judged dead holds DEAD (written by the script, with dead.json): it is then neither taken as generated nor read
# as a base, and the next free name (-r2, -r3) reruns its hit answers
fk_gen() { [ ! -f $1/DEAD ] && grep -q "^tir4b exit 0" $1/$PAIR-ref.log 2>/dev/null && grep -q "^tir4b exit 0" $1/$PAIR.log 2>/dev/null; }   # both arms generated
base_gen() { [ ! -f $1/DEAD ] && grep -q "^tir4b exit 0" $1/py4fal-ref.log 2>/dev/null && grep -q "^tir4b exit 0" $1/py4fal.log 2>/dev/null; }   # the py4fal pair's
left_of() { (cd $TREE && PYTHONPATH=$TREE python $REPO/scripts/pc/py4d_fork.py missing $1 2>/dev/null) || echo unknown; }
chain_to() {  # $1 base path, $2 an attempt folder: the attempts base, base-r2, ... through $2, in order
  n=1; d=$1; c=$d
  while [ "$d" != "$2" ]; do n=$((n + 1)); d=$1-r$n; c="$c $d"; [ $n -gt 9 ] && { echo "$1"; return; }; done
  echo "$c"
}
prev_of() {  # $1 base path, $2 an attempt folder: the attempt before it, or nothing
  case $2 in $1-r2) echo $1 ;; $1-r*) n=${2##*-r}; echo $1-r$((n - 1)) ;; esac
}
dead_of() { python $REPO/scripts/pc/py4f_dead.py $1 --arms $ARMS --write; }

fork_one() {  # $1 the bank file
  BANK=$1; NAME=$(basename $BANK .jsonl); F="python $REPO/scripts/pc/py4d_fork.py"
  BASEF=$P/fork-$NAME$SUFFIX
  OUT=$(pick $BASEF fk_gen); OWNER=py4f-$SETN-$NAME$SUFFIX
  PREV=$(prev_of $BASEF $OUT)
  if [ $OUT = $BASEF-r4 ]; then   # the rerun cap: 2 reruns (-r2, -r3); the stage is read over its three attempts
    say "fork $NAME: $BASEF-r3 is dead too: no further rerun (A5 rule d, at most 2); read over the attempts, its hit answers unmeasured"
    [ $DRYRUN = 1 ] && return 0
    (cd $TREE && PYTHONPATH=$TREE $F read-ban --tree $TREE --bank $BANK --ref $BASEF-r3/$PAIR-ref --ban $BASEF-r3/$PAIR \
      --attempts $(chain_to $BASEF $BASEF-r3) --out $BASEF-r3/read-$PAIR.json > $BASEF-r3/read-$PAIR.log 2>&1)
    say "read-ban $NAME over the attempts exit $? (not DONE: the unmeasured pairs are in its attempts block)"
    return 4
  fi
  if [ $DRYRUN = 1 ]; then
    say "fork $NAME -> $OUT (GPU $GPU, np $((FK_LIVE + 1)), -c $FK_CTX, live $FK_LIVE)"
    [ -n "$PREV" ] && say "  a rerun of the dead attempt $PREV: only its hit answers (rerun-keys-<arm>.json), the runaway kept wrong"
    if [ -s $BANK ]; then
      for ARM in $ARMS; do
        KEYS=; if [ -n "$PREV" ]; then [ -f $PREV/rerun-keys-$ARM.json ] || { say "  $ARM: no hit answer in $PREV, not rerun"; continue; }; KEYS="--keys $PREV/rerun-keys-$ARM.json"; fi
        (cd $TREE && PYTHONPATH=$TREE $F run --tree $TREE --model $MODEL --server http://127.0.0.1:$PORT --bank $BANK --out $OUT/$ARM \
          --arm $ARM --samples $SAMPLES --live $FK_LIVE --channel-port $MIP_PORT $KEYS --dry) || return 1
      done
    else
      say "  bank $BANK not built yet: for ARM in $ARMS: py4d_fork.py run --arm \$ARM --bank $BANK --samples $SAMPLES --live $FK_LIVE"
    fi
    say "  reader: python -m tools.igc.answer_check {$OUT/<arm>, $OUT/<arm>/cut} --rows $OUT/rows.jsonl --env <READER_ENV path> (3 tries)"
    say "  read: py4d_fork.py read-ban --ref $OUT/$PAIR-ref --ban $OUT/$PAIR --out $OUT/read-$PAIR.json"
    [ $PAIR = py4fta ] && say "  read beside (when $(pick $P/fork-$NAME base_gen)/DONE exists): py4d_fork.py read-pair --base <that>/py4fal --new $OUT/py4fta --out $OUT/read-py4fta-vs-py4fal.json"
    return 0
  fi
  fk_done $OUT && { say "fork $NAME: $OUT complete, skipped"; return 0; }
  [ -s $BANK ] || { say "fork $NAME: the bank is empty or missing, nothing to run"; return 0; }
  if [ -n "$PREV" ]; then
    [ -f $PREV/DEAD ] && [ -f $PREV/dead.json ] || { say "fork $NAME: $PREV is neither generated nor judged dead by py4f_dead.py: judge it first"; return 4; }
  fi
  if fk_gen $OUT; then say "fork $NAME: $OUT generated, reader and read only"; else
  mkdir -p $OUT
  echo "server $SRV $(sha256sum $SRV | cut -c1-16) gpu $GPU np $((FK_LIVE + 1)) -c $FK_CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; tree $TREE $FROZEN; runner $(git -C $REPO rev-parse --short HEAD); bank $BANK ($(wc -l < $BANK) forks); samples $SAMPLES; live $FK_LIVE; arms $ARMS" > $OUT/setup
  export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
  python $REPO/scripts/pc/engine_lock.py acquire --gpu "$GPU" --owner "$OWNER" --pid "$(cat /proc/$$/winpid)" --need-bytes-of "$GGUF" || return 3
  date +%s.%N > $OUT/server-wall   # the wall clock at the server's start: py4f_dead.py places the log's lines against the records
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CHANNEL=127.0.0.1:$MIP_PORT $SRV -m $GGUF -ngl 999 -c $FK_CTX -np $((FK_LIVE + 1)) -kvu -fa on \
    -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
  SP=$!
  trap "kill $SP 2>/dev/null; python $REPO/scripts/pc/engine_lock.py release --gpu $GPU --owner $OWNER" EXIT INT TERM
  for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
  RC=0
  curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { say "server did not start"; RC=2; }
  for ARM in $ARMS; do
    [ $RC = 0 ] || break
    KEYS=
    if [ -n "$PREV" ]; then
      if [ ! -f $PREV/rerun-keys-$ARM.json ]; then   # no hit answer of this arm: nothing rerun, an empty record list for the read
        mkdir -p $OUT/$ARM; echo '[]' > $OUT/$ARM/records.json
        printf 'no hit answer in %s: not rerun\ntir4b exit 0\n' $PREV > $OUT/$ARM.log; continue
      fi
      KEYS="--keys $PREV/rerun-keys-$ARM.json"
    fi
    PROC='py4d_fork.py run' sh $REPO/scripts/pc/stall_kill.sh $OUT $ARM > $OUT/stall-$ARM.log 2>&1 &
    WP=$!
    (cd $TREE && PYTHONPATH=$TREE MIP_EXPR_DEVICE=cuda MIP_CUDA_RESIDENT=2 CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CUDA_DEVICE=0 \
      $F run --tree $TREE --model $MODEL --server http://127.0.0.1:$PORT --bank $BANK --out $OUT/$ARM --arm $ARM --samples $SAMPLES \
      --live $FK_LIVE --channel-port $MIP_PORT $KEYS > $OUT/$ARM.log 2>&1)
    RC=$?
    echo "tir4b exit $RC" >> $OUT/$ARM.log
    wait $WP
    [ $RC = 0 ] || say "$ARM exit $RC: the stage stops"
  done
  kill $SP; wait $SP 2>/dev/null
  python $REPO/scripts/pc/engine_lock.py release --gpu "$GPU" --owner "$OWNER"
  trap - EXIT INT TERM
  fi
  dead_of $OUT > $OUT/dead.log 2>&1 || { say "fork $NAME: py4f_dead.py failed on $OUT: stop"; return 4; }
  say "fork $NAME: $(tail -n 1 $OUT/dead.log | cut -c1-300)"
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
  if [ -f $OUT/DEAD ]; then   # the reader ran (its kept answers are read over the attempts); the hit answers rerun next
    say "fork $NAME: $OUT is dead ($(cat $OUT/DEAD | cut -c1-200)); the next --go reruns its hit answers only"
    return 4
  fi
  # read-ban runs from the runner repo (py4d_fork.py's py4fal counters), on the frozen tree's code_check, over the attempts
  (cd $TREE && PYTHONPATH=$TREE $F read-ban --tree $TREE --bank $BANK --ref $OUT/$PAIR-ref --ban $OUT/$PAIR --attempts $(chain_to $BASEF $OUT) --out $OUT/read-$PAIR.json > $OUT/read-$PAIR.log 2>&1)
  say "read-ban $NAME exit $?"
  if [ $PAIR = py4fta ]; then
    BASE=$(pick $P/fork-$NAME base_gen)
    if [ -f $BASE/DONE ]; then
      (cd $TREE && PYTHONPATH=$TREE $F read-pair --tree $TREE --bank $BANK --base $BASE/py4fal --new $OUT/py4fta --base-attempts $(chain_to $P/fork-$NAME $BASE) \
        --new-attempts $(chain_to $BASEF $OUT) --out $OUT/read-py4fta-vs-py4fal.json > $OUT/read-py4fta-vs-py4fal.log 2>&1)
      say "read-pair $NAME (py4fta against $BASE/py4fal) exit $?"
    else
      say "read-pair $NAME: no complete py4fal folder of this bank ($BASE): not read"
    fi
  fi
  for ARM in $ARMS; do grep -h "^REPORT" $OUT/$ARM.log | cut -c1-400; cat $OUT/stall-$ARM.log; done
  for D in $OUT/$PAIR-ref $OUT/$PAIR $OUT/$PAIR-ref/cut $OUT/$PAIR/cut; do
    [ -f $D/records.json ] || continue
    [ "$(left_of $D)" = 0 ] || { say "fork $NAME: $D has replies with no verdict: not DONE (rerun the reader on this folder; the generation is kept)"; return 4; }
  done
  date +%FT%T > $OUT/DONE
}

say "PY4f fork stage, $MODE $SETN; tree $TREE ($SHORT); runner $(git -C $REPO rev-parse --short HEAD); GPU $GPU (RTX 5060 Ti)"
if [ $PAIR = py4fal ]; then
  say "fork arms: py4fal-ref = PY4F_AL's flags, the CodeBanRead ban computed and withheld, at the ban cadence; py4fal = PY4F_AL: $(FLAGS_OF PY4F_AL)"
else
  say "fork arms: py4fta-ref = PY4F_AL_TA's flags, the CodeBanRead ban computed and withheld, at the ban cadence; py4fta = PY4F_AL_TA: $(FLAGS_OF PY4F_AL_TA)"
fi
[ $DRYRUN = 0 ] && mkdir -p $P
for B in $BANKS; do fork_one $B || { say "fork $B failed: stop"; exit 4; }; done
say "PY4F FORK $SETN $MODE END"
