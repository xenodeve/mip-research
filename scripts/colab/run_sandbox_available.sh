#!/usr/bin/env bash
# The Sandbox availability measurement (master plan G9; docs/plans/2026-11-26-reasoning-guidance-lines.md) and the writing-convention
# arm (master plan X8, P2), one stage of a staged Colab session (scripts/colab/session_driver.py;
# docs/plans/2026-11-26-colab-session3-plan.md). Label: 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4.
#
# Model-written code runs here, on the throwaway VM only (STRATA_SANDBOX_THROWAWAY=1; never bare on the PC). The rows are MATH-500
# development rows (scripts/pc/sandbox_rows.py), uploaded by the driver; their text is not in the repository.
#
# ARMS (space separated, same rows and seeds):
#   control      no MIP flag beyond the channel's record-only set: the model alone (the bench's stuck stop, as every tir4b arm)
#   tool         --sandbox-available tool: python offered in Qwen3.5's own tool format, one-sentence description, nothing else
#   fence        --execute --sandbox-available fence: one system line says a ```python block runs; nothing else
#   convention   --write-convention think: one first-person sentence of the writing convention steered at the start of the
#                thinking (AGENTS.md, the rule of voice); under CHANNEL=1 through the channel, else written as the thinking's start
#   convsys      --write-convention system: the same convention as a system line (comparison arm only, not the General Style)
#   forced       --execute --force-after 512: PROFILE OPTION, NOT General Style (a block forced open with a sentence is a hint)
#   open         --execute --sandbox-open force: where the Sandbox gate reads that a block would pay, the fence alone is steered, no
#                sentence (AGENTS.md "Detection may open the Sandbox"); session 3's last stage, the developer's ruling of 2026-11-26
#                ("one stage of model-written code on the next VM, last in the session, the fence alone"); it needs CHANNEL=1
#   best         session 3's p5 (the developer's test plan, 2026-11-26: each point tested alone picks its variant, then the best
#                variants together against control, since points can interact): the 2026-11-25 stack (smoke_l4.STACK; its
#                --channel --stream-detect are the record-only set's) + --write-convention think + --execute --sandbox-available
#                fence + --verified-candidate-close + --wrong-path check; it needs CHANNEL=1 (model code: VM only)
#   best-route   best + --system-route (the developer, 2026-11-27: arms in which software writes the answer run like any other; T21
#                waived for session 3)
#   stack        the stack alone (smoke_l4.BEST_STACK): the reference of the st-* arms and of best's stack (2026-11-27)
#   st-<name>    the stack + one gated flag (smoke_l4.SINGLE_FLAGS): st-stream-act --stream-act, st-glued-equals --glued-equals,
#                st-closing-line --closing-line, st-two-eval --two-evaluators strict, st-relation-put --relation-put, st-suppress-wrong
#                --suppress-wrong, st-factor-fact --factor-fact, st-loop-trim --loop-trim, st-verified-close --verified-close
#   open-cr      open + --close-repeat 2 (smoke_l4.CLOSE_REPEAT_N: the second run of the same program closes the thinking; model code)
#   final        the final stage's combination: the flags of FINAL_FLAGS (scripts/colab/select_best.py's JSON); final-control the
#                record-only set on the same (fresh) rows
# Bed 2's arms (master plan T24; ROWS_BED2, 40 DeepMind rows: 20 linear_1d, 20 fixed arithmetic; record-only channel + the arm's own):
#   bx-control     nothing more: the model alone, as `control`
#   bx-vcc         --verified-candidate-close: a candidate the exact check verifies whole (trust gate: 'fixed arithmetic' or
#                  'linear equation') closes the thinking; the model answers with its own value
#   bx-wp-check    --wrong-path check: a candidate proved false is stepped back on, the model's own check opener and the failing
#                  side's values steered, the model concludes
#   bx-wp-sentence --wrong-path sentence: the fact and a fixed sentence (a labelled comparison arm, the last time: no hints, T26)
#   bx-conv        --write-convention think --verified-candidate-close --wrong-path check
#   bx-wp-silent / bx-wp-fact   --wrong-path silent / fact (each value alone, 2026-11-27)
#   bx-route       --system-route; bx-vclose --verified-close; bx-stack the stack; bx-best the stack + --write-convention think
#                  --verified-candidate-close --wrong-path check (no fence: bed 2 runs no model code); bx-best-route bx-best +
#                  --system-route; bx-stack-all the stack + every st-* flag together; bx-final / bx-final-control as final's
# The map is smoke_l4.py's (arm_table(), read once with `smoke_l4.py --arm-table`), the integration gate's source too.
# Every arm adds --exact-score (scoring only) and --ids. MODE=pilot (ROWS_PILOT, 1 seed) or MODE=main (ROWS_MAIN, SAMPLES seeds).
#
# CHANNEL=0 (default): every arm at once on one stock server, INFLIGHT shared among them; no channel.
# CHANNEL=1: the record-only channel (--channel --stream-detect --unified-detect --loop-onset --sandbox-gate; nothing put or
#   steered except the convention arm's sentence). A server reaches one MIP service (MIP_CHANNEL is one host:port), so the arms
#   run one after another, each on its own server start with MIP_CHANNEL, the signals (MIP_CHANNEL_SIGNALS, MIP_CHANNEL_TOKPROB_K)
#   and INFLIGHT answers in flight. The session plan gives each arm a stage of its own (ARMS=one arm), so a budget cut is per arm.
# CONCURRENT=1 (with CHANNEL=1; the developer's decision of 2026-11-27): every arm at once against ONE server, through the channel
#   mux (tools/igc/channel_mux.py; scripts/colab/run_concurrent.py runs them): each arm its own tir4b, out folder, service port
#   (CHPORT + 1 + its index) and `--channel-tag <arm>`; its live count from LIVE_EACH, else from the slot rule
#   (scripts/colab/slot_plan.py on ARMS_FILE and the speed probe's SLOTS file, the fallback when there is none); the server's -np the
#   live counts' sum + 1, its -c the rule's KV pool; each arm cut at ARM_BUDGET_MIN minutes (SIGTERM, then SIGKILL after GRACE_S).
# DRY_RUN=1: print each arm's server environment and tir4b arguments (one `tir4b <arm>:` line each) and start nothing.
set -euo pipefail

WORK="${WORK:-/content/mip-work}"
REPO="${REPO:-/content/mip-research}"
MODE="${MODE:-pilot}"
ARMS="${ARMS:-control tool fence}"
CHANNEL="${CHANNEL:-0}"
DRY_RUN="${DRY_RUN:-0}"
OUT="${OUT:-/content/sandbox_out}"
PORT="${PORT:-8093}"
CHPORT="${CHPORT:-8095}"           # the MIP service's port (tir4b --channel-port; the server's MIP_CHANNEL)
INFLIGHT="${INFLIGHT:-8}"          # answers in flight: the measured L4 point (72 tok/s total at 8)
CTX="${CTX:-524288}"               # -kvu: one pool for every slot, as run_stage3_fork.sh
SEED="${SEED:-1}"
SIGNALS="${SIGNALS:-tokprob,cand}" # CHANNEL=1: the engine's signals, record only (they changed no token on 2026-11-26)
TOKPROB_K="${TOKPROB_K:-4}"
CONCURRENT="${CONCURRENT:-0}"
ROWS_BED2="${ROWS_BED2:-/content/bed2.jsonl}"   # bed 2's rows (the bx-* arms)
ARMS_FILE="${ARMS_FILE:-/content/arms.json}"     # the slot rule's numbers per arm (the session's mkplan.py writes it)
SLOTS="${SLOTS:-/content/sp_out/slots.json}"    # the speed probe's choice (stage sp); absent: the rule's fallback
LIVE_EACH="${LIVE_EACH:-}"                      # CONCURRENT=1: this many in flight per arm, instead of the slot rule (the smoke)
ARM_BUDGET_MIN="${ARM_BUDGET_MIN:-}"            # CONCURRENT=1: each arm's budget in minutes (empty: none)
GRACE_S="${GRACE_S:-60}"
FINAL_FLAGS="${FINAL_FLAGS:-}"                  # `final` / `bx-final`: select_best.py's JSON (its `flags`)
STAMP_CHECK="${STAMP_CHECK:-}"                  # the per-arm stamp check: on unless DRY_RUN=1 (STAMP_CHECK=1 runs it in a dry run too)
NO_STAMP_CHECK="${NO_STAMP_CHECK:-0}"           # 1: start without it, with a warning (as smoke_l4.py --no-preflight)
PREFLIGHT_STAMP="${PREFLIGHT_STAMP:-}"          # the stamp's path (default REPO/out/preflight-stamp.json)
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="${PY:-python3}"
if [ "$MODE" = "pilot" ]; then
  ROWS="${ROWS:-/content/sandbox-rows/pilot.jsonl}"; SAMPLES="${SAMPLES:-1}"
else
  ROWS="${ROWS:-/content/sandbox-rows/main.jsonl}"; SAMPLES="${SAMPLES:-2}"
fi
if [ "$CHANNEL" = 1 ]; then SRV="${SRV:-$WORK/bin-mip/llama-server}"; else SRV="${SRV:-$WORK/bin/llama-server}"; fi
GGUF="${GGUF:-$WORK/qwen35-4b-nvfp4-axion.gguf}"
TOK="${TOK:-$WORK/q4b-hf}"
RECORD_ONLY=(--channel --channel-port "$CHPORT" --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score)
# The arm -> flags map has ONE source, scripts/colab/smoke_l4.py (arm_table(): PILOT_ARMS, PILOT_NOT_ON_PC, BED2_ARMS, the final stage's
# arms and NOT_RUN), which the integration gate also turns into its stamped flag sets (2026-11-27: the two could drift while each kept
# its own list). `final` and `bx-final` read their flags from FINAL_FLAGS (scripts/colab/select_best.py's JSON).
declare -A ARM_OWN
TABLE_OUT="$(FINAL_FLAGS="$FINAL_FLAGS" "$PY" "$HERE/smoke_l4.py" --arm-table)" || { echo "the arm table failed (smoke_l4.py --arm-table)" >&2; exit 3; }
TABLE_OUT="${TABLE_OUT//$'\r'/}"
while read -r name rest; do [ -n "$name" ] && ARM_OWN[$name]="$rest"; done <<< "$TABLE_OUT"

arm_flags() {   # the arm's own flags, one per line (read into an array, so no flag is split or globbed)
  if [ -z "${ARM_OWN[$1]+set}" ]; then
    case "$1" in
      final|bx-final) echo "arm $1 reads its flags from FINAL_FLAGS (select_best.py's JSON): not set or not readable" >&2 ;;
      *) echo "unknown arm $1" >&2 ;;
    esac
    return 3
  fi
  local w
  for w in ${ARM_OWN[$1]}; do printf '%s\n' "$w"; done
}
for arm in $ARMS; do arm_flags "$arm" > /dev/null || exit 3; done
for arm in $ARMS; do
  case "$arm" in best|best-route|stack|st-*|open-cr|final|final-control|bx-*) [ "$CHANNEL" = 1 ] || { echo "arm $arm needs CHANNEL=1 (it reads or steers through the channel)" >&2; exit 3; } ;; esac
done
[ "$CONCURRENT" != 1 ] || [ "$CHANNEL" = 1 ] || { echo "CONCURRENT=1 needs CHANNEL=1 (the mux shares the channel)" >&2; exit 3; }
rows_of() { case "$1" in bx-*) echo "$ROWS_BED2" ;; *) echo "$ROWS" ;; esac; }

n_arms=$(echo $ARMS | wc -w)
declare -A ARM_LIVE ARM_PORT
SLOT_SOURCE=""
if [ "$CONCURRENT" = 1 ]; then   # every arm at once on one server: the live counts from LIVE_EACH or the slot rule
  k=0
  for arm in $ARMS; do k=$(( k + 1 )); ARM_PORT[$arm]=$(( CHPORT + k )); done
  if [ -n "$LIVE_EACH" ]; then
    for arm in $ARMS; do ARM_LIVE[$arm]="$LIVE_EACH"; done
    NP=$(( LIVE_EACH * n_arms + 1 )); SLOT_SOURCE="LIVE_EACH=$LIVE_EACH"
  else
    PLAN_OUT="$("$PY" "$HERE/slot_plan.py" lives --arms-file "$ARMS_FILE" --slots-file "$SLOTS" --arms "$ARMS")" || {
      echo "the slot rule failed (ARMS_FILE=$ARMS_FILE)" >&2; exit 3; }
    PLAN_OUT="${PLAN_OUT//$'\r'/}"
    while read -r key a b; do
      case "$key" in
        live) ARM_LIVE[$a]="$b" ;;
        np)   NP="$a" ;;
        ctx)  CTX="$a" ;;
      esac
    done <<< "$PLAN_OUT"
    SLOT_SOURCE="$(printf '%s\n' "$PLAN_OUT" | sed -n 's/^source //p')"
  fi
  LIVE=0; for arm in $ARMS; do LIVE=$(( LIVE + ${ARM_LIVE[$arm]} )); done   # the answers in flight in all
elif [ "$CHANNEL" = 1 ]; then
  LIVE="$INFLIGHT"; NP=$(( LIVE + 1 ))   # one arm on the server at a time
else
  LIVE=$(( INFLIGHT / n_arms )); [ "$LIVE" -ge 1 ] || LIVE=1
  NP=$(( LIVE * n_arms + 1 ))            # a slot for every answer in flight, and one spare (AGENTS.md, the PC layer)
fi

cmd_of() {   # the tir4b command line of arm $1, into the array CMD
  local arm="$1" f=()
  mapfile -t f < <(arm_flags "$arm")
  local live="$LIVE" rows="$ROWS"
  if [ "$CONCURRENT" = 1 ]; then live="${ARM_LIVE[$arm]}"; rows="$(rows_of "$arm")"; fi
  CMD=(python3 -u -X faulthandler tools/igc/tir4b.py run --model "$TOK" --server "http://127.0.0.1:$PORT" --rows "$rows"
       --out "$OUT/$MODE/$arm" --samples "$SAMPLES" --seed "$SEED" --live "$live" --ids)
  # the record-only set in smoke_l4.PILOT_RECORD_ONLY's order, --exact-score last: the arm's flags less the harness's own then hash to
  # the gate's set for it (scripts/colab/arm_stamp.py)
  if [ "$CONCURRENT" = 1 ]; then   # its own service port and the tag the mux routes by; the rest of the record-only set as before
    CMD+=(--channel --channel-port "${ARM_PORT[$arm]}" --channel-tag "$arm" --stream-detect --unified-detect --loop-onset --sandbox-gate
          --exact-score)
  elif [ "$CHANNEL" = 1 ]; then CMD+=("${RECORD_ONLY[@]}")
  else CMD+=(--exact-score); fi
  if [ "${#f[@]}" -gt 0 ]; then CMD+=("${f[@]}"); fi
}

server_env() {
  if [ "$CHANNEL" = 1 ]; then
    echo "MIP_CHANNEL=127.0.0.1:$CHPORT MIP_CHANNEL_SIGNALS=$SIGNALS MIP_CHANNEL_TOKPROB_K=$TOKPROB_K"
  else
    echo "(no MIP_CHANNEL)"
  fi
}

# The per-arm stamp check (2026-11-27): no arm starts unless its flags as tir4b receives them, less the harness's own, are one flag set
# the integration gate ran and stamped for this commit (scripts/colab/arm_stamp.py; for a model-code arm its PC part, for `final` /
# `bx-final` every flag of it). Every arm is checked before anything starts; one refusal stops the stage (exit 5).
if [ "$NO_STAMP_CHECK" = 1 ]; then
  echo "WARNING: NO_STAMP_CHECK=1: the arms start WITHOUT the per-arm stamp check" >&2
elif [ "$DRY_RUN" != 1 ] || [ "$STAMP_CHECK" = 1 ]; then
  STAMP_ARGS=(--repo "$REPO")
  if [ -n "$PREFLIGHT_STAMP" ]; then STAMP_ARGS+=(--stamp "$PREFLIGHT_STAMP"); fi
  STAMP_BAD=0
  for arm in $ARMS; do
    cmd_of "$arm"
    if ! FINAL_FLAGS="$FINAL_FLAGS" "$PY" "$HERE/arm_stamp.py" "${STAMP_ARGS[@]}" --arm "$arm" -- "${CMD[@]}"; then STAMP_BAD=1; fi
  done
  [ "$STAMP_BAD" = 0 ] || { echo "REFUSED: an arm's flags are not stamped (above); run scripts/pc/integration_gate.py on the PC" >&2; exit 5; }
fi

if [ "$DRY_RUN" = 1 ]; then
  echo "mode=$MODE arms=$ARMS channel=$CHANNEL live=$LIVE np=$NP ctx=$CTX samples=$SAMPLES seed=$SEED srv=$SRV"
  if [ "$CONCURRENT" = 1 ]; then
    echo "concurrent: one server, the mux on $CHPORT; slots from: $SLOT_SOURCE; arm budget ${ARM_BUDGET_MIN:-none} min"
    for arm in $ARMS; do echo "concurrent $arm: live ${ARM_LIVE[$arm]} port ${ARM_PORT[$arm]} rows $(rows_of "$arm")"; done
  fi
  for arm in $ARMS; do
    cmd_of "$arm"
    echo "server $arm: $(server_env)"
    printf 'tir4b %s:' "$arm"; printf ' %q' "${CMD[@]:5}"; echo
  done
  exit 0
fi

cd "$REPO"
export PYTHONPATH="$REPO"
export PYTHONIOENCODING=utf-8
export PYTHONUNBUFFERED=1
export LD_LIBRARY_PATH="$(dirname "$SRV"):$WORK/bin:${LD_LIBRARY_PATH:-}"
export STRATA_SANDBOX_THROWAWAY=1  # exec_bridge.throwaway(): a bare kernel only on a Linux VM that is thrown away

mkdir -p "$OUT"
SP=""
cleanup() {
  if [ -n "$SP" ] && kill -0 "$SP" 2>/dev/null; then kill "$SP" || true; wait "$SP" 2>/dev/null || true; fi
  SP=""
}
trap cleanup EXIT

start_server() {   # $1: the log's name; with CHANNEL=1 the server reaches the MIP service on CHPORT, the signals on
  local log="$OUT/llama-$1.log" ready=0
  if [ "$CHANNEL" = 1 ]; then
    MIP_CHANNEL="127.0.0.1:$CHPORT" MIP_CHANNEL_SIGNALS="$SIGNALS" MIP_CHANNEL_TOKPROB_K="$TOKPROB_K" \
      "$SRV" -m "$GGUF" -ngl 999 -c "$CTX" -np "$NP" -kvu -fa on --no-cache-idle-slots \
      -ctk q8_0 -ctv q8_0 -cram 0 --prio 2 --host 127.0.0.1 --port "$PORT" --no-webui > "$log" 2>&1 &
  else
    "$SRV" -m "$GGUF" -ngl 999 -c "$CTX" -np "$NP" -kvu -fa on --no-cache-idle-slots \
      -ctk q8_0 -ctv q8_0 -cram 0 --prio 2 --host 127.0.0.1 --port "$PORT" --no-webui > "$log" 2>&1 &
  fi
  SP=$!
  for _ in $(seq 1 90); do
    if curl -s -m 2 "http://127.0.0.1:$PORT/health" | grep -q ok; then ready=1; break; fi
    if ! kill -0 "$SP" 2>/dev/null; then echo "llama-server exited early:" >&2; tail -n 40 "$log" >&2; exit 2; fi
    sleep 2
  done
  [ "$ready" -eq 1 ] || { echo "llama-server health check timed out" >&2; tail -n 40 "$log" >&2; exit 2; }
  nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader | tee -a "$OUT/setup-${MODE}.txt"
}

{ sha256sum "$SRV"; sha256sum "$ROWS"
  echo "mode=$MODE arms=$ARMS channel=$CHANNEL live=$LIVE np=$NP ctx=$CTX samples=$SAMPLES seed=$SEED"
  echo "server env: $(server_env)"
  git -C "$REPO" rev-parse HEAD 2>/dev/null || cat "$REPO/BUNDLE_COMMIT" 2>/dev/null || true; } | tee "$OUT/setup-${MODE}.txt"

launch() {   # arm $1 in the background; its pid in LAST
  cmd_of "$1"
  { printf '%q ' "${CMD[@]}"; echo; } > "$OUT/$MODE-$1.cmd"
  "${CMD[@]}" > "$OUT/$MODE-$1.log" 2>&1 &
  LAST=$!
}

if [ "$CONCURRENT" = 1 ]; then   # one server, every arm at once, run by run_concurrent.py (the mux, the budgets, the summary)
  SPEC="$OUT/concurrent-spec.json"
  mkdir -p "$OUT/$MODE"
  {
    for arm in $ARMS; do
      cmd_of "$arm"
      "$PY" -c 'import json,sys; a=sys.argv; print(json.dumps(dict(arm=a[1], port=int(a[2]), out=a[3], budget_min=(float(a[4]) if a[4] else None), log=a[5], cmd=a[6:])))' \
        "$arm" "${ARM_PORT[$arm]}" "$OUT/$MODE/$arm" "$ARM_BUDGET_MIN" "$OUT/$MODE-$arm.log" "${CMD[@]}"
      { printf '%q ' "${CMD[@]}"; echo; } > "$OUT/$MODE-$arm.cmd"
    done
  } > "$OUT/concurrent-arms.jsonl"
  "$PY" "$HERE/run_concurrent.py" --make-spec "$OUT" "$CHPORT" "$PORT" "$GRACE_S" "$SRV" "$GGUF" "$CTX" "$NP" "$SIGNALS" "$TOKPROB_K" \
    "$MODE" "$REPO" > "$SPEC"
  set +e
  "$PY" -u "$HERE/run_concurrent.py" --spec "$SPEC"
  RC=$?
  set -e
  for arm in $ARMS; do
    if [ ! -f "$OUT/$MODE/$arm/report.json" ]; then
      if [ -f "$OUT/$MODE/$arm.cut" ]; then echo "arm $arm cut ($(head -n 1 "$OUT/$MODE/$arm.cut")): its partial records are kept" >&2
      else echo "no report.json for arm $arm" >&2; tail -n 30 "$OUT/$MODE-$arm.log" >&2 || true; fi
    fi
  done
  exit "$RC"
fi

RC=0
if [ "$CHANNEL" = 1 ]; then
  for arm in $ARMS; do   # one after another: one server, one MIP service
    start_server "$MODE-$arm"
    launch "$arm"
    wait "$LAST" || RC=1
    cleanup
  done
else
  start_server "$MODE"
  PIDS=()
  for arm in $ARMS; do launch "$arm"; PIDS+=("$LAST"); done
  for p in "${PIDS[@]}"; do wait "$p" || RC=1; done
fi
for arm in $ARMS; do
  [ -f "$OUT/$MODE/$arm/report.json" ] || { echo "no report.json for arm $arm" >&2; tail -n 30 "$OUT/$MODE-$arm.log" >&2; RC=1; }
done
exit "$RC"
