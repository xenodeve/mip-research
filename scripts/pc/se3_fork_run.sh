#!/bin/sh
# SE3's fork test on the PC layer (modules master plan SE3; ruling 12 of 2026-12-02): the fork bank of scripts/pc/se3_fork_bank.py
# (first pass F's answers cut where --search-steer steps back; tune side only), every arm of tools/igc/fork_probe.py's kind `search`
# in turn on one llama-server with the MIP channel (build-w4a8-mip, MIP_CHANNEL set), the same forks, prompt and seeds:
#   none        the prefix continued, nothing done (the reference of the act)
#   step        the step back alone (the live reseed): from a cut prefix it differs from `none` only by the draw
#   fact        arm (a): the oracle's extract (SE5's FORM) steered into the thinking as the model's own line (plan kind `retrieved`)
#   call-bias   arm (b), a labelled comparison arm: the `search` tool in the prompt, the call's opening token raised (mode raise)
#   call-force  arm (b): the opening token forced; the model writes the query, the oracle answers by row id
# Which forks run is decided once for every arm (eligible.json). Then the API reader on each. A GPU run: its own yes first.
#   GPU=1 PORT=8093 sh scripts/pc/se3_fork_run.sh TAG [samples, default 2] [live, default 8] [form, default fact_line]
# The bank on SE2's anti-loop arm (2026-12-03; each fork carries the stored arm's flags, `arm_kw`, so every arm continues under
# MIP-Antiloop as SE2 ran; results/modules-1201/se3-fork-bank-se2.json; read by tier, own article first, never pooled):
#   BANK=C:/Users/xenod/mip-work/search/se3-fork-bank-se2-f00-07-out64.jsonl GPU=1 PORT=8093 sh scripts/pc/se3_fork_run.sh se2 2 8 fact_line
# (2026-12-03: SE2 f00-f07; fork_probe runs every eligible fork, 83 = own article 55 (the primary tier) + other article 28; the
#  f00-f03 bank se3-fork-bank-se2-out64.jsonl is kept)
TAG=${1:?tag}; SAMPLES=${2:-2}; LIVE=${3:-8}; FORM=${4:-fact_line}
W=C:/Users/xenod/mip-work
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools serve scripts/pc || { echo "uncommitted code"; exit 1; }
BANK=${BANK:-$W/search/se3-fork-bank-out64.jsonl}
FACTS=$W/search/se3-oracle-facts.jsonl
OUT=$W/search/se3-fork-$TAG
mkdir -p $OUT
git rev-parse HEAD > $OUT/commit
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}
GGUF=$W/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=${GPU:-1}; PORT=${PORT:-8093}; MIP_PORT=${MIP_PORT:-8095}
NP=$((LIVE + 1))
CTX=${CTX:-524288}
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
echo "server $SRV $(sha256sum $SRV | cut -c1-16) gguf $GGUF gpu $GPU (PCI index; 1 the RTX 5060 Ti, 0 the RTX 4070 SUPER) np $NP args -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; MIP_CHANNEL 127.0.0.1:$MIP_PORT; form $FORM; llama.cpp $(git -C C:/AI/llama.cpp rev-parse --short HEAD)" > $OUT/setup
python scripts/pc/engine_lock.py acquire --gpu "$GPU" --owner "se3-$TAG" --pid "$(cat /proc/$$/winpid)" --need-bytes-of "$GGUF" || exit 3
trap 'python scripts/pc/engine_lock.py release --gpu "$GPU" --owner "se3-$TAG"' EXIT
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CHANNEL=127.0.0.1:$MIP_PORT $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
SP=$!
for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
for ARM in none step fact call-bias call-force; do
  python -m tools.igc.fork_probe --model $W/q4b-hf --server http://127.0.0.1:$PORT --forks $BANK --out $OUT/$ARM --kind search \
    --arm $ARM --samples $SAMPLES --seed 1 --live $LIVE --search-steer oracle --search-oracle $FACTS --search-form $FORM \
    --search-store $W/wiki/dk1-store --search-dump $W/wiki/dump/20231101.en --channel-port $MIP_PORT > $OUT/$ARM.log 2>&1 \
    || { echo "$ARM failed"; break; }
done
kill $SP
wait
ROWS=$OUT/rows.jsonl
python -c "import json,sys; seen=set(); [print(json.dumps(dict(id=x['id'], suite=x['suite'], question=x['question'], answer=x['answer']))) for x in map(json.loads, open(sys.argv[1], encoding='utf-8')) if not (x['id'] in seen or seen.add(x['id']))]" $BANK > $ROWS
for ARM in none step fact call-bias call-force; do
  python -m tools.igc.answer_check $OUT/$ARM --rows $ROWS --env ${READER_ENV:-D:/Github/mip-research/.env} > $OUT/reader-$ARM.log 2>&1
done
for ARM in none step fact call-bias call-force; do echo "$ARM $(cat $OUT/$ARM/report.json)"; done
echo SE3 FORK DONE
