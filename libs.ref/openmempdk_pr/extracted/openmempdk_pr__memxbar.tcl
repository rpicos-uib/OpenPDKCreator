# GENERATED FILE - do not hand edit. Source of truth is cells/MEMXBAR/extracted/memxbar.tcl; regenerate via scripts/export_open_pdks.py (see docs/ADR/0014-open-pdks-format-packaging.md).
# MEMXBAR extracted-view procedure -- real, hand-authored Tcl, not generated.
#
# Same hierarchical-composition pattern as
# cells/MEM1T1R/extracted/mem1t1r.tcl and
# docs/ADR/0011-hierarchical-device-extraction.md: no custom procedure,
# no `device` rule -- cells/MEMXBAR/layout/memxbar.mag instantiates
# cells/MEM/layout/mem.mag twice and wires both instances' TE (M2)
# pins to a shared top-level BL_BUS, both BE (M1) pins to a shared
# top-level WL_BUS. Same safe same-layer-only wiring pattern as
# MEMPAR's -- no M1<->M2 via bridge needed.
#
# Deliberately NOT a real Rows x Columns array. Two instances is a
# small, tractable demonstration of the real extraction mechanism,
# matching the fidelity `cells/MEMXBAR/spice/memxbar.spice`'s own
# `.subckt MEMXBAR WL_BUS BL_BUS` already commits to (an *aggregate*
# bus abstraction -- one WL_BUS node, one BL_BUS node, not per-row/
# per-column addressing). Building a real Rows=8/Columns=8 array with
# per-row/column bus segmentation is real future work, likely wanting
# a generated (Tcl-scripted) layout rather than hand-authored
# geometry -- see ADR 0011's Future Work and
# libs.tech/openmempdk/klayout/pymacros/openmempdk_pcells.py's
# `create_crossbar()`, a KLayout *GDS-geometry-only* generator for the
# same Rows/Columns/pitch parameters that does not (and is documented
# not to) produce any connectivity data -- a real Magic array generator
# would be new work, not a reuse of that file.
#
# Verified against a real Magic 8.3 build: `extract all` on
# memxbar.mag (with mem.mag present alongside it) produces
#     .subckt mem TE BE
#     X0 TE BE MEM
#     .ends
#     Xinst_a BL_BUS inst_b/BE mem
#     Xinst_b BL_BUS inst_b/BE mem
# -- both instances share the same BL_BUS net and the same WL_BUS net.
