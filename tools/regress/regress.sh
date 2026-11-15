#!/usr/bin/env bash
# Whole-firmware regression for the RX Ghidra extension: analyse the FTM-150 MAIN (big-endian
# language) and SUB (little-endian) images with a given rx-proc-ghidra checkout and export analysis bundles,
# using the documented two-pass pipeline (docs/workflow.md). Ghidra scripts come from this repo's ghidra_scripts/.
# The user's installed extension and Ghidra projects are not touched.
#
# usage: regress.sh <fork-dir> <firmware-dir> <out-dir> [main|sub ...]   (default: both)
#   fork-dir      an rx-proc-ghidra checkout (data/languages/, Module.manifest)
#   firmware-dir  the decoded images: FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin and
#                 FTM-150_SUB_V0102.SFL.FFE00000.flash.bin
#   out-dir       where the bundles and logs go
# Flatpak Ghidra: every path must be under $HOME with no dot-prefixed elements (STAGE too).
# then:  python3 -I tools/regress/bundle_metrics.py <old bundle> <out-dir>/<name>
set -euo pipefail

if [ $# -lt 3 ]; then sed -n '7,11p' "$0" >&2; exit 2; fi
FORK="$(cd "$1" && pwd)"; FW="$(cd "$2" && pwd)"; OUT="$(mkdir -p "$3" && cd "$3" && pwd)"; shift 3
TARGETS=("${@:-main sub}"); read -ra TARGETS <<<"${TARGETS[*]}"
HERE="$(cd "$(dirname "$0")" && pwd)"
SCRIPTS="$(cd "$HERE/../../ghidra_scripts" && pwd)"
GHIDRA_FLATPAK="${GHIDRA_FLATPAK:-org.ghidra_sre.Ghidra}"
GHIDRA_VERSION="${GHIDRA_VERSION:-12.1.3}"
STAGE="${STAGE:-$HOME/ftm150-regress}"

EXT="$STAGE/ext/config/ghidra/ghidra_${GHIDRA_VERSION}_FLATPAK/Extensions/RX62T"
clean() { rm -rf "$STAGE/ext" "$STAGE/scripts" "$STAGE/proj" "$STAGE/sleigh.log"; }   # never STAGE itself
clean; mkdir -p "$EXT/data/languages" "$STAGE/scripts" "$STAGE/proj"
cp "$FORK"/data/languages/*.{ldefs,pspec,cspec,opinion,slaspec,sinc} "$EXT/data/languages/"
cp "$FORK/Module.manifest" "$EXT/"
printf 'name=RX62T\ndescription=regression staging\nauthor=test\ncreatedOn=\nversion=%s\n' "$GHIDRA_VERSION" > "$EXT/extension.properties"
cp "$SCRIPTS"/*.java "$STAGE/scripts/"

g() { flatpak run --env=JAVA_TOOL_OPTIONS="-XX:-UsePerfData -Dapplication.settingsdir=$STAGE/ext/config" --command="$1" "$GHIDRA_FLATPAK" "${@:2}"; }
for spec in "$EXT"/data/languages/*.slaspec; do g /app/lib/ghidra/support/sleigh "$spec" "${spec%.slaspec}.sla" > "$STAGE/sleigh.log" 2>&1; done

run_target() {
    local name=$1 file=$2 base=$3 lang=$4 seed=$5 proj="p_$1" prog
    prog=$(basename "$file")
    echo "[$name] pass 1: import + analysis ($lang)"
    g /app/lib/ghidra/support/analyzeHeadless "$STAGE/proj" "$proj" -import "$file" \
        -loader BinaryLoader -loader-baseAddr "$base" -processor "$lang" -scriptPath "$STAGE/scripts" \
        -preScript EnableParamId.java -preScript "$seed" -postScript FTM150FixSignatures.java > "$OUT/$name.1.log" 2>&1
    echo "[$name] pass 2: orphans + signatures + export"
    g /app/lib/ghidra/support/analyzeHeadless "$STAGE/proj" "$proj" -process "$prog" -noanalysis \
        -scriptPath "$STAGE/scripts" -postScript FTM150OrphanFunctions.java -postScript FTM150FixSignatures.java \
        -postScript FTM150ExportBundle.java "$OUT/$name" > "$OUT/$name.2.log" 2>&1
    grep -E 'FTM150[A-Za-z]+\.java>' "$OUT/$name.1.log" "$OUT/$name.2.log" | sed -E 's/.*(FTM150[A-Za-z]+\.java>)/  \1/; s/ \(GhidraScript\).*//'
}

for t in "${TARGETS[@]}"; do
    case $t in
        main) run_target main "$FW/FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin" 0xFFF80000 rx62t:BE:32:default FTM150SeedEntries.java ;;
        sub)  run_target sub  "$FW/FTM-150_SUB_V0102.SFL.FFE00000.flash.bin"  0xFFE00000 rx62t:LE:32:default FTM150SubSeed.java ;;
        *) echo "unknown target $t"; exit 2 ;;
    esac
done
clean
echo "bundles in $OUT"
