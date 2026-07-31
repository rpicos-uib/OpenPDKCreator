"""Declarative registries for the wizard's rule domains.

``CHECK_TYPES`` (design rules), ``PARAMETER_TYPES`` (extraction/PEX
parameters), and ``DEVICE_EXTRACTION_TYPES`` (LVS device recognition)
are the extension points referenced by docs/ADR/0002 and 0003. Every
place in the wizard that needs to know "what does a min_enclosure rule
mean" reads that from one of these registries instead of hard-coding
it, so a future rule domain can be added the same way: new entries
here, a new ``rules_db/*.yaml`` file, and a matching dataclass in
``models.py`` -- without changing the list/form/save-load code in
``gui/``.

Compact models deliberately have **no** registry here: a compact
model's equations and parameters are defined by real, hand-authored (or
wizard-edited as plain text) SPICE/Verilog-A files under ``models/``,
not by a Python-declared parameter schema -- see
docs/ADR/0004-compact-model-parameter-linkage.md for why an earlier
draft that took the schema-registry approach for compact models was
reverted. ``CORNER_LABELS`` below is cosmetic UI labeling only.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CheckTypeSpec:
    key: str
    label: str
    layer_roles: tuple[str, ...]  # names shown next to each layer picker
    min_layers: int
    max_layers: int | None  # None means unbounded
    default_units: str
    renderer: str  # key into rule_canvas.RENDERERS
    csv_check_type: str  # value written to design_rules.csv's check_type column
    abbreviation: str  # short token used by RulesView's rule_id auto-namer, e.g. "W" for min_width

    def applies_to_text(self, layers: list[str], override: str | None) -> str:
        if override:
            return override
        if not layers:
            return ""
        if self.key == "min_enclosure" and len(layers) >= 2:
            return f"{layers[0]} by {layers[1]}"
        return "+".join(layers)


CHECK_TYPES: dict[str, CheckTypeSpec] = {
    spec.key: spec
    for spec in (
        CheckTypeSpec(
            key="min_width",
            label="Minimum width",
            layer_roles=("Layer",),
            min_layers=1,
            max_layers=1,
            default_units="um",
            renderer="width",
            csv_check_type="min_width",
            abbreviation="W",
        ),
        CheckTypeSpec(
            key="min_spacing",
            label="Minimum spacing",
            layer_roles=("Layer",),
            min_layers=1,
            max_layers=1,
            default_units="um",
            renderer="spacing",
            csv_check_type="min_spacing",
            abbreviation="S",
        ),
        CheckTypeSpec(
            key="min_area",
            label="Minimum area",
            layer_roles=("Layer", "Layer", "Layer"),
            min_layers=1,
            max_layers=None,
            default_units="um2",
            renderer="area",
            csv_check_type="min_area",
            abbreviation="A",
        ),
        CheckTypeSpec(
            key="min_overlap",
            label="Minimum overlap",
            layer_roles=("Layer", "Layer", "Layer"),
            min_layers=2,
            max_layers=None,
            default_units="um",
            renderer="overlap",
            csv_check_type="min_overlap",
            abbreviation="OV",
        ),
        CheckTypeSpec(
            key="min_enclosure",
            label="Minimum enclosure",
            layer_roles=("Inner layer", "Outer layer"),
            min_layers=2,
            max_layers=2,
            default_units="um",
            renderer="enclosure",
            csv_check_type="min_enclosure",
            abbreviation="ENC",
        ),
        CheckTypeSpec(
            key="max_length",
            label="Maximum unsegmented length",
            layer_roles=("Layer",),
            min_layers=1,
            max_layers=1,
            default_units="um",
            renderer="max_length",
            csv_check_type="max_length",
            abbreviation="MAX",
        ),
        CheckTypeSpec(
            key="max_current_density",
            label="Maximum current density",
            layer_roles=("Layer",),
            min_layers=1,
            max_layers=1,
            default_units="A_per_cm2",
            renderer="current_density",
            csv_check_type="max_current_density",
            abbreviation="CD",
        ),
        CheckTypeSpec(
            key="max_dimension",
            label="Maximum array dimension",
            layer_roles=(),
            min_layers=0,
            max_layers=None,
            default_units="count",
            renderer="max_dimension",
            csv_check_type="max_dimension",
            abbreviation="DIM",
        ),
        CheckTypeSpec(
            key="density_window",
            label="Density window bound",
            layer_roles=(),
            min_layers=0,
            max_layers=None,
            default_units="percent",
            renderer="density_window",
            csv_check_type="density_window",
            abbreviation="DENS",
        ),
    )
}

CHECK_TYPE_ORDER: tuple[str, ...] = tuple(CHECK_TYPES.keys())


@dataclass(frozen=True)
class ParameterTypeSpec:
    key: str
    label: str
    default_units: str
    renderer: str  # key into extraction_canvas.RENDERERS


PARAMETER_TYPES: dict[str, ParameterTypeSpec] = {
    spec.key: spec
    for spec in (
        ParameterTypeSpec(
            key="sheet_resistance",
            label="Sheet resistance",
            default_units="ohm_per_square",
            renderer="sheet_resistance",
        ),
        ParameterTypeSpec(
            key="contact_resistance",
            label="Contact resistance",
            default_units="ohm_per_via",
            renderer="contact_resistance",
        ),
        ParameterTypeSpec(
            key="fringe_capacitance",
            label="Fringe capacitance",
            default_units="fF_per_um",
            renderer="fringe_capacitance",
        ),
        ParameterTypeSpec(
            key="broadside_capacitance",
            label="Broadside capacitance",
            default_units="fF_per_um2",
            renderer="broadside_capacitance",
        ),
        ParameterTypeSpec(
            key="overlap_capacitance",
            label="Overlap capacitance",
            default_units="fF",
            renderer="overlap_capacitance",
        ),
        ParameterTypeSpec(
            key="mutual_capacitance",
            label="Mutual capacitance",
            default_units="fF_per_um",
            renderer="mutual_capacitance",
        ),
        ParameterTypeSpec(
            key="line_resistance_per_length",
            label="Line resistance per length",
            default_units="ohm",
            renderer="line_resistance",
        ),
    )
}

PARAMETER_TYPE_ORDER: tuple[str, ...] = tuple(PARAMETER_TYPES.keys())


@dataclass(frozen=True)
class DeviceExtractionTypeSpec:
    key: str
    label: str
    renderer: str  # key into device_canvas.RENDERERS


DEVICE_EXTRACTION_TYPES: dict[str, DeviceExtractionTypeSpec] = {
    spec.key: spec
    for spec in (
        DeviceExtractionTypeSpec(
            key="native",
            label="Native (layer-stack overlap)",
            renderer="native_stack",
        ),
        DeviceExtractionTypeSpec(
            key="hierarchical",
            label="Hierarchical (schematic composition)",
            renderer="hierarchical_composition",
        ),
    )
}

DEVICE_EXTRACTION_TYPE_ORDER: tuple[str, ...] = tuple(DEVICE_EXTRACTION_TYPES.keys())

# Display labels for models.CORNERS. Purely cosmetic (the Parameter
# Cards tab's corner picker); the corner key itself (tt/ff/ss/mc) is
# what selects the models/<corner>/ directory these real, hand-authored
# (or wizard-edited) parameter-card text files live under -- see
# docs/ADR/0004-compact-model-parameter-linkage.md.
CORNER_LABELS: dict[str, str] = {
    "tt": "TT (nominal)",
    "ff": "FF (fast)",
    "ss": "SS (slow)",
    "mc": "MC (Monte Carlo)",
}
