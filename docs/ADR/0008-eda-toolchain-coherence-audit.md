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

Two classes of gap turned up.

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
**Already fixed** by adding `.include "../../../models/mem.spice"` to
all six affected files; verified by re-running the static resolution
check with `MEM_MODEL_TE_BE` now reachable from every one of them.
(MEMSER/MEMPAR/MEMXBAR-based files, in both `cells/*/tests/` and
`examples/`, are self-contained behavioral placeholders with no such
dependency and were already fine.)

**2. Corner/Monte-Carlo parameter cards have no effect on simulation,
in either domain -- deferred to this ADR, not fixed inline.**

- *SPICE*: `cells/MEM/spice/mem.spice`'s
  `.subckt MEM ... PARAMS: Ron=10k Roff=1Meg ...` hardcodes its own
  numeric defaults (copied from the `tt` corner) instead of forwarding
  the corner card's `.param` values. `X1 te be MEM InitialState=0.4`
  in a test bench never passes `Ron=`/`Roff=`/etc., so the subckt
  always falls back to its own literal defaults regardless of which
  corner file (`models/{tt,ff,ss,mc}/mem.spice`) was `.include`d.
  Confirmed the corner files carry genuinely different values (`Ron`:
  10k/8k/12k/`agauss(10k,...)` across tt/ff/ss/mc) that are silently
  never read.
- *Verilog-A*: worse -- there is no wrapper/model split at all.
  `cells/MEM/veriloga/mem.va` defines its own `module MEM(...)`, a
  full independent reimplementation of the same equations with its own
  inline literal defaults, rather than instantiating
  `MEM_MODEL_TE_BE` from `models/mem.va`. `models/{tt,ff,ss,mc}/mem.va`
  (which define `` `define MEM_TT_Ron`` -style macros, per their own
  header comment, meant to parameterize `MEM_MODEL_TE_BE` at
  instantiation) are entirely orphaned -- nothing includes or
  references them, and `models/mem.va`'s `MEM_MODEL_TE_BE` module
  itself is never instantiated by any cell.

Real-toolchain research to ground the fix, since the contributor
specifically asked how the actual tools resolve this rather than
guessing: SkyWater sky130's `models/sky130.lib.spice` selects a corner
via named `.lib <corner> ... .endl` sections (`tt`, `ff`, `ss`, `sf`,
`fs`, plus RC-only `ll`/`hh`/`hl`/`lh` variants), chosen by a testbench
via `.lib "sky130.lib.spice" tt`; the BSIM `.model` cards inside each
section carry corner-specific values as ordinary `.model` parameters,
which is the standard, well-established SPICE mechanism for a
`.model`/`.subckt` parameter to be driven by an outer `.param`/`.lib`
scope via an expression rather than a hardcoded literal. For the
Verilog-A/OSDI path specifically, ngspice's own OSDI documentation
states an OpenVAF-compiled model is instantiated with a device line
starting with `N`, bound to a `.model` card -- the same
`.model`-card-carries-corner-values mechanism as native SPICE, not
`X`-subckt syntax. This means the fix for both domains converges on
one pattern: a corner is selected by which `.param`-only file got
included, and every layer that sits between that `.param` scope and
the actual device/model card must forward values by reference
(`{Ron}`), never redeclare them as its own hardcoded default.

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

**4. Two tool-input files are not real, executable input to the tool
[[0007-foss-eda-toolchain]] claims consumes them.** This corrects that
ADR's Consequences claim.

- `pex/rules.tcl` is never `source`d by `openmempdk.magicrc`,
  `openmempdk.tech`, or anything else in the repository -- confirmed
  by grep, zero references outside the file itself. Magic's real
  parasitic-extraction parameters (sheet/contact resistance,
  fringe/overlap/broadside capacitance) belong inside the tech file's
  own `extract` block (`resist`, `areacap`, `perimc`, `sidewall`
  subsections), not a free-standing Tcl namespace nothing loads.
- `lvs/setup.tcl` and `lvs/device_map.txt` contain no real Netgen LVS
  API calls (`equate`, `permute`, `property`, `flatten`) -- just a Tcl
  namespace of descriptive strings for humans to read. Even with real
  numeric values filled in, running Netgen against this file today
  would configure nothing.
- Lower confidence, unverified against a live Magic build (none
  available in this environment): `libs.tech/openmempdk/magic/openmempdk.tech`'s
  `extract` block (`device MEM M1 MEMOX M2` / `terminals TE=M2 BE=M1` /
  `parameter Ron`) does not match the device-extraction grammar
  documented for real Magic tech files as far as could be checked
  without loading it. The file's own TODO already flags it as a stub;
  worth being explicit that it likely will not parse, not only that
  its values are placeholders.
- Same caveat, a different tool: `libs.tech/openmempdk/klayout/openmempdk.lyt`'s
  `<connectivity><symbols><connection><name>MEM</name><source-layer>M1
  </source-layer><through-layer>MEMOX</through-layer><target-layer>M2
  </target-layer></connection></symbols></connectivity>` block does not
  match the `<connectivity>` schema KLayout's own technology-manager
  documentation describes (a flat list of same-net layer groupings for
  its net tracer, not a named-device source/through/target structure).
  Unverified against a live KLayout parse (not installed here); XML
  parsers commonly ignore unrecognized elements rather than erroring,
  so this block most likely loads silently and does nothing, rather
  than failing loudly.

**5. No digital-domain test artifact exists at all yet** (distinct from
"not yet run" -- there is nothing to run). `cells/<device>/tests/`
contains exactly one file per device, always `test_<device>.spice`;
`cells/<device>/verilog/*.v` has no companion testbench (an
`initial`/stimulus block, or a `cocotb` Python test), so
`scripts/eda_tools.py`'s two *required* digital-sim/synthesis tools
(Icarus Verilog, Yosys) have nothing to actually simulate or
synthesize against today beyond a bare syntax parse of a module with
no behavior. `tests/smoke_manifest.md` already planned exactly this
kind of check ("Parse all Verilog files for syntax completeness") but,
like the rest of that manifest, it was never implemented -- item 1 of
that same manifest ("Parse all SPICE files for missing include paths")
is precisely finding 1 above, caught by hand in this audit rather than
by the automation the manifest already called for.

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

What checks out cleanly, so scope stays honest: GDS layer/datatype
numbers agree end to end (`rules_db/layers.yaml` ->
`openmempdk_layers.map` -> `drc/rules.lydrc`); `drc/rules.lydrc` uses
real KLayout DRC Ruby DSL calls (`input()`, `.width()`, `.output()`)
and would actually run; `.mag` layout files use valid Magic geometry
syntax; `libs.tech/openmempdk/klayout/pymacros/openmempdk_pcells.py`
uses real `klayout.db` Python API calls with layer numbers matching
`rules_db/layers.yaml`; Verilog/Liberty pin names and directions agree
with each other for all six devices; `.sym` files are real,
round-trip-safe xschem symbols
([[0004-compact-model-parameter-linkage]]-era work), and (as of finding
3) now also pin-order-correct against their `.subckt`.

# Decision

**Record the corner/Monte-Carlo and tool-input gaps here; do not fix
them in the same pass as this audit.** The corner/MC fix touches every
device that wraps `MEM_MODEL_TE_BE` (`MEM`, `MEMANTI`, `MEM1T1R`) in
both the `spice` and `veriloga` views, and should be verified against
a real ngspice (>= 39, OSDI-enabled) and OpenVAF build before merging
broadly -- neither is installed in this environment. The `pex`/`lvs`
tool-input gap needs a real Magic and Netgen build to validate the
replacement syntax against, for the same reason. Filing this now
prevents the finding from being lost, without shipping an unverified
rewrite across six devices.

**Target design for corner/MC wiring (Future Work, not yet
implemented):** keep the existing per-corner-directory layout
(`models/<corner>/<name>.{spice,va}`, selected by which file a
testbench or top netlist `.include`s) -- it is a legitimate alternative
to sky130's single-file `.lib`/`.endl` sections and is not itself the
defect. What must change is that every layer between the included
corner `.param` scope and the actual device sits by *reference*, never
by *redeclaration*:
- `models/mem.spice`'s `MEM_MODEL_TE_BE` and `cells/MEM/spice/mem.spice`'s
  `MEM` wrapper stop hardcoding numeric `PARAMS:` defaults for
  corner-controlled quantities (`Ron`, `Roff`, `Vset`, `Vreset`, `Ton`,
  `Toff`, `Temperature`); those become forwarded expressions
  (`Ron={Ron}`) so an uninstantiated parameter resolves against
  whichever corner's `.param Ron` is in scope, while still allowing a
  specific instance to override explicitly. `InitialState` and `Area`
  are legitimate per-instance choices, not corner-controlled, and keep
  literal defaults.
- `cells/MEM/veriloga/mem.va` stops duplicating `MEM_MODEL_TE_BE`'s
  physics and instead becomes a thin wrapper that hierarchically
  instantiates `MEM_MODEL_TE_BE` from `models/mem.va` -- structurally
  mirroring the SPICE side -- for direct Verilog-A simulators.
  Separately, for the ngspice+OpenVAF/OSDI path specifically, the
  compiled model is bound via a `.model` card whose parameters are
  `{Ron}`-style expressions (the same corner-forwarding pattern as
  native SPICE, per ngspice's own OSDI device-instantiation model),
  instantiated with an `N`-prefixed device line.
- Monte Carlo needs no new mechanism: `models/mc/mem.spice`'s existing
  `.param Ron = 'agauss(10k, 10k*SigmaRon, 3)'` is already the standard
  ngspice idiom and starts working correctly the moment the forwarding
  fix above lands, since MC in this design is just another corner
  whose `.param` values happen to be randomized expressions.

**Target remediation for `pex/rules.tcl` and `lvs/setup.tcl` (Future
Work, not yet implemented):** either (a) move `pex/rules.tcl`'s values
into `openmempdk.tech`'s `extract` block directly, since that is where
Magic actually reads parasitic-extraction parameters from, and give
`lvs/setup.tcl` real Netgen `equate`/`property` calls once a Netgen
build is available to validate against; or (b), if keeping them as
separate generated files is preferred for `rules_db/`-traceability
reasons, have `openmempdk.magicrc`/the Netgen setup wrapper actually
`source` them so the claim in [[0007-foss-eda-toolchain]] and
`docs/eda-toolchain.md` ("consumes `pex/rules.tcl`" / "consumes
`lvs/setup.tcl`") becomes true rather than aspirational. Either way,
until one of these lands, [[0007-foss-eda-toolchain]]'s Decision table
and `docs/eda-toolchain.md`'s tool table should be read as describing
the *intended* consumer, not a verified-working one, for the Magic and
Netgen rows specifically.

# Alternatives Considered

**Fix the corner/MC wiring and the `pex`/`lvs` gaps immediately, in
this same change.** Rejected: both fixes are unverifiable in this
environment (no ngspice, OpenVAF, Magic, or Netgen binary available to
actually load the rewritten files against), and both touch every
primitive device across one or two views each. Landing an unverified
rewrite across that much of the repository risks trading a known,
visible failure (missing `.include`, which errors loudly) for an
unknown, silent one. Recording the design decision now and doing the
rewrite once a real build is available to check against is safer.

**Switch to sky130-style single-file `.lib`/`.endl` corner sections
instead of the current per-directory-per-corner files.** Considered,
not adopted: the defect is not how corners are organized on disk (both
are legitimate, real-world patterns), it is that the model-equations
layer hardcodes its own defaults instead of forwarding whatever
`.param` scope is active. Keeping `models/<corner>/<name>.{spice,va}`
avoids an unrelated, purely organizational rewrite.

**Leave the corner cards as documentation-only ("aspirational,"
matching [[0001-project-philosophy]]'s placeholder-values stance) and
not treat this as a bug.** Rejected: [[0001-project-philosophy]]'s
placeholders are about *numeric values* being provisional, not about
whole mechanisms being silently disconnected. A corner card with a
provisional-but-wired `Ron` value is the intended kind of placeholder;
a corner card whose value is never read by anything is a different,
worse problem -- selecting `ff` vs `ss` in the wizard's Parameter
Cards tab currently changes nothing about what gets simulated, which
would mislead a contributor relying on it.

# Consequences

**Repository organization.** New: this file
(`docs/ADR/0008-eda-toolchain-coherence-audit.md`). Modified for the
`.include` fix: `cells/{MEM,MEMANTI,MEM1T1R}/tests/test_*.spice` and
`examples/{analog_programming,digital_memory,single_mem}/spice/*.spice`.
Modified for the symbol pin-order fix:
`cells/{MEM,MEMANTI,MEMPAR,MEMSER}/symbol/*.sym`,
`cells/MEM1T1R/symbol/mem1t1r.sym`, and
`scripts/pdk_wizard/tests/test_symbol_format.py` (updated its `MEM_SYM`/
`MEM1T1R_SYM` literals and pin-order assertions to match). Removed:
`libs.tech/openmempdk/extract/` (finding 6); modified
`libs.tech/openmempdk/README.md` accordingly.

**Corrects [[0007-foss-eda-toolchain]].** That ADR's Consequences
section claimed `pex/rules.tcl` and `lvs/setup.tcl` "already targeted
Magic- and Netgen-flavored Tcl" with no format change needed. This
audit found that claim too strong: the files are Tcl, and describe the
right concepts, but are not files either tool's real command/config
API would currently do anything useful with. [[0007-foss-eda-toolchain]]'s
own Future Work already anticipated this risk ("fixing whatever
`pex/rules.tcl`/`lvs/setup.tcl` syntax gaps [an end-to-end run]
surfaces"); this ADR makes that risk concrete ahead of that run rather
than leaving it to be discovered by it.

**Trust.** Until the Future Work items below land, a contributor
should not assume selecting a different corner or Monte-Carlo card in
the wizard changes simulation results, nor that `pex/rules.tcl`/
`lvs/setup.tcl` configure Magic/Netgen today. Both are visible,
specific, and now written down, rather than silent. The symbol
pin-order bug (finding 3) is fully resolved, not deferred.

# Future Work

- Implement the corner/MC parameter-forwarding fix described in
  Decision, for `MEM`, `MEMANTI`, and `MEM1T1R` in both `spice` and
  `veriloga` views. Verify against a real ngspice (OSDI-enabled) and
  OpenVAF build once available -- this environment has neither
  installed.
- Add a corner-sweep smoke test (instantiate the same device under
  `tt`/`ff`/`ss`/`mc` in turn and assert the simulated operating point
  actually differs) so this class of silently-inert corner card cannot
  regress without a test noticing.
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
- Resolve `pex/rules.tcl`/`lvs/setup.tcl` per the two remediation
  options in Decision, once a real Magic/Netgen build is available to
  validate the replacement syntax against.
- Verify `libs.tech/openmempdk/magic/openmempdk.tech`'s `extract`
  block against a real Magic build; replace `device`/`terminals`/
  `parameter` with whatever Magic's actual device-extraction grammar
  requires.
- Verify `libs.tech/openmempdk/klayout/openmempdk.lyt`'s
  `<connectivity>` block against a real KLayout parse (`klayout -b`
  loading the technology and checking the net tracer picks up the
  intended MEM connectivity); replace the `<symbols>`/named-device
  structure with KLayout's real same-net layer-grouping schema if it
  turns out not to be recognized.
- Write an actual digital-domain test artifact for at least one device
  (a `cells/<device>/tests/test_<device>.v` Icarus Verilog testbench,
  or a `cocotb` Python test) so Yosys/Icarus Verilog -- both *required*
  registry entries -- have something real to run, not just a module to
  parse.
- Implement `tests/smoke_manifest.md`'s already-planned checks (missing
  SPICE includes, Verilog-A/Verilog syntax completeness, LEF/KLayout/
  Magic tech-file syntax, directory-template completeness) as an actual
  script, per its own closing line ("These checks should later migrate
  into CI") -- this audit performed item 1 of that manifest by hand and
  found real bugs by doing so; automating it prevents needing to repeat
  that by hand again.
- Once the above land, correct [[0007-foss-eda-toolchain]]'s
  Consequences claim (or mark this ADR as having superseded that
  specific claim) and downgrade/update `docs/eda-toolchain.md`'s tool
  table accordingly.
- Re-run this same coherence-audit methodology (trace every
  `.include`/instantiation chain a tool would actually follow, don't
  trust the docs) after any future change to `models/`, `cells/*/spice`,
  `cells/*/veriloga`, `cells/*/symbol`, or the
  `libs.tech/openmempdk/{magic,netgen,klayout}/*` files -- it is what
  caught all of the above.
