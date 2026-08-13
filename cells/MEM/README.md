# MEM

`MEM` is the canonical two-terminal memristor primitive in `openmempdk`.

## Ports

- `TE`: top electrode, physically associated with `M2`
- `BE`: bottom electrode, physically associated with `M1`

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

## Physical interpretation

The device is formed by the overlap of `M1`, `MEMOX`, and `M2`.

## Extracted view

`extracted/mem.tcl` holds the real, hand-authored LVS extraction
procedure for this device (see
[ADR 0006](../../docs/ADR/0006-extracted-view-per-cell.md)).

## Status

This initial release provides syntactically realistic placeholder views only. Real state evolution and extracted-parameter measurement remain TODO.
