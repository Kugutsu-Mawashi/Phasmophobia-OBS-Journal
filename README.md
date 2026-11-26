# PhasJournal

Download: [PhasJournal 2.02.00 ZIP](downloads/PhasJournal_2.02.00.zip)

Version **2.02.00**. A Windows companion that mirrors your own Phasmophobia journal selections into an OBS overlay.

## Features

- Automatic updates for ticked, crossed-out and unmarked evidence.
- The current contract difficulty in bold red text.
- A candidate list filtered from your selected evidence.
- Shared controls for the three additional tracking icons.
- A local connection indicator and diagnostics page.

The app reads journal UI selections and the active difficulty. Candidate filtering uses the evidence combinations bundled with the overlay, together with your manual inputs.

## Run

Requires Windows and 64-bit Python 3.11 or later. No third-party Python packages are needed.

1. Download/extract the project and run `Start_Journal_Bridge.bat`.
2. Load a contract and open the journal once.
3. Add an OBS **Browser Source** with URL `http://127.0.0.1:8765/overlay?v=2.02.00`, width **1920**, height **1080**, and **Local file** unchecked.
4. Open `http://127.0.0.1:8765/controls` in your browser to check the connection and operate the additional tracking icons.

Keep the bridge console open. Close an older bridge instance before starting this one. When upgrading, refresh the browser source's cache in OBS.

The game and OBS must run on the same PC. The local overlay uses the controls page; it does not receive Twitch chat messages. The optional StreamElements widget files are included separately and depend on the hosted browser being able to reach the local bridge.

## Controls

The controls page has buttons and a command box:

| Command | Tracking icon |
| --- | --- |
| `!aw` | Toggle male symbol |
| `!as` | Cycle footprints: unmarked, found, rejected |
| `!am` | Toggle mist |
| `!re` | Reset the three additional icons |

The seven standard evidence icons follow your journal. Commands do not change the game. Additional icons reset when a new local game session is detected. Reduced-evidence difficulty filtering is not implemented.

## Connection check

The controls page reports when the overlay last requested an update. `JOURNAL LIVE` indicates a valid snapshot; `WAITING FOR JOURNAL` means the app is running but the journal is unavailable. `BRIDGE OFFLINE` means the overlay cannot reach the app.

The bundled profile matches the second Unity 6 file pair supplied on 24 November 2026. Both installed game-file fingerprints must match. An incompatible build is rejected and requires a validated profile update. Game binaries are not included.

`Preview_Journal_Demo.bat` cycles simulated evidence selections without opening the game. Demo output is visibly labelled. Close it before launching the live bridge.

## Development

```sh
python -m unittest discover -s .
node test_local_http.cjs
python package.py
```

The HTTP integration test requires Node.js and a Python executable named `python3`. Override it with `PHASMO_TEST_PYTHON` when needed. Tests use synthetic journal memory and independent HTTP clients; live verification after game updates remains necessary.

`package.py` writes a portable source ZIP with the Windows launchers to `dist/`. Extract it and follow the run instructions above. No compiled executable is bundled.

See [VERSIONING.md](VERSIONING.md) for the aesthetic/functionality version rules.
