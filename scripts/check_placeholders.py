#!/usr/bin/env python3
"""Repository helper that highlights unresolved placeholder markers.

This script is intentionally simple:

- it searches for TODO markers,
- it reports files that still contain unresolved placeholder tokens,
- it helps contributors identify where calibrated data is still missing.

It does not attempt to validate physical correctness.
"""

from __future__ import annotations

from pathlib import Path


def iter_text_files(root: Path):
    """Yield candidate text files under *root*.

    The repository currently contains only text placeholders, so extension-based
    filtering is good enough for an initial scaffold.
    """

    for path in root.rglob("*"):
        if path.is_file() and path.suffix in {
            ".md",
            ".spice",
            ".va",
            ".v",
            ".lib",
            ".tcl",
            ".txt",
            ".tech",
            ".lydrc",
            ".lyt",
            ".lyp",
            ".map",
            ".lef",
            ".mag",
            ".py",
        }:
            yield path


def main() -> int:
    """Print files that still contain TODO markers."""

    root = Path(__file__).resolve().parents[1]
    for file_path in iter_text_files(root):
        content = file_path.read_text(encoding="utf-8")
        if "TODO" in content or "@TODO" in content:
            print(file_path.relative_to(root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
