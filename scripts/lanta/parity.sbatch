#!/bin/bash
# The greedy parity on a LANTA A100, as job 6808346 ran it (results/lanta/parity-2026-12-15: the same sm_80 server, GGUF and flags,
# -np 5, greedy_parity.py's 3 prompts x 400 tokens at temperature 0), written so it can be rerun on another node and compared with
# 6808346's file token by token (greedy_parity.py --compare: IDENTICAL or NOT_IDENTICAL with the first parting token per prompt).
#   LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'greedy parity, node check' $REPO/scripts/lanta/parity.sbatch
# PARITY_NOT_ON=<node>: exit at once, running nothing, if Slurm placed the job on that node (a rerun meant for another node).
# To ask for a node (for example the node a fork job ran on, from sacct -j <job> -X -o NodeList), make a copy with that directive:
#   sed 's|^#SBATCH -J mip-parity$|&\n#SBATCH -w <node>|' $REPO/scripts/lanta/parity.sbatch > $RUNS/parity/parity-<node>.sbatch
# PARITY_REF: the file compared with (default the repo's copy of 6808346's, sha256 2cb55e87c14d1351...).
# Output: $RUNS/parity/ (chmod 700): parity-a100-<job>.json (greedy_parity.py's format, so --compare reads it), parity-a100-<job>.setup.txt
# (node, card name, uuid and bus id, server and GGUF sha256, flags, job), parity-compare-<job>.txt (the comparison, last line the verdict),
# llama-<job>.log. -t 30 min: a cost argument (the server's start and 1,200 tokens, ~3.35 s per 400 on the A100).
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 00:30:00
#SBATCH -J mip-parity
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
JOB=${SLURM_JOB_ID:?not a Slurm job}
OUT=$RUNS/parity; mkdir -p "$OUT" && chmod 700 "$RUNS" "$OUT"
PROBE=$REPO/results/lanta/parity-2026-12-15/greedy_parity.py
REF=${PARITY_REF:-$REPO/results/lanta/parity-2026-12-15/parity-a100-6808346.json}
HOST=$(hostname)
fail() { echo "parity $JOB: $*"; exit 3; }
if [ -n "${PARITY_NOT_ON:-}" ] && [ "$HOST" = "$PARITY_NOT_ON" ]; then echo "parity $JOB: SAME_NODE $HOST (PARITY_NOT_ON): nothing run"; exit 0; fi
lanta_modules || fail "modules"
lanta_activate || fail "env"
G=${CUDA_VISIBLE_DEVICES:-}
case $G in ''|*,*) fail "CUDA_VISIBLE_DEVICES is '$G': one GPU expected (--gpus=1)" ;; esac
for x in "$SRV" "$GGUF" "$PROBE" "$REF"; do [ -e "$x" ] || fail "missing $x"; done
PORT=$((20000 + (JOB % 10000) * 2))
(exec 3<>/dev/tcp/127.0.0.1/$PORT) 2>/dev/null && fail "port $PORT is taken on $HOST"
FLAGS="-ngl 999 -c 262144 -np 5 -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2"
{
  echo "env $ENV_LABEL"
  echo "job $JOB on $HOST, partition ${SLURM_JOB_PARTITION:-?}, $(date -Is)"
  echo "gpu CUDA_VISIBLE_DEVICES=$G; $(nvidia-smi --query-gpu=index,name,uuid,pci.bus_id,driver_version --format=csv,noheader 2>&1 | tr '\n' ';')"
  echo "server $SRV sha256 $(sha256sum "$SRV" | cut -d' ' -f1)"
  echo "gguf $GGUF sha256 $(sha256sum "$GGUF" | cut -d' ' -f1)"
  echo "flags $FLAGS --host 127.0.0.1 --port $PORT --no-webui"
  echo "ref $REF sha256 $(sha256sum "$REF" | cut -d' ' -f1)"
} > "$OUT/parity-a100-$JOB.setup.txt" 2>&1
"$SRV" -m "$GGUF" $FLAGS --host 127.0.0.1 --port $PORT --no-webui > "$OUT/llama-$JOB.log" 2>&1 &
SP=$!
trap "kill $SP 2>/dev/null" EXIT INT TERM
for i in $(seq 1 300); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || fail "the server did not start (llama-$JOB.log)"
python "$PROBE" http://127.0.0.1:$PORT "$OUT/parity-a100-$JOB.json" > "$OUT/parity-run-$JOB.txt" 2>&1; RC=$?
kill $SP 2>/dev/null; wait $SP 2>/dev/null
[ $RC = 0 ] || fail "the probe exit $RC (parity-run-$JOB.txt)"
python "$PROBE" --compare "$REF" "$OUT/parity-a100-$JOB.json" > "$OUT/parity-compare-$JOB.txt" 2>&1
echo "parity $JOB on $HOST: $(tail -n 1 "$OUT/parity-compare-$JOB.txt") against $(basename "$REF")"
chmod -R go-rwx "$OUT"
exit 0
