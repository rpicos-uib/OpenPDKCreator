"""Geometry-only KLayout helper functions for OpenMemPDK primitives.

The functions in this module are intentionally conservative:

- they generate rectangles on canonical layers,
- they document parameter intent,
- they avoid making unsupported electrical assumptions.

Future work should wrap these helpers in full KLayout PCell declarations once
tool-version and packaging conventions are pinned.
"""

from __future__ import annotations

try:
    import klayout.db as kdb
except ImportError:  # pragma: no cover - import is tool-environment specific.
    kdb = None


LAYER_MAP = {
    "M1": (1, 0),
    "MEMOX": (10, 0),
    "M2": (2, 0),
    "MEMVIA": (20, 0),
    "PIN": (30, 0),
    "TEXT": (31, 0),
}


def _require_kdb() -> None:
    if kdb is None:
        raise RuntimeError("KLayout Python API is not available in this environment")


def _layer(layout, name: str):
    return layout.layer(*LAYER_MAP[name])


def create_mem(layout, cell, origin=(0, 0), width=200, height=200, electrode_extension=100):
    """Create a single memristor geometry.

    Geometry only:
    - `M1` is drawn below the active region,
    - `MEMOX` defines the switching area,
    - `M2` is drawn above the active region.
    """

    _require_kdb()
    x0, y0 = origin
    m1 = _layer(layout, "M1")
    memox = _layer(layout, "MEMOX")
    m2 = _layer(layout, "M2")
    cell.shapes(m1).insert(kdb.Box(x0, y0, x0 + width, y0 + electrode_extension))
    cell.shapes(memox).insert(kdb.Box(x0, y0 + electrode_extension, x0 + width, y0 + electrode_extension + height))
    cell.shapes(m2).insert(
        kdb.Box(
            x0,
            y0 + electrode_extension + height,
            x0 + width,
            y0 + (2 * electrode_extension) + height,
        )
    )


def create_memser(layout, cell, count=2, pitch=300, orientation="VERTICAL"):
    """Create a series-connected memristor chain placeholder.

    `orientation` controls whether instances step in X or Y. Connectivity
    annotation is a TODO; this helper only places repeated geometry.
    """

    _require_kdb()
    for index in range(count):
        origin = (index * pitch, 0) if orientation == "HORIZONTAL" else (0, index * pitch)
        create_mem(layout, cell, origin=origin)


def create_mempar(layout, cell, count=2, pitch=300):
    """Create a parallel memristor placeholder by placing repeated vertical stacks."""

    _require_kdb()
    for index in range(count):
        create_mem(layout, cell, origin=(index * pitch, 0))


def create_memanti(layout, cell, pitch=250):
    """Create two anti-parallel memristors.

    The current geometry uses mirrored placement as a visual cue. A later
    version should also add symbol/text markers that encode polarity.
    """

    _require_kdb()
    create_mem(layout, cell, origin=(0, 0))
    create_mem(layout, cell, origin=(pitch, 0))


def create_crossbar(layout, cell, rows=8, columns=8, pitch_x=200, pitch_y=200, line_width=60):
    """Create a geometric crossbar skeleton.

    - `M1` is used for row conductors.
    - `M2` is used for column conductors.
    - `MEMOX` is placed only at intersections.
    - Selector-aware routing is a future extension.
    """

    _require_kdb()
    m1 = _layer(layout, "M1")
    m2 = _layer(layout, "M2")
    memox = _layer(layout, "MEMOX")

    total_width = max(columns * pitch_x, line_width)
    total_height = max(rows * pitch_y, line_width)

    for row in range(rows):
        y = row * pitch_y
        cell.shapes(m1).insert(kdb.Box(0, y, total_width, y + line_width))

    for column in range(columns):
        x = column * pitch_x
        cell.shapes(m2).insert(kdb.Box(x, 0, x + line_width, total_height))

    for row in range(rows):
        for column in range(columns):
            x = column * pitch_x
            y = row * pitch_y
            cell.shapes(memox).insert(kdb.Box(x, y, x + line_width, y + line_width))
