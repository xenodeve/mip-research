#!/usr/bin/env bash
# run_gate_vm.sh: the merged tree checked whole (the unit suite, then scripts/pc/integration_gate.py) on a Colab CPU runtime, for when
# the developer's PC cannot run it (developer, 2026-11-27: "the PC cannot be used now; use Colab only"). The same commands as on the PC;
# the stamp it writes (out/preflight-stamp.json) is pulled back and goes into the GPU session's bundle (scripts/pc/make_bundle.py).
#
# Uploads (scripts/colab/session_driver.py plan): /content/repo.bundle (`git bundle create` of the branch: the gate runs `git diff`
# and `git rev-parse`, so it needs the history, not an archive) and /content/q4b-tok.tar.gz (the Qwen3.5-4B tokenizer folder).
# Env: COMMIT (the full hash to check, required), OUT (default /content/gate_out), LLAMA_REV (default setup_l4.sh's).
# Nothing here runs model-written code; no key is read or needed.
set -euo pipefail
: "${COMMIT:?COMMIT must name the commit to check}"
OUT="${OUT:-/content/gate_out}"
LLAMA_REV="${LLAMA_REV:-1deefcca395743049c3820ab8f9b15043f3e9446}"   # setup_l4.sh LLAMA_REV, the pinned llama.cpp
REPO=/content/mip-research
LLAMA=/content/llama
mkdir -p "$OUT"
echo "nproc $(nproc)"; free -g || true; python3 --version

# the repository at COMMIT, with its history
rm -rf "$REPO"
git clone -q /content/repo.bundle "$REPO"
git -C "$REPO" checkout -q "$COMMIT"
test "$(git -C "$REPO" rev-parse HEAD)" = "$COMMIT"

# the tokenizer
rm -rf /content/q4b-tok && mkdir -p /content/q4b-tok
tar -xzf /content/q4b-tok.tar.gz -C /content/q4b-tok
TOK=/content/q4b-tok
[ -f "$TOK/tokenizer.json" ] || TOK=$(dirname "$(find /content/q4b-tok -name tokenizer.json | head -1)")
echo "tokenizer: $TOK"

# llama.cpp at the pinned commit (a2 reads the patched files from it), and the shim harness built from it with the patch applied
rm -rf "$LLAMA" && mkdir -p "$LLAMA"
git -C "$LLAMA" init -q
git -C "$LLAMA" remote add origin https://github.com/ggml-org/llama.cpp
git -C "$LLAMA" fetch -q --depth 1 origin "$LLAMA_REV"
git -C "$LLAMA" checkout -q FETCH_HEAD
HB=/content/harness_build
rm -rf "$HB" && mkdir -p "$HB"
git -C "$LLAMA" archive HEAD include ggml/include common vendor | tar -x -C "$HB"
(cd "$HB" && git init -q && git apply "$REPO/third_party/llama.cpp/mip-channel.patch" --include='common/mip-channel.*')
cp "$REPO/third_party/llama.cpp/shim-harness.cpp" "$HB/"
(cd "$HB" && g++ -std=c++17 -O2 -I include -I ggml/include -I common -I vendor shim-harness.cpp common/mip-channel.cpp \
    -o shim_harness -lpthread)
echo "harness built: $HB/shim_harness"

cd "$REPO"
export MIP_TOK="$TOK"
# 1. the whole unit suite (CLAUDE.md "Tests")
set +e
python3 -m unittest discover -s tools -p "test_*.py" -t . > "$OUT/unit.log" 2>&1
UNIT_RC=$?
set -e
tail -5 "$OUT/unit.log"
echo "unit suite rc $UNIT_RC"
[ "$UNIT_RC" -eq 0 ] || { echo "the unit suite failed: the gate is not run"; exit 1; }

# 2. the integration gate, every step (a2 with the checkout, b1 with the harness: a skipped step is not passed)
set +e
python3 -u scripts/pc/integration_gate.py --fresh --tok "$TOK" --llama-dir "$LLAMA" --harness "$HB/shim_harness" \
    --out "$OUT/gate" > "$OUT/gate.log" 2>&1
GATE_RC=$?
set -e
tail -40 "$OUT/gate.log"
cp -f out/preflight-stamp.json "$OUT/" 2>/dev/null || true
echo "gate rc $GATE_RC"
exit "$GATE_RC"
