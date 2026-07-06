# How compact models connect to layout

The repository intentionally separates **geometry**, **extraction**, and **behavior**.

## Connection path

1. Layout creates geometric overlap using `M1`, `MEMOX`, and `M2`.
2. LVS/extraction recognizes that overlap as a `MEM` device.
3. The extracted netlist instantiates a SPICE or Verilog-A `MEM` primitive.
4. Corner-specific model files under `models/` provide the actual equations.

## What is placeholder today

- Device recognition is described but not production-validated.
- Compact-model equations are scaffolds only.
- Parameter values are intentionally synthetic.
- Parasitic values are intentionally blank where real data is needed.

## Where real models go

Each corner directory under `models/` contains:

- `mem.spice` for SPICE-compatible compact models,
- `mem.va` for Verilog-A implementations.

Those files are the exact insertion points for future calibrated models.
