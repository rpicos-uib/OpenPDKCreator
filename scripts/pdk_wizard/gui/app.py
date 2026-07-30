"""PDK Wizard main window: tab navigation plus the Save/Load menu.

Save is a single atomic action (project_io.save_program_format +
exporters.export_all) so the program-format rules_db/ files and the
final-format artifacts consumed by Magic/KLayout/Netgen can never drift
apart -- see docs/ADR/0002-rule-database-and-pdk-wizard.md.
"""

from __future__ import annotations

import time
import tkinter as tk
from tkinter import messagebox, ttk

from .. import exporters, project_io
from .docs_view import DocsView
from .extraction_view import ExtractionView
from .layers_view import LayersView
from .overview_view import OverviewView
from .rules_view import RulesView

# Each editing view exposes exactly one of these "commit the form into the
# model" methods; save() calls whichever one a view has before writing.
_COMMIT_METHOD_NAMES = ("_commit_form_to_layer", "_commit_form_to_rule", "_commit_form_to_param")

WINDOW_TITLE = "OpenMemPDK Wizard"
WIZARD_README = project_io.REPO_ROOT / "scripts" / "pdk_wizard" / "README.md"
ABOUT_TEXT = (
    "OpenMemPDK Wizard\n\n"
    "A GUI editor for rules_db/, the authoritative source of truth for "
    "OpenMemPDK's layers, design rules, and extraction (PEX) parameters.\n\n"
    "Saving writes rules_db/*.yaml and regenerates every downstream file "
    "derived from it (openmempdk.lyp, the KLayout layer map, the "
    "foundry-handoff CSVs, drc/rules.lydrc, and pex/rules.tcl) in one "
    "action.\n\n"
    "See docs/ADR/0002-rule-database-and-pdk-wizard.md for the "
    "architecture, and Help > PDK Wizard Guide for usage."
)


class WizardApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(WINDOW_TITLE)
        self.root.geometry("1100x650")
        self.project = project_io.load_project()

        self._build_menu()

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True)

        self.views: dict[str, ttk.Frame] = {}
        self._add_tab("Overview", OverviewView(self.notebook, self))
        self._add_tab("Layers", LayersView(self.notebook, self))
        self._add_tab("Design Rules", RulesView(self.notebook, self))
        self._add_tab("Extraction Rules", ExtractionView(self.notebook, self))
        self._add_tab("Docs", DocsView(self.notebook, self))
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self.status = tk.StringVar(value=self._status_text())
        ttk.Label(root, textvariable=self.status, anchor="w", relief="sunken").pack(
            fill="x", side="bottom"
        )

        self.root.bind("<Control-s>", lambda _event: self.save())

    def _add_tab(self, name: str, view: ttk.Frame):
        self.views[name] = view
        self.notebook.add(view, text=name)

    def _build_menu(self):
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=False)
        file_menu.add_command(label="Save (rules_db/ + generated files)", command=self.save, accelerator="Ctrl+S")
        file_menu.add_command(label="Reload from disk", command=self.reload)
        file_menu.add_separator()
        file_menu.add_command(label="Quit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=False)
        help_menu.add_command(label="PDK Wizard Guide", command=self.show_help)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menubar)

    def _on_tab_changed(self, _event=None):
        current = self.notebook.select()
        if not current:
            return
        for name, view in self.views.items():
            if str(view) == current and hasattr(view, "refresh"):
                view.refresh()

    def show_tab(self, name: str):
        view = self.views.get(name)
        if view is not None:
            self.notebook.select(view)

    def show_help(self):
        self.show_tab("Docs")
        self.views["Docs"].open_file(WIZARD_README)

    def show_about(self):
        messagebox.showinfo("About OpenMemPDK Wizard", ABOUT_TEXT)

    def layer_colors(self) -> dict[str, tuple[str, str]]:
        return {layer.name: (layer.frame_color, layer.fill_color) for layer in self.project.layers}

    def _status_text(self) -> str:
        return (
            f"{len(self.project.layers)} layers, "
            f"{len(self.project.design_rules)} design rules, "
            f"{len(self.project.extraction_parameters)} extraction parameters loaded from rules_db/"
        )

    def save(self):
        for view in self.views.values():
            for method_name in _COMMIT_METHOD_NAMES:
                commit = getattr(view, method_name, None)
                if commit:
                    commit()
                    break
        project_io.save_program_format(self.project)
        written = exporters.export_all(self.project)
        self.status.set(
            f"Saved rules_db/ and regenerated {len(written)} files at {time.strftime('%H:%M:%S')}"
        )
        for view in self.views.values():
            if hasattr(view, "refresh"):
                view.refresh()

    def reload(self):
        if not messagebox.askyesno(
            "Reload from disk", "Discard unsaved changes and reload rules_db/ from disk?"
        ):
            return
        self.project = project_io.load_project()
        for view in self.views.values():
            if hasattr(view, "refresh"):
                view.refresh()
        self.status.set(self._status_text())


def main():
    root = tk.Tk()
    WizardApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
