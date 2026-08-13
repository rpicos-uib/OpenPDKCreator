# Style requirements

OpenPDKCreator uses a documentation-first style because `openmempdk`, its demo PDK, is expected to evolve from placeholder collateral into a production-quality research PDK.

## Required style rules

- Every directory must explain its purpose.
- Every placeholder must say what real data or implementation belongs there later.
- Every primitive must document ports, parameters, and polarity assumptions.
- Tool-facing files should use realistic syntax even when values are provisional.

## Why comments are preferred here

At this stage, comments prevent later contributors from mistaking scaffolding for validation. A partially implemented model with no commentary is more dangerous than a clearly documented placeholder.
