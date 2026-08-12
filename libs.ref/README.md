# Reference libraries

Real, open_pdks-format packaged reference libraries -- the actual
`libs.ref/<family>_<tag>/` shape real open-source PDKs (sky130, gf180mcu)
ship in.

`openmempdk_pr/` is the primitive reference library: every device view
under `cells/<device>/` and every compact model under `models/`, packaged
under the real open_pdks library-exchange naming convention by
`python3 scripts/export_open_pdks.py`. Generated -- never hand-edit
anything under `openmempdk_pr/`; edit `cells/`/`models/` and re-run that
script instead. See
[ADR 0014](../docs/ADR/0014-open-pdks-format-packaging.md) and
`openmempdk_pr/README.md`.
