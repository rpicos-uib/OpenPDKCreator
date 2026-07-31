# Tests

This directory is reserved for repository-level regression collateral:
technology-file syntax checks (SPICE, Verilog-A, LEF, DRC/LVS/PEX decks)
that span the whole repo rather than any one Python module. That layer
is still a manifest of planned checks (`smoke_manifest.md`), not
executable tests yet.

**`scripts/pdk_wizard/` has its own real, executable automated test
suite** — `scripts/pdk_wizard/tests/` (`python3 -m unittest discover -s
scripts/pdk_wizard/tests -t scripts -v` from `openmempdk/`). See that
directory's own README for what it covers. It lives there rather than
here because it is that one Python package's unit/integration tests,
not repository-wide regression collateral.
