#!/bin/sh
# A bed 4 first pass on the PC layer (the developer, 2026-11-29: what this machine can run is run here first, to save Colab units): the
# reference arm `control` (the record-only set of smoke_l4.PILOT_RECORD_ONLY: it only counts) on rows rebuilt by bed4_fp_rows.py,
# 2 seeds, through the patched llama-server on the RTX 5060 Ti; then the API reader on this PC. The selection reads only the score bit
# and the finish (per-arm bed plan, section 6): nothing here opens a text.
#   sh scripts/pc/pc_firstpass.sh ROWS TAG [extra tir4b args]
# 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer. SRV: the build of mip-work/build-w4a8-mip2.cmd (worktree C:\AI\llama.cpp-mip2).
# Environment (each unset: the run as before): MIP_CHANNEL_SIGNALS / MIP_CHANNEL_TOKPROB_K are the server's (the engine's per-token
# signals, channel_signals.py; the Search plan 1.4-1.5) and are written into `setup`; NOEXACT=1 drops --exact-score from the arm (a
# suite with no boxed answer, Search plan 1.4); SAMPLES the seeds (2); W the work folder; TRIES the health probes, 2 s apart (90).
ROWS=${1:?rows}; TAG=${2:?tag}; shift 2; MORE="$*"
W=${W:-C:/Users/xenod/mip-work}
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools scripts third_party || { echo "uncommitted code"; exit 1; }
OUT=$W/bed4/fp-$TAG
mkdir -p $OUT
git rev-parse HEAD > $OUT/commit
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}
GGUF=$W/gguf/qwen35-4b-nvfp4-axion.gguf
# GPU 1 = RTX 5060 Ti (default), GPU 0 = RTX 4070 SUPER (the display card: CTX 262144 and few slots, AGENTS.md); each card its own ports
GPU=${GPU:-1}; PORT=${PORT:-$((8093 + 10 * (1 - GPU)))}; MIP_PORT=${MIP_PORT:-$((PORT + 2))}
LIVE=${LIVE:-12}; NP=$((LIVE + 1)); CTX=${CTX:-393216}; SAMPLES=${SAMPLES:-2}
CARD=$([ "$GPU" = 1 ] && echo 'RTX 5060 Ti' || echo 'RTX 4070 SUPER')
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
# ARM: control (default, the record-only set, as before), stack (smoke_l4.STACK, the math best config's flags) or antiloop
# (smoke_l4.ANTILOOP: the loop acts alone on the record-only set, no flag that puts a computed value; modules plan SE2, 2026-12-02:
# the room Search has once the anti-loop acts), or py4a / py4b / py4c (smoke_l4.PY4A-C: PY4's --code-check / --code-steer /
# --code-answer, each alone on the record-only set), or py4b1 / py4b2 / py4b3 (smoke_l4.PY4B1-3: (b) with V1 --code-steer-close,
# V2 --code-raise or V3 --code-repeat, ruling 13), or py4d (smoke_l4.PY4D: py4a with PY4d's --code-return), or py4e / py4de
# (smoke_l4.PY4E / PY4DE: py4a / py4d with PY4e's --code-ban, ruling 15), or py4eal (smoke_l4.PY4E_AL: antiloop with --code-check --code-ban). The arm's records go to $OUT/$ARM, its log to $OUT/$ARM.log. Extra tir4b args
# after TAG are passed to the run and written into `setup` (`extra:`).
ARM=${ARM:-control}
case $ARM in control) SET=PILOT_RECORD_ONLY ;; stack) SET=STACK ;; antiloop) SET=ANTILOOP ;; py4a) SET=PY4A ;; py4b) SET=PY4B ;; py4c) SET=PY4C ;;
  py4b1) SET=PY4B1 ;; py4b2) SET=PY4B2 ;; py4b3) SET=PY4B3 ;; py4d) SET=PY4D ;; py4e) SET=PY4E ;; py4de) SET=PY4DE ;; py4eal) SET=PY4E_AL ;;
  *) echo "ARM must be control, stack, antiloop, py4a, py4b, py4c, py4b1, py4b2, py4b3, py4d, py4e, py4de or py4eal"; exit 1 ;; esac
FLAGS=$(python -c "import importlib.util as u; s=u.spec_from_file_location('s','scripts/colab/smoke_l4.py'); m=u.module_from_spec(s); s.loader.exec_module(m); print(m.$SET)")
[ "${NOEXACT:-0}" = 1 ] && FLAGS=$(echo "$FLAGS" | sed 's/ *--exact-score//')
SIG=""
if [ -n "${MIP_CHANNEL_SIGNALS:-}" ]; then
  export MIP_CHANNEL_SIGNALS; SIG="; signals $MIP_CHANNEL_SIGNALS k ${MIP_CHANNEL_TOKPROB_K:-default}"
  [ -n "${MIP_CHANNEL_TOKPROB_K:-}" ] && export MIP_CHANNEL_TOKPROB_K
fi
echo "server $SRV $(sha256sum $SRV | cut -c1-16) llama.cpp $(git -C $(dirname $SRV)/../.. rev-parse --short HEAD) gguf $GGUF gpu $GPU ($CARD) np $NP -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; MIP_CHANNEL 127.0.0.1:$MIP_PORT; arm $ARM: $FLAGS; extra: $MORE; samples $SAMPLES; rows $ROWS$SIG" > $OUT/setup
python scripts/pc/engine_lock.py acquire --gpu "$GPU" --owner "pc-$TAG" --pid "$(cat /proc/$$/winpid)" --need-bytes-of "$GGUF" || exit 3   # Q4: one engine at a time
trap 'python scripts/pc/engine_lock.py release --gpu "$GPU" --owner "pc-$TAG"' EXIT
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CHANNEL=127.0.0.1:$MIP_PORT $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
SP=$!
for i in $(seq 1 ${TRIES:-90}); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
# the CUDAMathBackend on the arm's own card (CLAUDE.md rule 2: runs set MIP_EXPR_DEVICE=cuda; as pc_search.sh)
MIP_EXPR_DEVICE=cuda MIP_CUDA_RESIDENT=2 CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CUDA_DEVICE=0 \
python tools/igc/tir4b.py run --model $W/q4b-hf --server http://127.0.0.1:$PORT --rows $ROWS --samples $SAMPLES --seed 1 --ids --live $LIVE \
  --out $OUT/$ARM $FLAGS --channel-port $MIP_PORT $MORE > $OUT/$ARM.log 2>&1
echo "tir4b exit $?" >> $OUT/$ARM.log
kill $SP
wait
python -m tools.igc.answer_check $OUT/$ARM --rows $ROWS --env ${READER_ENV:-D:/Github/mip-research/.env} > $OUT/reader.log 2>&1
echo "reader exit $?" >> $OUT/reader.log
tail -3 $OUT/$ARM.log; tail -4 $OUT/reader.log
echo FIRSTPASS DONE
