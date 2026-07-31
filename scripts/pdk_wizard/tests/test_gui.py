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
from unittest import mock

from .. import exporters, project_io
from ..gui import app as app_module
from ..gui import element_view, extracted_view, models_view, parameter_cards_view, symbol_view, tools_view
from ..models import Device, DeviceModel, DesignRule, Layer, Project

_EXPECTED_TABS = [
    "Overview", "By Element", "Layers", "Design Rules", "Extraction Rules",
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
         mock.patch.object(element_view, "MODELS_DIR", models_dir), \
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
                save_mock.assert_called_once_with(wizard.project)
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
        with tempfile.TemporaryDirectory() as tmp:
            with _isolated_wizard_app(Path(tmp)) as (wizard, root):
                tools_tab = wizard.views["Toolchain"]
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


if __name__ == "__main__":
    unittest.main()
