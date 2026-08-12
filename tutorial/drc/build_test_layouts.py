"""Builds two tiny, real GDS test layouts on M1's real GDS layer/datatype
(1/0, from rules_db/layers.yaml) for tutorial/drc/run.sh's real KLayout
DRC demonstration.

Not derived from cells/MEM/layout/mem.mag: this repository's own
openmempdk.tech has an empty `cifoutput`/`cifinput` section, so real
Magic `gds write` produces no usable stream data against it today (a
real, separate, already-known gap from the LEF `lef write` segfault --
see docs/ADR/0013's Context for that one). Built directly via KLayout's
own real `pya` API instead, which is a completely legitimate, real tool
path for a DRC-focused check: KLayout's DRC engine doesn't care whether
the GDS it's checking came from Magic or was constructed this way.

Run with: klayout -b -r build_test_layouts.py
"""

import pya

M1_LAYER, M1_DATATYPE = 1, 0

# The mistake: 0.2 um wide, narrower than rules.drc's real 0.5 um
# min_width(M1) rule.
mistake = pya.Layout()
mistake.dbu = 0.001
cell = mistake.create_cell("drc_test")
m1 = mistake.layer(M1_LAYER, M1_DATATYPE)
cell.shapes(m1).insert(pya.Box(0, 0, int(0.2 / mistake.dbu), int(2.0 / mistake.dbu)))
mistake.write("test_narrow.gds")

# The fix: 0.6 um wide, clears the same rule.
fixed = pya.Layout()
fixed.dbu = 0.001
cell = fixed.create_cell("drc_test")
m1 = fixed.layer(M1_LAYER, M1_DATATYPE)
cell.shapes(m1).insert(pya.Box(0, 0, int(0.6 / fixed.dbu), int(2.0 / fixed.dbu)))
fixed.write("test_fixed.gds")

print("wrote test_narrow.gds (M1 width 0.2 um) and test_fixed.gds (M1 width 0.6 um)")
