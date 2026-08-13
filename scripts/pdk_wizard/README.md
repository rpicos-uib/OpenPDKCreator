# PDK Wizard

A Tkinter GUI, part of OpenPDKCreator, for authoring a PDK's rule
database (`rules_db/` -- today, `openmempdk`'s own). See [ADR 0002](../../docs/ADR/0002-rule-database-and-pdk-wizard.md),
[ADR 0003](../../docs/ADR/0003-device-recognition-rules.md),
[ADR 0004](../../docs/ADR/0004-compact-model-parameter-linkage.md),
[ADR 0005](../../docs/ADR/0005-lvs-extraction-procedures-are-hand-authored.md),
[ADR 0006](../../docs/ADR/0006-extracted-view-per-cell.md), and
[ADR 0007](../../docs/ADR/0007-foss-eda-toolchain.md)
for why this exists and what it owns.

## Running it

From the repository root (`openmempdk/`):

```
python3 wizard.py
```

Equivalently, as a module from this directory:

```
cd openmempdk/scripts
python3 -m pdk_wizard
```

Requires only the Python standard library plus PyYAML (`pip install
pyyaml` if not already present). No other dependency is needed —
Tkinter ships with CPython.

`--project <name>` opens `projects/<name>/` instead of `openmempdk`'s
own default project — created blank on first use, or populated for real
from an external open_pdks-format PDK via
`python3 scripts/import_open_pdks.py <path> --name <name>` first. See
[ADR 0017](../../docs/ADR/0017-multi-project-support-and-open-pdks-import.md).
Switching projects means restarting with a different `--project`; there
is no in-session picker yet.

## What it does

- **Overview tab** — scans the active project's own tree (`openmempdk`'s
  own, or `projects/<name>/` when `--project <name>` is given) for
  `TODO` / `FILL_THE_CORRECT_VALUE` markers, bucketed by top-level
  directory, so you can see at a glance what still needs data. Layers,
  Design Rules, Extraction Rules, Devices, and Device Models entries are
  editable here (double-click a section to jump to its tab);
  double-clicking a listed `.md` file opens it in the Docs tab;
  everything else is informational for now (including `models/`, whose
  own `TODO` markers still show up in the generic scan).
- **By Element tab** — the wizard's per-device starting point (first
  tab). Instead of one tab per domain (showing every device at once),
  pick one device and see everything relevant to it in one place --
  its LVS recognition, layout/lef/symbol/extracted/spice/veriloga/
  verilog/liberty/tests views, compact-model binding, model definition,
  parameter cards, and any design rules or PEX parameters that mention
  it -- each as a summary card. Most cards jump to the real editing tab
  with that item pre-selected; it does not merge or duplicate any
  domain's data. **New**/**Remove** buttons create or delete an element
  (its `rules_db/devices.yaml` entry, plus, for New, a scaffolded
  `cells/<device_id>/<view>/` directory tree -- see "New Element
  wizard" below; Remove asks separately whether to also delete that
  directory tree, since that part isn't recoverable via `File > Reload
  from disk`). The six views with no dedicated tab (`lef`, `spice`,
  `veriloga`, `verilog`, `liberty`, `tests` -- none of them is
  wizard-managed, see docs/ADR/0004, 0005, and 0013) get an **Edit**
  button (a direct text editor, `gui/file_view_dialog.py`) and a
  **Load from file...** button (browse for an existing, tool-readable
  file -- drawn in another tool, linked in from a foundry package,
  anything the underlying EDA tools can read -- and copy it to the
  correct point in the device's directory structure) right on their
  cards; `layout` and `symbol` get **Load from file...** too, alongside
  their own tabs/raw-text editing.

### New Element wizard

`gui/new_element_wizard.py`, opened from By Element's **New** button.
Step 1: is this element recognized directly from a real layer-stack
overlap in the layout (**native**, e.g. `MEM`), or is it a
schematic-level composition of other elements (**hierarchical**, e.g.
`MEM1T1R`)? See `models.Device`'s docstring and
docs/ADR/0011-hierarchical-device-extraction.md for what the
difference actually means for extraction. Step 2's form fields differ
accordingly (native: stack layers + terminals; hierarchical: composed
of); creating the element adds its `rules_db/devices.yaml` entry and
scaffolds `cells/<device_id>/<view>/` (one directory + README.md per
view, `extracted/` only for native devices) via
`element_scaffold.py` -- deliberately no fabricated placeholder
content files, only structure.

**Step 3 (optional): bring in a predefined cell.** See
[ADR 0013](../docs/ADR/0013-predefined-cells-and-lef-abstracts.md).
Five "Browse..." rows (`lef`, `layout`, `symbol`, `spice`, `veriloga`)
let you link in several already-existing, tool-readable files at once
-- a real LEF black-box abstract, full simulation models, a real
symbol -- rather than one view at a time. Nothing here is required;
"Finish" completes element creation regardless of how many rows were
filled in, and every view (including the four not offered in this
step) stays available on the By Element tab's own cards afterward.
- **Layers tab** — add/edit/delete layers, and reorder the process stack
  with the Move Up / Move Down reposition helper. A live cross-section
  preview redraws as you reorder or recolor layers.
- **Design Rules tab** — add/edit/delete design rules with a form on the
  right and a live diagram of the rule next to it (width, spacing,
  overlap, enclosure, etc.), so you can confirm the rule means what you
  intend without reading KLayout DRC syntax. Rule IDs can be
  auto-generated from the layer(s), check type, and how many existing
  rules already share that combination (e.g. `M1.W.1`, then `M1.W.2` for
  a second width rule on `M1`; a layer set matching a native device's
  full stack names that device instead, e.g. `MEM.STACK.OV.1`) via the
  "Auto-name" button next to the Rule ID field, or automatically as you
  pick a check type/layer for a still-unnamed rule -- it never
  overwrites a name you've typed yourself.
- **Extraction Rules tab** — add/edit/delete PEX parameters (sheet/contact
  resistance, fringe/broadside/overlap/mutual capacitance, line
  resistance) with the same list/form/live-diagram shape as Design
  Rules.
- **Devices tab** — add/edit/delete LVS device-recognition rules: a
  `native` device (e.g. `MEM`) picks its layer stack and terminal roles;
  a `hierarchical` device (e.g. `MEMSER`) picks which other devices it is
  composed of. This is where you register a **custom device** (a new
  memristor stack, or any other primitive), with a live diagram next to
  the form. See [ADR 0003](../../docs/ADR/0003-device-recognition-rules.md).
- **Symbol tab** — draw a device's `symbol` view
  (`cells/<device>/symbol/<device>.sym`) — a view alongside
  `layout`/`extracted`/`spice`/`veriloga`/`verilog`/`liberty`/`tests`,
  for every device (native or hierarchical). Add/delete pins and set
  each one's name, direction, and side (left/right/top/bottom); the
  body rectangle and every pin's exact geometry are laid out
  automatically from that (pins sharing a side are spaced evenly), with
  a live canvas preview, so you assign names/roles rather than raw
  xschem coordinates. Save writes the real `.sym` file; loading and
  saving without editing anything reproduces the file byte-for-byte, so
  opening this tab never silently rewrites an untouched symbol.
- **Extracted tab** — view and edit a native device's `extracted` view
  (`cells/<device>/extracted/<device>.tcl`) — the real extraction
  *procedure* (confirm legal overlap, assign terminals, compute device
  parameters), a view alongside `layout`/`symbol`/`spice`/`veriloga`/
  `verilog`/`liberty`/`tests`, as opposed to `lvs/setup.tcl`'s generated
  cross-device metadata (ports, descriptive text). A direct text
  editor, not a generator; see
  [ADR 0005](../../docs/ADR/0005-lvs-extraction-procedures-are-hand-authored.md)
  and [ADR 0006](../../docs/ADR/0006-extracted-view-per-cell.md).
- **Device Models tab** — the selector assigning a device to a named
  compact model (e.g. `mem`). This is the entire "link a device to a
  model" binding — nothing about parameters or equations lives here,
  and a device's model choice is completely independent of its physical
  layer stack (Devices tab). See
  [ADR 0004](../../docs/ADR/0004-compact-model-parameter-linkage.md).
- **Models tab** — view and edit a model's *definition*: its equations
  (`models/<model>.spice`/`.va`), corner-independent by construction.
  "New Model" creates a stub pair to seed a new name; "Delete Model"
  removes the definition (not its parameter cards).
- **Parameter Cards tab** — view and edit a model's per-corner
  *parameter values only* (`models/<corner>/<model>.spice`/`.va`, corner
  in tt/ff/ss/mc) — no equations, no topology, just `.param`/`` `define ``
  value statements. Monte Carlo (`mc`) is just another card, expressing
  variability as a jittered *value* (SPICE's `agauss()`), not a
  different equation.

  Both tabs are direct text editors, the same shape as the Docs tab's
  Markdown editor: Save writes the file verbatim, nothing is generated
  or validated against a schema, because a compact model's equations and
  a card's values are exactly whatever this text says. See
  [ADR 0004](../../docs/ADR/0004-compact-model-parameter-linkage.md) for
  why the model (equations) and its cards (values) are two separate
  tabs/files rather than one.
- **Toolchain tab** — checks which tools in OpenPDKCreator's FOSS EDA
  toolchain (schematic capture, analog/digital/mixed-signal simulation,
  layout, DRC, LVS, digital synthesis/place-and-route/timing signoff)
  are installed, with a detail pane per tool (purpose, which view it
  serves, install guidance for your detected package manager). "Copy
  install command" copies it to the clipboard; "Install now" only
  appears for a tool with a non-privileged, single-command install
  (currently OpenLane2, cocotb) and always asks for confirmation naming
  the exact command before running it, streaming real output into a log
  pane. "Launch..." appears for any tool actually found, and (after the
  same kind of confirmation) starts it as a real, detached process —
  for Magic and KLayout, already pointed at this PDK's real technology
  file / layer-properties file; everything else launches as a bare
  binary. All detection/install/launch logic lives in the standalone
  `scripts/eda_tools.py` (usable on its own, no GUI needed) — this tab
  is a thin presentation layer over it, the same shape every other tab
  follows. See [ADR 0007](../../docs/ADR/0007-foss-eda-toolchain.md) and
  `../../docs/eda-toolchain.md`. "Package as open_pdks..." (a toolbar
  button, not tied to a specific tool's detection state) packages every
  real device view under `cells/` and every compact model under
  `models/` into the real, open_pdks-format `libs.ref/openmempdk_pr/`
  tree, via the standalone `scripts/export_open_pdks.py` — called
  in-process (no external tool involved, unlike Install/Launch), the
  same way `exporters.export_all()` already is for `File > Save`. An
  "Also remove stale files" checkbox opts into `--clean`'s behavior
  (removing packaged files whose real source no longer exists). See
  [ADR 0014](../../docs/ADR/0014-open-pdks-format-packaging.md).
  "Import PDK..." (`gui/import_pdk_dialog.py`) opens a small dialog
  collecting an external open_pdks-format PDK's root directory (with a
  Browse button), a project name, an optional `libs.ref` family, and a
  dry-run checkbox, then calls the standalone
  `scripts/import_open_pdks.py`'s `run_import()` in-process — same
  footing as Package — after an explicit confirmation naming exactly
  what will happen. A successful, non-dry-run import lands in
  `projects/<name>/`; open it with `python3 wizard.py --project <name>`
  (switching projects within one running session isn't supported yet).
  See [ADR 0017](../../docs/ADR/0017-multi-project-support-and-open-pdks-import.md).
- **Docs tab** — browse every Markdown file in the repo; View by default,
  Edit to make it editable, Save to write it back to disk.
- **Help menu** — "PDK Wizard Guide" opens this file in the Docs tab;
  "About" gives a one-paragraph summary.
- **Save** (File → Save, or Ctrl+S) writes `rules_db/*.yaml` (program
  format) and regenerates every final-format file it derives
  (`openmempdk.lyp`, the KLayout layer map, the foundry-handoff CSVs,
  `drc/rules.drc`, `pex/rules.tcl`, and the `lvs/` device-mapping
  files) in the same action, so the program- and final-format
  representations can never drift apart. Compact models
  (`models/<name>.{spice,va}` definitions, `models/<corner>/<name>.
  {spice,va}` cards) and a device's `extracted` view
  (`cells/<device>/extracted/<device>.tcl`) are edited and saved
  separately, in the Models, Parameter Cards, and Extracted tabs — they
  are not part of this generate-on-Save flow.

## Module layout

```
pdk_wizard/
├── models.py       # Layer, DesignRule, ExtractionParameter, Device, DeviceModel, Project
├── schema.py        # CHECK_TYPES / PARAMETER_TYPES / DEVICE_EXTRACTION_TYPES / CORNER_LABELS
├── project_io.py     # load/save rules_db/*.yaml; discover_model_names()
├── exporters.py       # regenerate the final-format files (layers/DRC/PEX/LVS metadata only)
├── symbol_format.py    # parse/render cells/<device>/symbol/<device>.sym (xschem symbol format)
├── completeness.py     # Overview tab's placeholder/TODO scan
├── element_scaffold.py  # New/Remove Element's directory scaffolding (GUI-free, see new_element_wizard.py)
├── tests/               # automated test suite -- see tests/README.md
└── gui/
    ├── app.py               # main window, tab navigation, Save/Load, Help
    ├── scrollable.py          # ScrollableFrame, for tabs whose field count can overflow
    ├── overview_view.py
    ├── element_view.py        # By Element tab: per-device starting point (create/remove/edit/link every view)
    ├── new_element_wizard.py   # New Element modal: native-vs-hierarchical, then scaffold
    ├── file_view_dialog.py      # generic edit/load-from-file for views with no dedicated tab
    ├── layers_view.py
    ├── rules_view.py
    ├── rule_canvas.py          # per-check_type design rule diagrams
    ├── extraction_view.py
    ├── extraction_canvas.py     # per-parameter_type PEX diagrams
    ├── devices_view.py           # LVS device-recognition rules
    ├── device_canvas.py           # per-extraction_type device diagrams
    ├── symbol_view.py              # symbol view: pin name/direction/side form + live canvas
    ├── extracted_view.py            # native device's extracted-view (extraction procedure) text editor
    ├── device_models_view.py        # device <-> named-model selector
    ├── models_view.py                 # model definition (equations) text editor
    ├── parameter_cards_view.py         # per-corner parameter card (values only) text editor
    ├── tools_view.py                    # Toolchain tab: thin presentation layer over ../../eda_tools.py
    └── docs_view.py                     # Markdown browser / view-edit-save
```

`eda_tools.py` (the Toolchain tab's data source) lives one level up, at
`scripts/eda_tools.py`, not inside this package — see
`../README.md` and [ADR 0007](../../docs/ADR/0007-foss-eda-toolchain.md)
for why it is a standalone script rather than wizard-only code.

## Extending it

`schema.CHECK_TYPES` (design rules), `schema.PARAMETER_TYPES`
(extraction rules), and `schema.DEVICE_EXTRACTION_TYPES` (devices) are
the extension points for new categories within their domain: add an
entry there and, if it needs a new picture, a renderer function in
`gui/rule_canvas.py`, `gui/extraction_canvas.py`, or
`gui/device_canvas.py` respectively. Adding a whole new rule *domain*
that fits this shape (an enumerable set of check types, each a scalar
value/small parameter set) follows the same pattern: a new
`rules_db/*.yaml`, a `models.py` dataclass, a schema registry, and an
exporter — the list/form/diagram/save-load machinery in `gui/` is not
specific to any one domain and should not need to change.

**Compact models are deliberately not built this way.** A model's
equations are whatever its author writes as real SPICE/Verilog-A text
under `models/<name>.{spice,va}`, and its per-corner parameter values
are whatever its author writes under `models/<corner>/<name>.{spice,va}`
(values only -- no equations belong there); there is no `schema.py`
registry for either and none should be added — see
[ADR 0004](../../docs/ADR/0004-compact-model-parameter-linkage.md) for
the several earlier attempts at a parameter-schema/code-generation
approach (or at conflating equations and values into one file) that
were rejected. Adding a new compact model means creating its definition
(the Models tab's "New Model" button, or by hand), its cards (the
Parameter Cards tab, or by hand), and, if a device should use it, a
`rules_db/device_models.yaml` entry — no code change is needed.

**A device's `extracted` view follows the same rule, for the same
reason.** `exporters.lvs_setup_tcl` generates only cross-device metadata
(`device_ports`, descriptive `describe_*` procs) from
`rules_db/devices.yaml`; a native device's actual extraction algorithm
is real, hand-authored Tcl under `cells/<device>/extracted/<device>.tcl`
— a view alongside its other views, per
[ADR 0006](../../docs/ADR/0006-extracted-view-per-cell.md) — edited in
the Extracted tab, never generated. See
[ADR 0005](../../docs/ADR/0005-lvs-extraction-procedures-are-hand-authored.md)
for the same category of mistake caught in this domain after being
fixed for compact models.

**The Toolchain tab (`gui/tools_view.py`) is a pure presentation
layer, not a domain, for the same reason.** Every tool's id, purpose,
detection command, and install guidance lives in
`scripts/eda_tools.py`'s `TOOL_REGISTRY` (a plain tuple of `Tool`
dataclasses, the same registry-of-dataclasses shape `schema.py` uses);
adding a new tool to the toolchain means adding one entry there, not
touching the tab. Unlike `schema.py`'s registries, this one lives
outside the `pdk_wizard` package entirely, because tool presence is
host-machine state a plain terminal command should be able to check
with no GUI and no other project dependency involved — see
[ADR 0007](../../docs/ADR/0007-foss-eda-toolchain.md).

**The By Element tab (`gui/element_view.py`) is still not a new
domain** -- it does not merge or duplicate `Devices`/`Device Models`/
`Models`/`Parameter Cards`/`Extracted`/Design Rules/Extraction Rules'
own data, and most of its cards are pure navigation: they call each
real tab's own `select_device(device_id)` or `select_model(name)`
method (a small convention, not a formal interface) to jump there with
the right item pre-selected. A tab whose identity is naturally
per-device or per-model can add one of these methods to participate; a
tab like Design Rules or Extraction Rules, where multiple items can
match one device, is instead just switched to without pre-selecting
anything. It is no longer read-only, though: New/Remove act directly
on `rules_db/devices.yaml` (via `project.devices`, the same in-memory
list every other tab edits -- `File > Save` persists it exactly like
any other change) and on `cells/<device_id>/`'s directory tree
(`element_scaffold.py`); the six freestanding views' Edit/Load-from-
file buttons read and write those files directly too, through
`gui/file_view_dialog.py`.

## Testing

```
python3 -m unittest discover -s scripts/pdk_wizard/tests -t scripts -v
```

(run from `openmempdk/`; stdlib only, no install needed). See
`scripts/pdk_wizard/tests/README.md` for what's covered — including
headless GUI regression tests for bugs already caught once by hand
(Design Rules auto-naming, By Element's cross-tab jump, a symbol not
round-tripping byte-for-byte) so they can't come back silently. Every
test is isolated from the real repository: none of it writes to
`rules_db/`, `cells/`, or `models/`.

This replaces the earlier ad hoc verification loop (run the wizard,
`git diff` after a save) for anything the suite now covers; that manual
check is still worth doing for anything outside its scope.
