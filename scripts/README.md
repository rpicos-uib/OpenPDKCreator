# Scripts

This directory contains repository-level utility scripts.

- `check_placeholders.py` — reports files that still contain unresolved
  `TODO` markers.
- `eda_tools.py` — standalone, dependency-free checker (and, for a safe
  few tools, installer) for the FOSS EDA toolchain this PDK is designed
  against (schematic capture, analog/digital/mixed-signal simulation,
  layout, DRC, LVS, digital synthesis/place-and-route/timing signoff).
  Usable on its own (`python3 eda_tools.py check`) or imported by the
  wizard's Toolchain tab; see
  [ADR 0007](../docs/ADR/0007-foss-eda-toolchain.md) and
  `../docs/eda-toolchain.md`.
- `pdk_wizard/` — a GUI tool for authoring `rules_db/` (layers, design
  rules, extraction parameters, device recognition, and device-to-model
  bindings) plus directly editing the real, hand-authored views
  (compact-model definitions and parameter cards, a device's extraction
  procedure, and its schematic symbol) that `rules_db/` deliberately
  does not generate, and checking the FOSS EDA toolchain via
  `eda_tools.py`; see `pdk_wizard/README.md` and
  [ADR 0002](../docs/ADR/0002-rule-database-and-pdk-wizard.md) through
  [ADR 0007](../docs/ADR/0007-foss-eda-toolchain.md). Run with
  `python3 -m pdk_wizard` from this directory.
