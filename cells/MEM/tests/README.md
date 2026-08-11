# MEM tests

This directory contains primitive-level smoke tests for the single memristor.

- `test_mem.spice` — analog smoke test (ngspice): instantiate `MEM`
  with an `InitialState` override, `.op`.
- `test_mem.v` — digital counterpart (Icarus Verilog): same
  `InitialState` override, asserts it reaches the internal state
  register. Verified against a real Icarus Verilog 14.0 build; run
  with `iverilog -o test_mem.vvp test_mem.v ../verilog/mem.v && vvp
  test_mem.vvp`. Does not run under Yosys — `mem.v`'s `real`-typed
  state has no gate-level representation; see
  [ADR 0009](../../../docs/ADR/0009-yosys-synthesis-scope.md).
