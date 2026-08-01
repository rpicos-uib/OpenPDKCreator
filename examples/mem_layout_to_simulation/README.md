# mem_layout_to_simulation

Workflow A from [ADR 0008](../../docs/ADR/0008-eda-toolchain-coherence-audit.md):
**layout -> extraction -> simulation**, for the `MEM` primitive.

This is not a new device -- it extracts the repository's own
`cells/MEM/layout/mem.mag` with a real Magic build and simulates the
result, to prove the layout, the technology file, and the SPICE views
actually agree with each other end to end, not just individually.

## What it demonstrates

1. **Layout.** `cells/MEM/layout/mem.mag`: `M1` (bottom electrode) and
   `M2` (top electrode) genuinely overlap over a `MEMOX` region (an
   earlier version of this file drew them side-by-side, touching but
   never overlapping -- found and fixed while building this example;
   see ADR 0008).
2. **Extraction.** `libs.tech/openmempdk/magic/openmempdk.tech`'s
   `extract` section: `device csubcircuit MEM M2 M1` recognizes the
   M1/M2 overlap as a `MEM` instance (Magic's `csubcircuit` class:
   capacitor-style two-plate topology, but named-subcircuit SPICE
   output -- the closest built-in match to a two-terminal, non-MOSFET,
   non-capacitor device). Argument order (`M2` then `M1`) sets the
   emitted terminal order (`TE` then `BE`), matching
   `cells/MEM/spice/mem.spice`'s `.subckt MEM TE BE ...` exactly --
   the same class of ordering mistake as the symbol/subcircuit pin
   order bug documented in ADR 0008 finding 3, checked here too.
3. **Simulation.** The extracted netlist (`X0 TE BE MEM`, no explicit
   parameters -- every extracted instance uses `cells/MEM/spice/mem.spice`'s
   default `PARAMS`, since per-instance parameter extraction from
   drawn geometry is not implemented yet) is combined with a corner
   card and simulated in ngspice exactly like any hand-written
   testbench elsewhere in this repository.

## Running it

```
./run.sh
```

Requires a real `magic` and `ngspice` on `PATH` (see
`docs/eda-toolchain.md`). Uses a temporary directory for all
intermediate files; nothing is written back into the repository.

## Expected result

See `expected_result.md` for the exact extracted netlist and simulated
current, captured from a real run against Magic 8.3.678 and
ngspice-36.

## What this does *not* yet cover

- Per-instance parameter extraction (`Area`, etc.) from drawn geometry
  -- every extracted `MEM` instance today uses the SPICE view's
  default `PARAMS`.
- `MEMANTI`/`MEM1T1R`/`MEMXBAR`: their `cells/*/layout/*.mag` files
  still use the same side-by-side-not-overlapping style `mem.mag` had
  before this example was built, so they are not yet extractable the
  same way. See ADR 0008's Future Work.
- `pex/rules.tcl`'s values are not yet wired into this tech file's
  `extract` section, so the extracted netlist carries no parasitic
  (resistance/capacitance) annotation -- it is a schematic-equivalent
  netlist, not a post-layout one.
