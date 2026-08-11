# Title

Supported FOSS EDA Toolchain, and a Standalone Tool-Presence Checker the Wizard Calls Into

# Status

Accepted

# Date

2026-08-01

# Context

`CLAUDE.md`'s "SUPPORTED TOOLS" section names Magic, KLayout, Netgen,
ngspice, Xyce, OpenROAD, and OpenLane as the eventual toolchain, and
says support "should be modular... no tool-specific assumptions should
leak into unrelated modules," but never pinned down which tool is
responsible for which of a cell's views, nor how a contributor is
supposed to discover whether they even have the right tools installed.
[[0001-project-philosophy]]'s locked-in view set (`layout`, `symbol`,
`extracted`, `spice`, `veriloga`, `verilog`, `liberty`, `tests`, per
[[0006-extracted-view-per-cell]]) already anticipates this: it has a
distinct view for schematic capture, for the SPICE and Verilog-A
compact model, for behavioral Verilog, and for Liberty timing -- exactly
the artifacts a real analog/digital/mixed-signal toolchain reads and
writes. A contributor was asked to propose the concrete tool selection
and installation path, and requested it come with a way to check (and
optionally install) each tool without leaving the wizard, and asked
that the checking/installing logic be a standalone script the wizard
calls into rather than logic embedded only in the GUI.

"Supported EDA tools" is explicitly one of the change categories
`CLAUDE.md` requires an ADR for.

# Decision

**Toolchain.** OpenMemPDK's reference FOSS toolchain, one tool per
concern, each tied to a specific cell view or `rules_db/`-generated
file:

| Concern | Tool | Reads/writes |
| --- | --- | --- |
| Schematic capture | xschem | `cells/<device>/symbol/*.sym`, a schematic's own `.sch` |
| Analog/SPICE simulation | ngspice (primary), Xyce (optional, for large/parallel decks) | `cells/<device>/spice/*.spice`, `models/` |
| Verilog-A compact models | OpenVAF (compiles `.va` to OSDI, loaded by ngspice >= 39 or Xyce) | `cells/<device>/veriloga/*.va` |
| Layout editing + interactive extraction | Magic | `cells/<device>/layout/*`, consumes `pex/rules.tcl` |
| DRC, GDS viewing/merging | KLayout | consumes `drc/rules.lydrc`, `libs.tech/openmempdk/klayout/*` |
| LVS (layout vs. schematic) | Netgen | consumes `lvs/setup.tcl`, `lvs/device_map.txt`, a device's `extracted` view |
| Digital simulation | Icarus Verilog (quick iteration), Verilator (faster/more rigorous) | `cells/<device>/verilog/*.v` |
| Digital synthesis | Yosys | none of `cells/<device>/verilog/*.v` today -- all six primitives are macro/bitcell views, never Yosys targets (see [[0010-no-primitive-is-a-yosys-synthesis-target]]); reserved for future peripheral logic that will instantiate them as blackbox macros |
| Place & route | OpenROAD | gate-level netlist -> layout, consumes `cells/<device>/liberty/*.lib` |
| Static timing signoff | OpenSTA (bundled with OpenROAD) | consumes `cells/<device>/liberty/*.lib` |
| RTL-to-GDSII orchestration (optional) | OpenLane2 | wraps Yosys + OpenROAD + Magic + Netgen + KLayout |
| Mixed-signal | ngspice's native XSPICE analog/digital bridge (`adc_bridge`/`dac_bridge` code models) for co-simulating a SPICE-level analog block with XSPICE digital logic in one run; for a real synthesized digital block, import its gate-level netlist as SPICE subcircuits (each standard cell a tiny `.subckt`) into the same ngspice deck for full-accuracy analog+digital co-simulation | spans `spice`, `veriloga`, and `verilog` views at once |
| Waveform viewing | GTKWave | `.raw` (ngspice), `.vcd` (iverilog/verilator) |
| Digital verification (optional) | cocotb | drives `cells/<device>/verilog/*.v` testbenches from Python |

No commercial tool is part of the reference chain, per
[[0001-project-philosophy]]'s FOSS-only stance. Magic, KLayout, and
Netgen were chosen over alternatives (see Alternatives Considered)
because they are the toolchain every major open PDK (SkyWater
SKY130, GF180MCU, IHP SG13G2) already standardizes on, so OpenMemPDK's
`rules_db/`-generated formats (`drc/rules.lydrc` is already KLayout DRC
Ruby syntax; `pex/rules.tcl` and `lvs/setup.tcl` are already Magic- and
Netgen-flavored Tcl) require no format change to become real, working
tool inputs -- this ADR ratifies a choice the file formats had already
made implicitly.

**Three workflow entry points**, both directions the contributor asked
about are supported by the same toolchain, differing only in which
artifact is authored first:

1. *Layout-first*: Magic draws layout -> Magic extracts a netlist ->
   Netgen LVS against a schematic-derived reference netlist (from
   xschem, via its own netlister) -> ngspice/Xyce simulates the
   extracted (parasitic-aware) netlist using `pex/rules.tcl`-derived
   values.
2. *Schematic-first*: xschem draws the schematic -> ngspice/Xyce
   simulates the ideal `spice`/`veriloga` view -> Magic generates a
   starting layout (interactively, or from a PCell-style generator
   script for the regular structures like `MEMXBAR`) -> extract -> LVS
   -> re-simulate the extracted netlist for post-layout verification.
3. *Digital*: `verilog` view -> Yosys synthesis -> OpenROAD place &
   route (consuming the `liberty` view for timing) -> OpenSTA signoff
   -> KLayout merges the digital GDS with any analog macro layout. No
   primitive's own `verilog` view is ever a Yosys input -- all six are
   macro/bitcell views, blackboxed via their `liberty` view by future
   peripheral logic (decoders, write drivers) that does not exist yet
   -- see [[0010-no-primitive-is-a-yosys-synthesis-target]].

**Tool-presence checking is a standalone script, not wizard-only
code.** `scripts/eda_tools.py` is a self-contained, dependency-free
(stdlib only) Python module with a `TOOL_REGISTRY` (one entry per row
above: id, category, purpose, the view/file it serves, how to detect
it, per-package-manager install guidance) plus both a CLI
(`python3 scripts/eda_tools.py check|list|install <tool>`) and an
importable API (`check_all()`, `install_command_for()`). The wizard's
new **Toolchain** tab (`gui/tools_view.py`) imports this module and is
a thin presentation layer over it -- it adds no detection or install
logic of its own, the same "logic lives outside `gui/`, the tab is just
list/form/diagram machinery" pattern every other tab already follows.
This also makes the checker usable from a terminal or a future CI job
with no GUI involved at all.

**Installing is opt-in and never silently privileged.** For a tool that
needs a system package manager (`apt`/`dnf`/`pacman`) or a source
build, the tool only ever *displays* the exact command for the
contributor to run themselves -- it never shells out to `sudo`. For a
tool installable entirely within the user's own account (a pre-built
release binary such as OpenVAF's, or a `pip install --user` package
such as `openlane`/`cocotb`), the wizard offers an explicit "Install
now" button that requires a confirmation dialog naming exactly what
will run, then streams the command's real output into the tab -- never
runs silently in the background.

# Alternatives Considered

**KiCad + ngspice only, skip layout/LVS entirely.** Rejected: the
contributor explicitly asked for a full round trip in both directions
(layout -> extract -> simulate, and schematic -> simulate -> layout ->
extract -> LVS -> simulate), which requires a real layout editor and a
real LVS tool, not just schematic capture and simulation.

**gEDA/gschem instead of xschem for schematic capture.** Rejected:
xschem is the schematic tool every current open PDK analog flow
(SKY130, GF180MCU) has standardized on, it is what
`cells/<device>/symbol/*.sym` already targets (the format
[[0004-compact-model-parameter-linkage]]-era conversations already
built a wizard editor for -- see `scripts/pdk_wizard/symbol_format.py`),
and gschem's SPICE integration is comparatively unmaintained.

**Only Xyce, skip ngspice (or vice versa).** Rejected: ngspice is
lighter-weight and the more common default for small/interactive decks
and is what OpenVAF's OSDI work targets first; Xyce is Sandia's
parallel, more numerically robust simulator, valuable for large
crossbar arrays. Both read the same `spice`/`veriloga` views, so
supporting both costs nothing structurally -- Xyce is simply marked
optional in the registry.

**A dedicated mixed-signal cosimulation bridge (e.g. gluing a separate
digital simulator to ngspice over a socket).** Rejected for now:
ngspice's built-in XSPICE analog/digital bridge, and gate-level SPICE
subcircuit import for a synthesized block, cover the mixed-signal cases
this PDK's primitives realistically need (a crossbar array plus modest
row/column control logic) without adding a second simulator process and
a synchronization protocol to maintain. Revisit if a future design
needs a digital block too large to import as gate-level SPICE
subcircuits practically.

**Have the wizard's Toolchain tab do its own detection/install work
directly, no separate script.** Rejected per the contributor's explicit
request, and because it would be the first piece of wizard
functionality with no non-GUI entry point, breaking the pattern (every
other domain's logic lives in a plain module `gui/*_view.py` only
presents).

**Auto-run `sudo apt install ...` from the GUI.** Rejected: silently
escalating privileges from a GUI button is exactly the kind of
hard-to-reverse, system-affecting action this project's own contributor
guidelines caution against taking without explicit, informed
confirmation of the literal command -- and a background `sudo` call has
no reliable way to prompt for a password inside a Tk app in the first
place. The tab shows the command and lets the contributor run it.

**A full Docker/Nix bundle (IIC-OSIC-TOOLS) as the *only* documented
path.** Rejected as the *only* path (native installs stay documented
and are what the checker inspects), but kept as the recommended fast
path in `docs/eda-toolchain.md` for a contributor who would rather not
manage nine tools' versions individually -- it already bundles this
exact tool list for SKY130/GF180/IHP130 and needs no modification to
also work against OpenMemPDK's own `rules_db/`-generated files.

# Consequences

**Repository organization.** New: `docs/ADR/0007-foss-eda-toolchain.md`
(this file), `docs/eda-toolchain.md` (the full install guide and
per-workflow walkthrough), `scripts/eda_tools.py` (standalone checker),
`scripts/pdk_wizard/gui/tools_view.py` (the Toolchain tab), and
`scripts/pdk_wizard/tests/test_eda_tools.py`.

**Interoperability.** None of this changes any generated file's format
-- `drc/rules.lydrc`, `pex/rules.tcl`, and `lvs/setup.tcl` already
targeted KLayout/Magic/Netgen syntax before this ADR; it documents and
tools around a fact that was already true, and adds no new
`rules_db/*.yaml` domain (tool presence is host-machine state, not
project data, so it has no business living in `rules_db/`).

**Maintainability.** `scripts/eda_tools.py`'s registry is the single
place a new tool (or a changed install command) gets added; the wizard
tab needs no change to pick up a registry update, matching how
`schema.py`'s registries work for design rules/extraction
parameters/device types.

**Cost.** No real analog/digital flow has actually been run end-to-end
against this PDK yet -- this ADR documents and tools the *path*, not a
proof that it works for a memristive primitive specifically (see Future
Work). Nine-plus tools is a real install burden for a new contributor;
the Docker fast path exists specifically to blunt that cost.

# Future Work

- No end-to-end run of any of the three workflows against a real
  OpenMemPDK primitive exists yet (e.g. actually extracting `MEM` in
  Magic and comparing against its schematic in Netgen). Doing that run
  and fixing whatever `pex/rules.tcl`/`lvs/setup.tcl` syntax gaps it
  surfaces is the natural next step once the placeholder rule values
  become real ones (roadmap Phase 2/3).
- `scripts/eda_tools.py`'s version-detection is best-effort (tries a
  few common `--version`/`-v`/`-V` flags per tool); a tool with a
  version flag not covered by that list will show as "found, version
  unknown" rather than failing -- expand the candidate list if that
  happens in practice rather than treating it as broken.
- No CI job runs `scripts/eda_tools.py check` yet; once CI exists for
  this repository (see [[0002-rule-database-and-pdk-wizard]]'s Future
  Work), it is a natural gate for "did the analog/digital regression
  tests even have their tools available."
- OpenLane2's own installation is itself an orchestration problem (Nix
  or Docker under the hood, not a single binary); `scripts/eda_tools.py`
  treats it as one optional registry entry today rather than modeling
  its internal sub-tools separately. Revisit if OpenLane2 usage grows
  enough to need finer-grained status.
