"""Tests for project_io.py: rules_db/ load/save round trip and model
discovery.

Every test here operates on a temporary directory, never the real
rules_db/ or models/ -- load_project/save_program_format already take
an explicit directory argument for exactly this reason (see their
docstrings), and discover_model_names takes a models_dir argument too.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from .. import project_io
from ..models import Device, DeviceModel, DesignRule, ExtractionParameter, Layer, Project


class LoadProjectOnMissingFilesTests(unittest.TestCase):
    def test_missing_rules_db_dir_yields_empty_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = project_io.load_project(Path(tmp) / "does_not_exist")
            self.assertEqual(project.layers, [])
            self.assertEqual(project.design_rules, [])
            self.assertEqual(project.extraction_parameters, [])
            self.assertEqual(project.devices, [])
            self.assertEqual(project.device_models, [])


class SaveLoadRoundTripTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.rules_db_dir = Path(self._tmpdir.name) / "rules_db"

    def _sample_project(self) -> Project:
        return Project(
            layers=[
                Layer(name="M1", gds_layer=1, gds_datatype=0, stack_order=0, streamout_allowed=True),
                Layer(name="MEMOX", gds_layer=10, gds_datatype=0, stack_order=1),
            ],
            design_rules=[
                DesignRule(
                    rule_id="M1.W.1", description="Minimum M1 width", check_type="min_width",
                    layers=["M1"], value=0.5, units="um",
                ),
            ],
            extraction_parameters=[
                ExtractionParameter(
                    param_id="M1.RS", layer_or_interface="M1", parameter_type="sheet_resistance",
                    value=12.0, units="ohm_per_square",
                ),
            ],
            devices=[
                Device(
                    device_id="MEM", label="Memristor", extraction_type="native",
                    stack_layers=["M1", "MEMOX", "M2"], terminals={"BE": "M1", "TE": "M2"},
                ),
            ],
            device_models=[DeviceModel(device_id="MEM", model="mem")],
        )

    def test_round_trip_preserves_every_field(self):
        original = self._sample_project()
        project_io.save_program_format(original, self.rules_db_dir)
        reloaded = project_io.load_project(self.rules_db_dir)

        self.assertEqual(reloaded.layers, original.layers)
        self.assertEqual(reloaded.design_rules, original.design_rules)
        self.assertEqual(reloaded.extraction_parameters, original.extraction_parameters)
        self.assertEqual(reloaded.devices, original.devices)
        self.assertEqual(reloaded.device_models, original.device_models)

    def test_save_creates_all_five_yaml_files(self):
        project_io.save_program_format(self._sample_project(), self.rules_db_dir)
        for filename in (
            "layers.yaml", "design_rules.yaml", "extraction_parameters.yaml",
            "devices.yaml", "device_models.yaml",
        ):
            with self.subTest(filename=filename):
                self.assertTrue((self.rules_db_dir / filename).exists())

    def test_save_is_idempotent(self):
        project = self._sample_project()
        project_io.save_program_format(project, self.rules_db_dir)
        first_pass = {p.name: p.read_text() for p in self.rules_db_dir.glob("*.yaml")}
        project_io.save_program_format(project, self.rules_db_dir)
        second_pass = {p.name: p.read_text() for p in self.rules_db_dir.glob("*.yaml")}
        self.assertEqual(first_pass, second_pass)

    def test_never_touches_the_real_repo_rules_db(self):
        # Sanity check on the isolation itself: this suite's temp dir must
        # not alias the real rules_db_dir save/load default to.
        self.assertNotEqual(self.rules_db_dir, project_io.RULES_DB_DIR)


class DiscoverModelNamesTests(unittest.TestCase):
    def test_finds_spice_and_va_definitions_only_at_top_level(self):
        with tempfile.TemporaryDirectory() as tmp:
            models_dir = Path(tmp)
            (models_dir / "mem.spice").write_text(".subckt MEM_MODEL\n.ends\n")
            (models_dir / "mem.va").write_text("module mem;\nendmodule\n")
            (models_dir / "selector.spice").write_text(".subckt SEL\n.ends\n")
            corner_dir = models_dir / "tt"
            corner_dir.mkdir()
            (corner_dir / "mem.spice").write_text(".param Ron=10k\n")  # a card, not a definition

            names = project_io.discover_model_names(models_dir)
            self.assertEqual(names, ["mem", "selector"])

    def test_missing_directory_yields_empty_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(project_io.discover_model_names(Path(tmp) / "nope"), [])

    def test_ignores_non_model_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            models_dir = Path(tmp)
            (models_dir / "mem.spice").write_text(".subckt MEM\n.ends\n")
            (models_dir / "README.md").write_text("# models\n")
            self.assertEqual(project_io.discover_model_names(models_dir), ["mem"])


if __name__ == "__main__":
    unittest.main()
