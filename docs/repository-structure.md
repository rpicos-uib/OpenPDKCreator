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
| `models/` | Compact-model placeholders by process corner |
| `cells/` | Primitive device definitions and views |
| `drc/` | Design-rule placeholders |
| `lvs/` | Layout-versus-schematic mapping and setup |
| `pex/` | Parasitic extraction placeholders |
| `rules_db/` | Authoritative, program-format source of truth for layers and design rules (see [ADR 0002](ADR/0002-rule-database-and-pdk-wizard.md)) |

`libs.tech/openmempdk/klayout/openmempdk.lyp`, the layer-map files under
`docs/foundry_handoff_template/`, and `drc/rules.lydrc` are generated
final-format artifacts derived from `rules_db/` by `scripts/pdk_wizard/`.
They should not be hand-edited; edit `rules_db/` and re-save from the
wizard instead.

## Why this layout

The split mirrors how mature open PDKs separate:

- layout-tool technology setup,
- device and library views,
- physical verification,
- model distribution,
- example integration.

This keeps future flow automation straightforward because tool entry points already live in conventional locations.
