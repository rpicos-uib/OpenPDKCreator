# Expected result

Captured from a real run of `run.sh` against Magic 8.3.678 and
Netgen 1.5.323 on Linux (Rocky Linux 10, via the IIC-OSIC-TOOLS
container).

## Step 1: hierarchical layout extraction

`extract all` + `ext2spice` on `cells/MEM1T1R/layout/mem1t1r.mag`
(with `cells/MEM/layout/mem.mag` present alongside it, the same
flat-copy convention `examples/mem_layout_to_simulation/run.sh` uses):

```
.subckt mem TE BE
X0 TE BE MEM
.ends


* Top level circuit mem1t1r

Xmem_0 BL SL mem
.end
```

`X0 TE BE MEM` is the instantiated `MEM` sub-cell, recognized by the
same `device csubcircuit MEM M2 M1` rule workflows A/B already verify.
`Xmem_0 BL SL mem` is the top-level `mem1t1r` cell's own hierarchy:
`BL` correctly reaches `TE`, `SL` correctly reaches `BE`. `WL` does not
appear in this particular output because nothing internally connects
to it and this extraction requested `mem1t1r` as the flat top circuit
(no `.subckt` wrapper) -- step 2 confirms it survives as a real port
once `mem1t1r` is itself wrapped as a subcircuit.

## Step 2: LVS

`netgen -batch lvs` comparing two harness-wrapped instances of the
same structural `mem1t1r` definition (see `run.sh` and its own header
comment for exactly why both sides are identical on purpose):

```
Contents of circuit 2:  Circuit: 'mem1t1r'
Circuit mem1t1r contains 1 device instances.
  Class: mem                   instances:   1
Circuit contains 2 nets, and 1 disconnected pin.

Circuit 1 contains 1 devices, Circuit 2 contains 1 devices.
Circuit 1 contains 2 nets,    Circuit 2 contains 2 nets.


Contents of circuit 1:  Circuit: 'lvs_top'
Circuit lvs_top contains 1 device instances.
  Class: mem1t1r               instances:   1
Circuit contains 3 nets.
Contents of circuit 2:  Circuit: 'lvs_top'
Circuit lvs_top contains 1 device instances.
  Class: mem1t1r               instances:   1
Circuit contains 3 nets.

Circuit 1 contains 1 devices, Circuit 2 contains 1 devices.
Circuit 1 contains 3 nets,    Circuit 2 contains 3 nets.


Final result: 
Circuits match uniquely.
```

Netgen's own "1 disconnected pin" note is `WL` -- reported honestly,
not suppressed, and expected given this example's stated scope (see
`README.md`).

## What was tried and rejected before this

A native `device subcircuit MEM1T1R MEMVIA M2 M1` rule, added
alongside the existing `device csubcircuit MEM M2 M1` rule and tested
against a `mem1t1r.mag` whose `M1`/`M2` stack genuinely overlapped
(mirroring `MEM`'s own overlap fix): it worked in isolation, extracting
a correct 3-terminal device --

```
X0 BL SL MEM
X1 WL BL SL MEM1T1R
```

-- but `X0 BL SL MEM` is the problem: the plain `MEM` rule *also*
matched the same `M1`/`M2` overlap region MEM1T1R's stack needed for
its own recognition, so the identical geometry was extracted twice,
once as a spurious bare `MEM` and once as `MEM1T1R`. This is why the
final design instead keeps `MEM1T1R`'s own geometry free of any direct
`M1`/`M2` overlap outside the instantiated `MEM` sub-cell's own
coordinate space -- see ADR 0011.
