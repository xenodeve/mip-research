#!/bin/sh
# The working after the question line (--question-work, docs/plans/2026-11-13-round10.md "The working after the question line"), on the
# PC layer: one patched llama-server (build-w4a8-mip, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, the build round 10 ran on), two tir4b
# arms on it at once with the same rows and seeds, both text puts (no channel):
#   b  = round 10's B exactly (round 9's General + --think-only + the round 9 fixes + --question-line + --long-value)
#   bw = b + --question-work: after the line `expr = value`, the working software computed, one `a op b = c` per operation
#   bc = b + --question-close: the thinking closed right after the line, the model writes the final answer at once (2026-11-15)
# Every arm computes on the CUDAMathBackend (MIP_EXPR_DEVICE=cuda, resident on the 5060 Ti); the working's own lines are Python's Fraction
# (the reference). Then the API reader on both, and scripts/pc/qwork_read.py: gate 3 on bw's working, the tokens after the start, pairs.
#   sh scripts/pc/pc_qwork.sh ROWS TAG [live per arm, default 5] [extra tir4b args]
ROWS=${1:?rows}; TAG=${2:?tag}; LIVE=${3:-5}; shift 3 2>/dev/null; MORE="$*"
W=C:/Users/xenod/mip-work/a100
G=C:/Users/xenod/mip-work
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools serve scripts/pc || { echo "uncommitted code"; exit 1; }
OUT=$W/pc/qw-$TAG
mkdir -p $OUT
git rev-parse HEAD > $OUT/commit
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}   # the merged shim (2026-11-29); the old-protocol exe no longer matches the service
GGUF=$G/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=${GPU:-1}; PORT=${PORT:-8093}
# every answer in flight has a slot of its own and idle slots are never cleared (--no-cache-idle-slots, AGENTS.md "The PC layer")
NP=$((LIVE * 3 + 1))
# under -kvu, -c is ONE KV pool shared by every slot; a full pool now waits and resends (3e4afee)
CTX=${CTX:-524288}
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
echo "server $SRV $(sha256sum $SRV | cut -c1-16) gguf $GGUF gpu $GPU (PCI index; 1 the RTX 5060 Ti, 0 the RTX 4070 SUPER) np $NP args -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; llama.cpp $(git -C C:/AI/llama.cpp rev-parse --short HEAD)" > $OUT/setup
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
SP=$!
for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
F="--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress --loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768"
FIX="--think-only --question-quote --approx-put --answer-rewind 2 --letter-count --question-line --long-value"
C="--model $G/q4b-hf --server http://127.0.0.1:$PORT --rows $ROWS --samples 2 --seed 1 --ids --live $LIVE ${RESUME:+--resume} $MORE"
DEV="MIP_EXPR_DEVICE=cuda MIP_CUDA_RESIDENT=2 CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 MIP_CUDA_DEVICE=0"
env $DEV TIR4B_TIMING=$OUT/b.timing.jsonl python tools/igc/tir4b.py run $C --out $OUT/b $F $FIX > $OUT/b.log 2>&1 &
P1=$!
env $DEV TIR4B_TIMING=$OUT/bw.timing.jsonl python tools/igc/tir4b.py run $C --out $OUT/bw $F $FIX --question-work > $OUT/bw.log 2>&1 &
P2=$!
env $DEV TIR4B_TIMING=$OUT/bc.timing.jsonl python tools/igc/tir4b.py run $C --out $OUT/bc $F $FIX --question-close > $OUT/bc.log 2>&1 &
P3=$!
wait $P1 $P2 $P3
kill $SP
wait
for arm in b bw bc; do
  python -m tools.igc.answer_check $OUT/$arm --rows $ROWS --env D:/Github/Strata/.worktrees/native-qwenputer-p0/.env > $OUT/reader-$arm.log 2>&1
done
for arm in b bw bc; do echo "$arm $(cat $OUT/$arm/report.json)"; tail -2 $OUT/reader-$arm.log; done
python scripts/pc/qwork_read.py $OUT $ROWS > $OUT/read.txt 2>&1; tail -12 $OUT/read.txt
echo QW PC DONE
