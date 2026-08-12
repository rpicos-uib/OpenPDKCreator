# Technology libraries

Tool-facing technology files, in the real open_pdks
`libs.tech/<tool>/` layout (see
[ADR 0015](../docs/ADR/0015-flatten-libs-tech.md) -- confirmed against
real open_pdks source: a flat `libs.tech/<tool>/` directory, with the
PDK's own name kept in the *file*, not the directory).

## Subdirectories

- `magic/` for Magic layout configuration and extraction placeholders
- `klayout/` for KLayout technology, layer properties, mapping, and PCells
- `lef/` for technology LEF collateral
- `netgen/` for LVS setup handoff

A device's real extraction *procedure* is not technology collateral --
it lives at `cells/<device>/extracted/<device>.tcl`, a view alongside
`layout`/`symbol`/`spice`/`veriloga`/`verilog`/`liberty`/`tests` (see
[ADR 0006](../docs/ADR/0006-extracted-view-per-cell.md)). An earlier
`extract/` subdirectory here predated that decision, was never
referenced by anything, and has been removed (see
[ADR 0008](../docs/ADR/0008-eda-toolchain-coherence-audit.md)).
