# Title

LVS Extraction Procedures Are Real, Hand-Authored Text, Not Generated

# Status

Accepted. **Note:** the file location this ADR specifies
(`lvs/extraction/<device>.tcl`) was relocated by
[[0006-extracted-view-per-cell]] to `cells/<device>/extracted/<device>.tcl`
shortly after this ADR was accepted, once "extraction is a per-device
concern" was carried one step further to "the extracted representation
is itself a per-cell *view*, alongside layout/spice/veriloga/...". The
core decision here -- that the algorithm is real, hand-authored text,
never generated -- is unchanged and is exactly why 0006 was a relocation
rather than a rewrite. Read `lvs/extraction/` below as
`cells/<device>/extracted/`.

# Date

2026-07-31

# Context

[[0003-device-recognition-rules]] made `lvs/setup.tcl` and
`lvs/device_map.txt` generated artifacts, regenerated from
`rules_db/devices.yaml` by `scripts/pdk_wizard/` whenever it saves.
Most of what `lvs_setup_tcl()` generates is safe: the `device_ports`
array (pure data: device name -> port list) and the `describe_mapping`/
`describe_<device>_composition` procs (pure descriptive strings, never
claiming to be more than documentation).

One part was not safe. For every **native** device,
`exporters.lvs_setup_tcl()` generated an entire Tcl **procedure** --
`proc extract_<device>_device {...} { ... }` -- from a fixed Python
template, with a body that was always the same placeholder `dict
create` stub, regardless of the device. This is the identical mistake
[[0004-compact-model-parameter-linkage]] found and fixed for compact
models, just undiscovered in the LVS domain until an explicit audit was
requested after that fix: **a real LVS extraction algorithm -- how to
confirm a legal layer overlap, assign terminals, and compute device
parameters -- is technology- and device-specific in a way no schema can
generalize**, exactly like a compact model's equations. Because the
whole file was marked `GENERATED FILE - do not hand edit` and
regenerated on every wizard Save, there was no way for a contributor to
ever write the *real* extraction algorithm the proc's own comment says
is missing ("a real implementation would confirm legal overlap, assign
terminals, compute active area, and emit device parameters") -- any
hand-edit would be silently clobbered on the next Save.

This was found by explicitly auditing the rest of the wizard for the
same pattern after fixing it for compact models; no other instance was
found (see Alternatives Considered for what was checked and ruled out).

# Decision

`lvs_setup_tcl()` no longer generates the `extract_<device>_device`
procedure at all. It still generates `device_ports` and the descriptive
`describe_*` procs -- these remain safe, pure-metadata content sourced
directly from `rules_db/devices.yaml`.

A native device's actual extraction procedure is now real, hand-
authored Tcl under **`lvs/extraction/<device>.tcl`** (e.g.
`lvs/extraction/mem.tcl`), one file per native device, never touched by
the wizard's Save action. A new **LVS Extraction** tab
(`gui/lvs_extraction_view.py`) is a thin, direct text editor over these
files -- the same shape as the Models tab (`gui/models_view.py`): pick a
native device from a list (populated from `rules_db/devices.yaml`'s
native entries), edit the raw Tcl, Save writes it verbatim. A device
with no file yet shows a stub template pre-filled in the editor (not
written to disk until Save), matching the existing placeholder proc's
content and structure so this migration changes no behavior, only where
the text lives and whether it can be edited for real.

# Alternatives Considered

**Leave `extract_<device>_device` as generated, since it is currently
"only a placeholder anyway."** Rejected: the placeholder status is
exactly the problem, not a mitigation -- it can never become anything
else while it is silently regenerated on every Save. The whole point of
the audit was to find content that is *currently* a stub but
*structurally* prevents ever becoming real.

**Fold the extraction procedure into the same file as the generated
metadata (`lvs/setup.tcl`), just skipping regeneration of that one
proc.** Rejected: `.tcl` file mixing generated and hand-authored
sections invites exactly the kind of accidental overwrite this ADR
exists to prevent (a future edit to `lvs_setup_tcl()` could easily
regenerate the whole file, including the "protected" section, without
anyone noticing). A separate file/directory makes the boundary
mechanically obvious.

**Audit scope**: every other exporter function was checked for the same
"generates executable logic from a template" pattern
(`drc_deck`, `pex_deck`, `lvs_boolean_rules_txt`, the layer/CSV
exporters). None matched:
- `drc_deck` maps design rules to KLayout's built-in `.width()`/
  `.space()`/`.enclosing()`/etc. -- there is exactly one canonical way to
  express each of these checks in KLayout DRC, unlike a compact model's
  equations or an extraction algorithm, both of which have many possible
  real implementations. `drc_deck` already refuses to generate checks it
  cannot canonically translate (`max_dimension`, `density_window`) and
  defers to hand-authoring for those.
- `pex_deck`'s `describe {}` and `lvs_setup_tcl`'s `describe_mapping`/
  `describe_*_composition` return fixed descriptive strings only, never
  algorithmic content.
- `lvs_boolean_rules_txt` takes `Device.boolean_overrides` (real,
  user-authored text) verbatim, falling back to a `FILL_THE_CORRECT_VALUE`
  placeholder -- it never derives a boolean expression itself.
- Magic `.tech` files and `libs.tech/openmempdk/netgen/openmempdk_setup.tcl`
  are not touched by the wizard at all.

# Consequences

**Repository organization.** `lvs/extraction/` is a new directory, one
`.tcl` file per native device. `lvs/setup.tcl` is unchanged in shape,
smaller in content (no more per-device procs).

**Interoperability.** No public interface changes; a tool integration
that sources `lvs/setup.tcl` for device metadata now additionally needs
to source `lvs/extraction/<device>.tcl` for the actual extraction
procedure, mirroring how a SPICE testbench already needs to `.include`
both a compact model's definition and its parameter card.

**Maintainability.** A device's extraction algorithm can now actually be
written and will persist; before this ADR it structurally could not.

**Correctness.** Removes the last discovered instance of the "generate
the how, not just the data" mistake from the wizard.

**Cost.** One more file and one more tab to know about; judged
necessary given the alternative was a structural dead end for ever
implementing real LVS extraction.

# Future Work

- No stub currently exists for `MEM1T1R`'s eventual native extraction
  (it remains `extraction_type: hierarchical`, per
  [[0003-device-recognition-rules]]); when/if a real selector model
  makes native extraction meaningful for it, its file would be created
  the same way, in `lvs/extraction/`.
- No automated test suite covers the wizard yet (inherited from prior
  ADRs' Future Work).
