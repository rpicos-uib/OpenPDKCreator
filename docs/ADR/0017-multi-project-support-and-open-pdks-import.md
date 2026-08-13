# Title

Multi-Project Support (`projects/<name>/`) and a Real, Honestly-Bounded open_pdks Importer

# Status

Accepted

# Date

2026-08-13

# Context

Every mechanism this toolkit has built so far -- `rules_db/`, the PDK
Wizard GUI, `scripts/eda_tools.py`, `scripts/export_open_pdks.py`,
`scripts/check_cell_coherence.py` -- operates on exactly one PDK's data:
`openmempdk`'s, hardcoded as the repository root's own `rules_db/`,
`cells/`, `models/`, `libs.tech/`. Asked directly for the reverse of
`export_open_pdks.py`'s outbound packaging: import an already-existing,
real open_pdks-format PDK (naming IHP's SG13G2 as the concrete example)
so it becomes visible and editable through the wizard. Clarified,
mid-design, that this is really a request for **multi-project support**
-- "we need to be able to use/create/import different PDK[s], so we need
to be able to store all of this in different locations" -- not just a
one-way import script nobody could then open.

**Round 1: what a real open_pdks PDK actually looks like, confirmed
against IHP-Open-PDK, not assumed.** Fetched
`github.com/IHP-GmbH/IHP-Open-PDK`'s real structure (`ihp-sg13g2/`) via
the GitHub API and raw file contents:

- Top level matches the real open_pdks convention this project already
  targets (`libs.doc/`, `libs.qa/`, `libs.ref/`, `libs.tech/`) exactly
  -- but `libs.ref/` here holds **four** families (`sg13g2_pr`,
  `sg13g2_io`, `sg13g2_sram`, `sg13g2_stdcell`), not one like this
  repository's own `openmempdk_pr`, and `sg13g2_pr/` is a single
  `gds/sg13g2_pr.gds`, not per-device `.mag`/`.spice` files the way
  `cells/<Device>/` splits things here. SPICE models live under
  `libs.tech/ngspice/models/`, not `libs.ref/` at all.
- `libs.tech/magic/` alone has ~30 files: the real tech file is split
  across five `.tech` files (`ihp-sg13g2.tech`, `-drc.tech`,
  `-extract.tech`, `-cifin.tech`, `-cifout.tech`) plus a dozen
  device-specific `.tcl` scripts (`-fet.tcl`, `-cap.tcl`, `-res.tcl`,
  `-bjt.tcl`, `-dio.tcl`, `-ind.tcl`, `-pad.tcl`, `-via.tcl`, ...). No
  generic algorithm "decompiles" real, hand-tuned engineering code like
  this into a structured schema -- no PDK-conversion tool anywhere
  attempts it generically, and this project doesn't either.
- The real KLayout `.lyp` (`libs.tech/klayout/tech/sg13g2.lyp`) is
  flat, ~190 `<properties>` entries, each with more real fields
  (`frame-brightness`, `dither-pattern`, `line-style`, `visible`,
  `width`, `marked`, `animation`, ...) than this project's own `Layer`
  dataclass/`.lyp` generator model. But `<name>`/`<source>`/
  `<frame-color>`/`<fill-color>` -- the four fields `Layer` already
  tracks -- are confirmed present on every real entry: a clean,
  reliable import target.
- The real DRC deck (`libs.tech/klayout/tech/drc/ihp-sg13g2.drc`) is a
  driver `include`ing ~25 separate real rule-deck files
  (`rule_decks/feol/5_1_nwell.drc`, etc.). Fetched one directly: real
  checks look like `nw_b_l = nwell_nets.space(nw_b_value.um,
  props_eq)` followed by `...output('NW.b', "5.1.NW.b : Min. NWell
  space...")`  -- numeric values aren't literals, they load from a
  separate `sg13g2_tech_default.json` config by variable name. Some
  checks are single-line and directly matchable; others are multi-step
  composites combining several named intermediate variables before one
  final `.output()` call, not reliably matchable by any simple pattern.

**Round 2: what the wizard's own internals actually look like,
confirmed by reading the real code, not assumed.** A dedicated survey
found `WizardApp.__init__` (`gui/app.py:95`) calls
`project_io.load_project()` **bare**; `save()`/`reload()`
(`gui/app.py:187,188,201`) likewise call `save_program_format`/
`load_project` with no directory argument -- even though both functions
already accept a `rules_db_dir` parameter (`project_io.py`); only their
callers hardcode the default. Six `gui/*.py` modules each independently
define their own `CELLS_DIR`/`REPO_ROOT`/`MODELS_DIR` module-level
constant at import time (`element_view.py`, `symbol_view.py`,
`extracted_view.py`, `new_element_wizard.py`, `models_view.py`,
`parameter_cards_view.py`), plus `overview_view.py`'s `REPO_ROOT` (feeds
`completeness.repo_scan_summaries`'s placeholder scan). Critically,
`scripts/pdk_wizard/tests/test_gui.py`'s existing `_isolated_wizard_app`
context manager **already reassigns every one of these constants** via
`mock.patch.multiple` to redirect a real `WizardApp` into a scratch
directory for testing -- an already-proven, already-tested blueprint for
exactly the redirection multi-project support needs, only ever used as
a temporary, reverted test patch until now.

This confirms the real shape of the whole problem: layers are a
genuine, reliable import target; technology files are real and valuable
but must stay opaque reference material a real tool loads directly,
never parsed into this project's own schema; design-rule/LVS extraction
is only ever best-effort, pattern-matchable for the simple, common
case, and must honestly report what it can't parse rather than
guessing (confirmed directly against IHP's actual composite-check
shape) -- and multi-project support is a real, boundedly-sized change
to an already-identified, already-tested set of module constants, not
a from-scratch architecture.

This is a real repository-structure/new-file-format/multi-project
architecture decision -- ADR-gated per `CLAUDE.md`'s own policy.

# Decision

**Every non-default project lives as one self-contained subtree:
`projects/<name>/{rules_db,cells,models,libs.tech}/`.** `openmempdk`
itself is untouched -- it stays exactly where it is today, at the
repository root, the implicit default project when no name is given.
This single convention serves all three of the ways a project comes to
exist:

- **Create**: `python3 wizard.py --project <new-name>` where
  `projects/<new-name>/` doesn't exist yet starts genuinely blank
  against it -- already free, since `project_io.load_project` already
  treats a missing `rules_db_dir` as an empty `Project`; only directory
  creation on first Save was added.
- **Import**: `python3 scripts/import_open_pdks.py <external-pdk-root>
  --name <name>` populates `projects/<name>/` for real from a real
  external open_pdks-format PDK (see the four-phase design below).
- **Use**: `python3 wizard.py --project <name>` opens whichever
  `projects/<name>/` already exists.

**`scripts/pdk_wizard/project_paths.py`** (new) is the single,
authoritative definition of this convention, shared by the wizard and
the import script so they can never drift apart: `resolve(name)`
returns a `ProjectPaths` (today's real, unchanged repo-root paths for
`None`/`"openmempdk"`; `projects/<name>/...` otherwise), and
`activate(paths)` reassigns every one of the seven module-level
constants found in Round 2's survey -- the same mechanism
`test_gui.py`'s `_isolated_wizard_app` already proves correct, made
real and permanent instead of a reverted test patch.
`docs_view.REPO_ROOT` is deliberately **not** redirected: the Docs tab
always shows the tool's own documentation/ADRs regardless of which
project is active, since an arbitrary imported PDK has no reason to
have `docs/` in this project's expected shape.

**`wizard.py` gains `--project <name>`**, threaded into
`WizardApp.__init__`, which calls `resolve()`/`activate()` before
constructing any tab, loads via `project_io.load_project(self.paths.
rules_db_dir)`, and shows the active project name in the window title
when non-default. `File > Save` writes `rules_db/*.yaml` for every
project, but **only regenerates final-format tech files
(`exporters.export_all()` -- the `.lyp`, DRC deck, PEX deck, LVS setup)
for the default project.** For a non-default project this is skipped
with a clear status-bar message: an imported PDK's real technology
files (from Phase B below) already exist and are more authoritative
than anything a still-mostly-placeholder `rules_db/` could regenerate,
and a *meaningful* generator for an arbitrary, ~190-layer imported PDK
is real, separate, larger Future Work -- not silently faked here.

**`scripts/import_open_pdks.py`** (new, standalone, dependency-free,
matching `eda_tools.py`'s/`export_open_pdks.py`'s/
`check_cell_coherence.py`'s existing shape):

```
python3 scripts/import_open_pdks.py <path-to-external-pdk-root> \
    [--name <short-id>] [--family <libs.ref-family-tag>] [--dry-run]
```

- **Phase A -- layer import (real, reliable).** Parses every
  `<properties>` block of the target's real `.lyp`
  (`<name>`/`<source>`/`<frame-color>`/`<fill-color>`, splitting
  `<source>` on `/`+optional `@N` and `<name>` on a recognized trailing
  purpose suffix), emits one `models.Layer` per entry
  (`status="placeholder"` always, `notes` recording real provenance),
  writes via `project_io.save_program_format(project,
  rules_db_dir=paths.rules_db_dir)`.
- **Phase B -- technology file linking (real files, never parsed).**
  Copies each real `magic`/`klayout`/`netgen`/`lef` tool directory the
  target has, verbatim, into `projects/<name>/libs.tech/<tool>/`,
  preserving the target's own internal relative structure so its own
  cross-file references keep resolving. One README.md per tool
  documenting real, unmodified provenance and that this project's
  `rules_db/` schema does not understand its DRC/LVS logic.
- **Phase C -- device/cell view linking (reuses existing, already-real
  machinery).** For each device under the chosen `--family`'s
  `libs.ref/<family>/<view>/`, calls `element_scaffold.
  scaffold_device_directories(cells_dir=paths.cells_dir, ...)` (already
  used by the New Element wizard) then copies each real view file in
  directly (the same copy logic `file_view_dialog.load_file_into`
  already uses, reimplemented headlessly since this script has no Tk
  parent). A GDS-only reference library (confirmed real for IHP's
  `sg13g2_pr.gds`) is honestly reported and linked in as one
  technology-level file, not falsely split per-device. No
  `rules_db/devices.yaml` entry is auto-created.
- **Phase D -- best-effort design-rule extraction (real, honestly
  bounded, requested explicitly rather than skipped).** Regex-based --
  KLayout DRC is a full Ruby DSL, genuinely unparseable generically --
  scoped to the one real pattern confirmed against IHP's actual deck: a
  line assigning `<layer>.width(<value>.um`/`.space(...)`/`.sep(...)`
  feeding a same-named or immediately-following `.output("<rule_id>",
  "<description>")`. Cross-references the matched value-variable
  against a JSON config in the same tree when one exists. Emits one
  `DesignRule` per match, `status="placeholder"` always,
  `source_provenance` recording the exact file:line. Every
  non-matching construct (composite checks, unrecognized methods,
  conditional/looped generation) is counted and reported by file:line
  in the script's own summary -- never silently dropped.

# Alternatives Considered

**Attempting full DRC/LVS "decompilation" as a complete, reliable
capability**, rather than best-effort with honest gaps. Rejected: no
generic algorithm exists anywhere for this, confirmed by reading real
KLayout DRC source rather than assumed; a tool that claimed completeness
here would be shipping fabricated confidence, directly against this
project's own "never fabricate plausible-looking but unverified content"
principle established since ADR 0001.

**Sibling-suffixed directories at the repository root**
(`rules_db_<name>/`, `cells_<name>/`, ...) instead of
`projects/<name>/`. This was the first design, before multi-project
support was in scope. Rejected once it was: there's no single "project
root" path for `overview_view`'s completeness scan to cover, and it
clutters the repository root with foreign PDKs' data instead of keeping
each one as one findable, movable, deletable unit.

**Refactoring every `gui/*.py` view to take an instance-based paths
object instead of module-level constants**, rather than reassigning the
constants at startup. Rejected for this pass: a much larger diff across
seven already-verified files for the same real-world outcome (opening a
different project still requires a restart either way, since neither
approach attempts in-session switching); noted as possible future
cleanup if in-session switching is ever built.

**Merging imported layers directly into `openmempdk`'s own
`rules_db/layers.yaml`.** Rejected: silently conflates two unrelated
technologies' layer stacks in the one file the wizard already trusts as
`openmempdk`'s own source of truth.

# Consequences

**Advantages.** The toolkit can now genuinely do all three of what was
asked: create a new, blank PDK project, import a real external
open_pdks-format PDK's layers/technology-files/device-views, and open
either one in the same real Wizard GUI `openmempdk` already uses --
without touching a line of `openmempdk`'s own, already real-tool-
verified data. The best-effort rule extraction, even though partial,
gives a real head start on the single most tedious part of onboarding
a new PDK (design rules), with every emitted rule honestly marked
`placeholder` and provenance-tagged back to its exact source line for
human verification.

**Disadvantages.** No device-recognition rule, extraction procedure, or
compact-model binding is ever auto-created for an imported PDK -- those
remain entirely manual, by design, the same as they are for
`openmempdk` itself. `File > Save`'s final-format regeneration doesn't
work yet for non-default projects. Switching projects requires
restarting the wizard, not an in-session picker.

**Impact on interoperability/extensibility.** Establishes a real,
reusable pattern (`projects/<name>/`, `project_paths.resolve`/
`activate`) for anything this toolkit ever needs per-project rather
than per-repository -- the natural place a second demo PDK, or any
future imported PDK, would live.

# Future Work

- ~~Wire the import script into the wizard GUI itself~~ -- done:
  `scripts/pdk_wizard/gui/import_pdk_dialog.py`'s `ImportPdkDialog`
  (PDK root + Browse, project name, optional `libs.ref` family,
  dry-run checkbox) is now on the Toolchain tab as an "Import PDK..."
  button next to "Package as open_pdks...", calling
  `import_open_pdks.run_import` in-process after an explicit
  `messagebox.askyesno` confirmation naming exactly what will happen --
  the same footing Package already established. This was deliberately
  deferred out of the original pass (`scripts/import_open_pdks.py`
  shipped standalone first, so the underlying import logic could be
  verified against real IHP data on its own before adding a GUI layer
  on top); `scripts/pdk_wizard/tests/test_import_pdk_dialog.py` covers
  the dialog's own validation/confirmation/error-handling behavior
  (mocking `run_import` itself, which is already covered separately).
  Switching projects within one running session (the next bullet) is
  still not supported -- after a real, non-dry-run import the dialog
  tells the user to restart with `--project <name>`.
- Switch projects within one running GUI session, without restarting
  (a `File > Open Project...` picker calling `project_paths.activate`
  again against a live `WizardApp`).
- A real, meaningful final-format regenerator for non-default projects
  (a DRC deck generator that scales to ~190 real layers is a
  substantially different problem than this project's own ~9-check-type
  demo deck).
- Deeper rule-extraction coverage: composite multi-step checks,
  `.separation()`/`.overlap()`/`.enclosing()` beyond the
  `.width()`/`.space()`/`.sep()` pattern this pass covers.
- Multi-family `libs.ref/` support beyond linking one family's device
  views per import run (IHP alone has four: `sg13g2_pr`, `sg13g2_io`,
  `sg13g2_sram`, `sg13g2_stdcell`).
- A real, end-to-end example (matching `examples/`'s existing rigor)
  driving a real EDA tool against an imported project's linked
  technology files, once one has been imported for real and kept
  around as a fixture.
</content>
