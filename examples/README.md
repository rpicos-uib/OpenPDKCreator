# Example projects

This directory contains example designs that exercise the OpenMemPDK primitives at increasing architectural scale.

Each example includes:

- a layout placeholder,
- a SPICE netlist,
- a README describing intent,
- an expected-result document describing what future validated runs should demonstrate.

These examples are not benchmark claims. They are structured handoff points for future regression development.

`mem_layout_to_simulation/` and `mem_layout_schematic_lvs/` are a
different shape: each is a runnable `run.sh` that drives the real FOSS
EDA toolchain (Magic, xschem, Netgen, ngspice -- see
`docs/eda-toolchain.md`) end to end against the repository's own
`cells/MEM/` views, rather than a static SPICE deck. They are the
reference reproduction for the two workflows documented in
[ADR 0008](../docs/ADR/0008-eda-toolchain-coherence-audit.md): layout
-> extraction -> simulation, and layout -> schematic -> LVS ->
simulation.
