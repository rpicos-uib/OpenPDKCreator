# Changelog

All notable changes to OpenPDKCreator will be documented in this file.

The format follows a Keep a Changelog style, adapted for PDK releases.

## [Unreleased]

### Added

- Real multi-project support and a real, honestly-bounded importer for
  external open_pdks-format PDKs. See
  [ADR 0017](docs/ADR/0017-multi-project-support-and-open-pdks-import.md).
  Every non-default project lives as one self-contained subtree,
  `projects/<name>/{rules_db,cells,models,libs.tech}/` --
  `python3 wizard.py --project <name>` opens (or creates, blank) one;
  `openmempdk` itself is untouched, staying exactly where it is today.
  `scripts/pdk_wizard/project_paths.py` (new) is the single,
  authoritative definition of the convention, shared by the wizard and
  the new `scripts/import_open_pdks.py`. `File > Save` only regenerates
  final-format tech files for the default project; a non-default
  project's `rules_db/*.yaml` is still written, with a clear status
  message explaining why the rest is skipped.
  `scripts/import_open_pdks.py` imports a real external PDK in four
  honestly-bounded phases: real, reliable layer import from its `.lyp`;
  real technology files linked in verbatim, never parsed; device/cell
  views linked via the same machinery the New Element wizard already
  uses (or honestly reported and linked as one reference file when no
  per-device split exists); and best-effort, regex-based design-rule
  extraction that reports what it can't confidently parse rather than
  guessing. Verified against a real, fetched subset of IHP's own
  open-source SG13G2 PDK: 377 real layers imported byte-accurate, and
  5 real design rules extracted with byte-accurate numeric values
  (3 real composite checks correctly skipped, not guessed at). A real
  bug was caught during this verification: a value-variable-to-JSON-key
  indirection was computed but never used, silently leaving every
  extracted rule's value `None` until caught by comparing against the
  real source by hand. A second real bug was caught by running the full
  test suite: unconditionally reassigning the `gui/*.py` module path
  constants on every `WizardApp` construction silently broke
  `test_gui.py`'s own scratch-directory test isolation for the default
  project -- fixed by skipping that reassignment entirely when the
  default project is active.

- `scripts/import_open_pdks.py` wired into the wizard GUI itself: the
  Toolchain tab's new "Import PDK..." button
  (`gui/import_pdk_dialog.py`, `ImportPdkDialog`) collects the external
  PDK root, project name, optional `libs.ref` family, and a dry-run
  checkbox, then calls `import_open_pdks.run_import` in-process after
  an explicit confirmation naming exactly what will happen -- the same
  footing "Package as open_pdks..." already established. Deliberately
  deferred out of ADR 0017's original pass so the import logic could be
  verified standalone first; see that ADR's Future Work. Verified for
  real inside the container against the same IHP scratch data: a
  dry-run wrote nothing and matched the CLI's own summary exactly; a
  real run wrote real files under `projects/<name>/`; the
  `"openmempdk"` name guard correctly refuses to import over the
  default project. New `scripts/pdk_wizard/tests/
  test_import_pdk_dialog.py` (10 tests) covers the dialog's own
  validation/confirmation/error-handling, mocking `run_import` itself
  (already covered separately against real data) -- full suite now 210
  tests, all passing.

- `tutorial/walkthrough.tex` extended with a new "Multi-project support
  and importing a real open_pdks PDK" section covering the work above:
  the real IHP evidence behind the importer's design, a real, captured
  `import_open_pdks.py` log against a real local IHP subset, and two
  real screenshots of the Wizard opened against the resulting imported
  project (`--project`) -- produced by a new
  `tutorial/generate_import_screenshots.py`, which imports into a real,
  temporary `projects/ihp_sg13g2_demo/` and deletes it again afterward
  (IHP's own real source data is not redistributed in this repository).
  Two new Appendix module subsections (`project_paths.py`,
  `import_open_pdks.py`, twelve modules total now). Found and fixed the
  same class of LaTeX bug as the previous walkthrough session: three
  function signatures overflowing their `description`-list label.

- `tutorial/walkthrough.tex` extended to cover the Toolchain tab's
  `Package as open_pdks...` action (a real, freshly captured screenshot
  plus real, captured `export_open_pdks.py` output), a new "The
  open_pdks format" section (`libs.tech/`'s flat per-tool layout,
  `libs.ref/`'s real open_pdks naming convention, the three content
  rewrites packaging needs, verified electrical equivalence between
  source and packaged trees), and a new Python function reference
  appendix -- every real, public function across the ten core modules
  underneath the wizard GUI (`models.py`, `schema.py`, `project_io.py`,
  `exporters.py`, `export_open_pdks.py`, `eda_tools.py`,
  `check_cell_coherence.py`, `symbol_format.py`, `completeness.py`,
  `element_scaffold.py`), cross-referenced from every relevant existing
  section. Regenerating the screenshots for the new content also
  refreshed three pre-existing figures to reflect this repository's
  real current state (the new Toolchain button, current placeholder
  counts); `slides.pdf` recompiled to match. Found and fixed two real
  LaTeX bugs along the way: Unicode box-drawing characters inside an
  `lstlisting` (fatal under the `listings` package's default encoding)
  and two function signatures overflowing their `description`-list
  label (which doesn't wrap regardless of manual break hints).

- `libs.tech/` flattened from `libs.tech/openmempdk/<tool>/` to a literal
  `libs.tech/<tool>/` (`magic/`, `klayout/`, `netgen/`, `lef/`),
  matching real open_pdks exactly -- confirmed against real, fetched
  `fossi-foundation/open-pdks` source (`sky130/Makefile.in`'s
  `MAGICTOP = libs.tech/magic`: the directory is flat, but the staged
  file keeps the PDK's own name, so filenames here
  (`openmempdk.tech`, `openmempdk.magicrc`, etc.) are unchanged). See
  [ADR 0015](docs/ADR/0015-flatten-libs-tech.md). Found and fixed two
  real relative-path bugs invisible to a literal-substring grep:
  `netgen/openmempdk_setup.tcl`'s repo-root traversal (`.. .. ..` ->
  `.. ..`) and `magic/README.md`'s one-level-too-deep ADR link.
  Removes the need for `examples/mem_packaged_layout_to_simulation/
  run.sh`'s bridge subckt to guess at a path depth -- though the
  bridge itself still applies, since it exists for a separate reason
  (the extraction rule's hardcoded bare `MEM` name, not a path-depth
  issue). Re-verified end to end against real tools: all 6
  `examples/*/run.sh` (including 3 real, passing Netgen LVS runs), the
  full 200-test wizard suite, and a live `eda_tools.resolve_launch()`
  check for Magic/KLayout.

- `libs.ref/openmempdk_pr/` is now a real, populated open_pdks-format
  packaged PDK (`{mag,xschem,spice,veriloga,verilog,lib,lef,extracted,
  tests}/`, real open_pdks library-exchange filenames), generated from
  `cells/<device>/<view>/*` and `models/*` by the new
  `scripts/export_open_pdks.py` -- the concrete missing "last step"
  between authoring technology data in the wizard and a real EDA tool
  being able to consume this PDK the way it would consume sky130. Real
  Magic/xschem verification (during design, and via a new packaged-tree
  tier in `scripts/check_cell_coherence.py`) found three real content
  rewrites a plain copy-and-rename can't skip: a hierarchical device's
  `.mag` `use <subcell>` reference, a packaged `.spice` file's
  `.subckt`/hierarchical-instantiation names (to match what a renamed
  `xschem/*.sym` will actually netlist), and cross-device `.include`
  paths -- confirmed with a real end-to-end `ngspice` simulation running
  purely against the packaged tree. See
  [ADR 0014](docs/ADR/0014-open-pdks-format-packaging.md). The
  Toolchain tab's toolbar gained a "Package as open_pdks..." button
  (plus an "Also remove stale files" checkbox for `--clean`), calling
  `export_open_pdks.export_all()`/`clean_stale()` in-process -- the
  same footing as `exporters.export_all()` in `File > Save`, since
  packaging involves no external tool, unlike Install/Launch.
  `examples/mem_packaged_layout_to_simulation/` chains a real Magic
  extraction and ngspice simulation purely against the packaged tree
  (closing ADR 0014's last Future Work item), reproducing
  `examples/mem_layout_to_simulation/`'s own value exactly
  (`i(vte)=-9.90099e-07`) -- and found one more real gap doing so:
  `libs.tech/`'s extraction rule still hardcodes the bare `MEM` name
  (deliberately out of ADR 0014's renaming scope), which doesn't match
  the packaged `openmempdk_pr__mem` subckt; bridged with a small,
  documented adapter subckt in that example's own `run.sh`.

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
  `libs.tech/klayout/openmempdk.lyp`,
  `libs.tech/klayout/openmempdk_layers.map`,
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
- `libs.tech/klayout/openmempdk.lyt`'s `<connectivity>`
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
- `symbol_format.py` and all six `cells/<device>/symbol/*.sym` files:
  pins were declared with `P` lines, which are not a recognized xschem
  primitive at all -- a symbol built from them netlists with **zero**
  pins in real xschem, confirmed against a real 3.4.7 build. Real
  xschem pins are `B` (box) elements on layer 5 carrying a `name=`
  attribute; the previous `B 5 ... {name=BODY}` body-outline box was
  consequently being read as a pin literally named "BODY". Rewrote the
  pin/body rendering to match xschem's own `make_sym_from_spice.awk`
  reference generator (real pins: a small `B 5` box at the outward tip
  plus a decorative `L` leg; body: four `L` lines, never a `B` box);
  regenerated all six symbol files; all now netlist with the correct
  pin count, names, and order (matching each device's `.subckt`/`module`
  port order) in a real xschem build. See
  [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md) finding 4.
- `libs.tech/magic/openmempdk.tech` did not load in a real
  Magic build at all, and even once it did, could not represent the
  repository's own layout geometry or recognize any device. Fixed in
  stages, each verified against a real Magic 8.3.678 build: rewrote the
  whole top-level file to Magic 8.x's real
  `tech`/`version`/`planes`/`types`/`styles`/`contact`/`compose`/
  `connect`/`cifoutput`/`cifinput`/`drc`/`extract` block structure;
  gave `M1`/`MEMOX`/`M2`/`MEMVIA` each their own plane (they must
  overlap to form devices and vias, which Magic requires separate
  planes for); fixed all 11 `cells/*/layout/*.mag` and
  `examples/*/layout/*.mag` files' label section header
  (`<< TEXT >>` is not recognized; real xschem-derived Magic layouts
  use `<< labels >>`); redrew `cells/MEM/layout/mem.mag` so `M1`/`M2`
  genuinely overlap `MEMOX` (they previously touched but never
  overlapped -- confirmed by direct coordinate arithmetic -- meaning
  `drc/rules.drc`'s own `MEM.STACK.OV.1` rule would have failed
  against it); added a working `device csubcircuit MEM M2 M1`
  extraction rule (Magic's `csubcircuit` class: capacitor-topology
  recognition, named-subcircuit SPICE output), found after two other
  device-class guesses each produced a wrong or no result. Verified
  end to end: `extract all` + `ext2spice` on the real
  `cells/MEM/layout/mem.mag` now produces `X0 TE BE MEM`, which
  simulates correctly. See [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md)
  finding 5.

### Removed

- `libs.tech/extract/` (`openmempdk_extract.tcl` and its
  README): a dead, unreferenced extraction stub predating
  [ADR 0006](docs/ADR/0006-extracted-view-per-cell.md)'s decision that
  a device's real extraction procedure lives at
  `cells/<device>/extracted/<device>.tcl`. Nothing sourced it; removed
  rather than left to be mistaken for the canonical location (see
  [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md)).

### Added

- `examples/mem_layout_to_simulation/`: a real, reproducible
  layout -> extraction -> simulation workflow for `MEM`
  (`run.sh` + `README.md` + `expected_result.md`), using a real Magic
  build to extract `cells/MEM/layout/mem.mag` and a real ngspice build
  to simulate the result.
- `examples/mem_layout_schematic_lvs/`: a real, reproducible
  layout -> schematic -> LVS -> simulation workflow for `MEM`, adding a
  real xschem schematic (`schematic/mem_test.sch`) and a real Netgen
  LVS comparison (using `lvs/setup.tcl` unmodified) against the layout
  extraction above -- reports "Circuits match uniquely".

### Known issues (see [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md))

- `lvs/setup.tcl` sources cleanly under a real Netgen build and, used
  unmodified, drives a passing LVS comparison for `MEM` -- but it still
  calls none of Netgen's real LVS API (`equate`/`permute`/`property`),
  which happened not to matter here because both sides already agreed
  trivially by construction. A design that doesn't agree by
  construction (renamed nets, permuted pins, multiple candidate device
  classes) would need real customization, not yet exercised.
- `MEMANTI`/`MEMXBAR`'s `cells/*/layout/*.mag` files still use the old
  side-by-side-not-overlapping geometry style `mem.mag` had before this
  fix, so they are not extractable yet the way `MEM` now is.
  `MEM1T1R` no longer belongs on this list -- see below.
- The Verilog-A/OSDI corner-forwarding path is designed (mirroring the
  now-verified SPICE-side fix) but unverifiable in this environment:
  this ngspice build (ngspice-36) confirmed does not support `.osdi`
  at all (needs `>= 39`).
- `MEM1T1R`/`MEMXBAR` are still empty behavioral-Verilog stubs -- no
  real logic around their `WL`/`WL_BUS`/`BL_BUS` digital control pins
  yet, and (per [ADR 0010](docs/ADR/0010-no-primitive-is-a-yosys-synthesis-target.md))
  none is expected to ever be a Yosys synthesis target, so this is now
  purely a simulation-behavior gap, decoupled from synthesis.
  `MEMSER`/`MEMPAR`/`MEMANTI` have no companion Icarus Verilog
  testbench yet either (`MEM` does, see Added below).
  `tests/smoke_manifest.md` already planned the automation that would
  have caught issues like these; it was never implemented.
- No peripheral digital logic (address decoders, write drivers,
  sense-amp control) exists anywhere in the repository yet -- so Yosys,
  a *required* tool, currently has nothing that is actually a
  synthesis target for it to run against (see
  [ADR 0010](docs/ADR/0010-no-primitive-is-a-yosys-synthesis-target.md)'s
  Future Work).

### Added

- `cells/MEM/tests/test_mem.v`: a digital counterpart to the existing
  `test_mem.spice` smoke test, verified against a real Icarus Verilog
  14.0 build (`iverilog` + `vvp`) -- the first digital-domain test
  artifact in the repository, closing
  [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md)'s one
  remaining Future Work item. Found and fixed a real Icarus Verilog
  bug along the way: `!==` (case inequality) does not accept `real`
  operands; use `!=` instead.
- [ADR 0009](docs/ADR/0009-yosys-synthesis-scope.md) (**Superseded by
  0010**, see below): first scoped Yosys digital synthesis to
  `MEM1T1R`/`MEMXBAR` only, after a real Yosys 0.67 build flatly
  rejected `MEM`'s `real`-typed state register as a syntax error (not
  merely "won't synthesize to gates"), confirming a continuous
  resistive state has no gate-level representation by construction --
  that finding still holds. Its conclusion did not: see
  [ADR 0010](docs/ADR/0010-no-primitive-is-a-yosys-synthesis-target.md).
- [ADR 0010](docs/ADR/0010-no-primitive-is-a-yosys-synthesis-target.md):
  corrects ADR 0009's carve-out -- **no primitive is ever a Yosys
  synthesis target**, `MEM1T1R`/`MEMXBAR` included. Probing
  `MEM1T1R`'s `WL`-gated access against real Yosys found switch-level
  primitives (`tranif1`) don't even parse; a cross-coupled `bufif1`
  pair synthesizes to a silently *empty* netlist (`synth`'s `CHECK`
  pass flags a logic loop, ABC then extracts 0 gates with no error);
  and a one-directional tri-state buffer only maps to a real cell
  (`$_TBUF_`) under a target-specific flow (`synth_ice40`) this
  repository has no ASIC equivalent of. `MEM1T1R`/`MEMXBAR` are memory
  macros -- in real digital-PDK practice neither is ever synthesized
  from its own Verilog; both get blackboxed (via their `liberty` view)
  during synthesis of not-yet-built peripheral logic (decoders, write
  drivers) instead. Corrects `docs/eda-toolchain.md` and
  [ADR 0007](docs/ADR/0007-foss-eda-toolchain.md) a second time (ADR
  0009 had just narrowed the same claim minutes earlier).
- `scripts/start_eda_container.sh`: starts (or reattaches to) an
  IIC-OSIC-TOOLS container providing the full FOSS EDA toolchain on
  machines with no usable native package for several required tools
  (`yosys`, in particular, has no Rocky/EL10 package at all). Works
  around three real environment gotchas hit while setting it up on
  such a machine: `wizard.py`/`eda_tools.py` only ever see tools on
  their own process's `PATH` (must run *inside* the container via
  `--wizard`, not the host); SELinux (Enforcing) blocks the bind mount
  without `--security-opt label=disable`; rootless Podman's `pasta`
  network backend resets real IPv6 loopback (`::1`) connections to the
  published port, so only the `127.0.0.1` form of the access URL
  works. See `session.md`'s "EDA container setup" section.
- `cells/MEM1T1R/layout/mem1t1r.mag`: `MEM1T1R`'s first real, Magic-
  verified layout extraction. Instantiates `cells/MEM/layout/mem.mag`
  as a Magic sub-cell (hierarchical composition, matching
  `rules_db/devices.yaml`'s pre-existing but previously-unimplemented
  `extraction_type: hierarchical`) rather than a native `device` rule
  -- a `device subcircuit MEM1T1R MEMVIA M2 M1` rule was tried first
  and worked in isolation, but collided with the plain `MEM` rule
  matching the same overlap region, double-extracting the same
  geometry as both a bare `MEM` and a `MEM1T1R`. See
  [ADR 0011](docs/ADR/0011-hierarchical-device-extraction.md).
- `cells/MEM1T1R/extracted/mem1t1r.tcl`: the (prose, since Magic's
  hierarchy walk needs no custom procedure) `extracted`-view
  documentation for the above, per the same per-cell-view convention
  [ADR 0006](docs/ADR/0006-extracted-view-per-cell.md) established.
- `examples/mem1t1r_layout_to_lvs/`: a real, reproducible workflow
  (`run.sh` + `README.md` + `expected_result.md`) extracting the above
  with a real Magic build and verifying it with a real, passing Netgen
  LVS run ("Circuits match uniquely"). Deliberately scoped to layout
  hierarchy/wiring, not full electrical equivalence to
  `cells/MEM1T1R/spice/mem1t1r.spice`'s real `SSEL`-switch topology,
  which this repository's six-layer virtual process has no layer set
  to represent physically -- stated plainly in the example's own
  README rather than silently glossed over.
- `cells/MEMPAR/layout/mempar.mag` and `cells/MEMXBAR/layout/
  memxbar.mag`: the same ADR-0011 hierarchical-composition pattern
  extended to two more primitives, both real and Magic-verified. Each
  instantiates `cells/MEM/layout/mem.mag` twice with same-layer-only
  wiring (both `TE` pins tied together, both `BE` pins tied together
  -- `MEMXBAR`'s renamed `BL_BUS`/`WL_BUS`) -- a genuinely safer case
  than `MEM1T1R`'s, since parallel/aggregate-bus composition never
  needs an `M1`<->`M2` via bridge. `MEMXBAR`'s is a small two-instance
  demonstration, not yet a real `Rows`/`Columns` array. Both verified
  with real, passing Netgen LVS runs
  (`examples/mempar_layout_to_lvs/`, `examples/memxbar_layout_to_lvs/`).
- Found and fixed the same `comp.out`-left-in-repo bug (Netgen writes
  its log to its invocation CWD, not any path passed on the command
  line) in `examples/mem_layout_schematic_lvs/run.sh` as well, while
  building the two examples above.

### Known issues (see [ADR 0011](docs/ADR/0011-hierarchical-device-extraction.md))

- `MEMSER` and `MEMANTI` remain genuinely blocked (not merely
  unimplemented): both need a real `M1`<->`M2` via bridge between two
  different `MEM` sub-cell instances, and
  `libs.tech/magic/openmempdk.tech`'s `connect` section
  (currently empty) does not make `MEMVIA`/`MEMVIA_CONTACT` actually
  bridge the two planes under real Magic extraction -- confirmed with
  two different techniques (hand-authored coincident `M1`/`M2`/`MEMVIA`
  geometry, and real Magic `paint` commands), both leaving the `M1`
  and `M2` planes as separate, unmerged nodes. Root cause narrowed to
  either the empty `connect` section or a missing `planeorder` (Magic
  warns about the latter on every extraction against this tech file),
  not fully isolated.

### Added

- `scripts/check_cell_coherence.py`: a cross-view interface consistency
  checker for `cells/<device>/*`. Compares port names (and, where the
  file format makes it meaningful, port order) across `layout/*.mag`,
  `symbol/*.sym`, `spice/*.spice`, `veriloga/*.va`, and `verilog/*.v`,
  then optionally netlists the symbol with a real `xschem` run and
  extracts the layout with a real `magic` run (skipped, not failed, if
  those tools aren't on `PATH`). The automated, repeatable version of
  the audit [ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md)
  did by hand (findings 3 and 4), generalized to catch it in any file
  at those paths regardless of who or what produced it -- none of
  those views are wizard-managed (there is no `layout`/`spice`/
  `veriloga`/`verilog` editing tab at all), so a file linked in from
  outside this repository is exactly as exposed to this class of bug
  as a hand-authored one. Caught a real bug in its own first version
  while being built (the order-comparison always used the unordered
  `layout` view as its reference, so real order mismatches between the
  other views were silently never checked) and a real, pre-existing
  minor inconsistency (`cells/MEMANTI/layout/memanti.mag`'s decorative
  `ANTI` polarity marker, on the `TEXT` layer, needed excluding from
  "electrical pin" parsing). Validated against two synthetic broken
  cases -- a swapped symbol pin order, and a reconstruction of ADR
  0008 finding 4's exact `P`-line bug -- before trusting it: real repo,
  both tiers, all six devices, 0 errors. Includes
  `scripts/pdk_wizard/tests/test_check_cell_coherence.py` (12 tests).
- The By Element tab becomes the wizard's device lifecycle and
  file-linking hub, and moves to the first tab position -- see
  [ADR 0012](docs/ADR/0012-by-element-as-device-lifecycle-and-file-linking-hub.md).
  `gui/new_element_wizard.py`: a two-step New Element dialog (native
  vs. hierarchical, then the matching form) that adds the
  `rules_db/devices.yaml` entry and scaffolds
  `cells/<device_id>/<view>/` (`element_scaffold.py` -- structure and a
  README per view only, never fabricated placeholder content).
  `gui/file_view_dialog.py`: a generic direct-text-editor modal plus a
  browse-and-copy-into-place loader, now on every freestanding view's
  By Element card (`spice`, `veriloga`, `verilog`, `liberty`, `tests`,
  plus `layout`/`symbol` alongside their existing editors) -- the
  concrete mechanism for linking an externally-produced, tool-readable
  file into the PDK, closing the "wizard architecture is outbound-only"
  gap identified earlier this session. Remove Element asks two
  independent confirmations (the `rules_db/` entry, then separately
  whether to also delete `cells/<device_id>/`), since only the second
  is unrecoverable via `File > Reload from disk`. Includes
  `scripts/pdk_wizard/tests/test_element_scaffold.py` (11 tests),
  `test_file_view_dialog.py` (7 tests), and new `test_gui.py` coverage
  for the New/Remove flows and the freestanding-view cards end to end.
- `lef` joins the per-cell view set (`cells/<device_id>/lef/
  <device_id>.lef`) -- a real, hand-authored LEF *abstract* (`MACRO`/
  `PIN`/`PORT`: pin locations and a bounding box, no internal device
  geometry), the standard pattern for a cell whose layout is
  intentionally a black box while its `spice`/`veriloga`/`symbol`
  views are fully real. See
  [ADR 0013](docs/ADR/0013-predefined-cells-and-lef-abstracts.md).
  Never Magic-generated by this wizard: `lef write` against this
  repository's own tech file segfaults a real Magic 8.3.678 build,
  reproducibly, bisected to a single `routing M1 M1` line in a `lef`
  tech-file section (an empty `lef ... end` loads fine) -- found while
  investigating automatic generation as the first option, reverted
  immediately from both the local file and the container's copy of it
  once found. A hand-authored LEF `lef read`s cleanly against the
  real, unmodified tech file, which this repository relies on instead.
  `gui/element_view.py`'s new LEF card offers Edit (a real,
  `lef read`-verified bare-`MACRO` stub) and Load-from-file, never
  generation. `scripts/check_cell_coherence.py` gained `parse_lef_pins`
  (name-set comparison, matching `layout`'s treatment) and a real-tool
  `check_lef_load` (`lef read`, never `lef write`); a bare stub with
  no `PIN` blocks is correctly not flagged as an error.
  `gui/new_element_wizard.py` gained an optional Step 3: bulk-link
  `lef`/`layout`/`symbol`/`spice`/`veriloga` at once for a predefined
  cell, alongside (not instead of) the existing per-view linking.

- The Toolchain tab gained a "Launch..." button (`eda_tools.LaunchGuidance`/
  `resolve_launch`, `python3 scripts/eda_tools.py launch <tool_id>`):
  starts an already-found tool as a real, detached process, with the
  same explicit per-click confirmation "Install now" already used.
  Magic launches with a real startup script doing `tech load
  <repo>/libs.tech/magic/openmempdk.tech -override`;
  KLayout launches with `-l <repo>/libs.tech/klayout/
  openmempdk.lyp`; xschem launches from the repository root; every
  other tool falls back to a bare-binary launch. Found and fixed a
  real bug in `exporters.drc_deck()` while documenting this: its
  generated `report(...)` call only ever took one argument, which a
  real KLayout 0.30 batch run silently turns into "no `.lyrdb`
  written, no error, exit 0" for every genuine violation -- now always
  passes a real output path.
- `tutorial/walkthrough.tex` gained a DRC section: a real M1-minimum-
  width rule added through the Design Rules tab, a deliberately
  too-narrow test layout built to violate it
  (`tutorial/drc/build_test_layouts.py`, a real KLayout `pya` script),
  a real captured `.lyrdb` violation, a fix, and a clean re-run --
  catch-a-real-mistake-live, not a narrated one.
- `tutorial/slides.tex`: a Beamer slide-deck version of the walkthrough
  (`aspectratio=169`, Madrid theme, ~33 frames), reusing every real
  figure the walkthrough already has, no new fabricated content.
- `models/mem.spice` and `cells/MEM/veriloga/mem.va` gained real
  `dx/dt` state-evolution dynamics -- a linear threshold-switching
  model with a Joglekar window function (the shape used by Biolek et
  al. 2009's HP TiO2 model and the TEAM/VTEAM family), replacing the
  previous static, `InitialState`-selected linear resistor. SPICE view
  uses a capacitor-integrator trick; Verilog-A view uses `idt()`.
  Verified end to end with a real ngspice transient producing a
  genuine pinched hysteresis loop through the public `MEM` interface.
  This changes what simulating `MEM` means: a bare `.op`/`.dc` no
  longer reads `InitialState` back (the state settles to a fixed point
  implied by the model's numerical-only leak resistor, not the
  declared initial condition) -- `.tran ... UIC` does. Updated and
  re-verified: `examples/mem_layout_to_simulation/`,
  `examples/mem_layout_schematic_lvs/`, and
  `tutorial/sim/{mem_iv,mempar_iv}.spice`. OSDI runtime instantiation
  syntax for the Verilog-A view was not pinned down (compile- and
  registration-verified only) -- documented as an open gap rather than
  guessed at.

- `tutorial/walkthrough.tex` gained a "Corner and Monte Carlo
  simulation" section (and `tutorial/slides.tex` a matching slide
  set), built from five real `xschem` schematics
  (`tutorial/sim/schematic/mem_corner_{tt,ff,ss}.sch`,
  `mem_mc_{single,pair}.sch` -- every `MEM` instance parameterized as
  `Ron={Ron}`/`Roff={Roff}`/etc., real expressions against the real
  parameter card's own `.param`s, not restated literals), each
  netlisted with real `xschem` batch netlisting and simulated with
  real `ngspice`, matching this repository's existing
  `examples/mem_layout_schematic_lvs/`-style workflow rather than a
  hand-typed deck. Corner overlay: `tt`/`ff`/`ss` hysteresis loops from
  three separate real schematics (a dynamic, sky130-style
  `corner.sym`, modeled on `StefanSchippers/xschem_sky130`'s own, hit a
  real, reproducible xschem `@attr`-substitution limitation and was
  dropped in favor of three literal per-corner schematics). Monte
  Carlo: a real, separate 5% demonstration (distinct from
  `models/mc/mem.spice`'s own 10% corner card -- see below for a real
  bug found and fixed in that card's own deviation values)
  using the real native `setseed`/`dowhile`/`reset` loop idiom from
  `StefanSchippers/xschem_sky130`'s own bundled Monte Carlo examples,
  comparing 300 single `MEM` trials against 150 real `MEMPAR`-shaped
  parallel-pair trials -- a genuine, quantitative variance-reduction
  result (5.170% vs. 3.994% coefficient of variation, matching the
  $1/\sqrt2$ i.i.d. prediction), extending the earlier noiseless
  N=2-doubles-conductance check into the statistical domain. Found and
  fixed along the way: a real, previously-undocumented `agauss()`
  formula (`agauss(mean,deviation,num_sigma)`'s true standard
  deviation is `deviation/num_sigma`, not `deviation` -- also affected
  `models/mc/mem.spice`'s existing 10% card, which actually delivered
  ~3.33%; fixed and re-verified there too, empirical CV ~9.23% against
  a real 200-instance ngspice population); a real xschem `gnd.sym`
  pitfall (tying a
  net to ground via `gnd.sym` while it also carries an unrelated
  `lab=` name emits `.GLOBAL <name>` instead of aliasing to net `"0"`,
  silently leaving the node undriven). Both workflows are documented
  step by step, driven from the Toolchain tab's own Launch button into
  a real `xschem` session.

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
