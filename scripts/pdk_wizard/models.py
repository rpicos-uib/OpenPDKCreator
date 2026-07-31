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


DEVICE_TYPE_NATIVE = "native"
DEVICE_TYPE_HIERARCHICAL = "hierarchical"

# Suffixes appended to a device's ``boolean_prefix`` when generating
# docs/foundry_handoff_template/lvs_boolean_rules.txt. These reproduce the
# constant names the hand-authored file used for MEM (MEM_ACTIVE,
# MEM_DEVICE, MEM_DEVICE_TERMINAL_TOP, ...) so that existing references to
# those names keep working once the file becomes generated. See
# docs/ADR/0003-device-recognition-rules.md.
NATIVE_BOOLEAN_SUFFIXES = (
    "ACTIVE",
    "DEVICE",
    "DEVICE_TERMINAL_TOP",
    "DEVICE_TERMINAL_BOTTOM",
    "DEVICE_EXCLUDE",
    "DEVICE_PARAMETER_AREA",
    "DEVICE_PARAMETER_PERIMETER",
)
HIERARCHICAL_BOOLEAN_SUFFIXES = ("COMPOSITE",)


@dataclass
class Device:
    """A single LVS device-recognition rule: how layout geometry (or, for a
    hierarchical device, other devices) maps onto a logical primitive.

    ``extraction_type`` is the key into ``schema.DEVICE_EXTRACTION_TYPES``.
    A ``native`` device is recognized directly from the overlap of
    ``stack_layers``, with ``terminals`` mapping a port role (``TE``,
    ``BE``, ...) to the layer that carries it -- this is the only kind of
    device an extractor can pull straight out of geometry. A
    ``hierarchical`` device (``MEMSER``, ``MEMPAR``, ``MEMANTI``,
    ``MEM1T1R``, ``MEMXBAR`` today) is a schematic-level composition of
    other devices named in ``composed_of``, per claude.md's "complex
    devices should be hierarchical compositions" principle; it has no
    layer stack of its own.

    ``boolean_overrides`` holds any already-known boolean/extraction rule
    text for this device, keyed by the suffix it fills in
    ``lvs_boolean_rules.txt`` (e.g. ``"ACTIVE": "m1 & memox & m2"``).
    A suffix with no override is exported as ``FILL_THE_CORRECT_VALUE``.
    """

    device_id: str
    label: str
    extraction_type: str = DEVICE_TYPE_NATIVE
    stack_layers: list[str] = field(default_factory=list)
    terminals: dict[str, str] = field(default_factory=dict)
    composed_of: list[str] = field(default_factory=list)
    boolean_prefix: str = ""
    boolean_overrides: dict[str, str] = field(default_factory=dict)
    area_parameter: str = ""
    perimeter_parameter: str = ""
    notes: str = ""
    why: str = ""
    status: str = STATUS_PLACEHOLDER

    def effective_boolean_prefix(self) -> str:
        return self.boolean_prefix or self.device_id

    def boolean_suffixes(self) -> tuple[str, ...]:
        return (
            NATIVE_BOOLEAN_SUFFIXES
            if self.extraction_type == DEVICE_TYPE_NATIVE
            else HIERARCHICAL_BOOLEAN_SUFFIXES
        )

    def is_placeholder(self) -> bool:
        if self.status == STATUS_PLACEHOLDER:
            return True
        if self.extraction_type == DEVICE_TYPE_NATIVE:
            return not self.stack_layers or not self.terminals
        return not self.composed_of


@dataclass
class Project:
    """The full in-memory rule database: everything the wizard edits."""

    layers: list[Layer] = field(default_factory=list)
    design_rules: list[DesignRule] = field(default_factory=list)
    extraction_parameters: list[ExtractionParameter] = field(default_factory=list)
    devices: list[Device] = field(default_factory=list)
    device_models: list["DeviceModel"] = field(default_factory=list)

    def layer_by_name(self, name: str) -> Layer | None:
        for layer in self.layers:
            if layer.name == name:
                return layer
        return None

    def sorted_layers(self) -> list[Layer]:
        return sorted(self.layers, key=lambda layer: layer.stack_order)

    def rules_for_layer(self, layer_name: str) -> list[DesignRule]:
        return [rule for rule in self.design_rules if layer_name in rule.layers]

    def device_by_id(self, device_id: str) -> Device | None:
        for device in self.devices:
            if device.device_id == device_id:
                return device
        return None

    def device_model_for(self, device_id: str) -> "DeviceModel | None":
        for binding in self.device_models:
            if binding.device_id == device_id:
                return binding
        return None

    def model_for_device(self, device_id: str) -> str | None:
        binding = self.device_model_for(device_id)
        return binding.model if binding else None


# Corners a model card can exist for -- three deterministic process
# corners plus "mc" for Monte-Carlo/statistical variability. Unlike an
# earlier draft, these are not a data domain the wizard computes: they
# are just the directories (models/<corner>/) a model's real,
# hand-authored SPICE/Verilog-A text files live under. See
# docs/ADR/0004-compact-model-parameter-linkage.md.
CORNERS: tuple[str, ...] = ("tt", "ff", "ss", "mc")


@dataclass
class DeviceModel:
    """The selector assigning an extracted (or virtual, model-only)
    device to a named compact model -- a single, corner-independent
    fact ("MEM uses the 'mem' model"). This is the whole of what this
    record does: ``model`` is just a name identifying a
    ``models/<corner>/<model>.{spice,va}`` file set.

    The model itself is real, hand-authored (or wizard-edited) text,
    split into two kinds of file: its equations (``models/<model>.
    {spice,va}``, corner-independent, see the Models tab) and its
    per-corner parameter *values* (``models/<corner>/<model>.
    {spice,va}``, values only, see the Parameter Cards tab) -- neither
    is generated from any parameter schema or Python template. A device's
    physical layer stack (``Device.stack_layers``, rules_db/devices.yaml)
    is completely independent of which model it is assigned here --
    swapping a device's model never requires a new layer. A device also
    need not have a matching ``Device`` (LVS) record at all -- e.g. a
    1T1R selector transistor's model can be defined here without the
    selector being independently, natively extracted. See the Device
    Models tab and docs/ADR/0004-compact-model-parameter-linkage.md.
    """

    device_id: str
    model: str = ""
    source_provenance: str = ""
    why: str = ""
    status: str = STATUS_PLACEHOLDER

    def is_placeholder(self) -> bool:
        return self.status == STATUS_PLACEHOLDER or not self.model
