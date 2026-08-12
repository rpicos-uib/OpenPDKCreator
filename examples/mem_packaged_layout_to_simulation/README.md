# mem_packaged_layout_to_simulation

`examples/mem_layout_to_simulation/`'s own workflow -- **layout ->
extraction -> simulation** for `MEM` -- re-run purely against the real,
open_pdks-format packaged tree
(`libs.ref/openmempdk_pr/`, see
[ADR 0014](../../docs/ADR/0014-open-pdks-format-packaging.md)) instead of
the source `cells/MEM/` and `models/` views. Draws nothing new: extracts
`libs.ref/openmempdk_pr/mag/openmempdk_pr__mem.mag` with a real Magic
build and simulates the result against
`libs.ref/openmempdk_pr/spice/openmempdk_pr__mem*.spice` -- to prove the
*packaged* tree, not just the source tree, actually agrees with itself
end to end, the real, chained consumption example ADR 0014's own Future
Work asked for (that ADR verified Magic extraction and an ngspice
simulation against the packaged tree *separately*; this chains them).

## What it demonstrates

1. **Layout, from the packaged tree.**
   `libs.ref/openmempdk_pr/mag/openmempdk_pr__mem.mag` -- a real,
   regenerated copy of `cells/MEM/layout/mem.mag`
   (`scripts/export_open_pdks.py`), loaded and extracted with the same
   `libs.tech/openmempdk/magic/openmempdk.tech` every other example
   uses (that tech file is unchanged and out of scope for ADR 0014 --
   see below).
2. **Extraction still recognizes the device correctly.** Magic's
   `device csubcircuit MEM M2 M1` rule matches on the `M1`/`M2`
   geometry overlap, not on the containing cell's own name (verified
   during ADR 0014's own design) -- so extracting the *renamed*
   packaged `.mag` file still emits the correct `X0 TE BE MEM`.
3. **A real, necessary bridge, found and verified while building this
   example.** `libs.tech/openmempdk/magic/openmempdk.tech`'s extraction
   rule hardcodes the bare device-class name `MEM` -- it was
   deliberately left out of ADR 0014's renaming (that ADR scoped
   `libs.tech/` flattening as separate Future Work). But the packaged
   `spice/openmempdk_pr__mem.spice` defines `.subckt
   openmempdk_pr__mem`, not `.subckt MEM` (ADR 0014's own rewrite, so a
   packaged `xschem/*.sym` netlists correctly against it). Combining
   the two directly fails, confirmed for real:
   `Error: unknown subckt: x0 te be mem`. `run.sh` adds a small, real
   bridge subckt (`.subckt MEM ... X0 TE BE openmempdk_pr__mem ... .ends
   MEM`) mapping the tech file's hardcoded extraction target onto the
   packaged, renamed public wrapper -- documented in the script itself,
   not hidden.
4. **Simulation, purely against the packaged tree.** The extracted
   netlist plus `libs.ref/openmempdk_pr/spice/
   openmempdk_pr__mem__model__tt.corner.spice` (corner card),
   `..._mem__model.spice` (model equations), and `..._mem.spice` (public
   wrapper) -- no `cells/` or `models/` reference anywhere in the
   simulated netlist.

## Running it

```
python3 scripts/export_open_pdks.py   # regenerate libs.ref/openmempdk_pr/ if stale
./run.sh
```

Requires a real `magic` and `ngspice` on `PATH` (see
`docs/eda-toolchain.md`). Uses a temporary directory for all
intermediate files; nothing is written back into the repository.

## Expected result

See `expected_result.md` for the exact extracted netlist and simulated
current, captured from a real run against Magic 8.3.678 and
ngspice-46 -- identical to
`examples/mem_layout_to_simulation/expected_result.md`'s own value,
confirming the packaged tree is electrically equivalent to the source
tree it was generated from.

## What this does *not* yet cover

Same limitations `examples/mem_layout_to_simulation/` already documents
(no per-instance parameter extraction from drawn geometry; no
parasitic annotation), plus one specific to packaging:
`libs.tech/openmempdk/`'s own flattening/renaming to match real
open_pdks exactly (a literal `libs.tech/<tool>/`, not
`libs.tech/openmempdk/<tool>/`) remains real, separate Future Work
(ADR 0014) -- this example's bridge subckt is the concrete, verified
cost of that gap staying open, not a permanent design.
