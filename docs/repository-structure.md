# Repository structure

`openmempdk`, the demo PDK OpenPDKCreator ships, follows an OpenPDK-style split between technology, reference views, primitive cells, verification, and examples.

## Top-level directories

| Directory | Purpose |
| --- | --- |
| `docs/` | Project documentation and contributor guidance |
| `examples/` | End-to-end demonstration projects using primitive devices |
| `scripts/` | Utility scripts and validation helpers |
| `tests/` | Repository-level smoke-test documentation and manifests |
| `libs.tech/` | Tool-specific technology files, one flat `libs.tech/<tool>/` directory per tool (`magic/`, `klayout/`, `netgen/`, `lef/`), matching real open_pdks (see [ADR 0015](ADR/0015-flatten-libs-tech.md)) |
| `libs.ref/` | `openmempdk_pr/{mag,xschem,spice,veriloga,verilog,lib,lef,extracted,tests}/` -- the real, open_pdks-format packaged PDK, generated from `cells/`/`models/` by `scripts/export_open_pdks.py` (see [ADR 0014](ADR/0014-open-pdks-format-packaging.md)) |
| `models/` | Compact-model definitions (`models/<name>.spice`/`.va`, the equations) plus per-corner parameter cards (`models/<corner>/<name>.spice`/`.va`, values only) |
| `cells/` | Primitive device definitions and views: `layout`, `lef`, `symbol`, `extracted`, `spice`, `veriloga`, `verilog`, `liberty`, `tests` (see [ADR 0006](ADR/0006-extracted-view-per-cell.md), [ADR 0013](ADR/0013-predefined-cells-and-lef-abstracts.md)) |
| `drc/` | Design-rule placeholders |
| `lvs/` | Layout-versus-schematic generated cross-device metadata only (`setup.tcl`, `device_map.txt`) -- a device's own extraction procedure is its `extracted` view under `cells/`, not here |
| `pex/` | Parasitic extraction placeholders |
| `rules_db/` | Authoritative, program-format source of truth for layers, design rules, extraction parameters, device-recognition rules, and device-to-compact-model bindings (see [ADR 0002](ADR/0002-rule-database-and-pdk-wizard.md), [ADR 0003](ADR/0003-device-recognition-rules.md), [ADR 0004](ADR/0004-compact-model-parameter-linkage.md), [ADR 0005](ADR/0005-lvs-extraction-procedures-are-hand-authored.md), and [ADR 0006](ADR/0006-extracted-view-per-cell.md)) |
| `tutorial/` | `walkthrough.tex`: a step-by-step PDK Wizard walkthrough (blank project through a native and a hierarchical element, real screenshots/logs/plots throughout, none fabricated), `slides.tex`: a Beamer slide-deck version of it, plus the scripts that generated both |
| `projects/` | Every non-default project's own self-contained subtree, `projects/<name>/{rules_db,cells,models,libs.tech}/` -- created blank via `python3 wizard.py --project <name>`, or populated for real from an external open_pdks-format PDK via `python3 scripts/import_open_pdks.py <path> --name <name>` (see [ADR 0017](ADR/0017-multi-project-support-and-open-pdks-import.md)). Does not exist until a first non-default project is created or imported. |

`libs.tech/klayout/openmempdk.lyp`, the layer-map and
LVS-boolean-rules files under `docs/foundry_handoff_template/`,
`drc/rules.drc`, `pex/rules.tcl`, and `lvs/device_map.txt` /
`lvs/setup.tcl` are generated final-format artifacts derived from
`rules_db/` by `scripts/pdk_wizard/`. They should not be hand-edited;
edit `rules_db/` and re-save from the wizard instead.

`libs.ref/openmempdk_pr/*` is generated too, but from `cells/`/`models/`
instead of `rules_db/`: every real, hand-authored device view and compact
model, copied and renamed under the real open_pdks library-exchange
naming convention (`openmempdk_pr__<device>[__<corner>].<ext>`) by
`python3 scripts/export_open_pdks.py`. Also never hand-edited -- edit the
real source under `cells/`/`models/` and regenerate instead. See
[ADR 0014](ADR/0014-open-pdks-format-packaging.md) for why a few formats
(`.mag` sub-cell references, `.spice` subckt names and `.include` paths)
need more than a plain copy to stay internally consistent once packaged.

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
