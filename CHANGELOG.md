# Changelog

All notable changes to OpenMemPDK will be documented in this file.

The format follows a Keep a Changelog style, adapted for PDK releases.

## [Unreleased]

### Added

- `rules_db/`: the authoritative, program-format source of truth for
  layers, design rules, and extraction (PEX) parameters (`layers.yaml`,
  `design_rules.yaml`, `extraction_parameters.yaml`).
- `scripts/pdk_wizard/`: a Tkinter GUI for editing `rules_db/`, with an
  Overview completeness dashboard (with double-click navigation to a
  section's tab or a listed Markdown file), a Layers editor with a stack
  reposition helper and cross-section preview, a Design Rules editor and
  an Extraction Rules editor each with a live visual diagram per
  record, a Docs tab to view/edit any Markdown file in the repo, and a
  Help menu. Saving regenerates
  `libs.tech/openmempdk/klayout/openmempdk.lyp`,
  `libs.tech/openmempdk/klayout/openmempdk_layers.map`,
  `docs/foundry_handoff_template/layer_map.csv`,
  `docs/foundry_handoff_template/design_rules.csv`,
  `docs/foundry_handoff_template/pex_parameters.csv`,
  `drc/rules.lydrc`, and `pex/rules.tcl` from `rules_db/` in one action.
- `wizard.py`: a repo-root launcher for the PDK Wizard (`python3 wizard.py`).
- `docs/foundry-information-requirements.md` and
  `docs/foundry_handoff_template/`: a concrete starter package for the
  foundry-owned portion of the PDK.
- `docs/ADR/`: Architecture Decision Records, starting with 0001
  (project philosophy and repository architecture) and 0002 (the rule
  database and PDK Wizard).

## [0.1.0] - 2026-07-06

### Added

- Initial repository scaffold modeled after established OpenPDK conventions.
- Technology directories under `libs.tech/` and `libs.ref/`.
- Six-layer virtual memristive process definition.
- Primitive device libraries for `MEM`, `MEMSER`, `MEMPAR`, `MEMANTI`, `MEM1T1R`, and `MEMXBAR`.
- Placeholder compact-model structure for `tt`, `ff`, `ss`, and `mc` corners.
- Magic, KLayout, LEF, LVS, and parasitic-extraction placeholder collateral.
- Example projects and contributor-facing documentation.

### TODO

- Replace placeholder compact models with validated research-grade models.
- Replace provisional rule values with traceable technology data.
- Add automated regression checks for layout, LVS, and extraction flows.
