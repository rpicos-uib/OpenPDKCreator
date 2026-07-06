# Naming conventions

## Repository naming

- Repository name: `openmempdk`
- Project name: `OpenMemPDK`
- Primitive library name: `openmempdk_pr`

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
