# TODO

A short, actionable checklist for resuming work. Full context, exact
error messages, and the reasoning behind each item live in
[`docs/ADR/0008-eda-toolchain-coherence-audit.md`](docs/ADR/0008-eda-toolchain-coherence-audit.md)'s,
[`docs/ADR/0010-no-primitive-is-a-yosys-synthesis-target.md`](docs/ADR/0010-no-primitive-is-a-yosys-synthesis-target.md)'s,
[`docs/ADR/0011-hierarchical-device-extraction.md`](docs/ADR/0011-hierarchical-device-extraction.md)'s,
[`docs/ADR/0012-by-element-as-device-lifecycle-and-file-linking-hub.md`](docs/ADR/0012-by-element-as-device-lifecycle-and-file-linking-hub.md)'s,
and
[`docs/ADR/0013-predefined-cells-and-lef-abstracts.md`](docs/ADR/0013-predefined-cells-and-lef-abstracts.md)'s,
and
[`docs/ADR/0014-open-pdks-format-packaging.md`](docs/ADR/0014-open-pdks-format-packaging.md)'s,
and
[`docs/ADR/0017-multi-project-support-and-open-pdks-import.md`](docs/ADR/0017-multi-project-support-and-open-pdks-import.md)'s
Future Work sections and [`session.md`](session.md) — read those before
starting any item below, they are not duplicated here.

## Next up

- [ ] Switch projects within one running Wizard GUI session (a
      `File > Open Project...` picker calling `project_paths.activate`
      again on a live `WizardApp`) instead of requiring a restart with
      a different `--project`. See ADR 0017's Future Work.
- [ ] A real, meaningful `File > Save` final-format regenerator
      (`.lyp`/DRC deck/PEX deck/LVS setup) for non-default projects --
      deliberately skipped in ADR 0017's first pass, since a generator
      that scales to a real, ~190-layer imported PDK is a substantially
      different problem than this project's own ~9-check-type demo deck.
- [ ] Deeper `scripts/import_open_pdks.py` rule-extraction coverage:
      composite multi-step DRC checks, and KLayout DRC methods beyond
      `.width()`/`.space()`/`.sep()` (`.separation()`, `.overlap()`,
      `.enclosing()`). See ADR 0017's Future Work for exactly which
      real construct (IHP's own `NW.b1`) this pass already confirms it
      can't reliably parse.
- [ ] Multi-family `libs.ref/` support: `scripts/import_open_pdks.py`
      links one `--family`'s device views per run today; a real PDK
      (IHP's SG13G2) can have several (`sg13g2_pr`, `sg13g2_io`,
      `sg13g2_sram`, `sg13g2_stdcell`).
- [ ] A real, end-to-end example (matching `examples/`'s existing rigor)
      driving a real EDA tool against an imported project's linked
      technology files, once one has been imported for real and kept
      around as a fixture -- this session's IHP import verifications
      (`projects/ihp_test/`, `projects/ihp_gui_test/`,
      `projects/ihp_sg13g2_demo/`) were all deliberately deleted
      afterward since IHP's own data isn't redistributed in this repo;
      a fixture for this item needs its own, explicitly-kept-around
      real import. See ADR 0017's Future Work.
- [x] ~~Wire a real "Package as open_pdks" action into the wizard~~ --
      done: Toolchain tab toolbar, "Package as open_pdks..." button plus
      an "Also remove stale files" checkbox, calling
      `export_open_pdks.export_all()`/`clean_stale()` in-process (see
      ADR 0014's Future Work for the real, live-driven verification).
- [x] ~~A real, full layout-to-simulation example purely from the packaged
      `libs.ref/openmempdk_pr/` tree~~ -- done:
      `examples/mem_packaged_layout_to_simulation/`. Found and worked
      around a real gap along the way: `libs.tech/`'s extraction rule
      still hardcodes the bare `MEM` name (out of ADR 0014's renaming
      scope), which doesn't match the packaged, renamed
      `openmempdk_pr__mem` subckt -- `run.sh` bridges it with a small,
      documented adapter subckt. Reproduces
      `examples/mem_layout_to_simulation/`'s own value exactly
      (`i(vte)=-9.90099e-07`), confirming the packaged tree is
      electrically equivalent, not just structurally similar. See ADR
      0014's Future Work.
- [x] ~~`libs.tech/openmempdk/<tool>/`'s own flattening to a literal
      `libs.tech/<tool>/`, matching real open_pdks exactly~~ -- done:
      [ADR 0015](docs/ADR/0015-flatten-libs-tech.md). Found two real
      relative-path bugs along the way (netgen's `openmempdk_setup.tcl`
      repo-root traversal, `libs.tech/magic/README.md`'s ADR link), both
      invisible to a literal-substring grep and fixed. The extraction
      rule's still-hardcoded bare `MEM` name is a separate, narrower gap
      (filename/subckt-name mismatch, not a path depth one) --
      `examples/mem_packaged_layout_to_simulation/run.sh`'s bridge
      subckt still applies; see that ADR's Future Work.
- [x] ~~Import an existing, real open_pdks-format PDK for editing, and
      real multi-project support so it can actually be opened~~ -- done:
      [ADR 0017](docs/ADR/0017-multi-project-support-and-open-pdks-import.md),
      `scripts/pdk_wizard/project_paths.py`, `scripts/import_open_pdks.py`,
      `python3 wizard.py --project <name>`. Verified against a real,
      fetched subset of IHP's own open-source SG13G2 PDK: 377 real
      layers imported byte-accurate from its real `.lyp`, real
      technology files linked in unmodified, its GDS-only
      `libs.ref/sg13g2_pr/` honestly linked as one reference file (no
      per-device split exists to fabricate), and 5 real design rules
      best-effort-extracted with byte-accurate values (3 real composite
      checks correctly skipped, not guessed at). A real bug was caught
      during this verification, not assumed away: the value-variable-to-
      JSON-key indirection was computed but never used, silently
      leaving every extracted rule's value `None` until compared against
      the real source by hand.
- [x] ~~Wire `scripts/import_open_pdks.py` into the wizard GUI itself~~
      -- done: Toolchain tab's "Import PDK..." button
      (`gui/import_pdk_dialog.py`, `ImportPdkDialog`) collects the
      external PDK root, project name, optional `libs.ref` family, and
      a dry-run checkbox, then calls `import_open_pdks.run_import` in-
      process after an explicit confirmation, the same footing
      "Package as open_pdks..." already uses. Verified for real inside
      the container against the same IHP scratch data (dry-run wrote
      nothing and matched the CLI's own summary; a real run wrote real
      files under `projects/<name>/`; the `"openmempdk"` name guard
      correctly refuses). `scripts/pdk_wizard/tests/
      test_import_pdk_dialog.py` covers the dialog's own validation/
      confirmation/error-handling (10 tests, `run_import` mocked --
      already covered separately against real data). This was
      deliberately deferred out of the original pass; see ADR 0017's
      Future Work.

- [x] ~~Add a New/Remove Element sub-wizard and generic file-linking to
      the By Element tab~~ — done: `gui/new_element_wizard.py` asks
      native-vs-hierarchical then scaffolds `rules_db/devices.yaml` +
      `cells/<device_id>/<view>/` (`element_scaffold.py`, structure +
      README only, no fabricated content); `gui/file_view_dialog.py`
      gives every freestanding view (`lef`/`spice`/`veriloga`/`verilog`/
      `liberty`/`tests`, plus `layout`/`symbol`) an Edit and/or Load-
      from-file button right on its By Element card. By Element is now
      the first tab. See
      [ADR 0012](docs/ADR/0012-by-element-as-device-lifecycle-and-file-linking-hub.md).
- [x] ~~Support "predefined cells" (black-box layout + full simulation
      models + symbol, brought in together, not one view at a time)~~
      — done: `lef` joins the per-cell view set as a real,
      hand-authored (never Magic-generated -- `lef write` segfaults
      real Magic against this repo's own tech file, see ADR 0013's
      Context) LEF black-box abstract; the New Element wizard gained
      an optional Step 3 to bulk-link `lef`/`layout`/`symbol`/`spice`/
      `veriloga` at once. See
      [ADR 0013](docs/ADR/0013-predefined-cells-and-lef-abstracts.md).
- [x] ~~Give `MEM`'s compact model real switching dynamics (a `dx/dt`
      state-evolution equation, not a static resistor)~~ — done: real
      linear threshold-switching dynamics with a Joglekar window
      function (the same shape used by widely-cited memristor SPICE
      macromodels — Biolek et al. 2009, TEAM/VTEAM), in both
      `models/mem.spice` (a capacitor-integrator SPICE trick, real
      ngspice-verified: a genuine pinched hysteresis loop under a
      sinusoidal transient) and `cells/MEM/veriloga/mem.va` (`idt()`,
      real-OpenVAF-compiled). This changes what simulating `MEM` means:
      a bare `.op`/`.dc` no longer reads `InitialState` back directly
      (no real dynamic memristor SPICE macromodel's resistance is
      defined by a static operating point) — `.tran ... UIC` does;
      `examples/mem_layout_to_simulation/` and
      `examples/mem_layout_schematic_lvs/` were updated and
      re-verified accordingly. See `tutorial/walkthrough.tex`'s
      Simulating MEM section for the full before/after and the real
      hysteresis plot.
- [ ] `examples/{analog_programming,digital_memory,single_mem}/` predate
      this session's real-tool-verification work (no `run.sh`, never
      run against real ngspice) and their `expected_result.md` files
      are still written as "when calibrated models are available..."
      placeholders — accurate before and still accurate now (this
      repo's model is real but not device-calibrated), but genuinely
      *runnable* against real dynamics for the first time. Worth a real
      `run.sh` + re-verified `expected_result.md` each, the same
      treatment `mem_layout_to_simulation/` already has.
- [ ] Real ngspice OSDI *runtime* instantiation syntax for a raw
      `osdi`-loaded Verilog-A module was not pinned down this session —
      `cells/MEM/veriloga/mem.va` compiles cleanly with real OpenVAF and
      a real ngspice 46 build's `osdi` command loads and registers it
      (`devhelp MEM` lists every parameter), but `Y`-prefix, `A`-prefix,
      and a `.model` binding all failed to actually instantiate it, each
      with a distinct real ngspice error. This repository's real,
      verified simulation path for `MEM` is the SPICE one
      (`models/mem.spice`); Verilog-A remains compile-verified only.
- [ ] Give the New Element wizard a real third path for **predefined
      cells that are neither `native` nor `hierarchical`** — e.g. a
      vendor IP block or hand-finished macro brought in wholesale, with
      no `rules_db/devices.yaml` device rule (no LVS recognition target)
      and no `composed_of` sub-cell instancing, just directly-linked
      views (LEF black-box, symbol, spice/veriloga model, tests).
      `gui/new_element_wizard.py`'s Step 1 currently forces a binary
      native-vs-hierarchical choice, and every `Device` still gets an
      `extraction_type` of one of those two; the existing Step 3 bulk
      import (ADR 0013) only *attaches files* after that choice is
      made — it doesn't remove the requirement to pick one. Needs
      `extraction_type: predefined` (or equivalent) that `element_scaffold.py`
      and `check_cell_coherence.py` treat as "skip extraction/LVS
      checks entirely, this cell is opaque by design," plus a
      corresponding third Step-1 button. Likely needs its own ADR
      (extends ADR 0013's black-box framing to whole-cell, not just
      layout).
- [ ] Diagnose the real Magic 8.3.678 segfault on any non-empty `lef`
      tech-file section against `openmempdk.tech` (bisected to a
      single `routing M1 M1` line; an empty `lef ... end` loads fine).
      Blocks automatic LEF generation from this repo's own technology;
      see ADR 0013's Future Work.
- [ ] A real, bulk `rules_db/` importer (reading a filled-in
      `docs/foundry_handoff_template/`-shaped package, or a real
      reference PDK's tech file, back into `rules_db/`'s YAML domains)
      remains open -- ADR 0012's per-file linking mechanism solves the
      narrower "link one existing file in" case, not this. See ADR
      0012's Future Work.

- [x] ~~Write a real digital-domain test artifact~~ — done:
      `cells/MEM/tests/test_mem.v`, verified against a real Icarus
      Verilog 14.0 build. Found along the way that Yosys 0.67 rejects
      `MEM`'s `real`-typed state register outright (not just
      "won't synthesize"), and — after probing `MEM1T1R`'s `WL`-gated
      access against the real tool — that **no primitive is ever a
      Yosys synthesis target at all**: switch-level primitives don't
      parse, tri-state logic silently synthesizes to an empty netlist
      under the generic flow, and only works under a target-specific
      flow (FPGA) this repo has no ASIC equivalent of. See
      [ADR 0010](docs/ADR/0010-no-primitive-is-a-yosys-synthesis-target.md)
      (supersedes [ADR 0009](docs/ADR/0009-yosys-synthesis-scope.md)'s
      narrower — and, it turned out, still wrong — carve-out).
- [ ] Design and add real peripheral digital logic (address decoder(s),
      write driver(s), sense-amp control, `WL_BUS`/`BL_BUS` drive logic
      for `MEMXBAR`) that legitimately instantiates `MEM1T1R`/`MEMXBAR`
      as blackbox macros — the first *genuine* Yosys synthesis target
      in this repository. Likely needs its own ADR first for where such
      modules live in the repository structure.
- [ ] Give `MEM1T1R`'s and `MEMXBAR`'s verilog views real
      *simulation-only* behavior around `WL`/`WL_BUS`/`BL_BUS`
      (currently empty stubs), mirroring `MEM`'s `real state` pattern —
      decoupled from any synthesis expectation now that ADR 0010 has
      settled that question. Then extend
      `cells/{MEMSER,MEMPAR,MEMANTI,MEM1T1R,MEMXBAR}/tests/` with
      `test_<device>.v` files analogous to `test_mem.v`.
- [x] ~~Give `MEM1T1R` a real, verified layout → extraction path~~ —
      done: `cells/MEM1T1R/layout/mem1t1r.mag` now instantiates
      `cells/MEM/layout/mem.mag` as a Magic sub-cell (hierarchical
      composition, matching `rules_db/devices.yaml`'s
      `extraction_type: hierarchical`), verified with a real,
      passing Netgen LVS run
      (`examples/mem1t1r_layout_to_lvs/`). See
      [ADR 0011](docs/ADR/0011-hierarchical-device-extraction.md).

## Extending the Magic/xschem fixes from this session

- [x] ~~Extend `MEMPAR`/`MEMXBAR`'s `cells/<device>/layout/*.mag` files
      to instantiate their declared `composed_of` compositions as real
      Magic sub-cells~~ — done: both instantiate `MEM` twice (`MEMXBAR`:
      a small two-instance demonstration, not a real `Rows`/`Columns`
      array yet), same-layer-only wiring (`TE`-`TE`, `BE`-`BE`), no
      native device rule, real Magic-verified extraction and a
      passing Netgen LVS run each
      (`examples/mempar_layout_to_lvs/`,
      `examples/memxbar_layout_to_lvs/`).
- [ ] **`MEMSER`/`MEMANTI` remain blocked**, not just undone: both
      need an `M1`<->`M2` via bridge between two different `MEM`
      sub-cell instances (series chaining / antiparallel cross-wiring),
      and testing found `openmempdk.tech`'s `connect` section (empty)
      does not make `MEMVIA`/`MEMVIA_CONTACT` actually bridge the two
      planes under real extraction — confirmed twice, with different
      techniques. Root cause narrowed to either the empty `connect`
      section or a missing `planeorder` (Magic warns about the latter
      on every run), not fully isolated. Fix
      `libs.tech/magic/openmempdk.tech` first (using
      SKY130's/IHP SG13G2's bundled tech files, both in the
      IIC-OSIC-TOOLS container, as a real-syntax reference), re-verify
      `MEM`'s and `MEM1T1R`'s existing passing examples still pass,
      *then* build `MEMSER`/`MEMANTI`'s layouts following
      [ADR 0011](docs/ADR/0011-hierarchical-device-extraction.md)'s
      pattern. Full details in ADR 0011's amended Future Work.
- [ ] Extract real per-instance parameters (`Area`, etc.) from drawn
      geometry instead of every extracted `MEM` instance silently using
      `cells/MEM/spice/mem.spice`'s default `PARAMS`.
- [ ] Wire `pex/rules.tcl`'s values into `openmempdk.tech`'s `extract`
      block (`resist`/`areacap`/`perimc`) so
      `examples/mem_layout_to_simulation/` becomes a real post-layout
      (parasitic-aware) simulation, not a schematic-equivalent one.
- [ ] Exercise `lvs/setup.tcl`'s `equate`/`permute`/`property` on a
      case that actually needs them (renamed nets, permuted pins,
      multiple candidate device classes) — the passing LVS runs in
      `examples/mem_layout_schematic_lvs/` and
      `examples/mem1t1r_layout_to_lvs/` didn't need any customization,
      the first because both sides already agreed trivially by
      construction, the second because it deliberately compares against
      a structural (not fully electrical) reference — still genuinely
      unexercised.
- [ ] `cells/MEM1T1R/layout/mem1t1r.mag`'s `WL` pin carries no
      connectivity at all (no selector-transistor layer exists to wire
      it to). Once a decision is made about representing selector
      gating in this placeholder process, wire it up and update
      `examples/mem1t1r_layout_to_lvs/` accordingly (ADR 0011 Future
      Work).

## Regression coverage for what this session found by hand

- [x] ~~Add a `scripts/check_symbols.py`-style check that compares
      each symbol's pin order against `.subckt`/module port order and
      actually netlists it with real xschem~~ — done, generalized
      beyond just symbols: `scripts/check_cell_coherence.py` compares
      port names/order across *all* of `layout`/`symbol`/`spice`/
      `veriloga`/`verilog` for every device (not just the
      symbol-vs-subckt pair ADR 0008 found by hand), plus real
      `xschem`/`magic` verification tiers. Validated against two
      synthetic broken cases before trusting it on the real repo: a
      deliberately swapped symbol pin order (caught), and a
      reconstruction of ADR 0008 finding 4's exact `P`-line bug (caught
      by both the static and real-xschem tiers independently). Real
      repo: 0 errors across all six devices, both tiers, confirming
      ADR 0008's fixes hold. See `scripts/README.md` and
      `scripts/pdk_wizard/tests/test_check_cell_coherence.py`.
- [ ] Add a corner-sweep smoke test (`tt`/`ff`/`ss`/`mc`, assert the
      simulated result actually differs) so the corner/Monte-Carlo
      forwarding fix — and the four ngspice bugs found while verifying
      it (`limit()`, `agauss()`, string `PARAMS:`, the zero-device
      `.subckt` crash) — can't regress silently.
- [ ] Implement `tests/smoke_manifest.md`'s already-planned checks
      (missing SPICE includes, Verilog-A/Verilog syntax completeness,
      LEF/KLayout/Magic tech-file syntax, directory-template
      completeness) as an actual script. This audit performed those
      checks by hand and found real bugs every time; automating it
      means not having to repeat that by hand again.

## Housekeeping

- [x] ~~`models/mc/mem.spice`'s 10% sigma was actually ~3.33%~~ -- fixed:
      found while building `tutorial/sim/schematic/mem_mc_single.sch`
      that this ngspice build's real `agauss(mean, deviation,
      num_sigma)` has true standard deviation `deviation/num_sigma`, not
      `deviation` itself (confirmed directly: a 300-sample
      `agauss(10000, 1000, 3)` population's real measured std is
      $\approx$ 333, matching `1000/3`). The card's old
      `agauss(10k, 1k, 3)`/`agauss(1Meg, 100k, 3)` (comment:
      "SigmaRon=0.1", i.e. intended 10%) therefore delivered
      $\approx$3.33%, not 10%. Fixed to `agauss(10k, 3k, 3)`/
      `agauss(1Meg, 300k, 3)` (deviation = num\_sigma * SigmaRon *
      nominal) and re-verified with a real 200-instance ngspice
      population: empirical CV $\approx$9.23%, matching the intended
      10% within finite-sample noise.

- [ ] **Overleaf-GitHub sync risk, hit twice this session**: pushing to
      the standalone repo collided with Overleaf's own git bridge sync
      twice — once merely stale (stripped executable bits, recovered
      via `chmod +x`), once genuinely destructive (Overleaf's sync
      deleted `tutorial/slides.tex`/`slides.pdf` outright, because that
      Overleaf project apparently doesn't track those files). Both
      recovered without data loss (fetch, inspect, merge/rsync — never
      force-push), but if `tutorial/*.tex` is still being edited from
      Overleaf, pull its latest history before pushing repo-side
      changes, and verify `slides.tex`/`slides.pdf` survive afterward.
      See session.md's "Overleaf-GitHub sync" section for the exact
      recovery steps if it happens again.
- [ ] Implement the Verilog-A/OSDI corner-forwarding design recorded in
      ADR-0008 for `MEM`/`MEMANTI`/`MEM1T1R` — needs an OSDI-enabled
      ngspice `>= 39` to verify against (this session's ngspice-36
      confirmed does not support `.osdi` at all).
- [ ] Correct [ADR 0007](docs/ADR/0007-foss-eda-toolchain.md)'s claims
      now that Magic/Netgen/KLayout are confirmed working rather than
      just claimed to be, and update `docs/eda-toolchain.md`'s tool
      table to match.
- [ ] Re-run this session's coherence-audit methodology (trace every
      `.include`/instantiation chain a tool would actually follow, and
      run the real tool, don't just read the docs) after any future
      change to `models/`, `cells/*/spice`, `cells/*/veriloga`,
      `cells/*/symbol`, `cells/*/layout`, or
      `libs.tech/{magic,netgen,klayout}/*`.

## Environment note

Tool availability is machine-specific — always run `python3
scripts/eda_tools.py check` to see current status rather than trusting
this note. Two machines have been used so far:

- One had real `xschem`, `ngspice`, `magic`, `klayout`, `netgen`, and
  `openvaf` builds available via `~/.bashrc`'s `PATH` additions
  (`/opt/magic/bin`, `/opt/netgen/bin`, `/opt/openvaf/bin`; `xschem`/
  `ngspice`/`klayout` were on the default `PATH` already) — set
  `CAD_ROOT=/opt/magic/lib` too when invoking `magic` directly there.
  Still missing on it: `yosys`, `openroad`, `opensta`, `iverilog`,
  `verilator`, `openlane`, `gtkwave`, `cocotb`.
- A second (Rocky Linux 10) machine has none of the above natively —
  `yosys` has no EL10 package at all, and `xschem`/`magic`/`netgen`
  need a from-source build. `scripts/start_eda_container.sh` starts
  the IIC-OSIC-TOOLS container, which bundles all required tools
  version-matched; see session.md's "EDA container setup" for the
  SELinux and rootless-Podman-IPv6 gotchas it works around, and the
  script's own header comment for why `wizard.py`/`eda_tools.py` must
  run *inside* the container (`--wizard` flag) to see those tools —
  running them on the host never will.
