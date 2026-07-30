# Roadmap

## Phase 1: repository stabilization

- Keep file naming and layer semantics stable.
- Add automated syntax checks for SPICE, Verilog-A, LEF, and DRC decks.
- Refine example coverage.
- Done: centralize layer and design-rule authoring in `rules_db/` via the
  PDK Wizard (`scripts/pdk_wizard/`), so `openmempdk.lyp`, the KLayout
  layer map, the foundry-handoff CSVs, and `drc/rules.lydrc` are
  generated from one source instead of hand-maintained independently
  (see [ADR 0002](ADR/0002-rule-database-and-pdk-wizard.md)).

## Phase 2: research-grade models

- Introduce at least one published compact model family.
- Add corner parameterization strategy.
- Add selector-device options for 1T1R structures.
- Add Monte Carlo variability hooks.

## Phase 3: verification fidelity

- Replace placeholder DRC limits with justified values.
- Implement functioning extraction and LVS regression cases.
- Add parasitic extraction calibration for crossbar wires and coupling.
- Done: extraction/PEX parameter authoring now lives in `rules_db/` too
  (`extraction_parameters.yaml`, edited via the PDK Wizard's Extraction
  Rules tab), generating `docs/foundry_handoff_template/pex_parameters.csv`
  and `pex/rules.tcl` from one source. What remains is populating it with
  justified values, not building the authoring path.

## Phase 4: broader library support

- Array peripherals,
- reference sense structures,
- selector primitives,
- generator-backed layout macros,
- standard example benchmarks for neuromorphic and in-memory computing research.
