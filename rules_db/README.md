# Rule database

This directory is the **single authoritative source of truth** for
OpenMemPDK's parameterized technology data: layers, design rules, and
extraction (PEX) parameters (see
[ADR 0002](../docs/ADR/0002-rule-database-and-pdk-wizard.md)).

## Files

| File | Contents |
| --- | --- |
| `layers.yaml` | One record per technology layer: GDS mapping, purpose, Magic plane, stack order, rendering colors, notes, status |
| `design_rules.yaml` | One record per design rule: check type, the layers it applies to, value, units, classification, rationale ("why"), provenance, status |
| `extraction_parameters.yaml` | One record per PEX parameter: parameter type (sheet/contact resistance, fringe/broadside/overlap/mutual capacitance, line resistance), the layer or interface it applies to, value, units, conditions, provenance, status |

This is the **program format**: it carries full metadata, including
fields (like `why`) that have no home in any single downstream tool's
file format.

## How to edit this data

Use the PDK Wizard (`scripts/pdk_wizard/`):

```
cd openmempdk/scripts
python3 -m pdk_wizard
```

Do not hand-edit these YAML files unless you have a specific reason to
script a bulk change; if you do, re-run the wizard's Save action (or
call `project_io.save_program_format` + `exporters.export_all`
programmatically) afterwards so the generated files stay in sync.

## Generated files — do not hand-edit these instead

The following files are mechanically regenerated from this directory
every time the wizard saves. Edits made directly to them will be
silently overwritten:

- `libs.tech/openmempdk/klayout/openmempdk.lyp`
- `libs.tech/openmempdk/klayout/openmempdk_layers.map`
- `docs/foundry_handoff_template/layer_map.csv`
- `docs/foundry_handoff_template/design_rules.csv`
- `docs/foundry_handoff_template/pex_parameters.csv`
- `drc/rules.lydrc`
- `pex/rules.tcl`

## Status

`status: placeholder` on a record means the value has not been
confirmed against real process data — this is expected for essentially
everything in this repository at this stage (see
[ADR 0001](../docs/ADR/0001-project-philosophy.md)). `status: confirmed`
is reserved for data a contributor has deliberately signed off on, which
is a stronger claim than "a demonstrator number is filled in."
