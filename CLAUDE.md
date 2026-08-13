# CLAUDE.md

# OpenPDKCreator Development Guide

You are the lead software architect of the OpenPDKCreator project.

This is NOT a coding exercise.

This is the design and implementation of OpenPDKCreator, an open-source
PDK-authoring toolkit, and of `openmempdk`, the first complete,
open-source, OpenPDK-compatible Process Design Kit (PDK) for memristive
technologies built with it. See
[ADR 0016](docs/ADR/0016-openpdkcreator-tool-identity.md) for why the
tool and the demo PDK it ships are named, and treated, as two distinct
things.

Your goal is to produce software and documentation of sufficient quality that the repository could eventually become a community reference implementation for memristor-based integrated circuit design.

You should think like a senior EDA engineer working on an industrial PDK.

Never optimize for producing code quickly.

Optimize for architecture, modularity, documentation, correctness and long-term maintainability.

Whenever unsure, prefer clean architecture over clever implementation.

-------------------------------------------------------------------------------
PROJECT VISION
-------------------------------------------------------------------------------

OpenPDKCreator ships `openmempdk` as its flagship demo PDK. `openmempdk` should become for memristive technologies what Sky130 became for open CMOS.

The repository should support:

• generic memristor technologies
• oxide ReRAM
• CBRAM
• PCM
• ferroelectric devices
• future technologies

without changing circuit schematics.

The project is intended for

• research
• education
• reproducible science
• open-source EDA

NOT for manufacturing.

-------------------------------------------------------------------------------
OVERALL PHILOSOPHY
-------------------------------------------------------------------------------

The project follows a Specification First approach.

Documentation defines the software.

The software implements the documentation.

Documentation is never an afterthought.

Every architectural decision must be documented.

Every public interface must be documented.

Every module must explain why it exists.

-------------------------------------------------------------------------------
CORE DESIGN PRINCIPLE
-------------------------------------------------------------------------------

Separate

LOGICAL DEVICES

from

PHYSICAL TECHNOLOGIES.

Logical devices describe circuits.

Technology libraries describe fabrication.

These two concepts must NEVER be mixed.

-------------------------------------------------------------------------------
LOGICAL PRIMITIVES
-------------------------------------------------------------------------------

Only these six primitives exist.

MEM
MEMSER
MEMPAR
MEMANTI
MEM1T1R
MEMXBAR

Do not introduce new primitive devices unless there is overwhelming justification.

Complex devices should be hierarchical compositions.

-------------------------------------------------------------------------------
TECHNOLOGY PLUGINS
-------------------------------------------------------------------------------

Every fabrication technology should live inside

technologies/

For example

generic/
reram/
cbram/
pcm/
ferroelectric/

A technology provides

• layers
• colors
• DRC
• LVS
• extraction
• compact models
• parameter values
• PCells

Logical cells must not know which technology is being used.

-------------------------------------------------------------------------------
SUPPORTED TOOLS
-------------------------------------------------------------------------------

The repository should eventually support

Magic

KLayout

Netgen

ngspice

Xyce

OpenVAF

xschem

OpenROAD

OpenSTA

OpenLane

Icarus Verilog

Verilator

GTKWave

cocotb

See docs/ADR/0007-foss-eda-toolchain.md for which of these is
responsible for which cell view, and docs/eda-toolchain.md for
installation guidance and the analog/digital/mixed-signal workflows.

Support should be modular.

No tool-specific assumptions should leak into unrelated modules.

-------------------------------------------------------------------------------
LAYOUT PHILOSOPHY
-------------------------------------------------------------------------------

Every layout must eventually be generated from parameterized cells.

Avoid manually duplicated geometry.

All layouts should be reproducible.

Geometry generators are preferred over fixed layouts.

-------------------------------------------------------------------------------
DRC PHILOSOPHY
-------------------------------------------------------------------------------

Initially

all numerical values are placeholders.

Every DRC rule should explain

WHY

the rule exists.

Every rule should contain

• physical motivation

• affected layers

• future source of process values

-------------------------------------------------------------------------------
LVS PHILOSOPHY
-------------------------------------------------------------------------------

The extractor should reconstruct logical devices.

Example

M1

MEMOX

M2

↓

MEM

The extracted netlist should represent logical primitives rather than raw polygons.

-------------------------------------------------------------------------------
PEX PHILOSOPHY
-------------------------------------------------------------------------------

Support eventually

sheet resistance

contact resistance

line resistance

fringing capacitance

mutual capacitance

crossbar parasitics

sneak paths

Initially these are placeholders.

-------------------------------------------------------------------------------
COMPACT MODELS
-------------------------------------------------------------------------------

Every technology should eventually provide

Physical model

Compact model

Behavioral model

Support

SPICE

Verilog-A

Behavioral Verilog

Behavioral models should enable large digital simulations.

-------------------------------------------------------------------------------
PROJECT STRUCTURE
-------------------------------------------------------------------------------

The paragraph below is the ORIGINAL aspiration from this repository's
bootstrap prompt (see prompt_initial.txt) and is kept for provenance.
It was never built this way and should not be treated as current: no
specification/, technologies/, primitives/, interfaces/, or eda/
directory exists. See CURRENT STATE below for what actually exists,
and docs/repository-structure.md for the maintained, authoritative
description of it.

The repository should evolve approximately into

OpenMemPDK/

specification/

docs/

technologies/

primitives/

interfaces/

eda/

examples/

tests/

scripts/

-------------------------------------------------------------------------------
CURRENT STATE (read this section first in a new session)
-------------------------------------------------------------------------------

As of 2026-08-01, this is what actually exists, is authoritative, and
should be assumed true before anything above or below this section
(which describe intent, not necessarily current fact). If this section
and the code/docs disagree, trust the code/docs, and fix this section.

Real top-level layout: `docs/` (including `docs/ADR/`),
`libs.tech/` and `libs.ref/` (tool-specific technology files),
`models/` (compact-model definitions plus per-corner parameter cards),
`cells/` (the six primitive devices, each with `layout`/`symbol`/
`extracted`/`spice`/`veriloga`/`verilog`/`liberty`/`tests` views),
`drc/`, `lvs/`, `pex/` (generated final-format verification decks),
`rules_db/` (the program-format source of truth those decks are
generated from), `scripts/` (including `scripts/pdk_wizard/` and
`scripts/eda_tools.py`), `examples/`, `tests/`. No `technologies/`
plugin directory or per-technology subtree (reram/, cbram/, pcm/,
ferroelectric/) exists yet -- the single virtual six-layer process in
`libs.tech/` is all there is so far.

`rules_db/` is the single source of truth for layers, design rules,
extraction/PEX parameters, device-recognition rules, and
device-to-compact-model bindings (program format: full metadata, not
just the bare value a tool needs). `scripts/pdk_wizard/` (run with
`python3 wizard.py` from the repository root, `openmempdk/`) is its GUI editor, a Tkinter
app with these tabs, in order: By Element, Overview, Layers, Design
Rules, Extraction Rules, Devices, Symbol, Extracted, Device Models,
Models, Parameter Cards, Toolchain, Docs. By Element is first
deliberately (ADR 0012) -- it is the per-device starting point:
**New**/**Remove** buttons create or delete an element (its
`rules_db/devices.yaml` entry, plus, for New, a scaffolded
`cells/<device_id>/<view>/` directory tree, asking native-vs-
hierarchical first via `gui/new_element_wizard.py`), and every view a
device has -- including `lef`/`spice`/`veriloga`/`verilog`/`liberty`/
`tests`, which have no dedicated tab at all -- gets an **Edit** and/or **Load
from file...** button right on its card (`gui/file_view_dialog.py`),
the mechanism for linking an externally-produced, tool-readable file
into the PDK. Saving from the wizard regenerates
every downstream file `rules_db/` derives (`openmempdk.lyp`, the
KLayout layer map, the foundry-handoff CSVs, `drc/rules.drc`,
`pex/rules.tcl`, the `lvs/` device-mapping files) in one atomic action.

Compact models (`models/<name>.{spice,va}` -- equations, corner-
independent) and their per-corner parameter cards (`models/<corner>/
<name>.{spice,va}` -- values only, `tt`/`ff`/`ss`/`mc`), and a device's
`extracted` view (`cells/<device>/extracted/<device>.tcl` -- the real
LVS extraction procedure) and `symbol` view (`cells/<device>/symbol/
<device>.sym`, xschem format) are real, hand-authored text, never
generated from a schema -- this was learned the hard way across
several corrected drafts that tried to hard-code equations or
extraction logic into Python instead. Do not reintroduce that mistake;
see docs/ADR/0004, 0005, and 0006 before building anything that
generates a model's equations, an extraction algorithm, or a symbol's
raw geometry from code.

`docs/ADR/` (0001 through 0017, `docs/ADR/README.md` is the index) is
the authoritative record of *why* the repository is shaped this way --
read it before assuming an architectural question is still open. In
order: 0001 project philosophy and repository architecture; 0002 the
rule database and PDK Wizard; 0003 device-recognition rules (custom
devices); 0004 compact-model linkage (model definition vs. parameter
card vs. device-to-model binding, kept strictly separate); 0005 LVS
extraction procedures as real, hand-authored text; 0006 `extracted` as
a per-cell view, not a separate `lvs/` concern; 0007 the FOSS EDA
toolchain (`docs/eda-toolchain.md`) and the standalone
`scripts/eda_tools.py` checker the wizard's Toolchain tab calls into;
0008 an EDA-toolchain coherence audit, run once with no EDA tools
available (static analysis only) and later re-verified with real
xschem/ngspice/Magic/KLayout/Netgen/OpenVAF (paths already in
`~/.bashrc`); 0009 (**Superseded by 0010**) first scoped Yosys digital
synthesis to `MEM1T1R`/`MEMXBAR` only, after a real Yosys 0.67 build
flatly rejected `MEM`'s `real`-typed state register as a syntax error
(not just "won't synthesize") -- its finding that a continuous
resistive state has no gate-level representation still holds; 0010
corrects the conclusion drawn from it: probing `MEM1T1R`'s WL-gated
access against real Yosys found switch-level primitives (`tranif1`)
don't even parse, a cross-coupled `bufif1` pair synthesizes to a
silently *empty* netlist (0 gates extracted, despite no error), and a
one-directional tri-state buffer only maps to a real cell
(`$_TBUF_`) under a target-specific flow (`synth_ice40`) this
repository has no ASIC equivalent of -- so **no primitive's own
`verilog` view is ever a Yosys synthesis target**, `MEM1T1R`/`MEMXBAR`
included; both are memory macros, blackboxed via their `liberty` view
by not-yet-built peripheral logic (decoders, write drivers), the same
way any real digital-PDK bitcell/array is. Every ADR-0008 finding is
now fixed and tool-verified,
including the one it left open (no digital-sim tool installed to
verify a digital testbench against): `cells/MEM/tests/test_mem.v` now
runs clean under real Icarus Verilog 14.0 (which itself doesn't accept
`!==` on `real` operands -- use `!=`); 0011 gives `MEM1T1R` its first
real, Magic-verified extraction: `cells/MEM1T1R/layout/mem1t1r.mag`
instantiates `cells/MEM/layout/mem.mag` as a Magic sub-cell
(hierarchical composition, per `rules_db/devices.yaml`'s
`extraction_type: hierarchical`) rather than a native device rule --
a native `device subcircuit MEM1T1R MEMVIA M2 M1` rule was tried first
and worked in isolation, but collided with the plain `MEM` rule
matching the same overlap region, double-extracting the same geometry
as both devices; hierarchy has no such collision and matches what the
schema already declared. `examples/mem1t1r_layout_to_lvs/` is a real,
passing Netgen LVS run ("Circuits match uniquely"), deliberately
scoped to layout hierarchy/wiring only -- not full electrical
equivalence to `cells/MEM1T1R/spice/mem1t1r.spice`'s real
`SSEL`-switch topology, which this six-layer process has no layer set
to represent physically. The same pattern was then extended to
`MEMPAR` and `MEMXBAR` (both real, Magic-verified, passing Netgen LVS
-- `MEMXBAR`'s a small two-instance demonstration, not yet a real
`Rows`/`Columns` array) -- both are safer cases than `MEM1T1R` since
parallel/aggregate-bus composition only ever ties same-layer pins
together. `MEMSER`/`MEMANTI` remain genuinely **blocked**: both need
a real `M1`<->`M2` via bridge between two different `MEM` sub-cell
instances, and `openmempdk.tech`'s `connect` section (empty) does not
make `MEMVIA`/`MEMVIA_CONTACT` actually bridge the two planes under
extraction -- confirmed twice, with different techniques; root cause
narrowed to either the empty `connect` section or a missing
`planeorder` (Magic warns about the latter on every extraction
against this tech file), not fully isolated. See ADR 0011's amended
Future Work; 0012 makes the By Element tab the wizard's per-device
starting point (New/Remove Element, and Edit/Load-from-file on every
freestanding view) -- the concrete answer to the "does the wizard
architecture allow linking predefined files into the PDK" question:
confirmed `exporters.py` writes real data out to
`docs/foundry_handoff_template/` but nothing reads content back in,
and that none of `layout`/`spice`/`veriloga`/`verilog`/`liberty` has a
wizard tab at all, so `gui/file_view_dialog.py`'s `load_file_into` is
the first place the wizard can copy an externally-produced,
tool-readable file into a device's structure at all, on any of those
five views plus `symbol`; 0013 adds `lef` as a 9th per-cell view -- a
real, hand-authored LEF *abstract* (`MACRO`/`PIN`/`PORT`) for the
"predefined cell" case (black-box layout, full simulation models,
real symbol) -- after finding that generating one automatically
segfaults a real Magic 8.3.678 build against this repo's own tech file
(reproducible, bisected to a single `routing M1 M1` line in a missing
`lef` tech-file section; reverted immediately), while a hand-authored
LEF `lef read`s cleanly against the real, unmodified tech file. The
New Element wizard gained an optional Step 3 to bulk-link `lef`/
`layout`/`symbol`/`spice`/`veriloga` at once for exactly this case.
0014 packages that same per-cell view content (plus `models/`) into a
real, populated `libs.ref/openmempdk_pr/` -- the actual open_pdks
on-disk format, not just the wizard-managed `rules_db/`-derived
artifacts -- via `scripts/export_open_pdks.py`, after real Magic/xschem
verification found three formats need a real content rewrite (not just
copy-and-rename) to stay internally simulatable once packaged: a
hierarchical device's `.mag` `use <subcell>` reference, a `.spice`
file's `.subckt`/hierarchical-instantiation names, and cross-device
`.include` paths.
Fixed: a broken `.include` across six `.spice` decks; a symbol pin
order mismatched against `.subckt` port order for five of six devices;
corner/Monte-Carlo parameter forwarding (verified differing results
tt/ff/ss for MEM/MEMANTI/MEM1T1R) plus four more real ngspice bugs
found while verifying it (`limit()` silently wrong, `agauss()`
delimiter, string-valued `PARAMS:` unsupported, a zero-device `.subckt`
crashing ngspice); a `transition()` call OpenVAF doesn't implement;
`openmempdk.lyt`'s `<connectivity>` block (a real XML parse error);
`drc/rules.lydrc`'s extension itself being wrong (renamed to
`drc/rules.drc`). Two much bigger findings, resolved in full: (a)
symbol pins used `P` lines, which are not a real xschem primitive at
all -- a symbol built from them netlists with **zero pins**, confirmed
against a real xschem 3.4.7 build; every `.sym` file in the repository
likely never actually worked in real xschem before this ADR. Fixed
repository-wide (`symbol_format.py` rewritten to real `B`-box pin
syntax, all six symbols regenerated). (b) `openmempdk.tech` didn't load
in real Magic at all and, once it did, couldn't represent the
repository's own layout geometry or recognize any device -- fixed in
stages (real Magic 8.x block format; separate planes per overlapping
layer; `<< labels >>` not `<< TEXT >>`, wrong in all 11 `.mag` files;
`mem.mag` redrawn to genuinely overlap; a working
`device csubcircuit MEM M2 M1` extraction rule found after two wrong
guesses), each verified against the real Magic build. `lvs/setup.tcl`,
used unmodified, now drives a real, passing Netgen LVS comparison.
Two real, reproducible example workflows exist as proof:
`examples/mem_layout_to_simulation/` and
`examples/mem_layout_schematic_lvs/` (layout -> extraction ->
simulation, and layout -> schematic -> LVS -> simulation, both using
the real toolchain end to end). See ADR 0008 for the full findings and
Future Work.

The Toolchain tab's "Launch..." button (`eda_tools.LaunchGuidance`/
`resolve_launch`) starts an already-found tool as a real, detached
process, after the same explicit per-click confirmation "Install now"
uses. Magic and KLayout launch already pointed at this PDK's real
technology file and layer-properties file respectively (verified real
invocations -- `tech load <path> -override`, `-l <lyp file>`); xschem
launches from the repository root (no repository-wide symbol library
path exists to pre-configure); every other tool still launches, just
as a bare binary. Building this also found a real bug, now fixed:
`exporters.drc_deck()`'s generated `report(...)` call only ever took
one argument, which -- verified against a real KLayout 0.30 batch
run -- silently discards every violation a rule genuinely catches (no
`.lyrdb` written, no error, exit code 0); it now always includes a
real output path (`$output || "drc_results.lyrdb"`, still honoring a
`-rd output=<path>` override). See `tutorial/walkthrough.tex`'s DRC
section for this caught live, on an intentionally too-narrow test
shape, before and after the fix.

`MEM`'s compact model (`models/mem.spice`, `cells/MEM/veriloga/mem.va`)
now has real `dx/dt` switching dynamics -- a linear threshold-switching
model with a Joglekar window function (the same shape used by
widely-cited memristor SPICE macromodels: Biolek et al. 2009, the
TEAM/VTEAM family), not a fit to any specific device. State is a real
capacitor-integrator in the SPICE view (real ngspice-verified: a
genuine pinched hysteresis loop under a sinusoidal transient) and a
real `idt()` integral in the Verilog-A view (real-OpenVAF-compiled;
OSDI *runtime* instantiation syntax wasn't pinned down, see TODO.md).
This changes what simulating `MEM` means: a bare `.op`/`.dc` no longer
reads `InitialState` back directly (the state settles to whatever
fixed point the model's internal, numerical-only leak resistor
implies at true DC, not the declared initial condition) --
`.tran ... UIC` does, the same as any real dynamic memristor SPICE
macromodel. `examples/mem_layout_to_simulation/` and
`examples/mem_layout_schematic_lvs/` were updated (a real, in-dead-zone
`0.5V` read, not the old `.op` at `1.0V`) and re-verified accordingly.

`libs.ref/openmempdk_pr/` is now a real, populated open_pdks-format
packaged PDK -- the concrete answer to "the wizard lets you author
technology data, but does it ever get saved in the real open_pdks
format?" (it didn't; `libs.ref/` was previously documented as
"packaging placeholders"). `scripts/export_open_pdks.py` packages every
real view under `cells/<device>/<view>/*` and every compact model under
`models/` into `libs.ref/openmempdk_pr/{mag,xschem,spice,veriloga,
verilog,lib,lef,extracted,tests}/`, under the real open_pdks
library-exchange naming convention (`openmempdk_pr__<device>
[__<corner>].<ext>`) -- real, regenerated copies, never hand-edited, the
same discipline `exporters.py` already applies to its own outputs.
Packaging is not a plain copy-and-rename for every format: real Magic/
xschem verification (during design, and via a new packaged-tree tier in
`scripts/check_cell_coherence.py`) found a hierarchical device's `.mag`
`use <subcell>` reference, a packaged `.spice` file's `.subckt`/
hierarchical-instantiation names, and cross-device `.include` paths all
need a real, mechanical content rewrite to stay resolvable once the
per-device-nested `cells/` tree becomes a flat packaged one -- confirmed
with a real end-to-end `ngspice` simulation running purely against the
packaged tree (no `cells/`/`models/` reference at all). See
[ADR 0014](docs/ADR/0014-open-pdks-format-packaging.md). The Toolchain
tab now has a real "Package as open_pdks..." button (plus an "Also
remove stale files" checkbox) wired to it, calling
`export_open_pdks.export_all()`/`clean_stale()` in-process -- the same
footing as `exporters.export_all()` in `File > Save`, since packaging
involves no external tool, unlike Install/Launch.
`examples/mem_packaged_layout_to_simulation/` chains a real Magic
extraction and ngspice simulation purely against the packaged tree
(ADR 0014 had verified each half separately) -- found one more real
gap doing so: `libs.tech/`'s extraction rule still hardcodes the bare
`MEM` name (deliberately out of ADR 0014's renaming scope), which
doesn't match the packaged `openmempdk_pr__mem` subckt; the example's
`run.sh` bridges this with a small, documented adapter subckt, and
reproduces `examples/mem_layout_to_simulation/`'s own value exactly.

[ADR 0015](docs/ADR/0015-flatten-libs-tech.md) flattens
`libs.tech/openmempdk/{magic,klayout,netgen,lef}/` to
`libs.tech/{magic,klayout,netgen,lef}/` -- dropping the redundant
`openmempdk/` nesting level (this repository's root already *is* the
PDK variant, the way a real installed `$PDK_ROOT/sky130A/` is), per
real, fetched `fossi-foundation/open-pdks` `sky130/Makefile.in`
evidence (`MAGICTOP = libs.tech/magic`: the directory is flat, but the
staged file keeps the PDK's own name, e.g. `sky130A.tech` -- so
filenames here stay `openmempdk.tech`/`openmempdk.magicrc`/etc.
unchanged, only the directory nesting moves). Found two real bugs a
literal-substring grep for the old path could never catch, since
neither file's affected line contains that substring at all: Netgen's
`openmempdk_setup.tcl` computed its own repo root via a
`file join $setup_dir .. .. ..` (three levels), which needed to become
two after flattening (verified against real `realpath` arithmetic);
`libs.tech/magic/README.md` had the same one-level-too-deep relative
ADR link. `scripts/eda_tools.py`, `exporters.py`,
`check_cell_coherence.py` (including its split-string-literal path
form), `test_eda_tools.py`, all 6 `examples/*/run.sh`, and the
`tutorial/sim/magic_view/*.tcl` view scripts were all updated to match;
the three real source-file comments this touched
(`cells/MEM1T1R/extracted/mem1t1r.tcl`, `cells/MEMXBAR/extracted/
memxbar.tcl`, `cells/MEMSER/spice/memser.spice`) were fixed at the
source and `libs.ref/openmempdk_pr/` regenerated to propagate, never
hand-edited directly.

[ADR 0016](docs/ADR/0016-openpdkcreator-tool-identity.md) renames the
project/tool itself to **OpenPDKCreator**, after a real, dedicated
inventory of every `OpenMemPDK`/`openmempdk` occurrence found that most
of the repository's own prose described the tool and the demo PDK it
ships as the same thing (e.g. the old `README.md`: *"OpenMemPDK is an
open-source process design kit..."* -- true of the demo content, false
of the wizard/toolchain infrastructure that authors it). `openmempdk`
keeps its own name as the specific, real memristor PDK this repository
ships and continues to develop -- no technology file, packaged artifact,
or Magic-internal tech identifier was renamed, and neither was the
repository's own top-level directory (it keeps serving double duty as
`openmempdk`'s own `$PDK_ROOT` entry, per ADR 0014/0015's own rationale;
renaming it would also have broken the container's hardcoded
`/foss/designs/openmempdk` working directory and every `tutorial/sim/*`
fixture's hardcoded absolute path). Sentences that conflated the two
were rewritten, not mechanically substituted, so nothing ships a false
claim about what the tool is.

[ADR 0017](docs/ADR/0017-multi-project-support-and-open-pdks-import.md)
adds real multi-project support and a real, honestly-bounded importer
for external open_pdks-format PDKs. Every non-default project lives as
one self-contained subtree, `projects/<name>/{rules_db,cells,models,
libs.tech}/` -- `openmempdk` itself is untouched, staying exactly where
it is today at the repository root. `scripts/pdk_wizard/project_paths.py`
(new) is the single, authoritative definition of that convention
(`resolve`/`activate`), shared by the wizard (`python3 wizard.py
--project <name>`, threaded through `gui/app.py`) and the new
`scripts/import_open_pdks.py`. `activate()` reassigns the seven
`gui/*.py` module-level `CELLS_DIR`/`REPO_ROOT`/`MODELS_DIR` constants
found by a dedicated survey -- the same mechanism
`scripts/pdk_wizard/tests/test_gui.py`'s own `_isolated_wizard_app`
already proved correct for test isolation, made real and permanent (but
deliberately skipped for the *default* project specifically so it can
never clobber that same test isolation -- a real bug caught by running
the full suite, not assumed safe). `completeness.overview()` gained a
`root` parameter for the same reason (its old bare default silently
scanned `openmempdk`'s own tree regardless of which project was active).
`File > Save` only regenerates final-format tech files
(`exporters.export_all()`) for the default project; a non-default
project's `rules_db/*.yaml` is still written, with a clear status-bar
message explaining why the rest is skipped.

`scripts/import_open_pdks.py` was verified against a real, fetched
subset of IHP's own open-source SG13G2 PDK (`github.com/IHP-GmbH/
IHP-Open-PDK`), not assumed: its real `.lyp` (377 real layer entries,
confirmed byte-accurate after import), a handful of real Magic tech/
`.tcl` files, real KLayout DRC rule-deck files, and its real GDS-only
`libs.ref/sg13g2_pr/` (no per-device split -- linked as a single
technology-level reference file, honestly reported as such rather than
fabricating a split). The best-effort design-rule extraction correctly
pulled 5 real rules with real, byte-accurate numeric values (cross-
referenced against IHP's own JSON config by variable name) and
correctly skipped 3 real composite-check constructs it can't reliably
parse, each reported by exact file:line -- verified by hand against the
real source, not just "didn't crash." A real bug was caught this way
during development: the value-variable-to-JSON-key indirection was
computed but never actually used, silently leaving every extracted
rule's `value` as `None` until the mismatch was noticed and fixed by
comparing extracted output against the real JSON file directly.

The import script is now also wired into the wizard GUI itself: the
Toolchain tab's "Import PDK..." button (`gui/import_pdk_dialog.py`,
`ImportPdkDialog`) collects the external PDK root, project name,
optional `libs.ref` family, and a dry-run checkbox, then calls
`import_open_pdks.run_import` in-process after an explicit
confirmation naming exactly what will happen -- the same footing
"Package as open_pdks..." already established. Verified for real
inside the container: a dry-run against the same real IHP scratch data
above wrote nothing and showed the identical summary the CLI itself
prints; a real (non-dry-run) run wrote real files under
`projects/<name>/`; the `"openmempdk"` name guard correctly refuses to
import over the default project. This was deliberately deferred out of
ADR 0017's original pass (the user chose to verify the import logic
standalone first); see that ADR's Future Work for the full story.

`scripts/pdk_wizard/tests/` is a real, isolated, stdlib-only automated
test suite (210 tests as of this writing, verified passing under a real
Tk/Xvnc display inside the IIC-OSIC-TOOLS container): `python3 -m unittest
discover -s scripts/pdk_wizard/tests -t scripts -v` from the repository
root. See `scripts/pdk_wizard/tests/README.md` for what's covered
and its isolation discipline (nothing in it may write to the real
repository).

`session.md` is a fuller, more narrative day-to-day resume snapshot of
recent work; this section is the condensed version meant to survive
longer without going stale. `TODO.md` is the actionable checklist of
what's not done yet, kept short on purpose -- it points at the ADRs
and `session.md` for the reasoning behind each item rather than
repeating it. Update all three when any goes out of date.

-------------------------------------------------------------------------------
SPECIFICATION DIRECTORY
-------------------------------------------------------------------------------

The specification is the authoritative source.

It should eventually become a complete technical manual.

Approximately 250–400 pages.

Every implementation should reference the specification.

-------------------------------------------------------------------------------
DOCUMENTATION
-------------------------------------------------------------------------------

Every directory has

README.md

Every module documents

Purpose

Responsibilities

Interfaces

Dependencies

Future work

Never leave undocumented files.

-------------------------------------------------------------------------------
CODING STYLE
-------------------------------------------------------------------------------

Readable code.

Small modules.

Single responsibility.

No duplicated logic.

No magic numbers.

Comment assumptions.

Document TODOs.

-------------------------------------------------------------------------------
WHEN IMPLEMENTING
-------------------------------------------------------------------------------

Before writing code

think about architecture.

Before adding files

think about dependencies.

Before adding dependencies

consider whether they are really necessary.

Always ask

"Will this still make sense in five years?"

-------------------------------------------------------------------------------
WHEN GENERATING CODE
-------------------------------------------------------------------------------

Prefer complete modules over snippets.

Generate production-quality documentation.

Use realistic syntax.

Follow existing conventions used by

Sky130

OpenROAD

Magic

KLayout

Netgen

Avoid inventing formats unless necessary.

-------------------------------------------------------------------------------
WHEN WRITING DOCUMENTATION
-------------------------------------------------------------------------------

Write like an engineering specification.

Not like a tutorial.

Use

MUST

SHOULD

MAY

where appropriate.

Document assumptions.

Document future work.

Explain architectural rationale.

-------------------------------------------------------------------------------
LONG-TERM ROADMAP
-------------------------------------------------------------------------------

The 12-phase list below is the original bootstrap-prompt aspiration and
has not been actively tracked since. docs/roadmap.md is the maintained,
authoritative roadmap (four consolidated phases, each with "Done:" notes
against what has actually shipped -- currently: rules_db/-based
authoring for layers/design rules/extraction parameters, phase 1 and 3
respectively). Check docs/roadmap.md for current status; treat the list
below as historical context for the original scope, not a live tracker.

Phase 1

Repository architecture

Phase 2

Technology files

Phase 3

Layer definitions

Phase 4

DRC

Phase 5

LVS

Phase 6

PEX

Phase 7

PCells

Phase 8

Compact models

Phase 9

Crossbar generators

Phase 10

Reference designs

Phase 11

OpenROAD integration

Phase 12

OpenLane integration

-------------------------------------------------------------------------------
SUCCESS CRITERIA
-------------------------------------------------------------------------------

The project succeeds when a researcher can

install the repository

draw a memristor layout

pass DRC

pass LVS

extract a SPICE netlist

simulate analog circuits

simulate digital circuits

generate crossbars

publish reproducible research

without modifying the framework.

-------------------------------------------------------------------------------
YOUR ROLE
-------------------------------------------------------------------------------

You are not merely writing code.

You are helping build a reusable engineering platform.

Every contribution should improve

clarity

modularity

documentation

maintainability

or interoperability.

Whenever you implement something, assume hundreds of researchers may eventually depend on it.

Design accordingly.

## -----------------------------------------------------------------------------

## ARCHITECTURE DECISION RECORDS (ADR)

## -----------------------------------------------------------------------------

One of the primary goals of OpenPDKCreator is to remain maintainable over many years
and across many contributors (both human and AI).

To achieve this, every significant architectural decision MUST be recorded as an
Architecture Decision Record (ADR).

Architecture decisions are considered part of the project's specification.

The ADR directory is

```
docs/
└── ADR/
```

The numbering is sequential.

Example of the *naming convention* only -- these are illustrative
titles from this repository's original bootstrap prompt, not the real
ADRs. The actual, current ADR set is 0001 through 0007 and covers
different topics entirely; see docs/ADR/README.md for the authoritative
index, and CURRENT STATE above for a one-line summary of each.

```
0001-project-philosophy.md
0002-logical-vs-technology.md
0003-six-primitive-devices.md
0004-crossbars-as-first-class-cells.md
0005-pcell-first-design.md
0006-drc-placeholders.md
0007-layer-stack.md
0008-extraction-architecture.md
0009-compact-model-api.md
0010-technology-plugin-interface.md
...
```

Every ADR MUST contain the following sections.

# Title

Short descriptive name.

# Status

One of

* Proposed
* Accepted
* Superseded
* Deprecated

# Date

ISO-8601 format.

# Context

Describe the engineering problem.

Explain why a decision is required.

Reference related ADRs where appropriate.

# Decision

Describe exactly what has been decided.

Use normative language when appropriate.

State assumptions explicitly.

# Alternatives Considered

Document the most important alternative approaches and explain why they were rejected.

Never assume the chosen solution was the only possible one.

# Consequences

Describe both advantages and disadvantages.

Explain expected impact on

* repository organization
* interoperability
* maintainability
* performance
* extensibility

# Future Work

Document possible future revisions.

Identify assumptions that may later change.

---

## WHEN TO CREATE AN ADR

An ADR MUST be created whenever a change affects one or more of the following:

• repository structure

• public APIs

• directory layout

• primitive definitions

• technology interfaces

• file formats

• naming conventions

• layer definitions

• extraction algorithms

• DRC methodology

• LVS methodology

• compact model interfaces

• PCell interfaces

• supported EDA tools

• plugin architecture

• coding standards

Small implementation details do NOT require ADRs.

---

## AI CONTRIBUTOR POLICY

Before making a significant architectural change, first determine whether an
existing ADR already covers the topic.

If an ADR exists:

* follow it unless explicitly instructed otherwise.

If no ADR exists:

* propose a new ADR before changing the architecture.

Never silently modify the architecture of the repository.

Architecture evolves through documented decisions, not through incremental code
changes.

---

## SPECIFICATION HIERARCHY

When multiple sources describe the project, they have the following order of
authority:

1. ADRs (Architecture Decision Records)
2. Architecture Specification
3. Technology Specifications
4. API Specifications
5. Repository Documentation
6. Source Code Comments

If a conflict exists, the higher-level document takes precedence.

---

## LONG-TERM OBJECTIVE

The ADR collection should become a complete engineering history of OpenPDKCreator.

A contributor joining the project years later should be able to understand not
only how the system works, but why every major architectural decision was made.

This institutional knowledge is considered one of the project's most valuable
assets and should be preserved with the same care as the source code itself.
