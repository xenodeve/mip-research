#!/bin/bash
# replicate-pair.sh: one PC-layer paired result rerun on LANTA (AGENTS.md, "The cycle with LANTA": PC results are replicated on LANTA to
# confirm the trend; results/lanta/replication-2026-12-16/README.md). The reference arm, then the arm, both fresh, one after the other on
# ONE llama-server on the job's one card, through the frozen tree's own first-pass entry (tools/igc/tir4b.py run), as the PC's
# scripts/pc/pc_firstpass.sh runs it, ported: no /proc/<pid>/winpid, no engine_lock.py (a Slurm job owns its card), no nvidia-smi -i 1, no
# C:/ path, the card left as Slurm set it, no API reader (its key stays on the PC: the folder ends READER-PENDING; the PC side is
# scripts/lanta/finish-pair-on-pc.sh).
#   bash replicate-pair.sh --dry|--go SPEC
#   SPEC  an arm spec, scripts/lanta/replicate/specs/<id>.env (rows, seeds, samples, the flags of each arm copied from the PC run's setup
#         files, the signals, the tree's full SHA, the read window and the PC's pairs; each value's source is written in the spec)
#   --dry checks everything below and prints the commands; it starts nothing and writes nothing (no Python: it may run on the frontend)
#   --go  runs them (inside a Slurm job: scripts/lanta/replicate-pair.sbatch)
# Checked before anything runs: the spec complete; the tree ($W/run-<7>, made by `setup.sh tree SHA`) at the spec's SHA and clean; each
# arm's flags equal to the tree's own scripts/colab/smoke_l4.py (PILOT_RECORD_ONLY minus --exact-score, plus ANTILOOP_ACTS for the arm),
# read as text; the rows ($W/<REP_ROWS>) and each companion beside them (register.json: the rows name it by a relative path) at the
# spec's line count and sha256 prefix; the server, the weights and the tokenizer folder present.
# SMOKE=1: one row (--limit 1), one seed (--samples 1), both arms, its own folder ($RUNS/rep-<id>-smoke-<job>): it shows the tree speaks to
# LANTA's server, the signals arrive (counted from the records) and no request was refused (scripts/lanta/replicate_check.py).
# Environment (the sbatch sets them; tests set them too): W REPO SRV GGUF TOKDIR RUNS (lanta-env.sh, each overridable by LANTA_*),
# RP_TREE (default $W/run-<7>), RP_RUN (the run folder), RP_GPU (the card: Slurm's CUDA_VISIBLE_DEVICES), RP_PORT, RP_MIP_PORT,
# RP_HEALTH_TRIES (the server's start wait in 2 s tries, default 300), RP_PY (python), SLURM_JOB_ID.
# Resubmit into the same run folder: an arm whose log ends `tir4b exit 0` is kept, its files untouched. An arm that started and did not
# finish is refused (exit 5: move it aside, as the PC runner run-tlmiss.sh), unless RP_RESUME=1 (the sbatch's REP_RESUME=1): then an arm
# stopped by a TERM (the folder's TERM file, or a last exit line 143 / 3, or none) goes on with the tree's own `tir4b run --resume`: the
# answers in records.json and ids.jsonl are kept and only the missing (id, sample) run, with the same seeds. Before it starts, the
# arm's folder is copied whole and its log and stall log moved under $RUN/attempts/<arm>-<ts>/ (nothing is deleted); the earlier `setup`
# is kept as setup-earlier-<ts>; afterwards replicate_resume.py puts the kept answers' signal lines back into signals.jsonl (tir4b writes
# this session's only). Still refused with RP_RESUME=1: a LIVELOCK stop (stall-<arm>.log; a KV-pool livelock is a finding, read before
# any rerun), a crash (another exit with no TERM file), a tree whose tir4b has no --resume. SIGTERM (the sbatch's lead signal,
# forwarded): the arm and the server are stopped, TERM is written, the arm's log gets its exit line (tir4b's cut handler has written its
# finished answers); the check still runs and says FAIL.
# RP_TREE_SHA (the sbatch's REP_TREE_SHA): the written fallback, off unless set: both arms at one other tree (a current commit) in place of
# the spec's REP_TREE, when the smoke showed the round's client tree does not speak to LANTA's server; the flags are checked against that
# tree's smoke_l4.py as before and `setup` says "fallback". Set by a person after the smoke, never by this script.
# MathBackend: MIP_EXPR_DEVICE unset, so Fraction (the PC ran MIP_EXPR_DEVICE=cuda; the frozen trees' CUDA path opens a Windows DLL).
# The engine-repeat A/A (results/lanta/replication-2026-12-16/README.md, "Engine repeat"; PB-48), three spec keys, each optional:
#   REP_AA=1          an A/A spec: copies of one arm, read on the token ids (scripts/lanta/aa_compare.py), so no REP_REF, REP_WINDOW or
#                     PC read is asked; the folder ends AA-DONE, not READER-PENDING; a stopped copy is never resumed (a resumed copy has
#                     another cache history and other slot mates): move it aside and run it whole; on one server (REP_FRESH_SERVER=0)
#                     a copy is never run beside a finished one either (alone on a new server it would be the fresh-server condition).
#   arm copies        an arm name <kind>_<suffix> (control_a, control_b) is a copy of <kind>: its flags are checked against <kind>'s set
#                     and it runs in its own folder; an arm name is a shell name (REP_FLAGS_<arm>) and appears once. A paired spec uses
#                     the same form for two arms of one kind that differ by an extra (A10: antiloop_ref, antiloop_oracle; REP_EXTRA_<arm>).
#   REP_NP            the server's -np (default REP_LIVE + 1, as pc_firstpass.sh); never below REP_LIVE (a slot for every answer in flight).
#   REP_FRESH_SERVER=1  a new llama-server for each arm, the last one stopped and waited for first (default 0: one server for every arm).
# Two keys for a PC run that was not a plain first pass (A10, MIP-Search SE3: run-se3check.sh), each optional, each checked:
#   REP_EXACT_SCORE=1   the PC run kept --exact-score (NOEXACT unset): the arm's flags are checked against PILOT_RECORD_ONLY whole, not
#                       stripped of it (default: stripped, NOEXACT=1, as A4 and A29). --exact-score adds a record field; the rule's
#                       `right` and the decoding do not change (tir4b's help, T14).
#   REP_EXTRA_<arm>     the PC setup's `extra:` field for that arm (pc_firstpass.sh's arguments after the tag), put after the arm's
#                       flags. A path in it is written {W}/<relative> (the PC's C:/Users/xenod/mip-work is $W here) and must be listed in
#                       REP_DATA='<relative>=<sha256 prefix 16> ...', checked like the rows; any other path is refused.
set -u
MODE=${1:-}; SPEC=${2:-}
case $MODE in --dry|--go) ;; *) echo "usage: bash replicate-pair.sh --dry|--go SPEC"; exit 2 ;; esac
[ -f "$SPEC" ] || { echo "no spec $SPEC"; exit 2; }
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/lanta-env.sh"
fail() { echo "replicate-pair: $*"; exit 3; }
. "$SPEC"
AA=${REP_AA:-0}
case $AA in 0) NEED='REP_REF REP_WINDOW REP_PC_RULE REP_PC_READER' ;; 1) NEED= ;; *) fail "REP_AA must be 0 or 1 (got '$AA')" ;; esac
for v in REP_ID REP_TREE REP_ROWS REP_ROWS_LINES REP_ROWS_SHA16 REP_SAMPLES REP_SEED REP_LIVE REP_CTX REP_ARMS $NEED; do
  [ -n "${!v:-}" ] || fail "the spec has no $v"
done
SEEN=" "
for a in $REP_ARMS; do
  case $a in ''|[0-9]*|*[!A-Za-z0-9_]*) fail "arm name '$a': a shell name is needed (letters, digits, _), as REP_FLAGS_<arm>" ;; esac
  case $SEEN in *" $a "*) fail "arm $a appears twice in REP_ARMS: each copy needs a folder of its own (control_a control_b)" ;; esac
  SEEN="$SEEN$a "
  V=REP_FLAGS_$a; [ -n "${!V:-}" ] || fail "the spec has no REP_FLAGS_$a"
done
case ${REP_LIVE} in *[!0-9]*) fail "REP_LIVE must be a number" ;; esac
NP=${REP_NP:-$((REP_LIVE + 1))}
case $NP in ''|*[!0-9]*) fail "REP_NP must be a number (got '$NP')" ;; esac
[ "$NP" -ge "$REP_LIVE" ] && [ "$NP" -ge 1 ] || fail "REP_NP $NP is below REP_LIVE $REP_LIVE: every answer in flight needs a slot"
FRESH=${REP_FRESH_SERVER:-0}
case $FRESH in 0) SRVMODE='one server for every arm' ;; 1) SRVMODE='a fresh server per arm' ;; *) fail "REP_FRESH_SERVER must be 0 or 1" ;; esac
EXACT=${REP_EXACT_SCORE:-0}
case $EXACT in 0|1) ;; *) fail "REP_EXACT_SCORE must be 0 or 1 (got '$EXACT')" ;; esac
for v in $(compgen -v REP_EXTRA_); do
  case " $REP_ARMS " in *" ${v#REP_EXTRA_} "*) ;; *) fail "$v: no arm ${v#REP_EXTRA_} in REP_ARMS" ;; esac
done
KIND=; [ "$AA" = 1 ] && KIND='A/A (copies read on the token ids, scripts/lanta/aa_compare.py)'
PY=${RP_PY:-python}
SHA=$REP_TREE; FALLBACK=
if [ -n "${RP_TREE_SHA:-}" ]; then
  case $RP_TREE_SHA in *[!0-9a-f]*) fail "RP_TREE_SHA must be a full 40-hex commit" ;; esac
  [ ${#RP_TREE_SHA} = 40 ] || fail "RP_TREE_SHA must be a full 40-hex commit"
  SHA=$RP_TREE_SHA; FALLBACK="fallback: both arms at one current tree $SHA, not the round's $REP_TREE (set by RP_TREE_SHA after the smoke)"
fi
TREE=${RP_TREE:-$W/run-${SHA:0:7}}
JOB=${SLURM_JOB_ID:-nojob}
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then SAMPLES=1; LIMIT="--limit 1"; N=1; RUN=${RP_RUN:-$RUNS/rep-$REP_ID-smoke-$JOB}
else SAMPLES=$REP_SAMPLES; LIMIT=; N=$((REP_ROWS_LINES * REP_SAMPLES)); RUN=${RP_RUN:-$RUNS/rep-$REP_ID}; fi
ROWS=$W/$REP_ROWS
GPU=${RP_GPU:-${CUDA_VISIBLE_DEVICES:-}}; PORT=${RP_PORT:-}; MIP_PORT=${RP_MIP_PORT:-}
[ -n "$PORT" ] && [ -n "$MIP_PORT" ] || fail "RP_PORT and RP_MIP_PORT must be set (the sbatch sets them from the job id)"

# ---- the tree: at the spec's SHA, clean, and its own flag sets equal to the spec's --------------------------------------------------
[ -d "$TREE" ] || fail "missing tree $TREE (make it: bash \$REPO/scripts/lanta/setup.sh tree $SHA)"
[ "$(git -C "$TREE" rev-parse HEAD 2>/dev/null)" = "$SHA" ] || fail "the tree $TREE is not at $SHA"
git -C "$TREE" diff --quiet HEAD && [ -z "$(git -C "$TREE" status --porcelain)" ] || fail "the tree $TREE is not clean"
SL=$TREE/scripts/colab/smoke_l4.py
REC=$(sed -n "s/^PILOT_RECORD_ONLY = '\(.*\)'\$/\1/p" "$SL" | tr -d '\r')
[ "$EXACT" = 1 ] || REC=$(printf '%s' "$REC" | sed 's/ *--exact-score//')   # NOEXACT=1 (pc_firstpass.sh's sed) unless the spec keeps it
ACTS=$(sed -n "s/^ANTILOOP_ACTS = '\(.*\)'\$/\1/p" "$SL" | tr -d '\r')
[ -n "$REC" ] && [ -n "$ACTS" ] || fail "cannot read PILOT_RECORD_ONLY / ANTILOOP_ACTS in $SL"
for a in $REP_ARMS; do
  V=REP_FLAGS_$a
  case ${a%%_*} in control) WANT=$REC ;; antiloop) WANT="$REC $ACTS" ;; *) fail "arm $a: only control and antiloop are built (smoke_l4 sets; a copy is <kind>_<suffix>)" ;; esac
  [ "${!V}" = "$WANT" ] || fail "arm $a: the spec's flags are not the tree's own (spec '${!V}', tree '$WANT')"
done
# ---- the rows and their companions: the line count and sha256 prefix (never printed) --------------------------------------------------
[ -s "$ROWS" ] || fail "missing rows $ROWS"
GOT="$(wc -l < "$ROWS") $(sha256sum "$ROWS" | cut -c1-16)"
[ "$GOT" = "$REP_ROWS_LINES $REP_ROWS_SHA16" ] || fail "the rows $ROWS are not the spec's ($GOT, spec $REP_ROWS_LINES $REP_ROWS_SHA16)"
for c in ${REP_COMPANIONS:-}; do
  f=$(dirname "$ROWS")/${c%%=*}
  [ -s "$f" ] || fail "missing ${c%%=*} beside the rows ($f)"
  [ "$(sha256sum "$f" | cut -c1-16)" = "${c##*=}" ] || fail "${c%%=*} is not the spec's (sha256 prefix ${c##*=})"
done
for x in "$SRV" "$GGUF" "$TOKDIR"; do [ -e "$x" ] || fail "missing $x"; done
# ---- the data files an arm's extra names ({W}/<relative>, each in REP_DATA with its sha256 prefix; never printed) -----------------------
DATA_OK=" "
for d in ${REP_DATA:-}; do
  f=$W/${d%%=*}
  [ -s "$f" ] || fail "missing ${d%%=*} under the work folder ($f)"
  [ "$(sha256sum "$f" | cut -c1-16)" = "${d##*=}" ] || fail "${d%%=*} is not the spec's (sha256 prefix ${d##*=})"
  DATA_OK="$DATA_OK${d%%=*} "
done
for a in $REP_ARMS; do
  X=REP_EXTRA_$a
  for t in ${!X:-}; do
    case $t in
      '{W}/'*) case $DATA_OK in *" ${t#\{W\}/} "*) ;; *) fail "arm $a: $t is not in REP_DATA (a data file is checked by its sha256 prefix)" ;; esac ;;
      */*|*\\*) fail "arm $a: the path $t is not under {W} (write it {W}/<relative>, the file listed in REP_DATA)" ;;
    esac
  done
done

# ---- the commands ---------------------------------------------------------------------------------------------------------------------
SIGENV=; [ -n "${REP_SIGNALS:-}" ] && SIGENV="MIP_CHANNEL_SIGNALS=$REP_SIGNALS MIP_CHANNEL_TOKPROB_K=${REP_TOKPROB_K:-64}"
SRVARGS="-m $GGUF -ngl 999 -c $REP_CTX -np $NP -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui"
RESUME=
tir_args() {   # the arm's tir4b command line, as pc_firstpass.sh writes it (plus --limit for the smoke, --resume for an arm that goes on)
  local V=REP_FLAGS_$1 X=REP_EXTRA_$1 R= E
  case " $RESUME " in *" $1 "*) R=--resume ;; esac
  E=${!X:-}; E=${E//\{W\}/$W}
  echo "tools/igc/tir4b.py run --model $TOKDIR --server http://127.0.0.1:$PORT --rows $ROWS --samples $SAMPLES --seed $REP_SEED --ids --live $REP_LIVE --out $RUN/$1 ${!V}${E:+ $E} --channel-port $MIP_PORT $LIMIT $R"
}
if [ $MODE = --dry ]; then
  [ -n "$FALLBACK" ] && echo "$FALLBACK"
  echo "spec $REP_ID ($SPEC): tree $TREE at ${SHA:0:7}, rows $REP_ROWS ($REP_ROWS_LINES lines), smoke $SMOKE, $N answers per arm"
  echo "server: -np $NP, live $REP_LIVE, $SRVMODE${KIND:+; $KIND}"
  [ -n "${REP_DATA:-}" ] && for d in $REP_DATA; do echo "data ${d%%=*} (sha256 prefix checked)"; done
  echo "server: CUDA_VISIBLE_DEVICES=${GPU:-<as Slurm sets it>} MIP_CHANNEL=127.0.0.1:$MIP_PORT $SIGENV $SRV $SRVARGS"
  for a in $REP_ARMS; do echo "arm $a: (cd $TREE && PYTHONPATH=$TREE $SIGENV $PY $(tir_args $a))"; done
  echo "run folder $RUN (not made by --dry)"
  echo "DRY OK"
  exit 0
fi

# ---- --go ------------------------------------------------------------------------------------------------------------------------------
case $GPU in ''|*,*) fail "the card is '$GPU': one GPU expected" ;; esac
mkdir -p "$RUN" && chmod 700 "$RUN"
TODO=
for a in $REP_ARMS; do
  if [ -f "$RUN/$a.log" ] && [ "$(grep '^tir4b exit' "$RUN/$a.log" | tail -n 1)" = 'tir4b exit 0' ]; then echo "arm $a already finished: kept"; continue; fi
  if [ -e "$RUN/$a" ] || [ -e "$RUN/$a.log" ]; then
    LAST=$(grep '^tir4b exit' "$RUN/$a.log" 2>/dev/null | tail -n 1)
    [ "$AA" = 1 ] && { echo "arm $a in $RUN started and did not finish (${LAST:-no exit line}): an A/A copy is never resumed (another cache history, other slot mates): move it aside ($RUN/$a, $RUN/$a.log) and run it whole"; exit 5; }
    [ "${RP_RESUME:-0}" = 1 ] || { echo "arm $a in $RUN started and did not finish (${LAST:-no exit line}): move it aside first ($RUN/$a, $RUN/$a.log), or resubmit with REP_RESUME=1 to go on from its finished answers"; exit 5; }
    grep -qs LIVELOCK "$RUN/stall-$a.log" && { echo "arm $a: stopped by the stall watcher (LIVELOCK in stall-$a.log): a KV-pool livelock is a finding, read before any rerun; not resumed (move it aside by hand)"; exit 5; }
    case $LAST in ''|'tir4b exit 143'|'tir4b exit 3') ;;
      *) [ -f "$RUN/TERM" ] || { echo "arm $a ended '$LAST' with no TERM: a crash is read first; not resumed (move it aside by hand)"; exit 5; } ;;
    esac
    grep -q "add_argument('--resume'" "$TREE/tools/igc/tir4b.py" || { echo "arm $a: the tree's tir4b has no --resume; not resumed (move it aside by hand)"; exit 5; }
    RESUME="$RESUME $a"
  fi
  TODO="$TODO $a"
done
KEPT=; for a in $REP_ARMS; do case " $TODO " in *" $a "*) ;; *) KEPT="$KEPT $a" ;; esac; done
if [ "$AA" = 1 ] && [ "$FRESH" = 0 ] && [ -n "$TODO" ] && [ -n "$KEPT" ]; then
  echo "A/A on one server:$KEPT finished,$TODO to run: run alone on a new server that copy would be the fresh-server condition, not this spec's; move the whole run folder aside ($RUN) and run every copy again"
  exit 5
fi
TS=$(date +%Y%m%dT%H%M%S)
for a in $RESUME; do   # the earlier attempt archived whole before tir4b --resume rewrites records.json: copied, the logs moved, nothing deleted
  A=$RUN/attempts/$a-$TS
  mkdir -p "$A"
  [ -d "$RUN/$a" ] && cp -pR "$RUN/$a" "$A/"
  for f in "$a.log" "stall-$a.log"; do [ -f "$RUN/$f" ] && mv "$RUN/$f" "$A/$f"; done
  K=$($PY -c "import json,sys; print(len(json.load(open(sys.argv[1], encoding='utf-8'))))" "$RUN/$a/records.json" 2>/dev/null || echo 0)
  echo "arm $a resumes: $K answers kept, the earlier attempt under $A"
done
[ -f "$RUN/setup" ] && mv "$RUN/setup" "$RUN/setup-earlier-$TS"   # an earlier job's setup (its job id, node, time) kept
# a TERM left by an earlier stopped job: kept under another name, so this run's READER-PENDING is not blocked by it
[ -n "$TODO" ] && [ -f "$RUN/TERM" ] && mv "$RUN/TERM" "$RUN/TERM-earlier-$(date +%Y%m%dT%H%M%S)"
SRV_SHA=$(sha256sum "$SRV" | cut -d' ' -f1)
{
  echo "env $ENV_LABEL; replication of $REP_ID (${REP_NAME:-}) against ${REP_PC_LABEL:-the PC layer} (${REP_PC_RECORD:-})"
  echo "job $JOB on $(hostname), partition ${SLURM_JOB_PARTITION:-?}, $(date -Is); smoke $SMOKE"
  echo "gpu CUDA_VISIBLE_DEVICES=$GPU; $(nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader 2>&1 | head -n 1)"
  echo "server $SRV sha256 $SRV_SHA ($("$SRV" --version 2>&1 | tr '\n' ' ' | cut -c1-200)); PC: ${REP_PC_SERVER:-?}"
  echo "server flags: $SRVARGS; MIP_CHANNEL 127.0.0.1:$MIP_PORT; $SIGENV"
  echo "gguf $GGUF sha256 $(sha256sum "$GGUF" | cut -c1-16)"
  echo "tree $SHA ($TREE, clean)${FALLBACK:+; $FALLBACK}"
  echo "runner $REPO $(git -C "$REPO" rev-parse HEAD 2>/dev/null)"
  echo "rows $REP_ROWS ${GOT% *} lines sha256 ${GOT#* }"   # measured here (finish-pair-on-pc.sh checks the PC's rows against it)
  echo "companions ${REP_COMPANIONS:-none} (sha256 prefixes checked)"
  for a in $REP_ARMS; do V=REP_FLAGS_$a; X=REP_EXTRA_$a; echo "arm $a: ${!V}${!X:+; extra: ${!X}}"; done
  [ -n "${REP_DATA:-}" ] && echo "data ${REP_DATA} (sha256 prefixes checked; {W} = $W)"
  [ "$EXACT" = 1 ] && echo "--exact-score kept (REP_EXACT_SCORE=1, as the PC run)"
  echo "samples $SAMPLES seed $REP_SEED live $REP_LIVE np $NP -c $REP_CTX ${LIMIT:+limit 1}; answers per arm $N; $SRVMODE"
  [ -n "$KIND" ] && echo "$KIND"
  echo "MathBackend: Fraction (MIP_EXPR_DEVICE unset; the PC ran cuda); reader: none here (READER-PENDING, the PC runs it)"
  echo "python $($PY -V 2>&1)"
  [ -n "$RESUME" ] && echo "resumed:$RESUME (tir4b --resume from the finished answers; the earlier attempts under attempts/, setup-earlier-*)"
} > "$RUN/setup" 2>&1
SP=; AP=; WP=; STOP=0
stop_all() { STOP=1; date +%FT%T > "$RUN/TERM"; [ -n "$AP" ] && kill "$AP" 2>/dev/null; [ -n "$SP" ] && kill "$SP" 2>/dev/null; }
trap stop_all TERM INT
start_server() {   # one llama-server on the job's card; its log appended to llama.log (a fresh server per arm: one start line each)
  echo "server start $(date +%T)${1:+ for arm $1}" >> "$RUN/llama.log"
  # shellcheck disable=SC2086
  env CUDA_VISIBLE_DEVICES=$GPU MIP_CHANNEL=127.0.0.1:$MIP_PORT $SIGENV "$SRV" $SRVARGS >> "$RUN/llama.log" 2>&1 &
  SP=$!
  for i in $(seq 1 "${RP_HEALTH_TRIES:-300}"); do curl -s -m 2 "http://127.0.0.1:$PORT/health" | grep -q ok && break; [ $STOP = 1 ] && break; sleep 2; done
  curl -s -m 2 "http://127.0.0.1:$PORT/health" | grep -q ok || { kill "$SP" 2>/dev/null; wait "$SP" 2>/dev/null; fail "the server did not start (log $RUN/llama.log)"; }
}
stop_server() {   # stopped and waited for, so the next start's health check cannot be answered by the old server
  [ -n "$SP" ] || return 0
  kill "$SP" 2>/dev/null; wait "$SP" 2>/dev/null; SP=
  for i in $(seq 1 30); do curl -s -m 1 "http://127.0.0.1:$PORT/health" >/dev/null 2>&1 || break; sleep 1; done
}
if [ -n "$TODO" ]; then
  [ "$FRESH" = 1 ] || start_server
  for a in $TODO; do
    [ $STOP = 1 ] && { echo "SIGTERM: arm $a not started"; break; }
    [ "$FRESH" = 1 ] && start_server "$a"
    echo "arm $a start $(date +%T)"
    PROC='tir4b.py run' STALL=${REP_STALL:-2700} sh "$REPO/scripts/pc/stall_kill.sh" "$RUN" "$a" > "$RUN/stall-$a.log" 2>&1 &
    WP=$!
    # shellcheck disable=SC2046,SC2086
    (cd "$TREE" && exec env -u MIP_EXPR_DEVICE PYTHONPATH="$TREE" PYTHONIOENCODING=utf-8 $SIGENV $PY $(tir_args $a)) > "$RUN/$a.log" 2>&1 &
    AP=$!
    wait $AP; RC=$?
    while kill -0 $AP 2>/dev/null; do wait $AP; RC=$?; done   # a trapped TERM ended the wait, not the arm
    AP=
    echo "tir4b exit $RC" >> "$RUN/$a.log"
    case " $RESUME " in *" $a "*) [ $RC = 0 ] && $PY "$REPO/scripts/lanta/replicate_resume.py" "$RUN" "$a" ;; esac
    kill $WP 2>/dev/null; wait $WP 2>/dev/null; WP=
    [ "$FRESH" = 1 ] && stop_server
    echo "arm $a end $(date +%T): tir4b exit $RC"
    [ $RC = 0 ] || break
  done
  stop_server
fi
trap - TERM INT
$PY "$REPO/scripts/lanta/replicate_check.py" "$RUN" --arms "$REP_ARMS" --answers $N --signals "${REP_SIGNALS:-}" --k "${REP_TOKPROB_K:-64}" \
  --out "$RUN/check.json" > "$RUN/check-$JOB.txt" 2>&1
CK=$?
echo "check exit $CK ($(tail -n 1 "$RUN/check-$JOB.txt"))"
ALL=1; for a in $REP_ARMS; do [ "$(grep '^tir4b exit' "$RUN/$a.log" 2>/dev/null | tail -n 1)" = 'tir4b exit 0' ] || ALL=0; done
DONEF=READER-PENDING; [ "$AA" = 1 ] && DONEF=AA-DONE   # an A/A is read on the token ids on LANTA (aa_compare.py), no API reader
[ $ALL = 1 ] && [ ! -f "$RUN/TERM" ] && date +%FT%T > "$RUN/$DONEF"
chmod -R go-rwx "$RUN"
[ $CK = 0 ] && [ $ALL = 1 ]
