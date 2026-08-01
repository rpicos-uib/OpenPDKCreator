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

The first two passes (documented below as findings 1-3, 6, 8-9) had no
EDA tools available and worked from static analysis and documentation
research alone; anything needing a real tool build to verify was
recorded as a deferred finding rather than guessed at. A later pass had
real, working xschem, ngspice, Magic, KLayout, Netgen, and OpenVAF
available (their install paths were already configured in `~/.bashrc`,
just not on `PATH` in the audit's shell), which made it possible to
directly verify -- not guess at -- everything that pass had deferred.
That verification is folded into this same ADR rather than a new one,
since it is a continuation of the same audit, not a new decision. Two
of the previously-deferred findings turned out to be exactly as
suspected and are now fixed (findings 2, 6); one turned out to be far
deeper than the original guess and remains deliberately unresolved with
a much more precise, tool-verified problem statement (finding 4).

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

**4. `libs.tech/openmempdk/magic/openmempdk.tech` does not load in a
real Magic build at all -- far deeper than the original guess, and
deliberately left unresolved.** The original guess (an earlier pass,
no Magic available) was that just the `extract` block's
`device`/`terminals`/`parameter` syntax was suspect. A real Magic 8.3.678
build shows the problem starts much earlier: `tech load` on the
unmodified file fails with a generic `Technology file does not exist
or is not readable` -- which turned out to be Magic's (misleading)
message for a technology file that fails to parse at the very first
section, not a file-access problem (confirmed: the file is present,
readable, plain ASCII; a syntactically-broken *minimal* test file
produces the same generic message, while a well-formed-but-incomplete
one produces detailed per-section diagnostics instead). Comparing
against `minimum.tech` (a known-good file bundled with this Magic
build) shows why: modern Magic 8.x tech files require a block-structured
`tech ... end` section with a `format <N>` line and the tech name as a
bareword *inside* the block (Magic 8.3.678 uses `format 28`), a
`version ... end` section, and `styles`/`cifoutput`/`cifinput` sections
-- none of which `openmempdk.tech` has; it uses the old single-line
`tech openmempdk` / `timestamp 0` form and is missing several required
sections outright, not just wrong content in one of them.

Built up a **confirmed-working minimal skeleton** iteratively, using
Magic's own error output as the spec (the same approach used for the
ngspice bugs in finding 2): a `tech`/`version`/`planes`/`types`/
`styles`/`connect`/`cifoutput`/`cifinput`/`drc`/`extract` block
structure with the repository's six real layer types loads cleanly
(`tech name` correctly reports `openmempdk`, no errors, only benign
warnings). Continuing past that skeleton surfaced a second, more
fundamental problem, not just a syntax one: `M1`/`MEMOX`/`M2` are
drawn *overlapping* at the same layout coordinates in the real
`cells/MEM/layout/mem.mag` (that overlap is the MEM device), but Magic
requires any layers that can overlap at the same location to live on
*separate* planes (planes are Magic's model of independently-stackable
mask data; two types on the same plane cannot coexist at one point).
The skeleton's flat single-`routing`-plane assignment for all four
conductor-ish layers cannot represent the repository's own existing
`.mag` geometry at all -- confirmed by Magic rejecting a same-plane
`contact` declaration between two of them ("Contact residues (MEMVIA)
must be on different planes"). Fixing this requires a genuine
multi-plane redesign of the technology's plane/type model, not a
syntax patch.

`contact` and `compose` section syntax were confirmed (via Magic's own
documentation and a complete, real reference technology file,
`scmos.tech`, bundled with this Magic install) to be
`contact <name> <layer1> <layer2> ...` / `compose <name> <layer1>
<layer2>` lines inside `contact ... end` / `compose ... end` blocks,
with contact types pre-declared in `types` like any other layer
(`<name> <home-plane>`) -- straightforward once the plane redesign
above is done. The `extract` section's `device` statement is the part
that remains most uncertain: `scmos.tech` shows real, working
`device capacitor <model> <plate1-layers> <plate2-layers> ...` syntax
(structurally the closest built-in match to a memristor: two plates
around a middle layer), and research located real `device subcircuit
<model> <gate-layers> [<term-layers> [<subs-layers>]]` syntax (which
produces the named-subcircuit SPICE output --
`Xidx ... model L=... W=...` -- this repository's `cells/MEM/spice/mem.spice`
actually needs), but `subcircuit`'s documented shape is built around
MOSFET-style gate/source/drain/substrate geometry and has not been
confirmed to adapt cleanly to a 2-terminal overlap device without
further, dedicated research this pass did not have time to complete
safely.

**Deliberately not fixed in this pass.** Landing a full rewrite without
resolving the plane redesign and the `device` mapping risks shipping
another plausible-looking-but-wrong file -- exactly the failure mode
this audit exists to catch, and the reason findings 2's ngspice fixes
were each verified individually before being combined. See Future Work
for the concrete, now much more specific, remaining steps; a real Magic
build is confirmed available in this environment (`~/.bashrc`'s
`/opt/magic/bin`) for whoever picks this up next.

**5. `lvs/setup.tcl` confirmed, with a real Netgen build, to configure
no actual LVS behavior.** The original finding (below) was confirmed
exactly right: `source`ing `lvs/setup.tcl` (directly, and via
`libs.tech/openmempdk/netgen/openmempdk_setup.tcl`) succeeds with a
real Netgen 1.5.323 build -- it is syntactically valid Tcl -- but
Netgen's real LVS API commands (`lvs`, `equate`, `permute`,
`property`, confirmed present in this build via `info commands`) are
never called anywhere in the file; it only defines a descriptive Tcl
namespace. `netgen`'s real `lvs` command usage
(`lvs name1 name2 ?setupfile? ?logfile? ?arg ...?`) confirms
`lvs/setup.tcl` is exactly the kind of file meant to be passed as that
`setupfile` argument -- the file is in the right place and the right
general shape, it just doesn't yet do anything. Implementing and
verifying real `equate`/`property` calls needs an actual
extracted-vs-schematic netlist comparison scenario to test against
(which itself depends on finding 4's Magic extraction being resolved
first, to produce a real extracted netlist), so this remains deferred;
see Future Work.

**6. A dead, unreferenced extraction file predating ADR-0006 -- now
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
up afterward. Unlike findings 4/5, this one is unambiguous and needed
no tool build to verify -- a fully dead file with zero readers is
either dead or it isn't, and grep settles it. **Fixed**: removed
`libs.tech/openmempdk/extract/` entirely and updated
`libs.tech/openmempdk/README.md`'s subdirectory list to point at the
real location instead.

**7. `drc/rules.lydrc` used the wrong file extension entirely -- now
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

**8. No digital-domain test artifact exists at all yet** (distinct from
"not yet run" -- there is nothing to run). `cells/<device>/tests/`
contains exactly one file per device, always `test_<device>.spice`;
`cells/<device>/verilog/*.v` has no companion testbench (an
`initial`/stimulus block, or a `cocotb` Python test), so
`scripts/eda_tools.py`'s two *required* digital-sim/synthesis tools
(Icarus Verilog, Yosys) have nothing to actually simulate or
synthesize against today beyond a bare syntax parse of a module with
no behavior -- and neither tool is installed in this environment
either, so this remains unverified against a real build, unlike
findings 2-7. `tests/smoke_manifest.md` already planned exactly this
kind of check ("Parse all Verilog files for syntax completeness") but,
like the rest of that manifest, it was never implemented -- item 1 of
that same manifest ("Parse all SPICE files for missing include paths")
is precisely finding 1 above, caught by hand in this audit rather than
by the automation the manifest already called for.

What checks out cleanly, so scope stays honest: GDS layer/datatype
numbers agree end to end (`rules_db/layers.yaml` ->
`openmempdk_layers.map` -> `drc/rules.drc`); `drc/rules.drc`'s actual
rule content uses real, working KLayout DRC Ruby DSL (verified, finding
7); `.mag` layout files use valid Magic geometry syntax (their content
loads without complaint once a working tech is active -- only the tech
file itself was the blocker, finding 4); `libs.tech/openmempdk/klayout/pymacros/openmempdk_pcells.py`
uses real `klayout.db` Python API calls with layer numbers matching
`rules_db/layers.yaml`; `libs.tech/openmempdk/klayout/openmempdk.lyt`
and `.lyp` both load cleanly in a real KLayout build (finding 6 below
fixed the one thing that didn't); Verilog/Liberty pin names and
directions agree with each other for all six devices; `.sym` files are
real, round-trip-safe xschem symbols
([[0004-compact-model-parameter-linkage]]-era work) that are now (as
of finding 3) also pin-order-correct against their `.subckt`; all 11
`.va` files compile cleanly with a real OpenVAF build (finding 2); all
12 real `.spice` files run cleanly against a real ngspice build
(finding 2).

# Decision

**Findings 2, 3, 6, and 7 are fixed and verified against real tool
builds; finding 1 was fixed in an earlier pass and re-verified here.
Findings 4 (Magic tech file) and 5 (Netgen LVS setup) are deliberately
left unresolved, now with a precise, tool-verified problem statement
instead of a guess; finding 8 (no digital testbench) remains
unverified, no digital-sim tool available in this environment.**
Finding 4 specifically needs a genuine multi-plane technology redesign
plus resolving which `extract device` class correctly maps a 2-terminal
overlap device -- landing a guess here risks the "plausible but wrong"
failure mode this whole audit exists to catch, which is why every fix
actually shipped in this ADR was verified against a real tool run
first, individually, before being combined with any other change.

**Target design for the Verilog-A/OSDI corner-forwarding path (Future
Work, not yet implemented -- needs an OSDI-enabled ngspice `>= 39`,
confirmed unavailable in this environment):** ngspice's own OSDI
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
pattern already verified working for native SPICE.

**Target remediation for Magic/Netgen (Future Work, findings 4/5):**
finding 4's Context section above is the concrete spec: (a) redesign
`openmempdk.tech`'s plane assignment so any layers meant to overlap
(M1/MEMOX/M2, etc.) sit on separate planes, verified incrementally
against the real Magic build already available in this environment
(`~/.bashrc`'s `/opt/magic/bin`), the same way the ngspice fixes in
finding 2 were verified; (b) resolve whether `device capacitor` or
`device subcircuit` (or a variant) correctly extracts `MEM` with the
right SPICE output shape, verified by actually running `ext2spice`
against a `.mag` file and diffing against `cells/MEM/spice/mem.spice`'s
interface; (c) then wire `pex/rules.tcl`'s values into the resulting
`extract` block's `resist`/`areacap`/`perimc` subsections (that is
where Magic actually reads parasitic-extraction parameters from), or
have `openmempdk.magicrc` `source` `pex/rules.tcl` directly if keeping
it as a separate generated file is preferred for `rules_db/`-traceability
reasons. For finding 5, once (b) produces a real extracted netlist,
give `lvs/setup.tcl` real `equate`/`property` calls verified against an
actual `lvs name1 name2 lvs/setup.tcl` run comparing that extracted
netlist to `cells/MEM/spice/mem.spice`.

# Alternatives Considered

**Fix findings 4 and 5 (Magic/Netgen) now, using the real Magic/Netgen
builds that became available partway through this audit, the same way
findings 2/3/6/7 were fixed.** Rejected for this pass specifically:
unlike the ngspice bugs (each independently verifiable in isolation,
one function or one file at a time, with a clear before/after signal),
finding 4 turned out to require a genuine multi-plane technology
redesign plus resolving which `extract device` class is structurally
correct for a memristor -- a design question, not a mechanical
syntax fix, and not something to guess at under time pressure without
risking exactly the "looks plausible, is wrong" failure this audit
exists to catch. Recording the now-precise, tool-verified problem
statement (a working minimal skeleton, confirmed `contact`/`compose`
syntax, the specific plane conflict, the two candidate `device`
classes) means whoever picks it up next starts from verified facts,
not from scratch.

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
(`docs/ADR/0008-eda-toolchain-coherence-audit.md`). Modified for the
`.include` fix (finding 1): `cells/{MEM,MEMANTI,MEM1T1R}/tests/test_*.spice`
and `examples/{analog_programming,digital_memory,single_mem}/spice/*.spice`.
Modified for the corner-forwarding and related ngspice fixes (finding
2): `models/mem.spice`, `models/mc/mem.spice`,
`cells/{MEM,MEMANTI,MEM1T1R}/spice/*.spice`,
`cells/{MEMSER,MEMPAR}/spice/*.spice`, `cells/MEMSER/symbol/memser.sym`,
`cells/MEMXBAR/spice/memxbar.spice`,
`examples/{series_pair,crossbar8x8}/spice/*.spice`,
`cells/MEM1T1R/veriloga/mem1t1r.va`. Modified for the symbol pin-order
fix (finding 3): `cells/{MEM,MEMANTI,MEMPAR,MEMSER}/symbol/*.sym`,
`cells/MEM1T1R/symbol/mem1t1r.sym`, and
`scripts/pdk_wizard/tests/test_symbol_format.py`. Removed (finding 6):
`libs.tech/openmempdk/extract/`; modified
`libs.tech/openmempdk/README.md` accordingly. Renamed (finding 7):
`drc/rules.lydrc` -> `drc/rules.drc`; modified every non-ADR reference
to the old path (`scripts/pdk_wizard/exporters.py`, `scripts/eda_tools.py`,
`scripts/check_placeholders.py`, `scripts/pdk_wizard/gui/app.py`, and
docs).

**Corrects [[0007-foss-eda-toolchain]].** That ADR's Consequences
section claimed `pex/rules.tcl` and `lvs/setup.tcl` "already targeted
Magic- and Netgen-flavored Tcl" with no format change needed, and its
Decision table listed `drc/rules.lydrc` as already-correct KLayout
syntax. This audit found the first claim too strong (findings 4/5:
real Tcl, right general concepts, but neither tool's real command API
is actually called) and the second claim outright wrong for the file
extension specifically (finding 7, now fixed). [[0007-foss-eda-toolchain]]'s
own Future Work already anticipated the `pex`/`lvs` risk ("fixing
whatever ... syntax gaps [an end-to-end run] surfaces"); this ADR makes
that risk concrete, with a real Magic/Netgen build confirming exactly
where, rather than leaving it to be discovered later.

**Trust.** Corner/Monte-Carlo parameter cards now genuinely affect
every SPICE simulation they're included in, verified against a real
ngspice build across `tt`/`ff`/`ss`/`mc` for all three affected
devices -- a contributor can trust the Parameter Cards tab again. The
symbol pin-order bug (finding 3) is fully resolved. `drc/rules.drc`
(finding 7) is confirmed to actually run under real KLayout. Until the
Future Work items below land, a contributor should still not assume
`pex/rules.tcl`/`lvs/setup.tcl` configure Magic/Netgen today (findings
4/5 remain open, now with a much more specific, verified problem
statement rather than a guess), nor that the Verilog-A/OSDI path's
corner forwarding has been verified (it is designed and grounded, but
unverifiable without an OSDI-enabled ngspice `>= 39`).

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
- Make the symbol/subcircuit pin-order agreement (finding 3)
  structurally checked rather than caught by manual audit: either add a
  `scripts/pdk_wizard/tests/test_symbol_format.py`-level (or a new
  `scripts/check_pin_order.py`-level) check that compares each
  `cells/<device>/symbol/*.sym`'s `P`-line order against that device's
  `.subckt`/`module` port order across `spice`/`veriloga`/`verilog`
  views and fails loudly on mismatch, or adopt xschem's
  `spice_sym_def` symbol attribute (which derives `@pinlist` order
  directly from the referenced `.subckt`, making manual ordering
  agreement a non-issue) if the wizard's Symbol tab can be extended to
  set it.
- Resolve `openmempdk.tech` (finding 4) per the concrete, now
  tool-verified spec in Decision: the plane redesign first, then the
  `device capacitor` vs `device subcircuit` question, verified against
  the real Magic build already available in this environment. This is
  the single largest remaining piece of work this audit surfaced.
- Resolve `lvs/setup.tcl` (finding 5) once finding 4 produces a real
  extracted netlist to write and verify `equate`/`property` calls
  against, using the real Netgen build already available in this
  environment.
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
  equivalent of items 2-4 by hand (findings 2's OpenVAF sweep, 4, 6, 7)
  found more; automating it prevents needing to repeat that by hand
  again.
- Once the above land, correct [[0007-foss-eda-toolchain]]'s
  Consequences claim (or mark this ADR as having superseded that
  specific claim) and downgrade/update `docs/eda-toolchain.md`'s tool
  table accordingly for the Magic/Netgen rows specifically (the KLayout
  row is now accurate as of finding 7).
- Re-run this same coherence-audit methodology (trace every
  `.include`/instantiation chain a tool would actually follow, and
  actually run the real tool rather than trust the docs, once one is
  available) after any future change to `models/`, `cells/*/spice`,
  `cells/*/veriloga`, `cells/*/symbol`, or the
  `libs.tech/openmempdk/{magic,netgen,klayout}/*` files -- it is what
  caught all of the above, and the ngspice/OpenVAF/KLayout-verified
  fixes in particular would not have been found by static reading
  alone.
