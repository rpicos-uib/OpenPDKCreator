# FOSS EDA toolchain

This is the concrete, installable toolchain behind
[ADR 0007](ADR/0007-foss-eda-toolchain.md): one FOSS tool per concern,
each tied to a specific `cells/<device>` view or `rules_db/`-generated
file, covering analog, digital, and mixed-signal design against
OpenMemPDK. No commercial tool is part of it, per
[ADR 0001](ADR/0001-project-philosophy.md).

Check what you have installed, and get install guidance for what you
don't, with:

```
python3 scripts/eda_tools.py check
```

or from inside the wizard's **Toolchain** tab, which is a thin GUI over
that same script (`scripts/pdk_wizard/gui/tools_view.py`) -- see
"Checking and installing" below.

## The tool table

| Tool | Concern | Reads/writes |
| --- | --- | --- |
| [xschem](https://xschem.sourceforge.io/stefan/index.html) | Schematic capture | `cells/<device>/symbol/*.sym`, a design's own `.sch` |
| [ngspice](https://ngspice.sourceforge.io/) | Analog/SPICE simulation (primary) | `cells/<device>/spice/*.spice`, `models/` |
| [Xyce](https://xyce.sandia.gov/) (optional) | Parallel/robust SPICE simulation | `cells/<device>/spice/*.spice`, `models/` |
| [OpenVAF](https://github.com/pascalkuthe/OpenVAF) (optional) | Compiles Verilog-A to OSDI for ngspice/Xyce | `cells/<device>/veriloga/*.va` |
| [Magic](http://opencircuitdesign.com/magic/) | Layout editing + interactive extraction | `cells/<device>/layout/*`, consumes `pex/rules.tcl` |
| [KLayout](https://www.klayout.de/) | DRC, GDS viewing/merging | consumes `drc/rules.drc`, `libs.tech/openmempdk/klayout/*` |
| [Netgen](http://opencircuitdesign.com/netgen/) | LVS | consumes `lvs/setup.tcl`, `lvs/device_map.txt`, a device's `extracted` view |
| [Yosys](https://github.com/YosysHQ/yosys) | Digital synthesis | none of `cells/<device>/verilog/*.v` today -- all six primitives are macro/bitcell views, never Yosys targets (see [ADR 0010](ADR/0010-no-primitive-is-a-yosys-synthesis-target.md)); reserved for future peripheral logic (decoders, write drivers) that will instantiate them as blackbox macros |
| [OpenROAD](https://openroad.readthedocs.io/) | Place & route | gate-level netlist -> layout, consumes `cells/<device>/liberty/*.lib` |
| [OpenSTA](https://github.com/The-OpenROAD-Project/OpenSTA) | Static timing signoff | consumes `cells/<device>/liberty/*.lib` |
| [Icarus Verilog](https://steveicarus.github.io/iverilog/) | Digital simulation (quick iteration) | `cells/<device>/verilog/*.v` |
| [Verilator](https://verilator.org/) (optional) | Digital simulation (faster, more rigorous) | `cells/<device>/verilog/*.v` |
| [OpenLane2](https://openlane2.readthedocs.io/) (optional) | RTL-to-GDSII orchestration | wraps Yosys + OpenROAD + Magic + Netgen + KLayout |
| [GTKWave](https://gtkwave.sourceforge.net/) (optional) | Waveform viewing | ngspice `.raw`, iverilog/Verilator `.vcd` |
| [cocotb](https://docs.cocotb.org/) (optional) | Python-driven digital testbenches | `cells/<device>/tests`, `verilog` |

The **required** set (the minimal round trip in all three domains) is
xschem, ngspice, Magic, KLayout, Netgen, Yosys, OpenROAD, OpenSTA, and
Icarus Verilog -- exactly what `scripts/eda_tools.py check
--required-only` reports on. Everything else scales up performance,
adds orchestration convenience, or covers a case (Xyce for very large
decks, Verilator for cycle-accurate digital) most work won't need on
day one.

## Installing

### Fast path: a prebuilt container

[IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS) is a
maintained, all-in-one Docker/Podman image that already bundles Magic,
KLayout, Netgen, xschem, ngspice, Xyce, OpenVAF, Yosys, OpenROAD,
OpenSTA, and more, built and version-matched to work together. It
targets SKY130/GF180/IHP130 PDKs but the tools themselves work
unmodified against OpenMemPDK's own `rules_db/`-generated files (they
don't know or care which PDK's rule deck they're loading). This is the
recommended path for a new contributor who doesn't want to manage nine
tools' build systems individually:

```
docker pull hpretl/iic-osic-tools
# see the project's README for the exact `docker run` invocation
# (X11/VNC passthrough options, mounting this repo into the container)
```

### Native install

Most of these tools move fast enough that a distro package (where one
even exists) is often too old for a PDK-style flow -- `scripts/eda_tools.py
install <tool_id>` prints the specific guidance (packaged command where
one is trustworthy, source-build notes otherwise) for the tool and
package manager it detects on your machine; the table below is the same
information for reference:

- **xschem, Magic, Netgen** -- build from source (no reliably fresh
  distro package for any of the three); see each project's own repo for
  the exact `./configure && make && make install` steps.
- **KLayout** -- download the current `.deb`/`.rpm`/AppImage from
  [klayout.de](https://www.klayout.de/build.html) directly rather than
  your distro's package (which is typically several years stale).
- **ngspice, Yosys, Icarus Verilog, Verilator, GTKWave** -- usually
  fine straight from your distro's package manager (`apt`/`dnf`/`pacman`)
  or Homebrew; check the version ngspice reports supports OSDI (>= 39)
  if you plan to simulate Verilog-A models.
- **OpenVAF** -- download a prebuilt release binary for your platform
  from its [GitHub releases](https://github.com/pascalkuthe/OpenVAF)
  and put it on `PATH`.
- **OpenROAD, OpenSTA** -- heavy, multi-dependency builds; use a
  prebuilt release or the Docker image above unless you specifically
  need to modify OpenROAD itself.
- **OpenLane2, cocotb** -- `pip install --user openlane` /
  `pip install --user cocotb`; both are also the only two entries the
  wizard's "Install now" button can run directly, since neither needs
  elevated privileges.
- **Xyce** -- not reliably packaged; build from source or install via
  [Spack](https://xyce.sandia.gov/documentation-tutorials/building-guide/)
  (`spack install xyce`).

## Three workflows

Every workflow below reads or writes the same `cells/<device>/*` views
and `rules_db/`-generated files the wizard already manages -- none of
this requires a new file format or a new `rules_db/` domain.

### 1. Analog, layout-first

Draw layout in Magic -> Magic extracts a netlist (guided by
`pex/rules.tcl`) -> Netgen LVS compares that extracted netlist against
a reference netlist (xschem's own netlister, from the schematic) ->
ngspice/Xyce simulates the extracted, parasitic-aware netlist.

### 2. Analog, schematic-first

xschem draws the schematic (`cells/<device>/symbol/*.sym` for each
instance's symbol) -> ngspice/Xyce simulates the ideal `spice`/`veriloga`
view (compile a `.va` model with OpenVAF first: `openvaf mem.va -o
mem.osdi`, then load the resulting `.osdi` the way
[ngspice's OSDI documentation](https://ngspice.sourceforge.io/osdi.html)
describes) -> Magic generates a starting layout (interactively, or a
generator script for regular structures like `MEMXBAR`) -> extract ->
LVS -> re-simulate the extracted netlist for post-layout verification.

### 3. Digital

**None of the six primitives' `cells/<device>/verilog/*.v` views are
ever a Yosys input.** All six are macro/bitcell-level behavioral views
-- Icarus Verilog or Verilator simulate them directly for functional
verification, but none is synthesized. `MEM`/`MEMSER`/`MEMPAR`/`MEMANTI`
can't be: their continuous-valued (`real`-typed) state has no
gate-level representation, confirmed against a real Yosys build.
`MEM1T1R`/`MEMXBAR` aren't synthesis targets either, despite having a
digital-shaped control pin (`WL`, `WL_BUS`/`BL_BUS`): they are memory
macros, and in real digital-PDK practice a bitcell or crossbar array is
never synthesized from its own Verilog -- it is blackboxed (via its
`liberty` view) during synthesis of whatever surrounds it. See
[ADR 0010](ADR/0010-no-primitive-is-a-yosys-synthesis-target.md) for
the real-tool findings behind this (switch-level primitives don't even
parse; tri-state logic silently synthesizes to an empty netlist under
the generic flow; it only works under a target-specific flow this
repository has no ASIC equivalent of).

Yosys's real role in this workflow, once it exists: synthesizing
peripheral digital logic around the memory array -- address decoders,
write drivers, sense-amp control -- that legitimately instantiates
`MEM1T1R`/`MEMXBAR` as blackbox macros rather than trying to synthesize
the macros themselves. That peripheral logic doesn't exist in this
repository yet (see ADR 0010's Future Work); once it does, the same
`cells/<device>/liberty/*.lib` -> OpenROAD place & route ->
OpenSTA signoff -> KLayout GDS-merge chain described for the other two
workflows applies to it. OpenLane2 can orchestrate that whole chain in
one run once its Nix/Docker backend is set up.

### Mixed-signal

Two supported patterns, in order of how much of the digital side is
real:

- **Small control logic**: describe it directly as ngspice's own
  XSPICE digital primitives (`d_xxx` code models) in the same deck as
  the analog crossbar, and use ngspice's built-in `adc_bridge`/
  `dac_bridge` code models at the analog/digital boundary. One
  simulator, one run, no synchronization protocol to maintain.
- **A real synthesized digital block**: import its Yosys-synthesized,
  OpenROAD-routed gate-level netlist as SPICE subcircuits (each
  standard cell a tiny `.subckt`) into the same ngspice deck as the
  analog macro, for full-accuracy co-simulation. Heavier to set up than
  the XSPICE path, but exact -- no behavioral approximation of the
  digital side.

See [ADR 0007](ADR/0007-foss-eda-toolchain.md)'s Alternatives Considered
for why a separate two-simulator cosimulation bridge isn't the
recommended default.

## Checking and installing

`scripts/eda_tools.py` is a standalone, dependency-free script -- no
project dependency (not even PyYAML) is needed to run it, and it works
identically from a terminal or imported by the wizard:

```
python3 scripts/eda_tools.py list             # every tool in the registry
python3 scripts/eda_tools.py check            # what's installed, what's missing
python3 scripts/eda_tools.py check --required-only
python3 scripts/eda_tools.py install magic    # install guidance for one tool
python3 scripts/eda_tools.py install openlane --run   # actually run it (only
                                                        # works for a tool with
                                                        # a non-privileged
                                                        # user-local command)
```

The wizard's **Toolchain** tab presents the same data (`eda_tools.check_all()`)
in a table, with a detail pane per tool showing its purpose, the view
it serves, and install guidance. "Copy install command" copies whatever
command applies to your detected package manager (or the user-local
command, if that's all the tool has) to the clipboard. "Install now" is
only enabled for a tool with a non-privileged `user_local` command
(currently OpenLane2 and cocotb); clicking it always asks for
confirmation naming the exact command before running anything, and
streams real output into a log pane -- see
[ADR 0007](ADR/0007-foss-eda-toolchain.md) for why installing is opt-in
and never silently privileged.

## Launching

"Launch..." is enabled for any tool the checker actually found, and --
like "Install now" -- always asks for confirmation naming the exact
command before starting anything, then starts it as a real, detached
process (`subprocess.Popen`, never a shell, never blocking the wizard).
Same CLI/library split as everything else here:

```
python3 scripts/eda_tools.py launch magic
```

```python
import eda_tools
argv, cwd = eda_tools.resolve_launch(tool, status.path)  # tool: eda_tools.Tool
```

For the few tools this repository has a real, verified per-tool setup
for, launching opens them already pointed at this PDK's own real files
instead of a bare, unconfigured instance:

| Tool | What's pre-configured |
| --- | --- |
| Magic | The real technology (`libs.tech/openmempdk/magic/openmempdk.tech`) already loaded, via a generated startup script running `tech load ... -override` -- the same invocation every `examples/*/run.sh` uses, never `tech load openmempdk` by bare name (untested anywhere else in this repository). |
| KLayout | The real layer-properties file (`libs.tech/openmempdk/klayout/openmempdk.lyp`) already loaded, via KLayout's own `-l <lyp file>` flag. |
| xschem | Launches from the repository root. No repository-wide symbol library path exists (a schematic's symbol reference resolves against the current working directory, not the `.sch` file's own location -- see `examples/mem_layout_schematic_lvs/run.sh`'s comment), so this is the most useful default without fabricating a library-path convention this repository doesn't actually have. |

Every other tool still launches (as a bare binary, from the repository
root) -- `eda_tools.LaunchGuidance` is deliberately populated only where
a real, already-verified setup exists to offer, per
`docs/ADR/0007-foss-eda-toolchain.md`'s "verify against the real tool,
never fabricate" discipline; see `LaunchGuidance`'s own docstring in
`scripts/eda_tools.py`.
