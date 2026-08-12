#!/usr/bin/env bash
# Workflow E: hierarchical-composition layout -> LVS, for the MEMXBAR
# primitive.
#
# Same pattern as examples/mempar_layout_to_lvs/ (workflow D) and
# docs/ADR/0011-hierarchical-device-extraction.md: MEMXBAR has no
# native Magic device rule. cells/MEMXBAR/layout/memxbar.mag
# instantiates cells/MEM/layout/mem.mag twice and ties both instances'
# TE (M2) pins to a shared top-level BL_BUS, both BE (M1) pins to a
# shared top-level WL_BUS -- the same safe same-layer-only wiring
# MEMPAR uses.
#
# Deliberately NOT a real Rows x Columns array -- see
# cells/MEMXBAR/extracted/memxbar.tcl's header comment for why two
# instances is the right scope for now, matching
# cells/MEMXBAR/spice/memxbar.spice's own aggregate-bus abstraction.
#
# Requires: magic, netgen on PATH (see docs/eda-toolchain.md).
set -euo pipefail
cd "$(dirname "$0")"
REPO_ROOT="$(cd ../.. && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "== 1. Extracting cells/MEMXBAR/layout/memxbar.mag (which instantiates cells/MEM/layout/mem.mag twice) with Magic =="
cp "$REPO_ROOT/cells/MEMXBAR/layout/memxbar.mag" "$WORK/"
cp "$REPO_ROOT/cells/MEM/layout/mem.mag" "$WORK/"
cat > "$WORK/extract.tcl" <<EOF
set rc [catch {tech load $REPO_ROOT/libs.tech/openmempdk/magic/openmempdk.tech -override} err]
if {\$rc} { puts "tech load failed: \$err"; quit -noprompt }
load memxbar
extract all
ext2spice lvs
ext2spice memxbar
quit -noprompt
EOF
( cd "$WORK" && magic -dnull -noconsole extract.tcl )
echo "Extracted: $(grep '^X' "$WORK/memxbar.spice")"

echo
echo "== 2. Comparing with Netgen LVS (both instances' TE tied to BL_BUS, both BE tied to WL_BUS) =="
cat > "$WORK/layout_side.spice" <<EOF
.subckt mem TE BE
.ends
.subckt memxbar WL_BUS BL_BUS
Xinst_a BL_BUS WL_BUS mem
Xinst_b BL_BUS WL_BUS mem
.ends
.subckt lvs_top WL_BUS BL_BUS
X0 WL_BUS BL_BUS memxbar
.ends
EOF
cat > "$WORK/schematic_side.spice" <<EOF
.subckt mem TE BE
.ends
.subckt memxbar WL_BUS BL_BUS
Xinst_a BL_BUS WL_BUS mem
Xinst_b BL_BUS WL_BUS mem
.ends
.subckt lvs_top WL_BUS BL_BUS
X1 WL_BUS BL_BUS memxbar
.ends
EOF
( cd "$WORK" && netgen -batch lvs "$WORK/schematic_side.spice lvs_top" "$WORK/layout_side.spice lvs_top" \
    "$REPO_ROOT/lvs/setup.tcl" 2>&1 | tail -20 )
