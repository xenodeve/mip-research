#!/bin/bash
# build-bwrap.sh: bubblewrap built from its release tarball as the user, into $MIP/opt/bwrap, for the walled box of the integration
# gate's code module sets on LANTA (scripts/lanta/integration-gate.sbatch, results/lanta/q3-gate-plan.md). LANTA has no bwrap; unprivileged
# user namespaces work on its compute nodes (probe job 6811796: `unshare -U true` rc 0, user.max_user_namespaces 1,026,290), so a bwrap
# that is not setuid can build the wall there. Run on the frontend (it downloads); a few minutes.
#
#   bash $REPO/scripts/lanta/build-bwrap.sh SHA256
#
# SHA256 is the tarball's sha256, given by the person running this, never written here unconfirmed: the script refuses without it and
# refuses a download that does not match it. Idempotent: a build of this version and sha that finished (its .mip-bwrap-ok) is left as
# it is; a download that is already there and matches is not fetched again; a stopped build is started again from its source.
# What it uses: the gcc-native module (LANTA_MODULES) for the compiler; meson, ninja, pkg-config and libcap (headers and library) from
# conda-forge in a build env of their own ($MIP/opt/bwrap-build-env), as the frontend's system has no meson and likely no libcap headers.
# Their versions are not pinned; they are written to $PREFIX/BUILD-INFO. The bwrap is the one pinned thing: its version and sha.
# libcap.so.2 is copied next to it ($PREFIX/lib, RUNPATH $ORIGIN/../lib): the box spawns bwrap with a bare environment (no
# LD_LIBRARY_PATH), so the binary must find its library by itself; `env -i ldd` checks it.
# Built without selinux, man pages, tests and shell completions (none is needed to run it; the man pages would fetch a stylesheet).
set -u
umask 022
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/lanta-env.sh"
VER=0.13.1   # the latest release on 2026-12-16 (github.com/containers/bubblewrap/releases, published 2026-10-14)
URL=https://github.com/containers/bubblewrap/releases/download/v$VER/bubblewrap-$VER.tar.xz
PREFIX=${BWRAP_PREFIX:-$MIP/opt/bwrap}
BE=${BWRAP_BUILD_ENV:-$MIP/opt/bwrap-build-env}
SRC=$MIP/opt/src
say() { echo "[build-bwrap] $*"; }
[ -n "${SLURM_JOB_ID:-}" ] && { say "this is a Slurm job: run it on the frontend (it downloads)"; exit 2; }

WANT=${1:-}
case $WANT in
  *[!0123456789abcdef]*|'') say "refused: give the tarball's sha256 (64 lowercase hex) as the one argument"; exit 2 ;;
esac
[ ${#WANT} = 64 ] || { say "refused: the sha256 has ${#WANT} characters, not 64"; exit 2; }

OK=$PREFIX/.mip-bwrap-ok
if [ -x "$PREFIX/bin/bwrap" ] && [ -f "$OK" ] && [ "$(cat "$OK")" = "$VER $WANT" ]; then
  say "ok: $PREFIX/bin/bwrap is bubblewrap $VER ($(env -i "$PREFIX/bin/bwrap" --version 2>&1))"; exit 0
fi

lanta_modules || { say "modules"; exit 1; }
command -v cc >/dev/null || command -v gcc >/dev/null || { say "no C compiler (modules: $LANTA_MODULES)"; exit 1; }
mkdir -p "$SRC" "$MIP/opt"

TAR=$SRC/bubblewrap-$VER.tar.xz
if [ ! -f "$TAR" ]; then
  curl -fsSL --retry 3 -o "$TAR.part" "$URL" || { say "download of $URL failed"; rm -f "$TAR.part"; exit 1; }
  mv "$TAR.part" "$TAR"
fi
GOT=$(sha256sum "$TAR" | awk '{print $1}')
if [ "$GOT" != "$WANT" ]; then
  mv "$TAR" "$TAR.mismatch-$GOT"
  say "refused: $TAR has sha256 $GOT, not $WANT; kept aside as $TAR.mismatch-$GOT, nothing built"; exit 1
fi

if [ ! -f "$BE/.mip-build-env-ok" ]; then
  if [ -e "$BE" ]; then say "$BE exists without .mip-build-env-ok (a create stopped half way): after a yes, rm -rf $BE and run again"; exit 1; fi
  u=0; case $- in *u*) u=1; set +u ;; esac
  export CONDA_PKGS_DIRS=$MIP/conda-pkgs
  conda create -y -q -p "$BE" -c conda-forge meson ninja pkg-config libcap
  rc=$?
  [ $u = 1 ] && set -u
  [ $rc = 0 ] || { say "conda create of the build env failed"; exit 1; }
  date +%FT%T > "$BE/.mip-build-env-ok"
fi
[ -f "$BE/lib/pkgconfig/libcap.pc" ] || { say "no libcap.pc in $BE/lib/pkgconfig"; exit 1; }

WORK=$(mktemp -d "$SRC/bwrap-build.XXXXXX") || exit 1
tar -xJf "$TAR" -C "$WORK" || { say "tar failed"; exit 1; }
S=$WORK/bubblewrap-$VER
export PATH="$BE/bin:$PATH" PKG_CONFIG_PATH="$BE/lib/pkgconfig"
meson setup "$WORK/build" "$S" --prefix="$PREFIX" --buildtype=release -Dselinux=disabled -Dman=disabled -Dtests=false \
  -Dbash_completion=disabled -Dzsh_completion=disabled -Dpython="$BE/bin/python" -Dinstall_rpath='$ORIGIN/../lib' \
  > "$WORK/meson-setup.log" 2>&1 || { say "meson setup failed: $WORK/meson-setup.log"; exit 1; }
ninja -C "$WORK/build" > "$WORK/ninja.log" 2>&1 || { say "ninja failed: $WORK/ninja.log"; exit 1; }
rm -f "$OK"
meson install -C "$WORK/build" > "$WORK/install.log" 2>&1 || { say "meson install failed: $WORK/install.log"; exit 1; }
mkdir -p "$PREFIX/lib"
cp -P "$BE"/lib/libcap.so.2* "$PREFIX/lib/" || { say "copy of libcap.so.2 failed"; exit 1; }

# the checks, in the bare environment the box spawns bwrap with
B=$PREFIX/bin/bwrap
LDD=$(env -i /usr/bin/ldd "$B" 2>&1)
echo "$LDD" | grep -q 'not found' && { say "a library is not found with a bare environment:"; echo "$LDD"; exit 1; }
CAP=$(echo "$LDD" | awk '$1 ~ /^libcap\.so\.2/ {print $3}')   # compared resolved: /project may be reached through a link
[ -n "$CAP" ] && [ "$(dirname "$(readlink -f "$CAP")")" = "$(readlink -f "$PREFIX/lib")" ] || {
  say "libcap.so.2 does not resolve to $PREFIX/lib:"; echo "$LDD"; exit 1; }
V=$(env -i "$B" --version 2>&1) || { say "$B --version failed: $V"; exit 1; }
[ "$V" = "bubblewrap $VER" ] || { say "$B says '$V', not 'bubblewrap $VER'"; exit 1; }
# the wall itself (a user namespace): on a compute node it works (job 6811796); the frontend may refuse it, so only reported here
env -i PATH=/usr/bin:/bin "$B" --unshare-all --die-with-parent --new-session --cap-drop ALL --ro-bind /usr /usr --ro-bind-try /lib64 /lib64 \
  --ro-bind-try /lib /lib --ro-bind-try /bin /bin --proc /proc --dev /dev --tmpfs /tmp -- /usr/bin/true
WALL=$?

{
  echo "bubblewrap $VER from $URL, sha256 $WANT, built $(date -Is) on $(hostname)"
  echo "compiler: $( (cc --version 2>/dev/null || gcc --version) | head -n 1); modules: $LANTA_MODULES"
  echo "meson $(meson --version), ninja $(ninja --version), pkg-config $(pkg-config --version), libcap $(pkg-config --modversion libcap)"
  echo "ldd (env -i):"; echo "$LDD"
  echo "wall on $(hostname) (kernel $(uname -r)): rc $WALL"
} > "$PREFIX/BUILD-INFO"
echo "$VER $WANT" > "$OK"
rm -rf "$WORK"
say "ok: $B is bubblewrap $VER; libcap from $PREFIX/lib; a wall on $(hostname): rc $WALL (0 = works here; the compute nodes are what counts)"
