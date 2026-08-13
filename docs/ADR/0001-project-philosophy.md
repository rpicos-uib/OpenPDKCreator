# Title

Project Philosophy and Repository Architecture for OpenPDKCreator

# Status

Accepted

# Date

2026-07-06

# Context

This repository (renamed `OpenPDKCreator` in
[ADR 0016](0016-openpdkcreator-tool-identity.md); referred to below by
its name at the time, `OpenMemPDK`) aims to ship the first complete,
open-source, OpenPDK-compatible Process Design Kit (PDK) for memristive
technologies — a role analogous to what Sky130 occupies for open CMOS.
No such reference PDK exists today for memristor-based analog, digital,
and in-memory-computing design.

Before any device, model, or verification content could be written, three
foundational questions had to be answered:

1. Should the repository invent its own layout and conventions, or follow the
   conventions established by mature open PDKs?
2. Should logical circuit devices (what a designer instantiates) and physical
   fabrication technologies (how a device is realized in silicon or oxide) be
   represented as one concept or kept strictly separate?
3. Should the initial release attempt to ship calibrated, foundry-accurate
   data, or establish a stable interface first and backfill fidelity later?

These questions are foundational: nearly every other decision in the
repository (directory layout, primitive set, technology plugin interface,
DRC/LVS/PEX placeholder strategy) depends on the answers given here. This ADR
records the decision retroactively, covering the architecture already
established by the initial repository scaffold (commit `7f0ab47`, "Initial
OpenMemPDK scaffold"), and formalizes it as the baseline that all future ADRs
build on.

# Decision

OpenPDKCreator MUST follow an OpenPDK-style repository layout modeled on
SkyWater's SKY130, so that engineers already familiar with mature open PDKs
can navigate the project without relearning conventions. Concretely, the
top-level layout is:

```
openmempdk/
├── docs/          # Specification-first documentation, including ADRs
├── examples/      # End-to-end demonstrations of primitive devices
├── scripts/       # Repository validation helpers
├── tests/         # Repository-level smoke-test manifests
├── libs.tech/     # Tool-specific technology files (Magic, KLayout, LEF, netgen)
├── libs.ref/      # Reference library packaging
├── models/        # Compact-model placeholders by process corner (tt/ff/ss/mc)
├── cells/         # Primitive device definitions and views
├── drc/           # Design-rule placeholders
├── lvs/           # Layout-versus-schematic mapping and setup
└── pex/           # Parasitic extraction placeholders
```

OpenPDKCreator MUST separate **logical devices** from **physical technologies** as
a first-class architectural boundary. Circuit schematics reference logical
primitives only; a technology library supplies layers, colors, DRC, LVS,
extraction, compact models, and PCells for a specific fabrication process
(generic, ReRAM, CBRAM, PCM, ferroelectric, ...). Logical cells MUST NOT
encode assumptions about which technology realizes them. This is what allows
the same schematic to retarget across memristive technologies without
modification.

OpenPDKCreator MUST adopt a **specification-first** philosophy: documentation
defines intended behavior, and software implements the documentation, not the
reverse. Every directory carries a `README.md`; every architecturally
significant decision is recorded as an ADR under `docs/ADR/`, numbered
sequentially, using the template defined in the project's contributor
instructions.

OpenPDKCreator MUST prioritize **repository shape and interface stability** over
initial device fidelity. The first release intentionally ships:

- a virtual, generic six-layer process (`M1`, `MEMOX`, `M2`, `MEMVIA`, `PIN`,
  `TEXT`) not tied to any foundry,
- placeholder compact models, DRC limits, and PEX parameters with explicit
  `TODO` markers documenting what future contributors must supply,
- six logical primitives only (`MEM`, `MEMSER`, `MEMPAR`, `MEMANTI`,
  `MEM1T1R`, `MEMXBAR`), each with a complete view set (layout, symbol,
  spice, veriloga, verilog, liberty, tests) even where the view content is a
  documented placeholder.

This is a deliberate acceptance of low physical fidelity in exchange for a
stable, well-documented interface that later phases (research-grade models,
verification fidelity, broader library support — see `docs/roadmap.md`) can
build on without breaking existing users.

# Alternatives Considered

**Invent a novel, memristor-specific repository layout.** Rejected. A custom
layout would remove the ability of engineers experienced with SKY130,
GlobalFoundries 180MCU, or similar open PDKs to onboard quickly, and would
provide no offsetting benefit — memristive devices do not require a
fundamentally different project shape than existing open PDKs, only
additional device- and layer-specific content within that shape.

**Merge logical devices and physical technology into a single description per
technology (i.e., let each technology define its own device set).** Rejected.
This would force every technology plugin to redefine circuit-level
abstractions, break schematic portability across technologies, and
contradict the project's stated goal of supporting "generic memristor
technologies, oxide ReRAM, CBRAM, PCM, ferroelectric devices, and future
technologies without changing circuit schematics."

**Ship only calibrated, foundry-accurate models and DRC data from the first
commit, deferring publication until real technology data is available.**
Rejected. No foundry-qualified memristive process is publicly available
today, and waiting for one would block establishment of the interfaces,
naming conventions, and tooling entry points that the community needs to
start contributing. Explicit placeholders with documented `TODO` markers were
judged preferable to indefinite delay.

**Treat documentation as a byproduct of implementation, written after code
stabilizes.** Rejected. For a project intended to become long-lived
community infrastructure, unstated design intent is a liability; the
specification-first approach forces architectural decisions to be justified
in writing before they are implemented, and gives future contributors (human
or AI) a durable record of *why*, not just *what*.

# Consequences

**Repository organization.** The SKY130-inspired layout is now a stable
contract. Adding new top-level directories, renaming existing ones, or
changing what a directory is responsible for is an architectural change that
requires its own ADR per the AI Contributor Policy.

**Interoperability.** Following established OpenPDK conventions (Magic,
KLayout, LEF, Netgen, ngspice/Xyce entry points) makes it more likely that
existing open-source EDA tooling can consume `openmempdk` with minimal
adaptation, and lowers the barrier for tool maintainers to add memristor
support.

**Maintainability.** The logical/technology separation means new fabrication
technologies can be added as plugins under a future `technologies/` (or
equivalent) directory without touching `cells/`, and without risking silent
divergence between how a device is drawn for schematic purposes and how it is
actually reconstructed by extraction.

**Performance.** Not directly affected at this stage; no simulation or
extraction performance work has been done yet.

**Extensibility.** Locking in the six-primitive set and the view-per-primitive
structure (layout/symbol/spice/veriloga/verilog/liberty/tests) gives later
phases (Phase 2 onward in `docs/roadmap.md`) a fixed target to populate
rather than a moving one. The cost is that adding a seventh primitive, or
changing what views a primitive must provide, is now a deliberate,
documented, ADR-gated decision rather than an incidental one.

**Cost of the placeholder-first approach.** Until Phase 2–3 of the roadmap
land, no artifact in this repository (compact model, DRC limit, PEX
parameter) should be treated as physically predictive. This is an accepted
and clearly documented limitation, not a defect, but it does mean the
repository cannot yet be used for anything beyond structural, interface, and
flow-integration work.

# Future Work

- As concrete fabrication technologies are added (ReRAM, CBRAM, PCM,
  ferroelectric), a follow-up ADR MUST define the technology plugin
  interface referenced in `claude.md` (the `technologies/` directory and its
  contract with `cells/`), since the current scaffold implements only a
  single generic technology under `libs.tech/`.
- A follow-up ADR should formalize the migration path (if any) from the
  current SKY130-style `libs.tech/` / `libs.ref/` layout to the
  `technologies/` / `primitives/` / `interfaces/` / `eda/` layout sketched as
  the long-term target, or explicitly supersede that target in favor of the
  layout implemented here.
- Once research-grade compact models are integrated (roadmap Phase 2), a
  follow-up ADR should define the compact-model API referenced in
  `claude.md`'s ADR index example (`0009-compact-model-api.md`).
- The specific numbering and topic assignment of subsequent ADRs
  (`0002`, `0003`, ...) is left open; this ADR only establishes the
  philosophy and layout that later, more granular ADRs will refine.
