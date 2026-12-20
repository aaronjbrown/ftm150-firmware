#!/usr/bin/env bash
# Whole-firmware regression for the RX Ghidra extension: build the -local zip (languages, scripts and
# lib/RX62T.jar) of one rx-proc-ghidra revision, stage it as the only installed extension in a private
# Ghidra settings directory, and run tools/rebuild.py's import and analysis on the FTM-150 MAIN and SUB
# images with it. The bundles are unannotated, as the regression notes expect
# (docs/notes/rx-extension/regression.md). The user's installed extension and Ghidra projects are not touched.
#
# usage: regress.sh <fork-dir> <firmware-dir> <out-dir> [<rev>]
#   fork-dir      an rx-proc-ghidra checkout (the 0.4.0 release or later: it needs build_release.sh --with-jar)
#   firmware-dir  the .SFL files (rebuild.py verifies and decodes them)
#   out-dir       the rebuild work dir; bundles land in <out-dir>/bundle/{main,sub}, logs in <out-dir>/logs
#   rev           the fork revision to test (default HEAD); one without the 0.5.0 release's languages is refused
#                 by rebuild.py's extension check. Uncommitted fork changes are not tested:
#                 build_release.sh packs committed files, so commit first.
# env: REGRESS_PROGRAMS (default main,sub), STAGE (default ~/ftm150-regress), GHIDRA_VERSION (default 12.1.3)
# Flatpak Ghidra: every path must be under $HOME with no dot-prefixed elements (STAGE and out-dir too).
# then:  python3 -I tools/regress/bundle_metrics.py <old bundle> <out-dir>/bundle/<prog>
set -euo pipefail
die() { echo "regress.sh: $*" >&2; exit 2; }

if [ $# -lt 3 ] || [ $# -gt 4 ]; then sed -n '8,17p' "$0" >&2; exit 2; fi
FORK="$(cd "$1" && pwd)" || die "no such fork dir: $1"
FW="$(cd "$2" && pwd)" || die "no such firmware dir: $2"
OUT="$3"
REV="${4:-HEAD}"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
STAGE="${STAGE:-$HOME/ftm150-regress}"
GHIDRA_VERSION="${GHIDRA_VERSION:-12.1.3}"
PROGRAMS="${REGRESS_PROGRAMS:-main,sub}"
[ -x "$FORK/tools/build_release.sh" ] || die "not an rx-proc-ghidra checkout: $FORK"

clean() { rm -rf "$STAGE/settings" "$STAGE/dist" "$STAGE/build"; }   # never STAGE itself
trap clean EXIT
clean
mkdir -p "$STAGE/dist"

echo "regress: building the -local zip of $REV"
if ! BUILD_DIR="$STAGE/build" DIST_DIR="$STAGE/dist" "$FORK/tools/build_release.sh" --with-jar "$REV" > "$STAGE/dist/build.log" 2>&1; then
    tail -5 "$STAGE/dist/build.log" >&2
    die "build_release.sh --with-jar failed for $REV (log above); the checkout needs the rx-proc-ghidra 0.4.0 release or later"
fi
shopt -s nullglob
zips=("$STAGE"/dist/*-local.zip)
[ ${#zips[@]} -eq 1 ] || die "expected one *-local.zip in $STAGE/dist, found ${#zips[@]}"

EXTS="$STAGE/settings/ghidra/ghidra_${GHIDRA_VERSION}_FLATPAK/Extensions"
mkdir -p "$EXTS"
unzip -q "${zips[0]}" -d "$EXTS"

"$REPO/venv/bin/python" -I "$REPO/tools/rebuild.py" --flatpak --settings-dir "$STAGE/settings" \
    --firmware "$FW" --work "$OUT" --programs "$PROGRAMS" --steps verify,decode,import,analyse2,export
echo "bundles in $OUT/bundle"
