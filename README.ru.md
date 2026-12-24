# madvr-autonet: Python-библиотека для madVR

Неофициальная библиотека для работы с настройками запущенного локального madVR
через AutoNet. Интерфейс плеера не автоматизируется, прямой записи в
`settings.bin` и реестр нет. Зависимостей времени выполнения, кроме Python, нет.

## Установка

Нужен Python 3.11 или новее. Реальное подключение: Windows x64, Python x64,
установленный madVR Build 210 x64 и открытое видео с этим рендерером.
Установите библиотеку из папки проекта:

~~~powershell
python -m pip install .
~~~

Или установите один готовый файл:

~~~powershell
python -m pip install .\dist\madvr_autonet-0.1.0-py3-none-any.whl
~~~

Проверить без плеера: `python examples/preset.py`. Все данные симулятора
вымышлены, его настройки исчезают при закрытии.

## Чтение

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

## Пример для своего приложения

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

- `snap.settings` содержит все поля, `snap.displays` все экраны, `snap.target` активный экран или `None`.
- Если `snap.target is None`, причину покажет `snap.target_issue`. Например, флаг `render_target` иногда стоит у неактивного экрана. Прочитать яркость по имени можно через `snap.setting("hdrNits", display=client.renderer.monitor).value`. При одинаковых именах укажите ID из `snap.displays`. Такой выбор не разрешает запись. Для повторной проверки откройте видео заново на нужном экране и переподключитесь.
- `snap["hdrNits"]` возвращает значение, `snap.setting("hdrNits")` карточку поля. Ключи чувствительны к регистру.
- `snap.find("hdr")` ищет без учёта регистра на всех дисплеях. Короткий ID разрешается только на активном дисплее и в общих ветвях. При неоднозначности укажите точный путь из `item.path`.
- У поля есть `id`, `name`, `kind`, `value`, `default`, `domain`, `bounds`, `choices`, `editable` и `read_only_reason`. Для доступности редактора проверяйте также `not client.read_only`.
- Записываются только допустимые целые, логические значения и варианты из списка. Передавайте `False`, а не строку `"false"` или число `0`. Для `hdrNits` необходим `toneMapMath`. Ветви `rendering`, `processing` и `scalingParent` общие для дисплеев.
- `snap.preview(preset)` проверяет весь пакет без обращения к плееру. Храните черновик в приложении, не отправляйте каждое движение ползунка.
- `client.undo()` возвращает только поля последнего применения за текущий сеанс. Независимые правки сохраняются. При конфликте с ручным изменением откат блокируется.
- `client.temporary(...)` делает реальную запись, затем при выходе из блока пытается вернуть прежние значения, даже если внутри возникло исключение. При ошибке входа в блок, сбое или принудительном завершении возврат не гарантирован. Не закрывайте плеер до проверки результата.

## Примеры с плеером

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

Перед каждой реальной записью проверяются снимок из этого же сеанса и
новейшие сохранённые копии. Более старый файл допустим, если реестр актуален.
Возможна гонка между последней проверкой и отправкой: атомарной проверки
ревизии на стороне madVR нет. Копии сохраняются в
`%LOCALAPPDATA%\madVR-AutoNet-Backups` или в заданный `backup_dir`.
Последний каталог доступен как `client.last_backup`. Не публикуйте резервные
копии и идентификаторы устройств.

Общий класс ошибок: `MadVRError`. При `ConflictError` перечитайте дерево.
`SettingError` указывает на ошибку поля, `IdentityError` на смену цели,
`TransportError` на проблему подключения, `ReadOnlyError` на запрет записи,
`FormatError` на неподдерживаемые данные. После потери ответа библиотека
повторяет только чтение. При `UnconfirmedWrite` или `RestoreError` проверьте
реальные значения и копии вручную. Не повторяйте запись вслепую.
Проверка через `GetSettings` подтверждает значения, а не визуальный эффект.
