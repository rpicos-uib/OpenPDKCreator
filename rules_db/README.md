# Rule database

This directory is the **single authoritative source of truth** for
OpenMemPDK's parameterized technology data: layers, design rules,
extraction (PEX) parameters, device-recognition (LVS) rules, and
device-to-compact-model bindings (see
[ADR 0002](../docs/ADR/0002-rule-database-and-pdk-wizard.md),
[ADR 0003](../docs/ADR/0003-device-recognition-rules.md), and
[ADR 0004](../docs/ADR/0004-compact-model-parameter-linkage.md)).
Compact models themselves are real, hand-authored text, not part of
this rule database: `models/<name>.spice`/`*.va` hold a model's
equations (corner-independent), and `models/<corner>/<name>.spice`/`*.va`
hold that model's per-corner parameter *values only* — see ADR 0004.

## Files

| File | Contents |
| --- | --- |
| `layers.yaml` | One record per technology layer: GDS mapping, purpose, Magic plane, stack order, rendering colors, notes, status |
| `design_rules.yaml` | One record per design rule: check type, the layers it applies to, value, units, classification, rationale ("why"), provenance, status |
| `extraction_parameters.yaml` | One record per PEX parameter: parameter type (sheet/contact resistance, fringe/broadside/overlap/mutual capacitance, line resistance), the layer or interface it applies to, value, units, conditions, provenance, status |
| `devices.yaml` | One record per LVS device-recognition rule: extraction type (native layer-stack overlap vs. hierarchical composition), stack layers and terminals (native) or composed-of devices (hierarchical), boolean rule naming/overrides, area/perimeter parameters, rationale ("why"), provenance, status |
| `device_models.yaml` | One record per device: the name of the compact model it is assigned to (a `models/<model>.{spice,va}` definition plus its `models/<corner>/<model>.{spice,va}` parameter cards — real, hand-authored text, not generated from this record), rationale ("why"), provenance, status. This is the entire selector; a device's layer stack is independent of this choice |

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
- `docs/foundry_handoff_template/lvs_boolean_rules.txt`
- `drc/rules.lydrc`
- `pex/rules.tcl`
- `lvs/device_map.txt`
- `lvs/setup.tcl`

`models/<name>.{spice,va}` (model definitions), `models/<corner>/<name>.
{spice,va}` (parameter cards), and `cells/<device>/{spice,veriloga,
verilog,extracted}/*` are **not** in this list — they are real,
hand-authored text, edited directly (via the wizard's Models, Parameter
Cards, and Extracted tabs, or by hand) and saved immediately, not
generated from `rules_db/`. See
[ADR 0004](../docs/ADR/0004-compact-model-parameter-linkage.md),
[ADR 0005](../docs/ADR/0005-lvs-extraction-procedures-are-hand-authored.md),
and [ADR 0006](../docs/ADR/0006-extracted-view-per-cell.md).

## Status

`status: placeholder` on a record means the value has not been
confirmed against real process data — this is expected for essentially
everything in this repository at this stage (see
[ADR 0001](../docs/ADR/0001-project-philosophy.md)). `status: confirmed`
is reserved for data a contributor has deliberately signed off on, which
is a stronger claim than "a demonstrator number is filled in."
