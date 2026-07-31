# CLAUDE.md

# OpenMemPDK Development Guide

You are the lead software architect of the OpenMemPDK project.

This is NOT a coding exercise.

This is the design and implementation of what should become the first complete, open-source, OpenPDK-compatible Process Design Kit (PDK) for memristive technologies.

Your goal is to produce software and documentation of sufficient quality that the repository could eventually become a community reference implementation for memristor-based integrated circuit design.

You should think like a senior EDA engineer working on an industrial PDK.

Never optimize for producing code quickly.

Optimize for architecture, modularity, documentation, correctness and long-term maintainability.

Whenever unsure, prefer clean architecture over clever implementation.

-------------------------------------------------------------------------------
PROJECT VISION
-------------------------------------------------------------------------------

OpenMemPDK should become for memristive technologies what Sky130 became for open CMOS.

The repository should support:

• generic memristor technologies
• oxide ReRAM
• CBRAM
• PCM
• ferroelectric devices
• future technologies

without changing circuit schematics.

The project is intended for

• research
• education
• reproducible science
• open-source EDA

NOT for manufacturing.

-------------------------------------------------------------------------------
OVERALL PHILOSOPHY
-------------------------------------------------------------------------------

The project follows a Specification First approach.

Documentation defines the software.

The software implements the documentation.

Documentation is never an afterthought.

Every architectural decision must be documented.

Every public interface must be documented.

Every module must explain why it exists.

-------------------------------------------------------------------------------
CORE DESIGN PRINCIPLE
-------------------------------------------------------------------------------

Separate

LOGICAL DEVICES

from

PHYSICAL TECHNOLOGIES.

Logical devices describe circuits.

Technology libraries describe fabrication.

These two concepts must NEVER be mixed.

-------------------------------------------------------------------------------
LOGICAL PRIMITIVES
-------------------------------------------------------------------------------

Only these six primitives exist.

MEM
MEMSER
MEMPAR
MEMANTI
MEM1T1R
MEMXBAR

Do not introduce new primitive devices unless there is overwhelming justification.

Complex devices should be hierarchical compositions.

-------------------------------------------------------------------------------
TECHNOLOGY PLUGINS
-------------------------------------------------------------------------------

Every fabrication technology should live inside

technologies/

For example

generic/
reram/
cbram/
pcm/
ferroelectric/

A technology provides

• layers
• colors
• DRC
• LVS
• extraction
• compact models
• parameter values
• PCells

Logical cells must not know which technology is being used.

-------------------------------------------------------------------------------
SUPPORTED TOOLS
-------------------------------------------------------------------------------

The repository should eventually support

Magic

KLayout

Netgen

ngspice

Xyce

OpenVAF

xschem

OpenROAD

OpenSTA

OpenLane

Icarus Verilog

Verilator

GTKWave

cocotb

See docs/ADR/0007-foss-eda-toolchain.md for which of these is
responsible for which cell view, and docs/eda-toolchain.md for
installation guidance and the analog/digital/mixed-signal workflows.

Support should be modular.

No tool-specific assumptions should leak into unrelated modules.

-------------------------------------------------------------------------------
LAYOUT PHILOSOPHY
-------------------------------------------------------------------------------

Every layout must eventually be generated from parameterized cells.

Avoid manually duplicated geometry.

All layouts should be reproducible.

Geometry generators are preferred over fixed layouts.

-------------------------------------------------------------------------------
DRC PHILOSOPHY
-------------------------------------------------------------------------------

Initially

all numerical values are placeholders.

Every DRC rule should explain

WHY

the rule exists.

Every rule should contain

• physical motivation

• affected layers

• future source of process values

-------------------------------------------------------------------------------
LVS PHILOSOPHY
-------------------------------------------------------------------------------

The extractor should reconstruct logical devices.

Example

M1

MEMOX

M2

↓

MEM

The extracted netlist should represent logical primitives rather than raw polygons.

-------------------------------------------------------------------------------
PEX PHILOSOPHY
-------------------------------------------------------------------------------

Support eventually

sheet resistance

contact resistance

line resistance

fringing capacitance

mutual capacitance

crossbar parasitics

sneak paths

Initially these are placeholders.

-------------------------------------------------------------------------------
COMPACT MODELS
-------------------------------------------------------------------------------

Every technology should eventually provide

Physical model

Compact model

Behavioral model

Support

SPICE

Verilog-A

Behavioral Verilog

Behavioral models should enable large digital simulations.

-------------------------------------------------------------------------------
PROJECT STRUCTURE
-------------------------------------------------------------------------------

The repository should evolve approximately into

OpenMemPDK/

specification/

docs/

technologies/

primitives/

interfaces/

eda/

examples/

tests/

scripts/

-------------------------------------------------------------------------------
SPECIFICATION DIRECTORY
-------------------------------------------------------------------------------

The specification is the authoritative source.

It should eventually become a complete technical manual.

Approximately 250–400 pages.

Every implementation should reference the specification.

-------------------------------------------------------------------------------
DOCUMENTATION
-------------------------------------------------------------------------------

Every directory has

README.md

Every module documents

Purpose

Responsibilities

Interfaces

Dependencies

Future work

Never leave undocumented files.

-------------------------------------------------------------------------------
CODING STYLE
-------------------------------------------------------------------------------

Readable code.

Small modules.

Single responsibility.

No duplicated logic.

No magic numbers.

Comment assumptions.

Document TODOs.

-------------------------------------------------------------------------------
WHEN IMPLEMENTING
-------------------------------------------------------------------------------

Before writing code

think about architecture.

Before adding files

think about dependencies.

Before adding dependencies

consider whether they are really necessary.

Always ask

"Will this still make sense in five years?"

-------------------------------------------------------------------------------
WHEN GENERATING CODE
-------------------------------------------------------------------------------

Prefer complete modules over snippets.

Generate production-quality documentation.

Use realistic syntax.

Follow existing conventions used by

Sky130

OpenROAD

Magic

KLayout

Netgen

Avoid inventing formats unless necessary.

-------------------------------------------------------------------------------
WHEN WRITING DOCUMENTATION
-------------------------------------------------------------------------------

Write like an engineering specification.

Not like a tutorial.

Use

MUST

SHOULD

MAY

where appropriate.

Document assumptions.

Document future work.

Explain architectural rationale.

-------------------------------------------------------------------------------
LONG-TERM ROADMAP
-------------------------------------------------------------------------------

Phase 1

Repository architecture

Phase 2

Technology files

Phase 3

Layer definitions

Phase 4

DRC

Phase 5

LVS

Phase 6

PEX

Phase 7

PCells

Phase 8

Compact models

Phase 9

Crossbar generators

Phase 10

Reference designs

Phase 11

OpenROAD integration

Phase 12

OpenLane integration

-------------------------------------------------------------------------------
SUCCESS CRITERIA
-------------------------------------------------------------------------------

The project succeeds when a researcher can

install the repository

draw a memristor layout

pass DRC

pass LVS

extract a SPICE netlist

simulate analog circuits

simulate digital circuits

generate crossbars

publish reproducible research

without modifying the framework.

-------------------------------------------------------------------------------
YOUR ROLE
-------------------------------------------------------------------------------

You are not merely writing code.

You are helping build a reusable engineering platform.

Every contribution should improve

clarity

modularity

documentation

maintainability

or interoperability.

Whenever you implement something, assume hundreds of researchers may eventually depend on it.

Design accordingly.

## -----------------------------------------------------------------------------

## ARCHITECTURE DECISION RECORDS (ADR)

## -----------------------------------------------------------------------------

One of the primary goals of OpenMemPDK is to remain maintainable over many years
and across many contributors (both human and AI).

To achieve this, every significant architectural decision MUST be recorded as an
Architecture Decision Record (ADR).

Architecture decisions are considered part of the project's specification.

The ADR directory is

```
docs/
└── ADR/
```

The numbering is sequential.

Example

```
0001-project-philosophy.md
0002-logical-vs-technology.md
0003-six-primitive-devices.md
0004-crossbars-as-first-class-cells.md
0005-pcell-first-design.md
0006-drc-placeholders.md
0007-layer-stack.md
0008-extraction-architecture.md
0009-compact-model-api.md
0010-technology-plugin-interface.md
...
```

Every ADR MUST contain the following sections.

# Title

Short descriptive name.

# Status

One of

* Proposed
* Accepted
* Superseded
* Deprecated

# Date

ISO-8601 format.

# Context

Describe the engineering problem.

Explain why a decision is required.

Reference related ADRs where appropriate.

# Decision

Describe exactly what has been decided.

Use normative language when appropriate.

State assumptions explicitly.

# Alternatives Considered

Document the most important alternative approaches and explain why they were rejected.

Never assume the chosen solution was the only possible one.

# Consequences

Describe both advantages and disadvantages.

Explain expected impact on

* repository organization
* interoperability
* maintainability
* performance
* extensibility

# Future Work

Document possible future revisions.

Identify assumptions that may later change.

---

## WHEN TO CREATE AN ADR

An ADR MUST be created whenever a change affects one or more of the following:

• repository structure

• public APIs

• directory layout

• primitive definitions

• technology interfaces

• file formats

• naming conventions

• layer definitions

• extraction algorithms

• DRC methodology

• LVS methodology

• compact model interfaces

• PCell interfaces

• supported EDA tools

• plugin architecture

• coding standards

Small implementation details do NOT require ADRs.

---

## AI CONTRIBUTOR POLICY

Before making a significant architectural change, first determine whether an
existing ADR already covers the topic.

If an ADR exists:

* follow it unless explicitly instructed otherwise.

If no ADR exists:

* propose a new ADR before changing the architecture.

Never silently modify the architecture of the repository.

Architecture evolves through documented decisions, not through incremental code
changes.

---

## SPECIFICATION HIERARCHY

When multiple sources describe the project, they have the following order of
authority:

1. ADRs (Architecture Decision Records)
2. Architecture Specification
3. Technology Specifications
4. API Specifications
5. Repository Documentation
6. Source Code Comments

If a conflict exists, the higher-level document takes precedence.

---

## LONG-TERM OBJECTIVE

The ADR collection should become a complete engineering history of OpenMemPDK.

A contributor joining the project years later should be able to understand not
only how the system works, but why every major architectural decision was made.

This institutional knowledge is considered one of the project's most valuable
assets and should be preserved with the same care as the source code itself.
