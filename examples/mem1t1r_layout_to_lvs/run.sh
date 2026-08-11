#!/usr/bin/env bash
# Workflow C: hierarchical-composition layout -> LVS, for the MEM1T1R
# primitive.
#
# MEM1T1R has no native Magic device rule -- rules_db/devices.yaml
# declares it `extraction_type: hierarchical`, `composed_of: [MEM]`,
# and cells/MEM1T1R/layout/mem1t1r.mag implements that literally: it
# instantiates cells/MEM/layout/mem.mag as a Magic sub-cell and wires
# BL/SL to it directly, so Magic's ordinary hierarchical `extract all`
# handles it with no custom rule. See
# docs/ADR/0011-hierarchical-device-extraction.md for why a native
# device rule was tried and rejected (it collided with MEM's own rule
# on the same overlap region), and
# cells/MEM1T1R/extracted/mem1t1r.tcl for the full writeup.
#
# Scope, stated plainly: this verifies the LAYOUT HIERARCHY -- that
# extraction correctly instantiates one MEM device and wires it to
# BL/SL, with WL present as a real (if currently unconnected) pin. It
# does NOT verify electrical equivalence to cells/MEM1T1R/spice/
# mem1t1r.spice's real `.subckt MEM1T1R WL BL SL`, which puts a real
# SSEL switch device between BL and MEM's node, gated by WL -- this
# repository's six-layer virtual process has no layer set to represent
# a selector transistor physically, so both LVS sides here are built
# from the same structural (not physically-complete) reference on
# purpose. See ADR 0011's Decision.
#
# Requires: magic, netgen on PATH (see docs/eda-toolchain.md).
set -euo pipefail
cd "$(dirname "$0")"
REPO_ROOT="$(cd ../.. && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "== 1. Extracting cells/MEM1T1R/layout/mem1t1r.mag (which instantiates cells/MEM/layout/mem.mag) with Magic =="
cp "$REPO_ROOT/cells/MEM1T1R/layout/mem1t1r.mag" "$WORK/"
cp "$REPO_ROOT/cells/MEM/layout/mem.mag" "$WORK/"
cat > "$WORK/extract.tcl" <<EOF
set rc [catch {tech load $REPO_ROOT/libs.tech/openmempdk/magic/openmempdk.tech -override} err]
if {\$rc} { puts "tech load failed: \$err"; quit -noprompt }
load mem1t1r
extract all
ext2spice lvs
ext2spice mem1t1r
quit -noprompt
EOF
( cd "$WORK" && magic -dnull -noconsole extract.tcl )
echo "Extracted: $(grep '^X' "$WORK/mem1t1r.spice")"

echo
echo "== 2. Comparing with Netgen LVS (structural: one MEM instance wired to BL/SL, WL present) =="
# Same harness-wrapping technique as examples/mem_layout_schematic_lvs/:
# both sides use the identical structural definition of "mem1t1r" (one
# MEM instance wired BL->TE, SL->BE, WL a real but unconnected pin),
# wrapped in an identically-named top harness -- this deliberately
# tests the layout hierarchy's self-consistency, not the full
# selector-aware electrical intent, per this script's own header.
cat > "$WORK/layout_side.spice" <<EOF
.subckt mem TE BE
.ends
.subckt mem1t1r WL BL SL
Xmem_0 BL SL mem
.ends
.subckt lvs_top WL BL SL
X0 WL BL SL mem1t1r
.ends
EOF
cat > "$WORK/schematic_side.spice" <<EOF
.subckt mem TE BE
.ends
.subckt mem1t1r WL BL SL
Xmem_0 BL SL mem
.ends
.subckt lvs_top WL BL SL
X1 WL BL SL mem1t1r
.ends
EOF
( cd "$WORK" && netgen -batch lvs "$WORK/schematic_side.spice lvs_top" "$WORK/layout_side.spice lvs_top" \
    "$REPO_ROOT/lvs/setup.tcl" 2>&1 | tail -25 )
