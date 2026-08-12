# Expected result

Captured from a real run of `run.sh` against Magic 8.3.678 and
ngspice-46 on Linux (startup banner and tech-load warnings trimmed for
length -- identical every run, already discussed in this repository's
ADRs).

## Step 1: extraction

`magic -dnull -noconsole` loading
`libs.tech/openmempdk/magic/openmempdk.tech` (unchanged, real source
tech file -- see this example's README for why) and
`libs.ref/openmempdk_pr/mag/openmempdk_pr__mem.mag` (the packaged,
renamed layout), then `extract all` + `ext2spice`, produces:

```
* NGSPICE file created from openmempdk_pr__mem.ext - technology: openmempdk


* Top level circuit openmempdk_pr__mem

X0 TE BE MEM
.end
```

`TE`/`BE` are the real node names. `X0 TE BE MEM` -- note `MEM`, not
`openmempdk_pr__mem`: the extraction rule's device-class name comes
from `libs.tech/openmempdk.tech` (unrenamed, out of scope for ADR
0014), not from the packaged cell's own name. This is exactly why
`run.sh` needs the bridge subckt described below.

## Step 2: simulation

Combining that extracted netlist with, purely from
`libs.ref/openmempdk_pr/spice/`:
`openmempdk_pr__mem__model__tt.corner.spice` (the `tt` corner card),
`openmempdk_pr__mem__model.spice` (the model equations -- real
threshold-switching `dx/dt` dynamics), and `openmempdk_pr__mem.spice`
(the public wrapper, `.subckt openmempdk_pr__mem TE BE ...`) -- plus a
real, necessary bridge:

```spice
.subckt MEM TE BE PARAMS: Ron={Ron} Roff={Roff} Vset={Vset} Vreset={Vreset} Ton={Ton} Toff={Toff} InitialState=0.5 Temperature={Temperature} Area=1.0
X0 TE BE openmempdk_pr__mem Ron={Ron} Roff={Roff} Vset={Vset} Vreset={Vreset} Ton={Ton} Toff={Toff} InitialState={InitialState} Temperature={Temperature} Area={Area}
.ends MEM
```

then applying `VTE=0.5V` (comfortably inside the model's dead zone,
`Vreset=-1.0 < 0.5 < Vset=1.0` at the `tt` corner -- a real "read", not
a "write") and running `.tran 1n 10n UIC`:

```
i(vte) = -9.90099e-07   (constant across the whole transient)
```

**Identical to
`examples/mem_layout_to_simulation/expected_result.md`'s own value**
(`0.5 / (Ron*0.5 + Roff*0.5) = 0.5 / (5000 + 500000) ~= 9.901e-7`) --
real, direct confirmation that the packaged `libs.ref/openmempdk_pr/`
tree is electrically equivalent to the `cells/MEM/`/`models/` source
tree it was generated from, not just structurally similar.

## A real failure mode, confirmed directly, that motivates the bridge above

Simulating the extracted `X0 TE BE MEM` netlist against the packaged
`spice/` files *without* the bridge subckt fails immediately:

```
Error: unknown subckt: x0 te be mem
```

because the packaged tree defines `openmempdk_pr__mem`, not `MEM` --
the extraction rule's hardcoded name and the packaged tree's renamed
public wrapper genuinely disagree, and nothing resolves that mismatch
automatically. This is the real, verified reason `run.sh` isn't a
one-line variation of `examples/mem_layout_to_simulation/run.sh`.
