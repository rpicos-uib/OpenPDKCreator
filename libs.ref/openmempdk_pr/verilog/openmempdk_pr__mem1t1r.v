// GENERATED FILE - do not hand edit. Source of truth is cells/MEM1T1R/verilog/mem1t1r.v; regenerate via scripts/export_open_pdks.py (see docs/ADR/0014-open-pdks-format-packaging.md).
`timescale 1ns/1ps

module MEM1T1R #(
    parameter real Ron = 10_000.0,
    parameter real Roff = 1_000_000.0,
    parameter real Wsel = 1.0,
    parameter real Lsel = 0.09
) (
    input wire WL,
    inout wire BL,
    inout wire SL
);
    // TODO: Replace with a cycle-accurate or event-driven selector abstraction.
endmodule
