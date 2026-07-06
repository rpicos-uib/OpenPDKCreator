# Changelog

All notable changes to OpenMemPDK will be documented in this file.

The format follows a Keep a Changelog style, adapted for PDK releases.

## [0.1.0] - 2026-07-06

### Added

- Initial repository scaffold modeled after established OpenPDK conventions.
- Technology directories under `libs.tech/` and `libs.ref/`.
- Six-layer virtual memristive process definition.
- Primitive device libraries for `MEM`, `MEMSER`, `MEMPAR`, `MEMANTI`, `MEM1T1R`, and `MEMXBAR`.
- Placeholder compact-model structure for `tt`, `ff`, `ss`, and `mc` corners.
- Magic, KLayout, LEF, LVS, and parasitic-extraction placeholder collateral.
- Example projects and contributor-facing documentation.

### TODO

- Replace placeholder compact models with validated research-grade models.
- Replace provisional rule values with traceable technology data.
- Add automated regression checks for layout, LVS, and extraction flows.
