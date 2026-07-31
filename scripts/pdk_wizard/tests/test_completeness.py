"""Tests for completeness.py: the Overview tab's placeholder scan.

repo_scan_summaries() takes an explicit ``root`` argument specifically
so it can be pointed at a throwaway directory tree instead of the real
repository -- every test that exercises it does so.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from .. import completeness
from ..models import Device, DesignRule, DeviceModel, ExtractionParameter, Layer, Project


class RulesDbBackedSummaryTests(unittest.TestCase):
    def test_layer_summary_counts_placeholders(self):
        project = Project(layers=[
            Layer(name="M1", gds_layer=1, gds_datatype=0, streamout_allowed=True, status="confirmed"),
            Layer(name="M2"),  # placeholder: no gds coordinates
        ])
        summary = completeness.layer_summary(project)
        self.assertEqual((summary.total, summary.placeholder), (2, 1))
        self.assertFalse(summary.complete)

    def test_complete_when_no_placeholders_remain(self):
        project = Project(layers=[
            Layer(name="M1", gds_layer=1, gds_datatype=0, streamout_allowed=True, status="confirmed"),
        ])
        summary = completeness.layer_summary(project)
        self.assertTrue(summary.complete)
        self.assertEqual(summary.fraction_done, 1.0)

    def test_empty_section_is_not_reported_complete(self):
        summary = completeness.layer_summary(Project())
        self.assertFalse(summary.complete)  # total == 0, not vacuously "done"
        self.assertEqual(summary.fraction_done, 1.0)  # but fraction_done treats it as 100%

    def test_design_rule_summary(self):
        project = Project(design_rules=[
            DesignRule(rule_id="A", description="d", check_type="min_width", value=1.0, status="confirmed"),
            DesignRule(rule_id="B", description="d", check_type="min_width"),
        ])
        summary = completeness.design_rule_summary(project)
        self.assertEqual((summary.total, summary.placeholder), (2, 1))

    def test_extraction_parameter_summary(self):
        project = Project(extraction_parameters=[
            ExtractionParameter(param_id="A", layer_or_interface="M1", parameter_type="sheet_resistance",
                                 value=1.0, status="confirmed"),
        ])
        summary = completeness.extraction_parameter_summary(project)
        self.assertEqual((summary.total, summary.placeholder), (1, 0))

    def test_device_summary(self):
        project = Project(devices=[
            Device(device_id="MEM", label="x", stack_layers=["M1"], terminals={"BE": "M1"}, status="confirmed"),
        ])
        summary = completeness.device_summary(project)
        self.assertEqual((summary.total, summary.placeholder), (1, 0))

    def test_device_model_summary(self):
        project = Project(device_models=[DeviceModel(device_id="MEM", model="mem", status="confirmed")])
        summary = completeness.device_model_summary(project)
        self.assertEqual((summary.total, summary.placeholder), (1, 0))


class RepoScanSummariesTests(unittest.TestCase):
    def _make_tree(self, root: Path):
        (root / "models").mkdir()
        (root / "models" / "mem.spice").write_text("* TODO: real equations\n")
        (root / "models" / "clean.spice").write_text("* nothing to see here\n")
        (root / "cells").mkdir()
        (root / "cells" / "mem.tcl").write_text("# FILL_THE_CORRECT_VALUE\n")
        (root / "rules_db").mkdir()  # excluded top-level dir
        (root / "rules_db" / "layers.yaml").write_text("status: TODO\n")
        (root / "scripts").mkdir()  # excluded top-level dir
        (root / "scripts" / "wizard_internal.py").write_text("# TODO: refactor\n")

    def test_finds_markers_bucketed_by_top_level_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_tree(root)
            summaries = completeness.repo_scan_summaries(root)
            labels = {s.label: s for s in summaries}
            self.assertIn("models", labels)
            self.assertIn("cells", labels)
            self.assertEqual(labels["models"].total, 1)  # only mem.spice, not clean.spice

    def test_excludes_rules_db_and_scripts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_tree(root)
            summaries = completeness.repo_scan_summaries(root)
            labels = {s.label for s in summaries}
            self.assertNotIn("rules_db", labels)
            self.assertNotIn("scripts", labels)

    def test_scanned_sections_are_not_editable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_tree(root)
            for summary in completeness.repo_scan_summaries(root):
                with self.subTest(section=summary.label):
                    self.assertFalse(summary.editable)

    def test_empty_tree_yields_no_summaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(completeness.repo_scan_summaries(Path(tmp)), [])


class OverviewTests(unittest.TestCase):
    def test_overview_includes_rules_db_sections_before_scanned_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "docs" / "todo.md").write_text("TODO\n")
            project = Project(layers=[Layer(name="M1")])
            summaries = completeness.overview(project)
            # overview() always scans the real REPO_ROOT for the trailing
            # sections (repo_scan_summaries has no root override here), so
            # only assert on the always-present rules_db-backed labels.
            labels = [s.label for s in summaries]
            self.assertEqual(labels[:5], ["Layers", "Design Rules", "Extraction Rules", "Devices", "Device Models"])


if __name__ == "__main__":
    unittest.main()
