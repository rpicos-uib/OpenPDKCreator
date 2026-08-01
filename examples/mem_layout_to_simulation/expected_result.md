# Expected result

Captured from a real run of `run.sh` against Magic 8.3.678 and
ngspice-36.0 on Linux.

## Step 1: extraction

`magic -dnull -noconsole` loading `libs.tech/openmempdk/magic/openmempdk.tech`
and `cells/MEM/layout/mem.mag`, then `extract all` + `ext2spice`,
produces:

```
* NGSPICE file created from mem.ext - technology: openmempdk


* Top level circuit mem

X0 TE BE MEM
.end
```

`TE`/`BE` are the real node names, taken from `mem.mag`'s own
`rlabel` entries -- not placeholders. `X0 TE BE MEM` matches
`cells/MEM/spice/mem.spice`'s `.subckt MEM TE BE ...` positional port
order exactly.

## Step 2: simulation

Combining that extracted netlist with `models/tt/mem.spice` (the `tt`
corner card), `models/mem.spice` (the model equations), and
`cells/MEM/spice/mem.spice` (the public wrapper the extracted `X0`
line calls), then applying `VTE=1.0V`, `VBE=0V` and running `.op`:

```
i(vte) = -1.98020e-06
```

This matches the independently-verified value for `MEM` at the `tt`
corner with the default `InitialState=0.5` (no override, since the
extracted netlist passes no explicit parameters):
`1 / (Ron*0.5 + Roff*0.5) = 1 / (5000 + 500000) ≈ 1.9802e-6`, with the
current's sign reflecting ngspice's source-current convention.
