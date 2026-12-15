#!/bin/bash
# unpack-back.sh (PC side): the parts pack-back.sh made on LANTA, decoded from the helper's base64 into one folder, checked and
# unpacked into a NEW folder only (never over an existing one).
#   bash scripts/lanta/unpack-back.sh PARTS DEST
#   PARTS  the folder holding <name>.manifest and every <name>.tar.part-NNN
#   DEST   a folder that must not exist; the run folder appears as DEST/<name>
# Checked before anything is written: one manifest; every part it names present with its byte count and sha256; no part it does not
# name; the parts' count and total bytes; the sha256 of the whole stream; every tar member a plain file or folder under <name>/ (no
# absolute path, no `..`, no link, no device). Exit 0 only when all hold and the tar unpacked; then prints `UNPACKED DEST/<name>`.
# Reads no file of the run (the listing is names and types only).
# Limit: the member check takes the name as the last field of `tar -tv`, so a name with a space, a link or a hard link is refused
# (fails closed). The smoke2b copy on the PC holds none (135 files, checked 2026-12-16); a run folder that did would need another check.
set -u
PARTS=${1:?usage: unpack-back.sh PARTS DEST}; DEST=${2:?usage: unpack-back.sh PARTS DEST}
fail() { echo "unpack-back: $*"; exit 1; }
[ -d "$PARTS" ] || fail "no folder $PARTS"
[ -e "$DEST" ] && fail "$DEST exists: unpack into a new folder only"
set -- "$PARTS"/*.manifest
[ $# = 1 ] && [ -f "$1" ] || fail "expected exactly one .manifest in $PARTS"
M=$1
NAME=$(awk '$1 == "name" {print $2}' "$M"); N=$(awk '$1 == "parts" {print $2}' "$M")
BYTES=$(awk '$1 == "bytes" {print $2}' "$M"); WHOLE=$(awk '$1 == "whole" {print $2}' "$M")
case $NAME in ''|*[!A-Za-z0-9._-]*) fail "the manifest's name '$NAME' is not a plain name" ;; esac
[ -n "$N" ] && [ -n "$BYTES" ] && [ -n "$WHOLE" ] || fail "the manifest lacks parts, bytes or whole"
LIST=$(awk '$1 == "part" {print $4}' "$M")
[ "$(echo "$LIST" | grep -c .)" = "$N" ] || fail "the manifest names $(echo "$LIST" | grep -c .) parts, its count says $N"
TOTAL=0
while read -r _ SHA SIZE FILE; do
  case $FILE in "$NAME".tar.part-[0-9][0-9][0-9]) ;; *) fail "the part name '$FILE' is not $NAME.tar.part-NNN" ;; esac
  [ -f "$PARTS/$FILE" ] || fail "missing part $FILE"
  [ "$(wc -c < "$PARTS/$FILE")" = "$SIZE" ] || fail "part $FILE: $(wc -c < "$PARTS/$FILE") bytes, the manifest says $SIZE"
  [ "$(sha256sum "$PARTS/$FILE" | cut -d' ' -f1)" = "$SHA" ] || fail "part $FILE: sha256 differs from the manifest"
  TOTAL=$((TOTAL + SIZE)); echo "ok part $FILE $SIZE bytes"
done < <(awk '$1 == "part"' "$M")
for f in "$PARTS/$NAME".tar.part-*; do echo "$LIST" | grep -qx "$(basename "$f")" || fail "a part the manifest does not name: $(basename "$f")"; done
[ "$TOTAL" = "$BYTES" ] || fail "the parts hold $TOTAL bytes, the manifest says $BYTES"
cat_parts() { while read -r f; do cat "$PARTS/$f"; done <<< "$LIST"; }
[ "$(cat_parts | sha256sum | cut -d' ' -f1)" = "$WHOLE" ] || fail "the whole stream's sha256 differs from the manifest"
echo "ok whole $BYTES bytes, sha256 = the manifest's"
BAD=$(cat_parts | tar -tvf - 2>/dev/null | awk -v n="$NAME" '
  { t = substr($1, 1, 1); p = $NF }
  t != "-" && t != "d" { print "type " t ": " p; next }
  p ~ /^\// || p ~ /(^|\/)\.\.(\/|$)/ { print "path: " p; next }
  p != n && p != n "/" && index(p, n "/") != 1 { print "outside " n "/: " p }')
[ -z "$BAD" ] || fail "refused members: $(echo "$BAD" | head -n 5 | tr '\n' ';')"
mkdir -p "$DEST" || fail "cannot make $DEST"
cat_parts | tar -xf - -C "$DEST" --no-same-owner || { echo "unpack-back: tar failed: $DEST is partial, remove it before trying again"; exit 1; }
echo "UNPACKED $DEST/$NAME"
