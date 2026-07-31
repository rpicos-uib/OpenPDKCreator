"""By Element tab: an alternate, per-device navigation mode. The other
tabs are organized by *domain* (one tab per rule type, showing every
device at once); this tab is organized by *element* (one device at a
time, showing everything relevant to it across every domain).

This is a read-only aggregation/navigation layer only -- it does not
introduce a new data model or merge any of the underlying domains
(Devices, Device Models, Models, Parameter Cards, Extracted, Design
Rules, Extraction Rules stay exactly as separate as ADR-0002 through
ADR-0006 established). Each section is a summary card with a button
that jumps to the real editing tab, pre-selecting the relevant item
there via that tab's own ``select_device``/``select_model`` method.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import symbol_format
from ..models import CORNERS
from ..project_io import MODELS_DIR, REPO_ROOT
from ..schema import CORNER_LABELS, DEVICE_EXTRACTION_TYPES
from .scrollable import ScrollableFrame

CELLS_DIR = REPO_ROOT / "cells"


class ElementView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.current_device_id: str | None = None

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_list_pane()
        self._build_detail_pane()
        self.refresh()

    # -- list pane ---------------------------------------------------

    def _build_list_pane(self):
        left = ttk.Frame(self)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        left.rowconfigure(1, weight=1)

        button_row = ttk.Frame(left)
        button_row.grid(row=0, column=0, sticky="ew")
        ttk.Label(button_row, text="Elements").pack(side="left")
        ttk.Button(button_row, text="Refresh", command=self.refresh).pack(side="right")

        self.listbox = tk.Listbox(left, width=22, exportselection=False)
        self.listbox.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        self.listbox.bind("<<ListboxSelect>>", self._on_select_device)
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        scroll.grid(row=1, column=1, sticky="ns", pady=(6, 0))

    # -- detail pane -----------------------------------------------------

    def _build_detail_pane(self):
        outer = ttk.Frame(self)
        outer.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)

        scrollable = ScrollableFrame(outer)
        scrollable.grid(row=0, column=0, sticky="nsew")
        self.detail = scrollable.body
        self.detail.columnconfigure(0, weight=1)

    # -- device list ---------------------------------------------------

    def _device_ids(self) -> list[str]:
        return [d.device_id for d in self.app.project.devices]

    def refresh(self):
        selected = self.current_device_id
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
            self.current_device_id = names[0]
        else:
            self.current_device_id = None
        self._rebuild_detail()

    def _on_select_device(self, _event=None):
        selection = self.listbox.curselection()
        if not selection:
            return
        self.current_device_id = self.listbox.get(selection[0])
        self._rebuild_detail()

    # -- jump helper ---------------------------------------------------

    def _jump(self, tab_name: str, method_name: str | None = None, arg: str | None = None):
        self.app.show_tab(tab_name)
        view = self.app.views.get(tab_name)
        if view is None:
            return
        # Notebook's <<NotebookTabChanged>> (which normally triggers the
        # target view's own refresh()) is queued by Tk, not synchronous --
        # refresh explicitly first so select_device/select_model below
        # never operates on a stale list.
        if hasattr(view, "refresh"):
            view.refresh()
        if method_name is not None:
            method = getattr(view, method_name, None)
            if method is not None:
                method(arg)

    # -- detail cards ---------------------------------------------------

    def _add_card(self, row: int, title: str, lines: list[str], button_text: str | None = None, button_command=None) -> int:
        card = ttk.LabelFrame(self.detail, text=title)
        card.grid(row=row, column=0, sticky="ew", padx=4, pady=(0, 8))
        card.columnconfigure(0, weight=1)
        for i, line in enumerate(lines):
            ttk.Label(card, text=line, wraplength=480, justify="left").grid(
                row=i, column=0, sticky="w", padx=8, pady=(6 if i == 0 else 0, 2)
            )
        if not lines:
            ttk.Label(card, text="(none)", foreground="#777777").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        if button_text:
            ttk.Button(card, text=button_text, command=button_command).grid(
                row=max(len(lines), 1), column=0, sticky="e", padx=8, pady=(4, 8)
            )
        return row + 1

    def _rebuild_detail(self):
        for child in self.detail.winfo_children():
            child.destroy()

        device_id = self.current_device_id
        if device_id is None:
            ttk.Label(self.detail, text="(no element selected)").grid(row=0, column=0, sticky="w", padx=8, pady=8)
            return

        project = self.app.project
        device = project.device_by_id(device_id)
        row = 0

        ttk.Label(self.detail, text=device_id, font=("TkDefaultFont", 13, "bold")).grid(
            row=row, column=0, sticky="w", padx=4, pady=(0, 8)
        )
        row += 1

        # -- Device (LVS recognition) --
        if device is not None:
            spec = DEVICE_EXTRACTION_TYPES.get(device.extraction_type)
            lines = [f"Extraction type: {spec.label if spec else device.extraction_type}", f"Status: {device.status}"]
            if device.extraction_type == "native":
                lines.append(f"Stack layers: {' + '.join(device.stack_layers) or '(none)'}")
                lines.append(
                    "Terminals: " + (", ".join(f"{r}={l}" for r, l in device.terminals.items()) or "(none)")
                )
            else:
                lines.append(f"Composed of: {', '.join(device.composed_of) or '(none)'}")
            row = self._add_card(
                row, "Device (LVS recognition)", lines,
                "Edit in Devices tab", lambda: self._jump("Devices", "select_device", device_id),
            )

        # -- Symbol view --
        symbol_path = CELLS_DIR / device_id / "symbol" / f"{device_id.lower()}.sym"
        pin_count = None
        if symbol_path.exists():
            pin_count = len(symbol_format.parse(symbol_path.read_text(encoding="utf-8")).pins)
        lines = [
            f"File: cells/{device_id}/symbol/{device_id.lower()}.sym",
            "Exists: " + (f"yes, {pin_count} pin(s)" if pin_count is not None else "not yet created"),
        ]
        row = self._add_card(
            row, "Symbol view", lines,
            "Edit in Symbol tab", lambda: self._jump("Symbol", "select_device", device_id),
        )

        # -- Extracted view (native only) --
        if device is not None and device.extraction_type == "native":
            path = CELLS_DIR / device_id / "extracted" / f"{device_id.lower()}.tcl"
            lines = [
                f"File: cells/{device_id}/extracted/{device_id.lower()}.tcl",
                "Exists: " + ("yes" if path.exists() else "not yet created"),
            ]
            row = self._add_card(
                row, "Extracted view", lines,
                "Edit in Extracted tab", lambda: self._jump("Extracted", "select_device", device_id),
            )

        # -- Device Model binding --
        binding = project.device_model_for(device_id)
        if binding is not None:
            lines = [f"Model: {binding.model or '(not set)'}", f"Status: {binding.status}"]
        else:
            lines = ["(no model assigned)"]
        row = self._add_card(
            row, "Compact-model binding", lines,
            "Edit in Device Models tab", lambda: self._jump("Device Models", "select_device", device_id),
        )

        # -- Model definition + Parameter cards (only if bound) --
        model_name = binding.model if binding else ""
        if model_name:
            spice_exists = (MODELS_DIR / f"{model_name}.spice").exists()
            va_exists = (MODELS_DIR / f"{model_name}.va").exists()
            lines = [
                f"Model name: {model_name}",
                f"Definition files: spice {'✓' if spice_exists else '✗'}, "
                f"veriloga {'✓' if va_exists else '✗'}",
            ]
            row = self._add_card(
                row, "Model definition (equations)", lines,
                "Edit in Models tab", lambda: self._jump("Models", "select_model", model_name),
            )

            corners_present = [
                corner for corner in CORNERS
                if (MODELS_DIR / corner / f"{model_name}.spice").exists()
                or (MODELS_DIR / corner / f"{model_name}.va").exists()
            ]
            labels = [CORNER_LABELS[c] for c in corners_present]
            lines = [f"Corners with cards: {', '.join(labels) or '(none yet)'}"]
            row = self._add_card(
                row, "Parameter cards (values only)", lines,
                "Edit in Parameter Cards tab", lambda: self._jump("Parameter Cards", "select_model", model_name),
            )

        # -- Design rules referencing this device's layers --
        stack = set(device.stack_layers) if device is not None else set()
        matching_rules = [r for r in project.design_rules if stack & set(r.layers)]
        lines = [f"{r.rule_id}: {r.description}" for r in matching_rules]
        row = self._add_card(
            row, "Design rules referencing this device's layers", lines,
            "Go to Design Rules tab", lambda: self._jump("Design Rules"),
        )

        # -- Extraction (PEX) parameters referencing this device --
        def _mentions_device(text: str) -> bool:
            return device_id in text or any(layer in text for layer in stack)

        matching_params = [p for p in project.extraction_parameters if _mentions_device(p.layer_or_interface)]
        lines = [f"{p.param_id}: {p.layer_or_interface}" for p in matching_params]
        self._add_card(
            row, "Extraction (PEX) parameters referencing this device", lines,
            "Go to Extraction Rules tab", lambda: self._jump("Extraction Rules"),
        )
