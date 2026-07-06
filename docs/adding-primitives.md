# How to add a new primitive

To add a new primitive, follow the same structure used by the existing devices under `cells/`.

## Required steps

1. Create `cells/<PRIMITIVE>/`.
2. Add the required subdirectories:
   - `layout/`
   - `symbol/`
   - `spice/`
   - `veriloga/`
   - `verilog/`
   - `liberty/`
   - `tests/`
3. Document the primitive interface in `README.md`.
4. Keep terminal names consistent across all views.
5. Add extraction/LVS mapping only when the geometric interpretation is well defined.
6. Add at least one example or regression test demonstrating intended use.

## Review questions

Before merging a new primitive, contributors should answer:

- Is the primitive physically meaningful, or only a convenience wrapper?
- Does it need unique extraction support?
- Are polarity and orientation explicitly documented?
- Is the behavior portable across SPICE, Verilog-A, and digital placeholders?
