# MEMANTI

`MEMANTI` represents two memristors connected anti-parallel across the same two external terminals.

## Ports

- `TE`
- `BE`

## Polarity explanation

The anti-parallel structure is modeled as:

- one `MEM` oriented `TE -> BE`,
- one `MEM` oriented `BE -> TE`.

This matters because many memristor compact models are polarity-sensitive. Anti-parallel composition can therefore soften directional asymmetry or create bipolar conduction behavior depending on the eventual model family.

## Status

The current release instantiates two placeholder `MEM` devices with opposite terminal order. Real polarity-aware compact models remain TODO.
