# GENERATED FILE - do not hand edit. Source of truth is cells/MEMPAR/extracted/mempar.tcl; regenerate via scripts/export_open_pdks.py (see docs/ADR/0014-open-pdks-format-packaging.md).
# MEMPAR extracted-view procedure -- real, hand-authored Tcl, not generated.
#
# Same hierarchical-composition pattern as
# cells/MEM1T1R/extracted/mem1t1r.tcl and
# docs/ADR/0011-hierarchical-device-extraction.md: no custom procedure,
# no `device` rule -- cells/MEMPAR/layout/mempar.mag instantiates
# cells/MEM/layout/mem.mag twice and wires both instances' TE (M2) pins
# to a shared top-level TE, both BE (M1) pins to a shared top-level BE.
# Magic's ordinary hierarchical `extract all` handles the rest.
#
# This case is *safer* than MEM1T1R's: parallel composition only ever
# ties same-layer pins together (TE-to-TE on M2, BE-to-BE on M1), so it
# never needs the M1<->M2 via bridge that MEMSER/MEMANTI's real
# topologies require and that this technology's `connect` section does
# not yet support for extraction (see ADR 0011's amended Future Work).
#
# Verified against a real Magic 8.3 build: `extract all` on
# mempar.mag (with mem.mag present alongside it) produces
#     .subckt mem TE BE
#     X0 TE BE MEM
#     .ends
#     Xinst_a TE inst_b/BE mem
#     Xinst_b TE inst_b/BE mem
# -- both instances share the same TE net and the same BE net, exactly
# the parallel connection `cells/MEMPAR/spice/mempar.spice`'s
# `.subckt MEMPAR TE BE` describes (though that view remains a lumped
# `N`-scaled equivalent-circuit abstraction, not real per-instance
# composition -- this layout view now goes one step further: two real
# instances, not just an equivalent resistance formula).
