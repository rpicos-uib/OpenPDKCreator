# Expected result

Captured from a real run of `run.sh` against Magic 8.3.678,
xschem 3.4.7, Netgen 1.5.323, and ngspice-36.0 on Linux.

## Step 1: layout extraction

Same as `examples/mem_layout_to_simulation/expected_result.md`:

```
X0 TE BE MEM
```

## Step 2: schematic netlisting

`xschem -q -n -s -x` on `schematic/mem_test.sch`:

```
x1 TE BE mem Ron=10k Roff=1Meg Vset=1.0 Vreset=-1.0 Ton=10n Toff=10n InitialState=0.5 Temperature=300 Area=1.0
```

`TE`/`BE` come from the schematic's own net labels, wired to
`cells/MEM/symbol/mem.sym`'s pins -- not placeholders.

## Step 3: LVS

`netgen -batch lvs` comparing a one-instance harness around each side:

```
Contents of circuit 1:  Circuit: 'lvs_top'
Circuit lvs_top contains 1 device instances.
  Class: mem                   instances:   1
Circuit contains 2 nets.
Contents of circuit 2:  Circuit: 'lvs_top'
Circuit lvs_top contains 1 device instances.
  Class: mem                   instances:   1
Circuit contains 2 nets.

Final result: 
Circuits match uniquely.
```

## Step 4: simulation

The layout-extracted netlist, combined with `models/tt/mem.spice`,
`models/mem.spice`, and `cells/MEM/spice/mem.spice`, with
`VTE=1.0V`/`VBE=0V` and `.op`:

```
i(vte) = -1.98020e-06
```

Matches workflow A's result exactly, as expected -- same extracted
netlist, same corner, same default parameters.
