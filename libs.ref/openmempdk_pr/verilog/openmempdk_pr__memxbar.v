// GENERATED FILE - do not hand edit. Source of truth is cells/MEMXBAR/verilog/memxbar.v; regenerate via scripts/export_open_pdks.py (see docs/ADR/0014-open-pdks-format-packaging.md).
`timescale 1ns/1ps

module MEMXBAR #(
    parameter integer Rows = 8,
    parameter integer Columns = 8,
    parameter real PitchX = 0.4,
    parameter real PitchY = 0.4,
    parameter real LineWidth = 0.1,
    parameter integer SelectorPresent = 0
) (
    input wire WL_BUS,
    input wire BL_BUS
);
    // TODO: Replace scalar bus placeholders with an array-aware digital model.
endmodule
