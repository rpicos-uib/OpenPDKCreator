# LVS

This directory describes how layout geometry maps onto schematic devices.

**`setup.tcl` and `device_map.txt` are generated — do not hand-edit
them.** They are mechanically regenerated from `rules_db/devices.yaml`
by `scripts/pdk_wizard/` (see
[ADR 0003](../docs/ADR/0003-device-recognition-rules.md)) and contain
only cross-device metadata (device names, ports, layer stacks,
descriptive text) — no extraction algorithm. To register a new device
(including a custom one), use the wizard's Devices tab.

**A native device's actual extraction procedure is not here.** It is
that device's `extracted` view — `cells/<device>/extracted/<device>.tcl`
— a real, hand-authored file alongside its `layout`/`symbol`/`spice`/
`veriloga`/`verilog`/`liberty`/`tests` views, never touched by the
wizard, because the algorithm is technology- and device-specific in a
way no schema can generalize (see
[ADR 0005](../docs/ADR/0005-lvs-extraction-procedures-are-hand-authored.md)
and [ADR 0006](../docs/ADR/0006-extracted-view-per-cell.md)). Edit it
directly, or via the wizard's Extracted tab (a plain text editor, not a
generator).

## Core rule

A `MEM` device is recognized when a valid overlap is present between:

- `M1`
- `MEMOX`
- `M2`

## Files

- `setup.tcl` contains the generated device-metadata scaffold (ports, descriptions).
- `device_map.txt` summarizes the layer-stack-to-device mapping for human readers and tooling.

See `cells/<device>/extracted/` (e.g. `cells/MEM/extracted/mem.tcl`) for a device's real extraction procedure.

## Current status

The flow is intentionally incomplete but explicit. Real extraction commands, parameter measurement, and hierarchy handling remain TODO — but the *place* they belong (each device's `extracted` view) is one the wizard will never overwrite.
