# Layer definitions

The virtual technology uses six canonical layers. Their semantics are intentionally minimal so future contributors can map them to a variety of experimental process stacks.

| Name | GDS layer/datatype | Meaning | Notes |
| --- | --- | --- | --- |
| `M1` | `1/0` | Bottom conductor | Often used as bottom electrode and lower routing layer |
| `MEMOX` | `10/0` | Active switching medium | Occupies the overlap region defining the memristive device core |
| `M2` | `2/0` | Top conductor | Often used as top electrode and upper routing layer |
| `MEMVIA` | `20/0` | Vertical connection | Placeholder for allowed inter-layer vias or selector contacts |
| `PIN` | `30/0` | Pin marker | Logical connectivity marker used by layout tools |
| `TEXT` | `31/0` | Labels and annotations | Human-readable text and extraction hints |

## Device interpretation

The canonical single memristor is defined by:

1. an `M1` bottom electrode,
2. a coincident `MEMOX` active region,
3. an `M2` top electrode.

Extraction treats the stack overlap as a two-terminal `MEM` device with terminals:

- `TE` on `M2`,
- `BE` on `M1`.

`MEMVIA` is intentionally distinct from the `MEM` device core. It should only be used where a contributor later defines a valid conductive vertical interconnect, not as a substitute for the switching region itself.
