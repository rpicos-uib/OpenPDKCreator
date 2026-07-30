# Device recognition

## Supported extracted devices

- `MEM`: `FILL_THE_CORRECT_VALUE`
- `MEM1T1R`: `FILL_THE_CORRECT_VALUE`
- Selector native device name, if any: `FILL_THE_CORRECT_VALUE`

## Single memristor

A single `MEM` device is recognized when the foundry-approved device-formation conditions below are satisfied.

### Device stack definition

- Bottom electrode layer: `FILL_THE_CORRECT_VALUE`
- Switching layer: `FILL_THE_CORRECT_VALUE`
- Top electrode layer: `FILL_THE_CORRECT_VALUE`
- Additional required marker, if any: `FILL_THE_CORRECT_VALUE`
- Required minimum active area rule ID: `FILL_THE_CORRECT_VALUE`

## Terminal assignment

- `TE` is assigned from: `FILL_THE_CORRECT_VALUE`
- `BE` is assigned from: `FILL_THE_CORRECT_VALUE`
- If terminals depend on a marker rather than stack order, describe that here: `FILL_THE_CORRECT_VALUE`

## Polarity

- Polarity definition basis: `FILL_THE_CORRECT_VALUE`
- Is polarity inferred from physical stack order?: `FILL_THE_CORRECT_VALUE`
- Is a polarity marker required?: `FILL_THE_CORRECT_VALUE`
- If yes, marker layer/purpose: `FILL_THE_CORRECT_VALUE`

## Extraction boolean

Use explicit boolean expressions. Replace the template below with the qualified foundry rule.

```text
MEM_ACTIVE = FILL_THE_CORRECT_VALUE
MEM_DEVICE = FILL_THE_CORRECT_VALUE
MEM_DEVICE_EXCLUSIONS = FILL_THE_CORRECT_VALUE
```

## Extracted parameters

- `Area`: `FILL_THE_CORRECT_VALUE`
- `Perimeter`: `FILL_THE_CORRECT_VALUE`
- `Width`: `FILL_THE_CORRECT_VALUE`
- `Length`: `FILL_THE_CORRECT_VALUE`
- `Orientation`: `FILL_THE_CORRECT_VALUE`
- Additional extracted parameters: `FILL_THE_CORRECT_VALUE`

## Exclusions and suppression markers

- MEM extraction suppression marker, if any: `FILL_THE_CORRECT_VALUE`
- LVS block marker, if any: `FILL_THE_CORRECT_VALUE`
- Dummy or fill shapes ignored during extraction: `FILL_THE_CORRECT_VALUE`

## Array interpretation

- Shared row-line interpretation: `FILL_THE_CORRECT_VALUE`
- Shared column-line interpretation: `FILL_THE_CORRECT_VALUE`
- Adjacent device separation rule: `FILL_THE_CORRECT_VALUE`
- Array tiling or hierarchy guidance: `FILL_THE_CORRECT_VALUE`

## Selector interpretation

- Selector device physically available?: `FILL_THE_CORRECT_VALUE`
- Selector extracted as native device or subcircuit?: `FILL_THE_CORRECT_VALUE`
- Selector layer definition summary: `FILL_THE_CORRECT_VALUE`
- `MEM1T1R` extraction guidance: `FILL_THE_CORRECT_VALUE`
