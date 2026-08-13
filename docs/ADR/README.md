# Architecture Decision Records

This directory contains the Architecture Decision Records (ADRs) for
OpenPDKCreator.

## Purpose

ADRs are the authoritative record of *why* the repository is shaped the way
it is. Per the project's specification hierarchy, ADRs outrank the
architecture specification, technology specifications, API specifications,
repository documentation, and source code comments. When any of those
sources conflict with an ADR, the ADR wins.

## Index

| ADR | Title | Status |
| --- | --- | --- |
| [0001](0001-project-philosophy.md) | Project Philosophy and Repository Architecture | Accepted |
| [0002](0002-rule-database-and-pdk-wizard.md) | Rule Database (`rules_db/`) and the PDK Wizard as Its GUI Editor | Accepted |
| [0003](0003-device-recognition-rules.md) | Device Recognition Rules (`rules_db/devices.yaml`) as a Third Rule Domain | Accepted |
| [0004](0004-compact-model-parameter-linkage.md) | Compact-Model Linkage: Device-to-Model Selector, with Model Definitions and Parameter Cards Kept as Separate Real Text | Accepted |
| [0005](0005-lvs-extraction-procedures-are-hand-authored.md) | LVS Extraction Procedures Are Real, Hand-Authored Text, Not Generated | Accepted |
| [0006](0006-extracted-view-per-cell.md) | `extracted` Is a Per-Cell View, Not a Separate `lvs/` Concern | Accepted |
| [0007](0007-foss-eda-toolchain.md) | Supported FOSS EDA Toolchain, and a Standalone Tool-Presence Checker the Wizard Calls Into | Accepted |
| [0008](0008-eda-toolchain-coherence-audit.md) | EDA-Toolchain Coherence Audit: Corner/Monte-Carlo Parameter Wiring, and Tool-Input Format Gaps | Accepted |
| [0009](0009-yosys-synthesis-scope.md) | Yosys Digital-Synthesis Scope: Control-Logic Devices Only, Not Continuous-State Primitives | Superseded by 0010 |
| [0010](0010-no-primitive-is-a-yosys-synthesis-target.md) | No Primitive Is a Yosys Synthesis Target: `cells/*/verilog/*.v` Are Simulation-Only, Consumed as Blackbox Macros by Future Peripheral Logic | Accepted |
| [0011](0011-hierarchical-device-extraction.md) | Hierarchical Device Extraction: `MEM1T1R`'s Layout Instantiates `MEM` as a Magic Sub-Cell, Verified by a Structurally-Scoped LVS Check | Accepted |
| [0012](0012-by-element-as-device-lifecycle-and-file-linking-hub.md) | The By Element Tab Becomes the Device Lifecycle and File-Linking Hub: New/Remove Element, and a Generic Load-From-File Path for Every Freestanding View | Accepted |
| [0013](0013-predefined-cells-and-lef-abstracts.md) | Predefined Cells: `lef/` Joins the View Set as a Real, Hand-Authored Black-Box Abstract, and the New Element Wizard Gains an Optional Bulk-Import Step | Accepted |
| [0014](0014-open-pdks-format-packaging.md) | Packaging `libs.ref/`: Exporting the Wizard's Data as a Real, Installable open_pdks-Format PDK | Accepted |
| [0015](0015-flatten-libs-tech.md) | Flattening `libs.tech/`: Dropping the Redundant `openmempdk/` Nesting to Match Real open_pdks | Accepted |
| [0016](0016-openpdkcreator-tool-identity.md) | Renaming the Project: `OpenPDKCreator` Is the Tool, `openmempdk` Is the Demo PDK It Ships | Accepted |
| [0017](0017-multi-project-support-and-open-pdks-import.md) | Multi-Project Support (`projects/<name>/`) and a Real, Honestly-Bounded open_pdks Importer | Accepted |

## Process

- ADRs are numbered sequentially, zero-padded to four digits.
- Every ADR follows the template: Title, Status, Date, Context, Decision,
  Alternatives Considered, Consequences, Future Work.
- A change that affects repository structure, public APIs, directory
  layout, primitive definitions, technology interfaces, file formats,
  naming conventions, layer definitions, extraction algorithms, DRC/LVS
  methodology, compact model interfaces, PCell interfaces, supported EDA
  tools, plugin architecture, or coding standards MUST be preceded by a new
  or updated ADR.
- Superseding an ADR does not delete it. Mark the old ADR's status as
  `Superseded` and reference the ADR that supersedes it.
