# mem_layout_schematic_lvs

Workflow B from [ADR 0008](../../docs/ADR/0008-eda-toolchain-coherence-audit.md):
**layout -> schematic -> LVS -> simulation**, for the `MEM` primitive.

Companion to `examples/mem_layout_to_simulation/` (workflow A). Where
that example proves the layout and the SPICE view agree, this one adds
the schematic and LVS steps: does a schematic built from
`cells/MEM/symbol/mem.sym` actually match the layout Magic extracts
from `cells/MEM/layout/mem.mag`?

## What it demonstrates

1. **Layout -> extraction.** Same as workflow A:
   `libs.tech/openmempdk/magic/openmempdk.tech`'s
   `device csubcircuit MEM M2 M1` rule extracts `cells/MEM/layout/mem.mag`
   into `X0 TE BE MEM`.
2. **Schematic -> netlist.** `schematic/mem_test.sch` is a real xschem
   schematic: two net-label components (`lab_generic.sym`) wired to an
   instance of `cells/MEM/symbol/mem.sym`. Netlisting it with xschem
   produces `x1 TE BE mem ...`.
   Building this surfaced a major, previously unverified bug: the
   `.sym` format used throughout this repository (a `P`-line pin
   convention, `symbol_format.py`'s original design) is not real
   xschem syntax at all -- confirmed against a real xschem 3.4.7 build,
   a symbol built entirely from `P` lines netlists with **zero pins**.
   Real xschem pins are `B` (box) elements on layer 5 carrying a
   `name=` attribute. This has been fixed repository-wide (all six
   `cells/*/symbol/*.sym` files, `symbol_format.py`, and the wizard's
   Symbol-tab test suite) -- see ADR 0008.
3. **LVS.** `lvs/setup.tcl` (the repository's real Netgen LVS setup
   file, used as-is) plus Netgen's `lvs` command compares the two
   netlists, each wrapped in an identically-shaped one-instance harness
   subcircuit (comparing a leaf primitive's own empty definition
   directly would trip Netgen's "instanced inside of itself" check --
   wrapping it the way any non-trivial LVS run naturally would is what
   actually exercises the comparison). Result: **circuits match
   uniquely**.
4. **Simulation.** The layout-extracted netlist -- now LVS-confirmed to
   match the schematic -- is simulated with ngspice exactly like
   workflow A's.

## Running it

```
./run.sh
```

Requires a real `magic`, `xschem`, `netgen`, and `ngspice` on `PATH`
(see `docs/eda-toolchain.md`). Uses a temporary directory for all
intermediate files; nothing is written back into the repository.

## Expected result

See `expected_result.md` for the exact output of each of the four
steps, captured from a real run against Magic 8.3.678, xschem 3.4.7,
Netgen 1.5.323, and ngspice-36.

## What this does *not* yet cover

- `lvs/setup.tcl` was used unmodified and needed no `equate`/`property`
  customization for this case, because both sides already agree
  trivially (same subcircuit name, same terminal order). A design
  where they don't agree by construction would need real customization
  there -- this example doesn't exercise that.
- Same scope limits as workflow A: no per-instance parameter
  extraction, no parasitic annotation, and `MEMANTI`/`MEM1T1R`/`MEMXBAR`
  aren't extractable yet (their layouts still need the same
  overlap fix `mem.mag` received).
