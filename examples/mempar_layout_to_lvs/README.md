# mempar_layout_to_lvs

Workflow D from [ADR 0011](../../docs/ADR/0011-hierarchical-device-extraction.md):
**hierarchical-composition layout -> LVS**, for the `MEMPAR` primitive.

Companion to `examples/mem1t1r_layout_to_lvs/` (workflow C), using the
same hierarchical-composition mechanism -- `MEMPAR`'s case is simpler:
two `MEM` sub-cell instances with both `TE` pins tied together and both
`BE` pins tied together, no via bridge between different mask layers
needed anywhere.

## What it demonstrates

1. **Layout -> extraction, hierarchically.**
   `cells/MEMPAR/layout/mempar.mag` instantiates
   `cells/MEM/layout/mem.mag` twice and wires both instances the same
   way a real parallel connection would: a single `M2` rail touching
   both `TE` pins, a single `M1` rail touching both `BE` pins. No
   `device` rule for `MEMPAR` exists in
   `libs.tech/openmempdk/magic/openmempdk.tech`. Extracting it
   produces:
   ```
   .subckt mem TE BE
   X0 TE BE MEM
   .ends
   Xinst_a TE inst_b/BE mem
   Xinst_b TE inst_b/BE mem
   ```
   confirming both instances share the same `TE` net and the same `BE`
   net -- a real parallel connection, not just two independent
   devices.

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

## What this does *not* cover

- `cells/MEMPAR/spice/mempar.spice`'s real `.subckt MEMPAR TE BE` is
  still a lumped, `N`-parameterized equivalent-resistance abstraction
  (`Req_on = N * Ron`, etc.), not two real device instances -- this
  layout's two real `MEM` instances are a step *more* physically real
  than that SPICE view, not a match to it. No electrical-equivalence
  claim is made between them.
- Only `N=2` (two instances) is built and verified, not an arbitrary
  parameterized `N` -- see `cells/MEMPAR/extracted/mempar.tcl`'s header
  comment and ADR 0011's Future Work.
