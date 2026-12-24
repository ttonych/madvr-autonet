# madvr-autonet

**[Начать с нуля](docs/START_HERE.md) · [Скачать программу](https://github.com/ttonych/madvr-autonet/releases/latest) · [Для ИИ](docs/AI.md) · [Python на русском](README.ru.md)**

Посмотрите, какие настройки использует ваш madVR. Например, найдите яркость
HDR для конкретного экрана, сравните её со значением по умолчанию или попробуйте
изменение на 10 секунд. Писать код не обязательно.

| Что вы хотите сделать? | Куда перейти |
| --- | --- |
| Впервые запустить программу и ничего не менять | [Пошаговая инструкция с проверкой результата](docs/START_HERE.md) |
| Передать задачу ИИ | [Готовый запрос и команды без записи](docs/AI.md) |
| Найти поле, проверить изменение или вернуть настройки | [Клавиши и режимы терминала](docs/MADVR_TUI.md) |
| Понять значение параметра | [Справочник 444 полей](docs/MADVR_AUTONET_SETTINGS.md) |
| Написать своё приложение | [Python-библиотека](README.ru.md) и [примеры](examples/) |
| Реализовать подключение на другом языке | [Протокол AutoNet и формат настроек](docs/MADVR_AUTONET_PROTOCOL.md) |

**Первый запуск:** скачайте только `madvr_tui.pyz` из **Releases → Assets**.
Откройте PowerShell в папке загрузки. Нужен Python 3.11 или новее.

~~~powershell
python .\madvr_tui.pyz --demo
~~~

Нажмите латинскую `H`. Если видите `Studio Display` и `hdrNits = 120`,
учебный режим работает. `Q` закрывает программу. Теперь откройте видео
с madVR Build 210 x64 на Windows и запустите **только просмотр**:

~~~powershell
python .\madvr_tui.pyz --read-only
~~~

В режиме `LIVE` проба и возврат являются реальными записями.
При ошибке или отсутствии цели смотрите [что проверить](docs/START_HERE.md#problems).

## English: quick start

Read and edit the settings of a **running local madVR renderer** from Python.
The core library and read-only JSON report need no runtime dependencies.
The optional keyboard editor has a Russian interface. The project does not
write directly to the registry or `settings.bin`. It is independent and
experimental, not an official madVR API.

Download **madvr_tui.pyz** from [Releases](https://github.com/ttonych/madvr-autonet/releases/latest).
From the download folder, run one command at a time:

~~~powershell
python .\madvr_tui.pyz --demo
python .\madvr_tui.pyz --inspect hdrNits
python .\madvr_tui.pyz --read-only
~~~

The first opens a simulation. Press H for HDR and Q to quit. The second
reports live values as JSON, without writing. The third opens the live
read-only browser. Search with / and press Enter to jump to a field.
Check the player, monitor and target before editing. Only run without
flags if you intend to edit. T tests for 10 seconds, A applies and U undoes
the last batch. Confirm with Y. A live test writes real settings.

## Install

Python 3.11+. Live access requires Windows x64, 64-bit Python, an installed
madVR Build 210 x64 and an active player using it. The included in-memory
renderer works without Windows, a player or any madVR files.

From a source checkout:

~~~powershell
python -m pip install .
python examples/preset.py
python examples/read_live.py hdrNits
~~~

For the optional terminal editor, run `python -m pip install ".[tui]"`
from the checkout and then `python -m madvr_tui --demo`.
Alternatively, install the library wheel from the release download folder:

~~~powershell
python -m pip install .\madvr_autonet-0.2.0-py3-none-any.whl
~~~

Run applications from a file, not from stdin. Guard the entry point: the
Windows DLL runs in a spawned worker process. Do not name your script
`madvr_autonet.py` as that would shadow the package.

## Read the current player

~~~python
from madvr_autonet import connect


def main():
    with connect() as client:
        snapshot = client.read()
        print(client.renderer.player, client.renderer.monitor, snapshot.revision)
        for field in snapshot.find("hdrNits"):
            print(field.path, field.value, field.bounds)
        if snapshot.target:
            print("Active display:", snapshot.target.name, snapshot["hdrNits"])
        else:
            print("Writes blocked:", snapshot.target_issue)


if __name__ == "__main__":
    main()
~~~

`connect()` is read-only. It uses the registered filter directory or the
default Program Files location. Override with `connect(folder=r"D:\Video\madVR")`.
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

The simulator is synthetic. For live writes explicitly use `connect(write=True)`
in a guarded entry point. See [try_hdr.py](examples/try_hdr.py): passing a
number alone only previews the edit. A real 10-second trial requires the
exact active display ID via `--test-display`.

## API

| Call | Result |
| --- | --- |
| `connect(*, folder=None, write=False, backup_dir=None)` | A synchronous client. Use as a context manager or call `close()`. |
| `demo(*, write=True)` | Isolated in-memory client. Never opens the DLL or writes backup files. |
| `client.renderer` | Player name, PID, instance, monitor, GPU, version and simulation flag. |
| `client.read()` | Fresh immutable `Snapshot` with revision, displays, target and settings. |
| `snapshot[key]` | Typed value: `bool`, `int`, `str`, or read-only `bytes`. |
| `snapshot.setting(key)` | Field ID, path, name, kind, value, default, domain, bounds, choices, editable and read_only_reason. |
| `snapshot.display(key)` | Inspect a display by exact ID or unique name. |
| `snapshot.find(query, display=None)` | Case-insensitive substring search in paths and names across all displays or one screen. |
| `snapshot.preview(changes)` | Local validation and a tuple of changes. No I/O or writes. |
| `client.apply(changes, snapshot=s)` | One verified SetSettings per changed batch. Returns the new snapshot. No automatic undo on close. |
| `client.undo()` | Reverts just the last successful nonempty apply in this session. |
| `client.undo_changes` | Last reversible batch in its original direction, for confirmation dialogs. |
| `client.temporary(changes, snapshot=s)` | Context manager. Attempts a verified restore on exit, including on an exception in the block. |
| `client.last_backup` | Directory of the latest pre-write backup, if any. |

IDs and full paths are case-sensitive. Short IDs resolve only on the active
display and in global rendering, processing and scaling branches. Ambiguous
keys are rejected. Full paths, such as
`/root/rendering/basicRendering/autoQueueSize`, also allow inspecting inactive
or protected settings. `editable` describes the field; check
`client.read_only` separately. Only bounded integers, booleans and listed
choices can be changed. `hdrNits` requires `hdrMode == "toneMapMath"`.

If `snapshot.target` is `None`, check `snapshot.target_issue`: for example,
madVR may have marked a different, inactive display as its render target.
Read a particular monitor with
`snapshot.setting("hdrNits", display=client.renderer.monitor).value`.
Use the exact ID from `snapshot.displays` if multiple monitors share a name.
This does not change the target or enable writes. Reopen the video on the
intended display and reconnect before trying to edit again.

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
- A temporary edit is a real persisted write followed by a second write to
  restore changed fields. Do not close the player or kill the process during a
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
