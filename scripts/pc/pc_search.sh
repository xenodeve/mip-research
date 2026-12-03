#!/bin/sh
# --search-bound on the PC layer (loop plan, 2026-11-15): one llama-server (build-w4a8-mip; the requests carry no mip_id, so the shim is
# off: 4B NVFP4 W4A8 · llama.cpp · PC layer tokens), three tir4b arms on it at once with the same rows and seeds:
#   b  = round 10's B exactly (values put as text, --think-only)
#   b2 = b again, the same flags and seeds: B against B on the same pairs is the noise floor the comparison is read against
#   sb = b + --search-bound: a trial division of N gone past sqrt(N) gets its result put, exact (`$12301$ is prime.`), then the phase's
#        close (the loop close in the thinking, the answer close in the final answer)
# MIP computes on the CUDAMathBackend (the 5060 Ti). Then the API reader on each.
#   GPU=1 PORT=8093 CTX=524288 sh scripts/pc/pc_search.sh ROWS TAG [live per arm, default 5] [samples, default 3]
ROWS=${1:?rows}; TAG=${2:?tag}; LIVE=${3:-5}; SAMPLES=${4:-3}
W=C:/Users/xenod/mip-work/a100
G=C:/Users/xenod/mip-work
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools serve scripts/pc || { echo "uncommitted code"; exit 1; }
OUT=$W/pc/sb-$TAG
mkdir -p $OUT
git rev-parse HEAD > $OUT/commit
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}   # the merged shim (2026-11-29); the old-protocol exe no longer matches the service
GGUF=$G/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=${GPU:-1}; PORT=${PORT:-8093}
NP=$((LIVE * 3 + 1))
CTX=${CTX:-524288}
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
echo "server $SRV $(sha256sum $SRV | cut -c1-16) gguf $GGUF gpu $GPU (PCI index; 1 the RTX 5060 Ti, 0 the RTX 4070 SUPER) np $NP args -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; llama.cpp $(git -C C:/AI/llama.cpp rev-parse --short HEAD)" > $OUT/setup
python scripts/pc/engine_lock.py acquire --gpu "$GPU" --owner "pc-$TAG" --pid "$(cat /proc/$$/winpid)" --need-bytes-of "$GGUF" || exit 3   # Q4: one engine at a time
trap 'python scripts/pc/engine_lock.py release --gpu "$GPU" --owner "pc-$TAG"' EXIT
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
SP=$!
for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
F="--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress --loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768"
FIX="--question-quote --approx-put --answer-rewind 2 --letter-count --question-line --long-value --think-only"
C="--model $G/q4b-hf --server http://127.0.0.1:$PORT --rows $ROWS --samples $SAMPLES --seed 1 --ids --live $LIVE ${RESUME:+--resume}"
DEV="MIP_EXPR_DEVICE=cuda MIP_CUDA_RESIDENT=2 CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 MIP_CUDA_DEVICE=0"
env $DEV TIR4B_TIMING=$OUT/b.timing.jsonl python tools/igc/tir4b.py run $C --out $OUT/b $F $FIX > $OUT/b.log 2>&1 &
P1=$!
env $DEV TIR4B_TIMING=$OUT/b2.timing.jsonl python tools/igc/tir4b.py run $C --out $OUT/b2 $F $FIX > $OUT/b2.log 2>&1 &
P3=$!
env $DEV TIR4B_TIMING=$OUT/sb.timing.jsonl python tools/igc/tir4b.py run $C --out $OUT/sb $F $FIX --search-bound > $OUT/sb.log 2>&1 &
P2=$!
wait $P1 $P2 $P3
kill $SP
wait
for arm in b b2 sb; do
  python -m tools.igc.answer_check $OUT/$arm --rows $ROWS --env ${READER_ENV:-D:/Github/mip-research/.env} > $OUT/reader-$arm.log 2>&1
done
for arm in b b2 sb; do echo "$arm $(cat $OUT/$arm/report.json)"; done
echo SB PC DONE
