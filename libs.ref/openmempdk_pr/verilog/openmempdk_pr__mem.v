// GENERATED FILE - do not hand edit. Source of truth is cells/MEM/verilog/mem.v; regenerate via scripts/export_open_pdks.py (see docs/ADR/0014-open-pdks-format-packaging.md).
`timescale 1ns/1ps

module MEM #(
    parameter real Ron = 10_000.0,
    parameter real Roff = 1_000_000.0,
    parameter real Vset = 1.0,
    parameter real Vreset = -1.0,
    parameter real Ton = 10.0,
    parameter real Toff = 10.0,
    parameter real InitialState = 0.5,
    parameter real Temperature = 300.0,
    parameter real Area = 1.0
) (
    inout wire TE,
    inout wire BE
);
    // TODO: Replace this abstract state register with a simulator-appropriate
    // behavioral approximation or connectmodule strategy.
    real state;

    initial begin
        state = InitialState;
    end
endmodule
