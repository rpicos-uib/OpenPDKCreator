#!/usr/bin/env bash
# Workflow A: layout -> extraction -> simulation, for the MEM primitive.
#
# Draws nothing new -- extracts cells/MEM/layout/mem.mag with a real Magic
# build, using libs.tech/openmempdk/magic/openmempdk.tech's
# "device csubcircuit MEM M2 M1" rule (see docs/ADR/0008), then simulates
# the resulting netlist with ngspice. This is the reproduction script for
# examples/mem_layout_to_simulation/expected_result.md.
#
# Requires: magic, ngspice on PATH (see docs/eda-toolchain.md).
set -euo pipefail
cd "$(dirname "$0")"
REPO_ROOT="$(cd ../.. && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

cp "$REPO_ROOT/cells/MEM/layout/mem.mag" "$WORK/"

cat > "$WORK/extract.tcl" <<EOF
set rc [catch {tech load $REPO_ROOT/libs.tech/openmempdk/magic/openmempdk.tech -override} err]
if {\$rc} { puts "tech load failed: \$err"; quit -noprompt }
load mem
select top cell
extract all
ext2spice lvs
ext2spice mem
quit -noprompt
EOF

echo "== 1. Extracting cells/MEM/layout/mem.mag with Magic =="
( cd "$WORK" && magic -dnull -noconsole extract.tcl )

echo
echo "== Extracted netlist (Magic -> ext2spice) =="
cat "$WORK/mem.spice"
cp "$WORK/mem.spice" "$WORK/mem_extracted.spice"

cat > "$WORK/sim.spice" <<EOF
* Simulate the Magic-extracted MEM netlist
.include "$REPO_ROOT/models/tt/mem.spice"
.include "$REPO_ROOT/models/mem.spice"
.include "$REPO_ROOT/cells/MEM/spice/mem.spice"
.include "$WORK/mem_extracted.spice"

VTE TE 0 1.0
VBE BE 0 0

.op
.control
run
print i(vte)
.endc
.end
EOF

echo
echo "== 2. Simulating the extracted netlist with ngspice (tt corner, default InitialState=0.5) =="
ngspice -b "$WORK/sim.spice"
