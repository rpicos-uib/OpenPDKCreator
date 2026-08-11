# memxbar_layout_to_lvs

Workflow E from [ADR 0011](../../docs/ADR/0011-hierarchical-device-extraction.md):
**hierarchical-composition layout -> LVS**, for the `MEMXBAR`
primitive.

Companion to `examples/mempar_layout_to_lvs/` (workflow D), same
mechanism, renamed pins (`WL_BUS`/`BL_BUS` instead of `TE`/`BE`) to
match `MEMXBAR`'s real port list.

## What it demonstrates

1. **Layout -> extraction, hierarchically.**
   `cells/MEMXBAR/layout/memxbar.mag` instantiates `cells/MEM/layout/
   mem.mag` twice, tying both instances' `TE` (`M2`) pins to a shared
   `BL_BUS` and both `BE` (`M1`) pins to a shared `WL_BUS`. No
   `device` rule for `MEMXBAR` exists in
   `libs.tech/openmempdk/magic/openmempdk.tech`. Extracting it
   produces:
   ```
   .subckt mem TE BE
   X0 TE BE MEM
   .ends
   Xinst_a BL_BUS inst_b/BE mem
   Xinst_b BL_BUS inst_b/BE mem
   ```
   confirming both instances share the same `BL_BUS` net and the same
   `WL_BUS` net.

2. **LVS.** `lvs/setup.tcl` (used as-is) plus Netgen's `lvs` command
   compares two harness-wrapped instances of the same structural
   definition. Result: **circuits match uniquely**.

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

This is a small, two-instance demonstration, **not** a real
`Rows`/`Columns`-parameterized crossbar array:

- `cells/MEMXBAR/spice/memxbar.spice`'s real `.subckt MEMXBAR WL_BUS
  BL_BUS` is itself still an aggregate-bus placeholder (a single
  high-value resistor between the two bus nodes, not real array
  elaboration) -- this layout's two real `MEM` instances sharing those
  same two bus nets is consistent with, not a claim beyond, that
  fidelity level.
- A real `Rows=8`/`Columns=8` array with per-row/per-column bus
  segmentation (rather than one aggregate `WL_BUS`/`BL_BUS` node each)
  is real future work, and will need a generated (Tcl-scripted, not
  hand-authored) layout -- see
  `cells/MEMXBAR/extracted/memxbar.tcl`'s header comment and
  [ADR 0011](../../docs/ADR/0011-hierarchical-device-extraction.md)'s
  Future Work. `libs.tech/openmempdk/klayout/pymacros/
  openmempdk_pcells.py`'s `create_crossbar()` generates comparable
  *GDS geometry only* (KLayout, not Magic) with no connectivity data at
  all -- it is not a shortcut for this, and a real Magic array
  generator would be new work.
