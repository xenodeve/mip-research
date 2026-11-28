#!/usr/bin/env bash
# card_smoke.sh: the same real workload on one card at several in-flight counts, to compare the L4 and the A100 by measurement
# (developer, 2026-11-27: "smoke against the L4 directly, no guessing"; docs/plans/2026-11-26-colab-session3-plan.md section 0a).
#
# For each LEVEL k (answers in flight per arm): the session's own concurrent path (run_sandbox_available.sh CHANNEL=1 CONCURRENT=1:
# real tir4b arms through the channel mux on one llama-server, the record-only channel on) with LIVE_EACH=k, so -np = k x arms + 1,
# -c = -np x CTX_PER_SLOT rounded up to 65,536, SAMPLES answers per row, every arm cut at WINDOW_MIN; scripts/colab/card_sampler.py
# reads the server's tokens_predicted_total (SERVER_METRICS=1 adds --metrics), the depth of the answers in flight, the load and the
# GPU every SAMPLE_S seconds. A level whose server does not start (the pool does not fit) is a finding: recorded, and no higher level
# is tried. The arms, rows, seeds, GGUF and flags are the same on every card; only the build's CUDA_ARCH (setup) and the levels differ.
# Env: ARMS, LEVELS ("3 6 12"), WINDOW_MIN (12), CTX_PER_SLOT (16384), SAMPLES (2), SAMPLE_S (60), OUT (/content/cs_out).
# Rows: the pilot's 20 MATH rows (development rows since 2026-11-26) for every arm, the bx-* arms too: bed 2's 40 rows measure the
# main session and are not run before it; only throughput is read here, no answer is scored or read.
# Exit 0 when the first level produced a measurement; 1 otherwise.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ARMS="${ARMS:-control convention tool fence best convsys open bx-control bx-vcc bx-wp-check bx-wp-sentence bx-conv}"
LEVELS="${LEVELS:-3 6 12}"
WINDOW_MIN="${WINDOW_MIN:-12}"
CTX_PER_SLOT="${CTX_PER_SLOT:-16384}"   # the depth an answer reaches in a window (12 min at up to ~20 tok/s an answer) plus its prompt
SAMPLES="${SAMPLES:-2}"
SAMPLE_S="${SAMPLE_S:-60}"
OUT="${OUT:-/content/cs_out}"
PORT="${PORT:-8093}"
mkdir -p "$OUT"
n_arms=$(echo $ARMS | wc -w)
{ nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv,noheader; echo "nproc $(nproc)"; free -g | head -2
  echo "arms ($n_arms): $ARMS"; echo "levels: $LEVELS; window $WINDOW_MIN min; ctx per slot $CTX_PER_SLOT; samples $SAMPLES"; } \
  | tee "$OUT/card.txt"
first_ok=0
i=0
for k in $LEVELS; do
  i=$((i + 1))
  np=$(( k * n_arms + 1 ))
  ctx=$(( (np * CTX_PER_SLOT + 65535) / 65536 * 65536 ))
  d="$OUT/L$k"
  mkdir -p "$d"
  echo "=== level $k a arm: -np $np -c $ctx ===" | tee -a "$OUT/card.txt"
  python3 -u "$HERE/card_sampler.py" --port "$PORT" --out "$d/samples.jsonl" --every-s "$SAMPLE_S" --stop-file "$d/STOP" &
  SPID=$!
  CHANNEL=1 CONCURRENT=1 MODE=pilot SAMPLES="$SAMPLES" ARMS="$ARMS" ROWS=/content/pilot.jsonl ROWS_BED2=/content/pilot.jsonl \
    LIVE_EACH="$k" CTX="$ctx" ARM_BUDGET_MIN="$WINDOW_MIN" SERVER_METRICS=1 PORT="$PORT" OUT="$d/run" \
    bash "$HERE/run_sandbox_available.sh" > "$d/run.log" 2>&1
  rc=$?
  touch "$d/STOP"; wait "$SPID" 2>/dev/null
  python3 "$HERE/card_sampler.py" --out "$d/samples.jsonl" --summarize > "$d/summary.json" 2>&1
  echo "level $k: launcher rc $rc; $(tr -d '\n' < "$d/summary.json")" | tee -a "$OUT/card.txt"
  if grep -q '"tok_s": null' "$d/summary.json" || ! grep -q '"tok_s"' "$d/summary.json"; then
    echo "level $k: no measurement (the server did not start or ran too short): no higher level" | tee -a "$OUT/card.txt"
    tail -n 20 "$d/run.log" >> "$OUT/card.txt"
    break
  fi
  [ "$i" -eq 1 ] && first_ok=1
done
[ "$first_ok" -eq 1 ] && exit 0 || exit 1
