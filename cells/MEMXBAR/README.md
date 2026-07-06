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
