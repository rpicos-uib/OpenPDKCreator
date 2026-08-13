"""Toolchain tab: check (and, for a safe few, install) the FOSS EDA
toolchain this PDK is designed against -- schematic capture, analog
simulation, layout, DRC, LVS, digital synthesis/PnR/timing, and
digital simulation. See docs/ADR/0007-foss-eda-toolchain.md and
docs/eda-toolchain.md.

This tab is a thin presentation layer only: every bit of detection and
install-guidance logic lives in the standalone, dependency-free
``eda_tools`` module (``scripts/eda_tools.py``, a sibling of this
package, usable on its own from a terminal or a future CI job with no
GUI involved) -- the same "logic lives outside gui/, the tab just
presents it" shape every other tab follows. This tab never invents its
own detection command or install command; it only calls into
``eda_tools``.

Installing is opt-in and never silently privileged: a command that
needs a system package manager is only ever shown (with a "Copy
command" button); "Install now" only appears for a tool with a
non-privileged ``user_local`` command, and even then requires an
explicit confirmation dialog naming the exact command before anything
runs, with real output streamed into a log pane -- never in the
background unannounced.

"Launch..." starts an already-found tool as a real, detached process
(never a shell, never blocking the wizard), after an explicit
confirmation dialog naming the exact command -- the same "show it, then
confirm it, then run it" shape as Install. For the few tools this
repository has a real, verified per-tool setup for (Magic's technology
file, KLayout's layer-properties file -- ``eda_tools.LaunchGuidance``),
it opens already pointed at this PDK's own real files instead of a bare,
unconfigured instance; every other found tool still launches, just
without anything PDK-specific pre-configured.

"Package as open_pdks..." packages ``cells/<device>/<view>/*`` and
``models/*`` into the real, open_pdks-format ``libs.ref/openmempdk_pr/``
tree, via the standalone ``export_open_pdks`` module (a sibling of
``eda_tools``, same "logic lives outside gui/" shape --
docs/ADR/0014-open-pdks-format-packaging.md). Unlike Install/Launch,
this involves no external tool or process -- it is called in-process,
the same way ``exporters.export_all()`` already is for ``File > Save``,
after the same explicit confirmation dialog naming exactly what it will
do.

"Import PDK..." opens ``gui/import_pdk_dialog.py``, a small form
collecting the real inputs ``scripts/import_open_pdks.py`` needs (an
external open_pdks-format PDK root, a project name, an optional
``libs.ref`` family) and calling it in-process, the same footing as
Package -- see docs/ADR/0017-multi-project-support-and-open-pdks-
import.md.
"""

from __future__ import annotations

import queue
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import eda_tools
import export_open_pdks

from .import_pdk_dialog import ImportPdkDialog


class ToolsView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.statuses: list[eda_tools.ToolStatus] = []
        self._status_by_iid: dict[str, eda_tools.ToolStatus] = {}
        self.current_status: eda_tools.ToolStatus | None = None
        self._install_queue: queue.Queue | None = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_toolbar()
        self._build_table()
        self._build_detail_pane()
        self.refresh()

    # -- toolbar ---------------------------------------------------

    def _build_toolbar(self):
        toolbar = ttk.Frame(self)
        toolbar.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        ttk.Label(toolbar, text="Toolchain", font=("TkDefaultFont", 11, "bold")).pack(side="left")
        self.summary_var = tk.StringVar()
        ttk.Label(toolbar, textvariable=self.summary_var).pack(side="left", padx=(12, 0))
        ttk.Button(toolbar, text="Re-check all", command=self.refresh).pack(side="right")

        # Not tool-detection-dependent (unlike Check/Install/Launch above),
        # so it lives in the toolbar rather than the per-tool detail pane --
        # a repo-wide action, the same footing as "Re-check all".
        self.clean_stale_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            toolbar, text="Also remove stale files", variable=self.clean_stale_var,
        ).pack(side="right", padx=(0, 12))
        ttk.Button(
            toolbar, text="Package as open_pdks...", command=self._confirm_and_package,
        ).pack(side="right", padx=(0, 6))
        ttk.Button(
            toolbar, text="Import PDK...", command=self._open_import_dialog,
        ).pack(side="right", padx=(0, 6))

    # -- table ---------------------------------------------------

    def _build_table(self):
        frame = ttk.Frame(self)
        frame.grid(row=1, column=0, sticky="nsew", padx=8, pady=4)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        columns = ("category", "required", "status", "version", "path")
        self.tree = ttk.Treeview(frame, columns=columns, show="tree headings", selectmode="browse", height=10)
        self.tree.heading("#0", text="Tool")
        self.tree.heading("category", text="Category")
        self.tree.heading("required", text="Required?")
        self.tree.heading("status", text="Status")
        self.tree.heading("version", text="Version")
        self.tree.heading("path", text="Path")
        self.tree.column("#0", width=110)
        self.tree.column("category", width=90)
        self.tree.column("required", width=80, anchor="center")
        self.tree.column("status", width=90)
        self.tree.column("version", width=140)
        self.tree.column("path", width=220)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=0, column=1, sticky="ns")

        self.tree.tag_configure("missing_required", foreground="#a83232")
        self.tree.tag_configure("found", foreground="#2f7d32")

    # -- detail pane ---------------------------------------------------

    def _build_detail_pane(self):
        outer = ttk.Frame(self)
        outer.grid(row=2, column=0, sticky="nsew", padx=8, pady=(4, 8))
        outer.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        detail = ttk.LabelFrame(outer, text="Selected tool")
        detail.grid(row=0, column=0, sticky="nsew")
        detail.columnconfigure(0, weight=1)
        outer.rowconfigure(0, weight=1)

        # Tall enough for install guidance plus the new Launch section
        # below it without needing a scrollbar for the common case.
        self.detail_text = tk.Text(detail, height=11, wrap="word", state="disabled", font=("TkDefaultFont", 9))
        self.detail_text.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))

        button_row = ttk.Frame(detail)
        button_row.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        self.copy_button = ttk.Button(button_row, text="Copy install command", command=self._copy_command, state="disabled")
        self.copy_button.pack(side="left")
        self.install_button = ttk.Button(button_row, text="Install now...", command=self._confirm_and_install, state="disabled")
        self.install_button.pack(side="left", padx=(6, 0))
        self.launch_button = ttk.Button(button_row, text="Launch...", command=self._confirm_and_launch, state="disabled")
        self.launch_button.pack(side="left", padx=(6, 0))

        log_frame = ttk.LabelFrame(outer, text="Install output")
        log_frame.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        outer.rowconfigure(1, weight=1)
        self.install_log = tk.Text(log_frame, height=6, wrap="none", state="normal", font=("Courier", 9))
        self.install_log.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.install_log.yview)
        self.install_log.configure(yscrollcommand=log_scroll.set)
        log_scroll.grid(row=0, column=1, sticky="ns")

    # -- data ---------------------------------------------------

    def refresh(self):
        self.summary_var.set("Checking...")
        self.update_idletasks()
        self.statuses = eda_tools.check_all()
        self._status_by_iid = {}

        selected_id = self.current_status.tool.id if self.current_status else None
        self.tree.delete(*self.tree.get_children())
        for status in self.statuses:
            iid = status.tool.id
            self._status_by_iid[iid] = status
            tag = "found" if status.found else ("missing_required" if status.tool.required else "")
            self.tree.insert(
                "", "end", iid=iid, text=status.tool.name,
                values=(
                    status.tool.category,
                    "required" if status.tool.required else "optional",
                    "found" if status.found else "MISSING",
                    status.version or ("unknown" if status.found else "-"),
                    status.path or "-",
                ),
                tags=(tag,) if tag else (),
            )

        missing_required = [s for s in self.statuses if s.tool.required and not s.found]
        total_required = sum(1 for s in self.statuses if s.tool.required)
        found_required = total_required - len(missing_required)
        self.summary_var.set(f"{found_required}/{total_required} required tools found")

        if selected_id and selected_id in self._status_by_iid:
            self.tree.selection_set(selected_id)
            self._load_detail(self._status_by_iid[selected_id])
        else:
            self._load_detail(None)

    def select_tool(self, tool_id: str) -> bool:
        if tool_id not in self._status_by_iid:
            return False
        self.tree.selection_set(tool_id)
        self.tree.see(tool_id)
        self._load_detail(self._status_by_iid[tool_id])
        return True

    def _on_select(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            self._load_detail(None)
            return
        self._load_detail(self._status_by_iid.get(selection[0]))

    # -- detail pane content ---------------------------------------------------

    def _load_detail(self, status: eda_tools.ToolStatus | None):
        self.current_status = status
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", tk.END)

        if status is None:
            self.detail_text.insert("1.0", "(no tool selected)")
            self.detail_text.configure(state="disabled")
            self.copy_button["state"] = "disabled"
            self.install_button["state"] = "disabled"
            self.launch_button["state"] = "disabled"
            return

        tool = status.tool
        guidance = tool.install
        lines = [f"{tool.name} -- {tool.purpose}", f"Serves: {tool.view}"]
        if status.found:
            lines.append(f"Found at {status.path} (version: {status.version or 'unknown'})")
        else:
            lines.append("Not found on PATH.")
        if guidance.docs_url:
            lines.append(f"Docs: {guidance.docs_url}")

        package_manager = eda_tools.detect_package_manager()
        packaged = guidance.package_manager.get(package_manager)
        if packaged:
            lines.append(f"\nInstall ({package_manager}, run yourself -- needs privileges):\n  {packaged}")
        if guidance.user_local:
            lines.append(f"\nInstall (non-privileged, this wizard can run it):\n  {guidance.user_local}")
        if guidance.notes:
            lines.append(f"\nNotes:\n  {guidance.notes}")

        if status.found:
            launch_argv, launch_cwd = eda_tools.resolve_launch(tool, status.path)
            if tool.launch is not None:
                lines.append(
                    f"\nLaunch (pre-configured for this PDK):\n  {' '.join(launch_argv)}\n"
                    f"  cwd: {launch_cwd}\n  {tool.launch.note}"
                )
            else:
                lines.append(
                    f"\nLaunch (no PDK-specific setup recorded for this tool):\n  {' '.join(launch_argv)}"
                )

        self.detail_text.insert("1.0", "\n".join(lines))
        self.detail_text.configure(state="disabled")

        command = packaged or guidance.user_local
        self.copy_button["state"] = "normal" if command else "disabled"
        self.install_button["state"] = "normal" if (guidance.user_local and not status.found) else "disabled"
        self.launch_button["state"] = "normal" if status.found else "disabled"

    def _current_command(self) -> str | None:
        if self.current_status is None:
            return None
        guidance = self.current_status.tool.install
        package_manager = eda_tools.detect_package_manager()
        return guidance.package_manager.get(package_manager) or guidance.user_local

    def _copy_command(self):
        command = self._current_command()
        if not command:
            return
        self.clipboard_clear()
        self.clipboard_append(command)

    # -- launch (an already-found tool, as a real detached process) --------

    def _confirm_and_launch(self):
        status = self.current_status
        if status is None or not status.found:
            return
        tool = status.tool
        argv, cwd = eda_tools.resolve_launch(tool, status.path)

        detail_lines = [f"This will start:\n\n{' '.join(argv)}\n\ncwd: {cwd}"]
        if tool.launch is not None and tool.launch.note:
            detail_lines.append(f"\n{tool.launch.note}")
        detail_lines.append("\n\nProceed?")

        if not messagebox.askyesno("Launch tool?", "".join(detail_lines)):
            return
        try:
            # A real, detached process -- never a shell, never blocking
            # the wizard's own event loop (unlike _install_worker's
            # streamed, waited-on subprocess, this one is meant to keep
            # running as an independent GUI application).
            subprocess.Popen(argv, cwd=cwd)
        except OSError as exc:
            messagebox.showerror("Launch failed", str(exc))

    # -- package as open_pdks (in-process, no external tool involved) ------

    def _confirm_and_package(self):
        clean = self.clean_stale_var.get()
        detail = (
            "This will copy every real view under cells/<device>/<view>/* and "
            "every compact model under models/ into libs.ref/openmempdk_pr/, "
            "under the real open_pdks naming convention -- regenerating any "
            "packaged files already there (never hand-edited content is "
            "lost: libs.ref/openmempdk_pr/ is entirely generated)."
        )
        if clean:
            detail += (
                "\n\nAlso removing any packaged file whose real source no "
                "longer exists under cells/ or models/."
            )
        detail += "\n\nProceed?"

        if not messagebox.askyesno("Package as open_pdks?", detail):
            return
        try:
            written = export_open_pdks.export_all()
            removed = export_open_pdks.clean_stale() if clean else []
        except Exception as exc:  # noqa: BLE001 -- surface any real failure to the user, don't swallow it
            messagebox.showerror("Packaging failed", str(exc))
            return

        message = f"Packaged {len(written)} file(s) into libs.ref/openmempdk_pr/"
        if clean:
            message += f"; removed {len(removed)} stale file(s)"
        self.app.status.set(f"{message} at {time.strftime('%H:%M:%S')}")

    # -- import PDK (opens its own dialog; in-process, no external tool) ----

    def _open_import_dialog(self):
        ImportPdkDialog(self.winfo_toplevel())

    # -- install (only ever for a non-privileged user_local command) --------

    def _confirm_and_install(self):
        status = self.current_status
        if status is None or not status.tool.install.user_local:
            return
        command = status.tool.install.user_local
        if not messagebox.askyesno(
            "Run install command?",
            f"This will run the following command as your user (no elevated privileges):\n\n"
            f"{command}\n\nProceed?",
        ):
            return
        self.install_button["state"] = "disabled"
        self.install_log.delete("1.0", tk.END)
        self.install_log.insert(tk.END, f"$ {command}\n")
        self._install_queue = queue.Queue()
        thread = threading.Thread(target=self._install_worker, args=(command, self._install_queue), daemon=True)
        thread.start()
        self.after(100, self._poll_install_queue)

    @staticmethod
    def _install_worker(command: str, output_queue: queue.Queue):
        try:
            process = subprocess.Popen(
                command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
            )
            for line in process.stdout:
                output_queue.put(line)
            process.wait()
            output_queue.put(None)
            output_queue.put(process.returncode)
        except OSError as exc:
            output_queue.put(f"ERROR: {exc}\n")
            output_queue.put(None)
            output_queue.put(1)

    def _poll_install_queue(self):
        if self._install_queue is None:
            return
        try:
            while True:
                item = self._install_queue.get_nowait()
                if item is None:
                    returncode = self._install_queue.get_nowait()
                    self.install_log.insert(tk.END, f"\n[exit code {returncode}]\n")
                    self.install_log.see(tk.END)
                    self._install_queue = None
                    self.refresh()
                    return
                self.install_log.insert(tk.END, item)
                self.install_log.see(tk.END)
        except queue.Empty:
            pass
        self.after(100, self._poll_install_queue)
