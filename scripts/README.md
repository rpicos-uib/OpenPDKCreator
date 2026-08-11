# Scripts

This directory contains repository-level utility scripts.

- `check_placeholders.py` — reports files that still contain unresolved
  `TODO` markers.
- `check_cell_coherence.py` — cross-view interface consistency checker
  for `cells/<device>/*`: compares port names (and, where the file
  format makes it meaningful, port order) across `layout/*.mag`,
  `symbol/*.sym`, `spice/*.spice`, `veriloga/*.va`, and `verilog/*.v`,
  then optionally netlists the symbol with a real `xschem` run and
  extracts the layout with a real `magic` run (skipped, not failed, if
  those tools aren't on `PATH`). The automated, repeatable version of
  the audit [ADR 0008](../docs/ADR/0008-eda-toolchain-coherence-audit.md)
  did by hand (findings 3 and 4), generalized to catch it in any file
  at those paths regardless of whether the wizard, another tool, or a
  file linked in from outside this repository produced it -- none of
  those views are wizard-managed. `python3 check_cell_coherence.py
  [DEVICE...]` (defaults to all devices), `--static-only` to skip the
  real-tool tier.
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
- `start_eda_container.sh` — starts (or reattaches to) the
  [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS) container
  that provides the full FOSS EDA toolchain on machines where several
  of the required tools (yosys, in particular) have no usable native
  package. `--wizard` also launches `wizard.py` inside the container,
  which is the only way it will see those tools -- see the script's own
  header comment and `session.md` for why, plus the SELinux and
  rootless-Podman-IPv6 gotchas it works around.
