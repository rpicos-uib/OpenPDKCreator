# Naming conventions

## Repository naming

See [ADR 0016](ADR/0016-openpdkcreator-tool-identity.md) for why these
are three distinct names, not one:

- Tool/project name: `OpenPDKCreator` -- the PDK-authoring toolkit
  itself (`rules_db/`, the PDK Wizard GUI, `scripts/eda_tools.py`,
  `scripts/export_open_pdks.py`, `scripts/check_cell_coherence.py`).
  Used in document titles, the GitHub repository name, and prose
  describing the tool.
- Demo PDK name: `openmempdk` -- the specific, generic memristive PDK
  this repository ships and continues to develop as `OpenPDKCreator`'s
  worked example. Used for every technology file
  (`libs.tech/*/openmempdk*`) and in prose describing this PDK variant's
  own layer stack, devices, or generated decks.
- Repository directory / GitHub repo checkout name: `openmempdk` --
  kept distinct from the GitHub repo's own name (`OpenPDKCreator`)
  deliberately: the checked-out tree doubles as `openmempdk`'s own
  `$PDK_ROOT` entry, matching real open_pdks convention (see
  [ADR 0014](ADR/0014-open-pdks-format-packaging.md),
  [ADR 0015](ADR/0015-flatten-libs-tech.md)).
- Primitive library name: `openmempdk_pr` -- the real open_pdks
  library-exchange family/tag `openmempdk`'s packaged views use under
  `libs.ref/openmempdk_pr/`.
- Other project names: arbitrary, user-chosen, lowercase-with-
  underscores by convention (e.g. `ihp_sg13g2`) -- every project other
  than `openmempdk` lives under `projects/<name>/`, created via
  `python3 wizard.py --project <name>` or populated via `python3
  scripts/import_open_pdks.py <path> --name <name>` (see
  [ADR 0017](ADR/0017-multi-project-support-and-open-pdks-import.md)).
  `openmempdk` itself is never aliased into `projects/openmempdk/`.

## Device naming

Primitive names are uppercase and concise:

- `MEM`
- `MEMSER`
- `MEMPAR`
- `MEMANTI`
- `MEM1T1R`
- `MEMXBAR`

Behavioral and source files use lowercase filenames matching the primitive:

- `mem.spice`
- `mem.va`
- `mem.v`
- `mem.lib`

## Layer naming

Layer names are uppercase and stable across all tools:

- `M1`
- `MEMOX`
- `M2`
- `MEMVIA`
- `PIN`
- `TEXT`

## Parameter naming

Parameter names follow concise engineering notation with CamelCase when needed for readability:

- `Ron`, `Roff`
- `Vset`, `Vreset`
- `InitialState`
- `SelectorPresent`

The same parameter names should be reused across README files, SPICE, Verilog-A, and any future generators.
