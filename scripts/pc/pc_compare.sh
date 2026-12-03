#!/bin/sh
# One comparison on ONE card of the PC layer (the unattended run of 2026-11-29, master plan): the reference arm then each variant, one
# after another on the same server, the same rows, seeds 1..SAMPLES; every arm also carries the record-only channel set
# (smoke_l4.PILOT_RECORD_ONLY) and its own flags from smoke_l4.py --arm-table (the one source of the flags, as on the VM). Then the API
# reader (OpenCode Go, the repo's .env) on every arm, accepted only with zero HTTP errors. Model-written code never runs here (arms with
# --execute or --sandbox-* are refused unless BOX=1, which adds --box).
#   GPU=1|0 sh scripts/pc/pc_compare.sh ROWS TAG "reference variant ..." [extra tir4b args]
# 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; the Python MathBackend (the CUDA DLL here predates the merge: no parity checked on this tree).
ROWS=${1:?rows}; TAG=${2:?tag}; ARMS=${3:?arms}; shift 3; MORE="$*"
W=C:/Users/xenod/mip-work
cd ${REPO:-/d/Github/mip-research} || exit 1
export PYTHONPATH=${REPO:-/d/Github/mip-research} PYTHONIOENCODING=utf-8
git diff --quiet HEAD -- tools scripts third_party || { echo "uncommitted code"; exit 1; }
OUT=$W/bed4/cmp-$TAG
mkdir -p $OUT
git rev-parse HEAD > $OUT/commit
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}
GGUF=$W/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=${GPU:-1}; PORT=${PORT:-$((8093 + 10 * (1 - GPU)))}; MIP_PORT=${MIP_PORT:-$((PORT + 2))}
if [ "$GPU" = 1 ]; then LIVE=${LIVE:-12}; CTX=${CTX:-393216}; CARD='RTX 5060 Ti'; else LIVE=${LIVE:-6}; CTX=${CTX:-262144}; CARD='RTX 4070 SUPER'; fi
NP=$((LIVE + 1)); SAMPLES=${SAMPLES:-2}
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
RECORD=$(python -c "import importlib.util as u; s=u.spec_from_file_location('s','scripts/colab/smoke_l4.py'); m=u.module_from_spec(s); s.loader.exec_module(m); print(m.PILOT_RECORD_ONLY)")
python scripts/colab/smoke_l4.py --arm-table | tr -d '\r' > $OUT/arm-table.txt
for arm in $ARMS; do
  grep -q "^$arm\( \|$\)" $OUT/arm-table.txt || { echo "unknown arm $arm"; exit 3; }
  own=$(grep "^$arm\( \|$\)" $OUT/arm-table.txt | cut -d' ' -f2-); [ "$own" = "$arm" ] && own=""
  case " $own " in *" --execute "*|*" --sandbox-"*) [ "${BOX:-0}" = 1 ] || { echo "arm $arm runs model code: BOX=1 only"; exit 3; } ;; esac
done
echo "server $SRV $(sha256sum $SRV | cut -c1-16) gguf $GGUF gpu $GPU ($CARD) np $NP -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; MIP_CHANNEL 127.0.0.1:$MIP_PORT; arms $ARMS; samples $SAMPLES; rows $ROWS; extra $MORE; box ${BOX:-0}" > $OUT/setup
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CHANNEL=127.0.0.1:$MIP_PORT $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on \
  -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/llama.log 2>&1 &
SP=$!
for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "server did not start"; kill $SP; exit 2; }
for arm in $ARMS; do
  own=$(grep "^$arm\( \|$\)" $OUT/arm-table.txt | cut -d' ' -f2-); [ "$own" = "$arm" ] && own=""
  box=""; [ "${BOX:-0}" = 1 ] && box="--box"
  python tools/igc/tir4b.py run --model $W/q4b-hf --server http://127.0.0.1:$PORT --rows $ROWS --samples $SAMPLES --seed 1 --ids \
    --live $LIVE --out $OUT/$arm $RECORD --channel-port $MIP_PORT $own $box $MORE > $OUT/$arm.log 2>&1
  echo "tir4b exit $?" >> $OUT/$arm.log
done
kill $SP
wait
for arm in $ARMS; do
  rm -f $OUT/$arm/verdicts.json
  python -m tools.igc.answer_check $OUT/$arm --rows $ROWS --env ${READER_ENV:-D:/Github/mip-research/.env} > $OUT/reader-$arm.log 2>&1
  echo "reader exit $? http_errors $(grep -c HTTPError $OUT/reader-$arm.log)" >> $OUT/reader-$arm.log
done
for arm in $ARMS; do echo "$arm: $(tail -1 $OUT/$arm.log) | $(tail -1 $OUT/reader-$arm.log)"; done
echo COMPARE DONE
