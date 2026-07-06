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

## Why this layout

The split mirrors how mature open PDKs separate:

- layout-tool technology setup,
- device and library views,
- physical verification,
- model distribution,
- example integration.

This keeps future flow automation straightforward because tool entry points already live in conventional locations.
