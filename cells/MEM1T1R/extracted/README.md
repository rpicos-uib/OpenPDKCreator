# MEM1T1R extracted view

This directory contains the `extracted` view of the `MEM1T1R` primitive
-- a view alongside `layout/`, `symbol/`, `spice/`, `veriloga/`,
`verilog/`, `liberty/`, and `tests/` (see
[ADR 0006](../../docs/ADR/0006-extracted-view-per-cell.md)).

Unlike `MEM`'s extracted view (a custom Tcl procedure describing a
native `device csubcircuit` recognition rule), `mem1t1r.tcl` here
documents a **hierarchical composition**: `cells/MEM1T1R/layout/
mem1t1r.mag` instantiates `cells/MEM/layout/mem.mag` as a Magic
sub-cell and wires it directly, so Magic's ordinary hierarchical
extraction handles it with no custom device rule at all. See
`mem1t1r.tcl`'s own header comment for the full reasoning, and
[ADR 0011](../../docs/ADR/0011-hierarchical-device-extraction.md) for
why this is the right mechanism for a `composed_of`-declared device
(per [ADR 0003](../../docs/ADR/0003-device-recognition-rules.md)) and
what its real, tool-verified scope is and isn't.

## Status

Verified against a real Magic 8.3 build (see `mem1t1r.tcl` for the
exact extracted netlist and
`examples/mem1t1r_layout_to_lvs/expected_result.md` for a full,
reproducible run). The verified scope is layout hierarchy and wiring
only -- `WL` is confirmed present as a real pin, not electrical
equivalence to `cells/MEM1T1R/spice/mem1t1r.spice`'s real
selector-switch topology, which this repository's process has no
layer set to represent physically.
