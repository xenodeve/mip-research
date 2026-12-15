#!/bin/bash
# pack-back.sh (LANTA side): a big run folder made ready to copy back to the PC through the helper, which moves text only
# (`base64 -w0 <part>; echo`, one part a call). The folder is tarred (relative to its parent, so it unpacks as one folder of its own
# name), split into parts of at most PART bytes, and each part and the whole tar stream get a sha256 in a manifest.
#   bash scripts/lanta/pack-back.sh SRC OUT
#   SRC  the folder to copy back (e.g. $RUNS/py4f-fresh-1211)
#   OUT  a NEW folder for the parts and the manifest (refused if it exists)
#   PACK_PART_BYTES  part size, default 50000000 (<= 50 MB, decimal: also under 50 MiB); 4/3 of that once in base64
# Writes OUT/<name>.tar.part-000 ... and OUT/<name>.manifest (lines: `name`, `parts`, `bytes`, `whole <sha256>`, then
# `part <sha256> <bytes> <file>` per part, in order). Reads nothing inside SRC (tar copies bytes); prints the manifest and the
# commands to move it. The PC side is scripts/lanta/unpack-back.sh.
set -u
SRC=${1:?usage: pack-back.sh SRC OUT}; OUT=${2:?usage: pack-back.sh SRC OUT}
PART=${PACK_PART_BYTES:-50000000}
case $PART in ''|*[!0-9]*) echo "PACK_PART_BYTES must be a number of bytes"; exit 2 ;; esac
[ "$PART" -le 50000000 ] || { echo "PACK_PART_BYTES $PART is over 50000000"; exit 2; }
[ -d "$SRC" ] || { echo "no folder $SRC"; exit 2; }
[ -e "$OUT" ] && { echo "$OUT exists: the parts go to a new folder"; exit 2; }
SRC=$(cd "$SRC" && pwd); NAME=$(basename "$SRC"); PARENT=$(dirname "$SRC")
case $NAME in *[!A-Za-z0-9._-]*) echo "the folder name '$NAME' must be plain (letters, digits, . _ -)"; exit 2 ;; esac
mkdir -p "$OUT" && chmod 700 "$OUT"
set -o pipefail
tar -C "$PARENT" -cf - "$NAME" | split -b "$PART" -d -a 3 - "$OUT/$NAME.tar.part-" || { echo "tar | split failed"; exit 1; }
M=$OUT/$NAME.manifest
N=0; BYTES=0
for f in "$OUT/$NAME".tar.part-*; do N=$((N + 1)); BYTES=$((BYTES + $(wc -c < "$f"))); done
WHOLE=$(cat "$OUT/$NAME".tar.part-* | sha256sum | cut -d' ' -f1)
{
  echo "name $NAME"
  echo "parts $N"
  echo "bytes $BYTES"
  echo "whole $WHOLE"
  for f in "$OUT/$NAME".tar.part-*; do echo "part $(sha256sum "$f" | cut -d' ' -f1) $(wc -c < "$f") $(basename "$f")"; done
} > "$M"
cat "$M"
echo "copy back, each through the helper: the manifest (\`cat $M\`), then per part \`base64 -w0 <part>; echo\` decoded on the PC"
echo "into one new folder; then on the PC: bash scripts/lanta/unpack-back.sh <that folder> <a new destination folder>"
