# PDK Wizard

A Tkinter GUI for authoring OpenMemPDK's rule database
(`rules_db/`). See [ADR 0002](../../docs/ADR/0002-rule-database-and-pdk-wizard.md)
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

## What it does

- **Overview tab** — scans the whole `openmempdk/` tree for
  `TODO` / `FILL_THE_CORRECT_VALUE` markers, bucketed by top-level
  directory, so you can see at a glance what still needs data. Layers,
  Design Rules, and Extraction Rules entries are editable here
  (double-click a section to jump to its tab); double-clicking a listed
  `.md` file opens it in the Docs tab; everything else is informational
  for now.
- **Layers tab** — add/edit/delete layers, and reorder the process stack
  with the Move Up / Move Down reposition helper. A live cross-section
  preview redraws as you reorder or recolor layers.
- **Design Rules tab** — add/edit/delete design rules with a form on the
  right and a live diagram of the rule next to it (width, spacing,
  overlap, enclosure, etc.), so you can confirm the rule means what you
  intend without reading KLayout DRC syntax.
- **Extraction Rules tab** — add/edit/delete PEX parameters (sheet/contact
  resistance, fringe/broadside/overlap/mutual capacitance, line
  resistance) with the same list/form/live-diagram shape as Design
  Rules.
- **Docs tab** — browse every Markdown file in the repo; View by default,
  Edit to make it editable, Save to write it back to disk.
- **Help menu** — "PDK Wizard Guide" opens this file in the Docs tab;
  "About" gives a one-paragraph summary.
- **Save** (File → Save, or Ctrl+S) writes `rules_db/*.yaml` (program
  format) and regenerates every final-format file it derives
  (`openmempdk.lyp`, the KLayout layer map, the foundry-handoff CSVs,
  `drc/rules.lydrc`, and `pex/rules.tcl`) in the same action, so the two
  representations can never drift apart.

## Module layout

```
pdk_wizard/
├── models.py       # Layer, DesignRule, ExtractionParameter, Project dataclasses
├── schema.py        # CHECK_TYPES / PARAMETER_TYPES registries: arity, meaning, renderer
├── project_io.py     # load/save rules_db/*.yaml
├── exporters.py       # regenerate the final-format files
├── completeness.py     # Overview tab's placeholder/TODO scan
└── gui/
    ├── app.py               # main window, tab navigation, Save/Load, Help
    ├── overview_view.py
    ├── layers_view.py
    ├── rules_view.py
    ├── rule_canvas.py        # per-check_type design rule diagrams
    ├── extraction_view.py
    ├── extraction_canvas.py   # per-parameter_type PEX diagrams
    └── docs_view.py            # Markdown browser / view-edit-save
```

## Extending it

`schema.CHECK_TYPES` (design rules) and `schema.PARAMETER_TYPES`
(extraction rules) are the extension points for new rule categories
within their domain: add an entry there and, if it needs a new picture,
a renderer function in `gui/rule_canvas.py` or `gui/extraction_canvas.py`
respectively. Adding a whole new rule *domain* beyond these two follows
the same shape: a new `rules_db/*.yaml`, a `models.py` dataclass, a
schema registry, and an exporter — the list/form/diagram/save-load
machinery in `gui/` is not specific to any one domain and should not
need to change.

## Testing

There is no automated test suite yet (see ADR 0002's Future Work). Until
one exists, exercise the tool by running it and checking that Save
regenerates the expected files without altering unrelated ones (`git
diff` after a save is the fastest way to check).
