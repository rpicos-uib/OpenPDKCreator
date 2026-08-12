# Example projects

This directory contains example designs that exercise the OpenMemPDK primitives at increasing architectural scale.

Each example includes:

- a layout placeholder,
- a SPICE netlist,
- a README describing intent,
- an expected-result document describing what future validated runs should demonstrate.

These examples are not benchmark claims. They are structured handoff points for future regression development.

`mem_layout_to_simulation/`, `mem_layout_schematic_lvs/`,
`mem1t1r_layout_to_lvs/`, `mempar_layout_to_lvs/`, and
`memxbar_layout_to_lvs/` are a different shape: each is a runnable
`run.sh` that drives the real FOSS EDA toolchain (Magic, xschem,
Netgen, ngspice -- see `docs/eda-toolchain.md`) end to end against the
repository's own `cells/` views, rather than a static SPICE deck. The
first two are the reference reproduction for the two workflows
documented in
[ADR 0008](../docs/ADR/0008-eda-toolchain-coherence-audit.md): layout
-> extraction -> simulation, and layout -> schematic -> LVS ->
simulation. The other three are the same layout-to-LVS shape extended
to hierarchical devices (`MEM1T1R`, `MEMPAR`, `MEMXBAR`), per
[ADR 0011](../docs/ADR/0011-hierarchical-device-extraction.md).

`mem_packaged_layout_to_simulation/` is `mem_layout_to_simulation/`'s
own workflow re-run purely against the real, packaged
`libs.ref/openmempdk_pr/` tree (see
[ADR 0014](../docs/ADR/0014-open-pdks-format-packaging.md)) instead of
`cells/MEM/`/`models/` -- proving the packaged tree, not just the
source tree, is electrically self-sufficient and equivalent.
