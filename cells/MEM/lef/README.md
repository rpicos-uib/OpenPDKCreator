# MEM LEF

This directory contains `MEM`'s LEF *abstract*: a real, hand-authored `MACRO`/`PIN`/`PORT` block giving `TE`'s and `BE`'s pin locations and the cell's bounding box, matching `cells/MEM/layout/mem.mag`'s real geometry (`BE` on `M1` at `(2,5)-(8,15)`, `TE` on `M2` at `(32,5)-(38,15)`, overall bounding box `40x20`).

Never Magic-generated: `lef write` segfaults a real Magic 8.3.678 build against this repository's own `openmempdk.tech` (see `docs/ADR/0013-predefined-cells-and-lef-abstracts.md`'s Context). This file is verified instead by `lef read`ing it back into the real, unmodified tech file, which loads cleanly.
