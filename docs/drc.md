# How DRC works

`openmempdk` uses a KLayout DRC deck placeholder in `drc/rules.drc`.

## Current intent

The deck demonstrates the categories of checks that a real memristive PDK must implement:

- width control on conductors and active regions,
- spacing control between unrelated shapes,
- overlap control for device formation,
- enclosure control for vias and labels,
- architecture-scale limits such as crossbar dimensions and line length,
- reliability-oriented limits such as current density.

## Important warning

The numerical values currently present in the DRC deck are **provisional placeholders** chosen to make the deck structurally complete. They are not manufacturing limits.

## Expected future work

Future contributors should replace each value with one of:

- measured process capability,
- experimentally justified design margin,
- electrothermal reliability bound,
- simulator-validated architecture constraint.
