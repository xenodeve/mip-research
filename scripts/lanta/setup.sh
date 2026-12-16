#!/bin/bash
# setup.sh: MIP's frontend setup on LANTA, one step per call (each under 5 min on the frontend; nothing here computes: no test, no model,
# no Python script; the checks that need Python run inside the jobs). Idempotent: a step already done is left as it is and says so;
# safe to stop: a step stopped half way is run again from its start (the env counts as made only once its last line wrote
# $ENV_DIR/.mip-env-ok, and an env left without it is named for deletion, never deleted here; pip installs only what is missing;
# the worktree is made by one git command and checked after).
#
#   bash $REPO/scripts/lanta/setup.sh <step> [args]
#   steps, in order:
#     dirs              the folders under $MIP, runs/ and work/ chmod 700 (gold: the banks and run outputs are under them)
#     runner REF        $REPO at REF (a commit or a pushed branch of xenodeve/mip-research): fetch, then a detached checkout
#     tree [SHA]        $W/run-<7>: a git worktree of $REPO at SHA (default the frozen commit $FROZEN), detached, clean; a replication
#                       (scripts/lanta/replicate-pair.sh) runs from its own per-SHA tree, never from $REPO, which other jobs read while
#                       they run. The tree holds the repository at that commit only: no rows, bank, register or gold (those are under $W)
#     env               the conda env $ENV_DIR (python 3.11.9), CONDA_PKGS_DIRS under $MIP, not home      (download, < 5 min)
#     pip               scripts/lanta/requirements-lanta.txt into the env, pinned to the PC's versions    (download, < 5 min)
#     torch             torch 2.14.0, the CPU wheel, as on the PC (the suite's tests that import it)      (download, < 5 min)
#     boxpy             $MIP/opt/boxpy: CPython 3.11.9 and the PC box's packages, the box's python (MIP_BOX_PYTHON) for the gate's
#                       code module sets, bound read-only into the box (integration-gate.sbatch; the bwrap: build-bwrap.sh)  (download)
#     llama-pin         $MIP/src/llama.cpp-pin: the pinned llama.cpp (setup_l4.sh LLAMA_REV), depth 1, for integration-gate.sbatch
#     check             what the jobs need is there (existence, permissions, ldd of the server); reads no content
# The first clone is made by hand before this file exists on LANTA (the command list in the hand-off says how).
set -u
umask 077
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/lanta-env.sh"
STEP=${1:-}; shift || true
say() { echo "[setup $STEP] $*"; }
case $(hostname) in lanta-g-*|lanta-c-*|lanta-m-*) echo "this is a compute node: setup.sh runs on the frontend"; exit 2 ;; esac

case $STEP in
  dirs)
    mkdir -p "$MIP/src" "$W" "$RUNS/slurm" "$MIP/conda-pkgs" "$MIP/hf-home"
    chmod 700 "$RUNS" "$RUNS/slurm" "$W"
    say "ok: $(ls -ld "$RUNS" "$W" | awk '{print $1, $NF}' | tr '\n' ' ')"
    ;;
  runner)
    REF=${1:?usage: setup.sh runner REF}
    [ -d "$REPO/.git" ] || { say "no clone at $REPO: make it first (git clone https://github.com/xenodeve/mip-research $REPO)"; exit 1; }
    git -C "$REPO" fetch -q origin '+refs/heads/*:refs/remotes/origin/*' || { say "fetch failed"; exit 1; }
    C=$(git -C "$REPO" rev-parse --verify -q "$REF^{commit}" || git -C "$REPO" rev-parse --verify -q "origin/$REF^{commit}") || {
      say "no commit $REF in $REPO (pushed?)"; exit 1; }
    git -C "$REPO" diff --quiet HEAD || { say "$REPO has local changes: not touched (look at git -C $REPO status)"; exit 1; }
    git -C "$REPO" checkout -q --detach "$C" && say "ok: $REPO at $(git -C "$REPO" rev-parse --short HEAD)"
    ;;
  tree)
    SHA=${1:-$FROZEN}
    SHA=$(git -C "$REPO" rev-parse --verify -q "$SHA^{commit}") || { say "no commit ${1:-$FROZEN} in $REPO (run the runner step to fetch)"; exit 1; }
    T=$W/run-${SHA:0:7}
    if [ ! -e "$T" ]; then
      git -C "$REPO" worktree prune
      git -C "$REPO" worktree add -q --detach "$T" "$SHA" || { say "worktree add failed"; exit 1; }
    fi
    [ "$(git -C "$T" rev-parse HEAD)" = "$SHA" ] || { say "$T is not at $SHA"; exit 1; }
    git -C "$T" diff --quiet HEAD && [ -z "$(git -C "$T" status --porcelain)" ] || { say "$T has changes"; exit 1; }
    say "ok: $T at $SHA, clean"
    ;;
  llama-pin)
    # the pinned llama.cpp (scripts/colab/setup_l4.sh LLAMA_REV) the integration gate reads: a2 `git show`s the patched files from it,
    # b1's harness is built from its headers (scripts/lanta/integration-gate.sbatch). Git only: a depth-1 fetch of that one commit.
    PIN=${GATE_LLAMA_PIN:-$MIP/src/llama.cpp-pin}
    REV=$(sed -n 's/^LLAMA_REV="\${LLAMA_REV:-\([0-9a-f]\{40\}\)}".*/\1/p' "$REPO/scripts/colab/setup_l4.sh")
    [ ${#REV} = 40 ] || { say "no LLAMA_REV in $REPO/scripts/colab/setup_l4.sh"; exit 1; }
    if git -C "$PIN" cat-file -e "$REV^{commit}" 2>/dev/null; then say "ok: $PIN holds $REV"; exit 0; fi
    mkdir -p "$PIN" && git -C "$PIN" init -q || { say "git init $PIN failed"; exit 1; }
    git -C "$PIN" remote get-url origin >/dev/null 2>&1 || git -C "$PIN" remote add origin https://github.com/ggml-org/llama.cpp
    git -C "$PIN" fetch -q --depth 1 origin "$REV" || { say "fetch of $REV failed"; exit 1; }
    git -C "$PIN" cat-file -e "$REV^{commit}" && say "ok: $PIN holds $REV"
    ;;
  env)
    module load Miniforge3/25.3.0-3 || exit 1
    export CONDA_PKGS_DIRS=$MIP/conda-pkgs
    OK=$ENV_DIR/.mip-env-ok   # written last: an env without it was stopped half way and is made again (a conda env cannot be moved)
    if [ -f "$OK" ]; then say "ok: $ENV_DIR exists ($("$ENV_DIR/bin/python" -V 2>&1))"; exit 0; fi
    if [ -e "$ENV_DIR" ]; then   # stopped half way: deleting it is the user's call (the lanta skill: a delete waits for a yes)
      say "$ENV_DIR exists without its .mip-env-ok (a create stopped half way): after a yes, rm -rf $ENV_DIR and run this step again"; exit 1
    fi
    conda create -y -q -p "$ENV_DIR" -c conda-forge python=3.11.9 pip || { say "conda create failed"; exit 1; }
    date +%FT%T > "$OK" && say "ok: $ENV_DIR made"
    ;;
  pip)
    [ -f "$ENV_DIR/.mip-env-ok" ] || { say "no env: run the env step"; exit 1; }
    "$ENV_DIR/bin/python" -m pip install --no-input -q --disable-pip-version-check -r "$HERE/requirements-lanta.txt" || { say "pip failed"; exit 1; }
    say "ok: $("$ENV_DIR/bin/python" -m pip list --format=freeze 2>/dev/null | grep -E '^(transformers|tokenizers|sympy|numpy)==' | tr '\n' ' ')"
    ;;
  torch)
    [ -f "$ENV_DIR/.mip-env-ok" ] || { say "no env: run the env step"; exit 1; }
    "$ENV_DIR/bin/python" -m pip install --no-input -q --disable-pip-version-check torch==2.14.0 --index-url https://download.pytorch.org/whl/cpu \
      || { say "torch failed (the suite's torch tests then skip or fail: say so in the report)"; exit 1; }
    say "ok: $("$ENV_DIR/bin/python" -m pip list --format=freeze 2>/dev/null | grep -E '^torch==')"
    ;;
  boxpy)
    # The box's interpreter on LANTA (results/lanta/q3-gate-plan.md). The PC's box runs a copy of the PC's CPython 3.11.9 with the
    # packages of serve/sandbox/isolation.py RUNTIME_PACKAGES; here the same version and those packages at the PC's versions (pip list
    # on the PC, 2026-12-16), in a prefix of its own: the box binds this prefix read-only, so it holds nothing more than the box needs
    # (not $ENV_DIR, which carries transformers, requests, torch). colorama is the PC's (Windows) pytest dependency, kept for the list.
    module load Miniforge3/25.3.0-3 || exit 1
    export CONDA_PKGS_DIRS=$MIP/conda-pkgs
    BP=$MIP/opt/boxpy
    OK=$BP/.mip-boxpy-ok
    if [ -f "$OK" ]; then say "ok: $BP exists ($("$BP/bin/python" -V 2>&1))"; exit 0; fi
    if [ -e "$BP" ]; then say "$BP exists without its .mip-boxpy-ok (stopped half way): after a yes, rm -rf $BP and run this step again"; exit 1; fi
    mkdir -p "$MIP/opt"
    conda create -y -q -p "$BP" -c conda-forge python=3.11.9 pip || { say "conda create failed"; exit 1; }
    "$BP/bin/python" -m pip install --no-input -q --disable-pip-version-check sympy==1.14.0 mpmath==1.3.0 numpy==2.4.6 networkx==3.6.1 \
      pytest==9.1.1 pluggy==1.6.0 iniconfig==2.3.0 packaging==26.2 colorama==0.4.6 Pygments==2.20.0 || { say "pip failed"; exit 1; }
    [ "$("$BP/bin/python" -c 'import sys; print(sys.version.split()[0])')" = 3.11.9 ] || { say "$BP/bin/python is not 3.11.9"; exit 1; }
    date +%FT%T > "$OK" && say "ok: $BP made ($("$BP/bin/python" -V 2>&1))"
    ;;
  check)
    BAD=0
    need() { if [ -e "$1" ]; then echo "  ok   $1"; else echo "  MISS $1 ($2)"; BAD=1; fi; }
    need "$REPO/scripts/pc/py4f_fork.sh" "the runner clone"
    need "$REPO/results/modules-1201/q3-stamp-${FROZEN:0:7}.json" "the frozen tree's stamp"
    need "$W/run-${FROZEN:0:7}/scripts/colab/smoke_l4.py" "the frozen tree (step tree)"
    need "$ENV_DIR/bin/python" "the env (steps env, pip)"
    need "$SRV" "the sm_80 llama-server"
    need "$GGUF" "the weights"
    for f in $TOK_FILES; do need "$TOKDIR/$f" "a tokenizer file, copied from the PC's q4b-hf"; done
    for b in bank-room bank-right; do need "$W/modules-cpu/py4f/smoke/$b.jsonl" "a smoke bank, copied from the PC (gold: never printed)"; done
    for d in "$RUNS" "$W"; do [ "$(stat -c %a "$d" 2>/dev/null)" = 700 ] && echo "  ok   700 $d" || { echo "  BAD  $d is not 700"; BAD=1; }; done
    if [ -x "$SRV" ]; then
      (lanta_modules >/dev/null 2>&1; ldd "$SRV" | grep -q 'not found') && { echo "  BAD  ldd $SRV: a library not found with modules $LANTA_MODULES"; BAD=1; } \
        || echo "  ok   ldd $SRV (modules $LANTA_MODULES)"
    fi
    [ $BAD = 0 ] && say "ok" || { say "something is missing (above)"; exit 1; }
    ;;
  *) sed -n '2,21p' "$0"; exit 2 ;;
esac
