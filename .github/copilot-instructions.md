You are an experienced ASIC/EDA engineer.

Your task is to create the initial commit of a new open-source PDK called OpenMemPKG (working name), implementing a generic memristive technology.

This PDK is not tied to any foundry. It is intended as a research technology for memristor circuit design, neuromorphic systems, and in-memory computing.

The objective is not to implement compact models or process rules yet, but to produce a repository whose organization, naming conventions and tooling resemble a mature OpenPDK such as SKY130.

General principles

Use the architecture of the SkyWater OpenPDK as inspiration.

The repository should immediately feel familiar to someone who has worked with OpenPDKs.

Do not invent new directory layouts unless absolutely necessary.

Whenever information is unknown, leave a clearly documented TODO.

Repository layout

Generate the following repository.

openmempdk/

README.md
LICENSE
CHANGELOG.md

docs/
examples/
scripts/
tests/

libs.tech/
libs.ref/

models/
cells/
drc/
lvs/
pex/

.github/

Populate every directory.

Every directory should contain documentation.

No empty directories.

Technology

Assume a virtual process with six layers.

M1
MEMOX
M2
MEMVIA
PIN
TEXT

Generate

Magic technology files
KLayout technology
Layer properties
Layer mapping
Technology LEF
Extraction placeholders
Netgen setup

Each file should contain realistic syntax.

Primitive devices

Create six primitive devices.

MEM
MEMSER
MEMPAR
MEMANTI
MEM1T1R
MEMXBAR

Each primitive should have its own directory.

For every primitive generate

README.md

layout/

symbol/

spice/

veriloga/

verilog/

liberty/

tests/

Populate every file with realistic placeholder content.

MEM primitive

The single memristor primitive should define

Ports

TE
BE

Parameters

Ron
Roff
Vset
Vreset
Ton
Toff
InitialState
Temperature
Area

Generate

SPICE subcircuit
Verilog-A skeleton
Verilog behavioral skeleton
Liberty placeholder
Documentation
MEMSER

Represent N memristors connected in series.

Parameters

N

Pitch

Orientation
MEMPAR

Represent N parallel devices.

MEMANTI

Represent two anti-parallel devices.

Include documentation explaining polarity.

MEM1T1R

Represent

NMOS selector

one memristor

Leave the transistor model as a placeholder.

MEMXBAR

Represent a parameterized crossbar.

Parameters

Rows

Columns

PitchX

PitchY

LineWidth

SelectorPresent

Generate a placeholder layout generator.

Compact models

Create directories

models/

tt/

ff/

ss/

mc/

Each should contain

README.md

mem.spice

mem.va

Use placeholder equations.

Document exactly where real compact models should later be inserted.

Design rules

Generate

drc/

rules.lydrc

README.md

Include placeholder checks for

Minimum width

Minimum spacing

Minimum overlap

Minimum enclosure

Maximum current density

Maximum crossbar dimensions

Maximum metal length

Each rule should explain

why it exists

where its numerical value comes from

LVS

Generate

lvs/

setup.tcl

device_map.txt

README.md

Explain how

M1

+

MEMOX

+

M2

becomes a MEM device during extraction.

Parasitic extraction

Create placeholder extraction rules.

Include

Sheet resistance

Contact resistance

Fringe capacitance

Crossbar line resistance

Mutual capacitance

Leave numerical values blank.

PCells

Create Python PCells.

Implement skeletons for

create_mem()

create_memser()

create_mempar()

create_memanti()

create_crossbar()

The code should be documented.

Geometry only.

Electrical extraction is a TODO.

Examples

Generate example projects

single_mem/

series_pair/

crossbar8x8/

crossbar32x32/

analog_programming/

digital_memory/

Each example should include

layout

SPICE netlist

README

expected result

Documentation

Write documentation for

Repository structure

Naming conventions

Layer definitions

Device philosophy

How to add a new primitive

How DRC works

How LVS works

How compact models connect to layout

Roadmap

Contribution guidelines

Coding standards

Style requirements

Write this as if it were the first public release of a serious open-source project.

Use professional documentation.

Prefer comments over implementation.

Every placeholder should explain what is expected there.

Never leave empty files.

Every generated source file should be internally consistent with every other generated file.

Avoid toy examples.

Use realistic syntax.

Assume future contributors will extend this into a complete production-quality PDK.
