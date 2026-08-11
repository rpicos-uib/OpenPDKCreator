# MEMXBAR extracted view

This directory contains the `extracted` view of the `MEMXBAR` primitive
-- a view alongside `layout/`, `symbol/`, `spice/`, `veriloga/`,
`verilog/`, `liberty/`, and `tests/` (see
[ADR 0006](../../docs/ADR/0006-extracted-view-per-cell.md)).

Hierarchical composition, the same mechanism as `MEM1T1R`'s: see
`memxbar.tcl`'s own header comment and
[ADR 0011](../../docs/ADR/0011-hierarchical-device-extraction.md).

## Status

Verified against a real Magic 8.3 build and a real, passing Netgen LVS
run, for a small two-instance demonstration -- not yet the full
`Rows`/`Columns`-parameterized array `cells/MEMXBAR/spice/
memxbar.spice`'s parameters imply. See `memxbar.tcl` for exactly what
is and isn't covered, and
`examples/memxbar_layout_to_lvs/expected_result.md` for a full,
reproducible run.
