# Session notes — resume point

Last updated: 2026-07-30.

This file exists so work on OpenMemPDK can pick up cleanly from a
different computer. It is a snapshot, not part of the PDK specification
— if it and the code/docs disagree, trust the code/docs (see ADR 0001's
specification hierarchy) and update this file.

## Where things stand

OpenMemPDK is a SKY130-style scaffold for a generic memristive PDK
(6-layer virtual process, 6 logical primitives, placeholder DRC/LVS/PEX).
This session's work was entirely about **tooling to author that
placeholder data consistently**, not about filling in real technology
values — those are still all placeholders on purpose (see
`docs/ADR/0001-project-philosophy.md`).

Repo: **https://github.com/rpicos-uib/OpenMemPDK** (private). This
repository is a standalone extraction of `PDK/openmempdk/` out of a much
larger personal monorepo — see "How this repo relates to the monorepo"
below if you're the one who has to redo that extraction again.

## What exists now (built across this session)

- **`docs/ADR/`** — Architecture Decision Records, the authoritative
  record of *why*. Read `0001-project-philosophy.md` and
  `0002-rule-database-and-pdk-wizard.md` first; every future
  architectural change should get a new one (0003, ...).
- **`rules_db/`** — the single source of truth for layers, design rules,
  and extraction/PEX parameters (`layers.yaml`, `design_rules.yaml`,
  `extraction_parameters.yaml`). Program format: full metadata (why,
  provenance, status), not just the bare value a tool needs.
- **`scripts/pdk_wizard/`** — a Tkinter GUI (`python3 wizard.py` from
  this directory, or `python3 -m pdk_wizard` from `scripts/`) with:
  - **Overview** — repo-wide TODO/`FILL_THE_CORRECT_VALUE` scan,
    bucketed by directory; double-click a section to edit it, double-click
    a listed `.md` file to open it in Docs.
  - **Layers** — add/edit/delete, Move Up/Down stack reposition helper,
    live cross-section preview.
  - **Design Rules** — add/edit/delete, live diagram per rule (width,
    spacing, overlap, enclosure, max length, current density, ...).
  - **Extraction Rules** — same shape as Design Rules, for PEX
    parameters (sheet/contact resistance, fringe/broadside/overlap/mutual
    capacitance, line resistance).
  - **Docs** — browse/view/edit any Markdown file in the repo.
  - **Help menu** — opens the wizard's own README as in-app guidance;
    About dialog.
  - **Save** (Ctrl+S) writes `rules_db/*.yaml` and regenerates, in one
    atomic action: `libs.tech/openmempdk/klayout/openmempdk.lyp`,
    `openmempdk_layers.map`, `docs/foundry_handoff_template/layer_map.csv`,
    `design_rules.csv`, `pex_parameters.csv`, `drc/rules.lydrc`, and
    `pex/rules.tcl`. Those generated files carry a "GENERATED FILE - do
    not hand edit" header; edit `rules_db/` instead.
- **`docs/foundry_handoff_template/`** and
  **`docs/foundry-information-requirements.md`** — a starter package for
  the eventual foundry-owned portion of the PDK (still all
  `FILL_THE_CORRECT_VALUE` placeholders).
- **`wizard.py`** — repo-root launcher.

## Architecture extension points (for the next session)

- New design-rule check type: add to `schema.CHECK_TYPES`, add a
  renderer in `gui/rule_canvas.py`.
- New PEX parameter type: add to `schema.PARAMETER_TYPES`, add a
  renderer in `gui/extraction_canvas.py`.
- New rule *domain* entirely (e.g. reliability limits from
  `docs/foundry_handoff_template/reliability_limits.csv`): new
  `rules_db/*.yaml`, a `models.py` dataclass, a schema registry, an
  exporter function, a `gui/*_view.py` — the list/form/diagram/save-load
  shape is not domain-specific.
- Identity gotcha already fixed once, don't reintroduce it: Treeview row
  `iid` must never be a mutable field like `rule_id` or a layer's `name`
  — use `str(id(obj))` (see `_iid()` in `layers_view.py`/`rules_view.py`/
  `extraction_view.py`). Using a mutable field as the iid breaks
  selection tracking mid-rename.

## Explicitly not done yet (see ADR 0002 Future Work + roadmap.md)

- No automated test suite for the wizard — verification so far has been
  ad hoc headless Tk scripts (create the app with `root.withdraw()`, no
  `mainloop()`, drive widgets directly, assert on model state and
  regenerated file contents). Worth turning into a real `tests/` suite.
- No CI check that generated files actually match what `rules_db/`
  would currently produce.
- All layer/design-rule/extraction-parameter values are still
  `status: placeholder` — filling them with justified data is the next
  real content phase (roadmap Phase 2/3), separate from the tooling
  built this session.

## How to resume

```
git clone https://github.com/rpicos-uib/OpenMemPDK.git
cd OpenMemPDK
pip install pyyaml   # only non-stdlib dependency
python3 wizard.py
```

Tkinter ships with CPython; no display forwarding tricks needed beyond
whatever normally gets a Tk window on screen for you.

## How this repo relates to the monorepo

`PDK/openmempdk/` also lives as a subdirectory inside a much larger
personal monorepo (unrelated projects alongside it), which is *not*
pushed anywhere. This standalone repo was produced once via
`git filter-branch --subdirectory-filter PDK/openmempdk` on a throwaway
clone (to keep the original two scaffold commits' history) and has been
pushed to since by rsync-ing the monorepo's current
`PDK/openmempdk/` working tree over the clone, committing, and pushing —
not by re-running filter-branch each time. If you're doing this from a
fresh machine with only this standalone repo, you don't need to think
about any of this — just work in it directly and push normally.
