#!/usr/bin/env bash
# Token channel phases 2-4 on Colab L4 (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4): three arms, each on its own patched llama-server
# (one MIP service per server), the same rows and seeds:
#   a  = round 10's CH arm (General + the round 10 fixes, values steered through the channel)
#   b  = a + --relation-put --suppress-wrong   (phase 2-3: soft plans after `\equiv` and value words; an echoed `=`)
#   c  = a + --execute --loop-block            (phase 4: at a thinking loop the fence of a python block is steered; runs model code,
#                                               the VM only; the developer decides on its use)
# MODE=smoke: the first row, 1 seed. MODE=full: every row, 2 seeds.
# ROWS (jsonl), OUT, LIVE (answers in flight per arm), CTX (KV pool per server).
set -uo pipefail
cd "$(dirname "$0")/../.."
WORK="${WORK:-/content/mip-work}"
MODE="${MODE:-smoke}"
ROWS="${ROWS:?rows file}"
OUT="${OUT:-/content/p24_out}"
LIVE="${LIVE:-4}"
CTX="${CTX:-131072}"
SRV="$WORK/bin-mip/llama-server"
GGUF="$WORK/qwen35-4b-nvfp4-axion.gguf"
TOK="$WORK/q4b-hf"
mkdir -p "$OUT"
export LD_LIBRARY_PATH="$WORK/bin-mip:${LD_LIBRARY_PATH:-}"
export PYTHONPATH="$PWD"
if [ "$MODE" = smoke ]; then
  head -1 "$ROWS" > "$OUT/rows.jsonl"; SAMPLES=1
else
  cp "$ROWS" "$OUT/rows.jsonl"; SAMPLES=2
fi
git rev-parse HEAD > "$OUT/commit" 2>/dev/null || cat BUNDLE_COMMIT > "$OUT/commit" 2>/dev/null || true
NP=$((LIVE + 1))
F="--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress --loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768"
FIX="--think-only --question-quote --approx-put --answer-rewind 2 --letter-count --question-line --long-value"
declare -A EXTRA=([a]="" [b]="--relation-put --suppress-wrong" [c]="--execute --loop-block")
declare -A PORT=([a]=8093 [b]=8193 [c]=8293)
{
  echo "label 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4"
  echo "server $SRV $(sha256sum "$SRV" | cut -c1-16) gguf $GGUF np $NP -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2"
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
  echo "mode $MODE rows $(wc -l < "$OUT/rows.jsonl") samples $SAMPLES live $LIVE"
  for arm in a b c; do echo "arm $arm: $F $FIX --channel ${EXTRA[$arm]}"; done
} > "$OUT/setup"
cat "$OUT/setup"
PIDS=()
for arm in a b c; do
  p=${PORT[$arm]}
  MIP_CHANNEL=127.0.0.1:$((p + 2)) "$SRV" -m "$GGUF" -ngl 999 -c "$CTX" -np "$NP" -kvu -fa on -ctk q8_0 -ctv q8_0 \
    --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port "$p" --no-webui > "$OUT/llama-$arm.log" 2>&1 &
  PIDS+=($!)
done
for arm in a b c; do
  p=${PORT[$arm]}
  for i in $(seq 1 120); do curl -s -m 2 "http://127.0.0.1:$p/health" | grep -q ok && break; sleep 2; done
  curl -s -m 2 "http://127.0.0.1:$p/health" | grep -q ok || { echo "server $arm did not start"; tail -20 "$OUT/llama-$arm.log"; kill "${PIDS[@]}"; exit 2; }
done
echo "servers up"; nvidia-smi --query-gpu=memory.used --format=csv,noheader
RUNS=()
for arm in a b c; do
  p=${PORT[$arm]}
  python3 tools/igc/tir4b.py run --model "$TOK" --server "http://127.0.0.1:$p" --rows "$OUT/rows.jsonl" --samples $SAMPLES --seed 1 --ids \
    --live "$LIVE" ${RESUME:+--resume} --out "$OUT/$arm" $F $FIX --channel --channel-port $((p + 2)) ${EXTRA[$arm]} > "$OUT/$arm.log" 2>&1 &
  RUNS+=($!)
done
wait "${RUNS[@]}"
kill "${PIDS[@]}" 2>/dev/null
wait 2>/dev/null
for arm in a b c; do
  echo "$arm $(cat "$OUT/$arm/report.json" 2>/dev/null)"
  echo "  no plan in time: $(grep -c 'mip-channel: no plan' "$OUT/llama-$arm.log")"
done
GATE3_TOKENIZER="$TOK" GATE3_LOG="$OUT/llama-a.log" python3 scripts/pc/gate3_values.py "$OUT/a" > "$OUT/gate3-a.log" 2>&1; tail -3 "$OUT/gate3-a.log"
GATE3_TOKENIZER="$TOK" GATE3_LOG="$OUT/llama-b.log" python3 scripts/pc/gate3_values.py "$OUT/b" > "$OUT/gate3-b.log" 2>&1; tail -3 "$OUT/gate3-b.log"
GATE3_TOKENIZER="$TOK" GATE3_LOG="$OUT/llama-c.log" python3 scripts/pc/gate3_values.py "$OUT/c" > "$OUT/gate3-c.log" 2>&1; tail -3 "$OUT/gate3-c.log"
tar czf "$OUT.tar.gz" -C "$(dirname "$OUT")" "$(basename "$OUT")"
echo "CHANNEL_P24_DONE $OUT.tar.gz"
