"""Tests for scripts/check_cell_coherence.py: the cross-view interface
consistency checker -- see the script's own module docstring and
docs/ADR/0008-eda-toolchain-coherence-audit.md findings 3 and 4 (the
real bugs this exists to catch automatically).

check_cell_coherence.py is a sibling of the pdk_wizard package (not
inside it), importable as a top-level module the same way
eda_tools.py is -- see test_eda_tools.py's own docstring.

Isolation discipline: parser unit tests use `tempfile`-written fixture
files, never real repository content. The `check_static` comparison
tests point `CELLS_DIR`/`REPO_ROOT` at a temporary directory via
`unittest.mock.patch`, so nothing here reads or writes the real
`cells/`. Real-tool (`xschem`/`magic`) invocation itself is not
exercised here -- that was verified by hand against a real container
build (see session.md's "Extending the hierarchical pattern..." and
its coherence-checker addendum); these tests only cover what happens
when the tools are absent (`shutil.which` returns `None`) and the pure
parsing/comparison logic, which is what can run everywhere.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import check_cell_coherence as ccc


class ParseMagPinsTests(unittest.TestCase):
    def test_electrical_and_annotation_labels_separated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mag = Path(tmp) / "device.mag"
            mag.write_text(
                "magic\ntech openmempdk\ntimestamp 0\n"
                "<< labels >>\n"
                "rlabel M1 2 5 8 15 0 BE\n"
                "rlabel M2 32 5 38 15 0 TE\n"
                "rlabel TEXT 42 16 58 24 0 ANTI\n"
                "<< end >>\n"
            )
            electrical, annotations = ccc.parse_mag_pins(mag)
            self.assertEqual(electrical, {"BE", "TE"})
            self.assertEqual(annotations, {"ANTI"})


class ParseSymPinsTests(unittest.TestCase):
    def test_pins_in_file_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sym = Path(tmp) / "device.sym"
            sym.write_text(
                "v {xschem placeholder symbol}\nG {}\nK {type=subcircuit}\n"
                "B 5 -22.5 7.5 -17.5 12.5 {name=WL dir=input}\n"
                "B 5 117.5 -2.5 122.5 2.5 {name=BL dir=inout}\n"
                "B 5 -22.5 -22.5 -17.5 -17.5 {name=SL dir=inout}\n"
            )
            self.assertEqual(ccc.parse_sym_pins(sym), ["WL", "BL", "SL"])

    def test_pin_centers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sym = Path(tmp) / "device.sym"
            sym.write_text("B 5 97.5 -2.5 102.5 2.5 {name=TE dir=inout}\n")
            centers = ccc.parse_sym_pin_centers(sym)
            self.assertEqual(centers, [("TE", 100.0, 0.0)])


class ParseLefPinsTests(unittest.TestCase):
    def test_pin_names_in_file_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lef = Path(tmp) / "device.lef"
            lef.write_text(
                "VERSION 5.7 ;\n"
                "MACRO mem1t1r\n"
                "  CLASS BLOCK ;\n"
                "  PIN WL\n"
                "    DIRECTION INPUT ;\n"
                "  END WL\n"
                "  PIN BL\n"
                "    DIRECTION INOUT ;\n"
                "  END BL\n"
                "END mem1t1r\n"
                "END LIBRARY\n"
            )
            self.assertEqual(ccc.parse_lef_pins(lef), ["WL", "BL"])

    def test_bare_macro_with_no_pins_returns_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lef = Path(tmp) / "device.lef"
            lef.write_text(
                "VERSION 5.7 ;\nMACRO mem\n  CLASS BLOCK ;\n  SIZE 0.0 BY 0.0 ;\nEND mem\nEND LIBRARY\n"
            )
            self.assertEqual(ccc.parse_lef_pins(lef), [])


class ParseSpiceSubcktPortsTests(unittest.TestCase):
    def test_ports_before_params(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spice = Path(tmp) / "device.spice"
            spice.write_text(
                "* comment\n"
                ".subckt MEM1T1R WL BL SL PARAMS: Ron={Ron} Roff={Roff}\n"
                "SSEL BL NINT WL 0 SWSEL\n"
                ".ends MEM1T1R\n"
            )
            name, ports = ccc.parse_spice_subckt_ports(spice)
            self.assertEqual(name, "MEM1T1R")
            self.assertEqual(ports, ["WL", "BL", "SL"])

    def test_no_subckt_returns_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spice = Path(tmp) / "device.spice"
            spice.write_text("* just a comment\n")
            name, ports = ccc.parse_spice_subckt_ports(spice)
            self.assertIsNone(name)
            self.assertEqual(ports, [])


class ParseModulePortsTests(unittest.TestCase):
    def test_ansi_style_with_parameters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            v = Path(tmp) / "device.v"
            v.write_text(
                "`timescale 1ns/1ps\n\n"
                "module MEM1T1R #(\n"
                "    parameter real Ron = 10_000.0,\n"
                "    parameter real Roff = 1_000_000.0\n"
                ") (\n"
                "    input wire WL,\n"
                "    inout wire BL,\n"
                "    inout wire SL\n"
                ");\n"
                "endmodule\n"
            )
            name, ports = ccc.parse_module_ports(v)
            self.assertEqual(name, "MEM1T1R")
            self.assertEqual(ports, ["WL", "BL", "SL"])

    def test_non_ansi_style(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            va = Path(tmp) / "device.va"
            va.write_text(
                "`include \"disciplines.vams\"\n"
                "module MEM(TE, BE);\n"
                "    inout TE, BE;\n"
                "    electrical TE, BE;\n"
                "endmodule\n"
            )
            name, ports = ccc.parse_module_ports(va)
            self.assertEqual(name, "MEM")
            self.assertEqual(ports, ["TE", "BE"])


class CheckStaticTests(unittest.TestCase):
    """Builds a synthetic cells/<device>/* tree so CELLS_DIR/REPO_ROOT can
    be safely patched, keeping this fully isolated from the real repo."""

    def _write_device(self, root: Path, device: str, *, sym_order, spice_order) -> None:
        tag = device.lower()
        (root / device / "layout").mkdir(parents=True)
        (root / device / "symbol").mkdir(parents=True)
        (root / device / "spice").mkdir(parents=True)

        (root / device / "layout" / f"{tag}.mag").write_text(
            "magic\ntech openmempdk\ntimestamp 0\n<< labels >>\n"
            "rlabel M1 2 5 8 15 0 BE\nrlabel M2 32 5 38 15 0 TE\n<< end >>\n"
        )
        sym_lines = "\n".join(
            f'B 5 0 0 1 1 {{name={p} dir=inout}}' for p in sym_order
        )
        (root / device / "symbol" / f"{tag}.sym").write_text(
            f"v {{xschem placeholder symbol}}\nG {{}}\nK {{type=subcircuit}}\n{sym_lines}\n"
        )
        (root / device / "spice" / f"{tag}.spice").write_text(
            f".subckt {device} {' '.join(spice_order)} PARAMS: Ron={{Ron}}\n.ends {device}\n"
        )

    def test_matching_views_produce_no_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_device(root, "MEM", sym_order=["TE", "BE"], spice_order=["TE", "BE"])
            with mock.patch.object(ccc, "CELLS_DIR", root), mock.patch.object(ccc, "REPO_ROOT", root):
                findings = ccc.check_static("MEM")
            errors = [f for f in findings if f.severity == "error"]
            self.assertEqual(errors, [])

    def test_swapped_symbol_order_is_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_device(root, "MEM", sym_order=["BE", "TE"], spice_order=["TE", "BE"])
            with mock.patch.object(ccc, "CELLS_DIR", root), mock.patch.object(ccc, "REPO_ROOT", root):
                findings = ccc.check_static("MEM")
            errors = [f for f in findings if f.severity == "error"]
            self.assertEqual(len(errors), 1)
            self.assertIn("ORDER", errors[0].message)

    def test_missing_port_name_is_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_device(root, "MEM", sym_order=["TE"], spice_order=["TE", "BE"])
            with mock.patch.object(ccc, "CELLS_DIR", root), mock.patch.object(ccc, "REPO_ROOT", root):
                findings = ccc.check_static("MEM")
            errors = [f for f in findings if f.severity == "error"]
            self.assertEqual(len(errors), 1)
            self.assertIn("names disagree", errors[0].message)

    def test_bare_lef_stub_with_no_pins_is_not_a_false_positive(self) -> None:
        """ADR 0013: a freshly-scaffolded (or genuinely still-a-black-box)
        LEF with no PIN blocks at all must not be flagged just for
        disagreeing with the real port set -- it has no opinion yet."""

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_device(root, "MEM", sym_order=["TE", "BE"], spice_order=["TE", "BE"])
            (root / "MEM" / "lef").mkdir(parents=True)
            (root / "MEM" / "lef" / "mem.lef").write_text(
                "VERSION 5.7 ;\nMACRO MEM\n  CLASS BLOCK ;\n  SIZE 0.0 BY 0.0 ;\nEND MEM\nEND LIBRARY\n"
            )
            with mock.patch.object(ccc, "CELLS_DIR", root), mock.patch.object(ccc, "REPO_ROOT", root):
                findings = ccc.check_static("MEM")
            errors = [f for f in findings if f.severity == "error"]
            self.assertEqual(errors, [])

    def test_populated_lef_with_wrong_pin_names_is_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_device(root, "MEM", sym_order=["TE", "BE"], spice_order=["TE", "BE"])
            (root / "MEM" / "lef").mkdir(parents=True)
            (root / "MEM" / "lef" / "mem.lef").write_text(
                "VERSION 5.7 ;\nMACRO MEM\n  CLASS BLOCK ;\n"
                "  PIN WRONG\n    DIRECTION INOUT ;\n  END WRONG\n"
                "END MEM\nEND LIBRARY\n"
            )
            with mock.patch.object(ccc, "CELLS_DIR", root), mock.patch.object(ccc, "REPO_ROOT", root):
                findings = ccc.check_static("MEM")
            errors = [f for f in findings if f.severity == "error"]
            self.assertEqual(len(errors), 1)
            self.assertIn("lef", errors[0].message)


class RealToolAbsenceTests(unittest.TestCase):
    """Confirms graceful skipping when xschem/magic aren't on PATH --
    matches eda_tools.py's own "never assume a tool is there" discipline."""

    def test_xschem_check_skips_when_tool_missing(self) -> None:
        with mock.patch("shutil.which", return_value=None):
            findings = ccc.check_xschem_netlist("MEM")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "skip")

    def test_magic_check_skips_when_tool_missing(self) -> None:
        with mock.patch("shutil.which", return_value=None):
            findings = ccc.check_magic_load("MEM")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "skip")

    def test_lef_check_skips_when_tool_missing(self) -> None:
        with mock.patch("shutil.which", return_value=None):
            findings = ccc.check_lef_load("MEM")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "skip")


if __name__ == "__main__":
    unittest.main()
