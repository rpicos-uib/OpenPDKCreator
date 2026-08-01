# TODO

A short, actionable checklist for resuming work. Full context, exact
error messages, and the reasoning behind each item live in
[`docs/ADR/0008-eda-toolchain-coherence-audit.md`](docs/ADR/0008-eda-toolchain-coherence-audit.md)'s
Future Work section and [`session.md`](session.md) — read those before
starting any item below, they are not duplicated here.

## Next up

- [ ] **Write a real digital-domain test artifact** (a
      `cells/<device>/tests/test_<device>.v` Icarus Verilog testbench,
      or a `cocotb` Python test) so Yosys/Icarus Verilog — both
      *required* tools in `scripts/eda_tools.py` — have something real
      to run. Neither tool is installed anywhere this project has been
      worked from yet, so this is also the first opportunity to verify
      the digital half of the toolchain against a real build at all.
      This is the one item every other ADR-0008 finding is *not*
      blocked on.

## Extending the Magic/xschem fixes from this session

- [ ] Extend `cells/MEMANTI/`, `cells/MEM1T1R/`, `cells/MEMXBAR/`'s
      `layout/*.mag` files to genuinely overlap their electrodes (the
      same fix `cells/MEM/layout/mem.mag` got), then add a matching
      `device csubcircuit` rule for each to
      `libs.tech/openmempdk/magic/openmempdk.tech`'s `extract` section.
- [ ] Extract real per-instance parameters (`Area`, etc.) from drawn
      geometry instead of every extracted `MEM` instance silently using
      `cells/MEM/spice/mem.spice`'s default `PARAMS`.
- [ ] Wire `pex/rules.tcl`'s values into `openmempdk.tech`'s `extract`
      block (`resist`/`areacap`/`perimc`) so
      `examples/mem_layout_to_simulation/` becomes a real post-layout
      (parasitic-aware) simulation, not a schematic-equivalent one.
- [ ] Exercise `lvs/setup.tcl`'s `equate`/`permute`/`property` on a
      case that actually needs them (renamed nets, permuted pins,
      multiple candidate device classes) — the passing LVS run in
      `examples/mem_layout_schematic_lvs/` didn't need any
      customization because both sides already agreed trivially by
      construction.

## Regression coverage for what this session found by hand

- [ ] Add a `scripts/check_symbols.py`-style check that (a) compares
      each `cells/<device>/symbol/*.sym`'s pin order against that
      device's `.subckt`/`module` port order, and (b) actually
      netlists each symbol with a real `xschem -q -n -s -x` run and
      asserts the pin count/names/order — this is the single
      highest-leverage test missing right now: nothing currently
      catches "wrong order" or "not a real pin at all" except manual
      audit, and both bugs shipped for a long time undetected.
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
      `libs.tech/openmempdk/{magic,netgen,klayout}/*`.

## Environment note

Real `xschem`, `ngspice`, `magic`, `klayout`, `netgen`, and `openvaf`
builds are available via `~/.bashrc`'s `PATH` additions
(`/opt/magic/bin`, `/opt/netgen/bin`, `/opt/openvaf/bin`; `xschem`/
`ngspice`/`klayout` are on the default `PATH` already) — set
`CAD_ROOT=/opt/magic/lib` too when invoking `magic` directly. Still
missing: `yosys`, `openroad`, `opensta`, `iverilog`, `verilator`,
`openlane`, `gtkwave`, `cocotb`. Run `python3 scripts/eda_tools.py
check` to see current status.
