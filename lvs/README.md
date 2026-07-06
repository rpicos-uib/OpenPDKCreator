# LVS

This directory describes how layout geometry maps onto schematic devices.

## Core rule

A `MEM` device is recognized when a valid overlap is present between:

- `M1`
- `MEMOX`
- `M2`

## Files

- `setup.tcl` contains the LVS/extraction setup scaffold.
- `device_map.txt` summarizes the layer-stack-to-device mapping for human readers and tooling.

## Current status

The flow is intentionally incomplete but explicit. Real extraction commands, parameter measurement, and hierarchy handling remain TODO.
