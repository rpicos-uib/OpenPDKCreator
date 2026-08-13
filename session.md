# Session notes — resume point

Last updated: 2026-08-13 (renamed to OpenPDKCreator, ADR 0016; real
multi-project support + open_pdks importer, ADR 0017; walkthrough
extended to cover both; the importer now also wired into the wizard
GUI itself).

This file exists so work on OpenPDKCreator can pick up cleanly from a
different computer. It is a snapshot, not part of the PDK specification
— if it and the code/docs disagree, trust the code/docs (see ADR 0001's
specification hierarchy) and update this file.

## Where things stand

OpenPDKCreator is a PDK-authoring toolkit (`rules_db/`, the PDK Wizard
GUI, the EDA-toolchain checker, the open_pdks packager) that ships one
real, worked-example PDK: `openmempdk`, a SKY130-style scaffold for a
generic memristive PDK (6-layer virtual process, 6 logical primitives,
placeholder DRC/LVS/PEX). See
[ADR 0016](docs/ADR/0016-openpdkcreator-tool-identity.md) for why the
tool and the demo PDK are named, and treated, as two distinct things.
This session's work was entirely about **tooling to author that
placeholder data consistently**, not about filling in real technology
values — those are still all placeholders on purpose (see
`docs/ADR/0001-project-philosophy.md`).

Repo: **https://github.com/rpicos-uib/OpenPDKCreator** (private). This
repository is a standalone extraction of `PDK/openmempdk/` out of a much
larger personal monorepo — see "How this repo relates to the monorepo"
below if you're the one who has to redo that extraction again.

## What exists now (built across this and the prior session)

- **`docs/ADR/`** — Architecture Decision Records, the authoritative
  record of *why*. Read them in order, `0001` through `0008`; every
  future architectural change should get a new one. 0003–0006 record
  several corrected drafts (compact-model/device-model/model-card
  conflation caught and fixed three times, extraction procedures moved
  out of the wizard's generate-on-Save path entirely) — worth reading
  the "Alternatives Considered" sections before reintroducing a
  schema/code-generation approach for either.
- **`rules_db/`** — the single source of truth for layers, design rules,
  extraction/PEX parameters, device-recognition rules, and
  device-to-model bindings (`layers.yaml`, `design_rules.yaml`,
  `extraction_parameters.yaml`, `devices.yaml`, `device_models.yaml`).
  Program format: full metadata (why, provenance, status), not just the
  bare value a tool needs.
- **`scripts/pdk_wizard/`** — a Tkinter GUI (`python3 wizard.py` from
  this directory, or `python3 -m pdk_wizard` from `scripts/`) with:
  - **Overview** — repo-wide TODO/`FILL_THE_CORRECT_VALUE` scan,
    bucketed by directory; double-click a section to edit it, double-click
    a listed `.md` file to open it in Docs.
  - **By Element** — per-device navigation across every domain at once
    (recognition, symbol, extracted view, model binding, model
    definition, parameter cards, referencing rules), each a summary
    card with a jump button into the real tab. Pure navigation, owns no
    data.
  - **Layers** — add/edit/delete, Move Up/Down stack reposition helper,
    live cross-section preview.
  - **Design Rules** — add/edit/delete, live diagram per rule (width,
    spacing, overlap, enclosure, max length, current density, ...); rule
    IDs can be auto-generated from layer(s) + check type + how many
    existing rules already share that combination.
  - **Extraction Rules** — same shape as Design Rules, for PEX
    parameters (sheet/contact resistance, fringe/broadside/overlap/mutual
    capacitance, line resistance).
  - **Devices** — LVS device-recognition rules: a `native` device's
    layer stack + terminal roles, or a `hierarchical` device's
    composition, including custom devices, with a live diagram.
  - **Symbol** — draw a device's schematic symbol
    (`cells/<device>/symbol/<device>.sym`) by assigning each pin a
    name/direction/side; body/pin geometry is laid out automatically,
    live canvas preview. Untouched load→save round-trips byte-identical.
  - **Extracted** — direct text editor over a native device's real
    extraction procedure (`cells/<device>/extracted/<device>.tcl`).
  - **Device Models** — the selector binding a device to a named
    compact model, independent of its physical layer stack.
  - **Models** / **Parameter Cards** — direct text editors over a
    model's definition (`models/<name>.spice`/`.va`, equations) and its
    per-corner parameter cards (`models/<corner>/<name>.spice`/`.va`,
    values only — `tt`/`ff`/`ss`/`mc`).
  - **Toolchain** — checks (and, for a safe non-privileged few, installs)
    the FOSS EDA toolchain (xschem, ngspice/Xyce, OpenVAF, Magic,
    KLayout, Netgen, Yosys, OpenROAD, OpenSTA, Icarus Verilog/Verilator,
    OpenLane2, GTKWave, cocotb — see ADR 0007 and
    `docs/eda-toolchain.md`). A thin presentation layer over the
    standalone `scripts/eda_tools.py`, which does all the detection and
    holds all install guidance and is independently usable
    (`python3 scripts/eda_tools.py check`). Never runs an install
    command without an explicit, per-click confirmation naming the exact
    command; "Install now" only exists for a tool with a non-privileged
    single-command install.
  - **Docs** — browse/view/edit any Markdown file in the repo.
  - **Help menu** — opens the wizard's own README as in-app guidance;
    About dialog.
  - **Save** (Ctrl+S) writes `rules_db/*.yaml` and regenerates, in one
    atomic action: `libs.tech/klayout/openmempdk.lyp`,
    `openmempdk_layers.map`, `docs/foundry_handoff_template/layer_map.csv`,
    `design_rules.csv`, `pex_parameters.csv`, `drc/rules.drc`,
    `pex/rules.tcl`, and the `lvs/` device-mapping files. Those generated
    files carry a "GENERATED FILE - do not hand edit" header. Compact
    models, a device's extracted view, and its symbol are saved
    separately, in their own tabs — Save never touches `models/`,
    `cells/`, or `lvs/setup.tcl`'s per-device extraction logic (there
    isn't any left; see ADR 0005/0006).
- **`docs/foundry_handoff_template/`** and
  **`docs/foundry-information-requirements.md`** — a starter package for
  the eventual foundry-owned portion of the PDK (still all
  `FILL_THE_CORRECT_VALUE` placeholders).
- **`wizard.py`** — repo-root launcher.

## Architecture extension points (for the next session)

- New design-rule check type: add to `schema.CHECK_TYPES`, add a
  renderer in `gui/rule_canvas.py`.
- New PEX parameter type: add to `schema.PARAMETER_TYPES`, add a
  renderer in `gui/extraction_canvas.py`.
- New device extraction type: add to `schema.DEVICE_EXTRACTION_TYPES`,
  add a renderer in `gui/device_canvas.py`.
- New rule *domain* entirely (e.g. reliability limits from
  `docs/foundry_handoff_template/reliability_limits.csv`): new
  `rules_db/*.yaml`, a `models.py` dataclass, a schema registry, an
  exporter function, a `gui/*_view.py` — the list/form/diagram/save-load
  shape is not domain-specific.
- **Compact models and a device's `extracted`/`symbol` views are
  deliberately not built this way** — no `schema.py` registry for any of
  them. A model's equations/cards are real text under `models/`; an
  extraction procedure is real Tcl under `cells/<device>/extracted/`;
  a symbol is geometry parsed/rendered by `symbol_format.py`
  (`layout_pins()` handles the form→geometry step) but still written as
  a real `.sym` file, not derived from `rules_db/`. See ADR 0004/0005/0006
  for the repeated mistake (hard-coding a "canonical" schema, or
  Python-generating equations/procedures) this avoids.
- A tab that's naturally per-device or per-model can add a
  `select_device(device_id)` or `select_model(name)` method (a
  convention, not a formal interface) to participate in the By Element
  tab's jump buttons — see `gui/element_view.py`'s `_jump()`.
- Identity gotcha already fixed once, don't reintroduce it: Treeview row
  `iid` must never be a mutable field like `rule_id` or a layer's `name`
  — use `str(id(obj))` (see `_iid()` in `layers_view.py`/`rules_view.py`/
  `extraction_view.py`). Using a mutable field as the iid breaks
  selection tracking mid-rename.
- Same class of gotcha, different shape: a StringVar `trace_add`
  fires for *any* write to the var, including ones the code itself made
  while loading a record into the form — that makes it ambiguous whether
  a change came from the user or from `_load_*_into_form`. Where that
  ambiguity matters (e.g. Design Rules' rule-ID auto-naming needing to
  know "did the user just type over the auto-generated name"), bind the
  real user-input event (`<KeyRelease>` on the Entry, not the StringVar)
  instead — see `RulesView._on_rule_id_typed` / `SymbolView`'s pin-form
  handlers for the pattern.
- `<<NotebookTabChanged>>` is queued by Tk, not synchronous — code that
  switches tabs and then immediately wants the target tab in a known
  state (e.g. the By Element tab's jump buttons) must call that tab's
  `refresh()` explicitly first rather than relying on the event to have
  already fired.

## Latest session: EDA-toolchain coherence audit (ADR 0008)

Three passes over the same question: does what the wizard/repository
actually produces match what each registered EDA tool actually
requires as input? First two passes: no EDA tools available, static
analysis + documentation research only. Third pass: real
xschem/ngspice/Magic/KLayout/Netgen/OpenVAF became available (install
paths were already in `~/.bashrc`, just not on `PATH`), which let every
remaining deferred finding actually be verified -- and, for Magic and
xschem symbols, revealed the real problem was much deeper than the
original guess. **Every finding in ADR 0008 is now resolved and
tool-verified except one** (no digital-sim tool installed here to
verify a digital testbench against).

**Fixed and verified against real tool builds:**
(1) `models/mem.spice` was never `.include`d by three test/example
`.spice` files -- fixed; all 12 real `.spice` files now run cleanly
under real ngspice. (2) Corner/Monte-Carlo parameter forwarding --
fixed, verified with real ngspice across `tt`/`ff`/`ss` for
`MEM`/`MEMANTI`/`MEM1T1R`. Verifying it surfaced four more independent,
real ngspice bugs, all fixed: `limit()` silently wrong (replaced with
`max(lo,min(hi,x))` -- `InitialState` now actually affects simulation);
`agauss()` broke with a non-literal sigma (fixed: curly braces +
precomputed literal); ngspice's `PARAMS:` doesn't support strings at
all (`MEMSER`'s `Orientation` removed from the SPICE/symbol views, it
was layout-only anyway); `MEMXBAR`'s zero-device `.subckt` crashed
ngspice outright (placeholder resistor added); `crossbar8x8.spice`'s
invalid line continuation + port mismatch (rewritten). Also `MEM1T1R`'s
`.va` used `transition()`, unimplemented by OpenVAF -- fixed; all 11
`.va` files compile cleanly with a real OpenVAF build (this ngspice-36
build itself confirmed does NOT support OSDI, `>= 39` needed -- the one
genuinely unverified design left in this ADR). (3) Five of six
devices' symbol pin *order* didn't match their `.subckt`'s port order
-- fixed. (4) **Bigger finding, found while building the schematic
workflow below**: symbol pins used `P` lines, which are not a real
xschem primitive *at all* -- confirmed with a real xschem 3.4.7 build,
a symbol built from `P` lines netlists with **zero pins**. Real xschem
pins are `B` (box) elements on layer 5 carrying `name=`; the old
`B 5 ... {name=BODY}` body box was consequently read as a pin named
"BODY". This means the wizard's Symbol tab had likely never produced a
schematically-netlistable symbol, for any device, since it was built --
only ever checked by round-trip byte-identity, never against real
xschem. Rewrote `symbol_format.py`'s pin/body model to match xschem's
own `make_sym_from_spice.awk` reference generator exactly; regenerated
all six symbol files; all now netlist correctly (pin count, names,
order) in real xschem. (5) `openmempdk.tech` didn't load in real Magic
at all -- fixed in stages, each verified against the real build: real
Magic 8.x top-level block format; separate planes for
`M1`/`MEMOX`/`M2`/`MEMVIA` (they must overlap; Magic requires separate
planes for that); `<< labels >>` not `<< TEXT >>` for pin labels (wrong
in **all 11** `.mag` files in the repo, fixed in all of them);
`mem.mag`'s `M1`/`M2` redrawn to genuinely overlap `MEMOX` (they only
touched before -- confirmed by coordinate arithmetic, and would have
failed `drc/rules.drc`'s own `MEM.STACK.OV.1` rule); a working
`device csubcircuit MEM M2 M1` extraction rule, found after two other
device-class guesses each gave a wrong or empty result. Verified:
`extract` + `ext2spice` on the real `mem.mag` now produces
`X0 TE BE MEM`, which simulates correctly. (6) `lvs/setup.tcl` calls
none of Netgen's real LVS API (confirmed) but, used completely
unmodified, drives a real, passing Netgen LVS comparison for `MEM`
("Circuits match uniquely") -- sufficient for this case because both
sides already agree trivially; real customization is still unexercised
for a harder case. (7) A dead extraction stub predating ADR 0006 --
removed. (8) `openmempdk.lyt`'s `<connectivity>` block was a genuine
XML parse error (not a silent no-op as first guessed) -- fixed with
KLayout's real syntax. `drc/rules.lydrc` had the wrong file extension
entirely (`.lydrc` dispatches to KLayout's XML macro loader, not the
DRC-DSL interpreter) -- renamed to `drc/rules.drc`.

**Two new real, reproducible example workflows**, built once findings
4-6 made them possible: `examples/mem_layout_to_simulation/` (layout ->
Magic extraction -> ngspice simulation) and
`examples/mem_layout_schematic_lvs/` (adds a real xschem schematic and
a real, passing Netgen LVS comparison before simulating). Each is a
runnable `run.sh` plus `README.md`/`expected_result.md` documenting the
real captured output.

**Still open** (9): no digital-domain test artifact exists at all
(Yosys/Icarus Verilog not installed here, so unverified either way).

See `docs/ADR/0008-eda-toolchain-coherence-audit.md` for the full
findings, exact error messages, and Future Work -- in particular
finding 5's Context section is worth reading before touching
`openmempdk.tech` again, and finding 4's before touching
`symbol_format.py` or any `.sym` file.

## EDA container setup (Rocky Linux 10 machine, no native tools)

This machine has none of the EDA tools the prior session's `~/.bashrc`
pointed at — no `/opt/magic`, `/opt/netgen`, etc. It's a different
machine, not a stale PATH. `yosys` also has no Rocky/EL10 package at
all (confirmed via `dnf list --available yosys`), and `xschem`/`magic`/
`netgen` would need a from-source build — see `docs/eda-toolchain.md`'s
"Native install" section, which already anticipated exactly this and
recommends the IIC-OSIC-TOOLS container instead.

Set up: cloned `https://github.com/iic-jku/IIC-OSIC-TOOLS.git` to
`~/eda/IIC-OSIC-TOOLS` (outside the repo; machine-specific, not
committed). `scripts/start_eda_container.sh` now wraps starting it —
use that, not `IIC-OSIC-TOOLS/start_vnc.sh` directly, and read below
for why. Verified against a real build: `python3 scripts/eda_tools.py
check --required-only` run *inside* the container reports all 9
required tools found (xschem 3.4.8RC, ngspice, magic 8.3.678, klayout
0.30.9, netgen 1.5.323, yosys 0.67, openroad, opensta 3.1.0, iverilog
14.0).

Three real gotchas hit and fixed, all now handled by the script:

1. **`wizard.py`/`eda_tools.py` run on the host never see the
   container's tools.** They're separate processes with separate
   `PATH`s, connected only by the bind-mounted repository, not by
   `PATH` — there is no bridge. The fix is not to install anything on
   the host or shim tool binaries across the boundary; it's to run
   `wizard.py` *inside* the container instead
   (`scripts/start_eda_container.sh --wizard`, which execs it with
   `DISPLAY=:1` and cwd `/foss/designs/openmempdk` against the
   already-running container's own `vncserver`/`xfce4` session).
2. **SELinux (Enforcing on this host) blocks the bind mount entirely**
   — `ls /foss/designs` inside the container failed with Permission
   denied even though the host-side directory is `drwxr-xr-x` and
   correctly bind-mounted (confirmed via `podman inspect`), because
   `IIC-OSIC-TOOLS/start_vnc.sh`'s `-v "$DESIGNS":/foss/designs:rw`
   carries no `:z`/`:Z` relabel and the host directory keeps its
   `user_home_t` context, which container processes can't read under
   a targeted policy. Considered relabeling the host directory
   (`chcon -Rt container_file_t`, tested non-recursively on just the
   top-level dir, confirmed a non-root user is allowed to do this,
   then reverted with `restorecon -F` since the other option was
   chosen) — went with the narrower fix instead:
   `DOCKER_EXTRA_PARAMS="--security-opt label=disable"` before calling
   `start_vnc.sh`, which disables SELinux confinement for just this
   container rather than changing any host file labels. The script
   sets this automatically.
3. **Rootless Podman's `pasta` network backend resets real IPv6
   loopback connections to the published port.** `curl
   http://localhost:8080/` failed with "Connection reset by peer"
   (tried `::1` first); `curl http://127.0.0.1:8080/` on the exact
   same running container succeeded with a real `HTTP/1.1 200` from
   the noVNC webserver. Confirmed this isn't a Claude-Code-sandbox
   networking artifact — `readlink /proc/self/ns/net` and the `pasta`
   process's both resolve to the same namespace ID as `hostname`'s
   real `enp3s0` interface, i.e. the genuine host network stack, not
   an isolated one. `/proc/net/tcp6` showed the listener bound as an
   IPv6 wildcard (`:::8080`); plain `/proc/net/tcp` (v4-only) had no
   listener entry at all, only a since-closed v4 connection from the
   working `curl 127.0.0.1` test — so the socket only really accepts
   v4 traffic despite advertising v6. Browsers resolve `localhost` to
   `::1` first and surface the reset as a hard connection error
   (Chrome: `ERR_SOCKET_NOT_CONNECTED`) rather than falling back to
   v4. Fix: always use the `127.0.0.1` form of the URL, never
   `localhost` — the script prints that form specifically.

`scripts/start_eda_container.sh` also deliberately does not delegate
to `start_vnc.sh` when the container already exists: that script drops
into an interactive `press "s" to start / "r" to remove` `/dev/tty`
prompt in that case, which hangs when invoked non-interactively (as a
subprocess without a real tty). The wrapper checks `podman ps`/`podman
ps -a` itself first and only calls `start_vnc.sh` for the genuine
create case; `--wizard` is also idempotent (`pgrep -f wizard.py` inside
the container first) so re-running it doesn't spawn duplicates.

## Digital-domain test artifact and Yosys synthesis scope (ADR 0009)

Closed ADR 0008's one remaining Future Work item ("write a real
digital-domain test artifact ... for at least one device") using the
container set up above. `cells/MEM/tests/test_mem.v`: digital
counterpart to the existing `test_mem.spice`, same `InitialState`
override, asserts it reaches `dut.state`.

Two real findings verifying it, in the same spirit as ADR 0008's
audit — don't trust plausible code, run it against the real tool:

1. **Icarus Verilog 14.0 rejects `!==` on `real` operands** ("`!==
   operator may not have REAL or STRING operands`") — the LRM
   restricts case (in)equality to integer/vector types. Fixed: use
   plain `!=`. After the fix: `iverilog -o test_mem.vvp test_mem.v
   ../verilog/mem.v && vvp test_mem.vvp` runs clean --
   `PASS: MEM elaborates and InitialState=0.4 reaches dut.state.`
2. **Yosys 0.67 flatly rejects `mem.v`'s `real state;`** — `syntax
   error, unexpected TOK_REAL`, with or without `-sv`. Not "parses but
   won't synthesize to gates" -- a hard parse failure. Isolated the
   cause: `parameter real Ron = ...`-style parameters are fine
   (confirmed by running `MEM1T1R`'s verilog view, which has four
   `real` parameters but no internal `real` variable, through
   `yosys -p "read_verilog ...; hierarchy -top MEM1T1R; stat"`
   successfully) — the failure is specific to a `real`-typed
   variable/register, not `real` as a parameter type in general. Since
   `MEM`/`MEMSER`/`MEMPAR`/`MEMANTI` are two-terminal analog primitives
   with no digital control pin at all (`inout wire TE, BE` only), and
   a continuous resistive state has no gate-level representation by
   construction, this isn't really a `mem.v` bug to fix — it's
   `docs/eda-toolchain.md`/ADR 0007's unscoped "Yosys synthesizes
   `cells/<device>/verilog/*.v`" claim being wrong for four of the six
   primitives. Wrote [ADR 0009](docs/ADR/0009-yosys-synthesis-scope.md)
   scoping Yosys synthesis to `MEM1T1R`/`MEMXBAR` only (the two devices
   with an actual digital control signal — `WL`, `WL_BUS`/`BL_BUS`),
   corrected the tool-table/workflow claims in `docs/eda-toolchain.md`
   and ADR 0007 to match, and rejected (as Future Work, not this
   session's job) rewriting `mem.v`'s state as a synthesizable
   fixed-point register — that's a real modeling-design decision
   (bit width, quantization scheme, reconciling against the
   `spice`/`veriloga` views' continuous state) that shouldn't be made
   just to satisfy a parser.

Note for next time: `MEM1T1R`/`MEMXBAR` are themselves still empty
behavioral stubs (no real `WL`/`WL_BUS`/`BL_BUS` logic yet) -- but see
immediately below, this turned out not to matter the way expected.

## Correction: no primitive is a Yosys synthesis target at all (ADR 0010)

Went to implement ADR 0009's decision immediately (give `MEM1T1R`'s
`WL`-gated access real behavior, run a real `yosys synth`) and hit a
bigger problem before writing a single line into `cells/`: `BL`/`SL`
are `inout wire`, fixed by the pin-order-across-views discipline (can't
add new ports), and any `WL`-gated model of an access transistor
necessarily involves tri-state/bidirectional logic on them. Probed
three designs against real Yosys 0.67 in a scratch dir before touching
the repo, same "verify before committing" discipline as everything
else this session:

1. `tranif1 (BL, SL, WL);` (switch-level pass gate) -- doesn't even
   parse: `ERROR: syntax error, unexpected '(', expecting TOK_ID or
   '#'`. Yosys's frontend has no switch-level primitive support.
2. Cross-coupled `bufif1` pair (`bufif1 b1 (BL,SL,WL); bufif1 b2
   (SL,BL,WL);`) -- parses, `synth`'s `CHECK` pass flags a real
   combinational logic loop, and ABC reports "Extracted 0 gates and 0
   wires ... Don't call ABC as there is nothing to map." No error, but
   a silently empty netlist -- worse than a hard failure since nothing
   flags "this didn't work" unless you check the gate count by hand.
3. One-directional tri-state (`assign BL = WL ? cell_bit : 1'bz;
   assign SL = 1'b0;`) -- parses with an explicit Yosys warning ("only
   limited support for tri-state logic at the moment"), plain `synth`
   again extracts 0 gates. Retried with `synth_ice40` (a built-in FPGA
   target with real tri-state `SB_IO` primitives): **this one worked**
   -- `Extracted 0 AND gates and 5 wires ... 2 inputs and 2 outputs`,
   mapped to a real `$_TBUF_` cell. So tri-state synthesis is possible
   in principle, just not under the generic, target-agnostic `synth`
   this repo's documented workflow uses, and this repo has no ASIC
   liberty library with a tri-state cell to supply instead.

That last point is the real finding, and it isn't about tri-state
mechanics at all: `cells/<device>/liberty/*.lib` exists so *other*
designs can consume a device as a timing macro (per
`docs/eda-toolchain.md`'s own tool table) -- exactly the role a memory
bitcell (`MEM1T1R`) or crossbar array (`MEMXBAR`) plays in real
digital-PDK practice. Neither is ever synthesized from its own
Verilog by a real logic synthesizer; both get blackboxed during
synthesis of whatever *surrounds* them (decoders, write drivers), with
their own structure coming from a memory compiler or hand layout.
ADR 0009 asked "which primitive has a digital-shaped port list,"
which was the wrong question — asked and answered again, correctly
this time, in
[ADR 0010](docs/ADR/0010-no-primitive-is-a-yosys-synthesis-target.md):
no primitive is ever a Yosys target, full stop, regardless of port
shape. Marked ADR 0009 `Superseded by 0010` (its `real`-type/parser
finding still holds; only the MEM1T1R/MEMXBAR conclusion drawn from it
was wrong) rather than deleting it, per this repo's own ADR process.
Corrected `docs/eda-toolchain.md` and ADR 0007 a second time (both had
just been narrowed by ADR 0009 minutes earlier) to state plainly that
no `cells/*/verilog/*.v` is a Yosys input today, with Yosys's real role
reserved for not-yet-built peripheral logic.

Deliberately did not add any WL-gated tri-state logic to
`cells/MEM1T1R/verilog/mem1t1r.v` given this outcome -- would have been
exactly the "fabricate behavior to pacify a tool" anti-pattern ADR 0009
already named and rejected once this session; no sense repeating it
one level down. `MEM1T1R`/`MEMXBAR` remain empty stubs; giving them
real *simulation-only* behavior (decoupled from any synthesis
expectation now) is next in TODO.md.

## MEM1T1R's first real layout extraction (ADR 0011)

Asked to give `MEM1T1R` the same kind of real, layout-detected ->
simulation-subcircuit path `MEM` already has (two proven examples:
`mem_layout_to_simulation`, `mem_layout_schematic_lvs`). Went through
three real designs before landing on the right one -- same
verify-before-committing discipline as everything else this session.

**First attempt: native device recognition.** Reasoned that giving
`MEM1T1R`'s placeholder layout a real `M1`/`M2` overlap (like `MEM`'s
own ADR-0008 fix) plus a `MEMVIA` short as a distinguishing feature,
then a `device subcircuit MEM1T1R MEMVIA M2 M1` rule, would make it a
native 3-terminal device. Had no local Magic device-syntax
documentation to check (man pages stripped from the container image;
found the real `ext(5)` source at
`/foss/tools/magic/share/man/man5/ext.5` but it documents the `.ext`
*output* format, not the tech-file `device` statement). Found real
usage examples instead: the container bundles full SKY130 and IHP
SG13G2 PDK tech files (`/foss/pdks/.../  *.tech`) with hundreds of real
`device msubcircuit`/`subcircuit`/`csubcircuit` lines -- grepped those
for the general N-terminal `subcircuit` class pattern rather than
guessing. Tested `device subcircuit MEM1T1R MEMVIA M2 M1` directly
against a real Magic 8.3 build with a scratch layout: it worked,
extracting `X1 WL BL SL MEM1T1R` with the exact right port order. But
the same test also extracted a spurious `X0 BL SL MEM` from the
*same* geometry -- the plain `MEM` rule matched the identical `M1`/
`M2` overlap independently, since Magic evaluates every `device` rule
against a region with no precedence/exclusion mechanism between them
(confirmed by testing, including trying the rules in reversed file
order -- no difference). Same geometry, double-counted as two
different devices. Rejected.

**The reframe.** Mid-investigation, redirected by two things worth
remembering for next time: (1) the layout is explicitly a *predefined,
generic placeholder* -- "it can even be empty, to be changed in
production" -- so investing further in making its exact geometry
natively self-identifying was the wrong kind of effort; (2) the
Cadence comparison -- "you place a cell in the layout, and it's
recognized as such" -- pointed at the mechanism that was already
sitting in `rules_db/devices.yaml` unimplemented the whole time:
`extraction_type: hierarchical`, `composed_of: [MEM]`. Not a
geometry-recognition problem at all -- a cell-instancing one.

**What actually worked, verified against real Magic:** built
`cells/MEM1T1R/layout/mem1t1r.mag` to instantiate `cells/MEM/layout/
mem.mag` as a Magic sub-cell (`getcell mem` in a throwaway Tcl probe,
to get the real `use mem ...` block syntax right rather than
hand-guessing it) and wired `BL`/`SL` to the instance's `TE`/`BE` pins
with plain top-level `M1`/`M2` geometry. Magic's ordinary hierarchical
`extract all` -- no `device` rule at all -- produces exactly:
```
.subckt mem TE BE
X0 TE BE MEM
.ends
.subckt mem1t1r WL BL SL
Xmem_0 BL SL mem
.ends
```
`WL` survives as a real port even with zero internal connections. No
collision, because `MEM1T1R`'s own top-level geometry never repeats a
bare `M1`/`M2` overlap outside the instantiated sub-cell's own
coordinate space.

**Honest scope decision on LVS.** The real `cells/MEM1T1R/spice/
mem1t1r.spice` subcircuit has an actual `SSEL` switch device between
`BL` and `MEM`'s node, gated by `WL` -- a topology this placeholder
layout cannot represent (no selector-transistor layer exists in this
six-layer virtual process at all, confirmed against
`rules_db/layers.yaml`: `M1`, `MEMOX`, `M2`, `MEMVIA`, `PIN`, `TEXT`,
nothing poly/diffusion/well-shaped). Comparing against that real
subcircuit would be an honest, expected LVS *mismatch*, not a bug.
Rather than force a fake pass (e.g. `ignore class` hiding a whole
device) or document a predictable failure, scoped the check narrower
and stated that narrowness plainly everywhere it's written down: both
LVS sides in `examples/mem1t1r_layout_to_lvs/` are built from the
*same* structural definition (one `MEM` instance wired to `BL`/`SL`,
`WL` unconnected), verifying layout hierarchy/wiring correctness, not
full electrical equivalence. Real, passing Netgen 1.5.323 run:
"Circuits match uniquely," with Netgen's own "1 disconnected pin" note
on `WL` left visible in the captured result rather than suppressed.
`lvs/setup.tcl` needed no `equate`/`property` customization -- not
because the hard case is solved, but because this check was
deliberately built to not need it; that harder case (a genuinely
selector-aware LVS) remains open, now documented as such.

Wrote [ADR 0011](docs/ADR/0011-hierarchical-device-extraction.md)
covering all of this, since it establishes -- for the first time with
real verification -- a second, structurally different extraction
pattern alongside `MEM`'s native-device-rule one from ADR 0005/0006.
`MEMSER`/`MEMPAR`/`MEMANTI`/`MEMXBAR` are declared the same
`composed_of` way in `rules_db/devices.yaml` but their layouts haven't
been updated to actually implement it yet -- next in TODO.md, and
explicitly *not* the overlap-fix-plus-native-rule treatment `MEM`
itself got.

## Extending the hierarchical pattern: MEMPAR/MEMXBAR done, MEMSER/MEMANTI genuinely blocked

Asked to extend `MEMSER`/`MEMPAR`/`MEMANTI`/`MEMXBAR` the same way as
`MEM1T1R`. Worked out which of the four are safe before building
anything: `MEMPAR` (parallel: both instances' `TE` tied together,
both `BE` tied together -- same-layer ties only) and `MEMXBAR`
(aggregate bus: same shape, renamed pins) never need to bridge `M1`
and `M2` at the top level. `MEMSER` (series chain) and `MEMANTI`
(antiparallel -- `cells/MEMANTI/spice/memanti.spice`'s real
`XPOS TE BE MEM` / `XNEG BE TE MEM` needs the external `TE` net to
reach both `inst_pos.TE` *and* `inst_neg.BE`) both genuinely require
connecting one instance's `BE` (`M1`) to a different instance's `TE`
(`M2`) -- unavoidable given `MEM`'s own fixed pin-to-layer assignment,
confirmed by working through the topology by hand before touching
Magic.

Built and verified `MEMPAR` and `MEMXBAR` first (both unblocked):
same wiring pattern as `MEM1T1R`'s `SL`/`BL` (one `M1`-only rail
touching both `BE` pins, one `M2`-only rail touching both `TE`/bus
pins, extended to external pin boxes), two `MEM` sub-cell instances
each. Real Magic extraction confirms both instances land on the same
shared net on each side (`Xinst_a TE inst_b/BE mem` / `Xinst_b TE
inst_b/BE mem` for `MEMPAR` -- both share net `TE`, both share net
`inst_b/BE`); real Netgen LVS: "Circuits match uniquely" for both.
`examples/mempar_layout_to_lvs/` and `examples/memxbar_layout_to_lvs/`
capture it, matching `examples/mem1t1r_layout_to_lvs/`'s shape.
`MEMXBAR`'s version is explicitly scoped to two instances, not a real
`Rows=8`/`Columns=8` array -- matches its own SPICE view's aggregate-
bus fidelity; a real array needs a generated (Tcl-scripted) layout, not
hand-authored geometry, and is real future work. Checked
`libs.tech/klayout/pymacros/openmempdk_pcells.py` first
(referenced from `MEMSER`'s own spice comment) in case a crossbar
generator already existed to reuse -- it does have a `create_crossbar()`,
but it's KLayout *GDS-geometry-only*, explicitly documented as
producing no connectivity data at all ("Connectivity annotation is a
TODO"), so it doesn't shortcut Magic's extraction-side problem; noted
this clearly in the new files so nobody mistakes it for a shortcut
later.

**`MEMSER`/`MEMANTI` hit a real, verified blocker**, not just
"not done yet." Tried to build the `M1`<->`M2` via bridge two
different ways, both against the real committed `openmempdk.tech`
(not a contaminated scratch copy -- caught and corrected one probe
that was accidentally still using an old scratch tech file with the
already-rejected `MEM1T1R` device rule left in it, which gave a
false-positive collision reading before the mistake was caught):

1. Hand-authored `.mag` file sections: `<< M1 >>`/`<< M2 >>`/
   `<< MEMVIA >>` rects, all coincident at one small location, loaded
   fresh. Real Magic `.ext` output showed `merge "inst_a/BE"
   "m1plane_n16_10#" 0` and `merge "inst_b/TE" "m2plane_n16_10#" 0` --
   each instance's pin correctly joined its OWN plane's node, but the
   `M1`-plane node and `M2`-plane node never merged with each other.
2. Real Magic `paint M1`/`paint M2`/`paint MEMVIA` commands (in case
   file-load bypasses some paint-time contact-derivation step
   interactive painting triggers) -- identical result, still two
   separate, unmerged nodes.
3. Painting the *derived* contact type directly
   (`<< MEMVIA_CONTACT >>`, the type `contact MEMVIA_CONTACT M1
   MEMVIA M2` declares) instead of raw `MEMVIA` -- worse: no merge
   records at all this time, and the instances lost even their
   individual pin promotion.

Traced the likely cause to `openmempdk.tech`'s `connect` section being
completely empty (`connect\nend`) -- checked SKY130's and IHP SG13G2's
real, bundled tech files (same IIC-OSIC-TOOLS container) for
comparison, and both have substantial `connect` sections explicitly
pairing layer/contact type lists, which this file has never had. But
Magic also warns "Missing planeorder for plane(s): m1plane,
memoxplane, m2plane, memviaplane, annotation" on *every* extraction
run against this tech file, unrelated to any of today's changes, so an
incomplete `planeorder` in the `styles` section is an equally
plausible independent or contributing cause. Did not chase this
further today -- diagnosing it this far already took real effort, and
fixing the shared technology file's core connectivity graph correctly
(and reverifying `MEM`'s and `MEM1T1R`'s existing passing examples
still pass afterward) is its own real task, not a quick addition to
"extend four devices." Documented in
[ADR 0011](docs/ADR/0011-hierarchical-device-extraction.md)'s amended
Future Work and TODO.md rather than guessed at further.

## The real architectural gap: linking predefined files in, not just authoring from scratch

After the MEMSER/MEMANTI blocker, stepped back per direct feedback:
the recurring theme all session (no transistor layers, the via/connect
gap, MEMXBAR's aggregate-only fidelity) is symptoms of one thing --
the wizard/`rules_db/` pipeline is real and extensible for *defining*
content (proven repeatedly: layers, design rules, extraction params,
devices, device models are all separate, addable rule domains), but
it's **one-way and outbound only** for *linking in* predefined
content. Confirmed concretely: `scripts/pdk_wizard/exporters.py`
writes real data *into* `docs/foundry_handoff_template/*.csv` (a
package meant to hand a foundry), but nothing reads a filled-in
package back in -- there is no importer at all.

Clarified further what "linking in a layout already drawn" actually
means in practice: checked whether the wizard even mediates
`layout/*.mag` (or `spice/`, `veriloga/`, `verilog/`, `liberty/`) at
all -- it doesn't; there's no `layout_view.py` or equivalent in
`scripts/pdk_wizard/gui/`. Those views are already free-standing files
the wizard never touches, so mechanically, dropping in an externally-
produced, tool-readable file already works today, no wizard gate
involved. The real gap isn't "can a file be linked in" -- it's
**nothing currently verifies a dropped-in file is actually coherent**
with its sibling views (right port names, right order) or correctly
recognized by extraction, once it's there. Exactly the class of bug
[ADR 0008](docs/ADR/0008-eda-toolchain-coherence-audit.md) found by
hand (finding 3: symbol pin order vs. `.subckt` order; finding 4:
`P`-line symbols netlisting with zero real pins) and fixed once, with
nothing to stop it from silently regressing or recurring the next time
someone (or something) drops a new file into these paths.

## Built the general coherence checker (scripts/check_cell_coherence.py)

Two tiers: static parsing (compares port names across `layout/*.mag`,
`symbol/*.sym`, `spice/*.spice`, `veriloga/*.va`, `verilog/*.v`; port
*order* too, wherever the file format makes it meaningful -- not
`layout`, which has no canonical port order) -- and real-tool
(actually netlists the symbol with `xschem -q -n -s -x`, actually
extracts the layout with `magic`; both skip cleanly, not fail, when
the tool isn't on `PATH`, matching `eda_tools.py`'s own discipline).

Caught a real bug in itself while building it, same "verify, don't
assume" pattern as everything else this session: the first version's
order-comparison always used `layout` as the reference view for
*every* comparison -- but `layout`'s ports are a set (no canonical
order), so `reference.ordered and view.ordered` was false whenever the
reference was `layout`, meaning real order mismatches between
`symbol`/`spice`/`veriloga`/`verilog` were *silently never checked at
all*. Caught this by deliberately breaking a copy of `MEM`'s own
symbol (swapping `TE`/`BE`'s declared order) and confirming the
checker actually flagged it -- it didn't, on the first version. Fixed
by splitting into two passes: name-set comparison (all views,
including `layout`) and order comparison (only among the views where
order is meaningful, with one of *those* as the reference).

Also found, while writing the parser, a real (if minor) inconsistency
already sitting in the repo: `cells/MEMANTI/layout/memanti.mag` has a
third label, `ANTI`, on the `TEXT` layer -- a decorative polarity
marker, not a real electrical pin. A naive parser would have flagged
it as a spurious extra port; fixed by restricting "electrical pin"
parsing to `M1`/`M2`/`MEMVIA` labels specifically, treating `TEXT`
(and any other non-conductor layer) as annotation, not a port claim.

Validated the real-tool tier carefully before trusting it: my first
attempt at auto-generating a throwaway xschem test schematic
(instantiate the symbol, wire net labels to its pins) used guessed
coordinates and the wrong label-component name (`lab_pin.sym`, which
doesn't exist -- the real one, confirmed from
`examples/mem_layout_schematic_lvs/schematic/mem_test.sch`, is
`lab_generic.sym`). Fixed by actually parsing each pin's `B`-box
center from the symbol file and placing the label component exactly
there (symbol instantiated at the origin, unrotated, so the box center
*is* the pin's absolute schematic position) -- verified this
reproduces the known-good reference's exact netlist
(`X1 TE BE mem ...`) before relying on it for any other device.

Then validated end-to-end against two synthetic broken cases before
trusting the checker on the real repo: a symbol with swapped pin order
(caught by the static tier), and a hand-built reconstruction of ADR
0008 finding 4's exact bug (a symbol using `P` lines instead of real
`B`-box pins) -- caught by *both* tiers independently: the static
parser sees 0 declared pins (its regex only recognizes real `B 5`
lines, the same restriction that makes it correct in the first place),
and the real xschem run confirms zero pins by producing no `X1`
instantiation line at all. Real repo, both tiers, all six devices: 0
errors -- confirms ADR 0008's fixes hold and nothing has regressed
since.

Added `scripts/pdk_wizard/tests/test_check_cell_coherence.py` (12
tests: parser unit tests plus `check_static`'s comparison logic
against a synthetic device tree, isolated from the real `cells/` via
`unittest.mock.patch` on `CELLS_DIR`/`REPO_ROOT`), following
`test_eda_tools.py`'s existing precedent for testing a sibling
standalone script from inside the wizard's test suite.

## By Element becomes the wizard's main starting point (ADR 0012)

Asked for a "sub-wizard" to add a new element (native-vs-hierarchical
first), New/Remove buttons on the By Element tab, and a way to
edit/link/include every view from external files -- "make the By
Element view the main starting point." This is the direct follow-up to
the earlier architectural question this session: is the wizard
extensible enough to *define* everything, or at least *link in*
predefined files? Confirmed then that `exporters.py` is outbound-only
(writes to `docs/foundry_handoff_template/`, reads nothing back) and
that `layout`/`spice`/`veriloga`/`verilog`/`liberty` have no wizard tab
at all. This request is the concrete fix for both halves.

Checked the existing architecture before writing anything:
`DevicesView._new_device()`/`_delete_device()` already exist, but only
touch the bare `rules_db/devices.yaml` entry -- no `cells/<device>/`
directory gets created or removed, so "New Device" there has always
left a dangling rule with no cell structure behind it. `ElementView`
itself was, by its own docstring, "a read-only aggregation/navigation
layer only," with cards for `Device`/`Symbol`/`Extracted`/model
binding/design+PEX rules -- nothing at all for
`spice`/`veriloga`/`verilog`/`liberty`/`tests`.

Built three new modules, kept separate the way this wizard always
keeps logic outside `gui/`:

- `element_scaffold.py` (GUI-free): `scaffold_device_directories`
  creates `cells/<device_id>/<view>/` for every view a device should
  have (`extracted/` only for native devices, per
  [ADR 0011](docs/ADR/0011-hierarchical-device-extraction.md)), each
  with a short README -- deliberately **only** structure, never a
  fabricated placeholder `.spice`/`.sym`/etc, matching CLAUDE.md's
  "never fabricate plausible-looking but unverified content" for
  scaffolding exactly as much as for hand-authored content.
  `remove_device_directory` deletes the whole tree.
- `gui/new_element_wizard.py`: a two-step modal -- native or
  hierarchical first, then the matching form (mirroring
  `DevicesView`'s own field split) -- that appends the `Device` record
  and calls the scaffolder.
- `gui/file_view_dialog.py`: `edit_file_dialog` (a direct text editor,
  generalizing `ExtractedView`'s pane into a standalone modal so five
  near-identical view types don't need five near-identical tabs) and
  `load_file_into` (browse for an existing, tool-readable file and
  copy it to the correct point in a device's structure, confirming
  overwrites) -- this is the actual "link predefined files in"
  mechanism the earlier architectural question was asking about.

Expanded `ElementView`'s cards to cover every view (Layout, Symbol,
the five freestanding ones, Tests as a per-file list), added New/Remove
buttons, and moved By Element to the first tab in `gui/app.py`.
Remove is deliberately two independent confirmations -- one for the
`rules_db/devices.yaml` entry, a separate one (only asked if the
directory exists) for actually deleting `cells/<device_id>/` -- since
only the second is unrecoverable via `File > Reload from disk`.

**Real bug caught while writing the integration tests, same
verify-before-trusting discipline as the rest of this session.**
`_find_toplevel` (a test helper searching for the just-opened
`NewElementWizard`) originally only checked `root.winfo_children()` --
wrong: a `Toplevel`'s Tcl pathname nests under whatever widget was
passed as its `master` (confirmed directly:
`.!frame.!newelementwizard`, not a direct child of the root's own
pathname), so it's a real top-level *window* but not a `winfo_children()`
child of `root` unless `root` itself was the master. Fixed with a
proper recursive search. Separately, the *first* version of the
duplicate-device-id-rejection test genuinely failed (before the
recursion fix, `_find_toplevel` raised immediately) and, because that
test's cleanup (`wiz.destroy()`) sat at the end of the test body
instead of an `addCleanup`, a failing assertion in that specific test
would skip it entirely -- worth fixing on principle even though the
recursion fix was the actual root cause here, since a future failing
assertion in a similar test could otherwise leave a modal dialog's
`grab_set()` dangling into the next test. Fixed with
`self.addCleanup(...)` right after opening the dialog, guaranteeing
cleanup regardless of how the test body ends.

Also spent real wall-clock time chasing a *non-bug*: this machine
constructs a full 13-tab `WizardApp` in ~24 seconds under whatever
background load is currently on it (confirmed by timing it directly),
so a `timeout 20`/`30`/`60` around a test that builds several of them
looks exactly like a hang until you actually measure it. Killed a
genuinely-still-running background test run on this false alarm before
catching it -- lesson for next time: measure one real construction's
wall-clock cost on this machine before concluding "hung" from a
short timeout, the same discipline already applied to real EDA tool
invocations all session, just forgotten momentarily for the wizard's
own test suite.

Wrote [ADR 0012](docs/ADR/0012-by-element-as-device-lifecycle-and-file-linking-hub.md)
covering all of this -- both halves (device lifecycle, file linking)
and why they're the same underlying gap seen from two directions.

## Predefined cells and LEF abstracts (ADR 0013)

Told directly that what was just built "doesn't allow for... predefined
cells that include a black box in the layout, but full models for
simulation (including, obviously, symbol...)" -- a real industrial
pattern the per-file linking mechanism didn't capture. Asked two
clarifying questions before building anything (given the ADR 0012 cycle
minutes earlier already involved one guess-then-correct round): is the
"black box" a real LEF abstract specifically, or just a sparse
`layout/*.mag`? Answer: a real LEF abstract. Should bringing one in be
bulk (several files at once) or per-view? Answer: "both" -- keep the
existing per-view linking, add a bulk action too.

**Tried automatic LEF generation first**, following the same
verify-before-designing discipline as everything else this session.
Real Magic `lef write` on `cells/MEM/layout/mem.mag` produced a
pin-less `MACRO` block. Found the real `port make` idiom by grepping
the bundled SKY130/IHP SG13G2 tech files for their own usage (
`select area label` -- not bare `select area`, the wrong first guess --
then plain `port make`) rather than guessing from `help port`'s
terse output, which describes electrical-sounding subcommands but
none of the geometric `north`/`south`/`east`/`west` direction words
the command actually wants. Confirmed via `port exists`/`port name`
that the ports genuinely exist in Magic's session state -- and `lef
write` *still* emitted no `PIN` records. Traced it to a missing `lef`
tech-file section (present in both reference tech files, absent from
`openmempdk.tech`); added one modeled directly on the real examples.

**Real Magic 8.3.678 segfaulted at `tech load` time.** Reproducible,
bisected down to a single `routing M1 M1` line (an *empty* `lef ...
end` section loads fine -- the crash is in parsing any content line).
Immediately reverted the change from both the local file and the
container's copy of it before doing anything else, since this left
the real, committed tech file in a crash-inducing state --
re-confirmed clean (`tech load` succeeds) before continuing. Did not
chase the root cause further: a real, reproducible crash is treated
the same as ADR 0011's `M1`<->`M2` via gap -- stop, document precisely,
route around it, don't keep debugging blind against a tool that's
actively crashing.

**Routing around it turned out to be the right design anyway.** Tested
whether a *hand-authored* LEF file (real `MACRO`/`PIN`/`PORT`/`LAYER`/
`RECT` syntax, no `lef write` involved) still worked: `lef read` on a
hand-crafted file succeeded cleanly against the *original, unmodified*
tech file (reading needs no `lef` section at all), with the resulting
cell's bounding box exactly matching the hand-written pin geometry.
This settled the design: `lef/*.lef` is real, hand-authored (or
linked-in) text from the start -- the same principle ADR 0004/0005
already established for compact models, now with a concrete, verified
reason for LEF specifically, not just consistency with the pattern.

Built: `lef` added to `element_scaffold.py`'s view list (8th common
view); `element_view.py` gained a LEF card (Edit -- pre-filled with a
minimal real, `lef read`-verified bare-MACRO stub -- and Load-from-
file, same as the other freestanding views); `check_cell_coherence.py`
gained `parse_lef_pins` (name-set comparison, matching how `layout` is
already compared -- LEF has no port-order calling convention) plus a
real-tool `check_lef_load` (`lef read`, deliberately never `lef
write`, verified against the real segfault-avoiding path); a bare
LEF stub with zero `PIN` blocks is explicitly not an error (same "no
opinion yet" treatment as an empty layout). `new_element_wizard.py`
gained an optional Step 3 after creation: `lef`/`layout`/`symbol`/
`spice`/`veriloga` browse-and-link-immediately rows (not `verilog`/
`liberty`/`tests`/`extracted` -- a real predefined-cell package
wouldn't typically include those, and they stay on their own By
Element cards regardless), "Finish" completing creation regardless of
how many rows were used.

Wrote [ADR 0013](docs/ADR/0013-predefined-cells-and-lef-abstracts.md)
covering the view-set extension, the exact segfault repro, and the
bulk-import design.

## Explicitly not done yet (see ADR 0002 Future Work + roadmap.md)

- Done: `scripts/pdk_wizard/tests/` (stdlib `unittest`, `python3 -m
  unittest discover -s scripts/pdk_wizard/tests -t scripts -v`) replaces
  the old ad hoc headless-Tk verification scripts with a real, isolated
  suite — 112 tests covering models/schema/symbol_format/project_io/
  exporters/completeness, plus headless GUI regression tests for three
  bugs already caught once by hand (rule-ID auto-naming getting "stuck"
  after the first fill, By Element's cross-tab jump racing
  `<<NotebookTabChanged>>`'s queuing, and `symbol_format.render()` not
  preserving MEM1T1R's body-after-pins source ordering — found *by*
  writing this suite, not before it). Nothing in it writes to the real
  `rules_db/`/`cells/`/`models/`; see `scripts/pdk_wizard/tests/README.md`'s
  "Isolation discipline" section for how. `-t scripts` matters: plain
  `unittest discover -s scripts/pdk_wizard/tests` fails to import
  (`attempted relative import with no known parent package`) because it
  doesn't walk up the `__init__.py` chain to find `scripts/` as the
  package root on its own.
- No CI check that generated files actually match what `rules_db/`
  would currently produce.
- All layer/design-rule/extraction-parameter values are still
  `status: placeholder` — filling them with justified data is the next
  real content phase (roadmap Phase 2/3), separate from the tooling
  built this session.

## Tutorial walkthrough (added this session)

`tutorial/walkthrough.tex` is a full, real, step-by-step PDK Wizard
walkthrough: blank project -> six real layers -> a native `MEM` element
(symbol drawn through the Symbol tab, real layout/LEF/SPICE/Verilog-A
linked in from this repository's own files, a real compact-model binding,
a real `ngspice` simulation) -> a hierarchical `MEMPAR` element (real
Magic-verified layout, real Netgen LVS -- "Circuits match uniquely" --
and a real simulation showing its N=2 parallel conductance doubling).
Every screenshot is a real `xwd` capture of the real, unmodified wizard
GUI driven programmatically (same technique `test_gui.py` already uses);
every log and plot is real tool output. The original ask was an
*antiparallel* hierarchical example (`MEMANTI`), but that's still
genuinely blocked (see CURRENT STATE's `MEMSER`/`MEMANTI` paragraph
above) -- the walkthrough uses `MEMPAR` instead and says so explicitly in
its own Introduction, rather than fabricating a working `MEMANTI` example.
See `tutorial/README.md` for how to regenerate every figure. One real,
permanent addition to the repository came out of building it:
`cells/MEM/lef/mem.lef` didn't exist before (only its scaffolded,
contentless directory did) -- it's now a real, hand-authored LEF abstract,
`lef read`-verified the same way ADR 0013 verifies every LEF here.

Also found this session: the earlier "Tkinter ships with CPython; no
display forwarding tricks needed" note below does not hold on every
machine -- a remote/headless session with no `$DISPLAY` at all fails
`tk.Tk()` outright (`_tkinter.TclError: no display name`). The
IIC-OSIC-TOOLS container's own Xvnc (`DISPLAY=:1`, already running for
VNC/GUI access) is a reliable fallback display for exactly this case; the
141 (now 185, see `CLAUDE.md`) headless GUI tests construct `tk.Tk()`
directly and need a real display from *somewhere*, container or host.

## Toolchain "Launch..." button

Added a real, tool-specific "Launch..." button to the Toolchain tab, on
top of the existing check/install machinery. New
`eda_tools.LaunchGuidance` dataclass + `resolve_launch()` builds the
real argv/cwd/startup-script for a found tool: Magic gets a temp `.tcl`
startup script doing a real `tech load <repo>/libs.tech/
magic/openmempdk.tech -override`; KLayout gets `-l <repo>/libs.tech/
openmempdk/klayout/openmempdk.lyp`; xschem just gets `cwd=<repo root>`
(no repo-wide symbol library path exists to preconfigure); every other
tool falls back to a bare-binary launch. `tools_view.py`'s button shows
the exact resolved command in a confirmation dialog before
`subprocess.Popen`-ing it — same explicit-confirmation discipline as
"Install now." Also a CLI form: `python3 scripts/eda_tools.py launch
<tool_id>`. Found and fixed a real bug in `exporters.drc_deck()` while
documenting DRC (below): its generated `report(...)` call only ever
took one argument, which a real KLayout 0.30 batch run silently turns
into "no `.lyrdb` written, no error, exit 0" for every genuine
violation — now always passes a real output path. See
`docs/eda-toolchain.md`'s "Launching" section and
`scripts/pdk_wizard/tests/test_eda_tools.py`'s `LaunchResolutionTests`.

## Tutorial DRC section, with a real caught-and-fixed violation

Added `tutorial/walkthrough.tex`'s Section 4 ("Adding a design rule,
and catching a real DRC violation"): drives the Design Rules tab to add
a real M1-minimum-width rule (0.5um), then deliberately builds a test
layout that violates it (`tutorial/drc/build_test_layouts.py`, a real
KLayout `pya` script — Magic GDS export doesn't work in this tech, so
the test shapes are built directly in KLayout instead) at 0.2um,
captures the real `.lyrdb` violation KLayout's batch DRC engine emits,
fixes the shape to 0.6um, and re-runs clean. Everything in this section
is a real, captured tool output, including the `exporters.py` bug found
along the way (previous section) — the intentional "mistake" is the
too-narrow test shape, not a fabricated tool result.

## Beamer slide deck (tutorial/slides.tex)

Same content as `walkthrough.tex`, reusing every real figure, no new
fabricated content — a straight Beamer (`aspectratio=169`, Madrid theme)
restructuring into ~33 frames. One real LaTeX gotcha: a
`\slidefig{X}{Y}` convenience macro wrapping `\includegraphics` broke on
underscored filenames, because `\includegraphics`'s special
underscore-catcode handling only works the first time the token is
read under adjusted catcodes — routing it through a macro parameter
tokenizes it first under normal (error-causing) catcode. Fixed by
expanding every `\slidefig` call into a plain, direct
`\includegraphics{figures/X.png}` frame instead of macro-izing it.

## Real dx/dt dynamics for MEM's compact model

`models/mem.spice` and `cells/MEM/veriloga/mem.va` previously
implemented `InitialState` as a static, no-dynamics linear resistor
selected once at instantiation. Replaced with real state-evolution
dynamics — a linear threshold-switching model with a Joglekar window
function `w(x)=4x(1-x)` (the same shape used by widely-cited memristor
SPICE macromodels: Biolek et al. 2009's HP TiO2 model, the TEAM/VTEAM
family; not a fit to any specific device, chosen because it matches the
model's pre-existing, previously-unused `Ton`/`Toff` parameters as
literal switching-time constants):

```
dx/dt = +w(x)/Ton   if V(TE,BE) > Vset
      = -w(x)/Toff  if V(TE,BE) < Vreset
      = 0           otherwise (nonvolatile hold)
```

SPICE view: a real capacitor-integrator trick (`Cx xstate 0 1
IC={x0}`, `Gx 0 xstate VALUE={dxdt(...)}` — node order `0, xstate`
matters, verified empirically that the reverse order integrates with
the wrong sign in this ngspice build) plus a large leak resistor for
numerical stability. Verilog-A view: `x = idt(dxdt, InitialState)`,
Verilog-A's real, standard time-integration operator — cleaner, no leak
resistor needed. Verified end-to-end: a sinusoidal transient through
the real, public `MEM` subcircuit produces a genuine pinched hysteresis
loop (real ngspice, not a synthetic curve); `mem.va` compiles clean
with real OpenVAF, and `osdi <file>` genuinely loads and registers it
in a real ngspice 46 build (`devhelp MEM` lists every real parameter) —
but the actual runtime *instantiation* syntax (tried `X`-, `Y`-, and
`A`-prefix forms, each a distinct real ngspice error) was not found
despite real effort; documented as an honest open gap rather than
guessed at, in `mem.va`'s header, `TODO.md`, `CLAUDE.md`, and the
tutorial's Conclusion.

**Real ripple effect, found by actually re-running things, not by
inspection**: once `MEM` has real dynamics, a bare `.op`/`.dc` no
longer reads `InitialState` back — verified the state collapses to
`x=0` at every swept/operating point, because a static solve treats
the state capacitor as open/settled, and in the dead zone `dxdt=0`
regardless of `x`, so the only self-consistent DC solution is through
the leak resistor alone. Fixed everywhere this was hit, each
re-verified against real ngspice:
`examples/mem_layout_to_simulation/run.sh` and
`examples/mem_layout_schematic_lvs/run.sh` (both switched from
`VTE=1.0V` + `.op` to `VTE=0.5V` (inside the dead zone) + `.tran 1n 10n
UIC`; new value `i(vte)=-9.90099e-07`, was `-1.98020e-06`);
`tutorial/sim/mempar_iv.spice` (switched its single-MEM `.dc` sweep to
a `PWL` ramp confined to the dead zone via `.tran ... UIC`, which
genuinely holds state frozen at `InitialState` throughout, reproducing
the exact original `0.990uA`/`1.980uA` numbers); `tutorial/sim/
mem_iv.spice` (rewritten from a two-point `.dc` sweep to a real
`.tran` sinusoidal drive, the actual hysteresis-loop proof). Also
caught and fixed a real plotting bug in `tutorial/sim/
plot_mempar_iv.py`: after switching to `.tran`, it still read column
`[:,0]` (now time) as the x-axis instead of `[:,1]` (the real swept
voltage) — caught by eye (the regenerated figure's x-axis read `1e-7`
instead of `-0.5` to `0.5`), fixed. `tutorial/walkthrough.tex`'s
Simulating MEM/MEMPAR sections and `slides.tex` rewritten to match; all
"no dynamics yet" language removed.

`CLAUDE.md` and `TODO.md` already carry the condensed version of all
four sections above (Launch/DRC/slides/dx-dt) — this section is the
fuller narrative. Full test suite (196 tests) reconfirmed passing after
all of it.

## Overleaf-GitHub sync: two real collisions this session, know the risk

Pushing this session's work to the standalone repo
(`https://github.com/rpicos-uib/OpenPDKCreator`, named `OpenMemPDK` at
the time) collided with Overleaf's
own git bridge sync **twice** — worth knowing if you edit `tutorial/*.tex`
in Overleaf and this repo from two places:

1. First: a rejected push revealed an Overleaf-sync merge commit on
   `origin/main`, byte-identical to an earlier local commit except with
   executable bits stripped off several `.sh`/`.py` files. Resolved
   with a clean `git merge` + `chmod +x` to restore them.
2. Second, more serious: another rejected push revealed the Overleaf
   sync had **deleted `tutorial/slides.tex` and `slides.pdf` outright**
   (306 lines) — the user's Overleaf project apparently doesn't track
   those files at all, so pushing from Overleaf treats their absence as
   an intentional deletion. Resolved by fast-forwarding the merge (it
   happened to be clean) then rsync-ing the real source tree back over
   the sync clone, which restored the deleted files and stripped
   executable bits, confirmed via `diff`/`ls -la` before committing and
   pushing again.

**Takeaway for next time**: if Overleaf's GitHub sync is still in use
for `tutorial/*.tex`, pull its latest history before pushing repo-side
changes, and double check `slides.tex`/`slides.pdf` survive any
Overleaf-originated sync — they are exactly the kind of file an
Overleaf project that doesn't reference them will silently drop.

## Corner and Monte Carlo simulation added to the tutorial (real xschem-driven, after two direct corrections)

Asked to update the MEMPAR section with new simulations and add a real
corner/Monte-Carlo section to `tutorial/walkthrough.tex` (and
`slides.tex`), with a 5% variation example, run step by step from the
Toolchain tab's own Launch button. New Section 13 ("Corner and Monte
Carlo simulation"), placed right after "Simulating MEMPAR". Built once,
then rebuilt from scratch twice more on direct feedback -- worth
recording the sequence since each correction changed the real
mechanism, not just wording:

**First pass** (superseded): hand-typed `.spice` decks for the corner
sweep, and a Python (`numpy`)-sampled, literal-valued generated netlist
for Monte Carlo. Flagged directly: *"you are using the parameters
directly into the subcircuit, not using the parameter cards defined by
the PDK"* -- true, Ron/Roff/etc. were restated as literals rather than
referencing `models/<corner>/mem.spice`'s own `.param`s.

**Second correction, sharper**: *"I expect spice to be run from
xschem, not directly"* -- i.e. no bare `ngspice -b` on a hand-typed
deck at all; the netlist must come from a real xschem schematic, the
way `examples/mem_layout_schematic_lvs/run.sh` already does for `MEM`
itself. Rebuilt both demos as real `tutorial/sim/schematic/*.sch` files
(hand-authored `.sch` text, a completely normal, real way xschem files
are version-controlled), each `MEM` instance carrying
`Ron=\{Ron\}`/`Roff=\{Roff\}`/etc. -- real expressions against the
real corner card's own `.param`s, satisfying the first correction too.
User then linked two real references mid-build:
`github.com/StefanSchippers/xschem_sky130` (the real upstream author's
own bundled sky130 examples, including real Monte Carlo schematics)
and `opencircuitdesign.com/open_pdks` / `fossi-foundation/open-pdks`
(how a real OpenPDK-format PDK is packaged -- background context, not
something this specific fix needed to restructure the repo for).

**Real findings from building it against real xschem/ngspice, several
non-obvious:**
1. xschem's own file format uses unescaped `{...}` as its property-
   block delimiter -- any literal `{`/`}` inside a property's *value*
   (including inside a `code_shown` block's embedded `.param` lines,
   not just the `Ron={Ron}`-style instance overrides) must be
   backslash-escaped (`\{`/`\}`), confirmed against real
   IIC-OSIC-TOOLS-bundled reference schematics using exactly this
   (`value=CACE\{vdd\}`). Missed on the `.param SigmaRonAbs = {...}`
   lines specifically -- the whole `code_shown` value silently fell
   back to its template default (`blabla`) instead of erroring.
2. A dynamic, sky130-style `corner.sym` (a `netlist_commands` symbol
   substituting `@corner` into `.include .../models/@corner/mem.spice`,
   directly modeled on the real
   `StefanSchippers/xschem_sky130/sky130_fd_pr/corner.sym`) was tried
   and hit a real, reproducible xschem limitation: `@corner`
   substitution silently truncates the rest of the format string
   whenever the token directly abuts non-whitespace text -- confirmed
   with three escaping variants (bare `@corner`, braced `@{corner}`,
   `tcleval(...)`-wrapped), all truncating identically. The real
   reference symbol only ever uses `@corner` immediately before a
   space (`... @corner )`). Not chased further -- three separate,
   literal per-corner schematics (`mem_corner_tt/ff/ss.sch`) is the
   real fallback, still using the real parameter cards, just not
   switchable from one shared file.
3. **A real, silent-failure bug found and fixed**: tying `BE` to
   ground via a `devices/gnd.sym` instance sharing the same physical
   net as a `lab_generic(lab=BE)` label does *not* alias into net
   `"0"` the way expected -- xschem emits `.GLOBAL BE` instead,
   leaving `BE` an isolated global net never actually driven. Real
   symptom: the simulation completed with zero errors, but every
   current came out at the $10^{-16}$A scale (pure solver noise around
   an undriven node) instead of the expected ~100uA. Fixed by giving
   `BE` (and `TE`, already this way) its own explicit real vsource
   (0V), never a shared `gnd.sym`.
4. **The real Monte Carlo idiom**, sourced directly from
   `StefanSchippers/xschem_sky130`'s own bundled
   `sky130_tests/sky130_mismatch.sch` /
   `montecarlo_mismatch_sim.sch` (not guessed at): `setseed <n>` once,
   an initial `reset` (so trial 0 already uses the seeded stream, not
   the default one -- confirmed: without this extra `reset`, trial 0
   differs run-to-run while trials 1+ don't), then
   `dowhile run<ntrials: tran ... uic; <collect>; reset`. Two
   alternative native mechanisms were tried and rejected first, for
   real, verified reasons: `.control`-level `let x = agauss(...)`
   fails outright in this build ("no function as agauss with that
   arity"); `alter`-based looping fails too (`alter` only resolves
   real device/model specs, and Ron/Roff here are subcircuit `PARAMS:`
   substituted into a behavioral G-source at parse time, not a live-
   alterable parameter -- confirmed, both `alter ronval=...` and
   `alter @xmem[ron]=...` errored). Also confirmed
   `.options seed=<n>` (netlist-level, tried before `setseed`) is
   *not* equivalent -- it reseeds to the identical state on every
   `reset`, giving 300 numerically identical "trials"; `setseed` (a
   `.control` runtime command) doesn't have this problem.
5. **A real, previously-undocumented `agauss()` formula finding**:
   `agauss(mean, deviation, num_sigma)`'s true standard deviation is
   `deviation/num_sigma`, not `deviation` itself -- verified directly
   by sampling a 300-point `agauss(10000, 1000, 3)` population and
   measuring its real empirical std ($\approx$ 333, matching 1000/3,
   not 1000). This means a genuine 5% relative sigma needs
   `SigmaRonAbs = {3*0.05*Ron}`, not `{0.05*Ron}` -- confirmed
   afterward against the real simulated population's own measured CV
   (5.17%, vs. 1.6% before the fix). **Also affected the existing,
   previously-committed `models/mc/mem.spice`**: its
   `agauss(10k, 1k, 3)` (comment: "SigmaRon=0.1", i.e. intended 10%)
   by this same formula actually delivered `std=1000/3` $\approx$
   3.33% relative, not 10%. Fixed too (small, isolated, same-day fix,
   not a separate future decision): deviations corrected to
   `agauss(10k, 3k, 3)`/`agauss(1Meg, 300k, 3)`
   (`num_sigma * SigmaRon * nominal`), re-verified with a real
   200-instance ngspice population giving empirical CV $\approx$9.23%,
   matching the intended 10% within finite-sample noise.

**Final, real, verified numbers** (five real xschem schematics:
`mem_corner_tt/ff/ss.sch`, `mem_mc_single.sch`, `mem_mc_pair.sch`, each
netlisted with real `xschem -q -n -s -x` and simulated with real
`ngspice -b` on the *unedited* generated netlist -- no manual
stripping needed once the `gnd.sym` bug above was fixed): corner
overlay unchanged in shape from the first pass (ff earliest/fastest,
ss latest/slowest); Monte Carlo, single MEM CV=5.170%, MEMPAR N=2
pairs CV=3.994%, matching the $1/\sqrt2$ i.i.d.-sum prediction (3.656%)
to within finite-sample noise at 150 pairs -- the real, quantitative
argument for why parallel/redundant devices reduce variability, not
just double conductance.

Both `walkthrough.tex` and `slides.tex` recompiled clean (no errors,
no undefined references) after the rebuild; `slides.tex`'s Agenda is
`\tableofcontents`, so it picked up the section automatically.
`tutorial/README.md`'s regeneration instructions were rewritten for
the real schematic-driven flow, and two pre-existing figure-number
mismatches in it (left over from an earlier renumbering pass, `24`/`25`
and `26`/`27` swapped against the real `figures/` directory) were
fixed along the way. The superseded Python-sampling generator
(`gen_mem_montecarlo.py`) and its hand-typed corner decks were deleted,
not left alongside the real replacement.

## Packaging `libs.ref/` as a real open_pdks-format PDK (ADR 0014)

Told directly: *"my goal is to have the wizard... introduce the data from
the technology... and then sav[e] th[at] using the openPDK format. I think
that we missed the last step."* Correct, and already documented as a real,
known gap before this session ever started: `libs.ref/README.md`/
`libs.ref/openmempdk_pr/README.md` already said "reserved for... future
tools and releases," and `docs/repository-structure.md` already labeled
`libs.ref/` "packaging placeholders" -- `libs.ref/openmempdk_pr/` held
nothing but those two READMEs. `scripts/pdk_wizard/exporters.py` only ever
reads `rules_db/*.yaml`; it never touches `cells/`/`models/`/`libs.ref/`.

Researched the real open_pdks format before designing anything (per direct
links to `fossi-foundation/open-pdks`'s own README and the real, published
`fossi-foundation/skywater-pdk-libs-sky130_fd_pr` repo): `libs.ref/
<family>_<tag>/{cdl,gds,lef,lib,mag,maglef,spice,verilog,xschem}/`, real
library-exchange filenames like `sky130_fd_pr__nfet_01v8__tt.corner.spice`.
Entered plan mode given the size (new file-naming convention, new export
mechanism -- ADR-gated per CLAUDE.md's own policy); did real Magic
verification *during planning*, before committing to a design, since
packaging necessarily means renaming files: confirmed a renamed `.mag`
still extracts correctly for a standalone device (Magic derives cell
identity from the file's own basename, but `openmempdk.tech`'s device rule
matches on geometry, not cell name), and confirmed hierarchical devices
need one real content rewrite (`cells/MEM1T1R/layout/mem1t1r.mag`'s literal
`use mem mem_0` line must become `use openmempdk_pr__mem mem_0` in the
packaged copy, or Magic can't resolve the sub-cell in a flat packaged
directory) -- verified end to end before the plan was even presented for
approval. User decisions: real regenerated copies (not symlinks, for
distribution robustness); package layout/symbol now too (not deferred,
since the Magic check above made it real rather than assumed); standalone
script first, wizard GUI wiring later.

**Built**: `docs/ADR/0014-open-pdks-format-packaging.md`;
`scripts/export_open_pdks.py` (discovers devices by scanning `cells/` for
a `spice/` subdir, same convention `check_cell_coherence.py`'s own
`all_device_ids()` already uses -- no rules_db dependency); a new
packaged-tree verification tier in `scripts/check_cell_coherence.py`
(re-runs the real Magic/xschem checks against `libs.ref/openmempdk_pr/`
instead of `cells/`).

**Three more real content-rewrite needs were found only by actually
running a full simulation purely against the packaged tree** -- not by
inspecting each file format in isolation, which is what the first draft of
ADR 0014's own Context claimed (wrong; left in the ADR as a record of the
mistake, corrected immediately below it, rather than silently rewritten
away):

1. Real xschem's `@symname` (confirmed by actually netlisting a packaged
   `.sym`) derives the instantiation name from the symbol *file's*
   basename -- `openmempdk_pr__mem`, not `mem`. Left unrewritten, the
   packaged `spice/openmempdk_pr__mem.spice` still said `.subckt MEM`, a
   real, silent mismatch. Fixed: `.subckt`/`.ends`/hierarchical
   `X...`-line references to a known device name are rewritten to the
   packaged name, mirroring the `.mag` fix.
2. `cells/MEM1T1R/spice/mem1t1r.spice` and
   `cells/MEMANTI/spice/memanti.spice` both really do
   `.include "../../MEM/spice/mem.spice"` -- meaningless once packaged
   into a flat directory. First real end-to-end sim attempt failed exactly
   here (`Could not find include file ../../MEM/spice/mem.spice`). Fixed:
   rewritten to the bare packaged filename.
3. **A real collision, found by inspecting the script's own first real
   output**: `models/mem.spice` and `cells/MEM/spice/mem.spice` both
   packaged to the same destination (`openmempdk_pr__mem.spice`) --
   `models/mem.spice` (the equations) was silently overwriting the real
   public wrapper. Fixed with a distinct `__model` middle token
   (`openmempdk_pr__mem__model.spice`); `export_all()` now raises
   immediately on any future destination-path collision rather than
   letting one silently clobber another.

**Real, full verification after all fixes**: `python3
scripts/check_cell_coherence.py` -- zero errors, all six devices, both the
existing source-tree tier and the new packaged-tree tier, real Magic and
real xschem. A real, hand-written end-to-end check beyond what the
coherence checker covers: simulating `openmempdk_pr__mem1t1r` and
`openmempdk_pr__memanti` with real `ngspice`, `.include`ing *only* files
under the packaged `libs.ref/openmempdk_pr/spice/` directory (no `cells/`
or `models/` reference at all) -- both gave real, correct, plausible
currents (`-4.99748e-10` A, `-1.98020e-06` A), confirming the packaged tree
is genuinely usable as a self-contained whole, not just a set of
individually-loadable files. Full wizard test suite (196 tests) still
passes, unaffected (both new scripts are standalone, no wizard changes).

Deliberately not done this pass (real, documented Future Work in ADR 0014
and TODO.md): wiring a wizard GUI action for this; `libs.doc/`/`libs.qa/`;
flattening `libs.tech/<tool>/` to a literal `libs.tech/<tool>/`
(a separate, breaking-path change); chaining a real Magic-extraction ->
ngspice-simulation example purely from the packaged tree (verified each
half separately, not yet chained); real `$PDK_ROOT`-style path
substitution (packaged includes are relocatable bare filenames, but
nothing resolves an actual environment variable yet).

## Wiring the "Package as open_pdks" wizard GUI action (ADR 0014 Future Work, closed out)

Asked directly to "wire the wizard GUI action next," picking up ADR
0014's own deferred Future Work item. Explored `gui/app.py` (tab wiring,
`File > Save`'s `exporters.export_all()` in-process call pattern) and
`gui/tools_view.py` (the full Toolchain tab: tree + detail pane +
Copy/Install/Launch, `_install_worker`/`_poll_install_queue`'s threaded-
subprocess pattern for long-running installs) before deciding the shape:
packaging is fast, deterministic, pure-Python file I/O with no external
tool involved -- closer in kind to `exporters.export_all()` (called
directly, synchronously, in-process during Save) than to Install/Launch
(which really do spawn an external process/tool and need the threaded
streaming-log treatment). Went with the simpler, more directly analogous
shape: a "Package as open_pdks..." toolbar button (not tied to any
specific tool's detection state, same footing as "Re-check all") plus an
"Also remove stale files" checkbox for `--clean`, calling
`export_open_pdks.export_all()`/`clean_stale()` directly, confirmation
dialog first (same "show exactly what will happen, then confirm" shape
Install/Launch already established), result shown in the status bar
(matching Save's own pattern) rather than a streamed log pane.

Added 4 real tests to `test_gui.py`'s `ToolsViewSafetyTests` (declining
does nothing; confirming calls `export_all()` and updates the status bar;
checking "Also remove stale files" also calls `clean_stale()`; a real
exception from `export_all()` shows a real error dialog rather than
crashing) -- mocking `export_open_pdks.export_all`/`clean_stale` directly
rather than trying to isolate the real filesystem paths, since those
tests exist specifically to verify the *button's* wiring, not
`export_open_pdks.py` itself (already real-tool-verified in ADR 0014).
200 tests total now (196 + 4), all passing.

**Real, live-driven verification beyond the mocked tests**: constructed
the actual `WizardApp` against this repository's own real files (not an
isolated temp copy), selected the real Toolchain tab, and called the
real button's handler (only the confirmation *dialog* itself mocked,
since a real `messagebox.askyesno` blocks headlessly) -- got back the
real status-bar message ("Packaged 58 file(s) into
libs.ref/openmempdk_pr/..."), and confirmed `git status` on `libs.ref/`
was clean afterward (the regenerated packaged content is byte-identical
to what ADR 0014 already committed) -- a real idempotence check, not
just "it ran without crashing."

## Chaining a real layout-to-simulation example purely from the packaged tree (ADR 0014's last Future Work item)

Asked to build the last real gap ADR 0014 left open: a full
layout-to-simulation example purely from `libs.ref/openmempdk_pr/`
(that ADR had verified Magic extraction and an ngspice simulation
*separately* against the packaged tree, never chained). Mirrored
`examples/mem_layout_to_simulation/`'s exact shape
(`run.sh`/`README.md`/`expected_result.md`) as the established
precedent, extracting `libs.ref/openmempdk_pr/mag/openmempdk_pr__mem.mag`
instead of `cells/MEM/layout/mem.mag`.

**A real gap surfaced immediately, verified before designing around
it, not assumed**: extracting the packaged `.mag` file with the real,
unchanged `libs.tech/magic/openmempdk.tech` still emits
`X0 TE BE MEM` (confirmed: the `device csubcircuit MEM M2 M1` rule
hardcodes the bare class name "MEM" regardless of which cell is
extracted -- a real, already-known finding from ADR 0014's own design
phase, re-confirmed here). But the packaged
`spice/openmempdk_pr__mem.spice` defines `.subckt openmempdk_pr__mem`,
not `.subckt MEM` (ADR 0014's own rewrite, needed so a packaged
`xschem/*.sym` netlists correctly). Combining the two directly and
simulating failed for real: `Error: unknown subckt: x0 te be mem`.
`libs.tech/`'s own flattening/renaming was explicitly
out-of-scope Future Work in ADR 0014 (a separate, breaking-path
change), so the fix here is a small, real, documented bridge subckt in
`run.sh` itself (`.subckt MEM ... X0 TE BE openmempdk_pr__mem ... .ends
MEM`), not a repository-wide rename. Verified working: with the
bridge, the packaged-tree simulation reproduces
`examples/mem_layout_to_simulation/expected_result.md`'s own value
exactly (`i(vte)=-9.90099e-07`) -- real, direct confirmation that the
packaged tree is electrically *equivalent* to its source, not just
structurally similar.

Built `examples/mem_packaged_layout_to_simulation/{run.sh,README.md,
expected_result.md}`, both the failure mode (`unknown subckt`) and the
working, bridged result captured as real, verbatim tool output in
`expected_result.md` -- the same "show the real mistake, then the real
fix" discipline this whole project has used throughout (DRC section,
`gnd.sym` pitfall, etc.), not just a clean final answer with the
detour omitted. Updated `examples/README.md`'s index (which also
hadn't mentioned `mem1t1r_layout_to_lvs/`, `mempar_layout_to_lvs/`, or
`memxbar_layout_to_lvs/` -- fixed that real staleness along the way).
ADR 0014's Future Work, `TODO.md`, and `CLAUDE.md` all updated to mark
this closed, with the new `libs.tech/` flattening item now the only
concrete blocker left for removing the bridge subckt.

## Flattening libs.tech/openmempdk/ to libs.tech/ (ADR 0015)

Tackled the concrete blocker the previous section left open: `libs.tech/`'s
own flattening/renaming, which ADR 0014 had explicitly scoped out as a
separate, breaking-path change. Confirmed the target shape against real,
fetched `fossi-foundation/open-pdks` source (not assumed): the real
`sky130/Makefile.in` defines `MAGICTOP = libs.tech/magic` -- a flat
directory, no PDK-name nesting -- and stages the real tech file as
`${MAGIC_STAGING_$*}/${SKY130$*}.tech` (e.g. `libs.tech/magic/sky130A.tech`):
the *directory* is flat, but the *file* keeps the PDK's own identifying
name. This repository's redundant `libs.tech/openmempdk/<tool>/` nesting
didn't match that -- the repo root already *is* the PDK variant, the way a
real installed `$PDK_ROOT/sky130A/` is, so nesting the PDK name again one
level into `libs.tech/` was wrong. Wrote `docs/ADR/0015-flatten-libs-tech.md`
(repository-structure changes are ADR-gated per `CLAUDE.md`'s own policy).

Before touching anything, ran a dedicated Explore survey plus manual
follow-up to build a full 47-file real-reference inventory, specifically
hunting for reference *shapes* a literal `grep -rl "libs\.tech/openmempdk"`
would miss -- and found two real, latent bugs this way:

1. **`libs.tech/openmempdk/netgen/openmempdk_setup.tcl`** computed its own
   repo root via `[file join $setup_dir .. .. ..]` -- three levels up. After
   flattening to `libs.tech/netgen/`, only two levels resolve to repo root.
   The string `libs.tech/openmempdk` doesn't appear anywhere in this line --
   it's a relative traversal, not a hardcoded path -- so a literal grep would
   never have caught it. Verified the correct level count directly with a
   real `realpath ../..` test from a scratch copy of the new layout before
   fixing.
2. **`libs.tech/openmempdk/magic/README.md`** linked to
   `../../../docs/ADR/0008-...md` (three levels); after flattening, two.
   Same invisible-to-grep shape.
3. **`scripts/check_cell_coherence.py`** builds the same tech-file path from
   split Python string-literal segments
   (`"libs.tech" / "openmempdk" / "magic" / "openmempdk.tech"`, 4 identical
   occurrences) -- also invisible to a literal-substring grep, found only by
   the Explore agent's deeper pass.

Moved all four tool directories (`git mv`, filenames unchanged --
`openmempdk.tech`, `openmempdk.magicrc`, `openmempdk.lyp`,
`openmempdk_layers.map`, `openmempdk.lyt`, `openmempdk_tech.lef`,
`openmempdk_setup.tcl`, plus the `klayout/pymacros/` subdirectory, per the
sky130A evidence above -- only the directory nesting was redundant, not the
filenames). Merged `libs.tech/openmempdk/README.md`'s content into
`libs.tech/README.md` and deleted the former. Fixed every real, functional
reference: `scripts/eda_tools.py` (Magic `LaunchGuidance.startup_script`,
KLayout `LaunchGuidance.argv`), `scripts/pdk_wizard/exporters.py`
(`LYP_PATH`/`LAYER_MAP_PATH`), `check_cell_coherence.py`'s split-literal
form, `test_eda_tools.py`'s two matching assertions, all 6
`examples/*/run.sh`, and the two `tutorial/sim/magic_view/*.tcl` files
(hardcoded container-absolute paths). Fixed the three real source-file
comments this touched (`cells/MEM1T1R/extracted/mem1t1r.tcl`,
`cells/MEMXBAR/extracted/memxbar.tcl`, `cells/MEMSER/spice/memser.spice`)
and re-ran `scripts/export_open_pdks.py` to propagate the fix into
`libs.ref/openmempdk_pr/` -- never hand-edited that tree directly, per ADR
0014's own discipline. Batch-fixed 27 prose-only files
(`.md`/`.tex`/`.json`, one caption string in
`tutorial/generate_screenshots.py`), deliberately excluding ADR 0015's own
Context section, which narrates the old path as history on purpose. Found
and fixed one more genuine, unrelated typo along the way (a `/magic/`
segment I myself had dropped in a previous turn while writing
`examples/mem_packaged_layout_to_simulation/expected_result.md`).

**Full real verification, all green, inside the IIC-OSIC-TOOLS
container:**

- All 6 `examples/*/run.sh` re-run for real, reproducing their already-
  documented `expected_result.md` values unchanged -- including 3 real
  Netgen LVS runs ("Circuits match uniquely"), the strongest test of the
  netgen relative-path fix specifically, and the 3 simulation examples all
  still landing on `i(vte) = -9.90099e-07`.
- `python3 scripts/check_cell_coherence.py` -- all 6 devices, both tiers
  (source `cells/` and packaged `libs.ref/`), zero errors.
- `python3 scripts/export_open_pdks.py` -- clean, 58 files, comment fixes
  confirmed propagated into the packaged copies.
- Full wizard test suite, 200 tests, `DISPLAY=:1` inside the container --
  all passing.
- A live `eda_tools.resolve_launch()` check for Magic and KLayout,
  confirming the resolved `argv`/startup-script content point at the new
  `libs.tech/magic/openmempdk.tech` / `libs.tech/klayout/openmempdk.lyp`
  paths, not the old nested ones.
- A final `grep -rln "libs\.tech/openmempdk"` sweep across the repo:
  zero hits outside `docs/ADR/0015-flatten-libs-tech.md`'s own deliberate
  historical narrative.

`TODO.md`'s flattening item checked off; `CLAUDE.md`'s CURRENT STATE and
`docs/repository-structure.md`'s `libs.tech/` row updated to match. The
bridge subckt in `examples/mem_packaged_layout_to_simulation/run.sh`
still applies -- it exists because of the extraction rule's
still-hardcoded bare `MEM` name (a filename/subckt-name mismatch, not a
path-depth one), a separate, narrower gap this ADR didn't touch; see ADR
0015's own Future Work.

## Extending the walkthrough: open_pdks packaging, the format itself, and a Python API reference

Asked to bring `tutorial/walkthrough.tex` (the closest thing this
repository has to a "manual") up to date and add a Python function
reference plus an open_pdks format explainer. Checked first: the
walkthrough's existing path references were already correct (they'd
picked up the ADR 0015 flattening via that ADR's own batch sed), but
its *content* predated ADR 0014 entirely -- no mention anywhere of
`libs.ref/openmempdk_pr/`, the "Package as open_pdks..." button, or
either ADR. Confirmed stale, not just possibly stale.

Added, keeping the document's own "nothing here is fabricated" discipline:
a new Toolchain subsection (`Package as open_pdks...`) with a real,
freshly captured screenshot (`figures/31_toolchain_open_pdks_button.png`)
and a real, captured `python3 scripts/export_open_pdks.py` output listing;
a new top-level "The open_pdks format" section (`libs.tech/`'s flat
per-tool layout, `libs.ref/`'s real open_pdks naming convention, the
three content rewrites packaging needs, and the verified electrical
equivalence between source and packaged trees); and a ~90-entry Python
function reference appendix covering every public function in the ten
core modules (`models.py`, `schema.py`, `project_io.py`, `exporters.py`,
`export_open_pdks.py`, `eda_tools.py`, `check_cell_coherence.py`,
`symbol_format.py`, `completeness.py`, `element_scaffold.py`) --
deliberately scoped to real, importable, public (no leading underscore)
code, not the Tkinter `gui/*.py` internals underneath each tab.
Cross-referenced from every relevant existing section (Design Rules ->
`schema.py`, symbol drawing -> `symbol_format.py`, Save -> `exporters.py`,
etc.), not just bolted on at the end.

Extending `generate_screenshots.py` for the new screenshot required real
care about a numbering collision: the script's own `_counter` would have
silently overwritten `figures/25_mem_iv_sweep.png` (a real simulation
plot, unrelated to this script, already claiming filenames 25-30) had
the new step's shot not been deliberately numbered from 30 onward. Caught
by running the script twice: the first run below actually did produce a
"25_toolchain_open_pdks_button.png" alongside the *pre-existing*
"25_mem_iv_sweep.png" (different filenames, not literally clobbered --
verified with `git status`/`file` -- but confusingly duplicate-prefixed),
which sharpened the fix instead of leaving the surprise unexplained.
A second real finding, also caught by inspection rather than assumed
fine: the two screenshots first captured for the packaging step were
pixel-identical, because the app's own status bar (where the click
handler's confirmation message renders) sits below this window's
captured region -- the same reason `figures/24_saved_status_bar.png`'s
own status text was never visible either, an already-existing, not
newly-introduced limitation. Dropped the redundant second screenshot;
paired the one real screenshot with real captured terminal output
instead, matching how the DRC/LVS sections already pair a screenshot
with an `\lstlisting` of real tool output.

Regenerating the screenshots (needed either way, to capture the new
button) also refreshed three pre-existing figures for free, correctly:
`figures/22_toolchain_real_detection.png`/`23_toolchain_launch_magic.png`
now show the real current toolbar (with the button that didn't exist
when they were first captured), and `figures/02_blank_overview.png` now
reports this repository's real, current, larger placeholder-marker counts
(the Overview tab's repo-wide scan reads live from disk, not a fixture) --
all real, live-driven regenerations, not manual edits. `slides.pdf` was
also recompiled (unchanged `slides.tex`), since it references two of
those regenerated figures by filename and would otherwise have gone
stale relative to the committed PNGs.

Two real LaTeX bugs found and fixed while compiling, both confirmed by
actually running `pdflatex` rather than assuming the source was fine:
(1) a directory-tree diagram used Unicode box-drawing characters
(`├──`, `│`, `└──`) inside an `lstlisting`, which the `listings`
package's default OT1-encoded typewriter font can't render at all --
a fatal "Invalid UTF-8 byte sequence" error, fixed by using plain-ASCII
indentation instead; (2) several `\item[\texttt{...}]` description-list
labels (full function signatures) overflowed the page margin --
`\allowbreak` had no effect on the two worst offenders, since a
`description` list's own label is typeset as a single unbreakable
horizontal box regardless of spaces or discretionary breaks inside it;
fixed for the two genuinely too-long signatures
(`resolve_launch`, `scaffold_device_directories`) by moving their
parenthesized signature out of the label and into the (correctly
paragraph-wrapping) body text, and wrapped the whole appendix in
`\small` for the rest. A third, smaller bug (own mistake, not
pre-existing): several `\texttt{cells/}/\texttt{models/}`-style
references rendered as `cells//models/` (a literal double slash) --
the bare `/` between two adjacent `\texttt{}` blocks was never meant to
be there; fixed to `\texttt{cells/} or \texttt{models/}` everywhere it
occurred. `pdflatex walkthrough.tex` (run twice) now compiles clean:
zero undefined references, zero `Overfull \hbox` warnings (the real
defect class actually fixed above); the remaining ~50 `Underfull`
warnings are ordinary loose-spacing notices (`\sloppy` was already set
before this session touched the file) and pre-date this change, not a
new regression. 53 pages, up from the original 40.

## Renamed to OpenPDKCreator; real multi-project support and an open_pdks importer

Asked to rename the project (it had grown well past "a memristor PDK")
and, separately, to add an "import function" for a real external
open_pdks PDK (IHP's SG13G2 named as the example). Both landed in this
session, the rename first.

**Rename.** A dedicated survey of every `OpenMemPDK`/`openmempdk`
occurrence found the real shape of the problem before touching
anything: most of the repository's own prose described the tool and
the demo PDK as the same thing (`README.md`: *"OpenMemPDK is an
open-source process design kit..."* -- true of the demo content, false
of the toolchain that authors it). Renamed the tool/project to
`OpenPDKCreator`; kept `openmempdk` as the demo PDK's own name
(explicit user choice -- it's a real, distinct memristor PDK); kept the
repository's own top-level directory named `openmempdk` too, for two
real, concrete reasons found during the survey, not a style call: the
container's own `/foss/designs/openmempdk` working directory and every
`tutorial/sim/*` fixture hardcode that absolute path, and ADR 0014/0015
already document the repo root doubling as `openmempdk`'s own
`$PDK_ROOT` entry. Sentences that conflated tool-and-PDK were rewritten,
not mechanically substituted (`docs/ADR/0016`). Renamed the GitHub repo
too (`gh repo rename`) and set its About description/topics.

**Multi-project support + import.** Asked directly for an "import
function" for a real external open_pdks PDK; clarified mid-planning
that this was really a request for real multi-project support ("we
need to be able to use/create/import different PDK[s]... store all of
this in different locations"), not just a one-way script nobody could
then open. Researched both halves against real evidence before
designing anything:

- Fetched IHP-Open-PDK's actual structure via the real GitHub API --
  confirmed its `.lyp` has the four fields this project's own `Layer`
  model already tracks on every real entry (a reliable import target),
  but its `libs.tech/magic/` has ~30 interdependent real Tcl/tech files
  and its real KLayout DRC deck `include`s ~25 rule-deck files with
  values loaded from a separate JSON config by variable name -- no
  generic algorithm decompiles that into a structured schema, and none
  was attempted.
- Read the real wizard code and found `WizardApp.__init__`/`save()`/
  `reload()` all call `project_io`'s functions bare, even though those
  functions already accept a directory parameter; found six `gui/*.py`
  modules each independently define their own `CELLS_DIR`/`REPO_ROOT`/
  `MODELS_DIR`; found `test_gui.py`'s own `_isolated_wizard_app`
  already proves the exact redirection mechanism multi-project support
  needs (as a temporary, reverted test patch).

Built `scripts/pdk_wizard/project_paths.py` (the single, shared
definition of `projects/<name>/{rules_db,cells,models,libs.tech}/`,
`resolve`/`activate`), wired `wizard.py --project <name>` through
`gui/app.py`, and built `scripts/import_open_pdks.py` (four phases:
real layer import; real technology-file linking, never parsed; real
device-view linking reusing `element_scaffold.py`; best-effort,
regex-based design-rule extraction, honestly reporting what it can't
parse). `File > Save` only regenerates final-format tech files for the
default project -- an imported PDK's real files are already more
authoritative than anything a placeholder `rules_db/` could regenerate.

Verified against a real, fetched subset of IHP's actual SG13G2 PDK
(sparse-downloaded, not a full ~400MB clone): 377 real layers imported
byte-accurate against the raw `.lyp` (confirmed `Substrate.drawing` ->
`40/0` -> `#ffffff`/`#ffffff`, matching the real file exactly); real
technology files linked in; its GDS-only `libs.ref/sg13g2_pr/` (no
per-device split at all) honestly reported and linked as one reference
file rather than a fabricated split; 5 real design rules extracted with
byte-accurate values (`NW.b`/`NW.f1`/`NW.f1.digibnd`/`Act.a`/`Act.b`,
cross-checked against the real `sg13g2_tech_default.json` by hand) and
3 real composite checks (`NW.b1` and its two constituent sub-checks)
correctly skipped rather than guessed at.

Two real bugs caught by actually running things, not assumed away:

1. The value-variable-to-JSON-key indirection (`nw_b_value` ->
   `'NW_b'` -> `0.62`) was computed (`value_var_to_key`) but never
   actually used in the value lookup -- every extracted rule's `value`
   silently stayed `None` until caught by comparing the real written
   YAML against the real JSON config by hand.
2. `WizardApp.__init__` originally called `project_paths.activate()`
   unconditionally, including for the *default* project -- which
   silently clobbered `test_gui.py`'s own scratch-directory patches
   back to the real repository paths, defeating its whole test
   isolation. Caught by running the full 200-test suite (one real
   failure, `test_save_invokes_program_format_save_and_export_all_
   exactly_once`), not by inspection. Fixed by skipping `activate()`
   entirely when the default project is active.

Full 200-test suite, all 6 `examples/*/run.sh`, `check_cell_coherence.
py`, and `export_open_pdks.py` re-verified with zero regressions
afterward. The real IHP test fixture (`projects/ihp_test/`, ~1.8MB of
real third-party data) was deleted before committing -- it's Apache-2.0
licensed and fine to fetch/test against locally, but has no reason to
be redistributed inside this repository's own history.

**Walkthrough extended to cover both** (a new
`tutorial/generate_import_screenshots.py`, matching
`generate_screenshots.py`'s own real-xwd-capture convention): imports a
real, local IHP subset into a real, temporary
`projects/ihp_sg13g2_demo/`, screenshots the real Wizard opened against
it, then deletes the project again the same way the ADR 0017
verification itself did. New `\section{Multi-project support and
importing a real open\_pdks PDK}` in `walkthrough.tex` -- the real
captured import log (`sim/import_open_pdks_log.txt`), both real
screenshots, and two new Appendix module subsections
(`project_paths.py`, `import_open_pdks.py`, now twelve modules total).
Found the same class of LaTeX bug as the previous walkthrough session
while compiling: three `\item[\texttt{...}]` labels (one 284pt over the
margin) overflowed since a `description` list's own label never wraps
regardless of content -- fixed the same way, moving each long signature
out of the label and into the wrapping body text. `pdflatex` compiles
clean afterward: zero undefined refs, zero overfull boxes, 58 pages.

## Import script wired into the wizard GUI (ADR 0017, this session)

ADR 0017's original pass deliberately shipped `import_open_pdks.py` as
a standalone CLI script first, per an explicit choice made mid-planning
("Standalone script first (Recommended)") so the import logic itself
could be verified against real IHP data before adding a GUI layer on
top. This session closed that gap: the Toolchain tab now has a real
"Import PDK..." button next to "Package as open_pdks..." button,
opening a new `gui/import_pdk_dialog.py` (`ImportPdkDialog`) -- a form
collecting the external PDK root (with a Browse button that
auto-fills the project name from its basename), project name, optional
`libs.ref` family, and a dry-run checkbox, then calling
`import_open_pdks.run_import` in-process after an explicit
`messagebox.askyesno` confirmation naming exactly what will happen,
the same footing "Package as open_pdks..." already established.
Guards against importing over the literal `"openmempdk"` project name.

Verified for real inside the IIC-OSIC-TOOLS container, not just by
inspection: constructed a real `WizardApp`, opened the Toolchain tab,
drove `ImportPdkDialog` directly against the same real IHP scratch data
ADR 0017's own verification used. A dry-run produced output identical
to the CLI's own summary (377 layers, 5 rules extracted, 3 skipped) and
confirmed zero files written. A real (non-dry-run) run wrote real files
under `projects/ihp_gui_test/` (`rules_db/`, `libs.tech/{imported_
reference,klayout,magic}/`) and showed the expected restart-instruction
line (switching projects within one running session still isn't
supported -- that's the next ADR 0017 Future Work item). The
`"openmempdk"` name guard correctly triggered `messagebox.showerror`
with the exact expected message. The real `projects/ihp_gui_test/` test
artifact was deleted afterward, same discipline as every other real
IHP-data verification this project has done.

New `scripts/pdk_wizard/tests/test_import_pdk_dialog.py` (10 tests)
covers the dialog's own responsibility -- form validation, the
confirmation gate, dry-run vs. real-run argument passing and summary
rendering, a `run_import` failure surfacing via `messagebox.showerror`
without crashing, and the Browse button's fill/default-name behavior --
mocking `import_open_pdks.run_import` itself (already covered
separately against real data), the same split `test_gui.py`'s
Toolchain-tab tests use for `export_open_pdks.export_all`. Full suite
re-run afterward: 210/210 tests passing (200 existing + 10 new), zero
regressions.

ADR 0017's own Future Work section, `TODO.md`, and `CHANGELOG.md` were
all updated to mark this done, following the same `~~...~~` -- done:
precedent ADR 0014 set when its own "Package as open_pdks" button was
wired in. Committed (`b813d8c` in the monorepo) and pushed to the
standalone GitHub repo (`9369e71` on `main`, via the rsync-over-a-fresh-
clone flow -- see "How this repo relates to the monorepo" below); the
old scratch clones this created were cleaned up from `/tmp` afterward.

**A stray background test run produced a false failure signal worth
recording.** After the push, an old background `unittest discover`
process (started earlier in the session, before
`test_import_pdk_dialog.py` existed) finally completed: it reported
only 200 tests (not 210) and 6 failures/errors, after running for
~80 minutes -- both figures wildly inconsistent with every other run
this session. Root cause: it had been racing a second, later
`unittest discover` invocation against the same Xvnc `:1` display at
the same time -- concurrent Tk GUI test runs against one shared display
can spuriously fail (e.g. `winfo_children()[-1]` picking up the wrong
process's window). A fresh, isolated re-run immediately afterward
confirmed the real state: **210/210 passing, 42 seconds**, matching
every prior run exactly. Nothing in the codebase needed fixing --
worth remembering that a long-running background test result reporting
a different test count than expected is a signal to distrust it and
re-run cleanly, not to start debugging a phantom regression.

## How to resume

See `TODO.md` for the actionable checklist of what's not done yet.

```
git clone https://github.com/rpicos-uib/OpenPDKCreator.git openmempdk
cd openmempdk
pip install pyyaml   # only non-stdlib dependency
python3 wizard.py
```

Tkinter ships with CPython; no display forwarding tricks needed beyond
whatever normally gets a Tk window on screen for you.

## How this repo relates to the monorepo

`PDK/openmempdk/` also lives as a subdirectory inside a much larger
personal monorepo (unrelated projects alongside it), which is *not*
pushed anywhere. This standalone repo was produced once via
`git filter-branch --subdirectory-filter PDK/openmempdk` on a throwaway
clone (to keep the original two scaffold commits' history) and has been
pushed to since by rsync-ing the monorepo's current
`PDK/openmempdk/` working tree over the clone, committing, and pushing —
not by re-running filter-branch each time. If you're doing this from a
fresh machine with only this standalone repo, you don't need to think
about any of this — just work in it directly and push normally.
