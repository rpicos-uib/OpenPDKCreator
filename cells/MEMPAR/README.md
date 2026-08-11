# MEMPAR

`MEMPAR` represents `N` parallel memristors connected in parallel and exposed as a two-terminal primitive.

## Ports

- `TE`
- `BE`

## Parameters

- `N`
- `Pitch`

## Status

The SPICE view (`spice/mempar.spice`) uses an equivalent placeholder
abstraction (a lumped, `N`-scaled equivalent resistance), not real
per-instance branches. Future work should generate explicit branches
for arbitrary `N` when simulator integration is defined.

## Layout / extraction

`layout/mempar.mag` instantiates `../MEM/layout/mem.mag` twice as
Magic sub-cells (hierarchical composition, per `rules_db/devices.yaml`'s
`extraction_type: hierarchical`) -- both instances' `TE` pins tied
together, both `BE` pins tied together, a real (if fixed at `N=2`)
step beyond the SPICE view's own lumped abstraction. No native device
rule; verified against a real Magic build with a real, passing Netgen
LVS run. See `extracted/mempar.tcl`,
[ADR 0011](../../docs/ADR/0011-hierarchical-device-extraction.md), and
`examples/mempar_layout_to_lvs/`.
