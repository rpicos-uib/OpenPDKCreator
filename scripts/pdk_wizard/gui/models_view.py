"""Models tab: view and edit a compact model's DEFINITION -- its
equations, in ``models/<name>.spice`` and ``models/<name>.va``. There is
no corner axis here: the equations are corner-independent by
construction. Corner-specific (and Monte-Carlo) parameter *values* are a
completely separate concern, edited in the Parameter Cards tab.

This is a thin, direct text editor (the same shape as the Docs tab's
Markdown editor): Save writes the file verbatim, nothing is generated or
validated against a schema, because a compact model's equations are
exactly whatever text is here. See
docs/ADR/0004-compact-model-parameter-linkage.md.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from ..project_io import MODELS_DIR, discover_model_names

KINDS = (("spice", "SPICE (.spice)"), ("va", "Verilog-A (.va)"))

_STUB_SPICE = (
    "* {model} compact-model definition (equations only, no corner-specific\n"
    "* values -- those live in models/<corner>/{model}.spice as parameter cards).\n"
    "* TODO: write the .subckt/.model definition and equations for this model.\n"
)
_STUB_VERILOGA = (
    '`include "constants.vams"\n'
    '`include "disciplines.vams"\n\n'
    "// {model} compact-model definition (equations only, no corner-specific\n"
    "// values -- those live in models/<corner>/{model}.va as parameter cards).\n"
    "// TODO: write the module definition and analog behavior for this model.\n"
)


class ModelsView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.current_model: str | None = None
        self.dirty = False

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_list_pane()
        self._build_editor_pane()
        self.refresh()

    # -- list pane ---------------------------------------------------

    def _build_list_pane(self):
        left = ttk.Frame(self)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        left.rowconfigure(1, weight=1)

        button_row = ttk.Frame(left)
        button_row.grid(row=0, column=0, sticky="ew")
        ttk.Button(button_row, text="New Model", command=self._new_model).pack(side="left")
        ttk.Button(button_row, text="Delete Model", command=self._delete_model).pack(side="left", padx=(6, 0))

        self.listbox = tk.Listbox(left, width=28, exportselection=False)
        self.listbox.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        self.listbox.bind("<<ListboxSelect>>", self._on_select_model)
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        scroll.grid(row=1, column=1, sticky="ns", pady=(6, 0))

    # -- editor pane -----------------------------------------------------

    def _build_editor_pane(self):
        right = ttk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(2, weight=1)

        picker_row = ttk.Frame(right)
        picker_row.grid(row=0, column=0, sticky="ew")
        ttk.Label(picker_row, text="Kind:").pack(side="left")
        self.kind_var = tk.StringVar()
        self.kind_combo = ttk.Combobox(
            picker_row, textvariable=self.kind_var, state="readonly", width=18,
            values=[label for _, label in KINDS],
        )
        self.kind_combo.pack(side="left", padx=(4, 0))
        self.kind_combo.bind("<<ComboboxSelected>>", self._on_picker_changed)

        toolbar = ttk.Frame(right)
        toolbar.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.path_label = ttk.Label(toolbar, text="(no model selected)", font=("TkDefaultFont", 9, "bold"))
        self.path_label.pack(side="left")
        self.save_button = ttk.Button(toolbar, text="Save", command=self._save, state="disabled")
        self.save_button.pack(side="right")
        self.reload_button = ttk.Button(toolbar, text="Reload", command=self._reload, state="disabled")
        self.reload_button.pack(side="right", padx=(0, 6))

        self.text = tk.Text(right, wrap="none", state="disabled", font=("Courier", 10))
        self.text.grid(row=2, column=0, sticky="nsew", pady=(6, 0))
        text_scroll = ttk.Scrollbar(right, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=text_scroll.set)
        text_scroll.grid(row=2, column=1, sticky="ns", pady=(6, 0))
        self.text.bind("<<Modified>>", self._on_text_modified)

    # -- model list ---------------------------------------------------

    def refresh(self):
        selected = self.current_model
        self.listbox.delete(0, tk.END)
        names = discover_model_names()
        for name in names:
            self.listbox.insert(tk.END, name)
        if selected in names:
            index = names.index(selected)
            self.listbox.selection_set(index)
            self.listbox.see(index)
        elif names:
            self.listbox.selection_set(0)
            self.current_model = names[0]
        else:
            self.current_model = None
        if not self.kind_var.get():
            self.kind_var.set(KINDS[0][1])
        self._load_current_file()

    def _on_select_model(self, _event=None):
        selection = self.listbox.curselection()
        if not selection:
            return
        if self.dirty and not self._confirm_discard():
            self._reselect_current()
            return
        self.current_model = self.listbox.get(selection[0])
        self._load_current_file()

    def _reselect_current(self):
        names = discover_model_names()
        if self.current_model in names:
            index = names.index(self.current_model)
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(index)

    def select_model(self, name: str) -> bool:
        """Used by the By Element tab to jump here with a specific
        model's definition already selected."""

        names = discover_model_names()
        if name not in names:
            return False
        index = names.index(name)
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(index)
        self.listbox.see(index)
        self.current_model = name
        self._load_current_file()
        return True

    def _on_picker_changed(self, _event=None):
        if self.dirty and not self._confirm_discard():
            return
        self._load_current_file()

    # -- kind resolution ---------------------------------------

    def _selected_kind(self) -> str:
        label = self.kind_var.get()
        for key, kind_label in KINDS:
            if kind_label == label:
                return key
        return KINDS[0][0]

    def _current_path(self):
        if self.current_model is None:
            return None
        kind = self._selected_kind()
        return MODELS_DIR / f"{self.current_model}.{kind}"

    # -- load / save ---------------------------------------------------

    def _load_current_file(self):
        path = self._current_path()
        self.text.configure(state="normal")
        self.text.delete("1.0", tk.END)
        if path is None:
            self.path_label["text"] = "(no model selected)"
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
        self.refresh()

    def _reload(self):
        if self.dirty and not self._confirm_discard():
            return
        self._load_current_file()

    def _confirm_discard(self) -> bool:
        return messagebox.askyesno(
            "Discard changes?", "You have unsaved edits to this model definition. Discard them?"
        )

    # -- add/remove models ---------------------------------------------

    def _new_model(self):
        name = simpledialog.askstring("New Model", "Model name (e.g. mem_stanford):", parent=self)
        if not name:
            return
        name = name.strip()
        if not name:
            return
        spice_path = MODELS_DIR / f"{name}.spice"
        va_path = MODELS_DIR / f"{name}.va"
        if spice_path.exists() or va_path.exists():
            messagebox.showerror("Model exists", f"A model named '{name}' already exists.")
            return
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        spice_path.write_text(_STUB_SPICE.format(model=name), encoding="utf-8")
        va_path.write_text(_STUB_VERILOGA.format(model=name), encoding="utf-8")
        self.current_model = name
        self.refresh()

    def _delete_model(self):
        if self.current_model is None:
            return
        name = self.current_model
        if not messagebox.askyesno(
            "Delete model",
            f"Delete the model definition for '{name}' (models/{name}.spice, models/{name}.va)?\n\n"
            "This does NOT delete its parameter cards under models/<corner>/ -- "
            "remove those separately in the Parameter Cards tab if desired.",
        ):
            return
        for kind in ("spice", "va"):
            path = MODELS_DIR / f"{name}.{kind}"
            if path.exists():
                path.unlink()
        self.current_model = None
        self.refresh()
