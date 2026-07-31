"""Devices tab: LVS device-recognition rules, with the same list/form/
live-diagram/save-load shape as ``rules_view.py`` and ``extraction_view.py``
-- the third rule domain promised by ADR 0002's Future Work and formalized
in docs/ADR/0003-device-recognition-rules.md.

A ``native`` device (recognized directly from a layer-stack overlap, e.g.
``MEM``) edits ``stack_layers`` and ``terminals``. A ``hierarchical``
device (a schematic composition of other devices, e.g. ``MEMSER``) edits
``composed_of`` instead; the two groups of fields are enabled/disabled
based on the selected extraction type, mirroring how ``RulesView`` toggles
its layer pickers per ``check_type``.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..models import Device
from ..schema import DEVICE_EXTRACTION_TYPE_ORDER, DEVICE_EXTRACTION_TYPES
from . import device_canvas

STATUSES = ("placeholder", "confirmed")
MAX_STACK_LAYERS = 4
MAX_TERMINALS = 3


class DevicesView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.current_device: Device | None = None
        self._suspend_trace = False

        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=1)

        self._build_list_pane()
        self._build_form_pane()
        self.refresh()

    # -- list pane ---------------------------------------------------

    def _build_list_pane(self):
        left = ttk.Frame(self)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)

        button_row = ttk.Frame(left)
        button_row.grid(row=0, column=0, sticky="ew")
        ttk.Button(button_row, text="New Device", command=self._new_device).pack(side="left")
        ttk.Button(button_row, text="Delete", command=self._delete_device).pack(
            side="left", padx=(6, 0)
        )

        columns = ("device_id", "extraction_type", "applies_to", "status")
        self.tree = ttk.Treeview(left, columns=columns, show="headings", selectmode="browse")
        for col, width in zip(columns, (100, 150, 160, 90)):
            self.tree.heading(col, text=col.replace("_", " ").title())
            self.tree.column(col, width=width, anchor="w")
        self.tree.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        scroll = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=1, column=1, sticky="ns", pady=(6, 0))

    # -- form pane -----------------------------------------------------

    def _build_form_pane(self):
        right = ttk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)
        right.columnconfigure(1, weight=1)

        self.canvas = tk.Canvas(
            right, width=device_canvas.CANVAS_W, height=device_canvas.CANVAS_H,
            background="white", highlightthickness=1, highlightbackground="#c0c0c0",
        )
        self.canvas.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        self.vars: dict[str, tk.StringVar] = {}
        row = 1

        def add_entry(field, label):
            nonlocal row
            ttk.Label(right, text=label).grid(row=row, column=0, sticky="w", pady=2)
            var = tk.StringVar()
            var.trace_add("write", self._on_field_changed)
            ttk.Entry(right, textvariable=var).grid(row=row, column=1, sticky="ew", pady=2)
            self.vars[field] = var
            row += 1

        def add_combo(field, label, values, readonly=True):
            nonlocal row
            ttk.Label(right, text=label).grid(row=row, column=0, sticky="w", pady=2)
            var = tk.StringVar()
            combo = ttk.Combobox(
                right, textvariable=var, values=values, state="readonly" if readonly else "normal"
            )
            combo.grid(row=row, column=1, sticky="ew", pady=2)
            combo.bind("<<ComboboxSelected>>", self._on_field_changed)
            self.vars[field] = var
            row += 1
            return combo

        add_entry("device_id", "Device ID")
        add_entry("label", "Label")

        self.extraction_type_labels = [DEVICE_EXTRACTION_TYPES[k].label for k in DEVICE_EXTRACTION_TYPE_ORDER]
        self.extraction_type_combo = add_combo(
            "extraction_type_label", "Extraction type", self.extraction_type_labels
        )
        self.extraction_type_combo.bind("<<ComboboxSelected>>", self._on_extraction_type_changed)

        ttk.Separator(right, orient="horizontal").grid(row=row, column=0, columnspan=2, sticky="ew", pady=6)
        row += 1
        ttk.Label(right, text="Native: layer stack (bottom to top)", font=("TkDefaultFont", 9, "italic")).grid(
            row=row, column=0, columnspan=2, sticky="w"
        )
        row += 1

        self.stack_combos: list[ttk.Combobox] = []
        for i in range(MAX_STACK_LAYERS):
            ttk.Label(right, text=f"Layer {i + 1}").grid(row=row, column=0, sticky="w", pady=2)
            var = tk.StringVar()
            var.trace_add("write", self._on_field_changed)
            combo = ttk.Combobox(right, textvariable=var, state="readonly")
            combo.grid(row=row, column=1, sticky="ew", pady=2)
            self.vars[f"stack{i}"] = var
            self.stack_combos.append(combo)
            row += 1

        ttk.Label(right, text="Native: terminals (role -> layer)", font=("TkDefaultFont", 9, "italic")).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )
        row += 1

        self.terminal_role_entries: list[ttk.Entry] = []
        self.terminal_layer_combos: list[ttk.Combobox] = []
        for i in range(MAX_TERMINALS):
            role_var = tk.StringVar()
            role_var.trace_add("write", self._on_field_changed)
            role_entry = ttk.Entry(right, textvariable=role_var, width=8)
            role_entry.grid(row=row, column=0, sticky="w", pady=2)
            self.vars[f"terminal_role{i}"] = role_var

            layer_var = tk.StringVar()
            layer_var.trace_add("write", self._on_field_changed)
            layer_combo = ttk.Combobox(right, textvariable=layer_var, state="readonly")
            layer_combo.grid(row=row, column=1, sticky="ew", pady=2)
            self.vars[f"terminal_layer{i}"] = layer_var

            self.terminal_role_entries.append(role_entry)
            self.terminal_layer_combos.append(layer_combo)
            row += 1

        ttk.Separator(right, orient="horizontal").grid(row=row, column=0, columnspan=2, sticky="ew", pady=6)
        row += 1
        ttk.Label(right, text="Hierarchical: composed of (comma-separated device IDs)").grid(
            row=row, column=0, columnspan=2, sticky="w"
        )
        row += 1
        composed_var = tk.StringVar()
        composed_var.trace_add("write", self._on_field_changed)
        self.composed_of_entry = ttk.Entry(right, textvariable=composed_var)
        self.composed_of_entry.grid(row=row, column=0, columnspan=2, sticky="ew", pady=2)
        self.vars["composed_of"] = composed_var
        row += 1

        ttk.Separator(right, orient="horizontal").grid(row=row, column=0, columnspan=2, sticky="ew", pady=6)
        row += 1

        add_entry("boolean_prefix", "Boolean name prefix")
        add_entry("area_parameter", "Area parameter")
        add_entry("perimeter_parameter", "Perimeter parameter")
        add_entry("notes", "Notes")
        add_entry("why", "Why (rationale)")
        add_combo("status", "Status", STATUSES)

        ttk.Label(right, text="Boolean rule overrides (KEY=expression per line)").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )
        row += 1
        self.boolean_overrides_text = tk.Text(right, height=5, width=30)
        self.boolean_overrides_text.grid(row=row, column=0, columnspan=2, sticky="ew", pady=2)
        self.boolean_overrides_text.bind("<KeyRelease>", self._on_field_changed)
        row += 1

    # -- data plumbing ---------------------------------------------------

    @staticmethod
    def _iid(device: Device) -> str:
        return str(id(device))

    def _row_values(self, device: Device) -> tuple:
        spec = DEVICE_EXTRACTION_TYPES[device.extraction_type]
        if device.extraction_type == "native":
            applies_to = " + ".join(device.stack_layers)
        else:
            applies_to = " + ".join(device.composed_of)
        return (device.device_id, spec.label, applies_to, device.status)

    def refresh(self):
        layer_names = [""] + [layer.name for layer in self.app.project.layers]
        for combo in self.stack_combos:
            combo["values"] = layer_names
        for combo in self.terminal_layer_combos:
            combo["values"] = layer_names

        selected = self.tree.selection()
        selected_iid = selected[0] if selected else None
        for row in self.tree.get_children():
            self.tree.delete(row)
        self._device_by_iid = {}
        for device in self.app.project.devices:
            iid = self._iid(device)
            self._device_by_iid[iid] = device
            self.tree.insert("", "end", iid=iid, values=self._row_values(device))
        if selected_iid and self.tree.exists(selected_iid):
            self.tree.selection_set(selected_iid)
        elif self.app.project.devices:
            self.tree.selection_set(self._iid(self.app.project.devices[0]))

    def _find_device(self, iid: str) -> Device | None:
        return self._device_by_iid.get(iid)

    def select_device(self, device_id: str) -> bool:
        """Used by the By Element tab to jump here with a specific device
        already selected."""

        for iid, device in self._device_by_iid.items():
            if device.device_id == device_id:
                self.tree.selection_set(iid)
                self.tree.see(iid)
                self._on_select()
                return True
        return False

    def _on_select(self, _event=None):
        self._commit_form_to_device()
        selection = self.tree.selection()
        if not selection:
            self.current_device = None
            return
        device = self._find_device(selection[0])
        self._load_device_into_form(device)

    def _load_device_into_form(self, device: Device | None):
        self._suspend_trace = True
        self.current_device = device
        if device is None:
            for var in self.vars.values():
                var.set("")
            self.boolean_overrides_text.delete("1.0", "end")
        else:
            self.vars["device_id"].set(device.device_id)
            self.vars["label"].set(device.label)
            self.vars["extraction_type_label"].set(DEVICE_EXTRACTION_TYPES[device.extraction_type].label)
            for i in range(MAX_STACK_LAYERS):
                self.vars[f"stack{i}"].set(
                    device.stack_layers[i] if i < len(device.stack_layers) else ""
                )
            roles = list(device.terminals.items())
            for i in range(MAX_TERMINALS):
                if i < len(roles):
                    role, layer = roles[i]
                    self.vars[f"terminal_role{i}"].set(role)
                    self.vars[f"terminal_layer{i}"].set(layer)
                else:
                    self.vars[f"terminal_role{i}"].set("")
                    self.vars[f"terminal_layer{i}"].set("")
            self.vars["composed_of"].set(", ".join(device.composed_of))
            self.vars["boolean_prefix"].set(device.boolean_prefix)
            self.vars["area_parameter"].set(device.area_parameter)
            self.vars["perimeter_parameter"].set(device.perimeter_parameter)
            self.vars["notes"].set(device.notes)
            self.vars["why"].set(device.why)
            self.vars["status"].set(device.status)
            self.boolean_overrides_text.delete("1.0", "end")
            overrides_text = "\n".join(f"{k}={v}" for k, v in device.boolean_overrides.items())
            self.boolean_overrides_text.insert("1.0", overrides_text)
        self._suspend_trace = False
        self._update_field_state()
        self._redraw_canvas()

    def _commit_form_to_device(self):
        device = self.current_device
        if device is None:
            return
        device.device_id = self.vars["device_id"].get().strip() or device.device_id
        device.label = self.vars["label"].get()
        device.extraction_type = self._selected_extraction_type()
        device.stack_layers = [
            self.vars[f"stack{i}"].get() for i in range(MAX_STACK_LAYERS) if self.vars[f"stack{i}"].get()
        ]
        terminals = {}
        for i in range(MAX_TERMINALS):
            role = self.vars[f"terminal_role{i}"].get().strip()
            layer = self.vars[f"terminal_layer{i}"].get()
            if role and layer:
                terminals[role] = layer
        device.terminals = terminals
        device.composed_of = [
            name.strip() for name in self.vars["composed_of"].get().split(",") if name.strip()
        ]
        device.boolean_prefix = self.vars["boolean_prefix"].get().strip()
        device.area_parameter = self.vars["area_parameter"].get()
        device.perimeter_parameter = self.vars["perimeter_parameter"].get()
        device.notes = self.vars["notes"].get()
        device.why = self.vars["why"].get()
        device.status = self.vars["status"].get() or "placeholder"

        overrides = {}
        raw = self.boolean_overrides_text.get("1.0", "end").strip()
        for line in raw.splitlines():
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip()
            if key:
                overrides[key] = value
        device.boolean_overrides = overrides

    def _selected_extraction_type(self) -> str:
        label = self.vars["extraction_type_label"].get()
        for key in DEVICE_EXTRACTION_TYPE_ORDER:
            if DEVICE_EXTRACTION_TYPES[key].label == label:
                return key
        return self.current_device.extraction_type if self.current_device else DEVICE_EXTRACTION_TYPE_ORDER[0]

    def _update_field_state(self):
        is_native = self._selected_extraction_type() == "native"
        for combo in self.stack_combos:
            combo["state"] = "readonly" if is_native else "disabled"
        for entry, combo in zip(self.terminal_role_entries, self.terminal_layer_combos):
            entry["state"] = "normal" if is_native else "disabled"
            combo["state"] = "readonly" if is_native else "disabled"
        self.composed_of_entry["state"] = "disabled" if is_native else "normal"

    def _on_extraction_type_changed(self, _event=None):
        self._update_field_state()
        self._redraw_canvas()

    def _on_field_changed(self, *_args):
        if self._suspend_trace:
            return
        self._commit_form_to_device()
        if self.current_device is not None:
            iid = self._iid(self.current_device)
            if self.tree.exists(iid):
                self.tree.item(iid, values=self._row_values(self.current_device))
        self._redraw_canvas()

    def _redraw_canvas(self):
        extraction_type = self._selected_extraction_type()
        spec = DEVICE_EXTRACTION_TYPES.get(extraction_type)
        if spec is None:
            return
        device_id = self.vars["device_id"].get()
        stack_layers = [
            self.vars[f"stack{i}"].get() for i in range(MAX_STACK_LAYERS) if self.vars[f"stack{i}"].get()
        ]
        terminals = {}
        for i in range(MAX_TERMINALS):
            role = self.vars[f"terminal_role{i}"].get().strip()
            layer = self.vars[f"terminal_layer{i}"].get()
            if role and layer:
                terminals[role] = layer
        composed_of = [name.strip() for name in self.vars["composed_of"].get().split(",") if name.strip()]
        device_canvas.render(
            self.canvas, spec.renderer, device_id, stack_layers, terminals, composed_of, self.app.layer_colors()
        )

    # -- add/remove ---------------------------------------------------

    def _new_device(self):
        self._commit_form_to_device()
        n = len(self.app.project.devices) + 1
        device = Device(device_id=f"NEW_DEVICE_{n}", label="New device")
        self.app.project.devices.append(device)
        self.refresh()
        iid = self._iid(device)
        self.tree.selection_set(iid)
        self.tree.see(iid)

    def _delete_device(self):
        selection = self.tree.selection()
        if not selection:
            return
        device = self._find_device(selection[0])
        if device is None:
            return
        self.app.project.devices.remove(device)
        self.current_device = None
        self.refresh()
