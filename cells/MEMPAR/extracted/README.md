# MEMPAR extracted view

This directory contains the `extracted` view of the `MEMPAR` primitive
-- a view alongside `layout/`, `symbol/`, `spice/`, `veriloga/`,
`verilog/`, `liberty/`, and `tests/` (see
[ADR 0006](../../docs/ADR/0006-extracted-view-per-cell.md)).

Hierarchical composition, the same mechanism as `MEM1T1R`'s: see
`mempar.tcl`'s own header comment and
[ADR 0011](../../docs/ADR/0011-hierarchical-device-extraction.md).

## Status

Verified against a real Magic 8.3 build and a real, passing Netgen LVS
run; see `mempar.tcl` for the exact extracted netlist and
`examples/mempar_layout_to_lvs/expected_result.md` for a full,
reproducible run.
