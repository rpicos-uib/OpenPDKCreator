# MEMXBAR

`MEMXBAR` represents a parameterized memristive crossbar abstraction.

## Parameters

- `Rows`
- `Columns`
- `PitchX`
- `PitchY`
- `LineWidth`
- `SelectorPresent`

## Interface note

The crossbar is too wide to encode naturally in plain SPICE without generator support. This initial release therefore uses aggregate bus placeholders and a separate layout-generator stub.

## Status

The geometry generator is provided as a placeholder. Electrical extraction, distributed parasitics, and full port expansion remain TODO.

## Layout / extraction

`layout/memxbar.mag` instantiates `../MEM/layout/mem.mag` twice as
Magic sub-cells (hierarchical composition, per `rules_db/devices.yaml`'s
`extraction_type: hierarchical`), both `TE` pins tied to a shared
`BL_BUS`, both `BE` pins tied to a shared `WL_BUS` -- a small, real,
Magic-verified demonstration of the extraction mechanism, deliberately
**not** yet a real `Rows`/`Columns`-parameterized array (that stays
TODO, matching this device's own SPICE-view fidelity). No native
device rule; verified with a real, passing Netgen LVS run. See
`extracted/memxbar.tcl`,
[ADR 0011](../../docs/ADR/0011-hierarchical-device-extraction.md), and
`examples/memxbar_layout_to_lvs/` for exactly what this does and
doesn't cover.
