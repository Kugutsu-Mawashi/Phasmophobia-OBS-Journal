# Changelog

## 2.06.00

- Update supported GameAssembly and metadata fingerprints to the files supplied on 23 December 2026.
- Re-map Network and LevelValues singleton RVAs independently using multiple unique 24-byte data-signature matches against the previous confirmed working build.
- Preserve the existing object-field layout pending live-game confirmation.
- Synthetic regression tests pass; live-game verification is still required.

## 2.05.00

- Correct the Network and LevelValues singleton RVAs using unique data-signature matches in the new DLL. The previous 2.04.00 profile applied only the `.data` section movement and pointed at the wrong globals.
- Retain the 23 December 2026 binary fingerprints and validated journal object-field layout.
- Bump bridge, overlay and controls version labels.
- Synthetic tests pass; live-game verification remains outstanding.

## 2.04.00

- Update supported fingerprints to the GameAssembly/metadata pair supplied on 23 December 2026.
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
