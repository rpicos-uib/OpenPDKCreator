# MEM1T1R

`MEM1T1R` represents a one-transistor-one-resistor storage element.

## Ports

- `WL`: selector gate / word line
- `BL`: bit line
- `SL`: source line or reference line

## Parameters

- `Ron`
- `Roff`
- `Vset`
- `Vreset`
- `Ton`
- `Toff`
- `InitialState`
- `Temperature`
- `Area`
- `Wsel`
- `Lsel`

## Selector note

The transistor model is intentionally a placeholder. The current SPICE view uses a voltage-controlled switch to indicate selector function without claiming transistor fidelity.

## Layout / extraction

`layout/mem1t1r.mag` instantiates `../MEM/layout/mem.mag` as a Magic
sub-cell (hierarchical composition, per `rules_db/devices.yaml`'s
`extraction_type: hierarchical`) rather than being recognized as its
own native device -- `BL`/`SL` are wired directly to the instantiated
`MEM`'s `TE`/`BE`; `WL` is a real pin with no internal connection,
since this process has no layer set to represent a selector
transistor. Verified against a real Magic build; see
`extracted/mem1t1r.tcl`, [ADR 0011](../../docs/ADR/0011-hierarchical-device-extraction.md),
and `examples/mem1t1r_layout_to_lvs/` for the exact extracted netlist,
a real passing LVS run, and precisely what that LVS check does and
does not verify.
