"""Multi-project support: resolve and activate a named project's own
``rules_db``/``cells``/``models``/``libs.tech`` directories, so the
wizard (and ``scripts/import_open_pdks.py``) can operate on something
other than ``openmempdk``'s own, default, repository-root project. See
docs/ADR/0017-multi-project-support-and-open-pdks-import.md.

``openmempdk`` itself is untouched by any of this: it stays exactly
where it is today, at the repository root, the implicit default
project when no name is given. Every other project lives as one
self-contained subtree, ``projects/<name>/{rules_db,cells,models,
libs.tech}/`` -- created, used, or imported into, but always the one
place a given project's data lives.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import project_io
from .gui import element_view, extracted_view, models_view, new_element_wizard, parameter_cards_view, symbol_view

PROJECTS_DIR = project_io.REPO_ROOT / "projects"

# The four gui/*.py modules that each define their own CELLS_DIR/
# REPO_ROOT the same way (a fresh `REPO_ROOT / "cells"` at import
# time) -- see docs/ADR/0017's Context for how this list was confirmed
# by reading every gui/*.py file, not assumed.
_CELLS_DIR_MODULES = (element_view, symbol_view, extracted_view, new_element_wizard)

# The two gui/*.py modules that only ever need MODELS_DIR redirected
# (imported directly from project_io, no local CELLS_DIR/REPO_ROOT of
# their own).
_MODELS_DIR_MODULES = (models_view, parameter_cards_view)


@dataclass(frozen=True)
class ProjectPaths:
    name: str
    is_default: bool
    project_root: Path | None  # None for the default (openmempdk) project
    rules_db_dir: Path
    cells_dir: Path
    models_dir: Path
    libs_tech_dir: Path | None  # None for the default project
    scan_root: Path  # what completeness.overview()'s repo_scan_summaries() should scan


def resolve(name: str | None) -> ProjectPaths:
    """The real, on-disk paths for project *name*.

    ``None`` (or the literal string ``"openmempdk"``) resolves to
    today's real, unchanged repository-root paths -- ``openmempdk`` is
    never aliased into ``projects/openmempdk/``, so there is never more
    than one on-disk location for the same project's data. Any other
    name resolves to ``projects/<name>/...`` -- this function only
    computes the paths; it does not create anything on disk (both the
    wizard's own load and ``project_io.load_project`` already treat a
    missing ``rules_db_dir`` as an empty ``Project``, which is what
    makes opening a not-yet-existing name genuinely start a new,
    blank project rather than erroring).
    """

    if name is None or name == "openmempdk":
        return ProjectPaths(
            name="openmempdk",
            is_default=True,
            project_root=None,
            rules_db_dir=project_io.RULES_DB_DIR,
            cells_dir=project_io.REPO_ROOT / "cells",
            models_dir=project_io.MODELS_DIR,
            libs_tech_dir=None,
            scan_root=project_io.REPO_ROOT,
        )

    project_root = PROJECTS_DIR / name
    return ProjectPaths(
        name=name,
        is_default=False,
        project_root=project_root,
        rules_db_dir=project_root / "rules_db",
        cells_dir=project_root / "cells",
        models_dir=project_root / "models",
        libs_tech_dir=project_root / "libs.tech",
        scan_root=project_root,
    )


def activate(paths: ProjectPaths) -> None:
    """Reassigns every gui/*.py module's ``CELLS_DIR``/``REPO_ROOT``/
    ``MODELS_DIR`` constant to match *paths*, so every tab operates on
    the chosen project instead of ``openmempdk``'s own. The same
    mechanism ``scripts/pdk_wizard/tests/test_gui.py``'s own
    ``_isolated_wizard_app`` already proves correct (``mock.patch.
    multiple`` against these exact names, to redirect a real
    ``WizardApp`` into a scratch directory for testing) -- made real
    and permanent here instead of a reverted test patch. Must be called
    before constructing any tab view.

    Deliberately does NOT touch ``gui/docs_view.py``'s own
    ``REPO_ROOT``: the Docs tab always shows this tool's own
    documentation/ADRs regardless of which project is active, since an
    arbitrary imported PDK has no reason to have ``docs/`` in this
    project's own expected shape. Also does not touch
    ``completeness.REPO_ROOT`` -- that constant does double duty
    (locating the wizard's own ``check_placeholders.py`` script *and*
    `repo_scan_summaries`'s default scan root), so redirecting it
    wholesale would break the former; ``gui/overview_view.py`` instead
    passes ``paths.scan_root`` to ``completeness.overview()`` directly.
    """

    module_repo_root = paths.project_root if paths.project_root is not None else project_io.REPO_ROOT
    for module in _CELLS_DIR_MODULES:
        module.CELLS_DIR = paths.cells_dir
        module.REPO_ROOT = module_repo_root

    element_view.MODELS_DIR = paths.models_dir
    for module in _MODELS_DIR_MODULES:
        module.MODELS_DIR = paths.models_dir
