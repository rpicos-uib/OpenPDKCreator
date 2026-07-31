"""Draws the visual diagram for the device currently being edited.

Keyed by ``schema.DEVICE_EXTRACTION_TYPES[...].renderer``: a ``native``
device draws its layer-stack overlap with terminal call-outs (mirrors
``rule_canvas``'s stacked-rectangle style); a ``hierarchical`` device has
no layout geometry of its own, so it draws a simple composition-block
diagram of the devices it is built from instead.
"""

from __future__ import annotations

import tkinter as tk

CANVAS_W = 480
CANVAS_H = 220
DEFAULT_FRAME = "#7f7f7f"
DEFAULT_FILL = "#d9d9d9"


def _color(layer_colors: dict[str, tuple[str, str]], name: str) -> tuple[str, str]:
    return layer_colors.get(name, (DEFAULT_FRAME, DEFAULT_FILL))


def draw_native_stack(canvas, device_id, stack_layers, terminals, layer_colors):
    if not stack_layers:
        canvas.create_text(CANVAS_W / 2, CANVAS_H / 2, text="No stack layers defined")
        return

    role_by_layer: dict[str, list[str]] = {}
    for role, layer in terminals.items():
        role_by_layer.setdefault(layer, []).append(role)

    x0, x1 = 160, 320
    top, bottom = 40, 150
    n = len(stack_layers)
    band = (bottom - top) / n
    for i, name in enumerate(stack_layers):
        frame, fill = _color(layer_colors, name)
        y0 = top + i * band
        y1 = y0 + band
        canvas.create_rectangle(x0, y0, x1, y1, outline=frame, fill=fill, width=2)
        canvas.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=name, font=("TkDefaultFont", 10, "bold"))
        roles = role_by_layer.get(name)
        if roles:
            canvas.create_text(x1 + 15, (y0 + y1) / 2, text="/".join(roles), anchor="w")

    stack_text = " + ".join(stack_layers)
    port_text = ", ".join(terminals) if terminals else "?"
    canvas.create_text(
        240, bottom + 30, text=f"{stack_text} => {device_id}({port_text})", font=("TkDefaultFont", 9)
    )


def draw_hierarchical_composition(canvas, device_id, composed_of, layer_colors):
    canvas.create_text(240, 35, text=device_id, font=("TkDefaultFont", 11, "bold"))
    if not composed_of:
        canvas.create_text(240, 110, text="No composition defined")
        return

    n = len(composed_of)
    slot = 420 / n
    x0 = 30
    for i, sub in enumerate(composed_of):
        frame, fill = _color(layer_colors, sub)
        cx0 = x0 + i * slot
        cx1 = cx0 + slot - 12
        canvas.create_rectangle(cx0, 75, cx1, 145, outline=frame, fill=fill, width=2)
        canvas.create_text((cx0 + cx1) / 2, 110, text=sub, font=("TkDefaultFont", 10, "bold"))

    canvas.create_text(
        240, 185, text=f"{device_id} = " + " + ".join(composed_of), font=("TkDefaultFont", 9)
    )


RENDERERS = {
    "native_stack": draw_native_stack,
    "hierarchical_composition": draw_hierarchical_composition,
}


def render(
    canvas: tk.Canvas,
    renderer_key: str,
    device_id: str,
    stack_layers: list[str],
    terminals: dict[str, str],
    composed_of: list[str],
    layer_colors,
) -> None:
    canvas.delete("all")
    device_id = device_id or "?"
    if renderer_key == "native_stack":
        draw_native_stack(canvas, device_id, stack_layers, terminals, layer_colors)
    elif renderer_key == "hierarchical_composition":
        draw_hierarchical_composition(canvas, device_id, composed_of, layer_colors)
    else:
        canvas.create_text(
            CANVAS_W / 2, CANVAS_H / 2, text="No diagram available for this extraction type"
        )
