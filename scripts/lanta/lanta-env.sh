# lanta-env.sh: the one place the LANTA layout of MIP is written (sourced by setup.sh and the sbatch files; never run alone).
# Everything MIP writes on LANTA is under $MIP (AGENTS.md, "LANTA": /project/pc701123-mipdkv/mip/), plus the shared models/.
# Each value can be set in the environment before sourcing (a test, another layout); unset, it is this layout.
PROJ=${LANTA_PROJ:-/project/pc701123-mipdkv}
MIP=${LANTA_MIP:-$PROJ/mip}
REPO=${LANTA_REPO:-$MIP/src/mip-research}            # the runner repo: a clone of xenodeve/mip-research at the runner commit
W=${LANTA_W:-$MIP/work}                              # the work folder, laid out as the PC's mip-work: run-<7>, q4b-hf, modules-cpu
ENV_DIR=${LANTA_ENV:-$MIP/env}                       # the conda env (scripts/lanta/requirements-lanta.txt)
RUNS=${LANTA_RUNS:-$MIP/runs}                        # run outputs, one folder per run name, chmod 700
FROZEN=${LANTA_FROZEN:-5317b1b9767fc2ffb03ada065fcafc87061966ad}   # the frozen tree of the PY4f fork stage (the PC's run-5317b1b)
SRV=${LANTA_SRV:-$MIP/src/llama.cpp-mip/build-sm80-pcflags/bin/llama-server}   # mip-channel-2 @ 8fa1099, sm_80 (parity 2026-12-15)
GGUF=${LANTA_GGUF:-$PROJ/models/qwen35-4b-nvfp4-axion.gguf}
GGUF_SHA16=fddcfc7a825b0190                          # the PC's GGUF sha256 prefix (results/lanta/parity-2026-12-15/README.md)
TOKDIR=${LANTA_TOK:-$W/q4b-hf}                       # tokenizer files only: tokenizer.json tokenizer_config.json chat_template.jinja config.json
TOK_FILES="tokenizer.json tokenizer_config.json chat_template.jinja config.json"
# the modules a job loads, one per line as the lanta skill asks (a module load in a pipe has no effect); versions always named
LANTA_MODULES=${LANTA_MODULES:-"gcc-native/13.2 cuda/13.0 Miniforge3/25.3.0-3"}
ENV_LABEL='4B NVFP4 · llama.cpp+MIP · LANTA A100'
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HOME=$MIP/hf-home PYTHONIOENCODING=utf-8 PYTHONNOUSERSITE=1

# module and conda's shell functions read unset variables: both run with set +u, and the caller's set -u is put back after
lanta_modules() {   # module purge, then each module on its own line
  local u=0 rc=0 m; case $- in *u*) u=1; set +u ;; esac
  module purge
  for m in $LANTA_MODULES; do module load "$m" || { echo "module load $m failed"; rc=1; break; }; done
  [ $u = 1 ] && set -u; return $rc
}

lanta_activate() {  # the env, as the lanta skill's python guide does it (no conda init: it would edit ~/.bashrc)
  local u=0 rc=0; case $- in *u*) u=1; set +u ;; esac
  { eval "$(conda shell.bash hook)" && conda activate "$ENV_DIR"; } || { echo "conda activate $ENV_DIR failed"; rc=1; }
  [ $u = 1 ] && set -u; return $rc
}
