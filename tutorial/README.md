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
a working example of.

Compile with any TeX distribution (e.g. paste into Overleaf) --
`pdflatex walkthrough.tex` twice for the cross-references. Only standard
packages are used (`graphicx`, `hyperref`, `booktabs`, `listings`,
`microtype`, `amsmath`).

## Regenerating the content

Nothing in this document is fabricated: every screenshot, log, and plot is
real tool output, reproducible on a machine with the tools this repository
already depends on (see `docs/eda-toolchain.md`; a display -- real or Xvnc
-- is also required for the screenshots).

- `generate_screenshots.py` drives the real, unmodified wizard GUI against a
  scratch, empty project (never touches the real `rules_db/`/`cells/`/
  `models/`) and writes `figures/01_*.png` through `figures/21_*.png` plus
  `figures_manifest.json`. Run from the repository root:
  `DISPLAY=:1 python3 tutorial/generate_screenshots.py` (adjust `DISPLAY`
  to wherever a real X11/Xvnc display is reachable).
- `sim/mem_iv.spice` + `sim/plot_mem_iv.py` reproduce `figures/22_mem_iv_sweep.png`
  (real `ngspice` DC sweep of `MEM` at two `InitialState` values).
- `sim/mempar_iv.spice` + `sim/plot_mempar_iv.py` reproduce
  `figures/23_mempar_iv_sweep.png` (single `MEM` vs. `MEMPAR` at `N=2`).
- `sim/mempar_lvs_log.txt` is a real, captured run of
  `examples/mempar_layout_to_lvs/run.sh` (banner/tech-load warnings
  trimmed) -- re-run that script directly to reproduce it.
- `sim/magic_view/view_mem.tcl` and `view_mempar.tcl` are the real Magic
  scripts used to produce `figures/25_magic_mem_layout.png` and
  `figures/24_magic_mempar_layout.png`: `cd cells/MEM/layout && magic
  -noconsole /path/to/view_mem.tcl` (or `MEMPAR`) against a real X11
  display, then `xwd`/`xwdtopnm`/`pnmtopng` the resulting window -- see
  `generate_screenshots.py`'s `shot()` helper for the exact pattern.

## A real addition made while building this

`cells/MEM/lef/mem.lef` did not exist before this walkthrough (only its
scaffolded directory did) -- it needed a real, populated LEF to link in for
Section 6 ("Linking real, already-verified files"). It is now a real,
hand-authored LEF abstract matching `cells/MEM/layout/mem.mag`'s real
geometry, verified the same way ADR 0013 verifies every LEF in this
repository: `lef read`ing cleanly into a real, unmodified Magic 8.3.678
build (never Magic-*generated* -- see that ADR's Context for why).
