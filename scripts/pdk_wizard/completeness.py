"""Repo-wide "what's still a placeholder" scan for the Overview tab.

Two kinds of section are reported:

- Layers, Design Rules, and Extraction Rules are backed by ``rules_db/``
  and edited by this wizard, so their completeness comes directly from
  the ``Project`` objects (``is_placeholder()`` on each record type).
- Every other top-level directory under ``openmempdk/`` (models, cells,
  drc, lvs, pex, examples, ...) isn't editable here yet, so it is
  reported by scanning for the same TODO / FILL_THE_CORRECT_VALUE markers
  ``scripts/check_placeholders.py`` already looks for.
"""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass, field
from pathlib import Path

from .models import FILL_MARKER, Project
from .project_io import REPO_ROOT

# Directories rules_db/ and the wizard's own source own their completeness
# story elsewhere; don't double-count them in the generic scan.
_EXCLUDED_TOP_LEVEL = {"rules_db", "scripts"}
_MARKERS = ("TODO", "@TODO", FILL_MARKER)


def _load_check_placeholders():
    spec = importlib.util.spec_from_file_location(
        "check_placeholders", REPO_ROOT / "scripts" / "check_placeholders.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@dataclass
class SectionSummary:
    label: str
    editable: bool
    total: int
    placeholder: int
    files: list[Path] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return self.total > 0 and self.placeholder == 0

    @property
    def fraction_done(self) -> float:
        if self.total == 0:
            return 1.0
        return (self.total - self.placeholder) / self.total


def layer_summary(project: Project) -> SectionSummary:
    total = len(project.layers)
    placeholder = sum(1 for layer in project.layers if layer.is_placeholder())
    return SectionSummary(label="Layers", editable=True, total=total, placeholder=placeholder)


def design_rule_summary(project: Project) -> SectionSummary:
    total = len(project.design_rules)
    placeholder = sum(1 for rule in project.design_rules if rule.is_placeholder())
    return SectionSummary(
        label="Design Rules", editable=True, total=total, placeholder=placeholder
    )


def extraction_parameter_summary(project: Project) -> SectionSummary:
    total = len(project.extraction_parameters)
    placeholder = sum(1 for param in project.extraction_parameters if param.is_placeholder())
    return SectionSummary(
        label="Extraction Rules", editable=True, total=total, placeholder=placeholder
    )


def device_summary(project: Project) -> SectionSummary:
    total = len(project.devices)
    placeholder = sum(1 for device in project.devices if device.is_placeholder())
    return SectionSummary(label="Devices", editable=True, total=total, placeholder=placeholder)


def device_model_summary(project: Project) -> SectionSummary:
    total = len(project.device_models)
    placeholder = sum(1 for binding in project.device_models if binding.is_placeholder())
    return SectionSummary(label="Device Models", editable=True, total=total, placeholder=placeholder)


def repo_scan_summaries(root: Path = REPO_ROOT) -> list[SectionSummary]:
    check_placeholders = _load_check_placeholders()
    by_dir: dict[str, list[Path]] = {}
    for path in check_placeholders.iter_text_files(root):
        relative = path.relative_to(root)
        top = relative.parts[0]
        if top in _EXCLUDED_TOP_LEVEL:
            continue
        content = path.read_text(encoding="utf-8")
        if any(marker in content for marker in _MARKERS):
            by_dir.setdefault(top, []).append(relative)

    summaries = []
    for top in sorted(by_dir):
        files = sorted(by_dir[top])
        summaries.append(
            SectionSummary(
                label=top,
                editable=False,
                total=len(files),
                placeholder=len(files),
                files=files,
            )
        )
    return summaries


def overview(project: Project, root: Path = REPO_ROOT) -> list[SectionSummary]:
    """*root* is the project's own root to scan for open markers --
    defaults to this tool's own repository root (``openmempdk``'s), but
    a caller operating on a different project (see
    ``project_paths.py``) passes that project's own root instead, so
    the scan covers the active project, not always ``openmempdk``'s."""

    return [
        layer_summary(project),
        design_rule_summary(project),
        extraction_parameter_summary(project),
        device_summary(project),
        device_model_summary(project),
        *repo_scan_summaries(root),
    ]
