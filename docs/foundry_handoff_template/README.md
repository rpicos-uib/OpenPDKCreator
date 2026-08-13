# Foundry handoff template package

This directory contains a concrete starter package for the foundry-owned portion of `openmempdk`.

Every file is pre-created and populated with:

- the required columns or section structure,
- `openmempdk`-facing layer and device names,
- placeholder records covering the expected technology topics,
- `FILL_THE_CORRECT_VALUE` markers wherever the repository needs authoritative foundry input.

## Intended usage

1. Copy this directory into the foundry handoff workspace.
2. Replace every `FILL_THE_CORRECT_VALUE` token with foundry-approved content.
3. If a placeholder appears in an enumerated field, replace it with one of the allowed tokens documented in `../foundry-information-requirements.md`.
4. Keep filenames unchanged so the package can be reviewed and ingested consistently.

## Files in this package

| File | Purpose |
| --- | --- |
| `layer_map.csv` | Public layer names, GDS mapping, and purposes |
| `design_rules.csv` | Geometry, overlap, enclosure, density, and array-limit rules |
| `device_recognition.md` | LVS/extraction intent and memristor recognition recipe |
| `pex_parameters.csv` | Sheet resistance, contact resistance, and capacitance data |
| `reliability_limits.csv` | Current, voltage, temperature, and array-size limits |
| `release_notes.md` | Process identity, redistribution status, and release deltas |
| `density_rules.csv` | Optional but useful density and fill guidance |
| `lvs_boolean_rules.txt` | Optional boolean-rule shorthand for extraction implementers |
| `test_structure_catalog.csv` | Optional process-monitor and characterization structures |
| `public_vs_restricted_matrix.csv` | Optional release-control matrix for public packaging |
| `stackup_diagram.md` | Text version of the physical stack and material notes |

## Important note

These files are templates, not validated technology collateral. Some placeholder values intentionally remain non-numeric until the foundry replaces them.
