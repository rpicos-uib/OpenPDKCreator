#!/usr/bin/env python3
"""Import a real, external open_pdks-format PDK into `projects/<name>/`,
so it becomes visible and editable through the PDK Wizard.

The reverse direction of `scripts/export_open_pdks.py` (this repo's own
`cells/`/`models/` -> a real open_pdks tree), but honestly bounded: see
docs/ADR/0017-multi-project-support-and-open-pdks-import.md for the real
evidence (fetched against IHP's actual SG13G2 PDK) behind why this script
does NOT attempt to fully "decompile" a real PDK's DRC/LVS logic -- no
generic algorithm exists for that, and this script doesn't pretend
otherwise. Four phases, each independently real and verifiable:

  A. Layer import from the target's real KLayout `.lyp` -- reliable,
     every real `.lyp` entry has the four fields this project's own
     `Layer` model already tracks.
  B. Technology file linking -- real files copied verbatim into
     `projects/<name>/libs.tech/<tool>/`, never parsed. A human
     consults them directly while authoring design rules by hand.
  C. Device/cell view linking -- reuses `element_scaffold.
     scaffold_device_directories` (the same function the New Element
     wizard already uses) plus a plain file copy, for whichever real
     per-device views the target's `libs.ref/<family>/` actually has.
  D. Best-effort design-rule extraction -- regex-based (KLayout DRC is
     a full Ruby DSL, genuinely unparseable generically), scoped to the
     one real, recognizable pattern confirmed against IHP's actual
     deck. Every rule it emits stays `status: placeholder`; every
     construct it can't confidently parse is counted and reported by
     file:line, never silently dropped.

Usable two ways, like `eda_tools.py`/`export_open_pdks.py`:

    python3 scripts/import_open_pdks.py <path-to-external-pdk-root> \
        --name ihp_sg13g2 --family sg13g2_pr
    python3 scripts/import_open_pdks.py <path> --dry-run
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from pdk_wizard import project_io, project_paths  # noqa: E402
from pdk_wizard.element_scaffold import scaffold_device_directories  # noqa: E402
from pdk_wizard.models import DesignRule, Layer  # noqa: E402

TOOL_DIRS = ("magic", "klayout", "netgen", "lef")

# Real open_pdks packaged-view directory -> (cells/<Device>/<view> name,
# real file extension), the same mapping export_open_pdks.py's own
# VIEW_MAP uses, inverted -- see docs/ADR/0014.
VIEW_DIR_TO_CELLS_VIEW: dict[str, tuple[str, str]] = {
    "mag": ("layout", "mag"),
    "xschem": ("symbol", "sym"),
    "spice": ("spice", "spice"),
    "veriloga": ("veriloga", "va"),
    "verilog": ("verilog", "v"),
    "lib": ("liberty", "lib"),
    "lef": ("lef", "lef"),
    "extracted": ("extracted", "tcl"),
}

# KLayout DRC method -> this project's own schema.CHECK_TYPES key. `sep`
# (separation between two derived regions) has no exact equivalent in
# this project's vocabulary; mapped to the closest fit, min_spacing --
# documented honestly in each emitted rule's own `why` field, not
# silently asserted as equivalent.
DRC_METHOD_TO_CHECK_TYPE = {
    "width": "min_width",
    "space": "min_spacing",
    "sep": "min_spacing",
}


@dataclass
class ImportSummary:
    layers_imported: int = 0
    tech_files_by_tool: dict[str, int] = field(default_factory=dict)
    device_view_counts: dict[str, int] = field(default_factory=dict)
    reference_files_linked: int = 0
    device_link_notes: list[str] = field(default_factory=list)
    rules_extracted: int = 0
    rules_skipped: list[str] = field(default_factory=list)


# -- Phase A: layer import --------------------------------------------

def find_lyp(pdk_root: Path) -> Path | None:
    candidates = sorted((pdk_root / "libs.tech").glob("**/*.lyp"))
    return candidates[0] if candidates else None


def _parse_source(source: str) -> tuple[int | None, int | None]:
    """"40/0" or "40/0@1" -> (40, 0). Real open_pdks .lyp files use
    both forms (confirmed: this repo's own generator always appends
    "@1"; IHP's real sg13g2.lyp never does) -- handles both."""

    at_index = source.find("@")
    if at_index != -1:
        source = source[:at_index]
    parts = source.split("/")
    if len(parts) != 2:
        return None, None
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return None, None


def import_layers(pdk_root: Path, lyp_path: Path) -> list[Layer]:
    """Every real `<properties>` block's name/source/frame-color/
    fill-color -- confirmed present on every entry of a real, fetched
    open_pdks .lyp (IHP's sg13g2.lyp), the reliable subset. Deliberately
    does NOT try to split `<name>` into a "layer name" + "purpose": a
    real foundry .lyp's own `<name>` values (e.g. "Substrate.drawing",
    "Substrate.text") are already KLayout's own unique identifiers, and
    real data (confirmed against IHP's own file) uses far more distinct
    trailing segments than this project's own `Layer.purpose` field was
    ever meant to enumerate (dither-pattern/line-style legend entries,
    not real purposes, are among them) -- using the whole real `<name>`
    verbatim avoids both misclassifying those and silently colliding
    multiple real, distinct layers onto the same `Layer.name`."""

    tree = ET.parse(lyp_path)
    layers: list[Layer] = []
    today = datetime.date.today().isoformat()
    rel = lyp_path.relative_to(pdk_root) if pdk_root in lyp_path.parents else lyp_path
    for props in tree.getroot().findall("properties"):
        name_el = props.find("name")
        source_el = props.find("source")
        if name_el is None or source_el is None or not (name_el.text or "").strip():
            continue
        if not (source_el.text or "").strip():
            continue
        gds_layer, gds_datatype = _parse_source(source_el.text.strip())
        frame_el = props.find("frame-color")
        fill_el = props.find("fill-color")
        layers.append(
            Layer(
                name=name_el.text.strip(),
                gds_layer=gds_layer,
                gds_datatype=gds_datatype,
                purpose="drawing",
                frame_color=(frame_el.text or "#7f7f7f").strip() if frame_el is not None and frame_el.text else "#7f7f7f",
                fill_color=(fill_el.text or "#d9d9d9").strip() if fill_el is not None and fill_el.text else "#d9d9d9",
                status="placeholder",
                notes=f"Imported from {rel} via scripts/import_open_pdks.py on {today}. "
                      f"Real GDS layer/datatype/color; plane/stack_order/streamout_allowed "
                      f"not derivable from a .lyp and still need a human decision.",
            )
        )
    return layers


# -- Phase B: technology file linking -----------------------------------

def link_tech_files(pdk_root: Path, dest_libs_tech: Path, dry_run: bool) -> dict[str, int]:
    counts: dict[str, int] = {}
    today = datetime.date.today().isoformat()
    for tool in TOOL_DIRS:
        src_dir = pdk_root / "libs.tech" / tool
        if not src_dir.is_dir():
            continue
        dest_dir = dest_libs_tech / tool
        written = 0
        for src_file in sorted(src_dir.rglob("*")):
            if src_file.is_dir():
                continue
            rel = src_file.relative_to(src_dir)
            written += 1
            if dry_run:
                continue
            dest_file = dest_dir / rel
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src_file, dest_file)
        if written and not dry_run:
            (dest_dir / "README.md").write_text(
                f"# Imported {tool} technology files\n\n"
                f"Real, unmodified files copied from `{pdk_root}` "
                f"(`libs.tech/{tool}/`) via `scripts/import_open_pdks.py` "
                f"on {today}. Never hand-edit -- re-import instead.\n\n"
                f"This project's own `rules_db/` schema does not "
                f"understand this PDK's own DRC/LVS logic (see "
                f"docs/ADR/0017-multi-project-support-and-open-pdks-import.md). "
                f"Consult these real files directly while authoring "
                f"`design_rules.yaml`/`extraction_parameters.yaml`/"
                f"`devices.yaml` through the wizard.\n",
                encoding="utf-8",
            )
        counts[tool] = written
    return counts


# -- Phase C: device/cell view linking -----------------------------------

def link_device_views(
    pdk_root: Path, family: str, cells_dir: Path, libs_tech_dir: Path, dry_run: bool
) -> tuple[dict[str, int], int, list[str]]:
    """Returns (per-device view-file counts, reference-files-linked
    count, notes). Exactly one of the first two is ever non-empty/
    non-zero: a real per-device split (per-device counts) or the
    honest, no-split fallback (a reference-file count), never both."""

    family_dir = pdk_root / "libs.ref" / family
    if not family_dir.is_dir():
        return {}, 0, [f"libs.ref/{family}/ not found under {pdk_root} -- nothing to link"]

    # Real open_pdks naming convention (ADR 0014): <packaged-view>/
    # <family>__<tag>[__<corner>].<ext>
    tag_pattern = re.compile(rf"^{re.escape(family)}__([A-Za-z0-9]+)(?:__.*)?\.")

    per_view_files: dict[str, list[Path]] = {}
    device_tags: set[str] = set()
    for view_dir in sorted(p for p in family_dir.iterdir() if p.is_dir()):
        files = sorted(p for p in view_dir.iterdir() if p.is_file())
        per_view_files[view_dir.name] = files
        for f in files:
            match = tag_pattern.match(f.name)
            if match:
                device_tags.add(match.group(1))

    notes: list[str] = []
    total_files = sum(len(v) for v in per_view_files.values())

    if not device_tags:
        # Real, honest fallback (confirmed for IHP's own libs.ref/
        # sg13g2_pr/, which is a single gds/sg13g2_pr.gds -- no
        # per-device split at all): link everything found as one
        # technology-level reference, never pretend to split it.
        written = 0
        for view_dir_name, files in per_view_files.items():
            if not files:
                continue
            dest_dir = libs_tech_dir / "imported_reference" / family / view_dir_name
            for f in files:
                written += 1
                if dry_run:
                    continue
                dest_dir.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, dest_dir / f.name)
        notes.append(
            f"libs.ref/{family}/ has no recognized per-device "
            f"<family>__<tag>.<ext> split ({total_files} file(s) found "
            f"across {len(per_view_files)} view dir(s)) -- linked as "
            f"technology-level reference under "
            f"libs.tech/imported_reference/{family}/, not split per device."
        )
        return {}, written, notes

    counts: dict[str, int] = {}
    for tag in sorted(device_tags):
        device_id = tag.upper()
        if not dry_run:
            scaffold_device_directories(cells_dir, device_id, "native")
        for view_dir_name, files in per_view_files.items():
            mapped = VIEW_DIR_TO_CELLS_VIEW.get(view_dir_name)
            if mapped is None:
                continue
            cells_view, ext = mapped
            for f in files:
                match = tag_pattern.match(f.name)
                if not match or match.group(1) != tag:
                    continue
                counts[device_id] = counts.get(device_id, 0) + 1
                if dry_run:
                    continue
                dest = cells_dir / device_id / cells_view / f"{tag.lower()}.{ext}"
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, dest)
    notes.append(f"{len(device_tags)} device(s) recognized under libs.ref/{family}/: {', '.join(sorted(t.upper() for t in device_tags))}")
    return counts, 0, notes


# -- Phase D: best-effort design-rule extraction -------------------------

_VALUE_ASSIGN_RE = re.compile(r"(\w+)\s*=\s*drc_rules\[['\"](\w+)['\"]\]")
_CHECK_CALL_RE = re.compile(
    r"(\w+)\s*=\s*(\S+?)\.(width|space|sep)\(([^)]*)\)"
)
_VALUE_VAR_IN_ARGS_RE = re.compile(r"(\w+)\.um")
_OUTPUT_CALL_RE = re.compile(
    r"(\w+)\.output\(\s*['\"]([^'\"]+)['\"]\s*,\s*(?:\r?\n\s*)?\"([^\"]*)\""
)


def _load_json_config(search_root: Path) -> dict[str, float]:
    """The first *_default.json (or *.json containing a "drc_rules"
    key) found under *search_root* -- real evidence (IHP's own
    sg13g2_tech_default.json) confirmed the real numeric values a
    KLayout DRC deck's drc_rules['KEY'] lookups resolve against live in
    exactly this shape: {"drc_rules": {"KEY": value, ...}}."""

    for candidate in sorted(search_root.rglob("*.json")):
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict) and isinstance(data.get("drc_rules"), dict):
            return {k: v for k, v in data["drc_rules"].items() if isinstance(v, (int, float))}
    return {}


def extract_design_rules(pdk_root: Path, drc_root: Path | None) -> tuple[list[DesignRule], list[str]]:
    """Regex-based, deliberately bounded to the one real pattern
    confirmed against IHP's actual rule-deck source (see this module's
    own docstring and docs/ADR/0017). Returns (emitted rules, skipped
    construct descriptions -- each with a real file:line)."""

    if drc_root is None or not drc_root.is_dir():
        return [], []

    values_by_key = _load_json_config(drc_root)
    rules: list[DesignRule] = []
    skipped: list[str] = []

    for drc_file in sorted(drc_root.rglob("*.drc")):
        text = drc_file.read_text(encoding="utf-8", errors="replace")
        rel = drc_file.relative_to(pdk_root) if pdk_root in drc_file.parents else drc_file

        value_var_to_key: dict[str, str] = {}
        for match in _VALUE_ASSIGN_RE.finditer(text):
            value_var_to_key[match.group(1)] = match.group(2)

        # result_var -> (layer_expr, method, value_var, line_no)
        checks: dict[str, tuple[str, str, str | None, int]] = {}
        for match in _CHECK_CALL_RE.finditer(text):
            result_var, layer_expr, method, args = match.groups()
            value_match = _VALUE_VAR_IN_ARGS_RE.search(args)
            value_var = value_match.group(1) if value_match else None
            line_no = text.count("\n", 0, match.start()) + 1
            checks[result_var] = (layer_expr, method, value_var, line_no)

        matched_result_vars: set[str] = set()
        for match in _OUTPUT_CALL_RE.finditer(text):
            result_var, rule_id, description = match.groups()
            line_no = text.count("\n", 0, match.start()) + 1
            check = checks.get(result_var)
            if check is None:
                skipped.append(
                    f"{rel}:{line_no}: '{rule_id}' -- .output() on '{result_var}', "
                    f"which isn't a direct width()/space()/sep() result (a composite "
                    f"or derived check -- not auto-extracted)"
                )
                continue
            matched_result_vars.add(result_var)
            layer_expr, method, value_var, check_line = check
            json_key = value_var_to_key.get(value_var) if value_var else None
            value = values_by_key.get(json_key) if json_key else None
            rules.append(
                DesignRule(
                    rule_id=rule_id,
                    description=description.split(" : ", 1)[-1] if " : " in description else description,
                    check_type=DRC_METHOD_TO_CHECK_TYPE[method],
                    applies_to_override=f"{layer_expr} (real KLayout DRC expression, not resolved to a rules_db/ layer)",
                    value=float(value) if value is not None else None,
                    units="um",
                    source_provenance=f"{rel}:{check_line} (.output at :{line_no})",
                    why=f"Best-effort import from a real .{method}() check via scripts/import_open_pdks.py -- "
                        f"verify against the real source before trusting this value or mapping."
                        + ("" if method != "sep" else " ('sep' mapped to min_spacing, the closest existing check_type -- not an exact equivalent.)"),
                    status="placeholder",
                )
            )

        for result_var in checks:
            if result_var not in matched_result_vars:
                _, _, _, line_no = checks[result_var]
                skipped.append(
                    f"{rel}:{line_no}: '{result_var}' has a real width()/space()/sep() "
                    f"call but no matching .output() found on that exact variable "
                    f"(not auto-extracted)"
                )

    return rules, skipped


# -- CLI -------------------------------------------------------------------

def run_import(pdk_root: Path, name: str, family: str | None, dry_run: bool) -> ImportSummary:
    paths = project_paths.resolve(name)
    if paths.is_default:
        raise SystemExit("Refusing to import into the default 'openmempdk' project name -- pick a different --name.")

    summary = ImportSummary()

    lyp_path = find_lyp(pdk_root)
    if lyp_path is not None:
        layers = import_layers(pdk_root, lyp_path)
        summary.layers_imported = len(layers)
        if not dry_run and layers:
            project = project_io.load_project(paths.rules_db_dir)
            project.layers = layers
            project_io.save_program_format(project, paths.rules_db_dir)

    summary.tech_files_by_tool = link_tech_files(pdk_root, paths.libs_tech_dir, dry_run)

    if family:
        counts, reference_files, notes = link_device_views(
            pdk_root, family, paths.cells_dir, paths.libs_tech_dir, dry_run
        )
        summary.device_view_counts = counts
        summary.reference_files_linked = reference_files
        summary.device_link_notes = notes

    drc_root = pdk_root / "libs.tech" / "klayout" / "tech" / "drc"
    rules, skipped = extract_design_rules(pdk_root, drc_root if drc_root.is_dir() else None)
    summary.rules_extracted = len(rules)
    summary.rules_skipped = skipped
    if not dry_run and rules:
        project = project_io.load_project(paths.rules_db_dir)
        project.design_rules = list(project.design_rules) + rules
        project_io.save_program_format(project, paths.rules_db_dir)

    return summary


def print_summary(name: str, summary: ImportSummary, dry_run: bool) -> None:
    prefix = "[dry-run] would import" if dry_run else "Imported"
    print(f"{prefix} into projects/{name}/:")
    print(f"  layers: {summary.layers_imported}")
    for tool, count in summary.tech_files_by_tool.items():
        print(f"  libs.tech/{tool}/: {count} file(s)")
    for device_id, count in summary.device_view_counts.items():
        print(f"  cells/{device_id}/: {count} view file(s)")
    if summary.reference_files_linked:
        print(f"  libs.tech/imported_reference/: {summary.reference_files_linked} file(s)")
    for note in summary.device_link_notes:
        print(f"  note: {note}")
    print(f"  design rules extracted: {summary.rules_extracted} (status: placeholder, verify before trusting)")
    print(f"  design rules skipped (not auto-extracted): {len(summary.rules_skipped)}")
    for line in summary.rules_skipped:
        print(f"    - {line}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdk_root", type=Path, help="Root of the real, external open_pdks-format PDK to import")
    parser.add_argument(
        "--name", default=None,
        help="Project name -- lands in projects/<name>/. Defaults to pdk_root's own directory basename.",
    )
    parser.add_argument(
        "--family", default=None,
        help="libs.ref/<family>/ to link device views from (e.g. sg13g2_pr). Omit to skip device-view linking.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Report what would be imported without writing anything")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    pdk_root = args.pdk_root.resolve()
    if not pdk_root.is_dir():
        print(f"Not a directory: {pdk_root}", file=sys.stderr)
        return 2
    name = args.name or pdk_root.name
    summary = run_import(pdk_root, name, args.family, args.dry_run)
    print_summary(name, summary, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
