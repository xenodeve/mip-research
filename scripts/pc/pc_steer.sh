#!/bin/sh
# Steering among the model's own candidates (the developer, 2026-11-15) on the PC layer: one patched llama-server (build-w4a8-mip with
# the two-kind shim, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer), two tir4b arms on it at once with the same rows and seeds:
#   b  = round 10's B exactly (values put as text, --think-only); its requests carry no mip_id, so the shim is off for them
#   cs = b's flags without --think-only, through the token channel (--channel): values steered in the thinking and the final answer
#        (raised among the model's candidates, inserted and forced when none spells it), and after the fixed-question line
#        --steer-close (`</think>` raised at a line end when it is a candidate) (--steer-box, the box's value, removed 2026-11-29)
# MIP computes on the CUDAMathBackend (the 5060 Ti). Then the API reader on both.
#   sh scripts/pc/pc_steer.sh ROWS TAG [live per arm, default 5] [extra tir4b args]
ROWS=${1:?rows}; TAG=${2:?tag}; LIVE=${3:-5}; shift 3 2>/dev/null; MORE="$*"
W=C:/Users/xenod/mip-work/a100
G=C:/Users/xenod/mip-work
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools serve scripts/pc || { echo "uncommitted code"; exit 1; }
OUT=$W/pc/st-$TAG
mkdir -p $OUT
git rev-parse HEAD > $OUT/commit
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}   # the merged shim (2026-11-29); the old-protocol exe no longer matches the service
GGUF=$G/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=${GPU:-1}; PORT=${PORT:-8093}; MIP_PORT=$((PORT + 2))
NP=$((LIVE * 2 + 1))
CTX=${CTX:-524288}
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
echo "server $SRV $(sha256sum $SRV | cut -c1-16) gguf $GGUF gpu $GPU (PCI index; 1 the RTX 5060 Ti, 0 the RTX 4070 SUPER) np $NP args -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; MIP_CHANNEL 127.0.0.1:$MIP_PORT; llama.cpp $(git -C C:/AI/llama.cpp rev-parse --short HEAD)" > $OUT/setup
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CHANNEL=127.0.0.1:$MIP_PORT $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
SP=$!
for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
F="--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress --loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768"
FIX="--question-quote --approx-put --answer-rewind 2 --letter-count --question-line --long-value"
C="--model $G/q4b-hf --server http://127.0.0.1:$PORT --rows $ROWS --samples 2 --seed 1 --ids --live $LIVE ${RESUME:+--resume} $MORE"
DEV="MIP_EXPR_DEVICE=cuda MIP_CUDA_RESIDENT=2 CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 MIP_CUDA_DEVICE=0"
env $DEV TIR4B_TIMING=$OUT/b.timing.jsonl python tools/igc/tir4b.py run $C --out $OUT/b $F $FIX --think-only > $OUT/b.log 2>&1 &
P1=$!
env $DEV TIR4B_TIMING=$OUT/cs.timing.jsonl python tools/igc/tir4b.py run $C --out $OUT/cs $F $FIX --channel --channel-port $MIP_PORT \
  --steer-close > $OUT/cs.log 2>&1 &
P2=$!
wait $P1 $P2
kill $SP
wait
for arm in b cs; do
  python -m tools.igc.answer_check $OUT/$arm --rows $ROWS --env D:/Github/Strata/.worktrees/native-qwenputer-p0/.env > $OUT/reader-$arm.log 2>&1
done
for arm in b cs; do echo "$arm $(cat $OUT/$arm/report.json)"; done
grep -c "mip-channel: no plan" $OUT/llama.log
echo ST PC DONE
