#!/bin/bash
# PB-46 (i), the slow answer after `</think>`: the WHOLE per-token service path of the ban arm py4fal (scripts/pc/ban_path_profile.py:
# the frozen tree's arm, ChannelService, stream_service, drive_http, the fake shim in process), replayed on a LANTA CPU node on the same
# synthetic reply the PC replayed (the smoke banks' thinking, 41,000 tokens, then py2gen-58#3's kept reply of job 6810310), timed by
# component at each reply length. On the PC (2026-12-16) the shim's wait per token was about 5 / 13 / 21 ms at 10k / 25k / 40k reply
# tokens; LANTA's slow answer waited 154-231 ms at 17k-25k. Same here = the growth is in what the answer wrote (not reproduced);
# much slower here = LANTA's CPU or Python is the factor. A micro step first: one tok.decode of 40,000 ids, and one Python loop over
# 40,000 items (answer_start's shape), each timed 20 times, for the raw speed ratio against the PC.
#   LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'ban path profile (PB-46 i) on compute-limited' $REPO/scripts/lanta/ban-path-profile.sbatch
# Needs on LANTA: $REPO at a commit holding scripts/pc/ban_path_profile.py; $W/run-5317b1b (the frozen tree); $TOKDIR;
# $W/modules-cpu/py4f/smoke/bank-room.jsonl and bank-right.jsonl; $RUNS/py4f-smoke2b-to2/fork-bank-room-r2/py4fal/ids.jsonl (job 6810310).
# Output: $RUNS/ban-path-<job>/ (chmod 700): micro.txt, profile.json and profile.log (counts and timings only), rc.
# -t 4 h: a cost argument (the PC took 9 min; if every token is ~17x slower, as LANTA's slow answer was, the sum over 41k tokens is
# ~2.1 h); -c 4: the service's threads (the reader, one answer worker, the driver) and the fake shim, one process.
#SBATCH -A pc701123
#SBATCH -p compute-limited
#SBATCH -N 1
#SBATCH -c 4
#SBATCH -t 04:00:00
#SBATCH -J mip-ban-path
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
OUT=$RUNS/ban-path-${SLURM_JOB_ID:?not a Slurm job}
mkdir -p "$OUT" && chmod 700 "$OUT"
lanta_modules || exit 3
lanta_activate || exit 3
cd "$REPO" || exit 3
TREE=$W/run-${FROZEN:0:7}
IDS=${BAN_PATH_IDS:-$RUNS/py4f-smoke2b-to2/fork-bank-room-r2/py4fal/ids.jsonl}
for f in "$TREE/tools/igc/tir4b.py" "$W/modules-cpu/py4f/smoke/bank-room.jsonl" "$W/modules-cpu/py4f/smoke/bank-right.jsonl" "$IDS" scripts/pc/ban_path_profile.py; do
  [ -s "$f" ] || { echo "missing $f"; echo 3 > "$OUT/rc"; exit 3; }
done
echo "job $SLURM_JOB_ID on $(hostname), runner $(git -C "$REPO" rev-parse HEAD), tree $TREE, cpus $SLURM_CPUS_PER_TASK, $(python -V 2>&1)" > "$OUT/env.txt"
export MIP_EXPR_DEVICE=fraction HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python - "$TOKDIR" > "$OUT/micro.txt" 2>&1 <<'PY'
import statistics, sys, time
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(sys.argv[1])
ids = [t % 150000 + 200 for t in range(40000)]
def best(f, n=20):
    xs = []
    for _ in range(n):
        t0 = time.perf_counter(); f(); xs.append((time.perf_counter() - t0) * 1e3)
    return round(statistics.median(xs), 3)
close = -1
def scan():
    for j in range(len(ids) - 1, -1, -1):
        if ids[j] == close:
            return j
print('decode 40000 ids, ms median of 20:', best(lambda: tok.decode(ids)))
print('python loop over 40000 items, ms median of 20:', best(scan))
PY
python -u scripts/pc/ban_path_profile.py --tree "$TREE" --model "$TOKDIR" --bank "$W/modules-cpu/py4f/smoke/bank-room.jsonl" \
  --ids "$IDS" --key 'py2gen-58#3' --filler "$W/modules-cpu/py4f/smoke/bank-room.jsonl" "$W/modules-cpu/py4f/smoke/bank-right.jsonl" \
  --reply 41000 --out "$OUT/profile.json" > "$OUT/profile.log" 2>&1
RC=$?
echo "$RC" > "$OUT/rc"
echo "ban path profile rc $RC; $OUT/profile.json, micro $OUT/micro.txt"
exit $RC
