#!/usr/bin/env python3
"""Real screenshots + captured output for tutorial/walkthrough.tex's
multi-project / open_pdks-import section. Companion to
tutorial/generate_screenshots.py (same real, unmodified WizardApp, same
real xwd-capture technique) -- kept as its own script since it drives a
*second* wizard instance against a real, imported project
(`projects/<name>/`), not the scratch blank-project flow the main
script builds up.

Imports a real, small, local subset of IHP's own open-source SG13G2 PDK
(sparse-fetched separately -- see docs/ADR/0017's own verification for
which files) into a real, temporary `projects/<name>/` inside this
repository via the real `scripts/import_open_pdks.py`, takes real
screenshots of the real Wizard GUI opened against it via
`--project <name>`, then deletes the imported project again -- the
screenshots (real pixels) are what tutorial/ keeps; IHP's own real
source data is not redistributed inside this repository (Apache-2.0
licensed, fine to fetch/test against locally, no reason to commit it
here).

Run from the repository root, inside the container:
    DISPLAY=:1 python3 tutorial/generate_import_screenshots.py <path-to-real-ihp-subset>
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
import tkinter as tk
from pathlib import Path

REAL_REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REAL_REPO_ROOT / "scripts"))

import import_open_pdks  # noqa: E402
from pdk_wizard import project_paths  # noqa: E402
from pdk_wizard.gui import app as app_module  # noqa: E402

FIGURES_DIR = Path(__file__).resolve().parent / "figures"
MANIFEST_PATH = Path(__file__).resolve().parent / "figures_manifest.json"
CAPTURED_LOG_PATH = Path(__file__).resolve().parent / "sim" / "import_open_pdks_log.txt"

PROJECT_NAME = "ihp_sg13g2_demo"
FAMILY = "sg13g2_pr"
_START_COUNTER = 31  # figures/01-24 (main flow), 31 (packaging) already exist


def find_window_id(title_substr: str) -> str | None:
    out = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if f'"{title_substr}"' in line:
            return line.strip().split()[0]
    return None


def shot(window_title: str, slug: str, caption: str, manifest: list[dict], counter: list[int], pause: float = 0.4) -> Path:
    root.update_idletasks()
    root.update()
    time.sleep(pause)
    wid = find_window_id(window_title)
    if wid is None:
        raise RuntimeError(f"window titled {window_title!r} not found for shot {slug!r}")
    counter[0] += 1
    filename = f"{counter[0]:02d}_{slug}.png"
    out_path = FIGURES_DIR / filename
    xwd_path = Path("/tmp/_import_shot.xwd")
    subprocess.run(["xwd", "-id", wid, "-out", str(xwd_path)], check=True)
    subprocess.run(f"xwdtopnm < {xwd_path} | pnmtopng > {out_path}", shell=True, check=True)
    manifest.append({"file": filename, "caption": caption})
    print(f"  [{counter[0]:02d}] {filename}  <- {window_title!r}")
    return out_path


def main() -> None:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <path-to-real-ihp-subset>", file=sys.stderr)
        raise SystemExit(2)
    pdk_root = Path(sys.argv[1]).resolve()

    project_root = REAL_REPO_ROOT / "projects" / PROJECT_NAME
    if project_root.exists():
        shutil.rmtree(project_root)

    print("== Real import, captured for the walkthrough's own lstlisting ==")
    import io
    import contextlib

    captured = io.StringIO()
    with contextlib.redirect_stdout(captured):
        summary = import_open_pdks.run_import(pdk_root, PROJECT_NAME, FAMILY, dry_run=False)
        import_open_pdks.print_summary(PROJECT_NAME, summary, dry_run=False)
    log_text = captured.getvalue()
    print(log_text)
    CAPTURED_LOG_PATH.parent.mkdir(exist_ok=True)
    CAPTURED_LOG_PATH.write_text(log_text, encoding="utf-8")

    global root
    root = tk.Tk()
    app = app_module.WizardApp(root, project_name=PROJECT_NAME)
    root.geometry("1150x900+20+20")
    root.update()

    manifest: list[dict] = []
    counter = [_START_COUNTER]

    print("== Screenshot: Layers tab, real imported layers ==")
    app.show_tab("Layers")
    app.views["Layers"].refresh()
    shot(
        app_module.WINDOW_TITLE + f" -- {PROJECT_NAME}", "import_layers_tab",
        "The Layers tab after a real import from IHP's own SG13G2 PDK -- "
        "\\texttt{" + PROJECT_NAME.replace("_", "\\_") + "} in the window "
        "title confirms a non-default project is open.",
        manifest, counter,
    )

    print("== Screenshot: Overview tab, real completeness scan of the imported project ==")
    app.show_tab("Overview")
    app.views["Overview"].refresh()
    shot(
        app_module.WINDOW_TITLE + f" -- {PROJECT_NAME}", "import_overview_tab",
        "The Overview tab's real completeness scan, now covering "
        "\\texttt{projects/" + PROJECT_NAME.replace("_", "\\_") + "/} instead of "
        "\\texttt{openmempdk}'s own tree.",
        manifest, counter,
    )

    root.destroy()
    shutil.rmtree(project_root)
    print(f"Removed {project_root} (real IHP source data is not kept in this repository).")

    existing = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.exists() else []
    existing = [e for e in existing if e["file"] not in {m["file"] for m in manifest}]
    MANIFEST_PATH.write_text(json.dumps(existing + manifest, indent=2), encoding="utf-8")
    print(f"\nDone: {len(manifest)} screenshot(s) written to {FIGURES_DIR}, log at {CAPTURED_LOG_PATH}")


if __name__ == "__main__":
    main()
