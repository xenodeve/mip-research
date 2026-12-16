#!/bin/bash
# A PC-layer paired result replicated on LANTA's free GPU partition (AGENTS.md, "The cycle with LANTA": PC results are replicated on LANTA to
# confirm the trend; the list, the order and the criterion: results/lanta/replication-2026-12-16/README.md). The body is
# scripts/lanta/replicate-pair.sh --go SPEC: the reference arm then the arm, fresh, on one llama-server (the sm_80 mip-channel-2 build of
# lanta-env.sh) on the job's one A100, through the frozen tree's own tir4b first-pass entry; the folder ends READER-PENDING, and the PC
# finishes it (scripts/lanta/finish-pair-on-pc.sh: the API reader, the paired read, DONE).
#   REP_SPEC=a4-tlmiss SMOKE=1 LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'replication A4 smoke' $REPO/scripts/lanta/replicate-pair.sbatch
#   REP_SPEC=a4-tlmiss         LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'replication A4'       $REPO/scripts/lanta/replicate-pair.sbatch
# Settings from the environment at submit (sbatch passes it on): REP_SPEC (a spec id under scripts/lanta/replicate/specs/, or a path);
# SMOKE=1 (one row, one seed, both arms, its own folder rep-<id>-smoke-<job>); REP_DRY=1 (replicate-pair.sh --dry inside the job: the
# checks and the commands, nothing started); REP_RUN (the run folder, default $RUNS/rep-<id>); REP_TREE_SHA (the fallback tree, off);
# REP_RESUME=1 (a resubmit into the same folder: an arm a TERM stopped goes on with tir4b --resume, its finished answers kept).
# The runner repo may be a per-SHA tree of its own (LANTA_REPO=<tree> at submit): lanta-env.sh reads LANTA_REPO, so the shared $REPO
# checkout, which other jobs read while they run, need not move.
# The tree is $W/run-<7> at the spec's SHA, made on the frontend first (bash $REPO/scripts/lanta/setup.sh tree <SHA>), never the shared
# $REPO checkout (other jobs read $REPO while they run). The rows and their register are copied under $W/<REP_ROWS> beforehand.
# -t 3 h: A4 took 750 s (control) and 1,376 s (antiloop) of tir4b on the PC's RTX 5060 Ti (report.json `seconds`, bed4/fp-tlmiss-*); on
# LANTA (job 6810877) 597 s and 1,441 s, 36 min for the job: the aggregate rate is ~1.25x the PC's (248 against 199 tok/s for control),
# not the greedy parity's 1.7x, and the antiloop arm's wall is its longest answer (35,210 tokens, 1,325 s). With the stall watcher's 45 min
# bound per arm should a KV-pool livelock come (stall_kill.sh) and the server's start, 3 h holds both arms. A longer spec runs through
# replicate-pair-long.sbatch.
# --signal=B:TERM@300: SIGTERM to the batch shell 300 s before the limit, forwarded to the runner (term-forward.sh), which stops the arm and the
# server and writes TERM before the limit's own SIGTERM and SIGKILL (as smoke-fork.sbatch; the argument for 300 s is written there).
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 03:00:00
#SBATCH -J mip-rep
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
JOB=${SLURM_JOB_ID:?not a Slurm job}
fail() { echo "replicate-pair $JOB: $*"; exit 3; }
S=${REP_SPEC:?set REP_SPEC at submit (a spec id under scripts/lanta/replicate/specs/)}
case $S in */*) SPEC=$S ;; *) SPEC=$REPO/scripts/lanta/replicate/specs/$S.env ;; esac
[ -f "$SPEC" ] || fail "no spec $SPEC"
lanta_modules || fail "modules"
lanta_activate || fail "env"
G=${CUDA_VISIBLE_DEVICES:-}
case $G in ''|*,*) fail "CUDA_VISIBLE_DEVICES is '$G': one GPU expected (--gpus=1)" ;; esac
PORT=$((20000 + (JOB % 10000) * 2)); MIP_PORT=$((PORT + 1))   # from the job id, as smoke-fork.sbatch; both checked free
for p in $PORT $MIP_PORT; do (exec 3<>/dev/tcp/127.0.0.1/$p) 2>/dev/null && fail "port $p is taken on $(hostname)"; done
ldd "$SRV" | grep -q 'not found' && fail "ldd $SRV: a library not found (modules: $LANTA_MODULES)"
MODE=--go; [ "${REP_DRY:-0}" = 1 ] && MODE=--dry
export RP_GPU=$G RP_PORT=$PORT RP_MIP_PORT=$MIP_PORT RP_PY=python SMOKE=${SMOKE:-0}
[ -n "${REP_RUN:-}" ] && export RP_RUN=$REP_RUN
[ -n "${REP_TREE_SHA:-}" ] && export RP_TREE_SHA=$REP_TREE_SHA   # the written fallback (replicate-pair.sh): set only after the smoke
[ -n "${REP_RESUME:-}" ] && export RP_RESUME=$REP_RESUME   # resubmit into the same folder: a TERM-stopped arm goes on (replicate-pair.sh)
echo "replicate-pair $JOB: $(basename "$SPEC") $MODE smoke $SMOKE on $(hostname) GPU $G, ports $PORT/$MIP_PORT"
. "$REPO/scripts/lanta/term-forward.sh"
lanta_forward_term bash "$REPO/scripts/lanta/replicate-pair.sh" $MODE "$SPEC"
RC=$?
echo "replicate-pair $JOB: exit $RC"
exit $RC
