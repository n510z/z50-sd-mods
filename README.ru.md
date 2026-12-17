# z50-sd-mods — дополнения с SD-карты и LUT для Nikon Z50

[English version](README.md)

<!-- quick-start -->
## Nikon Z50 C2.60 · YA · Windows и macOS / Windows and macOS

**RU** · Для последней экспериментальной версии YA достаточно этой папки и вашего файла Nikon. В комплекте Open Gate 3840×2560 25p и 3216×2160 30p, 17 LUT, 10 меню, 10 приложений NKA, сетки и инструменты. В YA изменено ожидание готовности ISP при выборе LUT. Команда `z50fw.py latest` по-прежнему собирает предыдущую XZ.

**EN** · This folder and your Nikon file are enough to build YA, the latest experimental version. It includes Open Gate 3840×2560 25p and 3216×2160 30p, 17 LUTs, 10 menus, 10 NKA apps, guides and tools. YA changes how the LUT picker waits for the ISP. The separate `z50fw.py latest` command still builds the earlier XZ.

> **Только для оригинальной Nikon Z50, база C2.60.** Для сборки камера и карта не нужны.
>
> **Автор проекта проверил YA на реальной Nikon Z50.** Прошивка остаётся экспериментальной. При обновлении возможен сбой, после которого камера перестанет загружаться. Если это произошло, сначала прочитайте [руководство по восстановлению Z50 через SAPP](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md). Восстановление не гарантировано.
>
> **Original Nikon Z50 only, based on C2.60.** You can build without a camera or SD card.
>
> **The project author tested YA on a physical Nikon Z50.** This firmware is still experimental. An update can fail and leave the camera unable to start. If that happens, read the [Z50 SAPP recovery guide](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md) before attempting recovery. Recovery is not guaranteed.

### 1. Подготовка / Get the files

| Русский | English |
|---|---|
| [Скачайте ZIP этого проекта](https://github.com/n510z/z50-sd-mods/archive/refs/heads/main.zip) и распакуйте на компьютер. Откройте папку с `build.py`. | [Download this project](https://github.com/n510z/z50-sd-mods/archive/refs/heads/main.zip), extract it on your computer and open the folder containing `build.py`. |
| Установите [Python 3.12](https://www.python.org/downloads/release/python-31210/). Оставьте около 1 ГБ свободного места. | Install [Python 3.12](https://www.python.org/downloads/release/python-31210/). Allow about 1 GB of free space. |
| Скачайте [Z 50 C2.60 у Nikon](https://downloadcenter.nikonimglib.com/en/download/fw/555.html). Положите `Z_50_0260.bin` **рядом с build.py**. | Download [Z 50 C2.60 from Nikon](https://downloadcenter.nikonimglib.com/en/download/fw/555.html). Put `Z_50_0260.bin` **next to build.py**. |

### 2. Сборка / Build

**Windows** · В адресной строке Проводника в этой папке введите `powershell` и нажмите Enter. / Type `powershell` in the folder's address bar in File Explorer and press Enter.

```powershell
py -3.12 -I -S -B build.py
```

**macOS** · В Терминале введите `cd` и пробел, перетащите папку из Finder и нажмите Return. / In Terminal, type `cd` and a space, drag the folder from Finder and press Return.

```sh
python3.12 -I -S -B build.py
```

### 3. Проверка / Verify

**RU** · Дождитесь **`PASS YA 99/99`**. Сначала собирается XZ, затем YA. Результат в `out-YA/SD-card/`, копия в `out-YA/YA-card.zip`. Повторный запуск создаст `out-YA-2` и далее. Если проверка не прошла, остановитесь.

**EN** · Wait for **`PASS YA 99/99`**. XZ is built first, then YA. Find the files in `out-YA/SD-card/` and a ZIP copy in `out-YA/YA-card.zip`. Subsequent runs create `out-YA-2`, etc. Stop if verification fails.

**EG1630YA.BIN · SHA-256**

`9f2e6e8975db9da71ddf1c17e400897c24821709c1e769c7a0ee1841126ba139`

**RU** · Перед переносом сохраните резервную копию карты. В корень чистой SD идут только `EG1630YA.BIN` и папка `MODS` из `SD-card`. На карте должен быть один `EG1630*.BIN`. Замена одних MODS не обновит XZ до YA.

**EN** · Back up your card first. Copy only `EG1630YA.BIN` and `MODS` from `SD-card` to the root of a clean card. Keep one `EG1630*.BIN` there. Replacing MODS alone will not upgrade XZ to YA.

[Карта, обновление и LUT](YA.ru.md) · [SD card, update and LUTs](YA.md) · [Меню](GUIDE.ru.md) · [Menus](GUIDE.md) · [Видео / Video](https://youtu.be/uACvmyoeXV8)

Для проверки исходных файлов XZ без пакета Nikon используйте `py -3.12 -B reproduce.py` (Windows) или `python3.12 -B reproduce.py` (macOS). / To check the XZ inputs without Nikon firmware, run the same command for your OS. Expect `XZ-INPUTS-PASS`.

[Проверки YA / YA tests](experiments/ya-isp/README.md) · [Все репозитории / All repositories](https://github.com/n510z)

[Опыты по теме / Related tests (reports in Russian)](https://github.com/n510z/z50-open-gate/blob/main/collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.ru.md) · [Все 12 серий / All 12 series](https://github.com/n510z/z50-open-gate/blob/main/collection/workspace-archive/isledovania/README.ru.md)

<!-- /quick-start -->

> **[Поддержать проект](https://donatr.ee/zondst/)** · Разработка заняла почти два месяца. Ваша поддержка поможет продолжить исследования Nikon Z50, тестировать новые функции на камере и выпускать обновления.

**XZ · 16 декабря 2026**. Два режима записи Open Gate и 17 общих LUT. [CAM] Предыдущие серии JPEG и MOV на XZ. [UNI] Итоговые таблицы ZC3 и CAL VIDEO V5.

[Запись и PLAY](docs/33-Z50-PLAY-OG.ru.md) · [Замеры JPEG и MOV](docs/34-Z50-COLOR.ru.md) · [Меню и тесты CAL](docs/35-Z50-XZ.ru.md)

## Кадры с экрана Nikon Z50

Сравните цвет кнопок пульта в предпросмотре. Версия прошивки в ролике не указана. Каждый кадр открывает соответствующий момент на YouTube.

| LUT выключен | LUT Infrared Vibes | LUT Aerochrome |
| --- | --- | --- |
| [![LUT выключен](images/demo-off.jpg)](https://youtu.be/uACvmyoeXV8?t=270) | [![LUT Infrared Vibes](images/demo-infrared.jpg)](https://youtu.be/uACvmyoeXV8?t=280) | [![LUT Aerochrome](images/demo-aerochrome.jpg)](https://youtu.be/uACvmyoeXV8?t=281) |

## Сборка XZ со всеми файлами для карты

Запустите PowerShell в **корне z50-sd-mods**. Сохраните дерево `z50-sd-mods` целиком. Нужны Python 3.12 и ваш официальный пакет Nikon Z 50 C2.60. При необходимости замените путь к пакету и выберите новую папку результата. Для этих двух команд достаточно стандартной библиотеки Python. Подключать камеру или карту не требуется.

```powershell
py -3.12 -B tools\z50fw\z50fw.py latest --package .\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

Команда `latest` закреплена за XZ. Она воспроизводит образ из патчей и собирает комплект. Скрипт [`check_xz.py`](tools/z50fw/check_xz.py) сверяет ZIP с локальными эталонными хешами. Ожидается `PASS 99 files`. В `XZ-card.zip` входят один образ EG, 98 файлов карты и отдельная пустая папка `MODS/LOGS/`. В 10 меню доступны OG25, OG30, 17 общих профилей и OFF. Включены ZC3 и CAL VIDEO V5. Один BIN не содержит дополнения карты. Команды пишут только на ПК. Последний физический видеопрогон выполнен с V4. Итоговый комплект проверен на стенде.

[FIRMWARE-BUILD](FIRMWARE-BUILD.ru.md) · [REBUILD-REPORT](tools/z50fw/REBUILD-REPORT.md)

## Опыты по версиям

| Версия | Результат |
|---|---|
| XM | [CAM] DSC_0071 · USB · 65,065 с · 1950 кадров |
| XM Play 4 | [CAM] Пять просмотров DSC_0068, чистый I и повреждённые P |
| XN | [CAM] Плеер продолжил читать оригинал вместо копии |
| XP | [UNI] Отдельное приложение PLAYDBG для XM/XN, без BIN |
| XQ | [CAM] OG30 записал 1080p в 0075 и 0076 |
| XR | [CAM] OG30 через меню, DSC_0078, 171 кадр |
| XS | [UNI] Уменьшение задержки, индикация, просмотр оригинала |
| XT | [STATIC] По коду окно просмотра обрезало 672 столбца |
| XU | [UNI] Окно просмотра 3840×2160 со всей шириной |
| XV | [UNI] Две фазы, защита от раннего REC. Шесть новых стилей SDR |
| XW | [UNI] Опыты с 4096 TAG и 16×9 |
| XX | [CAM] Структура MODS, близкое кадрирование 0105/0106 |
| XY | [UNI] Выбор окна по дескриптору, в MOD01 оставлены два режима |
| XZ | [CAM] Серии JPEG и MOV. [UNI] Общие таблицы ZC3 и CAL VIDEO V5 |
| [YA](YA.ru.md) | [UNI] Ранний вход в Picture Control, отмена и повторная попытка после готовности ISP |

Новый репозиторий коллекции (появился после 2026-12-07). Ветка модифицированных прошивок Nikon Z50 C2.60
**WO → WS → WW → WY/WZ → XA…XZ → YA**, которая превращает камеру в платформу «один раз прошил — дальше
расширяешь файлами на SD»: дополнительные пункты штатных меню, свои вкладки, приложения NKA, игры Dendy,
3D LUT, тоновые кривые, сетки, темы, профили Open Gate. Цель проекта — аналог Magic Lantern для Z50.

> ⚠️ Изменённая прошивка может привести к зависанию, потере записи или отказу загрузки. Сохраните исходные файлы и настройки. [Подготовка и установка YA](YA.ru.md).

## Что подтверждено на камере (на 2026-12-16)

| Возможность | Статус | Где доказательство |
|---|---|---|
| Загрузчик дополнений `MODxx.Z50` с SD | `[CAM]` | [docs/20-Z50-SD-MENU-WS-HANDOFF-RU.md](docs/20-Z50-SD-MENU-WS-HANDOFF-RU.md) |
| Пункты в штатных меню (фото, видео, Setup, Picture Control, размер/частота) | `[CAM]` частично | там же |
| Выбор LUT через **i → Picture Control** в видео, сохранение после выхода | `[CAM]` (WS) | [docs/21-Z50-WS-PHYSICAL-RU.md](docs/21-Z50-WS-PHYSICAL-RU.md) |
| Изменение цвета **внутри записанного MOV** (Infrared Vibes, 4 ролика 4K25) | `[CAM]` (WS) | там же |
| Свои вкладки и иконки, прокрутка вкладок | `[QEMU]`/`[UNI]` | [docs/17-Z50-SD-MOD-HANDOFF-RU.md](docs/17-Z50-SD-MOD-HANDOFF-RU.md) |
| LUT в JPEG | [CAM] XZ | 0129–0146 и 0151–0168 |
| Полный 3D LUT в аппаратной записи (сейчас — приближение H32/D4P через секторы Nikon) | `[HYP]` | [docs/25-Z50-WW-LUT-COLOUR-RU.md](docs/25-Z50-WW-LUT-COLOUR-RU.md) |
| INFRARED VIBES окрашивает не те объекты, LUT применяется только после перенастройки ISP | `[CAM]` дефект (WY) | [docs/26-Z50-WY-HANDOFF-RU.md](docs/26-Z50-WY-HANDOFF-RU.md) |
| OG30 через меню | [CAM] XR | DSC_0078 · 171 кадр |
| [Полоса на LCD в XM при просмотре 3840×2560](docs/33-Z50-PLAY-OG.ru.md) | [CAM] Пробы PLAY. В XU на стенде вернули полную ширину. Нужна проверка XZ на камере. | [PLAY](docs/33-Z50-PLAY-OG.ru.md) |

## Форматы файлов на карте

| Расширение | Назначение |
|---|---|
| `.Z50` | описание дополнения/страницы меню (`MOD01…MOD10`; MOD01 — Video Profiles, MOD02 — SD Picture Control, MOD03 — Apps, MOD04 — Games, MOD05 — Themes, MOD06 — PLAY DEBUG в XL/XM, MOD07 — LOG VIEW ASSIST, MOD08 — My Tools, MOD09 — Live Guides, MOD10 — My LUTs) |
| `.Z3D` | 3D LUT (кубы 2³…65³, RGB16, контрольная сумма) — собственный формат |
| `.D4P` | «прямая» 4-точечная аппроксимация LUT для ISP (с WW) |
| `.H32` | аппаратное приближение LUT через 32 цветовых сектора Nikon |
| `.NKC` | тоновые кривые (CINE, WARM, LOG10, LOG12) |
| `.GDE` | сетки и направляющие (спираль Фибоначчи ×4, трети, диагонали, треугольник, рамки) |
| `.NKA` | приложения (APP01, LEVEL, SNAKE, DENDY, RAMPS, PLAYDBG) |
| `.NES` | игры Dendy (в комплекте только тестовый SCROLL.NES собственного изготовления) |
| `.CFG` / `.LAB` | настройки (`ZCLRA/ZCLRB.CFG`, `OG30.LAB`, `DIRECT4.ON`) |

В [папке MODS](builds/sd-menu-xz/kit/MODS) лежат все поставляемые дополнения YA и XZ. [Сборщик](YA.ru.md) упаковывает их с образом YA и проверяет хеши.

## Сборки ветки

В таблице ниже приведена ранняя ветка до XM. Новые версии перечислены выше, а файлы YA находятся в [experiments/ya-isp](experiments/ya-isp/README.ru.md).

Исторические сборки находятся в [builds/](builds). Файлы [кандидата YA](experiments/ya-isp/README.ru.md) хранятся отдельно. Образ создаётся локально из вашего пакета C2.60.

| Сборка | Дата | Что изменено | Состояние |
|---|---|---|---|
| sd-menu, -3d, -live, -rec | 14.12 | прототипы SD-меню, 3D LUT, живого монитора, записи | стенд |
| sd-menu-mod | 15.12 | система пакетов `MODxx.Z50`, LOG10/LOG12 | стенд |
| WO | 18.11 / 15.12 | базовая экспериментальная прошивка с USB-отладчиком (образ 18.11 — база эмулятора); 15.12 — SD-меню поверх неё | `[CAM]` |
| WP, WQ | 15.12 | SD-меню, приложения; реальные буферы Live View | `[CAM]`, «холодная ячейка» RAM |
| WR | 15.12 | исправление блокировки запуска дополнений | `[CAM]` |
| **WS** | 15.12 | фоновый LUT-монитор, H32, цвет в записи | **`[CAM]`: LUT меняет цвет MOV** |
| WT | 15.12 | стенд Open Gate 4096 (S230) | `[CAM]` для OG |
| WU, WV | 15.12 | защита от «холодной» пары RAM `0xD0395EF0`, утечка клавиши SD-вкладки | `[CAM]` (WV по USB) |
| WW | 15.12 | CMAT как RGB Q10, Live View через банк 0 — путь цвета LUT в ISP | на камере не стояла |
| WX, WY | 15.12 | IR-эффекты; WY на камере: розовеют стена и блики | `[CAM]` дефект |
| WZ | 15.12 | диагностика WY | не ставилась |
| XA, XB, XC | 15.12 | варианты IR2, классификация 3216×2160 | частично `[CAM]` |
| XD, XE | 15.12 | гипотеза кольца OG30 (40/48 → 55 слотов) | не подтвердилась |
| XF | 15–16.12 | сравнение с WV; владелец подтвердил обрыв OG30 и полосу в Play | **не рекомендуется** |
| XG, XH, XH-r2, XJ | 16.12 | переход OG30, метки REQ/ACT, исправление перехода (XJ) | не проверены на камере |
| XK, XL | 16.12 | PLAY DEBUG: приложение и USB-монитор кадров плеера | XL: стенд/QEMU/Unicorn |
| XM | 16.12 | USB · 65,065 с | [CAM] DSC_0071 |

## Документы

[docs/](docs) — исходные русские отчёты передачи работы (копии из рабочей папки `open+lut`):
02 (реальные LUT и Picture Control), 09 (карта LUT/LOG/View Assist), 17-SD-MOD, 20 (WS-handoff),
21 (WS на камере), 25 (WW, путь цвета), 26-WY (передача после WY), 31 (XF/WV).
Хронология S1–S239 и дорожная карта относятся к полной коллекции github2. Для сборки YA они не нужны.

## Стенд и пересборка из исходников в полной коллекции github2

[Инструкция](FIRMWARE-BUILD.ru.md) описывает отдельную проверку исходных сборщиков с ARM GCC. В [отчёте](tools/z50fw/REBUILD-REPORT.md) 38 образов восстановлены из патчей, 34 сборщика проверены отдельно. XP является приложением для карты.

## Лицензия

GNU GPL v3.0 или новее, как у всей коллекции. Образы `EG1630*.BIN` содержат код Nikon и собираются локально из собственного пакета Nikon.

## Инструкции и каталог документов (16.12.2026)

[GUIDE.ru.md](GUIDE.ru.md) — установка прошивки, дополнения, LUT; [FIRMWARE-BUILD.ru.md](FIRMWARE-BUILD.ru.md) — сборка прошивки (z50fw.py); [USB-DEBUG.ru.md](USB-DEBUG.ru.md) — USB-отладка и свои команды; [DOCS-INDEX.ru.md](DOCS-INDEX.ru.md) — все документы по темам.
