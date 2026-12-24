# madvr-autonet: библиотека Python

[На главную](README.md#ru) · [English](README.en.md) · [Клавиши](docs/MADVR_TUI.md) · [Для ИИ](docs/AI.md)

Эта библиотека позволяет читать и менять настройки madVR из вашего приложения.
Если вам нужно только посмотреть или изменить параметры, откройте [программу для терминала](docs/START_HERE.md). Устанавливать библиотеку не нужно.

## Как это устроено

Библиотека связывается с запущенным madVR через AutoNet. Она не управляет
кнопками плеера и не записывает данные напрямую в реестр или `settings.bin`.
Для самой библиотеки достаточно Python. Проект неофициальный.

| Термин | Простыми словами |
| --- | --- |
| madVR | Компонент плеера, который обрабатывает и выводит видео. |
| AutoNet | Канал связи с работающим madVR. Этому клиенту нужен плеер на том же ПК. |
| Клиент (`client`) | Открытое подключение к одному экземпляру madVR или к симулятору. |
| Снимок (`snapshot`) | Все настройки на момент чтения, не скриншот. Сам не обновляется. |
| Ревизия (`revision`) | Номер состояния настроек, а не версия программы. После записи обычно растёт на единицу. |
| Поле, ID, путь | Например, `hdrNits` обозначает параметр яркости HDR. Полный путь указывает ещё и дисплей, к которому он относится. |
| Цель (`target`) | Экран, для которого клиент подтвердил совпадение имени и признаков активности. |
| Пресет | Ваш словарь изменений. Это не переключение встроенного профиля madVR. |
| `GetSettings` / `SetSettings` | Получить весь снимок / передать изменённый снимок. Приложению не нужно собирать его вручную. |

## Установка

Нужен Python 3.11 или новее. Для подключения к плееру нужны Windows x64,
64-разрядный Python и madVR Build 210 x64. Для симулятора плеер не нужен.

**Вариант A: исходники.** Распакуйте [архив исходного кода](https://github.com/ttonych/madvr-autonet/archive/refs/heads/main.zip). В папке с `pyproject.toml` откройте PowerShell и выполните:

~~~powershell
python -m pip install .
~~~

**Вариант Б: готовая библиотека.** Скачайте [файл .whl версии 0.2.0](https://github.com/ttonych/madvr-autonet/releases/download/v0.2.0/madvr_autonet-0.2.0-py3-none-any.whl). Из папки с файлом выполните:

~~~powershell
python -m pip install .\madvr_autonet-0.2.0-py3-none-any.whl
~~~

Проверка установки без плеера для обоих вариантов:

~~~powershell
python -m madvr_tui --demo --inspect hdrNits
~~~

Ожидаемый результат: `"mode": "demo"` и `"value": 120`. Из папки исходников
можно также запустить `python examples/preset.py`. Пример покажет 80 после
применения, 120 после отмены, 60 во время пробы и снова 120 после возврата.
В файл `.whl` папка `examples/` не входит.

Для интерактивного меню выполните из папки исходников две команды.
Для JSON-отчёта и Python API это дополнение не нужно.

~~~powershell
python -m pip install ".[tui]"
python -m madvr_tui --demo
~~~

## Чтение настроек плеера

Откройте видео через madVR. Запустите этот пример из файла, например
`python check_player.py`. Он не меняет настройки.

~~~python
from madvr_autonet import MadVRError, connect


def main():
    try:
        with connect() as client:
            snap = client.read()
            print(client.renderer.player, client.renderer.pid, client.renderer.monitor)
            print("Ревизия:", snap.revision, "Полей:", len(snap.settings))
            for item in snap.find("hdrNits"):
                print(item.path, item.value, item.bounds, item.read_only_reason)
            if snap.target:
                print("Активный экран:", snap.target.name, snap["hdrNits"])
                print("Дизеринг:", snap.setting("ditheringAlgo").choices)
            else:
                print("Запись заблокирована:", snap.target_issue)
    except MadVRError as error:
        print(error)


if __name__ == "__main__":
    main()
~~~

Запускайте программу из файла с проверкой `if __name__ == "__main__"`:
для DLL создаётся отдельный процесс. Не называйте свой файл
`madvr_autonet.py` и не размещайте рядом одноимённый скрипт: он перекроет импорт.
Для упакованного Windows-приложения вызовите `multiprocessing.freeze_support()`
в точке входа. В GUI выполняйте блокирующие операции в рабочем потоке.

По умолчанию `connect()` разрешает только чтение. Папка madVR определяется по
регистрации фильтра или через Program Files. Другой каталог задаётся через
`connect(folder=r"D:\Video\madVR")`. Библиотека проверяет контрольные суммы
известных файлов Build 210, не ищет плееры по сети и не переходит на симулятор
при ошибке. Оставьте открытым только нужный плеер и проверьте PID и экран.

## Проба без плеера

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

Чтобы работать с реальными настройками, вместо `demo()` используйте
`connect(write=True)` внутри функции `main()`, как в примере чтения.
`client.apply({"hdrNits": 80}, snapshot=original)` меняет один параметр.
Словарь с несколькими правками отправляется одним `SetSettings`.
Повторная отправка тех же значений без изменений не вызывает записи.
При закрытии применённые настройки остаются.

## API

В таблице `snap = client.read()`, а `changes` обозначает словарь новых значений.

| Вызов | Результат |
| --- | --- |
| `connect(*, folder=None, write=False, backup_dir=None)` | Открыть подключение, по умолчанию только для чтения. Используйте `with` или вызовите `close()`. |
| `demo(*, write=True)` | Создать независимый симулятор в памяти без DLL и файлов резервных копий. |
| `client.renderer` | Имя плеера, PID, экземпляр, экран, GPU, версия и признак симуляции. |
| `client.read_only` | Запрещена ли запись в этом соединении. |
| `client.read()` | Свежий неизменяемый снимок с ревизией, экранами, целью и настройками. |
| `snap[key]` | Текущее значение: `bool`, `int`, `str` или `bytes` (только чтение). |
| `snap.setting(key, display=None)` | Карточка поля с типом и ограничениями. С помощью `display` можно посмотреть другой экран. |
| `snap.display(key)` | Найти экран по точному ID или уникальному имени. |
| `snap.find(query, display=None)` | Найти поля по части пути или имени без учёта регистра. |
| `snap.preview(changes)` | Проверить весь пакет локально, без записи. Вернуть только отличия. |
| `client.apply(changes, snapshot=snap)` | Один `SetSettings` на пакет изменений. Вернуть проверенный снимок. |
| `client.undo()` | Отменить последнее непустое применение в этом сеансе. |
| `client.undo_changes` | Исходные и применённые значения для окна подтверждения отката. |
| `client.temporary(changes, snapshot=snap)` | Временная запись. При выходе из `with` клиент пытается вернуть прежние значения. |
| `client.last_backup` | Папка последней резервной копии или `None`. |

Полные пути и короткие ID чувствительны к регистру. Короткий ID ищется только
на активном экране и в общих ветвях. Если совпадений несколько, укажите точный
путь из `item.path`, например `/root/rendering/basicRendering/autoQueueSize`.
По полному пути можно прочитать и защищённое поле. Для редактора проверяйте
и `item.editable`, и `not client.read_only`.

Если `snap.target is None`, проверьте `snap.target_issue`. Возможно, madVR
указывает на неактивный экран. Для просмотра по имени используйте
`snap.setting("hdrNits", display=client.renderer.monitor).value`.
При одинаковых именах укажите ID из `snap.displays`. Такой выбор не разрешает
запись. Откройте видео заново на нужном экране и переподключитесь.

Проверьте `kind`, `value`, `default`, `domain`, `bounds`, `choices` и
`read_only_reason`. Записываются только допустимые целые, логические значения
и варианты из списка. Передавайте `False`, а не строку `"false"` или число `0`.
Для `hdrNits` необходим режим `toneMapMath`. Ветви `rendering`, `processing`
и `scalingParent` общие для всех дисплеев.

## Примеры с плеером

Эти команды выполняются из корня исходников, где есть папка `examples`:

~~~powershell
python examples/read_live.py hdrNits
python examples/read_live.py hdrNits --display "Studio Display"
python examples/read_live.py ditheringAlgo
python examples/try_hdr.py 80
~~~

Вместо `Studio Display` укажите имя или ID своего дисплея. Эти команды
ничего не записывают. Для реальной пробы на 10 секунд к последней
команде добавьте `--test-display` с точным ID из строки `active display`.
Если исходная яркость уже 80 нит, записи не будет.

## Ошибки и резервные копии

Храните черновик в приложении, не отправляйте каждое движение ползунка.
Перед каждой реальной записью проверяются снимок из этого же сеанса и
новейшие сохранённые копии. Более старый файл допустим, если реестр актуален.
Возможна гонка между последней проверкой и отправкой: атомарной проверки
ревизии на стороне madVR нет. Копии сохраняются в
`%LOCALAPPDATA%\madVR-AutoNet-Backups` или в заданный `backup_dir`.
Последний каталог доступен как `client.last_backup`. Не публикуйте резервные
копии и идентификаторы устройств.

`undo()` и `temporary()` возвращают только изменённые поля, сохраняя независимые
правки. Если кто-то изменил то же поле, возврат блокируется. Проба на реальном
плеере означает две записи: применение и попытку вернуть прежние значения.
При ошибке входа в блок, сбое или принудительном завершении возврат не
гарантирован. Не закрывайте плеер до проверки результата.

Общий класс ошибок: `MadVRError`. При `ConflictError` перечитайте дерево.
`SettingError` указывает на ошибку поля, `IdentityError` на смену цели,
`TransportError` на проблему подключения, `ReadOnlyError` на запрет записи,
`FormatError` на неподдерживаемые данные. После потери ответа библиотека
повторяет только чтение. При `UnconfirmedWrite` или `RestoreError` проверьте
реальные значения и копии вручную. Не повторяйте запись вслепую.
Проверка через `GetSettings` подтверждает значения, а не визуальный эффект.

## Разработка

~~~powershell
python -m pip install -e ".[tui]"
python -m unittest discover -s tests -v
python -m pip install build
python -m build
python build_tui.py
~~~

Все автоматические тесты используют вымышленные настройки и имитацию подключения.
Бинарники madVR, реальные снимки и файлы плееров не входят в проект.
