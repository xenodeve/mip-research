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
#   best-route   best + --system-route: run only if outside review round 5 finds no blocker (the plan's condition)
# Every arm adds --exact-score (scoring only) and --ids. MODE=pilot (ROWS_PILOT, 1 seed) or MODE=main (ROWS_MAIN, SAMPLES seeds).
#
# CHANNEL=0 (default): every arm at once on one stock server, INFLIGHT shared among them; no channel.
# CHANNEL=1: the record-only channel (--channel --stream-detect --unified-detect --loop-onset --sandbox-gate; nothing put or
#   steered except the convention arm's sentence). A server reaches one MIP service (MIP_CHANNEL is one host:port), so the arms
#   run one after another, each on its own server start with MIP_CHANNEL, the signals (MIP_CHANNEL_SIGNALS, MIP_CHANNEL_TOKPROB_K)
#   and INFLIGHT answers in flight. The session plan gives each arm a stage of its own (ARMS=one arm), so a budget cut is per arm.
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
if [ "$MODE" = "pilot" ]; then
  ROWS="${ROWS:-/content/sandbox-rows/pilot.jsonl}"; SAMPLES="${SAMPLES:-1}"
else
  ROWS="${ROWS:-/content/sandbox-rows/main.jsonl}"; SAMPLES="${SAMPLES:-2}"
fi
if [ "$CHANNEL" = 1 ]; then SRV="${SRV:-$WORK/bin-mip/llama-server}"; else SRV="${SRV:-$WORK/bin/llama-server}"; fi
GGUF="${GGUF:-$WORK/qwen35-4b-nvfp4-axion.gguf}"
TOK="${TOK:-$WORK/q4b-hf}"
RECORD_ONLY=(--channel --channel-port "$CHPORT" --stream-detect --unified-detect --loop-onset --sandbox-gate)
# the 2026-11-25 stack (scripts/colab/smoke_l4.py STACK) less --channel --stream-detect, which RECORD_ONLY holds; the arms `best` and
# `best-route` carry it (tools/test_run_sandbox_available.py checks it against smoke_l4.STACK)
STACK=(--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress --loop-close
       --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768
       --think-only --question-quote --approx-put --answer-rewind 2 --letter-count --question-line --long-value
       --closed-equation --algorithm-track --repetend --steer-needed)
BEST=(--write-convention think --verified-candidate-close --wrong-path check --execute --sandbox-available fence)

arm_flags() {   # the arm's own flags, one per line (read into an array, so no flag is split or globbed)
  case "$1" in
    control)    ;;
    tool)       printf '%s\n' --sandbox-available tool ;;
    fence)      printf '%s\n' --execute --sandbox-available fence ;;
    convention) printf '%s\n' --write-convention think ;;
    convsys)    printf '%s\n' --write-convention system ;;
    forced)     printf '%s\n' --execute --force-after 512 ;;
    open)       printf '%s\n' --execute --sandbox-open force ;;
    best)       printf '%s\n' "${STACK[@]}" "${BEST[@]}" ;;
    best-route) printf '%s\n' "${STACK[@]}" "${BEST[@]}" --system-route ;;
    *) echo "unknown arm $1" >&2; return 3 ;;
  esac
}
for arm in $ARMS; do arm_flags "$arm" > /dev/null || exit 3; done
for arm in $ARMS; do
  case "$arm" in best|best-route) [ "$CHANNEL" = 1 ] || { echo "arm $arm needs CHANNEL=1 (the stack steers through the channel)" >&2; exit 3; } ;; esac
done

n_arms=$(echo $ARMS | wc -w)
if [ "$CHANNEL" = 1 ]; then
  LIVE="$INFLIGHT"; NP=$(( LIVE + 1 ))   # one arm on the server at a time
else
  LIVE=$(( INFLIGHT / n_arms )); [ "$LIVE" -ge 1 ] || LIVE=1
  NP=$(( LIVE * n_arms + 1 ))            # a slot for every answer in flight, and one spare (AGENTS.md, the PC layer)
fi

cmd_of() {   # the tir4b command line of arm $1, into the array CMD
  local arm="$1" f=()
  mapfile -t f < <(arm_flags "$arm")
  CMD=(python3 -u -X faulthandler tools/igc/tir4b.py run --model "$TOK" --server "http://127.0.0.1:$PORT" --rows "$ROWS"
       --out "$OUT/$MODE/$arm" --samples "$SAMPLES" --seed "$SEED" --live "$LIVE" --ids --exact-score)
  if [ "$CHANNEL" = 1 ]; then CMD+=("${RECORD_ONLY[@]}"); fi
  if [ "${#f[@]}" -gt 0 ]; then CMD+=("${f[@]}"); fi
}

server_env() {
  if [ "$CHANNEL" = 1 ]; then
    echo "MIP_CHANNEL=127.0.0.1:$CHPORT MIP_CHANNEL_SIGNALS=$SIGNALS MIP_CHANNEL_TOKPROB_K=$TOKPROB_K"
  else
    echo "(no MIP_CHANNEL)"
  fi
}

if [ "$DRY_RUN" = 1 ]; then
  echo "mode=$MODE arms=$ARMS channel=$CHANNEL live=$LIVE np=$NP ctx=$CTX samples=$SAMPLES seed=$SEED srv=$SRV"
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
