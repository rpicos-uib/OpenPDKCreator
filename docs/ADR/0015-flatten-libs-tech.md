# Title

Flattening `libs.tech/`: Dropping the Redundant `openmempdk/` Nesting to Match Real open_pdks

# Status

Accepted

# Date

2026-08-13

# Context

[ADR 0014](0014-open-pdks-format-packaging.md) (packaging `libs.ref/` in
the real open_pdks format) deliberately left `libs.tech/openmempdk/` out
of scope, flagging it as real, separate Future Work: it should
"eventually flatten to a literal `libs.tech/<tool>/` to match real
open_pdks exactly" instead of today's `libs.tech/openmempdk/<tool>/`.
The extra `openmempdk/` directory is redundant: this repository's root
already *is* the PDK variant, the same role a real installed
`$PDK_ROOT/sky130A/` plays -- nesting the PDK's own name a second time
inside `libs.tech/` doesn't match how a real, installed PDK is actually
laid out.

**Confirmed against real open_pdks source, not assumed.** Fetched
`fossi-foundation/open-pdks`'s real `sky130/Makefile.in` -- the actual
build script that stages a real, installable `sky130A` PDK from source.
It defines:

```makefile
MAGICTOP = libs.tech/magic
...
${CPP} ${SKY130$*_DEFS} magic/${TECH}.tech ${MAGIC_STAGING_$*}/${SKY130$*}.tech
```

`MAGICTOP` is flat -- `libs.tech/magic`, no PDK-name nesting -- but the
real, installed *file* is named `sky130A.tech` (the PDK *variant*'s own
name), staged at `libs.tech/magic/sky130A.tech`. The directory is flat;
the filename keeps the PDK's own identity. This is exactly the shape to
match for `openmempdk`.

**Two real bugs were found and verified during the design of this ADR**,
not by inspecting file content for the literal string
`libs.tech/openmempdk` (a naive grep misses both), but by actually
checking what each file's relative-path logic computes once the nesting
changes:

1. `libs.tech/openmempdk/netgen/openmempdk_setup.tcl` computes its own
   repository root as `[file join $setup_dir .. .. ..]` -- three levels
   up (`netgen -> openmempdk -> libs.tech -> repo root`). Verified
   directly with `realpath` from a real scratch copy of the flattened
   layout: at the new location
   (`libs.tech/netgen/openmempdk_setup.tcl`), only **two** levels
   (`.. ..`) resolve to the real repository root. Left at three levels,
   this script would silently `source` the wrong `lvs/setup.tcl` (one
   directory too high), a real, silent LVS-setup failure mode, not a
   file-not-found error that would at least be loud.
2. `libs.tech/openmempdk/magic/README.md` links to
   `../../../docs/ADR/0008-eda-toolchain-coherence-audit.md` (three
   levels up); after flattening to `libs.tech/magic/README.md`, the
   correct link is `../../docs/ADR/0008-...md` (two levels).

Also confirmed, so the move doesn't need to touch it: `openmempdk.lyt`'s
own internal reference to its layer-properties file
(`<layer-properties_file>openmempdk.lyp</layer-properties_file>`) is a
bare filename, resolved relative to the `.lyt` file's own directory --
both files move together, so this stays correct with no edit.

A full inventory of every real reference to `libs.tech/openmempdk` was
built before making any change (a dedicated codebase survey, plus a
manual follow-up specifically for split-string-literal path
construction that a literal-substring search would miss --
`scripts/check_cell_coherence.py` builds its `tech_path` from
`REPO_ROOT / "libs.tech" / "openmempdk" / "magic" / "openmempdk.tech"`,
invisible to `grep "libs\.tech/openmempdk"`). 47 files total: a real,
functional path in `scripts/eda_tools.py`, `scripts/pdk_wizard/
exporters.py`, `scripts/check_cell_coherence.py`, `scripts/pdk_wizard/
tests/test_eda_tools.py`, all six `examples/*/run.sh`, and two
`tutorial/sim/magic_view/*.tcl` files; three source-file comments
(`cells/MEM1T1R/extracted/mem1t1r.tcl`, `cells/MEMXBAR/extracted/
memxbar.tcl`, `cells/MEMSER/spice/memser.spice`) whose packaged
`libs.ref/openmempdk_pr/` copies are regenerated, never hand-edited, per
ADR 0014; the rest prose in Markdown/LaTeX/JSON.

# Decision

**`libs.tech/openmempdk/{magic,klayout,netgen,lef}/`'s contents move up
to `libs.tech/{magic,klayout,netgen,lef}/`** -- directory nesting only;
every filename is unchanged (`openmempdk.tech`, `openmempdk.magicrc`,
`openmempdk.lyp`, `openmempdk_layers.map`, `openmempdk.lyt`,
`openmempdk_tech.lef`, `openmempdk_setup.tcl`, and the `klayout/
pymacros/` subdirectory keep their real, identifying names, matching
real open_pdks' own `sky130A.tech`-style convention). The now-empty
`libs.tech/openmempdk/` directory is removed;
`libs.tech/openmempdk/README.md`'s content (the "technology package"
framing) merges into `libs.tech/README.md`, since `libs.tech/` itself
now directly *is* that package, with no intermediate directory left to
describe separately.

Every real, functional path reference is updated to match -- most
mechanically (drop the `openmempdk/` path segment), but
`openmempdk_setup.tcl`'s and `magic/README.md`'s relative-path
traversals are corrected by one level each, per the real bugs found
above, not just string-substituted.

# Alternatives Considered

**Leave the nesting as-is.** Rejected: already flagged as a known,
real gap in ADR 0014, and it's the one concrete difference left between
this repository's `libs.tech/` and a real, installed open_pdks PDK's own
`libs.tech/` -- worth closing now that `libs.ref/` packaging (the bigger
half of the same real convention) is already done and verified.

**Also drop "openmempdk" from the file names themselves** (e.g.
`libs.tech/magic/tech` or a generic name), for maximum flatness.
Rejected, directly contradicted by the real open_pdks evidence above:
the installed file is `sky130A.tech`, not `tech` or `magic.tech` -- the
PDK's own identity belongs in the filename, only the *directory*
nesting was redundant.

**Fold this into a future `libs.ref/`-adjacent ADR instead of its own
number.** Rejected: this is a distinct, self-contained repository-
structure change (different files, different real bugs, no dependency
on `libs.ref/` packaging beyond having been named as its own Future Work
item there) -- giving it its own ADR keeps ADR 0014's own history
accurate to what it actually decided, rather than retroactively
expanding it.

# Consequences

**Advantages.** `libs.tech/` now matches real open_pdks' own directory
shape exactly (confirmed against real, published build-system source,
not assumed), the same standard this repository's `libs.ref/` packaging
already meets since ADR 0014. Two real, latent bugs (the netgen
relative-path traversal, the magic README's stale relative link) are
fixed as a direct consequence of actually verifying the new layout
rather than blindly search-and-replacing every occurrence of the old
path string.

**Disadvantages.** A real, repository-wide path change touching 47
files is inherently more disruptive than a purely additive change --
every consumer of the old `libs.tech/openmempdk/...` paths (scripts,
examples, generated `libs.ref/` commentary, documentation) needed
updating in the same pass to avoid leaving the repository in a broken,
inconsistent state partway through.

**Impact on interoperability/extensibility.** Removes the last
structural difference between this repository's technology-file layout
and a real, installed open_pdks PDK's own `libs.tech/`; a future tool or
script written against the real open_pdks convention (rather than this
repository's own prior, slightly-nonstandard nesting) now works here
without translation.

# Future Work

- `libs.doc/`, `libs.qa/`, and real `$PDK_ROOT`/`PDK`-style
  environment-variable resolution (rather than hardcoded absolute
  paths) remain open, per ADR 0014's own Future Work -- unaffected by
  this ADR.
- `examples/mem_packaged_layout_to_simulation/run.sh`'s bridge subckt
  (mapping `libs.tech/`'s hardcoded `MEM` extraction-rule name onto the
  packaged, renamed `openmempdk_pr__mem` wrapper) is unaffected by this
  ADR -- that mismatch is about `libs.tech/`'s extraction-rule device
  naming vs. `libs.ref/`'s renamed subcircuits, not about `libs.tech/`'s
  own directory nesting, and remains real, separate Future Work.
