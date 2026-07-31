# Title

Compact-Model Linkage: Device-to-Model Selector, with Model Definitions
and Parameter Cards Kept as Separate Real Text

# Status

Accepted

# Date

2026-07-31

# Context

Every primitive cell (`cells/<PRIMITIVE>/`) has a set of views --
`layout`, `symbol`, `spice`, `veriloga`, `verilog`, `liberty`, `tests` --
per [[0001-project-philosophy]]. Separately, `models/<corner>/` (tt, ff,
ss, mc) holds the compact-model implementation each device's electrical
views are meant to link to. A contributor asked directly how a compact
model attaches to a device, and how to edit that link.

**This ADR went through four drafts, each rejected in review before
acceptance.** The history is kept because each rejection narrows in on
the same real distinction, from a different angle:

1. **Draft 1** hard-coded the repository's one placeholder parameter set
   (`Ron`, `Roff`, ...) as a single "canonical" list shared by every
   device, regardless of what compact model it actually used.
2. **Draft 2** replaced that with a `schema.MODEL_FAMILIES` registry --
   each family declaring its own parameters -- plus Python code that
   generated each family's SPICE/Verilog-A equations. This required the
   *wizard itself* to hard-code every possible compact model's physics
   in Python, which cannot generalize, and it also tied a model choice
   to a specific physical LVS layer for one worked example, conflating
   two independent facts (what a device looks like under LVS, and what
   equations describe it electrically).
3. **Draft 3** corrected both of those by making `models/<corner>/
   <name>.{spice,va}` real, hand-authored text again (as they originally
   were, before draft 1), with a single small `rules_db/device_models.
   yaml` selector recording which named model a device uses. This was
   much closer to correct, but still conflated **the model** (a named
   set of equations) with **the model card** (a named set of parameter
   values) into the same per-corner file: `models/tt/mem.spice`
   contained *both* the `.subckt`/equations *and* the `tt`-specific
   numeric values, and `models/ff/mem.spice` duplicated the same
   equations again with different numbers, and so on for every corner.
   A model card, properly, holds **only** parameter values -- no
   equations, no topology -- so that a device is linked to *the model*
   (corner-independent, one copy of the equations) and a corner
   supplies *only the numbers* that model's parameters take.
4. **Draft 4 (this ADR)** separates these into two kinds of file with
   two separate wizard tabs, described below.

Each draft was caught and corrected in the same review cycle, by the
same reviewer who requested the feature, before being accepted as
final.

# Decision

**The selector is unchanged from draft 3**:
`rules_db/device_models.yaml` (`DeviceModel`, the Device Models tab) is
the only `rules_db/` involvement -- one record per device, `device_id`
and `model` (a plain string naming a model), plus the usual provenance
fields. A device's physical layer stack (`Devices` tab,
`rules_db/devices.yaml`) remains completely independent of this choice.

**A "model" is now split into two kinds of real, hand-authored text,
corresponding to two different wizard tabs:**

1. **Model definition** (`models/<name>.spice`, `models/<name>.va` --
   the **Models** tab, `gui/models_view.py`) -- the equations: a
   `.subckt`/`module` definition with the model's parameter *names* (and
   illustrative, non-authoritative default values, since SPICE syntax
   requires *some* default token). There is exactly one of these per
   model, corner-independent by construction, because the physics does
   not change between corners -- only the numbers do.
2. **Parameter cards** (`models/<corner>/<name>.spice`,
   `models/<corner>/<name>.va`, for `corner` in `models.CORNERS`
   = `tt`/`ff`/`ss`/`mc` -- the **Parameter Cards** tab,
   `gui/parameter_cards_view.py`) -- values only: SPICE `.param`
   statements (or, for the Verilog-A side, `` `define `` macros as a
   documented value reference), with **no** `.subckt`/`module`, no
   `analog begin`, no topology of any kind. A card's whole job is to
   supply numbers for the model's already-defined parameters.

Combining the two at simulation time is standard SPICE practice:
`.include` both the model definition and the desired corner's card, then
instantiate the model, forwarding the card's `.param` values as the
instance's parameter overrides (exactly what
`cells/MEM/spice/mem.spice`'s existing `XCORE` wrapper already does).

**Monte Carlo needs no special equation path.** The `mc` card expresses
variability as a jittered *value* -- `.param Ron = 'agauss(10k,
10k*SigmaRon, 3)'` -- directly in the card, using SPICE's standard
inline `agauss()`. The model definition is completely unaware of Monte
Carlo; it just uses `Ron` like any other parameter. This is a direct
consequence of properly separating equations from values: once a card
is "values only," a statistically-varying value is still just a value.
(No equally simple Verilog-A idiom was found for the same trick in a
`` `define ``-only card; the `mc` Verilog-A card documents the intended
nominal value and sigma with an explicit TODO instead of guessing at an
unverified simulator-specific RNG call.)

`project_io.discover_model_names()` scans `models/*.{spice,va}`
(directly under `models/`, non-recursive) for the set of defined model
names -- a model "exists" once it has a definition, independent of
which corners have cards yet.

# Alternatives Considered

**Keep draft 3's single per-corner file containing both equations and
values.** Rejected: see Context (3). This still duplicated equations
across every corner, exactly the drift risk this whole ADR exists to
close, just with the numbers now also editable as plain text.

**Keep draft 2's schema-driven, Python-generated equations.** Rejected:
see Context (2). No parameter schema can generalize "here are a real
model's equations."

**Store parameter cards as YAML (a `rules_db/*.yaml` file) instead of
plain `.param`/`` `define `` text.** Rejected: a card's entire content is
the literal text a simulator reads (or, for Verilog-A, a documented
value reference); wrapping it in YAML would reintroduce exactly the
data-to-text generation step this ADR removes, for no benefit.

**Give Verilog-A Monte Carlo cards a real statistical-injection idiom
(e.g. `$rdist_normal`).** Rejected for now, consistent with draft 3:
Verilog-A's RNG idioms are simulator-specific enough that a guessed
implementation risked shipping plausible-looking but incorrect code. An
honest TODO with the intended sigma documented was judged safer.

**Merge the Models and Parameter Cards tabs into one, with a toggle.**
Rejected: the whole point of this ADR is that these are two different
kinds of artifact (equations vs. values) edited at different times for
different reasons (fixing physics vs. re-fitting a corner); keeping them
as two tabs makes that distinction visible in the UI itself, not just in
documentation.

# Consequences

**Repository organization.** `models/<name>.spice` and `models/<name>.va`
are new, top-level-under-`models/` files (the equations); the existing
`models/<corner>/<name>.{spice,va}` files are rewritten to contain only
`.param`/`` `define `` value statements, no equations.
`rules_db/device_models.yaml` is unchanged from draft 3.

**Interoperability.** The internal model name (`MEM_MODEL_TE_BE`) and
the public wrapper (`cells/MEM/spice/mem.spice`'s `MEM`) are unchanged;
a testbench now needs to `.include` two files (the model, then a card)
instead of one, which is the standard way real corner libraries are
consumed.

**Maintainability.** Fixing or improving a model's equations is a
single edit (`models/<name>.spice`/`.va`); re-fitting a corner's numbers
never touches the equations at all. Monte Carlo variability lives
entirely in its card, with no special-cased equation branch to keep in
sync with the deterministic corners' equations.

**Correctness.** Removes the equation-duplication risk that even the
"real text" draft 3 still had: a bug fix to the model's physics now
needs to happen exactly once, not once per corner.

**Cost.** A model is now two files instead of one before it can be
simulated at all (the definition, plus at least one card); this is
judged the correct tradeoff, since it mirrors how real compact-model
libraries and process-corner decks are actually organized and
distributed.

# Future Work

- No mechanical check exists that a model's cards actually contain only
  values (no stray `.subckt`, no `analog begin`) -- this is currently a
  convention enforced by review, not tooling.
- `cells/<device>/{spice,veriloga,verilog}` wrapper defaults remain
  hand-maintained and can drift from whichever model/card combination a
  device is actually simulated with; there is no mechanical check for
  this either.
- A completeness indicator (e.g. in the Overview tab) for "this model
  has a definition but no `tt` card yet" is a reasonable future addition
  once there is more than one real model in the repository.
- No automated test suite covers the wizard yet (inherited from `0002`'s
  and `0003`'s Future Work).
