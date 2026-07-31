# How compact models connect to layout

The repository intentionally separates **geometry**, **extraction**, **model
identity**, and **parameter values** into four distinct steps -- see
[ADR 0003](ADR/0003-device-recognition-rules.md) and
[ADR 0004](ADR/0004-compact-model-parameter-linkage.md) for why each step is
kept separate rather than folded into the others.

## Connection path

1. Layout creates geometric overlap using a device's registered layer stack
   (e.g. `M1` + `MEMOX` + `M2` for `MEM`; see the wizard's Devices tab and
   `rules_db/devices.yaml`).
2. LVS/extraction recognizes that overlap as a device instance, via that
   device's real, hand-authored `extracted` view
   (`cells/<device>/extracted/<device>.tcl`).
3. `rules_db/device_models.yaml` (the wizard's Device Models tab) binds the
   device to a named compact model -- a plain name selector, independent of
   the device's physical layer stack.
4. That model's **definition** (`models/<model>.spice`/`.va`, corner-independent
   equations) plus whichever **parameter card** (`models/<corner>/<model>.
   spice`/`.va`, `tt`/`ff`/`ss`/`mc` -- values only, no equations) the
   simulation selects together supply the actual behavior. Monte Carlo
   (`mc`) is just a card that expresses variability as a jittered *value*
   (`agauss()`), not a different equation.

A device's schematic `symbol` view (`cells/<device>/symbol/<device>.sym`,
editable via the wizard's Symbol tab) is separate from all of this -- it is
the schematic-capture representation (pins, body), not part of the
model-binding chain.

## What is placeholder today

- Device recognition is described but not production-validated.
- Compact-model equations are scaffolds only.
- Parameter values are intentionally synthetic.
- Parasitic values are intentionally blank where real data is needed.

## Where real models go

- `models/<name>.spice`, `models/<name>.va` -- the model **definition**
  (equations), for a SPICE-compatible or Verilog-A compact model
  respectively.
- `models/<corner>/<name>.spice`, `models/<corner>/<name>.va`
  (`tt`/`ff`/`ss`/`mc`) -- that model's per-corner **parameter cards**
  (values only).

Those files are the exact insertion points for future calibrated models;
edit them directly or via the wizard's Models and Parameter Cards tabs.
