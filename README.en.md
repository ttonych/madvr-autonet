# madvr-autonet: Python library

[Home](README.md#en) · [Русский](README.ru.md) · [Terminal guide](docs/MADVR_TUI.en.md) · [AI guide](docs/AI.en.md)

Use this API to read and change settings in your own Python application.
If you only want to see or edit settings, use the [standalone program](docs/START_HERE.en.md) instead.

## How it works

The library talks to a local madVR renderer via AutoNet. It does not automate
the player interface or write directly to the registry or `settings.bin`.
The core library needs only Python. This is an unofficial project.

| Term | Meaning |
| --- | --- |
| madVR | The component in your player that processes and displays video. |
| AutoNet | The communication channel to the running renderer on this computer. |
| Client | One connection to a renderer or an in-memory simulator. |
| Snapshot | All settings at the time of reading, not a screenshot. Call `read()` to refresh. |
| Revision | An identifier for the settings state, not a software version. A verified write increments it by one. |
| Field ID and path | `hdrNits` is a field ID. A full path can also identify the display it belongs to. |
| Target | The display whose identity and activity match the renderer. |
| Preset | A mapping of changes, not a switch between built-in profiles. |
| `GetSettings` / `SetSettings` | Read or send the full snapshot. The library handles the binary format. |

## Install

Use Python 3.11 or newer. Live access needs Windows x64, 64-bit Python and an
active player using madVR Build 210 x64. No player is needed for the simulator.

**Option A: source.** Extract the [source ZIP](https://github.com/ttonych/madvr-autonet/archive/refs/heads/main.zip) and run this in the folder containing `pyproject.toml`:

~~~powershell
python -m pip install .
~~~

**Option B: wheel.** Download the [v0.2.0 wheel](https://github.com/ttonych/madvr-autonet/releases/download/v0.2.0/madvr_autonet-0.2.0-py3-none-any.whl). From the download folder run:

~~~powershell
python -m pip install .\madvr_autonet-0.2.0-py3-none-any.whl
~~~

Check either installation without a player:

~~~powershell
python -m madvr_tui --demo --inspect hdrNits
~~~

Expect `"mode": "demo"` and `"value": 120`. With a source checkout you can also
run `python examples/preset.py`. Expect 80 after apply, 120 after undo, 60
during the trial and 120 after restore. The wheel doesn't include `examples/`.

For the optional interactive editor, run these from the source directory.
The JSON report and the Python API do not require this extra.

~~~powershell
python -m pip install ".[tui]"
python -m madvr_tui --demo
~~~

## Read a live player

Start a video using madVR. Run this example from a file, e.g. `python check_player.py`.
It cannot change settings.

~~~python
from madvr_autonet import MadVRError, connect


def main():
    try:
        with connect() as client:
            snap = client.read()
            print(client.renderer.player, client.renderer.pid, client.renderer.monitor)
            print("Revision:", snap.revision, "Fields:", len(snap.settings))
            for item in snap.find("hdrNits"):
                print(item.path, item.value, item.bounds, item.read_only_reason)
            if snap.target:
                print("Active display:", snap.target.name, snap["hdrNits"])
                print("Dithering:", snap.setting("ditheringAlgo").choices)
            else:
                print("Writes blocked:", snap.target_issue)
    except MadVRError as error:
        print(error)


if __name__ == "__main__":
    main()
~~~

Use the `if __name__ == "__main__"` guard: the DLL runs in a separate Windows
process. Do not name the script `madvr_autonet.py` or put it next to a file
of that name; it would shadow the package. For frozen Windows applications call
`multiprocessing.freeze_support()` in the entry point. In a GUI, run blocking
calls on a worker thread.

`connect()` is read-only. It uses the registered filter directory or the
default Program Files location. Override it with `connect(folder=r"D:\Video\madVR")`.
The known Build 210 file hashes are checked before loading the native DLL.
There is no network discovery, player selection or automatic simulator fallback.
Leave only the intended player running; check the reported PID and display.

## Try edits without a player

~~~python
from madvr_autonet import demo

with demo() as client:
    original = client.read()
    preset = {"hdrNits": 80, "autoQueueSize": False, "ditheringAlgo": "random"}
    for change in original.preview(preset):
        print(change.path, change.before, change.after)

    saved = client.apply(preset, snapshot=original)
    print(saved["hdrNits"])  # 80
    reverted = client.undo()
    with client.temporary({"hdrNits": 60}, snapshot=reverted) as trial:
        print(trial["hdrNits"])  # 60
    print(client.read()["hdrNits"])  # 120
~~~

For live writes replace `demo()` with `connect(write=True)` in a guarded
`main()`. To edit just one field use `client.apply({"hdrNits": 80}, snapshot=original)`.
A batch is sent in one `SetSettings`; unchanged batches skip the write.
Closing the client does not undo an applied change.

## API

In the table, `snap = client.read()` and `changes` is a dictionary of requested values.

| Call | Result |
| --- | --- |
| `connect(*, folder=None, write=False, backup_dir=None)` | Open a connection, read-only by default. Use `with` or call `close()`. |
| `demo(*, write=True)` | Create an isolated in-memory simulator without loading a DLL or writing backups. |
| `client.renderer` | Player name, PID, instance, monitor, GPU, version and simulation flag. |
| `client.read_only` | Whether the connection disallows writing. |
| `client.read()` | Fresh immutable snapshot with revision, displays, target and settings. |
| `snap[key]` | Current value: `bool`, `int`, `str`, or read-only `bytes`. |
| `snap.setting(key, display=None)` | Field metadata and constraints. Use `display` to inspect a different screen. |
| `snap.display(key)` | Find a display by exact ID or unique name. |
| `snap.find(query, display=None)` | Search paths and names by case-insensitive substring. |
| `snap.preview(changes)` | Validate the whole batch locally without writing. Returns only the differences. |
| `client.apply(changes, snapshot=snap)` | One `SetSettings` per changed batch. Returns the verified snapshot. |
| `client.undo()` | Undo the last nonempty apply in this session. |
| `client.undo_changes` | Before and after values for an undo confirmation dialog. |
| `client.temporary(changes, snapshot=snap)` | Temporary edit. The client attempts a restore on exit from `with`. |
| `client.last_backup` | Last verified backup directory or `None`. |

IDs and full paths are case-sensitive. Short IDs resolve only on the active
display and in global rendering, processing and scaling branches. Ambiguous
keys are rejected. Full paths, such as
`/root/rendering/basicRendering/autoQueueSize`, also allow inspecting inactive
or protected settings. `editable` describes the field; check
`client.read_only` separately. Only bounded integers, booleans and listed
choices can be changed. `hdrNits` requires `hdrMode == "toneMapMath"`.

If `snap.target` is `None`, check `snap.target_issue`: for example,
madVR may have marked a different, inactive display as its render target.
Read a particular monitor with
`snap.setting("hdrNits", display=client.renderer.monitor).value`.
Use the exact ID from `snap.displays` if multiple monitors share a name.
This does not change the target or enable writes. Reopen the video on the
intended display and reconnect before trying to edit again.

Use real booleans, e.g. `False`, not `0` or `"false"`. Inspect `kind`, `value`,
`default`, `domain`, `bounds`, `choices` and `read_only_reason` before editing.
Changes to `rendering`, `processing` and `scalingParent` affect every display.

## Examples with a player

Run these from the source directory containing `examples/`:

~~~powershell
python examples/read_live.py hdrNits
python examples/read_live.py hdrNits --display "Studio Display"
python examples/read_live.py ditheringAlgo
python examples/try_hdr.py 80
~~~

Replace `Studio Display` with the name or ID of your display. These commands do
not write. For a real 10-second trial, add `--test-display` with the exact ID
from the `active display` line to the last command. No write occurs if the
value is already 80.

## Write contract

- Pass a snapshot from this same client. An obsolete snapshot, another
  renderer, an ambiguous display or conflicting saved copies block the write.
  Checks reduce races; the renderer does not provide an atomic compare-and-swap.
- Live writes require a compatible persisted copy. Available live, file and
  HKCU data are backed up under `%LOCALAPPDATA%\madVR-AutoNet-Backups` or
  `backup_dir`. Treat backups, paths and device identifiers as private.
- A lost read may reconnect once. **SetSettings is never replayed.** The
  library checks the next revision, live payload and latest saved copies.
  Global settings affect every display. A successful readback does not prove
  a change is visible in the current video profile.
- A live temporary edit is a real persisted write followed by a second write to
  restore changed fields. Both restore and undo preserve independent edits
  and stop if another change conflicts with the same field. Do not close the player or kill the process during a
  trial. A failed entry or restore, a conflict, or a crash can leave changes
  in place. Verify actual settings before taking further action.
- Catch `MadVRError` for library failures. On `ConflictError` reload the
  editor. On `UnconfirmedWrite` or `RestoreError`, inspect the renderer and
  backups, **do not retry blindly**. Other errors: `TransportError`,
  `IdentityError`, `ReadOnlyError`, `SettingError`, `FormatError`.
- Use a worker thread for blocking calls in a GUI. Keep one client per
  renderer, collect slider changes locally, then commit the final batch.

## Development

~~~powershell
python -m pip install -e ".[tui]"
python -m unittest discover -s tests -v
python -m pip install build
python -m build
python build_tui.py
~~~

All automated tests use synthetic records and simulated transports. No madVR
binaries, real snapshots or player files are part of this project.
