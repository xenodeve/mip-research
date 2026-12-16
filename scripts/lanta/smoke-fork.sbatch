#!/bin/bash
# The PY4f fork smoke on LANTA's free GPU partition: scripts/pc/py4f_fork.sh --go on one A100, with the overrides that make it run
# off the PC (the header of py4f_fork.sh lists them; unset on the PC). The server is the sm_80 build of the same llama.cpp source
# (mip-channel-2 @ 8fa1099) with the PC layer's locked flags (results/lanta/parity-2026-12-15: -c 262144 -kvu -fa on -ctk q8_0 -ctv q8_0
# --no-cache-idle-slots -cram 0 --prio 2), np = live + 1 (5 at --live 4), as py4f_fork.sh starts it.
#   LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'py4f fork smoke smoke2b py4fal' $REPO/scripts/lanta/smoke-fork.sbatch
# Settings, from the environment at submit (sbatch passes it on), defaults the smoke's:
#   SMOKE_SET (smoke2b) SMOKE_PAIR (py4fal | py4fta) SMOKE_LIVE (4) SMOKE_BANKS (the two smoke banks under $W) SMOKE_RUN (the run
#   folder, default $RUNS/py4f-<set>; py4fal and py4fta of one set share it, as on the PC, so py4fta's read-pair finds py4fal's folder).
# A run folder that exists is resumed, never overwritten (py4f_fork.sh: a folder that started is judged and read, not generated again).
# Output, all under the run folder (chmod 700), nothing copied back: setup-lanta-<job>.txt (environment record), fork-go-<pair>-<job>.log
# (the driver log), fork-<bank>[-ta]/ (as on the PC), pass-check-<pair>-<job>.txt. The Slurm .out holds only this file's own lines.
# Not done here: the API reader (its key stays on the PC). Each fork folder ends READER-PENDING, not DONE: once copied to the PC,
# tools.igc.answer_check runs on each arm folder (and its cut/), then py4d_fork.py read-ban again (the hand-off lists the commands).
# -t 1 h: the PC took about 12 min for smoke2b py4fal (both banks, both arms; py4fta about 9 min of arms), the A100 decodes faster
# (parity: ~3.35 s against ~5.8 s per 400 tokens); the rest is the server's start and the record; 1 h is that with a wide margin.
# --signal=B:TERM@300: SIGTERM to the batch shell alone, 300 s before the time limit (Slurm may send it up to 60 s earlier: its event
# resolution, sbatch(1)); the batch shell forwards it to the runner (scripts/lanta/term-forward.sh), which stops its arm and judges the
# attempt (TERM, DEAD, dead.json) before the limit's own SIGTERM and SIGKILL. 300 s, a cost argument from a measurement: py4f_dead.py on a
# 146-answer room bank with its 438 MB server log took 5.2 s on the PC (3 runs, 2026-12-16; the judge's only long read is that log), so
# with a log 4 times that, the server's stop and pass-check the stop needs under 60 s; 300 s is 5 times that, 0.35 % of a 24 h wall.
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 01:00:00
#SBATCH -J mip-py4f-smoke
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
JOB=${SLURM_JOB_ID:?not a Slurm job}
SETN=${SMOKE_SET:-smoke2b}; PAIR=${SMOKE_PAIR:-py4fal}; LIVE=${SMOKE_LIVE:-4}
BANKS=${SMOKE_BANKS:-"$W/modules-cpu/py4f/smoke/bank-room.jsonl $W/modules-cpu/py4f/smoke/bank-right.jsonl"}
RUN=${SMOKE_RUN:-$RUNS/py4f-$SETN}
mkdir -p "$RUN" && chmod 700 "$RUNS" "$RUN"
# PB-46 (i): the fork runner's ban trace (<arm folder>/ban-trace.jsonl, py4d_fork.BanTrace), on by default on LANTA; MIP_BAN_TRACE=0 at submit
# turns it off. It changes no ban, act or record (scripts/pc/ban_trace_gate.py, results/lanta/rehearsal-2026-12-16/ban-trace-gate-pc.json).
export MIP_BAN_TRACE=${MIP_BAN_TRACE:-1}
fail() { echo "smoke-fork $JOB: $*"; exit 3; }
lanta_modules || fail "modules"
lanta_activate || fail "env"

# ---- the card: Slurm's own CUDA_VISIBLE_DEVICES, one index, left as Slurm set it -----------------------------------------------
G=${CUDA_VISIBLE_DEVICES:-}
case $G in ''|*,*) fail "CUDA_VISIBLE_DEVICES is '$G': one GPU expected (--gpus=1)" ;; esac
# ---- ports from the job id, so two jobs on one node never share one; both checked free -----------------------------------------
PORT=$((20000 + (JOB % 10000) * 2)); MIP_PORT=$((PORT + 1))
for p in $PORT $MIP_PORT; do (exec 3<>/dev/tcp/127.0.0.1/$p) 2>/dev/null && fail "port $p is taken on $(hostname)"; done
# ---- what must be there (existence and linking only; the banks are never read here) --------------------------------------------
for x in "$SRV" "$GGUF" "$REPO/scripts/pc/py4f_fork.sh" "$W/run-${FROZEN:0:7}"; do [ -e "$x" ] || fail "missing $x"; done
for f in $TOK_FILES; do [ -e "$TOKDIR/$f" ] || fail "missing $TOKDIR/$f"; done
for b in $BANKS; do [ -s "$b" ] || fail "missing bank $b"; done
ldd "$SRV" | grep -q 'not found' && fail "ldd $SRV: a library not found (modules: $LANTA_MODULES)"

# ---- the environment record ----------------------------------------------------------------------------------------------------
SRV_SHA=$(sha256sum "$SRV" | cut -d' ' -f1)
SETUP=$RUN/setup-lanta-$PAIR-$JOB.txt
{
  echo "env $ENV_LABEL"
  echo "job $JOB on $(hostname), partition ${SLURM_JOB_PARTITION:-?}, account ${SLURM_JOB_ACCOUNT:-?}, $(date -Is)"
  echo "gpu CUDA_VISIBLE_DEVICES=$G; the cards this job sees: $(nvidia-smi --query-gpu=index,name,memory.total,driver_version,pci.bus_id,uuid --format=csv,noheader 2>&1 | tr '\n' ';')"
  echo "server $SRV sha256 $SRV_SHA"
  echo "server --version: $("$SRV" --version 2>&1 | tr '\n' ' ' | cut -c1-400)"
  echo "server flags (py4f_fork.sh): -ngl 999 -c 262144 -np $((LIVE + 1)) -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui; MIP_CHANNEL=127.0.0.1:$MIP_PORT"
  GS=$(sha256sum "$GGUF" | cut -d' ' -f1)
  echo "gguf $GGUF sha256 $GS ($([ "${GS:0:16}" = $GGUF_SHA16 ] && echo "= the PC's" || echo "NOT the PC's $GGUF_SHA16"))"
  echo "tokenizer $TOKDIR: $(cd "$TOKDIR" && sha256sum $TOK_FILES | awk '{printf "%s %s; ", $2, substr($1,1,16)}')"
  echo "tree $W/run-${FROZEN:0:7} $(git -C "$W/run-${FROZEN:0:7}" rev-parse HEAD) clean=$(git -C "$W/run-${FROZEN:0:7}" diff --quiet HEAD && echo yes || echo no)"
  echo "runner $REPO $(git -C "$REPO" rev-parse HEAD) clean=$(git -C "$REPO" diff --quiet HEAD && echo yes || echo no)"
  echo "banks: $(for b in $BANKS; do printf '%s %s lines sha256 %s; ' "$(basename "$b")" "$(wc -l < "$b")" "$(sha256sum "$b" | cut -c1-16)"; done)"
  echo "set $SETN pair $PAIR live $LIVE samples 2"
  echo "MathBackend: Fraction (FK_EXPR_DEVICE=fraction; the PC runs MIP_EXPR_DEVICE=cuda, whose values are compared with Fraction's)"
  echo "reader: none here (FK_READER=0): verdicts on the PC; folders end READER-PENDING"
  echo "ban trace: MIP_BAN_TRACE=$MIP_BAN_TRACE (1: <arm folder>/ban-trace.jsonl)"
  echo "python $(python -V 2>&1); $(python -m pip list --format=freeze 2>/dev/null | grep -E '^(transformers|tokenizers|sympy|numpy|Jinja2|torch)==' | tr '\n' ' ')"
  echo "modules: $LANTA_MODULES"
} > "$SETUP" 2>&1

# ---- the fork stage, as on the PC, with the overrides ----------------------------------------------------------------------------
export W REPO SRV
export FK_TREE=$W/run-${FROZEN:0:7} FK_OUT=$RUN FK_GPU=$G FK_GPU_NAME="$(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -n 1)" \
  FK_PORT=$PORT FK_MIP_PORT=$MIP_PORT FK_GGUF=$GGUF FK_MODEL=$TOKDIR FK_LOCK=0 FK_READER=0 FK_EXPR_DEVICE=fraction FK_HEALTH_TRIES=300 \
  FK_SETUP_EXTRA="env $ENV_LABEL; server-sha256 $SRV_SHA; expr-device fraction; reader pending (PC); job $JOB"
unset DRY GO
LOG=$RUN/fork-go-$PAIR-$JOB.log
echo "smoke-fork $JOB: $SETN $PAIR live $LIVE on $(hostname) GPU $G, ports $PORT/$MIP_PORT; run folder $RUN"
. "$REPO/scripts/lanta/term-forward.sh"   # the batch shell lives through a SIGTERM until the runner has judged (job 6810052)
lanta_forward_term bash "$REPO/scripts/pc/py4f_fork.sh" --go "$FROZEN" "$SETN" --pair "$PAIR" --live "$LIVE" $BANKS > "$LOG" 2>&1
RC=$?
echo "smoke-fork $JOB: py4f_fork.sh exit $RC"
bash "$REPO/scripts/lanta/pass-check.sh" "$RUN" "$PAIR" "$LOG" "$PORT" > "$RUN/pass-check-$PAIR-$JOB.txt" 2>&1
PC=$?
echo "smoke-fork $JOB: pass-check exit $PC ($(tail -n 1 "$RUN/pass-check-$PAIR-$JOB.txt"))"
chmod -R go-rwx "$RUN"
[ $RC = 0 ] && [ $PC = 0 ]
