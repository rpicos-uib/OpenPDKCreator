"""Tests for scripts/eda_tools.py: the standalone FOSS EDA toolchain
checker/installer -- see docs/ADR/0007-foss-eda-toolchain.md.

eda_tools.py is a sibling of the pdk_wizard package (not inside it),
importable as a top-level module because `scripts/` is already on
sys.path for anything run the way this suite is (`-t scripts`; see
tests/__init__.py and tests/README.md).

No test here ever lets a real install command run: every subprocess
call is mocked, and the one test that exercises `cmd_install(..., run=True)`
does so against a synthetic tool, never a real registry entry.
"""

from __future__ import annotations

import io
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest import mock

import eda_tools


class RegistrySanityTests(unittest.TestCase):
    def test_ids_are_unique(self):
        ids = [tool.id for tool in eda_tools.TOOL_REGISTRY]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_tool_has_a_non_empty_check_command(self):
        for tool in eda_tools.TOOL_REGISTRY:
            with self.subTest(tool=tool.id):
                self.assertTrue(tool.check_commands)

    def test_every_tool_has_purpose_and_view(self):
        for tool in eda_tools.TOOL_REGISTRY:
            with self.subTest(tool=tool.id):
                self.assertTrue(tool.purpose)
                self.assertTrue(tool.view)

    def test_at_least_one_required_and_one_optional_tool(self):
        required = [t for t in eda_tools.TOOL_REGISTRY if t.required]
        optional = [t for t in eda_tools.TOOL_REGISTRY if not t.required]
        self.assertTrue(required)
        self.assertTrue(optional)

    def test_core_analog_and_digital_round_trip_tools_are_required(self):
        # Locks in the ADR 0007 decision that the minimal round trip in
        # all three domains (analog, digital, mixed-signal) is covered
        # by the "required" set, not left entirely optional.
        required_ids = {t.id for t in eda_tools.TOOL_REGISTRY if t.required}
        for expected in ("xschem", "ngspice", "magic", "klayout", "netgen", "yosys", "openroad", "iverilog"):
            with self.subTest(tool=expected):
                self.assertIn(expected, required_ids)

    def test_a_user_local_install_command_never_needs_sudo(self):
        for tool in eda_tools.TOOL_REGISTRY:
            if tool.install.user_local:
                with self.subTest(tool=tool.id):
                    self.assertNotIn("sudo", tool.install.user_local)

    def test_package_manager_commands_are_only_for_known_managers(self):
        known = {"debian", "fedora", "arch", "macos"}
        for tool in eda_tools.TOOL_REGISTRY:
            with self.subTest(tool=tool.id):
                self.assertTrue(set(tool.install.package_manager.keys()) <= known)


class CheckToolTests(unittest.TestCase):
    def test_tool_not_on_path_is_reported_missing(self):
        tool = eda_tools.TOOL_REGISTRY[0]
        with mock.patch.object(eda_tools.shutil, "which", return_value=None):
            status = eda_tools.check_tool(tool)
        self.assertFalse(status.found)
        self.assertIsNone(status.path)
        self.assertIsNone(status.version)

    def test_tool_on_path_with_version_output_is_reported_found(self):
        tool = eda_tools.TOOL_REGISTRY[0]
        with mock.patch.object(eda_tools.shutil, "which", return_value="/usr/bin/thetool"), \
             mock.patch.object(eda_tools, "_try_run", return_value="TheTool version 1.2.3"):
            status = eda_tools.check_tool(tool)
        self.assertTrue(status.found)
        self.assertEqual(status.path, "/usr/bin/thetool")
        self.assertEqual(status.version, "TheTool version 1.2.3")

    def test_tool_on_path_but_no_version_flag_works_is_found_with_unknown_version(self):
        tool = eda_tools.TOOL_REGISTRY[0]
        with mock.patch.object(eda_tools.shutil, "which", return_value="/usr/bin/thetool"), \
             mock.patch.object(eda_tools, "_try_run", return_value=None):
            status = eda_tools.check_tool(tool)
        self.assertTrue(status.found)
        self.assertIsNone(status.version)

    def test_check_all_returns_one_status_per_registry_entry(self):
        with mock.patch.object(eda_tools.shutil, "which", return_value=None):
            statuses = eda_tools.check_all()
        self.assertEqual(len(statuses), len(eda_tools.TOOL_REGISTRY))


class TryRunTests(unittest.TestCase):
    def test_missing_binary_returns_none_not_an_exception(self):
        result = eda_tools._try_run(("/definitely/not/a/real/binary", "--version"))
        self.assertIsNone(result)

    def test_timeout_returns_none(self):
        with mock.patch.object(
            eda_tools.subprocess, "run", side_effect=subprocess.TimeoutExpired(cmd="x", timeout=1)
        ):
            result = eda_tools._try_run(("whatever",))
        self.assertIsNone(result)


class PackageManagerDetectionTests(unittest.TestCase):
    def test_prefers_first_manager_found_on_path(self):
        def fake_which(name):
            return "/usr/bin/apt-get" if name == "apt-get" else None

        with mock.patch.object(eda_tools.shutil, "which", side_effect=fake_which):
            self.assertEqual(eda_tools.detect_package_manager(), "debian")

    def test_none_found_yields_unknown(self):
        with mock.patch.object(eda_tools.shutil, "which", return_value=None):
            self.assertEqual(eda_tools.detect_package_manager(), "unknown")

    def test_install_command_for_falls_back_to_none_when_unrecorded(self):
        tool = eda_tools._TOOL_BY_ID["magic"]  # source-build only, no package_manager entries
        self.assertIsNone(eda_tools.install_command_for(tool, "debian"))

    def test_install_command_for_returns_recorded_command(self):
        tool = eda_tools._TOOL_BY_ID["ngspice"]
        self.assertEqual(eda_tools.install_command_for(tool, "debian"), "sudo apt install ngspice")


class LaunchResolutionTests(unittest.TestCase):
    """resolve_launch() -- pure logic, no subprocess involved -- for the
    handful of tools this repository has real, verified per-tool setup
    for (Magic, KLayout), plus the bare-binary fallback everything else
    gets."""

    def test_bare_binary_fallback_for_a_tool_with_no_launch_guidance(self):
        netgen = next(t for t in eda_tools.TOOL_REGISTRY if t.id == "netgen")
        self.assertIsNone(netgen.launch)
        argv, cwd = eda_tools.resolve_launch(netgen, "/usr/bin/netgen")
        self.assertEqual(argv, ["/usr/bin/netgen"])
        self.assertEqual(cwd, eda_tools.REPO_ROOT)

    def test_magic_launch_writes_a_real_tech_load_startup_script(self):
        magic = next(t for t in eda_tools.TOOL_REGISTRY if t.id == "magic")
        argv, cwd = eda_tools.resolve_launch(magic, "/usr/bin/magic")
        self.assertEqual(argv[0], "/usr/bin/magic")
        self.assertEqual(cwd, eda_tools.REPO_ROOT)
        script_path = argv[1]
        self.assertTrue(script_path.endswith(".tcl"))
        content = open(script_path, encoding="utf-8").read()
        # Real, verified invocation (every examples/*/run.sh, ADR 0008) --
        # not `tech load openmempdk` by bare name.
        self.assertIn(
            f"tech load {eda_tools.REPO_ROOT}/libs.tech/openmempdk/magic/openmempdk.tech -override",
            content,
        )

    def test_klayout_launch_passes_the_real_layer_properties_flag(self):
        klayout = next(t for t in eda_tools.TOOL_REGISTRY if t.id == "klayout")
        argv, cwd = eda_tools.resolve_launch(klayout, "/usr/bin/klayout")
        self.assertEqual(
            argv,
            [
                "/usr/bin/klayout", "-l",
                f"{eda_tools.REPO_ROOT}/libs.tech/openmempdk/klayout/openmempdk.lyp",
            ],
        )
        self.assertEqual(cwd, eda_tools.REPO_ROOT)

    def test_xschem_launch_has_no_startup_script(self):
        xschem = next(t for t in eda_tools.TOOL_REGISTRY if t.id == "xschem")
        argv, cwd = eda_tools.resolve_launch(xschem, "/usr/bin/xschem")
        self.assertEqual(argv, ["/usr/bin/xschem"])
        self.assertEqual(cwd, eda_tools.REPO_ROOT)


class CliTests(unittest.TestCase):
    def test_list_command_exits_zero_and_mentions_every_tool(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = eda_tools.main(["list"])
        self.assertEqual(code, 0)
        output = buf.getvalue()
        for tool in eda_tools.TOOL_REGISTRY:
            with self.subTest(tool=tool.id):
                self.assertIn(tool.id, output)

    def test_check_command_exits_nonzero_when_a_required_tool_is_missing(self):
        with mock.patch.object(eda_tools.shutil, "which", return_value=None):
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = eda_tools.main(["check"])
        self.assertEqual(code, 1)
        self.assertIn("required tool(s) missing", buf.getvalue())

    def test_check_command_exits_zero_when_everything_found(self):
        with mock.patch.object(eda_tools.shutil, "which", return_value="/usr/bin/fake"), \
             mock.patch.object(eda_tools, "_try_run", return_value="v1"):
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = eda_tools.main(["check"])
        self.assertEqual(code, 0)

    def test_install_unknown_tool_id_exits_with_error(self):
        buf = io.StringIO()
        with redirect_stdout(buf), mock.patch("sys.stderr", new=io.StringIO()):
            code = eda_tools.main(["install", "not-a-real-tool"])
        self.assertEqual(code, 2)

    def test_install_without_run_never_calls_subprocess(self):
        with mock.patch.object(eda_tools.subprocess, "run") as run_mock, \
             mock.patch.object(eda_tools.subprocess, "Popen") as popen_mock:
            buf = io.StringIO()
            with redirect_stdout(buf):
                eda_tools.main(["install", "openlane"])
        run_mock.assert_not_called()
        popen_mock.assert_not_called()

    def test_run_flag_refused_for_a_tool_with_no_user_local_command(self):
        # magic only has build-from-source notes -- --run must refuse,
        # never fall back to running something privileged unattended.
        with mock.patch.object(eda_tools.subprocess, "run") as run_mock:
            buf = io.StringIO()
            with redirect_stdout(buf), mock.patch("sys.stderr", new=io.StringIO()):
                code = eda_tools.main(["install", "magic", "--run"])
        self.assertEqual(code, 3)
        run_mock.assert_not_called()

    def test_run_flag_executes_only_the_recorded_user_local_command(self):
        synthetic = eda_tools.Tool(
            id="synthetic-tool", name="Synthetic", category="test", purpose="p", view="v",
            required=False, check_commands=("synthetic-tool",), version_flags=(),
            install=eda_tools.InstallGuidance(user_local="echo synthetic-install-ran"),
        )
        with mock.patch.object(eda_tools, "_TOOL_BY_ID", {"synthetic-tool": synthetic}), \
             mock.patch.object(eda_tools.subprocess, "run", return_value=mock.Mock(returncode=0)) as run_mock:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = eda_tools.main(["install", "synthetic-tool", "--run"])
        self.assertEqual(code, 0)
        run_mock.assert_called_once_with("echo synthetic-install-ran", shell=True)


if __name__ == "__main__":
    unittest.main()
