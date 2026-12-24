# AutoNet: подключение к madVR, чтение и изменение настроек

Практический справочник для **Windows x64, madVR Build 210, формат `mcfg` v1**. Материал для разработчиков, которые хотят управлять работающим madVR из собственного процесса. Для начала достаточно Windows, 64-разрядного Python, установленного madVR и воспроизведения через него. Код в конце не требует сторонних пакетов.

**Принцип работы:** подключитесь к компоненту `madVR`, определите экземпляр, получите снимок командой `GetSettings`. Исправьте нужные поля локально и передайте **весь** снимок одним `SetSettings`. Подтверждение записи даёт повторный `GetSettings`, а не код возврата DLL.

**Навигация:** [Быстрый старт](#quick) · [Уровни протокола](#layers) · [Подключение и ABI](#abi) · [Команды и ответы](#commands) · [Сетевой формат](#wire) · [Формат mcfg](#mcfg) · [Запись и откат](#write) · [Ошибки](#errors) · [Проверки и источники](#evidence) · [Полный пример Python](#python)

Отдельная таблица полей: [Справочник параметров madVR](MADVR_AUTONET_SETTINGS.md). Для запуска кода этот файл не нужен.

<a id="quick"></a>

## 1. Быстрый старт

1. Откройте одно видео на нужном дисплее. В плеере должен быть выбран и действительно загружен видеорендерер madVR. Наличие файлов на диске или значка в трее недостаточно.
2. Оставьте один активный экземпляр madVR. Перед записью закройте диалог настроек и другие средства управления. Не переключайте дисплей и профиль в ходе теста.
3. Используйте [код из раздела 10](#python) как один файл `autonet_example.py` в кодировке UTF-8. Нужен Python 3.11+ x64. Пример по умолчанию только читает и завершается.
4. Проверьте PID, имя монитора, активное устройство, текущие значения и ревизию. При несовпадении не продолжайте запись.

### Как извлечь пример из этого Markdown

Необязательно. В PowerShell из каталога со справочником команда ниже создаст только файл `autonet_example.py`, не запуская код и не заменяя существующий файл. Перед исполнением просмотрите скрипт.

```powershell
$md = Get-Content -Raw -Encoding UTF8 -LiteralPath '.\MADVR_AUTONET_PROTOCOL.md'
$blocks = [regex]::Matches($md, '(?ms)^```python\r?\n(.*?)^```\r?$')
if ($blocks.Count -ne 2) { throw 'Unexpected document structure' }
$script = $blocks[1].Groups[1].Value
New-Item -Path '.\autonet_example.py' -ItemType File -Value $script -ErrorAction Stop
```

### Подключение и чтение

```powershell
python .\autonet_example.py
```

Если madVR установлен в другой папке, укажите каталог, где находятся оба файла: `madVR64.ax` и `madHcNet64.dll`. Этот аргумент можно добавить и к остальным командам.

```powershell
python .\autonet_example.py --folder "D:\Video\madVR"
```

Условный вывод с вымышленными данными:

```text
PID: 4321 monitor: Example Display revision: 42
displays: [('0123456789ABCDEF', 'Example Display', True, True)]
/root/rendering/basicRendering/autoQueueSize True
/root/rendering/dithering/ditheringAlgo errorDifLowNoise
```

Кортеж дисплея: `(device ID, имя, active, render_target)`. Последние два значения относятся к текущему состоянию, а не к пользовательским настройкам. Не путайте ID устройства с PID процесса или номером монитора в Windows.

### Примеры изменения

**Следующие команды выполняют реальные записи.** Подставляйте ID и номер ревизии из своего свежего чтения. Это независимые примеры, не последовательность для запуска подряд. Ревизия меняется и при возврате. Выбирайте только нужные поля.

```powershell
# Пример A. Изменить один параметр на 3 секунды и вернуть исходное значение.
python .\autonet_example.py --device 0123456789ABCDEF --rev 42 --auto false --test

# Пример B. Два поля одним SetSettings; возврат вторым SetSettings.
python .\autonet_example.py --device 0123456789ABCDEF --rev 42 --auto false --dither ordered --test

# Пример C. Оставить изменение без автоматического возврата.
python .\autonet_example.py --device 0123456789ABCDEF --rev 42 --dither ordered --apply
```

В примере B ожидается переход `42 → 43 → 44`, если оба значения отличаются от исходных. При полном совпадении нет записи. Если требуются иные значения, сначала проверьте диапазон именно в своём снимке. После теста повторно выполните команду без флагов записи из нового процесса.

**Оба поля примера глобальные.** Они не привязаны к отдельному дисплею. ID монитора требуется как дополнительная проверка контекста. Для HDR, наоборот, путь содержит ID конкретного дисплея. Пример читает такие поля, но разрешает запись только двух указанных параметров рендеринга.

<a id="layers"></a>

## 2. Три уровня

| Уровень | Что это | Что нужно реализовать |
| --- | --- | --- |
| AutoNet | Обнаружение, соединение, транспорт команд и ответов | При работе через DLL не нужно вручную собирать TCP-пакеты. |
| Экспорты `madHcNet64.dll` | Локальный программный интерфейс к AutoNet | Объявить типы, получить handle и instance, передать команду и длину данных, освободить ответ. |
| `mcfg` | Бинарное дерево параметров madVR | Разобрать ответ, проверить поля, изменить и пересобрать дерево, проверить результат. |

```text
локальный клиент                 madHcNet64.dll                madVR в плеере
     │                                  │                           │
     ├─ Connect(127.0.0.1, madVR) ─────►│── соединение и hello ─────►│
     │◄─ handle, instance ──────────────┤                           │
     ├─ GetHello(handle, instance) ────►│                           │
     │◄─ PID, mvrVersion, monitorName ──┤                           │
     ├─ Send(GetSettings, 0 байт) ─────►│──────────────────────────►│
     │◄─ mcfg, ревизия N ───────────────┤◄──────────────────────────┤
     │  локальная правка + проверка     │                           │
     ├─ Send(SetSettings, весь mcfg) ──►│──────────────────────────►│
     │◄─ ответ, часто один байт "-" ────┤◄──────────────────────────┤
     ├─ Send(GetSettings, 0 байт) ─────►│──────────────────────────►│
     │◄─ проверить N+1 и всё тело ──────┤◄──────────────────────────┤
```

Схема показывает логические операции, не трассировку отдельных TCP-сегментов. `AutoNet_GetHello` читает сведения, доступные DLL, и не равен отправке пользовательской команды с именем `GetHello`. AutoNet не является HTTP, JSON-RPC, командной строкой плеера или COM-интерфейсом DirectShow. Для этого сценария не нужен код внутри процесса плеера.

<a id="abi"></a>

## 3. Подключение через DLL

Используйте проверенную библиотеку своей установки по абсолютному пути. Адрес хоста и название компонента передаются как узкие строки с завершающим нулём. Числа в таблице ниже описывают проверенный **Windows x64 ABI**. Это реконструкция по экспорту и рабочему клиенту, не официальный заголовок производителя и не спецификация 32-битной версии.

```c
#include <stdint.h>

typedef uint64_t (__stdcall *ConnectFn)(
    const char *host, const char *component,
    uint64_t *instance, uint32_t timeout_ms);

typedef int32_t (__stdcall *GetHelloFn)(
    uint64_t handle, const char *component, uint64_t *instance,
    void **out, uint32_t *out_bytes, uint32_t *pid);

typedef int32_t (__stdcall *SendFn)(
    uint64_t handle, const char *component, uint64_t instance,
    const char *command, const void *input, uint32_t input_bytes,
    void **out, uint32_t *out_bytes, uint32_t timeout_ms);
```

| Имя экспорта | Тип | Важные детали |
| --- | --- | --- |
| `AutoNet_Connect` | `ConnectFn` | Хост `127.0.0.1`, компонент `madVR`, на входе instance = 0. Требуются ненулевые handle и instance. |
| `AutoNet_GetHello` | `GetHelloFn` | **Указатель** на instance, выходной буфер, длина в байтах и PID. Сравнить instance до и после. |
| `AutoNet_Send` | `SendFn` | Instance передаётся **по значению**. Команда отдельно от параметров. Ответ бинарный, не строка C. |

- **Winsock:** до соединения инициализируйте Winsock. В Python это делает модуль `socket`. В нативном клиенте используйте штатную пару `WSAStartup` и `WSACleanup` с соответствующим временем жизни.
- **Размеры:** handle, instance и адреса в x64 не сокращайте до 32 бит. PID, таймаут и размеры буферов имеют ширину 32 бита. Схема `ctypes` приведена в примере.
- **Память:** перед каждым вызовом обнулите `out` и `out_bytes`. Скопируйте ровно указанное число байтов. Освобождайте ненулевой указатель через `LocalFree` в том же процессе в блоке `finally`, даже при ошибке разбора. Не вызывайте `free`, `delete[]` либо `CloseHandle` для этих буферов. Handle AutoNet не следует считать системным дескриптором.
- **Время жизни:** референсный пример короткоживущий, собственный процесс завершается после операции. Специальная пара закрытия произвольного handle не установлена. Не приравнивайте `AutoNet_FinalComponent` к отключению клиента без подтверждения ABI.
- **Таймауты:** стартовые значения для локальной проверки: 1000 мс на Connect и 3000 мс на Send. Это настройки клиента, не обязательные константы протокола. Один обработчик запросов на сеанс. Не блокируйте поток интерфейса.

### Hello и выбор экземпляра

Ответ для компонента `madVR` содержит текст UTF-16LE: пары `имя=значение`, разделённые символом табуляции U+0009. Делите каждую пару только по первому `=`. Дополнительные поля не должны ломать разбор.

```text
mvrVersion=0.92.17.0\tgpuName=Example GPU\tmonitorName=Example Display
```

Здесь `\t` обозначает настоящую табуляцию. PID возвращается отдельным аргументом, не извлекается из имени монитора. Для повторного подключения сверяйте как минимум PID, instance, monitorName и mvrVersion. Новый handle допустим. Новый instance даже при том же PID означает, что старый снимок нельзя отправлять без нового чтения и подтверждения.

<a id="commands"></a>

## 4. Команды, данные и ответы

| Команда | Входной буфер | Ожидаемый результат |
| --- | --- | --- |
| `GetSettings` | NULL, длина 0 | Полный снимок `mcfg`, не только активная страница. |
| `SetSettings` | Весь изменённый `mcfg` с 16-байтовым заголовком и точной длиной | В проверенных успешных случаях DLL возвращала `rc=-1` и байт `0x2D`. Результат записи проверять новым чтением. |

Соблюдайте регистр. В `SetSettings` **не** передаются JSON, Base64, путь, пара `ключ=значение`, массив различий или дополнительный нулевой байт. Отдельной команды произвольного чтения или записи по пути в исследованном интерфейсе не найдено. Фильтрация и пресеты реализуются локально.

| Получено через DLL | Интерпретация для этих команд | Действие |
| --- | --- | --- |
| `rc=-1` | У DLL есть непустой ответ. Это не код «записано». | Проверить содержимое. |
| `6D 63 66 67 …` | Префикс `mcfg`. | Проверить версию, границы блоков и всё дерево. |
| `2D`, знак минус | В том числе штатный ответ без полезной нагрузки. Возможен и при сбое отправки. | Не повторять запись; прочитать состояние. |
| `3F`, вопросительный знак | Начальный маркер ожидания DLL сохранился до таймаута. | Считать исход неизвестным. Заново подключиться только для проверки. |
| `2B`, знак плюс, пустой или другой ответ | Не доказательство импорта настроек. | Опираться на контрольное чтение, не на одиночный байт. |

Байты выше относятся к буферу **на выходе DLL**. Нет оснований считать каждый из них отдельным байтом, который обязательно приходил по сети. В частности, `?` может быть локальным результатом истечения таймаута.

### Другие имена

Историческое описание madVR v0.30 и диспетчер исследованной сборки также содержат `PlayPause`, `Stop`, `Exit`, `Seek`, `SelectTrack`. Для `Seek` описаны секунды в виде десятичного текста: число без знака задаёт позицию, знак задаёт смещение. Для `SelectTrack` указан индекс дорожки. Эти команды не нужны для работы с настройками и в примере не вызываются.

Не путайте `madVR` с `madTPG`: в коде обнаружен обработчик `SetPeakLuminance`, связанный с `hdrNits`, но изученная обёртка DLL адресует его `madTPG`. Это не подтверждение универсального сетевого сеттера HDR для обычного рендерера.

<a id="wire"></a>

## 5. Сетевой формат AutoNet

Этот раздел пересказывает локальный файл `developers/net-protocol.txt` из поставки madVR. Его перечень команд помечен версией v0.30. Это ориентир для совместимости, а не запись трафика Build 210. При использовании DLL **не добавляйте транспортные заголовки вручную**: в `AutoNet_Send` передаётся только полезная нагрузка команды.

### Соединение и служебные сообщения

В историческом описании обнаружение использует UDP broadcast/multicast, а обмен сообщениями идёт по TCP. Несколько компонентов могут использовать одно соединение. При одновременных встречных подключениях дубликаты разрешает сторона с большим IP-адресом, при равенстве адресов с большим PID. Вторая сторона ждёт `confirm`. Для локального клиента с `AutoNet_Connect` самостоятельное обнаружение сети и выбор порта не требуются.

| Служебное имя | Назначение |
| --- | --- |
| `confirm` | Подтверждение выбранного соединения после исключения дубликатов. |
| `hello`, компонент пуст | Сведения об участнике соединения. Могут включать имя ПК, пользователя, путь к EXE и версию. |
| `hello`, компонент задан | Сведения о конкретном компоненте, например madVR. |
| `reply` | Ответ связывается с исходной командой через `commandNo` в контексте соединения. |
| `store:…` | Получателю предлагается сохранить опубликованные данные. В SDK описаны `store:Chapters` и `store:Streams`. |
| `bye` | Уведомление о завершении работы участника. |

Специальные сообщения не следует подтверждать бесконечной цепочкой `reply`. Список глав, дорожек и состояние графа не являются снимком настроек.

### Внешняя оболочка TCP

Все многобайтовые числа ниже в little-endian. Записи упакованы без выравнивания. TCP даёт поток: границы отдельных чтений не обязаны совпадать с границами пакета.

| Смещение | Длина | Поле |
| --- | ---: | --- |
| 0 | 4 | Magic `0x2E64616D`, байты `6D 61 64 2E`, то есть `mad.` |
| 4 | 4 | Длина внутреннего сообщения в байтах, **без** 12-байтовой оболочки |
| 8 | 4 | CRC32 по первым восьми байтам: magic и длина, не по телу |
| 12 | переменная | Внутреннее сообщение |

### Внутреннее сообщение

| № | Поле | Формат |
| ---: | --- | --- |
| 1 | processId | u32 |
| 2 | module | 64 бита, идентификатор модуля |
| 3 | commandNo | u32, номер запроса, по SDK начиная с 1 |
| 4 | sizeOfComponent, component | u32 длина в байтах, затем ровно столько байтов |
| 5 | instance | 64 бита, экземпляр компонента |
| 6 | sizeOfCommand, command | u32 длина в байтах и имя команды |
| 7 | sizeOfParams, params | u32 длина в байтах и бинарные или текстовые параметры |

Для ASCII-имён в сообщении считайте только байты имени, без нулевого терминатора. Общий размер внутреннего сообщения: `36 + len(component) + len(command) + len(params)`. Не путайте отсутствие терминатора **в пакете** с требованием строки C при вызове DLL.

**Расчётный пример, а не захваченный пакет.** Для `madVR` (5 байт) и `GetSettings` (11 байт) без параметров получается 52 байта данных и 64 байта с оболочкой. При стандартном CRC32 заголовок можно воспроизвести так:

```python
import struct
import zlib

size = 36 + len(b"madVR") + len(b"GetSettings")
first8 = struct.pack("<II", 0x2E64616D, size)
header = first8 + struct.pack("<I", zlib.crc32(first8))
print(header.hex(" "))  # 6d 61 64 2e 34 00 00 00 8d 9e d0 91
```

При разборе сначала проверяют, что получены 12 байтов, magic и контрольная сумма верны, длина неотрицательна и не превышает выбранный лимит. Затем читают указанное число байтов, проверяя границы каждого вложенного поля. CRC заголовка не проверяет содержимое настроек.

<a id="mcfg"></a>

## 6. Формат настроек mcfg v1

Полезная нагрузка `GetSettings` совпадает по структуре с экспортом настроек madVR. Формат не требует бережного сохранения физических смещений: они меняются при изменении строк. Важны порядок элементов, размеры вложенных блоков и точная структура каждого типа.

| Смещение | Формат | Значение |
| --- | --- | --- |
| `0x00` | 4 байта | ASCII `mcfg` |
| `0x04` | u32 | Версия формата: `1` |
| `0x08` | i64 | Ревизия, знаковое 64-битное целое |
| `0x10` | до конца буфера | Корневой узел без внешнего префикса длины |

В Python заголовок читается как `struct.Struct("<4sIq")`. В проверенных снимках нет отдельного контрольного поля в конце дерева. Транспортная CRC относится к другому уровню.

### Система обозначений

| Обозначение | Формат |
| --- | --- |
| `I` | Знаковое 32-битное целое |
| `B` | Один байт: 0 или 1 |
| `X` | Неотрицательная длина `I` и ровно столько байтов. Сама длина занимает ещё 4 байта |
| `S` | Блок `X` с узким текстом. Для обратимого отображения байтов в примере используется Latin-1, не утверждение о системной кодировке |
| `W` | Блок `X` с UTF-16LE без BOM и завершающего нуля. Длина в **байтах**, не в символах |

```text
node:
    S type, S id, W name, S tab, I tabVersion, I tabCompatible
    W help, X reserved, X properties
    I folderCount, I leafCount
    folderCount * X(node)
    leafCount   * X(leaf)

leaf:
    S type, S id, S name, W help, X reserved, X properties

leaf.properties:
    W displayText, I propertyVersion, затем поля по типу
```

У папки имя `W`, у листа `S`. Вложенные записи имеют собственный префикс длины. Пути вида `/root/rendering/dithering/ditheringAlgo` собираются из ID при обходе дерева, а не передаются как единая строка на уровне протокола.

| Тип листа, версия 1 | Значение | Диапазон | Нейтральное | По умолчанию | displayText |
| --- | --- | --- | --- | --- | --- |
| `integer` | I | S | I | I | Десятичная строка |
| `boolean` | B | нет | **I** | B | `+` или `-` |
| `string` | W | W | W | W | Строка значения |
| `binary` | X | нет | X | X | В образцах пусто; сохраняйте исходные байты |

Нейтральное значение может находиться вне диапазона. Список допустимых строк обычно разделён символом `|`. Даже если выбор выглядит числом, сохраняйте его строковый тип. Не заменяйте пустую строку на нулевой байт.

| Тип узла | Содержимое его properties |
| --- | --- |
| `folder` | В проверенном дереве пустой блок; сохраняйте как есть |
| `device` | I версия 1, S тип дисплея |
| `id` | I версия 1 или 2, S тип ID, B active, начиная с v2 ещё B render_target |
| `profileRoot`, `profile` | I версия 1 |
| `pc` | I версия 1, S адрес, W имя ПК |
| `mad` | I версия 1, затем восемь байтов версии |

Последние три строки описывают варианты из анализа кода. Они не обязаны присутствовать в вашем дереве. При чтении неизвестные свойства можно сохранить без интерпретации; при записи не изменяйте неподдерживаемые поля.

### Пример: 4 в cpuQueueSize

Фрагмент блока свойств целого параметра, без внешнего префикса длины. Это не отдельный запрос AutoNet.

```text
02 00 00 00 34 00                      W "4"
01 00 00 00                            I версия 1
04 00 00 00                            I значение 4
06 00 00 00 34 2e 2e 31 32 38          S "4..128"
ff ff ff ff                            I нейтральное -1
10 00 00 00                            I по умолчанию 16
```

При замене `4` на `16` текст увеличится на два байта, а размер числового поля останется 4 байта. Пересчитать нужно длины `displayText`, свойств, листа и каждого вложенного родителя. Для строк меняется и текстовая копия, и само значение. Например, `errorDifLowNoise → ordered` сокращает дерево на 36 байт: 9 символов × 2 байта × 2 копии. Не ищите старое значение заменой байтов по всему снимку.

### Дисплей и область настройки

| Поле | Путь |
| --- | --- |
| Режим HDR | `/root/devices/{device}/hdr/hdrMode` |
| Пиковая яркость | `/root/devices/{device}/hdr/hdrNits` |
| Восстановление теней | `/root/devices/{device}/hdr/hdrShadowRecovery` |
| Автоматический размер очередей | `/root/rendering/basicRendering/autoQueueSize` |
| Алгоритм дизеринга | `/root/rendering/dithering/ditheringAlgo` |

У разных мониторов повторяются одинаковые ID полей. Найдите узел `device`, у которого дочерний `id` помечен `render_target`, дисплей активен, а имя совпадает с `monitorName` из Hello. После импорта флаг цели иногда сбрасывается. Если он отсутствует, используйте только единственный активный дисплей с совпадающим именем. При неоднозначности, дубликатах путей или смене дисплея отмените запись.

Для клиентской правки `hdrNits` дополнительно проверяйте `hdrMode == "toneMapMath"`, тип integer и реальный диапазон из дерева. В исследованном варианте это 20..10000. Значение определяет цель тонмаппинга для 16:9, а не яркость подсветки. Параметры рендеринга, напротив, общие для дисплеев.

<a id="write"></a>

## 7. Запись, подтверждение и откат

1. **Прочитать.** Запишите PID, instance, версию, монитор и ревизию N. Сохраните исходный live-снимок. Отклоняйте поломанную структуру, несовпадение типа, диапазона, старого значения и неоднозначный путь.
2. **Подготовить.** Соберите все изменения в памяти из одного снимка. Обратная замена должна возвращать исходные байты. Заголовок оставьте с ревизией N. Ревизию увеличивает сам madVR.
3. **Проверить сохранённые копии.** Убедитесь, что последняя доступная копия согласуется с live. Сделайте резервные копии. Непосредственно перед отправкой перечитайте источники и live. Если они изменились, не продолжайте.
4. **Записать.** Один вызов `SetSettings` на всю группу параметров. Одинаковые значения пропустите. Не посылайте отдельную запись на каждое движение ползунка.
5. **Подтвердить.** Прочитайте `GetSettings`. В проверенной сборке ожидается N+1 и совпадение тела с подготовленным деревом. Допустимое наблюдаемое отличие: сброс флага `render_target` именно у целевого дисплея. Не игнорируйте все отличия подряд. Отдельно проверьте сохранение.
6. **Вернуть.** Прочитайте свежий снимок, удостоверьтесь, что исходный рендерер и промежуточные значения сохранились. Замените только свои поля прежними. В примере ниже при любой посторонней правке автоматический возврат останавливается. После обратного импорта ожидается N+2 и исходное тело. Никогда не пытайтесь уменьшить ревизию обратно до N.

Встроенной операции «изменить, только если ревизия всё ещё N» не установлено. Контрольное чтение уменьшает риск конфликта, но не исключает гонку между чтением и записью. Один прирост ревизии на пакет не доказывает, что все настройки вступили в силу на одном видеокадре.

### Где сохраняются изменения

- **Работающий экземпляр:** источником для редактирования служит `GetSettings`, не старый файл с диска.
- **Файл:** `settings.bin` в папке madVR. В некоторых установках файл отсутствует или отстаёт от реестра.
- **Реестр:** `HKCU\Software\madshi\madVR`, значение `Settings` типа `REG_BINARY`. Используйте тот же профиль Windows, в котором работает плеер.

По анализу данной версии при инициализации из двух корректных источников файл выигрывает только при строго большей ревизии, при равенстве приоритет у реестра. Это правило инициализации, а не механизм обновления работающего экземпляра. В отдельной проверке временная замена файла на вариант с большей ревизией не изменила ни одного из 16 чтений за 15 секунд.

При сравнении **сохранённых** источников с live допускайте различие служебных признаков `active` и `render_target`. Если новейшая сохранённая ревизия не совпадает с live, имеются конфликтующие копии одной ревизии или нет проверяемой копии, пример не начинает запись. Если запись уже подтверждена в live, а проверить сохранение не удалось, не повторяйте запись автоматически.

<a id="errors"></a>

## 8. Диагностика

| Симптом | Что проверять |
| --- | --- |
| Connect вернул 0 или нет instance | Активен ли именно фильтр madVR; есть ли воспроизведение; та ли установка выбрана. |
| Видно чужой PID или другой монитор | Оставить один нужный экземпляр и повторить чтение. Не выбирать первый ID дерева наугад. |
| Ревизия не изменилась | Проверить, был ли пакет вообще отправлен, не совпадали ли значения и нет ли запоздавшей записи. Не повторять вслепую. |
| Ревизия выросла больше чем на 1 | Возможна сторонняя запись. Получить новое дерево, сравнить по путям, не восстанавливать старый снимок целиком. |
| Пришёл `?`, DLL долго не отвечает | Считать результат записи неизвестным. Запустить новое чтение в свежем процессе; сравнить PID, instance и дерево. |
| Файл отстаёт | Сравнить HKCU и live, не подменять файл вручную. |
| Значение записано, картинка не меняется | Проверить профиль, активный экран, режим HDR и связанные переключатели. Например, при `dontDither=true` выбор алгоритма сам по себе не включает дизеринг. |
| Расходится только флаг цели | Убедиться, что это именно целевой дисплей и его имя совпадает с Hello. |
| Проба прервана или откат не подтверждён | Открыть параметры madVR, сравнить конкретные значения с копией и вернуть вручную при необходимости. |

**Для постоянного сервиса:** вынесите DLL в отдельный рабочий процесс с внешним дедлайном. Повторяйте только чтение и не более одного раза после пересоздания процесса. Для неопределённой записи допустимы дополнительные чтения через небольшие интервалы, например 250, 500 и 1000 мс, с повторной проверкой экземпляра. Недостаточно просто повторить Connect: DLL может вернуть кешированное соединение. Завершение клиента не гарантирует отмены уже переданного запроса.

<a id="evidence"></a>

## 9. Границы проверки и источники

**Проверено на работающем рендерере:** локальное соединение, Hello, экспорт, импорт и повторное чтение. Для `hdrNits` при переходе 100 → 55 снимок уменьшался на два байта. Для `hdrShadowRecovery`, `autoQueueSize` и `ditheringAlgo` одна запись изменила все три поля, вторая вернула исходные значения. Ниже измерения одной такой проверки; это не гарантированные размеры или времена.

| Состояние | Ревизия | hdrShadowRecovery | autoQueueSize | ditheringAlgo | Байт |
| --- | ---: | ---: | --- | --- | ---: |
| Исходное | 172 | 0 | true | errorDifLowNoise | 167881 |
| После одного импорта | 173 | 1 | false | ordered | 167845 |
| После возврата | 174 | 0 | true | errorDifLowNoise | 167881 |

Новая сессия подтвердила восстановление, тела live и HKCU совпали со своими исходными версиями. Это проверка конфигурации, не измерение визуального эффекта. Значения и размеры в таблице не следует подставлять вместо данных своей системы.

**Контрольные суммы исследованных файлов (SHA-256):**

```text
madVR64.ax      c4093c6dfc2f549fab5f08bc940587c6fcb35195f8a589b1130d58bf5e4460e4
madHcNet64.dll  42079208e8bb36467ceff4dd99c9ad3a3905ff7bf047e6b9dc3586e06937a47a
```

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\madVR64.ax', '.\madHcNet64.dll'
```

Сравнение файлов в выбранной папке не подтверждает, что плеер загрузил именно эту копию. Проверьте путь к фильтру в плеере. Строка версии `0.92.17.0` не уникальна для Build 210. Для других сборок, debug-версий, x86 и других продуктов совместимость не заявляется.

**Происхождение сведений:**

- `developers/net-protocol.txt` из поставки madVR, разделы A–K: исторические правила соединения, пакеты, Hello, базовые команды и публикации. Для работы локального клиента этот текст не требуется.
- `developers/interfaces/mvrInterfaces.h`: смежный COM-интерфейс настроек, не заголовок ABI AutoNet.
- Анализ проверенной версии: `madVR64.ax` направляет GetSettings и SetSettings к экспорту и импорту; `madHcNet64.dll` реализует ожидание и буферы; `mvrSettings64.dll` отвечает за сериализацию, выбор источника и сохранение. Детали поведения DLL в этой статье не являются обещанием стабильного API.

<a id="python"></a>

## 10. Полный пример Python без внешних зависимостей

Весь следующий блок составляет один скрипт. [Команды запуска](#quick). Он ограничен одним локальным экземпляром, двумя полями записи и известными файлами сборки. По умолчанию он **только читает**. Для изменения требуется явный флаг, актуальная ревизия и ID дисплея. Пример не обращается к файлу или реестру для прямой записи в madVR.

Копии перед записью попадают в `%LOCALAPPDATA%\madVR-AutoNet-Backups\<время>`. Они могут содержать идентификаторы оборудования, EDID и локальные пути. Не публикуйте снимки. Для отката не импортируйте старую копию поверх всей текущей конфигурации.

**Ограничения примера:** это короткоживущий клиент без отдельного процесса-наблюдателя. Встроенный таймаут не защищает от зависания нативного вызова. Если окно закрыто принудительно, плеер завершён, подтверждение потеряно или произошла сторонняя правка, автоматическое восстановление не гарантировано. В таком случае перепроверьте значения вручную. Код рассчитан на доверенный локальный снимок указанной сборки; он не является универсальным валидатором произвольных файлов.

```python
import argparse
import ctypes as C
import hashlib
import os
import socket
import struct
import time
import winreg
from datetime import datetime
from pathlib import Path

HEADER = struct.Struct("<4sIq")
AX = "c4093c6dfc2f549fab5f08bc940587c6fcb35195f8a589b1130d58bf5e4460e4"
NET = "42079208e8bb36467ceff4dd99c9ad3a3905ff7bf047e6b9dc3586e06937a47a"
AUTO = "/root/rendering/basicRendering/autoQueueSize"
DITHER = "/root/rendering/dithering/ditheringAlgo"

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def take(ptr, size):
    free = C.WinDLL("kernel32").LocalFree
    free.argtypes, free.restype = [C.c_void_p], C.c_void_p
    try:
        require(size.value <= 16 * 1024**2 and (not size.value or ptr.value),
                "invalid result size or pointer")
        return C.string_at(ptr, size.value) if size.value else b""
    finally:
        if ptr.value:
            free(ptr)

class Local:
    def __init__(self, folder):
        require(C.sizeof(C.c_void_p) == 8, "use 64-bit Python")
        for name, digest in (("madVR64.ax", AX), ("madHcNet64.dll", NET)):
            require(hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest,
                    "unsupported file: " + name)
        socket.gethostname()  # Python socket initializes Winsock.
        self.dll = C.WinDLL(str(folder / "madHcNet64.dll"))
        U, H, P, S = C.c_uint32, C.c_uint64, C.c_void_p, C.c_char_p
        ph, pp, pu = C.POINTER(H), C.POINTER(P), C.POINTER(U)
        connect, hello = self.dll.AutoNet_Connect, self.dll.AutoNet_GetHello
        connect.argtypes, connect.restype = [S, S, ph, U], H
        hello.argtypes, hello.restype = [H, S, ph, pp, pu, pu], C.c_int32
        self.send = self.dll.AutoNet_Send
        self.send.argtypes = [H, S, H, S, P, U, pp, pu, U]
        self.send.restype = C.c_int32
        inst, buf, size, pid = H(), P(), U(), U()
        self.handle = connect(b"127.0.0.1", b"madVR", C.byref(inst), 1000)
        self.instance = inst.value
        require(self.handle and self.instance, "start playback with madVR")
        rc = hello(self.handle, b"madVR", C.byref(inst), C.byref(buf),
                   C.byref(size), C.byref(pid))
        text = take(buf, size).decode("utf-16-le").rstrip("\0")
        require(rc and pid.value and inst.value == self.instance, "bad hello")
        self.pid = pid.value
        self.hello = dict(p.split("=", 1) for p in text.split("\t") if "=" in p)
        require(self.hello.get("mvrVersion") == "0.92.17.0", "unexpected version")

    def request(self, command, data=b""):
        buf, size = C.c_void_p(), C.c_uint32()
        src = C.create_string_buffer(data, len(data)) if data else None
        rc = self.send(self.handle, b"madVR", self.instance, command, src, len(data),
                       C.byref(buf), C.byref(size), 3000)
        return rc, take(buf, size)

    def read(self):
        rc, raw = self.request(b"GetSettings")
        require(rc and raw.startswith(b"mcfg"), "GetSettings failed; read again in a fresh process")
        return raw

def number(n):
    return struct.pack("<i", n)

def block(raw):
    return number(len(raw)) + raw

class Reader:
    def __init__(self, data):
        self.b, self.pos = data, 0

    def take(self, n):
        start = self.pos
        require(0 <= n <= len(self.b) - start, "bad length")
        self.pos += n
        return self.b[start:self.pos]

    def integer(self):
        return struct.unpack("<i", self.take(4))[0]

    def blob(self):
        return self.take(self.integer())

    def done(self):
        require(self.pos == len(self.b), "trailing bytes")

def revision(raw):
    magic, version, rev = HEADER.unpack_from(raw)
    require((magic, version) == (b"mcfg", 1), "unsupported mcfg")
    return rev

def tree(raw, changes=None, *, clear_target=None, saved=False):
    """Return rebuilt bytes, original scalar values and display flags."""
    revision(raw)
    changes = changes or {}
    values, devices, touched = {}, {}, set()

    def visit(data, parent="", leaf=False, depth=0):
        require(depth <= 64, "tree too deep")
        r = Reader(data)
        kind, key = r.blob().decode("latin-1"), r.blob().decode("latin-1")
        path = parent + "/" + key
        name = r.blob()
        if not leaf:
            r.blob()  # tab
            r.take(8)
        r.blob()  # help
        r.blob()  # reserved
        prefix = data[:r.pos]
        props = r.blob()
        if leaf:
            r.done()
            if kind not in ("integer", "string", "boolean"):
                return data
            p = Reader(props)
            text = p.blob().decode("utf-16-le")
            require(p.integer() == 1, "unsupported leaf version")
            if kind == "integer":
                value = p.integer()
            elif kind == "boolean":
                flag = p.take(1)[0]
                require(flag <= 1, "bad flag")
                value = bool(flag)
            else:
                value = p.blob().decode("utf-16-le")
            require(path not in values, "ambiguous path: " + path)
            values[path] = value
            if path not in changes:
                return data
            new = changes[path]
            require(type(value) is type(new) and new != value, "wrong type or no change")
            rest = props[p.pos:]
            if path == AUTO and kind == "boolean":
                require(text == ("+" if value else "-"), "flag mismatch")
                shown, typed = ("+" if new else "-"), bytes([new])
            elif path == DITHER and kind == "string":
                choices = p.blob().decode("utf-16-le").split("|")
                require(text == value and value in choices and new in choices, "bad enum")
                shown, typed = new, block(new.encode("utf-16-le"))
            else:
                raise ValueError("read-only field: " + path)
            touched.add(path)
            return prefix + block(block(shown.encode("utf-16-le")) + number(1) + typed + rest)

        if kind == "device":
            require(path not in devices, "duplicate device")
            devices[path] = [name.decode("utf-16-le"), False, False]
        if kind == "id" and parent in devices:
            p = Reader(props)
            version = p.integer()
            require(version in (1, 2), "unsupported id version")
            p.blob()
            active, target = p.take(1)[0], p.take(1)[0] if version == 2 else 0
            p.done()
            require(max(active, target) <= 1, "bad display flags")
            devices[parent][1] |= bool(active)
            devices[parent][2] |= bool(target)
            if saved:
                props = props[:-version] + bytes(version)
            elif version == 2 and parent == clear_target:
                props = props[:-1] + b"\0"
        folders, fields = r.integer(), r.integer()
        require(min(folders, fields) >= 0 and folders + fields <= len(data) // 4, "bad counts")
        parts = [prefix, block(props), number(folders), number(fields)]
        for i in range(folders + fields):
            parts.append(block(visit(r.blob(), path, i >= folders, depth + 1)))
        r.done()
        return b"".join(parts)

    rebuilt = raw[:16] + visit(raw[16:])
    require(touched == changes.keys(), "missing path")
    return rebuilt, values, devices

def display(devices, monitor):
    targets = [d for d, (_, _, t) in devices.items() if t]
    active = [d for d, (_, a, _) in devices.items() if a]
    ids = targets or active
    require(len(ids) == 1 and ids[0] in active and monitor
            and devices[ids[0]][0] == monitor, "ambiguous display")
    return ids[0]

def storage(folder):
    sources = {}
    try:
        sources["disk"] = (folder / "settings.bin").read_bytes()
    except FileNotFoundError:
        pass
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\madshi\madVR") as key:
            data, kind = winreg.QueryValueEx(key, "Settings")
            require(kind == winreg.REG_BINARY, "unexpected registry type")
            sources["hkcu"] = data
    except FileNotFoundError:
        pass
    return sources

def check_saved(raw, copies):
    require(copies and max(map(revision, copies.values())) == revision(raw),
            "saved revision mismatch")
    for data in copies.values():
        if revision(data) == revision(raw):
            require(tree(data, saved=True)[0] == tree(raw, saved=True)[0],
                    "saved body mismatch")

def matches(expected, actual, device):
    return actual[16:] in (expected[16:], tree(expected, clear_target=device)[0][16:])

def send_once(client, candidate, device, monitor):
    rc, reply = client.request(b"SetSettings", candidate)
    print("SetSettings", rc, reply[:8].hex())
    require(reply != b"?", "timeout: do not resend; check state in a new process")
    actual = client.read()
    require(revision(actual) == revision(candidate) + 1
            and matches(candidate, actual, device)
            and display(tree(actual)[2], monitor) == device,
            "write NOT confirmed; do not replay")
    return actual

def run(client, folder, args):
    raw = client.read()
    rebuilt, values, devices = tree(raw)
    require(raw == rebuilt, "round trip failed")
    monitor = client.hello.get("monitorName")
    print("PID:", client.pid, "monitor:", monitor, "revision:", revision(raw))
    print("displays:", [(k.split("/")[-1], *v) for k, v in devices.items()])
    print(AUTO, values.get(AUTO))
    print(DITHER, values.get(DITHER))
    if not args.test and not args.apply:
        return
    device = display(devices, monitor)
    require(args.device == device.split("/")[-1] and revision(raw) == args.rev,
            "wrong display or revision")
    require(args.auto is not None or args.dither is not None, "choose a field")
    wanted = {}
    if args.auto is not None:
        wanted[AUTO] = args.auto == "true"
    if args.dither is not None:
        wanted[DITHER] = args.dither
    delta = {p: v for p, v in wanted.items() if v != values[p]}
    if not delta:
        print("No changes")
        return
    old = {p: values[p] for p in delta}
    candidate = tree(raw, delta)[0]
    require(tree(candidate, old)[0] == raw, "inverse failed")
    print("from", old, "to", delta)
    copies = storage(folder)
    check_saved(raw, copies)
    backup = Path(os.environ["LOCALAPPDATA"]) / "madVR-AutoNet-Backups" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup.mkdir(parents=True, exist_ok=False)
    for name, data in dict(copies, live=raw).items():
        path = backup / (name + ".bin")
        with path.open("xb") as f:
            f.write(data)
        require(path.read_bytes() == data, "backup mismatch")
    print("Backup:", backup, flush=True)
    require(storage(folder) == copies and client.read() == raw, "concurrent change")
    try:
        actual = send_once(client, candidate, device, monitor)
        print("Confirmed revision:", revision(actual))
        check_saved(actual, storage(folder))
        if args.test:
            time.sleep(3)
    finally:
        if args.test:
            now = client.read()
            if now == raw:
                print("Original snapshot seen; recheck later if there was a timeout")
            else:
                require(revision(now) == revision(raw) + 1 and matches(candidate, now, device)
                        and display(tree(now)[2], monitor) == device,
                        "state changed; inspect manually before rollback")
                inverse = tree(now, old)[0]
                require(matches(raw, inverse, device) and client.read() == now,
                        "conflict during rollback")
                final = send_once(client, inverse, device, monitor)
                check_saved(final, storage(folder))
                print("Restored revision:", revision(final))

def main():
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument("--folder", type=Path, default=Path(r"C:\Program Files\madVR"))
    p.add_argument("--device")
    p.add_argument("--rev", type=int)
    p.add_argument("--auto", choices=["true", "false"])
    p.add_argument("--dither", choices=["ordered", "random", "errorDifLowNoise", "errorDifMedNoise"])
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--test", action="store_true")
    mode.add_argument("--apply", action="store_true")
    args = p.parse_args()
    if (args.test or args.apply) and (not args.device or args.rev is None):
        p.error("read first, then specify --device and --rev")
    folder = args.folder.resolve()
    run(Local(folder), folder, args)

if __name__ == "__main__":
    main()
```

[К началу и примерам запуска](#quick)
