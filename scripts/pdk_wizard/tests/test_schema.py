"""Tests for schema.py's registries, and their coherence with the
gui/*_canvas.py modules that dispatch on each spec's ``renderer`` key.

These are the kind of gap that's easy to introduce silently: add a
CheckTypeSpec with ``renderer="foo"`` and forget to add "foo" to
rule_canvas.RENDERERS, and nothing fails until a contributor happens to
pick that check type in the live GUI and hits a KeyError. A coherence
test catches it at commit time instead.
"""

from __future__ import annotations

import unittest

from .. import schema
from ..gui import device_canvas, extraction_canvas, rule_canvas


class CheckTypesTests(unittest.TestCase):
    def test_every_check_type_has_a_renderer(self):
        for key, spec in schema.CHECK_TYPES.items():
            with self.subTest(check_type=key):
                self.assertIn(spec.renderer, rule_canvas.RENDERERS)

    def test_check_type_order_matches_registry_keys(self):
        self.assertEqual(set(schema.CHECK_TYPE_ORDER), set(schema.CHECK_TYPES.keys()))

    def test_abbreviations_are_unique(self):
        abbreviations = [spec.abbreviation for spec in schema.CHECK_TYPES.values()]
        self.assertEqual(len(abbreviations), len(set(abbreviations)), abbreviations)

    def test_max_layers_not_below_min_layers(self):
        for key, spec in schema.CHECK_TYPES.items():
            if spec.max_layers is not None:
                with self.subTest(check_type=key):
                    self.assertGreaterEqual(spec.max_layers, spec.min_layers)

    def test_layer_roles_length_matches_max_layers_when_bounded(self):
        for key, spec in schema.CHECK_TYPES.items():
            if spec.max_layers is not None:
                with self.subTest(check_type=key):
                    self.assertLessEqual(len(spec.layer_roles), spec.max_layers)

    def test_applies_to_text_joins_layers_by_default(self):
        spec = schema.CHECK_TYPES["min_width"]
        self.assertEqual(spec.applies_to_text(["M1"], None), "M1")

    def test_applies_to_text_prefers_override(self):
        spec = schema.CHECK_TYPES["max_dimension"]
        self.assertEqual(spec.applies_to_text([], "MEM array"), "MEM array")

    def test_min_enclosure_applies_to_text_uses_inner_by_outer_phrasing(self):
        spec = schema.CHECK_TYPES["min_enclosure"]
        self.assertEqual(spec.applies_to_text(["MEMVIA", "M1"], None), "MEMVIA by M1")


class ParameterTypesTests(unittest.TestCase):
    def test_every_parameter_type_has_a_renderer(self):
        for key, spec in schema.PARAMETER_TYPES.items():
            with self.subTest(parameter_type=key):
                self.assertIn(spec.renderer, extraction_canvas.RENDERERS)

    def test_parameter_type_order_matches_registry_keys(self):
        self.assertEqual(set(schema.PARAMETER_TYPE_ORDER), set(schema.PARAMETER_TYPES.keys()))


class DeviceExtractionTypesTests(unittest.TestCase):
    def test_every_extraction_type_has_a_renderer(self):
        for key, spec in schema.DEVICE_EXTRACTION_TYPES.items():
            with self.subTest(extraction_type=key):
                self.assertIn(spec.renderer, device_canvas.RENDERERS)

    def test_extraction_type_order_matches_registry_keys(self):
        self.assertEqual(
            set(schema.DEVICE_EXTRACTION_TYPE_ORDER), set(schema.DEVICE_EXTRACTION_TYPES.keys())
        )

    def test_native_and_hierarchical_are_the_only_extraction_types(self):
        self.assertEqual(set(schema.DEVICE_EXTRACTION_TYPES.keys()), {"native", "hierarchical"})


class CornerLabelsTests(unittest.TestCase):
    def test_corner_labels_cover_every_models_corner(self):
        from .. import models

        self.assertEqual(set(schema.CORNER_LABELS.keys()), set(models.CORNERS))


if __name__ == "__main__":
    unittest.main()
