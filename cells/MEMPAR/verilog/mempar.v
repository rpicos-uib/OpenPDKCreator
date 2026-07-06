`timescale 1ns/1ps

module MEMPAR #(
    parameter integer N = 2,
    parameter real Pitch = 0.2
) (
    inout wire TE,
    inout wire BE
);
    // TODO: Add architecture-level approximation for branch variation and mismatch.
endmodule
