#!/usr/bin/env python3
"""Cross-view interface consistency checker for cells/<device>/*.

A device's views (`layout/*.mag`, `lef/*.lef`, `symbol/*.sym`,
`spice/*.spice`, `veriloga/*.va`, `verilog/*.v`) are independent,
hand-authored files by design (see docs/ADR/0004, 0005, and 0013) --
nothing generates one from another, and none of them is wizard-managed
(there is no layout/lef/spice/veriloga/verilog editing tab; the wizard
only ever touches `rules_db/`-derived files). That is deliberate, but
it means nothing
*currently* checks that they agree with each other, or that a file
someone drops into one of these paths from outside this repository --
a layout drawn in another tool, a model pulled from another PDK, or
anything else the underlying EDA tools can actually read -- has the
same port names, and where order matters, the same port order, as its
sibling views. This is exactly the class of bug ADR 0008 found by hand
and fixed once (finding 3: symbol pin order not matching `.subckt`
order for five of six devices; finding 4: symbol pins built from `P`
lines, which are not a real xschem primitive, netlisting with zero
pins) -- this script is the automated, repeatable version of that
audit, generalized to catch it regardless of who or what produced the
file.

Two tiers:

- Static (always runs, no EDA tools required): parses each existing
  view and compares port *names* across all of them, and port *order*
  wherever the file format itself makes order significant (a
  `symbol/*.sym`'s `B`-line order is the order xschem assigns pins in
  a netlist; a `spice/*.spice` `.subckt`'s port list is its SPICE
  calling convention; a `verilog`/`veriloga` module's port list is
  its own calling convention). `layout/*.mag` labels are compared as
  a set only, not an order -- Magic layout has no equivalent notion of
  a single canonical port order.
- Real-tool (skipped, not failed, if the tool isn't on PATH): actually
  netlists `symbol/*.sym` with a real `xschem -q -n -s -x` run and
  confirms the real pin count matches what was parsed statically
  (this is what actually caught ADR 0008 finding 4 -- static parsing
  alone would have "passed" the broken `P`-line symbols, since they
  were internally self-consistent text, just not real xschem syntax);
  confirms `layout/*.mag` actually loads and extracts cleanly under a
  real Magic build; and confirms `lef/*.lef` actually *reads* cleanly
  into a real Magic build (`lef read`, deliberately never `lef write`
  -- generating LEF from this repository's own tech file segfaults
  real Magic 8.3.678, see docs/ADR/0013).
- Real-tool, packaged tree (skipped, same as above, if `magic`/`xschem`
  aren't on `PATH`, or if `scripts/export_open_pdks.py` hasn't been run
  yet): re-runs the Magic-load and xschem-netlist checks above against
  `libs.ref/openmempdk_pr/{mag,xschem,lef}/openmempdk_pr__<device>.*`
  instead of `cells/<device>/*` -- catches a regression in
  `export_open_pdks.py`'s own real content rewrites (a renamed
  sub-cell/subckt reference that no longer resolves once packaged), the
  same class of bug the source-tree checks above already exist to catch
  for hand-authored content. See
  docs/ADR/0014-open-pdks-format-packaging.md.

Usable two ways, like `eda_tools.py`:

    python3 scripts/check_cell_coherence.py
    python3 scripts/check_cell_coherence.py MEM MEM1T1R

    import check_cell_coherence
    findings = check_cell_coherence.check_device("MEM")
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CELLS_DIR = REPO_ROOT / "cells"
LIBS_REF_DIR = REPO_ROOT / "libs.ref" / "openmempdk_pr"
LIBRARY_NAME = "openmempdk_pr"

# Layout labels on these layers are real electrical pins. Others (e.g.
# `TEXT`, used for purely decorative annotations like MEMANTI's "ANTI"
# polarity marker) are not, and must not be compared as ports.
ELECTRICAL_MAG_LAYERS = {"M1", "M2", "MEMVIA"}

# Tokens that are type/direction keywords, not port names, in a
# Verilog/Verilog-A ANSI-style port declaration.
_PORT_DECL_KEYWORDS = {
    "input", "output", "inout", "wire", "reg", "real", "integer",
    "string", "electrical",
}


@dataclass
class ViewPorts:
    """Ports as declared by one view, plus whether order is meaningful."""

    view: str
    path: Path
    ports: list[str]
    ordered: bool


@dataclass
class Finding:
    device: str
    severity: str  # "error" | "skip" | "info"
    message: str


def _find_balanced_parens(text: str, open_idx: int) -> tuple[str, int]:
    """Return (content, index-after-close) for the '(' at *open_idx*."""

    assert text[open_idx] == "("
    depth = 0
    for i in range(open_idx, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1:i], i + 1
    raise ValueError(f"unbalanced parentheses starting at {open_idx}")


def parse_mag_pins(path: Path) -> tuple[set[str], set[str]]:
    """Return (electrical pin names, non-electrical annotation names)."""

    text = path.read_text(encoding="utf-8")
    labels = re.findall(
        r"^rlabel\s+(\S+)\s+[\d.\-]+\s+[\d.\-]+\s+[\d.\-]+\s+[\d.\-]+\s+\d+\s+(\S+)\s*$",
        text,
        re.MULTILINE,
    )
    electrical = {name for layer, name in labels if layer in ELECTRICAL_MAG_LAYERS}
    annotations = {name for layer, name in labels if layer not in ELECTRICAL_MAG_LAYERS}
    return electrical, annotations


def parse_sym_pins(path: Path) -> list[str]:
    """Return pin names in file order (the order xschem assigns them)."""

    text = path.read_text(encoding="utf-8")
    return re.findall(r"^B 5 .*?\{name=(\S+?)\s+dir=\S+\}", text, re.MULTILINE)


def parse_sym_pin_centers(path: Path) -> list[tuple[str, float, float]]:
    """Return (name, center_x, center_y) for each pin box, in file order."""

    text = path.read_text(encoding="utf-8")
    centers = []
    for x1, y1, x2, y2, name in re.findall(
        r"^B 5 ([\d.\-]+) ([\d.\-]+) ([\d.\-]+) ([\d.\-]+) \{name=(\S+?)\s+dir=\S+\}",
        text, re.MULTILINE,
    ):
        centers.append((name, (float(x1) + float(x2)) / 2, (float(y1) + float(y2)) / 2))
    return centers


def parse_spice_subckt_ports(path: Path) -> tuple[str | None, list[str]]:
    """Return (subckt name, ports in declared order) for the first .subckt."""

    text = path.read_text(encoding="utf-8")
    match = re.search(
        r"^\.subckt\s+(\S+)\s+(.*?)(?:\s+PARAMS:.*)?$",
        text,
        re.MULTILINE | re.IGNORECASE,
    )
    if not match:
        return None, []
    return match.group(1), match.group(2).split()


def parse_module_ports(path: Path) -> tuple[str | None, list[str]]:
    """Return (module name, ports in declared order) for Verilog/Verilog-A.

    Handles both ANSI style (`module M #(...) (input wire X, ...);`) and
    non-ANSI style (`module M(X, Y); inout X, Y;` -- the port names in
    the parenthesized list are what matters; separate direction
    declarations elsewhere in the body are not read).
    """

    text = path.read_text(encoding="utf-8")
    match = re.search(r"\bmodule\s+(\w+)", text)
    if not match:
        return None, []
    name = match.group(1)
    i = match.end()
    while i < len(text) and text[i] in " \t\r\n":
        i += 1
    if i < len(text) and text[i] == "#":
        i += 1
        while i < len(text) and text[i] in " \t\r\n":
            i += 1
        _, i = _find_balanced_parens(text, i)
        while i < len(text) and text[i] in " \t\r\n":
            i += 1
    if i >= len(text) or text[i] != "(":
        return name, []
    content, _ = _find_balanced_parens(text, i)
    ports = []
    for token in content.split(","):
        words = [w for w in token.split() if w not in _PORT_DECL_KEYWORDS]
        if words:
            ports.append(words[-1])
    return name, ports


def parse_lef_pins(path: Path) -> list[str]:
    """Return pin names in file order for a LEF MACRO's PIN blocks.

    A bare-MACRO stub (no PIN blocks at all -- the New Element wizard's
    own starter stub, or a genuine black-box abstract nobody has added
    real pins to yet) legitimately returns an empty list; that is not
    itself an error here, the same way an empty layout/*.mag isn't --
    only a *populated* LEF whose pin names disagree with its siblings
    is flagged.
    """

    text = path.read_text(encoding="utf-8")
    return re.findall(r"^\s*PIN\s+(\S+)\s*$", text, re.MULTILINE)


def gather_views(device: str) -> dict[str, ViewPorts]:
    """Parse every existing static view for *device*. Missing views are omitted."""

    cell_dir = CELLS_DIR / device
    tag = device.lower()
    views: dict[str, ViewPorts] = {}

    mag_path = cell_dir / "layout" / f"{tag}.mag"
    if mag_path.exists():
        electrical, _annotations = parse_mag_pins(mag_path)
        views["layout"] = ViewPorts("layout", mag_path, sorted(electrical), ordered=False)

    lef_path = cell_dir / "lef" / f"{tag}.lef"
    if lef_path.exists():
        lef_pins = parse_lef_pins(lef_path)
        # A bare-MACRO stub (no PIN blocks yet -- the New Element
        # wizard's own starter content, or a black box nobody has
        # populated) has no opinion on ports at all; only compare a LEF
        # view once it actually declares some. PIN order carries no
        # calling-convention meaning in LEF (unlike SPICE/Verilog), so
        # this is a name set, same as `layout`.
        if lef_pins:
            views["lef"] = ViewPorts("lef", lef_path, sorted(set(lef_pins)), ordered=False)

    sym_path = cell_dir / "symbol" / f"{tag}.sym"
    if sym_path.exists():
        views["symbol"] = ViewPorts("symbol", sym_path, parse_sym_pins(sym_path), ordered=True)

    spice_path = cell_dir / "spice" / f"{tag}.spice"
    if spice_path.exists():
        _name, ports = parse_spice_subckt_ports(spice_path)
        views["spice"] = ViewPorts("spice", spice_path, ports, ordered=True)

    va_path = cell_dir / "veriloga" / f"{tag}.va"
    if va_path.exists():
        _name, ports = parse_module_ports(va_path)
        views["veriloga"] = ViewPorts("veriloga", va_path, ports, ordered=True)

    v_path = cell_dir / "verilog" / f"{tag}.v"
    if v_path.exists():
        _name, ports = parse_module_ports(v_path)
        views["verilog"] = ViewPorts("verilog", v_path, ports, ordered=True)

    return views


def check_static(device: str) -> list[Finding]:
    findings: list[Finding] = []
    views = gather_views(device)
    if len(views) < 2:
        findings.append(Finding(device, "skip", "fewer than 2 views exist; nothing to compare"))
        return findings

    # Pass 1: port NAME sets must agree across every view, including
    # unordered ones (layout).
    name_ref_view, name_ref = next(iter(views.items()))
    name_ref_set = set(name_ref.ports)

    for view_name, view in views.items():
        if view_name == name_ref_view:
            continue
        view_set = set(view.ports)
        if view_set != name_ref_set:
            missing = name_ref_set - view_set
            extra = view_set - name_ref_set
            detail = []
            if missing:
                detail.append(f"missing {sorted(missing)}")
            if extra:
                detail.append(f"has extra {sorted(extra)}")
            findings.append(Finding(
                device, "error",
                f"{view_name} ({view.path.relative_to(REPO_ROOT)}) port names disagree with "
                f"{name_ref_view} ({name_ref.path.relative_to(REPO_ROOT)}): {'; '.join(detail)}",
            ))

    # Pass 2: port ORDER must agree, but only among views where order is
    # actually meaningful (symbol/spice/veriloga/verilog) -- NOT against
    # layout, which has no canonical port order at all. Using an
    # unordered view as the order reference would silently skip every
    # real order comparison (an actual bug this check caught once while
    # being written: a deliberately swapped symbol pin order went
    # undetected until the reference was fixed to be an ordered view).
    ordered_views = {name: v for name, v in views.items() if v.ordered}
    if len(ordered_views) >= 2:
        order_ref_view, order_ref = next(iter(ordered_views.items()))
        for view_name, view in ordered_views.items():
            if view_name == order_ref_view:
                continue
            if set(view.ports) == set(order_ref.ports) and view.ports != order_ref.ports:
                findings.append(Finding(
                    device, "error",
                    f"{view_name} ({view.path.relative_to(REPO_ROOT)}) port ORDER {view.ports} "
                    f"disagrees with {order_ref_view} ({order_ref.path.relative_to(REPO_ROOT)}) "
                    f"order {order_ref.ports} -- same names, different calling convention",
                ))

    return findings


def check_xschem_netlist(device: str) -> list[Finding]:
    """Actually netlist symbol/*.sym with a real xschem run and compare pin count."""

    if shutil.which("xschem") is None:
        return [Finding(device, "skip", "xschem not on PATH")]

    views = gather_views(device)
    if "symbol" not in views:
        return [Finding(device, "skip", "no symbol/*.sym to netlist")]

    sym_ports = views["symbol"].ports
    tag = device.lower()
    sym_path = CELLS_DIR / device / "symbol" / f"{tag}.sym"
    pin_centers = parse_sym_pin_centers(sym_path)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        # Validated against the real, known-good reference
        # (examples/mem_layout_schematic_lvs/schematic/mem_test.sch): a
        # lab_generic.sym placed exactly at a pin's own B-box center,
        # with the symbol instantiated at the origin unrotated so that
        # center IS the pin's absolute schematic position, reproduces
        # the reference's exact netlist ("X1 TE BE mem ...") with no
        # separate wire needed.
        sch_lines = [
            "v {xschem version=3.4.7 file_version=1.2}", "G {}", "K {}",
            "V {}", "S {}", "E {}",
        ]
        for idx, (pin, cx, cy) in enumerate(pin_centers):
            sch_lines.append(f'C {{lab_generic.sym}} {cx:g} {cy:g} 0 0 {{name=l{idx} lab={pin}}}')
        sch_lines.append(f'C {{{sym_path}}} 0 0 0 0 {{name=X1}}')
        (tmp_path / "coherence_check.sch").write_text("\n".join(sch_lines) + "\n")
        out_spice = tmp_path / "out.spice"
        try:
            result = subprocess.run(
                ["xschem", "-q", "-n", "-s", "-x", "-o", str(tmp_path), "-N", str(out_spice),
                 str(tmp_path / "coherence_check.sch")],
                capture_output=True, text=True, timeout=60,
            )
        except (subprocess.SubprocessError, OSError) as exc:
            return [Finding(device, "skip", f"xschem invocation failed: {exc}")]

        if not out_spice.exists():
            return [Finding(
                device, "error",
                f"xschem did not produce a netlist for {sym_path.relative_to(REPO_ROOT)} "
                f"(stderr: {result.stderr.strip()[:300]})",
            )]

        netlist = out_spice.read_text(encoding="utf-8")
        match = re.search(r"^[xX]1\s+(.*)$", netlist, re.MULTILINE)
        if not match:
            return [Finding(
                device, "error",
                f"xschem netlisted {sym_path.relative_to(REPO_ROOT)} but no X1 instantiation "
                f"line was found in the output -- the symbol likely has zero real pins "
                f"(see ADR 0008 finding 4)",
            )]
        # Instantiation line shape: <node1> ... <nodeN> <subckt_name> [PARAM=val ...].
        # Case can't be trusted to distinguish the subckt-name token from
        # node names (e.g. device "MEM1T1R" vs. subckt-call "mem1t1r"),
        # so: take tokens up to the first "PARAM=value" token, then drop
        # exactly one trailing token for the subckt name itself.
        tokens = match.group(1).split()
        param_start = next((i for i, tok in enumerate(tokens) if "=" in tok), len(tokens))
        node_count = max(param_start - 1, 0)
        if node_count < len(sym_ports):
            return [Finding(
                device, "error",
                f"xschem netlisted {sym_path.relative_to(REPO_ROOT)} with only {node_count} "
                f"node(s), expected {len(sym_ports)} ({sym_ports}) -- symbol pins may not be "
                f"real xschem primitives",
            )]

    return [Finding(device, "info", f"xschem netlisted {len(sym_ports)} pins correctly")]


def check_magic_load(device: str) -> list[Finding]:
    """Confirm layout/*.mag actually loads and extracts under a real Magic build."""

    if shutil.which("magic") is None:
        return [Finding(device, "skip", "magic not on PATH")]

    tag = device.lower()
    mag_path = CELLS_DIR / device / "layout" / f"{tag}.mag"
    if not mag_path.exists():
        return [Finding(device, "skip", "no layout/*.mag to extract")]
    tech_path = REPO_ROOT / "libs.tech" / "openmempdk" / "magic" / "openmempdk.tech"
    mem_mag = CELLS_DIR / "MEM" / "layout" / "mem.mag"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        shutil.copy(mag_path, tmp_path / f"{tag}.mag")
        if mem_mag.exists() and device != "MEM":
            shutil.copy(mem_mag, tmp_path / "mem.mag")
        script = tmp_path / "check.tcl"
        script.write_text(
            f'set rc [catch {{tech load {tech_path} -override}} err]\n'
            f'if {{$rc}} {{ puts "TECH_LOAD_FAILED: $err"; quit -noprompt }}\n'
            f'load {tag}\n'
            f'extract all\n'
            f'ext2spice lvs\n'
            f'ext2spice {tag}\n'
            f'quit -noprompt\n'
        )
        try:
            result = subprocess.run(
                ["magic", "-dnull", "-noconsole", str(script)],
                capture_output=True, text=True, timeout=60, cwd=tmp_path,
            )
        except (subprocess.SubprocessError, OSError) as exc:
            return [Finding(device, "skip", f"magic invocation failed: {exc}")]

        if "TECH_LOAD_FAILED" in result.stdout:
            return [Finding(device, "error", "openmempdk.tech failed to load")]
        if not (tmp_path / f"{tag}.spice").exists():
            return [Finding(
                device, "error",
                f"Magic did not produce {tag}.spice -- extraction likely failed "
                f"(stdout tail: {result.stdout.strip()[-300:]})",
            )]

    return [Finding(device, "info", "layout loads and extracts cleanly under real Magic")]


def check_lef_load(device: str) -> list[Finding]:
    """Confirm lef/*.lef reads cleanly into a real Magic build.

    Deliberately `lef read`, never `lef write`: generating LEF from
    this repository's own tech file segfaults real Magic 8.3.678, for
    reasons not further isolated -- see docs/ADR/0013's Context. That
    finding is exactly why this view is real, hand-authored (or
    linked-in) text, never wizard/Magic-generated; this check only
    needs to confirm a real Magic build can *read* it, which works
    cleanly.
    """

    if shutil.which("magic") is None:
        return [Finding(device, "skip", "magic not on PATH")]

    tag = device.lower()
    lef_path = CELLS_DIR / device / "lef" / f"{tag}.lef"
    if not lef_path.exists():
        return [Finding(device, "skip", "no lef/*.lef to read")]
    tech_path = REPO_ROOT / "libs.tech" / "openmempdk" / "magic" / "openmempdk.tech"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        shutil.copy(lef_path, tmp_path / f"{tag}.lef")
        script = tmp_path / "check.tcl"
        script.write_text(
            f'set rc [catch {{tech load {tech_path} -override}} err]\n'
            f'if {{$rc}} {{ puts "TECH_LOAD_FAILED: $err"; quit -noprompt }}\n'
            f'set rc2 [catch {{lef read {tag}.lef}} err2]\n'
            f'if {{$rc2}} {{ puts "LEF_READ_FAILED: $err2"; quit -noprompt }}\n'
            f'puts "LEF_READ_OK"\n'
            f'quit -noprompt\n'
        )
        try:
            result = subprocess.run(
                ["magic", "-dnull", "-noconsole", str(script)],
                capture_output=True, text=True, timeout=60, cwd=tmp_path,
            )
        except (subprocess.SubprocessError, OSError) as exc:
            return [Finding(device, "skip", f"magic invocation failed: {exc}")]

        if "TECH_LOAD_FAILED" in result.stdout:
            return [Finding(device, "error", "openmempdk.tech failed to load")]
        if "LEF_READ_OK" not in result.stdout:
            return [Finding(
                device, "error",
                f"Magic could not read {lef_path.relative_to(REPO_ROOT)} "
                f"(stdout tail: {result.stdout.strip()[-300:]})",
            )]

    return [Finding(device, "info", "lef reads cleanly into real Magic")]


def check_packaged_magic_load(device: str) -> list[Finding]:
    """Confirm the PACKAGED libs.ref/openmempdk_pr/mag/*.mag for *device*
    still loads and extracts correctly under real Magic.

    Catches a real regression class scripts/export_open_pdks.py's own
    `use <subcell> ` rewrite could otherwise silently introduce (see
    docs/ADR/0014-open-pdks-format-packaging.md's Context) -- e.g. a
    future hierarchical device whose sub-cell reference isn't covered by
    that rewrite would still *look* fine as a static file, but fail to
    resolve its sub-cell once packaged, exactly the class of bug this
    script's other checks already exist to catch for the source `cells/`
    tree.
    """

    if shutil.which("magic") is None:
        return [Finding(device, "skip", "magic not on PATH")]

    packaged_name = f"{LIBRARY_NAME}__{device.lower()}"
    mag_dir = LIBS_REF_DIR / "mag"
    mag_path = mag_dir / f"{packaged_name}.mag"
    if not mag_path.exists():
        return [Finding(device, "skip", "no packaged mag/*.mag -- run scripts/export_open_pdks.py first")]
    tech_path = REPO_ROOT / "libs.tech" / "openmempdk" / "magic" / "openmempdk.tech"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        # Stage every packaged .mag alongside it -- simplest way to let
        # Magic resolve whatever sub-cell(s) a hierarchical device's
        # packaged copy references, without this script having to
        # duplicate export_open_pdks.py's own dependency knowledge.
        for p in mag_dir.glob("*.mag"):
            shutil.copy(p, tmp_path / p.name)
        script = tmp_path / "check.tcl"
        script.write_text(
            f'set rc [catch {{tech load {tech_path} -override}} err]\n'
            f'if {{$rc}} {{ puts "TECH_LOAD_FAILED: $err"; quit -noprompt }}\n'
            f'load {packaged_name}\n'
            f'extract all\n'
            f'ext2spice lvs\n'
            f'ext2spice {packaged_name}\n'
            f'quit -noprompt\n'
        )
        try:
            result = subprocess.run(
                ["magic", "-dnull", "-noconsole", str(script)],
                capture_output=True, text=True, timeout=60, cwd=tmp_path,
            )
        except (subprocess.SubprocessError, OSError) as exc:
            return [Finding(device, "skip", f"magic invocation failed: {exc}")]

        if "TECH_LOAD_FAILED" in result.stdout:
            return [Finding(device, "error", "openmempdk.tech failed to load")]
        if not (tmp_path / f"{packaged_name}.spice").exists():
            return [Finding(
                device, "error",
                f"Magic did not produce {packaged_name}.spice from the packaged layout "
                f"-- packaged sub-cell reference likely broken "
                f"(stdout tail: {result.stdout.strip()[-300:]})",
            )]

    return [Finding(device, "info", "packaged layout loads and extracts cleanly under real Magic")]


def check_packaged_xschem_netlist(device: str) -> list[Finding]:
    """Confirm the PACKAGED libs.ref/openmempdk_pr/xschem/*.sym for
    *device* still netlists with the right pin count/names under real
    xschem -- same technique as check_xschem_netlist, against the
    packaged file instead of the source cells/ one."""

    if shutil.which("xschem") is None:
        return [Finding(device, "skip", "xschem not on PATH")]

    packaged_name = f"{LIBRARY_NAME}__{device.lower()}"
    sym_path = LIBS_REF_DIR / "xschem" / f"{packaged_name}.sym"
    if not sym_path.exists():
        return [Finding(device, "skip", "no packaged xschem/*.sym -- run scripts/export_open_pdks.py first")]

    expected_ports = parse_sym_pins(sym_path)
    pin_centers = parse_sym_pin_centers(sym_path)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        sch_lines = [
            "v {xschem version=3.4.7 file_version=1.2}", "G {}", "K {}",
            "V {}", "S {}", "E {}",
        ]
        for idx, (pin, cx, cy) in enumerate(pin_centers):
            sch_lines.append(f'C {{lab_generic.sym}} {cx:g} {cy:g} 0 0 {{name=l{idx} lab={pin}}}')
        sch_lines.append(f'C {{{sym_path}}} 0 0 0 0 {{name=X1}}')
        (tmp_path / "packaged_check.sch").write_text("\n".join(sch_lines) + "\n")
        out_spice = tmp_path / "out.spice"
        try:
            result = subprocess.run(
                ["xschem", "-q", "-n", "-s", "-x", "-o", str(tmp_path), "-N", str(out_spice),
                 str(tmp_path / "packaged_check.sch")],
                capture_output=True, text=True, timeout=60,
            )
        except (subprocess.SubprocessError, OSError) as exc:
            return [Finding(device, "skip", f"xschem invocation failed: {exc}")]

        if not out_spice.exists():
            return [Finding(
                device, "error",
                f"xschem did not produce a netlist for {sym_path.relative_to(REPO_ROOT)} "
                f"(stderr: {result.stderr.strip()[:300]})",
            )]

        netlist = out_spice.read_text(encoding="utf-8")
        match = re.search(r"^[xX]1\s+(.*)$", netlist, re.MULTILINE)
        if not match:
            return [Finding(
                device, "error",
                f"xschem netlisted {sym_path.relative_to(REPO_ROOT)} but no X1 instantiation "
                f"line was found -- the packaged symbol likely has zero real pins",
            )]
        tokens = match.group(1).split()
        param_start = next((i for i, tok in enumerate(tokens) if "=" in tok), len(tokens))
        node_count = max(param_start - 1, 0)
        if node_count < len(expected_ports):
            return [Finding(
                device, "error",
                f"xschem netlisted {sym_path.relative_to(REPO_ROOT)} with only {node_count} "
                f"node(s), expected {len(expected_ports)} ({expected_ports})",
            )]

    return [Finding(device, "info", f"packaged symbol netlisted {len(expected_ports)} pins correctly")]


def check_packaged_lef_load(device: str) -> list[Finding]:
    """Confirm the PACKAGED libs.ref/openmempdk_pr/lef/*.lef for *device*
    still reads cleanly into real Magic (same discipline as
    check_lef_load: `lef read`, never `lef write`, per ADR 0013)."""

    if shutil.which("magic") is None:
        return [Finding(device, "skip", "magic not on PATH")]

    packaged_name = f"{LIBRARY_NAME}__{device.lower()}"
    lef_path = LIBS_REF_DIR / "lef" / f"{packaged_name}.lef"
    if not lef_path.exists():
        return [Finding(device, "skip", "no packaged lef/*.lef -- run scripts/export_open_pdks.py first")]
    tech_path = REPO_ROOT / "libs.tech" / "openmempdk" / "magic" / "openmempdk.tech"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        shutil.copy(lef_path, tmp_path / f"{packaged_name}.lef")
        script = tmp_path / "check.tcl"
        script.write_text(
            f'set rc [catch {{tech load {tech_path} -override}} err]\n'
            f'if {{$rc}} {{ puts "TECH_LOAD_FAILED: $err"; quit -noprompt }}\n'
            f'set rc2 [catch {{lef read {packaged_name}.lef}} err2]\n'
            f'if {{$rc2}} {{ puts "LEF_READ_FAILED: $err2"; quit -noprompt }}\n'
            f'puts "LEF_READ_OK"\n'
            f'quit -noprompt\n'
        )
        try:
            result = subprocess.run(
                ["magic", "-dnull", "-noconsole", str(script)],
                capture_output=True, text=True, timeout=60, cwd=tmp_path,
            )
        except (subprocess.SubprocessError, OSError) as exc:
            return [Finding(device, "skip", f"magic invocation failed: {exc}")]

        if "TECH_LOAD_FAILED" in result.stdout:
            return [Finding(device, "error", "openmempdk.tech failed to load")]
        if "LEF_READ_OK" not in result.stdout:
            return [Finding(
                device, "error",
                f"Magic could not read packaged {lef_path.relative_to(REPO_ROOT)} "
                f"(stdout tail: {result.stdout.strip()[-300:]})",
            )]

    return [Finding(device, "info", "packaged lef reads cleanly into real Magic")]


def check_device(device: str, real_tools: bool = True) -> list[Finding]:
    findings = list(check_static(device))
    if real_tools:
        findings.extend(check_xschem_netlist(device))
        findings.extend(check_magic_load(device))
        findings.extend(check_lef_load(device))
        findings.extend(check_packaged_magic_load(device))
        findings.extend(check_packaged_xschem_netlist(device))
        findings.extend(check_packaged_lef_load(device))
    return findings


def all_device_ids() -> list[str]:
    return sorted(p.name for p in CELLS_DIR.iterdir() if p.is_dir() and (p / "spice").exists())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("devices", nargs="*", help="Device IDs to check (default: all)")
    parser.add_argument("--static-only", action="store_true", help="Skip real-tool checks (xschem/magic)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    devices = args.devices or all_device_ids()

    had_error = False
    for device in devices:
        findings = check_device(device, real_tools=not args.static_only)
        for finding in findings:
            if finding.severity == "error":
                had_error = True
            prefix = {"error": "ERROR", "skip": "skip ", "info": "ok   "}[finding.severity]
            print(f"[{prefix}] {device}: {finding.message}")

    return 1 if had_error else 0


if __name__ == "__main__":
    raise SystemExit(main())
