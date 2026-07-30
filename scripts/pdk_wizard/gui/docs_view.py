"""Docs tab: browse every Markdown file in the repo, with a View/Edit
toggle so a contributor can fix a doc without leaving the wizard.

Also doubles as the delivery mechanism for the Help menu: "PDK Wizard
Guide" just opens scripts/pdk_wizard/README.md here (see app.py), so
there is only one Markdown-viewing implementation to maintain.
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from ..project_io import REPO_ROOT

_IGNORED_PARTS = {"__pycache__"}


class DocsView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.editing = False
        self.current_path: Path | None = None
        self._paths: list[Path] = []

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_list_pane()
        self._build_editor_pane()
        self.refresh()

    def _build_list_pane(self):
        left = ttk.Frame(self)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        left.rowconfigure(1, weight=1)
        ttk.Label(left, text="Markdown files").grid(row=0, column=0, sticky="w")

        self.listbox = tk.Listbox(left, width=44, exportselection=False)
        self.listbox.grid(row=1, column=0, sticky="nsew")
        self.listbox.bind("<<ListboxSelect>>", self._on_select)
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        scroll.grid(row=1, column=1, sticky="ns")

    def _build_editor_pane(self):
        right = ttk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(right)
        toolbar.grid(row=0, column=0, sticky="ew")
        self.path_label = ttk.Label(
            toolbar, text="(no file selected)", font=("TkDefaultFont", 10, "bold")
        )
        self.path_label.pack(side="left")
        self.edit_button = ttk.Button(toolbar, text="Edit", command=self._start_edit, state="disabled")
        self.edit_button.pack(side="right")
        self.cancel_button = ttk.Button(
            toolbar, text="Cancel", command=self._cancel_edit, state="disabled"
        )
        self.cancel_button.pack(side="right", padx=(0, 6))
        self.save_button = ttk.Button(toolbar, text="Save", command=self._save, state="disabled")
        self.save_button.pack(side="right", padx=(0, 6))

        self.text = tk.Text(right, wrap="word", state="disabled")
        self.text.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        text_scroll = ttk.Scrollbar(right, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=text_scroll.set)
        text_scroll.grid(row=1, column=1, sticky="ns", pady=(6, 0))

    # -- file list ---------------------------------------------------

    def refresh(self):
        self._paths = sorted(
            p for p in REPO_ROOT.rglob("*.md") if not _IGNORED_PARTS & set(p.parts)
        )
        selected_path = self.current_path
        self.listbox.delete(0, tk.END)
        for path in self._paths:
            self.listbox.insert(tk.END, str(path.relative_to(REPO_ROOT)))
        if selected_path in self._paths:
            index = self._paths.index(selected_path)
            self.listbox.selection_set(index)
            self.listbox.see(index)

    def open_file(self, path: Path):
        """Select and load a specific file; used by the Help menu."""
        if path not in self._paths:
            self.refresh()
        if path not in self._paths:
            return
        if self.editing and not self._confirm_discard():
            return
        index = self._paths.index(path)
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(index)
        self.listbox.see(index)
        self._load(path)

    def _on_select(self, _event=None):
        selection = self.listbox.curselection()
        if not selection:
            return
        path = self._paths[selection[0]]
        if path == self.current_path:
            return
        if self.editing and not self._confirm_discard():
            self._reselect_current()
            return
        self._load(path)

    def _reselect_current(self):
        if self.current_path in self._paths:
            index = self._paths.index(self.current_path)
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(index)

    # -- view / edit / save ---------------------------------------------

    def _load(self, path: Path):
        self.current_path = path
        self.editing = False
        self.path_label["text"] = str(path.relative_to(REPO_ROOT))
        self.text.configure(state="normal")
        self.text.delete("1.0", tk.END)
        self.text.insert("1.0", path.read_text(encoding="utf-8"))
        self.text.configure(state="disabled")
        self.edit_button["state"] = "normal"
        self.save_button["state"] = "disabled"
        self.cancel_button["state"] = "disabled"

    def _start_edit(self):
        if self.current_path is None:
            return
        self.editing = True
        self.text.configure(state="normal")
        self.text.focus_set()
        self.edit_button["state"] = "disabled"
        self.save_button["state"] = "normal"
        self.cancel_button["state"] = "normal"

    def _cancel_edit(self):
        if self.current_path is not None:
            self._load(self.current_path)

    def _save(self):
        if self.current_path is None:
            return
        content = self.text.get("1.0", "end-1c")
        self.current_path.write_text(content, encoding="utf-8")
        self._load(self.current_path)

    def _confirm_discard(self) -> bool:
        return messagebox.askyesno(
            "Discard changes?", "You have unsaved edits to this file. Discard them?"
        )
