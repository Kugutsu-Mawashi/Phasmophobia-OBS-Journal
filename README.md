# PhasJournal

**Version 2.06.00** · Windows companion for Phasmophobia and OBS.

PhasJournal mirrors the evidence marks in your own in-game journal and the active contract difficulty into a browser overlay. It is a separate, read-only companion: it does not identify the ghost, change journal marks, or write to the game.

## Features

- Mirrors all seven journal evidence buttons, including unmarked, found and rejected states.
- Displays the active contract difficulty in bold red text.
- Filters the candidate list using the evidence combination data bundled with the overlay.
- Provides three additional manual tracking icons: male symbol, footprints and mist.
- Includes a local controls page, bridge/overlay connection status and a labelled demo mode.
- Validates the game build using SHA-256 fingerprints for both `GameAssembly.dll` and `global-metadata.dat`; unsupported pairs are rejected rather than read with a stale profile.

The candidate list is an evidence-reference aid. It does not read hidden ghost identity or configured ghost evidence from game memory. Reduced-evidence difficulty filtering is not implemented.

## Requirements

- Windows 10/11, 64-bit.
- 64-bit Python 3.11 or later, with Tkinter and the Python launcher available.
- OBS Studio for the overlay.
- The game and OBS running on the same PC.
- Node.js is optional and is only needed for the local HTTP integration test.

No third-party Python packages are required to run the bridge.

## Installation and first run

1. Close any older PhasJournal bridge process.
2. Extract the ZIP to a permanent folder. Do not run it from inside the ZIP preview.
3. Start Phasmophobia and load into a contract.
4. Run `Start_Journal_Bridge.bat` from the extracted `PhasJournal` folder.
5. Open the in-game journal once so its evidence buttons are initialized.
6. In OBS, add a **Browser Source** with these settings:
   - URL: `http://127.0.0.1:8765/overlay?v=2.06.00`
   - Width: `1920`
   - Height: `1080`
   - **Local file:** unchecked
7. Open `http://127.0.0.1:8765/controls` in a normal browser to operate the extra icons and check the connection.
8. Keep the bridge console window running while using the overlay. If you replace an older version, refresh the OBS browser source cache.

The local overlay and controls page communicate with the bridge on `127.0.0.1` only. The included StreamElements widget is a separate option; a hosted StreamElements browser may not be able to access your PC's loopback address, so the local OBS Browser Source is the recommended setup.

## Controls

The controls page has buttons and a command box. These commands affect only the overlay; they do not change the in-game journal.

| Command | Action |
| --- | --- |
| `!aw` | Toggle the male-symbol tracker |
| `!as` | Cycle footprints: unmarked → found → rejected |
| `!am` | Toggle the mist tracker |
| `!re` | Reset all three additional trackers |

The seven standard evidence icons always follow the in-game journal. The three additional trackers reset when a new local game session is detected.

## Connection and troubleshooting

The controls page reports the overlay's most recent poll:

- **JOURNAL LIVE** — the bridge returned a valid journal snapshot.
- **WAITING FOR JOURNAL** — the bridge is running, but the local journal is not currently readable. Load a contract and open the journal.
- **BRIDGE OFFLINE** — the browser source cannot reach the local bridge. Check that `Start_Journal_Bridge.bat` is still running and that the URL uses `127.0.0.1:8765`.
- **No overlay connected / stale polling** — check the OBS Browser Source URL and refresh its cache.

If the bridge reports an unsupported build, do not edit the fingerprints manually. The profile must be updated from a matching pair of game files. If it reports an access error, try running the game and bridge under the same Windows account and close duplicate game/bridge instances.

`Preview_Journal_Demo.bat` runs a simulated overlay preview without attaching to the game. Demo output is visibly labelled. Close the demo before starting the live bridge.

## Supported build profile

This release fingerprints the `GameAssembly.dll` and `global-metadata.dat` pair supplied on **23 December 2026**. The original game binaries are not included or redistributed.

The Network and LevelValues singleton globals were re-located independently in the new `.data` section by matching multiple unique 24-byte data signatures against the previous confirmed working build. Their RVAs were mapped from local matching regions rather than inferred from a single section shift. The metadata type-definition table and object-field layout remain consistent with the preceding supplied pair, so the existing journal field offsets were retained. This is a static binary-layout update with synthetic regression coverage; **live-game operation on this exact update still needs confirmation**. A future game update will be rejected until a matching profile is prepared.

## Development and tests

Run from the `PhasJournal` project folder:

```sh
python -m unittest discover -s .
node test_local_http.cjs
python package.py
```

The HTTP integration test requires Node.js and a Python executable named `python3`. Set `PHASMO_TEST_PYTHON` if your Python executable has a different name. The tests use synthetic journal memory and independent local HTTP clients; they do not replace a live-game check.

`package.py` creates `dist/PhasJournal_2.06.00.zip`. The ZIP contains the portable source, overlay assets, tests and Windows launchers. No compiled executable is bundled.

## Safety and scope

PhasJournal uses Windows `OpenProcess` and `ReadProcessMemory` for read-only inspection. It does not write to game memory, inject code, create remote threads, install drivers, modify game files or make network requests to a game service. Read-only access is not a guarantee of ban safety; follow the game's current rules and code of conduct.

See [CHANGELOG.md](CHANGELOG.md), [VERSIONING.md](VERSIONING.md) and [SECURITY.md](SECURITY.md) for release history, version rules and security notes.
