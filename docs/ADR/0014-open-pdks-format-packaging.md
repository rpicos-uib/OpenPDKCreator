# Title

Packaging `libs.ref/`: Exporting the Wizard's Data as a Real, Installable open_pdks-Format PDK

# Status

Accepted

# Date

2026-08-12

# Context

The project's own stated arc is: the wizard lets a user *author* technology
data (layers, devices, compact models, parameters), and the final step
should be *saving that data using the real open_pdks format* -- the actual
on-disk convention real open-source PDKs (SkyWater sky130, GlobalFoundries
gf180mcu, IHP SG13G2) ship in, so that a real EDA tool pointed at
`$PDK_ROOT/openmempdk/` finds everything exactly where it expects, the same
way it would for `sky130A`.

This step was already anticipated, and already confirmed missing, by this
repository's own earlier documentation, not just informally:
`libs.ref/README.md` says *"This directory is reserved for packaged
reference libraries and view bundles... `libs.ref/` documents the library
namespace that future tools and releases should export"*;
`libs.ref/openmempdk_pr/README.md` says *"The authoritative source content
currently remains under `cells/`"*; `docs/repository-structure.md` itself
labels `libs.ref/` as *"Reference library packaging placeholders."* Before
this ADR, `libs.ref/openmempdk_pr/` contained nothing but those two READMEs.
`scripts/pdk_wizard/exporters.py` -- the wizard's existing "generate
downstream files from the authored data" mechanism -- only ever reads
`rules_db/*.yaml` and writes derived artifacts under `libs.tech/openmempdk/`,
`drc/`, `pex/`, `lvs/`, and `docs/foundry_handoff_template/`; it never
touches `cells/`, `models/`, or `libs.ref/` at all.

`docs/foundry_handoff_template/` is a different, unrelated concept --
foundry-owned *input* requirements (what OpenMemPDK needs *from* a real
foundry to replace its placeholders), not PDK *output* packaging (what this
repository hands *to* a real tool). This ADR does not touch it.

**Real open_pdks structure**, confirmed directly against
`fossi-foundation/open-pdks`'s own README and the real, published
`fossi-foundation/skywater-pdk-libs-sky130_fd_pr` repository (not assumed):

```
<pdk-variant>/
├── libs.doc, libs.qa
├── libs.ref/<family>_<tag>/{cdl,gds,lef,lib,mag,maglef,spice,verilog,xschem}/
│     files named <family>_<tag>__<cell>[__<corner>].<ext>
└── libs.tech/<tool>/...
```

`libs.tech/openmempdk/` already exists and is already consumed directly, via
absolute paths, by every `examples/*/run.sh` script in this repository (e.g.
`tech load $REPO_ROOT/libs.tech/openmempdk/magic/openmempdk.tech -override`)
-- it is out of scope here; this ADR is only about the missing `libs.ref/`
side.

**Two real things were verified against a real Magic 8.3.678 build before
committing to this design**, since packaging necessarily means *renaming*
files, and this repository's own history (ADR 0008, 0011, 0013) has
repeatedly found real tool behavior differs from what seems obvious:

1. Copying `cells/MEM/layout/mem.mag` to a differently-named file and
   loading it in Magic assigns the cell whatever name matches the new
   file's basename (Magic derives cell identity from the file it was loaded
   from, not from anything inside the file) -- but extraction still
   correctly emits `X0 TE BE MEM`, because `openmempdk.tech`'s
   `device csubcircuit MEM M2 M1` rule matches on *geometry*, not on the
   containing cell's own name. Renaming is safe for a standalone device.
2. Hierarchical devices are not automatically safe: `grep -n "^use "
   cells/*/layout/*.mag` shows every hierarchical device's layout
   references its `MEM` sub-cell by the literal name `mem` (e.g.
   `cells/MEM1T1R/layout/mem1t1r.mag`: `use mem mem_0`). A naive
   copy-and-rename of both files breaks that reference (Magic looks for a
   file named `mem.mag` to resolve the sub-cell, which would no longer
   exist in the packaged tree under that name). Verified fix: rewrite the
   `use mem ` line to `use openmempdk_pr__mem ` in the packaged copy. Real
   Magic then loads and extracts the renamed hierarchy correctly:
   ```
   .subckt openmempdk_pr__mem TE BE
   X0 TE BE MEM
   .ends
   Xmem_0 BL SL openmempdk_pr__mem
   ```
   `grep`ping every `cells/*/layout/*.mag` confirms `mem` is the *only*
   sub-cell name ever referenced this way in this repository today (only
   `MEM1T1R`, `MEMPAR`, `MEMXBAR` instantiate a sub-cell at all; `MEMSER`
   and `MEMANTI`'s layouts are still flat placeholders, per ADR 0011's
   documented `M1`<->`M2` via-bridge blocker).

**Three more real rewrite needs were found only by actually running a full,
packaged-tree-only simulation end to end** (not by inspecting each format
in isolation, which is what the paragraph originally here claimed -- wrong,
left as a record of the mistake rather than silently corrected away):

3. `.subckt`/`module`/`cell(...)` names inside SPICE/Verilog-A/Verilog/
   Liberty files are indeed independent of their own containing filename
   (confirmed: `cells/MEM/spice/mem.spice`'s `.subckt MEM ...` derives no
   name from `mem.spice`). But real xschem's `@symname` -- confirmed by
   actually netlisting a packaged `xschem/openmempdk_pr__mem.sym` -- *does*
   derive the instantiation name from the symbol *file's* basename, giving
   `x1 TE BE openmempdk_pr__mem ...`. Left unrewritten, the packaged
   `spice/openmempdk_pr__mem.spice` still says `.subckt MEM`, a real,
   silent mismatch that would only surface as a broken simulation, not an
   error at packaging time. Fixed: `.subckt <NAME>`/`.ends <NAME>` and any
   bare `<NAME>` token on an `X...` instantiation line are rewritten to
   `openmempdk_pr__<name lowercased>` whenever `<NAME>` is a real device
   name (checked against the six real device IDs, so this can't misfire on
   an unrelated token). Verified against every real
   `cells/*/spice/*.spice`: only `MEM1T1R` and `MEMANTI` actually
   instantiate another device (`MEM`) this way -- `MEMPAR`/`MEMSER`/
   `MEMXBAR` use closed-form lumped-conductance formulas with no
   sub-instance at all.
4. `cells/MEM1T1R/spice/mem1t1r.spice` and `cells/MEMANTI/spice/memanti.spice`
   both really do `.include "../../MEM/spice/mem.spice"` -- a real,
   per-device-nested relative path that has no meaning once packaged into
   a flat `libs.ref/openmempdk_pr/spice/` directory. First real end-to-end
   simulation attempt against the packaged tree failed exactly here:
   `Error: Could not find include file ../../MEM/spice/mem.spice`. Fixed:
   any `.include "<path ending in >/<Device>/spice/<tag>.spice"` is
   rewritten to the bare packaged filename (`.include
   "openmempdk_pr__mem.spice"`), correct because the packaged directory is
   flat -- a real, previously-untested assumption of this design, now
   verified.
5. `models/mem.spice` and `cells/MEM/spice/mem.spice` were found, while
   inspecting this script's own first real output, to collide: both
   packaged to the same destination filename (`openmempdk_pr__mem.spice`),
   with `models/mem.spice` (the equations, `.subckt MEM_MODEL_TE_BE`)
   silently overwriting the real public wrapper (`.subckt MEM`) written
   moments earlier by the device-view pass. Fixed by giving the
   model-equations/parameter-card packaging its own, distinct `__model`
   middle token (`openmempdk_pr__mem__model.spice`,
   `openmempdk_pr__mem__model__tt.corner.spice`, ...), and
   `scripts/export_open_pdks.py` now raises immediately if `export_all()`
   ever produces two entries for the same destination path again, rather
   than silently letting one clobber the other.

`extracted/*.tcl` files (e.g. `cells/MEM1T1R/extracted/mem1t1r.tcl`) really
are pure hand-written commentary -- every line is a `#` comment, no
executable Tcl, no cell-name references -- so they need no rewrite.
`symbol/*.sym` files are standalone component definitions with no internal
cross-symbol reference, so only the copy+rename step applies to them, no
content edit.

**Real, full simulation verified purely against the packaged tree** after
all five fixes above: `X0 WL BL SL openmempdk_pr__mem1t1r` (real
`.tran ... uic`, real ngspice, `.include`ing only files under
`libs.ref/openmempdk_pr/spice/`) gives `i(vbl)=-4.99748e-10` A; the same
check against `openmempdk_pr__memanti` gives `i(vte)=-1.98020e-06` A --
both real, plausible values, confirming the packaged tree isn't just
individually-loadable files but an actually-simulatable whole.

# Decision

**`scripts/export_open_pdks.py`** (new, standalone, dependency-free,
matching `scripts/eda_tools.py`'s and `scripts/check_cell_coherence.py`'s
existing shape -- no wizard import, runnable on its own):

- Discovers the device list the same way `check_cell_coherence.py`'s
  `all_device_ids()` already does: every `cells/<Device>/` with a `spice/`
  subdirectory. No hardcoded device list.
- For every device and every view with real content, copies it into
  `libs.ref/openmempdk_pr/<packaged-view>/openmempdk_pr__<device
  lowercased>[__<corner>.corner].<ext>`:

  | `cells/` view | packaged view dir |
  |---|---|
  | `layout/*.mag` | `mag/` (plus the `use mem ` -> `use openmempdk_pr__mem ` rewrite) |
  | `symbol/*.sym` | `xschem/` |
  | `spice/*.spice` | `spice/` |
  | `veriloga/*.va` | `veriloga/` |
  | `verilog/*.v` | `verilog/` |
  | `liberty/*.lib` | `lib/` |
  | `lef/*.lef` | `lef/` |
  | `extracted/*.tcl` | `extracted/` |
  | `tests/*` | `tests/` |

  plus `models/mem.spice`/`models/mem.va` and each
  `models/<corner>/mem.{spice,va}` into `spice/`/`veriloga/` as
  `openmempdk_pr__mem.{spice,va}` / `openmempdk_pr__mem__<corner>.corner.{spice,va}`.
- Every packaged file is a **real, regenerated copy, never hand-edited** --
  the same discipline `exporters.py` already applies to every one of its
  own outputs. Where the format supports comments (SPICE `*`, Verilog-A/
  Verilog `//`, Liberty `/* */`, the `extracted/` commentary's own `#`), a
  `GENERATED FILE -- regenerate with scripts/export_open_pdks.py, do not
  hand edit` header is prepended. `.mag`/`.sym` files are copied verbatim
  (their formats have strict, position-sensitive headers this repository
  has already found Magic to be fragile about, ADR 0013) -- a sibling
  `libs.ref/openmempdk_pr/{mag,xschem}/README.md` documents the same
  instead.
- `--clean` removes any packaged file whose real source no longer exists,
  so the packaged tree can never silently drift ahead of `cells/`/`models/`.
- No wizard GUI integration in this pass -- a real, working, independently
  runnable script first, exactly the path `eda_tools.py` and
  `check_cell_coherence.py` both already took; wiring a "Package" action
  into the wizard is real Future Work, not bundled in here.

**`scripts/check_cell_coherence.py` gains a packaged-tree verification
tier**, reusing its existing real-Magic/real-xschem invocation helpers
rather than duplicating them: for the native device (`MEM`) and at least
one hierarchical device (`MEM1T1R`), it actually loads/extracts the
*packaged* `libs.ref/openmempdk_pr/mag/*.mag` files with a real Magic run
and confirms the extracted netlist still names the right device class, and
netlists a packaged `xschem/*.sym` with real xschem to confirm pin
names/order survive packaging. Skips cleanly, matching every other tier,
when Magic/xschem aren't on `PATH`.

**Real copies, not symlinks** -- decided directly: survives being
distributed as a plain archive without needing symlinks preserved, and is
treated exactly like every other generated artifact in this repository
(regenerate, never hand-edit, `--clean` removes stale output) rather than a
different, harder-to-reason-about kind of file.

# Alternatives Considered

**Symlinks into `libs.ref/`** instead of copies. Real open_pdks itself
explicitly permits this ("Symbolic links are permitted within the PDK file
structure to enable the sharing of common files"), and it would give
zero-drift-by-construction (impossible to edit a stale copy by mistake).
Rejected directly: copies survive a zipped/non-symlink-aware distribution
of the repository, and this repository already has an established,
well-understood convention for "derived, regenerate-don't-edit" files
(every `exporters.py` output) that copies fit into exactly, without
introducing a second kind of generated-artifact discipline.

**Reusing `docs/foundry_handoff_template/`** for this instead of a new
`libs.ref/` population step. Rejected: that package is deliberately scoped
to foundry-owned *inputs* OpenMemPDK needs to receive (process definition,
physical rules, extraction data -- see
`docs/foundry-information-requirements.md`'s own opening lines), an
entirely different audience and direction (inbound) from packaging this
repository's own already-authored content for consumption by a real tool
(outbound). Conflating the two would blur a distinction worth keeping.

**Auto-generating `libs.ref/` content by re-deriving it from `rules_db/`**,
the same way `exporters.py`'s other outputs work. Rejected: the actual
content being packaged (compact models, extraction procedures, layouts,
symbols) is real, hand-authored text by design (ADR 0004, 0005, 0006,
0013) -- `libs.ref/` packaging only ever *copies and renames* that existing
content into the standard location, it never generates new technical
content the way, say, `drc/rules.drc` is generated from `rules_db/design_rules.yaml`.

**Wiring a wizard "Package" button in the same pass.** Considered and
deferred, matching direct user preference this session: get a real,
independently-verified script working first (the same path
`eda_tools.py`/`check_cell_coherence.py` both took before any wizard tab
wrapped them), wire the wizard afterward as a separate, real fast-follow.

# Consequences

**Advantages.** OpenMemPDK now has a real, populated, standard-shaped
`libs.ref/openmempdk_pr/` tree -- the concrete missing "last step" between
"the wizard lets you author technology data" and "a real tool can consume
this PDK the way it would consume sky130." `scripts/check_cell_coherence.py`'s
new tier closes the same kind of silent-drift gap ADR 0008/0012 already
found and fixed once for the source `cells/` views, now extended to the
packaged output too.

**Disadvantages.** The packaged tree is not yet a complete, installable
open_pdks PDK variant -- `libs.doc/`, `libs.qa/`, and `libs.tech/`'s
literal `libs.tech/<tool>/` (vs. this repository's current
`libs.tech/openmempdk/<tool>/`) flattening are all real, understood gaps,
deliberately left as Future Work rather than attempted in the same pass.
`MEMSER`/`MEMANTI`'s layouts remain flat placeholders (ADR 0011's
`M1`<->`M2` blocker), so their packaged `.mag` files carry the same
limitation the source files already have -- packaging does not fix that,
only reflects it faithfully.

**Impact on interoperability/extensibility.** Establishes, for the first
time with real verification, the actual mechanical difference between
"a device's own views under `cells/`" (the authoring source of truth) and
"the same content under `libs.ref/openmempdk_pr/`" (the real,
tool-consumable installed form) -- and the one real content transformation
(the `.mag` sub-cell-reference rewrite) needed to bridge them for
hierarchical devices. Future new devices automatically get packaged
correctly as long as they follow the same `cells/<Device>/<view>/<tag>.<ext>`
convention every existing device already does; no per-device special-casing
was needed.

# Future Work

- ~~Wire a real "Package as open_pdks" action into the wizard~~ -- done:
  the Toolchain tab's toolbar gained a "Package as open_pdks..." button
  (plus an "Also remove stale files" checkbox for `--clean`), calling
  `export_open_pdks.export_all()`/`clean_stale()` in-process -- the same
  footing as `exporters.export_all()` in `File > Save`, not a subprocess
  like Install/Launch, since packaging involves no external tool. Real,
  live-driven verification (not just the mocked GUI tests): constructed
  the actual `WizardApp` against this repository's own real files,
  clicked through to the real button's handler, confirmed the real
  status-bar message and that the regenerated `libs.ref/openmempdk_pr/`
  content is byte-identical to what was already committed (`git status`
  clean afterward).
- `libs.doc/`, `libs.qa/`, and whether `libs.tech/openmempdk/` should
  eventually flatten to a literal `libs.tech/<tool>/` to match real
  open_pdks exactly -- a separate, larger, breaking-path change (it would
  require updating every `examples/*/run.sh` script's absolute paths)
  intentionally out of scope here.
- ~~A real, full layout-to-simulation consumption example purely from the
  packaged tree~~ -- done:
  `examples/mem_packaged_layout_to_simulation/`. Building it surfaced one
  more real, verified gap this ADR's own Context didn't anticipate:
  `libs.tech/openmempdk/magic/openmempdk.tech`'s extraction rule
  hardcodes the bare device-class name `MEM` (that file was correctly
  kept out of this ADR's renaming scope), but the packaged
  `spice/openmempdk_pr__mem.spice` defines `.subckt openmempdk_pr__mem`
  -- combining the two directly fails
  (`Error: unknown subckt: x0 te be mem`, confirmed for real). The
  example's `run.sh` adds a small, documented bridge subckt mapping the
  extraction rule's hardcoded target onto the packaged, renamed public
  wrapper. With that bridge, the packaged tree reproduces
  `examples/mem_layout_to_simulation/`'s own value exactly
  (`i(vte)=-9.90099e-07`), real confirmation of electrical equivalence,
  not just structural similarity.
- Real `PDK_ROOT`/`PDK`-style environment-variable resolution (rather than
  hardcoded absolute paths) -- the packaged `spice/` includes are already
  relocatable (bare filenames within the flat packaged directory, fixed
  during this ADR's own verification), but nothing yet substitutes a real
  `$PDK_ROOT` variable the way a genuinely installed open_pdks PDK would.
- Once `MEMSER`/`MEMANTI`'s real layouts exist (ADR 0011's Future Work),
  re-verify the `.mag` sub-cell rewrite still covers whatever new `use`
  references they introduce.
