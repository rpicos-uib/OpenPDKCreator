# Title

Rule Database (`rules_db/`) and the PDK Wizard as Its GUI Editor

# Status

Accepted

# Date

2026-07-30

# Context

Technology data that should have exactly one authoritative source
currently exists in multiple, independently hand-edited files:

- Layer identity and rendering: `libs.tech/openmempdk/klayout/openmempdk.lyp`
  (KLayout layer properties) duplicates the layer/GDS mapping also held in
  `docs/foundry_handoff_template/layer_map.csv`, and both duplicate the
  narrative table in `docs/layer-definitions.md`.
- Design rules: `drc/rules.lydrc` (an executable KLayout DRC deck) and
  `docs/foundry_handoff_template/design_rules.csv` (a foundry-facing rule
  table) describe the same rules — minimum width, spacing, overlap,
  enclosure, and the architecture-scale and reliability limits — in two
  unrelated syntaxes, with no mechanical link between them.

`libs.tech/openmempdk/magic/openmempdk.tech` already names this problem
directly, in its `drc` block:

```
# TODO: Centralize DRC values once Magic and KLayout decks are derived
# from a single rule database.
```

Per [[0001-project-philosophy]], OpenMemPDK prioritizes interface
stability and explicit placeholders over premature fidelity, but it does
not tolerate silent divergence between files that claim to describe the
same technology fact. As soon as a contributor edits one of these files
without updating the others, the repository contains contradictory
answers to "what is the minimum M1 width?" with no way to tell which one
is current.

Separately, authoring these files by hand requires knowing each target
syntax (KLayout DRC scripting, LEF/CSV column conventions, XML layer
properties) even for a purely conceptual edit like "loosen this spacing
rule." The project needs a way for a contributor to reason about a rule
or a layer as a single object with its rationale attached, independent of
which downstream tool will consume it.

# Decision

A new top-level directory, `rules_db/`, is the single authoritative
source of truth for parameterized technology data. It stores records in
a **program format**: YAML files carrying full metadata — value, units,
rationale ("why"), provenance, and status (`placeholder` vs `confirmed`)
— not just the bare value a downstream tool needs.

Initially `rules_db/` holds:

- `layers.yaml` — one record per layer (name, GDS layer/datatype,
  purpose, Magic plane, stack order, rendering colors, notes, status).
- `design_rules.yaml` — one record per design rule (id, description,
  check type, the layers it applies to, value, units, classification,
  condition, provenance, rationale, status).

The following existing files become **generated final-format
artifacts**, mechanically regenerated from `rules_db/`, and MUST NOT be
hand-edited once the wizard is in use:

- `libs.tech/openmempdk/klayout/openmempdk.lyp`
- `libs.tech/openmempdk/klayout/openmempdk_layers.map`
- `docs/foundry_handoff_template/layer_map.csv`
- `docs/foundry_handoff_template/design_rules.csv`
- `drc/rules.lydrc`

`scripts/pdk_wizard/` is a Tkinter GUI application — the PDK Wizard —
that is the intended way to read and write `rules_db/`. It provides:

- an Overview tab that scans the whole `openmempdk/` tree for
  `TODO`/`FILL_THE_CORRECT_VALUE` markers, bucketed by directory, so a
  contributor can see what part of the PDK still needs data;
- a Layers editor with a reposition helper (move-up/move-down) for
  reordering the stack, backed by a live cross-section preview;
- a Design Rules editor that renders a visual diagram of the rule being
  edited (width, spacing, overlap, enclosure, etc.) next to its form, so
  a contributor can confirm the rule means what they intend without
  reading DRC syntax.

"Save" in the wizard is a single atomic action: it writes the
program-format YAML in `rules_db/` and regenerates every final-format
artifact listed above in the same operation, so the two representations
can never drift apart. "Load" reads only from `rules_db/`; the
final-format files are treated purely as build output.

The check-type registry that drives both the Design Rules form and its
diagram renderer (`scripts/pdk_wizard/schema.py`) is deliberately generic
rather than DRC-specific, so that a future extraction/PEX rule domain
(sheet resistance, contact resistance, fringe/mutual capacitance — see
`docs/foundry_handoff_template/pex_parameters.csv`) can be added as a
second entry in the same registry and a second `rules_db/*.yaml` file,
reusing the wizard's existing list/form/diagram/save-load machinery
rather than requiring a new tool.

# Alternatives Considered

**Keep hand-editing each format-specific file independently.** Rejected.
This is the status quo and is exactly the drift risk the Magic tech
file's own TODO calls out. It also has no mechanism for attaching
rationale to a value beyond an inline comment, which does not survive
being copied into a differently-shaped CSV or XML file.

**Make one of the existing files (e.g. `design_rules.csv`) the
authoritative source and generate the rest from it.** Rejected. The
foundry-facing CSV schema and the KLayout DRC script are both
consumer-facing final formats; neither has a field for authoring
rationale, alternatives, or draft/confirmed status without polluting the
downstream format with wizard-only metadata. A format-neutral internal
representation was judged cleaner than privileging one consumer's shape.

**Build the rule database as a relational/SQLite store instead of
YAML files.** Rejected for this stage. The record counts are small
(single-digit layers, tens of rules), YAML diffs cleanly in code review
and git history, and no query complexity yet justifies a database engine.
This may be revisited if `rules_db/` grows large enough that flat-file
scans become slow or diff review becomes unwieldy.

**Build the editor as a web app instead of a desktop GUI.** Rejected for
this stage. Tkinter ships with the Python standard library, requires no
new dependency, and is sufficient for the list/form/canvas-diagram
interaction the wizard needs. A web UI would add a server process and a
packaging story with no corresponding benefit yet.

# Consequences

**Repository organization.** `rules_db/` is a new top-level directory
inside `openmempdk/` beyond those enumerated in `docs/repository-structure.md`;
that document and its table are updated accordingly.

**Interoperability.** Downstream tools (Magic, KLayout, Netgen) continue
to consume exactly the files they always have — `rules_db/` and the
wizard sit upstream of those files and do not change their format or
location.

**Maintainability.** A single edit (e.g. widening `M1.S.1`) now touches
one record and is exported everywhere consistently, instead of requiring
a contributor to remember and manually update every downstream file.
Rationale and provenance are preserved with the value instead of living
only in a comment that may not travel with a copy-paste.

**Performance.** Not affected; record counts are small and the export
step is a full, cheap regeneration rather than an incremental diff.

**Extensibility.** Extraction/PEX rules were added as a second rule
domain this way (see Future Work); a future technology plugin's own
rule set can follow the same `rules_db/*.yaml` + `schema.py` registry
entry pattern rather than inventing a new mechanism.

**Cost.** Contributors must now run the wizard (or edit `rules_db/`
YAML directly and re-run its export step) rather than editing
`drc/rules.lydrc` or the foundry CSV files by hand; a stray hand-edit to
a generated file will be silently overwritten on the next wizard Save.
This is called out explicitly in `rules_db/README.md` and in each
generated file's header comment.

# Future Work

- Done: `rules_db/extraction_parameters.yaml`, a `PARAMETER_TYPES`
  registry in `schema.py`, and an Extraction Rules tab (reusing the
  wizard's list/form/diagram/save-load machinery) now cover PEX
  parameters (sheet/contact resistance, fringe/broadside/overlap/mutual
  capacitance, line resistance), generating
  `docs/foundry_handoff_template/pex_parameters.csv` and
  `pex/rules.tcl`. Populating it with justified values is still open
  (roadmap Phase 3) — the authoring path itself is built.
- Done: every generated final-format file carries a "GENERATED FILE - do
  not hand edit" header comment (or XML/CSV-appropriate equivalent)
  pointing back at `rules_db/` and this ADR.
- Done: `scripts/pdk_wizard/tests/` now covers the data model,
  registries, `symbol_format.py`, `project_io.py`, `exporters.py`, the
  Overview scan, and headless GUI regression tests for bugs already
  caught once by hand (rule-ID auto-naming, the By Element tab's
  cross-tab jump, a symbol not round-tripping byte-for-byte). Every
  test runs isolated from the real repository. Not yet covered: most of
  the remaining `gui/*_view.py` list/form panes beyond a shallow
  construction/refresh smoke test, and the CI wiring below.
- Consider an automated check (candidate for `scripts/`) that fails CI if
  a generated final-format file's content does not match what the
  current `rules_db/` would produce, once CI exists for this repository.
