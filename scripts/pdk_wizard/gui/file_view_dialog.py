"""Generic helpers for a cell's free-standing views (`layout/`, `spice/`,
`veriloga/`, `verilog/`, `liberty/`, `tests/`) -- the views that, unlike
`Symbol`/`Extracted`/`Devices`/etc., have no dedicated editing tab at
all, because none of them is wizard-managed (see
docs/ADR/0004-compact-model-parameter-linkage.md and
docs/ADR/0005-lvs-extraction-procedures-are-hand-authored.md: a
device's real, hand-authored text is never generated from a schema).

Two things every such view needs, factored out so the By Element tab
doesn't have to duplicate them per view type:

- ``edit_file_dialog``: a small, direct text editor over one real file
  -- the same shape as ``ExtractedView``'s editor pane, just as a
  standalone ``Toplevel`` instead of a full tab, since there are five
  of these view types and a dedicated tab each would be mostly
  identical boilerplate.
- ``load_file_into``: browse for an existing, tool-readable file and
  copy it to the correct point in a device's directory structure --
  the mechanism that makes "link in a layout already drawn, or any
  other file the tools can read" a real, one-click action rather than
  a manual `cp` outside the wizard. Coherence (does the linked-in
  file's interface actually match its sibling views?) is a separate
  concern, checked by ``scripts/check_cell_coherence.py``, not by this
  dialog -- see that script's own module docstring for why the two
  are kept apart the same way generation and validation are kept apart
  elsewhere in this wizard.
"""

from __future__ import annotations

import shutil
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


def edit_file_dialog(parent: tk.Widget, path: Path, title: str, stub: str = "") -> None:
    """Open a modal text editor over *path*. Writes nothing until Save;
    *stub* is shown (not written) when the file doesn't exist yet, the
    same convention ``ExtractedView`` already uses."""

    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.geometry("700x500")
    dialog.transient(parent.winfo_toplevel())

    dialog.columnconfigure(0, weight=1)
    dialog.rowconfigure(1, weight=1)

    exists = path.exists()
    status_var = tk.StringVar(
        value=str(path) + ("" if exists else "  (not yet created -- Save to create it)")
    )
    ttk.Label(dialog, textvariable=status_var, font=("TkDefaultFont", 9, "bold")).grid(
        row=0, column=0, sticky="w", padx=8, pady=(8, 4)
    )

    text = tk.Text(dialog, wrap="none", font=("Courier", 10))
    text.grid(row=1, column=0, sticky="nsew", padx=8)
    scroll = ttk.Scrollbar(dialog, orient="vertical", command=text.yview)
    text.configure(yscrollcommand=scroll.set)
    scroll.grid(row=1, column=1, sticky="ns")

    text.insert("1.0", path.read_text(encoding="utf-8") if exists else stub)
    text.edit_modified(False)

    button_row = ttk.Frame(dialog)
    button_row.grid(row=2, column=0, sticky="e", padx=8, pady=8)

    def _save():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text.get("1.0", "end-1c"), encoding="utf-8")
        status_var.set(str(path))
        text.edit_modified(False)

    def _close():
        if text.edit_modified() and not messagebox.askyesno(
            "Discard changes?", "You have unsaved edits. Close without saving?", parent=dialog
        ):
            return
        dialog.destroy()

    ttk.Button(button_row, text="Save", command=_save).pack(side="left")
    ttk.Button(button_row, text="Close", command=_close).pack(side="left", padx=(6, 0))
    dialog.protocol("WM_DELETE_WINDOW", _close)

    dialog.grab_set()
    dialog.wait_window()


def load_file_into(parent: tk.Widget, dest_path: Path, filetypes: tuple = (("All files", "*"),)) -> bool:
    """Browse for a file and copy it to *dest_path*. Returns True iff a
    copy actually happened (the user picked a file and, if *dest_path*
    already existed, confirmed the overwrite)."""

    chosen = filedialog.askopenfilename(
        parent=parent, title=f"Load file for {dest_path.name}", filetypes=filetypes
    )
    if not chosen:
        return False
    source = Path(chosen)

    if dest_path.exists():
        if not messagebox.askyesno(
            "Overwrite existing file?",
            f"{dest_path} already exists. Replace it with\n{source}?",
            parent=parent,
        ):
            return False

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest_path)
    return True
