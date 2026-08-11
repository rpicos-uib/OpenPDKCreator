# Title

No Primitive Is a Yosys Synthesis Target: `cells/*/verilog/*.v` Are Simulation-Only, Consumed as Blackbox Macros by Future Peripheral Logic

# Status

Accepted

# Date

2026-08-11

# Context

[ADR 0009](0009-yosys-synthesis-scope.md), written earlier in this same
session, scoped Yosys digital synthesis to `MEM1T1R`/`MEMXBAR` only --
the two primitives with a genuine digital control pin (`WL`,
`WL_BUS`/`BL_BUS`) -- after finding `MEM`'s `real`-typed state register
fails Yosys's parser outright. Immediately implementing that scope
(giving `MEM1T1R`'s `WL`-gated access real behavior, then running a
real `yosys synth`) surfaced a deeper problem ADR 0009 did not
anticipate: `MEM1T1R`'s other two ports, `BL` and `SL`, are `inout wire`
-- fixed by the pin-order-across-views discipline
([ADR 0008](0008-eda-toolchain-coherence-audit.md) finding 3), which
forbids inventing new ports not present in the `spice`/`veriloga`
views. Any WL-gated digital model of this device necessarily involves
`inout`/tri-state logic on those two ports.

Probed three designs against a real Yosys 0.67 build before committing
to any of them, per this project's established practice (verify
against the real tool, don't guess):

1. `tranif1 (BL, SL, WL);` (switch-level pass gate, the textbook
   representation of an access transistor) -- does not even parse:
   `ERROR: syntax error, unexpected '(', expecting TOK_ID or '#'`.
   Yosys's Verilog frontend has no switch-level primitive support at
   all.
2. A cross-coupled `bufif1` pair (`bufif1 b1 (BL, SL, WL); bufif1 b2
   (SL, BL, WL);`, a common structural idiom for modeling an ideal
   switch without `tran`) -- parses, but `synth`'s `CHECK` pass flags a
   combinational logic loop between `BL` and `SL`, and the final ABC
   mapping stage reports "Extracted 0 gates and 0 wires ... Don't call
   ABC as there is nothing to map." The command exits without error,
   but the resulting netlist is silently empty -- worse than an honest
   failure, since nothing flags it as *not working* unless the gate
   count is checked by hand.
3. A one-directional tri-state buffer (`assign BL = WL ? cell_bit :
   1'bz; assign SL = 1'b0;`, i.e. treat `SL` as a tied-off reference
   and only tri-state `BL`) -- parses with an explicit Yosys warning,
   *"Yosys has only limited support for tri-state logic at the
   moment"*, and plain `synth` again extracts 0 gates. Retried with
   `synth_ice40` (a concrete FPGA target Yosys ships built-in, whose
   `SB_IO` primitives do support tri-state): this one succeeds --
   `Extracted 0 AND gates and 5 wires ... 2 inputs and 2 outputs`,
   mapped to a real `$_TBUF_` cell. So tri-state synthesis is possible
   in principle, but only under a target-specific flow with a real
   tri-state-capable cell in its library; plain, target-agnostic
   `synth` (what `docs/eda-toolchain.md`'s workflow describes, and all
   this repository currently has) cannot do it, and this repository
   has no ASIC standard-cell liberty library with a tri-state cell to
   supply one.

That last point exposes the actual problem, and it isn't really about
tri-state synthesis mechanics at all. `cells/<device>/liberty/*.lib`
-- per `docs/eda-toolchain.md`'s own tool table -- exists so that
*other* designs' OpenROAD place-and-route and OpenSTA timing signoff
can consume a device as a timing macro. That is precisely the role a
memory bitcell or crossbar array plays in real digital-PDK practice:
`MEM1T1R` (a 1-transistor-1-resistor bitcell) and `MEMXBAR` (a
crossbar array) are never, in any real flow, synthesized from their own
Verilog by a logic synthesizer -- they are hard macros, blackboxed
during synthesis of whatever *surrounds* them (row/column decoders,
write drivers, sense-amp control logic), with their own internal
structure coming from a memory compiler or hand layout, not from
Yosys. ADR 0009's carve-out asked "which of the six primitives has a
digital-shaped port list," which was the wrong question -- the right
one is "which of the six primitives is itself a synthesis target at
all," and for bitcell/array-style macros the answer is none of them,
independent of `real` types, `inout` ports, or any other syntactic
detail. ADR 0009 was a real improvement over the original completely
unscoped claim, but it fixed the *symptom* (an unscoped claim
including devices that plainly cannot be Yosys targets) while
repeating the same category of mistake it was correcting (asserting a
narrower but still wrong claim) one level down. This ADR corrects that
directly rather than layering a third, still-narrower guess on top.

# Decision

**None of the six primitives' `cells/*/verilog/*.v` views are ever fed
to `yosys synth`.** All six -- `MEM`, `MEMSER`, `MEMPAR`, `MEMANTI`,
`MEM1T1R`, `MEMXBAR` -- are macro/bitcell-level behavioral views,
targets for Icarus Verilog/Verilator (and `cocotb` driving either) for
functional/architectural simulation only. This applies uniformly
regardless of a device's port shape (continuous-state two-terminal
devices and `WL`/bus-controlled devices alike) -- the reason is what
kind of thing each device *is* (a macro), not what its ports look like.

**This supersedes [ADR 0009](0009-yosys-synthesis-scope.md)'s
`MEM1T1R`/`MEMXBAR` carve-out specifically.** ADR 0009's other content
-- the finding that `MEM`'s `real`-typed state fails Yosys's parser,
and the general principle that a continuous physical quantity has no
gate-level representation -- still holds and is not superseded; only
the "therefore `MEM1T1R`/`MEMXBAR` are the synthesis-eligible ones"
conclusion is replaced. ADR 0009's Status is updated to `Superseded`,
referencing this ADR, per this directory's own process (superseding
does not delete).

**Yosys's real role in this toolchain, going forward, is synthesizing
peripheral digital logic that does not exist in this repository yet**
-- row/column address decoders, write drivers, sense-amp control, and
similar glue around the memory array -- which would legitimately
instantiate `MEM1T1R`/`MEMXBAR` as blackbox macros (consuming their
`liberty` view for timing, the same way any other macro is
integration-tested) rather than trying to synthesize the macros
themselves. No such peripheral-logic module exists yet; this is a
statement about what Yosys will do once one does, not a claim about
present functionality.

**`scripts/eda_tools.py`'s Yosys registry entry** is left as-is
(`view="verilog (cells/<device>/verilog/*.v)"`) -- as ADR 0009 already
noted, the tool-presence checker's job is "is Yosys installed and
runnable" independent of what it is later pointed at, and that
generic description is arguably even more accurate now that Yosys's
real target is future peripheral logic rather than any current file
under `cells/`.

**Documentation corrected again:** `docs/eda-toolchain.md`'s tool
table Yosys row, its "Digital" workflow section, and
[ADR 0007](0007-foss-eda-toolchain.md)'s Decision table and workflow-3
description (already touched once by ADR 0009) are updated to state
plainly that no `cells/*/verilog/*.v` view is a Yosys input today,
with a forward reference to this ADR.

# Alternatives Considered

**Keep ADR 0009's narrower claim, with a caveat that it only works
under a target-specific flow (`synth_ice40`) rather than plain
`synth`.** Rejected: this was seriously considered (it's the path not
taken between the two options presented when this finding came up).
It would preserve some working digital content -- the verified
`$_TBUF_` result is real -- but an FPGA-targeted tri-state buffer
bolted onto a memristor bitcell's `WL`/`BL`/`SL` ports, justified only
by "a tool could technically map this," is exactly the kind of
contrived, tool-pacifying content ADR 0009 itself already rejected in
its own Alternatives Considered ("fabricates behavior with no physical
meaning purely to pacify a tool, which helps no one"). Keeping it would
also leave two overlapping, partially-contradictory ADRs (0009's
device-based carve-out and this one's macro-based exclusion) instead of
one coherent statement of the actual rule.

**Add a real ASIC standard-cell liberty library with a tri-state cell,
purely so plain `synth` succeeds on `MEM1T1R`.** Rejected: this
repository has no peripheral digital logic that would ever consume such
a library, and fabricating one only to satisfy a tool-verification
exercise is scope creep unrelated to any actual design need -- the
inverse of `CLAUDE.md`'s "Will this still make sense in five years?"
test.

**Change `BL`/`SL` from `inout` to unidirectional ports so ordinary
combinational/sequential Verilog (no tri-state at all) becomes
possible.** Rejected: `BL` and `SL` are genuinely bidirectional in the
analog domain -- current flows in different directions depending on
whether the cell is being read or written -- and the `spice`/`veriloga`
views already reflect that. Changing only the `verilog` view's port
directions would violate the pin-order/port-shape-across-views
discipline [ADR 0008](0008-eda-toolchain-coherence-audit.md) established
(finding 3), for no better reason than working around a tool
limitation.

# Consequences

**Advantages.** The tool-support claim is now uniform and, as far as
this session's real-tool verification can establish, actually correct
for all six primitives rather than a second guess narrower than the
first but still wrong. No contrived tri-state logic with no physical
meaning was added anywhere in `cells/`. The three real Yosys behaviors
found while probing this (no switch-level primitive support at all;
tri-state support silently degrading to an empty netlist under the
generic flow; tri-state working correctly only under a target-specific
flow with a real tri-state cell) are now documented, so nobody
re-discovers them by hand.

**Disadvantages.** Yosys remains a *required* tool in
`scripts/eda_tools.py`'s registry with, as of this ADR, no file
anywhere in the repository it is actually meant to process --
"required but currently unused" is an honest but unsatisfying state,
resolved only once real peripheral logic exists (see Future Work).
`MEM1T1R`/`MEMXBAR`'s `verilog` views remain empty behavioral stubs;
this ADR does not give them real simulation behavior either (that
remains open, now explicitly decoupled from any synthesis
expectation).

**Impact on interoperability/extensibility.** Establishes a general
principle for any future device or peripheral-logic module: decide
whether the thing being added is a macro (never a Yosys target,
consumed via its `liberty` view) or genuine glue/control logic
(a real Yosys target) before assuming either role, rather than
inferring it from superficial port shape as ADR 0009 did.

# Future Work

- Design and add real peripheral digital logic (address decoder(s),
  write driver(s), sense-amp control, `WL_BUS`/`BL_BUS` drive logic for
  `MEMXBAR`) as new Verilog modules that legitimately instantiate
  `MEM1T1R`/`MEMXBAR` as blackbox macros and are real Yosys synthesis
  targets. Likely needs its own ADR first for where such
  peripheral-logic modules live in the repository structure -- neither
  `cells/<device>/` (reserved for the six primitives themselves,
  [ADR 0001](0001-project-philosophy.md)) nor an obvious existing
  directory fits without a decision.
- Give `MEM1T1R`'s and `MEMXBAR`'s `verilog` views real
  *simulation-only* behavior around `WL`/`WL_BUS`/`BL_BUS`, mirroring
  `MEM`'s `real state` pattern (see
  [ADR 0009](0009-yosys-synthesis-scope.md)) -- for `iverilog`/`cocotb`
  functional and architectural simulation, now explicitly decoupled
  from any Yosys-synthesis expectation. This is the natural next step
  for `cells/{MEMSER,MEMPAR,MEMANTI,MEM1T1R,MEMXBAR}/tests/` that
  `docs/ADR/0009`'s own Future Work already called for.
- Once real peripheral logic exists and is a genuine Yosys target,
  update `scripts/eda_tools.py`'s Yosys registry `view` field to point
  at it explicitly instead of the current generic
  `cells/<device>/verilog/*.v` description.
