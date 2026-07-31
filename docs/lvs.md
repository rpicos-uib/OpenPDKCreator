# How LVS works

The LVS flow is organized around the idea that a memristor is created by the **overlap of an electrode stack** rather than by a conventional MOS device diffusion recipe.

## Canonical mapping

`M1 + MEMOX + M2 -> MEM`

The extracted device has:

- top electrode `TE` on `M2`,
- bottom electrode `BE` on `M1`.

## Source of truth

`rules_db/devices.yaml` is the authoritative source for device metadata
(see [ADR 0003](ADR/0003-device-recognition-rules.md)). `lvs/setup.tcl`,
`lvs/device_map.txt`, and
`docs/foundry_handoff_template/lvs_boolean_rules.txt` are generated from
it by `scripts/pdk_wizard/` and MUST NOT be hand-edited; add or edit a
device (including a custom one) through the wizard's Devices tab.

The actual extraction *algorithm* is different: it is a device's real,
hand-authored `extracted` view -- `cells/<device>/extracted/<device>.
tcl`, a view alongside `layout`/`symbol`/`spice`/`veriloga`/`verilog`/
`liberty`/`tests` -- never generated, because it is technology- and
device-specific in a way no schema can generalize (see
[ADR 0005](ADR/0005-lvs-extraction-procedures-are-hand-authored.md) and
[ADR 0006](ADR/0006-extracted-view-per-cell.md)).

## Files

- `lvs/setup.tcl` contains the generated device-metadata scaffold (ports, descriptions).
- `lvs/device_map.txt` records the conceptual stack-to-device mapping in a compact form.
- `cells/<device>/extracted/<device>.tcl` (e.g. `cells/MEM/extracted/mem.tcl`) contains that device's real, hand-authored extraction procedure.
- `libs.tech/openmempdk/netgen/openmempdk_setup.tcl` is the tool-facing technology entry point.

## Selector-aware devices

`MEM1T1R` is documented as a composite device. Until a real selector model and extraction flow are added, LVS should treat it as a hierarchical subcircuit rather than a native extracted primitive.
