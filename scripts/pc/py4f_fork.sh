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
# --live N (default 6, FK_LIVE, PY4e's fork config): the answers in flight, 1-6, as a bank addendum's KV sizing fixes it; np is N + 1.
# For SET fresh-1211 the value is read rules addendum A7's live_rule (A5's amended for PB-42: the largest n <= 6 whose n longest
# answers plus n x 11,264, the peak growth observed over the fork prefix, plus the idle extra slot of np = n + 1 (the (n+1)th longest
# answer plus 5,512 retained) fit the 262,144 pool), which gives 4 on its banks (py4f-fresh1211-peak-headroom.json, spare 34,980):
# the script sets --live 4 for fresh-1211 and refuses another value. Other sets keep the default 6 unless --live is given.
# --pair (default py4fal, every name and check as before): py4fta runs py4fta-ref then py4fta (smoke_l4.PY4F_AL_TA = PY4F_AL with
# --turn-anchor, PY4f-tc), needs the stamp's code-check-ban-read-antiloop-turn-anchor set too, and writes to fork-<bank>-ta, so a py4fal
# folder of the same bank is never taken for it (nor rolled to -r2 as a dead-arm rerun); its read-ban is read-py4fta.json, and when
# the py4fal folder of the same bank is DONE, read-pair (py4d_fork.py: py4fta read against py4fal) is written beside it. On fresh-1211
# the py4fta pair runs only after the read rules addendum that adds it (A5 says what that addendum holds).
# For SET fresh-1211-final (read rules addendum A10, 2026-12-17: the final half of fresh-1211, py4fal's confirmation; only the rows
# change) --live is required, 1-4 (A10: min(4, n), n A7's live_rule on the final banks), with no default, and --pair py4fta is refused
# (py4fta is not carried: A6 / A9). The value is pinned by the bank addendum A10b (results/modules-1205/py4f-fresh1211-final-bank-
# addendum.json, its top-level `live`), committed before any fork answer: a --go refuses when that file is missing or holds another
# value; a --dry says so and goes on (A10's dry before A10b runs with a placeholder value).
# For SET fresh-1217 (read rules addendum A11, the fresh set of AGENTS.md step 5; only the rows change) the same: --live required, 1-4,
# py4fal only, the value pinned by the bank addendum A11b (results/modules-1205/py4f-fresh1217-bank-addendum.json, top-level `live`),
# checked at --go, unchecked (said) at --dry. A11 settled_2026_12_18.kv_growth_term: A11b's live rule takes the per-answer headroom
# H = max(11,264, 34,949) = 34,949 in place of 11,264 (scripts/pc/py4f_peak_headroom.py --set fresh-1217 writes live_rule_n and live).
# SHA the frozen tree's full commit ($W/run-<7>, clean, at SHA), with a stamp results/modules-1201/q3-stamp-<7>.json whose
# code-check-ban-read-antiloop set passed; SET a name for the outputs ($W/modules-cpu/py4f/SET/fork-<bank name>); BANK one or more
# bank files (.jsonl). The mode is the first argument and nothing else: a DRY (or GO) set in the environment stops the script.
# A --go stage needs its nine-item report posted and the advisor's go (read rules addendum A4: the standing grant, the developer,
# 2026-12-02: "คุณมีสิทธิในการใช้งาน 2 GPU นี้ได้อิสระเต็มที่โดยทำการถาม advisor ก่อน run ด้วย"). The same script runs the development look
# (addendum A1) on PY4e final's stored banks: SET devlook-py4e-final, BANK .../py4e-final/final/bank-room.jsonl .../bank-right.jsonl. Resumable as py4e_final.sh: a fork folder whose two arms generated
# is kept (its reader and read run again); a complete one (DONE) is skipped. PB-43: the attempt folder used is the first one that is
# not DEAD: one that started (an arm's log or folder exists) is judged and read, never generated again; one that never started (the
# engine lock was refused: exit 3; the server did not come up: exit 4, its log kept as llama-nostart.log) holds no run and is reused
# by the same --go, with no DEAD written and no rerun slot spent. DONE only when read-ban (and read-pair) exit 0 and
# `py4f_dead.py --complete` finds the last attempt alive and every answer of the bank recorded in each arm over the attempts.
# Dead attempts (read rules addendum A5, rule d as corrected 2026-12-12): after both arms generate (or stop), scripts/pc/py4f_dead.py
# judges the folder from the server log's own strings and the records' wall times (server-wall is the launcher's clock at the server's
# start) and writes dead.json, and DEAD with rerun-keys-<arm>.json when an answer other than the runaway was in flight at a dead line
# (or an arm exited non-zero, or records are short). Nothing sets DEAD by hand. The next --go reruns ONLY those answers (-r2, then
# -r3: py4d_fork.py run --keys), never the runaway (sticky: it stays wrong / `length`). An arm that never started in the dead attempt
# (an arm before it died) is expected whole (py4f_dead.py --bank / --prev), so all its answers are hit and it runs in full; an arm with
# no hit answer is not rerun: an empty record list for the read and a log line saying so, no `tir4b exit` line (none ran);
# after -r3 no further rerun: the stage is read over its attempts; a hit answer with no record is scored `length` in its arm and
# stays in the pairs only if it began in -r3, else it leaves them; one with a record is unmeasured (A7 cap_2026_12_15). read-ban (and
# read-pair) read over the attempts (--attempts: the first attempt's record stands unless a later one replaced a hit answer).
# Overrides for a machine that is not the PC layer (scripts/lanta/, LANTA's free partitions; AGENTS.md "The cycle with LANTA"). Each is
# unset on the PC, and then every line below runs as before. FK_TREE the frozen tree (default $W/run-<7>); FK_OUT the stage folder
# (default $W/modules-cpu/py4f/SET); FK_GPU the card (default 1; LANTA: Slurm's own CUDA_VISIBLE_DEVICES, so it is left as Slurm set it);
# FK_GPU_NAME its name in the log; FK_PORT / FK_MIP_PORT the server's and the channel's ports (default 8093 / 8095); FK_GGUF, FK_MODEL the
# weights and the tokenizer folder; FK_HEALTH_TRIES the server's start wait in 2 s tries (default 90); FK_LOCK=0 no engine lock (a
# Slurm job owns its card: engine_lock.py is the PC's one-engine rule, and its pid is Windows'); FK_EXPR_DEVICE=fraction runs the
# MathBackend's + - * / on Fraction alone (the frozen tree's cuda_backend opens its DLL with Windows' os.add_dll_directory; Fraction is
# the reference every device value is compared with, mathexpr._arith); FK_READER=0 no API reader (its key stays on the PC: the folder is
# judged, read by rule and written READER-PENDING, never DONE; on the PC the reader is run on each arm folder and read-ban again: the
# script's own resume is not that path, as py4f_dead.py reads arm.json's bank path, written where the run was); FK_SETUP_EXTRA is
# appended to each setup line.
# SIGTERM (a Slurm time limit: TIMEOUT sends SIGTERM to the job's processes and SIGKILL 30 s later, LANTA's OverTimeLimit 0 and
# KillWait 30 per the lanta skill; or a scancel; or a kill on the PC): while a bank's server runs, the trap marks the attempt
# (<attempt>/TERM, the time; py4f_dead.py copies it into dead.json as stopped_by), stops the server and the stall watcher, and the
# script starts no other arm and no other bank: it judges the attempt at once (py4f_dead.py) and stops (exit 4), so the next --go goes
# straight to -r2 with the hit answers only. Outside a server's run TERM keeps its default (the script ends there).
[ -n "${DRY+x}${GO+x}" ] && { echo "DRY or GO is set in the environment: unset it; the mode is the first argument (--dry or --go)"; exit 1; }
MODE=${1:-}; SHA=${2:-}; SETN=${3:-}
USAGE="usage: sh py4f_fork.sh --dry|--go SHA SET [--pair py4fal|py4fta] [--live N] BANK..."
case $MODE in --dry|--go) ;; *) echo "$USAGE"; exit 1 ;; esac
echo "$SHA" | grep -Eq '^[0-9a-f]{40}$' || { echo "SHA must be the frozen tree's full commit (40 hex): $USAGE"; exit 1; }
echo "$SETN" | grep -Eq '^[A-Za-z0-9._-]+$' || { echo "SET must be a plain name: $USAGE"; exit 1; }
shift 3
PAIR=py4fal; LIVE_ARG=6; LIVE_SET=
while :; do
  case "${1:-}" in
    --pair) PAIR=${2:-}; shift 2 2>/dev/null || shift $# ;;
    --live) LIVE_ARG=${2:-}; LIVE_SET=1; shift 2 2>/dev/null || shift $# ;;
    *) break ;;
  esac
done
case $PAIR in py4fal|py4fta) ;; *) echo "--pair must be py4fal or py4fta: $USAGE"; exit 1 ;; esac
case $LIVE_ARG in [1-6]) ;; *) echo "--live must be 1 to 6: $USAGE"; exit 1 ;; esac
if [ $SETN = fresh-1211 ]; then   # read rules addendum A7: fresh-1211's fork stage runs at --live 4 (np 5), both pairs, both banks
  [ -n "$LIVE_SET" ] && [ $LIVE_ARG != 4 ] && { echo "--live for fresh-1211 is 4 (read rules addendum A7's live_rule): $USAGE"; exit 1; }
  LIVE_ARG=4
fi
if [ $SETN = fresh-1211-final ]; then   # read rules addendum A10: py4fal only, --live given (min(4, A7's n), pinned by A10b)
  [ $PAIR = py4fal ] || { echo "--pair $PAIR is refused for fresh-1211-final: py4fal only (read rules addendum A10): $USAGE"; exit 1; }
  [ -n "$LIVE_SET" ] || { echo "--live is required for fresh-1211-final (read rules addendum A10: min(4, A7's n), pinned by A10b): $USAGE"; exit 1; }
  case $LIVE_ARG in [1-4]) ;; *) echo "--live for fresh-1211-final is 1 to 4 (read rules addendum A10: min(4, A7's n)): $USAGE"; exit 1 ;; esac
fi
if [ $SETN = fresh-1217 ]; then   # read rules addendum A11: py4fal only, --live given (min(4, n at H 34,949), pinned by A11b)
  [ $PAIR = py4fal ] || { echo "--pair $PAIR is refused for fresh-1217: py4fal only (read rules addendum A11): $USAGE"; exit 1; }
  [ -n "$LIVE_SET" ] || { echo "--live is required for fresh-1217 (read rules addendum A11: min(4, n), pinned by A11b): $USAGE"; exit 1; }
  case $LIVE_ARG in [1-4]) ;; *) echo "--live for fresh-1217 is 1 to 4 (read rules addendum A11: min(4, n)): $USAGE"; exit 1 ;; esac
fi
[ $# -ge 1 ] || { echo "no bank: $USAGE"; exit 1; }
BANKS="$*"
for B in $BANKS; do case $B in *.jsonl) ;; *) echo "a bank is a .jsonl file: $B"; exit 1 ;; esac; done

FROZEN=$SHA; SHORT=$(echo $SHA | cut -c1-7)
W=${W:-C:/Users/xenod/mip-work}               # the work folder; W, SRV and FORK_PY are set only by tools/test_py4f_fork_failpath.py
TREE=${FK_TREE:-$W/run-$SHORT}
REPO=${REPO:-/d/Github/mip-research}          # the runner scripts (py4d_fork.py with the py4fal pair, this file)
GPU=${FK_GPU:-1}                              # RTX 5060 Ti; fixed, as the report states (FK_GPU: another machine only)
GPU_NAME=${FK_GPU_NAME:-RTX 5060 Ti}
FK_LIVE=$LIVE_ARG;  FK_CTX=262144             # r2's fork config (fork-py4eal-main-r2: np 7, -c 262144), as py4e_final.sh; --live N
SAMPLES=2
PORT=${FK_PORT:-8093}; MIP_PORT=${FK_MIP_PORT:-8095}   # pc_firstpass.sh's ports for GPU 1
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}
GGUF=${FK_GGUF:-$W/gguf/qwen35-4b-nvfp4-axion.gguf}
MODEL=${FK_MODEL:-$W/q4b-hf}
LOCK=${FK_LOCK:-1}; READER=${FK_READER:-1}; HEALTH_TRIES=${FK_HEALTH_TRIES:-90}
EXPR_DEVICE=cuda; [ "${FK_EXPR_DEVICE:-cuda}" = fraction ] && EXPR_DEVICE=
READER_ENV=D:/Github/mip-research/.env        # the path only; nothing here reads it
ARMS="$PAIR-ref $PAIR"                        # the reference first, as PY4e's fork stage
if [ $PAIR = py4fal ]; then FLAGSET=PY4F_AL; SUFFIX=; else FLAGSET=PY4F_AL_TA; SUFFIX=-ta; fi
export MIP_CUDA_DLL=D:/Github/mip-research/build-cuda/mipmath.dll PYTHONIOENCODING=utf-8
P=${FK_OUT:-$W/modules-cpu/py4f/$SETN}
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
git -C $REPO diff --quiet HEAD -- scripts/pc/py4d_fork.py scripts/pc/py4f_fork.sh scripts/pc/py4f_dead.py || { echo "uncommitted runner scripts in $REPO"; exit 1; }
if [ $SETN = fresh-1211-final ]; then   # A10: --live equals A10b's `live`, committed in the runner repo before any fork answer
  A10B=$REPO/results/modules-1205/py4f-fresh1211-final-bank-addendum.json
  if [ -f $A10B ]; then
    python -c "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); sys.exit(0 if d.get('live')==int(sys.argv[2]) else 1)" $A10B $LIVE_ARG \
      || { echo "--live $LIVE_ARG is not A10b's live ($A10B)"; exit 1; }
    git -C $REPO diff --quiet HEAD -- $A10B && [ -n "$(git -C $REPO ls-files $A10B)" ] || { echo "A10b ($A10B) is not committed in $REPO"; exit 1; }
    echo "--live $LIVE_ARG = A10b's live ($A10B, committed)"
  elif [ $MODE = --go ]; then echo "no A10b ($A10B): fresh-1211-final's fork stage waits for the bank addendum (read rules addendum A10)"; exit 1
  else echo "no A10b yet ($A10B): --live $LIVE_ARG is unchecked here (a placeholder in a --dry; a --go refuses)"; fi
fi
if [ $SETN = fresh-1217 ]; then   # A11: --live equals A11b's `live`, committed in the runner repo before any fork answer
  A11B=$REPO/results/modules-1205/py4f-fresh1217-bank-addendum.json
  if [ -f $A11B ]; then
    python -c "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); sys.exit(0 if d.get('live')==int(sys.argv[2]) else 1)" $A11B $LIVE_ARG \
      || { echo "--live $LIVE_ARG is not A11b's live ($A11B)"; exit 1; }
    git -C $REPO diff --quiet HEAD -- $A11B && [ -n "$(git -C $REPO ls-files $A11B)" ] || { echo "A11b ($A11B) is not committed in $REPO"; exit 1; }
    echo "--live $LIVE_ARG = A11b's live ($A11B, committed)"
  elif [ $MODE = --go ]; then echo "no A11b ($A11B): fresh-1217's fork stage waits for the bank addendum (read rules addendum A11)"; exit 1
  else echo "no A11b yet ($A11B): --live $LIVE_ARG is unchecked here (a placeholder in a --dry; a --go refuses)"; fi
fi
NEED="$SRV $GGUF"; [ -n "$EXPR_DEVICE" ] && NEED="$NEED $MIP_CUDA_DLL"; [ $READER = 1 ] && NEED="$NEED $READER_ENV"
for X in $NEED $MODEL/tokenizer.json; do [ -e "$X" ] || { echo "missing $X"; exit 1; }; done   # existence only
# the pair differs from PY4e's by the one flag: PY4F_AL is PY4E_AL with --code-ban-read in place of --code-ban, in the frozen tree
python -c "import sys; a=sys.argv[1].split(); b=sys.argv[2].split(); b[b.index('--code-ban')]='--code-ban-read'; sys.exit(0 if sorted(a)==sorted(b) else 1)" \
  "$(FLAGS_OF PY4F_AL)" "$(FLAGS_OF PY4E_AL)" || { echo "PY4F_AL is not PY4E_AL with --code-ban-read in place of --code-ban in the frozen tree"; exit 1; }
if [ $PAIR = py4fta ]; then   # and PY4F_AL_TA is PY4F_AL with the one flag --turn-anchor added
  python -c "import sys; a=sys.argv[1].split(); b=sys.argv[2].split()+['--turn-anchor']; sys.exit(0 if sorted(a)==sorted(b) else 1)" \
    "$(FLAGS_OF PY4F_AL_TA)" "$(FLAGS_OF PY4F_AL)" || { echo "PY4F_AL_TA is not PY4F_AL with --turn-anchor added in the frozen tree"; exit 1; }
fi
DRYRUN=0; [ $MODE = --dry ] && DRYRUN=1
STOP=0   # 1 once SIGTERM met the script during a server's run (the trap below): no other arm or bank starts
say() { echo "$*"; }

pick() {  # $1 base path, $2 completeness test function: base, base-r2, ... (a complete one is returned as is)
  n=1; d=$1
  while [ -e $d ]; do $2 $d && { echo "$d"; return; }; n=$((n + 1)); d=$1-r$n; done
  echo "$d"
}
fk_done() { [ -f $1/DONE ]; }
# pick's test (PB-43): the first attempt folder that py4f_dead.py has not judged dead is the one to use: DONE (skipped), generated or
# started (judged and read), or never started (a refused lock or a server that did not come up: reused, no rerun slot spent); a DEAD
# folder is never taken, and the next free name (-r2, -r3) reruns its hit answers
fk_open() { [ ! -f $1/DEAD ]; }
started() { for A in $ARMS; do { [ -e $1/$A.log ] || [ -e $1/$A ]; } && return 0; done; return 1; }   # an arm began (or was set aside)
left_of() { (cd $TREE && PYTHONPATH=$TREE python ${FORK_PY:-$REPO/scripts/pc/py4d_fork.py} missing $1 2>/dev/null) || echo unknown; }
chain_to() {  # $1 base path, $2 an attempt folder: the attempts base, base-r2, ... through $2, in order
  n=1; d=$1; c=$d
  while [ "$d" != "$2" ]; do n=$((n + 1)); d=$1-r$n; c="$c $d"; [ $n -gt 9 ] && { echo "$1"; return; }; done
  echo "$c"
}
prev_of() {  # $1 base path, $2 an attempt folder: the attempt before it, or nothing
  case $2 in $1-r2) echo $1 ;; $1-r*) n=${2##*-r}; echo $1-r$((n - 1)) ;; esac
}
dead_of() {  # $1 the attempt, $2 the attempt before it (a rerun) or nothing; the bank: an arm that never started is expected whole
  python $REPO/scripts/pc/py4f_dead.py $1 --arms $ARMS --bank $BANK --samples $SAMPLES ${2:+--prev $2} --write
}
no_keys_ok() {  # $1 the attempt before, $2 an arm with no rerun-keys file there: its dead.json knew the arm's answers (nothing hit)
  python -c "import json,sys; a=(json.load(open(sys.argv[1])).get('arms') or {}).get(sys.argv[2]) or {}; sys.exit(0 if a.get('expected') is not None and not a.get('hit') else 1)" $1/dead.json $2
}

fork_one() {  # $1 the bank file
  BANK=$1; NAME=$(basename $BANK .jsonl); F="python ${FORK_PY:-$REPO/scripts/pc/py4d_fork.py}"
  BASEF=$P/fork-$NAME$SUFFIX
  OUT=$(pick $BASEF fk_open); OWNER=py4f-$SETN-$NAME$SUFFIX
  PREV=$(prev_of $BASEF $OUT)
  if [ $OUT = $BASEF-r4 ]; then   # the rerun cap: 2 reruns (-r2, -r3); the stage is read over its three attempts
    say "fork $NAME: $BASEF-r3 is dead too: no further rerun (A5 rule d, at most 2); read over the attempts (an answer that began in -r3 with no record scored length; unmeasured and never-begun pairs bound PASS: A7 cap_2026_12_15)"
    [ $DRYRUN = 1 ] && return 0
    (cd $TREE && PYTHONPATH=$TREE $F read-ban --tree $TREE --bank $BANK --ref $BASEF-r3/$PAIR-ref --ban $BASEF-r3/$PAIR \
      --attempts $(chain_to $BASEF $BASEF-r3) --out $BASEF-r3/read-$PAIR.json > $BASEF-r3/read-$PAIR.log 2>&1)
    say "read-ban $NAME over the attempts exit $? (not DONE: the no-record and unmeasured pairs are in its attempts block)"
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
    if [ $READER = 1 ]; then say "  reader: python -m tools.igc.answer_check {$OUT/<arm>, $OUT/<arm>/cut} --rows $OUT/rows.jsonl --env <READER_ENV path> (3 tries)"
    else say "  reader: none here (FK_READER=0): READER-PENDING, the reader on the PC"; fi
    say "  read: py4d_fork.py read-ban --ref $OUT/$PAIR-ref --ban $OUT/$PAIR --out $OUT/read-$PAIR.json"
    [ $PAIR = py4fta ] && say "  read beside (when $(pick $P/fork-$NAME fk_open)/DONE exists): py4d_fork.py read-pair --base <that>/py4fal --new $OUT/py4fta --out $OUT/read-py4fta-vs-py4fal.json"
    return 0
  fi
  fk_done $OUT && { say "fork $NAME: $OUT complete, skipped"; return 0; }
  [ -s $BANK ] || { say "fork $NAME: the bank is empty or missing, nothing to run"; return 0; }
  if [ -n "$PREV" ]; then
    [ -f $PREV/DEAD ] && [ -f $PREV/dead.json ] || { say "fork $NAME: $PREV is neither generated nor judged dead by py4f_dead.py: judge it first"; return 4; }
    ls $PREV/rerun-keys-*.json > /dev/null 2>&1 || {   # dead with no hit answer: an arm exited non-zero with every record written
      say "fork $NAME: $PREV is dead with no hit answer ($(cut -c1-200 $PREV/DEAD)): nothing to rerun, and its records do not stand from a run that exited 0; A5 does not say what follows: the master agent's call (no $OUT made)"; return 4; }
    for ARM in $ARMS; do   # an arm with no rerun keys is not rerun only when the attempt before knew its answers (PB-43)
      [ -f $PREV/rerun-keys-$ARM.json ] || no_keys_ok $PREV $ARM || { say "fork $NAME: $PREV/dead.json does not know $ARM's answers and names none to rerun: judge $PREV again with this py4f_dead.py (--bank)"; return 4; }
    done
  fi
  if started $OUT; then say "fork $NAME: $OUT started before (generated, or stopped): judged and read, not generated again"; else
  mkdir -p $OUT
  echo "server $SRV $(sha256sum $SRV | cut -c1-16) gpu $GPU np $((FK_LIVE + 1)) -c $FK_CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; tree $TREE $FROZEN; runner $(git -C $REPO rev-parse --short HEAD); bank $BANK ($(wc -l < $BANK) forks); samples $SAMPLES; live $FK_LIVE; arms $ARMS${FK_SETUP_EXTRA:+; $FK_SETUP_EXTRA}" > $OUT/setup
  export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
  [ $LOCK = 1 ] && { python $REPO/scripts/pc/engine_lock.py acquire --gpu "$GPU" --owner "$OWNER" --pid "$(cat /proc/$$/winpid)" --need-bytes-of "$GGUF" || {
    say "fork $NAME: the engine lock was refused (another engine holds GPU $GPU): $OUT holds no run; the same --go reuses it (no rerun spent)"; return 3; }; }
  date +%s.%N > $OUT/server-wall   # the wall clock at the server's start: py4f_dead.py places the log's lines against the records
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CHANNEL=127.0.0.1:$MIP_PORT $SRV -m $GGUF -ngl 999 -c $FK_CTX -np $((FK_LIVE + 1)) -kvu -fa on \
    -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
  SP=$!
  if [ $LOCK = 1 ]; then trap "kill $SP 2>/dev/null; python $REPO/scripts/pc/engine_lock.py release --gpu $GPU --owner $OWNER" EXIT INT
    trap "STOP=1; date +%FT%T > $OUT/TERM; kill $SP 2>/dev/null; [ -n \"\${AP:-}\" ] && kill \$AP 2>/dev/null; [ -n \"\${WP:-}\" ] && kill \$WP 2>/dev/null; python $REPO/scripts/pc/engine_lock.py release --gpu $GPU --owner $OWNER" TERM
  else trap "kill $SP 2>/dev/null" EXIT INT
    trap "STOP=1; date +%FT%T > $OUT/TERM; kill $SP 2>/dev/null; [ -n \"\${AP:-}\" ] && kill \$AP 2>/dev/null; [ -n \"\${WP:-}\" ] && kill \$WP 2>/dev/null" TERM; fi
  for i in $(seq 1 $HEALTH_TRIES); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
  if ! curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok; then   # no arm ran: the folder is reused, never judged (PB-43)
    kill $SP 2>/dev/null; wait $SP 2>/dev/null
    [ $LOCK = 1 ] && python $REPO/scripts/pc/engine_lock.py release --gpu "$GPU" --owner "$OWNER"
    trap - EXIT INT TERM
    mv $OUT/llama.log $OUT/llama-nostart.log; rm -f $OUT/server-wall
    [ -f $OUT/TERM ] && mv $OUT/TERM $OUT/TERM-before-any-arm   # a stop before any arm: the folder is reused as one that never started
    say "fork $NAME: the server did not start (its log: $OUT/llama-nostart.log): no arm ran; the same --go reuses $OUT (no rerun spent)"
    return 4
  fi
  RC=0
  for ARM in $ARMS; do
    [ $RC = 0 ] || break
    [ $STOP = 1 ] && { say "SIGTERM: $ARM not started (a time limit or a stop); the attempt is judged now"; break; }
    KEYS=
    if [ -n "$PREV" ]; then
      if [ ! -f $PREV/rerun-keys-$ARM.json ]; then   # no hit answer of this arm (its answers known, checked above): not rerun; an
        mkdir -p $OUT/$ARM; echo '[]' > $OUT/$ARM/records.json   # empty record list for the read over the attempts, no exit line
        printf 'no hit answer in %s: not rerun (0 answers to run)\n' $PREV > $OUT/$ARM.log; continue
      fi
      KEYS="--keys $PREV/rerun-keys-$ARM.json"
    fi
    PROC='py4d_fork.py run' sh $REPO/scripts/pc/stall_kill.sh $OUT $ARM > $OUT/stall-$ARM.log 2>&1 &
    WP=$!
    # the arm in the background (exec: $AP is the arm's own process) and waited for: a trapped SIGTERM ends `wait` at once, while bash
    # holds a trap back until a foreground child has ended (the LANTA TIMEOUT rehearsal, job 6810052: the signal met the shell there)
    (cd $TREE && PYTHONPATH=$TREE MIP_EXPR_DEVICE=$EXPR_DEVICE MIP_CUDA_RESIDENT=2 CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CUDA_DEVICE=0 \
      exec $F run --tree $TREE --model $MODEL --server http://127.0.0.1:$PORT --bank $BANK --out $OUT/$ARM --arm $ARM --samples $SAMPLES \
      --live $FK_LIVE --channel-port $MIP_PORT $KEYS > $OUT/$ARM.log 2>&1) &
    AP=$!
    wait $AP; RC=$?
    while kill -0 $AP 2>/dev/null; do wait $AP; RC=$?; done   # the trap ended the wait, not the arm: wait for the arm itself
    AP=
    echo "tir4b exit $RC" >> $OUT/$ARM.log
    wait $WP; WP=
    [ $RC = 0 ] || say "$ARM exit $RC: the stage stops (an arm after it does not start; py4f_dead.py expects it whole)"
  done
  kill $SP 2>/dev/null; wait $SP 2>/dev/null
  [ $LOCK = 1 ] && python $REPO/scripts/pc/engine_lock.py release --gpu "$GPU" --owner "$OWNER"
  trap - EXIT INT TERM
  [ $STOP = 1 ] && trap '' TERM   # stopped: a second SIGTERM (the batch shell's forward of the same stop) must not cut the judge short
  if [ $STOP = 1 ] && ! started $OUT; then   # SIGTERM before any arm began: no run here, reused by the next --go (no rerun spent)
    mv $OUT/llama.log $OUT/llama-nostart.log; rm -f $OUT/server-wall; mv $OUT/TERM $OUT/TERM-before-any-arm 2>/dev/null
    say "fork $NAME: stopped by SIGTERM before any arm began: no arm ran; the same --go reuses $OUT (no rerun spent)"; return 4
  fi
  fi
  dead_of $OUT $PREV > $OUT/dead.log 2>&1 || { say "fork $NAME: py4f_dead.py failed on $OUT: stop"; return 4; }
  say "fork $NAME: $(tail -n 1 $OUT/dead.log | cut -c1-300)"
  [ $STOP = 1 ] && { say "fork $NAME: stopped by SIGTERM ($OUT/TERM), judged; no other arm or bank starts; the next --go goes on from its dead.json"; return 4; }
  python -c "import json,sys; seen=set(); [print(json.dumps(dict(id=x['id'], suite=x['suite'], question=x['question'], answer=x['answer']))) for x in map(json.loads, open(sys.argv[1], encoding='utf-8')) if not (x['id'] in seen or seen.add(x['id']))]" $BANK > $OUT/rows.jsonl
  [ $READER = 1 ] || say "fork $NAME: no API reader here (FK_READER=0): its verdicts are made on the PC"
  for ARM in $ARMS; do
    [ $READER = 1 ] || break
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
  RB=$?
  say "read-ban $NAME exit $RB"
  [ $RB = 0 ] || { say "fork $NAME: read-ban exit $RB (see $OUT/read-$PAIR.log): not DONE (the generation is kept; the same --go reads it again)"; return 4; }
  if [ $PAIR = py4fta ]; then
    BASE=$(pick $P/fork-$NAME fk_open)
    if [ -f $BASE/DONE ] || { [ $READER = 0 ] && [ -f $BASE/READER-PENDING ]; }; then   # no reader here: the py4fal folder read by rule
      (cd $TREE && PYTHONPATH=$TREE $F read-pair --tree $TREE --bank $BANK --base $BASE/py4fal --new $OUT/py4fta --base-attempts $(chain_to $P/fork-$NAME $BASE) \
        --new-attempts $(chain_to $BASEF $OUT) --out $OUT/read-py4fta-vs-py4fal.json > $OUT/read-py4fta-vs-py4fal.log 2>&1)
      RP=$?
      say "read-pair $NAME (py4fta against $BASE/py4fal) exit $RP"
      [ $RP = 0 ] || { say "fork $NAME: read-pair exit $RP: not DONE"; return 4; }
    else
      say "read-pair $NAME: no complete py4fal folder of this bank ($BASE): not read"
    fi
  fi
  for ARM in $ARMS; do grep -h "^REPORT" $OUT/$ARM.log | cut -c1-400; cat $OUT/stall-$ARM.log; done
  for D in $OUT/$PAIR-ref $OUT/$PAIR $OUT/$PAIR-ref/cut $OUT/$PAIR/cut; do
    [ $READER = 1 ] || break
    [ -f $D/records.json ] || continue
    [ "$(left_of $D)" = 0 ] || { say "fork $NAME: $D has replies with no verdict: not DONE (rerun the reader on this folder; the generation is kept)"; return 4; }
  done
  # DONE (PB-43): the last attempt judged alive, every answer of the bank recorded in each arm over the attempts, the reads exit 0
  python $REPO/scripts/pc/py4f_dead.py --complete $(chain_to $BASEF $OUT) --arms $ARMS --bank $BANK --samples $SAMPLES > $OUT/complete.log 2>&1 || {
    say "fork $NAME: not complete over the attempts ($(cut -c1-300 $OUT/complete.log)): not DONE"; return 4; }
  if [ $READER = 0 ]; then   # generated, judged alive, complete and read by rule; DONE waits for the reader's verdicts (on the PC)
    date +%FT%T > $OUT/READER-PENDING; say "fork $NAME: complete, read by rule; READER-PENDING (not DONE): the API reader runs on the PC"
    return 0
  fi
  rm -f $OUT/READER-PENDING
  date +%FT%T > $OUT/DONE
}

say "PY4f fork stage, $MODE $SETN; tree $TREE ($SHORT); runner $(git -C $REPO rev-parse --short HEAD); GPU $GPU ($GPU_NAME)"
if [ $PAIR = py4fal ]; then
  say "fork arms: py4fal-ref = PY4F_AL's flags, the CodeBanRead ban computed and withheld, at the ban cadence; py4fal = PY4F_AL: $(FLAGS_OF PY4F_AL)"
else
  say "fork arms: py4fta-ref = PY4F_AL_TA's flags, the CodeBanRead ban computed and withheld, at the ban cadence; py4fta = PY4F_AL_TA: $(FLAGS_OF PY4F_AL_TA)"
fi
[ $DRYRUN = 0 ] && mkdir -p $P
for B in $BANKS; do fork_one $B || { RC=$?; say "fork $B failed: stop"; [ $RC = 3 ] && exit 3; exit 4; }; done
say "PY4F FORK $SETN $MODE END"
