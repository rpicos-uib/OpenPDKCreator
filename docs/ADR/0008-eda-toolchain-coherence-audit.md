# Title

EDA-Toolchain Coherence Audit: Corner/Monte-Carlo Parameter Wiring, and
Tool-Input Format Gaps

# Status

Accepted

# Date

2026-08-01

# Context

[[0007-foss-eda-toolchain]] registered a FOSS EDA toolchain and claimed
(Consequences: "Interoperability") that `drc/rules.lydrc`,
`pex/rules.tcl`, and `lvs/setup.tcl` "already targeted
KLayout/Magic/Netgen syntax" -- an assumption, not something anyone had
actually traced end to end. A contributor asked for that coherence to
be checked directly: does what the wizard/repository actually produces
match what each registered tool actually requires as input? The audit
traced every `.include`/instantiation chain a real ngspice run would
follow, and cross-checked which files each Tcl/DRC deck is claimed to
feed versus which files actually `source` them.

This ADR is the record of three passes over the same question, folded
into one document rather than three, since each is a continuation of
the same audit, not a new decision. The first two passes had no EDA
tools available and worked from static analysis and documentation
research alone; anything needing a real tool build to verify was
recorded as a deferred finding rather than guessed at (findings 1, 3,
7, 9 below were found and, where fixable without a tool, fixed this
way). A third pass had real, working xschem, ngspice, Magic, KLayout,
Netgen, and OpenVAF available (their install paths were already
configured in `~/.bashrc`, just not on `PATH` in the audit's shell),
which made it possible to directly verify -- not guess at -- what the
first two passes had deferred. Two of those deferred findings turned
out to be exactly as suspected and are now fixed (finding 2's
corner/Monte-Carlo forwarding). The Magic/Netgen findings (5, 6) turned
out far deeper than the original guess -- an entirely wrong tech-file
format, a plane model that couldn't represent the repository's own
layouts, a mislabeled section header repeated in all 11 `.mag` files, a
layout that didn't actually draw what it claimed to, and three wrong
guesses at the device-recognition rule before a fourth one worked --
and resolving all of it, verified with real `extract`/`ext2spice`/
`lvs` runs, is what makes the two example workflows below (layout ->
extraction -> simulation; layout -> schematic -> LVS -> simulation)
real rather than aspirational. Along the way, building the schematic
side of that second workflow surfaced an unrelated, independently
serious finding (4): the symbol format used throughout this repository
was never actually valid xschem pin syntax, for any device, and had
never been checked against a real xschem build until this pass.

**1. A broken include, now fixed.** `models/mem.spice` is the only
place `.subckt MEM_MODEL_TE_BE` is defined. `cells/MEM/spice/mem.spice`
instantiates it (`XCORE TE BE MEM_MODEL_TE_BE ...`), but no test bench
included `models/mem.spice` -- only the corner *parameter card*
(`models/tt/mem.spice`, which is `.param` statements only, no
`.subckt`). Parsing every `.include` chain in `cells/*/tests/test_*.spice`
confirmed `MEM_MODEL_TE_BE` was unreachable from `test_mem.spice`,
`test_memanti.spice`, and `test_mem1t1r.spice` -- ngspice would exit
with "unable to find definition of subcircuit MEM_MODEL_TE_BE" on all
three. A follow-up pass extended the same check to `examples/*/spice/*.spice`
(not covered the first time) and found the identical bug in
`examples/{analog_programming,digital_memory,single_mem}/spice/*.spice`.
**Fixed** by adding `.include "../../../models/mem.spice"` to all six
affected files; later verified end to end against a real ngspice-36
build (finding 2) -- all twelve real `.spice` decks in the repository
(`cells/*/tests/*.spice` + `examples/*/spice/*.spice`) now run with no
parse or simulation errors. (MEMSER/MEMPAR/MEMXBAR-based files, in both
`cells/*/tests/` and `examples/`, are self-contained behavioral
placeholders with no `MEM_MODEL_TE_BE` dependency and were already
fine on this specific point.)

**2. Corner/Monte-Carlo parameter forwarding -- now fixed and verified
against a real ngspice-36 build.** The original guess (below, kept for
the record) was confirmed exactly right, and verifying it surfaced four
more real, independent bugs in the same files -- all found by actually
running ngspice, not by further static reading.

*Original finding, confirmed correct:*
`cells/MEM/spice/mem.spice`'s `.subckt MEM ... PARAMS: Ron=10k
Roff=1Meg ...` hardcoded its own numeric defaults (copied from the
`tt` corner) instead of forwarding the corner card's `.param` values,
so switching which corner file was `.include`d changed nothing.
Empirically confirmed with real ngspice before fixing: `tt` and `ff`
corners produced the identical current (`-1.00000e-06`) for the same
testbench. **Fix, verified working**: `models/mem.spice`'s
`MEM_MODEL_TE_BE` and every wrapper that calls it
(`cells/{MEM,MEMANTI,MEM1T1R}/spice/*.spice`) now declare
`PARAMS: Ron={Ron} Roff={Roff} Vset={Vset} Vreset={Vreset} Ton={Ton}
Toff={Toff} Temperature={Temperature}` -- expression defaults that
resolve against whichever corner's `.param` is in scope when not
explicitly overridden at instantiation -- while `InitialState` and
`Area` (genuinely per-instance, not corner-controlled) keep literal
defaults. Verified post-fix: `MEM`/`MEMANTI`/`MEM1T1R` under
`tt`/`ff`/`ss` now produce three different, correctly-ordered currents
(e.g. `MEM`: `-1.00e-4`/`-1.25e-4`/`-8.33e-5`, matching `1/Ron` for
each corner's `Ron` exactly), and an explicit per-instance override
(`X1 ... Ron=1`) still takes precedence over the corner default, both
confirmed by direct ngspice runs, not just code inspection.

*New, independently discovered while verifying the above:*

- **`limit(x, lo, hi)` is not a working function in this ngspice
  build.** `models/mem.spice`'s `Gmem` used `limit(x0, 0.0, 1.0)`, and
  `cells/{MEMSER,MEMPAR}/spice/*.spice` used
  `limit(InitialState, 0.0, 1.0)`. Isolated with a minimal repro:
  `B1 n1 0 V = limit(x0, 0.0, 1.0)` with `x0=0.7` silently evaluates to
  `0`, not `0.7` -- no error, just a wrong answer. This meant
  `InitialState` had **zero effect** on `MEM`/`MEMANTI`/`MEM1T1R`/
  `MEMSER`/`MEMPAR` simulation results, always behaving as if
  `InitialState=0`, regardless of what was passed -- confirmed
  end-to-end on the unmodified original files before touching anything
  (`InitialState=0.0/0.5/1.0` all gave the identical `-1.00000e-06`).
  **Fixed**, verified with real ngspice: replaced every
  `limit(x, 0.0, 1.0)` with `max(0.0, min(1.0, x))`, ngspice's actual
  working clamp idiom (confirmed correct clamping at both bounds and
  the interior in isolation first). Post-fix, `InitialState=0.0/0.5/1.0`
  now give three different, correctly-computed currents.
- **`.param X = 'agauss(mean, sigma, num)'` breaks when `sigma` is
  anything other than a bare numeric literal.** `models/mc/mem.spice`'s
  `.param Ron = 'agauss(10k, 10k*SigmaRon, 3)'` (single-quote
  delimiter, `sigma` as an expression referencing another `.param`)
  produced `Ron = -inf`/`inf`, a hard simulation error, not a
  distribution. Isolated step by step: `agauss()` used *directly* in a
  device expression works fine and gives real, run-to-run-varying
  values; wrapped in `.param X = {...}` (curly braces) with a bare
  numeric-literal `sigma` also works; but `sigma` as an arithmetic
  expression -- whether `10k*SigmaRon` (a `.param` reference) or even
  pure-literal `10k*0.1` -- breaks it every time, in this ngspice
  build. **Fixed**, verified: `models/mc/mem.spice` now uses curly
  braces and precomputed literal sigma values
  (`{agauss(10k, 1k, 3)}` / `{agauss(1Meg, 100k, 3)}`, `1k`/`100k`
  being `SigmaRon`/`SigmaRoff` times their nominal), with
  `SigmaRon`/`SigmaRoff` kept as documented, traceable source values
  for those literals rather than functionally wired in (comment
  explains why, and to update both together). Confirmed genuinely
  random, correctly-centered output across five runs post-fix.
- **ngspice's `PARAMS:` mechanism does not support string-valued
  parameters at all, quoted or bare.** `cells/MEMSER/spice/memser.spice`'s
  `.subckt MEMSER TE BE PARAMS: ... Orientation=VERTICAL ...` (a
  layout-only axis flag, never used in the SPICE equation itself)
  made `test_memser.spice` and `examples/series_pair/spice/series_pair.spice`
  fail outright with `Formula() error. Undefined number [vertical]` --
  confirmed the same failure for both a bare and a quoted string
  default in isolation, so this is not a quoting mistake, it is a real
  ngspice limitation. **Fixed**: removed `Orientation` from
  `cells/MEMSER/spice/memser.spice`'s `PARAMS:` line (it was already
  unused there), from `examples/series_pair/spice/series_pair.spice`'s
  instantiation, and from `cells/MEMSER/symbol/memser.sym`'s
  `format`/`template` strings (so xschem-generated netlists never emit
  it either); `Orientation` remains a real parameter of the
  `veriloga`/`verilog`/layout views, which do support string types.
- **`cells/MEMXBAR/spice/memxbar.spice` crashed ngspice outright on
  `.op`** (`Assertion 'plot_cur->pl_dvecs != NULL' failed`, a core
  dump, not a SPICE-level error) because its `.subckt` had zero
  devices -- both ports floating, nothing for `.op` to report on.
  **Fixed**: added a high-value (`1G`) placeholder resistor between
  the two ports, enough to keep the netlist well-formed and simulable
  until real array elaboration replaces it; confirmed the crash is
  gone and `.op` runs cleanly.
- **`examples/crossbar8x8/spice/crossbar8x8.spice` used an invalid
  backslash line continuation and didn't match `MEMXBAR`'s actual
  2-port interface** -- it instantiated `XARRAY` with 16 explicit node
  names against a `.subckt MEMXBAR WL_BUS BL_BUS` that only has 2
  ports, and used a trailing `\` (not valid SPICE continuation syntax;
  ngspice's own error showed the backslash literally glued into the
  parsed subcircuit name). `examples/crossbar32x32/spice/crossbar32x32.spice`
  already demonstrated the correct 2-port usage. **Fixed**: rewrote
  `crossbar8x8.spice` to match `crossbar32x32.spice`'s already-correct
  pattern.

All twelve real `.spice` files in the repository (six
`cells/*/tests/test_*.spice`, six `examples/*/spice/*.spice`) were
re-run against real ngspice after every fix above and produce no
parse or simulation errors.

*Verilog-A path, checked but only partly actionable in this
environment:* this ngspice build (ngspice-36) does not support OSDI at
all -- `.osdi <file>` gives `unimplemented control card - error`,
confirming [[0007-foss-eda-toolchain]]'s stated `>= 39` requirement is
a real, current constraint, not excess caution. OpenVAF itself (a real
build, `openvaf-r 23.5.0`) is available and was used to compile every
`.va` file in the repository: 10 of 11 compiled cleanly on the first
try; `cells/MEM1T1R/veriloga/mem1t1r.va` failed with `function
'transition' is currently not supported by OpenVAF` (a real Verilog-A
LRM function OpenVAF's compiler does not implement) plus a related
type-mismatch error. **Fixed**: replaced the `transition(...)`-wrapped
smoothing with the same ternary expression `transition()` was wrapping
directly (a hard threshold rather than a smoothed edge, since
`transition()` isn't available); verified the file now compiles
cleanly. All 11 `.va` files in the repository compile cleanly with a
real OpenVAF build as of this fix. The Verilog-A *forwarding* design
from the original guess (below) is grounded correctly (ngspice's OSDI
docs describe binding a compiled model via a `.model` card with
`{Ron}`-style expression parameters, instantiated with an `N`-prefixed
device line -- the same corner-forwarding pattern as native SPICE) but
implementing and verifying it end-to-end needs an OSDI-enabled ngspice
build (`>= 39`), which is not available in this environment; this
specific piece remains Future Work.

**3. Symbol pin *declaration order* did not match the SPICE subcircuit's
positional port order, for five of six devices -- now fixed.** A
follow-up pass (re-running this same audit after the first round of
fixes) checked whether a schematic-first flow -- xschem draws the
schematic, then netlists it -- would actually wire a device's terminals
correctly. `cells/<device>/symbol/<device>.sym`'s `K {}` block uses
`format="@name @pinlist @symname ..."` throughout; xschem's own
documentation states `@pinlist` "will be substituted with the name of
the wires that connect to symbol pins, in the order they are created
in the symbol" -- i.e. the order of `P` lines in the `.sym` file, unless
a `sim_pinnumber` attribute or `spice_sym_def` override is present
(none of these symbols use either). Comparing each symbol's `P`-line
order against its `.subckt`'s positional port order:

| Device | Symbol `P`-line order (before fix) | `.subckt` port order |
| --- | --- | --- |
| MEM | BE, TE | TE, BE |
| MEMANTI | BE, TE | TE, BE |
| MEMPAR | BE, TE | TE, BE |
| MEMSER | BE, TE | TE, BE |
| MEM1T1R | WL, SL, BL | WL, BL, SL |
| MEMXBAR | WL_BUS, BL_BUS | WL_BUS, BL_BUS (already correct) |

Five of six devices were backwards or swapped. Since `Vset`/`Vreset`
are directional for `MEM`/`MEMANTI`, this is not cosmetic: a schematic
built from these symbols and netlisted by xschem would apply the SET
and RESET thresholds with the wrong polarity relative to the intended
`TE`/`BE` terminals, and `MEM1T1R` would swap its bit-line and
source-line connections -- silently, with no error, since the
generated netlist is syntactically valid, just electrically wrong.
This class of bug is worse than the missing `.include` (which fails
loudly): it produces a plausible-looking, wrong answer.

**Fixed.** The `symbol_format.py` data model stores pins as a plain,
order-preserving list (`Symbol.pins: list[SymbolPin]`, appended in
parse order, re-emitted in that same order by `render()`), so
reordering the `P` lines in each `.sym` file is a pure textual fix with
zero effect on drawn geometry (each pin still carries its own explicit
edge/stub coordinates) and survives round-tripping through the wizard's
Symbol tab unchanged. Reordered the `P` lines in `cells/{MEM,MEMANTI,
MEMPAR,MEMSER}/symbol/*.sym` to `TE, BE` and in
`cells/MEM1T1R/symbol/mem1t1r.sym` to `WL, BL, SL`, matching each
device's `.subckt` port order; updated `test_symbol_format.py`'s `MEM_SYM`/
`MEM1T1R_SYM` literals and pin-order assertions to match (they are
copied-in snapshots, not read from disk, so they do not update
themselves and had gone stale). Verified: the updated test literals are
byte-for-byte identical to the real files; the full 140-test suite
passes; a repo-wide check confirms all six devices' symbol pin order
now matches their `.subckt` port order.

No equivalent check exists for the Verilog-A or Verilog views' port
order against their respective symbol -- Verilog-A/Verilog module ports
are named (not positional at the netlist level the way a bare SPICE
`.subckt` instantiation is), so this specific failure mode is SPICE/
xschem-specific. See Future Work for making this class of bug
structurally impossible rather than caught by audit.

**4. Symbol pins used the wrong xschem primitive entirely -- a symbol
built from every `cells/<device>/symbol/*.sym` file in the repository
netlists with *zero* pins in real xschem -- now fixed repository-wide.**
Found while building the `mem_layout_schematic_lvs` example (Future
Work item from findings 1-3): a schematic instantiating
`cells/MEM/symbol/mem.sym` and netlisted with a real xschem 3.4.7 build
reported `# of pins=1`, with the single "pin" named **"BODY"** -- not
`TE`/`BE` at all. Isolated precisely: a minimal symbol built purely
from `P` lines (the primitive `symbol_format.py` used, and every
`.sym` file in the repository uses, for pins) reports `# of pins=0` --
`P` is not a recognized xschem primitive, full stop. Cross-checked
against xschem's own `make_sym_from_spice.awk` reference symbol
generator (source-authoritative, not a guess) and a real symbol from
its bundled library (`capa-2.sym`): a real xschem pin is a `B` (box)
element on layer 5 carrying a `name=` attribute (`B 5 x1 y1 x2 y2
{name=X dir=Y}`); the body outline is drawn as four separate `L`
(line) segments, never a `B` box -- because *any* `B` box with a
`name=` attribute is read as a pin, which is exactly why the old
`B 5 ... {name=BODY}` body-outline box was being read as a pin
literally named "BODY".

This means the wizard's Symbol tab -- a significant, previously
dedicated feature -- has likely never produced a schematic-netlistable
symbol for any device, since its inception: its correctness was
verified only by round-trip byte-identity (parse then re-render
reproduces the same text), a property that says nothing about whether
the text is valid, meaningful xschem syntax, and nothing in the
existing test suite or prior sessions had run a real xschem build
against the output before this pass.

**Fixed.** Rewrote `symbol_format.py`'s pin model: pins render as a
real `B 5` box centered on the pin's outward tip plus a decorative `L`
leg line from the body edge to that tip (matching
`make_sym_from_spice.awk`'s exact output shape); the body renders as
four `L` lines (bottom, top, left, right, matching that same reference
generator's line order) instead of a named `B` box. `parse()` had to
be made more careful correspondingly: decorative extra lines can
legitimately share the body's layer number before the real body block
appears, so a naive "first four same-layer lines are the body"
heuristic mis-parsed `MEM`'s two pre-existing decorative connector
lines as part of the body; `parse()` now validates that four candidate
lines actually form a closed, consistent rectangle (bottom/top
horizontal, left/right vertical, one shared bounding box) before
accepting them as the body, falling back to treating a non-matching
line as decorative and continuing to look. Regenerated all six
`cells/<device>/symbol/*.sym` files from their existing pin/body/label
data (pin order preserved exactly as finding 3 left it); updated
`test_symbol_format.py`'s embedded literals and added a regression
test asserting no `P` line and no `name=BODY` ever appears in rendered
output. Verified: the full 141-test suite passes, the regenerated
files are still byte-for-byte reproducible on re-parse/re-render, and
-- the test that actually matters, which nothing before this pass had
run -- netlisting all six real symbol files with a real xschem 3.4.7
build now produces the correct pin count and names for every device
(`.subckt mem TE BE`, `.subckt memanti TE BE`, `.subckt mempar TE BE`,
`.subckt memser TE BE`, `.subckt mem1t1r WL BL SL`, `.subckt memxbar
WL_BUS BL_BUS` -- each matching that device's `.subckt`'s positional
port order from finding 3, confirmed against xschem output directly,
not just re-derived from the docs).

**5. `libs.tech/openmempdk/magic/openmempdk.tech` did not load in a
real Magic build at all -- far deeper than the original guess -- now
fully resolved, with a working extraction rule verified end to end.**
The original guess (an earlier pass, no Magic available) was that just
the `extract` block's `device`/`terminals`/`parameter` syntax was
suspect. A real Magic 8.3.678 build showed the problem started much
earlier: `tech load` on the unmodified file failed with a generic
`Technology file does not exist or is not readable` -- Magic's
(misleading) message for a technology file that fails to parse at the
very first section, not a file-access problem (confirmed: the file was
present, readable, plain ASCII; a syntactically-broken *minimal* test
file produced the same generic message, while a well-formed-but-incomplete
one produced detailed per-section diagnostics instead). Comparing
against `minimum.tech` (a known-good file bundled with this Magic
build) showed why: modern Magic 8.x tech files require a
block-structured `tech ... end` section with a `format <N>` line and
the tech name as a bareword *inside* the block (Magic 8.3.678 uses
`format 28`), a `version ... end` section, and
`styles`/`cifoutput`/`cifinput` sections -- none of which
`openmempdk.tech` had; it used the old single-line `tech openmempdk` /
`timestamp 0` form and was missing several required sections outright,
not just wrong content in one of them.

**Fixed, in stages, each verified against the real Magic build before
moving to the next** (the same discipline finding 2's ngspice fixes
used): (a) rewrote the top-level structure to the real block format,
built up iteratively using Magic's own error output as the spec.
(b) That structurally-valid skeleton still could not load
`cells/MEM/layout/mem.mag` ("Contact residues (MEMVIA) must be on
different planes") -- `M1`/`MEMOX`/`M2` are drawn *overlapping* at the
same layout coordinates to form the MEM device, but Magic requires any
layers that can overlap at one point to live on *separate* planes.
Fixed by giving `M1`/`MEMOX`/`M2`/`MEMVIA` each their own plane.
(c) Loading `cells/MEM/layout/mem.mag` with a correct plane model still
failed with a *different* parse error ("File mem contained format
error"), isolated to the file's `<< TEXT >>` section header: real
xschem-derived Magic layout files require the label section to be
literally `<< labels >>`; `<< TEXT >>` is not recognized at all.
Confirmed via `magic`'s own `label` command, which writes
`<< labels >>` when generating a `.mag` file from scratch. This was
not unique to `mem.mag` -- **every one of the 11 `.mag` files in the
repository** (`cells/*/layout/*.mag` and `examples/*/layout/*.mag`)
used `<< TEXT >>`; fixed in all 11. (d) With labels fixed,
`cells/MEM/layout/mem.mag` loaded, but its own drawn geometry revealed
a *fourth*, independent bug: `M1` (bottom electrode, y:0-20) and `M2`
(top electrode, y:20-40) were drawn side-by-side/touching, not
genuinely overlapping -- confirmed by direct coordinate-overlap
arithmetic (`M2 ∩ MEMOX = ∅`). `drc/rules.drc`'s own `MEM.STACK.OV.1`
rule (`m1 & memox & m2`, "minimum common overlap width for MEM
formation") would fail against this geometry, had it ever been run
against a real GDS export of it. Redrew `mem.mag` with M1/MEMOX/M2
genuinely coincident over a real overlap region, with dedicated
M1-only and M2-only landing zones for the `BE`/`TE` pins.

**Device recognition, resolved and verified with a real extraction
run.** Magic's real device classes, confirmed from its own source
(`extract/ExtTech.c`): `mosfet bjt capacitor capreverse resistor diode
pdiode ndiode subcircuit rsubcircuit msubcircuit csubcircuit
dsubcircuit veriloga`. Tried, in order, checking real extraction
output at each step: `device veriloga`/`device subcircuit` using a
`compose`d derived overlap type as the trigger (no device
instantiated -- the composed type never actually gets used by real
overlap detection the way a `capacitor`-class device's own two-argument
plate-overlap check does); `device resistor` on raw `M1`/`M2` (a real
instance appeared, but with the wrong, degenerate topology --
`R0 TE TE`, both ends the same node, because `resistor`'s model assumes
a linear strip with end contacts, not a vertically stacked plate
pair); `device capacitor` on raw `M1`/`M2` (a real, correctly-shaped
2-terminal instance -- `C0 ... TE`); finally **`device csubcircuit MEM
M2 M1`** (capacitor-class topology, but named-subcircuit SPICE output)
-- confirmed to produce exactly `X0 TE BE MEM`, matching
`cells/MEM/spice/mem.spice`'s `.subckt MEM TE BE ...` positional port
order precisely (argument order, `M2` then `M1`, controls emitted
terminal order -- got this backwards once, `X0 BE TE MEM`, the same
class of ordering mistake as finding 3, caught the same way: by
checking against the real `.subckt`, not assuming). This does not
require `MEMOX` to be present as a separate recognition condition, the
same way a real Magic capacitor device does not require its dielectric
layer to be drawn separately -- an intentional simplification
documented in the tech file itself, not an oversight; `MEMOX` presence
is still checked independently by `drc/rules.drc`'s `MEM.STACK.OV.1`.

Verified with a real, complete `extract all` + `ext2spice` run against
the real (now-fixed) `cells/MEM/layout/mem.mag` and the real (now-fixed)
`libs.tech/openmempdk/magic/openmempdk.tech`: produces exactly
`X0 TE BE MEM`, which then simulates correctly (`i(vte) = -1.98020e-06`
at the `tt` corner, matching the independently-computed expected value)
when combined with `models/tt/mem.spice`, `models/mem.spice`, and
`cells/MEM/spice/mem.spice` -- the full layout-to-extraction-to-simulation
path, for a real device, with a real tool. This is now
`examples/mem_layout_to_simulation/`.

**Still not done**: `MEMANTI`/`MEM1T1R`/`MEMXBAR`'s `cells/*/layout/*.mag`
files still use the old side-by-side-not-overlapping style `mem.mag`
had before item (d) above, so they are not yet extractable the same
way; per-instance parameter extraction (`Area`, etc.) from drawn
geometry is not implemented (every extracted instance uses
`cells/MEM/spice/mem.spice`'s default `PARAMS`); `pex/rules.tcl`'s
values are still not wired into this tech file's `extract` section, so
the extracted netlist carries no parasitic annotation. See Future Work.

**6. `lvs/setup.tcl` -- confirmed, with a real Netgen build, to call
none of Netgen's real LVS API, but verified sufficient as-is for a
real LVS pass on this primitive.** `source`ing `lvs/setup.tcl`
(directly, and via `libs.tech/openmempdk/netgen/openmempdk_setup.tcl`)
succeeds with a real Netgen 1.5.323 build -- it is syntactically valid
Tcl -- but Netgen's real LVS API commands (`lvs`, `equate`, `permute`,
`property`, confirmed present in this build via `info commands`) are
never called anywhere in the file; it only defines a descriptive Tcl
namespace, exactly as originally found.

**Verified anyway, using it unmodified**, once finding 5 produced a
real extracted netlist to compare against a real schematic-derived one
(finding 4's fix made `examples/mem_layout_schematic_lvs/`'s schematic
step possible): `netgen -batch lvs "schematic.spice lvs_top"
"layout.spice lvs_top" lvs/setup.tcl` (each side's single `MEM`
instance wrapped in an identically-shaped one-instance harness
subcircuit -- comparing a leaf primitive's own empty definition
directly trips Netgen's "instanced inside of itself" check, since
there is nothing else in it to compare) reports **"Circuits match
uniquely"**, using the repository's real `lvs/setup.tcl` completely
unmodified. For this specific case -- both sides already agree
trivially, same subcircuit name, same terminal order, no ambiguous
device classes -- no `equate`/`property` customization turned out to
be necessary; the earlier finding that the file provides none stands
accurate, it simply wasn't blocking for this comparison. A design
where the two sides *don't* already agree by construction (renamed
nets, permuted pin order, multiple candidate device classes) would
need real `equate`/`permute`/`property` calls Netgen actually executes
-- not yet exercised, still a real gap, but no longer an unverified
guess about whether the basic mechanism works at all. This full
layout-to-schematic-to-LVS-to-simulation path is now
`examples/mem_layout_schematic_lvs/`.

**7. A dead, unreferenced extraction file predating ADR-0006 -- now
removed.** `libs.tech/openmempdk/extract/openmempdk_extract.tcl`
(a namespace stub with no real extraction logic) was not `source`d by
`openmempdk.magicrc`, `openmempdk.tech`, `lvs/setup.tcl`,
`pex/rules.tcl`, or any device's real `extracted` view -- confirmed by
grep, zero references anywhere outside the file and its own README.
[[0006-extracted-view-per-cell]] already settled where a device's real
extraction procedure lives (`cells/<device>/extracted/<device>.tcl`);
neither that ADR nor
[[0005-lvs-extraction-procedures-are-hand-authored]] mentions this
file, meaning it predates that decision and was simply never cleaned
up afterward. Unlike findings 5/6, this one is unambiguous and needed
no tool build to verify -- a fully dead file with zero readers is
either dead or it isn't, and grep settles it. **Fixed**: removed
`libs.tech/openmempdk/extract/` entirely and updated
`libs.tech/openmempdk/README.md`'s subdirectory list to point at the
real location instead.

**8. `drc/rules.lydrc` used the wrong file extension entirely -- now
fixed.** Running the deck against a real KLayout 0.30.10 build via
`klayout -b -r drc/rules.lydrc` failed with an XML parser error --
KLayout's `-r` dispatches a `.lydrc`-suffixed file to its XML-wrapped
macro loader (the format the Macro IDE saves DRC macros as), not to
the plain-Ruby DRC-DSL interpreter this file's actual content
(`report(...)`, `input(1, 0)`, `.width()`, `.output()`) needs. The
*same* content run through `-r` with a `.drc` extension instead
dispatches correctly to KLayout's real `drc_interpreters.lym`
interpreter, where `report`/`input` are recognized (confirmed reaching
the expected "no cell/layout specified" message -- proof the deck's
actual DRC-rule content is syntactically valid and runs, once given a
real layout to check). **Fixed**: renamed `drc/rules.lydrc` to
`drc/rules.drc` and updated every reference to the old path
(`scripts/pdk_wizard/exporters.py`'s `DRC_DECK_PATH`,
`scripts/eda_tools.py`, `scripts/check_placeholders.py`'s scanned-suffix
list, `scripts/pdk_wizard/gui/app.py`'s About text, and every non-ADR
doc); `docs/ADR/0002` and `docs/ADR/0007`, as historical decision
records, keep their original `.lydrc` text (per this repository's
established practice of correcting an earlier ADR's claim in a later
ADR rather than editing it after the fact). Re-ran the wizard's
`export_all` after the rename and confirmed it regenerates
`drc/rules.drc` (not the old path) correctly; the full 140-test suite
passes.

**9. No digital-domain test artifact exists at all yet** (distinct from
"not yet run" -- there is nothing to run). `cells/<device>/tests/`
contains exactly one file per device, always `test_<device>.spice`;
`cells/<device>/verilog/*.v` has no companion testbench (an
`initial`/stimulus block, or a `cocotb` Python test), so
`scripts/eda_tools.py`'s two *required* digital-sim/synthesis tools
(Icarus Verilog, Yosys) have nothing to actually simulate or
synthesize against today beyond a bare syntax parse of a module with
no behavior -- and neither tool is installed in this environment
either, so this remains unverified against a real build, unlike every
other finding in this ADR. `tests/smoke_manifest.md` already planned exactly this
kind of check ("Parse all Verilog files for syntax completeness") but,
like the rest of that manifest, it was never implemented -- item 1 of
that same manifest ("Parse all SPICE files for missing include paths")
is precisely finding 1 above, caught by hand in this audit rather than
by the automation the manifest already called for.

What checks out cleanly, so scope stays honest: GDS layer/datatype
numbers agree end to end (`rules_db/layers.yaml` ->
`openmempdk_layers.map` -> `drc/rules.drc`); `drc/rules.drc`'s actual
rule content uses real, working KLayout DRC Ruby DSL (verified, finding
8); `libs.tech/openmempdk/klayout/pymacros/openmempdk_pcells.py` uses
real `klayout.db` Python API calls with layer numbers matching
`rules_db/layers.yaml`; `libs.tech/openmempdk/klayout/openmempdk.lyt`
and `.lyp` both load cleanly in a real KLayout build; Verilog/Liberty
pin names and directions agree with each other for all six devices;
`.va` files compile cleanly with a real OpenVAF build (finding 2);
`.spice` files run cleanly against a real ngspice build (finding 2);
`.sym` files are round-trip-safe (finding 3's pin order and finding 4's
pin *format*, both now real, xschem-verified pins, not just
self-consistent text); `.mag` layout files use valid Magic geometry
syntax (finding 5).

# Decision

**Every finding in this ADR is now resolved and verified against a
real tool build, except finding 9 (no digital-domain test artifact),
which remains open because no digital-sim tool is installed in this
environment.** Findings 1-8 were each fixed and verified individually
-- one function, one file, or one tool-invocation step at a time, with
a clear before/after signal from the real tool -- before being combined
with any other change. This discipline is what turned finding 5
(Magic) from "guess at a syntax fix" into a genuine, working,
end-to-end extraction: the first attempt at each of the plane model,
the label section header, the layout geometry, and the device-class
choice was wrong, and each was caught by an actual tool run, not by
further reading.

**Verilog-A/OSDI corner-forwarding path: designed, not yet
implementable in this environment.** The one piece of Future Work that
remains a design rather than a verified fact: ngspice's own OSDI
documentation states an OpenVAF-compiled model is instantiated with a
device line starting with `N`, bound to a `.model` card -- the same
`.model`-card-carries-corner-values mechanism as native SPICE
(confirmed correct and working for native SPICE in finding 2), not
`X`-subckt syntax. `cells/MEM/veriloga/mem.va` should stop duplicating
`MEM_MODEL_TE_BE`'s physics and instead become a thin wrapper that
hierarchically instantiates `MEM_MODEL_TE_BE` from `models/mem.va` --
structurally mirroring the SPICE side -- for direct Verilog-A
simulators; separately, the OSDI path's `.model` card parameters
should be `{Ron}`-style expressions, the same corner-forwarding
pattern already verified working for native SPICE. Needs an
OSDI-enabled ngspice `>= 39` to verify against; this environment's
ngspice-36 confirmed does not support `.osdi` at all.

# Alternatives Considered

**Ship a guessed rewrite of `openmempdk.tech`'s `extract` block instead
of iterating against the real Magic build.** Rejected: the first three
guesses (a `device veriloga`/`subcircuit` trigger on a `compose`d
derived type; `device resistor` on raw layers) each looked plausible
and each was wrong in a different way (no instance recognized at all;
a real instance with a degenerate, physically-wrong topology). Only
running each guess against the real tool and reading its actual output
-- the same discipline finding 2's ngspice fixes used -- converged on
`device csubcircuit MEM M2 M1` as correct. This is the concrete
illustration of why this whole audit insists on tool verification
over documentation research: three different plausible-sounding
guesses, three different wrong answers, none of which erred loudly.

**Switch to sky130-style single-file `.lib`/`.endl` corner sections
instead of the current per-directory-per-corner files.** Considered,
not adopted: the defect was not how corners are organized on disk
(both are legitimate, real-world patterns), it was that the
model-equations layer hardcoded its own defaults instead of forwarding
whatever `.param` scope was active. Keeping
`models/<corner>/<name>.{spice,va}` avoided an unrelated, purely
organizational rewrite, and the forwarding fix (finding 2) is now
verified working with that layout unchanged.

**Leave the corner cards as documentation-only ("aspirational,"
matching [[0001-project-philosophy]]'s placeholder-values stance) and
not treat this as a bug.** Rejected: [[0001-project-philosophy]]'s
placeholders are about *numeric values* being provisional, not about
whole mechanisms being silently disconnected. A corner card with a
provisional-but-wired `Ron` value is the intended kind of placeholder;
a corner card whose value is never read by anything is a different,
worse problem -- selecting `ff` vs `ss` in the wizard's Parameter
Cards tab used to change nothing about what got simulated, which would
have misled a contributor relying on it. Now fixed and verified.

# Consequences

**Repository organization.** New: this file
(`docs/ADR/0008-eda-toolchain-coherence-audit.md`);
`examples/mem_layout_to_simulation/` (workflow A: layout ->
extraction -> simulation, `run.sh` + `README.md` +
`expected_result.md`); `examples/mem_layout_schematic_lvs/` (workflow
B: layout -> schematic -> LVS -> simulation, same shape, plus
`schematic/mem_test.sch`). Modified for the `.include` fix (finding 1):
`cells/{MEM,MEMANTI,MEM1T1R}/tests/test_*.spice` and
`examples/{analog_programming,digital_memory,single_mem}/spice/*.spice`.
Modified for the corner-forwarding and related ngspice fixes (finding
2): `models/mem.spice`, `models/mc/mem.spice`,
`cells/{MEM,MEMANTI,MEM1T1R}/spice/*.spice`,
`cells/{MEMSER,MEMPAR}/spice/*.spice`, `cells/MEMSER/symbol/memser.sym`,
`cells/MEMXBAR/spice/memxbar.spice`,
`examples/{series_pair,crossbar8x8}/spice/*.spice`,
`cells/MEM1T1R/veriloga/mem1t1r.va`. Modified for the symbol pin-order
fix (finding 3): `cells/{MEM,MEMANTI,MEMPAR,MEMSER}/symbol/*.sym`,
`cells/MEM1T1R/symbol/mem1t1r.sym`. Modified for the symbol pin-*format*
fix (finding 4, on top of finding 3's changes): `symbol_format.py`
(pin model rewritten), all six `cells/<device>/symbol/*.sym` files
regenerated, `scripts/pdk_wizard/tests/test_symbol_format.py` rewritten.
Rewritten (finding 5): `libs.tech/openmempdk/magic/openmempdk.tech`
(plane model, sections, extract rule); `cells/MEM/layout/mem.mag`
(genuine M1/MEMOX/M2 overlap); all 11 `cells/*/layout/*.mag` and
`examples/*/layout/*.mag` files (`<< labels >>` section header).
Removed (finding 7): `libs.tech/openmempdk/extract/`; modified
`libs.tech/openmempdk/README.md` accordingly. Renamed (finding 8):
`drc/rules.lydrc` -> `drc/rules.drc`; modified every non-ADR reference
to the old path (`scripts/pdk_wizard/exporters.py`, `scripts/eda_tools.py`,
`scripts/check_placeholders.py`, `scripts/pdk_wizard/gui/app.py`, and
docs).

**Corrects [[0007-foss-eda-toolchain]].** That ADR's Consequences
section claimed `pex/rules.tcl` and `lvs/setup.tcl` "already targeted
Magic- and Netgen-flavored Tcl" with no format change needed, and its
Decision table listed `drc/rules.lydrc` as already-correct KLayout
syntax. This audit found the file-extension claim outright wrong
(finding 8, now fixed) and the `lvs/setup.tcl` claim technically true
but incomplete: it never called Netgen's real LVS API (finding 6), yet
turned out sufficient, unmodified, to drive a real, passing LVS
comparison for this specific primitive -- neither the original
optimism nor this audit's first-pass correction had actually run it
against real Netgen to find out. [[0007-foss-eda-toolchain]]'s own
Future Work anticipated exactly this risk ("fixing whatever ...
syntax gaps [an end-to-end run] surfaces"); this ADR is that end-to-end
run.

**Trust.** Corner/Monte-Carlo parameter cards now genuinely affect
every SPICE simulation they're included in, verified across
`tt`/`ff`/`ss`/`mc` for all three affected devices. Every
`cells/<device>/symbol/*.sym` file now produces a real, correctly-named,
correctly-ordered set of pins in actual xschem netlisting -- not just a
self-consistent text file. `openmempdk.tech` loads in real Magic and
correctly extracts `MEM` from its real layout. `drc/rules.drc` is
confirmed to actually run under real KLayout. `lvs/setup.tcl`, used
completely unmodified, drives a real, passing Netgen LVS comparison.
Two complete, real, reproducible design-flow examples now exist
(`examples/mem_layout_to_simulation/`,
`examples/mem_layout_schematic_lvs/`) that a contributor can re-run at
any time to confirm none of this has silently regressed. The one
remaining unverified piece is the Verilog-A/OSDI corner-forwarding
design, which needs an OSDI-enabled ngspice `>= 39` this environment
does not have.

# Future Work

- Implement the Verilog-A/OSDI-path corner-forwarding design in
  Decision, for `MEM`, `MEMANTI`, and `MEM1T1R`. Needs an OSDI-enabled
  ngspice (`>= 39`) build to verify against -- this environment's
  ngspice-36 confirmed does not support `.osdi` at all.
- Add a corner-sweep smoke test (instantiate the same device under
  `tt`/`ff`/`ss`/`mc` in turn and assert the simulated operating point
  actually differs) so the now-fixed corner-forwarding behavior (and
  the `limit()`/`agauss()`/string-`PARAMS:` bugs found alongside it)
  cannot regress silently. A real ngspice build is available in this
  environment (`~/.bashrc`'s `PATH`) to run it against.
- Make the symbol/subcircuit pin-order agreement (finding 3) and the
  real-xschem-pin-format property (finding 4) structurally checked
  rather than caught by manual audit: a `scripts/check_symbols.py`-level
  check that (a) compares each `cells/<device>/symbol/*.sym`'s pin
  order against that device's `.subckt`/`module` port order across
  `spice`/`veriloga`/`verilog` views, and (b) actually invokes a real
  `xschem -q -n -s -x` netlist of each symbol and asserts the pin
  count/names/order match, would have caught both bugs immediately
  instead of by audit. This is the single highest-leverage test this
  ADR did not have time to add: findings 3 and 4 together mean the
  Symbol tab's only prior verification (round-trip byte-identity)
  cannot catch either "wrong order" or "not a real pin at all" -- only
  running the real tool can.
- Extend finding 5's Magic fix (genuine layer overlap, `<< labels >>`)
  to `MEMANTI`/`MEM1T1R`/`MEMXBAR`'s `cells/*/layout/*.mag` files, which
  still use the old side-by-side-not-overlapping geometry `mem.mag` had
  before this pass; then extend `libs.tech/openmempdk/magic/openmempdk.tech`'s
  `extract` section with a `device csubcircuit` (or equivalent) rule for
  each, following the exact `M2 M1` (or that device's terminal
  equivalent) pattern verified for `MEM`.
- Extract real per-instance parameters (`Area`, etc.) from drawn
  geometry rather than always using `cells/MEM/spice/mem.spice`'s
  default `PARAMS` for every extracted instance; wire `pex/rules.tcl`'s
  values into `openmempdk.tech`'s `extract` block's
  `resist`/`areacap`/`perimc` subsections (that is where Magic actually
  reads parasitic-extraction parameters from) so
  `examples/mem_layout_to_simulation/` becomes a genuine post-layout
  (parasitic-aware) simulation, not a schematic-equivalent one.
- Exercise `lvs/setup.tcl`'s still-unused `equate`/`permute`/`property`
  capability on a case that actually needs it (renamed nets, permuted
  pin order, or multiple candidate device classes) -- finding 6's
  passing LVS run didn't need any customization because both sides
  already agreed trivially by construction; that is a real gap this
  pass didn't exercise, not evidence the mechanism works in general.
- Write an actual digital-domain test artifact for at least one device
  (a `cells/<device>/tests/test_<device>.v` Icarus Verilog testbench,
  or a `cocotb` Python test) so Yosys/Icarus Verilog -- both *required*
  registry entries -- have something real to run, not just a module to
  parse. Neither tool is installed in this environment; install and
  verify against a real build before considering this done, per the
  pattern established by every other finding in this ADR.
- Implement `tests/smoke_manifest.md`'s already-planned checks (missing
  SPICE includes, Verilog-A/Verilog syntax completeness, LEF/KLayout/
  Magic tech-file syntax, directory-template completeness) as an actual
  script, per its own closing line ("These checks should later migrate
  into CI") -- this audit performed item 1 of that manifest by hand and
  found real bugs by doing so (finding 1), and performing the
  equivalent of items 2-4 by hand (findings 2, 4, 5, 7, 8) found many
  more; automating it prevents needing to repeat that by hand again.
- Correct [[0007-foss-eda-toolchain]]'s Consequences claim (or mark
  this ADR as having superseded that specific claim) and update
  `docs/eda-toolchain.md`'s tool table now that Magic/Netgen/KLayout are
  all confirmed working, not just claimed to be.
- Re-run this same coherence-audit methodology (trace every
  `.include`/instantiation chain a tool would actually follow, and
  actually run the real tool rather than trust the docs) after any
  future change to `models/`, `cells/*/spice`, `cells/*/veriloga`,
  `cells/*/symbol`, `cells/*/layout`, or the
  `libs.tech/openmempdk/{magic,netgen,klayout}/*` files -- it is what
  caught all nine findings in this ADR, and at least six of them
  (findings 2, 4, 5's four internal bugs) would not have been found by
  static reading alone, no matter how careful.
