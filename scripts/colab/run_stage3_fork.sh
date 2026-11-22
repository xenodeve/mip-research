#!/usr/bin/env bash
# Stage 3 Colab L4 paired fork runner (4B NVFP4 W4A8 · llama.cpp sm_89).
# Supports MODE=smoke (2 rows x 1 seed x 2 arms) or MODE=full (Fork 3A 11 rows + Fork 3B 8 rows, 2 seeds x 2 arms).
set -euo pipefail

WORK="${WORK:-/content/mip-work}"
REPO="${REPO:-/content/mip-research}"
FORKS="${FORKS:-/content/fork_stage3.jsonl}"
OUT="${OUT:-/content/stage3_out}"
MODE="${MODE:-full}"
PORT="${PORT:-8093}"
CTX="${CTX:-524288}"
NP="${NP:-9}"

SRV="${SRV:-$WORK/bin/llama-server}"
GGUF="${GGUF:-$WORK/qwen35-4b-nvfp4-axion.gguf}"
TOK="${TOK:-$WORK/q4b-hf}"

cd "$REPO"
export PYTHONPATH="$REPO"
export PYTHONIOENCODING=utf-8
export PYTHONUNBUFFERED=1
export LD_LIBRARY_PATH="$WORK/bin:${LD_LIBRARY_PATH:-}"

mkdir -p "$OUT"
LLAMA_LOG="$OUT/llama-${MODE}.log"

SP=""
cleanup() {
  if [ -n "$SP" ] && kill -0 "$SP" 2>/dev/null; then
    kill "$SP" || true
    wait "$SP" 2>/dev/null || true
  fi
}
trap cleanup EXIT

sha256sum "$SRV" | tee "$OUT/setup-${MODE}.txt"
echo "mode=$MODE ctx=$CTX np=$NP gguf=$GGUF tok=$TOK" | tee -a "$OUT/setup-${MODE}.txt"

"$SRV" -m "$GGUF" -ngl 999 -c "$CTX" -np "$NP" -kvu -fa on --no-cache-idle-slots \
  -ctk q8_0 -ctv q8_0 -cram 0 --prio 2 --host 127.0.0.1 --port "$PORT" --no-webui > "$LLAMA_LOG" 2>&1 &
SP=$!

READY=0
for _ in $(seq 1 90); do
  if curl -s -m 2 "http://127.0.0.1:$PORT/health" | grep -q ok; then
    READY=1
    break
  fi
  if ! kill -0 "$SP" 2>/dev/null; then
    echo "llama-server exited early:" >&2
    tail -n 40 "$LLAMA_LOG" >&2
    exit 2
  fi
  sleep 2
done
if [ "$READY" -ne 1 ]; then
  echo "llama-server health check timed out:" >&2
  tail -n 40 "$LLAMA_LOG" >&2
  exit 2
fi
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader

if [ "$MODE" = "smoke" ]; then
  SMOKE_FORKS="$OUT/smoke_forks.jsonl"
  python3 - "$FORKS" "$SMOKE_FORKS" <<'PY'
import json, sys
src, dst = sys.argv[1], sys.argv[2]
want = {'miss1_a__dm_div_big-5070#0', 'miss1_a__dm_div_big-1395#0'}
kept = [ln for ln in open(src, encoding='utf-8') if ln.strip() and json.loads(ln)['id'] in want]
assert len(kept) == 2, f'Expected 2 smoke rows, got {len(kept)}'
open(dst, 'w', encoding='utf-8').writelines(kept)
print('Wrote smoke manifest:', [json.loads(l)['id'] for l in kept])
PY
  python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$SMOKE_FORKS" \
    --out "$OUT/smoke_base" --arm base --kind factor_fact --samples 1 --seed 1 --live 2 > "$OUT/smoke_base.log" 2>&1 &
  P1=$!
  python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$SMOKE_FORKS" \
    --out "$OUT/smoke_treat" --arm treat --kind factor_fact --samples 1 --seed 1 --live 2 > "$OUT/smoke_treat.log" 2>&1 &
  P2=$!
  wait "$P1" "$P2"
  echo "=== SMOKE REPORTS ==="
  for d in smoke_base smoke_treat; do
    echo "$d: $(cat "$OUT/$d/report.json")"
  done
  python3 - "$OUT/smoke_treat/records.json" <<'PY'
import json, sys
recs = json.load(open(sys.argv[1], encoding='utf-8'))
for r in recs:
    ff = [e for e in r['events'] if e['kind'] == 'factor fact']
    print(r['id'], 'right=', r['right'], 'finish=', r['finish'], 'cont_toks=', r['continuation_tokens'], 'ff_events=', len(ff))
    assert len(ff) >= 1, f'Missing factor fact event in {r["id"]}'
PY
elif [ "$MODE" = "full" ]; then
  echo "=== FORK 3A: factor_fact (11 rows x 2 seeds x 2 arms) ==="
  python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$FORKS" \
    --out "$OUT/fork3a_base" --arm base --kind factor_fact --samples 2 --seed 1 --live 4 > "$OUT/fork3a_base.log" 2>&1 &
  P1=$!
  python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$FORKS" \
    --out "$OUT/fork3a_treat" --arm treat --kind factor_fact --samples 2 --seed 1 --live 4 > "$OUT/fork3a_treat.log" 2>&1 &
  P2=$!
  wait "$P1" "$P2"
  echo "fork3a_base:  $(cat "$OUT/fork3a_base/report.json")"
  echo "fork3a_treat: $(cat "$OUT/fork3a_treat/report.json")"

  echo "=== FORK 3B: answer_rewind (8 rows x 2 seeds x 2 arms) ==="
  python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$FORKS" \
    --out "$OUT/fork3b_base" --arm base --kind answer_rewind --samples 2 --seed 1 --live 4 > "$OUT/fork3b_base.log" 2>&1 &
  P1=$!
  python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$FORKS" \
    --out "$OUT/fork3b_treat" --arm treat --kind answer_rewind --samples 2 --seed 1 --live 4 > "$OUT/fork3b_treat.log" 2>&1 &
  P2=$!
  wait "$P1" "$P2"
  echo "fork3b_base:  $(cat "$OUT/fork3b_base/report.json")"
  echo "fork3b_treat: $(cat "$OUT/fork3b_treat/report.json")"
elif [ "$MODE" = "fork3bc" ]; then
  echo "=== FORK 3B: answer_rewind (8 rows x 2 seeds x 2 arms) ==="
  python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$FORKS" \
    --out "$OUT/fork3b_base" --arm base --kind answer_rewind --samples 2 --seed 1 --live 4 > "$OUT/fork3b_base.log" 2>&1 &
  P1=$!
  python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$FORKS" \
    --out "$OUT/fork3b_treat" --arm treat --kind answer_rewind --samples 2 --seed 1 --live 4 > "$OUT/fork3b_treat.log" 2>&1 &
  P2=$!
  wait "$P1" "$P2"
  echo "fork3b_base:  $(cat "$OUT/fork3b_base/report.json")"
  echo "fork3b_treat: $(cat "$OUT/fork3b_treat/report.json")"

  echo "=== FORK 3C: loop_trim (16 rows x 2 seeds x 2 arms) ==="
  python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$FORKS" \
    --out "$OUT/fork3c_base" --arm base --kind loop_trim --samples 2 --seed 1 --live 4 > "$OUT/fork3c_base.log" 2>&1 &
  P1=$!
  python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$FORKS" \
    --out "$OUT/fork3c_treat" --arm treat --kind loop_trim --samples 2 --seed 1 --live 4 > "$OUT/fork3c_treat.log" 2>&1 &
  P2=$!
  wait "$P1" "$P2"
  echo "fork3c_base:  $(cat "$OUT/fork3c_base/report.json")"
  echo "fork3c_treat: $(cat "$OUT/fork3c_treat/report.json")"
else
  echo "Unknown MODE=$MODE (expected smoke, full, or fork3bc)" >&2
  exit 1
fi

cleanup
SP=""

echo "=== SERVER STATS ($MODE) ==="
echo "slot LCP picks: $(grep -c 'by LCP' "$LLAMA_LOG" || true)"
echo "slot LRU picks: $(grep -c 'by LRU' "$LLAMA_LOG" || true)"
grep -iE 'error|exceeded|out of memory|assert' "$LLAMA_LOG" | head -n 20 || true

tar -czf /content/stage3_results.tar.gz -C "$(dirname "$OUT")" "$(basename "$OUT")"
ls -lh /content/stage3_results.tar.gz
echo "STAGE3_${MODE^^}_DONE"
