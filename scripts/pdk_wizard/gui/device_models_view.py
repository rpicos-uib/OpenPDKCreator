"""Device Models tab: the selector assigning an extracted (or virtual,
model-only) device to a named compact model. Deliberately simple -- this
tab does not know about parameters or equations at all. Those live in
the model's own real, hand-authored SPICE/Verilog-A text files: its
equations under models/<model>.{spice,va} (Models tab) and its
per-corner parameter values under models/<corner>/<model>.{spice,va}
(Parameter Cards tab); this tab only records which named model a device
uses.

A device's physical layer stack (Devices tab, rules_db/devices.yaml) is
completely independent of this choice -- assigning a different model to
a device never requires a new layer. See
docs/ADR/0004-compact-model-parameter-linkage.md.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..models import DeviceModel
from ..project_io import discover_model_names

STATUSES = ("placeholder", "confirmed")


class DeviceModelsView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.current_binding: DeviceModel | None = None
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
        ttk.Button(button_row, text="New Binding", command=self._new_binding).pack(side="left")
        ttk.Button(button_row, text="Delete", command=self._delete_binding).pack(side="left", padx=(6, 0))

        columns = ("device_id", "model", "status")
        self.tree = ttk.Treeview(left, columns=columns, show="headings", selectmode="browse")
        for col, width in zip(columns, (140, 140, 90)):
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

        self.vars: dict[str, tk.StringVar] = {}
        row = 0

        def add_entry(field, label):
            nonlocal row
            ttk.Label(right, text=label).grid(row=row, column=0, sticky="w", pady=2)
            var = tk.StringVar()
            var.trace_add("write", self._on_field_changed)
            ttk.Entry(right, textvariable=var).grid(row=row, column=1, sticky="ew", pady=2)
            self.vars[field] = var
            row += 1

        def add_combo(field, label, values, editable=False):
            nonlocal row
            ttk.Label(right, text=label).grid(row=row, column=0, sticky="w", pady=2)
            var = tk.StringVar()
            combo = ttk.Combobox(
                right, textvariable=var, values=values, state="normal" if editable else "readonly"
            )
            combo.grid(row=row, column=1, sticky="ew", pady=2)
            combo.bind("<<ComboboxSelected>>", self._on_field_changed)
            var.trace_add("write", self._on_field_changed)
            self.vars[field] = var
            row += 1
            return combo

        add_combo("device_id", "Device ID", [d.device_id for d in self.app.project.devices], editable=True)
        ttk.Label(
            right, text="(Devices tab entries, or a virtual/model-only identifier -- e.g. a selector)",
            foreground="#555555", font=("TkDefaultFont", 8),
        ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(0, 6))
        row += 1

        self.model_combo = add_combo("model", "Model", discover_model_names(), editable=True)
        ttk.Label(
            right, text="(a models/<model>.spice definition basename -- see the Models tab; "
            "type a new name to create one there)",
            foreground="#555555", font=("TkDefaultFont", 8), wraplength=360,
        ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(0, 6))
        row += 1

        add_entry("source_provenance", "Source / provenance")
        add_entry("why", "Why (rationale)")
        add_combo("status", "Status", STATUSES)

    # -- data plumbing ---------------------------------------------------

    @staticmethod
    def _iid(binding: DeviceModel) -> str:
        return str(id(binding))

    def _row_values(self, binding: DeviceModel) -> tuple:
        return (binding.device_id, binding.model, binding.status)

    def refresh(self):
        self.model_combo["values"] = discover_model_names()

        selected = self.tree.selection()
        selected_iid = selected[0] if selected else None
        for row in self.tree.get_children():
            self.tree.delete(row)
        self._binding_by_iid = {}
        for binding in self.app.project.device_models:
            iid = self._iid(binding)
            self._binding_by_iid[iid] = binding
            self.tree.insert("", "end", iid=iid, values=self._row_values(binding))
        if selected_iid and self.tree.exists(selected_iid):
            self.tree.selection_set(selected_iid)
        elif self.app.project.device_models:
            self.tree.selection_set(self._iid(self.app.project.device_models[0]))

    def _find_binding(self, iid: str) -> DeviceModel | None:
        return self._binding_by_iid.get(iid)

    def select_device(self, device_id: str) -> bool:
        """Used by the By Element tab to jump here with a specific
        device's binding already selected."""

        for iid, binding in self._binding_by_iid.items():
            if binding.device_id == device_id:
                self.tree.selection_set(iid)
                self.tree.see(iid)
                self._on_select()
                return True
        return False

    def _on_select(self, _event=None):
        self._commit_form_to_device_model()
        selection = self.tree.selection()
        if not selection:
            self.current_binding = None
            return
        binding = self._find_binding(selection[0])
        self._load_binding_into_form(binding)

    def _load_binding_into_form(self, binding: DeviceModel | None):
        self._suspend_trace = True
        self.current_binding = binding
        if binding is None:
            for var in self.vars.values():
                var.set("")
        else:
            self.vars["device_id"].set(binding.device_id)
            self.vars["model"].set(binding.model)
            self.vars["source_provenance"].set(binding.source_provenance)
            self.vars["why"].set(binding.why)
            self.vars["status"].set(binding.status)
        self._suspend_trace = False

    def _commit_form_to_device_model(self):
        binding = self.current_binding
        if binding is None:
            return
        binding.device_id = self.vars["device_id"].get().strip() or binding.device_id
        binding.model = self.vars["model"].get().strip()
        binding.source_provenance = self.vars["source_provenance"].get()
        binding.why = self.vars["why"].get()
        binding.status = self.vars["status"].get() or "placeholder"

    def _on_field_changed(self, *_args):
        if self._suspend_trace:
            return
        self._commit_form_to_device_model()
        if self.current_binding is not None:
            iid = self._iid(self.current_binding)
            if self.tree.exists(iid):
                self.tree.item(iid, values=self._row_values(self.current_binding))

    # -- add/remove ---------------------------------------------------

    def _new_binding(self):
        self._commit_form_to_device_model()
        binding = DeviceModel(device_id="NEW_DEVICE")
        self.app.project.device_models.append(binding)
        self.refresh()
        iid = self._iid(binding)
        self.tree.selection_set(iid)
        self.tree.see(iid)

    def _delete_binding(self):
        selection = self.tree.selection()
        if not selection:
            return
        binding = self._find_binding(selection[0])
        if binding is None:
            return
        self.app.project.device_models.remove(binding)
        self.current_binding = None
        self.refresh()
