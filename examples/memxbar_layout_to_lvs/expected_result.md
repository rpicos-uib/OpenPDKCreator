# Expected result

Captured from a real run of `run.sh` against Magic 8.3.678 and
Netgen 1.5.323 on Linux (Rocky Linux 10, via the IIC-OSIC-TOOLS
container).

## Step 1: hierarchical layout extraction

`extract all` + `ext2spice` on `cells/MEMXBAR/layout/memxbar.mag`
(with `cells/MEM/layout/mem.mag` present alongside it):

```
.subckt mem TE BE
X0 TE BE MEM
.ends

Xinst_a BL_BUS inst_b/BE mem
Xinst_b BL_BUS inst_b/BE mem
```

Both instances share the net named `BL_BUS` (their `TE` pins) and the
net named `inst_b/BE` (their `BE` pins, promoted to a shared net but
not canonically renamed to the label `WL_BUS` -- naming detail only,
the connectivity is correct: same net, both instances).

## Step 2: LVS

```
Contents of circuit 1:  Circuit: 'lvs_top'
Circuit lvs_top contains 1 device instances.
  Class: memxbar               instances:   1
Circuit contains 2 nets.
Contents of circuit 2:  Circuit: 'lvs_top'
Circuit lvs_top contains 1 device instances.
  Class: memxbar               instances:   1
Circuit contains 2 nets.

Circuit 1 contains 1 devices, Circuit 2 contains 1 devices.
Circuit 1 contains 2 nets,    Circuit 2 contains 2 nets.


Final result: 
Circuits match uniquely.
```
