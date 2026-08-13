# PDK Wizard walkthrough

`walkthrough.tex` is a step-by-step LaTeX walkthrough of the PDK Wizard,
from a completely blank project through a native `MEM` element (layers,
symbol, linked layout/LEF/SPICE/Verilog-A views, a bound compact model, a
real `ngspice` simulation) to a hierarchical `MEMPAR` element (real
Magic-verified layout, real Netgen LVS, real simulation). See its own
Introduction for why the hierarchical example is `MEMPAR` (parallel union)
rather than the originally-requested `MEMANTI` (antiparallel union) --
`MEMANTI`'s layout is a real, currently unresolved blocker in this
repository (ADR 0011's Future Work), not something this document fabricates
a working example of. It then documents the Toolchain tab's
`Package as open_pdks...` action, explains the real open_pdks on-disk
format that produces (ADR 0014/0015), covers real multi-project support
and importing an external open_pdks PDK (ADR 0017), and closes with a
full public-function reference (Appendix A) for the twelve core Python
modules underneath the GUI.

Compile with any TeX distribution (e.g. paste into Overleaf) --
`pdflatex walkthrough.tex` twice for the cross-references. Only standard
packages are used (`graphicx`, `hyperref`, `booktabs`, `listings`,
`microtype`, `amsmath`).

`slides.tex` is a Beamer slide-deck version of the same walkthrough --
one section per major step, condensed to a few bullets a slide plus the
same real figures `walkthrough.tex` uses (no new screenshots, no
re-derived content). Compile the same way: `pdflatex slides.tex` twice
(uses the bundled `Madrid` theme, no extra packages beyond `beamer`
itself, `graphicx`, `listings`, `xcolor`, `amsmath`). Regenerating either
document's figures (see below) makes both stay accurate, since they
share the same `figures/` directory.

## Regenerating the content

Nothing in this document is fabricated: every screenshot, log, and plot is
real tool output, reproducible on a machine with the tools this repository
already depends on (see `docs/eda-toolchain.md`; a display -- real or Xvnc
-- is also required for the screenshots).

- `generate_screenshots.py` drives the real, unmodified wizard GUI against a
  scratch, empty project (never touches the real `rules_db/`/`cells/`/
  `models/`) and writes `figures/01_*.png` through `figures/24_*.png`, plus
  a real, live `_confirm_and_package()` run and `figures/31_*.png` (Part 9 --
  numbered past 30 deliberately, to not collide with `sim/`'s own
  `figures/25-30` below), plus `figures_manifest.json`, and also writes the
  real generated DRC deck for the demo rule it adds to `drc/rules.drc` (see
  below). Run from the repository root:
  `DISPLAY=:1 python3 tutorial/generate_screenshots.py` (adjust `DISPLAY` to
  wherever a real X11/Xvnc display is reachable). Part 9's own packaging run
  is real but idempotent: `libs.ref/openmempdk_pr/` is itself
  version-controlled, so it just regenerates already-committed content
  byte-identically (see ADR 0014's Future Work) rather than writing anything
  new.
- `generate_import_screenshots.py` produces `figures/32_*.png` and
  `figures/33_*.png` (the multi-project/open_pdks-import section, ADR
  0017): imports a real, local subset of IHP's own open-source SG13G2
  PDK into a real, temporary `projects/ihp_sg13g2_demo/` via
  `scripts/import_open_pdks.py`, screenshots the real Wizard opened
  against it (`--project ihp_sg13g2_demo`), then deletes that project
  again -- IHP's own real source data is not redistributed inside this
  repository (Apache-2.0 licensed, fine to fetch/test against locally,
  no reason to commit it here). Also writes
  `sim/import_open_pdks_log.txt`, the real captured terminal output
  `walkthrough.tex`'s own lstlisting reproduces. Run from the repository
  root, with a real local IHP subset already fetched somewhere reachable
  (see ADR 0017's own verification for exactly which files):
  `DISPLAY=:1 python3 tutorial/generate_import_screenshots.py
  <path-to-real-ihp-subset>`.
- `sim/mem_iv.spice` + `sim/plot_mem_iv.py` reproduce `figures/25_mem_iv_sweep.png`
  (real `ngspice` transient of `MEM`'s pinched hysteresis loop, `tt` corner).
- `sim/mempar_iv.spice` + `sim/plot_mempar_iv.py` reproduce
  `figures/26_mempar_iv_sweep.png` (single `MEM` vs. `MEMPAR` at `N=2`).
- `sim/schematic/mem_corner_{tt,ff,ss}.sch` are real `xschem` schematics
  (each: `MEM` driven with `Ron={Ron}`/`Roff={Roff}`/etc., real expressions
  referencing that corner's own real `models/<corner>/mem.spice` card, never
  restated literals) + `sim/plot_mem_corners.py` reproduce
  `figures/30_mem_corners_overlay.png`. Each corner needs its own real
  `ngspice` invocation on its own schematic (confirmed: sourcing a second
  corner's netlist into an already-running session redefines already-bound
  parameter names and fails) -- open each in `xschem` (e.g. via the wizard's
  Toolchain-tab Launch button) and use *Simulation > Netlist* then
  *Simulation > Simulate* (a real `ngspice -b -r ...` call under the hood),
  or equivalently in batch:
  `xschem -q -n -s -x -o <dir> -N <dir>/out.spice sim/schematic/mem_corner_tt.sch`
  then `ngspice -b <dir>/out.spice`. Then `python3 tutorial/sim/plot_mem_corners.py`.
  A dynamic, sky130-style `corner.sym` (switching corners from one shared
  schematic) was tried first and hit a real, reproducible xschem
  `@attr`-substitution limitation -- see `walkthrough.tex`'s
  "Process corners" subsection for the full, verified story.
- `sim/schematic/mem_mc_single.sch` and `mem_mc_pair.sch` are real `xschem`
  schematics whose own `code_shown` blocks implement a real, native ngspice
  Monte Carlo loop (`setseed`/`dowhile`/`tran ... uic`/`reset`, the same
  idiom `StefanSchippers/xschem_sky130`'s own bundled
  `sky130_tests/sky130_mismatch.sch` uses) -- 300 single-`MEM` trials and
  150 real `MEMPAR`-shaped parallel-pair trials, Ron/Roff drawn
  independently per device at +/-5% relative sigma via ngspice's own
  `agauss()` (a separate, explicitly-5% demonstration on top of
  `models/mc/mem.spice`'s own 10% corner card, not a change to it -- and
  note the real, verified `agauss(mean,deviation,num_sigma)` formula is
  `std = deviation/num_sigma`, not `deviation` itself). Open each in
  `xschem` and *Simulate* the same way as the corner schematics above (each
  writes its own `sim/mem_mc_{single,pair}.txt`, one real reading per Monte
  Carlo trial), then `python3 tutorial/sim/plot_mem_montecarlo.py` to
  reproduce `figures/29_mem_montecarlo_hist.png` and
  `sim/mem_montecarlo_stats.txt`.
- `sim/mempar_lvs_log.txt` is a real, captured run of
  `examples/mempar_layout_to_lvs/run.sh` (banner/tech-load warnings
  trimmed) -- re-run that script directly to reproduce it.
- `sim/magic_view/view_mem.tcl` and `view_mempar.tcl` are the real Magic
  scripts used to produce `figures/28_magic_mem_layout.png` and
  `figures/27_magic_mempar_layout.png`: `cd cells/MEM/layout && magic
  -noconsole /path/to/view_mem.tcl` (or `MEMPAR`) against a real X11
  display, then `xwd`/`xwdtopnm`/`pnmtopng` the resulting window -- see
  `generate_screenshots.py`'s `shot()` helper for the exact pattern.
- `drc/rules.drc` is the real deck `generate_screenshots.py` writes for the
  `M1` minimum-width rule it adds through the Design Rules tab (Part 1b) --
  the same content `File > Save` would write to this repository's own
  `drc/rules.drc` for that rule. `drc/run.sh` builds two tiny real GDS test
  layouts with KLayout's own `pya` API (`drc/build_test_layouts.py` -- not
  derived from `cells/MEM/layout/mem.mag`, since this repository's own
  `openmempdk.tech` has no populated `cifoutput`/`cifinput` section yet, a
  real, separate gap from the LEF `lef write` segfault) and runs the real
  deck against both with real KLayout batch DRC: one genuinely violates the
  rule (`test_narrow.gds`, real output in `narrow_violation.lyrdb`), one
  clears it (`test_fixed.gds`, `fixed_clean.lyrdb`). Re-run with
  `bash tutorial/drc/run.sh` (needs `rules.drc` regenerated first if
  `rules_db/design_rules.yaml` has changed since).

## A real bug found and fixed while building this

`exporters.drc_deck()`'s generated `report(...)` call took only one
argument, which -- verified against a real KLayout 0.30 batch run --
silently discards every violation a rule genuinely catches (no `.lyrdb`
written, no error, exit code 0) unless run interactively in KLayout's own
GUI. It now always includes a real output path
(`$output || "drc_results.lyrdb"`, still honoring a real
`klayout -b <gds> -rd output=<path> -r rules.drc` override) -- this
repository's own `drc/rules.drc` was regenerated to match. See
`tutorial/walkthrough.tex`'s DRC section for the real before/after.

## A real addition made while building this

`cells/MEM/lef/mem.lef` did not exist before this walkthrough (only its
scaffolded directory did) -- it needed a real, populated LEF to link in for
Section 6 ("Linking real, already-verified files"). It is now a real,
hand-authored LEF abstract matching `cells/MEM/layout/mem.mag`'s real
geometry, verified the same way ADR 0013 verifies every LEF in this
repository: `lef read`ing cleanly into a real, unmodified Magic 8.3.678
build (never Magic-*generated* -- see that ADR's Context for why).
