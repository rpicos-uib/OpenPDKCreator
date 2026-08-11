"""Tests for gui/file_view_dialog.py: the generic edit/load-from-file
helpers behind every freestanding view's card on the By Element tab
(spice/veriloga/verilog/liberty/tests -- none of them wizard-managed,
see that module's own docstring).

``edit_file_dialog`` is modal (``wait_window``), so its tests schedule
the simulated user interaction with ``widget.after(...)`` *before*
calling it -- the standard way to drive a blocking Tk dialog under
``unittest`` without a real user, the same technique
``tests/README.md`` already documents for this suite's other modal
flows.
"""

from __future__ import annotations

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest import mock

from ..gui import file_view_dialog


class EditFileDialogTests(unittest.TestCase):
    def test_save_writes_edited_content_to_a_new_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "device" / "spice" / "device.spice"
            root = tk.Tk()
            root.withdraw()
            try:
                def _interact():
                    dialog = root.winfo_children()[-1]
                    text_widget = [w for w in dialog.winfo_children() if isinstance(w, tk.Text)][0]
                    text_widget.delete("1.0", "end")
                    text_widget.insert("1.0", "* real content\n.subckt X\n.ends X\n")
                    save_button = [
                        w for w in dialog.winfo_children()
                        if hasattr(w, "winfo_children")
                        for w in w.winfo_children()
                        if isinstance(w, ttk.Button) and w["text"] == "Save"
                    ][0]
                    save_button.invoke()
                    close_button = [
                        w for w in dialog.winfo_children()
                        if hasattr(w, "winfo_children")
                        for w in w.winfo_children()
                        if isinstance(w, ttk.Button) and w["text"] == "Close"
                    ][0]
                    close_button.invoke()

                root.after(50, _interact)
                file_view_dialog.edit_file_dialog(root, path, "test", stub="* stub\n")

                self.assertTrue(path.exists())
                self.assertEqual(path.read_text(), "* real content\n.subckt X\n.ends X\n")
            finally:
                root.destroy()

    def test_closing_without_saving_leaves_no_file_behind(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "device" / "spice" / "device.spice"
            root = tk.Tk()
            root.withdraw()
            try:
                def _interact():
                    dialog = root.winfo_children()[-1]
                    close_button = [
                        w for w in dialog.winfo_children()
                        if hasattr(w, "winfo_children")
                        for w in w.winfo_children()
                        if isinstance(w, ttk.Button) and w["text"] == "Close"
                    ][0]
                    close_button.invoke()

                root.after(50, _interact)
                file_view_dialog.edit_file_dialog(root, path, "test", stub="* stub, never saved\n")

                self.assertFalse(path.exists())
            finally:
                root.destroy()


class LoadFileIntoTests(unittest.TestCase):
    def test_copies_the_chosen_file_to_the_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source = tmp_path / "source.spice"
            source.write_text("* source content\n")
            dest = tmp_path / "nested" / "dest.spice"

            root = tk.Tk()
            root.withdraw()
            try:
                with mock.patch("tkinter.filedialog.askopenfilename", return_value=str(source)):
                    result = file_view_dialog.load_file_into(root, dest)
                self.assertTrue(result)
                self.assertEqual(dest.read_text(), "* source content\n")
            finally:
                root.destroy()

    def test_no_file_chosen_returns_false_and_does_not_create_the_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "dest.spice"
            root = tk.Tk()
            root.withdraw()
            try:
                with mock.patch("tkinter.filedialog.askopenfilename", return_value=""):
                    result = file_view_dialog.load_file_into(root, dest)
                self.assertFalse(result)
                self.assertFalse(dest.exists())
            finally:
                root.destroy()

    def test_declining_overwrite_confirmation_keeps_the_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source = tmp_path / "source.spice"
            source.write_text("* new content\n")
            dest = tmp_path / "dest.spice"
            dest.write_text("* original content\n")

            root = tk.Tk()
            root.withdraw()
            try:
                with mock.patch("tkinter.filedialog.askopenfilename", return_value=str(source)), \
                     mock.patch("tkinter.messagebox.askyesno", return_value=False):
                    result = file_view_dialog.load_file_into(root, dest)
                self.assertFalse(result)
                self.assertEqual(dest.read_text(), "* original content\n")
            finally:
                root.destroy()

    def test_accepting_overwrite_confirmation_replaces_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source = tmp_path / "source.spice"
            source.write_text("* new content\n")
            dest = tmp_path / "dest.spice"
            dest.write_text("* original content\n")

            root = tk.Tk()
            root.withdraw()
            try:
                with mock.patch("tkinter.filedialog.askopenfilename", return_value=str(source)), \
                     mock.patch("tkinter.messagebox.askyesno", return_value=True):
                    result = file_view_dialog.load_file_into(root, dest)
                self.assertTrue(result)
                self.assertEqual(dest.read_text(), "* new content\n")
            finally:
                root.destroy()


if __name__ == "__main__":
    unittest.main()
