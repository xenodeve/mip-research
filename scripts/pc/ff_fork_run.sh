#!/bin/sh
# The `st-factor-fact` fork test on ONE card of the PC layer (master plan T11; the 08:20 room rule): every prefix of the bank
# (scripts/pc/ff_fork_bank.py) continued SAMPLES times without the act (`base`) and with it (`treat`), same seeds, both arms at once
# on one server (a slot for every answer in flight). tools/igc/fork_probe.py --kind factor_fact runs the stored stack's own flags
# with no channel (its build_arm: channel off, answer_rewind 0, loop_trim off), so the server runs with MIP_CHANNEL unset: the
# label is "fork at the act, stack's flags without the channel". Then the API reader on both arms, accepted only with 0 HTTP errors.
#   GPU=0 SAMPLES=4 sh scripts/pc/ff_fork_run.sh FORKS.jsonl TAG
# 4B NVFP4 W4A8 · llama.cpp+MIP (stock path, no channel) · PC layer.
FORKS=${1:?forks}; TAG=${2:?tag}
W=C:/Users/xenod/mip-work
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools scripts third_party || { echo "uncommitted code"; exit 1; }
OUT=$W/bed4/fork-$TAG
mkdir -p $OUT
git rev-parse HEAD > $OUT/commit
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}
GGUF=$W/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=${GPU:-0}; PORT=${PORT:-$((8097 + 10 * (1 - GPU)))}
if [ "$GPU" = 1 ]; then CTX=${CTX:-393216}; CARD='RTX 5060 Ti'; else CTX=${CTX:-262144}; CARD='RTX 4070 SUPER'; fi
LIVE=${LIVE:-3}; NP=$((2 * LIVE + 1)); SAMPLES=${SAMPLES:-4}
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
echo "server $SRV $(sha256sum $SRV | cut -c1-16) gguf $GGUF gpu $GPU ($CARD) np $NP -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; MIP_CHANNEL unset; forks $FORKS $(sha256sum $FORKS | cut -c1-16); samples $SAMPLES; live $LIVE per arm" > $OUT/setup
env -u MIP_CHANNEL CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
SP=$!
for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
nvidia-smi --query-gpu=index,name,memory.used,memory.total --format=csv,noheader >> $OUT/setup
for arm in base treat; do
  python -m tools.igc.fork_probe --model $W/q4b-hf --server http://127.0.0.1:$PORT --forks $FORKS --out $OUT/$arm --arm $arm \
    --kind factor_fact --samples $SAMPLES --seed 1 --live $LIVE > $OUT/$arm.log 2>&1 &
  eval "P_$arm=\$!"
done
wait $P_base; echo "base: fork_probe exit $?" >> $OUT.out
wait $P_treat; echo "treat: fork_probe exit $?" >> $OUT.out
kill $SP; wait $SP 2>/dev/null
for arm in base treat; do
  PYTHONIOENCODING=utf-8 python -m tools.igc.answer_check $OUT/$arm --rows $FORKS --env D:/Github/mip-research/.env > $OUT/reader-$arm.log 2>&1
  echo "$arm: reader exit $? http_errors $(grep -c HTTPError $OUT/reader-$arm.log)" >> $OUT.out
done
echo "FORK DONE" >> $OUT.out
