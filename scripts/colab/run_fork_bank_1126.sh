#!/usr/bin/env bash
# The fork bank of 2026-11-26 (master plan T11): B (--verified-candidate-close) and C (--wrong-path) at their stored places, each arm
# beside the arm without it, same seeds (4B NVFP4 W4A8 · llama.cpp sm_89; the prefixes come from development rows, built by
# scripts/pc/fork_bank_1126.py, manifest results/token-channel/fork-bank-1126.json). Built, not run.
# MODE=smoke: 1 prefix of each kind, 1 sample per arm (the act lands, records come back).
# MODE=behaviour (Colab session 3's stage `fb`, a behaviour test, not a gain; docs/plans/2026-11-26-colab-session3-plan.md): B the
#   arms treat and write on every B prefix of the bank (the manifest's counts), 1 sample, 8 in flight (what the model does after the close: answers with
#   its own verified value, re-opens the work, or loops; `write` generates nothing); C base, check, fact and sentence on the 2
#   prefixes, 1 sample, 2 in flight per arm (does the false value come back, does the act draw re-checks or a loop). B's `base` (the
#   gain's comparison, about half of the full bank's tokens) is left out by default; session 3's stage `fb` passes
#   B_ARMS='base treat write' (2026-11-27: B paired).
# MODE=full: B every prefix x 4 samples x {base, treat, write}; C 2 prefixes x 6 samples x {base, check, fact, sentence} (the design
#   doc's plan; about 1.23M tokens by the manifest's estimates).
# Each kind's arms, samples and answers in flight per arm can be set apart: B_ARMS, B_SAMPLES, B_LIVE, C_ARMS, C_SAMPLES, C_LIVE. The
# arms of one kind run at once; NP (the server's slots) is one for every answer in flight of the larger kind, and a spare (AGENTS.md,
# the PC layer: a slot for every answer in flight).
# The act is applied once at the cut as text, the rest runs under the stored arm's own flags with the loop and answer closes, no
# channel (as stage 3's forks): the server is the MIP build with no MIP_CHANNEL (stock behaviour, Gate 1 of 2026-11-26) or the stock
# build (SRV).
# Adoption (AGENTS.md, "A path proved false may be named false"): each C variant is reported as its own arm beside `base`; a variant
# that turns a right answer wrong is not adopted; `check` is the General Style's candidate (the model's own manner, 2026-11-26),
# `fact` and `sentence` (software's voice) the comparisons; read with scripts/pc/fork_bank_read.py: the answer, and re-check
# words and loops after the act.
# DRY_RUN=1: print the mode, the slots and one `fork_probe <kind>_<arm>:` line per arm, and start nothing.
set -euo pipefail

WORK="${WORK:-/content/mip-work}"
REPO="${REPO:-/content/mip-research}"
FORKS="${FORKS:-/content/fork-bank-1126/forks.jsonl}"
OUT="${OUT:-/content/fork_bank_1126_out}"
MODE="${MODE:-full}"
PORT="${PORT:-8093}"
CTX="${CTX:-524288}"
DRY_RUN="${DRY_RUN:-0}"

case "$MODE" in
  smoke)     dB_ARMS="base treat write"; dB_S=1; dB_L=1; dC_ARMS="base check fact sentence"; dC_S=1; dC_L=1 ;;
  behaviour) dB_ARMS="treat write";      dB_S=1; dB_L=8; dC_ARMS="base check fact sentence"; dC_S=1; dC_L=2 ;;
  full)      dB_ARMS="base treat write"; dB_S=4; dB_L=3; dC_ARMS="base check fact sentence"; dC_S=6; dC_L=3 ;;
  *) echo "Unknown MODE=$MODE (expected smoke, behaviour or full)" >&2; exit 1 ;;
esac
B_ARMS="${B_ARMS:-$dB_ARMS}"; B_SAMPLES="${B_SAMPLES:-$dB_S}"; B_LIVE="${B_LIVE:-$dB_L}"
C_ARMS="${C_ARMS:-$dC_ARMS}"; C_SAMPLES="${C_SAMPLES:-$dC_S}"; C_LIVE="${C_LIVE:-$dC_L}"
# A kind with no prefix in the bank runs no arm (the round-4 regated bank forks-gated-r4.jsonl holds B 6, C 0: fork_probe refuses a
# kind with no rows, and `wait` with no pid would wait for the server). Read from the bank when it is readable here (on the VM, and
# in a dry run given the local file); an unreadable bank changes nothing (the arms print as set).
kind_rows() {
  if [ -r "$FORKS" ]; then grep -c "\"fork_kind\": \"$1\"" "$FORKS" || true; else echo '?'; fi
}
if [ "$(kind_rows verified_close)" = 0 ]; then echo "no verified_close prefix in $FORKS: B runs no arm" >&2; B_ARMS=""; fi
if [ "$(kind_rows wrong_path)" = 0 ]; then echo "no wrong_path prefix in $FORKS: C runs no arm" >&2; C_ARMS=""; fi

gen_arms() {   # the arms of a kind that generate (`write` writes the verified value and generates nothing)
  local n=0
  for arm in $1; do [ "$arm" = "write" ] || n=$(( n + 1 )); done
  echo "$n"
}
B_FLIGHT=$(( $(gen_arms "$B_ARMS") * B_LIVE ))
C_FLIGHT=$(( $(gen_arms "$C_ARMS") * C_LIVE ))
if [ "$B_FLIGHT" -ge "$C_FLIGHT" ]; then FLIGHT="$B_FLIGHT"; else FLIGHT="$C_FLIGHT"; fi
NP="${NP:-$(( FLIGHT + 1 ))}"

SRV="${SRV:-$WORK/bin/llama-server}"
GGUF="${GGUF:-$WORK/qwen35-4b-nvfp4-axion.gguf}"
TOK="${TOK:-$WORK/q4b-hf}"

probe_cmd() {   # kind samples live arm [forks] -> the fork_probe command line, into the array CMD
  CMD=(python3 tools/igc/fork_probe.py --model "$TOK" --server "http://127.0.0.1:$PORT" --forks "${5:-$FORKS}"
       --out "$OUT/${1}_${4}" --arm "$4" --kind "$1" --samples "$2" --seed 1 --live "$3")
}

if [ "$DRY_RUN" = 1 ]; then
  echo "mode=$MODE np=$NP flight=$FLIGHT ctx=$CTX srv=$SRV forks=$FORKS"
  for arm in $B_ARMS; do probe_cmd verified_close "$B_SAMPLES" "$B_LIVE" "$arm"; printf 'fork_probe verified_close_%s:' "$arm"; printf ' %q' "${CMD[@]:2}"; echo; done
  for arm in $C_ARMS; do probe_cmd wrong_path "$C_SAMPLES" "$C_LIVE" "$arm"; printf 'fork_probe wrong_path_%s:' "$arm"; printf ' %q' "${CMD[@]:2}"; echo; done
  exit 0
fi

cd "$REPO"
export PYTHONPATH="$REPO"
export PYTHONIOENCODING=utf-8
export PYTHONUNBUFFERED=1
export LD_LIBRARY_PATH="$(dirname "$SRV"):$WORK/bin:${LD_LIBRARY_PATH:-}"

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

COMMIT="$(git -C "$REPO" rev-parse HEAD 2>/dev/null || cat "$REPO/BUNDLE_COMMIT" 2>/dev/null || echo unknown)"
sha256sum "$SRV" | tee "$OUT/setup-${MODE}.txt"
sha256sum "$FORKS" | tee -a "$OUT/setup-${MODE}.txt"
echo "mode=$MODE ctx=$CTX np=$NP B=[$B_ARMS] x$B_SAMPLES live $B_LIVE C=[$C_ARMS] x$C_SAMPLES live $C_LIVE gguf=$GGUF tok=$TOK commit=$COMMIT" \
  | tee -a "$OUT/setup-${MODE}.txt"

env -u MIP_CHANNEL "$SRV" -m "$GGUF" -ngl 999 -c "$CTX" -np "$NP" -kvu -fa on --no-cache-idle-slots \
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

run_arms() {   # kind samples live forks arm...
  local kind="$1" samples="$2" live="$3" forks="$4"
  shift 4
  if [ "$#" -eq 0 ]; then echo "${kind}: no arm to run"; return 0; fi
  local pids=()
  for arm in "$@"; do
    probe_cmd "$kind" "$samples" "$live" "$arm" "$forks"
    "${CMD[@]}" > "$OUT/${kind}_${arm}.log" 2>&1 &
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
  # shellcheck disable=SC2086
  run_arms verified_close "$B_SAMPLES" "$B_LIVE" "$SMOKE_FORKS" $B_ARMS
  # shellcheck disable=SC2086
  run_arms wrong_path "$C_SAMPLES" "$C_LIVE" "$SMOKE_FORKS" $C_ARMS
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
else
  echo "=== B: verified_close ($B_ARMS; $B_SAMPLES sample(s), $B_LIVE in flight per arm; write: --system-route (b), no tokens) ==="
  # shellcheck disable=SC2086
  run_arms verified_close "$B_SAMPLES" "$B_LIVE" "$FORKS" $B_ARMS
  echo "=== C: wrong_path ($C_ARMS; $C_SAMPLES sample(s), $C_LIVE in flight per arm) ==="
  # shellcheck disable=SC2086
  run_arms wrong_path "$C_SAMPLES" "$C_LIVE" "$FORKS" $C_ARMS
fi
