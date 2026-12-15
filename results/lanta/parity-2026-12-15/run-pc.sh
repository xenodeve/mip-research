#!/bin/bash
# PC half of the greedy parity (LANTA A100 job 6808346): frozen PC server, same flags, GPU 1, engine lock, 3 prompts x 400.
REPO=D:/Github/mip-research; D=C:/Users/xenod/mip-work/lanta-parity
SRV=C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe; GGUF=C:/Users/xenod/mip-work/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=1; OWNER=mip-lanta-parity; PORT=18346
echo "server $(sha256sum $SRV | cut -c1-16) gguf $(sha256sum $GGUF | cut -c1-16)" > $D/setup
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
python $REPO/scripts/pc/engine_lock.py acquire --gpu $GPU --owner $OWNER --pid "$(cat /proc/$$/winpid)" --need-bytes-of "$GGUF" || { echo "engine lock refused"; exit 3; }
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU $SRV -m $GGUF -ngl 999 -c 262144 -np 5 -kvu -fa on -ctk q8_0 -ctv q8_0 \
  --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $D/llama.log 2>&1 &
SP=$!
trap "kill $SP 2>/dev/null; python $REPO/scripts/pc/engine_lock.py release --gpu $GPU --owner $OWNER" EXIT INT TERM
for i in $(seq 1 150); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo SERVER_DOWN; tail -20 $D/llama.log; exit 1; }
python $D/greedy_parity.py http://127.0.0.1:$PORT $D/parity-pc.json; rc=$?
echo "probe rc=$rc"; exit $rc
