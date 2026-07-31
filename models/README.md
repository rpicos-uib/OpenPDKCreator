# Compact models

This directory holds two distinct kinds of file for the `MEM` device family:

- `mem.spice`, `mem.va` (directly under this directory) — the model **definition**: the equations, corner-independent by construction.
- `<corner>/mem.spice`, `<corner>/mem.va` (`tt`/`ff`/`ss`/`mc`) — parameter **cards**: values only (`.param` statements or `` `define `` macros), no equations. Monte Carlo (`mc`) expresses variability as a jittered value (e.g. `agauss()`), not a different equation.

These files are real, hand-authored SPICE/Verilog-A text — not generated. The PDK Wizard's Models tab and Parameter Cards tab (`scripts/pdk_wizard/`) are convenience editors over them; a device is assigned to a named model via `rules_db/device_models.yaml` (see [ADR 0004](../docs/ADR/0004-compact-model-parameter-linkage.md)).

## Important note

The files in this directory mark the exact insertion points for future calibrated compact models. They are syntactically realistic scaffolds, not validated physics.
