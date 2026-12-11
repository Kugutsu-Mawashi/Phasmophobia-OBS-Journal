# PhasJournal versioning

Current version: **2.05.00**

Format: `major.functionality.aesthetic`.

- Aesthetic-only release: `2.05.00` -> `2.05.01`.
- Functionality release: `2.05.00` -> `2.06.00` (reset the last component).
- A release containing both uses the functionality increment.
- Keep at least two digits for the middle and last components.
- Do not change the major number unless explicitly requested.
- Components are integers; do not carry an aesthetic increment into functionality.

Update `VERSION`, the bridge constant, overlay labels, cache query strings,
controls, documentation and relevant test expectations together. In generated
HTML, target complete labels/asset URLs only. Never globally replace version
fragments in text containing embedded base64 images.
