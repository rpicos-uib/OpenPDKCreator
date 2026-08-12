"""Tests for exporters.py: the pure content-generation functions, and
export_all's file-writing behavior in isolation.

The content-generation functions (layer_properties_xml, drc_deck, ...)
are pure ``Project -> str`` functions and are tested directly with no
filesystem involved. export_all() writes to hardcoded module-level path
constants (LYP_PATH, DRC_DECK_PATH, ...), so its tests monkeypatch every
one of those constants to point into a temporary directory -- this must
never touch the real repository's generated files.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .. import exporters
from ..models import Device, DesignRule, ExtractionParameter, Layer, Project

_PATH_CONSTANTS = (
    "LYP_PATH", "LAYER_MAP_PATH", "FOUNDRY_LAYER_MAP_CSV", "FOUNDRY_DESIGN_RULES_CSV",
    "DRC_DECK_PATH", "FOUNDRY_PEX_PARAMETERS_CSV", "PEX_DECK_PATH", "LVS_DEVICE_MAP_PATH",
    "LVS_SETUP_TCL_PATH", "FOUNDRY_LVS_BOOLEAN_RULES_TXT",
)


def _sample_project() -> Project:
    return Project(
        layers=[
            Layer(name="M1", gds_layer=1, gds_datatype=0, stack_order=0),
            Layer(name="MEMOX", gds_layer=10, gds_datatype=0, stack_order=1),
            Layer(name="M2", gds_layer=2, gds_datatype=0, stack_order=2),
            Layer(name="PIN", gds_layer=30, gds_datatype=0, stack_order=3),
        ],
        design_rules=[
            DesignRule(rule_id="M1.W.1", description="Min M1 width", check_type="min_width",
                       layers=["M1"], value=0.5, units="um"),
            DesignRule(rule_id="M1.S.1", description="Min M1 spacing", check_type="min_spacing",
                       layers=["M1"], value=0.5, units="um"),
            DesignRule(rule_id="M1_MEMOX.OV.1", description="M1/MEMOX overlap", check_type="min_overlap",
                       layers=["M1", "MEMOX"], value=0.1, units="um"),
            DesignRule(rule_id="MEMVIA.ENC.1", description="Via enclosure", check_type="min_enclosure",
                       layers=["MEMOX", "M1"], value=0.05, units="um"),
            DesignRule(rule_id="M1.MAX.1", description="Max M1 length", check_type="max_length",
                       layers=["M1"], value=100.0, units="um"),
            DesignRule(rule_id="M1.CD.1", description="Max current density", check_type="max_current_density",
                       layers=["M1"], value=1e6, units="A_per_cm2"),
            DesignRule(rule_id="ARRAY.DIM.1", description="Max crossbar dimension", check_type="max_dimension",
                       applies_to_override="MEM array", value=256, units="count"),
        ],
        extraction_parameters=[
            ExtractionParameter(param_id="M1.RS", layer_or_interface="M1", parameter_type="sheet_resistance",
                                 value=12.0, units="ohm_per_square"),
        ],
        devices=[
            Device(device_id="MEM", label="Memristor", extraction_type="native",
                   stack_layers=["M1", "MEMOX", "M2"], terminals={"BE": "M1", "TE": "M2"}),
            Device(device_id="MEMSER", label="Series", extraction_type="hierarchical",
                   composed_of=["MEM", "MEM"]),
        ],
    )


class LayerPropertiesXmlTests(unittest.TestCase):
    def test_skips_layers_without_gds_coordinates(self):
        project = Project(layers=[Layer(name="UNPLACED")])
        xml = exporters.layer_properties_xml(project)
        self.assertNotIn("UNPLACED", xml)

    def test_includes_placed_layer(self):
        project = _sample_project()
        xml = exporters.layer_properties_xml(project)
        self.assertIn("<name>M1</name>", xml)
        self.assertIn("<source>1/0@1</source>", xml)

    def test_carries_generated_file_notice(self):
        xml = exporters.layer_properties_xml(Project())
        self.assertIn(exporters.GENERATED_NOTICE, xml)


class LayerMapTests(unittest.TestCase):
    def test_layer_map_txt_orders_by_stack_order(self):
        project = _sample_project()
        text = exporters.layer_map_txt(project)
        self.assertLess(text.index("M1"), text.index("MEMOX"))
        self.assertLess(text.index("MEMOX"), text.index("M2"))

    def test_layer_map_csv_has_header_and_one_row_per_layer(self):
        project = _sample_project()
        csv_text = exporters.layer_map_csv(project)
        rows = csv_text.strip().splitlines()
        self.assertEqual(rows[0], "public_name,gds_layer,gds_datatype,purpose,streamout_allowed,notes")
        self.assertEqual(len(rows), 1 + len(project.layers))


class DesignRulesCsvTests(unittest.TestCase):
    def test_one_row_per_rule_plus_header(self):
        project = _sample_project()
        csv_text = exporters.design_rules_csv(project)
        rows = csv_text.strip().splitlines()
        self.assertEqual(len(rows), 1 + len(project.design_rules))

    def test_min_enclosure_applies_to_uses_by_phrasing(self):
        project = _sample_project()
        csv_text = exporters.design_rules_csv(project)
        self.assertIn("MEMOX by M1", csv_text)


class DrcDeckTests(unittest.TestCase):
    def setUp(self):
        self.project = _sample_project()
        self.deck = exporters.drc_deck(self.project)

    def test_declares_only_layers_actually_referenced_by_a_rule(self):
        # M2 isn't referenced by any design rule in the sample project.
        self.assertIn("m1 = input(1, 0)", self.deck)
        self.assertNotIn("m2 = input(2, 0)", self.deck)

    def test_current_density_check_pulls_in_pin_layer(self):
        # max_current_density's proxy intersects with PIN even though no
        # rule names PIN directly -- exporters.py adds it implicitly.
        self.assertIn("pin = input(30, 0)", self.deck)

    def test_report_call_includes_a_real_output_path(self):
        # report()'s single-argument form silently discards batch-mode
        # violations -- verified against a real KLayout 0.30 build: a
        # violation the deck genuinely catches produces no .lyrdb file,
        # no error, and exit code 0 without an explicit output path.
        # `$output || "..."` still honors a real `-rd output=<path>`
        # override.
        self.assertIn(
            'report("OpenMemPDK placeholder DRC", $output || "drc_results.lyrdb")', self.deck
        )

    def test_min_width_rule_emits_width_check(self):
        self.assertIn("m1.width(v_m1_w_1.um)", self.deck)

    def test_min_spacing_rule_emits_space_check(self):
        self.assertIn("m1.space(v_m1_s_1.um)", self.deck)

    def test_unhandled_check_types_are_commented_not_silently_dropped(self):
        self.assertIn("ARRAY.DIM.1", self.deck)
        self.assertIn("no generic KLayout translation yet", self.deck)

    def test_rules_with_no_value_are_skipped_not_crashed_on(self):
        project = Project(
            layers=[Layer(name="M1", gds_layer=1, gds_datatype=0)],
            design_rules=[DesignRule(rule_id="M1.W.1", description="d", check_type="min_width",
                                      layers=["M1"], value=None)],
        )
        deck = exporters.drc_deck(project)  # must not raise
        self.assertNotIn("v_m1_w_1", deck)


class PexDeckTests(unittest.TestCase):
    def test_groups_parameters_by_type(self):
        project = _sample_project()
        deck = exporters.pex_deck(project)
        self.assertIn("variable sheet_resistance", deck)
        self.assertIn("M1 \"12.0\"", deck)

    def test_empty_project_still_produces_valid_namespace_block(self):
        deck = exporters.pex_deck(Project())
        self.assertIn("namespace eval ::openmempdk::pex {", deck)
        self.assertTrue(deck.rstrip().endswith("}"))


class DeviceMapAndLvsSetupTests(unittest.TestCase):
    def setUp(self):
        self.project = _sample_project()

    def test_device_map_describes_native_stack_and_hierarchical_composition(self):
        text = exporters.device_map_txt(self.project)
        self.assertIn("M1 + MEMOX + M2 => MEM(BE, TE)", text)
        self.assertIn("Hierarchical composition of: MEM + MEM", text)

    def test_lvs_setup_tcl_has_no_per_device_extraction_procedure(self):
        # The whole point of ADR 0005/0006: this generated file must never
        # contain a device's actual extraction algorithm, only metadata.
        text = exporters.lvs_setup_tcl(self.project)
        self.assertNotIn("proc extract_mem_device", text)
        self.assertIn("device_ports", text)
        self.assertIn("describe_memser_composition", text)

    def test_lvs_setup_tcl_device_ports_lists_every_device(self):
        text = exporters.lvs_setup_tcl(self.project)
        self.assertIn("MEM {BE TE}", text)
        self.assertIn("MEMSER {}", text)


class LvsBooleanRulesTests(unittest.TestCase):
    def test_native_device_gets_full_suffix_set(self):
        from ..models import NATIVE_BOOLEAN_SUFFIXES

        project = _sample_project()
        text = exporters.lvs_boolean_rules_txt(project)
        for suffix in NATIVE_BOOLEAN_SUFFIXES:
            with self.subTest(suffix=suffix):
                self.assertIn(f"MEM_{suffix}", text)

    def test_hierarchical_device_gets_composite_suffix_only(self):
        project = _sample_project()
        text = exporters.lvs_boolean_rules_txt(project)
        self.assertIn("MEMSER_COMPOSITE", text)
        self.assertNotIn("MEMSER_ACTIVE", text)


class ExportAllIsolationTests(unittest.TestCase):
    """export_all() writes to hardcoded module constants; every test here
    monkeypatches all ten of them into a scratch tmp_path so nothing ever
    touches the real repository tree."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        tmp_root = Path(self._tmpdir.name)
        self._patched_paths = {name: tmp_root / f"{name}.out" for name in _PATH_CONSTANTS}
        patcher = mock.patch.multiple(exporters, **self._patched_paths)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_writes_exactly_the_ten_expected_files(self):
        written = exporters.export_all(_sample_project())
        self.assertEqual(set(written), set(self._patched_paths.values()))
        for path in written:
            self.assertTrue(path.exists())

    def test_idempotent_on_repeated_calls(self):
        project = _sample_project()
        exporters.export_all(project)
        first_pass = {p: p.read_text() for p in self._patched_paths.values()}
        exporters.export_all(project)
        second_pass = {p: p.read_text() for p in self._patched_paths.values()}
        self.assertEqual(first_pass, second_pass)

    def test_never_writes_outside_the_patched_paths(self):
        tmp_root = Path(self._tmpdir.name)
        before = set(tmp_root.rglob("*"))
        exporters.export_all(_sample_project())
        after = set(tmp_root.rglob("*"))
        # Only the ten expected files (plus their already-existing parent
        # dir, which is tmp_root itself) should have appeared.
        new_paths = after - before
        self.assertEqual(new_paths, set(self._patched_paths.values()))

    def test_does_not_touch_models_or_cells_or_real_repo_root(self):
        # export_all must never import/reference REPO_ROOT-derived model or
        # cell paths -- regression guard for the ADR 0004/0005/0006 mistake
        # class (generating what should be hand-authored text).
        source = Path(exporters.__file__).read_text(encoding="utf-8")
        self.assertNotIn('REPO_ROOT / "models"', source)
        self.assertNotIn('REPO_ROOT / "cells"', source)


if __name__ == "__main__":
    unittest.main()
