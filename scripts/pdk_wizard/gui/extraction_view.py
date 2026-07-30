"""Extraction Rules tab: PEX parameters, with the same list/form/live-
diagram/save-load shape as ``rules_view.py`` -- this is the "similar
interface" for extraction rules promised in ADR 0002's Future Work,
built on the same ``schema.py`` registry pattern (``PARAMETER_TYPES``
here instead of ``CHECK_TYPES``).
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..models import ExtractionParameter
from ..schema import PARAMETER_TYPE_ORDER, PARAMETER_TYPES
from . import extraction_canvas

STATUSES = ("placeholder", "confirmed")


class ExtractionView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.current_param: ExtractionParameter | None = None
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
        ttk.Button(button_row, text="New Parameter", command=self._new_param).pack(side="left")
        ttk.Button(button_row, text="Delete", command=self._delete_param).pack(
            side="left", padx=(6, 0)
        )

        columns = ("param_id", "parameter_type", "layer_or_interface", "value", "status")
        self.tree = ttk.Treeview(left, columns=columns, show="headings", selectmode="browse")
        for col, width in zip(columns, (110, 150, 130, 90, 90)):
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
            right, width=extraction_canvas.CANVAS_W, height=extraction_canvas.CANVAS_H,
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

        def add_combo(field, label, values):
            nonlocal row
            ttk.Label(right, text=label).grid(row=row, column=0, sticky="w", pady=2)
            var = tk.StringVar()
            combo = ttk.Combobox(right, textvariable=var, values=values, state="readonly")
            combo.grid(row=row, column=1, sticky="ew", pady=2)
            combo.bind("<<ComboboxSelected>>", self._on_field_changed)
            self.vars[field] = var
            row += 1
            return combo

        add_entry("param_id", "Parameter ID")
        add_entry("layer_or_interface", "Layer / interface")

        self.parameter_type_labels = [PARAMETER_TYPES[k].label for k in PARAMETER_TYPE_ORDER]
        self.parameter_type_combo = add_combo(
            "parameter_type_label", "Parameter type", self.parameter_type_labels
        )
        self.parameter_type_combo.bind("<<ComboboxSelected>>", self._on_parameter_type_changed)

        add_entry("value", "Value")
        add_entry("units", "Units")
        add_entry("conditions", "Conditions")
        add_entry("source_provenance", "Source / provenance")
        add_entry("why", "Why (rationale)")
        add_combo("status", "Status", STATUSES)

    # -- data plumbing ---------------------------------------------------

    @staticmethod
    def _iid(param: ExtractionParameter) -> str:
        return str(id(param))

    def _row_values(self, param: ExtractionParameter) -> tuple:
        spec = PARAMETER_TYPES[param.parameter_type]
        value_text = "" if param.value is None else str(param.value)
        return (param.param_id, spec.label, param.layer_or_interface, value_text, param.status)

    def refresh(self):
        selected = self.tree.selection()
        selected_iid = selected[0] if selected else None
        for row in self.tree.get_children():
            self.tree.delete(row)
        self._param_by_iid = {}
        for param in self.app.project.extraction_parameters:
            iid = self._iid(param)
            self._param_by_iid[iid] = param
            self.tree.insert("", "end", iid=iid, values=self._row_values(param))
        if selected_iid and self.tree.exists(selected_iid):
            self.tree.selection_set(selected_iid)
        elif self.app.project.extraction_parameters:
            self.tree.selection_set(self._iid(self.app.project.extraction_parameters[0]))

    def _find_param(self, iid: str) -> ExtractionParameter | None:
        return self._param_by_iid.get(iid)

    def _on_select(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            self.current_param = None
            return
        param = self._find_param(selection[0])
        self._load_param_into_form(param)

    def _load_param_into_form(self, param: ExtractionParameter | None):
        self._suspend_trace = True
        self.current_param = param
        if param is None:
            for var in self.vars.values():
                var.set("")
        else:
            self.vars["param_id"].set(param.param_id)
            self.vars["layer_or_interface"].set(param.layer_or_interface)
            self.vars["parameter_type_label"].set(PARAMETER_TYPES[param.parameter_type].label)
            self.vars["value"].set("" if param.value is None else str(param.value))
            self.vars["units"].set(param.units)
            self.vars["conditions"].set(param.conditions)
            self.vars["source_provenance"].set(param.source_provenance)
            self.vars["why"].set(param.why)
            self.vars["status"].set(param.status)
        self._suspend_trace = False
        self._redraw_canvas()

    def _commit_form_to_param(self):
        param = self.current_param
        if param is None:
            return
        param.param_id = self.vars["param_id"].get().strip() or param.param_id
        param.layer_or_interface = self.vars["layer_or_interface"].get().strip()
        param.parameter_type = self._selected_parameter_type()
        raw_value = self.vars["value"].get().strip()
        try:
            param.value = float(raw_value) if raw_value else None
        except ValueError:
            pass
        param.units = self.vars["units"].get()
        param.conditions = self.vars["conditions"].get()
        param.source_provenance = self.vars["source_provenance"].get()
        param.why = self.vars["why"].get()
        param.status = self.vars["status"].get() or "placeholder"

    def _selected_parameter_type(self) -> str:
        label = self.vars["parameter_type_label"].get()
        for key in PARAMETER_TYPE_ORDER:
            if PARAMETER_TYPES[key].label == label:
                return key
        return self.current_param.parameter_type if self.current_param else PARAMETER_TYPE_ORDER[0]

    def _on_parameter_type_changed(self, _event=None):
        parameter_type = self._selected_parameter_type()
        spec = PARAMETER_TYPES[parameter_type]
        if not self.vars["units"].get():
            self.vars["units"].set(spec.default_units)
        self._redraw_canvas()

    def _on_field_changed(self, *_args):
        if self._suspend_trace:
            return
        self._commit_form_to_param()
        if self.current_param is not None:
            iid = self._iid(self.current_param)
            if self.tree.exists(iid):
                self.tree.item(iid, values=self._row_values(self.current_param))
        self._redraw_canvas()

    def _redraw_canvas(self):
        parameter_type = self._selected_parameter_type()
        spec = PARAMETER_TYPES.get(parameter_type)
        if spec is None:
            return
        name = self.vars["layer_or_interface"].get()
        raw_value = self.vars["value"].get().strip()
        try:
            value = float(raw_value) if raw_value else None
        except ValueError:
            value = None
        units = self.vars["units"].get()
        extraction_canvas.render(self.canvas, spec.renderer, name, self.app.layer_colors(), value, units)

    # -- add/remove ---------------------------------------------------

    def _new_param(self):
        n = len(self.app.project.extraction_parameters) + 1
        param = ExtractionParameter(
            param_id=f"NEW.PARAM.{n}",
            layer_or_interface="",
            parameter_type=PARAMETER_TYPE_ORDER[0],
        )
        self.app.project.extraction_parameters.append(param)
        self.refresh()
        iid = self._iid(param)
        self.tree.selection_set(iid)
        self.tree.see(iid)

    def _delete_param(self):
        selection = self.tree.selection()
        if not selection:
            return
        param = self._find_param(selection[0])
        if param is None:
            return
        self.app.project.extraction_parameters.remove(param)
        self.current_param = None
        self.refresh()
