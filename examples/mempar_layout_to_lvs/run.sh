#!/usr/bin/env bash
# Workflow D: hierarchical-composition layout -> LVS, for the MEMPAR
# primitive.
#
# Same pattern as examples/mem1t1r_layout_to_lvs/ and
# docs/ADR/0011-hierarchical-device-extraction.md: MEMPAR has no native
# Magic device rule. cells/MEMPAR/layout/mempar.mag instantiates
# cells/MEM/layout/mem.mag twice and ties both instances' TE (M2) pins
# to a shared top-level TE, both BE (M1) pins to a shared top-level BE
# -- a genuinely safer case than MEM1T1R's: parallel composition only
# ever needs same-layer ties, never the M1<->M2 via bridge that
# MEMSER/MEMANTI would need and that this technology's `connect`
# section does not yet support (see ADR 0011's amended Future Work).
#
# Requires: magic, netgen on PATH (see docs/eda-toolchain.md).
set -euo pipefail
cd "$(dirname "$0")"
REPO_ROOT="$(cd ../.. && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "== 1. Extracting cells/MEMPAR/layout/mempar.mag (which instantiates cells/MEM/layout/mem.mag twice) with Magic =="
cp "$REPO_ROOT/cells/MEMPAR/layout/mempar.mag" "$WORK/"
cp "$REPO_ROOT/cells/MEM/layout/mem.mag" "$WORK/"
cat > "$WORK/extract.tcl" <<EOF
set rc [catch {tech load $REPO_ROOT/libs.tech/openmempdk/magic/openmempdk.tech -override} err]
if {\$rc} { puts "tech load failed: \$err"; quit -noprompt }
load mempar
extract all
ext2spice lvs
ext2spice mempar
quit -noprompt
EOF
( cd "$WORK" && magic -dnull -noconsole extract.tcl )
echo "Extracted: $(grep '^X' "$WORK/mempar.spice")"

echo
echo "== 2. Comparing with Netgen LVS (both instances' TE tied together, both BE tied together) =="
cat > "$WORK/layout_side.spice" <<EOF
.subckt mem TE BE
.ends
.subckt mempar TE BE
Xinst_a TE BE mem
Xinst_b TE BE mem
.ends
.subckt lvs_top TE BE
X0 TE BE mempar
.ends
EOF
cat > "$WORK/schematic_side.spice" <<EOF
.subckt mem TE BE
.ends
.subckt mempar TE BE
Xinst_a TE BE mem
Xinst_b TE BE mem
.ends
.subckt lvs_top TE BE
X1 TE BE mempar
.ends
EOF
( cd "$WORK" && netgen -batch lvs "$WORK/schematic_side.spice lvs_top" "$WORK/layout_side.spice lvs_top" \
    "$REPO_ROOT/lvs/setup.tcl" 2>&1 | tail -20 )
