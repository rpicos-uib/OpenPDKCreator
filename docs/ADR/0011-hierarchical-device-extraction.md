# Title

Hierarchical Device Extraction: `MEM1T1R`'s Layout Instantiates `MEM` as a Magic Sub-Cell, Verified by a Structurally-Scoped LVS Check

# Status

Accepted

# Date

2026-08-11

# Context

`rules_db/devices.yaml` has declared `MEM1T1R` (and, by the same
field, `MEMSER`/`MEMPAR`/`MEMANTI`/`MEMXBAR`) `extraction_type:
hierarchical`, `composed_of: [MEM]` since
[ADR 0003](0003-device-recognition-rules.md) introduced the device
schema -- with a note that this is deliberate: *"Treated as a
hierarchical subcircuit (MEM plus a selector placeholder) until a real
selector model and native extraction flow exist"* (`docs/lvs.md`'s
"Selector-aware devices" section says the same). Nothing had actually
implemented or verified this until now -- `cells/MEM1T1R/layout/
mem1t1r.mag` was flat placeholder geometry (the same
non-overlapping-stack style [ADR 0008](0008-eda-toolchain-coherence-audit.md)
fixed for `MEM` but never extended here), `cells/MEM1T1R/extracted/`
did not exist, and no `device` rule or hierarchical-extraction example
covered it, unlike `MEM`'s two full workflow examples.

Asked to build this for real, the first instinct -- give `MEM1T1R`'s
layout a native `M1`/`M2`/`MEMOX` overlap (mirroring `MEM`'s own fix)
plus a distinguishing `MEMVIA` short, and add a native Magic device
rule to recognize the combination as a 3-terminal `MEM1T1R` -- was
tried and, on its own narrow terms, *worked*: a `device subcircuit
MEM1T1R MEMVIA M2 M1` rule, tested against a real Magic 8.3 build,
correctly extracted `X1 WL BL SL MEM1T1R` (right port count, right
order, matching `cells/MEM1T1R/spice/mem1t1r.spice`'s `.subckt MEM1T1R
WL BL SL` exactly). But the same overlap region *also* matched the
existing `device csubcircuit MEM M2 M1` rule, since nothing about that
rule's matching depends on whether a `MEMVIA` is also present --
producing a spurious extra `X0 BL SL MEM` alongside the correct
`MEM1T1R` line, i.e. the identical geometry double-counted as two
different devices. Magic evaluates every `device` rule against a
region independently; there is no built-in precedence or exclusion
mechanism that would make a more specific rule suppress a more general
one matching the same area (confirmed by testing, not just inferred --
see this ADR's Alternatives Considered).

Reconsidering from the schema outward rather than the geometry inward:
`extraction_type: hierarchical`, `composed_of: [MEM]` was never asking
for a *native* recognition rule at all -- it was already describing
exactly the mechanism real EDA tools use for a "place a predefined
cell, get it recognized as such" composition (the prompt that reframed
this mid-session, drawing the direct comparison to placing an instance
in a Cadence layout): Magic's own hierarchical cell instancing (`use
<cell> <instance-id>`, driven from Tcl via `getcell`), which
`extract all` walks automatically with **no `device` rule at all**.
Tested directly: a `mem1t1r.mag` that instantiates `mem.mag` as a
sub-cell (via `getcell mem`) and wires the instance's `TE`/`BE` pins to
top-level `BL`/`SL` geometry, extracted with only the existing `MEM`
rule (no new rule added), produces exactly:
```
.subckt mem TE BE
X0 TE BE MEM
.ends
.subckt mem1t1r WL BL SL
Xmem_0 BL SL mem
.ends
```
-- correct wiring, `WL` present as a real port even though nothing
connects to it internally, and no collision, because `MEM1T1R`'s own
top-level geometry never contains a direct `M1`/`M2` overlap outside
the instantiated sub-cell's own coordinate space.

This still leaves a real, honest gap: `cells/MEM1T1R/spice/
mem1t1r.spice`'s actual `.subckt MEM1T1R WL BL SL` puts a real `SSEL`
switch device between `BL` and `MEM`'s node, gated by `WL` -- a
topology this layout cannot represent, because this repository's
six-layer virtual process (`M1`, `MEMOX`, `M2`, `MEMVIA`, `PIN`, `TEXT`
-- confirmed against `rules_db/layers.yaml`) has no layer set capable
of drawing a selector transistor at all. A full LVS comparison against
that real subcircuit would be an honest, expected *mismatch* today,
not a bug to chase.

# Decision

**`MEM1T1R`'s layout is a hierarchical composition, extracted via
Magic's ordinary cell-instancing mechanism, not a native device
rule.** `cells/MEM1T1R/layout/mem1t1r.mag` instantiates `cells/MEM/
layout/mem.mag` as a sub-cell and wires `BL`/`SL` to it directly with
plain `M1`/`M2` geometry; `WL` is a real pin with no internal
connection (there is nothing for it to connect to -- see below). **No
`device` rule for `MEM1T1R` exists in `libs.tech/openmempdk/magic/
openmempdk.tech`, and none should be added** -- the collision finding
above is the reason, not an oversight.

**LVS verification is deliberately scoped to layout hierarchy and
wiring, not full electrical equivalence.** `examples/
mem1t1r_layout_to_lvs/` builds both Netgen LVS sides from the same
structural definition (one `MEM` instance wired to `BL`/`SL`, `WL`
unconnected) rather than from `cells/MEM1T1R/spice/mem1t1r.spice`'s
real `SSEL`-inclusive subcircuit. This verifies something real and
useful -- that extraction correctly instantiates and wires the `MEM`
sub-cell, and that `WL` survives as a real port rather than being
silently dropped -- without claiming a selector-model match this
process cannot physically deliver. Netgen's own "1 disconnected pin"
report on `WL` is left visible, not suppressed, in the captured
result.

**`cells/MEM1T1R/extracted/mem1t1r.tcl`** documents this as prose
(there is no custom Tcl procedure to write -- Magic's hierarchy walk
needs none), the same per-cell `extracted` view convention
[ADR 0006](0006-extracted-view-per-cell.md) established for `MEM`'s
native-rule case.

**This establishes the pattern for the other four `composed_of`
devices** (`MEMSER`, `MEMPAR`, `MEMANTI`, `MEMXBAR`) once their own
layouts are updated to actually instantiate their declared
compositions -- see Future Work. `rules_db/devices.yaml` itself needs
no changes; its `extraction_type: hierarchical`/`composed_of` fields
already described exactly this mechanism correctly, before any of it
was implemented.

# Alternatives Considered

**A native `device subcircuit MEM1T1R MEMVIA M2 M1` rule** (the first
approach tried). Rejected after real-tool testing showed the
collision above: the same `M1`/`M2` overlap region matched both
`MEM`'s rule and `MEM1T1R`'s, double-extracting identical geometry as
two different devices. Tried and reverted rather than assumed to fail
-- see `examples/mem1t1r_layout_to_lvs/expected_result.md` for the
exact spurious output this produced. Attempting to fix the collision
by making `MEM1T1R`'s stack geometrically distinguishable from bare
`MEM` (e.g. non-overlapping `M1`/`M2` outside the via) was not pursued
further once the hierarchical mechanism proved to work cleanly with no
such problem at all, and matched the schema's own stated intent.

**A full LVS comparison against `cells/MEM1T1R/spice/mem1t1r.spice`'s
real `SSEL`-inclusive subcircuit**, using Netgen's `ignore class` or
similar to exclude the selector device from comparison. Rejected: this
process has no layer set for a selector transistor, so the layout and
that subcircuit are not just differently-named but differently
*shaped* (direct `BL`-to-`MEM` wiring vs. `BL` through a switch to an
intermediate node) -- forcing a match would mean declaring a whole
device class exempt from comparison, which hides the real gap rather
than testing anything meaningful. Documenting the honest, narrower
scope (see Decision) was judged more useful than either a fabricated
pass or a predictable, uninformative fail.

**Redesigning `MEM1T1R`'s predefined layout shape entirely** (e.g.
abandoning the existing rectangle-based placeholder for something
else). Rejected: the layout is deliberately a generic placeholder
("can even be empty, to be changed in production" per the
conversation that shaped this ADR) -- the goal was making the
*extraction mechanism* real and verified, not perfecting placeholder
geometry that is expected to be replaced once real selector-capable
process layers exist.

# Consequences

**Advantages.** `MEM1T1R` now has a real, tool-verified extraction
path for the first time (previously `rules_db/devices.yaml`'s
`hierarchical`/`composed_of` fields were pure documentation of intent,
never implemented or checked against a real tool) -- closing part of
[TODO.md](../../TODO.md)'s long-standing "Extending the Magic/xschem
fixes from this session" item. `examples/mem1t1r_layout_to_lvs/` is a
third real, reproducible workflow example, alongside the two `MEM`
ones, and specifically exercises `lvs/setup.tcl` on a case that needed
a real harness (unlike `MEM`'s own LVS example, which
[ADR 0008](0008-eda-toolchain-coherence-audit.md) noted "didn't need
any customization because both sides already agreed trivially by
construction" -- this one still doesn't need `equate`/`property`
customization either, for a different, now-documented reason: both
sides are deliberately built from the same structural definition, not
because the real electrical intent happens to already match).

**Disadvantages.** The real selector-aware LVS case
([TODO.md](../../TODO.md)'s "Exercise `lvs/setup.tcl`'s `equate`/
`permute`/`property` on a case that actually needs them") is still
unexercised -- this ADR's scoped-down check specifically avoids
needing them by not attempting the harder comparison. `MEMSER`/
`MEMPAR`/`MEMANTI`/`MEMXBAR` remain flat placeholder layouts; this ADR
establishes the pattern for them but does not implement it for any of
the four.

**Impact on interoperability/extensibility.** Establishes, for the
first time with real verification, that this repository has two
genuinely different extraction patterns -- native device-rule
recognition ([ADR 0005](0005-lvs-extraction-procedures-are-hand-authored.md)/
[0006](0006-extracted-view-per-cell.md), `MEM`'s case) and hierarchical
composition (this ADR) -- and that choosing between them for a future
device should follow `rules_db/devices.yaml`'s `extraction_type` field
literally rather than defaulting to "give it a native device rule"
just because that pattern was implemented first.

# Future Work

- ~~Extend `MEMSER`/`MEMPAR`/`MEMANTI`/`MEMXBAR`'s layouts to actually
  instantiate their declared `composed_of` compositions~~ -- **done
  for `MEMPAR` and `MEMXBAR`**, later the same session: both
  instantiate `MEM` twice (`MEMXBAR`: a small two-instance
  demonstration, not yet a real `Rows`/`Columns` array -- see
  `cells/MEMXBAR/extracted/memxbar.tcl`), both `TE`-side and `BE`-side
  pins tied together with same-layer-only wiring (no via needed),
  both real-Magic-verified with a passing Netgen LVS run
  (`examples/mempar_layout_to_lvs/`, `examples/memxbar_layout_to_lvs/`).

  **`MEMSER` and `MEMANTI` are genuinely blocked, not just not-done
  yet.** Their real topologies both require connecting one `MEM`
  instance's `BE` (on `M1`) to a *different* instance's `TE` (on `M2`)
  -- `MEMSER` to chain them in series, `MEMANTI` because its two
  instances are wired with reversed polarity
  (`XPOS TE BE MEM` / `XNEG BE TE MEM` in
  `cells/MEMANTI/spice/memanti.spice`, so the external `TE` net must
  reach both `inst_pos.TE` *and* `inst_neg.BE`). Tested directly,
  twice, with different techniques: painting `M1`+`M2`+`MEMVIA`
  coincident at one location (both as raw `.mag`-file layer sections
  and via real Magic `paint` commands), and separately painting
  `M1`+`M2`+`MEMVIA_CONTACT` (the derived contact type
  `contact MEMVIA_CONTACT M1 MEMVIA M2` declares) coincident at one
  location. In every case the resulting `.ext` file shows the `M1`
  and `M2` planes at that location as two separate, unmerged nodes --
  a real via/contact never forms for extraction purposes. Root cause
  narrowed but not fully isolated: this tech file's `connect` section
  is completely empty (`connect\nend`), and real reference tech files
  (SKY130, IHP SG13G2, both bundled in the IIC-OSIC-TOOLS container
  used to test this) have substantial `connect` sections explicitly
  pairing layer/contact type lists -- but Magic also separately warns
  on every extraction run against this tech file ("Missing planeorder
  for plane(s): m1plane, memoxplane, m2plane, memviaplane,
  annotation"), so an incomplete `styles`/`planeorder` declaration is
  an equally plausible cause, not ruled out. Whichever it is, this is
  a real gap in `libs.tech/openmempdk/magic/openmempdk.tech` itself,
  not something specific to `MEMSER`/`MEMANTI`'s layouts -- fixing it
  needs its own dedicated investigation (see the new bullet below),
  and should be verified against `MEM`'s and `MEM1T1R`'s
  already-passing extractions/LVS runs to confirm nothing regresses,
  before `MEMSER`/`MEMANTI` are attempted.
- Diagnose and fix `openmempdk.tech`'s `M1`<->`M2` via/contact gap
  (immediately above) -- likely either populating the empty `connect`
  section with a real `MEMVIA_CONTACT`-mediated rule (using SKY130's
  or IHP SG13G2's bundled tech files, both real references with
  working vias, as a syntax guide) or adding an explicit `planeorder`
  to the `styles` section Magic already warns is missing. This is a
  shared technology-file change affecting extraction for every device,
  not scoped to `MEMSER`/`MEMANTI` alone -- verify `MEM`'s and
  `MEM1T1R`'s existing passing examples still pass after the fix.
  Once fixed, build `MEMSER`'s and `MEMANTI`'s layouts following this
  ADR's pattern, with a real Magic-verified extraction and a
  structurally-scoped LVS example each, the same shape as
  `examples/mem1t1r_layout_to_lvs/`.
- If this repository ever gains process layers capable of representing
  a real selector transistor, revisit whether `MEM1T1R` should become
  a *native* device (its own `device mosfet`-class rule alongside a
  real `MEM` sub-instance) rather than a hierarchical composition --
  that would be a real architectural change warranting its own ADR,
  not a silent layout edit.
- `cells/MEM1T1R/layout/mem1t1r.mag`'s `WL` pin still carries no
  connectivity at all. Once a decision is made about how (or whether)
  to represent selector gating in this placeholder process, wire it to
  something real, and update `examples/mem1t1r_layout_to_lvs/`
  accordingly.
