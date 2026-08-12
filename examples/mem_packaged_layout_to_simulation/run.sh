#!/usr/bin/env bash
# Workflow A, purely from the packaged open_pdks-format tree: layout ->
# extraction -> simulation for MEM, using ONLY libs.ref/openmempdk_pr/
# (never cells/ or models/) for the layout and SPICE views.
#
# This is examples/mem_layout_to_simulation/'s own workflow, re-run
# against libs.ref/openmempdk_pr/mag/openmempdk_pr__mem.mag and
# libs.ref/openmempdk_pr/spice/openmempdk_pr__mem*.spice instead of the
# cells/MEM/ and models/ source views -- the real, chained-end-to-end
# consumption example ADR 0014's Future Work asked for (that ADR
# verified Magic extraction and an ngspice simulation against the
# packaged tree separately; this chains them together the way a real
# tool pointed at an installed PDK actually would).
#
# libs.ref/openmempdk_pr/ is GENERATED (scripts/export_open_pdks.py) --
# if this script fails because it's missing or stale, regenerate it
# first: python3 scripts/export_open_pdks.py
#
# Requires: magic, ngspice on PATH (see docs/eda-toolchain.md).
set -euo pipefail
cd "$(dirname "$0")"
REPO_ROOT="$(cd ../.. && pwd)"
LIBS_REF="$REPO_ROOT/libs.ref/openmempdk_pr"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

if [ ! -f "$LIBS_REF/mag/openmempdk_pr__mem.mag" ]; then
  echo "libs.ref/openmempdk_pr/ is missing -- run: python3 scripts/export_open_pdks.py" >&2
  exit 1
fi

cp "$LIBS_REF/mag/openmempdk_pr__mem.mag" "$WORK/"

cat > "$WORK/extract.tcl" <<EOF
set rc [catch {tech load $REPO_ROOT/libs.tech/openmempdk/magic/openmempdk.tech -override} err]
if {\$rc} { puts "tech load failed: \$err"; quit -noprompt }
load openmempdk_pr__mem
select top cell
extract all
ext2spice lvs
ext2spice openmempdk_pr__mem
quit -noprompt
EOF

echo "== 1. Extracting libs.ref/openmempdk_pr/mag/openmempdk_pr__mem.mag with Magic =="
( cd "$WORK" && magic -dnull -noconsole extract.tcl )

echo
echo "== Extracted netlist (Magic -> ext2spice) =="
cat "$WORK/openmempdk_pr__mem.spice"
cp "$WORK/openmempdk_pr__mem.spice" "$WORK/mem_extracted.spice"

cat > "$WORK/sim.spice" <<EOF
* Simulate the Magic-extracted, packaged-layout netlist purely against
* libs.ref/openmempdk_pr/spice/ -- no cells/ or models/ reference at all.
.include "$LIBS_REF/spice/openmempdk_pr__mem__model__tt.corner.spice"
.include "$LIBS_REF/spice/openmempdk_pr__mem__model.spice"
.include "$LIBS_REF/spice/openmempdk_pr__mem.spice"

* Real, necessary bridge: libs.tech/openmempdk/magic/openmempdk.tech's
* "device csubcircuit MEM M2 M1" extraction rule hardcodes the bare
* device-class name "MEM" regardless of which cell is extracted (ADR
* 0014 kept libs.tech/ out of scope for renaming) -- so the extracted
* "X0 TE BE MEM" line above needs a real adapter mapping "MEM" onto
* the packaged, renamed public wrapper "openmempdk_pr__mem". Confirmed
* directly: without this bridge, ngspice fails with
* "Error: unknown subckt: x0 te be mem" -- a real, verified gap this
* example makes explicit rather than papering over.
.subckt MEM TE BE PARAMS: Ron={Ron} Roff={Roff} Vset={Vset} Vreset={Vreset} Ton={Ton} Toff={Toff} InitialState=0.5 Temperature={Temperature} Area=1.0
X0 TE BE openmempdk_pr__mem Ron={Ron} Roff={Roff} Vset={Vset} Vreset={Vreset} Ton={Ton} Toff={Toff} InitialState={InitialState} Temperature={Temperature} Area={Area}
.ends MEM

.include "$WORK/mem_extracted.spice"

* Same real "read" as examples/mem_layout_to_simulation/: 0.5V is
* comfortably inside the tt-corner dead zone (Vreset=-1.0 < 0.5 <
* Vset=1.0), so .tran ... UIC genuinely reads InitialState=0.5 back
* rather than writing a new state.
VTE TE 0 0.5
VBE BE 0 0

.control
tran 1n 10n UIC
print i(vte)
.endc
.end
EOF

echo
echo "== 2. Simulating the extracted netlist with ngspice, purely against libs.ref/openmempdk_pr/spice/ (tt corner, default InitialState=0.5, held in the dead zone) =="
ngspice -b "$WORK/sim.spice"
