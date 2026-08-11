"""Tests for element_scaffold.py: the pure, GUI-free logic behind the
New/Remove Element buttons on the By Element tab. See
gui/new_element_wizard.py and gui/element_view.py for the GUI that
calls into this.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from .. import element_scaffold


class ViewsForTests(unittest.TestCase):
    def test_native_includes_extracted(self):
        self.assertIn("extracted", element_scaffold.views_for("native"))

    def test_hierarchical_excludes_extracted(self):
        self.assertNotIn("extracted", element_scaffold.views_for("hierarchical"))

    def test_both_include_the_common_eight_views(self):
        common = {"layout", "lef", "symbol", "spice", "veriloga", "verilog", "liberty", "tests"}
        self.assertTrue(common.issubset(set(element_scaffold.views_for("native"))))
        self.assertTrue(common.issubset(set(element_scaffold.views_for("hierarchical"))))


class ScaffoldDeviceDirectoriesTests(unittest.TestCase):
    def test_native_device_gets_extracted_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            cells_dir = Path(tmp)
            element_scaffold.scaffold_device_directories(cells_dir, "MEM1T1R", "native")
            for view in ("layout", "lef", "symbol", "extracted", "spice", "veriloga", "verilog", "liberty", "tests"):
                self.assertTrue((cells_dir / "MEM1T1R" / view).is_dir(), f"missing {view}/")
                self.assertTrue((cells_dir / "MEM1T1R" / view / "README.md").exists())

    def test_hierarchical_device_has_no_extracted_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            cells_dir = Path(tmp)
            element_scaffold.scaffold_device_directories(cells_dir, "MEMSER", "hierarchical")
            self.assertFalse((cells_dir / "MEMSER" / "extracted").exists())
            self.assertTrue((cells_dir / "MEMSER" / "spice").is_dir())

    def test_readme_mentions_the_device_and_view(self):
        with tempfile.TemporaryDirectory() as tmp:
            cells_dir = Path(tmp)
            element_scaffold.scaffold_device_directories(cells_dir, "MYDEV", "native")
            text = (cells_dir / "MYDEV" / "spice" / "README.md").read_text()
            self.assertIn("MYDEV", text)
            self.assertIn("spice", text)

    def test_does_not_create_placeholder_content_files(self):
        """Scaffolding must only create directories + README.md -- never
        a fabricated .spice/.sym/etc (CLAUDE.md: never fabricate
        plausible-looking but unverified content)."""

        with tempfile.TemporaryDirectory() as tmp:
            cells_dir = Path(tmp)
            element_scaffold.scaffold_device_directories(cells_dir, "MYDEV", "native")
            for view_dir in (cells_dir / "MYDEV").iterdir():
                files = [p.name for p in view_dir.iterdir()]
                self.assertEqual(files, ["README.md"], f"{view_dir} has unexpected content: {files}")

    def test_rerunning_on_a_partially_populated_device_only_fills_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            cells_dir = Path(tmp)
            (cells_dir / "MYDEV" / "spice").mkdir(parents=True)
            (cells_dir / "MYDEV" / "spice" / "mydev.spice").write_text("* real content\n")

            created = element_scaffold.scaffold_device_directories(cells_dir, "MYDEV", "native")

            # existing spice/ (and its real content) must survive untouched
            self.assertEqual(
                (cells_dir / "MYDEV" / "spice" / "mydev.spice").read_text(), "* real content\n"
            )
            self.assertFalse((cells_dir / "MYDEV" / "spice" / "README.md").exists())
            # but the other, missing views were still filled in
            self.assertTrue((cells_dir / "MYDEV" / "symbol").is_dir())
            created_names = {p.name for p in created}
            self.assertNotIn("spice", created_names)
            self.assertIn("symbol", created_names)


class RemoveDeviceDirectoryTests(unittest.TestCase):
    def test_removes_an_existing_directory_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            cells_dir = Path(tmp)
            (cells_dir / "MYDEV" / "spice").mkdir(parents=True)
            (cells_dir / "MYDEV" / "spice" / "mydev.spice").write_text("content")

            result = element_scaffold.remove_device_directory(cells_dir, "MYDEV")

            self.assertTrue(result)
            self.assertFalse((cells_dir / "MYDEV").exists())

    def test_returns_false_and_does_nothing_for_a_nonexistent_device(self):
        with tempfile.TemporaryDirectory() as tmp:
            cells_dir = Path(tmp)
            result = element_scaffold.remove_device_directory(cells_dir, "NOSUCHDEVICE")
            self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
