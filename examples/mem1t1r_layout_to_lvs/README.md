# mem1t1r_layout_to_lvs

Workflow C from [ADR 0011](../../docs/ADR/0011-hierarchical-device-extraction.md):
**hierarchical-composition layout -> LVS**, for the `MEM1T1R` primitive.

Companion to `examples/mem_layout_to_simulation/` and
`examples/mem_layout_schematic_lvs/` (workflows A and B, both for
`MEM`'s *native* device-rule recognition). This one is for the other
extraction pattern this repository uses:
`rules_db/devices.yaml`'s `extraction_type: hierarchical`,
`composed_of: [MEM]` devices (`MEM1T1R`, and by declaration also
`MEMSER`/`MEMPAR`/`MEMANTI`/`MEMXBAR`, though only `MEM1T1R`'s layout
has been updated to actually implement it so far).

## What it demonstrates

1. **Layout -> extraction, hierarchically.**
   `cells/MEM1T1R/layout/mem1t1r.mag` instantiates
   `cells/MEM/layout/mem.mag` as a Magic sub-cell and wires it to `BL`/
   `SL` with plain M1/M2 geometry; `WL` is a real pin with no internal
   connection. No `device` rule for `MEM1T1R` exists in
   `libs.tech/openmempdk/magic/openmempdk.tech` -- Magic's ordinary
   hierarchical `extract all` handles the composition on its own.
   Extracting it produces:
   ```
   .subckt mem TE BE
   X0 TE BE MEM
   .ends
   .subckt mem1t1r WL BL SL
   Xmem_0 BL SL mem
   .ends
   ```
   confirming `BL` correctly reaches the instantiated `MEM`'s `TE`
   (top electrode, on `M2`), `SL` reaches its `BE` (bottom electrode,
   on `M1`), and `WL` survives extraction as a real port rather than
   being silently dropped for having no internal connection.

   A native `device subcircuit MEM1T1R MEMVIA M2 M1` rule was tried
   first and *did* work in isolation -- but collided with the plain
   `MEM` rule matching the exact same `M1`/`M2` overlap region, so the
   same geometry got extracted twice, once as a bare `MEM` and once as
   `MEM1T1R`. See ADR 0011's Alternatives Considered for the real
   Magic output that finding is based on.

2. **LVS.** `lvs/setup.tcl` (used as-is, no `equate`/`property`
   customization needed) plus Netgen's `lvs` command compares two
   harness-wrapped instances of the same structural definition above.
   Result: **circuits match uniquely**, with Netgen itself correctly
   reporting the 1 disconnected pin (`WL`) rather than silently
   ignoring it.

## Running it

```
./run.sh
```

Requires a real `magic` and `netgen` on `PATH` (see
`docs/eda-toolchain.md`). Uses a temporary directory for all
intermediate files; nothing is written back into the repository.

## Expected result

See `expected_result.md` for the exact output, captured from a real
run against Magic 8.3.678 and Netgen 1.5.323.

## What this does *not* cover -- read before reusing this pattern

This is a **structural** LVS check, not a full electrical one, and
that is a deliberate scope decision, not an oversight:

- `cells/MEM1T1R/spice/mem1t1r.spice`'s real `.subckt MEM1T1R WL BL SL`
  puts an `SSEL` switch device between `BL` and `MEM`'s node, gated by
  `WL`. This example's "schematic-side" reference does **not** use
  that subcircuit at all -- both LVS sides here are built from the
  same structural definition (one `MEM` instance wired to `BL`/`SL`,
  `WL` unconnected), specifically because this repository's six-layer
  virtual process (`M1`, `MEMOX`, `M2`, `MEMVIA`, `PIN`, `TEXT` --
  see `rules_db/layers.yaml`) has no layer set capable of representing
  a selector transistor physically. Comparing against the real
  `SSEL`-inclusive subcircuit would be an honest, expected LVS
  *mismatch* today, not a bug in this example -- see ADR 0011's
  Context.
- `MEMSER`/`MEMPAR`/`MEMANTI`/`MEMXBAR` are declared
  `extraction_type: hierarchical` the same way but their layouts have
  not been updated to actually instantiate `MEM` sub-cells yet -- this
  example only covers `MEM1T1R`.
- Same underlying-value caveats as workflows A and B: no per-instance
  parameter extraction, no parasitic annotation.
