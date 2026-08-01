"""Tests for symbol_format.py: xschem .sym parsing/rendering and the
side-based auto-layout the Symbol tab relies on.

The round-trip tests replay the exact content of three of the six
primitives' real symbol files (copied in as literals rather than read
from disk, so this suite has no dependency on cells/ and can't be
broken by someone editing a symbol by hand) to lock in that loading and
re-rendering an untouched file reproduces it byte-for-byte -- the
property the Symbol tab's docs promise ("opening this tab never
silently rewrites an untouched symbol").

Pins are real xschem pins: a ``B`` (box) element on layer 5 carrying
``name=``/``dir=``, plus a decorative ``L`` leg line from the body edge
to the pin's outward tip. An earlier version of these fixtures (and of
symbol_format.py) used ``P`` lines for pins and a
``B ... {name=BODY}`` box for the body outline -- confirmed, against a
real xschem 3.4.7 build, to produce a symbol with *zero* real pins
("# of pins=0"): ``P`` is not a recognized xschem primitive, and any
``B`` box with a ``name=`` attribute is read as a pin, which is exactly
why the old body box (literally named "BODY") was read as a pin by
that name instead. See docs/ADR/0008-eda-toolchain-coherence-audit.md.
"""

from __future__ import annotations

import unittest

from .. import symbol_format

MEM_SYM = """v {xschem placeholder symbol}
G {}
K {type=subcircuit
format="@name @pinlist @symname Ron=@Ron Roff=@Roff Vset=@Vset Vreset=@Vreset Ton=@Ton Toff=@Toff InitialState=@InitialState Temperature=@Temperature Area=@Area"
template="name=XMEM Ron=10k Roff=1Meg Vset=1.0 Vreset=-1.0 Ton=10n Toff=10n InitialState=0.5 Temperature=300 Area=1.0"}
T {MEM} 35 -5 0 0 0.35 0.35 {}
L 4 40 0 80 0 {}
L 4 0 0 40 0 {}
L 4 40 -20 80 -20 {}
L 4 40 20 80 20 {}
L 4 40 -20 40 20 {}
L 4 80 -20 80 20 {}
L 4 80 0 100 0 {}
B 5 97.5 -2.5 102.5 2.5 {name=TE dir=inout}
L 4 0 0 -20 0 {}
B 5 -22.5 -2.5 -17.5 2.5 {name=BE dir=inout}
"""

MEM1T1R_SYM = """v {xschem placeholder symbol}
G {}
K {type=subcircuit
format="@name @pinlist @symname Ron=@Ron Roff=@Roff Wsel=@Wsel Lsel=@Lsel"
template="name=X1T1R Ron=10k Roff=1Meg Wsel=1u Lsel=90n"}
T {MEM1T1R} 20 -5 0 0 0.35 0.35 {}
L 4 20 -30 80 -30 {}
L 4 20 30 80 30 {}
L 4 20 -30 20 30 {}
L 4 80 -30 80 30 {}
L 4 0 20 -20 20 {}
B 5 -22.5 17.5 -17.5 22.5 {name=WL dir=input}
L 4 100 0 120 0 {}
B 5 117.5 -2.5 122.5 2.5 {name=BL dir=inout}
L 4 0 -20 -20 -20 {}
B 5 -22.5 -22.5 -17.5 -17.5 {name=SL dir=inout}
"""

MEMXBAR_SYM = """v {xschem placeholder symbol}
G {}
K {type=subcircuit
format="@name @pinlist @symname Rows=@Rows Columns=@Columns PitchX=@PitchX PitchY=@PitchY LineWidth=@LineWidth SelectorPresent=@SelectorPresent"
template="name=XXBAR Rows=8 Columns=8 PitchX=0.4u PitchY=0.4u LineWidth=0.1u SelectorPresent=0"}
T {MEMXBAR} 12 -5 0 0 0.35 0.35 {}
L 4 15 -25 85 -25 {}
L 4 15 25 85 25 {}
L 4 15 -25 15 25 {}
L 4 85 -25 85 25 {}
L 4 0 10 -20 10 {}
B 5 -22.5 7.5 -17.5 12.5 {name=WL_BUS dir=input}
L 4 0 -10 -20 -10 {}
B 5 -22.5 -12.5 -17.5 -7.5 {name=BL_BUS dir=input}
"""


class RoundTripTests(unittest.TestCase):
    def _assert_round_trips_exactly(self, text: str):
        symbol = symbol_format.parse(text)
        self.assertEqual(symbol_format.render(symbol), text)

    def test_mem_round_trips_byte_for_byte(self):
        self._assert_round_trips_exactly(MEM_SYM)

    def test_mem1t1r_round_trips_byte_for_byte(self):
        self._assert_round_trips_exactly(MEM1T1R_SYM)

    def test_memxbar_round_trips_byte_for_byte(self):
        self._assert_round_trips_exactly(MEMXBAR_SYM)


class ParseTests(unittest.TestCase):
    def test_mem_pins(self):
        symbol = symbol_format.parse(MEM_SYM)
        # TE before BE, matching cells/MEM/spice/mem.spice's ".subckt MEM TE
        # BE ..." positional port order -- xschem's @pinlist substitutes net
        # names in symbol pin-declaration order, so this order is what a
        # schematic nets against the subcircuit's actual TE/BE terminals.
        # Confirmed against a real xschem build, not just by reading the
        # docs: netlisting this exact symbol produces
        # ".subckt mem TE BE ...".
        self.assertEqual([p.name for p in symbol.pins], ["TE", "BE"])
        self.assertEqual([p.direction for p in symbol.pins], ["inout", "inout"])

    def test_mem_body(self):
        symbol = symbol_format.parse(MEM_SYM)
        self.assertEqual(symbol.body, (40.0, -20.0, 80.0, 20.0))

    def test_mem_label(self):
        symbol = symbol_format.parse(MEM_SYM)
        self.assertEqual(symbol.label_text, "MEM")
        self.assertEqual((symbol.label_x, symbol.label_y), (35.0, -5.0))

    def test_mem_key_block_preserved_verbatim(self):
        symbol = symbol_format.parse(MEM_SYM)
        self.assertIn('template="name=XMEM', symbol.key_block)
        self.assertIn("Ron=10k", symbol.key_block)

    def test_mem_decorative_lines_preserved(self):
        symbol = symbol_format.parse(MEM_SYM)
        self.assertEqual(symbol.extra_lines, ["L 4 40 0 80 0 {}", "L 4 0 0 40 0 {}"])

    def test_mem1t1r_three_pins_with_mixed_directions(self):
        symbol = symbol_format.parse(MEM1T1R_SYM)
        # WL, BL, SL -- matching cells/MEM1T1R/spice/mem1t1r.spice's
        # ".subckt MEM1T1R WL BL SL ..." positional port order; see the note
        # on test_mem_pins. Confirmed against a real xschem build.
        self.assertEqual([p.name for p in symbol.pins], ["WL", "BL", "SL"])
        self.assertEqual([p.direction for p in symbol.pins], ["input", "inout", "inout"])

    def test_side_inference_left_and_right(self):
        symbol = symbol_format.parse(MEM_SYM)
        te, be = symbol.pins
        self.assertEqual(te.side, "right")  # stub at x=100, edge at x=80: stub is further right
        self.assertEqual(be.side, "left")   # stub at x=-20, edge at x=0: stub is further left

    def test_side_inference_two_pins_on_same_side(self):
        symbol = symbol_format.parse(MEM1T1R_SYM)
        wl, bl, sl = symbol.pins
        self.assertEqual(wl.side, "left")
        self.assertEqual(bl.side, "right")
        self.assertEqual(sl.side, "left")

    def test_pins_render_as_real_xschem_pin_boxes_not_p_lines(self):
        # The specific regression this suite exists to prevent: a symbol
        # whose pins are declared with the wrong primitive netlists with
        # zero pins in real xschem. See the module docstring.
        symbol = symbol_format.parse(MEM_SYM)
        rendered = symbol_format.render(symbol)
        self.assertNotIn("\nP ", "\n" + rendered)
        self.assertIn("B 5 ", rendered)
        self.assertNotIn("name=BODY", rendered)


class LayoutPinsTests(unittest.TestCase):
    def test_single_pin_per_side_is_centered(self):
        body = (0.0, -20.0, 40.0, 20.0)
        pins = [
            symbol_format.SymbolPin(name="A", side="left"),
            symbol_format.SymbolPin(name="B", side="right"),
        ]
        symbol_format.layout_pins(body, pins)
        left, right = pins
        self.assertEqual((left.edge_x, left.edge_y), (0.0, 0.0))
        self.assertEqual((left.stub_x, left.stub_y), (0.0 - symbol_format.STUB_LENGTH, 0.0))
        self.assertEqual((right.edge_x, right.edge_y), (40.0, 0.0))
        self.assertEqual((right.stub_x, right.stub_y), (40.0 + symbol_format.STUB_LENGTH, 0.0))

    def test_two_pins_on_same_side_are_evenly_spaced_and_ordered(self):
        body = (0.0, -30.0, 40.0, 30.0)
        pins = [
            symbol_format.SymbolPin(name="TOP", side="left"),
            symbol_format.SymbolPin(name="BOTTOM", side="left"),
        ]
        symbol_format.layout_pins(body, pins)
        top, bottom = pins
        self.assertLess(top.edge_y, bottom.edge_y)  # first-added gets the smaller y
        self.assertAlmostEqual(top.edge_y, -15.0)
        self.assertAlmostEqual(bottom.edge_y, 15.0)
        self.assertEqual(top.edge_x, 0.0)
        self.assertEqual(bottom.edge_x, 0.0)

    def test_top_and_bottom_sides_vary_x_not_y(self):
        body = (0.0, -20.0, 40.0, 20.0)
        pins = [
            symbol_format.SymbolPin(name="A", side="top"),
            symbol_format.SymbolPin(name="B", side="bottom"),
        ]
        symbol_format.layout_pins(body, pins)
        top, bottom = pins
        self.assertEqual(top.edge_y, 20.0)
        self.assertEqual(bottom.edge_y, -20.0)
        self.assertEqual(top.edge_x, 20.0)  # centered
        self.assertEqual(bottom.edge_x, 20.0)

    def test_relayout_after_side_change_moves_pin_to_new_side(self):
        body = (0.0, -20.0, 40.0, 20.0)
        pin = symbol_format.SymbolPin(name="A", side="left")
        symbol_format.layout_pins(body, [pin])
        self.assertEqual(pin.edge_x, 0.0)

        pin.side = "right"
        symbol_format.layout_pins(body, [pin])
        self.assertEqual(pin.edge_x, 40.0)


class DefaultsTests(unittest.TestCase):
    def test_body_or_default_returns_body_when_set(self):
        symbol = symbol_format.Symbol(body=(1.0, 2.0, 3.0, 4.0))
        self.assertEqual(symbol.body_or_default(), (1.0, 2.0, 3.0, 4.0))

    def test_body_or_default_returns_fallback_when_unset(self):
        symbol = symbol_format.Symbol(body=None)
        self.assertEqual(symbol.body_or_default(), (-20.0, -20.0, 20.0, 20.0))


class FormatNumberTests(unittest.TestCase):
    def test_whole_numbers_render_without_decimal_point(self):
        self.assertEqual(symbol_format.format_number(40.0), "40")
        self.assertEqual(symbol_format.format_number(-20.0), "-20")

    def test_fractional_numbers_keep_precision(self):
        self.assertEqual(symbol_format.format_number(0.35), "0.35")


if __name__ == "__main__":
    unittest.main()
