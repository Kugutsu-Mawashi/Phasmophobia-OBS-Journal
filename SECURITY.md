# Data scope

PhasJournal is limited to your own journal evidence buttons and the active contract difficulty. The memory adapter provides the Windows read-only attachment and object validation required for those fields. Its build profile contains only the two singleton references and layouts needed by the journal and difficulty decoder.

The local service publishes an allowlisted snapshot: journal evidence states, difficulty, availability, an opaque session identifier, additional-icon states and connection diagnostics. It never accepts a memory address or arbitrary process-read request over HTTP.

The service binds to `127.0.0.1`. Additional-icon commands require a valid local origin and a fresh per-run control token. They change overlay state only. There is no process-write, injection or game-control capability.

Do not commit game binaries, process dumps, credentials, generated logs or unrelated utilities. Repository visibility is managed by the owner. Distributions must preserve the journal-only data scope described above.
