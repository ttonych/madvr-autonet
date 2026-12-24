# Keyboard guide to madVR settings

[First session](START_HERE.en.md) · [Русский](MADVR_TUI.md) · [AI guide](AI.en.md) · [Python](../README.en.md) · [Protocol (Russian)](MADVR_AUTONET_PROTOCOL.md)

The TUI is a keyboard-driven program in a terminal, not a player plug-in.
The menu is in Russian. Live use requires 64-bit Windows, 64-bit Python 3.11
or later and madVR Build 210 x64. The demo only requires Python.

[Download madvr_tui.pyz](https://github.com/ttonych/madvr-autonet/releases/latest/download/madvr_tui.pyz).
It includes the interface dependencies and setting descriptions. Open
PowerShell in the download folder. A window of at least 100 columns by 28 rows works best.

## First run

Start with `python .\madvr_tui.pyz --demo`. Look for `DEMO` and `Studio Display` at
the top. Press `H` to see `hdrNits` set to `120`. It's a sample, not a recommended
setting. Press `Q` to quit.

## Inspect your player

Play a video using madVR. Run:

~~~powershell
python .\madvr_tui.pyz --read-only
~~~

Check the player name, PID and display at the top. `LIVE RO` means read-only.
Press `H` for the active display's HDR settings. Alternatively, press `/`,
type `hdrNits` and press Enter to jump to the matching field. Press F5 to
request fresh settings; there is no background polling.

| On screen | Meaning |
| --- | --- |
| В снимке | Current value at the last read |
| По умолчанию | Default, not a recommendation |
| Допустимо | Allowed range or options |
| Черновик | Pending edits, not yet sent |
| Новое | Value being entered |
| Только чтение | Read-only |
| Не удалось подтвердить экран | Could not confirm the target display. Press L for details. |
| Применить и сохранить? | Apply and keep changes? |
| Проверить 10 секунд и вернуть? | Test for 10 seconds and try to restore? |
| Откатить последнее применение? | Undo the last application? |

When the target isn't confirmed, `H` may still show an active display matching
the monitor name **for inspection only**. Different displays have separate
`hdrNits` entries. See [troubleshooting](START_HERE.en.md#problems).

For a custom installation, replace this path with yours:

~~~powershell
python .\madvr_tui.pyz --folder "D:\Video\madVR" --read-only
~~~

The demo uses 11 synthetic settings in memory. The live connection is local
only. The tool looks up the registered filter or the Program Files directory
and checks the Build 210 files `madVR64.ax` and `madHcNet64.dll`.
It won't silently switch to the simulator if the renderer is missing.

## Get a report without the menu

~~~powershell
python .\madvr_tui.pyz --inspect
python .\madvr_tui.pyz --inspect hdrNits
python .\madvr_tui.pyz --demo --inspect ditheringAlgo
~~~

Each command reads once, prints JSON and exits. With no query you get connection
status. With a query you get matches by field name or path on all displays.
Check `is_target` for display-specific settings. It's `null` for global fields.
This report is different from the full local export via `E`.

## Practise in the simulator

1. Run `--demo`. Press `H`, select `hdrNits`, press Enter, type `90` and press Enter. You've only made a draft.
2. Press `/`, type `autoQueueSize`, press Enter to go to it, then Enter again to edit. Change the option with an arrow key and press Enter.
3. Press `D` to review both changes. Press `T`, check the paths and values, then confirm with `Y`. The tool tries to restore the previous values after 10 seconds. Esc during the countdown starts the restore sooner.
4. The trial clears the draft. Repeat the two edits in the same session. Instead of `T`, use `A` then `Y` to apply both. Use `U` then `Y` to undo the last apply.

## Change settings in the player

Exit the simulator. Play a video using madVR. Only if you intend to edit, run
the program **without options**:

~~~powershell
python .\madvr_tui.pyz
~~~

Check the display and player. Draft your own changes and review every row
before confirming. Don't treat demo values as recommendations. The whole
batch is sent in one `SetSettings`.

In `LIVE`, a trial and its restore are both real writes. Keep the terminal and
player open until verification finishes. Closing the tool does not undo
changes you applied. Before writing, the tool checks the snapshot and saves
backups in `%LOCALAPPDATA%\madVR-AutoNet-Backups`. A failure or conflict can
prevent restoration. Check the log and reread the settings.

You can change booleans, bounded integers and listed choices on the active
display or in `rendering`, `processing` and `scalingParent`. Those three
branches affect all displays. `hdrNits` requires `toneMapMath`. Other displays,
protected and binary fields, free text and ambiguous paths are read-only.

## Keys

Use an English keyboard layout. Leave search or edit mode with Esc before using letter shortcuts.

| Key | Action |
| --- | --- |
| ↑ ↓, PgUp / PgDn, Home / End | Select a row |
| Enter or → / Esc or ← | Open / go back |
| G, H, Tab | Root, HDR of active screen, page through details |
| / | Search by path, name, ID or Russian description |
| Enter in editor, Esc | Add to draft, cancel input |
| D, Del, X | Show draft, remove one edit, clear draft |
| T, A, U | 10-second trial, apply, undo last apply |
| Y / N | Confirm / cancel |
| E | Export selected field to `madvr_field_*.json` in the current directory |
| F5, L, F1, Q | Refresh, log, help, quit |

Full JSON exports and backups may contain device IDs and other private data.
Check their contents before sharing.

## Run from source

From the folder containing `pyproject.toml`:

~~~powershell
python -m pip install ".[tui]"
python -m madvr_tui --demo
python -m unittest discover -s tests
python build_tui.py
~~~

After installation, `madvr-tui` is also available. To run directly from source
with `prompt_toolkit==3.0.52` already installed, use `python .\src\madvr_tui.py --demo`.
Tests use simulated data. The build creates `dist\madvr_tui.pyz` with the
library, terminal editor and [settings reference (Russian)](MADVR_AUTONET_SETTINGS.md).
It contains no madVR binaries or personal settings.
