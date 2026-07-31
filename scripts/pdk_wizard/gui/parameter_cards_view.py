"""Parameter Cards tab: view and edit a model's per-corner parameter
VALUES -- ``models/<corner>/<name>.spice`` and ``.va``, for corner in
tt/ff/ss/mc. These files must contain values only (e.g. SPICE ``.param``
statements, or Verilog-A `` `define `` macros for a card's own reference)
and no equations/topology -- the equations live once, corner-
independently, in the Models tab (``models/<name>.spice``/``.va``).
Monte-Carlo variability (the ``mc`` corner) is expressed as a jittered
*value* (e.g. SPICE's ``agauss()`` inline in a ``.param``), not as a
different equation, so it fits this same shape.

This is a thin, direct text editor -- Save writes the file verbatim,
nothing is generated or validated. See
docs/ADR/0004-compact-model-parameter-linkage.md.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ..models import CORNERS
from ..project_io import MODELS_DIR, discover_model_names
from ..schema import CORNER_LABELS

KINDS = (("spice", "SPICE (.spice)"), ("va", "Verilog-A (.va)"))


class ParameterCardsView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.dirty = False

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_picker_row()
        self._build_editor_pane()
        self.refresh()

    # -- pickers ---------------------------------------------------

    def _build_picker_row(self):
        row = ttk.Frame(self)
        row.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))

        ttk.Label(row, text="Model:").pack(side="left")
        self.model_var = tk.StringVar()
        self.model_combo = ttk.Combobox(
            row, textvariable=self.model_var, state="readonly", width=20, values=discover_model_names()
        )
        self.model_combo.pack(side="left", padx=(4, 12))
        self.model_combo.bind("<<ComboboxSelected>>", self._on_picker_changed)

        ttk.Label(row, text="Corner:").pack(side="left")
        self.corner_var = tk.StringVar()
        self.corner_combo = ttk.Combobox(
            row, textvariable=self.corner_var, state="readonly", width=16,
            values=[CORNER_LABELS[c] for c in CORNERS],
        )
        self.corner_combo.pack(side="left", padx=(4, 12))
        self.corner_combo.bind("<<ComboboxSelected>>", self._on_picker_changed)

        ttk.Label(row, text="Kind:").pack(side="left")
        self.kind_var = tk.StringVar()
        self.kind_combo = ttk.Combobox(
            row, textvariable=self.kind_var, state="readonly", width=18,
            values=[label for _, label in KINDS],
        )
        self.kind_combo.pack(side="left", padx=(4, 0))
        self.kind_combo.bind("<<ComboboxSelected>>", self._on_picker_changed)

    # -- editor pane -----------------------------------------------------

    def _build_editor_pane(self):
        right = ttk.Frame(self)
        right.grid(row=1, column=0, sticky="nsew", padx=8, pady=(4, 8))
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(right)
        toolbar.grid(row=0, column=0, sticky="ew")
        self.path_label = ttk.Label(toolbar, text="(no model selected)", font=("TkDefaultFont", 9, "bold"))
        self.path_label.pack(side="left")
        self.save_button = ttk.Button(toolbar, text="Save", command=self._save, state="disabled")
        self.save_button.pack(side="right")
        self.reload_button = ttk.Button(toolbar, text="Reload", command=self._reload, state="disabled")
        self.reload_button.pack(side="right", padx=(0, 6))

        self.text = tk.Text(right, wrap="none", state="disabled", font=("Courier", 10))
        self.text.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        text_scroll = ttk.Scrollbar(right, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=text_scroll.set)
        text_scroll.grid(row=1, column=1, sticky="ns", pady=(6, 0))
        self.text.bind("<<Modified>>", self._on_text_modified)

    # -- refresh / selection ---------------------------------------------

    def refresh(self):
        names = discover_model_names()
        self.model_combo["values"] = names
        if not self.model_var.get() and names:
            self.model_var.set(names[0])
        elif self.model_var.get() not in names and names:
            self.model_var.set(names[0])
        elif not names:
            self.model_var.set("")
        if not self.corner_var.get():
            self.corner_var.set(CORNER_LABELS[CORNERS[0]])
        if not self.kind_var.get():
            self.kind_var.set(KINDS[0][1])
        self._load_current_file()

    def _on_picker_changed(self, _event=None):
        if self.dirty and not self._confirm_discard():
            return
        self._load_current_file()

    def select_model(self, name: str) -> bool:
        """Used by the By Element tab to jump here with a specific
        model already selected (corner/kind pickers keep whatever they
        were last set to)."""

        names = discover_model_names()
        if name not in names:
            return False
        if self.dirty and not self._confirm_discard():
            return False
        self.model_var.set(name)
        self._load_current_file()
        return True

    # -- picker resolution ---------------------------------------------

    def _selected_corner(self) -> str:
        label = self.corner_var.get()
        for key in CORNERS:
            if CORNER_LABELS[key] == label:
                return key
        return CORNERS[0]

    def _selected_kind(self) -> str:
        label = self.kind_var.get()
        for key, kind_label in KINDS:
            if kind_label == label:
                return key
        return KINDS[0][0]

    def _current_path(self):
        model = self.model_var.get().strip()
        if not model:
            return None
        corner = self._selected_corner()
        kind = self._selected_kind()
        return MODELS_DIR / corner / f"{model}.{kind}"

    # -- load / save ---------------------------------------------------

    def _load_current_file(self):
        path = self._current_path()
        self.text.configure(state="normal")
        self.text.delete("1.0", tk.END)
        if path is None:
            self.path_label["text"] = "(no model selected -- create one in the Models tab first)"
            self.text.configure(state="disabled")
            self.save_button["state"] = "disabled"
            self.reload_button["state"] = "disabled"
            self.dirty = False
            return
        relative = path.relative_to(MODELS_DIR.parent)
        exists = path.exists()
        self.path_label["text"] = f"{relative}" + ("" if exists else "  (not yet created -- Save to create it)")
        if exists:
            self.text.insert("1.0", path.read_text(encoding="utf-8"))
        self.save_button["state"] = "normal"
        self.reload_button["state"] = "normal" if exists else "disabled"
        self.text.edit_modified(False)
        self.dirty = False

    def _on_text_modified(self, _event=None):
        if self.text.edit_modified():
            self.dirty = True
            self.text.edit_modified(False)

    def _save(self):
        path = self._current_path()
        if path is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        content = self.text.get("1.0", "end-1c")
        path.write_text(content, encoding="utf-8")
        self.dirty = False
        self.reload_button["state"] = "normal"

    def _reload(self):
        if self.dirty and not self._confirm_discard():
            return
        self._load_current_file()

    def _confirm_discard(self) -> bool:
        return messagebox.askyesno(
            "Discard changes?", "You have unsaved edits to this parameter card. Discard them?"
        )
