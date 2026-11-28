#!/bin/sh
# The question line's headroom under the neutral prompt line (loop plan, 2026-11-20): one llama-server (build-w4a8-mip; no mip_id, so
# the shim is off: 4B NVFP4 W4A8 · llama.cpp · PC layer tokens), two tir4b arms on it at once with the same rows and seeds:
#   a  = round 10's B without --question-line (values put as text, --think-only)
#   a2 = a again, the same flags and seeds: the noise floor
# Read against pc_search.sh's b and b2 on the same rows and seeds (B = a + --question-line): totals, not pairs (the text parts by run).
#   GPU=0 PORT=8094 CTX=262144 sh scripts/pc/pc_qline.sh ROWS TAG [live per arm, default 5] [samples, default 3]
ROWS=${1:?rows}; TAG=${2:?tag}; LIVE=${3:-5}; SAMPLES=${4:-3}
W=C:/Users/xenod/mip-work/a100
G=C:/Users/xenod/mip-work
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools serve scripts/pc || { echo "uncommitted code"; exit 1; }
OUT=$W/pc/ql-$TAG
mkdir -p $OUT
git rev-parse HEAD > $OUT/commit
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}   # the merged shim (2026-11-29); the old-protocol exe no longer matches the service
GGUF=$G/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=${GPU:-1}; PORT=${PORT:-8093}
NP=$((LIVE * 2 + 1))
CTX=${CTX:-524288}
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
echo "server $SRV $(sha256sum $SRV | cut -c1-16) gguf $GGUF gpu $GPU (PCI index; 1 the RTX 5060 Ti, 0 the RTX 4070 SUPER) np $NP args -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; llama.cpp $(git -C C:/AI/llama.cpp rev-parse --short HEAD)" > $OUT/setup
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
SP=$!
for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
F="--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress --loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768"
FIX="--question-quote --approx-put --answer-rewind 2 --letter-count --long-value --think-only"
C="--model $G/q4b-hf --server http://127.0.0.1:$PORT --rows $ROWS --samples $SAMPLES --seed 1 --ids --live $LIVE ${RESUME:+--resume}"
DEV="MIP_EXPR_DEVICE=cuda MIP_CUDA_RESIDENT=2 CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 MIP_CUDA_DEVICE=0"
env $DEV TIR4B_TIMING=$OUT/a.timing.jsonl python tools/igc/tir4b.py run $C --out $OUT/a $F $FIX > $OUT/a.log 2>&1 &
P1=$!
env $DEV TIR4B_TIMING=$OUT/a2.timing.jsonl python tools/igc/tir4b.py run $C --out $OUT/a2 $F $FIX > $OUT/a2.log 2>&1 &
P2=$!
wait $P1 $P2
kill $SP
wait
for arm in a a2; do
  python -m tools.igc.answer_check $OUT/$arm --rows $ROWS --env D:/Github/Strata/.worktrees/native-qwenputer-p0/.env > $OUT/reader-$arm.log 2>&1
done
for arm in a a2; do echo "$arm $(cat $OUT/$arm/report.json)"; done
echo QL PC DONE
