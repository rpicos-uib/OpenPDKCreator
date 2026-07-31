"""Tests for models.py: the dataclasses and Project lookup/placeholder
logic every other module builds on."""

from __future__ import annotations

import unittest

from .. import models
from ..models import (
    Device,
    DeviceModel,
    DesignRule,
    ExtractionParameter,
    Layer,
    Project,
)


class LayerPlaceholderTests(unittest.TestCase):
    def test_missing_gds_coordinates_is_placeholder(self):
        layer = Layer(name="M1", status=models.STATUS_CONFIRMED)
        self.assertTrue(layer.is_placeholder())

    def test_missing_streamout_flag_is_placeholder(self):
        layer = Layer(name="M1", gds_layer=1, gds_datatype=0, status=models.STATUS_CONFIRMED)
        self.assertTrue(layer.is_placeholder())

    def test_fully_specified_confirmed_layer_is_not_placeholder(self):
        layer = Layer(
            name="M1", gds_layer=1, gds_datatype=0, streamout_allowed=True,
            status=models.STATUS_CONFIRMED,
        )
        self.assertFalse(layer.is_placeholder())

    def test_placeholder_status_overrides_complete_data(self):
        layer = Layer(
            name="M1", gds_layer=1, gds_datatype=0, streamout_allowed=True,
            status=models.STATUS_PLACEHOLDER,
        )
        self.assertTrue(layer.is_placeholder())


class DesignRulePlaceholderTests(unittest.TestCase):
    def test_no_value_is_placeholder(self):
        rule = DesignRule(
            rule_id="M1.W.1", description="min width", check_type="min_width",
            status=models.STATUS_CONFIRMED,
        )
        self.assertTrue(rule.is_placeholder())

    def test_value_and_confirmed_status_is_not_placeholder(self):
        rule = DesignRule(
            rule_id="M1.W.1", description="min width", check_type="min_width",
            value=0.5, status=models.STATUS_CONFIRMED,
        )
        self.assertFalse(rule.is_placeholder())


class ExtractionParameterPlaceholderTests(unittest.TestCase):
    def test_no_value_is_placeholder(self):
        param = ExtractionParameter(
            param_id="M1.RS", layer_or_interface="M1", parameter_type="sheet_resistance",
            status=models.STATUS_CONFIRMED,
        )
        self.assertTrue(param.is_placeholder())

    def test_value_and_confirmed_status_is_not_placeholder(self):
        param = ExtractionParameter(
            param_id="M1.RS", layer_or_interface="M1", parameter_type="sheet_resistance",
            value=12.0, status=models.STATUS_CONFIRMED,
        )
        self.assertFalse(param.is_placeholder())


class DevicePlaceholderTests(unittest.TestCase):
    def test_native_device_needs_stack_and_terminals(self):
        device = Device(
            device_id="MEM", label="Memristor", extraction_type=models.DEVICE_TYPE_NATIVE,
            status=models.STATUS_CONFIRMED,
        )
        self.assertTrue(device.is_placeholder())

        device.stack_layers = ["M1", "MEMOX", "M2"]
        self.assertTrue(device.is_placeholder())  # still missing terminals

        device.terminals = {"BE": "M1", "TE": "M2"}
        self.assertFalse(device.is_placeholder())

    def test_hierarchical_device_needs_composition(self):
        device = Device(
            device_id="MEMSER", label="Series", extraction_type=models.DEVICE_TYPE_HIERARCHICAL,
            status=models.STATUS_CONFIRMED,
        )
        self.assertTrue(device.is_placeholder())
        device.composed_of = ["MEM", "MEM"]
        self.assertFalse(device.is_placeholder())

    def test_boolean_suffixes_depend_on_extraction_type(self):
        native = Device(device_id="MEM", label="x", extraction_type=models.DEVICE_TYPE_NATIVE)
        hierarchical = Device(device_id="MEMSER", label="x", extraction_type=models.DEVICE_TYPE_HIERARCHICAL)
        self.assertEqual(native.boolean_suffixes(), models.NATIVE_BOOLEAN_SUFFIXES)
        self.assertEqual(hierarchical.boolean_suffixes(), models.HIERARCHICAL_BOOLEAN_SUFFIXES)

    def test_effective_boolean_prefix_falls_back_to_device_id(self):
        device = Device(device_id="MEM", label="x")
        self.assertEqual(device.effective_boolean_prefix(), "MEM")
        device.boolean_prefix = "CUSTOM"
        self.assertEqual(device.effective_boolean_prefix(), "CUSTOM")


class DeviceModelPlaceholderTests(unittest.TestCase):
    def test_no_model_name_is_placeholder(self):
        binding = DeviceModel(device_id="MEM", status=models.STATUS_CONFIRMED)
        self.assertTrue(binding.is_placeholder())

    def test_model_name_and_confirmed_status_is_not_placeholder(self):
        binding = DeviceModel(device_id="MEM", model="mem", status=models.STATUS_CONFIRMED)
        self.assertFalse(binding.is_placeholder())


class ProjectLookupTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(
            layers=[Layer(name="M1", stack_order=0), Layer(name="M2", stack_order=2), Layer(name="MEMOX", stack_order=1)],
            design_rules=[
                DesignRule(rule_id="M1.W.1", description="d", check_type="min_width", layers=["M1"]),
                DesignRule(rule_id="M2.W.1", description="d", check_type="min_width", layers=["M2"]),
            ],
            devices=[Device(device_id="MEM", label="Memristor")],
            device_models=[DeviceModel(device_id="MEM", model="mem")],
        )

    def test_layer_by_name(self):
        self.assertEqual(self.project.layer_by_name("M1").name, "M1")
        self.assertIsNone(self.project.layer_by_name("NOPE"))

    def test_sorted_layers_follows_stack_order(self):
        names = [layer.name for layer in self.project.sorted_layers()]
        self.assertEqual(names, ["M1", "MEMOX", "M2"])

    def test_rules_for_layer(self):
        rules = self.project.rules_for_layer("M1")
        self.assertEqual([r.rule_id for r in rules], ["M1.W.1"])

    def test_device_by_id(self):
        self.assertEqual(self.project.device_by_id("MEM").device_id, "MEM")
        self.assertIsNone(self.project.device_by_id("NOPE"))

    def test_device_model_for_and_model_for_device(self):
        binding = self.project.device_model_for("MEM")
        self.assertIsNotNone(binding)
        self.assertEqual(self.project.model_for_device("MEM"), "mem")
        self.assertIsNone(self.project.model_for_device("NOPE"))


if __name__ == "__main__":
    unittest.main()
