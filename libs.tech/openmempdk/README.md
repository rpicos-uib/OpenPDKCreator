# openmempdk technology package

This package groups the technology collateral used by external tools.

## Subdirectories

- `magic/` for Magic layout configuration and extraction placeholders
- `klayout/` for KLayout technology, layer properties, mapping, and PCells
- `lef/` for technology LEF collateral
- `netgen/` for LVS setup handoff

A device's real extraction *procedure* is not technology collateral --
it lives at `cells/<device>/extracted/<device>.tcl`, a view alongside
`layout`/`symbol`/`spice`/`veriloga`/`verilog`/`liberty`/`tests` (see
[ADR 0006](../../docs/ADR/0006-extracted-view-per-cell.md)). An earlier
`extract/` subdirectory here predated that decision, was never
referenced by anything, and has been removed (see
[ADR 0008](../../docs/ADR/0008-eda-toolchain-coherence-audit.md)).
