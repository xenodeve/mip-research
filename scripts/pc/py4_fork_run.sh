#!/bin/sh
# PY4's fork test at the act on the PC layer (modules master plan PY4: "a fork test at the act"): the bank of
# scripts/pc/py4_fork_bank.py (a control arm's stored answers cut at the first act of (a) --code-check and (b) --code-steer), each
# arm of tools/igc/fork_probe.py's kind `code` in turn on one llama-server with the MIP channel (build-w4a8-mip, MIP_CHANNEL set),
# the same forks, prompt and seeds:
#   none   the prefix continued, nothing done (the reference of the act)
#   act    the act applied once through the live driver: (a) a close (trust gate, form `program output`) or a step back with the box
#          value steered; (b) the step back with the box value steered (kind `code output`, raised or inserted and forced)
# Then the API reader on each. A GPU run: the nine-item report and its own yes first. 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer.
#   GPU=1 PORT=8093 sh scripts/pc/py4_fork_run.sh TAG [samples, default 2] [live, default 8]
# The bank first (CPU, the box cached by py4_replay):
#   MIP_TOK=$W/q4b-hf python scripts/pc/py4_fork_bank.py --arm-dirs $W/bed4/fp-py3-0{1,2,3,4}/control \
#     --rows $W/modules-cpu/py2/bed-py3-0{1,2,3,4}.jsonl --box-cache $W/modules-cpu/py4/box.json \
#     --bank $W/modules-cpu/py4/fork-bank.jsonl --out results/modules-1201/py4-fork-bank.json
TAG=${1:?tag}; SAMPLES=${2:-2}; LIVE=${3:-8}
W=${W:-C:/Users/xenod/mip-work}
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools scripts/pc || { echo "uncommitted code"; exit 1; }
BANK=${BANK:-$W/modules-cpu/py4/fork-bank.jsonl}
OUT=$W/modules-cpu/py4/fork-$TAG
mkdir -p $OUT
git rev-parse HEAD > $OUT/commit
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}
GGUF=$W/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=${GPU:-1}; PORT=${PORT:-$((8093 + 10 * (1 - GPU)))}; MIP_PORT=${MIP_PORT:-$((PORT + 2))}
NP=$((LIVE + 1)); CTX=${CTX:-393216}
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
echo "server $SRV $(sha256sum $SRV | cut -c1-16) llama.cpp $(git -C $(dirname $SRV)/../.. rev-parse --short HEAD) gguf $GGUF gpu $GPU np $NP -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; MIP_CHANNEL 127.0.0.1:$MIP_PORT; bank $BANK; samples $SAMPLES" > $OUT/setup
python scripts/pc/engine_lock.py acquire --gpu "$GPU" --owner "py4-fork-$TAG" --pid "$(cat /proc/$$/winpid)" --need-bytes-of "$GGUF" || exit 3
trap 'python scripts/pc/engine_lock.py release --gpu "$GPU" --owner "py4-fork-$TAG"' EXIT
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CHANNEL=127.0.0.1:$MIP_PORT $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
SP=$!
for i in $(seq 1 ${TRIES:-90}); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
for MODE in check steer; do
  for ARM in none act; do
    python -m tools.igc.fork_probe --model $W/q4b-hf --server http://127.0.0.1:$PORT --forks $BANK --out $OUT/$MODE-$ARM --kind code \
      --code-mode $MODE --arm $ARM --samples $SAMPLES --seed 1 --live $LIVE --channel-port $MIP_PORT > $OUT/$MODE-$ARM.log 2>&1 \
      || { echo "$MODE-$ARM failed"; break 2; }
  done
done
kill $SP
wait
ROWS=$OUT/rows.jsonl
python -c "import json,sys; seen=set(); [print(json.dumps(dict(id=x['id'], suite=x['suite'], question=x['question'], answer=x['answer']))) for x in map(json.loads, open(sys.argv[1], encoding='utf-8')) if not (x['id'] in seen or seen.add(x['id']))]" $BANK > $ROWS
for RUN in check-none check-act steer-none steer-act; do
  python -m tools.igc.answer_check $OUT/$RUN --rows $ROWS --env ${READER_ENV:-D:/Github/Strata/.worktrees/native-qwenputer-p0/.env} > $OUT/reader-$RUN.log 2>&1
done
for RUN in check-none check-act steer-none steer-act; do echo "$RUN $(cat $OUT/$RUN/report.json)"; done
echo PY4 FORK DONE
