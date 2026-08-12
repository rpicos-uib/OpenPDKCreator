"""New Element wizard: a modal, multi-step dialog for adding a brand
new device -- the ``rules_db/devices.yaml`` entry (see
docs/ADR/0003-device-recognition-rules.md) plus its
``cells/<device_id>/<view>/`` directory scaffold (see
``../element_scaffold.py``). Launched from the By Element tab's "New
Element" button, since that tab is the wizard's per-device starting
point.

Step 1 asks the one question that shapes everything else: is this
device recognized directly from layout geometry (``native``), or is it
a schematic-level composition of other devices (``hierarchical``)? See
``models.Device``'s own docstring and
docs/ADR/0011-hierarchical-device-extraction.md for what each actually
means in practice, including why a hierarchical device's layout should
instantiate its components as real sub-cells rather than trying to
invent a native device rule for it. Step 2's form fields differ
accordingly, mirroring ``DevicesView``'s own native/hierarchical field
split.

Step 3 (optional, after creation) is the "predefined cell" case
docs/ADR/0013-predefined-cells-and-lef-abstracts.md covers: bring in
several already-existing, tool-readable files at once -- a real
`lef` black-box abstract, full `spice`/`veriloga` models, a real
`symbol` -- rather than leaving everything to fill in one view at a
time later via the By Element tab's own cards (still available and
unchanged; this step is a convenience for the common "I have real
files for this cell already" case, not a replacement for it). Each
row copies its file in immediately when browsed, using the same
``gui/file_view_dialog.load_file_into`` every other linking action in
this wizard uses; "Finish" (or closing the dialog) completes element
creation regardless of how many of these were filled in -- none of
them, including the LEF abstract, is required.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..element_scaffold import scaffold_device_directories
from ..models import Device
from ..project_io import REPO_ROOT
from . import file_view_dialog

CELLS_DIR = REPO_ROOT / "cells"


class NewElementWizard(tk.Toplevel):
    def __init__(self, parent: tk.Widget, app, on_created):
        super().__init__(parent)
        self.app = app
        self.on_created = on_created
        self.extraction_type: str | None = None

        self.title("New Element")
        self.geometry("480x440")
        self.transient(parent.winfo_toplevel())

        self.body = ttk.Frame(self)
        self.body.pack(fill="both", expand=True, padx=12, pady=12)

        self._show_step1()
        self.grab_set()

    # -- step 1: native vs hierarchical ---------------------------------

    def _show_step1(self):
        for child in self.body.winfo_children():
            child.destroy()

        ttk.Label(
            self.body,
            text="Is this element directly extracted from layout,\nor a composition of other elements?",
            font=("TkDefaultFont", 11), justify="center",
        ).pack(pady=(10, 20))

        ttk.Button(
            self.body, text="Directly extracted (native)",
            command=lambda: self._choose_type("native"),
        ).pack(fill="x", pady=4)
        ttk.Label(
            self.body,
            text="Recognized from a real layer-stack overlap in the\nlayout, e.g. MEM (M1 + MEMOX + M2).",
            foreground="#666666", justify="center",
        ).pack(pady=(0, 14))

        ttk.Button(
            self.body, text="Hierarchical (composed of other elements)",
            command=lambda: self._choose_type("hierarchical"),
        ).pack(fill="x", pady=4)
        ttk.Label(
            self.body,
            text="A schematic-level composition of other devices,\ne.g. MEM1T1R (a MEM instance plus a selector).",
            foreground="#666666", justify="center",
        ).pack(pady=(0, 14))

        ttk.Button(self.body, text="Cancel", command=self.destroy).pack(pady=(10, 0))

    def _choose_type(self, extraction_type: str):
        self.extraction_type = extraction_type
        self._show_step2()

    # -- step 2: form ---------------------------------------------------

    def _show_step2(self):
        for child in self.body.winfo_children():
            child.destroy()

        ttk.Label(
            self.body, text=f"New {self.extraction_type} element", font=("TkDefaultFont", 11, "bold")
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        self.body.columnconfigure(1, weight=1)
        row = 1

        def add_entry(label: str) -> tk.StringVar:
            nonlocal row
            ttk.Label(self.body, text=label).grid(row=row, column=0, sticky="w", pady=3)
            var = tk.StringVar()
            ttk.Entry(self.body, textvariable=var).grid(row=row, column=1, sticky="ew", pady=3)
            row += 1
            return var

        self.device_id_var = add_entry("Device ID")
        self.label_var = add_entry("Label")

        if self.extraction_type == "native":
            ordered_layers = self.app.project.sorted_layers()
            ttk.Label(self.body, text="Stack layers (Ctrl+click to select multiple)").grid(
                row=row, column=0, columnspan=2, sticky="w", pady=(3, 0)
            )
            row += 1
            listbox_row = ttk.Frame(self.body)
            listbox_row.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(2, 3))
            # EXTENDED (not MULTIPLE) is what gives Ctrl+click/Shift+click
            # additive selection in Tk -- MULTIPLE toggles one item per
            # click with no range support.
            self.stack_listbox = tk.Listbox(
                listbox_row, selectmode=tk.EXTENDED, exportselection=False,
                height=min(len(ordered_layers), 6) or 1,
            )
            for layer in ordered_layers:
                self.stack_listbox.insert(tk.END, layer.name)
            self.stack_listbox.pack(side="left", fill="x", expand=True)
            stack_scroll = ttk.Scrollbar(
                listbox_row, orient="vertical", command=self.stack_listbox.yview
            )
            self.stack_listbox.configure(yscrollcommand=stack_scroll.set)
            stack_scroll.pack(side="left", fill="y")
            row += 1
            if not ordered_layers:
                ttk.Label(
                    self.body,
                    text="(no layers defined yet -- add some on the Layers tab first)",
                    foreground="#666666",
                ).grid(row=row, column=0, columnspan=2, sticky="w")
                row += 1

            ttk.Label(self.body, text="Terminals (role=layer, comma-separated)").grid(
                row=row, column=0, sticky="w", pady=3
            )
            self.terminals_var = tk.StringVar()
            ttk.Entry(self.body, textvariable=self.terminals_var).grid(row=row, column=1, sticky="ew", pady=3)
            row += 1
            ttk.Label(self.body, text="Example: TE=M2, BE=M1", foreground="#666666").grid(
                row=row, column=0, columnspan=2, sticky="w"
            )
            row += 1
        else:
            device_ids = [d.device_id for d in self.app.project.devices]
            ttk.Label(self.body, text="Composed of (comma-separated device IDs)").grid(
                row=row, column=0, sticky="w", pady=3
            )
            self.composed_of_var = tk.StringVar()
            ttk.Entry(self.body, textvariable=self.composed_of_var).grid(row=row, column=1, sticky="ew", pady=3)
            row += 1
            ttk.Label(
                self.body, text=f"Existing elements: {', '.join(device_ids) or '(none yet)'}",
                foreground="#666666", wraplength=320, justify="left",
            ).grid(row=row, column=0, columnspan=2, sticky="w")
            row += 1

        self.error_var = tk.StringVar()
        ttk.Label(self.body, textvariable=self.error_var, foreground="#b00000", wraplength=340).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )
        row += 1

        button_row = ttk.Frame(self.body)
        button_row.grid(row=row, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(button_row, text="Back", command=self._show_step1).pack(side="left")
        ttk.Button(button_row, text="Cancel", command=self.destroy).pack(side="left", padx=(6, 0))
        ttk.Button(button_row, text="Create", command=self._create).pack(side="left", padx=(6, 0))

    # -- create -----------------------------------------------------------

    def _create(self):
        device_id = self.device_id_var.get().strip()
        if not device_id:
            self.error_var.set("Device ID is required.")
            return
        if any(d.device_id == device_id for d in self.app.project.devices):
            self.error_var.set(f"An element named '{device_id}' already exists.")
            return

        device = Device(device_id=device_id, label=self.label_var.get().strip() or device_id)
        device.extraction_type = self.extraction_type
        if self.extraction_type == "native":
            # curselection() indices come back in ascending order, and the
            # listbox was populated in sorted_layers() order, so this is
            # always the real bottom-to-top stack order regardless of the
            # order the user clicked in.
            device.stack_layers = [
                self.stack_listbox.get(i) for i in self.stack_listbox.curselection()
            ]
            terminals: dict[str, str] = {}
            for entry in self.terminals_var.get().split(","):
                if "=" in entry:
                    role, _, layer = entry.partition("=")
                    role, layer = role.strip(), layer.strip()
                    if role and layer:
                        terminals[role] = layer
            device.terminals = terminals
        else:
            device.composed_of = [s.strip() for s in self.composed_of_var.get().split(",") if s.strip()]

        self.app.project.devices.append(device)
        scaffold_device_directories(CELLS_DIR, device_id, self.extraction_type)
        self.device_id = device_id

        self._show_step3_import()

    # -- step 3: optional bulk import of predefined files -----------------

    # (view, extension, filetypes) -- deliberately a subset of every
    # scaffolded view: `extracted`/`tests`/`liberty` are either
    # native-only or naturally multi-file/less commonly pre-supplied,
    # so they stay on the By Element tab's own cards rather than
    # crowding this step. `layout` is included alongside `lef`
    # because a predefined cell sometimes does come with a real,
    # already-drawn layout, not only a black-box abstract.
    _IMPORT_ROWS = (
        ("lef", "lef", (("LEF abstract", "*.lef"), ("All files", "*"))),
        ("layout", "mag", (("Magic layout", "*.mag"), ("All files", "*"))),
        ("symbol", "sym", (("xschem symbol", "*.sym"), ("All files", "*"))),
        ("spice", "spice", (("SPICE", "*.spice"), ("All files", "*"))),
        ("veriloga", "va", (("Verilog-A", "*.va"), ("All files", "*"))),
    )

    def _show_step3_import(self):
        for child in self.body.winfo_children():
            child.destroy()

        ttk.Label(
            self.body, text=f"'{self.device_id}' created.",
            font=("TkDefaultFont", 11, "bold"),
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        ttk.Label(
            self.body,
            text="Optional: bring in already-existing files for this element now\n"
                 "(a real LEF black-box abstract, full models, a symbol -- the\n"
                 "\"predefined cell\" case, see ADR 0013). Skip anything you don't\n"
                 "have yet -- these stay available on the By Element tab too.",
            foreground="#666666", justify="left", wraplength=420,
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 12))

        self.body.columnconfigure(1, weight=1)
        row = 2
        self._import_status_vars: dict[str, tk.StringVar] = {}
        for view, ext, filetypes in self._IMPORT_ROWS:
            dest = CELLS_DIR / self.device_id / view / f"{self.device_id.lower()}.{ext}"
            status_var = tk.StringVar(value="not linked")
            self._import_status_vars[view] = status_var
            label = "LEF abstract" if view == "lef" else view.capitalize()
            ttk.Label(self.body, text=label).grid(row=row, column=0, sticky="w", pady=3)
            ttk.Label(self.body, textvariable=status_var, foreground="#666666").grid(
                row=row, column=1, sticky="w", pady=3
            )
            ttk.Button(
                self.body, text="Browse...",
                command=lambda d=dest, v=view, ft=filetypes: self._import_one(d, v, ft),
            ).grid(row=row, column=2, sticky="e", pady=3)
            row += 1

        button_row = ttk.Frame(self.body)
        button_row.grid(row=row, column=0, columnspan=3, sticky="e", pady=(16, 0))
        ttk.Button(button_row, text="Finish", command=self._finish).pack(side="left")
        self.protocol("WM_DELETE_WINDOW", self._finish)

    def _import_one(self, dest, view: str, filetypes):
        if file_view_dialog.load_file_into(self, dest, filetypes=filetypes):
            self._import_status_vars[view].set(f"linked: {dest.name}")

    def _finish(self):
        device_id = self.device_id
        self.destroy()
        self.on_created(device_id)
