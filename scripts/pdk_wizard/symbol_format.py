"""Parsing and rendering for ``cells/<device>/symbol/*.sym`` files (the
xschem schematic-symbol format already hand-authored throughout the
repository).

This is deliberately a small, honest subset of the format -- exactly
what the existing symbol files use: a version comment, a ``K {}``
attribute block (``format``/``template``, passed through verbatim since
those describe electrical parameters, not geometry), one body
rectangle, one device-name label, and a set of pins (a body-edge point
and an outward stub tip, each with a name and direction). It is not a
general xschem parser; anything it doesn't recognize is kept verbatim
in ``extra_lines`` rather than silently discarded.

See docs/ADR/0006-extracted-view-per-cell.md for the sibling philosophy
this follows: a symbol is a real, hand-authored (or wizard-edited as a
form) view, not something derived from a schema.
"""

from __future__ import annotations

from dataclasses import dataclass, field

STUB_LENGTH = 20
SIDES = ("left", "right", "top", "bottom")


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
    # Whether the source file drew the body box before or after its pins --
    # the existing hand-authored symbols aren't consistent (MEM/MEMXBAR draw
    # the body first, MEM1T1R draws its pins first), and preserving it is
    # what makes an untouched load->save round-trip byte-for-byte instead of
    # just "equivalent". Only meaningful for parsed files; a fresh Symbol
    # keeps the default (body first).
    body_before_pins: bool = True

    def body_or_default(self) -> tuple[float, float, float, float]:
        return self.body if self.body is not None else (-20.0, -20.0, 20.0, 20.0)


def _infer_side(pin: SymbolPin) -> str:
    dx = pin.stub_x - pin.edge_x
    dy = pin.stub_y - pin.edge_y
    if abs(dx) >= abs(dy):
        return "left" if dx < 0 else "right"
    return "bottom" if dy < 0 else "top"


def parse(text: str) -> Symbol:
    symbol = Symbol(pins=[], extra_lines=[])
    pins_seen = False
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
        elif stripped.startswith("B "):
            geom, _attrs = _split_geom_line(stripped)
            symbol.body = tuple(float(v) for v in geom[2:6])
            symbol.body_before_pins = not pins_seen
        elif stripped.startswith("P "):
            pins_seen = True
            geom, attrs = _split_geom_line(stripped)
            pin = SymbolPin(
                name=attrs.get("name", f"PIN{len(symbol.pins) + 1}"),
                direction=attrs.get("dir", "inout"),
                edge_x=float(geom[2]),
                edge_y=float(geom[3]),
                stub_x=float(geom[4]),
                stub_y=float(geom[5]),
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

    body_line = None
    if symbol.body is not None:
        x1, y1, x2, y2 = symbol.body
        body_line = f"B 5 {format_number(x1)} {format_number(y1)} {format_number(x2)} {format_number(y2)} {{name=BODY}}"
    pin_lines = [
        f"P 4 {format_number(pin.edge_x)} {format_number(pin.edge_y)} {format_number(pin.stub_x)} {format_number(pin.stub_y)} "
        f"{{name={pin.name} dir={pin.direction}}}"
        for pin in symbol.pins
    ]
    if body_line is not None and not symbol.body_before_pins:
        lines.extend(pin_lines)
        lines.append(body_line)
    else:
        if body_line is not None:
            lines.append(body_line)
        lines.extend(pin_lines)

    return "\n".join(lines) + "\n"
