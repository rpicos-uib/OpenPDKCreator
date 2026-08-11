# Title

Predefined Cells: `lef/` Joins the View Set as a Real, Hand-Authored Black-Box Abstract, and the New Element Wizard Gains an Optional Bulk-Import Step

# Status

Accepted

# Date

2026-08-11

# Context

[ADR 0012](0012-by-element-as-device-lifecycle-and-file-linking-hub.md)'s
per-file linking (`gui/file_view_dialog.py`) treats every view as an
independent slot to fill in, one file at a time. Told directly that
this "doesn't allow for... predefined cells that include a black box
in the layout, but full models for simulation (including, obviously,
symbol for schematics...)" -- a real, named industrial pattern: a cell
whose `layout` is intentionally opaque (proprietary IP, a
foundry-supplied macro, or simply not drawn yet) while its
`spice`/`veriloga`/`symbol` views are fully real, brought in together
as one coherent, predefined unit rather than five unrelated file
slots. Clarified two things before building anything, since guessing
wrong here would have been expensive after ADR 0012 already went
through one guess-then-correct cycle in the same session:

1. The "black box" is specifically a **LEF abstract** -- the standard,
   real EDA-industry format for exactly this (`MACRO`/`PIN`/`PORT`:
   pin locations and a bounding box, no internal device geometry, used
   for place-and-route without full detail) -- not just an
   informally-sparse `layout/*.mag`. This repository has exactly one
   LEF file today, `libs.tech/openmempdk/lef/openmempdk_tech.lef`,
   which is the *technology* LEF (routing-layer rules); there was no
   per-cell LEF abstract view at all before this ADR.
2. Both halves matter: a bulk, whole-cell import action (multiple
   files at once, not one view at a time) *and* keeping the per-view
   linking [ADR 0012](0012-by-element-as-device-lifecycle-and-file-linking-hub.md)
   already built (still needed for anyone filling in views
   incrementally, or for the four view types a predefined cell package
   typically wouldn't include anyway -- `verilog`, `liberty`, `tests`,
   `extracted`).

Before adding `lef` as a new per-cell view, checked whether Magic could
just generate one automatically the way `ext2spice` already generates
real SPICE netlists (`docs/ADR/0008`) -- it has a real `lef write`
command. Tried it against `cells/MEM/layout/mem.mag`, real Magic 8.3
build: it produced a syntactically valid but pin-less `MACRO` block
(bounding box only). Investigated why, following this project's
established discipline of checking real reference material rather than
guessing: grepped the bundled SKY130/IHP SG13G2 tech files (in the same
IIC-OSIC-TOOLS container) for their own `port make` usage and found the
exact real idiom (`select area label` -- not bare `select area`, which
was the first, wrong guess -- then plain `port make`, no
index/direction arguments). Applying it confirmed the ports *do* exist
in Magic's own session state (`port exists`/`port name` both report
correctly), but `lef write` still emitted zero `PIN` records. Traced
this further: `openmempdk.tech` has no `lef` section at all (the
tech-file block mapping Magic layer types to LEF layer names), while
both reference tech files do. Added one, modeled directly on those
real examples (`routing M1 M1`, `cut MEMVIA MEMVIA`,
`masterslice MEMOX MEMOX`) -- **and real Magic 8.3.678 segfaulted at
`tech load` time**, reproducibly, with *any* non-empty content in that
section (bisected down to a single `routing M1 M1` line; even that
alone crashes; an empty `lef ... end` section loads fine). Immediately
reverted the change from both the local file and the container's copy
before doing anything else, since this left the real, committed tech
file in a crash-inducing state -- confirmed clean again
(`tech load` succeeds) before any further work. Root cause not further
isolated (a real, contained crash is a stronger signal to stop and
route around than to keep probing blind, the same judgment call made
for the `MEMSER`/`MEMANTI` `M1`<->`M2` via gap in ADR 0011).

Given that, tested whether a **hand-authored** LEF abstract -- real
`MACRO`/`PIN`/`PORT`/`LAYER`/`RECT` syntax, written directly rather
than through Magic's `lef write` -- could still be used at all:
`lef read` on a hand-crafted file (using the tech file in its
original, working state, no `lef` section needed for reading)
succeeded cleanly, with the resulting cell's bounding box exactly
matching the hand-written pin geometry. This settles the design
question this ADR needed to answer: `lef/*.lef` should be real,
hand-authored (or linked-in) text from the start, the same as
`spice`/`veriloga`/`verilog`/`liberty` already are (ADR 0004, 0005) --
not because automatic generation was rejected on principle, but
because it is, right now, a real Magic crash waiting to happen against
this repository's own tech file.

# Decision

**`lef` joins the primitive view set**: every device now has
`cells/<device_id>/lef/<device_id>.lef` alongside `layout`, `symbol`,
`spice`, `veriloga`, `verilog`, `liberty`, `tests` (and `extracted` for
native devices). Per [ADR 0001](0001-project-philosophy.md)'s and
[ADR 0006](0006-extracted-view-per-cell.md)'s own precedent, changing
the view set is a deliberate, ADR-gated decision, not something to
accrete ad hoc -- `cells/README.md` and `docs/repository-structure.md`
are updated to match.

**`lef/*.lef` is real, hand-authored (or linked-in) text, never
generated by this wizard or by Magic** -- the same principle ADR 0004/
0005 already established for compact models and extraction procedures,
now extended to this view for a concrete, verified reason: `lef write`
against this repository's own tech file segfaults a real Magic
8.3.678 build (see Context). `scripts/pdk_wizard/gui/element_view.py`'s
LEF card offers **Edit** (a direct text editor, the same
`gui/file_view_dialog.py` mechanism every other freestanding view
uses, pre-filled with a minimal but real, syntactically valid bare
`MACRO` stub -- verified to `lef read` cleanly -- when the file doesn't
exist yet) and **Load from file...** (link one in from elsewhere),
never a "generate from layout" action.

**`scripts/check_cell_coherence.py` gains LEF pin parsing**, extending
the same cross-view consistency checking ADR 0012 already built to
this new view: a populated LEF's `PIN` names are compared against the
device's other views (as a name set -- LEF has no calling-convention
port *order* the way SPICE/Verilog do, so it is compared the same way
`layout` already is), and a real Magic build is used to confirm the
file `lef read`s cleanly (deliberately never `lef write`, for the
reason above). A bare-MACRO stub with zero `PIN` blocks is not an
error -- the same "no opinion yet" treatment `layout/*.mag` and the
New Element wizard's own freshly-scaffolded views already get.

**The New Element wizard gains an optional Step 3**: after creating
the element and scaffolding its directories, offer to link in several
already-existing files at once -- `lef` (the black-box abstract),
`layout`, `symbol`, `spice`, `veriloga` -- each a single "Browse..."
button using the same `gui/file_view_dialog.load_file_into` every
per-view card already uses, copying immediately when chosen. `verilog`/
`liberty`/`tests`/`extracted` are deliberately left off this step (not
unsupported -- still on their own By Element cards) since a predefined-
cell package wouldn't typically include them and this step is meant to
stay short, not become a seventh copy of the full view list. Nothing
in Step 3 is required; "Finish" (or closing the dialog) completes
element creation regardless of how many rows were filled in, and the
per-view cards ADR 0012 already built remain available afterward for
anything skipped here or given later.

# Alternatives Considered

**Auto-generate a LEF abstract from `layout/*.mag`** (the first thing
tried, following the same "verify the real tool can do this before
building around it" instinct as every other real-tool integration this
session). Rejected, concretely: it segfaults real Magic against this
repository's own tech file. Revisiting this once the segfault is
diagnosed and fixed remains real Future Work, but is not a
prerequisite for this ADR's "predefined cell" feature -- a hand-
authored or linked-in LEF already fully serves that use case, verified
working.

**Treat "black box layout" as just a sparse `layout/*.mag`**, no new
view or file format at all. Rejected per direct clarification: the
real, named industrial pattern is a LEF abstract specifically (a
distinct format serving a distinct purpose -- P&R-relevant pin/
obstruction data without full geometry), not an informally-incomplete
Magic layout, and conflating the two would blur a real, useful
distinction this repository didn't have a way to express before.

**A separate "Import predefined cell" dialog**, independent of the New
Element wizard, rather than an added step within it. Considered
directly (this was one of the two options put to the user, alongside
keeping only the existing per-view linking); the answer was "both" --
keep per-view linking *and* add bulk import. Folding bulk import into
the New Element wizard as Step 3, rather than a fully separate flow,
avoids duplicating the device-creation-plus-scaffolding logic Step 1/2
already handle and keeps element creation as one coherent, linear
flow -- consistent with ADR 0012's own reasoning for why New/Remove
and per-view linking all live on one tab rather than scattered across
new ones.

**Include every view type in Step 3's bulk-import list** (`verilog`,
`liberty`, `tests`, `extracted` too), for completeness. Rejected: a
real predefined-cell package (a foundry's black-box IP, or a
hand-verified library cell) realistically ships a black-box layout
abstract, simulation models, and a schematic symbol -- rarely a
pre-built Verilog/Liberty view or hand-authored extraction procedure,
which are this repository's own authoring concerns more than something
an external source would supply pre-made. Keeping the step to five
rows matches the real scenario instead of padding it out
mechanically; all four omitted views remain one click away on their
own By Element cards regardless.

# Consequences

**Advantages.** This repository can now represent, and the wizard now
supports linking in, the exact real-world pattern that prompted this
ADR: a cell with a black-box layout abstract and fully real simulation
models. The Magic `lef write` segfault -- a genuine, reproducible bug
in the toolchain-and-tech-file combination this project is built
against -- is documented with an exact repro (single-line bisection)
rather than left as a mystery the next person re-discovers by hand.
`scripts/check_cell_coherence.py` now also verifies LEF pin coherence,
closing a gap that would otherwise have let a predefined cell's LEF
silently disagree with its own symbol/spice ports.

**Disadvantages.** No device in this repository has a real, populated
LEF abstract yet -- this ADR adds the *capability*, not an example
exercising it end-to-end the way `examples/mem1t1r_layout_to_lvs/`
exercises hierarchical extraction. The Magic segfault remains
undiagnosed; automatic LEF generation from this repository's own
technology stays unavailable until it is (or is worked around some
other way).

**Impact on interoperability/extensibility.** Establishes that this
repository's per-cell view set can, deliberately and rarely, grow when
a real, named EDA pattern needs a place to live that no existing view
covers -- following the same bar [ADR 0006](0006-extracted-view-per-cell.md)
set for adding `extracted`, not a general invitation to add views
casually. Also establishes a concrete example of "test whether the
real tool can generate this before committing to that as the design,"
and "revert the moment a change to a shared file causes a crash, don't
keep debugging with the real file in a broken state" -- both worth
repeating for future per-view additions to this technology file
specifically, given it has now caused two distinct real-tool failures
this session (this segfault; ADR 0011's `M1`<->`M2` via gap).

# Future Work

- Diagnose the real Magic 8.3.678 segfault on any non-empty `lef`
  tech-file section against `openmempdk.tech`. Once fixed, revisit
  whether automatic LEF generation (via `lef write` plus `port make`,
  the real, verified command sequence from Context) is worth adding
  as a real-tool convenience *on top of* -- not instead of -- the
  hand-authored/linked-in default this ADR establishes.
- Build a real, end-to-end example (`examples/`-style, matching
  `examples/mem1t1r_layout_to_lvs/`'s rigor) exercising a real
  predefined-cell LEF abstract: hand-author or link in a populated
  `PIN`-bearing LEF for a real device, verify it `lef read`s cleanly
  and its pins agree with `check_cell_coherence.py`, and ideally show
  it consumed downstream (e.g. by a floorplanning/P&R step) once such
  a step exists in this toolchain.
- Consider whether Step 3's five-row list should become
  user-extensible (e.g. reading which views a predefined-cell package
  actually provides rather than a fixed list) if real usage shows the
  fixed set doesn't match how predefined cells actually arrive in
  practice.
