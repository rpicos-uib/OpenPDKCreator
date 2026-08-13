# Device philosophy

`openmempdk` models the memristor as a **first-class primitive** rather than as an incidental overlap between conductors.

## Why this matters

Memristive design workflows often need all of the following to remain aligned:

- the geometric overlap that creates the device,
- the compact model that describes state evolution,
- the extracted device name used by LVS and simulation,
- the architectural abstraction used in crossbars and 1T1R cells.

Treating `MEM` as an explicit primitive makes that alignment easier to preserve.

## Primitive set rationale

- `MEM` captures the single switching element.
- `MEMSER` and `MEMPAR` provide topological composition with clear intent.
- `MEMANTI` captures polarity-sensitive anti-parallel behavior.
- `MEM1T1R` formalizes a selector-plus-memory structure used in practical arrays.
- `MEMXBAR` provides a scalable crossbar abstraction for architecture work.

## Current limitations

This release deliberately prioritizes **repository shape and interface stability** over device fidelity. No compact model in this tree should be treated as physically predictive yet.
