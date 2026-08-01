# Session notes — resume point

Last updated: 2026-08-01.

This file exists so work on OpenMemPDK can pick up cleanly from a
different computer. It is a snapshot, not part of the PDK specification
— if it and the code/docs disagree, trust the code/docs (see ADR 0001's
specification hierarchy) and update this file.

## Where things stand

OpenMemPDK is a SKY130-style scaffold for a generic memristive PDK
(6-layer virtual process, 6 logical primitives, placeholder DRC/LVS/PEX).
This session's work was entirely about **tooling to author that
placeholder data consistently**, not about filling in real technology
values — those are still all placeholders on purpose (see
`docs/ADR/0001-project-philosophy.md`).

Repo: **https://github.com/rpicos-uib/OpenMemPDK** (private). This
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
    atomic action: `libs.tech/openmempdk/klayout/openmempdk.lyp`,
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

Traced every `.include`/instantiation chain a real tool run would
follow, rather than trusting the docs -- first with no EDA tools
available (static analysis + documentation research only), then with
real xschem/ngspice/Magic/KLayout/Netgen/OpenVAF (their install paths
were already in `~/.bashrc`, just not on `PATH` in the audit's shell),
which turned several "unverified, deferred" findings into confirmed
ones and let the deferred fixes actually be verified before landing.

**Fixed and verified against real tool builds:**
(1) `models/mem.spice` (defines `MEM_MODEL_TE_BE`) was never
`.include`d by `cells/{MEM,MEMANTI,MEM1T1R}/tests/test_*.spice` nor
`examples/{analog_programming,digital_memory,single_mem}/spice/*.spice`
-- fixed; all 12 real `.spice` files now run cleanly under real
ngspice. (2) Corner/Monte-Carlo parameter forwarding -- fixed
(model/wrapper `PARAMS:` now forward by reference instead of
hardcoding literals), verified with real ngspice across `tt`/`ff`/`ss`
for `MEM`/`MEMANTI`/`MEM1T1R`. Verifying it surfaced four more
independent, real ngspice bugs, all fixed: `limit(x,lo,hi)` silently
evaluates to `0` instead of clamping in this ngspice build (replaced
with `max(lo,min(hi,x))` -- `InitialState` now actually affects
simulation for the first time); `models/mc/mem.spice`'s
`'agauss(...)'`-with-expression-sigma gave `inf` (fixed: curly braces
+ precomputed literal sigma); `MEMSER`'s string-valued
`Orientation=VERTICAL` `PARAMS:` default crashed ngspice outright
(ngspice's `PARAMS:` doesn't support strings at all -- removed, it was
layout-only and unused in the equation); `MEMXBAR`'s zero-device
`.subckt` crashed ngspice's `.op` (an internal assertion) --
placeholder resistor added; `crossbar8x8.spice`'s invalid backslash
continuation + 16-node-vs-2-port mismatch -- rewritten to match
`crossbar32x32.spice`'s already-correct usage. Also: `MEM1T1R`'s
`.va` used `transition()`, which OpenVAF doesn't implement -- fixed
(unwrapped the expression); all 11 `.va` files now compile cleanly
with a real OpenVAF build (this ngspice-36 build itself confirmed does
NOT support OSDI, `>= 39` needed -- that part of the design remains
unverified). (3) Five of six devices' symbol `P`-line pin order didn't
match their `.subckt`'s positional port order -- fixed (pure reorder;
`test_symbol_format.py`'s stale snapshots updated). (6)
`libs.tech/openmempdk/extract/openmempdk_extract.tcl` was a dead,
unreferenced stub predating ADR 0006 -- removed. (7)
`openmempdk.lyt`'s `<connectivity>` block was a genuine XML parse
error (not a silent no-op as first guessed) -- fixed with KLayout's
real `layer,via,layer` connection syntax, confirmed loading cleanly.
`drc/rules.lydrc` had the wrong extension entirely (`.lydrc` dispatches
to KLayout's XML macro loader, not the DRC-DSL interpreter its content
needs) -- renamed to `drc/rules.drc`, every reference updated.

**Confirmed but deliberately left unresolved** (finding 4 turned out
far deeper than originally guessed -- not a syntax patch but a genuine
multi-plane technology redesign plus an unresolved `extract device`
class question; landing a guess here risked shipping another
plausible-but-wrong file, so it's recorded precisely instead):
`libs.tech/openmempdk/magic/openmempdk.tech` doesn't load in real
Magic 8.3 at all (predates the modern block-structured tech-file
format entirely); a working minimal skeleton and the real
`contact`/`compose` syntax are confirmed, but M1/MEMOX/M2 need
separate Magic planes to represent their real overlapping layout
geometry, and whether `device capacitor` or `device subcircuit`
correctly extracts `MEM` is still open. `lvs/setup.tcl` sources
cleanly under real Netgen but calls none of its real LVS API
(`lvs`/`equate`/`permute`/`property`, confirmed present) -- blocked on
the Magic work above. No digital-domain test artifact exists at all
(Yosys/Icarus Verilog not installed here either, so unverified).

See `docs/ADR/0008-eda-toolchain-coherence-audit.md` for the full
findings, exact error messages, and Future Work -- in particular
finding 4's Context/Decision sections are the concrete spec for
whoever picks up the Magic tech-file redesign next.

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

## How to resume

```
git clone https://github.com/rpicos-uib/OpenMemPDK.git
cd OpenMemPDK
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
