# Expected result: single_mem

When calibrated models are available, this example should show:

- low-current behavior near `Roff`,
- a set transition near `Vset`,
- a reset transition near `Vreset`,
- persistent state across bias excursions consistent with the chosen compact model.

For this initial scaffold release, the expected result is only that the example remains structurally consistent with the `MEM` primitive definition.
