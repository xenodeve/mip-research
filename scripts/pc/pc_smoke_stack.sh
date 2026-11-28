#!/bin/sh
# The session-3 stack (scripts/colab/smoke_l4.py STACK, the one source of the flags) through the token channel on a real llama-server, on
# the RTX 5060 Ti: does the shim built from third_party/llama.cpp/mip-channel.patch work inside the server (hello, plans, steered
# values, no service errors, no `no plan` in the server log)? A smoke, not a measurement.
#   sh scripts/pc/pc_smoke_stack.sh ROWS TAG [extra tir4b args, e.g. --limit 2 --samples 1]
# 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer. SRV: the build of mip-work/build-w4a8-mip2.cmd (worktree C:\AI\llama.cpp-mip2).
ROWS=${1:?rows}; TAG=${2:?tag}; shift 2; MORE="$*"
W=C:/Users/xenod/mip-work/a100
G=C:/Users/xenod/mip-work
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools scripts third_party || { echo "uncommitted code"; exit 1; }
OUT=$W/pc/smoke-stack-$TAG
mkdir -p $OUT
git rev-parse HEAD > $OUT/commit
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}
GGUF=$G/gguf/qwen35-4b-nvfp4-axion.gguf
PORT=8093; MIP_PORT=8095; NP=${NP:-4}; CTX=${CTX:-262144}
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
STACK=$(python -c "import importlib.util as u; s=u.spec_from_file_location('s','scripts/colab/smoke_l4.py'); m=u.module_from_spec(s); s.loader.exec_module(m); print(m.STACK)")
echo "server $SRV $(sha256sum $SRV | cut -c1-16) llama.cpp $(git -C $(dirname $SRV)/../.. rev-parse --short HEAD) gguf $GGUF gpu 1 (RTX 5060 Ti) np $NP -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; MIP_CHANNEL 127.0.0.1:$MIP_PORT; flags $STACK" > $OUT/setup
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 MIP_CHANNEL=127.0.0.1:$MIP_PORT $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
SP=$!
for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
python tools/igc/tir4b.py run --model $G/q4b-hf --server http://127.0.0.1:$PORT --rows $ROWS --seed 1 --ids --live $NP \
  --out $OUT/s $STACK --channel-port $MIP_PORT $MORE > $OUT/s.log 2>&1
echo "tir4b exit $?" >> $OUT/s.log
kill $SP
wait
cat $OUT/s/report.json 2>/dev/null | head -c 3000; echo
grep -c "mip-channel: no plan" $OUT/llama.log
grep -i "mip-channel" $OUT/llama.log | head -5
echo SMOKE DONE
