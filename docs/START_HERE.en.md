# Your first session

[Home](../README.md#en) · [Русский](START_HERE.md) · [Keyboard guide](MADVR_TUI.en.md) · [Ask an AI assistant](AI.en.md) · [Python examples](../README.en.md)

Start with a simulated display. Next, connect to your player and check the
settings for your own display. You don't need to write code. This tool does
not install madVR, measure screen brightness or collect Ctrl+J playback statistics.

## 1. Try the program without a player

1. [Download madvr_tui.pyz](https://github.com/ttonych/madvr-autonet/releases/latest/download/madvr_tui.pyz). It's a Python application, not an installer. You don't need the source code or the `.whl` file. Don't unpack or double-click the file.
2. In File Explorer, open the folder containing the file. Type `powershell` in the address bar and press Enter. Run the following commands one at a time in that window.
3. Run `python --version`. You need Python 3.11 or newer. If the command isn't found, try `py -3 --version`. If that works, replace `python` with `py -3` in every command below. If neither works, install [64-bit Python for Windows](https://www.python.org/downloads/windows/) and reopen PowerShell.
4. Start the simulator:

~~~powershell
python .\madvr_tui.pyz --demo
~~~

**Expected result:** the top line shows `DEMO` and a simulated `Studio Display`.
The interface is in Russian. Use an English keyboard layout and press `H`.
You should see `120` next to `hdrNits`. That's the target for HDR tone mapping,
not a backlight control. The value is simulated.

To practise a temporary edit, select `hdrNits` in **DEMO**, press Enter, type
`90` and press Enter. Press `D` to review the draft. Press `T` and confirm with
`Y`. After 10 seconds it should return to `120`. Your player hasn't been
touched. Press `Q` to exit.

## 2. Connect without changing anything

Live access needs Windows x64, 64-bit Python and **madVR Build 210 x64**.
Open a video in your player. Make sure the player actually uses madVR rather
than its built-in renderer. Leave just that player running and run:

~~~powershell
python .\madvr_tui.pyz --inspect
~~~

Look for `"mode": "live"` in the report. The line `"read_only": true`
means the command can't write settings. Check `player` (the player process),
`monitor` (the display reported by madVR) and `target` (the display confirmed
in the settings). A positive `field_count` means the program read the settings.
The exact number varies by configuration.

If you see `"target_issue": null`, the display was identified. If you see an
error message instead, inspect the values but **don't edit them**. See
[troubleshooting](#problems). If everything matches, open the read-only menu:

~~~powershell
python .\madvr_tui.pyz --read-only
~~~

Look for `LIVE RO`. Press `H` and select `hdrNits` with the arrow keys. To
search all sections, press `/`, type `ditheringAlgo` and press Enter. On the
right, **В снимке** is the value at the last read, **По умолчанию** is the
default and **Допустимо** shows allowed values. None is a recommendation.
Press F5 to refresh. Press Esc to leave a field or search, then Q to exit.

## 3. Only if you want to change settings

Skip this step if you only want to look things up. Close madVR's own settings
dialog. Don't switch displays during a trial.

~~~powershell
python .\madvr_tui.pyz
~~~

| Action | What happens |
| --- | --- |
| Select a field, Enter, choose a value, Enter again | Add to your draft. No write yet. |
| `D` | Review the display, field and original value. |
| `X`, then `Y` | Discard all draft changes without writing. |
| `T`, then `Y` | Write for 10 seconds, then attempt to restore the originals. Esc starts the restore sooner. |
| `A`, then `Y` | Apply and keep all draft changes. Exiting does not undo them. |
| `U`, then `Y` | Undo the last apply while this session is still open. |

A successful trial clears the draft. Enter the edits again if you want to
keep them. `autoQueueSize` and `ditheringAlgo` affect all displays.
`hdrNits` belongs to one display and requires `hdrMode = toneMapMath`.
Don't change other settings just to unlock a field.

**Don't close the player or terminal during a trial.** A failure can prevent
restoration. Press F5 and check the fields. Press `L` to open the log. Backups
are under `%LOCALAPPDATA%\madVR-AutoNet-Backups`. Don't overwrite
`settings.bin` with a backup or send backups to a chat.

<a id="problems"></a>

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `can't open file` | Run `dir *.pyz`. If the file isn't listed, reopen PowerShell in the download folder. |
| `No local madVR renderer` | Play a video first. Check which renderer the player is using. |
| `Unsupported madVR Build 210 file` or `Cannot read madVR installation` | Check version and architecture. Specify the actual folder, e.g. `python .\madvr_tui.pyz --inspect --folder "D:\Video\madVR"`. Don't disable file verification. |
| `"target": null`, `render_target is inactive` | The display couldn't be confirmed. Reopen the video on the intended screen and restart the tool. Don't edit until the issue clears. |
| `LIVE RO` or Enter won't open an editor | The session is read-only or the setting is protected. Check the field details and press `L` for the log. |
| Multiple `hdrNits` results | Each display has its own field. Use `H` in the menu. In `--inspect hdrNits`, look for the display name and `"is_target": true`. If none match, don't guess. |
| `Q` doesn't quit | Leave the search box or editor with Esc, then press Q on an English keyboard layout. Don't close the window during a trial. |
| `ConflictError` or `Settings have changed` | Press F5 to reload. Compare the new data before drafting another edit. |
| A write or restore wasn't confirmed | Don't send it again. Reread the fields and check them in madVR's own settings. |
| The value changed but the picture didn't | The current profile or mode might not use this setting. A readback doesn't prove a visual effect. |

Use Ctrl+F to find a field ID in the [settings reference (Russian)](MADVR_AUTONET_SETTINGS.md).
For help interpreting the report, try the [sample AI prompt](AI.en.md).
