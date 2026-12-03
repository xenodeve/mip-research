#!/bin/sh
# Finish a fork arm that stopped part way (scripts/pc/fork_resume.py), on ONE card of the PC layer, same server config as
# scripts/pc/ff_fork_run.sh (MIP_CHANNEL unset; label "fork at the act, stack's flags without the channel"), then the API reader on
# the whole arm, accepted only with 0 HTTP errors.
#   GPU=0 SAMPLES=4 LIVE=4 ARM=base [DONE=dir WHOLE=dir] sh scripts/pc/ff_fork_resume.sh FORKS TAG
# LIVE: 4 on the 4070 SUPER (262,144 KV pool); 8 long continuations filled the pool and the server re-read 47k-token prompts in turn with no answer ending for 40 min (2026-11-30 19:49-20:28).
# 4B NVFP4 W4A8 · llama.cpp+MIP (stock path, no channel) · PC layer.
FORKS=${1:?forks}; TAG=${2:?tag}; ARM=${ARM:?arm}
W=C:/Users/xenod/mip-work
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools scripts third_party || { echo "uncommitted code"; exit 1; }
OUT=$W/bed4/fork-$TAG; DONE=${DONE:-$ARM}; WHOLE=${WHOLE:-$ARM-whole}   # DONE: the stopped dir; WHOLE: where the whole arm goes
git rev-parse HEAD > $OUT/commit-resume-$ARM
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}
GGUF=$W/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=${GPU:-0}; PORT=${PORT:-$((8097 + 10 * (1 - GPU)))}
if [ "$GPU" = 1 ]; then CTX=${CTX:-393216}; CARD='RTX 5060 Ti'; else CTX=${CTX:-262144}; CARD='RTX 4070 SUPER'; fi
LIVE=${LIVE:-4}; NP=$((LIVE + 1)); SAMPLES=${SAMPLES:-4}
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
echo "resume $ARM: server $SRV $(sha256sum $SRV | cut -c1-16) gpu $GPU ($CARD) np $NP -c $CTX; MIP_CHANNEL unset; live $LIVE" >> $OUT/setup
env -u MIP_CHANNEL CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama-resume-$ARM.log 2>&1 &
SP=$!
for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
python scripts/pc/fork_resume.py --done $OUT/$DONE --out $OUT/$WHOLE --model $W/q4b-hf --server http://127.0.0.1:$PORT \
  --forks $FORKS --arm $ARM --kind factor_fact --samples $SAMPLES --seed 1 --live $LIVE > $OUT/$WHOLE-resume.log 2>&1
echo "$ARM resume: exit $?" >> $OUT.out
kill $SP; wait $SP 2>/dev/null
PYTHONIOENCODING=utf-8 python -m tools.igc.answer_check $OUT/$WHOLE --rows $FORKS --env D:/Github/mip-research/.env > $OUT/reader-$WHOLE.log 2>&1
echo "$WHOLE: reader exit $? http_errors $(grep -c HTTPError $OUT/reader-$WHOLE.log)" >> $OUT.out
echo "RESUME DONE" >> $OUT.out
