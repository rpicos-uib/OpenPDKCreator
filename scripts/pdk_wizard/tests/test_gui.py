"""Headless GUI regression tests: construct the real WizardApp (Tk works
headlessly in this environment -- no Xvfb needed) and drive it exactly
as a user would, but with every view's hardcoded REPO_ROOT-derived
write path redirected into a temp directory, so nothing here can ever
touch the real repository (rules_db/, cells/, models/).

These specifically re-create three bugs caught by hand during
development, so they can't come back silently:

- Design Rules auto-naming got "stuck" after the first fill because the
  original placeholder-detection was regex-based (only recognized
  literally "NEW.RULE.N") and stopped matching its own output.
- The By Element tab's jump buttons rely on <<NotebookTabChanged>> having
  already fired, which is queued (not synchronous) in Tk; a jump used to
  risk operating on a stale target-tab list.
- symbol_format.render() always drew the body before pins regardless of
  source order, so an untouched MEM1T1R symbol didn't round-trip
  byte-for-byte (fixed alongside this suite; test_symbol_format.py
  covers the format-level regression, this file covers it end-to-end
  through the actual Symbol tab).
"""

from __future__ import annotations

import contextlib
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest import mock

import eda_tools
import export_open_pdks

from .. import exporters, project_io
from ..gui import app as app_module
from ..gui import (
    element_view, extracted_view, models_view, new_element_wizard,
    parameter_cards_view, symbol_view, tools_view,
)
from ..models import Device, DeviceModel, DesignRule, Layer, Project

_EXPECTED_TABS = [
    "By Element", "Overview", "Layers", "Design Rules", "Extraction Rules",
    "Devices", "Symbol", "Extracted", "Device Models", "Models", "Parameter Cards",
    "Toolchain", "Docs",
]

_EXPORTER_PATH_NAMES = (
    "LYP_PATH", "LAYER_MAP_PATH", "FOUNDRY_LAYER_MAP_CSV", "FOUNDRY_DESIGN_RULES_CSV",
    "DRC_DECK_PATH", "FOUNDRY_PEX_PARAMETERS_CSV", "PEX_DECK_PATH", "LVS_DEVICE_MAP_PATH",
    "LVS_SETUP_TCL_PATH", "FOUNDRY_LVS_BOOLEAN_RULES_TXT",
)

REAL_MEM_SYM = project_io.REPO_ROOT / "cells" / "MEM" / "symbol" / "mem.sym"


def _sample_project() -> Project:
    return Project(
        layers=[
            Layer(name="M1", gds_layer=1, gds_datatype=0, stack_order=0),
            Layer(name="MEMOX", gds_layer=10, gds_datatype=0, stack_order=1),
        ],
        devices=[
            Device(device_id="MEM", label="Memristor", extraction_type="native",
                   stack_layers=["M1", "MEMOX"], terminals={"BE": "M1", "TE": "MEMOX"}),
            Device(device_id="MEMSER", label="Series", extraction_type="hierarchical",
                   composed_of=["MEM", "MEM"]),
        ],
        device_models=[DeviceModel(device_id="MEM", model="mem")],
    )


@contextlib.contextmanager
def _isolated_wizard_app(tmp_path: Path, project: Project | None = None):
    project = project if project is not None else _sample_project()
    cells_dir = tmp_path / "cells"
    models_dir = tmp_path / "models"
    exporter_paths = {name: tmp_path / f"{name}.out" for name in _EXPORTER_PATH_NAMES}

    with mock.patch.object(project_io, "load_project", return_value=project), \
         mock.patch.object(project_io, "save_program_format"), \
         mock.patch.object(extracted_view, "CELLS_DIR", cells_dir), \
         mock.patch.object(extracted_view, "REPO_ROOT", tmp_path), \
         mock.patch.object(symbol_view, "CELLS_DIR", cells_dir), \
         mock.patch.object(symbol_view, "REPO_ROOT", tmp_path), \
         mock.patch.object(element_view, "CELLS_DIR", cells_dir), \
         mock.patch.object(element_view, "REPO_ROOT", tmp_path), \
         mock.patch.object(element_view, "MODELS_DIR", models_dir), \
         mock.patch.object(new_element_wizard, "CELLS_DIR", cells_dir), \
         mock.patch.object(models_view, "MODELS_DIR", models_dir), \
         mock.patch.object(parameter_cards_view, "MODELS_DIR", models_dir), \
         mock.patch.multiple(exporters, **exporter_paths):
        root = tk.Tk()
        root.withdraw()
        try:
            wizard = app_module.WizardApp(root)
            yield wizard, root
        finally:
            root.destroy()


class AppConstructionTests(unittest.TestCase):
    def test_all_expected_tabs_are_present_in_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, _root):
                self.assertEqual(list(wizard.views.keys()), _EXPECTED_TABS)

    def test_every_tab_refreshes_without_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                for name, view in wizard.views.items():
                    if hasattr(view, "refresh"):
                        with self.subTest(tab=name):
                            view.refresh()
                            root.update()

    def test_save_invokes_program_format_save_and_export_all_exactly_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, _root):
                with mock.patch.object(project_io, "save_program_format") as save_mock, \
                     mock.patch.object(exporters, "export_all", return_value=[]) as export_mock:
                    wizard.save()
                save_mock.assert_called_once_with(wizard.project, wizard.paths.rules_db_dir)
                export_mock.assert_called_once_with(wizard.project)


class RuleAutoNamingRegressionTests(unittest.TestCase):
    """Locks in the fix for the "auto-name gets stuck after the first
    fill" bug: naming must be driven by an explicit is-this-still-ours
    flag, not by re-matching the auto-generated string against a
    placeholder regex."""

    def test_progressive_refinement_across_two_field_picks(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                rules_view = wizard.views["Design Rules"]
                rules_view._new_rule()
                rules_view._on_select()  # deterministic: don't rely on <<TreeviewSelect>> queuing
                root.update()

                # Picking a check type alone (still no layer) should
                # auto-name using the check type's own abbreviation.
                rules_view.vars["check_type_label"].set("Minimum width")
                rules_view._on_check_type_changed()
                first = rules_view.vars["rule_id"].get()
                self.assertEqual(first, "W.W.1")

                # Picking a layer afterwards must REFINE that name (not
                # get stuck on "W.W.1" because it no longer matches the
                # NEW.RULE.N placeholder regex the old implementation
                # used to detect "is this still auto-named").
                rules_view.vars["layer0"].set("M1")
                rules_view._on_layer_picker_changed()
                second = rules_view.vars["rule_id"].get()
                self.assertEqual(second, "M1.W.1")
                self.assertTrue(rules_view._rule_id_is_auto)

    def test_manual_edit_stops_further_auto_naming(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                rules_view = wizard.views["Design Rules"]
                rules_view._new_rule()
                rules_view._on_select()  # deterministic: don't rely on <<TreeviewSelect>> queuing
                rules_view.vars["check_type_label"].set("Minimum width")
                rules_view._on_check_type_changed()
                root.update()

                rules_view.vars["rule_id"].set("MY.CUSTOM.NAME")
                rules_view._on_rule_id_typed()
                self.assertFalse(rules_view._rule_id_is_auto)

                rules_view.vars["layer0"].set("M1")
                rules_view._on_layer_picker_changed()
                self.assertEqual(rules_view.vars["rule_id"].get(), "MY.CUSTOM.NAME")

    def test_second_rule_on_same_layer_and_check_type_increments(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _sample_project()
            project.design_rules.append(
                DesignRule(rule_id="M1.W.1", description="existing", check_type="min_width", layers=["M1"])
            )
            with _isolated_wizard_app(Path(tmp), project) as (wizard, root):
                rules_view = wizard.views["Design Rules"]
                rules_view._new_rule()
                rules_view._on_select()  # deterministic: don't rely on <<TreeviewSelect>> queuing
                rules_view.vars["check_type_label"].set("Minimum width")
                rules_view._on_check_type_changed()
                rules_view.vars["layer0"].set("M1")
                rules_view._on_layer_picker_changed()
                root.update()
                self.assertEqual(rules_view.vars["rule_id"].get(), "M1.W.2")

    def test_full_stack_layer_set_names_the_device_not_the_layers(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                rules_view = wizard.views["Design Rules"]
                rules_view._new_rule()
                rules_view._on_select()  # deterministic: don't rely on <<TreeviewSelect>> queuing
                rules_view.vars["check_type_label"].set("Minimum overlap")
                rules_view._on_check_type_changed()
                rules_view.vars["layer0"].set("M1")
                rules_view._on_layer_picker_changed()
                rules_view.vars["layer1"].set("MEMOX")
                rules_view._on_layer_picker_changed()
                root.update()
                # MEM's stack_layers == {M1, MEMOX} in the sample project.
                self.assertEqual(rules_view.vars["rule_id"].get(), "MEM.STACK.OV.1")

    def test_reselecting_an_existing_named_rule_does_not_rename_on_check_type_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _sample_project()
            project.design_rules.append(
                DesignRule(rule_id="HAND.PICKED.NAME", description="d", check_type="min_width", layers=["M1"])
            )
            with _isolated_wizard_app(Path(tmp), project) as (wizard, root):
                rules_view = wizard.views["Design Rules"]
                rules_view.refresh()
                root.update()
                iid = rules_view._iid(project.design_rules[0])
                rules_view.tree.selection_set(iid)
                rules_view._on_select()
                self.assertFalse(rules_view._rule_id_is_auto)

                rules_view.vars["check_type_label"].set("Minimum spacing")
                rules_view._on_check_type_changed()
                self.assertEqual(rules_view.vars["rule_id"].get(), "HAND.PICKED.NAME")


class ByElementJumpTests(unittest.TestCase):
    def test_jump_to_devices_preselects_the_device(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab.current_device_id = "MEM"
                element_tab._rebuild_detail()
                root.update()

                element_tab._jump("Devices", "select_device", "MEM")
                root.update()
                devices_view = wizard.views["Devices"]
                self.assertEqual(devices_view.current_device.device_id, "MEM")

    def test_jump_to_symbol_preselects_the_device(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab._jump("Symbol", "select_device", "MEMSER")
                root.update()
                self.assertEqual(wizard.views["Symbol"].current_device, "MEMSER")

    def test_jump_to_device_models_preselects_the_device(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab._jump("Device Models", "select_device", "MEM")
                root.update()
                device_models_view = wizard.views["Device Models"]
                self.assertEqual(device_models_view.current_binding.device_id, "MEM")

    def test_jump_target_view_is_refreshed_before_preselecting(self):
        # Regression for the <<NotebookTabChanged>> queuing gotcha: a
        # device added to the project *after* the target view was last
        # built must still be selectable, because _jump() calls
        # refresh() itself rather than relying on the (delayed) tab
        # -change event.
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                wizard.project.devices.append(Device(device_id="MEMPAR", label="Parallel", extraction_type="hierarchical", composed_of=["MEM", "MEM"]))
                element_tab = wizard.views["By Element"]
                element_tab._jump("Devices", "select_device", "MEMPAR")
                root.update()
                self.assertEqual(wizard.views["Devices"].current_device.device_id, "MEMPAR")


class SymbolViewRegressionTests(unittest.TestCase):
    def test_untouched_real_mem_symbol_round_trips_through_the_tab(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            dest = tmp_path / "cells" / "MEM" / "symbol" / "mem.sym"
            dest.parent.mkdir(parents=True)
            original_text = REAL_MEM_SYM.read_text(encoding="utf-8")
            dest.write_text(original_text, encoding="utf-8")

            with _isolated_wizard_app(tmp_path) as (wizard, root):
                symbol_tab = wizard.views["Symbol"]
                symbol_tab.select_device("MEM")
                root.update()
                symbol_tab._save()
                self.assertEqual(dest.read_text(encoding="utf-8"), original_text)

    def test_add_pin_then_delete_returns_to_original_pin_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                symbol_tab = wizard.views["Symbol"]
                symbol_tab.select_device("MEM")
                root.update()
                before = len(symbol_tab.symbol.pins)

                symbol_tab._add_pin()
                root.update()
                self.assertEqual(len(symbol_tab.symbol.pins), before + 1)

                symbol_tab._delete_pin()
                root.update()
                self.assertEqual(len(symbol_tab.symbol.pins), before)

    def test_editing_pin_name_and_side_updates_model_and_relayouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                symbol_tab = wizard.views["Symbol"]
                symbol_tab.select_device("MEM")
                root.update()
                symbol_tab._add_pin()
                new_index = symbol_tab.selected_pin_index
                root.update()

                symbol_tab.pin_name_var.set("CUSTOM")
                symbol_tab._on_pin_name_typed()
                self.assertEqual(symbol_tab.symbol.pins[new_index].name, "CUSTOM")

                symbol_tab.pin_side_var.set("top")
                symbol_tab._on_pin_side_changed()
                pin = symbol_tab.symbol.pins[new_index]
                self.assertEqual(pin.side, "top")
                # Laid out against the body's top edge, not left/right.
                x1, y1, x2, y2 = symbol_tab.symbol.body_or_default()
                self.assertEqual(pin.edge_y, y2)

    def test_saving_a_never_created_symbol_creates_it_under_the_isolated_cells_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with _isolated_wizard_app(tmp_path) as (wizard, root):
                symbol_tab = wizard.views["Symbol"]
                symbol_tab.select_device("MEMSER")
                root.update()
                symbol_tab._save()
                created = tmp_path / "cells" / "MEMSER" / "symbol" / "memser.sym"
                self.assertTrue(created.exists())
                # Never touches the real repository's cells/ directory.
                real_path = project_io.REPO_ROOT / "cells" / "MEMSER" / "symbol" / "memser.sym"
                self.assertNotEqual(created, real_path)


class ToolsViewSafetyTests(unittest.TestCase):
    """The Toolchain tab must never run an install command without an
    explicit, per-click confirmation naming the exact command -- these
    guard the GUI wiring itself, complementing eda_tools.py's own CLI-level
    guardrails (test_eda_tools.py)."""

    def test_declining_the_confirmation_dialog_never_runs_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                tools_tab = wizard.views["Toolchain"]
                tools_tab.select_tool("openlane")  # has a user_local command
                root.update()
                with mock.patch("tkinter.messagebox.askyesno", return_value=False), \
                     mock.patch.object(tools_tab, "_install_worker") as worker_mock:
                    tools_tab._confirm_and_install()
                worker_mock.assert_not_called()

    def test_install_button_disabled_for_a_tool_with_no_user_local_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                tools_tab = wizard.views["Toolchain"]
                tools_tab.select_tool("magic")  # source-build notes only
                root.update()
                self.assertEqual(str(tools_tab.install_button["state"]), "disabled")

    def test_install_button_enabled_for_a_tool_with_a_user_local_command(self):
        # The button's enabled state depends on real detection
        # (`not status.found`), which is only true on hosts that don't
        # already have openlane on PATH -- the IIC-OSIC-TOOLS container
        # bundles it, so on that host `found` is real-True and the test's
        # premise ("a tool with a user-local command" meaning "not
        # installed yet") no longer holds. Force `found=False` for
        # openlane's real Tool definition so this test exercises
        # tools_view's own found-vs-user_local button-state mapping in
        # isolation, independent of whatever happens to be on this
        # particular host's PATH.
        openlane_tool = next(t for t in eda_tools.TOOL_REGISTRY if t.id == "openlane")
        forced_status = eda_tools.ToolStatus(tool=openlane_tool, found=False, path=None, version=None)
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                tools_tab = wizard.views["Toolchain"]
                with mock.patch.object(eda_tools, "check_all", return_value=[forced_status]):
                    tools_tab.refresh()
                    tools_tab.select_tool("openlane")
                    root.update()
                    self.assertEqual(str(tools_tab.install_button["state"]), "normal")

    def test_confirming_runs_exactly_the_displayed_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                tools_tab = wizard.views["Toolchain"]
                tools_tab.select_tool("openlane")
                root.update()
                expected_command = tools_tab.current_status.tool.install.user_local
                self.assertEqual(expected_command, "pip install --user openlane")

                with mock.patch("tkinter.messagebox.askyesno", return_value=True), \
                     mock.patch.object(tools_view, "threading") as threading_mock, \
                     mock.patch.object(tools_tab, "after"):
                    tools_tab._confirm_and_install()
                # Thread construction is mocked so the worker never
                # actually runs; assert it was built with exactly the
                # command shown to the user, not something else.
                _positional_args, kwargs = threading_mock.Thread.call_args
                self.assertEqual(kwargs["args"], (expected_command, tools_tab._install_queue))
                threading_mock.Thread.return_value.start.assert_called_once()

    def test_launch_button_disabled_when_tool_not_found(self):
        magic_tool = next(t for t in eda_tools.TOOL_REGISTRY if t.id == "magic")
        forced_status = eda_tools.ToolStatus(tool=magic_tool, found=False, path=None, version=None)
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                tools_tab = wizard.views["Toolchain"]
                with mock.patch.object(eda_tools, "check_all", return_value=[forced_status]):
                    tools_tab.refresh()
                    tools_tab.select_tool("magic")
                    root.update()
                    self.assertEqual(str(tools_tab.launch_button["state"]), "disabled")

    def test_launch_button_enabled_when_tool_found(self):
        # Deterministic path, independent of whether this host actually
        # has magic on PATH -- same isolation approach as the install-
        # button tests above.
        magic_tool = next(t for t in eda_tools.TOOL_REGISTRY if t.id == "magic")
        forced_status = eda_tools.ToolStatus(
            tool=magic_tool, found=True, path="/usr/bin/magic", version="8.3.678"
        )
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                tools_tab = wizard.views["Toolchain"]
                with mock.patch.object(eda_tools, "check_all", return_value=[forced_status]):
                    tools_tab.refresh()
                    tools_tab.select_tool("magic")
                    root.update()
                    self.assertEqual(str(tools_tab.launch_button["state"]), "normal")

    def test_declining_launch_confirmation_never_launches_anything(self):
        magic_tool = next(t for t in eda_tools.TOOL_REGISTRY if t.id == "magic")
        forced_status = eda_tools.ToolStatus(
            tool=magic_tool, found=True, path="/usr/bin/magic", version="8.3.678"
        )
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                tools_tab = wizard.views["Toolchain"]
                with mock.patch.object(eda_tools, "check_all", return_value=[forced_status]):
                    tools_tab.refresh()
                    tools_tab.select_tool("magic")
                    root.update()
                    with mock.patch("tkinter.messagebox.askyesno", return_value=False), \
                         mock.patch.object(tools_view.subprocess, "Popen") as popen_mock:
                        tools_tab._confirm_and_launch()
                    popen_mock.assert_not_called()

    def test_confirming_launch_runs_exactly_the_resolved_command(self):
        magic_tool = next(t for t in eda_tools.TOOL_REGISTRY if t.id == "magic")
        forced_status = eda_tools.ToolStatus(
            tool=magic_tool, found=True, path="/usr/bin/magic", version="8.3.678"
        )
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                tools_tab = wizard.views["Toolchain"]
                with mock.patch.object(eda_tools, "check_all", return_value=[forced_status]):
                    tools_tab.refresh()
                    tools_tab.select_tool("magic")
                    root.update()
                    expected_argv, expected_cwd = eda_tools.resolve_launch(magic_tool, "/usr/bin/magic")
                    # resolve_launch writes a fresh temp startup script each
                    # call -- only compare the parts that must be stable
                    # (the binary path and cwd), not the random temp filename.
                    with mock.patch("tkinter.messagebox.askyesno", return_value=True), \
                         mock.patch.object(tools_view.subprocess, "Popen") as popen_mock:
                        tools_tab._confirm_and_launch()
                    popen_mock.assert_called_once()
                    call_args, call_kwargs = popen_mock.call_args
                    actual_argv = call_args[0]
                    self.assertEqual(actual_argv[0], expected_argv[0])
                    self.assertTrue(actual_argv[1].endswith(".tcl"))
                    self.assertEqual(call_kwargs["cwd"], expected_cwd)

    def test_declining_package_confirmation_never_packages_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, _root):
                tools_tab = wizard.views["Toolchain"]
                with mock.patch("tkinter.messagebox.askyesno", return_value=False), \
                     mock.patch.object(export_open_pdks, "export_all") as export_mock:
                    tools_tab._confirm_and_package()
                export_mock.assert_not_called()

    def test_confirming_package_calls_export_all_and_updates_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, _root):
                tools_tab = wizard.views["Toolchain"]
                with mock.patch("tkinter.messagebox.askyesno", return_value=True), \
                     mock.patch.object(export_open_pdks, "export_all", return_value=[Path("a"), Path("b")]) as export_mock, \
                     mock.patch.object(export_open_pdks, "clean_stale") as clean_mock:
                    tools_tab._confirm_and_package()
                export_mock.assert_called_once_with()
                # --clean defaults off (the checkbox starts unchecked) --
                # clean_stale must not run unless the user opted in.
                clean_mock.assert_not_called()
                self.assertIn("Packaged 2 file(s)", wizard.status.get())

    def test_confirming_package_with_clean_checked_also_removes_stale_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, _root):
                tools_tab = wizard.views["Toolchain"]
                tools_tab.clean_stale_var.set(True)
                with mock.patch("tkinter.messagebox.askyesno", return_value=True), \
                     mock.patch.object(export_open_pdks, "export_all", return_value=[]), \
                     mock.patch.object(export_open_pdks, "clean_stale", return_value=[Path("stale")]) as clean_mock:
                    tools_tab._confirm_and_package()
                clean_mock.assert_called_once_with()
                self.assertIn("removed 1 stale file(s)", wizard.status.get())

    def test_package_failure_shows_error_and_does_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, _root):
                tools_tab = wizard.views["Toolchain"]
                with mock.patch("tkinter.messagebox.askyesno", return_value=True), \
                     mock.patch.object(export_open_pdks, "export_all", side_effect=RuntimeError("collision")), \
                     mock.patch("tkinter.messagebox.showerror") as error_mock:
                    tools_tab._confirm_and_package()
                error_mock.assert_called_once()
                self.assertIn("collision", error_mock.call_args[0][1])


def _select_layers(listbox, names):
    """Select every row in *listbox* whose text is in *names* -- the
    Ctrl+click-equivalent for driving the New Element wizard's stack
    layers Listbox (EXTENDED selectmode) without real mouse events."""

    listbox.selection_clear(0, tk.END)
    for i in range(listbox.size()):
        if listbox.get(i) in names:
            listbox.selection_set(i)


class NewElementWizardIntegrationTests(unittest.TestCase):
    """The By Element tab's New button, end to end through the real
    ElementView + NewElementWizard, isolated the same way every other
    test in this file is (temp CELLS_DIR, no real repo writes)."""

    def test_new_native_element_is_added_and_scaffolded(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                before = len(wizard.project.devices)

                element_tab._new_element()
                wiz = self._find_toplevel(root, new_element_wizard.NewElementWizard)
                wiz._choose_type("native")
                wiz.device_id_var.set("NEWDEV")
                _select_layers(wiz.stack_listbox, ("M1", "MEMOX"))
                wiz.terminals_var.set("TE=MEMOX, BE=M1")
                wiz._create()
                root.update()

                self.assertEqual(len(wizard.project.devices), before + 1)
                new_device = wizard.project.device_by_id("NEWDEV")
                self.assertIsNotNone(new_device)
                self.assertEqual(new_device.extraction_type, "native")
                self.assertEqual(new_device.stack_layers, ["M1", "MEMOX"])
                self.assertEqual(new_device.terminals, {"TE": "MEMOX", "BE": "M1"})
                # scaffolded, including the native-only extracted/ view
                # and the lef/ black-box-abstract view (ADR 0013)
                cells_dir = element_view.CELLS_DIR
                for view in ("layout", "lef", "symbol", "extracted", "spice", "veriloga", "verilog", "liberty", "tests"):
                    self.assertTrue((cells_dir / "NEWDEV" / view).is_dir(), f"missing {view}/")
                # _create() now opens step 3 (optional predefined-file
                # import, ADR 0013) instead of finishing immediately --
                # on_created (which selects the new element on the By
                # Element tab) only fires once that step completes.
                wiz._finish()
                root.update()
                self.assertEqual(element_tab.current_device_id, "NEWDEV")

    def test_stack_layer_listbox_is_populated_in_real_stack_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab._new_element()
                wiz = self._find_toplevel(root, new_element_wizard.NewElementWizard)
                wiz._choose_type("native")

                self.assertEqual(list(wiz.stack_listbox.get(0, tk.END)), ["M1", "MEMOX"])

    def test_stack_layer_selection_order_follows_stack_not_click_order(self):
        # Selecting MEMOX before M1 (as a real Ctrl+click user might) must
        # still produce stack_layers in real bottom-to-top stack order,
        # since curselection() always returns ascending listbox indices
        # and the listbox itself is populated via sorted_layers().
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab._new_element()
                wiz = self._find_toplevel(root, new_element_wizard.NewElementWizard)
                wiz._choose_type("native")
                wiz.device_id_var.set("ORDERDEV")
                wiz.stack_listbox.selection_set(1)  # MEMOX first
                wiz.stack_listbox.selection_set(0)  # then M1
                wiz.terminals_var.set("TE=MEMOX, BE=M1")
                wiz._create()
                root.update()

                new_device = wizard.project.device_by_id("ORDERDEV")
                self.assertEqual(new_device.stack_layers, ["M1", "MEMOX"])
                wiz._finish()
                root.update()

    def test_new_hierarchical_element_gets_no_extracted_view(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab._new_element()
                wiz = self._find_toplevel(root, new_element_wizard.NewElementWizard)
                wiz._choose_type("hierarchical")
                wiz.device_id_var.set("NEWHIER")
                wiz.composed_of_var.set("MEM")
                wiz._create()
                root.update()

                new_device = wizard.project.device_by_id("NEWHIER")
                self.assertEqual(new_device.composed_of, ["MEM"])
                cells_dir = element_view.CELLS_DIR
                self.assertFalse((cells_dir / "NEWHIER" / "extracted").exists())
                self.assertTrue((cells_dir / "NEWHIER" / "spice").is_dir())
                self.assertTrue((cells_dir / "NEWHIER" / "lef").is_dir())
                wiz._finish()
                root.update()

    def test_step3_bulk_import_links_a_real_predefined_lef_file(self):
        """ADR 0013's "predefined cell" case: bring in an already-existing
        LEF black-box abstract as part of element creation, not as a
        separate later action."""

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with _isolated_wizard_app(tmp_path) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab._new_element()
                wiz = self._find_toplevel(root, new_element_wizard.NewElementWizard)
                wiz._choose_type("native")
                wiz.device_id_var.set("PREDEV")
                _select_layers(wiz.stack_listbox, ("M1", "MEMOX"))
                wiz.terminals_var.set("TE=MEMOX, BE=M1")
                wiz._create()
                root.update()

                external_lef = tmp_path / "external_predefined.lef"
                external_lef.write_text("VERSION 5.7 ;\nMACRO predev\n  CLASS BLOCK ;\nEND predev\nEND LIBRARY\n")
                dest = element_view.CELLS_DIR / "PREDEV" / "lef" / "predev.lef"

                with mock.patch("tkinter.filedialog.askopenfilename", return_value=str(external_lef)):
                    wiz._import_one(dest, "lef", (("LEF", "*.lef"),))

                self.assertEqual(dest.read_text(), "VERSION 5.7 ;\nMACRO predev\n  CLASS BLOCK ;\nEND predev\nEND LIBRARY\n")
                self.assertIn("linked", wiz._import_status_vars["lef"].get())

                wiz._finish()
                root.update()
                self.assertEqual(element_tab.current_device_id, "PREDEV")

    def test_duplicate_device_id_is_rejected_without_creating_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                before = len(wizard.project.devices)
                element_tab._new_element()
                wiz = self._find_toplevel(root, new_element_wizard.NewElementWizard)
                # Rejection (unlike success) never calls self.destroy()
                # internally, so this dialog's modal grab_set() would
                # otherwise survive a failed assertion below and hang
                # the *next* test's Tk setup -- addCleanup guarantees
                # this runs regardless of the assertion outcome (this
                # exact failure mode is what caught it: an earlier,
                # differently-broken version of this test left the grab
                # dangling and hung the whole suite). By the time this
                # runs, _isolated_wizard_app's own `finally: root.destroy()`
                # has usually already torn down the whole interpreter (its
                # `with` block exits before addCleanup callables run), which
                # makes winfo_exists() itself raise TclError rather than
                # return False -- swallow that, it just means there's
                # nothing left to clean up.
                def _destroy_if_still_open():
                    try:
                        if wiz.winfo_exists():
                            wiz.destroy()
                    except tk.TclError:
                        pass
                self.addCleanup(_destroy_if_still_open)

                wiz._choose_type("native")
                wiz.device_id_var.set("MEM")  # already exists in _sample_project
                wiz._create()
                root.update()

                self.assertEqual(len(wizard.project.devices), before)
                self.assertIn("already exists", wiz.error_var.get())

    @staticmethod
    def _find_toplevel(root, cls):
        # A Toplevel's Tcl pathname nests under whatever widget it was
        # constructed with as `master` (here, the By Element tab's own
        # frame) -- it is a real top-level *window*, but not necessarily
        # a direct widget *child* of `root` -- so this must search
        # recursively, not just root.winfo_children().
        stack = list(root.winfo_children())
        while stack:
            widget = stack.pop()
            if isinstance(widget, cls):
                return widget
            stack.extend(widget.winfo_children())
        raise AssertionError(f"no open {cls.__name__} found")


class RemoveElementIntegrationTests(unittest.TestCase):
    def test_declining_both_prompts_removes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab.current_device_id = "MEM"
                before = len(wizard.project.devices)
                with mock.patch("tkinter.messagebox.askyesno", return_value=False):
                    element_tab._remove_element()
                self.assertEqual(len(wizard.project.devices), before)

    def test_confirming_removal_but_declining_directory_delete_keeps_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                cells_dir = element_view.CELLS_DIR
                (cells_dir / "MEM" / "spice").mkdir(parents=True)
                element_tab.current_device_id = "MEM"

                with mock.patch("tkinter.messagebox.askyesno", side_effect=[True, False]):
                    element_tab._remove_element()

                self.assertIsNone(wizard.project.device_by_id("MEM"))
                self.assertTrue((cells_dir / "MEM").exists())

    def test_confirming_both_prompts_deletes_the_directory_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                cells_dir = element_view.CELLS_DIR
                (cells_dir / "MEM" / "spice").mkdir(parents=True)
                element_tab.current_device_id = "MEM"

                with mock.patch("tkinter.messagebox.askyesno", side_effect=[True, True]):
                    element_tab._remove_element()

                self.assertIsNone(wizard.project.device_by_id("MEM"))
                self.assertFalse((cells_dir / "MEM").exists())


class FreestandingViewCardTests(unittest.TestCase):
    """spice/veriloga/verilog/liberty/tests have no dedicated tab -- the
    By Element tab's own cards are their only wizard-side editing/linking
    surface. Exercise the Edit/Load-from-file plumbing those cards wire
    up (gui/file_view_dialog.py), not the dialog widgets themselves."""

    def test_load_from_file_copies_into_the_correct_view_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with _isolated_wizard_app(tmp_path) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab.current_device_id = "MEM"

                external = tmp_path / "external.spice"
                external.write_text("* a real spice deck from elsewhere\n")
                dest = element_view.CELLS_DIR / "MEM" / "spice" / "mem.spice"

                with mock.patch("tkinter.filedialog.askopenfilename", return_value=str(external)):
                    element_tab._load_into(dest)

                self.assertEqual(dest.read_text(), "* a real spice deck from elsewhere\n")

    def test_load_from_file_declines_overwrite_when_user_says_no(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with _isolated_wizard_app(tmp_path) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab.current_device_id = "MEM"

                dest = element_view.CELLS_DIR / "MEM" / "spice" / "mem.spice"
                dest.parent.mkdir(parents=True)
                dest.write_text("* original content, must survive\n")

                external = tmp_path / "external.spice"
                external.write_text("* should not land here\n")

                with mock.patch("tkinter.filedialog.askopenfilename", return_value=str(external)), \
                     mock.patch("tkinter.messagebox.askyesno", return_value=False):
                    element_tab._load_into(dest)

                self.assertEqual(dest.read_text(), "* original content, must survive\n")

    def test_test_file_load_keeps_its_own_filename_rather_than_device_dot_ext(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with _isolated_wizard_app(tmp_path) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab.current_device_id = "MEM"
                tests_dir = element_view.CELLS_DIR / "MEM" / "tests"

                external = tmp_path / "test_mem_custom.spice"
                external.write_text("* custom test\n")

                with mock.patch("tkinter.filedialog.askopenfilename", return_value=str(external)):
                    element_tab._load_test_file(tests_dir)

                # kept its own basename, not renamed to mem.spice
                self.assertTrue((tests_dir / "test_mem_custom.spice").exists())
                self.assertEqual(
                    (tests_dir / "test_mem_custom.spice").read_text(), "* custom test\n"
                )

    def test_rebuild_detail_shows_a_card_for_every_freestanding_view(self):
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                element_tab = wizard.views["By Element"]
                element_tab.current_device_id = "MEM"
                element_tab._rebuild_detail()
                root.update()
                titles = {
                    child["text"] for child in element_tab.detail.winfo_children()
                    if isinstance(child, ttk.LabelFrame)
                }
                for expected in ("Layout view", "LEF (black-box abstract) view", "Symbol view",
                                 "Spice view", "Veriloga view", "Verilog view", "Liberty view", "Tests"):
                    self.assertIn(expected, titles)


if __name__ == "__main__":
    unittest.main()
