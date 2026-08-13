"""Overview tab: one place to see every part of the PDK and how much of
it is still a placeholder.

Layers, Design Rules, Extraction Rules, Devices, and Device Models are
editable here (double-click a section jumps to its tab; double-clicking
a listed .md file opens it in the Docs tab); everything else is a
read-only summary of where TODO / FILL_THE_CORRECT_VALUE markers
remain, from ``completeness.py``. Compact models (the Models and
Parameter Cards tabs) and LVS extraction procedures (the LVS Extraction
tab) are real hand-authored text files, not a rules_db/ record with a
placeholder/confirmed status, so they are not summarized here (though
their own TODO markers still surface in the generic repo scan).
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import completeness
from ..project_io import REPO_ROOT

EDITABLE_TAB_TARGETS = {
    "Layers": "Layers",
    "Design Rules": "Design Rules",
    "Extraction Rules": "Extraction Rules",
    "Devices": "Devices",
    "Device Models": "Device Models",
}


class OverviewView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        ttk.Label(
            header, text="What still needs data, across the whole PDK", font=("TkDefaultFont", 11, "bold")
        ).pack(side="left")
        ttk.Button(header, text="Refresh", command=self.refresh).pack(side="right")

        columns = ("section", "kind", "total", "placeholder", "done")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")
        headings = {
            "section": "Section",
            "kind": "Kind",
            "total": "Items",
            "placeholder": "Still placeholder",
            "done": "% done",
        }
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=140 if col == "section" else 100, anchor="w")
        self.tree.grid(row=1, column=0, sticky="nsew", padx=8, pady=4)
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        ttk.Label(self, text="Files with open markers in the selected section:").grid(
            row=2, column=0, sticky="w", padx=8
        )
        self.file_list = tk.Listbox(self, height=8)
        self.file_list.grid(row=3, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.file_list.bind("<Double-1>", self._on_file_double_click)
        self.rowconfigure(3, weight=1)

        self._summaries_by_iid: dict[str, completeness.SectionSummary] = {}
        self.refresh()

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        self._summaries_by_iid = {}
        for i, summary in enumerate(completeness.overview(self.app.project, root=self.app.paths.scan_root)):
            iid = str(i)
            self._summaries_by_iid[iid] = summary
            kind = "editable here" if summary.editable else "info only"
            done_pct = f"{summary.fraction_done * 100:.0f}%"
            self.tree.insert(
                "", "end", iid=iid,
                values=(summary.label, kind, summary.total, summary.placeholder, done_pct),
            )
        self.file_list.delete(0, tk.END)

    def _on_select(self, _event=None):
        selection = self.tree.selection()
        self.file_list.delete(0, tk.END)
        if not selection:
            return
        summary = self._summaries_by_iid.get(selection[0])
        if summary is None:
            return
        if summary.editable:
            self.file_list.insert(tk.END, f"(edited directly in the {summary.label} tab)")
            return
        for path in summary.files:
            self.file_list.insert(tk.END, str(path))
        if not summary.files:
            self.file_list.insert(tk.END, "(no open TODO / FILL_THE_CORRECT_VALUE markers found)")

    def _on_double_click(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        summary = self._summaries_by_iid.get(selection[0])
        if summary is not None and summary.editable and summary.label in EDITABLE_TAB_TARGETS:
            self.app.show_tab(EDITABLE_TAB_TARGETS[summary.label])

    def _on_file_double_click(self, _event=None):
        selection = self.file_list.curselection()
        if not selection:
            return
        relative = self.file_list.get(selection[0])
        if not relative.endswith(".md"):
            return
        path = REPO_ROOT / relative
        if not path.is_file():
            return
        self.app.show_tab("Docs")
        self.app.views["Docs"].open_file(path)
