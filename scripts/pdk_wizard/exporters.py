"""Regenerate the final-format artifacts from a ``Project``.

Every function here renders one downstream file's exact syntax from the
program-format ``rules_db/`` data. This is the only place in the wizard
that needs to know KLayout DRC scripting, LEF-adjacent CSV columns, or
KLayout's layer-properties XML — everything else in the tool works with
the plain dataclasses in ``models.py``. See
docs/ADR/0002-rule-database-and-pdk-wizard.md.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from .models import FILL_MARKER, DesignRule, ExtractionParameter, Project
from .project_io import REPO_ROOT
from .schema import CHECK_TYPES, PARAMETER_TYPES

LYP_PATH = REPO_ROOT / "libs.tech/openmempdk/klayout/openmempdk.lyp"
LAYER_MAP_PATH = REPO_ROOT / "libs.tech/openmempdk/klayout/openmempdk_layers.map"
FOUNDRY_LAYER_MAP_CSV = REPO_ROOT / "docs/foundry_handoff_template/layer_map.csv"
FOUNDRY_DESIGN_RULES_CSV = REPO_ROOT / "docs/foundry_handoff_template/design_rules.csv"
DRC_DECK_PATH = REPO_ROOT / "drc/rules.lydrc"
FOUNDRY_PEX_PARAMETERS_CSV = REPO_ROOT / "docs/foundry_handoff_template/pex_parameters.csv"
PEX_DECK_PATH = REPO_ROOT / "pex/rules.tcl"

GENERATED_NOTICE = (
    "GENERATED FILE - do not hand edit. Source of truth is rules_db/; "
    "regenerate via scripts/pdk_wizard (see docs/ADR/0002-rule-database-and-pdk-wizard.md)."
)


def _fill(value) -> str:
    if value is None or value == "":
        return FILL_MARKER
    return str(value)


def layer_properties_xml(project: Project) -> str:
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<!-- {} -->".format(GENERATED_NOTICE), "<layer-properties>"]
    for layer in project.sorted_layers():
        if layer.gds_layer is None or layer.gds_datatype is None:
            continue
        lines.append(" <properties>")
        lines.append(f"  <source>{layer.gds_layer}/{layer.gds_datatype}@1</source>")
        lines.append(f"  <name>{layer.name}</name>")
        lines.append(f"  <frame-color>{layer.frame_color}</frame-color>")
        lines.append(f"  <fill-color>{layer.fill_color}</fill-color>")
        lines.append(" </properties>")
    lines.append("</layer-properties>")
    return "\n".join(lines) + "\n"


def layer_map_txt(project: Project) -> str:
    lines = [f"# OpenMemPDK layer map -- {GENERATED_NOTICE}"]
    for layer in project.sorted_layers():
        if layer.gds_layer is None or layer.gds_datatype is None:
            continue
        lines.append(f"{layer.name:<7} {layer.gds_layer:<3} {layer.gds_datatype}")
    return "\n".join(lines) + "\n"


def layer_map_csv(project: Project) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["public_name", "gds_layer", "gds_datatype", "purpose", "streamout_allowed", "notes"])
    for layer in project.sorted_layers():
        writer.writerow(
            [
                layer.name,
                _fill(layer.gds_layer),
                _fill(layer.gds_datatype),
                layer.purpose,
                _fill(layer.streamout_allowed),
                layer.notes,
            ]
        )
    return buf.getvalue()


def design_rules_csv(project: Project) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "rule_id",
            "rule_description",
            "value",
            "units",
            "applies_to",
            "net_qualifier",
            "source_provenance",
            "classification",
            "condition",
            "process_revision",
            "owner",
            "check_type",
        ]
    )
    for rule in project.design_rules:
        spec = CHECK_TYPES[rule.check_type]
        writer.writerow(
            [
                rule.rule_id,
                rule.description,
                _fill(rule.value),
                rule.units,
                spec.applies_to_text(rule.layers, rule.applies_to_override),
                rule.net_qualifier,
                _fill(rule.source_provenance),
                _fill(rule.classification),
                _fill(rule.condition),
                _fill(rule.process_revision),
                _fill(rule.owner),
                spec.csv_check_type,
            ]
        )
    return buf.getvalue()


def _const_name(rule: DesignRule) -> str:
    return "v_" + rule.rule_id.lower().replace(".", "_")


def _layer_var(name: str) -> str:
    return name.lower()


def drc_deck(project: Project) -> str:
    layers = project.sorted_layers()
    layer_names_used = {name for rule in project.design_rules for name in rule.layers}

    rules_by_type: dict[str, list[DesignRule]] = {}
    for rule in project.design_rules:
        rules_by_type.setdefault(rule.check_type, []).append(rule)

    # The max_current_density proxy below intersects a layer with PIN even
    # though no rule's `layers` field names PIN, so make sure it's an
    # available `input()` whenever that check_type is in use.
    if rules_by_type.get("max_current_density"):
        layer_names_used.add("PIN")

    used_layers = [layer for layer in layers if layer.name in layer_names_used and layer.gds_layer is not None]

    lines = [
        f"# OpenMemPDK KLayout DRC deck -- {GENERATED_NOTICE}",
        "#",
        "# Numerical values remain provisional demonstrator placeholders unless a",
        "# rule's status in rules_db/design_rules.yaml is 'confirmed'.",
        "",
        'report("OpenMemPDK placeholder DRC")',
        "",
        "dbu_um = 0.001",
        "",
    ]

    for layer in used_layers:
        lines.append(f"{_layer_var(layer.name)} = input({layer.gds_layer}, {layer.gds_datatype})")
    lines.append("")

    valued_rules = [r for r in project.design_rules if r.value is not None]
    if valued_rules:
        lines.append("# Provisional values. TODO: Replace with traceable technology data.")
        for rule in valued_rules:
            comment_bits = []
            if rule.why:
                comment_bits.append(f"Why: {rule.why}.")
            if rule.source_provenance:
                comment_bits.append(f"Source: {rule.source_provenance}.")
            comment = ("  # " + " ".join(comment_bits)) if comment_bits else ""
            lines.append(f"{_const_name(rule)} = {rule.value}{comment}")
        lines.append("")

    def output_id(rule: DesignRule, suffix: str) -> str:
        return ".".join(rule.layers[:1] + [suffix]) if rule.layers else f"{rule.rule_id}.{suffix}"

    for rule in rules_by_type.get("min_width", []):
        if rule.value is None or not rule.layers:
            continue
        layer = rule.layers[0]
        lines.append(
            f'{_layer_var(layer)}.width({_const_name(rule)}.um).output('
            f'"{output_id(rule, "WIDTH")}", "{rule.description}")'
        )
    if rules_by_type.get("min_width"):
        lines.append("")

    for rule in rules_by_type.get("min_spacing", []):
        if rule.value is None or not rule.layers:
            continue
        layer = rule.layers[0]
        lines.append(
            f'{_layer_var(layer)}.space({_const_name(rule)}.um).output('
            f'"{output_id(rule, "SPACE")}", "{rule.description}")'
        )
    if rules_by_type.get("min_spacing"):
        lines.append("")

    for rule in rules_by_type.get("min_overlap", []):
        if rule.value is None or len(rule.layers) < 2:
            continue
        expr = " & ".join(_layer_var(name) for name in rule.layers)
        var = f"overlap_{rule.rule_id.lower().replace('.', '_')}"
        lines.append(f"{var} = {expr}")
        lines.append(
            f"{var}.sized(-{_const_name(rule)}.um).output(\n"
            f'  "{rule.rule_id}",\n'
            f'  "{rule.description}"\n'
            f")"
        )
    if rules_by_type.get("min_overlap"):
        lines.append("")

    for rule in rules_by_type.get("min_enclosure", []):
        if rule.value is None or len(rule.layers) < 2:
            continue
        inner, outer = rule.layers[0], rule.layers[1]
        lines.append(
            f"{_layer_var(inner)}.enclosing({_layer_var(outer)}, {_const_name(rule)}.um).output(\n"
            f'  "{rule.rule_id}",\n'
            f'  "{rule.description}"\n'
            f")"
        )
    if rules_by_type.get("min_enclosure"):
        lines.append("")

    for rule in rules_by_type.get("max_length", []):
        if rule.value is None or not rule.layers:
            continue
        layer = rule.layers[0]
        var = _layer_var(layer)
        long_var = f"long_{var}_{rule.rule_id.lower().replace('.', '_')}"
        lines.append(
            f"{long_var} = {var}.with_bbox_width({_const_name(rule)}.um) + "
            f"{var}.with_bbox_height({_const_name(rule)}.um)"
        )
        lines.append(f'{long_var}.output("{rule.rule_id}", "{rule.description}")')
    if rules_by_type.get("max_length"):
        lines.append("")

    if rules_by_type.get("max_current_density"):
        lines.append(
            "# TODO: Replace this geometric proxy with actual current-density analysis"
        )
        lines.append("# once extraction and simulation are integrated.")
        for rule in rules_by_type["max_current_density"]:
            if not rule.layers:
                continue
            layer = rule.layers[0]
            lines.append(
                f'({_layer_var(layer)} & pin).output(\n'
                f'  "{rule.rule_id}",\n'
                f'  "{rule.description} -- placeholder current-density marker, limit '
                f'{rule.value if rule.value is not None else "TBD"} {rule.units}: requires extracted current information to become meaningful"\n'
                f")"
            )
        lines.append("")

    unhandled = [
        rule
        for check_type in ("max_dimension", "density_window")
        for rule in rules_by_type.get(check_type, [])
    ]
    if unhandled:
        lines.append(
            "# TODO: The following rules have no generic KLayout translation yet"
        )
        lines.append(
            "# (they describe array/device-level bounds rather than a single layer's"
        )
        lines.append("# geometry). Author these checks by hand once a convention exists.")
        for rule in unhandled:
            value_text = rule.value if rule.value is not None else "TBD"
            lines.append(f"# {rule.rule_id}: {rule.description} (limit: {value_text} {rule.units})")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def extraction_parameters_csv(project: Project) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["layer_or_interface", "parameter_type", "value", "units", "conditions", "source_provenance"]
    )
    for param in project.extraction_parameters:
        writer.writerow(
            [
                param.layer_or_interface,
                param.parameter_type,
                _fill(param.value),
                param.units,
                _fill(param.conditions),
                _fill(param.source_provenance),
            ]
        )
    return buf.getvalue()


def pex_deck(project: Project) -> str:
    by_type: dict[str, list[ExtractionParameter]] = {}
    for param in project.extraction_parameters:
        by_type.setdefault(param.parameter_type, []).append(param)

    lines = [
        f"# OpenMemPDK parasitic extraction placeholder -- {GENERATED_NOTICE}",
        "namespace eval ::openmempdk::pex {",
    ]
    for parameter_type in PARAMETER_TYPES:
        params = by_type.get(parameter_type)
        if not params:
            continue
        lines.append(f"    variable {parameter_type}")
        lines.append(f"    array set {parameter_type} {{")
        for param in params:
            value = "" if param.value is None else param.value
            lines.append(f'        {param.layer_or_interface} "{value}"')
        lines.append("    }")
        lines.append("")

    lines.append("    proc describe {} {")
    lines.append("        return {")
    lines.append(
        "            TODO: populate sheet resistance, contact resistance, fringe/broadside/"
    )
    lines.append(
        "            overlap capacitance, mutual capacitance, and line resistance from"
    )
    lines.append("            validated data. See rules_db/extraction_parameters.yaml.")
    lines.append("        }")
    lines.append("    }")
    lines.append("}")
    return "\n".join(lines).rstrip() + "\n"


def export_all(project: Project) -> list[Path]:
    """Regenerate every final-format artifact and return the paths written."""

    written = []
    for path, content in (
        (LYP_PATH, layer_properties_xml(project)),
        (LAYER_MAP_PATH, layer_map_txt(project)),
        (FOUNDRY_LAYER_MAP_CSV, layer_map_csv(project)),
        (FOUNDRY_DESIGN_RULES_CSV, design_rules_csv(project)),
        (DRC_DECK_PATH, drc_deck(project)),
        (FOUNDRY_PEX_PARAMETERS_CSV, extraction_parameters_csv(project)),
        (PEX_DECK_PATH, pex_deck(project)),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        written.append(path)
    return written
