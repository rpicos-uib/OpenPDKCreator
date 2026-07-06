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
