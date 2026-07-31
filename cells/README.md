# Primitive cells

This directory contains the primitive device libraries that form the basis of OpenMemPDK.

Every primitive uses the same view organization:

- `layout/`
- `symbol/`
- `extracted/`
- `spice/`
- `veriloga/`
- `verilog/`
- `liberty/`
- `tests/`

`extracted/` is the view LVS produces: the real, hand-authored procedure that derives a device instance from recognized layout geometry (see [ADR 0006](../docs/ADR/0006-extracted-view-per-cell.md)). Only native devices (today, `MEM`) have one; a hierarchical primitive's extraction is a schematic-level composition instead (see [ADR 0003](../docs/ADR/0003-device-recognition-rules.md)).

`symbol/` is the schematic symbol (xschem `.sym` format): a body plus a set of named, directional pins. Every primitive has one, native or hierarchical. It can be edited directly or through the PDK Wizard's Symbol tab, which lays out pin/body geometry from a name/direction/side form instead of raw coordinates (see [scripts/pdk_wizard/README.md](../scripts/pdk_wizard/README.md)).

Each primitive README is the authoritative description of ports, parameters, and intended physical meaning.
