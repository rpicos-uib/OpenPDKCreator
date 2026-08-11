# Title

Yosys Digital-Synthesis Scope: Control-Logic Devices Only, Not Continuous-State Primitives

# Status

Superseded by [ADR 0010](0010-no-primitive-is-a-yosys-synthesis-target.md)
-- the `MEM1T1R`/`MEMXBAR` synthesis-eligible carve-out below turned out
to be wrong for a different reason than the claim it replaced: neither
device is ever a Yosys synthesis target at all (both are macro/bitcell
views, blackboxed by future peripheral logic), independent of the
`real`-type/port-shape reasoning used here. This ADR's finding that
`MEM`'s `real`-typed state fails Yosys's parser, and the general
principle that a continuous physical quantity has no gate-level
representation, still hold and are not superseded.

# Date

2026-08-11

# Context

[ADR 0008](0008-eda-toolchain-coherence-audit.md)'s Future Work listed
one item its own audit couldn't verify: "Write an actual digital-domain
test artifact for at least one device ... so Yosys/Icarus Verilog --
both *required* registry entries -- have something real to run, not
just a module to parse." Neither tool was installed in that session's
environment. This session installed both (via the IIC-OSIC-TOOLS
container -- see `session.md`'s "EDA container setup") and wrote
`cells/MEM/tests/test_mem.v`, a digital counterpart to the existing
`test_mem.spice` smoke test: instantiate `MEM` with an `InitialState`
override, assert the override reaches the internal state register,
`$finish`.

Running it against real Icarus Verilog 14.0 found one real bug
immediately: `!==` (case inequality) does not accept `real` operands
in Icarus Verilog ("`!== operator may not have REAL or STRING
operands`"); the LRM restricts case (in)equality to
`integer`/`reg`/`time`/vector operands specifically. Fixed by using
plain `!=` instead. The fixed testbench then compiled and ran cleanly:
`PASS: MEM elaborates and InitialState=0.4 reaches dut.state.`

Running the same file through Yosys 0.67 (`read_verilog`, with and
without `-sv`) found something bigger:
`../verilog/mem.v:19: ERROR: syntax error, unexpected TOK_REAL`. Yosys's
Verilog frontend does not accept `real` as a variable/register type at
all -- not "accepts but can't synthesize to gates," a hard parse
failure. `mem.v`'s only line of actual behavior,
`real state;` (holding the device's continuous-valued
resistive state), is exactly what trips this. Isolating the cause:
`parameter real Ron = ...`-style *parameters* are fine (`MEM1T1R`'s
verilog view, which declares four `real` parameters but has no
internal `real` variable -- it is still an empty behavioral stub --
parses and elaborates through Yosys without error). The failure is
specific to a `real`-typed internal net/register, not to `real` as a
parameter type in general.

This means, as of this session, `MEM` is the *only* one of the six
primitives whose verilog view fails Yosys, and only because it is the
only one with any actual behavior in it yet -- the other five
(`MEMSER`, `MEMPAR`, `MEMANTI`, `MEM1T1R`, `MEMXBAR`) currently "pass"
Yosys purely because they are still empty stubs (see each file's own
`// TODO`). That is not a real validation of anything; it is an
accident of how little exists yet. Meanwhile, `docs/eda-toolchain.md`'s
tool table and [ADR 0007](0007-foss-eda-toolchain.md)'s Decision both
state, without qualification, that Yosys synthesizes
"`cells/<device>/verilog/*.v`" (unscoped, implicitly all six) to a
gate-level netlist. That claim cannot be honestly satisfied for a
device whose defining behavior is a continuous physical quantity: there
is no gate-level representation of a memristor's analog resistive
state, by construction, independent of any particular Verilog dialect
or tool version. `MEM`, `MEMSER` (series-connected `MEM`s), `MEMPAR`
(parallel-connected `MEM`s), and `MEMANTI` (antiparallel `MEM` pair) are
all two-terminal devices with no digital control pin at all --
`inout wire TE, BE` only. `MEM1T1R` (`input wire WL`, the access
transistor's gate) and `MEMXBAR` (`input wire WL_BUS, BL_BUS`) are the
only two of the six with an actual digital control signal in their port
list -- the only two for which "digital synthesis" is a coherent
question once they have real behavior.

"Supported EDA tools" and "compact model interfaces" are both
explicitly change categories `CLAUDE.md` requires an ADR for; this
narrows a documented tool-support claim, so it gets one rather than a
silent doc edit.

# Decision

**Yosys digital synthesis applies only to `cells/MEM1T1R/verilog/*.v`
and `cells/MEMXBAR/verilog/*.v`**, the two primitives with a genuine
digital control signal in their port list. This is a statement about
the *shape* of these two devices' interfaces, not about how much
behavior their verilog views currently implement (both are still empty
stubs; see Future Work).

**`cells/{MEM,MEMSER,MEMPAR,MEMANTI}/verilog/*.v` are simulation-only
views**, targets for Icarus Verilog/Verilator (and `cocotb` driving
either) but never for Yosys. Their `real`-typed state is the correct
representation for behavioral simulation of a continuous-valued
resistive device -- the same reason `models/*.spice`/`*.va` use real
arithmetic throughout -- and is retained as-is; nothing about `mem.v`
itself needed to change; see Alternatives Considered for why an
integer/fixed-point rewrite was rejected.

**Documentation corrected to match:** `docs/eda-toolchain.md`'s tool
table Yosys row and [ADR 0007](0007-foss-eda-toolchain.md)'s Decision
table and workflow-3 description are updated to name the two
synthesis-eligible devices explicitly rather than an unscoped
`cells/<device>/verilog/*.v`. ADR 0007 itself is not marked
Superseded -- everything else in it still holds; only this one claim
is narrowed, with a forward reference to this ADR at the point it
appears.

**`scripts/eda_tools.py`'s Yosys registry entry** (`view="verilog
(cells/<device>/verilog/*.v)"`) is left unscoped for now -- the
tool-presence checker's job is "is Yosys installed and runnable,"
independent of which specific files it is later pointed at; scoping it
per-device there would mix a capability check with a design-rule check
that belongs in a future structural test (see Future Work) instead.

# Alternatives Considered

**Rewrite `mem.v`'s state as a synthesizable fixed-point/integer
register** (e.g. an N-bit `reg [W-1:0] state_q`, scaled against
`Ron`/`Roff` at read time) so Yosys could actually synthesize it.
Rejected for this session: it is a real modeling-design task, not a
test-writing one -- it requires choosing a bit width, a rounding/
quantization scheme, and reconciling that scheme against the
`spice`/`veriloga` views' continuous-real state (which must remain the
higher-fidelity reference; see
[ADR 0004](0004-compact-model-parameter-linkage.md)'s model-definition-
vs-parameter-card separation for the general principle that a device's
real physics belongs in one authoritative place, not reimplemented
per-view). It would also not obviously be *correct* to do even in
principle: synthesizing a memristor's continuous physical state to
fixed-width digital registers asserts a specific, opinionated
discretization that the project has not yet decided on for any device,
let alone placed under `rules_db/`'s "full metadata, not just the bare
value" documentation discipline. Left as explicit Future Work instead
of decided here.

**Leave the tool-table claim unscoped and treat `mem.v`'s Yosys failure
as a bug to fix in `mem.v` alone**, i.e. get *a* representation
(any representation) past Yosys's parser without addressing whether
synthesis is the right claim for this device at all. Rejected: doing
this without deciding the fixed-point-scheme question above would mean
picking some arbitrary discretization just to satisfy a parser, which
is precisely the "clever implementation over clean architecture"
`CLAUDE.md` warns against, and would leave the *real* problem --
"gate-level synthesis of a two-terminal continuous-state analog
primitive is not a coherent thing to ask for" -- undocumented and
liable to resurface as a confusing bug report later.

**Give `MEM`/`MEMSER`/`MEMPAR`/`MEMANTI` a synthesizable digital
"shell" (e.g. a dummy always-zero digital output) purely so Yosys has
something to chew on.** Rejected: fabricates behavior with no physical
meaning purely to pacify a tool, which helps no one -- there is no
digital design that would ever consume that netlist.

# Consequences

**Advantages.** The tool-support claim in `docs/eda-toolchain.md`/ADR
0007 now says only what is actually true, verified against a real
Yosys 0.67 build, matching this project's established practice (ADR
0008) of correcting documentation to match real-tool behavior rather
than aspiration. `cells/MEM/tests/test_mem.v` is the first artifact in
the repository that exercises the digital-simulation half of the
toolchain against a real tool build at all (`iverilog`/`vvp`), closing
[ADR 0008](0008-eda-toolchain-coherence-audit.md)'s Future Work item
for at least one device, per its own "for at least one device" scope.
The `!==`-on-`real` bug is now documented so it is not rediscovered by
whoever writes the next testbench.

**Disadvantages.** `MEM1T1R` and `MEMXBAR` -- the two devices this ADR
now designates as the synthesis-eligible ones -- are themselves still
empty behavioral stubs with no actual digital logic in their `WL`/
`WL_BUS`/`BL_BUS` handling yet, so "Yosys digital synthesis" remains
untested against real behavior, only against an empty module shell (see
Future Work). This ADR narrows a claim; it does not itself deliver a
working digital-synthesis example the way
`examples/mem_layout_to_simulation/` delivers a working analog one.

**Impact on interoperability/extensibility.** Any future device added
to the six-primitive set (unlikely per
[CLAUDE.md](../../CLAUDE.md)'s "overwhelming justification" bar, but
possible for a hierarchical composition) should decide up front,
following this ADR's reasoning, whether it has a genuine digital
control signal before assuming Yosys applies to it.

# Future Work

- Give `MEM1T1R`'s and `MEMXBAR`'s verilog views real behavior around
  their `WL`/`WL_BUS`/`BL_BUS` digital control inputs (currently empty
  stubs, same as the other four), then write `iverilog` testbenches
  *and* a real Yosys `synth` (not just `read_verilog`/`hierarchy`) run
  for both -- the first genuine test of the "digital synthesis" claim
  this ADR scopes to them.
- Extend `cells/{MEMSER,MEMPAR,MEMANTI,MEM1T1R,MEMXBAR}/tests/` with
  `test_<device>.v` files analogous to `test_mem.v`, once each device's
  verilog view has enough real behavior to make a test meaningful
  (right now all five are inert stubs; a test against an empty module
  would only prove it elaborates, which this ADR's audit already
  established is uninteresting on its own).
- If a genuine need for gate-level synthesis of a continuous-state
  primitive's *approximation* ever arises (e.g. for a digital
  in-memory-computing accelerator model), revisit the rejected
  fixed-point-discretization alternative above as its own ADR, with a
  real consumer driving the bit-width/rounding decisions rather than
  a parser-satisfying placeholder.
- Add the corner/Monte-Carlo-style regression coverage TODO.md already
  calls for on the SPICE side to the digital side too, once there is
  real behavior to regress: assert `test_mem.v`-style checks keep
  passing after any future change to `cells/*/verilog/*.v`, the same
  way `docs/ADR/0008`'s corner-sweep smoke test protects the SPICE
  corner-forwarding fix.
