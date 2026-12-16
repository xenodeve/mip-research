#!/bin/bash
# PB-46 (i), the reproduction of the slow post-</think> answer with the ban trace on (development rows: the smoke room bank, 5 lines =
# 10 answers a round, the key of the slow answer of job 6810310, py2gen-58#2, among them). Rounds of smoke-fork.sbatch's body under the
# set names smoke2b-tr1-rNN, one after another on one card (py4fal-ref then py4fal; --live 4), each a new run folder; each banned arm
# writes <run>/fork-bank-room/py4fal/ban-trace.jsonl (MIP_BAN_TRACE=1, py4d_fork.BanTrace, flushed every 64 lines or 2 s).
#   LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'PB-46 (i) ban-trace reproduction smoke2b-tr1' $REPO/scripts/lanta/ban-trace-repro.sbatch
# The stop rule (scripts/lanta/ban_trace_watch.py has the sources of its numbers; its first form, a median of the last 200 asks, never
# fired in job 6810794's slow mode, whose steps were bimodal, and was replaced by the mean on 2026-12-16, PB-46 (i)):
#   (1) one SLOW answer held: an answer whose last 1024 asks have a mean wall time of 100 ms or more, held for 900 s of its trace:
#       the watcher writes <set folder>/STOP-SLOW.json and sends SIGTERM to this shell, forwarded to the round in flight (term-forward.sh),
#       which judges its attempt (TERM, DEAD, dead.json) as at the lead TERM; no new round starts;
#   (2) 100 banned-arm answers done (records of py4fal over the rounds): no new round starts (10 a round, so round 10 is the last);
#   (3) the wall: -t 1 h with the lead TERM 300 s before it (--signal=B:TERM@300), the same forward. The rounds measured on LANTA
#       took about 5-6 min each with the room bank alone (6809505: the banned arm 139-418 s after the server's start), so the wall
#       is expected near round 8-9 (80-90 banned answers) unless (1) comes first.
# Read the traces on EVERY exit, not only (1): a slow answer that begins late in the hour is cut by the wall before its 900 s hold,
# and the runner's own stops (its runaway stop, stall_kill.sh 2,700 s after a full pool: longer than the hold) end a round with its
# lines kept up to the last flush; a round that fails is read the same way (pass-check, the round's log, then the traces).
# PB-46 (p), set smoke2b-tr3 (runner at or after the commit that added the key hashes; the tree the frozen 5317b1b, LANTA_FROZEN unset):
# each walked trace line also carries rb (the rebuild index), von (values walked) and kh (a 12-hex sha1 per value of the key
# code_check.BanCache would use; hashes only), so scripts/pc/ban_cache_hits.py on the copied-back traces tells, offline, the share of
# lookups the cache would serve on the slow mode; and on SIGTERM the runner flushes the trace and writes
# <arm>/inflight-ids.jsonl (the token ids of the answers in flight, ids only, never text), then ends by the signal as before (exit 143);
# pack-back.sh tars the whole run folder, so the file comes back with the traces. The TERM path is first run live here (not on Windows).
#   LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv REPRO_SET=smoke2b-tr3 free-sbatch mip 'PB-46 (p) key-hash reproduction smoke2b-tr3' $REPO/scripts/lanta/ban-trace-repro.sbatch
# MIP_CHANNEL_TIMING is NOT set: the service writes its timing only at stop() (tools/igc/mip_channel.py, ChannelService.stop), and a
# runner stopped by SIGTERM ends with exit 143 before any stop(), so the file would be lost exactly in the case this job is for.
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 01:00:00
#SBATCH -J mip-ban-trace
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
JOB=${SLURM_JOB_ID:?not a Slurm job}
BASE=${REPRO_SET:-smoke2b-tr1}
ROUNDS=${REPRO_ROUNDS:-10}   # 10 rounds x 10 banned answers = the cap of 100 (rule 2)
SETDIR=$RUNS/ban-trace-$BASE
[ -e "$SETDIR" ] && { echo "ban-trace-repro $JOB: $SETDIR exists: a new REPRO_SET name"; exit 2; }
mkdir -p "$SETDIR" && chmod 700 "$RUNS" "$SETDIR"
lanta_modules || { echo "modules"; exit 3; }
lanta_activate || { echo "env"; exit 3; }
grep -q 'class BanTrace' "$REPO/scripts/pc/py4d_fork.py" || { echo "ban-trace-repro $JOB: the runner at $REPO has no ban trace (pull the runner commit)"; exit 3; }
grep -q '^def key_hash' "$REPO/scripts/pc/py4d_fork.py" && grep -q "^INFLIGHT_IDS_FILE = 'inflight-ids.jsonl'" "$REPO/scripts/pc/py4d_fork.py" \
  || { echo "ban-trace-repro $JOB: the runner at $REPO has no key hashes or no in-flight ids dump (PB-46 (p): pull the runner commit)"; exit 3; }
grep -q "stat='mean'" "$REPO/scripts/lanta/ban_trace_watch.py" || { echo "ban-trace-repro $JOB: the runner's watcher is the old median rule (pull)"; exit 3; }
export MIP_BAN_TRACE=1 SMOKE_PAIR=py4fal SMOKE_LIVE=4 SMOKE_BANKS="$W/modules-cpu/py4f/smoke/bank-room.jsonl" EXPECT="bank-room=10"   # room bank only: pass-check expects only it (round 01 of 6810787 failed on the missing right bank)
echo "ban-trace-repro $JOB: $BASE, up to $ROUNDS rounds, runner $(git -C "$REPO" rev-parse --short HEAD), $(hostname)" | tee "$SETDIR/job-$JOB.txt"

python "$REPO/scripts/lanta/ban_trace_watch.py" --traces "$RUNS/py4f-$BASE-r*/fork-bank-room/py4fal/ban-trace.jsonl" \
  --stop "$SETDIR/STOP-SLOW.json" --pid $$ > "$SETDIR/watch-$JOB.log" 2>&1 &
WATCH=$!
. "$REPO/scripts/lanta/term-forward.sh"
STOPPED=0
trap 'STOPPED=1' TERM   # replaced inside lanta_forward_term while a round runs; between rounds it only ends the loop
for i in $(seq -w 1 "$ROUNDS"); do
  [ $STOPPED = 1 ] && break
  [ -e "$SETDIR/STOP-SLOW.json" ] && break
  DONE=$(python - "$RUNS" "$BASE" <<'EOF'
import glob, json, sys
n = 0
for p in glob.glob(f'{sys.argv[1]}/py4f-{sys.argv[2]}-r*/fork-bank-room/py4fal/records.json'):
    try:
        n += len(json.load(open(p, encoding='utf-8')))
    except (OSError, ValueError):
        pass
print(n)
EOF
)
  [ "$DONE" -ge 100 ] && { echo "round $i not started: $DONE banned answers done (rule 2)" | tee -a "$SETDIR/job-$JOB.txt"; break; }
  export SMOKE_SET=$BASE-r$i
  echo "round $i: set $SMOKE_SET, $DONE banned answers done before it, $(date -Is)" | tee -a "$SETDIR/job-$JOB.txt"
  lanta_forward_term bash "$REPO/scripts/lanta/smoke-fork.sbatch"
  RC=$?
  trap 'STOPPED=1' TERM
  echo "round $i: exit $RC, $(date -Is)" | tee -a "$SETDIR/job-$JOB.txt"
  [ $RC = 0 ] || break   # a stopped or failed round ends the job; its folder is judged and stays for the read
done
kill $WATCH 2>/dev/null
[ -e "$SETDIR/STOP-SLOW.json" ] && echo "stopped by rule 1 (STOP-SLOW.json)" | tee -a "$SETDIR/job-$JOB.txt"
chmod -R go-rwx "$SETDIR"
exit 0
