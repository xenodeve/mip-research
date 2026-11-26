#!/usr/bin/env bash
# Stage 3 Colab L4 (sm_89) environment setup for 4B NVFP4 W4A8 · llama.cpp (locked commit 1deefcca3).
# Builds sm_89-only llama-server (NVFP4 weights with q8_1 activations, matching scripts/pc/build-w4a8.cmd)
# and converts AxionML/Qwen3.5-4B-NVFP4 to GGUF, with optional Google Drive caching.
set -euo pipefail

WORK="${WORK:-/content/mip-work}"
LLAMA_DIR="${LLAMA_DIR:-/content/llama.cpp}"
# CUDA_ARCH: the build's architecture, 89 (the L4, the locked W4A8 build) unless set; 80 for the A100 (2026-11-27, the card smoke:
# at 1deefcca3 sm_80 and sm_89 take the same W4A8 path, mmq-config-ampere.cuh NVFP4 with q8_1 activations and vec_dot_nvfp4_q8_1)
CUDA_ARCH="${CUDA_ARCH:-89}"
LLAMA_REV="${LLAMA_REV:-1deefcca395743049c3820ab8f9b15043f3e9446}"
CACHE_DIR="${CACHE_DIR:-/content/drive/MyDrive/mip-cache}"
MODEL_ID="${MODEL_ID:-AxionML/Qwen3.5-4B-NVFP4}"

BIN_DIR="$WORK/bin"
SRV="$BIN_DIR/llama-server"
HF_DIR="$WORK/q4b-nvfp4-hf"
TOK_DIR="$WORK/q4b-hf"
GGUF="$WORK/qwen35-4b-nvfp4-axion.gguf"

echo "=== GPU check ==="
nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv,noheader

mkdir -p "$WORK" "$BIN_DIR" "$TOK_DIR"

if [ -d "$CACHE_DIR" ]; then
  echo "=== Restoring cached artifacts from $CACHE_DIR ==="
  # the cached stock binary is an sm_89 build: restored only for that architecture
  if [ "$CUDA_ARCH" = 89 ] && [ -x "$CACHE_DIR/llama-server" ] && [ "$(cat "$CACHE_DIR/llama-server.rev" 2>/dev/null || true)" = "$LLAMA_REV" ]; then
    cp -f "$CACHE_DIR/llama-server" "$SRV"
    chmod +x "$SRV"
  fi
  if [ -f "$CACHE_DIR/qwen35-4b-nvfp4-axion.gguf" ]; then
    cp -f "$CACHE_DIR/qwen35-4b-nvfp4-axion.gguf" "$GGUF"
  fi
  if [ -f "$CACHE_DIR/q4b-hf/tokenizer.json" ]; then
    cp -rf "$CACHE_DIR/q4b-hf/." "$TOK_DIR/"
  fi
fi

ensure_llama_repo() {
  if [ ! -d "$LLAMA_DIR/.git" ]; then
    git init -q "$LLAMA_DIR"
    git -C "$LLAMA_DIR" remote add origin https://github.com/ggml-org/llama.cpp.git
  fi
  git -C "$LLAMA_DIR" fetch --depth 1 origin "$LLAMA_REV"
  git -C "$LLAMA_DIR" checkout -q FETCH_HEAD
}

if [ ! -x "$SRV" ] && [ -z "${SKIP_STOCK:-}" ]; then   # SKIP_STOCK=1: only the MIP build below is needed
  echo "=== Building llama.cpp ($LLAMA_REV, sm_89 W4A8) ==="
  ensure_llama_repo
  rm -rf "$LLAMA_DIR/build-w4a8/tools/ui/dist"
  CMAKE_GEN=""
  if command -v ninja >/dev/null 2>&1; then
    CMAKE_GEN="-G Ninja"
  fi
  cmake -S "$LLAMA_DIR" -B "$LLAMA_DIR/build-w4a8" $CMAKE_GEN \
    -DCMAKE_BUILD_TYPE=Release \
    -DGGML_CUDA=ON \
    -DCMAKE_CUDA_ARCHITECTURES="$CUDA_ARCH" \
    -DGGML_NATIVE=ON \
    -DLLAMA_BUILD_UI=OFF \
    -DLLAMA_USE_PREBUILT_UI=OFF \
    -DGGML_CUDA_NCCL=OFF \
    -DLLAMA_CURL=OFF \
    -DLLAMA_BUILD_TESTS=OFF \
    -DLLAMA_BUILD_EXAMPLES=OFF
  cmake --build "$LLAMA_DIR/build-w4a8" --target llama-server -j "$(nproc)"
  cp -af "$LLAMA_DIR/build-w4a8/bin/." "$BIN_DIR/"
  chmod +x "$SRV"
  LD_LIBRARY_PATH="$BIN_DIR:${LD_LIBRARY_PATH:-}" "$SRV" --version
fi

# MIP_PATCH=path/to/third_party/llama.cpp/mip-channel.patch: also build the token channel's server (build-w4a8-mip, label
# 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4) from a clean copy of the same commit, into $WORK/bin-mip
if [ -n "${MIP_PATCH:-}" ] && [ ! -x "$WORK/bin-mip/llama-server" ]; then
  echo "=== Building llama.cpp+MIP ($LLAMA_REV + $(sha256sum "$MIP_PATCH" | cut -c1-16)) ==="
  MIP_DIR="${LLAMA_DIR}-mip"
  if [ ! -d "$MIP_DIR/.git" ]; then
    git init -q "$MIP_DIR"
    git -C "$MIP_DIR" remote add origin https://github.com/ggml-org/llama.cpp.git
  fi
  git -C "$MIP_DIR" fetch --depth 1 origin "$LLAMA_REV"
  git -C "$MIP_DIR" checkout -q -f FETCH_HEAD
  tr -d '\r' < "$MIP_PATCH" | git -C "$MIP_DIR" apply -
  CMAKE_GEN=""
  if command -v ninja >/dev/null 2>&1; then
    CMAKE_GEN="-G Ninja"
  fi
  cmake -S "$MIP_DIR" -B "$MIP_DIR/build-w4a8-mip" $CMAKE_GEN -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="$CUDA_ARCH" \
    -DGGML_NATIVE=ON -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DGGML_CUDA_NCCL=OFF -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF \
    -DLLAMA_BUILD_EXAMPLES=OFF
  cmake --build "$MIP_DIR/build-w4a8-mip" --target llama-server -j "$(nproc)"
  mkdir -p "$WORK/bin-mip"
  cp -af "$MIP_DIR/build-w4a8-mip/bin/." "$WORK/bin-mip/"
  LD_LIBRARY_PATH="$WORK/bin-mip:${LD_LIBRARY_PATH:-}" "$WORK/bin-mip/llama-server" --version
  sha256sum "$WORK/bin-mip/llama-server"
fi

if [ ! -f "$GGUF" ] || [ ! -f "$TOK_DIR/tokenizer.json" ]; then
  echo "=== Downloading $MODEL_ID and converting to GGUF ==="
  ensure_llama_repo
  MISSING_PKGS=$(python3 -c "import importlib.util; req={'huggingface_hub':'huggingface_hub','sentencepiece':'sentencepiece','sympy':'sympy','transformers':'transformers','safetensors':'safetensors','yaml':'pyyaml'}; print(' '.join(v for k,v in req.items() if importlib.util.find_spec(k) is None))")
  if [ -n "$MISSING_PKGS" ]; then
    python3 -m pip install -q $MISSING_PKGS
  fi
  MODEL_ID="$MODEL_ID" HF_DIR="$HF_DIR" TOK_DIR="$TOK_DIR" python3 - <<'PY'
import os, shutil
from pathlib import Path
from huggingface_hub import snapshot_download

hf_dir = Path(os.environ['HF_DIR'])
tok_dir = Path(os.environ['TOK_DIR'])
snapshot_download(repo_id=os.environ['MODEL_ID'], local_dir=str(hf_dir))
tok_dir.mkdir(parents=True, exist_ok=True)
for name in ('config.json', 'generation_config.json', 'tokenizer.json', 'tokenizer_config.json',
             'special_tokens_map.json', 'added_tokens.json', 'vocab.json', 'merges.txt', 'chat_template.jinja'):
    src = hf_dir / name
    if src.exists():
        shutil.copy2(src, tok_dir / name)
PY
  if [ ! -f "$GGUF" ]; then
    python3 "$LLAMA_DIR/convert_hf_to_gguf.py" "$HF_DIR" --outfile "$GGUF" --outtype bf16
  fi
fi

if [ -d /content/drive/MyDrive ] || [ -d "$(dirname "$CACHE_DIR")" ]; then
  echo "=== Caching artifacts to $CACHE_DIR ==="
  mkdir -p "$CACHE_DIR/q4b-hf"
  if [ "$CUDA_ARCH" = 89 ] && [ -x "$SRV" ] && { [ ! -x "$CACHE_DIR/llama-server" ] || [ "$(cat "$CACHE_DIR/llama-server.rev" 2>/dev/null || true)" != "$LLAMA_REV" ]; }; then
    cp -f "$SRV" "$CACHE_DIR/llama-server"
    printf '%s\n' "$LLAMA_REV" > "$CACHE_DIR/llama-server.rev"
  fi
  if [ ! -f "$CACHE_DIR/qwen35-4b-nvfp4-axion.gguf" ]; then
    cp -f "$GGUF" "$CACHE_DIR/qwen35-4b-nvfp4-axion.gguf"
  fi
  if [ ! -f "$CACHE_DIR/q4b-hf/tokenizer.json" ]; then
    cp -rf "$TOK_DIR/." "$CACHE_DIR/q4b-hf/"
  fi
fi

echo "=== Verification ==="
[ -x "$SRV" ] && sha256sum "$SRV"
ls -lh "$GGUF"
ls -la "$TOK_DIR"
echo "SETUP_L4 OK"
