"""Data model for the PDK Wizard's rule database.

These dataclasses are the in-memory representation of the program-format
records stored under ``rules_db/``. They intentionally carry more fields
than any single final-format file needs (e.g. ``why`` has no home in
``design_rules.csv``), because ``rules_db/`` is the authoritative source
and every final-format file is a lossy projection of it. See
docs/ADR/0002-rule-database-and-pdk-wizard.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field

STATUS_PLACEHOLDER = "placeholder"
STATUS_CONFIRMED = "confirmed"
STATUSES = (STATUS_PLACEHOLDER, STATUS_CONFIRMED)

FILL_MARKER = "FILL_THE_CORRECT_VALUE"


@dataclass
class Layer:
    """A single technology layer.

    ``stack_order`` is the field the Layers view's reposition helper
    edits: it is the vertical position used both for the cross-section
    preview and for the order layers are written out in every generated
    file, so reordering layers in the wizard reorders them everywhere.
    """

    name: str
    gds_layer: int | None = None
    gds_datatype: int | None = None
    purpose: str = "drawing"
    plane: str = "routing"
    stack_order: int = 0
    frame_color: str = "#7f7f7f"
    fill_color: str = "#d9d9d9"
    streamout_allowed: bool | None = None
    notes: str = ""
    status: str = STATUS_PLACEHOLDER

    def is_placeholder(self) -> bool:
        return (
            self.status == STATUS_PLACEHOLDER
            or self.gds_layer is None
            or self.gds_datatype is None
            or self.streamout_allowed is None
        )


@dataclass
class DesignRule:
    """A single design rule.

    ``layers`` holds the layer names the rule references, in an order
    whose meaning depends on ``check_type`` (see
    ``schema.CHECK_TYPES[check_type].layer_roles``) — for example
    ``min_enclosure`` reads ``layers`` as ``[inner, outer]``.

    ``applies_to_override`` lets a rule target something that is not a
    layer at all (e.g. "MEM array" for a crossbar dimension limit); when
    set it is used verbatim in place of a layers-derived "applies to"
    string.
    """

    rule_id: str
    description: str
    check_type: str
    layers: list[str] = field(default_factory=list)
    applies_to_override: str | None = None
    value: float | None = None
    units: str = ""
    net_qualifier: str = "not_applicable"
    classification: str = ""
    condition: str = ""
    process_revision: str = ""
    owner: str = ""
    source_provenance: str = ""
    why: str = ""
    status: str = STATUS_PLACEHOLDER

    def is_placeholder(self) -> bool:
        return self.status == STATUS_PLACEHOLDER or self.value is None


@dataclass
class ExtractionParameter:
    """A single parasitic-extraction (PEX) parameter.

    ``layer_or_interface`` is free text rather than a layer picker
    because not every value is a real layer name: some are a two-layer
    interface (``M1_to_MEMOX``), and some are architectural (``ROW_to_COL``
    for crossbar wires, ``MEM_STACK`` for the device stack,
    ``SELECTOR_PATH`` for the 1T1R selector contact). ``parameter_type``
    is the key into ``schema.PARAMETER_TYPES``, which is what the
    Extraction Rules tab's diagram renderer dispatches on.
    """

    param_id: str
    layer_or_interface: str
    parameter_type: str
    value: float | None = None
    units: str = ""
    conditions: str = ""
    source_provenance: str = ""
    why: str = ""
    status: str = STATUS_PLACEHOLDER

    def is_placeholder(self) -> bool:
        return self.status == STATUS_PLACEHOLDER or self.value is None


@dataclass
class Project:
    """The full in-memory rule database: everything the wizard edits."""

    layers: list[Layer] = field(default_factory=list)
    design_rules: list[DesignRule] = field(default_factory=list)
    extraction_parameters: list[ExtractionParameter] = field(default_factory=list)

    def layer_by_name(self, name: str) -> Layer | None:
        for layer in self.layers:
            if layer.name == name:
                return layer
        return None

    def sorted_layers(self) -> list[Layer]:
        return sorted(self.layers, key=lambda layer: layer.stack_order)

    def rules_for_layer(self, layer_name: str) -> list[DesignRule]:
        return [rule for rule in self.design_rules if layer_name in rule.layers]
