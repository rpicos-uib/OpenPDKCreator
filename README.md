# OpenPDKCreator

> **Looking for the newer, general toolkit?** See [openPDKcreator](https://github.com/FOSSEDAlab/openpdkcreator-toolkit), which works with open PDKs in general. This repository is the earlier, memristor-specific toolkit.

OpenPDKCreator is an open-source **PDK-authoring toolkit**: a rule
database (`rules_db/`), a Tkinter GUI (the PDK Wizard) to edit it, and
standalone scripts to check the FOSS EDA toolchain, verify cross-view
coherence, and package the result in the real open_pdks on-disk format.
It ships one real, worked-example PDK built with that toolkit --
`openmempdk`, an open-source PDK for a **generic memristive technology**,
aimed at research, education, and early prototyping. See
[ADR 0016](docs/ADR/0016-openpdkcreator-tool-identity.md) for why the
tool and the demo PDK it ships are named, and treated, as two distinct
things.

The repository layout intentionally follows conventions familiar to engineers who have used mature open PDKs such as SKY130:

- `libs.tech/` contains technology collateral for layout and verification tools.
- `libs.ref/` is reserved for reference libraries and view packaging.
- `cells/` contains primitive device definitions and reusable building blocks.
- `models/` contains compact-model definitions (equations) plus per-corner parameter cards (values only).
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

`openmempdk`, the demo PDK this repository ships, currently assumes a
six-layer virtual process:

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
4. Inspect `libs.tech/` for technology-tool entry points.
5. Explore `cells/` and `examples/` for primitive usage patterns.
6. Run `python3 wizard.py` for the PDK Wizard GUI: layers, design rules,
   extraction (PEX) parameters, device recognition, device-to-model
   bindings, compact-model definitions and parameter cards, a device's
   extraction procedure and schematic symbol, a per-device "By
   Element" navigation view, and a Toolchain tab that checks which FOSS
   EDA tools are installed, instead of hand-editing `rules_db/` or the
   generated files directly; see `scripts/pdk_wizard/README.md` and
   `docs/ADR/` (0002 through 0007) for why each piece is separated the
   way it is.
7. See `docs/eda-toolchain.md` for the full FOSS toolchain (schematic
   capture, analog/digital/mixed-signal simulation, layout, DRC, LVS,
   digital synthesis/place-and-route) this PDK is designed against, and
   how to check what you have installed
   (`python3 scripts/eda_tools.py check`).
8. OpenPDKCreator isn't limited to `openmempdk`: `python3 wizard.py
   --project <name>` opens (or creates, blank, on first use) a second,
   fully separate project under `projects/<name>/`, and `python3
   scripts/import_open_pdks.py <path-to-a-real-open_pdks-PDK> --name
   <name>` populates one for real from an existing open_pdks-format PDK
   (layers, technology files, device views, and a best-effort pass at
   design rules -- see
   [ADR 0017](docs/ADR/0017-multi-project-support-and-open-pdks-import.md)
   for exactly what is and isn't automated, and why).

## Status

This repository should be read as a **serious scaffold for a future production-quality PDK**, not as a calibrated manufacturing deck.

## License

See `LICENSE`.
