#!/usr/bin/env python3
"""Package this repository's real, hand-authored device/model content into
a real, open_pdks-format `libs.ref/openmempdk_pr/` tree.

This is the missing "last step" between "the wizard lets you author
technology data" and "a real tool can consume this PDK the way it would
consume sky130": `cells/<Device>/<view>/*` and `models/*` are already real
content, but nothing before this script ever assembled them into the
standard, tool-consumable open_pdks layout (`libs.ref/<family>_<tag>/
{mag,xschem,spice,veriloga,verilog,lib,lef,extracted,tests}/`, with real
open_pdks library-exchange-format filenames). See
docs/ADR/0014-open-pdks-format-packaging.md for the full real-tool
verification behind this design -- notably, why hierarchical devices'
`.mag` files need one real content rewrite (their `use mem ...` sub-cell
reference), while every other view format doesn't.

Every packaged file is a real, regenerated COPY, never hand-edited --
the exact same discipline `scripts/pdk_wizard/exporters.py` already
applies to its own outputs. Nothing here reads `rules_db/`; the source of
truth for *this* script is the real content already sitting under
`cells/`/`models/`.

Usable two ways, like `eda_tools.py`/`check_cell_coherence.py`:

    python3 scripts/export_open_pdks.py
    python3 scripts/export_open_pdks.py --clean
"""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CELLS_DIR = REPO_ROOT / "cells"
MODELS_DIR = REPO_ROOT / "models"
LIBS_REF_DIR = REPO_ROOT / "libs.ref" / "openmempdk_pr"

LIBRARY_NAME = "openmempdk_pr"
ADR_REF = "docs/ADR/0014-open-pdks-format-packaging.md"

# cells/<Device>/<view>/<tag>.<ext> -> libs.ref/openmempdk_pr/<packaged view>/
VIEW_MAP: dict[str, str] = {
    "layout": "mag",
    "symbol": "xschem",
    "spice": "spice",
    "veriloga": "veriloga",
    "verilog": "verilog",
    "liberty": "lib",
    "lef": "lef",
    "extracted": "extracted",
}
# Formats whose header/body is position-sensitive enough that a real tool
# has already been found to choke on unexpected content there (Magic's own
# .mag header, ADR 0013's segfault investigation; xschem's `v {...}` first
# line) -- copied verbatim, never given an injected header comment.
NO_HEADER_VIEWS = {"mag", "xschem"}

# (line-comment prefix, line-comment suffix) per extension, for the
# GENERATED-file header line. No entry -> no header injected (see
# NO_HEADER_VIEWS above).
COMMENT_STYLE: dict[str, tuple[str, str]] = {
    "spice": ("* ", ""),
    "tcl": ("# ", ""),
    "va": ("// ", ""),
    "v": ("// ", ""),
    "lib": ("/* ", " */"),
    "lef": ("# ", ""),
}

# Every real sub-cell name any cells/*/layout/*.mag `use <name> ...` line
# references today (verified: `grep -n "^use " cells/*/layout/*.mag` finds
# only "mem" -- kept as a real device-name set, not hardcoded to "mem"
# specifically, so a future hierarchical device referencing a different
# sub-cell is still handled correctly).
def _known_device_tags() -> set[str]:
    return {p.name.lower() for p in CELLS_DIR.iterdir() if p.is_dir() and (p / "spice").exists()}


def all_device_ids() -> list[str]:
    """Every real device: a cells/<Device>/ with a spice/ subdirectory.

    Matches check_cell_coherence.py's own all_device_ids() exactly, so
    both scripts agree on what a "real device" is without either reading
    rules_db/devices.yaml.
    """

    return sorted(p.name for p in CELLS_DIR.iterdir() if p.is_dir() and (p / "spice").exists())


def _generated_header(ext: str, source: Path) -> str:
    prefix, suffix = COMMENT_STYLE[ext]
    rel = source.relative_to(REPO_ROOT)
    return (
        f"{prefix}GENERATED FILE - do not hand edit. Source of truth is {rel}; "
        f"regenerate via scripts/export_open_pdks.py (see {ADR_REF}).{suffix}\n"
    )


def _rewrite_mag_subcell_references(text: str, device_tags: set[str]) -> str:
    """Rewrite `use <tag> ...` lines to `use openmempdk_pr__<tag> ...`.

    Only rewrites a `use` target that is actually a known device tag (not
    an arbitrary instance name), so this can never misfire on unrelated
    content. Verified end-to-end against a real Magic 8.3.678 build for
    MEM1T1R -> MEM (see docs/ADR/0014's Context).
    """

    def repl(match: re.Match) -> str:
        tag = match.group(1)
        if tag in device_tags:
            return f"use {LIBRARY_NAME}__{tag} {match.group(2)}"
        return match.group(0)

    return re.sub(r"^use (\S+) (.*)$", repl, text, flags=re.MULTILINE)


def _rewrite_spice_device_references(text: str, device_names_upper: set[str]) -> str:
    """Rewrite `.subckt <NAME>`/`.ends <NAME>` and any bare `<NAME>` token on
    an `X...` instantiation line to `openmempdk_pr__<name lowercased>`.

    Needed because a packaged `xschem/*.sym` symbol's netlisted
    instantiation names the device by its *packaged* library name
    (verified: real xschem's `@symname` derives from the symbol file's own
    basename, same as Magic derives a cell's name from its .mag file's
    basename) -- so the packaged spice/*.spice must use matching names for
    the two to actually simulate together. Real device names in this
    repository (MEM, MEM1T1R, MEMPAR, MEMSER, MEMANTI, MEMXBAR) never
    collide with a node or parameter name, so a whole-word match on an
    X-instantiation line is unambiguous (verified against every real
    cells/*/spice/*.spice file: only MEM1T1R and MEMANTI reference another
    device, `MEM`, this way -- MEMPAR/MEMSER/MEMXBAR use closed-form
    lumped-conductance formulas with no sub-instance at all).
    """

    def repl_directive(match: re.Match) -> str:
        keyword, name = match.group(1), match.group(2)
        if name.upper() in device_names_upper:
            return f"{keyword} {LIBRARY_NAME}__{name.lower()}"
        return match.group(0)

    text = re.sub(r"^(\.subckt|\.ends)\s+(\S+)", repl_directive, text,
                  flags=re.MULTILINE | re.IGNORECASE)

    def repl_xline_token(match: re.Match) -> str:
        name = match.group(1)
        return f"{LIBRARY_NAME}__{name.lower()}"

    pattern = r"\b(" + "|".join(re.escape(n) for n in sorted(device_names_upper)) + r")\b"
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if re.match(r"^X\S", line):
            lines[i] = re.sub(pattern, repl_xline_token, line)
    text = "".join(lines)

    return _rewrite_spice_includes(text, device_names_upper)


def _rewrite_spice_includes(text: str, device_names_upper: set[str]) -> str:
    """Rewrite a `.include "path/to/<Device>/spice/<tag>.spice"` line to
    `.include "openmempdk_pr__<tag>.spice"` -- a real, necessary rewrite,
    not a hypothetical one: `cells/MEM1T1R/spice/mem1t1r.spice` and
    `cells/MEMANTI/spice/memanti.spice` both really do
    `.include "../../MEM/spice/mem.spice"` (found while verifying this
    script's own output end-to-end: ngspice failed with "Could not find
    include file ../../MEM/spice/mem.spice" against the packaged tree,
    since the packaged layout is flat, not per-device-nested). The
    packaged spice/ directory is flat, so the rewritten include is just a
    bare filename in the same directory -- verified this resolves
    correctly regardless of caller cwd.
    """

    def repl(match: re.Match) -> str:
        quote, path = match.group(1), match.group(2)
        device_dir_match = re.search(r"/?([A-Za-z0-9_]+)/spice/([a-z0-9_]+)\.spice$", path)
        if device_dir_match and device_dir_match.group(1).upper() in device_names_upper:
            tag = device_dir_match.group(2)
            return f".include {quote}{LIBRARY_NAME}__{tag}.spice{quote}"
        return match.group(0)

    return re.sub(r'\.include\s+(["\'])(.*?)\1', repl, text)


def _write_packaged_file(dest: Path, content: bytes, header: str | None) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if header is not None:
        dest.write_text(header + content.decode("utf-8"), encoding="utf-8")
    else:
        dest.write_bytes(content)


def package_device_views(device: str, device_tags: set[str]) -> list[Path]:
    """Package every real view cells/<device>/ has. Returns paths written."""

    tag = device.lower()
    cell_dir = CELLS_DIR / device
    written: list[Path] = []

    for view, packaged_view in VIEW_MAP.items():
        src_dir = cell_dir / view
        if not src_dir.is_dir():
            continue
        src = src_dir / f"{tag}.{_ext_for(view)}"
        if not src.exists():
            continue
        ext = _ext_for(view)
        dest = LIBS_REF_DIR / packaged_view / f"{LIBRARY_NAME}__{tag}.{ext}"
        content = src.read_bytes()
        if packaged_view == "mag":
            content = _rewrite_mag_subcell_references(
                content.decode("utf-8"), device_tags
            ).encode("utf-8")
        elif packaged_view == "spice":
            content = _rewrite_spice_device_references(
                content.decode("utf-8"), {t.upper() for t in device_tags}
            ).encode("utf-8")
        header = None if packaged_view in NO_HEADER_VIEWS else _generated_header(ext, src)
        _write_packaged_file(dest, content, header)
        written.append(dest)

    tests_dir = cell_dir / "tests"
    if tests_dir.is_dir():
        for src in sorted(tests_dir.glob(f"test_{tag}.*")):
            ext = src.suffix.lstrip(".")
            dest = LIBS_REF_DIR / "tests" / f"{LIBRARY_NAME}__{tag}__{src.stem}.{ext}"
            header = _generated_header(ext, src) if ext in COMMENT_STYLE else None
            _write_packaged_file(dest, src.read_bytes(), header)
            written.append(dest)

    return written


def _ext_for(view: str) -> str:
    return {
        "layout": "mag", "symbol": "sym", "spice": "spice", "veriloga": "va",
        "verilog": "v", "liberty": "lib", "lef": "lef", "extracted": "tcl",
    }[view]


def package_models() -> list[Path]:
    """Package models/mem.{spice,va} and models/<corner>/mem.{spice,va}.

    Only MEM has a standalone compact model today (every other device is
    a hierarchical composition of MEM, per rules_db/devices.yaml) -- this
    loops over whatever models/ actually contains rather than assuming
    corners.

    Packaged under an `__model` middle token
    (`openmempdk_pr__mem__model.spice`, not `openmempdk_pr__mem.spice`) --
    deliberately distinct from `cells/MEM/spice/mem.spice`'s own packaged
    name (`openmempdk_pr__mem.spice`, the public `.subckt MEM` wrapper).
    The two are real, different files (equations vs. public interface,
    ADR 0004) that would otherwise collide on the same packaged filename
    -- caught for real while verifying this script's own output the first
    time (`models/mem.spice` was silently overwriting the wrapper).
    """

    written: list[Path] = []
    if not MODELS_DIR.is_dir():
        return written

    device_names_upper = {t.upper() for t in _known_device_tags()}

    for ext, packaged_view in (("spice", "spice"), ("va", "veriloga")):
        base = MODELS_DIR / f"mem.{ext}"
        if base.exists():
            dest = LIBS_REF_DIR / packaged_view / f"{LIBRARY_NAME}__mem__model.{ext}"
            content = base.read_bytes()
            if ext == "spice":
                content = _rewrite_spice_device_references(
                    content.decode("utf-8"), device_names_upper
                ).encode("utf-8")
            header = _generated_header(ext, base)
            _write_packaged_file(dest, content, header)
            written.append(dest)

        for corner_dir in sorted(p for p in MODELS_DIR.iterdir() if p.is_dir()):
            corner_file = corner_dir / f"mem.{ext}"
            if not corner_file.exists():
                continue
            dest = (
                LIBS_REF_DIR / packaged_view
                / f"{LIBRARY_NAME}__mem__model__{corner_dir.name}.corner.{ext}"
            )
            header = _generated_header(ext, corner_file)
            _write_packaged_file(dest, corner_file.read_bytes(), header)
            written.append(dest)

    return written


def export_all() -> list[Path]:
    device_tags = _known_device_tags()
    written: list[Path] = []
    for device in all_device_ids():
        written.extend(package_device_views(device, device_tags))
    written.extend(package_models())

    # A real collision was found and fixed while building this script
    # (models/mem.spice was silently overwriting cells/MEM/spice/mem.spice's
    # own packaged output, before the `__model` naming split) -- guard
    # against ever regressing that silently again.
    seen: dict[Path, int] = {}
    for path in written:
        seen[path] = seen.get(path, 0) + 1
    collisions = {path: n for path, n in seen.items() if n > 1}
    if collisions:
        detail = ", ".join(f"{p.relative_to(REPO_ROOT)} (x{n})" for p, n in collisions.items())
        raise RuntimeError(f"export_open_pdks: destination path collision(s): {detail}")

    return written


def clean_stale() -> list[Path]:
    """Remove any packaged file under libs.ref/openmempdk_pr/ whose real
    source no longer exists -- mirrors exporters.py's regenerate-never-drift
    discipline. Never touches the two hand-written README.md files."""

    if not LIBS_REF_DIR.is_dir():
        return []
    keep = set(export_all())
    removed: list[Path] = []
    for path in LIBS_REF_DIR.rglob("*"):
        if path.is_dir() or path.name == "README.md":
            continue
        if path not in keep:
            path.unlink()
            removed.append(path)
    return removed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--clean", action="store_true",
        help="Also remove packaged files whose real source no longer exists",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    written = export_all()
    by_view: dict[str, int] = {}
    for path in written:
        by_view[path.parent.name] = by_view.get(path.parent.name, 0) + 1
    print(f"Packaged {len(written)} file(s) into {LIBS_REF_DIR.relative_to(REPO_ROOT)}/:")
    for view, count in sorted(by_view.items()):
        print(f"  {view}/: {count}")

    if args.clean:
        removed = clean_stale()
        if removed:
            print(f"Removed {len(removed)} stale file(s):")
            for path in removed:
                print(f"  {path.relative_to(REPO_ROOT)}")
        else:
            print("No stale files to remove.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
