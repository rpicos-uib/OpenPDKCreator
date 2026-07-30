# Foundry information requirements

This document defines **exactly which foundry-owned inputs are required** to replace the current OpenMemPDK physical placeholders with foundry-qualified content.

It is intentionally focused on the **foundry side of the PDK**:

- process definition,
- layer mapping,
- physical rules,
- extraction data,
- layout recognition,
- reliability limits,
- release and distribution constraints.

It intentionally does **not** ask for final compact models in this phase. Simulation-model requirements can be handled separately once the physical technology definition is stable.

## Why this document exists

OpenMemPDK already contains the correct structural insertion points for:

- Magic technology setup,
- KLayout technology and DRC,
- LEF abstraction,
- LVS device recognition,
- parasitic extraction,
- primitive layout views.

What is missing is the **authoritative technology data** that only a foundry or process owner can provide.

## Minimum handoff expectation

At minimum, the foundry must provide enough information to answer all of the following without ambiguity:

1. What physical layers exist and how they map to GDS.
2. What geometric conditions create a valid memristor.
3. What shapes are legal or illegal on each layer.
4. What overlap/enclosure/spacing rules must be enforced.
5. How a layout extractor should recognize devices and interconnect.
6. What parasitic quantities belong to each conductor and interface.
7. What reliability and array-size limits must be enforced in DRC/documentation.

If any of those seven questions cannot be answered, the repository can still carry placeholders, but it cannot yet claim foundry-backed physical correctness.

## Deliverables summary

| Topic | Required now | Where OpenMemPDK uses it |
| --- | --- | --- |
| Legal redistribution terms | Yes | repository packaging, public release scope |
| Layer stack and naming | Yes | `docs/`, Magic, KLayout, LEF |
| GDS/OASIS layer map | Yes | layout tools, import/export, DRC/LVS |
| Drawing-purpose definitions | Yes | layer properties, extraction, text/pin handling |
| Minimum geometry rules | Yes | `drc/rules.lydrc`, Magic tech |
| Device-formation rules | Yes | `cells/MEM/layout/`, LVS, DRC |
| Via/contact rules | Yes | DRC, LEF, PEX |
| LVS recognition rules | Yes | `lvs/`, Netgen setup |
| Extraction parameters | Yes | `pex/`, tool extract decks |
| Reliability limits | Yes | DRC, documentation, examples |
| Selector-process definition | If 1T1R is supported | `MEM1T1R`, LVS, PEX |
| Statistical process variation | Later but strongly preferred | future corners, Monte Carlo infrastructure |
| Compact-model equations | Later | `models/` only, not needed for this phase |

## 1. Program and release information

The foundry must state the non-technical constraints under which the technology data may be distributed.

### Required information

| Item | Why OpenMemPDK needs it |
| --- | --- |
| Public/open redistribution status | Determines whether files can be committed directly into the open repository |
| NDA or access restrictions | Determines whether some collateral must remain as documented hooks only |
| Version identifier for the process release | Allows technology collateral to be traced and updated cleanly |
| Owner/contact for process questions | Needed when rule intent or numerical provenance is unclear |
| Change-notification policy | Needed to keep DRC/LVS/PEX synchronized with process updates |

### Exact questions to answer

1. May rule decks, layer maps, and extraction parameters be published in a public Git repository?
2. If not, which categories are restricted?
3. What is the official process name and version string?
4. Who is the technical signoff owner for physical-rule changes?

## 2. Layer stack definition

The foundry must provide the **real physical interpretation** behind the virtual six-layer scaffold.

### Required information

| Item | Expected content |
| --- | --- |
| Conductor stack order | Bottom-to-top ordering of all relevant layers |
| Physical materials | Material for each electrode, switching layer, barrier, selector interface, and via |
| Nominal thickness | Thickness per layer, with units |
| Allowed thickness range | Min/max or process window if applicable |
| Layer function | Routing, electrode, switching medium, hard mask, marker, text, etc. |
| Whether the six-layer abstraction is sufficient | Explicit confirmation or required expansion |

### Exact questions to answer

1. Does `M1 / MEMOX / M2 / MEMVIA / PIN / TEXT` fully cover the public layout abstraction?
2. If not, which additional physical or marker layers are mandatory?
3. Is `MEMOX` a single physical layer, or does it represent a stack that must be abstracted more carefully?
4. Is `MEMVIA` a normal conductive via, a selector contact, or a special process feature with unique restrictions?

## 3. Mask and database mapping

No physical PDK can be populated correctly until database mapping is unambiguous.

### Required information

| Item | Expected content |
| --- | --- |
| GDSII layer/datatype map | Exact layer numbers and datatypes |
| OASIS mapping, if different | Exact mapping or confirmation of equivalence |
| Purpose codes | Drawing, pin, label, blockage, marker, device-recognition, fill, exclusion |
| Text layers | Legal text layers and extraction-visible label layers |
| Pin-marker layers | Legal pin purpose/layer combinations |
| Reserved datatypes | Values that must not be used by external contributors |

### Exact questions to answer

1. For every public layer, what is the exact `(layer, datatype)` pair?
2. Which purpose codes are valid for geometry, pins, labels, and device markers?
3. Are there dedicated extraction marker layers required beyond pure geometry?
4. Which layers may appear in final stream-out, and which are internal-only?

## 4. Geometric design rules

These values directly populate `drc/rules.lydrc` and the corresponding technology comments.

### Required information per layer

For every conductive, active, via, and marker layer that participates in layout:

- minimum width,
- minimum spacing,
- minimum notch,
- minimum area,
- minimum enclosed area,
- minimum jog length if applicable,
- end-of-line spacing rules if applicable,
- acute-angle restrictions if applicable.

### Required information per layer pair

- minimum same-net spacing, if different from general spacing,
- minimum different-net spacing,
- overlap prohibition rules,
- minimum overlap where device formation is intentional,
- enclosure requirements,
- extension/beyond rules.

### Exact questions to answer

1. What is the minimum legal width for `M1`, `M2`, `MEMOX`, and `MEMVIA`?
2. What is the minimum legal spacing for each of those layers?
3. Is `MEMOX` allowed to exist outside a valid electrode overlap, or must it always be enclosed by electrodes?
4. What minimum overlap of `M1`, `MEMOX`, and `M2` constitutes a manufacturable device?
5. What minimum enclosure of `MEMVIA` by `M1` and `M2` is required?
6. Are there maximum aspect-ratio, slotting, or density requirements for wide conductors?

## 5. Memristor device-formation definition

This is the most important missing piece for OpenMemPDK.

### Required information

| Item | Why it is required |
| --- | --- |
| Exact physical stack that constitutes one memristor | Needed for LVS and documentation |
| Terminal naming convention | Needed to keep TE/BE polarity consistent across all views |
| Which terminal is polarity-sensitive | Needed for `MEM`, `MEMANTI`, and examples |
| Legal overlap geometry | Needed for layout generators and DRC |
| Minimum and maximum active area | Needed for DRC, extraction, and documentation |
| Whether forming is required | Needed to distinguish virgin-device vs usable-device assumptions |
| Whether device orientation must be encoded in layout | Needed for extraction markers or label rules |

### Exact questions to answer

1. Is a memristor defined solely by `M1 + switching layer + M2` overlap, or are marker layers also required?
2. Which electrode is physically the top electrode, and which is the bottom electrode?
3. Is polarity defined by geometric order, material stack, or a dedicated process marker?
4. What active-area dimensions are legal?
5. Are there forbidden overlap shapes even if minimum area is met?
6. Is there a recommended or required enclosure of the switching region by either electrode?

## 6. Selector-device definition for 1T1R support

If the foundry intends to support `MEM1T1R`, the selector path must be defined physically even before simulation models are delivered.

### Required information

| Item | Expected content |
| --- | --- |
| Selector type | NMOS, diode, threshold switch, ovonic selector, other |
| Selector layers | Which layers and markers define it |
| Terminal naming | Gate/source/drain or equivalent |
| Design rules | Width, spacing, enclosure, contact, isolation |
| Integration constraints | Alignment or proximity rules to the memristor |
| Electrical-access assumption | Shared source line, separate contact, stacked selector, etc. |

### Exact questions to answer

1. Does the process include a public selector device at all?
2. If yes, is it integrated in the same stack or in a companion transistor process?
3. What geometric layers define the selector?
4. Can the selector be LVS-extracted as a native device, or only as a subcircuit?

If the answer to question 1 is **no**, then `MEM1T1R` should remain explicitly documented as a research placeholder.

## 7. Interconnect and via definition

The foundry must describe how conductors and vertical connections are represented physically.

### Required information

| Item | Why it is required |
| --- | --- |
| Conductive layer sheet definitions | Needed for extraction and line-resistance placeholders |
| Via/contact geometry | Needed for DRC and LEF |
| Via resistance | Needed for PEX |
| Allowed via arrays | Needed for current-density and electromigration-aware guidance |
| Stacked-via permissions | Needed for generators and large arrays |
| Current-carrying limits | Needed for reliability checks |

### Exact questions to answer

1. Is `MEMVIA` the only public conductive vertical interconnect?
2. Are there different via classes for device contact vs routing contact?
3. What minimum/maximum via-array usage is allowed?
4. Are redundant vias required above a certain current or geometry size?

## 8. LVS recognition and netlisting rules

These inputs populate `lvs/setup.tcl`, `lvs/device_map.txt`, and Netgen setup.

### Required information

| Item | Expected content |
| --- | --- |
| Device-recognition recipe | Layer boolean used to identify a memristor |
| Terminal assignment rule | How TE and BE are assigned from geometry |
| Parameter extraction rule | How area, width, length, perimeter, or orientation are computed |
| Hierarchy policy | Flat extraction, hierarchical extraction, or both |
| Short/open interpretation | Special cases for merged devices or accidental overlaps |
| Label requirement | Whether device recognition requires text labels or markers |

### Exact questions to answer

1. What exact boolean expression turns layout geometry into a `MEM` device?
2. How should multiple adjacent overlaps be separated into distinct devices?
3. How should shared electrodes across arrays be interpreted?
4. Which geometric properties must be computed and emitted as extracted parameters?
5. Are any extraction markers mandatory for polarity or device class?

## 9. Parasitic extraction data

These values populate `pex/rules.tcl` and later tool-specific extraction decks.

### Required information

| Item | Units required |
| --- | --- |
| Sheet resistance of each routing/electrode layer | ohms/square |
| Contact/via resistance | ohms/contact or ohms/via |
| Line-end fringe capacitance | F/um or equivalent |
| Broadside/lateral coupling capacitance | F/um or area-normalized form |
| Memristor overlap parasitic capacitance | absolute or area-normalized |
| Crossbar line resistance scaling | per unit length and width |
| Mutual capacitance between adjacent rows/columns | per unit length |

### Exact questions to answer

1. What resistance values apply to `M1`, `M2`, and any selector interconnect?
2. What parasitic capacitances exist between row/column lines and device nodes?
3. Does the memristive stack itself contribute meaningful capacitance that should be extracted?
4. Are parasitic values width-dependent, length-dependent, state-dependent, or bias-dependent?

## 10. Reliability and operating constraints

These values are needed even before compact modeling because they define what layouts are legally publishable and what examples are responsible to ship.

### Required information

| Item | Why it is required |
| --- | --- |
| Maximum current density per conductor | DRC/reliability guidance |
| Maximum voltage per layer pair | safe example construction |
| Maximum temperature or thermal budget | documentation and use restrictions |
| Maximum array dimensions | crossbar guidance and DRC |
| Maximum metal length without segmentation | architecture guidance |
| Electroforming restrictions | example documentation |
| Endurance/retention operating envelope | responsible documentation, even if approximate |

### Exact questions to answer

1. What current-density limits apply to `M1`, `M2`, and vias?
2. Are there maximum crossbar row/column counts recommended by the process owner?
3. Are there layout-distance limits due to IR drop, yield, or thermal concerns?
4. Are there prohibited pulse amplitudes or durations even for test structures?

## 11. Density, fill, and patterning constraints

Even research processes often have manufacturability limits beyond simple min-width/min-spacing rules.

### Required information

| Item | Expected content |
| --- | --- |
| Local density requirements | window size, min/max density |
| Global density requirements | die-scale targets if any |
| Fill rules | whether metal/oxide fill is required, optional, or forbidden |
| Pattern dependencies | pitch-walking, forbidden pitch bands, slotting |
| CMP or planarity constraints | if relevant to array uniformity |

### Exact questions to answer

1. Are fill shapes required on `M1`, `M2`, or other public layers?
2. Are dense crossbar arrays subject to special density exceptions or penalties?
3. Are there forbidden periodic patterns that standard DRC would not catch?

## 12. Test structures and characterization macros

OpenMemPDK can be physically far more useful if the foundry provides the structures they already trust for process monitoring.

### Strongly requested information

| Item | Why it matters |
| --- | --- |
| Kelvin structures | resistance de-embedding |
| Via chains | contact-resistance extraction |
| Line-width monitors | DRC/PEX sanity |
| Crossbar process-control macros | array uniformity and yield study |
| Single-device characterization structures | helps tie layout assumptions to later modeling |

These are not strictly mandatory for the first physical deck, but they make future extraction and model work far more credible.

## 13. Documentation provenance requirements

For every number the foundry provides, OpenMemPDK needs provenance.

### Required metadata per rule/value

- numerical value,
- units,
- scope of applicability,
- source document or measurement basis,
- process version/revision,
- signoff owner,
- whether the number is hard signoff, recommended, or informative only.

Without provenance, numbers tend to look authoritative while being impossible to maintain.

## 14. Preferred format of the handoff package

The easiest way to populate OpenMemPDK accurately is for the foundry to provide the following package:

The repository also includes a ready-to-fill starter package under `docs/foundry_handoff_template/` using `FILL_THE_CORRECT_VALUE` placeholders.

### Recommended package contents

1. `layer_map.csv`
   - public name
   - gds layer
   - gds datatype
   - purpose
   - notes

2. `design_rules.xlsx` or `design_rules.csv`
   - rule id
   - rule description
   - value
   - units
   - applies to
   - same-net/different-net qualifier
   - source/provenance

3. `device_recognition.md` or `device_recognition.pdf`
   - memristor stack definition
   - terminal assignment
   - polarity rule
   - selector definition if applicable

4. `pex_parameters.csv`
   - layer or interface
   - parameter type
   - value
   - units
   - conditions

5. `reliability_limits.csv`
   - quantity
   - limit
   - units
   - condition
   - source

6. `release_notes.md`
   - process version
   - deltas vs previous release
   - known restrictions
   - open issues

### Example file contents

The examples below are intentionally illustrative. They show the **expected file shape and level of specificity**, not recommended numerical values.

#### Example: `layer_map.csv`

```csv
public_name,gds_layer,gds_datatype,purpose,streamout_allowed,notes
M1,1,0,drawing,yes,"Bottom electrode / lower routing conductor"
M2,2,0,drawing,yes,"Top electrode / upper routing conductor"
MEMOX,10,0,drawing,yes,"Active memristive switching layer"
MEMVIA,20,0,drawing,yes,"Vertical interconnect between M1 and M2 where permitted"
PIN,30,0,pin,yes,"Pin marker used for layout exchange and abstract generation"
TEXT,31,0,label,yes,"Extraction-visible labels"
MEM_POLARITY,50,0,marker,no,"Optional marker if polarity cannot be inferred from the stack alone"
```

#### Example: `design_rules.csv`

```csv
rule_id,rule_description,value,units,applies_to,net_qualifier,source_provenance,classification
M1.W.1,Minimum M1 width,0.10,um,M1,all,"Process rev A, section 4.2",signoff
M1.S.1,Minimum M1 spacing,0.10,um,M1,different_net,"Process rev A, section 4.3",signoff
MEMOX.W.1,Minimum MEMOX width,0.08,um,MEMOX,all,"Research baseline placeholder pending silicon",informative
MEM.STACK.1,Minimum M1/MEMOX/M2 overlap width,0.08,um,"M1+MEMOX+M2",all,"Device integration note rev A",signoff
MEMVIA.ENC.1,Minimum MEMVIA enclosure by M1,0.02,um,"MEMVIA by M1",all,"Via module rev A",signoff
XBAR.MAX.1,Maximum supported crossbar dimension,256,um,MEM array,all,"Reliability guidance rev A",recommended
```

#### Example: `device_recognition.md`

```md
# Device recognition

## Single memristor

A MEM device is recognized where:

1. `M1.drawing` overlaps `MEMOX.drawing`
2. `MEMOX.drawing` overlaps `M2.drawing`
3. the common overlap satisfies minimum active-area rules
4. no exclusion marker is present

## Terminal assignment

- `TE` is assigned from `M2`
- `BE` is assigned from `M1`

## Polarity

Polarity is defined by physical stack order:

- top electrode material -> `TE`
- bottom electrode material -> `BE`

No additional polarity marker is required in this process revision.

## Extracted parameters

- `Area`: common overlap area of `M1`, `MEMOX`, and `M2`
- `Perimeter`: perimeter of the active overlap polygon
- `Orientation`: not extracted in this revision
```

#### Example: `pex_parameters.csv`

```csv
layer_or_interface,parameter_type,value,units,conditions,source_provenance
M1,sheet_resistance,0.12,ohm_per_square,"25 C, nominal thickness","PCM lot 24A"
M2,sheet_resistance,0.10,ohm_per_square,"25 C, nominal thickness","PCM lot 24A"
MEMVIA,contact_resistance,8.5,ohm_per_via,"nominal geometry","Via characterization rev B"
M1_to_MEMOX,fringe_capacitance,0.018,fF_per_um,"nominal spacing","Field solver study rev A"
M2_to_MEMOX,fringe_capacitance,0.020,fF_per_um,"nominal spacing","Field solver study rev A"
ROW_to_COL,mutual_capacitance,0.006,fF_per_um,"adjacent crossbar lines, nominal pitch","Array extraction study rev A"
```

#### Example: `reliability_limits.csv`

```csv
quantity,limit,units,condition,source
M1_current_density,1.0e6,A_per_cm2,"DC, 85 C, nominal width","Reliability memo rev A"
M2_current_density,1.2e6,A_per_cm2,"DC, 85 C, nominal width","Reliability memo rev A"
MEMVIA_current,200,uA_per_via,"steady-state","Via reliability rev A"
max_crossbar_rows,256,count,"without segmentation","Architecture guidance rev A"
max_crossbar_columns,256,count,"without segmentation","Architecture guidance rev A"
max_unsegmented_metal_length,1000,um,"nominal pitch and width","IR-drop guidance rev A"
```

#### Example: `release_notes.md`

```md
# Process release notes

- Process name: OpenMem Foundry Demo Stack
- Process version: OMF-2026.07-A
- Public redistribution: allowed for layer map, rules, and extraction tables
- Compact models: not included in this release

## Changes from previous release

- Added explicit `MEMVIA` enclosure rule
- Clarified TE/BE polarity assignment
- Updated row/column coupling extraction values

## Known restrictions

- `MEM1T1R` selector integration is not yet qualified
- Crossbar arrays above 256 x 256 require segmentation review
```

### Optional but highly useful companion files

If the foundry can provide them, these files reduce later ambiguity:

- `stackup_diagram.pdf` or `stackup_diagram.md`
- `density_rules.csv`
- `lvs_boolean_rules.txt`
- `test_structure_catalog.csv`
- `public_vs_restricted_matrix.csv`

#### Example: `test_structure_catalog.csv`

```csv
structure_name,purpose,layers_used,primary_measurement,notes
kelvin_m1,Four-terminal M1 monitor,M1,resistance,"Used for sheet-R de-embedding"
via_chain_memvia,Vertical interconnect monitor,"M1,MEMVIA,M2",contact_resistance,"Use for via resistance calibration"
single_mem_pcm,Single-device memristor monitor,"M1,MEMOX,M2",forming_and_switching,"Preferred baseline for future model fitting"
xbar_16x16_pcm,Crossbar process-control macro,"M1,MEMOX,M2",array_uniformity,"Useful for line-R and coupling studies"
```

## 15. Appendix A: exact file-writing conventions

This appendix is normative for OpenMemPDK handoff preparation. If a foundry provides data in another format internally, it should still be translated into this public-facing shape before integration into the repository.

### 15.1 General CSV rules

All CSV files should follow these rules:

1. UTF-8 encoding.
2. Comma-separated fields.
3. Header row required.
4. Decimal point must use `.` and never `,`.
5. No unit symbols embedded in numeric fields; units belong only in the `units` column.
6. Empty cells are allowed only when the field is explicitly optional.
7. Multi-layer expressions should be quoted if they contain commas.
8. Free-text notes should be quoted if they contain commas.
9. Boolean values must use `yes` or `no`, not `true/false`, `Y/N`, or `1/0`.
10. Enumerated fields should use exactly the spellings listed below.

### 15.2 General Markdown rules

All Markdown files should follow these rules:

1. Use ATX headings (`#`, `##`, `###`).
2. Use fenced code blocks for boolean expressions, extraction expressions, or pseudocode.
3. Use backticks around layer names, device names, parameter names, and rule identifiers.
4. Put one concept per bullet when listing constraints.
5. Do not embed screenshots as the only source of technical meaning; every diagram must be accompanied by text.

### 15.3 Approved unit tokens

The following unit strings are the preferred tokens for the public handoff package.

| Quantity class | Allowed unit tokens |
| --- | --- |
| Length | `nm`, `um`, `mm` |
| Area | `nm2`, `um2`, `mm2` |
| Density window size | `um`, `mm` |
| Resistance | `ohm`, `kohm`, `Mohm` |
| Sheet resistance | `ohm_per_square` |
| Contact/via resistance | `ohm_per_via`, `ohm_per_contact` |
| Capacitance | `fF`, `pF`, `nF` |
| Capacitance per length | `fF_per_um`, `pF_per_mm` |
| Capacitance per area | `fF_per_um2` |
| Current | `uA`, `mA`, `A` |
| Current density | `A_per_cm2`, `mA_per_um` |
| Voltage | `mV`, `V` |
| Temperature | `C`, `K` |
| Time | `ps`, `ns`, `us`, `ms`, `s` |
| Frequency | `Hz`, `kHz`, `MHz`, `GHz` |
| Count-like limits | `count` |
| Dimensionless ratios | `ratio`, `percent` |

If the foundry uses different internal units, convert them before delivery or provide a translation note in `release_notes.md`.

### 15.4 Number formatting rules

- Use plain decimal notation where practical: `0.10`, `1.25`, `256`.
- Scientific notation is allowed for very large or very small values: `1.0e6`, `2.5e-15`.
- Do not append unit symbols to numeric values.
- Negative values are allowed only where physically meaningful, such as signed threshold or bias limits.
- Ranges should not be written in a single numeric cell. Use separate fields such as `min_value` and `max_value`, or use two separate rule rows.

### 15.5 Layer naming rules

Use uppercase public layer names, matching OpenMemPDK conventions.

#### Preferred public layer names

- `M1`
- `MEMOX`
- `M2`
- `MEMVIA`
- `PIN`
- `TEXT`

#### Additional optional public marker names

- `MEM_POLARITY`
- `MEM_EXCLUDE`
- `LVS_BLOCK`
- `DUMMY_FILL`
- `DENSITY_EXCLUDE`

If a foundry uses internal names such as `BE_METAL`, `OX_CORE`, or `TOP_ROUTING`, those may be listed in notes, but the `public_name` column should still use the OpenMemPDK-facing abstraction unless the abstraction itself is being formally revised.

### 15.6 Allowed purpose tokens

Use one of the following exact strings in purpose-related fields:

| Token | Meaning |
| --- | --- |
| `drawing` | Physical geometry intended for manufacture |
| `pin` | Electrical pin marker |
| `label` | Text or label purpose |
| `marker` | Logical or extraction-only marker |
| `blockage` | Routing or placement blockage |
| `fill` | Fill geometry |
| `exclude` | Geometry used to suppress or modify checks/extraction |
| `device_recognition` | Marker explicitly used for device extraction |
| `annotation` | Non-manufacturing informational geometry |

If a layer supports multiple purposes, use separate rows rather than a single row with multiple purpose tokens.

### 15.7 Allowed provenance classification tokens

Use one of the following exact strings in fields that indicate authority level:

| Token | Meaning |
| --- | --- |
| `signoff` | Hard rule or qualified release value |
| `recommended` | Guidance strongly preferred by the process owner |
| `informative` | Data point provided for context, not for signoff |
| `experimental` | Early value provided for research evaluation only |
| `deprecated` | Value retained only for backward compatibility reference |

## 16. Appendix B: per-file schema and exact options

### 16.1 `layer_map.csv`

#### Required columns

| Column | Required | Format | Allowed values / notes |
| --- | --- | --- | --- |
| `public_name` | Yes | string | Uppercase identifier such as `M1`, `MEMOX`, `M2` |
| `gds_layer` | Yes | integer | Non-negative integer |
| `gds_datatype` | Yes | integer | Non-negative integer |
| `purpose` | Yes | enum | One token from the approved purpose list |
| `streamout_allowed` | Yes | enum | `yes` or `no` |
| `notes` | No | free text | Clarifying description |

#### Exact row-writing rule

Write one row per `(public_name, gds_layer, gds_datatype, purpose)` combination.

#### Good examples

```csv
M1,1,0,drawing,yes,"Bottom conductor"
TEXT,31,0,label,yes,"Extraction-visible labels"
MEM_EXCLUDE,51,0,exclude,no,"Suppresses MEM extraction in keep-out studies"
```

#### Bad examples

```csv
M1/M2,1/2,0,drawing,yes,"Two layers combined"
MEMOX,10,0,drawing|marker,yes,"Multiple purposes packed into one field"
PIN,30,0,TRUE,yes,"Wrong purpose token"
```

### 16.2 `design_rules.csv`

#### Required columns

| Column | Required | Format | Allowed values / notes |
| --- | --- | --- | --- |
| `rule_id` | Yes | string | See rule ID grammar below |
| `rule_description` | Yes | free text | Human-readable requirement |
| `value` | Yes | numeric | Scalar value only |
| `units` | Yes | enum | One approved unit token |
| `applies_to` | Yes | string | Layer, layer pair, or device stack |
| `net_qualifier` | Yes | enum | `all`, `same_net`, `different_net`, `not_applicable` |
| `source_provenance` | Yes | free text | Document, revision, section, or study |
| `classification` | Yes | enum | `signoff`, `recommended`, `informative`, `experimental`, `deprecated` |

#### Optional columns strongly recommended

- `condition`
- `process_revision`
- `owner`
- `min_value`
- `max_value`
- `check_type`

#### Rule ID grammar

Use:

```text
<OBJECT>.<RULETYPE>.<INDEX>
```

Where:

- `<OBJECT>` is a layer, layer pair, or device stack token such as `M1`, `M2`, `MEMOX`, `MEMVIA`, `MEM.STACK`, `XBAR`
- `<RULETYPE>` is one of:
  - `W` for minimum width
  - `S` for minimum spacing
  - `NS` for notch spacing
  - `A` for minimum area
  - `EA` for minimum enclosed area
  - `OV` for minimum overlap
  - `ENC` for enclosure
  - `EXT` for extension
  - `DENS` for density
  - `MAX` for maximum limit
  - `MIN` for minimum non-geometric limit
- `<INDEX>` is a positive integer such as `1`, `2`, `3`

#### Exact `applies_to` conventions

Use one of these shapes:

- single layer: `M1`
- layer pair: `M1 to M2`
- enclosure relation: `MEMVIA by M1`
- overlap stack: `M1+MEMOX+M2`
- device class: `MEM array`
- scalar architectural object: `crossbar`

#### Exact design-rule writing guidance

Write rules as **one measurable check per row**. Do not combine multiple checks into one sentence.

Good:

```csv
M1.W.1,Minimum M1 width,0.10,um,M1,all,"Process rev A section 4.2",signoff
MEM.STACK.OV.1,Minimum common overlap width for MEM formation,0.08,um,"M1+MEMOX+M2",all,"Device note rev A",signoff
```

Bad:

```csv
M1.RULES.1,M1 width and spacing should be 0.10 um,0.10,um,M1,all,"rev A",signoff
MEM.RULE.1,Keep overlap large enough for manufacturability,TBD,um,"M1+MEMOX+M2",all,"rev A",signoff
```

#### Recommended `check_type` tokens if used

- `min_width`
- `min_spacing`
- `min_notch`
- `min_area`
- `min_enclosed_area`
- `min_overlap`
- `min_enclosure`
- `min_extension`
- `max_length`
- `max_dimension`
- `max_current_density`
- `density_window`

### 16.3 `device_recognition.md`

This file should use the following section structure in order:

1. `# Device recognition`
2. `## Supported extracted devices`
3. `## Single memristor`
4. `## Terminal assignment`
5. `## Polarity`
6. `## Extraction boolean`
7. `## Extracted parameters`
8. `## Exclusions and suppression markers`
9. `## Array interpretation`
10. `## Selector interpretation` (only if applicable)

#### Exact boolean-writing guidance

Write extraction logic in a code block using explicit boolean operators.

Preferred style:

```text
MEM_ACTIVE = M1.drawing AND MEMOX.drawing AND M2.drawing
MEM_DEVICE = MEM_ACTIVE NOT MEM_EXCLUDE.marker
```

Avoid vague prose such as "the usual overlap forms a device."

#### Exact extracted-parameter naming

Use these parameter names where relevant:

- `Area`
- `Perimeter`
- `Width`
- `Length`
- `Orientation`
- `TopLayer`
- `BottomLayer`
- `StackID`

Do not invent simulator-specific parameter names in this file unless they are mirrored in the public primitive definitions.

### 16.4 `pex_parameters.csv`

#### Required columns

| Column | Required | Format | Allowed values / notes |
| --- | --- | --- | --- |
| `layer_or_interface` | Yes | string | Layer name or interface token such as `M1`, `M2`, `M1_to_MEMOX` |
| `parameter_type` | Yes | enum | See allowed tokens below |
| `value` | Yes | numeric | Scalar numeric value |
| `units` | Yes | enum | Approved unit token |
| `conditions` | Yes | free text | Measurement or extraction conditions |
| `source_provenance` | Yes | free text | Study, lot, report, or revision |

#### Allowed `parameter_type` tokens

- `sheet_resistance`
- `contact_resistance`
- `fringe_capacitance`
- `lateral_capacitance`
- `broadside_capacitance`
- `mutual_capacitance`
- `overlap_capacitance`
- `line_resistance_per_length`
- `line_resistance_per_length_width`
- `self_inductance` (optional only if publicly supported)
- `mutual_inductance` (optional only if publicly supported)

#### Interface naming convention

Use:

- `M1_to_MEMOX`
- `MEMOX_to_M2`
- `ROW_to_COL`
- `M1_to_M2`

Avoid symbolic arrows or punctuation-heavy forms such as `M1->M2` or `M1/M2 cap`.

### 16.5 `reliability_limits.csv`

#### Required columns

| Column | Required | Format | Allowed values / notes |
| --- | --- | --- | --- |
| `quantity` | Yes | string | See naming guidance below |
| `limit` | Yes | numeric | Scalar numeric value |
| `units` | Yes | enum | Approved unit token |
| `condition` | Yes | free text | Bias, temperature, waveform, duty cycle, geometry, or environment |
| `source` | Yes | free text | Report, memo, or qualified owner |

#### Recommended `quantity` tokens

- `M1_current_density`
- `M2_current_density`
- `MEMVIA_current`
- `max_crossbar_rows`
- `max_crossbar_columns`
- `max_unsegmented_metal_length`
- `max_wordline_voltage`
- `max_bitline_voltage`
- `max_program_temperature`
- `max_forming_pulse_width`

#### Exact writing rule

One row must represent one limit under one condition. If the limit changes with temperature or duty cycle, use multiple rows.

### 16.6 `release_notes.md`

This file should contain the following sections:

1. `# Process release notes`
2. `## Release identity`
3. `## Redistribution status`
4. `## Files included in this handoff`
5. `## Changes from previous release`
6. `## Known restrictions`
7. `## Open issues`
8. `## Contact and signoff owner`

#### Exact status tokens recommended

For redistribution status lines, use one of:

- `public`
- `public_with_attribution`
- `restricted_summary_only`
- `not_public`

### 16.7 `test_structure_catalog.csv`

#### Required columns

| Column | Required | Format | Allowed values / notes |
| --- | --- | --- | --- |
| `structure_name` | Yes | lowercase string | Snake-case or lower-case token |
| `purpose` | Yes | free text | Human-readable intent |
| `layers_used` | Yes | string | Comma-separated layer list inside quotes if needed |
| `primary_measurement` | Yes | enum | See allowed tokens below |
| `notes` | No | free text | Clarifying description |

#### Allowed `primary_measurement` tokens

- `resistance`
- `contact_resistance`
- `forming_and_switching`
- `retention`
- `endurance`
- `array_uniformity`
- `line_capacitance`
- `line_resistance`
- `coupling`
- `thermal_response`

## 17. Appendix C: exact acceptance criteria for handoff quality

The handoff package is integration-ready only if all of the following are true:

1. Every file parses without manual reinterpretation.
2. Every enumerated field uses only approved tokens.
3. Every numeric value has an explicit unit token.
4. Every rule row contains exactly one measurable check.
5. Every provenance field identifies an actual source, revision, or owner.
6. Every layer or interface name matches repository naming conventions or is explicitly mapped.
7. No screenshot or slide deck is the sole carrier of technical meaning.

## 18. What is not acceptable as a foundry handoff

The following are insufficient on their own:

- a slide deck with descriptive pictures but no numerical rules,
- a layer screenshot with no GDS/datatype mapping,
- SPICE models with no device-recognition recipe,
- DRC values with no units,
- extraction values with no statement of conditions,
- "same as prior release" without a machine-readable delta,
- a private rule deck that cannot legally be referenced or described in the open repository.

## 19. Completion checklist

The foundry part of OpenMemPDK can be considered physically populated only when all of the following are true:

- [ ] Every public layer has an approved name and GDS mapping.
- [ ] Every public layer has drawing/pin/text purpose definitions.
- [ ] Every minimum width/spacing/overlap/enclosure rule has a value and provenance.
- [ ] The memristor device-formation recipe is unambiguous.
- [ ] TE/BE polarity is unambiguously defined.
- [ ] Via/contact classes and rules are defined.
- [ ] LVS device recognition is specified.
- [ ] PEX resistance/capacitance inputs are specified.
- [ ] Reliability limits are specified.
- [ ] Redistribution rights for the above information are clear.

## 20. Practical next step for a real foundry engagement

If a foundry asks what to send first, ask for this exact priority order:

1. layer map and purpose map,
2. memristor stack definition and polarity rule,
3. minimum geometry and overlap/enclosure rules,
4. LVS recognition recipe,
5. resistance/capacitance extraction values,
6. reliability and array-dimension limits,
7. selector-device definition if 1T1R is part of scope.

That order is enough to replace most of the current non-simulation placeholders without waiting for compact-model delivery.
