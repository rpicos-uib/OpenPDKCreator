# Title

`extracted` Is a Per-Cell View, Not a Separate `lvs/` Concern

# Status

Accepted

# Date

2026-07-31

# Context

[[0001-project-philosophy]] locks in the primitive view set --
`layout`, `symbol`, `spice`, `veriloga`, `verilog`, `liberty`, `tests`
-- as a stable contract: "changing what views a primitive must
provide... is now a deliberate, documented, ADR-gated decision." This
mirrors the OpenAccess/Cadence notion of a cellview: one logical cell,
several views, each a different representation of the same device
(schematic, extracted, spice, behavioral, ...).

[[0003-device-recognition-rules]] and
[[0005-lvs-extraction-procedures-are-hand-authored]] built LVS device
recognition and extraction as a top-level `lvs/` concern, structurally
separate from `cells/<device>/`. After 0005 moved a native device's real
extraction procedure out of the generated `lvs/setup.tcl` into its own
hand-authored file (`lvs/extraction/<device>.tcl`), a contributor
pointed out the natural framing directly: the LVS-extracted
representation of a device is itself just another **view** of that
device, exactly like its `spice` or `veriloga` view -- it should live
with the cell's other views, not off in a separate top-level directory
disconnected from them. `extracted` was simply missing from the view
set 0001 established.

# Decision

`extracted` joins the primitive view set: every primitive cell now has
`layout`, `symbol`, `extracted`, `spice`, `veriloga`, `verilog`,
`liberty`, `tests` (`cells/README.md`, amending
[[0001-project-philosophy]]'s locked-in list). A native device's real
extraction procedure -- previously `lvs/extraction/<device>.tcl` per
[[0005-lvs-extraction-procedures-are-hand-authored]] -- moves to
`cells/<device>/extracted/<device>.tcl` (e.g.
`cells/MEM/extracted/mem.tcl`), with no change to its content: this is
a relocation, not a rewrite.

`lvs/` shrinks to exactly what [[0003-device-recognition-rules]]
already generates from `rules_db/devices.yaml` -- `lvs/setup.tcl`'s
`device_ports` array and descriptive `describe_*` procs, plus
`lvs/device_map.txt` -- pure, generated, cross-device metadata with no
algorithmic content. That metadata legitimately spans all devices at
once (it is one array, one file), so it stays a top-level, generated
concern; only the *algorithm*, which is inherently per-device, moves
to live with that device's other views.

The wizard's LVS Extraction tab is renamed **Extracted**
(`gui/extracted_view.py`, class `ExtractedView`) and now edits
`cells/<device>/extracted/<device>.tcl` instead of
`lvs/extraction/<device>.tcl`; otherwise unchanged (a thin text editor,
same as the Models tab, never generating or validating content).

Only native devices have an `extracted` view (today, `MEM`); a
hierarchical primitive (`MEMSER`, `MEMPAR`, `MEMANTI`, `MEM1T1R`,
`MEMXBAR`) has no layer-stack overlap of its own to extract from, per
[[0003-device-recognition-rules]] -- its "extraction" is the schematic-
level composition already recorded in `Device.composed_of`.

# Alternatives Considered

**Leave the extraction procedure in `lvs/extraction/`, treat `cells/
<device>/extracted/` (if added at all) as just the resulting netlist
artifact.** This was the explicit alternative offered when the idea was
raised, and rejected in favor of the fuller move: keeping the algorithm
itself in `lvs/` would still leave a device's extraction logic
structurally separated from its other views, which is precisely the
inconsistency the cellview framing was raised to fix.

**Treat `extracted` as informal (a subfolder convention) rather than
formalizing it in the view list / requiring an ADR.** Rejected: 0001
explicitly reserved changes to the view set for exactly this kind of
ADR-gated decision, specifically to prevent views from accreting
ad hoc.

**Generate a placeholder "already extracted" netlist artifact under
`extracted/` alongside the procedure, to look more complete.**
Rejected: no extraction engine is integrated yet, so no such artifact
would be real; fabricating one would misrepresent state that hasn't
actually been produced. The view holds the procedure that would produce
it, honestly, until a real flow exists (see Future Work).

# Consequences

**Repository organization.** `cells/<device>/extracted/` is a new,
formal view directory (currently populated only for `MEM`).
`lvs/extraction/` is removed. `cells/README.md` and each primitive's own
README document the new view.

**Interoperability.** No public interface changes; a tool integration
that previously sourced `lvs/extraction/<device>.tcl` now sources
`cells/<device>/extracted/<device>.tcl` instead -- a path change only.

**Maintainability.** A device's extraction procedure now lives next to
its other views, matching how a contributor already thinks about "the
different representations of MEM" rather than splitting one of them
into an unrelated top-level directory.

**Consistency with 0001.** This is exactly the kind of primitive-view
change 0001 anticipated needing its own ADR for, and this ADR is that
record.

**Cost.** None beyond the file move itself; behavior and content are
unchanged.

# Future Work

- No real extracted-netlist *artifact* exists yet for any device, only
  the procedure that would produce one once a real extraction engine is
  integrated; adding that artifact (and deciding its format -- likely
  alongside `spice/`'s netlist shape) is left for when such a flow
  exists.
- Hierarchical primitives have no `extracted/` view today; if a future
  ADR makes one of them (e.g. `MEM1T1R`, once a real selector model
  exists) natively extractable per
  [[0003-device-recognition-rules]]'s Future Work, it would gain an
  `extracted/` view at that time.
- No automated test suite covers the wizard yet (inherited from prior
  ADRs' Future Work).
