# Changelog

All notable changes to OpenMemPDK will be documented in this file.

The format follows a Keep a Changelog style, adapted for PDK releases.

## [Unreleased]

### Added

- `rules_db/`: the authoritative, program-format source of truth for
  layers, design rules, and extraction (PEX) parameters (`layers.yaml`,
  `design_rules.yaml`, `extraction_parameters.yaml`).
- `scripts/pdk_wizard/`: a Tkinter GUI for editing `rules_db/`, with an
  Overview completeness dashboard (with double-click navigation to a
  section's tab or a listed Markdown file), a Layers editor with a stack
  reposition helper and cross-section preview, a Design Rules editor and
  an Extraction Rules editor each with a live visual diagram per
  record, a Docs tab to view/edit any Markdown file in the repo, and a
  Help menu. Saving regenerates
  `libs.tech/openmempdk/klayout/openmempdk.lyp`,
  `libs.tech/openmempdk/klayout/openmempdk_layers.map`,
  `docs/foundry_handoff_template/layer_map.csv`,
  `docs/foundry_handoff_template/design_rules.csv`,
  `docs/foundry_handoff_template/pex_parameters.csv`,
  `drc/rules.drc`, and `pex/rules.tcl` from `rules_db/` in one action.
- `wizard.py`: a repo-root launcher for the PDK Wizard (`python3 wizard.py`).
- `docs/foundry-information-requirements.md` and
  `docs/foundry_handoff_template/`: a concrete starter package for the
  foundry-owned portion of the PDK.
- `docs/ADR/`: Architecture Decision Records, starting with 0001
  (project philosophy and repository architecture) and 0002 (the rule
  database and PDK Wizard).
- `rules_db/devices.yaml` and the wizard's Devices tab: register a
  device's LVS recognition rule -- a `native` device's layer stack and
  terminal roles, or a `hierarchical` device's composition -- including
  custom devices, with a live diagram per record (see
  [ADR 0003](docs/ADR/0003-device-recognition-rules.md)).
- `rules_db/device_models.yaml` and the wizard's Device Models tab: the
  selector binding a device to a named compact model, independent of
  its physical layer stack. The Models tab and Parameter Cards tab are
  direct text editors over a model's real, hand-authored definition
  (`models/<name>.spice`/`.va`, equations) and per-corner parameter
  cards (`models/<corner>/<name>.spice`/`.va`, values only --
  `tt`/`ff`/`ss`/`mc`, Monte Carlo expressed as a jittered value rather
  than a separate equation). No schema or code generation is involved
  for either (see
  [ADR 0004](docs/ADR/0004-compact-model-parameter-linkage.md)).
- A native device's real extraction algorithm now lives in its own
  `extracted` view (`cells/<device>/extracted/<device>.tcl`), a view
  alongside `layout`/`symbol`/`spice`/`veriloga`/`verilog`/`liberty`/
  `tests`, edited directly or via the wizard's Extracted tab;
  `lvs/setup.tcl` now generates only cross-device metadata (ports,
  descriptive text), never a device's extraction procedure (see
  [ADR 0005](docs/ADR/0005-lvs-extraction-procedures-are-hand-authored.md)
  and [ADR 0006](docs/ADR/0006-extracted-view-per-cell.md)).
- The wizard's Symbol tab: draw a device's schematic `symbol` view
  (`cells/<device>/symbol/<device>.sym`) by assigning each pin a
  name/direction/side rather than raw xschem coordinates -- body and
  pin geometry are laid out automatically, with a live canvas preview.
  Loading and saving without editing reproduces the file byte-for-byte.
- The wizard's By Element tab: an alternate, per-device navigation mode
  showing everything relevant to one device -- recognition, symbol,
  extracted view, model binding, model definition, parameter cards, and
  any design/extraction rules that mention it -- in one place, with
  jump buttons into the real editing tab for each. Pure navigation; it
  owns no data of its own.
- Design Rules tab: rule IDs can be auto-generated from the layer(s),
  check type, and how many existing rules already share that
  combination (e.g. `M1.W.1`, `M1.W.2`; a layer set matching a native
  device's full stack names that device instead), via an "Auto-name"
  button or automatically while a still-unnamed rule's layer/check type
  is being picked -- never overwriting a name typed by hand.
- `scripts/pdk_wizard/tests/`: a real, isolated automated test suite
  (stdlib `unittest`) replacing the ad hoc headless-Tk verification
  scripts used until now -- covers the data model, the schema
  registries' coherence with their canvas renderers, `symbol_format.py`,
  `rules_db/` load/save, the exporters, the Overview scan, and headless
  GUI regression tests for three bugs caught while writing it. Nothing
  in it writes to the real repository. Run with `python3 -m unittest
  discover -s scripts/pdk_wizard/tests -t scripts -v` from
  `openmempdk/`.
- `docs/ADR/0007-foss-eda-toolchain.md` and `docs/eda-toolchain.md`: the
  reference FOSS EDA toolchain (xschem, ngspice/Xyce, OpenVAF, Magic,
  KLayout, Netgen, Yosys, OpenROAD, OpenSTA, Icarus Verilog/Verilator,
  OpenLane2, GTKWave, cocotb), one tool per concern, each tied to a
  specific `cells/<device>` view or `rules_db/`-generated file, covering
  analog, digital, and mixed-signal design against this PDK. New
  standalone, dependency-free `scripts/eda_tools.py` checks (and, for a
  safe non-privileged few, installs) each tool, usable on its own
  (`python3 scripts/eda_tools.py check`) or from the wizard's new
  **Toolchain tab**, which is a thin presentation layer over it and
  never runs an install command without an explicit, per-click
  confirmation naming the exact command.

### Fixed

- `cells/{MEM,MEMANTI,MEM1T1R}/tests/test_*.spice` and
  `examples/{analog_programming,digital_memory,single_mem}/spice/*.spice`:
  added the missing `.include "../../../models/mem.spice"` -- without
  it, `MEM_MODEL_TE_BE` (instantiated by `cells/MEM/spice/mem.spice`'s
  `XCORE` line) was never defined in the include chain, so ngspice
  would fail every one of these six decks with "unable to find
  definition of subcircuit MEM_MODEL_TE_BE". Found by a coherence audit
  tracing what each registered EDA tool actually requires as input
  against what the repository actually produces (see
  [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md)).
- `cells/{MEM,MEMANTI,MEMPAR,MEMSER,MEM1T1R}/symbol/*.sym`: reordered
  each symbol's pin declarations to match its `.subckt`'s positional
  port order (`TE, BE` / `WL, BL, SL`). xschem's `@pinlist` netlists
  pins in symbol-declaration order, so the previous order would have
  had a schematic-first flow silently swap `TE`/`BE` (backwards
  `Vset`/`Vreset` polarity) or `BL`/`SL` on every device except
  `MEMXBAR`. A pure reorder with no geometry change; also updated
  `scripts/pdk_wizard/tests/test_symbol_format.py`'s embedded snapshot
  literals and pin-order assertions, which had gone stale (see
  [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md)).
- Corner/Monte-Carlo parameter forwarding, verified against a real
  ngspice build: `models/mem.spice` and every device wrapper
  (`cells/{MEM,MEMANTI,MEM1T1R}/spice/*.spice`) now forward
  corner-controlled `PARAMS:` by reference instead of hardcoding their
  own literal defaults, so switching corner cards (`tt`/`ff`/`ss`/`mc`)
  now genuinely changes simulation results (confirmed: `tt`/`ff`/`ss`
  give three different, correctly-computed currents for all three
  devices). Verifying this surfaced and fixed four more independent,
  real ngspice bugs: `limit(x, lo, hi)` silently evaluates to `0`
  instead of clamping in this ngspice build (replaced with
  `max(lo, min(hi, x))` everywhere it was used -- `models/mem.spice`,
  `cells/{MEMSER,MEMPAR}/spice/*.spice` -- which also means
  `InitialState` now actually affects `MEM`/`MEMANTI`/`MEM1T1R`/
  `MEMSER`/`MEMPAR` simulation for the first time); `models/mc/mem.spice`'s
  `.param Ron = 'agauss(...)'` (single-quote delimiter, expression
  `sigma`) produced `inf` instead of a distribution (fixed: curly
  braces, precomputed literal sigma); `cells/MEMSER/spice/memser.spice`'s
  `Orientation=VERTICAL` `PARAMS:` default crashed with a `Formula()
  error` because ngspice's `PARAMS:` doesn't support string values at
  all (removed -- it was layout-only and unused in the equation
  anyway, from the `.spice`/`.sym` views);
  `cells/MEMXBAR/spice/memxbar.spice`'s zero-device `.subckt` crashed
  ngspice outright on `.op` (an internal assertion, not a SPICE error)
  because both ports were left floating (added a placeholder
  high-value resistor); `examples/crossbar8x8/spice/crossbar8x8.spice`
  used an invalid backslash line continuation and didn't match
  `MEMXBAR`'s real 2-port interface (rewritten to match
  `crossbar32x32.spice`'s already-correct usage). All twelve real
  `.spice` files in the repository now run cleanly against a real
  ngspice build. See [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md).
- `cells/MEM1T1R/veriloga/mem1t1r.va`: replaced a `transition(...)`-wrapped
  expression with the same expression unwrapped -- OpenVAF does not
  implement Verilog-A's `transition()` function, confirmed by
  compiling every `.va` file in the repository against a real OpenVAF
  build (10 of 11 compiled cleanly on the first try; this was the one
  failure). All 11 now compile cleanly.
- `libs.tech/openmempdk/klayout/openmempdk.lyt`'s `<connectivity>`
  block: replaced an invalid `<symbols>`/named-device structure
  (confirmed, with a real KLayout build, to be a genuine XML parse
  error, not a silent no-op as originally guessed) with KLayout's real
  same-net layer-grouping syntax (`<connection>layer,via,layer</connection>`,
  confirmed against real KLayout documentation and a working test
  load). The file now loads cleanly in a real KLayout build.
- `drc/rules.lydrc` renamed to `drc/rules.drc`: the `.lydrc` extension
  made KLayout's `-r` dispatch it to the XML-wrapped macro loader
  instead of the plain-Ruby DRC-DSL interpreter its actual content
  (`report`, `input`, `.width()`, `.output()`) needs -- confirmed with
  a real KLayout build (the identical content runs correctly once
  renamed `.drc`). Updated every reference to the old path
  (`scripts/pdk_wizard/exporters.py`, `scripts/eda_tools.py`,
  `scripts/check_placeholders.py`, `scripts/pdk_wizard/gui/app.py`,
  and non-ADR docs).

### Removed

- `libs.tech/openmempdk/extract/` (`openmempdk_extract.tcl` and its
  README): a dead, unreferenced extraction stub predating
  [ADR 0006](docs/ADR/0006-extracted-view-per-cell.md)'s decision that
  a device's real extraction procedure lives at
  `cells/<device>/extracted/<device>.tcl`. Nothing sourced it; removed
  rather than left to be mistaken for the canonical location (see
  [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md)).

### Known issues (see [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md))

- `libs.tech/openmempdk/magic/openmempdk.tech` does not load in a real
  Magic build at all -- confirmed far deeper than previously guessed:
  the whole top-level file format predates Magic 8.x's real
  `tech`/`version`/`styles`/`cifoutput`/`cifinput` block structure, and
  even a corrected skeleton can't represent the repository's own
  `.mag` files' overlapping layers without a genuine multi-plane
  redesign. A working minimal skeleton and the real `contact`/`compose`
  syntax are confirmed; the `extract device` mapping for a 2-terminal
  overlap device is still open. Deliberately not fixed in this pass --
  see ADR 0008 finding 4 for the precise, tool-verified remaining
  work.
- `lvs/setup.tcl` sources cleanly under a real Netgen build but calls
  none of Netgen's real LVS API (`lvs`/`equate`/`permute`/`property`,
  confirmed present); still configures no actual LVS behavior. Blocked
  on the Magic extraction work above producing a real netlist to test
  against.
- The Verilog-A/OSDI corner-forwarding path is designed (mirroring the
  now-verified SPICE-side fix) but unverifiable in this environment:
  this ngspice build (ngspice-36) confirmed does not support `.osdi`
  at all (needs `>= 39`).
- No digital-domain test artifact exists at all yet -- `cells/<device>/verilog/*.v`
  has no companion testbench (Icarus Verilog/cocotb), so the two
  required digital-sim/synthesis tools have nothing real to run against
  today. Neither tool is installed in this environment.
  `tests/smoke_manifest.md` already planned the automation that would
  have caught issues like these; it was never implemented.

## [0.1.0] - 2026-07-06

### Added

- Initial repository scaffold modeled after established OpenPDK conventions.
- Technology directories under `libs.tech/` and `libs.ref/`.
- Six-layer virtual memristive process definition.
- Primitive device libraries for `MEM`, `MEMSER`, `MEMPAR`, `MEMANTI`, `MEM1T1R`, and `MEMXBAR`.
- Placeholder compact-model structure for `tt`, `ff`, `ss`, and `mc` corners.
- Magic, KLayout, LEF, LVS, and parasitic-extraction placeholder collateral.
- Example projects and contributor-facing documentation.

### TODO

- Replace placeholder compact models with validated research-grade models.
- Replace provisional rule values with traceable technology data.
- Add automated regression checks for layout, LVS, and extraction flows.
