"""Parsing and rendering for ``cells/<device>/symbol/*.sym`` files (the
xschem schematic-symbol format hand-authored throughout the repository).

This is deliberately a small, honest subset of the format -- exactly
what the existing symbol files use: a version comment, a ``K {}``
attribute block (``format``/``template``, passed through verbatim since
those describe electrical parameters, not geometry), a body outline
drawn as four ``L`` lines, and a set of pins, each a real xschem pin
(a small ``B`` box at the outward tip, on layer 5, carrying
``name=``/``dir=``) plus a decorative ``L`` leg line connecting it to
the body edge. It is not a general xschem parser; anything it doesn't
recognize is kept verbatim in ``extra_lines`` rather than silently
discarded.

An earlier version of this module used ``P`` lines for pins and a
``B ... {name=BODY}`` box for the body outline. Both were wrong: real
xschem pins are ``B``-box elements carrying a ``name=`` attribute (any
``B`` box with one is treated as a pin, which is exactly why the old
``{name=BODY}`` box was silently read as a pin literally named "BODY"),
and ``P`` lines are not a recognized xschem primitive at all -- a
symbol built entirely from ``P`` lines netlists with zero pins.
Confirmed against a real xschem 3.4.7 build and xschem's own
``make_sym_from_spice.awk`` reference generator (which emits exactly
this ``B 5 ...`` pin / four-``L``-line body shape); see
docs/ADR/0008-eda-toolchain-coherence-audit.md.

See docs/ADR/0006-extracted-view-per-cell.md for the sibling philosophy
this follows: a symbol is a real, hand-authored (or wizard-edited as a
form) view, not something derived from a schema.
"""

from __future__ import annotations

from dataclasses import dataclass, field

STUB_LENGTH = 20
PIN_BOX_HALF = 2.5
SIDES = ("left", "right", "top", "bottom")
PIN_LAYER = 5
BODY_LAYER = 4


def format_number(value: float) -> str:
    if value == int(value):
        return str(int(value))
    return repr(value)


def _parse_attrs(attr_str: str) -> dict[str, str]:
    attrs = {}
    for token in attr_str.split():
        if "=" in token:
            key, _, value = token.partition("=")
            attrs[key] = value
    return attrs


def _split_geom_line(line: str) -> tuple[list[str], dict[str, str]]:
    open_brace = line.index("{")
    close_brace = line.rindex("}")
    geom = line[:open_brace].split()
    attrs = _parse_attrs(line[open_brace + 1:close_brace])
    return geom, attrs


@dataclass
class SymbolPin:
    name: str
    direction: str = "inout"  # "inout" | "input" | "output"
    side: str = "left"  # editor-only convenience; not part of the file format
    edge_x: float = 0.0
    edge_y: float = 0.0
    stub_x: float = 0.0
    stub_y: float = 0.0


@dataclass
class Symbol:
    version_comment: str = "xschem placeholder symbol"
    key_block: str = 'type=subcircuit\nformat="@name @pinlist @symname"\ntemplate="name=X1"'
    label_text: str = ""
    label_x: float = 20.0
    label_y: float = -5.0
    label_size: float = 0.35
    body: tuple[float, float, float, float] | None = None  # x1, y1, x2, y2
    pins: list[SymbolPin] = field(default_factory=list)
    extra_lines: list[str] = field(default_factory=list)

    def body_or_default(self) -> tuple[float, float, float, float]:
        return self.body if self.body is not None else (-20.0, -20.0, 20.0, 20.0)


def _infer_side(pin: SymbolPin) -> str:
    dx = pin.stub_x - pin.edge_x
    dy = pin.stub_y - pin.edge_y
    if abs(dx) >= abs(dy):
        return "left" if dx < 0 else "right"
    return "bottom" if dy < 0 else "top"


def _try_parse_body_block(lines: list[str], i: int) -> tuple[float, float, float, float] | None:
    """If lines[i:i+4] are exactly the bottom/top/left/right ``L`` lines
    render() emits for a body rectangle, return that rectangle. Body
    lines share BODY_LAYER with decorative extra_lines and pin legs, so
    line count/layer alone can't tell them apart -- only the geometric
    relationship (all four sharing one consistent bounding box, in this
    specific order) can."""

    if i + 4 > len(lines):
        return None
    quad = []
    for line in lines[i:i + 4]:
        stripped = line.strip()
        if not stripped.startswith(f"L {BODY_LAYER} "):
            return None
        geom, attrs = _split_geom_line(stripped)
        if attrs:
            return None
        quad.append(tuple(float(v) for v in geom[2:6]))
    (bx1, by1, bx2, by2), (tx1, ty1, tx2, ty2), (lx1, ly1, lx2, ly2), (rx1, ry1, rx2, ry2) = quad
    if not (by1 == by2 and ty1 == ty2 and lx1 == lx2 and rx1 == rx2):
        return None  # bottom/top must be horizontal, left/right vertical
    x1, x2 = sorted((bx1, bx2))
    if sorted((tx1, tx2)) != [x1, x2]:
        return None
    y1, y2 = sorted((by1, ty1))
    if sorted((ly1, ly2)) != [y1, y2] or sorted((ry1, ry2)) != [y1, y2]:
        return None
    if sorted((lx1, rx1)) != [x1, x2]:
        return None
    return (x1, y1, x2, y2)


def parse(text: str) -> Symbol:
    symbol = Symbol(pins=[], extra_lines=[])
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("v {"):
            symbol.version_comment = stripped[3:].rstrip("}").strip()
        elif stripped.startswith("G {"):
            pass
        elif stripped.startswith("K {"):
            block_lines = [stripped[3:]]
            while not block_lines[-1].rstrip().endswith("}"):
                i += 1
                block_lines.append(lines[i])
            block_lines[-1] = block_lines[-1].rstrip()
            block_lines[-1] = block_lines[-1][: block_lines[-1].rindex("}")]
            symbol.key_block = "\n".join(block_lines)
        elif stripped.startswith("T {"):
            close = stripped.index("}")
            text_part = stripped[3:close]
            rest = stripped[close + 1:].strip()
            tokens = rest.split()
            if len(tokens) >= 6:
                symbol.label_text = text_part
                symbol.label_x = float(tokens[0])
                symbol.label_y = float(tokens[1])
                symbol.label_size = float(tokens[4])
        elif (
            symbol.body is None
            and stripped.startswith(f"L {BODY_LAYER} ")
            and (rect := _try_parse_body_block(lines, i)) is not None
        ):
            symbol.body = rect
            i += 3
        elif symbol.body is not None and stripped.startswith("L "):
            # A pin's decorative leg line, immediately followed by its B-box.
            geom, _attrs = _split_geom_line(stripped)
            leg = tuple(float(v) for v in geom[2:6])
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            box_line = lines[j].strip() if j < len(lines) else ""
            if box_line.startswith(f"B {PIN_LAYER} ") and "name=" in box_line:
                geom2, attrs2 = _split_geom_line(box_line)
                bx1, by1, bx2, by2 = (float(v) for v in geom2[2:6])
                pin = SymbolPin(
                    name=attrs2.get("name", f"PIN{len(symbol.pins) + 1}"),
                    direction=attrs2.get("dir", "inout"),
                    edge_x=leg[0],
                    edge_y=leg[1],
                    stub_x=(bx1 + bx2) / 2,
                    stub_y=(by1 + by2) / 2,
                )
                pin.side = _infer_side(pin)
                symbol.pins.append(pin)
                i = j
            else:
                symbol.extra_lines.append(line)
        elif stripped.startswith(f"B {PIN_LAYER} ") and "name=" in stripped:
            # A pin box with no preceding leg line (not produced by this
            # module, but valid xschem) still parses as a pin.
            geom, attrs = _split_geom_line(stripped)
            bx1, by1, bx2, by2 = (float(v) for v in geom[2:6])
            cx, cy = (bx1 + bx2) / 2, (by1 + by2) / 2
            pin = SymbolPin(
                name=attrs.get("name", f"PIN{len(symbol.pins) + 1}"),
                direction=attrs.get("dir", "inout"),
                edge_x=cx,
                edge_y=cy,
                stub_x=cx,
                stub_y=cy,
            )
            pin.side = _infer_side(pin)
            symbol.pins.append(pin)
        elif stripped:
            symbol.extra_lines.append(line)
        i += 1

    return symbol


def layout_pins(body: tuple[float, float, float, float], pins: list[SymbolPin]) -> None:
    """Recompute every pin's edge/stub coordinates from its ``side``,
    evenly spacing pins that share a side -- this is what lets a
    contributor "draw the symbol" by just assigning name/direction/side
    per pin instead of placing raw coordinates."""

    x1, y1, x2, y2 = body
    by_side: dict[str, list[SymbolPin]] = {side: [] for side in SIDES}
    for pin in pins:
        by_side.setdefault(pin.side, []).append(pin)

    def spaced(idx: int, n: int, lo: float, hi: float) -> float:
        if n <= 1:
            return (lo + hi) / 2
        return lo + (idx + 0.5) * (hi - lo) / n

    for side, side_pins in by_side.items():
        n = len(side_pins)
        for idx, pin in enumerate(side_pins):
            if side == "left":
                pin.edge_x, pin.edge_y = x1, spaced(idx, n, y1, y2)
                pin.stub_x, pin.stub_y = x1 - STUB_LENGTH, pin.edge_y
            elif side == "right":
                pin.edge_x, pin.edge_y = x2, spaced(idx, n, y1, y2)
                pin.stub_x, pin.stub_y = x2 + STUB_LENGTH, pin.edge_y
            elif side == "top":
                pin.edge_x, pin.edge_y = spaced(idx, n, x1, x2), y2
                pin.stub_x, pin.stub_y = pin.edge_x, y2 + STUB_LENGTH
            else:  # bottom
                pin.edge_x, pin.edge_y = spaced(idx, n, x1, x2), y1
                pin.stub_x, pin.stub_y = pin.edge_x, y1 - STUB_LENGTH


def render(symbol: Symbol) -> str:
    lines = [f"v {{{symbol.version_comment}}}", "G {}", f"K {{{symbol.key_block}}}"]
    lines.append(
        f"T {{{symbol.label_text}}} {format_number(symbol.label_x)} {format_number(symbol.label_y)} 0 0 "
        f"{format_number(symbol.label_size)} {format_number(symbol.label_size)} {{}}"
    )
    lines.extend(symbol.extra_lines)

    if symbol.body is not None:
        x1, y1, x2, y2 = symbol.body
        fx1, fy1, fx2, fy2 = (format_number(v) for v in (x1, y1, x2, y2))
        # Bottom, top, left, right -- matching xschem's own
        # make_sym_from_spice.awk reference generator's line order.
        lines.append(f"L {BODY_LAYER} {fx1} {fy1} {fx2} {fy1} {{}}")
        lines.append(f"L {BODY_LAYER} {fx1} {fy2} {fx2} {fy2} {{}}")
        lines.append(f"L {BODY_LAYER} {fx1} {fy1} {fx1} {fy2} {{}}")
        lines.append(f"L {BODY_LAYER} {fx2} {fy1} {fx2} {fy2} {{}}")

    for pin in symbol.pins:
        lines.append(
            f"L {BODY_LAYER} {format_number(pin.edge_x)} {format_number(pin.edge_y)} "
            f"{format_number(pin.stub_x)} {format_number(pin.stub_y)} {{}}"
        )
        bx1, by1 = pin.stub_x - PIN_BOX_HALF, pin.stub_y - PIN_BOX_HALF
        bx2, by2 = pin.stub_x + PIN_BOX_HALF, pin.stub_y + PIN_BOX_HALF
        lines.append(
            f"B {PIN_LAYER} {format_number(bx1)} {format_number(by1)} "
            f"{format_number(bx2)} {format_number(by2)} {{name={pin.name} dir={pin.direction}}}"
        )

    return "\n".join(lines) + "\n"
