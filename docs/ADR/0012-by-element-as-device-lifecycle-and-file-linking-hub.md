# Title

The By Element Tab Becomes the Device Lifecycle and File-Linking Hub: New/Remove Element, and a Generic Load-From-File Path for Every Freestanding View

# Status

Accepted

# Date

2026-08-11

# Context

Two things converged this session. First, asked directly what the
wizard's architecture was missing to "ship a coherent pack," the
concrete answer (after checking `scripts/pdk_wizard/exporters.py`) was
that the `rules_db/` pipeline is real and extensible for *defining*
content but one-way and outbound only for *linking predefined content
in* -- `exporters.py` writes real data out to
`docs/foundry_handoff_template/*.csv`, but nothing reads a filled-in
package, or any other externally-produced, tool-readable file, back
in. Narrowing that further: the wizard has no `layout`/`spice`/
`veriloga`/`verilog`/`liberty` editing tab at all (confirmed --
`scripts/pdk_wizard/gui/` has no `layout_view.py` or equivalent), so
those five views are already free-standing files a contributor can
drop in by hand; the real gap was that doing so was a manual `cp`
outside the wizard entirely, with no linking mechanism inside it, and
(closed separately, same session) nothing verified a dropped-in file
was actually coherent with its siblings (`scripts/
check_cell_coherence.py`).

Second, asked directly to build "a sub-wizard to add a new element,"
starting with native-vs-hierarchical, plus Add/Remove buttons on the
By Element tab, plus a way to load external files into any view "in
short, make the By Element view the main starting point." Checking the
existing architecture first: `DevicesView._new_device()`/
`_delete_device()` already add/remove a bare `rules_db/devices.yaml`
entry, but create no `cells/<device_id>/` directory at all -- a "new
device" today is a dangling rule with no cell structure behind it, and
there was no way to remove one's files either. `ElementView` itself
(`gui/element_view.py`) was, by its own docstring, "a read-only
aggregation/navigation layer only," with cards for `Device`, `Symbol`,
`Extracted`, the model binding, and design/PEX rules -- but nothing at
all for `spice`/`veriloga`/`verilog`/`liberty`/`tests`, the exact five
views identified as needing a linking mechanism above.

These are the same gap, seen from two directions: the wizard needed
(a) a real device-creation flow that actually scaffolds a usable cell
structure, matching what `rules_db/devices.yaml`'s schema already
distinguishes (`extraction_type: native` vs `hierarchical`, per
[ADR 0003](0003-device-recognition-rules.md)), and (b) a generic,
reusable "edit this file directly, or link one in from outside" action
available on every view a device has, not just the ones with their own
tab. Building both into the By Element tab specifically, rather than
as separate new top-level tabs, follows directly from making it "the
main starting point": one place to create an element, see every one of
its views, and either author or link each one in.

"Plugin architecture" and "repository structure" are both explicitly
change categories `CLAUDE.md` requires an ADR for; this establishes
the general mechanism by which external, predefined content enters
this repository through the wizard for the first time, so it gets one
rather than a silent feature addition.

# Decision

**New Element wizard** (`gui/new_element_wizard.py`, opened from By
Element's new **New** button). Step 1 asks exactly one question:
native or hierarchical -- the same distinction
`rules_db/devices.yaml`'s `extraction_type` field already encodes, and
the one that determines everything else about how a device's
extraction actually works (see
[ADR 0011](0011-hierarchical-device-extraction.md)). Step 2's form
mirrors `DevicesView`'s own native/hierarchical field split (stack
layers + terminals, vs. composed-of). Creating the element:

1. Appends a new `Device` record to `project.devices` (persisted on
   the next `File > Save`, exactly like any other `rules_db/` edit --
   no separate save path).
2. Scaffolds `cells/<device_id>/<view>/` for every view this device
   should have (`element_scaffold.py`'s `scaffold_device_directories`)
   -- `layout`, `symbol`, `spice`, `veriloga`, `verilog`, `liberty`,
   `tests` always, plus `extracted` for native devices only (a
   hierarchical device's composition is expressed by its layout
   instantiating other devices' layouts directly, per ADR 0011, not by
   a per-device extraction procedure). Each new view directory gets a
   short README.md, matching every existing cell's own per-view README
   convention -- **and nothing else**: no fabricated `.spice`/`.sym`/
   `.v` placeholder content. `CLAUDE.md`'s "never fabricate
   plausible-looking but unverified content" principle applies to
   scaffolding exactly as much as it applies to writing device models
   or extraction procedures by hand; a device's real views are meant
   to be authored deliberately (directly, or linked in -- see below),
   never auto-generated as a side effect of registering the device.
3. Switches to By Element with the new device selected.

Duplicate device IDs are rejected before anything is created or
scaffolded.

**Remove Element** (By Element's new **Remove** button) is
deliberately two independent confirmations, not one. The first removes
the `rules_db/devices.yaml` entry. The second, asked separately and
only if `cells/<device_id>/` actually exists, asks whether to also
delete that entire directory tree
(`element_scaffold.remove_device_directory`). Splitting them matters:
the first is reversible the same way any other unsaved `rules_db/`
edit is (`File > Reload from disk`, or simply not saving); the second
is a real, unrecoverable file deletion that reload cannot undo, so it
gets its own explicit, separately-worded prompt naming exactly what
will happen, following this project's established "never run a
destructive action without a confirmation naming the exact
consequence" discipline (the same principle the Toolchain tab's
install confirmations already follow, per
[ADR 0007](0007-foss-eda-toolchain.md)).

**Generic file-linking, `gui/file_view_dialog.py`.** Two functions,
used by every freestanding view's card on the By Element tab
(`spice`, `veriloga`, `verilog`, `liberty` get both; `layout` and
`symbol` get the load half alongside their own existing
raw-text/dedicated editors; `tests` gets a variant that preserves the
loaded file's own name, since a device can have several test files,
not one fixed `<device>.<ext>` slot):

- `edit_file_dialog`: a direct text editor over one real file, the
  same shape `ExtractedView`'s editor pane already used, generalized
  into a standalone modal so five view types don't need five
  near-identical tabs. Writes nothing until Save; shows (never writes)
  a minimal stub if the file doesn't exist yet, the same convention
  `ExtractedView._STUB` already established.
- `load_file_into`: browse for an existing, tool-readable file --
  drawn in another tool, received from a foundry, extracted from
  another PDK, anything the underlying EDA tools can actually read --
  and copy it to the correct point in the device's directory
  structure, confirming first if it would overwrite something. This is
  the concrete answer to "the architecture needs to allow linking
  predefined files into the PDK": not a foundry-package importer (that
  remains a real, separate, larger gap -- see Future Work), but the
  general, per-file mechanism that makes "point the wizard at a file
  and have it land in the right place" a real, one-click action for
  any of these six view types, rather than a manual `cp` outside the
  wizard's awareness entirely.

**Coherence of a linked-in file is a separate, already-existing
concern**, not something this dialog checks: `scripts/
check_cell_coherence.py` (built the same session) verifies that
whatever ends up at these paths -- wizard-authored, hand-edited, or
linked in from outside -- actually agrees with its sibling views,
independent of how it got there. Keeping generation/linking and
validation apart here mirrors how the wizard already keeps rule
generation and hand-authored text apart elsewhere (ADR 0004, 0005).

**By Element moves to the first tab position** in `gui/app.py`,
literally making it the starting point rather than just describing it
as one.

# Alternatives Considered

**A dedicated editing tab per freestanding view type** (a `Spice` tab,
a `Veriloga` tab, ...), mirroring `ExtractedView`'s shape exactly.
Rejected: five nearly-identical tabs, each duplicating the same list-
pane-plus-text-editor boilerplate `ExtractedView` already has, when
the actual per-device authoring workflow the user described --
"make By Element the main starting point" -- wants these actions
reachable from one place per device, not five more places to visit
per device.

**A foundry-package importer** (reading a filled-in
`docs/foundry_handoff_template/`-shaped package back into `rules_db/`)
instead of, or in addition to, the generic per-file linking mechanism.
Considered as the direct fix for the outbound-only `exporters.py` gap
identified in Context, but scoped out of this pass: it solves a
different, narrower problem (structured rule *data* -- design rule
values, layer maps -- arriving in bulk) from what was actually asked
for here (linking an arbitrary, already-existing *file* -- a layout, a
model, anything tool-readable -- into a device's view). The per-file
mechanism is strictly more general and was the more direct answer to
both the original question and the specific "add element / edit or
link every view" request; a bulk `rules_db/` importer remains real,
separate Future Work.

**Auto-generating a plausible starter file per view at scaffold
time** (e.g. a `.subckt {DEVICE} TE BE ... .ends` skeleton written
immediately, not just shown in the editor). Rejected for the same
reason `ExtractedView`'s stub is shown, not written, until Save: a
freshly scaffolded device's real port list, topology, and content are
not yet known by the wizard at creation time (`rules_db/devices.yaml`
doesn't capture a device's port list at all, even for existing
hierarchical devices -- see `models.Device`'s docstring), so writing
*any* content automatically would be fabricating detail the tool does
not actually have, exactly what `CLAUDE.md` warns against.

# Consequences

**Advantages.** Registering a new device and having a real, usable
cell structure behind it -- previously two disconnected manual steps
(add a `rules_db/devices.yaml` entry by hand or via `DevicesView`;
separately `mkdir -p cells/<device>/...` and populate READMEs by hand,
matching existing conventions by eyeballing another device's layout)
-- is now one guided flow that can't produce a dangling rule with no
directory structure, or a directory structure that quietly diverges
from every other device's own convention. Every view type, including
the five that never had wizard presence before this session, now has
at least a load-from-file path, closing the concrete gap identified in
Context. `By Element` is now genuinely the tab that answers "what do I
do with this device" end to end, not just "where do I go to do it."

**Disadvantages.** The New Element form's native/hierarchical fields
are a strict subset of what a real device needs (no `boolean_prefix`,
`area_parameter`, notes, etc. -- those still need a follow-up visit to
the `Devices` tab, same as any device created there today). Deleting a
`cells/<device_id>/` tree, even with its explicit second confirmation,
is still a real, unrecoverable deletion this wizard can now perform
that it couldn't before.

**Impact on interoperability/extensibility.** Establishes the pattern
future view types (if any are added) should follow: a freestanding
view gets `gui/file_view_dialog.py`'s edit/load actions on its By
Element card by default, not a bespoke tab, unless it has a real
reason to need one (a live diagram, a domain-specific form -- the
reason every *other* tab in this wizard exists).

# Future Work

- A real, bulk `rules_db/` importer reading a filled-in
  `docs/foundry_handoff_template/`-shaped package (or a real reference
  PDK's tech file) back into `rules_db/`'s YAML domains -- the
  narrower, structured-data half of the "linking predefined content
  in" gap this ADR's per-file mechanism does not attempt to solve. See
  this ADR's Alternatives Considered.
- The New Element form could grow the rest of `Device`'s fields
  (`boolean_prefix`, `area_parameter`, `perimeter_parameter`, `notes`,
  `why`) directly, rather than requiring a follow-up visit to the
  `Devices` tab, if that friction turns out to matter in practice.
- No headless-GUI regression test yet exercises linking in a layout
  file specifically and then running it through
  `scripts/check_cell_coherence.py` end to end -- worth adding once
  there's a real cross-repository linking scenario to test against
  (today's tests cover the copy-in mechanism and the coherence checker
  independently, not yet chained together).
