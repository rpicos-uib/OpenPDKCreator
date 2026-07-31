"""Symbol tab: view and edit a device's `symbol` view (the schematic
symbol, `cells/<device>/symbol/<device>.sym`) -- a view alongside
`layout`/`extracted`/`spice`/`veriloga`/`verilog`/`liberty`/`tests` (see
docs/ADR/0006-extracted-view-per-cell.md), for every device, native or
hierarchical, since a schematic symbol makes sense regardless of how a
device is recognized in layout.

Unlike the Extracted/Models tabs (raw text editors, because an
extraction procedure or a model's equations are open-ended code), a
symbol is geometry with a well-defined small shape -- a body rectangle
plus a set of pins, each with a name, direction, and side -- so this is
a form-driven editor with a live canvas preview: assign each pin a
name/direction/side and the body/pin geometry is laid out
automatically (``symbol_format.layout_pins``), rather than requiring
raw xschem coordinates. Save writes the real `.sym` file via
``symbol_format.render``; anything in an existing file this editor
doesn't model (extra decorative lines, the K{} format/template block)
is preserved verbatim.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .. import symbol_format
from ..project_io import REPO_ROOT

CELLS_DIR = REPO_ROOT / "cells"

CANVAS_W = 420
CANVAS_H = 260
DIRECTIONS = ("inout", "input", "output")
SIDES = symbol_format.SIDES

_DEFAULT_KEY_BLOCK = 'type=subcircuit\nformat="@name @pinlist @symname"\ntemplate="name=X1"'


def _new_symbol(device_id: str) -> symbol_format.Symbol:
    symbol = symbol_format.Symbol(
        label_text=device_id,
        key_block=_DEFAULT_KEY_BLOCK,
        body=(20.0, -20.0, 60.0, 20.0),
        pins=[
            symbol_format.SymbolPin(name="P1", direction="inout", side="left"),
            symbol_format.SymbolPin(name="P2", direction="inout", side="right"),
        ],
    )
    symbol_format.layout_pins(symbol.body, symbol.pins)
    return symbol


class SymbolView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.current_device: str | None = None
        self.symbol: symbol_format.Symbol | None = None
        self.selected_pin_index: int | None = None
        self.dirty = False
        self._loading = False

        self.columnconfigure(2, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_list_pane()
        self._build_pin_pane()
        self._build_editor_pane()
        self.refresh()

    # -- device list pane ---------------------------------------------------

    def _build_list_pane(self):
        left = ttk.Frame(self)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        left.rowconfigure(1, weight=1)
        ttk.Label(left, text="Devices").grid(row=0, column=0, sticky="w")

        self.listbox = tk.Listbox(left, width=22, exportselection=False)
        self.listbox.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        self.listbox.bind("<<ListboxSelect>>", self._on_select_device)
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        scroll.grid(row=1, column=1, sticky="ns", pady=(6, 0))

    # -- pin list pane ---------------------------------------------------

    def _build_pin_pane(self):
        mid = ttk.Frame(self)
        mid.grid(row=0, column=1, sticky="nsew", padx=(4, 4), pady=8)
        mid.rowconfigure(1, weight=1)
        ttk.Label(mid, text="Pins").grid(row=0, column=0, sticky="w")

        self.pin_tree = ttk.Treeview(
            mid, columns=("direction", "side"), show="tree headings", height=10, selectmode="browse"
        )
        self.pin_tree.heading("#0", text="Name")
        self.pin_tree.heading("direction", text="Direction")
        self.pin_tree.heading("side", text="Side")
        self.pin_tree.column("#0", width=90)
        self.pin_tree.column("direction", width=70)
        self.pin_tree.column("side", width=60)
        self.pin_tree.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(6, 0))
        self.pin_tree.bind("<<TreeviewSelect>>", self._on_select_pin)

        button_row = ttk.Frame(mid)
        button_row.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Button(button_row, text="Add pin", command=self._add_pin).pack(side="left")
        self.delete_pin_button = ttk.Button(button_row, text="Delete pin", command=self._delete_pin)
        self.delete_pin_button.pack(side="left", padx=(6, 0))

        form = ttk.LabelFrame(mid, text="Selected pin")
        form.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        form.columnconfigure(1, weight=1)

        self.pin_name_var = tk.StringVar()
        self.pin_direction_var = tk.StringVar()
        self.pin_side_var = tk.StringVar()

        ttk.Label(form, text="Name").grid(row=0, column=0, sticky="w", padx=6, pady=(6, 2))
        self.pin_name_entry = ttk.Entry(form, textvariable=self.pin_name_var)
        self.pin_name_entry.grid(row=0, column=1, sticky="ew", padx=6, pady=(6, 2))
        self.pin_name_entry.bind("<KeyRelease>", self._on_pin_name_typed)

        ttk.Label(form, text="Direction").grid(row=1, column=0, sticky="w", padx=6, pady=2)
        direction_combo = ttk.Combobox(
            form, textvariable=self.pin_direction_var, values=DIRECTIONS, state="readonly"
        )
        direction_combo.grid(row=1, column=1, sticky="ew", padx=6, pady=2)
        direction_combo.bind("<<ComboboxSelected>>", self._on_pin_direction_changed)

        ttk.Label(form, text="Side").grid(row=2, column=0, sticky="w", padx=6, pady=(2, 6))
        side_combo = ttk.Combobox(form, textvariable=self.pin_side_var, values=SIDES, state="readonly")
        side_combo.grid(row=2, column=1, sticky="ew", padx=6, pady=(2, 6))
        side_combo.bind("<<ComboboxSelected>>", self._on_pin_side_changed)

        self._pin_form_widgets = [self.pin_name_entry, direction_combo, side_combo]

    # -- editor pane (canvas + body/label form) -----------------------------

    def _build_editor_pane(self):
        right = ttk.Frame(self)
        right.grid(row=0, column=2, sticky="nsew", padx=(4, 8), pady=8)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(2, weight=1)

        toolbar = ttk.Frame(right)
        toolbar.grid(row=0, column=0, sticky="ew")
        self.path_label = ttk.Label(toolbar, text="(no device selected)", font=("TkDefaultFont", 9, "bold"))
        self.path_label.pack(side="left")
        self.save_button = ttk.Button(toolbar, text="Save", command=self._save, state="disabled")
        self.save_button.pack(side="right")
        self.reload_button = ttk.Button(toolbar, text="Reload", command=self._reload, state="disabled")
        self.reload_button.pack(side="right", padx=(0, 6))

        body_form = ttk.Frame(right)
        body_form.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        ttk.Label(body_form, text="Label").grid(row=0, column=0, sticky="w")
        self.label_var = tk.StringVar()
        label_entry = ttk.Entry(body_form, textvariable=self.label_var, width=16)
        label_entry.grid(row=0, column=1, sticky="w", padx=(4, 12))
        label_entry.bind("<KeyRelease>", self._on_label_typed)

        ttk.Label(body_form, text="Body width").grid(row=0, column=2, sticky="w")
        self.body_w_var = tk.StringVar()
        width_entry = ttk.Entry(body_form, textvariable=self.body_w_var, width=6)
        width_entry.grid(row=0, column=3, sticky="w", padx=(4, 12))
        width_entry.bind("<Return>", self._on_body_size_changed)
        width_entry.bind("<FocusOut>", self._on_body_size_changed)

        ttk.Label(body_form, text="Body height").grid(row=0, column=4, sticky="w")
        self.body_h_var = tk.StringVar()
        height_entry = ttk.Entry(body_form, textvariable=self.body_h_var, width=6)
        height_entry.grid(row=0, column=5, sticky="w", padx=(4, 0))
        height_entry.bind("<Return>", self._on_body_size_changed)
        height_entry.bind("<FocusOut>", self._on_body_size_changed)

        self.canvas = tk.Canvas(right, width=CANVAS_W, height=CANVAS_H, background="white", highlightthickness=1)
        self.canvas.grid(row=2, column=0, sticky="nsew", pady=(10, 0))

    # -- device list ---------------------------------------------------

    def _device_ids(self) -> list[str]:
        return [d.device_id for d in self.app.project.devices]

    def refresh(self):
        selected = self.current_device
        self.listbox.delete(0, tk.END)
        names = self._device_ids()
        for name in names:
            self.listbox.insert(tk.END, name)
        if selected in names:
            index = names.index(selected)
            self.listbox.selection_set(index)
            self.listbox.see(index)
        elif names:
            self.listbox.selection_set(0)
            self.current_device = names[0]
        else:
            self.current_device = None
        self._load_current_symbol()

    def _on_select_device(self, _event=None):
        selection = self.listbox.curselection()
        if not selection:
            return
        if self.dirty and not self._confirm_discard():
            self._reselect_current()
            return
        self.current_device = self.listbox.get(selection[0])
        self._load_current_symbol()

    def _reselect_current(self):
        names = self._device_ids()
        if self.current_device in names:
            index = names.index(self.current_device)
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(index)

    def select_device(self, device_id: str) -> bool:
        names = self._device_ids()
        if device_id not in names:
            return False
        index = names.index(device_id)
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(index)
        self.listbox.see(index)
        self.current_device = device_id
        self._load_current_symbol()
        return True

    def _current_path(self):
        if self.current_device is None:
            return None
        return CELLS_DIR / self.current_device / "symbol" / f"{self.current_device.lower()}.sym"

    # -- load / save ---------------------------------------------------

    def _load_current_symbol(self):
        self._loading = True
        path = self._current_path()
        self.selected_pin_index = None
        if path is None:
            self.symbol = None
            self.path_label["text"] = "(no device selected)"
            self.save_button["state"] = "disabled"
            self.reload_button["state"] = "disabled"
            for widget in self._pin_form_widgets:
                widget.configure(state="disabled")
            self.delete_pin_button["state"] = "disabled"
            self.dirty = False
            self._redraw()
            self._loading = False
            return

        relative = path.relative_to(REPO_ROOT)
        exists = path.exists()
        if exists:
            self.symbol = symbol_format.parse(path.read_text(encoding="utf-8"))
        else:
            self.symbol = _new_symbol(self.current_device)
        self.path_label["text"] = f"{relative}" + ("" if exists else "  (not yet created -- Save to create it)")
        self.save_button["state"] = "normal"
        self.reload_button["state"] = "normal" if exists else "disabled"
        for widget in self._pin_form_widgets:
            widget.configure(state="readonly" if isinstance(widget, ttk.Combobox) else "normal")
        self.label_var.set(self.symbol.label_text)
        x1, y1, x2, y2 = self.symbol.body_or_default()
        self.body_w_var.set(symbol_format.format_number(x2 - x1))
        self.body_h_var.set(symbol_format.format_number(y2 - y1))
        self.dirty = False
        self._refresh_pin_tree()
        self._redraw()
        self._loading = False

    def _mark_dirty(self):
        if not self._loading:
            self.dirty = True

    def _save(self):
        path = self._current_path()
        if path is None or self.symbol is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(symbol_format.render(self.symbol), encoding="utf-8")
        self.dirty = False
        self.reload_button["state"] = "normal"
        relative = path.relative_to(REPO_ROOT)
        self.path_label["text"] = f"{relative}"

    def _reload(self):
        if self.dirty and not self._confirm_discard():
            return
        self._load_current_symbol()

    def _confirm_discard(self) -> bool:
        return messagebox.askyesno(
            "Discard changes?", "You have unsaved edits to this symbol. Discard them?"
        )

    # -- pin list ---------------------------------------------------

    def _refresh_pin_tree(self):
        self.pin_tree.delete(*self.pin_tree.get_children())
        if self.symbol is None:
            return
        for pin in self.symbol.pins:
            self.pin_tree.insert("", tk.END, values=(pin.direction, pin.side), text=pin.name)
        if self.selected_pin_index is not None and 0 <= self.selected_pin_index < len(self.symbol.pins):
            iid = self.pin_tree.get_children()[self.selected_pin_index]
            self.pin_tree.selection_set(iid)
        self._load_pin_form()

    def _on_select_pin(self, _event=None):
        selection = self.pin_tree.selection()
        if not selection:
            self.selected_pin_index = None
        else:
            self.selected_pin_index = self.pin_tree.index(selection[0])
        self._load_pin_form()

    def _load_pin_form(self):
        self._loading = True
        if self.symbol is None or self.selected_pin_index is None:
            self.pin_name_var.set("")
            self.pin_direction_var.set("")
            self.pin_side_var.set("")
        else:
            pin = self.symbol.pins[self.selected_pin_index]
            self.pin_name_var.set(pin.name)
            self.pin_direction_var.set(pin.direction)
            self.pin_side_var.set(pin.side)
        self._loading = False

    def _selected_pin(self) -> symbol_format.SymbolPin | None:
        if self.symbol is None or self.selected_pin_index is None:
            return None
        return self.symbol.pins[self.selected_pin_index]

    def _add_pin(self):
        if self.symbol is None:
            return
        existing_names = {p.name for p in self.symbol.pins}
        n = len(self.symbol.pins) + 1
        while f"PIN{n}" in existing_names:
            n += 1
        self.symbol.pins.append(symbol_format.SymbolPin(name=f"PIN{n}", direction="inout", side="left"))
        symbol_format.layout_pins(self.symbol.body_or_default(), self.symbol.pins)
        self.selected_pin_index = len(self.symbol.pins) - 1
        self._mark_dirty()
        self._refresh_pin_tree()
        self._redraw()

    def _delete_pin(self):
        pin = self._selected_pin()
        if pin is None or self.symbol is None:
            return
        del self.symbol.pins[self.selected_pin_index]
        symbol_format.layout_pins(self.symbol.body_or_default(), self.symbol.pins)
        self.selected_pin_index = None
        self._mark_dirty()
        self._refresh_pin_tree()
        self._redraw()

    def _on_pin_name_typed(self, _event=None):
        pin = self._selected_pin()
        if pin is None or self._loading:
            return
        pin.name = self.pin_name_var.get()
        self._mark_dirty()
        self._refresh_pin_tree_labels_only()
        self._redraw()

    def _refresh_pin_tree_labels_only(self):
        if self.symbol is None:
            return
        for iid, pin in zip(self.pin_tree.get_children(), self.symbol.pins):
            self.pin_tree.item(iid, text=pin.name, values=(pin.direction, pin.side))

    def _on_pin_direction_changed(self, _event=None):
        pin = self._selected_pin()
        if pin is None:
            return
        pin.direction = self.pin_direction_var.get()
        self._mark_dirty()
        self._refresh_pin_tree_labels_only()
        self._redraw()

    def _on_pin_side_changed(self, _event=None):
        pin = self._selected_pin()
        if pin is None or self.symbol is None:
            return
        pin.side = self.pin_side_var.get()
        symbol_format.layout_pins(self.symbol.body_or_default(), self.symbol.pins)
        self._mark_dirty()
        self._refresh_pin_tree_labels_only()
        self._redraw()

    # -- body / label form ---------------------------------------------------

    def _on_label_typed(self, _event=None):
        if self.symbol is None or self._loading:
            return
        self.symbol.label_text = self.label_var.get()
        self._mark_dirty()
        self._redraw()

    def _on_body_size_changed(self, _event=None):
        if self.symbol is None:
            return
        try:
            width = float(self.body_w_var.get())
            height = float(self.body_h_var.get())
        except ValueError:
            return
        width = max(width, 10.0)
        height = max(height, 10.0)
        x1, y1, _x2, _y2 = self.symbol.body_or_default()
        self.symbol.body = (x1, -height / 2, x1 + width, height / 2)
        symbol_format.layout_pins(self.symbol.body, self.symbol.pins)
        self.symbol.label_x = x1
        self.symbol.label_y = -height / 2 - 8
        self._mark_dirty()
        self._redraw()

    # -- canvas ---------------------------------------------------

    def _redraw(self):
        self.canvas.delete("all")
        if self.symbol is None:
            self.canvas.create_text(
                CANVAS_W / 2, CANVAS_H / 2, text="(no device selected)", fill="#999999"
            )
            return

        body = self.symbol.body_or_default()
        x1, y1, x2, y2 = body
        xs = [x1, x2] + [p.stub_x for p in self.symbol.pins] + [p.edge_x for p in self.symbol.pins]
        ys = [y1, y2] + [p.stub_y for p in self.symbol.pins] + [p.edge_y for p in self.symbol.pins]
        min_x, max_x = min(xs) - 15, max(xs) + 15
        min_y, max_y = min(ys) - 20, max(ys) + 20
        width = max(max_x - min_x, 1.0)
        height = max(max_y - min_y, 1.0)
        scale = min((CANVAS_W - 20) / width, (CANVAS_H - 20) / height)

        def tx(x: float) -> float:
            return 10 + (x - min_x) * scale

        def ty(y: float) -> float:
            return 10 + (y - min_y) * scale

        self.canvas.create_rectangle(
            tx(x1), ty(y1), tx(x2), ty(y2), outline="#2b6cb0", width=2, fill="#ebf4ff"
        )
        self.canvas.create_text(
            tx((x1 + x2) / 2), ty(y1) - 12, text=self.symbol.label_text, font=("TkDefaultFont", 10, "bold")
        )

        for idx, pin in enumerate(self.symbol.pins):
            ex, ey = tx(pin.edge_x), ty(pin.edge_y)
            sx, sy = tx(pin.stub_x), ty(pin.stub_y)
            selected = idx == self.selected_pin_index
            color = "#c0392b" if selected else "#333333"
            self.canvas.create_line(ex, ey, sx, sy, fill=color, width=3 if selected else 2)
            self.canvas.create_oval(sx - 3, sy - 3, sx + 3, sy + 3, fill=color, outline=color)
            if pin.side == "left":
                anchor, dx = "e", -6
                dy = 0
            elif pin.side == "right":
                anchor, dx = "w", 6
                dy = 0
            elif pin.side == "top":
                anchor, dx, dy = "s", 0, -6
            else:
                anchor, dx, dy = "n", 0, 6
            self.canvas.create_text(
                sx + dx, sy + dy, text=f"{pin.name} ({pin.direction})", anchor=anchor, font=("TkDefaultFont", 8)
            )
