"""Tests for gui/import_pdk_dialog.py: the Toolchain tab's "Import
PDK..." form, wired to ``scripts/import_open_pdks.py``'s real
``run_import`` (ADR 0017).

``import_open_pdks.run_import`` itself is already covered end-to-end
against real IHP data (see that ADR's own verification and
``tutorial/generate_import_screenshots.py``) -- these tests are scoped
to the dialog's own responsibility: collecting/validating the form
fields, confirming before acting, calling ``run_import`` with exactly
the right arguments, and rendering its result, so ``run_import`` itself
is mocked here the same way ``test_gui.py``'s Toolchain-tab tests mock
``export_open_pdks.export_all`` for the sibling "Package as
open_pdks..." button.
"""

from __future__ import annotations

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

import import_open_pdks
from ..gui import import_pdk_dialog


class ImportPdkDialogTests(unittest.TestCase):
    def test_dry_run_calls_run_import_with_dry_run_true_and_shows_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            try:
                dlg = import_pdk_dialog.ImportPdkDialog(root)
                dlg.pdk_root_var.set(tmp)
                dlg.name_var.set("ihp_test")
                dlg.family_var.set("sg13g2_pr")
                dlg.dry_run_var.set(True)

                summary = import_open_pdks.ImportSummary(layers_imported=377, rules_extracted=5)
                with mock.patch("tkinter.messagebox.askyesno", return_value=True), \
                     mock.patch.object(import_open_pdks, "run_import", return_value=summary) as run_mock:
                    dlg._confirm_and_run()

                run_mock.assert_called_once_with(Path(tmp), "ihp_test", "sg13g2_pr", True)
                output = dlg.output.get("1.0", "end")
                self.assertIn("would import", output)
                self.assertIn("layers: 377", output)
                self.assertNotIn("Restart the wizard", output)
            finally:
                root.destroy()

    def test_real_import_shows_restart_instruction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            try:
                dlg = import_pdk_dialog.ImportPdkDialog(root)
                dlg.pdk_root_var.set(tmp)
                dlg.name_var.set("ihp_test")
                dlg.dry_run_var.set(False)

                summary = import_open_pdks.ImportSummary(layers_imported=10)
                with mock.patch("tkinter.messagebox.askyesno", return_value=True), \
                     mock.patch.object(import_open_pdks, "run_import", return_value=summary) as run_mock:
                    dlg._confirm_and_run()

                run_mock.assert_called_once_with(Path(tmp), "ihp_test", None, False)
                output = dlg.output.get("1.0", "end")
                self.assertIn("Imported into projects/ihp_test/", output)
                self.assertIn("wizard.py --project ihp_test", output)
            finally:
                root.destroy()

    def test_declining_confirmation_never_calls_run_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            try:
                dlg = import_pdk_dialog.ImportPdkDialog(root)
                dlg.pdk_root_var.set(tmp)
                dlg.name_var.set("ihp_test")

                with mock.patch("tkinter.messagebox.askyesno", return_value=False), \
                     mock.patch.object(import_open_pdks, "run_import") as run_mock:
                    dlg._confirm_and_run()

                run_mock.assert_not_called()
            finally:
                root.destroy()

    def test_missing_pdk_root_shows_error_and_never_calls_run_import(self):
        root = tk.Tk()
        root.withdraw()
        try:
            dlg = import_pdk_dialog.ImportPdkDialog(root)
            dlg.name_var.set("ihp_test")

            with mock.patch("tkinter.messagebox.showerror") as error_mock, \
                 mock.patch.object(import_open_pdks, "run_import") as run_mock:
                dlg._confirm_and_run()

            error_mock.assert_called_once()
            run_mock.assert_not_called()
        finally:
            root.destroy()

    def test_nonexistent_pdk_root_shows_error_and_never_calls_run_import(self):
        root = tk.Tk()
        root.withdraw()
        try:
            dlg = import_pdk_dialog.ImportPdkDialog(root)
            dlg.pdk_root_var.set("/no/such/directory/anywhere")
            dlg.name_var.set("ihp_test")

            with mock.patch("tkinter.messagebox.showerror") as error_mock, \
                 mock.patch.object(import_open_pdks, "run_import") as run_mock:
                dlg._confirm_and_run()

            error_mock.assert_called_once()
            self.assertIn("Not a directory", error_mock.call_args[0][1])
            run_mock.assert_not_called()
        finally:
            root.destroy()

    def test_empty_name_shows_error_and_never_calls_run_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            try:
                dlg = import_pdk_dialog.ImportPdkDialog(root)
                dlg.pdk_root_var.set(tmp)

                with mock.patch("tkinter.messagebox.showerror") as error_mock, \
                     mock.patch.object(import_open_pdks, "run_import") as run_mock:
                    dlg._confirm_and_run()

                error_mock.assert_called_once()
                run_mock.assert_not_called()
            finally:
                root.destroy()

    def test_default_project_name_is_rejected_before_any_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            try:
                dlg = import_pdk_dialog.ImportPdkDialog(root)
                dlg.pdk_root_var.set(tmp)
                dlg.name_var.set("openmempdk")

                with mock.patch("tkinter.messagebox.showerror") as error_mock, \
                     mock.patch("tkinter.messagebox.askyesno") as confirm_mock, \
                     mock.patch.object(import_open_pdks, "run_import") as run_mock:
                    dlg._confirm_and_run()

                error_mock.assert_called_once()
                self.assertIn("default 'openmempdk' project", error_mock.call_args[0][1])
                confirm_mock.assert_not_called()
                run_mock.assert_not_called()
            finally:
                root.destroy()

    def test_run_import_failure_shows_error_and_does_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            try:
                dlg = import_pdk_dialog.ImportPdkDialog(root)
                dlg.pdk_root_var.set(tmp)
                dlg.name_var.set("ihp_test")

                with mock.patch("tkinter.messagebox.askyesno", return_value=True), \
                     mock.patch.object(import_open_pdks, "run_import", side_effect=RuntimeError("boom")), \
                     mock.patch("tkinter.messagebox.showerror") as error_mock:
                    dlg._confirm_and_run()

                error_mock.assert_called_once()
                self.assertIn("boom", error_mock.call_args[0][1])
            finally:
                root.destroy()

    def test_browse_fills_root_and_defaults_name_from_its_basename(self):
        with tempfile.TemporaryDirectory() as tmp:
            chosen = Path(tmp) / "some_external_pdk"
            chosen.mkdir()
            root = tk.Tk()
            root.withdraw()
            try:
                dlg = import_pdk_dialog.ImportPdkDialog(root)
                with mock.patch("tkinter.filedialog.askdirectory", return_value=str(chosen)):
                    dlg._browse()

                self.assertEqual(dlg.pdk_root_var.get(), str(chosen))
                self.assertEqual(dlg.name_var.get(), "some_external_pdk")
            finally:
                root.destroy()

    def test_browse_does_not_overwrite_an_already_entered_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            chosen = Path(tmp) / "some_external_pdk"
            chosen.mkdir()
            root = tk.Tk()
            root.withdraw()
            try:
                dlg = import_pdk_dialog.ImportPdkDialog(root)
                dlg.name_var.set("my_chosen_name")
                with mock.patch("tkinter.filedialog.askdirectory", return_value=str(chosen)):
                    dlg._browse()

                self.assertEqual(dlg.name_var.get(), "my_chosen_name")
            finally:
                root.destroy()


if __name__ == "__main__":
    unittest.main()
