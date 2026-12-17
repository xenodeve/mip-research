#!/bin/sh
# PY4f's stage 1 on its fresh rows (modules master plan, row PY4f; read rules results/modules-1205/py4f-fresh-read-rules.json and its
# addenda): the 94 arm-half rows no arm has answered (pilot-gen-arm-02.jsonl, pinned by the addendum of 2026-12-06 by its full
# sha256 and ids hash), the reference's first pass, and the two banks the fork stage (scripts/pc/py4f_fork.sh) runs on.
# 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti (GPU 1 under PCI_BUS_ID), on PY4f's frozen tree (SHA).
#   rows   CPU  the 94 rows in sha256('py4f-fresh-1206:'+id) order, 2 chunks (py4e_final_prep.py rows-pinned: the source's full sha256
#               and the ids hash checked against the addendum's pin before anything is written)
#   box    CPU  the box record of each row (the question's own program in the AppContainer box), counts only
#   fp     GPU  the reference's first pass: ARM=antiloop + --code-check, 2 seeds, per chunk, then the reader. The flags are PY4e final's
#               first pass's exactly (checked: the frozen tree's ANTILOOP + --code-check equals run-d15edc5's, and equals PY4F_AL less
#               --code-ban-read), so PY4e's bank rules carry over unchanged
#   bank   CPU  the room bank (py4d_fork.py bank) and the right bank (py4e_followup.py bank-right), as PY4e final, then outside; the
#               arming test of both banks and of outside is code_check.false_values non-empty on a box value with no dict or set,
#               the test CodeBan and CodeBanRead share (CodeBanRead arms on the same values: false_values already drops every value
#               equal to the box value by the set's ==)
#   then   GPU  sh scripts/pc/py4f_fork.sh --go SHA SET <P>/bank-room.jsonl <P>/bank-right.jsonl (printed at the bank stage)
#
#   sh scripts/pc/py4f_stage1.sh --dry|--go STAGE SHA [fresh94|fresh-1211|smoke]       STAGE: rows box fp bank all
# fresh-1211 (read rules addendum A5, 2026-12-12): the ARM half of the set generated for PY4f on 2026-12-11 (228 kept rows,
# fresh-1211/gen-arm.jsonl, pinned by its full sha256 and ids hash from results/modules-1205/py4f-fresh1211-ids.json), in
# sha256('py4f-fresh-1211:'+id) order, 5 chunks, first passes under fp-py4fg-<chunk> (never fresh94's py4ff, whose complete folders
# `pick` would take and skip). Its final half (gen-final.jsonl) has no path in this script: it stays unread for the confirmation.
# The mode is the first argument and nothing else: a DRY (or GO) set in the environment stops the script. `smoke` runs every stage on
# 6 development rows of PY3's bed (PY4e's smoke ids, read already, none of the 94: checked) before a fresh row is used.
# Start gate of a GPU stage (addendum of 2026-12-06, the standing grant, the developer, 2026-12-02: "คุณมีสิทธิในการใช้งาน 2 GPU นี้ได้อิสระเต็มที่โดยทำการถาม advisor ก่อน run ด้วย"):
# the nine-item report posted, then the advisor's go. Resumable as py4e_final.sh: a first-pass chunk with `tir4b exit 0` is skipped
# (its reader retried); a folder that holds neither is never reused, the chunk runs again under the next free name (-r2, -r3, ...).
# A chunk whose pc_firstpass.sh exits non-zero (3: engine_lock.py refused, another engine holds the card; the folder then holds only
# `commit` and `setup`) stops the stage at once: its stall watcher is stopped (it waits for a log that never comes), the exit is 3 for
# a lock refusal (4 otherwise), and the same --go later resumes from the first chunk not generated (2026-12-12: two hangs on `wait`).
# `--chunk cNN` after SET (stage fp only) runs that one chunk, so each chunk can be a queue ticket of its own.
# fresh-1211-final (read rules addendum A10, 2026-12-17): the FINAL half of fresh-1211 (242 kept rows, fresh-1211/gen-final.jsonl,
# pinned by its full sha256 and ids hash from the ids record), for the confirmation of py4fal: only the rows change. Its own set name,
# so that no folder, cache or tag of the arm half is picked, kept or resumed: rows and banks under modules-cpu/py4f/fresh-1211-final,
# box cache box-fresh1211-final.json, first passes under fp-py4fgf-<chunk>. The set fresh-1211 (the arm half) is unchanged.
# fresh-1217 (read rules addendum A11, its kept-rows pin A11a, 2026-12-18): the FRESH SET of AGENTS.md step 5 (258 kept rows,
# fresh-1217/gen.jsonl, no split, pinned by its full sha256 and ids hash from results/modules-1205/py4f-fresh1217-ids.json), 6 chunks
# by A5's chunk rule. Its own set name, so that nothing of fresh-1211's halves is picked, kept, resumed or chained: rows and banks under
# modules-cpu/py4f/fresh-1217, box cache box-fresh1217.json, first passes under fp-pyf17-<chunk> (a tag no earlier set's contains or is
# contained in). The smoke refuses a fresh-1217 id (read from the ids record, never from the gen file). The other sets are unchanged.
[ -n "${DRY+x}${GO+x}" ] && { echo "DRY or GO is set in the environment: unset it; the mode is the first argument (--dry or --go)"; exit 1; }
MODE=${1:-}; STAGE=${2:-}; SHA=${3:-}; SETN=${4:-fresh94}; ONLY=
USAGE="usage: sh py4f_stage1.sh --dry|--go rows|box|fp|bank|all SHA [fresh94|fresh-1211|fresh-1211-final|fresh-1217|smoke [--chunk cNN]]"
if [ -n "${5:-}" ]; then
  [ "$5" = --chunk ] && [ -n "${6:-}" ] && [ -z "${7:-}" ] || { echo "after SET only --chunk cNN: $USAGE"; exit 1; }
  [ $STAGE = fp ] || { echo "--chunk is for the stage fp only: $USAGE"; exit 1; }
  ONLY=$6
fi
case $MODE in --dry|--go) ;; *) echo "$USAGE"; exit 1 ;; esac
case $STAGE in rows|box|fp|bank|all) ;; *) echo "STAGE must be rows, box, fp, bank or all: $USAGE"; exit 1 ;; esac
echo "$SHA" | grep -Eq '^[0-9a-f]{40}$' || { echo "SHA must be the frozen tree's full commit (40 hex): $USAGE"; exit 1; }
case $SETN in fresh94|fresh-1211|fresh-1211-final|fresh-1217|smoke) ;; *) echo "the set must be fresh-1211, fresh94 or smoke (or fresh-1211-final, fresh-1217)"; exit 1 ;; esac

FROZEN=$SHA; SHORT=$(echo $SHA | cut -c1-7)
W=${W:-C:/Users/xenod/mip-work}               # the work folder (pc_firstpass.sh's default); set only by tools/test_py4f_stage1_stop.py
TREE=$W/run-$SHORT
PY4E_TREE=$W/run-d15edc5                      # PY4e final's frozen tree: its ANTILOOP + --code-check is the first pass to match
REPO=${REPO:-/d/Github/mip-research}          # the runner scripts (py4d_fork.py, py4e_followup.py, py4e_final_prep.py, this file)
GPU=1                                         # RTX 5060 Ti; fixed, as the report states
FP_LIVE=12; FP_CTX=393216                     # PY4e final's first-pass config (py4e_final.sh: np 13, -c 393216)
SAMPLES=2
SRV=C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe
GGUF=$W/gguf/qwen35-4b-nvfp4-axion.gguf
MODEL=$W/q4b-hf
READER_ENV=D:/Github/mip-research/.env        # the path only; nothing here reads it
# the pin (read rules addendum A2, 2026-12-06): the source file, its full sha256, the ids hash, the salt and the chunks
SRC=$W/modules-cpu/py2/pilot-gen-arm-02.jsonl
SRC_SHA256=3055ac47010bac771c5309c3a98ffcfaff3ba7ea46bf9caf393deba432692ae6
IDS_SHA16=7c95e535941170e1
SALT=py4f-fresh-1206:
ROWS_SHA16=66e43620966ed24e; C00_SHA16=15bdcb19b73f362a; C01_SHA16=d08008ef63f526ce   # the rows file and its chunks as A2 pinned them
NCHUNK=2   # 2 chunks of 47 rows = 94 answers each, the size of PY4e's chunk (51 q x 2 = 102 answers, about 1.0-1.5 h): a stop loses at most one
CHUNK_PINS="c00=$C00_SHA16 c01=$C01_SHA16"
if [ $SETN = fresh-1211 ]; then
  # the pin of read rules addendum A5 (2026-12-12): the arm half of fresh-1211 (gen-arm.jsonl as py4f_fresh_gen.py gen wrote it, the
  # ids record's full sha256 and ids hash of the 228 kept rows; the manifest's arm_ids_sha16 is the 233 before the drops, not this)
  SRC=$W/modules-cpu/py4f/fresh-1211/gen-arm.jsonl
  SRC_SHA256=dc2d046fa79ee0eecda67e2ad0e43b8ff58839c4bfc900f2590eae24db9682b0
  IDS_SHA16=e6befee9fc2bb653
  SALT=py4f-fresh-1211:
  ROWS_SHA16=dc2d046fa79ee0ee; C00_SHA16=aaaa889e186fe08b; C01_SHA16=09a66e0d699f72b1; C02_SHA16=52a2d67340633123; C03_SHA16=14bf0f62e539e953; C04_SHA16=0234a4475f043e7c
  NCHUNK=5   # 46/45 rows = 90-92 answers a chunk, at most PY4e's 51 q x 2 = 102 (228 / 51 = 4.5, so 5): a stop loses at most one
  CHUNK_PINS="c00=$C00_SHA16 c01=$C01_SHA16 c02=$C02_SHA16 c03=$C03_SHA16 c04=$C04_SHA16"
fi
if [ $SETN = fresh-1211-final ]; then
  # the pin of read rules addendum A10 (2026-12-17): the final half of fresh-1211 (gen-final.jsonl as py4f_fresh_gen.py gen wrote it,
  # the ids record's full sha256 and ids hash of the 242 kept rows; the manifest's final_ids_sha16 is the 247 before the drops, not this)
  SRC=$W/modules-cpu/py4f/fresh-1211/gen-final.jsonl
  SRC_SHA256=7bec5b5f06cfe9d3a135ec151ee8aad35700c36c2021c77402249948991b624d
  IDS_SHA16=6c292f2f7d01f305
  SALT=py4f-fresh-1211:
  ROWS_SHA16=7bec5b5f06cfe9d3; C00_SHA16=ee96763a458c9fbf; C01_SHA16=476345e466eb18a3; C02_SHA16=4fc0a3e940bd7cc0; C03_SHA16=64cfc8b0597f1cdf; C04_SHA16=e92e96a41f2f175b
  NCHUNK=5   # 48/49 rows = 96-98 answers a chunk, at most PY4e's 51 q x 2 = 102 (242 / 51 = 4.7, so 5): a stop loses at most one
  CHUNK_PINS="c00=$C00_SHA16 c01=$C01_SHA16 c02=$C02_SHA16 c03=$C03_SHA16 c04=$C04_SHA16"
fi
if [ $SETN = fresh-1217 ]; then
  # the pin of read rules addendum A11a (2026-12-18): the fresh set fresh-1217 (gen.jsonl as py4f_fresh_gen.py gen --manifest wrote
  # it, the ids record's full sha256 and ids hash of the 258 kept rows; the manifest's pool hash is the 270 before the drops, not this)
  SRC=$W/modules-cpu/py4f/fresh-1217/gen.jsonl
  SRC_SHA256=0e66816b15a8850c83cea8171cb6d4ea77739c7e713695774f0e93b94a170602
  IDS_SHA16=cfa8969df0fcb723
  SALT=py4f-fresh-1217:
  ROWS_SHA16=0e66816b15a8850c; C00_SHA16=6a4c40a7d5c42995; C01_SHA16=c82b1342bb84309f; C02_SHA16=18261e6959aa5cff; C03_SHA16=5a725e14efd8b9cb; C04_SHA16=08af8cce997f9fe0; C05_SHA16=c9ad81907b67e950
  NCHUNK=6   # 43 rows = 86 answers a chunk, at most PY4e's 51 q x 2 = 102 (258 / 51 = 5.06, so 6: A5's chunk rule): a stop loses at most one
  CHUNK_PINS="c00=$C00_SHA16 c01=$C01_SHA16 c02=$C02_SHA16 c03=$C03_SHA16 c04=$C04_SHA16 c05=$C05_SHA16"
fi
export MIP_CUDA_DLL=D:/Github/mip-research/build-cuda/mipmath.dll PYTHONIOENCODING=utf-8
P=$W/modules-cpu/py4f/$SETN; TAGBASE=py4ff
PAIR_HINT=
if [ $SETN = fresh94 ]; then
  ROWS=$W/modules-cpu/py2/rows-py4f-fresh94.jsonl; BOX=$W/modules-cpu/py4f/box-fresh94.json
  CHUNKS="c00 c01"
elif [ $SETN = fresh-1211 ]; then
  ROWS=$P/rows-py4f-fresh1211.jsonl; BOX=$W/modules-cpu/py4f/box-fresh1211.json
  CHUNKS="c00 c01 c02 c03 c04"; TAGBASE=py4fg
  PAIR_HINT=" (the pair by --pair after SET: py4fal as pinned by A5; py4fta only after its own addendum)"
elif [ $SETN = fresh-1211-final ]; then
  ROWS=$P/rows-py4f-fresh1211-final.jsonl; BOX=$W/modules-cpu/py4f/box-fresh1211-final.json
  CHUNKS="c00 c01 c02 c03 c04"; TAGBASE=py4fgf
  PAIR_HINT=" (fresh-1211-final: --live <A10b's live> before the banks, required; py4fal only; the fork tree is A8's 8e0d7d1: A10)"
elif [ $SETN = fresh-1217 ]; then
  ROWS=$P/rows-py4f-fresh1217.jsonl; BOX=$W/modules-cpu/py4f/box-fresh1217.json
  CHUNKS="c00 c01 c02 c03 c04 c05"; TAGBASE=pyf17
  PAIR_HINT=" (fresh-1217: --live <A11b's live> before the banks, required; py4fal only; the fork tree is A8's 8e0d7d1: A11)"
else
  ROWS=$P/rows-smoke.jsonl; BOX=$W/modules-cpu/py4/box.json     # PY3's bed: its box records exist
  CHUNKS="smoke"
  SMOKE_IDS="py2gen-58 py2gen-111 py2gen-7 cruxeval-sample_128 py2gen-388 py2gen-345"   # PY4e final's smoke ids (development rows)
fi
FP_CHUNKS=$CHUNKS
if [ -n "$ONLY" ]; then
  case " $CHUNKS " in *" $ONLY "*) FP_CHUNKS=$ONLY ;; *) echo "--chunk $ONLY is not one of this set's chunks ($CHUNKS)"; exit 1 ;; esac
fi
chunk_rows() { [ $SETN = smoke ] && echo $ROWS || echo ${ROWS%.jsonl}-$1.jsonl; }
FLAGS_OF() { python -c "import importlib.util as u,sys; s=u.spec_from_file_location('s',sys.argv[1]); m=u.module_from_spec(s); s.loader.exec_module(m); print(getattr(m,sys.argv[2]))" $1/scripts/colab/smoke_l4.py $2; }

# ---- checks, both modes -------------------------------------------------------------------------------------------------------------
[ "$(git -C $TREE rev-parse HEAD 2>/dev/null)" = $FROZEN ] || { echo "the tree $TREE is not at $FROZEN (PY4f's frozen tree: a clean checkout of the stamped commit)"; exit 1; }
git -C $TREE diff --quiet HEAD || { echo "the frozen tree has changes"; exit 1; }
python -c "import json,sys; d=json.load(open(sys.argv[1])); s=(d.get('modules') or {}).get('code-check-ban-read-antiloop') or {}; sys.exit(0 if s.get('status')=='pass' else 1)" \
  $REPO/results/modules-1201/q3-stamp-$SHORT.json || { echo "no stamp with a passed code-check-ban-read-antiloop set"; exit 1; }
git -C $REPO merge-base --is-ancestor 9eb45a9 HEAD || { echo "the runner repo lacks the connect retry (9eb45a9)"; exit 1; }
git -C $REPO diff --quiet HEAD -- scripts/pc/py4d_fork.py scripts/pc/py4e_followup.py scripts/pc/py4e_final_prep.py scripts/pc/py4f_stage1.sh \
  || { echo "uncommitted runner scripts in $REPO"; exit 1; }
for X in $SRV $GGUF $MIP_CUDA_DLL $READER_ENV $MODEL/tokenizer.json $SRC; do [ -e "$X" ] || { echo "missing $X"; exit 1; }; done   # existence only
REF_FLAGS="$(FLAGS_OF $TREE ANTILOOP) --code-check"
python -c "import sys; a=sys.argv[1].split(); b=sys.argv[2].split(); b.remove('--code-ban-read'); sys.exit(0 if sorted(a)==sorted(b) else 1)" \
  "$REF_FLAGS" "$(FLAGS_OF $TREE PY4F_AL)" || { echo "ANTILOOP + --code-check is not PY4F_AL less --code-ban-read in the frozen tree"; exit 1; }
python -c "import sys; sys.exit(0 if sorted(sys.argv[1].split())==sorted(sys.argv[2].split()) else 1)" \
  "$REF_FLAGS" "$(FLAGS_OF $PY4E_TREE ANTILOOP) --code-check" || { echo "the first pass's flags are not PY4e final's (run-d15edc5's ANTILOOP + --code-check)"; exit 1; }
if [ $SETN = smoke ]; then
  python -c "import json,sys; ids={json.loads(l)['id'] for l in open(sys.argv[1],encoding='utf-8') if l.strip()}; sys.exit(1 if ids & set(sys.argv[2:]) else 0)" \
    $SRC $SMOKE_IDS || { echo "a smoke id is one of the 94 fresh rows"; exit 1; }
  F1211=$W/modules-cpu/py4f/fresh-1211/gen-arm.jsonl
  [ -f $F1211 ] && { python -c "import json,sys; ids={json.loads(l)['id'] for l in open(sys.argv[1],encoding='utf-8') if l.strip()}; sys.exit(1 if ids & set(sys.argv[2:]) else 0)" \
    $F1211 $SMOKE_IDS || { echo "a smoke id is one of fresh-1211's arm rows"; exit 1; }; }
  # A11 runner_changes_owed: never a fresh-1217 id (its kept and dropped ids from the committed ids record and its stem; the gen file
  # is not opened)
  python -c "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); ids=set(d['files']['gen.jsonl']['ids_in_order'])|{x if isinstance(x,str) else x.get('id') for x in d.get('dropped_ids') or ()}; s=sys.argv[2:]; sys.exit(1 if ids & set(s) or any(i.startswith('pyf17gen-') for i in s) else 0)" \
    $REPO/results/modules-1205/py4f-fresh1217-ids.json $SMOKE_IDS || { echo "a smoke id is one of fresh-1217's ids"; exit 1; }
fi
DRYRUN=0; [ $MODE = --dry ] && DRYRUN=1
say() { echo "$*"; }
[ $DRYRUN = 0 ] && mkdir -p $P

pick() {  # $1 base path, $2 completeness test function: base, base-r2, ... (a complete one is returned as is)
  n=1; d=$1
  while [ -e $d ]; do $2 $d && { echo "$d"; return; }; n=$((n + 1)); d=$1-r$n; done
  echo "$d"
}
fp_done() { grep -q "^tir4b exit 0" $1/antiloop.log 2>/dev/null; }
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
  if [ $SETN != smoke ]; then
    C="python $REPO/scripts/pc/py4e_final_prep.py rows-pinned --source $SRC --sha256 $SRC_SHA256 --salt $SALT --chunks $NCHUNK --ids-sha16 $IDS_SHA16 --out $ROWS"
  else
    C="python $REPO/scripts/pc/py4e_final_prep.py smoke-rows --rows $W/modules-cpu/py2/bed-py3.jsonl --ids $SMOKE_IDS --out $ROWS"
  fi
  if [ $DRYRUN = 1 ]; then say "rows: $C"; [ -f $ROWS ] && say "  $ROWS exists ($(wc -l < $ROWS) rows)"; return 0; fi
  if [ -f $ROWS ]; then
    # a rows file already written is kept only when it and its chunk files are byte for byte the pinned ones (addendum A2's, or
    # A5's, file_sha256_16: the ids, their order and the chunk cut all checked)
    if [ $SETN != smoke ]; then
      for X in "$ROWS=$ROWS_SHA16" $(for c in $CHUNK_PINS; do echo "${ROWS%.jsonl}-${c%%=*}.jsonl=${c#*=}"; done); do
        set -- "${X%=*}" "${X##*=}"   # 'file=sha16' (a path holds ':', never '=')
        [ "$(sha256sum $1 2>/dev/null | cut -c1-16)" = $2 ] || { say "rows: $1 is not the pinned file (sha16 $2): stop"; return 4; }
      done
    fi
    say "rows: $ROWS exists, kept"; return 0
  fi
  $C
}

st_box() {
  C="python $REPO/scripts/pc/py4e_final_prep.py box --rows $ROWS --cache $BOX --tree $TREE"
  if [ $DRYRUN = 1 ]; then say "box (CPU, the AppContainer box, counts only): $C"; return 0; fi
  (cd $TREE && PYTHONPATH=$TREE $C)
}

stop_watch() {  # $1 the watcher's pid: it and its children (the `sleep` of its poll), so nothing is left running
  kids=$(ps -ef | awk -v p=$1 '$3 == p { print $2 }')
  kill $1 2>/dev/null; [ -n "$kids" ] && kill $kids 2>/dev/null; wait $1 2>/dev/null
}

st_fp() {
  for c in $FP_CHUNKS; do
    D=$(pick $W/bed4/fp-$TAGBASE-$c fp_done); T=$(basename $D | sed 's/^fp-//'); R=$(chunk_rows $c)
    if fp_done $D; then
      [ $DRYRUN = 1 ] && { say "fp $c: $D generated, skipped (reader checked at --go)"; continue; }
      say "fp $c: $D generated, skipped"; fp_reader $D $R || return 4; continue
    fi
    C="cd $TREE && REPO=$TREE W=$W ARM=antiloop GPU=$GPU LIVE=$FP_LIVE CTX=$FP_CTX SAMPLES=$SAMPLES READER_ENV=$READER_ENV sh scripts/pc/pc_firstpass.sh $R $T --code-check"
    if [ $DRYRUN = 1 ]; then
      say "fp $c -> $D ($([ -e $D ] && echo 'EXISTS: would not be reused' || echo 'new folder')): $C"
      [ -f $R ] && say "  rows $(wc -l < $R) x $SAMPLES seeds = $(( $(wc -l < $R) * SAMPLES )) answers" || say "  rows file not written yet (stage rows)"
      say "  watcher: sh scripts/pc/stall_kill.sh $D antiloop (in $TREE)"
      continue
    fi
    (cd $TREE && exec sh scripts/pc/stall_kill.sh $D antiloop > $W/modules-cpu/py4f/watch-$T.log 2>&1) &
    WP=$!   # the watcher itself (exec): stop_watch reaches it and its poll's sleep
    say "fp $c start $(date +%T) -> $D"
    (cd $TREE && REPO=$TREE W=$W ARM=antiloop GPU=$GPU LIVE=$FP_LIVE CTX=$FP_CTX SAMPLES=$SAMPLES READER_ENV=$READER_ENV \
      sh scripts/pc/pc_firstpass.sh $R $T --code-check > $W/modules-cpu/py4f/$T.log 2>&1)
    RC=$?
    if [ $RC != 0 ] || ! grep -q "^tir4b exit" $D/antiloop.log 2>/dev/null; then   # no tir4b line: the watcher would wait for ever
      stop_watch $WP
      [ $RC = 3 ] && { say "fp $c: pc_firstpass exit 3, the engine lock was refused (another engine holds GPU $GPU; $D holds no run): stop; the same --go resumes from $c"; return 3; }
      say "fp $c: pc_firstpass exit $RC with no tir4b exit line in $D/antiloop.log (see $W/modules-cpu/py4f/$T.log): stop; the same --go resumes from $c"; return 4
    fi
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
  C4="sh $REPO/scripts/pc/py4f_fork.sh --dry|--go $FROZEN $SETN $P/bank-room.jsonl $P/bank-right.jsonl$PAIR_HINT"
  if [ $DRYRUN = 1 ]; then say "bank ($N of $NC chunks complete): $C1"; say "  $C2"; say "  $C3"; say "  then the bank addendum, then: $C4"; return 0; fi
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
  say "bank: room $NR forks, right $NS forks; next: the bank addendum (counts only), then $C4"
  if [ $SETN = smoke ]; then
    [ $((NR + NS)) -gt 0 ] || { say "smoke: both banks empty, the fork stage would not be exercised: the smoke fails"; return 4; }
    [ $NR -gt 0 ] && [ $NS -gt 0 ] || say "smoke: one bank is empty (room $NR, right $NS): its fork is not exercised; say so in the smoke's read"
  fi
}

say "PY4f stage 1, $MODE $STAGE $SETN; tree $TREE ($SHORT); runner $(git -C $REPO rev-parse --short HEAD); GPU $GPU (RTX 5060 Ti)"
say "reference first pass flags (ANTILOOP + --code-check, = PY4e final's, = PY4F_AL less --code-ban-read): $REF_FLAGS"
case $STAGE in
  all) for s in rows box fp bank; do st_$s || { RC=$?; say "stage $s failed: stop"; [ $RC = 3 ] && exit 3; exit 4; }; done ;;
  *) st_$STAGE || exit $? ;;
esac
say "PY4F STAGE1 $STAGE $SETN $MODE END"
