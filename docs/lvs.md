# How LVS works

The LVS flow is organized around the idea that a memristor is created by the **overlap of an electrode stack** rather than by a conventional MOS device diffusion recipe.

## Canonical mapping

`M1 + MEMOX + M2 -> MEM`

The extracted device has:

- top electrode `TE` on `M2`,
- bottom electrode `BE` on `M1`.

## Files

- `lvs/setup.tcl` contains the extraction and mapping intent.
- `lvs/device_map.txt` records the conceptual stack-to-device mapping in a compact form.
- `libs.tech/openmempdk/netgen/openmempdk_setup.tcl` is the tool-facing technology entry point.

## Selector-aware devices

`MEM1T1R` is documented as a composite device. Until a real selector model and extraction flow are added, LVS should treat it as a hierarchical subcircuit rather than a native extracted primitive.
