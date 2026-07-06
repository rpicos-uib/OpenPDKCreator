#!/usr/bin/env python3
"""Generate a placeholder Magic layout for a memristive crossbar.

This script intentionally produces geometry only:

- `M1` rows,
- `M2` columns,
- `MEMOX` intersections.

It does not emit extraction annotations, selector geometry, or calibrated pitch
rules. Those must be added once the technology definition becomes physical.
"""

from __future__ import annotations

from pathlib import Path


def emit_crossbar(rows: int, columns: int, pitch_x: int, pitch_y: int, line_width: int) -> str:
    lines = ["magic", "tech openmempdk", "timestamp 0", "<< M1 >>"]
    for row in range(rows):
        y = row * pitch_y
        lines.append(f"rect 0 {y} {columns * pitch_x} {y + line_width}")
    lines.append("<< M2 >>")
    for column in range(columns):
        x = column * pitch_x
        lines.append(f"rect {x} 0 {x + line_width} {rows * pitch_y}")
    lines.append("<< MEMOX >>")
    for row in range(rows):
        for column in range(columns):
            x = column * pitch_x
            y = row * pitch_y
            lines.append(f"rect {x} {y} {x + line_width} {y + line_width}")
    lines.extend(
        [
            "<< TEXT >>",
            "rlabel TEXT 0 0 0 0 0 TODO_GENERATED_CROSSBAR_PLACEHOLDER",
            "<< end >>",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    output = Path(__file__).with_name("memxbar_generated.mag")
    output.write_text(
        emit_crossbar(rows=8, columns=8, pitch_x=20, pitch_y=20, line_width=10),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
