#!/usr/bin/env bash
# The fork bank of 2026-11-26 (master plan T11): B (--verified-candidate-close) and C (--wrong-path) at their stored places, each arm
# beside the arm without it, same seeds (4B NVFP4 W4A8 · llama.cpp sm_89; the prefixes come from development rows, built by
# scripts/pc/fork_bank_1126.py, manifest results/token-channel/fork-bank-1126.json). Built, not run.
# MODE=smoke: 1 prefix of each kind, 1 sample per arm (the act lands, records come back). MODE=full: B 21 prefixes x 4 samples x
# {base, treat}; C 2 prefixes x 6 samples x {base, fact, reason} (the design doc's plan). The act is applied once at the cut as
# text, the rest runs under the stored arm's own flags with the loop and answer closes, no channel (as stage 3's forks).
# Adoption (AGENTS.md, "A path proved false may be named false"): each C variant is reported as its own arm beside `base`; a variant
# that turns a right answer wrong is not adopted; `check` is the General Style's candidate (the model's own manner, 2026-11-26),
# `fact` and `sentence` (software's voice) the comparisons; read with scripts/pc/fork_bank_read.py: the answer, and re-check
# words and loops after the act.
set -euo pipefail

WORK="${WORK:-/content/mip-work}"
REPO="${REPO:-/content/mip-research}"
FORKS="${FORKS:-/content/fork-bank-1126/forks.jsonl}"
OUT="${OUT:-/content/fork_bank_1126_out}"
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
sha256sum "$FORKS" | tee -a "$OUT/setup-${MODE}.txt"
echo "mode=$MODE ctx=$CTX np=$NP gguf=$GGUF tok=$TOK commit=$(git -C "$REPO" rev-parse HEAD)" | tee -a "$OUT/setup-${MODE}.txt"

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

run_arms() {   # kind samples forks arm...
  local kind="$1" samples="$2" forks="$3"
  shift 3
  local pids=()
  for arm in "$@"; do
    python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "$forks" \
      --out "$OUT/${kind}_${arm}" --arm "$arm" --kind "$kind" --samples "$samples" --seed 1 --live 3 > "$OUT/${kind}_${arm}.log" 2>&1 &
    pids+=($!)
  done
  wait "${pids[@]}"
  for arm in "$@"; do
    echo "${kind}_${arm}: $(cat "$OUT/${kind}_${arm}/report.json")"
  done
}

if [ "$MODE" = "smoke" ]; then
  SMOKE_FORKS="$OUT/smoke_forks.jsonl"
  python3 - "$FORKS" "$SMOKE_FORKS" <<'PY'
import json, sys
src, dst = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(src, encoding='utf-8') if l.strip()]
kept = []
for kind in ('verified_close', 'wrong_path'):
    k = [r for r in rows if r['fork_kind'] == kind]
    k.sort(key=lambda r: (r['orig_right'], len(r['prefix_ids'])))   # a wrong answer first, the shortest prefix
    kept.append(k[0])
open(dst, 'w', encoding='utf-8').writelines(json.dumps(r) + '\n' for r in kept)
print('smoke prefixes:', [r['id'] for r in kept])
PY
  run_arms verified_close 1 "$SMOKE_FORKS" base treat write
  run_arms wrong_path 1 "$SMOKE_FORKS" base check fact sentence
  python3 - "$OUT" <<'PY'
import json, sys
out = sys.argv[1]
for name, want in (('verified_close_treat', 'verified candidate close'), ('wrong_path_fact', 'wrong path (fact)'),
                   ('wrong_path_check', 'wrong path (check)'), ('wrong_path_sentence', 'wrong path (sentence)')):
    recs = json.load(open(f'{out}/{name}/records.json', encoding='utf-8'))
    for r in recs:
        n = sum(1 for e in r['events'] if e['kind'] == want)
        print(name, r['id'], 'right=', r['right'], 'finish=', r['finish'], 'cont=', r['continuation_tokens'], 'act=', n)
        assert n == 1, f'the act {want} missing in {r["id"]}'
PY
elif [ "$MODE" = "full" ]; then
  echo "=== B: verified_close (21 prefixes x 4 samples x {base, treat, write}; write: --system-route (b), no tokens) ==="
  run_arms verified_close 4 "$FORKS" base treat write
  echo "=== C: wrong_path (2 prefixes x 6 samples x {base, check, fact, sentence}) ==="
  run_arms wrong_path 6 "$FORKS" base check fact sentence
else
  echo "Unknown MODE=$MODE (expected smoke or full)" >&2
  exit 1
fi
