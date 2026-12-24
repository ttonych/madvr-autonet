# madvr-autonet

[Русский](#ru) · **[English](#en)**

<a id="ru"></a>

## Русский

**madvr-autonet** позволяет просматривать и менять настройки madVR во время воспроизведения видео. Например, вы можете узнать, какая целевая яркость задана для обработки HDR на вашем экране. Писать код не нужно.

**[Скачать madvr_tui.pyz](https://github.com/ttonych/madvr-autonet/releases/latest/download/madvr_tui.pyz)** · [Пошаговая инструкция](docs/START_HERE.md) · [Все файлы выпуска](https://github.com/ttonych/madvr-autonet/releases/latest)

Это неофициальная программа с русским меню в терминале. Для знакомства нужен только **Python 3.11 или новее**. Для работы с вашим плеером нужны **Windows x64, 64-разрядный Python и madVR Build 210 x64** на одном компьютере.

### 1. Попробуйте без плеера

Скачайте один файл `madvr_tui.pyz`. Не распаковывайте его. В Проводнике откройте папку с файлом, введите `powershell` в адресной строке и нажмите Enter. В открывшемся окне выполните:

~~~powershell
python .\madvr_tui.pyz --demo
~~~

Переключитесь на английскую раскладку и нажмите `H`. В режиме `DEMO` вы увидите вымышленный экран `Studio Display` и `hdrNits` со значением `120`. Это пример, не измерение яркости и не рекомендация. Нажмите `Q` для выхода.

### 2. Посмотрите свои настройки

Откройте видео в плеере, который использует madVR, и оставьте его запущенным. В том же окне PowerShell выполните:

~~~powershell
python .\madvr_tui.pyz --read-only
~~~

Метка `LIVE RO` означает, что вы подключены к плееру **только для чтения**. Сверьте плеер и экран в верхней строке. Нажмите `H` и стрелками выберите `hdrNits`. Текущее значение указано справа в строке **«В снимке»**. Для поиска других параметров нажмите `/`, для обновления данных нажмите `F5`.

Если программа не запускается или не может подтвердить экран, откройте [разбор ошибок](docs/START_HERE.md#problems).

### 3. Выберите следующую задачу

| Хочу… | Что открыть |
| --- | --- |
| Попробовать изменение на 10 секунд, сохранить или отменить его | [Управление с клавиатуры](docs/MADVR_TUI.md) |
| Попросить ИИ объяснить мои настройки | [Готовый запрос и отчёт без записи](docs/AI.md) |
| Понять, что означает параметр | [Справочник 444 параметров](docs/MADVR_AUTONET_SETTINGS.md) |
| Встроить управление в своё приложение | [Библиотека Python](README.ru.md) · [Примеры](examples/) |
| Разобраться, как устроен обмен данными | [Протокол AutoNet](docs/MADVR_AUTONET_PROTOCOL.md) |

**Перед изменением настроек:** запуск без параметров открывает редактор. В режиме `LIVE` даже проба меняет настройки madVR, а затем программа пытается вернуть прежние значения. Не закрывайте плеер и терминал до проверки возврата.

---

<a id="en"></a>

## English

Use **madvr-autonet** to view and change madVR settings while a video is playing. For example, you can check the target brightness madVR uses for HDR tone mapping on your display. No coding required.

**[Download madvr_tui.pyz](https://github.com/ttonych/madvr-autonet/releases/latest/download/madvr_tui.pyz)** · [Step-by-step guide](docs/START_HERE.en.md) · [All release files](https://github.com/ttonych/madvr-autonet/releases/latest)

This unofficial tool has a Russian-language terminal menu. The demo only needs **Python 3.11 or later**. Connecting to a player requires **Windows x64, 64-bit Python and madVR Build 210 x64** on the same computer.

### 1. Try it without a player

Download just `madvr_tui.pyz`. Do not unpack it. In File Explorer, open the folder containing the file, type `powershell` in the address bar and press Enter. In the window that opens, run:

~~~powershell
python .\madvr_tui.pyz --demo
~~~

Use an English keyboard layout and press `H`. In `DEMO` mode you should see a simulated `Studio Display` with `hdrNits` set to `120`. This is a sample value, not a brightness measurement or a recommendation. Press `Q` to quit.

### 2. View your own settings

Start a video in a player that uses madVR and leave it running. In the same PowerShell window, run:

~~~powershell
python .\madvr_tui.pyz --read-only
~~~

The `LIVE RO` label means you are connected to the player in **read-only mode**. Check the player and display names at the top. Press `H` and use the arrow keys to select `hdrNits`. Look for **“В снимке”** (current value) on the right. Press `/` to search for other settings or `F5` to refresh.

If the program won't start or can't confirm the display, see [troubleshooting](docs/START_HERE.en.md#problems).

### 3. Choose your next task

| I want to… | Open |
| --- | --- |
| Test a change for 10 seconds, keep it or undo it | [Keyboard guide](docs/MADVR_TUI.en.md) |
| Ask an AI assistant to explain my settings | [Sample prompt and read-only report](docs/AI.en.md) |
| Look up a setting | [Reference for 444 settings (Russian)](docs/MADVR_AUTONET_SETTINGS.md) |
| Integrate madVR controls into an app | [Python library](README.en.md) · [Examples](examples/) |
| Understand how the data is exchanged | [AutoNet protocol (Russian)](docs/MADVR_AUTONET_PROTOCOL.md) |

**Before editing:** running without arguments opens the editor. In `LIVE` mode even a temporary test changes real madVR settings, then attempts to restore the previous values. Keep the player and terminal open until the restore has been verified.
