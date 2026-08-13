"""Import PDK dialog: a real, one-step form collecting the inputs
``scripts/import_open_pdks.py`` needs (external PDK root, project name,
optional ``libs.ref`` family, dry-run), then calling it in-process --
the same "logic lives outside gui/, the tab is just presentation" shape
every other tab follows. See
docs/ADR/0017-multi-project-support-and-open-pdks-import.md.

Opened from the Toolchain tab's "Import PDK..." button
(``gui/tools_view.py``), the same footing "Package as open_pdks..."
already uses: no external tool or process involved, called in-process
after an explicit confirmation dialog naming exactly what will happen.
Unlike Package (which always regenerates the same, fixed
``libs.ref/openmempdk_pr/`` target from this repository's own real
content), Import needs real user input -- an external directory picked
by the user, and a project name -- so it gets its own small dialog
rather than a single toolbar button.
"""

from __future__ import annotations

import contextlib
import io
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import import_open_pdks


class ImportPdkDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Import PDK")
        self.transient(parent)
        self.grab_set()

        self.pdk_root_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.family_var = tk.StringVar()
        self.dry_run_var = tk.BooleanVar(value=True)

        self._build()

    # -- layout ---------------------------------------------------

    def _build(self):
        pad = {"padx": 8, "pady": 4}
        form = ttk.Frame(self)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="External PDK root:").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(form, textvariable=self.pdk_root_var, width=50).grid(row=0, column=1, sticky="ew", **pad)
        ttk.Button(form, text="Browse...", command=self._browse).grid(row=0, column=2, **pad)

        ttk.Label(form, text="Project name:").grid(row=1, column=0, sticky="w", **pad)
        ttk.Entry(form, textvariable=self.name_var, width=30).grid(row=1, column=1, sticky="w", **pad)
        ttk.Label(form, text="lands in projects/<name>/", foreground="#666").grid(
            row=1, column=2, sticky="w", **pad
        )

        ttk.Label(form, text="libs.ref family (optional):").grid(row=2, column=0, sticky="w", **pad)
        ttk.Entry(form, textvariable=self.family_var, width=30).grid(row=2, column=1, sticky="w", **pad)
        ttk.Label(form, text="e.g. sg13g2_pr -- omit to skip device-view linking", foreground="#666").grid(
            row=2, column=2, sticky="w", **pad
        )

        ttk.Checkbutton(
            form, text="Dry run (preview only, writes nothing)", variable=self.dry_run_var,
        ).grid(row=3, column=0, columnspan=2, sticky="w", **pad)

        button_row = ttk.Frame(form)
        button_row.grid(row=4, column=0, columnspan=3, sticky="e", **pad)
        ttk.Button(button_row, text="Close", command=self.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(button_row, text="Import", command=self._confirm_and_run).pack(side="right")

        output_frame = ttk.LabelFrame(self, text="Result")
        output_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        output_frame.columnconfigure(0, weight=1)
        output_frame.rowconfigure(0, weight=1)
        self.output = tk.Text(output_frame, height=14, width=90, state="disabled", font=("Courier", 9))
        self.output.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        scroll = ttk.Scrollbar(output_frame, orient="vertical", command=self.output.yview)
        self.output.configure(yscrollcommand=scroll.set)
        scroll.grid(row=0, column=1, sticky="ns")

    def _browse(self):
        chosen = filedialog.askdirectory(title="Select the external open_pdks-format PDK root")
        if chosen:
            self.pdk_root_var.set(chosen)
            if not self.name_var.get():
                self.name_var.set(Path(chosen).name)

    # -- action ---------------------------------------------------

    def _confirm_and_run(self):
        pdk_root_text = self.pdk_root_var.get().strip()
        name = self.name_var.get().strip()
        family = self.family_var.get().strip() or None
        dry_run = self.dry_run_var.get()

        if not pdk_root_text:
            messagebox.showerror("Import PDK", "Choose the external PDK root directory first.")
            return
        pdk_root = Path(pdk_root_text)
        if not pdk_root.is_dir():
            messagebox.showerror("Import PDK", f"Not a directory: {pdk_root}")
            return
        if not name:
            messagebox.showerror("Import PDK", "Enter a project name.")
            return
        if name == "openmempdk":
            messagebox.showerror(
                "Import PDK",
                "Can't import into the default 'openmempdk' project name -- pick a different name.",
            )
            return

        detail = (
            f"{'Preview' if dry_run else 'Really import'} \"{pdk_root}\" into "
            f"projects/{name}/"
            + (f" (family: {family})." if family else " (no --family given -- device-view linking skipped).")
            + "\n\nReal layers are imported from its .lyp; real technology files are "
              "linked in verbatim, never parsed; design rules are best-effort "
              "extracted and always left as placeholders for a human to verify."
        )
        if not dry_run:
            detail += f"\n\nThis writes real files under projects/{name}/."
        detail += "\n\nProceed?"

        if not messagebox.askyesno("Import PDK?", detail):
            return

        try:
            summary = import_open_pdks.run_import(pdk_root, name, family, dry_run)
        except Exception as exc:  # noqa: BLE001 -- surface any real failure, don't swallow it
            messagebox.showerror("Import failed", str(exc))
            return

        self._show_summary(name, summary, dry_run)

    def _show_summary(self, name: str, summary: import_open_pdks.ImportSummary, dry_run: bool):
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            import_open_pdks.print_summary(name, summary, dry_run)
        text = captured.getvalue()
        if not dry_run:
            text += (
                f"\nRestart the wizard with 'python3 wizard.py --project {name}' to "
                "open this project -- switching projects within one running session "
                "isn't supported yet."
            )

        self.output.configure(state="normal")
        self.output.delete("1.0", tk.END)
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")
