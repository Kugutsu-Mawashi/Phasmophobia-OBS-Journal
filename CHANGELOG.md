# Changelog

## 2.04.00

- Update supported fingerprints to the GameAssembly/metadata pair supplied on 10 December 2026.
- Rebase the Network and LevelValues singleton RVAs for the PE `.data` section movement of `0x2000`.
- Retain the journal object-field offsets after confirming the paired metadata tables remain layout-compatible.
- Refresh the local overlay and controls-page version labels.
- Rewrite the README with complete installation, setup, controls, connection diagnostics, build-profile and development instructions.
- Synthetic regression coverage is retained; live-game verification on the new update remains outstanding.

## 2.02.00

- Package PhasJournal as a standalone journal and difficulty companion.
- Limit the memory adapter and build profile to the journal's dependencies.
- Detect session changes through the local player, journal and level-values references.
- Retain the existing overlay artwork, controls and difficulty label.
- Add standalone packaging, documentation and journal-specific tests.
