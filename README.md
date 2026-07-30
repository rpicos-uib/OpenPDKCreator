# OpenMemPDK

OpenMemPDK is an open-source process design kit for a **generic memristive technology** aimed at research, education, and early prototyping.

The repository layout intentionally follows conventions familiar to engineers who have used mature open PDKs such as SKY130:

- `libs.tech/` contains technology collateral for layout and verification tools.
- `libs.ref/` is reserved for reference libraries and view packaging.
- `cells/` contains primitive device definitions and reusable building blocks.
- `models/` contains compact-model placeholders by process corner.
- `drc/`, `lvs/`, and `pex/` contain physical verification and extraction placeholders.
- `examples/` contains example projects that exercise the primitive devices.

## Scope of this initial release

This initial public release establishes repository structure, naming conventions, layer definitions, tool entry points, and placeholder model/device views.

It does **not** yet provide:

- calibrated compact models,
- foundry-qualified design rules,
- signoff extraction values,
- production-ready standard cells,
- measured device variability data.

Where information is not yet known, the repository uses explicit `TODO` markers and comments that describe exactly what future contributors are expected to provide.

## Virtual technology definition

OpenMemPDK currently assumes a six-layer virtual process:

| Logical layer | Purpose |
| --- | --- |
| `M1` | Bottom routing / bottom electrode conductor |
| `MEMOX` | Active memristive switching medium |
| `M2` | Top routing / top electrode conductor |
| `MEMVIA` | Vertical interconnect between metal layers where allowed |
| `PIN` | Pin marker / net attachment annotation |
| `TEXT` | Text and labeling layer |

The canonical layer numbering is documented in `docs/layer-definitions.md` and is kept consistent across Magic, KLayout, LEF, LVS, and example content.

## Quick orientation

1. Start with `docs/repository-structure.md`.
2. Review `docs/device-philosophy.md` and `docs/foundry-information-requirements.md`.
3. Review `docs/model-integration.md` for the boundary between physical and simulation collateral.
4. Inspect `libs.tech/openmempdk/` for technology-tool entry points.
5. Explore `cells/` and `examples/` for primitive usage patterns.
6. Run `python3 wizard.py` to edit layers and design rules through the
   PDK Wizard GUI instead of hand-editing `rules_db/`; see
   `scripts/pdk_wizard/README.md`.

## Status

This repository should be read as a **serious scaffold for a future production-quality PDK**, not as a calibrated manufacturing deck.

## License

See `LICENSE`.
