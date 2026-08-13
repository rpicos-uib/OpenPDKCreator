# Title

Renaming the Project: `OpenPDKCreator` Is the Tool, `openmempdk` Is the Demo PDK It Ships

# Status

Accepted

# Date

2026-08-13

# Context

The repository started as, and was named for, a single memristor PDK
scaffold (`OpenMemPDK`). It has since grown well past that: `rules_db/`,
the PDK Wizard GUI (`scripts/pdk_wizard/`), `scripts/eda_tools.py`,
`scripts/export_open_pdks.py`, and `scripts/check_cell_coherence.py` are
all generic PDK-authoring and packaging infrastructure -- none of them
are memristor-specific, and none of them read `rules_db/`'s device
schema, layer schema, or extraction schema as anything more specific
than "a PDK's data". The project has become a PDK-*creation* tool that
happens to ship one real, worked-example PDK (a generic memristive
technology), not a single-purpose memristor PDK repository.

**A real, repository-wide inventory of every `OpenMemPDK`/`openmempdk`
occurrence** (a dedicated survey across code, docs, LaTeX, and this
repository's own Claude persistent-memory notes) found that the project's
own documentation does not currently distinguish these two things at
all -- it describes the tool and the demo PDK as the same entity
throughout. Two concrete, verbatim examples:

- `README.md` (before this ADR): *"OpenMemPDK is an open-source process
  design kit for a **generic memristive technology** aimed at research,
  education, and early prototyping."* This asserts the whole repository
  *is a PDK* -- true of the demo content, false of the wizard/toolchain
  infrastructure that authors it.
- `docs/naming-conventions.md` (before this ADR) declared, with no
  further distinction:
  ```
  - Repository name: `openmempdk`
  - Project name: `OpenMemPDK`
  - Primitive library name: `openmempdk_pr`
  ```
  treating "repository" and "project" as interchangeable names for the
  same single thing.

This conflation is real, not cosmetic: `CLAUDE.md`'s own PROJECT VISION
states *"OpenMemPDK should become for memristive technologies what
Sky130 became for open CMOS"* -- comparing the whole project to Sky130, a
specific real PDK, when the project's own toolchain (the Wizard,
`export_open_pdks.py`, `check_cell_coherence.py`) is already
architecturally technology-agnostic.

**What does NOT need to change.** The same survey found that every
on-disk file or directory already named `openmempdk`
(`libs.tech/magic/openmempdk.tech`, `libs.tech/klayout/openmempdk.lyp`,
`libs.ref/openmempdk_pr/` and every `openmempdk_pr__<device>...` packaged
filename, the Magic-internal tech name `openmempdk` baked into
`openmempdk.tech`/`openmempdk.magicrc`, the `LIBRARY_NAME = "openmempdk_pr"`
constant in `export_open_pdks.py`/`check_cell_coherence.py`) is real
**demo-PDK identity**, not tool identity -- none of it needs renaming.
`openmempdk` is a real, specific, six-layer generic memristive PDK this
repository ships and continues to develop as its flagship worked example;
it deserves to keep its own name, the same way Sky130 keeps its name
regardless of which tool (open_pdks, a given EDA vendor's flow) is used
to build or consume it.

**The repository's own top-level directory should also keep the name
`openmempdk`**, not become `openpdkcreator/`. Two real, concrete reasons,
not a style preference:

1. `scripts/start_eda_container.sh` hardcodes the container's launch
   working directory as `/foss/designs/openmempdk`, and every
   `tutorial/sim/*` fixture (`.spice`, `.sch`, `.tcl`, `plot_*.py`)
   hardcodes the same absolute `/foss/designs/openmempdk/...` prefix.
   The container's bind mount source is the monorepo's parent `PDK/`
   directory (confirmed via `podman inspect`), so these absolute paths
   track whatever the checked-out subdirectory happens to be named --
   renaming it would silently break all of them.
2. [ADR 0014](0014-open-pdks-format-packaging.md) and
   [ADR 0015](0015-flatten-libs-tech.md) already document, as their own
   real architectural rationale, that *"this repository's root already
   plays the role a real installed `$PDK_ROOT/sky130A/` would"* -- the
   repo root double-duties as `openmempdk`'s own `$PDK_ROOT` entry,
   matching real open_pdks convention. A GitHub repository's *name* does
   not need to match its checked-out tree's root directory name at all,
   so there is no real benefit to breaking this already-documented
   analogy: the repo is named `OpenPDKCreator` on GitHub, while the
   checked-out tree still serves, internally, as `openmempdk`'s own
   `$PDK_ROOT`.

   A real consequence worth stating explicitly: `git clone
   https://github.com/rpicos-uib/OpenPDKCreator.git` on its own would
   check out into a directory named `OpenPDKCreator` (git's own
   default), not `openmempdk` -- silently reintroducing the exact
   breakage this decision avoids. `session.md`'s own "How to resume"
   instructions clone with an explicit target directory name
   (`git clone <url> openmempdk`) for this reason; anyone reproducing
   the container-based workflow from a fresh clone needs to do the same.

# Decision

1. **The project/tool is renamed `OpenPDKCreator`.** This is the name
   used for: the GitHub repository (`rpicos-uib/OpenPDKCreator`,
   renamed from `rpicos-uib/OpenMemPDK`), document titles and authorship
   (`tutorial/walkthrough.tex`, `tutorial/slides.tex`), the PDK Wizard's
   own window title and About text (`scripts/pdk_wizard/gui/app.py`),
   and every piece of prose across `README.md`, `CLAUDE.md`, `docs/`,
   `session.md`, `TODO.md`, `CHANGELOG.md`, and the ADRs that describes
   the tool/project itself (its mission, its GUI, its GitHub identity,
   its toolchain-checking capability) rather than the demo PDK's own
   technology.

2. **`openmempdk` remains the name of the demo memristor PDK** this tool
   ships and continues to develop: every technology file
   (`libs.tech/*/openmempdk*`), every packaged artifact
   (`libs.ref/openmempdk_pr/...`), the Magic-internal tech identifier,
   and every piece of prose that describes this specific PDK variant's
   own layer stack, devices, or generated `drc`/`lvs`/`pex` decks. None
   of these files or identifiers are renamed.

3. **The top-level repository directory keeps the name `openmempdk`**,
   for the two concrete reasons in Context above.

4. **Sentences that conflated the two are rewritten, not
   find-and-replaced**, so the result states something true. `README.md`
   and `docs/naming-conventions.md` are rewritten to introduce
   `OpenPDKCreator` as the tool and `openmempdk` as the demo PDK it
   ships, as two distinct, named things. `CLAUDE.md`'s PROJECT VISION
   line is reworded to preserve its ambition while fixing the
   conflation: `OpenPDKCreator` ships `openmempdk` as its flagship demo
   PDK, and `openmempdk` should become for memristive technologies what
   Sky130 became for open CMOS -- not `OpenPDKCreator` itself, which is
   the tool, not a PDK.

5. **Historical/provenance content is left untouched.** `CLAUDE.md`'s
   own "PROJECT STRUCTURE" section (explicitly marked as the original
   bootstrap-prompt aspiration, "kept for provenance... should not be
   treated as current") and `.github/copilot-instructions.md` (the
   literal original bootstrap prompt) both predate this distinction
   entirely and describe what the project *used to be conceived as*, not
   its current state -- renaming them would misrepresent history rather
   than correct it.

# Alternatives Considered

**Renaming the demo PDK too** (e.g. to some generic non-memristor-specific
name). Rejected directly, per explicit project-owner decision: `openmempdk`
is a real, specific memristor PDK, architecturally distinct from the tool
that authors it, the same way Sky130 is a specific PDK independent of
whichever tool builds it. Renaming it would also touch every already
real-tool-verified filename and packaged artifact in the repository for
no benefit.

**Renaming the top-level directory to `openpdkcreator/`** to match the
tool's new name. Rejected: breaks the container's hardcoded
`/foss/designs/openmempdk` working directory and every `tutorial/sim/*`
fixture's hardcoded absolute path (real, concrete bugs, not
hypothetical), and discards the already-documented `$PDK_ROOT`-analogy
rationale from ADR 0014/0015 for no real benefit, since the GitHub repo's
name is independent of the checked-out tree's root directory name.

**Leaving the conflation as-is and only renaming the GitHub repo.**
Rejected: the survey's central finding is that the conflation produces
literally false statements once "OpenMemPDK" is treated as two different
things with two different names (e.g. "OpenPDKCreator is a process
design kit for a generic memristive technology" would be a false claim
about the tool). A rename that leaves this conflation in the prose is
worse than no rename at all.

# Consequences

**Advantages.** The repository's own documentation now correctly
distinguishes "the tool that authors PDKs" from "the specific memristor
PDK it ships and demonstrates with" -- a real architectural clarification
this repository's own growth had already outpaced its documentation on,
not just a branding update. Future PDK variants (a ReRAM- or
CBRAM-specific technology, say) have a clear place to live without
further identity confusion: they would be additional demo PDKs
`OpenPDKCreator` ships, the same way `openmempdk` is today.

**Disadvantages.** A real, repository-wide prose change touching dozens
of files, several of which needed genuine rewriting (not just
substitution) to state something true after the split -- more disruptive
than a purely mechanical rename would have been, but the alternative
(mechanical substitution) would have shipped false claims.

**Impact on interoperability/extensibility.** None on the technical
toolchain: no file, directory, Python identifier, or packaged artifact
that a real EDA tool reads was renamed -- every `tech load`, `.include`,
`use <subcell>`, and packaged filename this repository's examples and
tests depend on is unchanged. The renamed GitHub repository URL is the
only externally-visible technical change, and GitHub's own rename
redirect keeps the old URL resolving.

# Future Work

- A handful of real, hand-authored comment headers in demo-PDK source
  files (e.g. `cells/MEM/spice/mem.spice`'s `* OpenMemPDK MEM primitive`,
  `models/mem.spice`, several `examples/*/spice/*.spice` files) and
  generated-file banners (`exporters.py`'s `GENERATED_NOTICE`,
  `export_open_pdks.py`'s header) still capitalize `OpenMemPDK` rather
  than the demo PDK's canonical lowercase `openmempdk`. Purely cosmetic
  (comments, never read by a tool) and deliberately left alone here to
  avoid touching already real-tool-verified source files for no
  functional benefit -- worth a follow-up pass if full consistency
  matters more than the risk of re-touching verified content.
- If a second demo PDK (a different memristive technology, or a
  different device family entirely) is ever added, this ADR's split is
  the model to follow: it gets its own real name, distinct from both
  `OpenPDKCreator` and `openmempdk`, living alongside `openmempdk` under
  the same tool.
- `docs/naming-conventions.md`'s restructured "Repository naming"
  section is the authoritative reference for this split going forward;
  keep it in sync if either name changes again.
</content>
