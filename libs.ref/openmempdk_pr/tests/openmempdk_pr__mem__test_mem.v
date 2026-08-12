// GENERATED FILE - do not hand edit. Source of truth is cells/MEM/tests/test_mem.v; regenerate via scripts/export_open_pdks.py (see docs/ADR/0014-open-pdks-format-packaging.md).
// Digital-domain smoke test for the MEM primitive's behavioral view
// (../verilog/mem.v). Digital counterpart to test_mem.spice: same
// InitialState override, same "does it even elaborate and initialize
// correctly under a real tool" scope.
//
// mem.v has no event-driven behavior yet (see its own TODO) -- it is
// an inert state register, not a switching model -- so this cannot
// assert dynamic behavior. What it does assert, against a real
// simulator, is the thing that was never verified before: that the
// module elaborates at all, and that a per-instance parameter override
// actually reaches the state register (see
// docs/ADR/0008-eda-toolchain-coherence-audit.md's Future Work).
//
// Run: iverilog -o test_mem.vvp test_mem.v ../verilog/mem.v && vvp test_mem.vvp
`timescale 1ns/1ps

module test_mem;
    wire te, be;

    MEM #(
        .InitialState(0.4)
    ) dut (
        .TE(te),
        .BE(be)
    );

    initial begin
        $dumpfile("test_mem.vcd");
        $dumpvars(0, test_mem);

        #1;
        if (dut.state != 0.4) begin
            $display("FAIL: InitialState override did not reach dut.state (got %f, expected 0.4)", dut.state);
            $finish;
        end

        $display("PASS: MEM elaborates and InitialState=0.4 reaches dut.state.");
        $finish;
    end
endmodule
