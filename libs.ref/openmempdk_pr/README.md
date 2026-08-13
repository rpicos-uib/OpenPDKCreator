# openmempdk_pr

`openmempdk_pr` is the real, populated open_pdks-format reference library
for `openmempdk`'s primitives -- the same on-disk shape real open-source PDKs
(SkyWater sky130, GlobalFoundries gf180mcu) ship in
(`libs.ref/<family>_<tag>/{cdl,gds,lef,lib,mag,maglef,spice,verilog,xschem}/`),
so a real EDA tool pointed at this directory finds device views exactly
where it expects them.

**GENERATED tree -- do not hand edit anything under here.** Every file is a
real, regenerated copy of the authoritative source under `cells/<device>/`
and `models/`, produced by:

```
python3 scripts/export_open_pdks.py
```

Edit the real source (`cells/<device>/<view>/*`, `models/*`) and re-run
that command; `--clean` also removes any packaged file whose source no
longer exists.

## Views

| Directory | Content | Source |
| --- | --- | --- |
| `mag/` | Magic layout | `cells/<device>/layout/*.mag` |
| `xschem/` | xschem schematic symbols | `cells/<device>/symbol/*.sym` |
| `spice/` | SPICE netlists, compact-model equations and per-corner cards | `cells/<device>/spice/*.spice`, `models/mem.spice`, `models/<corner>/mem.spice` |
| `veriloga/` | Verilog-A behavioral models | `cells/<device>/veriloga/*.va`, `models/mem.va`, `models/<corner>/mem.va` |
| `verilog/` | Behavioral Verilog | `cells/<device>/verilog/*.v` |
| `lib/` | Liberty timing placeholders | `cells/<device>/liberty/*.lib` |
| `lef/` | LEF black-box abstracts | `cells/<device>/lef/*.lef` |
| `extracted/` | LVS extraction-procedure commentary (`openmempdk`-specific, no direct open_pdks equivalent) | `cells/<device>/extracted/*.tcl` |
| `tests/` | Per-device test decks (`openmempdk`-specific) | `cells/<device>/tests/*` |

Naming: `openmempdk_pr__<device lowercased>[__<corner>.corner].<ext>`, e.g.
`openmempdk_pr__mem.spice`, `openmempdk_pr__mem__model__tt.corner.spice`,
`openmempdk_pr__mem1t1r.mag`.

`.mag`/`.sym` files are copied byte-for-byte except for one real, verified
content rewrite: a hierarchical device's `use <subcell> ...` sub-cell
reference is rewritten to the sub-cell's own packaged name (e.g.
`use mem mem_0` -> `use openmempdk_pr__mem mem_0` inside
`openmempdk_pr__mem1t1r.mag`), otherwise Magic can't resolve it once the
tree is flat instead of per-device-nested. `.spice` files get a similar
rewrite for `.subckt`/`.ends`/hierarchical instantiation lines and
`.include` paths, for the same reason. See
[ADR 0014](../../docs/ADR/0014-open-pdks-format-packaging.md) for the full
real-tool verification behind both rewrites (including a real, end-to-end
`ngspice` simulation run purely against this packaged tree).
