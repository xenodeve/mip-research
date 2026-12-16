#!/bin/bash
# The integration gate (Q3: the merged tree checked whole before any live run; AGENTS.md "Evidence before mechanisms") of a per-SHA tree
# on LANTA's free CPU partition: the TREE's own scripts/pc/integration_gate.py (the stamp names the commit of the tree it runs from), every
# step as on the PC (a1, a2 with the pinned llama.cpp, b0, b1 with the shim harness built here, c8, t1, every flag set, the pilot and
# module sets, determinism), nothing passed by hand.
#   GATE_TREE_SHA=<full SHA> LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv free-sbatch mip 'Q3 gate <7>' $REPO/scripts/lanta/integration-gate.sbatch
# Before it (frontend): setup.sh tree <SHA>; setup.sh llama-pin (the pinned llama.cpp, git only).
# What the PC run needs that LANTA lacks, and what stands in (the gate's own code is not changed):
#   - no engine, no GPU, no llama-server, no engine_lock, no nvidia-smi: the gate runs tir4b against scripts/pc/fake_llama_server.py on
#     stored answers and synthetic fixtures, CPU only. So compute-limited, not gpu-limited; -c 16 does not shorten it (the sets run one
#     after another), it only gives the unit tests and the fake server room.
#   - a2: --llama-dir $PIN, a depth-1 fetch of setup_l4.sh's LLAMA_REV (the PC passes its own clone; scripts/colab/run_gate_vm.sh did
#     the same on a Colab VM). Not --patch-verified: b1 needs the pinned headers anyway.
#   - b1: the harness built here with g++ (gcc-native module) as run_gate_vm.sh builds it; the PC builds it with cl.
#   - the MathBackend: MIP_EXPR_DEVICE unset, so Fraction (the trees' CUDA path opens a Windows DLL); the stamp records it.
#   - the box of the code module sets (PY1's runner): AppContainer on the PC, running its own copy of the PC's CPython 3.11.9. Here
#     bubblewrap: LANTA has none installed, so the user build $MIP/opt/bwrap (scripts/lanta/build-bwrap.sh) is put first on PATH, and
#     MIP_BOX_PYTHON is the box's interpreter, $MIP/opt/boxpy (setup.sh boxpy: CPython 3.11.9 and the PC box's packages), bound
#     read-only (LANTA's system python is 3.6.15). A tree whose isolation.py predates MIP_BOX_PYTHON runs the system python and the
#     probe refuses it (--want-python): such a tree is not walled here (results/lanta/q3-gate-plan.md). Else the none backend only
#     when GATE_BOX_THROWAWAY=1 is given at submit (it sets STRATA_SANDBOX_THROWAWAY=1: no wall; the programs are the gate's own fixed
#     fixtures in gate_modules.py, not model-written; serve/sandbox/isolation.py scopes that backend to the throwaway Colab VM, so it is
#     the master's call, recorded in the stamp as `box_backend`). With neither the job stops before the gate: every code set would be
#     `skipped` and py4f_fork.sh refuses a stamp whose code-check-ban-read-antiloop set did not pass.
# Output, all under $RUNS/q3-gate-<7>/ (chmod 700; per SHA, not per job, so a resubmit resumes every set that passed for this commit):
#   gate/ (the gate's --out), gate-<job>.log, setup-<job>.txt, harness-<job>/, raw-stamp-<7>.json (the gate's own stamp) and
#   q3-stamp-<7>.json (the same with the LANTA label: scripts/lanta/gate_stamp_label.py). Nothing is written into the tree or $REPO.
#   The job fails (exit non-zero) on a gate failure and on a stamp with any step skipped (written and labelled all the same).
# GATE_ONLY='<set> ...' at submit: the smoke. The steps and only the named sets (--only), into the same gate/ folder, so a pass is reused
#   by the full job; no stamp. First use: GATE_ONLY=code-check-ban-read-antiloop, which shows the box runs here and gives the first
#   LANTA timing before the full 8 h job.
# The box probe (gate_stamp_label.py --probe) starts one box as py1_oracle.Runner does and runs `python -I -B` in it; a version other
#   than GATE_BOX_PY_WANT (3.11.9, the PC's) is `unavailable` and stops the job. The bwrap used (path, version), MIP_BOX_PYTHON and the
#   version that ran go into the stamp's `lanta` field (box_bwrap, box_python, box_backend).
# -t 8 h: the one measurement is the PC's 7,539 s for 81 flag sets at 5317b1b (commit 37f8488); LANTA's CPU speed for this is not
# measured, so about 3.8 times that; a cut run resumes (the lead TERM below stops the gate; its finished sets stay).
# --signal=B:TERM@300 with lanta_forward_term: the batch shell lives through the lead TERM until the gate has stopped (term-forward.sh).
#SBATCH -A pc701123
#SBATCH -p compute-limited
#SBATCH -N 1
#SBATCH -c 16
#SBATCH -t 08:00:00
#SBATCH -J mip-q3-gate
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
umask 077
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
JOB=${SLURM_JOB_ID:?not a Slurm job}
fail() { echo "q3-gate $JOB: $*"; exit 3; }
SHA=${GATE_TREE_SHA:?GATE_TREE_SHA: the full commit of the tree to check}
SHA=$(git -C "$REPO" rev-parse --verify -q "$SHA^{commit}") || fail "no commit $GATE_TREE_SHA in $REPO"
T=$W/run-${SHA:0:7}
[ -d "$T" ] || fail "no tree $T (bash \$REPO/scripts/lanta/setup.sh tree $SHA)"
[ "$(git -C "$T" rev-parse HEAD)" = "$SHA" ] || fail "$T is not at $SHA"
git -C "$T" diff --quiet HEAD && [ -z "$(git -C "$T" status --porcelain --untracked-files=no)" ] || fail "$T has changes"
PIN=${GATE_LLAMA_PIN:-$MIP/src/llama.cpp-pin}
LLAMA_REV=$(sed -n 's/^LLAMA_REV="\${LLAMA_REV:-\([0-9a-f]\{40\}\)}".*/\1/p' "$T/scripts/colab/setup_l4.sh")
[ ${#LLAMA_REV} = 40 ] || fail "no LLAMA_REV in $T/scripts/colab/setup_l4.sh"
git -C "$PIN" cat-file -e "$LLAMA_REV^{commit}" 2>/dev/null || fail "$PIN does not hold $LLAMA_REV (bash \$REPO/scripts/lanta/setup.sh llama-pin)"
for f in $TOK_FILES; do [ -e "$TOKDIR/$f" ] || fail "missing $TOKDIR/$f"; done
OUT=$RUNS/q3-gate-${SHA:0:7}
mkdir -p "$OUT" && chmod 700 "$RUNS" "$OUT"
lanta_modules || fail "modules"
lanta_activate || fail "env"
command -v g++ >/dev/null || fail "no g++ (modules: $LANTA_MODULES)"

unset MIP_EXPR_DEVICE
export PYTHONDONTWRITEBYTECODE=1 MIP_TOK=$TOKDIR
[ "${GATE_BOX_THROWAWAY:-0}" = 1 ] && export STRATA_SANDBOX_THROWAWAY=1
BWRAP_DIR=${GATE_BWRAP_DIR:-$MIP/opt/bwrap}                       # scripts/lanta/build-bwrap.sh
[ -x "$BWRAP_DIR/bin/bwrap" ] && export PATH="$BWRAP_DIR/bin:$PATH"
BWRAP_USED=none
command -v bwrap >/dev/null && BWRAP_USED="$(command -v bwrap) ($(bwrap --version 2>&1 | head -n 1))"
export MIP_BOX_PYTHON=${GATE_BOX_PYTHON:-$MIP/opt/boxpy/bin/python}   # setup.sh boxpy
[ -x "$MIP_BOX_PYTHON" ] || fail "no box python $MIP_BOX_PYTHON (bash \$REPO/scripts/lanta/setup.sh boxpy)"
GATE_BOX_PY_WANT=${GATE_BOX_PY_WANT:-3.11.9}   # the PC's box: a copy of the PC's CPython 3.11.9 (isolation.build_runtime copies sys.base_prefix)
BOX=$(python "$REPO/scripts/lanta/gate_stamp_label.py" --probe "$T" --want-python "$GATE_BOX_PY_WANT") || fail "the box probe failed"
case $BOX in unavailable*) fail "no box for the code module sets here ($BOX): not run, see the header" ;; esac

# ---- b1's harness, built from the pinned llama.cpp with the tree's patch, as scripts/colab/run_gate_vm.sh builds it ---------------
HB=$OUT/harness-$JOB
mkdir -p "$HB"
git -C "$PIN" archive "$LLAMA_REV" include ggml/include common vendor | tar -x -C "$HB" || fail "archive of $LLAMA_REV"
(cd "$HB" && git init -q && git apply "$T/third_party/llama.cpp/mip-channel.patch" --include='common/mip-channel.*') || fail "patch"
cp "$T/third_party/llama.cpp/shim-harness.cpp" "$HB/"
(cd "$HB" && g++ -std=c++17 -O2 -I include -I ggml/include -I common -I vendor shim-harness.cpp common/mip-channel.cpp \
    -o shim_harness -lpthread) || fail "the harness did not build"

RAW=$OUT/raw-stamp-${SHA:0:7}.json
STAMP=$OUT/q3-stamp-${SHA:0:7}.json
for x in "$RAW" "$STAMP"; do [ -e "$x" ] && mv "$x" "$x.before-$JOB"; done   # a stamp of an earlier job is kept aside, never read as this one's
{
  echo "job $JOB on $(hostname), partition ${SLURM_JOB_PARTITION:-?}, account ${SLURM_JOB_ACCOUNT:-?}, $(date -Is)"
  echo "tree $T $(git -C "$T" rev-parse HEAD) clean=yes"
  echo "runner $REPO $(git -C "$REPO" rev-parse HEAD)"
  echo "llama.cpp pin $PIN at $LLAMA_REV; harness $HB/shim_harness ($(g++ --version | head -n 1))"
  echo "box backend: $BOX (GATE_BOX_THROWAWAY=${GATE_BOX_THROWAWAY:-0}); bwrap $BWRAP_USED; MIP_BOX_PYTHON $MIP_BOX_PYTHON"
  echo "kernel $(uname -r); tasks of $(id -un) on this node (threads included; RLIMIT_NPROC of a box is 32): $(ps -L -u "$(id -u)" --no-headers 2>/dev/null | wc -l)"
  echo "MathBackend: Fraction (MIP_EXPR_DEVICE unset)"
  echo "tokenizer $TOKDIR: $(cd "$TOKDIR" && sha256sum $TOK_FILES | awk '{printf "%s %s; ", $2, substr($1,1,16)}')"
  echo "python $(python -V 2>&1); $(python -m pip list --format=freeze 2>/dev/null | grep -E '^(transformers|tokenizers|pyarrow|tantivy|blingfire)==' | tr '\n' ' ')"
  echo "modules: $LANTA_MODULES"
} > "$OUT/setup-$JOB.txt" 2>&1

cd "$T" || fail "cd $T"
. "$REPO/scripts/lanta/term-forward.sh"
if [ -n "${GATE_ONLY:-}" ]; then   # the smoke: the steps and the named sets only, into the same folder (a pass is reused by the full
  # job's resume); the gate writes no stamp with --only, so nothing is labelled and the job's status is the gate's
  lanta_forward_term python -u "$T/scripts/pc/integration_gate.py" --tok "$TOKDIR" --llama-dir "$PIN" --harness "$HB/shim_harness" \
    --out "$OUT/gate" --stamp "$RAW" --only $GATE_ONLY > "$OUT/gate-only-$JOB.log" 2>&1
  RC=$?
  echo "q3-gate $JOB: smoke (--only $GATE_ONLY) exit $RC: $(tail -n 1 "$OUT/gate-only-$JOB.log")"
  chmod -R go-rwx "$OUT"
  exit $RC
fi
lanta_forward_term python -u "$T/scripts/pc/integration_gate.py" --tok "$TOKDIR" --llama-dir "$PIN" --harness "$HB/shim_harness" \
  --out "$OUT/gate" --stamp "$RAW" > "$OUT/gate-$JOB.log" 2>&1
RC=$?
echo "q3-gate $JOB: integration_gate.py exit $RC: $(tail -n 1 "$OUT/gate-$JOB.log")"
LC=1
if [ $RC = 0 ] && [ -e "$RAW" ]; then
  python "$REPO/scripts/lanta/gate_stamp_label.py" --raw "$RAW" --out "$STAMP" --sha "$SHA" --partition "${SLURM_JOB_PARTITION:-?}" \
    --job "$JOB" --node "$(hostname)" --box-backend "$BOX" --box-bwrap "$BWRAP_USED" --box-python "$MIP_BOX_PYTHON"
  LC=$?
fi
chmod -R go-rwx "$OUT"
[ $RC = 0 ] && [ $LC = 0 ]
