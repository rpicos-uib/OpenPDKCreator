# Scripts

This directory contains repository-level utility scripts.

- `check_placeholders.py` — reports files that still contain unresolved
  `TODO` markers.
- `pdk_wizard/` — a GUI tool for authoring `rules_db/` (layers, design
  rules, extraction parameters, device recognition, and device-to-model
  bindings) plus directly editing the real, hand-authored views
  (compact-model definitions and parameter cards, a device's extraction
  procedure, and its schematic symbol) that `rules_db/` deliberately
  does not generate; see `pdk_wizard/README.md` and
  [ADR 0002](../docs/ADR/0002-rule-database-and-pdk-wizard.md) through
  [ADR 0006](../docs/ADR/0006-extracted-view-per-cell.md). Run with
  `python3 -m pdk_wizard` from this directory.
