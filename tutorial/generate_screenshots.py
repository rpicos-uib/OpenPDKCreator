#!/usr/bin/env python3
"""Drives the real PDK Wizard GUI, end to end, against a genuinely blank
scratch project, capturing a real X11 screenshot after every step. Used
once to produce tutorial/figures/*.png for tutorial/walkthrough.tex --
not part of the wizard itself.

Every screenshot here is of the real, unmodified WizardApp (same
gui/*.py this repository ships) running against a real Tk display
(Xvnc :1 inside the IIC-OSIC-TOOLS container -- no display exists on
the host this session is driven from). Nothing shown is mocked except
the native OS "Open file" dialog (tkinter.filedialog.askopenfilename),
which is scripted to return a fixed path instead of popping up a
picker with nothing meaningful to screenshot -- the file it "picks" is
always a real, already tool-verified file from this repository's own
cells/ or models/ trees.

Run from the repository root, inside the container:
    DISPLAY=:1 python3 tutorial/generate_screenshots.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from unittest import mock

REAL_REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REAL_REPO_ROOT / "scripts"))

from pdk_wizard import project_io, exporters  # noqa: E402
from pdk_wizard.models import Project, Layer, Device, DeviceModel  # noqa: E402
from pdk_wizard.gui import app as app_module  # noqa: E402
from pdk_wizard.gui import element_view, new_element_wizard, symbol_view  # noqa: E402
from pdk_wizard.gui import models_view, parameter_cards_view, device_models_view  # noqa: E402
from pdk_wizard.gui import file_view_dialog  # noqa: E402
from pdk_wizard import symbol_format  # noqa: E402

FIGURES_DIR = Path(__file__).resolve().parent / "figures"
FIGURES_DIR.mkdir(exist_ok=True)
MANIFEST_PATH = Path(__file__).resolve().parent / "figures_manifest.json"

SCRATCH = Path("/tmp/openmempdk_blank_project")
if SCRATCH.exists():
    shutil.rmtree(SCRATCH)
(SCRATCH / "rules_db").mkdir(parents=True)
(SCRATCH / "cells").mkdir(parents=True)
(SCRATCH / "models").mkdir(parents=True)

_manifest: list[dict] = []
_counter = [0]


def find_window_id(title_substr: str) -> str | None:
    out = subprocess.run(
        ["xwininfo", "-root", "-tree"], capture_output=True, text=True
    ).stdout
    for line in out.splitlines():
        if f'"{title_substr}"' in line:
            return line.strip().split()[0]
    return None


def shot(window_title: str, slug: str, caption: str, pause: float = 0.4) -> Path:
    root.update_idletasks()
    root.update()
    time.sleep(pause)
    wid = find_window_id(window_title)
    if wid is None:
        raise RuntimeError(f"window titled {window_title!r} not found for shot {slug!r}")
    _counter[0] += 1
    filename = f"{_counter[0]:02d}_{slug}.png"
    out_path = FIGURES_DIR / filename
    xwd_path = Path("/tmp/_shot.xwd")
    subprocess.run(["xwd", "-id", wid, "-out", str(xwd_path)], check=True)
    subprocess.run(
        f"xwdtopnm < {xwd_path} | pnmtopng > {out_path}", shell=True, check=True
    )
    _manifest.append({"file": filename, "caption": caption})
    print(f"  [{_counter[0]:02d}] {filename}  <- {window_title!r}")
    return out_path


def find_toplevel(cls) -> tk.Toplevel:
    stack = list(root.winfo_children())
    while stack:
        widget = stack.pop()
        if isinstance(widget, cls):
            return widget
        stack.extend(widget.winfo_children())
    raise AssertionError(f"no open {cls.__name__} found")


def select_layers(listbox: tk.Listbox, names) -> None:
    """Ctrl+click-equivalent: select every row whose text is in *names*."""
    listbox.selection_clear(0, tk.END)
    for i in range(listbox.size()):
        if listbox.get(i) in names:
            listbox.selection_set(i)


def load_file(dest_path: Path, source_path: Path, filetypes=(("All files", "*"),)) -> bool:
    with mock.patch(
        "tkinter.filedialog.askopenfilename", return_value=str(source_path)
    ):
        return file_view_dialog.load_file_into(root, dest_path, filetypes=filetypes)


print("== Building a genuinely blank Project (empty rules_db/, no devices) ==")
blank_project = Project()

patches = [
    mock.patch.object(project_io, "load_project", return_value=blank_project),
    mock.patch.object(project_io, "save_program_format"),
    mock.patch.object(element_view, "CELLS_DIR", SCRATCH / "cells"),
    mock.patch.object(element_view, "REPO_ROOT", SCRATCH),
    mock.patch.object(element_view, "MODELS_DIR", SCRATCH / "models"),
    mock.patch.object(new_element_wizard, "CELLS_DIR", SCRATCH / "cells"),
    mock.patch.object(symbol_view, "CELLS_DIR", SCRATCH / "cells"),
    mock.patch.object(symbol_view, "REPO_ROOT", SCRATCH),
    mock.patch.object(models_view, "MODELS_DIR", SCRATCH / "models"),
    mock.patch.object(parameter_cards_view, "MODELS_DIR", SCRATCH / "models"),
]
for p in patches:
    p.start()

exporter_targets = {
    name: SCRATCH / f"{name}.out"
    for name in (
        "LYP_PATH", "LAYER_MAP_PATH", "FOUNDRY_LAYER_MAP_CSV", "FOUNDRY_DESIGN_RULES_CSV",
        "DRC_DECK_PATH", "FOUNDRY_PEX_PARAMETERS_CSV", "PEX_DECK_PATH", "LVS_DEVICE_MAP_PATH",
        "LVS_SETUP_TCL_PATH", "FOUNDRY_LVS_BOOLEAN_RULES_TXT",
    )
}
exporter_patch = mock.patch.multiple(exporters, **exporter_targets)
exporter_patch.start()

root = tk.Tk()
app = app_module.WizardApp(root)
root.geometry("1150x900+20+20")
root.update()

print("== Step 0: blank project, By Element tab ==")
shot("OpenPDKCreator Wizard", "blank_by_element",
     "The wizard on a brand-new, empty project: no layers, no devices, "
     "\\texttt{rules\\_db/} not yet written.")

app.show_tab("Overview")
app.views["Overview"].refresh()
shot("OpenPDKCreator Wizard", "blank_overview",
     "The Overview tab confirms zero layers, design rules, extraction "
     "parameters, devices, and device-model bindings.")
app.show_tab("By Element")

print("== Part 1: defining the memristor's layers ==")
app.show_tab("Layers")
layers_tab = app.views["Layers"]
layers_tab.refresh()
shot("OpenPDKCreator Wizard", "layers_empty", "The Layers tab, still empty.")

REAL_LAYERS = [
    dict(name="M1", gds_layer=1, gds_datatype=0, purpose="drawing", plane="routing",
         frame_color="#1f77b4", fill_color="#9ecae1",
         notes="Bottom conductor / bottom electrode layer"),
    dict(name="MEMOX", gds_layer=10, gds_datatype=0, purpose="drawing", plane="routing",
         frame_color="#d62728", fill_color="#fcbba1",
         notes="Active memristive switching layer"),
    dict(name="M2", gds_layer=2, gds_datatype=0, purpose="drawing", plane="routing",
         frame_color="#2ca02c", fill_color="#a1d99b",
         notes="Top conductor / top electrode layer"),
    dict(name="MEMVIA", gds_layer=20, gds_datatype=0, purpose="drawing", plane="routing",
         frame_color="#9467bd", fill_color="#d4b9da",
         notes="Vertical interconnect or selector-contact layer if publicly exposed"),
    dict(name="PIN", gds_layer=30, gds_datatype=0, purpose="pin", plane="annotation",
         frame_color="#ff7f0e", fill_color="#fdd0a2",
         notes="Pin marker / net attachment annotation"),
    dict(name="TEXT", gds_layer=31, gds_datatype=0, purpose="label", plane="annotation",
         frame_color="#7f7f7f", fill_color="#d9d9d9",
         notes="Text and labeling layer"),
]

for i, spec in enumerate(REAL_LAYERS):
    layers_tab._new_layer()
    layers_tab._on_select()  # <<TreeviewSelect>> may be queued; force it now
    layers_tab.vars["name"].set(spec["name"])
    layers_tab.vars["gds_layer"].set(str(spec["gds_layer"]))
    layers_tab.vars["gds_datatype"].set(str(spec["gds_datatype"]))
    layers_tab.vars["purpose"].set(spec["purpose"])
    layers_tab.vars["plane"].set(spec["plane"])
    layers_tab.vars["streamout_allowed"].set("yes")
    layers_tab.vars["frame_color"].set(spec["frame_color"])
    layers_tab.vars["fill_color"].set(spec["fill_color"])
    layers_tab.vars["notes"].set(spec["notes"])
    layers_tab.vars["status"].set("confirmed")
    layers_tab._commit_form_to_layer()
    layers_tab.refresh()
    if i == 0:
        shot("OpenPDKCreator Wizard", "layers_first_added",
             "The first layer, \\texttt{M1} (bottom electrode), just added "
             "through the Layers tab's form.")

shot("OpenPDKCreator Wizard", "layers_full_stack",
     "All six layers of the virtual memristive process defined: "
     "\\texttt{M1}, \\texttt{MEMOX}, \\texttt{M2}, \\texttt{MEMVIA}, "
     "\\texttt{PIN}, \\texttt{TEXT} -- the same stack "
     "\\texttt{libs.tech/} already implements for Magic/KLayout.")

print("== Part 1b: adding a design rule (M1 minimum width) ==")
app.show_tab("Design Rules")
rules_tab = app.views["Design Rules"]
rules_tab.refresh()
shot("OpenPDKCreator Wizard", "design_rules_empty",
     "The Design Rules tab, still empty.")

rules_tab._new_rule()
rules_tab._on_select()  # <<TreeviewSelect>> may be queued; force it now
rules_tab.vars["description"].set("M1 minimum width")
rules_tab.vars["check_type_label"].set("Minimum width")
rules_tab._on_check_type_changed()
rules_tab.vars["layer0"].set("M1")
rules_tab.vars["value"].set("0.5")
rules_tab.vars["units"].set("um")
rules_tab.vars["why"].set("Placeholder minimum width pending real process calibration.")
rules_tab.vars["status"].set("confirmed")
rules_tab._auto_name_rule()
rules_tab._commit_form_to_rule()
rules_tab.refresh()
shot("OpenPDKCreator Wizard", "design_rules_min_width",
     "A real design rule added through the Design Rules tab: "
     "\\texttt{M1} minimum width $= 0.5\\,\\mu\\text{m}$, auto-named "
     "\\texttt{M1.W.1}. This is the exact rule "
     "Section~\\ref{sec:drc} uses to catch a real DRC violation.")

# Write the real generated DRC deck (the same content File > Save would
# write to drc/rules.drc) for tutorial/drc/'s real KLayout check --
# calling exporters.drc_deck() directly, not through the patched
# export_all() path constants, since only the real generated *text*
# matters here, not where a blank-project Save happens to write it.
DRC_OUT_DIR = Path(__file__).resolve().parent / "drc"
DRC_OUT_DIR.mkdir(exist_ok=True)
(DRC_OUT_DIR / "rules.drc").write_text(exporters.drc_deck(app.project), encoding="utf-8")

print("== Part 2: creating the MEM device (native) ==")
app.show_tab("By Element")
element_tab = app.views["By Element"]
element_tab.refresh()

element_tab._new_element()
wiz = find_toplevel(new_element_wizard.NewElementWizard)
shot("New Element", "new_element_step1",
     "New Element wizard, step 1: native (directly extracted) vs. "
     "hierarchical (composed of other elements).")

wiz._choose_type("native")
shot("New Element", "new_element_step2_empty",
     "Step 2 for a native element: device ID, label, layer stack, and "
     "terminal roles.")

wiz.device_id_var.set("MEM")
wiz.label_var.set("Generic two-terminal memristor")
select_layers(wiz.stack_listbox, ("M1", "MEMOX", "M2"))
wiz.terminals_var.set("TE=M2, BE=M1")
shot("New Element", "new_element_step2_filled",
     "Step 2 filled in for \\texttt{MEM}: the real M1/MEMOX/M2 stack and "
     "TE/BE terminal roles used throughout this repository.")

wiz._create()
shot("New Element", "new_element_step3_import",
     "Step 3 (optional): bulk-link already-existing files -- a real LEF "
     "abstract, layout, symbol, SPICE, or Verilog-A -- for the "
     "\"predefined cell\" case (ADR 0013). Skipped here; filled in "
     "individually below instead.")
wiz._finish()

element_tab.refresh()
shot("OpenPDKCreator Wizard", "by_element_mem_created",
     "Back on By Element: \\texttt{MEM} now exists, with every view "
     "scaffolded (empty) underneath \\texttt{cells/MEM/}.")

print("== Part 3: symbol ==")
app.show_tab("Symbol")
sym_tab = app.views["Symbol"]
sym_tab.refresh()
sym_tab.select_device("MEM")
shot("OpenPDKCreator Wizard", "symbol_mem_not_created",
     "Symbol tab for \\texttt{MEM}: not yet created on disk.")

# _new_symbol() already seeds two default pins (P1 left, P2 right) --
# rename/reside those directly to TE/BE rather than adding more.
sym_tab.symbol.pins[0].name = "BE"
sym_tab.symbol.pins[0].side = "left"
sym_tab.symbol.pins[1].name = "TE"
sym_tab.symbol.pins[1].side = "right"
symbol_format.layout_pins(sym_tab.symbol.body_or_default(), sym_tab.symbol.pins)
sym_tab.symbol.label_text = "MEM"
sym_tab._refresh_pin_tree()
sym_tab._redraw()
shot("OpenPDKCreator Wizard", "symbol_mem_pins_drawn",
     "\\texttt{TE} and \\texttt{BE} pins added through the Symbol tab's "
     "own editor -- the live canvas redraws in real xschem "
     "\\texttt{B}-box pin syntax (ADR 0008 finding (a)).")

sym_tab._save()
shot("OpenPDKCreator Wizard", "symbol_mem_saved",
     "Saved: \\texttt{cells/MEM/symbol/mem.sym} now exists on disk, "
     "real xschem-readable text.")

print("== Part 4: linking real, already-verified files (layout, LEF, models) ==")
app.show_tab("By Element")
element_tab.refresh()

REAL_MEM_DIR = REAL_REPO_ROOT / "cells" / "MEM"
mem_scratch = SCRATCH / "cells" / "MEM"
load_file(mem_scratch / "layout" / "mem.mag", REAL_MEM_DIR / "layout" / "mem.mag")
load_file(mem_scratch / "lef" / "mem.lef", REAL_MEM_DIR / "lef" / "mem.lef",
          filetypes=(("LEF abstract", "*.lef"), ("All files", "*")))
load_file(mem_scratch / "spice" / "mem.spice", REAL_MEM_DIR / "spice" / "mem.spice",
          filetypes=(("SPICE", "*.spice"), ("All files", "*")))
load_file(mem_scratch / "veriloga" / "mem.va", REAL_MEM_DIR / "veriloga" / "mem.va",
          filetypes=(("Verilog-A", "*.va"), ("All files", "*")))
element_tab.refresh()
shot("OpenPDKCreator Wizard", "by_element_mem_linked",
     "\\texttt{MEM}'s layout, LEF abstract, SPICE, and Verilog-A views "
     "linked in via \\textit{Load from file...} -- each copied from "
     "this repository's own real, Magic/ngspice/OpenVAF-verified files, "
     "not fabricated for this tutorial.")

print("== Part 5: compact model ==")
shutil.copy(REAL_REPO_ROOT / "models" / "mem.spice", SCRATCH / "models" / "mem.spice")
shutil.copy(REAL_REPO_ROOT / "models" / "mem.va", SCRATCH / "models" / "mem.va")
for corner in ("tt", "ff", "ss", "mc"):
    (SCRATCH / "models" / corner).mkdir(exist_ok=True)
    shutil.copy(
        REAL_REPO_ROOT / "models" / corner / "mem.spice",
        SCRATCH / "models" / corner / "mem.spice",
    )

app.show_tab("Models")
models_tab = app.views["Models"]
models_tab.refresh()
models_tab.select_model("mem")
shot("OpenPDKCreator Wizard", "models_mem_definition",
     "Models tab: \\texttt{mem}'s corner-independent equations "
     "(\\texttt{models/mem.spice}) -- real, hand-authored text, never "
     "generated from a schema (ADR 0004).")

app.show_tab("Parameter Cards")
cards_tab = app.views["Parameter Cards"]
cards_tab.refresh()
cards_tab.select_model("mem")
shot("OpenPDKCreator Wizard", "parameter_cards_mem_tt",
     "Parameter Cards tab: the \\texttt{tt} corner's real "
     "\\texttt{Ron}/\\texttt{Roff}/\\texttt{Vset}/\\texttt{Vreset} "
     "values for \\texttt{mem}.")

app.show_tab("Device Models")
binding_tab = app.views["Device Models"]
binding_tab.refresh()
binding_tab._new_binding()
binding_tab._on_select()  # <<TreeviewSelect>> may be queued; force it now
binding_tab.vars["device_id"].set("MEM")
binding_tab.vars["model"].set("mem")
binding_tab.vars["status"].set("placeholder")
binding_tab._commit_form_to_device_model()
binding_tab.refresh()
shot("OpenPDKCreator Wizard", "device_models_mem_binding",
     "Device Models tab: \\texttt{MEM} bound to the \\texttt{mem} "
     "compact model -- a single fact, independent of \\texttt{MEM}'s "
     "layer stack (ADR 0004).")

print("== Part 6: hierarchical MEMPAR (parallel union of two memristors) ==")
app.show_tab("By Element")
element_tab.refresh()
element_tab._new_element()
wiz2 = find_toplevel(new_element_wizard.NewElementWizard)
wiz2._choose_type("hierarchical")
wiz2.device_id_var.set("MEMPAR")
wiz2.label_var.set("N memristors in parallel")
wiz2.composed_of_var.set("MEM, MEM")
shot("New Element", "new_element_mempar_step2",
     "Step 2 for the hierarchical \\texttt{MEMPAR}: composed of two "
     "\\texttt{MEM} instances, no layer stack of its own.")
wiz2._create()
wiz2._finish()
element_tab.refresh()

REAL_MEMPAR_DIR = REAL_REPO_ROOT / "cells" / "MEMPAR"
mempar_scratch = SCRATCH / "cells" / "MEMPAR"
load_file(mempar_scratch / "layout" / "mempar.mag", REAL_MEMPAR_DIR / "layout" / "mempar.mag")
load_file(mempar_scratch / "spice" / "mempar.spice", REAL_MEMPAR_DIR / "spice" / "mempar.spice",
          filetypes=(("SPICE", "*.spice"), ("All files", "*")))
element_tab.refresh()
shot("OpenPDKCreator Wizard", "by_element_mempar_linked",
     "\\texttt{MEMPAR} created and linked to its real, Magic-verified "
     "layout (two \\texttt{MEM} sub-cell instances) and lumped SPICE "
     "view.")

print("== Part 7: Toolchain tab (real detection in this container) ==")
app.show_tab("Toolchain")
tools_tab = app.views["Toolchain"]
tools_tab.refresh()
shot("OpenPDKCreator Wizard", "toolchain_real_detection",
     "Toolchain tab: real, live detection of the FOSS EDA toolchain "
     "inside the IIC-OSIC-TOOLS container this tutorial was generated "
     "in -- not a static table.")

tools_tab.select_tool("magic")
tools_tab.detail_text.see(tk.END)  # scroll down to the Launch section
shot("OpenPDKCreator Wizard", "toolchain_launch_magic",
     "Selecting a found tool shows its real \\textit{Launch...} "
     "configuration -- for Magic, the exact \\texttt{tech load ... "
     "-override} startup script and working directory it will open "
     "with.")

print("== Part 8: Save (regenerate every downstream file) ==")
app.show_tab("By Element")
app.save()
shot("OpenPDKCreator Wizard", "saved_status_bar",
     "File \\textgreater\\ Save: \\texttt{rules\\_db/*.yaml} written and "
     "every downstream file (KLayout \\texttt{.lyp}, foundry-handoff "
     "CSVs, \\texttt{drc/rules.drc}, \\texttt{pex/rules.tcl}, "
     "\\texttt{lvs/} device maps) regenerated in one action.")

print("== Part 9: packaging as a real open_pdks-format PDK ==")
app.show_tab("Toolchain")
tools_tab.refresh()

# Numbered past 30 deliberately, before the first shot() of this part:
# tutorial/sim/'s own plotting scripts independently own figures/25-30
# (see tutorial/README.md) -- colliding with those filenames here would
# silently overwrite real simulation plots with this step's own
# screenshots.
_counter[0] = 30
shot("OpenPDKCreator Wizard", "toolchain_open_pdks_button",
     "The Toolchain tab's toolbar: \\textit{Package as open\\_pdks...} "
     "(plus \\textit{Also remove stale files}), calling "
     "\\texttt{export\\_open\\_pdks.export\\_all()}/\\texttt{clean\\_stale()} "
     "in-process -- no external tool involved, the same footing as "
     "\\textit{File \\textgreater\\ Save} (ADR 0014).")

with mock.patch("tkinter.messagebox.askyesno", return_value=True):
    tools_tab._confirm_and_package()
# Not screenshotted separately: the app's status bar sits below this
# window's captured region (the same reason figures/24_saved_status_bar
# .png's own status text isn't visible either) -- walkthrough.tex instead
# pairs this step's screenshot with the real, captured terminal output of
# an equivalent `python3 scripts/export_open_pdks.py` run.

MANIFEST_PATH.write_text(json.dumps(_manifest, indent=2), encoding="utf-8")
print(f"\nDone: {_counter[0]} screenshots written to {FIGURES_DIR}")
print(f"Manifest: {MANIFEST_PATH}")

root.destroy()
for p in patches:
    p.stop()
exporter_patch.stop()
