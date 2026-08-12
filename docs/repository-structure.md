# Repository structure

OpenMemPDK follows an OpenPDK-style split between technology, reference views, primitive cells, verification, and examples.

## Top-level directories

| Directory | Purpose |
| --- | --- |
| `docs/` | Project documentation and contributor guidance |
| `examples/` | End-to-end demonstration projects using primitive devices |
| `scripts/` | Utility scripts and validation helpers |
| `tests/` | Repository-level smoke-test documentation and manifests |
| `libs.tech/` | Tool-specific technology files |
| `libs.ref/` | Reference library packaging placeholders |
| `models/` | Compact-model definitions (`models/<name>.spice`/`.va`, the equations) plus per-corner parameter cards (`models/<corner>/<name>.spice`/`.va`, values only) |
| `cells/` | Primitive device definitions and views: `layout`, `lef`, `symbol`, `extracted`, `spice`, `veriloga`, `verilog`, `liberty`, `tests` (see [ADR 0006](ADR/0006-extracted-view-per-cell.md), [ADR 0013](ADR/0013-predefined-cells-and-lef-abstracts.md)) |
| `drc/` | Design-rule placeholders |
| `lvs/` | Layout-versus-schematic generated cross-device metadata only (`setup.tcl`, `device_map.txt`) -- a device's own extraction procedure is its `extracted` view under `cells/`, not here |
| `pex/` | Parasitic extraction placeholders |
| `rules_db/` | Authoritative, program-format source of truth for layers, design rules, extraction parameters, device-recognition rules, and device-to-compact-model bindings (see [ADR 0002](ADR/0002-rule-database-and-pdk-wizard.md), [ADR 0003](ADR/0003-device-recognition-rules.md), [ADR 0004](ADR/0004-compact-model-parameter-linkage.md), [ADR 0005](ADR/0005-lvs-extraction-procedures-are-hand-authored.md), and [ADR 0006](ADR/0006-extracted-view-per-cell.md)) |
| `tutorial/` | `walkthrough.tex`: a step-by-step PDK Wizard walkthrough (blank project through a native and a hierarchical element, real screenshots/logs/plots throughout, none fabricated), `slides.tex`: a Beamer slide-deck version of it, plus the scripts that generated both |

`libs.tech/openmempdk/klayout/openmempdk.lyp`, the layer-map and
LVS-boolean-rules files under `docs/foundry_handoff_template/`,
`drc/rules.drc`, `pex/rules.tcl`, and `lvs/device_map.txt` /
`lvs/setup.tcl` are generated final-format artifacts derived from
`rules_db/` by `scripts/pdk_wizard/`. They should not be hand-edited;
edit `rules_db/` and re-save from the wizard instead.

`models/<name>.{spice,va}` (model definitions), `models/<corner>/<name>.
{spice,va}` (parameter cards), and `cells/<device>/{spice,veriloga,
verilog,extracted}` are the opposite: real, hand-authored text (editable
directly, or via the wizard's Models, Parameter Cards, and Extracted
tabs), never generated. A device's compact model is a definition
(equations, corner-independent) plus whichever corner cards (values
only) it has; see [ADR 0004](ADR/0004-compact-model-parameter-linkage.md).
A native device's extraction algorithm is its real, hand-authored
`extracted` view, kept separate from `lvs/setup.tcl`'s generated
metadata; see
[ADR 0005](ADR/0005-lvs-extraction-procedures-are-hand-authored.md) and
[ADR 0006](ADR/0006-extracted-view-per-cell.md).

## Why this layout

The split mirrors how mature open PDKs separate:

- layout-tool technology setup,
- device and library views,
- physical verification,
- model distribution,
- example integration.

This keeps future flow automation straightforward because tool entry points already live in conventional locations.
