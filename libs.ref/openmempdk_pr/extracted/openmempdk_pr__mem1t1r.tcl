# GENERATED FILE - do not hand edit. Source of truth is cells/MEM1T1R/extracted/mem1t1r.tcl; regenerate via scripts/export_open_pdks.py (see docs/ADR/0014-open-pdks-format-packaging.md).
# MEM1T1R extracted-view procedure -- real, hand-authored Tcl, not generated.
#
# Unlike MEM's extracted view (cells/MEM/extracted/mem.tcl, a custom
# procedure pattern-matching raw M1/MEMOX/M2 geometry via a Magic
# `device csubcircuit` rule), MEM1T1R has no custom recognition
# procedure at all, by design: rules_db/devices.yaml declares it
# `extraction_type: hierarchical`, `composed_of: [MEM]`, and
# `cells/MEM1T1R/layout/mem1t1r.mag` implements that literally --
# it instantiates cells/MEM/layout/mem.mag as a Magic sub-cell
# (`use mem mem_0 ...`) and wires that instance's BE/TE pins out to
# MEM1T1R's own SL/BL pins with plain M1/M2 geometry. Magic's ordinary
# hierarchical `extract all` walks this automatically; no `device` rule
# for MEM1T1R exists in libs.tech/openmempdk/magic/openmempdk.tech, and
# none should be added -- see docs/ADR/0011 for why a native
# `device subcircuit MEM1T1R ...` rule was tried, worked, and was
# rejected anyway (it collided with the plain MEM rule matching the
# same M1/M2 overlap region, silently double-extracting the same
# geometry as both a bare MEM and a MEM1T1R).
#
# Verified against a real Magic 8.3 build: `extract all` on
# mem1t1r.mag (with mem.mag present alongside it) produces
#     .subckt mem TE BE
#     X0 TE BE MEM
#     .ends
#     .subckt mem1t1r WL BL SL
#     Xmem_0 BL SL mem
#     .ends
# -- BL correctly reaches the instantiated MEM's TE (top electrode,
# physically on M2), SL correctly reaches its BE (bottom electrode, on
# M1), and WL is present as a real pin, not silently dropped, even
# though nothing internally connects to it yet.
#
# WL's isolation is the honest boundary of what this view claims, not
# an oversight: the selector transistor has no physical representation
# in this repository's six-layer virtual process (M1, MEMOX, M2,
# MEMVIA, PIN, TEXT -- confirmed against rules_db/layers.yaml; there is
# no poly/diffusion/well layer set to draw a FET with). This layout
# therefore cannot, and does not try to, match
# cells/MEM1T1R/spice/mem1t1r.spice's real `.subckt MEM1T1R WL BL SL`
# electrically -- that subcircuit puts a real SSEL switch device
# between BL and MEM's top node, gated by WL; this layout wires MEM
# directly between BL and SL with WL carrying no connectivity at all.
# See docs/ADR/0011's Decision for why comparing against that spice
# view's full topology was deliberately not attempted, and
# examples/mem1t1r_layout_to_lvs/ for exactly what its real, passing
# LVS run does and does not verify.
