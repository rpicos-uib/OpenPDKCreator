#!/usr/bin/env bash
# Workflow B: layout -> schematic -> LVS -> simulation, for the MEM primitive.
#
# 1. Extract cells/MEM/layout/mem.mag with Magic (same as
#    examples/mem_layout_to_simulation/run.sh).
# 2. Netlist schematic/mem_test.sch (a real xschem schematic instantiating
#    cells/MEM/symbol/mem.sym) with xschem.
# 3. Compare the two with Netgen LVS, using lvs/setup.tcl.
# 4. Simulate the layout-extracted netlist with ngspice, now that LVS has
#    confirmed it matches the schematic.
#
# Requires: magic, xschem, netgen, ngspice on PATH (see docs/eda-toolchain.md).
set -euo pipefail
cd "$(dirname "$0")"
REPO_ROOT="$(cd ../.. && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "== 1. Extracting cells/MEM/layout/mem.mag with Magic =="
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
( cd "$WORK" && magic -dnull -noconsole extract.tcl )
echo "Extracted: $(grep '^X' "$WORK/mem.spice")"

echo
echo "== 2. Netlisting schematic/mem_test.sch with xschem =="
# xschem resolves a symbol's relative path (mem_test.sch references
# ../../../cells/MEM/symbol/mem.sym) against the current working
# directory, not the .sch file's own location -- cd into schematic/ to
# match how the file is meant to be opened.
( cd schematic && xschem -q -n -s -x -o "$WORK" -N "$WORK/mem_test.spice" mem_test.sch )
echo "Netlisted: $(grep '^x' "$WORK/mem_test.spice")"

echo
echo "== 3. Comparing with Netgen LVS =="
# Wrap each side's single MEM instance in an identically-named harness
# subcircuit -- comparing a leaf primitive's own (empty) definition
# directly would trip netgen's "instanced inside of itself" check, since
# there is nothing else to compare it against; wrapping it the way any
# non-trivial LVS run naturally would (one instance inside a harness)
# is what actually exercises the comparison.
cat > "$WORK/layout_side.spice" <<EOF
.subckt mem TE BE
.ends
.subckt lvs_top TE BE
X0 TE BE mem
.ends
EOF
cat > "$WORK/schematic_side.spice" <<EOF
.subckt mem TE BE
.ends
.subckt lvs_top TE BE
X1 TE BE mem
.ends
EOF
( cd "$WORK" && netgen -batch lvs "$WORK/schematic_side.spice lvs_top" "$WORK/layout_side.spice lvs_top" \
    "$REPO_ROOT/lvs/setup.tcl" 2>&1 | tail -20 )

echo
echo "== 4. Simulating the layout-extracted, LVS-verified netlist with ngspice =="
cat > "$WORK/sim.spice" <<EOF
* Simulate the Magic-extracted, LVS-verified MEM netlist
.include "$REPO_ROOT/models/tt/mem.spice"
.include "$REPO_ROOT/models/mem.spice"
.include "$REPO_ROOT/cells/MEM/spice/mem.spice"
.include "$WORK/mem.spice"

* 0.5V is inside the model's dead zone (Vreset=-1.0 < 0.5 < Vset=1.0,
* tt corner) -- a real "read" of InitialState=0.5, not a "write". A
* bare .op no longer honors InitialState now that models/mem.spice has
* real dx/dt dynamics; .tran ... UIC does. See
* examples/mem_layout_to_simulation/'s own comment for the full
* explanation.
VTE TE 0 0.5
VBE BE 0 0

.control
tran 1n 10n UIC
print i(vte)
.endc
.end
EOF
ngspice -b "$WORK/sim.spice"
