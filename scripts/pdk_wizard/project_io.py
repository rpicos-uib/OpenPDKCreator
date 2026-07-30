"""Program-format persistence: load/save ``rules_db/*.yaml``.

This module only knows about the internal, full-metadata representation
of the rule database. Regenerating the final-format files that downstream
tools consume is a separate concern handled by ``exporters.py`` — see
docs/ADR/0002-rule-database-and-pdk-wizard.md for why the two are kept
apart.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import yaml

from .models import DesignRule, ExtractionParameter, Layer, Project

REPO_ROOT = Path(__file__).resolve().parents[2]
RULES_DB_DIR = REPO_ROOT / "rules_db"
LAYERS_FILE = RULES_DB_DIR / "layers.yaml"
DESIGN_RULES_FILE = RULES_DB_DIR / "design_rules.yaml"
EXTRACTION_PARAMETERS_FILE = RULES_DB_DIR / "extraction_parameters.yaml"


def _dump(records: list) -> str:
    data = [dataclasses.asdict(record) for record in records]
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def _load(path: Path, cls):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or []
    return [cls(**row) for row in data]


def load_project(rules_db_dir: Path = RULES_DB_DIR) -> Project:
    layers = _load(rules_db_dir / "layers.yaml", Layer)
    design_rules = _load(rules_db_dir / "design_rules.yaml", DesignRule)
    extraction_parameters = _load(
        rules_db_dir / "extraction_parameters.yaml", ExtractionParameter
    )
    return Project(
        layers=layers, design_rules=design_rules, extraction_parameters=extraction_parameters
    )


def save_program_format(project: Project, rules_db_dir: Path = RULES_DB_DIR) -> None:
    """Write only the program-format YAML files.

    Callers that also want the final-format artifacts regenerated (the
    normal case for the GUI's Save action) should call
    ``exporters.export_all`` as well; this function is kept independent so
    the wizard's core save/load round trip has no dependency on the
    exporters, and can be tested or scripted on its own.
    """

    rules_db_dir.mkdir(parents=True, exist_ok=True)
    (rules_db_dir / "layers.yaml").write_text(_dump(project.layers), encoding="utf-8")
    (rules_db_dir / "design_rules.yaml").write_text(
        _dump(project.design_rules), encoding="utf-8"
    )
    (rules_db_dir / "extraction_parameters.yaml").write_text(
        _dump(project.extraction_parameters), encoding="utf-8"
    )
