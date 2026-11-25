#!/usr/bin/env bash
# The Sandbox availability measurement (master plan G9; docs/plans/2026-11-26-reasoning-guidance-lines.md), one stage of a staged
# Colab session (scripts/colab/session_driver.py). 4B NVFP4 W4A8 · llama.cpp+MIP (MIP channel off: no --channel) · Colab L4.
#
# Model-written code runs here, on the throwaway VM only (STRATA_SANDBOX_THROWAWAY=1; never bare on the PC). The rows are MATH-500
# development rows (scripts/pc/sandbox_rows.py), uploaded by the driver; their text is not in the repository.
#
# ARMS (space separated, each runs on the same server at once, same rows and seeds):
#   control    no MIP flag: the model alone (the bench's stuck stop, as every tir4b arm)
#   tool       --sandbox-available tool: python offered in Qwen3.5's own tool format, one-sentence description, nothing else
#   fence      --execute --sandbox-available fence: one system line says a ```python block runs; nothing else
#   forced     --execute --force-after 512: PROFILE OPTION, NOT General Style (a block forced open with a sentence is a hint)
# Every arm adds --exact-score (scoring only) and --ids. MODE=pilot (ROWS_PILOT, 1 seed) or MODE=main (ROWS_MAIN, SAMPLES seeds).
set -euo pipefail

WORK="${WORK:-/content/mip-work}"
REPO="${REPO:-/content/mip-research}"
MODE="${MODE:-pilot}"
ARMS="${ARMS:-control tool fence}"
OUT="${OUT:-/content/sandbox_out}"
PORT="${PORT:-8093}"
INFLIGHT="${INFLIGHT:-8}"          # answers in flight in all: the measured L4 point (72 tok/s total at 8)
CTX="${CTX:-524288}"               # -kvu: one pool for every slot, as run_stage3_fork.sh
SEED="${SEED:-1}"
if [ "$MODE" = "pilot" ]; then
  ROWS="${ROWS:-/content/sandbox-rows/pilot.jsonl}"; SAMPLES="${SAMPLES:-1}"
else
  ROWS="${ROWS:-/content/sandbox-rows/main.jsonl}"; SAMPLES="${SAMPLES:-2}"
fi

SRV="${SRV:-$WORK/bin/llama-server}"
GGUF="${GGUF:-$WORK/qwen35-4b-nvfp4-axion.gguf}"
TOK="${TOK:-$WORK/q4b-hf}"

cd "$REPO"
export PYTHONPATH="$REPO"
export PYTHONIOENCODING=utf-8
export PYTHONUNBUFFERED=1
export LD_LIBRARY_PATH="$WORK/bin:${LD_LIBRARY_PATH:-}"
export STRATA_SANDBOX_THROWAWAY=1  # exec_bridge.throwaway(): a bare kernel only on a Linux VM that is thrown away

n_arms=$(echo $ARMS | wc -w)
LIVE=$(( INFLIGHT / n_arms )); [ "$LIVE" -ge 1 ] || LIVE=1
NP=$(( LIVE * n_arms + 1 ))        # a slot for every answer in flight, and one spare (AGENTS.md, the PC layer)

mkdir -p "$OUT"
LLAMA_LOG="$OUT/llama-${MODE}.log"
SP=""
cleanup() {
  if [ -n "$SP" ] && kill -0 "$SP" 2>/dev/null; then kill "$SP" || true; wait "$SP" 2>/dev/null || true; fi
}
trap cleanup EXIT

{ sha256sum "$SRV"; sha256sum "$ROWS"; echo "mode=$MODE arms=$ARMS live=$LIVE np=$NP ctx=$CTX samples=$SAMPLES seed=$SEED"; \
  git -C "$REPO" rev-parse HEAD 2>/dev/null || cat "$REPO/BUNDLE_COMMIT" 2>/dev/null || true; } | tee "$OUT/setup-${MODE}.txt"

"$SRV" -m "$GGUF" -ngl 999 -c "$CTX" -np "$NP" -kvu -fa on --no-cache-idle-slots \
  -ctk q8_0 -ctv q8_0 -cram 0 --prio 2 --host 127.0.0.1 --port "$PORT" --no-webui > "$LLAMA_LOG" 2>&1 &
SP=$!
READY=0
for _ in $(seq 1 90); do
  if curl -s -m 2 "http://127.0.0.1:$PORT/health" | grep -q ok; then READY=1; break; fi
  if ! kill -0 "$SP" 2>/dev/null; then echo "llama-server exited early:" >&2; tail -n 40 "$LLAMA_LOG" >&2; exit 2; fi
  sleep 2
done
[ "$READY" -eq 1 ] || { echo "llama-server health check timed out" >&2; tail -n 40 "$LLAMA_LOG" >&2; exit 2; }
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader | tee -a "$OUT/setup-${MODE}.txt"

arm_flags() {
  case "$1" in
    control) echo "" ;;
    tool)    echo "--sandbox-available tool" ;;
    fence)   echo "--execute --sandbox-available fence" ;;
    forced)  echo "--execute --force-after 512" ;;
    *) echo "unknown arm $1" >&2; exit 3 ;;
  esac
}

PIDS=()
for arm in $ARMS; do
  flags=$(arm_flags "$arm")
  # shellcheck disable=SC2086
  echo "python3 tools/igc/tir4b.py run --model $TOK --server http://127.0.0.1:$PORT --rows $ROWS --out $OUT/$MODE/$arm --samples $SAMPLES --seed $SEED --live $LIVE --ids --exact-score $flags" \
    > "$OUT/$MODE-$arm.cmd"
  # shellcheck disable=SC2086
  python3 -u -X faulthandler tools/igc/tir4b.py run --model "$TOK" --server "http://127.0.0.1:$PORT" --rows "$ROWS" \
    --out "$OUT/$MODE/$arm" --samples "$SAMPLES" --seed "$SEED" --live "$LIVE" --ids --exact-score $flags \
    > "$OUT/$MODE-$arm.log" 2>&1 &
  PIDS+=($!)
done
RC=0
for p in "${PIDS[@]}"; do wait "$p" || RC=1; done
for arm in $ARMS; do
  [ -f "$OUT/$MODE/$arm/report.json" ] || { echo "no report.json for arm $arm" >&2; tail -n 30 "$OUT/$MODE-$arm.log" >&2; RC=1; }
done
exit "$RC"
