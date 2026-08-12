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
corner card), `models/mem.spice` (the model equations -- now real
threshold-switching `dx/dt` dynamics, not a static resistor; see that
file's own header comment), and `cells/MEM/spice/mem.spice` (the public
wrapper the extracted `X0` line calls), then applying `VTE=0.5V`
(comfortably inside the model's dead zone, `Vreset=-1.0 < 0.5 <
Vset=1.0` at the `tt` corner -- a real "read", not a "write") and
running `.tran 1n 10n UIC`:

```
i(vte) = -9.90099e-07   (constant across the whole transient)
```

This matches the independently-verified value for `MEM` at the `tt`
corner with the default `InitialState=0.5` (no override, since the
extracted netlist passes no explicit parameters):
`0.5 / (Ron*0.5 + Roff*0.5) = 0.5 / (5000 + 500000) ≈ 9.901e-7`, with
the current's sign reflecting ngspice's source-current convention. A
bare `.op` (this example's original approach, before `models/mem.spice`
had real dynamics) no longer reads `InitialState` back this way: at a
true DC operating point the state settles to whatever fixed point the
model's internal state capacitor's tiny numerical leak resistor
implies, not the declared initial condition -- `.tran ... UIC` is what
actually honors it, the same as any real dynamic memristor SPICE
macromodel.
