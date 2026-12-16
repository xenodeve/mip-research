#!/bin/bash
# PB-46 (o), (p): tr3-r04's slow answer (py2gen-58#2, job 6811273: 51 bans, nf up to 51) replayed on CPU through a main tree's own ban path,
# with the BanCache carried and without it (scripts/pc/ban_carry_replay.py, run from the tree itself). Criterion (fixed before the run,
# results/lanta/rehearsal-2026-12-16/README.md "Criterion for the carry replay"): DIFFERENT 0 at every step and the nf per ban equal in the
# two passes, else the cache stops; then walked ban_ms per pass against nf, the measured hit share beside the trace's 95.8 %.
# Also a probe for the Q3 gate's box question, in its own file so it cannot fail the job: unprivileged user namespaces
# (`unshare -U true`), `command -v bwrap`, `/usr/bin/python3 -V` on the compute node.
# Before submitting (the master; nothing here builds a tree):
#   1. the runner checkout at $REPO pulled to the commit that holds this file;
#   2. the tree: bash $REPO/scripts/lanta/setup.sh tree <SHA>   (SHA = that commit or later on main; makes $W/run-<SHA:0:7>);
#   3. LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv CARRY_TREE_SHA=<SHA> free-sbatch mip 'PB-46 (o) carry replay py2gen-58#2' \
#        $REPO/scripts/lanta/ban-carry-replay.sbatch      (free compute-limited, billing 0)
# Inputs, copied into the run folder and checked against the PC copies' sha256 prefix (a mismatch stops the job before any replay):
#   inflight-ids.jsonl d0394aa6f60062ff, setup fd61a95029b59e30, arm.json be9e96f46503e6e3 (from $RUNS/py4f-smoke2b-tr3-r04/fork-bank-room),
#   bank-room.jsonl 29aed9827cf432ef (from $W/modules-cpu/py4f/smoke; holds gold: never printed).
# Output: $RUNS/ban-carry-replay-<job>/ (chmod 700): replay.json (counts and times only; written every 60 s and on TERM, complete false),
# replay.log, inputs.txt, probe.txt, env.txt, rc. -t 3 h: the PC's 3-ban prefix took 11 s (walked 2.7 s carried, 5.6 s not); the
# uncached walk grows with nf (the trace: 1,363 s walked on LANTA for the whole answer), so about 25 min of CPU expected, 3 h a margin
# for a slower node; the lead TERM 300 s before the wall makes the replay write what it measured.
#SBATCH -A pc701123
#SBATCH -p compute-limited
#SBATCH -N 1
#SBATCH -c 4
#SBATCH -t 03:00:00
#SBATCH -J mip-ban-carry-replay
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
OUT=$RUNS/ban-carry-replay-${SLURM_JOB_ID:?not a Slurm job}
mkdir -p "$OUT" && chmod 700 "$OUT"
fail() { echo "ban-carry-replay: $1" | tee -a "$OUT/env.txt"; echo "$2" > "$OUT/rc"; exit "$2"; }
SHA=${CARRY_TREE_SHA:?CARRY_TREE_SHA: the commit of main whose tree holds scripts/pc/ban_carry_replay.py}
SHA=$(git -C "$REPO" rev-parse --verify -q "$SHA^{commit}") || fail "no commit $CARRY_TREE_SHA in $REPO" 2
T=$W/run-${SHA:0:7}
[ -d "$T" ] || fail "no tree $T (run setup.sh tree $SHA first)" 2
grep -q '^class BanCache' "$T/tools/igc/code_check.py" || fail "$T has no BanCache" 2
[ -s "$T/scripts/pc/ban_carry_replay.py" ] || fail "$T has no scripts/pc/ban_carry_replay.py" 2

# ---- the probe for the box question (never fails the job) ----
{
  echo "host $(hostname), $(date -Is)"
  unshare -U true 2>&1; echo "unshare -U true rc $?"
  echo "bwrap: $(command -v bwrap || echo none)"
  echo "/usr/bin/python3 -V: $(/usr/bin/python3 -V 2>&1)"
  echo "kernel.unprivileged_userns_clone: $(cat /proc/sys/kernel/unprivileged_userns_clone 2>/dev/null || echo absent)"
  echo "user.max_user_namespaces: $(cat /proc/sys/user/max_user_namespaces 2>/dev/null || echo absent)"
} > "$OUT/probe.txt" 2>&1

# ---- the inputs, copied and checked ----
SRC=${CARRY_SRC:-$RUNS/py4f-smoke2b-tr3-r04/fork-bank-room}
check() {   # $1 source, $2 name in the run folder, $3 expected sha256 prefix
  [ -s "$1" ] || fail "missing $1" 3
  cp "$1" "$OUT/$2" || fail "copy of $1 failed" 3
  local got; got=$(sha256sum "$OUT/$2" | cut -c1-16)
  echo "$2 <- $1 sha16 $got (expected $3)" >> "$OUT/inputs.txt"
  [ "$got" = "$3" ] || fail "$2 sha16 $got is not the PC's $3" 3
}
check "$SRC/py4fal/inflight-ids.jsonl" inflight-ids.jsonl d0394aa6f60062ff
check "$SRC/setup" setup fd61a95029b59e30
check "$SRC/py4fal/arm.json" arm.json be9e96f46503e6e3
check "$W/modules-cpu/py4f/smoke/bank-room.jsonl" bank-room.jsonl 29aed9827cf432ef

lanta_modules || fail "modules" 3
lanta_activate || fail "env" 3
echo "job $SLURM_JOB_ID on $(hostname), runner $(git -C "$REPO" rev-parse HEAD), tree $T $(git -C "$T" rev-parse HEAD) clean=$(git -C "$T" diff --quiet HEAD && [ -z "$(git -C "$T" status --porcelain)" ] && echo yes || echo no), cpus ${SLURM_CPUS_PER_TASK:-?}, $(python -V 2>&1), tok $TOKDIR" >> "$OUT/env.txt"
export MIP_EXPR_DEVICE=fraction MIP_BAN_TRACE=0 CUDA_VISIBLE_DEVICES=
cd "$T" || fail "cd $T" 3
. "$REPO/scripts/lanta/term-forward.sh"
PYTHONPATH=$T lanta_forward_term python -u scripts/pc/ban_carry_replay.py --tok "$TOKDIR" --bank "$OUT/bank-room.jsonl" \
  --ids "$OUT/inflight-ids.jsonl" --key 'py2gen-58#2' --arm py4fal --out "$OUT/replay.json" > "$OUT/replay.log" 2>&1
RC=$?
# the arm's flags as the tree parses them against the live run's (arm.json): flags only, no value
python - "$OUT/replay.json" "$OUT/arm.json" >> "$OUT/env.txt" 2>&1 <<'PY' || RC=${RC/#0/7}
import json, sys
r, a = json.load(open(sys.argv[1], encoding='utf-8')), json.load(open(sys.argv[2], encoding='utf-8'))
same = r.get('flags') == a.get('flags')
print('flags equal to arm.json:', same)
sys.exit(0 if same else 1)
PY
echo "$RC" > "$OUT/rc"
chmod -R go-rwx "$OUT"
echo "ban carry replay rc $RC; $OUT/replay.json, probe $OUT/probe.txt"
exit $RC
