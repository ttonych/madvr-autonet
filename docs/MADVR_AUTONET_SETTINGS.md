# madVR Build 210: справочник настроек AutoNet

**444 разных параметра в 26 разделах.** Источник: локальный ответ `GetSettings` от madVR `0.92.17.0` (Build 210 x64, `mcfg` v1, ревизия 178). Проверено 23 декабря 2026 года. Это каталог полей экспортированного дерева, а не список сетевых команд.

**Быстрые ссылки:** [HDR](#hdr) · [Очереди CPU/GPU](#basicRendering) · [Дизеринг](#dithering) · [Масштабирование](#scalingParent) · [Качество и скорость](#tradeQuality) · [Горячие клавиши](#keys) · [Варианты строк](#enums) · [Полные пути](#paths)

## Что именно посчитано

В исходном ответе **951 запись**: 355 целых, 300 логических, 282 строковых и 14 двоичных. Часть полей повторяется у нескольких дисплеев. При совпадении типа, подписи, диапазона и значения по умолчанию они сведены к одной строке. После такой нормализации: 103 целых, 160 логических, 178 строковых и 3 двоичных поля.

| Ветвь | Разных путей | В исходном ответе | Назначение |
| --- | ---: | ---: | --- |
| [devices](#devices) | 129 | 636 | Свойства дисплея, калибровка, HDR, геометрия |
| [processing](#processing) | 63 | 63 | Обработка до масштабирования, полосы, субтитры |
| [scalingParent](#scalingParent) | 76 | 76 | Цветность, увеличение, уменьшение и доработка |
| [rendering](#rendering) | 79 | 79 | Вывод, очереди, стерео, дизеринг, быстродействие |
| [config](#config) | 97 | 97 | Файлы измерений, условие фокуса и 94 сочетания клавиш |
| **Всего** | **444** | **951** | В этой конфигурации без дополнительных ветвей профилей |

Четыре устройства дали по 127 записей с идентификацией через EDID, одно дало 128 с идентификацией по имени и ID. Объединение разных вариантов даёт 129 путей, а не 129 обязательных полей у каждого дисплея. В другой конфигурации, с профилями или другой сборкой число и состав ветвей могут отличаться. Перед работой получите собственное дерево.

## Как читать таблицы

- **Путь** = префикс раздела + точный ID из первого столбца. Пример: `/root/rendering/basicRendering/gpuQueueSize`. Регистр значим. В конце есть готовые [полные пути](#paths).
- **`{device}`** замените на ID дисплея из `snap.displays`, не на имя монитора, PID или номер экрана Windows. **`{id}`** замените на ID дочернего узла идентификации из `snap.find()`. Это отдельный идентификатор. Фигурные скобки не отправляются.
- **По умолчанию** = поле `props.default` в экспортированной схеме. Это не текущая настройка, не рекомендация и не обязательно значение из доступного списка. `""` означает пустую строку. Для двоичных значений приведены байты по умолчанию в hex. Персональные текущие значения, EDID и локальные пути исключены.
- **Диапазон** целых включителен. Числа типа `string` остаются строками: например, `"3"` и `"2.20"`. Для логических полей в JSON используйте `true` и `false`, не `1` и `0`. Варианты в списках перечислены по отдельности; в `props.range` они разделены вертикальной чертой.
- **Назначение** переведено по имени и подписи из дерева. У всех полей образца `help` равен строке `help`. Числовой код не приравнен к названию режима без подтверждения. Не считайте все диапазоны процентами, нитами или безопасными рекомендациями.

### Статус записи

| Метка | Что удалось подтвердить |
| --- | --- |
| **Тест** | Запись на работающем madVR и обратное чтение проверены для отдельных значений. Не означает проверку всего диапазона или эффекта на каждом кадре. |
| **Тип** | Путь и тип поддерживаются редактором, но живую запись именно этого поля не подтверждали. Необходимы совпадение экрана, допустимое текущее значение и корректная схема. |
| **Чт.** | Читается через `GetSettings`. Использованный при проверке редактор не пишет произвольные строки, двоичные данные и ветвь `/root/config`. Это ограничение клиента, а не доказательство запрета в madVR. |

Из 444 путей **5 проверены записью**, **321 подходит по типу и ветви без такой проверки**, **118 оставлены для чтения**. Все 444 были прочитаны. Это не означает, что 326 полей можно менять в любой момент. Например, контроллер не меняет `hdrNits` вне режима `toneMapMath`, а `chromaUpLastNGU` в исходном снимке не прошёл бы проверку прежнего значения.

### Практические примеры

Запустите [готовый терминальный клиент](MADVR_TUI.md) из папки с `madvr_tui.pyz` при воспроизведении через madVR. Ни одна из этих команд не отправляет запись.

```powershell
python .\madvr_tui.pyz --inspect
python .\madvr_tui.pyz --inspect hdrNits
python .\madvr_tui.pyz --inspect /root/rendering/basicRendering/
python .\madvr_tui.pyz --inspect /root/rendering/dithering/ditheringAlgo
```

В [Python-библиотеке](../README.ru.md) предварительная проверка доступна через `snap.preview({"ditheringAlgo": "ordered"})`. Она не отправляет изменений. Если плеер не найден, сначала проверьте активный фильтр madVR. Если дисплеев несколько, ориентируйтесь на `render_target` и `monitorName`, а не на первый путь из списка.

**Как работает запись:** `GetSettings` возвращает всё дерево. Редактор меняет нужные листья, обновляет текстовые копии и длины, затем отправляет весь `mcfg` одним `SetSettings`. Общей команды записи по пути в проверенном интерфейсе не обнаружено. Не заливайте чужой снимок. Перед записью сохраните копию и повторно проверьте исходное состояние. После неё прочитайте дерево, проверьте все изменения и прирост ревизии на единицу. Ответ `-` сам по себе не подтверждает успех. При таймауте не повторяйте запись вслепую.

### Что проверено вживую

| Поле | Пример подтверждённой замены и возврата | Область |
| --- | --- | --- |
| `hdrNits` | `100 → 55 → 60 → 55 → 100` | HDR активного дисплея |
| `hdrShadowRecovery` | `0 → 1 → 0` | HDR активного дисплея |
| `hdrContrastRecovery` | `0 → 1 → 0` | HDR активного дисплея |
| `autoQueueSize` | `true → false → true` | Общие параметры рендеринга |
| `ditheringAlgo` | `errorDifLowNoise → ordered → errorDifLowNoise` | Общие параметры рендеринга |

Для `hdrShadowRecovery`, `autoQueueSize` и `ditheringAlgo` дополнительно проверено одновременное переключение одним пакетом и возврат вторым. Одна ревизия на пакет не доказывает синхронность на уровне отдельного кадра.

<a id="toc"></a>

## Оглавление

| Раздел | Полей | Подразделы |
| --- | ---: | --- |
| [Дисплеи и HDR](#devices) | 129 | [Идентификация дисплея](#identity) (4) · [Свойства и уровни](#properties) (12) · [Калибровка и 3D LUT](#calibration) (14) · [Переключение видеорежимов](#displayModes) (7) · [Цвет и гамма](#colorGamma) (7) · [HDR и тонмаппинг](#hdr) (75) · [Маски, объектив и экран](#screenConfig) (10) |
| [Обработка изображения](#processing) | 63 | [Уровни источника](#levels-source) (2) · [Деинтерлейсинг](#deinterlacing) (6) · [Подавление артефактов](#artifactRemoval) (13) · [Улучшение изображения](#enhancements) (17) · [Масштаб кадра, полосы и субтитры](#zoomControl) (25) |
| [Масштабирование](#scalingParent) | 76 | [Увеличение разрешения цветности](#chromaUp) (12) · [Уменьшение изображения](#lumaDown) (10) · [Увеличение изображения](#lumaUp) (26) · [Доработка после увеличения](#upRefine) (28) |
| [Рендеринг и вывод](#rendering) | 79 | [Общие настройки и очереди](#basicRendering) (16) · [Оконный режим](#windowedTweaks) (7) · [Полноэкранный эксклюзивный режим](#exclusiveSettings) (12) · [Стерео 3D](#3dSettings) (6) · [Smooth Motion](#smoothMotion) (2) · [Дизеринг](#dithering) (4) · [Снимки экрана](#screenshots) (11) · [Качество и быстродействие](#tradeQuality) (21) |
| [Конфигурация и клавиши](#config) | 97 | [Файлы измерений](#folders) (2) · [Горячие клавиши](#keys) (95) |

<a id="devices"></a>

## Дисплеи и HDR

<a id="identity"></a>

### Идентификация дисплея · 4

Префикс: `/root/devices/{device}/{id}/` · [К оглавлению](#toc)

Вставьте ID дочерней папки устройства, а не строку типа «edid» или «id». Четыре строки описывают объединение вариантов; у отдельного узла есть только подходящее подмножество. Флаги active и render_target являются свойствами самого узла, а не отдельными настраиваемыми листьями.

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `edid` | Данные EDID. Только у узла типа edid. | `binary` | 0 байт | Данные | Чт. |
| `outputDevice` | Выходное устройство. В обоих вариантах идентификации. | `string` | `""` | Нет списка | Чт. |
| `monitorName` | Имя монитора. Только у узла типа id. | `string` | `""` | Нет списка | Чт. |
| `deviceId` | Идентификатор устройства. Только у узла типа id. | `string` | `""` | Нет списка | Чт. |

<a id="properties"></a>

### Свойства и уровни · 12

Префикс: `/root/devices/{device}/properties/` · [К оглавлению](#toc)

Для 3dFormat и ipControlType в default хранится пустая строка, которой нет среди вариантов. Это не готовая команда сброса. Поля IP-управления относятся к оборудованию, а не к подключению AutoNet.

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `levels` | Выходной диапазон видеосигнала. | `string` | `"PC Levels"` | `TV Levels`, `PC Levels`, `Custom`, `Auto` | Тип |
| `black` | Уровень чёрного, 8 бит. | `integer` | `0` | `0..48` | Тип |
| `white` | Уровень белого, 8 бит. | `integer` | `255` | `200..255` | Тип |
| `black10` | Уровень чёрного, 10 бит. | `integer` | `0` | `0..192` | Тип |
| `white10` | Уровень белого, 10 бит. | `integer` | `1020` | `200..1020` | Тип |
| `displayBitdepth` | Собственная разрядность дисплея. | `integer` | `0` | `0..10` | Тип |
| `3dFormat` | Поддерживаемый формат стерео 3D. | `string` | `""` | [E01 · 6 вар.](#E01) | Тип |
| `swapEyes` | Поменять местами левый и правый ракурсы. | `boolean` | `false` | `false`, `true` | Тип |
| `ipControlType` | Тип проектора для IP-управления. | `string` | `""` | `na`, `JvcProjector`, `SonyProjector` | Тип |
| `ipControlAddr` | Адрес устройства для IP-управления. | `string` | `""` | Нет списка | Чт. |
| `pauseLensMem` | Ставить видео на паузу при вызове памяти объектива. | `boolean` | `false` | `false`, `true` | Тип |
| `resumeLensMem` | Продолжать воспроизведение по завершении перемещения объектива. | `boolean` | `false` | `false`, `true` | Тип |

<a id="calibration"></a>

### Калибровка и 3D LUT · 14

Префикс: `/root/devices/{device}/calibration/` · [К оглавлению](#toc)

Эта ветвь относится к калибровке дисплея. Для HDR 3D LUT используются другие ключи в разделе HDR.

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `calibrate` | Режим калибровки дисплея. | `string` | `"disable calibration controls for this display"` | [E02 · 4 вар.](#E02) | Тип |
| `disableGpuGammaRamps` | Отключить таблицы гамма-коррекции GPU. | `boolean` | `false` | `false`, `true` | Тип |
| `report2020` | Сообщать дисплею о BT.2020 (по подписи: NVIDIA). | `boolean` | `false` | `false`, `true` | Тип |
| `external3dlutFile` | Общий путь к внешней 3D LUT. | `string` | `""` | Нет списка | Чт. |
| `external3dlutFile709` | Внешняя 3D LUT для BT.709. | `string` | `""` | Нет списка | Чт. |
| `external3dlutFileNtsc` | Внешняя 3D LUT для SMPTE C. | `string` | `""` | Нет списка | Чт. |
| `external3dlutFilePal` | Внешняя 3D LUT для EBU/PAL. | `string` | `""` | Нет списка | Чт. |
| `external3dlutFile2020` | Внешняя 3D LUT для BT.2020. | `string` | `""` | Нет списка | Чт. |
| `external3dlutFileDci` | Внешняя 3D LUT для DCI-P3. | `string` | `""` | Нет списка | Чт. |
| `gamutMeasurements` | Результаты измерений цветового охвата. | `string` | `""` | Нет списка | Чт. |
| `gammaMeasurements` | Результаты измерений гаммы. | `string` | `""` | Нет списка | Чт. |
| `displayPrimaries` | Основные цвета дисплея. | `string` | `"BT.709 (HD)"` | [E03 · 7 вар.](#E03) | Тип |
| `displayGammaCurve` | Гамма-кривая дисплея по калибровке. | `string` | `"pure power curve"` | `pure power curve`, `BT.709/601 curve`, `something else` | Тип |
| `displayGammaValue` | Гамма дисплея по калибровке. Хранится строкой. | `string` | `"2.20"` | [E04 · 21 вар.](#E04) | Тип |

<a id="displayModes"></a>

### Переключение видеорежимов · 7

Префикс: `/root/devices/{device}/displayModes/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `enableDisplayModeChanger` | Разрешить выбор подходящего видеорежима дисплея. | `boolean` | `true` | `false`, `true` | Тип |
| `changeDisplayModeOnPlay` | Переключать видеорежим при старте воспроизведения. | `boolean` | `true` | `false`, `true` | Тип |
| `restoreDisplayMode` | Возвращать исходный видеорежим. | `boolean` | `true` | `false`, `true` | Тип |
| `restoreDisplayModeOnClose` | Возвращать режим при закрытии плеера. | `boolean` | `true` | `false`, `true` | Тип |
| `slowdown` | Обрабатывать кино 25p как 24p (с ReClock). | `boolean` | `false` | `false`, `true` | Тип |
| `hackD3d` | Обходной режим Direct3D для 24,000 и 60,000 Гц. | `boolean` | `false` | `false`, `true` | Тип |
| `displayModesData` | Двоичный список видеорежимов. Не строка частот. | `binary` | `0x2D` | Данные | Чт. |

<a id="colorGamma"></a>

### Цвет и гамма · 7

Префикс: `/root/devices/{device}/colorGamma/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `brightness` | Коррекция яркости. | `integer` | `0` | `-100..100` | Тип |
| `contrast` | Коррекция контраста. | `integer` | `0` | `-100..100` | Тип |
| `saturation` | Коррекция насыщенности. | `integer` | `0` | `-100..100` | Тип |
| `hue` | Коррекция оттенка. | `integer` | `0` | `-180..180` | Тип |
| `enableGammaProcessing` | Включить обработку гаммы. | `boolean` | `false` | `false`, `true` | Тип |
| `currentGammaCurve` | Текущая гамма-кривая обработки. | `string` | `"pure power curve"` | `pure power curve`, `BT.709/601 curve` | Тип |
| `currentGammaValue` | Текущее значение гаммы обработки. Хранится строкой. | `string` | `"2.20"` | [E04 · 21 вар.](#E04) | Тип |

<a id="hdr"></a>

### HDR и тонмаппинг · 75

Префикс: `/root/devices/{device}/hdr/` · [К оглавлению](#toc)

Способ обработки выбирается через hdrMode. В режиме passthrough наличие параметров тонмаппинга в дереве не означает, что они участвуют в обработке. Для dif0speed2…dif800speed2 подписи в исходной схеме одинаковы; номера приведены по ID, не как подтверждённая формула.

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `hdrMode` | Способ обработки HDR: сквозной вывод, математический тонмаппинг, 3D LUT или автовыбор. | `string` | `"auto"` | `passthrough`, `toneMapMath`, `toneMap3dlut`, `auto` | Тип |
| `hdrNits` | Пиковая яркость дисплея для 16:9, в нитах. В контроллере требуется toneMapMath. | `integer` | `200` | `20..10000` | **Тест** |
| `darkFactor` | Коэффициент пиковой яркости для тёмной части (dark factor). | `integer` | `100` | `1..1000000` | Тип |
| `brightFactor` | Коэффициент пиковой яркости для светлой части (bright factor). | `integer` | `100` | `1..1000000` | Тип |
| `hdrHighlightRecovery` | Код фильтра восстановления деталей в светах. | `integer` | `0` | `0..5` | Тип |
| `hdrHighlightRecoveryStrength` | Сила восстановления деталей в светах. | `integer` | `100` | `0..100000` | Тип |
| `hdrShadowRecovery` | Сила восстановления деталей в тенях. | `integer` | `1` | `0..6` | **Тест** |
| `hdrContrastRecovery` | Код кривой восстановления контраста. | `integer` | `6` | `0..16` | **Тест** |
| `hdrHueShift` | Коррекция оттенков огня и взрывов. | `integer` | `1` | `0..2` | Тип |
| `bakedInDesat` | Общее снижение насыщенности. | `integer` | `5` | `0..200` | Тип |
| `highlightSat` | Насыщенность светлых областей. | `integer` | `4` | `0..200` | Тип |
| `clip4000` | Ограничить яркость уровнем 4000 нит. | `boolean` | `false` | `false`, `true` | Тип |
| `customGamut` | Использовать свой цветовой охват. | `boolean` | `false` | `false`, `true` | Тип |
| `customGamutRx` | Красный, координата x. Целое в шкале до 1 000 000. | `integer` | `680000` | `0..1000000` | Тип |
| `customGamutRy` | Красный, координата y. Целое в шкале до 1 000 000. | `integer` | `320000` | `0..1000000` | Тип |
| `customGamutGx` | Зелёный, координата x. Целое в шкале до 1 000 000. | `integer` | `265000` | `0..1000000` | Тип |
| `customGamutGy` | Зелёный, координата y. Целое в шкале до 1 000 000. | `integer` | `690000` | `0..1000000` | Тип |
| `customGamutBx` | Синий, координата x. Целое в шкале до 1 000 000. | `integer` | `150000` | `0..1000000` | Тип |
| `customGamutBy` | Синий, координата y. Целое в шкале до 1 000 000. | `integer` | `60000` | `0..1000000` | Тип |
| `hstmNoBrighten` | Запретить осветление в HSTM. | `boolean` | `true` | `false`, `true` | Тип |
| `hstmNoDarken` | Запретить затемнение в HSTM. | `boolean` | `true` | `false`, `true` | Тип |
| `limitContrastRecovery` | Ограничивать восстановление контраста. | `boolean` | `true` | `false`, `true` | Тип |
| `limitContrastRecoveryMin` | Нижняя граница ограничения восстановления контраста. | `integer` | `0` | `0..10000` | Тип |
| `limitContrastRecoveryMax` | Верхняя граница ограничения восстановления контраста. | `integer` | `100` | `0..10000` | Тип |
| `applyDynamicClipping` | Применять динамическое отсечение. | `boolean` | `false` | `false`, `true` | Тип |
| `applyTargetNitsSelection` | Применять выбор целевой яркости в нитах. | `boolean` | `true` | `false`, `true` | Тип |
| `dynamicRangeRecoveryStrength` | Сила восстановления динамического диапазона. | `integer` | `100` | `0..100` | Тип |
| `dynamicTuning` | Параметр динамической настройки тонмаппинга. | `integer` | `50` | `0..500` | Тип |
| `noComprLimit` | Порог без компрессии (no compression limit). | `integer` | `100` | `0..10000` | Тип |
| `maxSkyWidth` | Максимальная ширина области неба. | `integer` | `20` | `0..10000` | Тип |
| `skyStrength` | Сила обработки неба. | `integer` | `0` | `0..10000` | Тип |
| `minSky` | Минимальная высота пика для неба (sky hill). | `integer` | `15` | `0..10000` | Тип |
| `maxSky` | Максимальная высота пика для неба (sky hill). | `integer` | `30` | `0..10000` | Тип |
| `hsFlickerNew` | Внутренний параметр hsFlicker. | `integer` | `0` | `0..100000` | Тип |
| `useStim` | Использовать метод stim для яркости. | `boolean` | `false` | `false`, `true` | Тип |
| `fallHighlight` | Модификатор светов FALL. | `integer` | `0` | `0..10000` | Тип |
| `fallDetail` | Порог деталей FALL. | `integer` | `0` | `0..10000` | Тип |
| `dynShadowBoost` | Динамическое усиление теней. | `boolean` | `true` | `false`, `true` | Тип |
| `dynShadowBoostPercent` | Процент динамического усиления теней. | `integer` | `10` | `0..10000` | Тип |
| `dynShadowBoostNits` | Параметр динамического усиления теней в нитах. | `integer` | `1` | `0..10000` | Тип |
| `M1High` | Внутренний коэффициент M1 High. | `integer` | `750` | `0..100000000` | Тип |
| `M2Low2New` | Внутренний коэффициент M2 Low. | `integer` | `10` | `0..100000000` | Тип |
| `M1Thresh2New` | Порог M1. | `integer` | `102` | `0..100000000` | Тип |
| `M2Thresh2New` | Порог M2. | `integer` | `72` | `0..100000000` | Тип |
| `adjSceneCutApl` | Учитывать разницу APL при обнаружении смены сцены. | `boolean` | `false` | `false`, `true` | Тип |
| `dif0speed2` | Скорость изменения яркости, узел dif0. | `integer` | `0` | `0..10000` | Тип |
| `dif20speed2` | Скорость изменения яркости, узел dif20. | `integer` | `20` | `0..10000` | Тип |
| `dif50speed2` | Скорость изменения яркости, узел dif50. | `integer` | `50` | `0..10000` | Тип |
| `dif100speed2` | Скорость изменения яркости, узел dif100. | `integer` | `100` | `0..10000` | Тип |
| `dif200speed2` | Скорость изменения яркости, узел dif200. | `integer` | `200` | `0..10000` | Тип |
| `dif400speed2` | Скорость изменения яркости, узел dif400. | `integer` | `400` | `0..10000` | Тип |
| `dif800speed2` | Скорость изменения яркости, узел dif800. | `integer` | `800` | `0..10000` | Тип |
| `enableHstm` | Включить HSTM. | `boolean` | `false` | `false`, `true` | Тип |
| `hdrOutputHdr` | Выводить видео в формате HDR. | `boolean` | `false` | `false`, `true` | Тип |
| `noSceneChange` | Не считать изменением сцены близкие значения APL. | `boolean` | `false` | `false`, `true` | Тип |
| `nscPercent` | Допуск по APL в процентах для noSceneChange. | `integer` | `20` | `0..10000000` | Тип |
| `nscNits` | Допуск по APL в нитах для noSceneChange. | `integer` | `5` | `0..10000000` | Тип |
| `disableAvgH` | Отключить верхнее ограничение среднего уровня светов (AvgHighlights). | `boolean` | `false` | `false`, `true` | Тип |
| `avgHFactor` | Параметр верхнего ограничения AvgHighlights. | `integer` | `200` | `0..10000000` | Тип |
| `dontAddPeakNits` | Не прибавлять пиковую яркость (peak nits). | `boolean` | `false` | `false`, `true` | Тип |
| `usePredefTmCurve` | Использовать предопределённую кривую тонмаппинга. | `boolean` | `false` | `false`, `true` | Тип |
| `tmCurve` | Код предопределённой кривой тонмаппинга. | `integer` | `0` | `0..10000000` | Тип |
| `tmCurvePunch` | Параметр punch для пользовательской кривой. | `integer` | `0` | `0..10000000` | Тип |
| `flickerProtect` | Включить защиту от мерцания. | `boolean` | `false` | `false`, `true` | Тип |
| `flickerProtectMs` | Время защиты от мерцания, мс. | `integer` | `500` | `0..10000000` | Тип |
| `flickerRiskMul` | Множитель риска мерцания. | `integer` | `1` | `1..10000000` | Тип |
| `hdr3dlutFile709` | HDR 3D LUT для BT.709. | `string` | `""` | Нет списка | Чт. |
| `hdr3dlutFile2020` | HDR 3D LUT для BT.2020. | `string` | `""` | Нет списка | Чт. |
| `hdr3dlutFileDci` | HDR 3D LUT для DCI-P3. | `string` | `""` | Нет списка | Чт. |
| `hdr3dlutNits` | Пиковая яркость в метаданных HDR 3D LUT, в нитах. Не hdrNits. | `integer` | `200` | `80..10000` | Тип |
| `hdr3dlutGamut` | Охват в метаданных HDR 3D LUT. | `string` | `""` | Нет списка | Чт. |
| `sendHdrMetadata` | Передавать HDR-метаданные дисплею. | `boolean` | `true` | `false`, `true` | Тип |
| `useCustomTmCurves` | Использовать собственные кривые тонмаппинга. | `boolean` | `false` | `false`, `true` | Тип |
| `customTmCurves` | Строковое описание собственных кривых тонмаппинга. | `string` | `""` | Нет списка | Чт. |
| `customTmCurveValues` | Необработанные двоичные значения собственных кривых. | `binary` | `0x2D` | Данные | Чт. |

<a id="screenConfig"></a>

### Маски, объектив и экран · 10

Префикс: `/root/devices/{device}/screenConfig/` · [К оглавлению](#toc)

Поля маски экрана и памяти объектива относятся к конкретному дисплею. Не путайте их с поиском чёрных полос в zoomControl.

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `mask` | Обрезать маскированные края, задавая видимую область экрана. | `boolean` | `false` | `false`, `true` | Тип |
| `maskLeft` | Маска слева. | `integer` | `0` | `0..8192` | Тип |
| `maskTop` | Маска сверху. | `integer` | `0` | `0..8192` | Тип |
| `maskRight` | Маска справа. | `integer` | `0` | `0..8192` | Тип |
| `maskBottom` | Маска снизу. | `integer` | `0` | `0..8192` | Тип |
| `moveOsd` | Переместить OSD в активную область видео. | `boolean` | `false` | `false`, `true` | Тип |
| `setLensMem` | Активировать память объектива. | `boolean` | `false` | `false`, `true` | Тип |
| `lensMemNum` | Номер ячейки памяти объектива. | `integer` | `0` | `0..9` | Тип |
| `anamorphLens` | Использовать анаморфотную линзу. | `boolean` | `false` | `false`, `true` | Тип |
| `anamorphStretch` | Коэффициент анаморфного растяжения, строка. | `string` | `"4 / 3"` | Нет списка | Чт. |

<a id="processing"></a>

## Обработка изображения

<a id="levels-source"></a>

### Уровни источника · 2

Префикс: `/root/processing/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `sourceFullRange` | Считать ли входной сигнал полноуровневым. | `string` | `"auto"` | `auto`, `yes`, `no` | Тип |
| `sourceLevels` | Уровни сигнала источника. | `string` | `"auto"` | `auto`, `PC`, `TV`, `TV2`, `TV3` | Тип |

<a id="deinterlacing"></a>

### Деинтерлейсинг · 6

Префикс: `/root/processing/deinterlacing/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `autoActivateDeinterlacing` | Автоматически включать деинтерлейсинг при необходимости. | `boolean` | `true` | `false`, `true` | Тип |
| `ifInDoubtDeinterlace` | При неопределённом результате включать деинтерлейсинг. | `boolean` | `false` | `false`, `true` | Тип |
| `dontDeinterlace48i` | Отключать деинтерлейсинг для 23,970 и 24,000 кадра/с. | `boolean` | `true` | `false`, `true` | Тип |
| `contentType` | Тип источника: авто, кино или видео. | `string` | `"auto"` | `auto`, `film`, `video` | Тип |
| `scanPartialFrame` | Анализировать только центральную область кадра. | `boolean` | `true` | `false`, `true` | Тип |
| `deinterlaceThread` | Выполнять деинтерлейсинг в отдельном потоке. | `boolean` | `true` | `false`, `true` | Тип |

<a id="artifactRemoval"></a>

### Подавление артефактов · 13

Префикс: `/root/processing/artifactRemoval/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `debandActive` | Сглаживать ступени градиентов (дебандинг). | `boolean` | `false` | `false`, `true` | Тип |
| `debandLevel` | Обычная сила дебандинга. | `integer` | `0` | `0..2` | Тип |
| `debandFadeLevel` | Сила дебандинга при проявлении и затухании кадра. | `integer` | `2` | `0..2` | Тип |
| `deringActive` | Подавлять звон у контрастных границ. | `boolean` | `false` | `false`, `true` | Тип |
| `deringFull` | Убирать также тёмные ореолы вокруг светлых краёв. | `boolean` | `false` | `false`, `true` | Тип |
| `deblockLumaActive` | Убирать артефакты сжатия в яркостном канале. | `boolean` | `false` | `false`, `true` | Тип |
| `deblockChromaActive` | Убирать артефакты сжатия в цветовых каналах. | `boolean` | `false` | `false`, `true` | Тип |
| `deblockStrength` | Сила подавления артефактов сжатия. | `integer` | `1` | `1..14` | Тип |
| `deblockQuality` | Уровень качества подавления артефактов сжатия. | `string` | `"med"` | `low`, `med`, `high`, `veryHigh` | Тип |
| `deblockWhenFree` | Подавлять артефакты сжатия только в составе NGU Sharp без отдельного прохода. | `boolean` | `false` | `false`, `true` | Тип |
| `denoiseLumaActive` | Убирать случайный шум яркости. | `boolean` | `false` | `false`, `true` | Тип |
| `denoiseChromaActive` | Убирать случайный цветовой шум. | `boolean` | `false` | `false`, `true` | Тип |
| `denoiseStrength` | Сила шумоподавления. | `integer` | `1` | `1..10` | Тип |

<a id="enhancements"></a>

### Улучшение изображения · 17

Префикс: `/root/processing/enhancements/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `lumaSharpen` | Включить LumaSharpen. | `boolean` | `false` | `false`, `true` | Тип |
| `lumaSharpenStrength` | Сила LumaSharpen. | `integer` | `65` | `10..1000` | Тип |
| `adaptiveSharpen` | Включить AdaptiveSharpen. | `boolean` | `false` | `false`, `true` | Тип |
| `adaptiveSharpenStrength` | Сила AdaptiveSharpen. | `integer` | `5` | `1..100` | Тип |
| `adaptiveSharpenLinear` | Выполнять AdaptiveSharpen в линейном свете. | `boolean` | `true` | `false`, `true` | Тип |
| `sharpenEdges` | Повысить резкость границ (sharpen edges). | `boolean` | `false` | `false`, `true` | Тип |
| `sharpenEdgesStrength` | Сила sharpen edges. | `integer` | `10` | `1..40` | Тип |
| `crispenEdges` | Подчеркнуть контуры (crispen edges). | `boolean` | `false` | `false`, `true` | Тип |
| `crispenEdgesLL` | Выполнять crispen edges в линейном свете. | `boolean` | `false` | `false`, `true` | Тип |
| `crispenEdgesStrength` | Сила crispen edges. | `integer` | `10` | `1..40` | Тип |
| `thinEdges` | Сделать линии тоньше. | `boolean` | `false` | `false`, `true` | Тип |
| `thinEdgesStrength` | Сила утончения линий. | `integer` | `10` | `1..80` | Тип |
| `enhanceDetail` | Усилить мелкие детали. | `boolean` | `false` | `false`, `true` | Тип |
| `enhanceDetailStrength` | Сила усиления деталей. | `integer` | `10` | `1..40` | Тип |
| `sharpenAB` | Ограничить утолщение контуров при повышении резкости. | `boolean` | `true` | `false`, `true` | Тип |
| `sharpenABStrength` | Сила ограничения утолщения контуров. | `integer` | `100` | `1..150` | Тип |
| `sharpenAR` | Подавлять звон при повышении резкости. | `boolean` | `true` | `false`, `true` | Тип |

<a id="zoomControl"></a>

### Масштаб кадра, полосы и субтитры · 25

Префикс: `/root/processing/zoomControl/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `noSmallScaling` | Отключать масштабирование при небольшой разнице размеров. | `boolean` | `true` | `false`, `true` | Тип |
| `noSmallScalingValue` | Порог для пропуска масштабирования. | `integer` | `2` | `1..50` | Тип |
| `moveSubs` | Перемещать субтитры. | `boolean` | `true` | `false`, `true` | Тип |
| `moveSubsUp` | Поднять субтитры в активную область видео. | `boolean` | `false` | `false`, `true` | Тип |
| `detectBars` | Автоматически обнаруживать чёрные полосы в самом видео. | `boolean` | `false` | `false`, `true` | Тип |
| `arChange` | Выбирать единый масштаб при изменении полос. | `boolean` | `false` | `false`, `true` | Тип |
| `arChangeValue` | Параметр единого масштаба для меняющихся полос. | `integer` | `0` | `0..100` | Тип |
| `quickArChange` | Особая обработка частых изменений полос. | `boolean` | `false` | `false`, `true` | Тип |
| `quickArChangeZoom` | Выбирать общий масштаб при частых изменениях. | `boolean` | `false` | `false`, `true` | Тип |
| `quickArChangeDelayValue` | Минимальный интервал между переключениями масштаба. | `integer` | `2` | `2..45` | Тип |
| `quickArChangeZoomValue` | Параметр общего масштаба при частых изменениях. | `integer` | `0` | `0..100` | Тип |
| `reportBars` | Уведомлять плеер об обрезке чёрных полос. | `boolean` | `false` | `false`, `true` | Тип |
| `reportBarsValue` | Параметр уведомления плеера об обрезке. | `integer` | `2` | `0..45` | Тип |
| `shiftImage` | Всегда сдвигать изображение. | `boolean` | `false` | `false`, `true` | Тип |
| `shiftImageUp` | Сдвигать к верхнему краю экрана. | `boolean` | `true` | `false`, `true` | Тип |
| `dontCropSubs` | Оставлять полосы видимыми, если они содержат субтитры. | `boolean` | `false` | `false`, `true` | Тип |
| `dontCropSubsValue` | Параметр сохранения полос с субтитрами. | `integer` | `45` | `0..5400` | Тип |
| `cleanImageBorders` | Подрезать края изображения для очистки. | `boolean` | `false` | `false`, `true` | Тип |
| `cleanImageBordersValue` | Величина подрезки краёв изображения. | `integer` | `1` | `1..7` | Тип |
| `cleanBarsBorders` | Подрезать границы чёрных полос. | `boolean` | `false` | `false`, `true` | Тип |
| `cleanBarsBordersValue` | Величина подрезки границ полос. | `integer` | `1` | `1..7` | Тип |
| `reduceBigBars` | Уменьшать большие чёрные полосы. | `boolean` | `false` | `false`, `true` | Тип |
| `reduceBigBarsValue` | Величина уменьшения больших полос. | `integer` | `25` | `1..100` | Тип |
| `cropSmallBars` | Убирать небольшие полосы увеличением изображения. | `boolean` | `false` | `false`, `true` | Тип |
| `cropBars` | Обрезать чёрные полосы. | `boolean` | `false` | `false`, `true` | Тип |

<a id="scalingParent"></a>

## Масштабирование

<a id="chromaUp"></a>

### Увеличение разрешения цветности · 12

Префикс: `/root/scalingParent/chromaUp/` · [К оглавлению](#toc)

Поле chromaUp выбирает метод. Поля Last* хранят последние варианты настройки отдельных методов и сами по себе не подтверждают активацию алгоритма.

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `chromaUp` | Алгоритм увеличения разрешения цветности. | `string` | `"Bicubic60"` | [E05 · 56 вар.](#E05) | Тип |
| `chromaUpLastCubic` | Последний вариант кубического фильтра цветности. | `string` | `"Bicubic60"` | [E06 · 13 вар.](#E06) | Тип |
| `chromaUpLastLanczos` | Последний параметр Lanczos для цветности. | `string` | `"3"` | `3`, `4`, `8` | Тип |
| `chromaUpLastSpline` | Последний параметр Spline для цветности. | `string` | `"36"` | `36`, `64` | Тип |
| `chromaUpLastSuperXbr` | Последний параметр Super-xBR для цветности. | `string` | `"100"` | `25`, `50`, `75`, `100`, `125`, `150` | Тип |
| `chromaUpLastNnedi` | Последний параметр NNEDI3 для цветности. | `string` | `"16"` | `16`, `32`, `64`, `128`, `256` | Тип |
| `chromaUpLastNGU` | Последний параметр NGU для цветности. В этом снимке low не входит в допустимый список. | `string` | `"low"` | `med`, `high`, `veryHigh` | Тип |
| `chromaUpLastBilateral` | Последний вариант двустороннего фильтра цветности. | `string` | `"soft"` | `old`, `soft`, `sharp` | Тип |
| `chromaUpLastRecon` | Последний вариант реконструкции цветности. | `string` | `"soft"` | `soft`, `sharp`, `placebo`, `sharpDenoise`, `placeboDenoise` | Тип |
| `chromaAntiRinging` | Подавление звона при увеличении разрешения цветности. | `boolean` | `false` | `false`, `true` | Тип |
| `superChromaRes` | Включить SuperRes для цветности. | `boolean` | `false` | `false`, `true` | Тип |
| `superChromaResStrength` | Сила SuperChromaRes. | `integer` | `3` | `1..4` | Тип |

<a id="lumaDown"></a>

### Уменьшение изображения · 10

Префикс: `/root/scalingParent/lumaDown/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `lumaDown` | Алгоритм уменьшения изображения. | `string` | `"Bicubic150"` | [E07 · 29 вар.](#E07) | Тип |
| `lumaDownLastCubic` | Последний кубический фильтр уменьшения. | `string` | `"Bicubic150"` | [E06 · 13 вар.](#E06) | Тип |
| `lumaDownLastLanczos` | Последний параметр Lanczos при уменьшении. | `string` | `"3"` | `3`, `4`, `8` | Тип |
| `lumaDownLastSpline` | Последний параметр Spline при уменьшении. | `string` | `"36"` | `36`, `64` | Тип |
| `lumaDownLastSSIM` | Последний режим SSIM при уменьшении. | `string` | `"1D100"` | `1D25`, `1D50`, `1D75`, `1D100`, `2D25`, `2D50`, `2D75`, `2D100` | Тип |
| `lumaDownLinear` | Уменьшать в линейном свете. | `boolean` | `false` | `false`, `true` | Тип |
| `lumaDownAntiRinging` | Подавлять звон при уменьшении. | `boolean` | `false` | `false`, `true` | Тип |
| `lumaDownAntiRingingSoft` | Выбор мягкого или строгого варианта подавления звона. | `boolean` | `false` | `false`, `true` | Тип |
| `ssimAB` | Ограничивать утолщение контуров для SSIM. | `boolean` | `false` | `false`, `true` | Тип |
| `ssimABStrength` | Сила ограничения утолщения контуров для SSIM. | `integer` | `100` | `1..150` | Тип |

<a id="lumaUp"></a>

### Увеличение изображения · 26

Префикс: `/root/scalingParent/lumaUp/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `lumaUp` | Алгоритм увеличения изображения. | `string` | `"Lanczos3"` | [E08 · 27 вар.](#E08) | Тип |
| `lumaUpLastCubic` | Последний кубический фильтр увеличения. | `string` | `"Bicubic60"` | [E06 · 13 вар.](#E06) | Тип |
| `lumaUpLastLanczos` | Последний параметр Lanczos при увеличении. | `string` | `"3"` | `3`, `4`, `8` | Тип |
| `lumaUpLastSpline` | Последний параметр Spline при увеличении. | `string` | `"36"` | `36`, `64` | Тип |
| `lumaUpNnediLumaDoubleQuality` | NNEDI3: качество удвоения разрешения яркости. | `string` | `"32"` | `16`, `32`, `64`, `128`, `256` | Тип |
| `lumaUpNnediLumaQuadQuality` | NNEDI3: качество учетверения разрешения яркости. | `string` | `"auto"` | `auto`, `disabled`, `16`, `32`, `64`, `128`, `256` | Тип |
| `lumaUpNnediChromaQuality` | NNEDI3: качество обработки цветности. | `string` | `"auto"` | `auto`, `normal`, `high`, `veryHigh` | Тип |
| `lumaUpNnediDoubleActivate` | NNEDI3: условие удвоения разрешения. | `string` | `"auto"` | `auto`, `2.0x`, `1.5x`, `1.2x`, `always`, `supersampling` | Тип |
| `lumaUpNnediQuadActivate` | NNEDI3: условие учетверения разрешения. | `string` | `"auto"` | `auto`, `4.0x`, `3.0x`, `2.4x`, `always` | Тип |
| `lumaUpNnediUpscaleAlgo` | NNEDI3: алгоритм увеличения после удвоения. | `string` | `"auto"` | [E09 · 6 вар.](#E09) | Тип |
| `lumaUpNnediDownscaleAlgo` | NNEDI3: алгоритм уменьшения после удвоения. | `string` | `"auto"` | [E10 · 12 вар.](#E10) | Тип |
| `lumaUpNguLumaDoubleQuality` | NGU: качество удвоения разрешения яркости. | `string` | `"med"` | `low`, `med`, `high`, `veryHigh` | Тип |
| `lumaUpNguLumaQuadQuality` | NGU: качество учетверения разрешения яркости. | `string` | `"auto"` | [E11 · 10 вар.](#E11) | Тип |
| `lumaUpNguChromaQuality` | NGU: качество обработки цветности. | `string` | `"auto"` | `auto`, `normal`, `high`, `veryHigh` | Тип |
| `lumaUpNguDoubleActivate` | NGU: условие удвоения разрешения. | `string` | `"auto"` | `auto`, `2.0x`, `1.5x`, `1.2x`, `always`, `supersampling` | Тип |
| `lumaUpNguQuadActivate` | NGU: условие учетверения разрешения. | `string` | `"auto"` | `auto`, `4.0x`, `3.0x`, `2.4x`, `always` | Тип |
| `lumaUpNguUpscaleAlgo` | NGU: алгоритм увеличения после удвоения. | `string` | `"auto"` | [E09 · 6 вар.](#E09) | Тип |
| `lumaUpNguDownscaleAlgo` | NGU: алгоритм уменьшения после удвоения. | `string` | `"auto"` | [E10 · 12 вар.](#E10) | Тип |
| `lumaUpSuperXbrDoubleAlgo` | Super-xBR: параметр удвоения. | `string` | `"100"` | `25`, `50`, `75`, `100`, `125`, `150` | Тип |
| `lumaUpSuperXbrQuadAlgo` | Super-xBR: параметр учетверения. | `string` | `"auto"` | `auto`, `disabled`, `25`, `50`, `75`, `100`, `125`, `150` | Тип |
| `lumaUpSuperXbrDoubleActivate` | Super-xBR: условие удвоения разрешения. | `string` | `"auto"` | `auto`, `2.0x`, `1.5x`, `1.2x`, `always`, `supersampling` | Тип |
| `lumaUpSuperXbrQuadActivate` | Super-xBR: условие учетверения разрешения. | `string` | `"auto"` | `auto`, `4.0x`, `3.0x`, `2.4x`, `always` | Тип |
| `lumaUpSuperXbrUpscaleAlgo` | Super-xBR: алгоритм увеличения после удвоения. | `string` | `"auto"` | [E09 · 6 вар.](#E09) | Тип |
| `lumaUpSuperXbrDownscaleAlgo` | Super-xBR: алгоритм уменьшения после удвоения. | `string` | `"auto"` | [E10 · 12 вар.](#E10) | Тип |
| `lumaUpSigmoidal` | Увеличивать яркостный канал в сигмоидальном пространстве. | `boolean` | `false` | `false`, `true` | Тип |
| `lumaUpAntiRinging` | Подавлять звон при увеличении изображения. | `boolean` | `false` | `false`, `true` | Тип |

<a id="upRefine"></a>

### Доработка после увеличения · 28

Префикс: `/root/scalingParent/upRefine/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `upRefSharpenEdges` | Повысить резкость границ (sharpen edges). | `boolean` | `false` | `false`, `true` | Тип |
| `upRefSharpenEdgesStrength` | Сила sharpen edges. | `integer` | `10` | `1..40` | Тип |
| `upRefCrispenEdges` | Подчеркнуть контуры (crispen edges). | `boolean` | `false` | `false`, `true` | Тип |
| `upRefCrispenEdgesLL` | Выполнять crispen edges в линейном свете. | `boolean` | `false` | `false`, `true` | Тип |
| `upRefCrispenEdgesStrength` | Сила crispen edges. | `integer` | `10` | `1..40` | Тип |
| `upRefThinEdges` | Сделать линии тоньше. | `boolean` | `false` | `false`, `true` | Тип |
| `upRefThinEdgesStrength` | Сила утончения линий. | `integer` | `10` | `1..80` | Тип |
| `upRefEnhanceDetail` | Усилить мелкие детали. | `boolean` | `false` | `false`, `true` | Тип |
| `upRefEnhanceDetailStrength` | Сила усиления деталей. | `integer` | `10` | `1..40` | Тип |
| `upRefSoftenEdges` | Смягчать контуры. | `boolean` | `false` | `false`, `true` | Тип |
| `upRefSoftenEdgesStrength` | Сила смягчения контуров. | `integer` | `2` | `1..3` | Тип |
| `upRefAddGrain` | Добавить зерно. | `boolean` | `false` | `false`, `true` | Тип |
| `upRefAddGrainStrength` | Сила зерна. | `integer` | `2` | `1..4` | Тип |
| `refineOnce` | Выполнять улучшение один раз после завершения увеличения. | `boolean` | `false` | `false`, `true` | Тип |
| `upRefLumaSharpen` | Включить LumaSharpen. | `boolean` | `false` | `false`, `true` | Тип |
| `upRefLumaSharpenStrength` | Сила LumaSharpen. | `integer` | `65` | `10..1000` | Тип |
| `upRefAdaptiveSharpen` | Включить AdaptiveSharpen. | `boolean` | `false` | `false`, `true` | Тип |
| `upRefAdaptiveSharpenStrength` | Сила AdaptiveSharpen. | `integer` | `5` | `1..100` | Тип |
| `upRefAdaptiveSharpenLinear` | Выполнять AdaptiveSharpen в линейном свете. | `boolean` | `true` | `false`, `true` | Тип |
| `upRefSharpenAB` | Ограничить утолщение контуров при повышении резкости. | `boolean` | `false` | `false`, `true` | Тип |
| `upRefSharpenABStrength` | Сила ограничения утолщения контуров. | `integer` | `100` | `1..150` | Тип |
| `upRefSharpenAR` | Подавлять звон при повышении резкости. | `boolean` | `true` | `false`, `true` | Тип |
| `superRes` | Включить SuperRes. | `boolean` | `false` | `false`, `true` | Тип |
| `superResStrength` | Сила SuperRes. | `integer` | `3` | `1..4` | Тип |
| `superResLinear` | Выполнять SuperRes в линейном свете. | `boolean` | `false` | `false`, `true` | Тип |
| `superResAB` | Ограничить утолщение контуров в SuperRes. | `boolean` | `false` | `false`, `true` | Тип |
| `superResABStrength` | Сила ограничения утолщения контуров в SuperRes. | `integer` | `100` | `1..150` | Тип |
| `superResAR` | Подавлять звон в SuperRes. | `boolean` | `false` | `false`, `true` | Тип |

<a id="rendering"></a>

## Рендеринг и вывод

<a id="basicRendering"></a>

### Общие настройки и очереди · 16

Префикс: `/root/rendering/basicRendering/` · [К оглавлению](#toc)

При включённом autoQueueSize числа cpuQueueSize и gpuQueueSize не обязательно совпадают с фактическими размерами очередей.

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `managedUpload` | Использовать управляемые текстуры загрузки (Windows XP). | `boolean` | `false` | `false`, `true` | Тип |
| `uploadInRenderThread` | Загружать кадры в потоке рендеринга. | `boolean` | `true` | `false`, `true` | Тип |
| `delayPlaybackStart2` | Задержать старт до заполнения очереди рендеринга. | `boolean` | `false` | `false`, `true` | Тип |
| `delaySeek` | Задерживать воспроизведение и после перемотки. | `boolean` | `false` | `false`, `true` | Тип |
| `enableOverlay` | Включить оконный оверлей (Windows 7 и новее). | `boolean` | `false` | `false`, `true` | Тип |
| `enableExclusive` | Автоматически включать полноэкранный эксклюзивный режим. | `boolean` | `false` | `false`, `true` | Тип |
| `disableAero` | Отключать композицию рабочего стола (Vista и Windows 7). | `boolean` | `false` | `false`, `true` | Тип |
| `disableAeroCfg` | Когда отключать композицию рабочего стола. | `string` | `"while media player is in fullscreen mode"` | [E12 · 4 вар.](#E12) | Тип |
| `separateDevice` | Отдельное устройство для вывода кадров (Vista и новее). | `boolean` | `false` | `false`, `true` | Тип |
| `useD3d11` | Использовать Direct3D 11 для вывода кадров. | `boolean` | `true` | `false`, `true` | Тип |
| `d3d11noDelay` | Выводить кадр на каждом VSync. | `boolean` | `true` | `false`, `true` | Тип |
| `dxvaDevice` | Отдельное устройство для обработки DXVA. | `boolean` | `false` | `false`, `true` | Тип |
| `splitNv12ViaOpenCL` | Обрабатывать поверхности DXVA NV12 через OpenCL (Intel, AMD). | `boolean` | `false` | `false`, `true` | Тип |
| `autoQueueSize` | Автоматически подбирать размеры очередей по памяти GPU. | `boolean` | `true` | `false`, `true` | **Тест** |
| `cpuQueueSize` | Заданный размер очереди CPU, не её текущее заполнение. | `integer` | `16` | `4..128` | Тип |
| `gpuQueueSize` | Заданный размер очереди GPU, не её текущее заполнение. | `integer` | `8` | `4..24` | Тип |

<a id="windowedTweaks"></a>

### Оконный режим · 7

Префикс: `/root/rendering/windowedTweaks/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `backbufferCount` | Количество задних буферов. | `integer` | `3` | `1..8` | Тип |
| `flushAfterRenderSteps` | Команда flush после этапов рендеринга. | `string` | `"flush"` | [E13 · 4 вар.](#E13) | Тип |
| `flushAfterLastStep` | Команда flush после последнего этапа. | `string` | `"flush & wait (sleep)"` | [E13 · 4 вар.](#E13) | Тип |
| `flushAfterBackbuffer` | Команда flush после работы с задним буфером. | `string` | `"don't flush"` | [E13 · 4 вар.](#E13) | Тип |
| `flushAfterPresent` | Команда flush после Present. | `string` | `"don't flush"` | [E13 · 4 вар.](#E13) | Тип |
| `oldWindowedPath` | Использовать старый путь оконного рендеринга. | `boolean` | `false` | `false`, `true` | Тип |
| `preRenderFramesWindowed` | Количество заранее переданных на вывод кадров в оконном режиме. | `integer` | `8` | `1..16` | Тип |

<a id="exclusiveSettings"></a>

### Полноэкранный эксклюзивный режим · 12

Префикс: `/root/rendering/exclusiveSettings/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `enableSeekbar` | Показывать полосу перемотки. | `boolean` | `true` | `false`, `true` | Тип |
| `exclusiveDelay` | Задержать переход в эксклюзивный режим на три секунды. | `boolean` | `true` | `false`, `true` | Тип |
| `oldExclusivePath` | Использовать старый путь эксклюзивного вывода. | `boolean` | `false` | `false`, `true` | Тип |
| `presentThread` | Выполнять вывод кадров в отдельном потоке. | `boolean` | `false` | `false`, `true` | Тип |
| `avoidGlitches` | Ограничивать время рендеринга для предотвращения сбоев вывода. | `boolean` | `false` | `false`, `true` | Тип |
| `overshootMaxLatency` | Разрешить превышение максимальной задержки кадра (Vista и новее). | `boolean` | `false` | `false`, `true` | Тип |
| `preRenderFrames` | Количество заранее переданных на вывод кадров в эксклюзивном режиме. | `integer` | `8` | `1..16` | Тип |
| `backbufferCountExcl` | Количество задних буферов в эксклюзивном режиме. | `integer` | `3` | `1..8` | Тип |
| `flushAfterRenderStepsExcl` | Команда flush после этапов рендеринга. | `string` | `"flush"` | [E13 · 4 вар.](#E13) | Тип |
| `flushAfterLastStepExcl` | Команда flush после последнего этапа. | `string` | `"flush & wait (sleep)"` | [E13 · 4 вар.](#E13) | Тип |
| `flushAfterBackbufferExcl` | Команда flush после работы с задним буфером. | `string` | `"don't flush"` | [E13 · 4 вар.](#E13) | Тип |
| `flushAfterPresentExcl` | Команда flush после Present. | `string` | `"don't flush"` | [E13 · 4 вар.](#E13) | Тип |

<a id="3dSettings"></a>

### Стерео 3D · 6

Префикс: `/root/rendering/3dSettings/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `3d` | Включить воспроизведение стерео 3D. | `boolean` | `true` | `false`, `true` | Тип |
| `play2dAction` | Менять настройку стерео 3D ОС для всех экранов при показе 2D. | `boolean` | `false` | `false`, `true` | Тип |
| `play2dEnable` | Целевое состояние стерео 3D ОС при показе 2D. | `boolean` | `false` | `false`, `true` | Тип |
| `play3dAction` | Менять настройку стерео 3D ОС для всех экранов при показе 3D. | `boolean` | `false` | `false`, `true` | Тип |
| `play3dEnable` | Целевое состояние стерео 3D ОС при показе 3D. | `boolean` | `true` | `false`, `true` | Тип |
| `restore3d` | Вернуть настройки стерео 3D ОС при закрытии плеера. | `boolean` | `false` | `false`, `true` | Тип |

<a id="smoothMotion"></a>

### Smooth Motion · 2

Префикс: `/root/rendering/smoothMotion/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `smoothMotionEnabled` | Включить преобразование частоты кадров Smooth Motion. | `boolean` | `false` | `false`, `true` | Тип |
| `smoothMotionMode` | Условие включения Smooth Motion. | `string` | `"avoidJudder"` | `avoidJudder`, `almostAlways`, `always` | Тип |

<a id="dithering"></a>

### Дизеринг · 4

Префикс: `/root/rendering/dithering/` · [К оглавлению](#toc)

Проверьте dontDither: при отключённом дизеринге выбранный алгоритм может сохраняться в дереве без видимого эффекта.

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `ditheringAlgo` | Алгоритм дизеринга. | `string` | `"ordered"` | `random`, `ordered`, `errorDifLowNoise`, `errorDifMedNoise` | **Тест** |
| `dontDither` | Отключить дизеринг. | `boolean` | `false` | `false`, `true` | Тип |
| `coloredDither` | Использовать цветной шум. | `boolean` | `true` | `false`, `true` | Тип |
| `dynamicDither` | Менять рисунок дизеринга на каждом кадре. | `boolean` | `true` | `false`, `true` | Тип |

<a id="screenshots"></a>

### Снимки экрана · 11

Префикс: `/root/rendering/screenshots/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `customScreenshotZoom` | Задать масштаб снимка экрана вручную. | `boolean` | `false` | `false`, `true` | Тип |
| `screenshotZoom` | Масштаб или размер снимка, строковый код. | `string` | `"100"` | `encoded`, `50`, `100`, `200`, `300`, `400`, `800`, `720`, `1080`, `2160` | Тип |
| `dontScreenshotSubtitles` | Не рисовать субтитры на снимке. | `boolean` | `false` | `false`, `true` | Тип |
| `dontScreenshotOsd` | Не рисовать OSD на снимке. | `boolean` | `true` | `false`, `true` | Тип |
| `dontScreenshotArtifactRemoval` | Пропустить устранение артефактов. | `boolean` | `false` | `false`, `true` | Тип |
| `dontScreenshotEnhancements` | Пропустить улучшение изображения. | `boolean` | `false` | `false`, `true` | Тип |
| `dontScreenshotUpRefinements` | Пропустить улучшение после масштабирования. | `boolean` | `false` | `false`, `true` | Тип |
| `dontScreenshotShaders` | Не выполнять пользовательские шейдеры. | `boolean` | `false` | `false`, `true` | Тип |
| `dontScreenshotCalibration` | Пропустить цветовую коррекцию, гамму и калибровку. | `boolean` | `true` | `false`, `true` | Тип |
| `screenshotHqScaling` | Использовать высококачественное масштабирование. | `boolean` | `true` | `false`, `true` | Тип |
| `screenshotLumaUpAlgo` | Алгоритм увеличения изображения для снимков. | `string` | `"NguStandardGrain"` | [E14 · 6 вар.](#E14) | Тип |

<a id="tradeQuality"></a>

### Качество и быстродействие · 21

Префикс: `/root/rendering/tradeQuality/` · [К оглавлению](#toc)

Обращайте внимание на отрицание в описании: true может означать отказ от обработки или снижение точности.

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `gammaBlending` | Не смешивать кадры Smooth Motion в линейном свете. | `boolean` | `false` | `false`, `true` | Тип |
| `gammaDithering` | Не выполнять дизеринг в линейном свете. | `boolean` | `true` | `false`, `true` | Тип |
| `halfDxvaDeintFramerate` | Использовать половинную частоту кадров при деинтерлейсинге DXVA. | `boolean` | `false` | `false`, `true` | Тип |
| `10bitChroma` | Применять 10-битный буфер цветности вместо 16-битного. | `boolean` | `false` | `false`, `true` | Тип |
| `10bitLuma` | Применять 10-битный буфер изображения вместо 16-битного. | `boolean` | `false` | `false`, `true` | Тип |
| `customShadersTv` | Выполнять пользовательские шейдеры в видеодиапазоне вместо уровней ПК. | `boolean` | `false` | `false`, `true` | Тип |
| `fastSubtitles` | Предпочитать скорость отрисовки субтитров качеству. | `boolean` | `true` | `false`, `true` | Тип |
| `noDeintCopyback` | Не использовать copyback для деинтерлейсинга DXVA (Intel, NVIDIA). | `boolean` | `false` | `false`, `true` | Тип |
| `noDecodeCopyback` | Не использовать copyback для декодирования DXVA (Intel, NVIDIA). | `boolean` | `false` | `false`, `true` | Тип |
| `noGradientAngles` | Не анализировать углы градиентов при дебандинге. | `boolean` | `true` | `false`, `true` | Тип |
| `3dlutLowerBitdepth` | Уменьшить разрядность калибровочной 3D LUT yCMS. | `boolean` | `false` | `false`, `true` | Тип |
| `3dlutBitdepth` | Разрядность 3D LUT. | `integer` | `7` | `6..7` | Тип |
| `downscalePath` | Масштабировать цветность отдельно, если это экономит ресурсы. | `boolean` | `true` | `false`, `true` | Тип |
| `dumbToneMapping` | Допустить снижение точности тонмаппинга и преобразования охвата. | `boolean` | `true` | `false`, `true` | Тип |
| `fastRepair` | Допустить снижение качества яркостного канала HDR. | `boolean` | `true` | `false`, `true` | Тип |
| `staticHdr` | Не измерять пиковую яркость каждого HDR-кадра. | `boolean` | `false` | `false`, `true` | Тип |
| `dontRerenderFades` | Не рендерить кадры повторно при появлении или затухании изображения. | `boolean` | `true` | `false`, `true` | Тип |
| `dxvaChromaWhenDecode` | Масштабировать цветность через DXVA при нативном декодировании DXVA. | `boolean` | `true` | `false`, `true` | Тип |
| `dxvaChromaWhenDeint` | Масштабировать цветность через DXVA при деинтерлейсинге DXVA. | `boolean` | `true` | `false`, `true` | Тип |
| `mayLoseBtb` | Допустить потерю уровней BTB и WTW ради скорости. | `boolean` | `false` | `false`, `true` | Тип |
| `dxvaTrustMatrix` | Доверять DXVA преобразование цветов и уровней. | `boolean` | `false` | `false`, `true` | Тип |

<a id="config"></a>

## Конфигурация и клавиши

<a id="folders"></a>

### Файлы измерений · 2

Префикс: `/root/config/folders/` · [К оглавлению](#toc)

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `measurementFolder` | Папка файлов измерений. | `string` | `""` | Нет списка | Чт. |
| `ignoreMeasureFiles` | Игнорировать файлы измерений. | `boolean` | `false` | `false`, `true` | Чт. |

<a id="keys"></a>

### Горячие клавиши · 95

Префикс: `/root/config/keys/` · [К оглавлению](#toc)

Это привязки, а не команды управления. Кроме keysOnlyIfFocused, все поля здесь имеют тип string. Назначение описывает действие клавиши, не её текущую комбинацию. Пустой default не доказывает, что сочетание не назначено. В частности, keyDebugOsd и keyResetStats не содержат показаний статистики.

| ID | Назначение | Тип | По умолчанию | Диапазон / варианты | Запись |
| --- | --- | --- | --- | --- | --- |
| `keysOnlyIfFocused` | Принимать горячие клавиши, только если плеер в фокусе. | `boolean` | `true` | `false`, `true` | Чт. |
| `keyFreezeReport` | Создать отчёт о зависании. | `string` | `""` | Нет списка | Чт. |
| `keySettings` | Открыть окно настроек. | `string` | `""` | Нет списка | Чт. |
| `keyDebugOsd` | Показать или скрыть диагностическое OSD. | `string` | `""` | Нет списка | Чт. |
| `keyResetStats` | Обнулить счётчики диагностического OSD. | `string` | `""` | Нет списка | Чт. |
| `keySeekbarToggle` | Переключить видимость полосы перемотки. | `string` | `""` | Нет списка | Чт. |
| `keySeekbarShow` | Показать полосу перемотки на пять секунд. | `string` | `""` | Нет списка | Чт. |
| `keyOutputLevels` | Переключить выходные уровни. | `string` | `""` | Нет списка | Чт. |
| `keySourceLevels` | Переключить уровни источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceBlackInc` | Повысить уровень чёрного источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceBlackDec` | Понизить уровень чёрного источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceWhiteInc` | Повысить уровень белого источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceWhiteDec` | Понизить уровень белого источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceBrightnessInc` | Повысить яркость источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceBrightnessDec` | Понизить яркость источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceContrastInc` | Повысить контраст источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceContrastDec` | Понизить контраст источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceSaturationInc` | Повысить насыщенность источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceSaturationDec` | Понизить насыщенность источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceHueInc` | Увеличить сдвиг оттенка источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceHueDec` | Уменьшить сдвиг оттенка источника. | `string` | `""` | Нет списка | Чт. |
| `keySourceColorControlReset` | Сбросить цветовые коррекции источника. | `string` | `""` | Нет списка | Чт. |
| `keyMatrix` | Переключить матрицу декодирования. | `string` | `""` | Нет списка | Чт. |
| `keyPrimaries` | Переключить основные цвета источника. | `string` | `""` | Нет списка | Чт. |
| `keyPrimariesEbu` | Задать основные цвета EBU/PAL. | `string` | `""` | Нет списка | Чт. |
| `keyPrimaries709` | Задать основные цвета BT.709. | `string` | `""` | Нет списка | Чт. |
| `keyPrimariesSmpteC` | Задать основные цвета SMPTE C. | `string` | `""` | Нет списка | Чт. |
| `keyPrimaries2020` | Задать основные цвета BT.2020. | `string` | `""` | Нет списка | Чт. |
| `keyPrimariesDci` | Задать основные цвета DCI-P3. | `string` | `""` | Нет списка | Чт. |
| `keyDeint` | Переключить деинтерлейсинг. | `string` | `""` | Нет списка | Чт. |
| `keyDeintFieldOrder` | Переключить порядок полей. | `string` | `""` | Нет списка | Чт. |
| `keyDeintContentType` | Переключить тип материала для деинтерлейсинга. | `string` | `""` | Нет списка | Чт. |
| `keyDeintContentTypeFilm` | Выбрать режим «кино». | `string` | `""` | Нет списка | Чт. |
| `keyDeintContentTypeVideo` | Выбрать режим «видео». | `string` | `""` | Нет списка | Чт. |
| `keyDeintContentTypeAuto` | Включить автоматическое распознавание типа. | `string` | `""` | Нет списка | Чт. |
| `keyDeband` | Переключить силу дебандинга. | `string` | `""` | Нет списка | Чт. |
| `keyDebandOnOff` | Включить или выключить дебандинг. | `string` | `""` | Нет списка | Чт. |
| `keyDebandCustom` | Переключить пользовательские настройки дебандинга. | `string` | `""` | Нет списка | Чт. |
| `keyDering` | Переключить подавление звона. | `string` | `""` | Нет списка | Чт. |
| `keyDeblock` | Переключить устранение артефактов сжатия. | `string` | `""` | Нет списка | Чт. |
| `keyDeblockStrengthInc` | Усилить подавление артефактов сжатия. | `string` | `""` | Нет списка | Чт. |
| `keyDeblockStrengthDec` | Ослабить подавление артефактов сжатия. | `string` | `""` | Нет списка | Чт. |
| `keyDenoise` | Переключить шумоподавление. | `string` | `""` | Нет списка | Чт. |
| `keyDenoiseStrengthInc` | Усилить шумоподавление. | `string` | `""` | Нет списка | Чт. |
| `keyDenoiseStrengthDec` | Ослабить шумоподавление. | `string` | `""` | Нет списка | Чт. |
| `keyDesiredGammaCurve` | Переключить желаемую гамма-кривую дисплея. | `string` | `""` | Нет списка | Чт. |
| `keyDesiredGammaValueInc` | Увеличить целевую гамму. | `string` | `""` | Нет списка | Чт. |
| `keyDesiredGammaValueDec` | Уменьшить целевую гамму. | `string` | `""` | Нет списка | Чт. |
| `keyFseEnable` | Разрешить автоматический эксклюзивный режим. | `string` | `""` | Нет списка | Чт. |
| `keyFseDisable` | Запретить автоматический эксклюзивный режим. | `string` | `""` | Нет списка | Чт. |
| `keyFseDisable10` | Запретить автоматический эксклюзивный режим на 10 секунд. | `string` | `""` | Нет списка | Чт. |
| `keyEnableSmoothMotion` | Включить Smooth Motion. | `string` | `""` | Нет списка | Чт. |
| `keyDisableSmoothMotion` | Выключить Smooth Motion. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAlgo` | Цветность: сменить алгоритм. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAlgoNearest` | Цветность: выбрать Nearest Neighbor. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAlgoBilinear` | Цветность: выбрать Bilinear. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAlgoCubic` | Цветность: выбрать Cubic. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAlgoLanczos` | Цветность: выбрать Lanczos. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAlgoSpline` | Цветность: выбрать Spline. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAlgoJinc` | Цветность: выбрать Jinc. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAlgoNGU` | Цветность: выбрать NGU. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAlgoParamInc` | Цветность: увеличить параметр алгоритма. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAlgoParamDec` | Цветность: уменьшить параметр алгоритма. | `string` | `""` | Нет списка | Чт. |
| `keyChromaAntiRing` | Цветность: переключить подавление звона. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAlgo` | Увеличение: сменить алгоритм. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAlgoNearest` | Увеличение: выбрать Nearest Neighbor. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAlgoBilinear` | Увеличение: выбрать Bilinear. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAlgoDxva` | Увеличение: выбрать DXVA2. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAlgoCubic` | Увеличение: выбрать Cubic. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAlgoLanczos` | Увеличение: выбрать Lanczos. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAlgoSpline` | Увеличение: выбрать Spline. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAlgoJinc` | Увеличение: выбрать Jinc. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAlgoParamInc` | Увеличение: увеличить параметр алгоритма. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAlgoParamDec` | Увеличение: уменьшить параметр алгоритма. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpAntiRing` | Увеличение: переключить подавление звона. | `string` | `""` | Нет списка | Чт. |
| `keyImageUpSigmoidal` | Увеличение: переключить сигмоидальное пространство. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownAlgo` | Уменьшение: сменить алгоритм. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownAlgoNearest` | Уменьшение: выбрать Nearest Neighbor. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownAlgoBilinear` | Уменьшение: выбрать Bilinear. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownAlgoDxva` | Уменьшение: выбрать DXVA2. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownAlgoCubic` | Уменьшение: выбрать Cubic. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownAlgoLanczos` | Уменьшение: выбрать Lanczos. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownAlgoSpline` | Уменьшение: выбрать Spline. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownAlgoParamInc` | Уменьшение: увеличить параметр алгоритма. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownAlgoParamDec` | Уменьшение: уменьшить параметр алгоритма. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownAntiRing` | Уменьшение: переключить подавление звона. | `string` | `""` | Нет списка | Чт. |
| `keyImageDownLinear` | Уменьшение: переключить линейный свет. | `string` | `""` | Нет списка | Чт. |
| `keyDisplayModeChanger` | Включить или отключить переключение видеорежима. | `string` | `""` | Нет списка | Чт. |
| `keyDisplayBitdepth` | Переключить разрядность дисплея. | `string` | `""` | Нет списка | Чт. |
| `keyDithering` | Включить или выключить дизеринг. | `string` | `""` | Нет списка | Чт. |
| `keyRotateRight` | Повернуть видео на 90° по часовой стрелке. | `string` | `""` | Нет списка | Чт. |
| `keyRotateLeft` | Повернуть видео на 90° против часовой стрелки. | `string` | `""` | Нет списка | Чт. |
| `key3dlut` | Включить или выключить 3D LUT. | `string` | `""` | Нет списка | Чт. |
| `key3dlutSplitScreen` | Переключить режим сравнения 3D LUT на разделённом экране. | `string` | `""` | Нет списка | Чт. |
| `keyRawScreenshot` | Сделать необработанный снимок кадра. | `string` | `""` | Нет списка | Чт. |

<a id="enums"></a>

## Варианты строк

[К оглавлению](#toc) · Перечислены все варианты длинных списков, без сокращений. Кавычки в JSON обозначают тип. Внутренние пробелы, знаки и регистр сохраняйте. Общий список используется несколькими ID только при полном совпадении вариантов и порядка.

<a id="E01"></a>

### E01 · 3dFormat

Поля: `3dFormat`.

`none`, `auto`, `side-by-side`, `top-and-bottom`, `line alternative`, `column alternative`.

<a id="E02"></a>

### E02 · calibrate

Поля: `calibrate`.

`disable calibration controls for this display`, `this display is already calibrated`, `calibrate this display by using yCMS`, `calibrate this display by using an external 3dlut file`.

<a id="E03"></a>

### E03 · displayPrimaries

Поля: `displayPrimaries`.

`BT.709 (HD)`, `BT.601 (SD)`, `PAL`, `BT.2020 (UHD)`, `DCI-P3`, `something else`, `Auto`.

<a id="E04"></a>

### E04 · displayGammaValue

Поля: `displayGammaValue`, `currentGammaValue`.

`1.80`, `1.85`, `1.90`, `1.95`, `2.00`, `2.05`, `2.10`, `2.15`, `2.20`, `2.25`, `2.30`, `2.35`, `2.40`, `2.45`, `2.50`, `2.55`, `2.60`, `2.65`, `2.70`, `2.75`, `2.80`.

<a id="E05"></a>

### E05 · chromaUp

Поля: `chromaUp`.

`Nearest Neighbor`, `Bilinear`, `Mitchell-Netravali`, `Catmull-Rom`, `Bicubic50`, `Bicubic60`, `Bicubic75`, `Bicubic100`, `Bicubic125`, `Bicubic150`, `SoftCubic50`, `SoftCubic60`, `SoftCubic70`, `SoftCubic80`, `SoftCubic100`, `Lanczos3`, `Lanczos4`, `Spline36`, `Spline64`, `Jinc3`, `Nnedi16`, `Nnedi32`, `Nnedi64`, `Nnedi128`, `Nnedi256`, `Nedi`, `SuperXbr25`, `SuperXbr50`, `SuperXbr75`, `SuperXbr100`, `SuperXbr125`, `SuperXbr150`, `BilateralOld`, `BilateralSoft`, `BilateralSharp`, `ReconSoft`, `ReconSharp`, `ReconPlacebo`, `ReconSharpDenoise`, `ReconPlaceboDenoise`, `NGUAntiAliasLow`, `NGUAntiAliasMed`, `NGUAntiAliasHigh`, `NGUAntiAliasVeryHigh`, `NGUSoftLow`, `NGUSoftMed`, `NGUSoftHigh`, `NGUSoftVeryHigh`, `NGUStandardLow`, `NGUStandardMed`, `NGUStandardHigh`, `NGUStandardVeryHigh`, `NGUSharpLow`, `NGUSharpMed`, `NGUSharpHigh`, `NGUSharpVeryHigh`.

<a id="E06"></a>

### E06 · chromaUpLastCubic

Поля: `chromaUpLastCubic`, `lumaDownLastCubic`, `lumaUpLastCubic`.

`Mitchell-Netravali`, `Catmull-Rom`, `Bicubic50`, `Bicubic60`, `Bicubic75`, `Bicubic100`, `Bicubic125`, `Bicubic150`, `SoftCubic50`, `SoftCubic60`, `SoftCubic70`, `SoftCubic80`, `SoftCubic100`.

<a id="E07"></a>

### E07 · lumaDown

Поля: `lumaDown`.

`Nearest Neighbor`, `Bilinear`, `Dxva`, `Mitchell-Netravali`, `Catmull-Rom`, `Bicubic50`, `Bicubic60`, `Bicubic75`, `Bicubic100`, `Bicubic125`, `Bicubic150`, `SoftCubic50`, `SoftCubic60`, `SoftCubic70`, `SoftCubic80`, `SoftCubic100`, `Lanczos3`, `Lanczos4`, `Spline36`, `Spline64`, `Jinc3`, `SSIM1D25`, `SSIM1D50`, `SSIM1D75`, `SSIM1D100`, `SSIM2D25`, `SSIM2D50`, `SSIM2D75`, `SSIM2D100`.

<a id="E08"></a>

### E08 · lumaUp

Поля: `lumaUp`.

`Nearest Neighbor`, `Bilinear`, `Dxva`, `Mitchell-Netravali`, `Catmull-Rom`, `Bicubic50`, `Bicubic60`, `Bicubic75`, `Bicubic100`, `Bicubic125`, `Bicubic150`, `SoftCubic50`, `SoftCubic60`, `SoftCubic70`, `SoftCubic80`, `SoftCubic100`, `Lanczos3`, `Lanczos4`, `Spline36`, `Spline64`, `Jinc3`, `SuperXbr`, `NNEDI3`, `NGUAntiAlias`, `NGUSoft`, `NGUStandard`, `NGUSharp`.

<a id="E09"></a>

### E09 · lumaUpNnediUpscaleAlgo

Поля: `lumaUpNnediUpscaleAlgo`, `lumaUpNguUpscaleAlgo`, `lumaUpSuperXbrUpscaleAlgo`.

`auto`, `Bilinear`, `Bicubic60`, `Bicubic60AR`, `Lanczos3AR`, `JincAR`.

<a id="E10"></a>

### E10 · lumaUpNnediDownscaleAlgo

Поля: `lumaUpNnediDownscaleAlgo`, `lumaUpNguDownscaleAlgo`, `lumaUpSuperXbrDownscaleAlgo`.

`auto`, `settings`, `Bilinear`, `Bicubic60`, `Bicubic60AR`, `Bicubic60ARLL`, `Bicubic150AR`, `Bicubic150ARLL`, `Lanczos3AR`, `Lanczos3ARLL`, `SSIM`, `SSIMLL`.

<a id="E11"></a>

### E11 · lumaUpNguLumaQuadQuality

Поля: `lumaUpNguLumaQuadQuality`.

`auto`, `disabled`, `2xlow`, `2xmed`, `2xhigh`, `2xveryHigh`, `4xlow`, `4xmed`, `4xhigh`, `4xveryHigh`.

<a id="E12"></a>

### E12 · disableAeroCfg

Поля: `disableAeroCfg`.

`during exclusive - windowed mode switch`, `while madVR is in exclusive mode`, `while media player is in fullscreen mode`, `always`.

<a id="E13"></a>

### E13 · flushAfterRenderSteps

Поля: `flushAfterRenderSteps`, `flushAfterLastStep`, `flushAfterBackbuffer`, `flushAfterPresent`, `flushAfterRenderStepsExcl`, `flushAfterLastStepExcl`, `flushAfterBackbufferExcl`, `flushAfterPresentExcl`.

`don't flush`, `flush`, `flush & wait (sleep)`, `flush & wait (loop)`.

<a id="E14"></a>

### E14 · screenshotLumaUpAlgo

Поля: `screenshotLumaUpAlgo`.

`NguAa`, `NguStandard`, `NguSharp`, `NguAaGrain`, `NguStandardGrain`, `NguSharpGrain`.

<a id="paths"></a>

## Полные пути

[К оглавлению](#toc) · Все 444 пути для поиска и копирования. Для дисплея подставьте свои значения вместо `{device}` и, где требуется, `{id}`. Каждый блок отсортирован по полному пути.

### Дисплеи и HDR

```text
/root/devices/{device}/calibration/calibrate
/root/devices/{device}/calibration/disableGpuGammaRamps
/root/devices/{device}/calibration/displayGammaCurve
/root/devices/{device}/calibration/displayGammaValue
/root/devices/{device}/calibration/displayPrimaries
/root/devices/{device}/calibration/external3dlutFile
/root/devices/{device}/calibration/external3dlutFile2020
/root/devices/{device}/calibration/external3dlutFile709
/root/devices/{device}/calibration/external3dlutFileDci
/root/devices/{device}/calibration/external3dlutFileNtsc
/root/devices/{device}/calibration/external3dlutFilePal
/root/devices/{device}/calibration/gammaMeasurements
/root/devices/{device}/calibration/gamutMeasurements
/root/devices/{device}/calibration/report2020
/root/devices/{device}/colorGamma/brightness
/root/devices/{device}/colorGamma/contrast
/root/devices/{device}/colorGamma/currentGammaCurve
/root/devices/{device}/colorGamma/currentGammaValue
/root/devices/{device}/colorGamma/enableGammaProcessing
/root/devices/{device}/colorGamma/hue
/root/devices/{device}/colorGamma/saturation
/root/devices/{device}/displayModes/changeDisplayModeOnPlay
/root/devices/{device}/displayModes/displayModesData
/root/devices/{device}/displayModes/enableDisplayModeChanger
/root/devices/{device}/displayModes/hackD3d
/root/devices/{device}/displayModes/restoreDisplayMode
/root/devices/{device}/displayModes/restoreDisplayModeOnClose
/root/devices/{device}/displayModes/slowdown
/root/devices/{device}/hdr/M1High
/root/devices/{device}/hdr/M1Thresh2New
/root/devices/{device}/hdr/M2Low2New
/root/devices/{device}/hdr/M2Thresh2New
/root/devices/{device}/hdr/adjSceneCutApl
/root/devices/{device}/hdr/applyDynamicClipping
/root/devices/{device}/hdr/applyTargetNitsSelection
/root/devices/{device}/hdr/avgHFactor
/root/devices/{device}/hdr/bakedInDesat
/root/devices/{device}/hdr/brightFactor
/root/devices/{device}/hdr/clip4000
/root/devices/{device}/hdr/customGamut
/root/devices/{device}/hdr/customGamutBx
/root/devices/{device}/hdr/customGamutBy
/root/devices/{device}/hdr/customGamutGx
/root/devices/{device}/hdr/customGamutGy
/root/devices/{device}/hdr/customGamutRx
/root/devices/{device}/hdr/customGamutRy
/root/devices/{device}/hdr/customTmCurveValues
/root/devices/{device}/hdr/customTmCurves
/root/devices/{device}/hdr/darkFactor
/root/devices/{device}/hdr/dif0speed2
/root/devices/{device}/hdr/dif100speed2
/root/devices/{device}/hdr/dif200speed2
/root/devices/{device}/hdr/dif20speed2
/root/devices/{device}/hdr/dif400speed2
/root/devices/{device}/hdr/dif50speed2
/root/devices/{device}/hdr/dif800speed2
/root/devices/{device}/hdr/disableAvgH
/root/devices/{device}/hdr/dontAddPeakNits
/root/devices/{device}/hdr/dynShadowBoost
/root/devices/{device}/hdr/dynShadowBoostNits
/root/devices/{device}/hdr/dynShadowBoostPercent
/root/devices/{device}/hdr/dynamicRangeRecoveryStrength
/root/devices/{device}/hdr/dynamicTuning
/root/devices/{device}/hdr/enableHstm
/root/devices/{device}/hdr/fallDetail
/root/devices/{device}/hdr/fallHighlight
/root/devices/{device}/hdr/flickerProtect
/root/devices/{device}/hdr/flickerProtectMs
/root/devices/{device}/hdr/flickerRiskMul
/root/devices/{device}/hdr/hdr3dlutFile2020
/root/devices/{device}/hdr/hdr3dlutFile709
/root/devices/{device}/hdr/hdr3dlutFileDci
/root/devices/{device}/hdr/hdr3dlutGamut
/root/devices/{device}/hdr/hdr3dlutNits
/root/devices/{device}/hdr/hdrContrastRecovery
/root/devices/{device}/hdr/hdrHighlightRecovery
/root/devices/{device}/hdr/hdrHighlightRecoveryStrength
/root/devices/{device}/hdr/hdrHueShift
/root/devices/{device}/hdr/hdrMode
/root/devices/{device}/hdr/hdrNits
/root/devices/{device}/hdr/hdrOutputHdr
/root/devices/{device}/hdr/hdrShadowRecovery
/root/devices/{device}/hdr/highlightSat
/root/devices/{device}/hdr/hsFlickerNew
/root/devices/{device}/hdr/hstmNoBrighten
/root/devices/{device}/hdr/hstmNoDarken
/root/devices/{device}/hdr/limitContrastRecovery
/root/devices/{device}/hdr/limitContrastRecoveryMax
/root/devices/{device}/hdr/limitContrastRecoveryMin
/root/devices/{device}/hdr/maxSky
/root/devices/{device}/hdr/maxSkyWidth
/root/devices/{device}/hdr/minSky
/root/devices/{device}/hdr/noComprLimit
/root/devices/{device}/hdr/noSceneChange
/root/devices/{device}/hdr/nscNits
/root/devices/{device}/hdr/nscPercent
/root/devices/{device}/hdr/sendHdrMetadata
/root/devices/{device}/hdr/skyStrength
/root/devices/{device}/hdr/tmCurve
/root/devices/{device}/hdr/tmCurvePunch
/root/devices/{device}/hdr/useCustomTmCurves
/root/devices/{device}/hdr/usePredefTmCurve
/root/devices/{device}/hdr/useStim
/root/devices/{device}/properties/3dFormat
/root/devices/{device}/properties/black
/root/devices/{device}/properties/black10
/root/devices/{device}/properties/displayBitdepth
/root/devices/{device}/properties/ipControlAddr
/root/devices/{device}/properties/ipControlType
/root/devices/{device}/properties/levels
/root/devices/{device}/properties/pauseLensMem
/root/devices/{device}/properties/resumeLensMem
/root/devices/{device}/properties/swapEyes
/root/devices/{device}/properties/white
/root/devices/{device}/properties/white10
/root/devices/{device}/screenConfig/anamorphLens
/root/devices/{device}/screenConfig/anamorphStretch
/root/devices/{device}/screenConfig/lensMemNum
/root/devices/{device}/screenConfig/mask
/root/devices/{device}/screenConfig/maskBottom
/root/devices/{device}/screenConfig/maskLeft
/root/devices/{device}/screenConfig/maskRight
/root/devices/{device}/screenConfig/maskTop
/root/devices/{device}/screenConfig/moveOsd
/root/devices/{device}/screenConfig/setLensMem
/root/devices/{device}/{id}/deviceId
/root/devices/{device}/{id}/edid
/root/devices/{device}/{id}/monitorName
/root/devices/{device}/{id}/outputDevice
```

### Обработка изображения

```text
/root/processing/artifactRemoval/debandActive
/root/processing/artifactRemoval/debandFadeLevel
/root/processing/artifactRemoval/debandLevel
/root/processing/artifactRemoval/deblockChromaActive
/root/processing/artifactRemoval/deblockLumaActive
/root/processing/artifactRemoval/deblockQuality
/root/processing/artifactRemoval/deblockStrength
/root/processing/artifactRemoval/deblockWhenFree
/root/processing/artifactRemoval/denoiseChromaActive
/root/processing/artifactRemoval/denoiseLumaActive
/root/processing/artifactRemoval/denoiseStrength
/root/processing/artifactRemoval/deringActive
/root/processing/artifactRemoval/deringFull
/root/processing/deinterlacing/autoActivateDeinterlacing
/root/processing/deinterlacing/contentType
/root/processing/deinterlacing/deinterlaceThread
/root/processing/deinterlacing/dontDeinterlace48i
/root/processing/deinterlacing/ifInDoubtDeinterlace
/root/processing/deinterlacing/scanPartialFrame
/root/processing/enhancements/adaptiveSharpen
/root/processing/enhancements/adaptiveSharpenLinear
/root/processing/enhancements/adaptiveSharpenStrength
/root/processing/enhancements/crispenEdges
/root/processing/enhancements/crispenEdgesLL
/root/processing/enhancements/crispenEdgesStrength
/root/processing/enhancements/enhanceDetail
/root/processing/enhancements/enhanceDetailStrength
/root/processing/enhancements/lumaSharpen
/root/processing/enhancements/lumaSharpenStrength
/root/processing/enhancements/sharpenAB
/root/processing/enhancements/sharpenABStrength
/root/processing/enhancements/sharpenAR
/root/processing/enhancements/sharpenEdges
/root/processing/enhancements/sharpenEdgesStrength
/root/processing/enhancements/thinEdges
/root/processing/enhancements/thinEdgesStrength
/root/processing/sourceFullRange
/root/processing/sourceLevels
/root/processing/zoomControl/arChange
/root/processing/zoomControl/arChangeValue
/root/processing/zoomControl/cleanBarsBorders
/root/processing/zoomControl/cleanBarsBordersValue
/root/processing/zoomControl/cleanImageBorders
/root/processing/zoomControl/cleanImageBordersValue
/root/processing/zoomControl/cropBars
/root/processing/zoomControl/cropSmallBars
/root/processing/zoomControl/detectBars
/root/processing/zoomControl/dontCropSubs
/root/processing/zoomControl/dontCropSubsValue
/root/processing/zoomControl/moveSubs
/root/processing/zoomControl/moveSubsUp
/root/processing/zoomControl/noSmallScaling
/root/processing/zoomControl/noSmallScalingValue
/root/processing/zoomControl/quickArChange
/root/processing/zoomControl/quickArChangeDelayValue
/root/processing/zoomControl/quickArChangeZoom
/root/processing/zoomControl/quickArChangeZoomValue
/root/processing/zoomControl/reduceBigBars
/root/processing/zoomControl/reduceBigBarsValue
/root/processing/zoomControl/reportBars
/root/processing/zoomControl/reportBarsValue
/root/processing/zoomControl/shiftImage
/root/processing/zoomControl/shiftImageUp
```

### Масштабирование

```text
/root/scalingParent/chromaUp/chromaAntiRinging
/root/scalingParent/chromaUp/chromaUp
/root/scalingParent/chromaUp/chromaUpLastBilateral
/root/scalingParent/chromaUp/chromaUpLastCubic
/root/scalingParent/chromaUp/chromaUpLastLanczos
/root/scalingParent/chromaUp/chromaUpLastNGU
/root/scalingParent/chromaUp/chromaUpLastNnedi
/root/scalingParent/chromaUp/chromaUpLastRecon
/root/scalingParent/chromaUp/chromaUpLastSpline
/root/scalingParent/chromaUp/chromaUpLastSuperXbr
/root/scalingParent/chromaUp/superChromaRes
/root/scalingParent/chromaUp/superChromaResStrength
/root/scalingParent/lumaDown/lumaDown
/root/scalingParent/lumaDown/lumaDownAntiRinging
/root/scalingParent/lumaDown/lumaDownAntiRingingSoft
/root/scalingParent/lumaDown/lumaDownLastCubic
/root/scalingParent/lumaDown/lumaDownLastLanczos
/root/scalingParent/lumaDown/lumaDownLastSSIM
/root/scalingParent/lumaDown/lumaDownLastSpline
/root/scalingParent/lumaDown/lumaDownLinear
/root/scalingParent/lumaDown/ssimAB
/root/scalingParent/lumaDown/ssimABStrength
/root/scalingParent/lumaUp/lumaUp
/root/scalingParent/lumaUp/lumaUpAntiRinging
/root/scalingParent/lumaUp/lumaUpLastCubic
/root/scalingParent/lumaUp/lumaUpLastLanczos
/root/scalingParent/lumaUp/lumaUpLastSpline
/root/scalingParent/lumaUp/lumaUpNguChromaQuality
/root/scalingParent/lumaUp/lumaUpNguDoubleActivate
/root/scalingParent/lumaUp/lumaUpNguDownscaleAlgo
/root/scalingParent/lumaUp/lumaUpNguLumaDoubleQuality
/root/scalingParent/lumaUp/lumaUpNguLumaQuadQuality
/root/scalingParent/lumaUp/lumaUpNguQuadActivate
/root/scalingParent/lumaUp/lumaUpNguUpscaleAlgo
/root/scalingParent/lumaUp/lumaUpNnediChromaQuality
/root/scalingParent/lumaUp/lumaUpNnediDoubleActivate
/root/scalingParent/lumaUp/lumaUpNnediDownscaleAlgo
/root/scalingParent/lumaUp/lumaUpNnediLumaDoubleQuality
/root/scalingParent/lumaUp/lumaUpNnediLumaQuadQuality
/root/scalingParent/lumaUp/lumaUpNnediQuadActivate
/root/scalingParent/lumaUp/lumaUpNnediUpscaleAlgo
/root/scalingParent/lumaUp/lumaUpSigmoidal
/root/scalingParent/lumaUp/lumaUpSuperXbrDoubleActivate
/root/scalingParent/lumaUp/lumaUpSuperXbrDoubleAlgo
/root/scalingParent/lumaUp/lumaUpSuperXbrDownscaleAlgo
/root/scalingParent/lumaUp/lumaUpSuperXbrQuadActivate
/root/scalingParent/lumaUp/lumaUpSuperXbrQuadAlgo
/root/scalingParent/lumaUp/lumaUpSuperXbrUpscaleAlgo
/root/scalingParent/upRefine/refineOnce
/root/scalingParent/upRefine/superRes
/root/scalingParent/upRefine/superResAB
/root/scalingParent/upRefine/superResABStrength
/root/scalingParent/upRefine/superResAR
/root/scalingParent/upRefine/superResLinear
/root/scalingParent/upRefine/superResStrength
/root/scalingParent/upRefine/upRefAdaptiveSharpen
/root/scalingParent/upRefine/upRefAdaptiveSharpenLinear
/root/scalingParent/upRefine/upRefAdaptiveSharpenStrength
/root/scalingParent/upRefine/upRefAddGrain
/root/scalingParent/upRefine/upRefAddGrainStrength
/root/scalingParent/upRefine/upRefCrispenEdges
/root/scalingParent/upRefine/upRefCrispenEdgesLL
/root/scalingParent/upRefine/upRefCrispenEdgesStrength
/root/scalingParent/upRefine/upRefEnhanceDetail
/root/scalingParent/upRefine/upRefEnhanceDetailStrength
/root/scalingParent/upRefine/upRefLumaSharpen
/root/scalingParent/upRefine/upRefLumaSharpenStrength
/root/scalingParent/upRefine/upRefSharpenAB
/root/scalingParent/upRefine/upRefSharpenABStrength
/root/scalingParent/upRefine/upRefSharpenAR
/root/scalingParent/upRefine/upRefSharpenEdges
/root/scalingParent/upRefine/upRefSharpenEdgesStrength
/root/scalingParent/upRefine/upRefSoftenEdges
/root/scalingParent/upRefine/upRefSoftenEdgesStrength
/root/scalingParent/upRefine/upRefThinEdges
/root/scalingParent/upRefine/upRefThinEdgesStrength
```

### Рендеринг и вывод

```text
/root/rendering/3dSettings/3d
/root/rendering/3dSettings/play2dAction
/root/rendering/3dSettings/play2dEnable
/root/rendering/3dSettings/play3dAction
/root/rendering/3dSettings/play3dEnable
/root/rendering/3dSettings/restore3d
/root/rendering/basicRendering/autoQueueSize
/root/rendering/basicRendering/cpuQueueSize
/root/rendering/basicRendering/d3d11noDelay
/root/rendering/basicRendering/delayPlaybackStart2
/root/rendering/basicRendering/delaySeek
/root/rendering/basicRendering/disableAero
/root/rendering/basicRendering/disableAeroCfg
/root/rendering/basicRendering/dxvaDevice
/root/rendering/basicRendering/enableExclusive
/root/rendering/basicRendering/enableOverlay
/root/rendering/basicRendering/gpuQueueSize
/root/rendering/basicRendering/managedUpload
/root/rendering/basicRendering/separateDevice
/root/rendering/basicRendering/splitNv12ViaOpenCL
/root/rendering/basicRendering/uploadInRenderThread
/root/rendering/basicRendering/useD3d11
/root/rendering/dithering/coloredDither
/root/rendering/dithering/ditheringAlgo
/root/rendering/dithering/dontDither
/root/rendering/dithering/dynamicDither
/root/rendering/exclusiveSettings/avoidGlitches
/root/rendering/exclusiveSettings/backbufferCountExcl
/root/rendering/exclusiveSettings/enableSeekbar
/root/rendering/exclusiveSettings/exclusiveDelay
/root/rendering/exclusiveSettings/flushAfterBackbufferExcl
/root/rendering/exclusiveSettings/flushAfterLastStepExcl
/root/rendering/exclusiveSettings/flushAfterPresentExcl
/root/rendering/exclusiveSettings/flushAfterRenderStepsExcl
/root/rendering/exclusiveSettings/oldExclusivePath
/root/rendering/exclusiveSettings/overshootMaxLatency
/root/rendering/exclusiveSettings/preRenderFrames
/root/rendering/exclusiveSettings/presentThread
/root/rendering/screenshots/customScreenshotZoom
/root/rendering/screenshots/dontScreenshotArtifactRemoval
/root/rendering/screenshots/dontScreenshotCalibration
/root/rendering/screenshots/dontScreenshotEnhancements
/root/rendering/screenshots/dontScreenshotOsd
/root/rendering/screenshots/dontScreenshotShaders
/root/rendering/screenshots/dontScreenshotSubtitles
/root/rendering/screenshots/dontScreenshotUpRefinements
/root/rendering/screenshots/screenshotHqScaling
/root/rendering/screenshots/screenshotLumaUpAlgo
/root/rendering/screenshots/screenshotZoom
/root/rendering/smoothMotion/smoothMotionEnabled
/root/rendering/smoothMotion/smoothMotionMode
/root/rendering/tradeQuality/10bitChroma
/root/rendering/tradeQuality/10bitLuma
/root/rendering/tradeQuality/3dlutBitdepth
/root/rendering/tradeQuality/3dlutLowerBitdepth
/root/rendering/tradeQuality/customShadersTv
/root/rendering/tradeQuality/dontRerenderFades
/root/rendering/tradeQuality/downscalePath
/root/rendering/tradeQuality/dumbToneMapping
/root/rendering/tradeQuality/dxvaChromaWhenDecode
/root/rendering/tradeQuality/dxvaChromaWhenDeint
/root/rendering/tradeQuality/dxvaTrustMatrix
/root/rendering/tradeQuality/fastRepair
/root/rendering/tradeQuality/fastSubtitles
/root/rendering/tradeQuality/gammaBlending
/root/rendering/tradeQuality/gammaDithering
/root/rendering/tradeQuality/halfDxvaDeintFramerate
/root/rendering/tradeQuality/mayLoseBtb
/root/rendering/tradeQuality/noDecodeCopyback
/root/rendering/tradeQuality/noDeintCopyback
/root/rendering/tradeQuality/noGradientAngles
/root/rendering/tradeQuality/staticHdr
/root/rendering/windowedTweaks/backbufferCount
/root/rendering/windowedTweaks/flushAfterBackbuffer
/root/rendering/windowedTweaks/flushAfterLastStep
/root/rendering/windowedTweaks/flushAfterPresent
/root/rendering/windowedTweaks/flushAfterRenderSteps
/root/rendering/windowedTweaks/oldWindowedPath
/root/rendering/windowedTweaks/preRenderFramesWindowed
```

### Конфигурация и клавиши

```text
/root/config/folders/ignoreMeasureFiles
/root/config/folders/measurementFolder
/root/config/keys/key3dlut
/root/config/keys/key3dlutSplitScreen
/root/config/keys/keyChromaAlgo
/root/config/keys/keyChromaAlgoBilinear
/root/config/keys/keyChromaAlgoCubic
/root/config/keys/keyChromaAlgoJinc
/root/config/keys/keyChromaAlgoLanczos
/root/config/keys/keyChromaAlgoNGU
/root/config/keys/keyChromaAlgoNearest
/root/config/keys/keyChromaAlgoParamDec
/root/config/keys/keyChromaAlgoParamInc
/root/config/keys/keyChromaAlgoSpline
/root/config/keys/keyChromaAntiRing
/root/config/keys/keyDeband
/root/config/keys/keyDebandCustom
/root/config/keys/keyDebandOnOff
/root/config/keys/keyDeblock
/root/config/keys/keyDeblockStrengthDec
/root/config/keys/keyDeblockStrengthInc
/root/config/keys/keyDebugOsd
/root/config/keys/keyDeint
/root/config/keys/keyDeintContentType
/root/config/keys/keyDeintContentTypeAuto
/root/config/keys/keyDeintContentTypeFilm
/root/config/keys/keyDeintContentTypeVideo
/root/config/keys/keyDeintFieldOrder
/root/config/keys/keyDenoise
/root/config/keys/keyDenoiseStrengthDec
/root/config/keys/keyDenoiseStrengthInc
/root/config/keys/keyDering
/root/config/keys/keyDesiredGammaCurve
/root/config/keys/keyDesiredGammaValueDec
/root/config/keys/keyDesiredGammaValueInc
/root/config/keys/keyDisableSmoothMotion
/root/config/keys/keyDisplayBitdepth
/root/config/keys/keyDisplayModeChanger
/root/config/keys/keyDithering
/root/config/keys/keyEnableSmoothMotion
/root/config/keys/keyFreezeReport
/root/config/keys/keyFseDisable
/root/config/keys/keyFseDisable10
/root/config/keys/keyFseEnable
/root/config/keys/keyImageDownAlgo
/root/config/keys/keyImageDownAlgoBilinear
/root/config/keys/keyImageDownAlgoCubic
/root/config/keys/keyImageDownAlgoDxva
/root/config/keys/keyImageDownAlgoLanczos
/root/config/keys/keyImageDownAlgoNearest
/root/config/keys/keyImageDownAlgoParamDec
/root/config/keys/keyImageDownAlgoParamInc
/root/config/keys/keyImageDownAlgoSpline
/root/config/keys/keyImageDownAntiRing
/root/config/keys/keyImageDownLinear
/root/config/keys/keyImageUpAlgo
/root/config/keys/keyImageUpAlgoBilinear
/root/config/keys/keyImageUpAlgoCubic
/root/config/keys/keyImageUpAlgoDxva
/root/config/keys/keyImageUpAlgoJinc
/root/config/keys/keyImageUpAlgoLanczos
/root/config/keys/keyImageUpAlgoNearest
/root/config/keys/keyImageUpAlgoParamDec
/root/config/keys/keyImageUpAlgoParamInc
/root/config/keys/keyImageUpAlgoSpline
/root/config/keys/keyImageUpAntiRing
/root/config/keys/keyImageUpSigmoidal
/root/config/keys/keyMatrix
/root/config/keys/keyOutputLevels
/root/config/keys/keyPrimaries
/root/config/keys/keyPrimaries2020
/root/config/keys/keyPrimaries709
/root/config/keys/keyPrimariesDci
/root/config/keys/keyPrimariesEbu
/root/config/keys/keyPrimariesSmpteC
/root/config/keys/keyRawScreenshot
/root/config/keys/keyResetStats
/root/config/keys/keyRotateLeft
/root/config/keys/keyRotateRight
/root/config/keys/keySeekbarShow
/root/config/keys/keySeekbarToggle
/root/config/keys/keySettings
/root/config/keys/keySourceBlackDec
/root/config/keys/keySourceBlackInc
/root/config/keys/keySourceBrightnessDec
/root/config/keys/keySourceBrightnessInc
/root/config/keys/keySourceColorControlReset
/root/config/keys/keySourceContrastDec
/root/config/keys/keySourceContrastInc
/root/config/keys/keySourceHueDec
/root/config/keys/keySourceHueInc
/root/config/keys/keySourceLevels
/root/config/keys/keySourceSaturationDec
/root/config/keys/keySourceSaturationInc
/root/config/keys/keySourceWhiteDec
/root/config/keys/keySourceWhiteInc
/root/config/keys/keysOnlyIfFocused
```
