# Architecture Decision Records

This directory contains the Architecture Decision Records (ADRs) for
OpenMemPDK.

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
