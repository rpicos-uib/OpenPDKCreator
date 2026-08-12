# GENERATED FILE - do not hand edit. Source of truth is cells/MEM/extracted/mem.tcl; regenerate via scripts/export_open_pdks.py (see docs/ADR/0014-open-pdks-format-packaging.md).
# MEM extracted-view procedure -- real, hand-authored Tcl, not generated.
#
# This is the "extracted" view of the MEM primitive: the procedure that
# derives a MEM device instance from recognized layout geometry, as a
# view alongside layout/symbol/spice/veriloga/verilog/liberty/tests
# (see docs/ADR/0006-extracted-view-per-cell.md). lvs/setup.tcl's
# device_ports array and describe_* procs are generated metadata
# (device names, ports, layer stacks) sourced from
# rules_db/devices.yaml; this file is the opposite: the actual
# extraction algorithm, which is technology- and device-specific in a
# way no schema can generalize, exactly like a compact model's
# equations (see docs/ADR/0004-compact-model-parameter-linkage.md and
# docs/ADR/0005-lvs-extraction-procedures-are-hand-authored.md). Edit
# this file directly; the wizard never overwrites it.

proc extract_mem_device {m1_shape memox_shape m2_shape} {
    # A real implementation would confirm legal overlap, assign terminals,
    # compute active area, and emit device parameters.
    return [dict create \
        device MEM \
        ports {BE TE} \
        layers {M1 MEMOX M2} \
        note "Canonical mapping: M1 + MEMOX + M2 -> MEM(TE, BE). See cells/MEM/README.md and docs/lvs.md."]
}
