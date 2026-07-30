"""Draws the visual diagram for the extraction/PEX parameter currently
being edited. Mirrors ``rule_canvas.py``'s one-function-per-key shape,
keyed by ``schema.PARAMETER_TYPES[...].renderer`` instead of a design
rule's ``check_type``.

``layer_or_interface`` is free text (see ``models.ExtractionParameter``),
so renderers here parse it defensively: an ``"_to_"`` in the middle
splits it into two endpoints for a two-body diagram (a fringe or
broadside capacitance), anything else is treated as a single body. A
name that isn't a real layer just falls back to the default gray swatch
-- that's expected for architectural labels like ``ROW_to_COL`` or
``MEM_STACK``.
"""

from __future__ import annotations

import tkinter as tk

CANVAS_W = 480
CANVAS_H = 220
DEFAULT_FRAME = "#7f7f7f"
DEFAULT_FILL = "#d9d9d9"


def _color(layer_colors: dict[str, tuple[str, str]], name: str) -> tuple[str, str]:
    return layer_colors.get(name, (DEFAULT_FRAME, DEFAULT_FILL))


def _value_label(value, units: str) -> str:
    if value is None:
        return f"? {units}".strip()
    if isinstance(value, float) and value == int(value):
        value = int(value)
    return f"{value} {units}".strip()


def _split_interface(name: str) -> tuple[str, str]:
    if "_to_" in name:
        a, b = name.split("_to_", 1)
        return a, b
    return name, name


def _zigzag(canvas: tk.Canvas, x0: float, y: float, x1: float, teeth: int = 6, amplitude: float = 10) -> None:
    step = (x1 - x0) / teeth
    points = [x0, y]
    for i in range(1, teeth):
        points.extend([x0 + i * step, y - amplitude if i % 2 else y + amplitude])
    points.extend([x1, y])
    canvas.create_line(*points, fill="#b03030", width=2)


def draw_sheet_resistance(canvas, name, layer_colors, value, units):
    frame, fill = _color(layer_colors, name)
    canvas.create_rectangle(120, 70, 360, 150, outline=frame, fill=fill, width=2)
    canvas.create_text(240, 85, text=name, font=("TkDefaultFont", 10, "bold"))
    _zigzag(canvas, 150, 120, 330)
    canvas.create_text(240, 185, text=f"Rsheet = {_value_label(value, units)}", font=("TkDefaultFont", 9))


def draw_contact_resistance(canvas, name, layer_colors, value, units):
    bottom_frame, bottom_fill = _color(layer_colors, "M1")
    top_frame, top_fill = _color(layer_colors, "M2")
    via_frame, via_fill = _color(layer_colors, name)
    canvas.create_rectangle(120, 150, 360, 175, outline=bottom_frame, fill=bottom_fill, width=2)
    canvas.create_rectangle(120, 55, 360, 80, outline=top_frame, fill=top_fill, width=2)
    canvas.create_rectangle(220, 80, 260, 150, outline=via_frame, fill=via_fill, width=2)
    canvas.create_text(240, 67, text="top")
    canvas.create_text(240, 162, text="bottom")
    canvas.create_text(290, 115, text=name, anchor="w")
    _zigzag(canvas, 225, 115, 255, teeth=4, amplitude=6)
    canvas.create_text(240, 195, text=f"Rcontact = {_value_label(value, units)}", font=("TkDefaultFont", 9))


def draw_fringe_capacitance(canvas, name, layer_colors, value, units):
    a, b = _split_interface(name)
    a_frame, a_fill = _color(layer_colors, a)
    b_frame, b_fill = _color(layer_colors, b)
    canvas.create_rectangle(120, 100, 230, 150, outline=a_frame, fill=a_fill, width=2)
    canvas.create_rectangle(250, 60, 360, 110, outline=b_frame, fill=b_fill, width=2)
    canvas.create_text(175, 125, text=a)
    canvas.create_text(305, 85, text=b)
    for dx in (0, 10, 20):
        canvas.create_line(230, 105 + dx, 250, 85 + dx, dash=(3, 2), fill="#333333")
    canvas.create_text(
        240, 190, text=f"Cfringe({a},{b}) = {_value_label(value, units)}", font=("TkDefaultFont", 9)
    )


def draw_broadside_capacitance(canvas, name, layer_colors, value, units):
    a, b = _split_interface(name)
    a_frame, a_fill = _color(layer_colors, a)
    b_frame, b_fill = _color(layer_colors, b)
    canvas.create_rectangle(140, 60, 340, 90, outline=a_frame, fill=a_fill, width=2)
    canvas.create_rectangle(140, 130, 340, 160, outline=b_frame, fill=b_fill, width=2)
    canvas.create_text(240, 75, text=a)
    canvas.create_text(240, 145, text=b)
    for x in (170, 240, 310):
        canvas.create_line(x, 90, x, 130, dash=(3, 2), fill="#333333")
    canvas.create_text(
        240, 190, text=f"Cbroadside({a},{b}) = {_value_label(value, units)}", font=("TkDefaultFont", 9)
    )


def draw_overlap_capacitance(canvas, name, layer_colors, value, units):
    frame, fill = _color(layer_colors, name)
    offsets = (0, 18, 36)
    for i, dy in enumerate(offsets):
        canvas.create_rectangle(
            150 + dy, 55 + dy, 320 - dy, 130 - dy, outline=frame, fill=fill, stipple="gray50", width=2
        )
    canvas.create_text(240, 175, text=name)
    canvas.create_text(
        240, 195, text=f"Coverlap = {_value_label(value, units)}", font=("TkDefaultFont", 9)
    )


def draw_mutual_capacitance(canvas, name, layer_colors, value, units):
    canvas.create_line(90, 90, 390, 90, width=6, fill="#1f77b4")
    canvas.create_text(90, 75, text="ROW", anchor="w")
    canvas.create_line(240, 40, 240, 180, width=6, fill="#2ca02c")
    canvas.create_text(250, 40, text="COL", anchor="w")
    for dx in (-30, 0, 30):
        canvas.create_line(240 + dx, 90 - 20, 240 + dx, 90 + 20, dash=(2, 2), fill="#333333")
    canvas.create_text(
        240, 195, text=f"Cmutual({name}) = {_value_label(value, units)}", font=("TkDefaultFont", 9)
    )


def draw_line_resistance(canvas, name, layer_colors, value, units):
    frame, fill = _color(layer_colors, name)
    canvas.create_rectangle(70, 95, 410, 125, outline=frame, fill=fill, width=2)
    _zigzag(canvas, 90, 110, 390, teeth=10)
    canvas.create_text(
        240, 195, text=f"R'({name}) = {_value_label(value, units)} per unit length", font=("TkDefaultFont", 9)
    )


RENDERERS = {
    "sheet_resistance": draw_sheet_resistance,
    "contact_resistance": draw_contact_resistance,
    "fringe_capacitance": draw_fringe_capacitance,
    "broadside_capacitance": draw_broadside_capacitance,
    "overlap_capacitance": draw_overlap_capacitance,
    "mutual_capacitance": draw_mutual_capacitance,
    "line_resistance": draw_line_resistance,
}


def render(canvas: tk.Canvas, renderer_key: str, name: str, layer_colors, value, units) -> None:
    canvas.delete("all")
    fn = RENDERERS.get(renderer_key)
    if fn is None:
        canvas.create_text(
            CANVAS_W / 2, CANVAS_H / 2, text="No diagram available for this parameter type"
        )
        return
    fn(canvas, name or "?", layer_colors, value, units)
