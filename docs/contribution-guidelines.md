# Contribution guidelines

OpenPDKCreator welcomes contributions that improve clarity, consistency, model fidelity, and flow realism.

## General expectations

- Keep placeholders explicit; do not silently invent physical data.
- Preserve interface names once they appear in public views.
- Update all related views when adding or renaming ports or parameters.
- Prefer well-commented scaffolds over opaque partial implementations.

## Good contributions for this stage

- Better documentation,
- published-model integrations with citations,
- KLayout/Magic syntax fixes,
- example enhancements,
- parser or regression tooling,
- improved extraction annotations.

## Changes that need extra care

- layer renumbering,
- primitive renaming,
- parameter renaming,
- rule-value changes presented as factual process limits.

If you introduce a value that looks authoritative, document its provenance.
