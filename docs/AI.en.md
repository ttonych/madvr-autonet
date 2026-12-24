# Get help from an AI assistant

[First session](START_HERE.en.md) · [Русский](AI.md) · [Keyboard guide](MADVR_TUI.en.md) · [Python](../README.en.md) · [Settings (Russian)](MADVR_AUTONET_SETTINGS.md) · [Protocol (Russian)](MADVR_AUTONET_PROTOCOL.md)

## Sample prompts

Replace the task in this prompt with your own question:

> Help me understand madVR. My task is to find the current hdrNits value and
> the display it belongs to. Read https://github.com/ttonych/madvr-autonet/blob/main/docs/AI.en.md
> if you have access to GitHub. Use read-only commands. If you can't access my
> Windows computer, give me one PowerShell command and wait for the output.
> Don't substitute simulated data for my settings. Explain what you verified,
> what you're inferring and what remains unknown. Don't change anything, start
> a trial or ask for a backup.

For developers:

> I want to add madVR controls to my Python app. Read README.en.md, docs/AI.en.md
> and examples/preset.py at https://github.com/ttonych/madvr-autonet. Show me
> how to read, validate and batch-edit settings. Implement and test edits only
> with demo(). Don't connect to a real player for writing. Explain how to
> distinguish a failure before sending from an unconfirmed write.

## If the assistant can't access your computer

Access to GitHub only gives the assistant access to the code, not your display
or player. You can run the [standalone program](START_HERE.en.md) yourself.
Play a video through madVR. In the folder with `madvr_tui.pyz`, run **one**
of the following commands:

| Question | PowerShell command |
| --- | --- |
| Is the player connected and the display identified? | `python .\madvr_tui.pyz --inspect` |
| Which HDR mode is selected? | `python .\madvr_tui.pyz --inspect hdrMode` |
| What is the HDR tone mapping target? | `python .\madvr_tui.pyz --inspect hdrNits` |
| Is automatic queue sizing enabled? | `python .\madvr_tui.pyz --inspect autoQueueSize` |
| Which dithering algorithm is set? | `python .\madvr_tui.pyz --inspect ditheringAlgo` |
| No player: what would a simulated report look like? | `python .\madvr_tui.pyz --demo --inspect hdrNits` |

These commands are read-only. Review the output before sharing it. It can
contain player and monitor names. If necessary, replace names consistently
with e.g. “Display A” and “Display B”. Don't send `settings.bin`, registry
data, backups, EDID, full exports made with `E`, personal paths or credentials.

### How to interpret a report

A shortened example from the **simulator**:

~~~json
{
  "mode": "demo",
  "read_only": true,
  "monitor": "Studio Display",
  "target": "Studio Display",
  "target_issue": null,
  "matches": [
    {"id": "hdrNits", "display": "Studio Display", "is_target": true,
     "value": 120, "default": 120, "bounds": [20, 10000]}
  ]
}
~~~

A correct interpretation: “The simulated Studio Display has a 120-nit target.
This isn't a brightness measurement or a recommendation. We don't know your
real settings yet.”

## For assistants with computer access

1. Identify the goal: explain a setting, read it, prepare code or change a specific value. Start read-only. For an installed package replace `python .\madvr_tui.pyz` with `python -m madvr_tui`. From source use `python .\src\madvr_tui.py`.
2. Check `mode`. Only `live` represents a running madVR. Report the player, monitor and revision. `read_only: true` describes the command; `read_only_reason` describes a field restriction. Seeing data doesn't mean permission to edit it.
3. Check `target_issue`. If the target is missing or inconsistent, don't change **even global** values. Inspect a particular display by name or ID. Never choose the first match automatically.
4. For display-specific fields look for `is_target: true`. For global fields `display` and `is_target` are `null`. Searches are substring matches; check the exact `id`. Read `value` for the current setting, `default` for its default, `bounds` and `choices` for allowed values, not recommendations. `omitted` means the report left the value out deliberately.
5. Look up the ID in the [settings table (Russian)](MADVR_AUTONET_SETTINGS.md). For `hdrNits` check `hdrMode` on the same display. A readback can verify a value, not a visual effect or playback performance.
6. Before changing live settings, show the display, scope, old and new values, duration and restoration plan. Get explicit confirmation. Both `T` and `temporary()` write real settings. Don't bypass version, ID, snapshot or backup checks.
7. Read again after a confirmed operation. Don't automatically resend a failed request or one with a lost response. If a restore wasn't verified, say so and identify the fields to inspect.

## Where to look in the code

| Task | File |
| --- | --- |
| Public Python API | [client.py](../src/madvr_autonet/client.py) and [model.py](../src/madvr_autonet/model.py) |
| Terminal commands and JSON report | [madvr_tui.py](../src/madvr_tui.py) |
| Connection, timeout and read retry | [_transport.py](../src/madvr_autonet/_transport.py) |
| Snapshot, backups and verification | [_codec.py](../src/madvr_autonet/_codec.py) and [_writes.py](../src/madvr_autonet/_writes.py) |
| Offline testing | [Tests](../tests/) and [preset example](../examples/preset.py) |

Use public `connect()`, `demo()`, `Client` and `Snapshot` in applications,
not private modules. Run `python -m pip install -e ".[tui]"`, then
`python -m unittest discover -s tests -v`. Tests must not access a real player.
