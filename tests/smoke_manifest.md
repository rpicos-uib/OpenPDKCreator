# Smoke-test manifest

Planned first-stage smoke checks:

1. Parse all SPICE files for missing include paths.
2. Parse all Verilog-A files for module/endmodule completeness.
3. Parse all Verilog files for syntax completeness.
4. Parse LEF, KLayout, and Magic technology files for basic syntax.
5. Confirm that every directory required by the project template is populated.

These checks should later migrate into CI once toolchain versions are pinned.
