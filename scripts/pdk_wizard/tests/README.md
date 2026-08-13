# PDK Wizard test suite

Automated tests for `scripts/pdk_wizard/`, replacing the "run the tool
and check `git diff`" ad hoc verification the wizard was built with
(see `docs/ADR/0002-rule-database-and-pdk-wizard.md`'s Future Work).

## Running it

From the repository root (`openmempdk/`), stdlib only, no install needed:

```
python3 -m unittest discover -s scripts/pdk_wizard/tests -t scripts -v
```

`pytest` also works if installed (`cd scripts && python3 -m pytest pdk_wizard/tests`),
but is not required — the wizard's own dependency promise (stdlib + PyYAML
only) extends to its tests.

## What each module covers

- `test_models.py` — the dataclasses' `is_placeholder()` logic and
  `Project`'s lookup helpers.
- `test_schema.py` — registry coherence: every `CheckTypeSpec` /
  `ParameterTypeSpec` / `DeviceExtractionTypeSpec`'s `renderer` key
  actually exists in the matching `gui/*_canvas.py` `RENDERERS` dict.
  This is the kind of gap that otherwise stays silent until someone
  picks that check type in the live GUI and hits a `KeyError`.
- `test_symbol_format.py` — xschem `.sym` parse/render round-tripping
  (using the real six primitives' file content as literals, so it can't
  be broken by someone hand-editing a symbol) and the side-based
  auto-layout math.
- `test_project_io.py` — `rules_db/` load/save round trip and
  `discover_model_names`, entirely against temp directories.
- `test_exporters.py` — the pure `Project -> str` content-generation
  functions directly, plus `export_all`'s file-writing behavior with
  every path constant monkeypatched into a temp directory.
- `test_completeness.py` — the Overview tab's placeholder scan, using
  `repo_scan_summaries`'s explicit `root` argument to scan a throwaway
  tree instead of the real repository.
- `test_element_scaffold.py` — the pure, GUI-free logic behind the By
  Element tab's New/Remove buttons: `scaffold_device_directories`
  creates exactly the right view directories (`extracted/` only for
  `native` devices), each with a README and nothing else — explicitly
  asserts no placeholder content file is fabricated — and re-running it
  on a partially-populated device only fills gaps, never touching
  existing content; `remove_device_directory` deletes a device's whole
  `cells/<device>/` tree.
- `test_file_view_dialog.py` — the generic edit/load-from-file helpers
  every freestanding view (spice/veriloga/verilog/liberty/tests — none
  of them wizard-managed) uses via its By Element card:
  `edit_file_dialog`'s Save/Close behavior (driven with
  `widget.after(...)`-scheduled interaction, the standard way to test a
  modal `wait_window` dialog without a real user) and
  `load_file_into`'s copy-with-overwrite-confirmation logic.
- `test_gui.py` — headless Tk integration tests: constructs the real
  `WizardApp` (Tk works with no display attached in this environment)
  with every view's hardcoded `REPO_ROOT`-derived write path
  monkeypatched into a temp directory. Specifically locks in three bugs
  that were caught by hand during development so they can't come back
  silently — see the module docstring. Also has a `ToolsViewSafetyTests`
  class that guards the Toolchain tab's confirm-before-installing wiring
  specifically (does the confirmation dialog actually gate the install,
  is the button disabled for a tool with no safe install command);
  `NewElementWizardIntegrationTests` and `RemoveElementIntegrationTests`
  drive the By Element tab's New/Remove buttons end to end through the
  real `NewElementWizard`, including the duplicate-device-id rejection
  and the two independent confirmation prompts Remove requires before
  it will delete a `cells/` directory; `FreestandingViewCardTests`
  covers the Edit/Load-from-file plumbing for the five views with no
  dedicated tab.
- `test_eda_tools.py` — the standalone `scripts/eda_tools.py` (not part
  of the `pdk_wizard` package, but imported the same way the wizard does
  since `scripts/` is on `sys.path` for this whole suite): registry
  sanity, tool detection with `subprocess`/`shutil.which` mocked, and the
  CLI's install-safety guarantees (a privileged or manual-only tool's
  `--run` always refuses; `--run` executes nothing but the one recorded
  `user_local` command; `install` without `--run` never calls
  `subprocess` at all).
- `test_import_pdk_dialog.py` — the Toolchain tab's "Import PDK..."
  form (`gui/import_pdk_dialog.py`, ADR 0017): validation (missing/
  nonexistent PDK root, empty name, the `"openmempdk"` default-project
  guard, each asserted to never reach `run_import`), the confirmation
  gate (declining never calls `run_import`), dry-run vs. real-run
  argument passing and summary rendering (including the real-run-only
  restart instruction), a `run_import` failure surfacing via
  `messagebox.showerror` without crashing, and the Browse button's
  root-fill/name-default behavior. `import_open_pdks.run_import` itself
  is mocked here — it's already covered end-to-end against real IHP
  data separately (see ADR 0017's own verification) — the same split
  `test_gui.py`'s Toolchain-tab tests use for `export_open_pdks.
  export_all`.

## Isolation discipline

**Nothing in this suite may write to the real repository.** Every test
that touches disk does so through an explicit temp-directory argument
(`project_io.load_project(dir)`, `discover_model_names(models_dir)`,
`repo_scan_summaries(root)`) or by monkeypatching the hardcoded path
constants in `exporters.py` and the `gui/*_view.py` modules that read
from/write to `cells/` and `models/`. If you add a test that exercises
a code path with a hardcoded `REPO_ROOT`-derived path, patch it the same
way — never let a test run `exporters.export_all` or a view's `_save()`
against the real paths.

## What's still not covered

- The remaining `gui/*_view.py` list/form panes (Layers, Extraction
  Rules, Devices, Extracted, Models, Parameter Cards, Docs, Overview)
  have no dedicated regression tests yet — `test_gui.py` only exercises
  the ones with a documented history of bugs, plus a construction/
  refresh smoke test that covers all of them shallowly. Worth adding
  targeted tests the same way if one of them grows a similar bug.
- No CI wiring yet (see `docs/ADR/0002-rule-database-and-pdk-wizard.md`'s
  Future Work: "an automated check that fails CI if a generated
  final-format file's content does not match what the current
  `rules_db/` would produce" is a natural next addition once CI exists
  for this repository at all).
