# MEM extracted view

This directory contains the `extracted` view of the `MEM` primitive: the
real, hand-authored Tcl procedure that derives a device instance from
recognized layout geometry -- a view alongside `layout/`, `symbol/`,
`spice/`, `veriloga/`, `verilog/`, `liberty/`, and `tests/` (see
[ADR 0006](../../docs/ADR/0006-extracted-view-per-cell.md)).

**Not generated.** Unlike `lvs/setup.tcl` and `lvs/device_map.txt`
(pure metadata regenerated from `rules_db/devices.yaml`), `mem.tcl` here
is never touched by the PDK Wizard. A device's actual extraction
algorithm — how to confirm a legal layer overlap, assign terminals, and
compute device parameters — is technology- and device-specific in a way
no schema can generalize, exactly like a compact model's equations. See
[ADR 0005](../../docs/ADR/0005-lvs-extraction-procedures-are-hand-authored.md).

## Status

No real extracted-netlist artifact exists yet, since no extraction
engine is integrated -- only the procedure that would produce one. See
`docs/ADR/0006-extracted-view-per-cell.md`'s Future Work.
