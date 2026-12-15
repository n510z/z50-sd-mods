# z50-sd-mods · каталог документов (16.12.2026)

[English](DOCS-INDEX.md)

Документы ветки SD-дополнений и LUT. Пользовательская инструкция — [GUIDE.ru.md](GUIDE.ru.md), сборка прошивки — [FIRMWARE-BUILD.ru.md](FIRMWARE-BUILD.ru.md).

Всего документов: **56**. Заголовки приведены на языке оригинала.

## Разделы

- [YA](#ya) (4)
- [Теория LUT/LOG](#lut) (3)
- [Передачи работы и результаты на камере](#handoff) (5)
- [Формат дополнений и API](#api) (3)
- [Прототипы (14–15.12)](#proto) (8)
- [Сборки WO…WZ](#w) (10)
- [XM Play 4 и XN…XZ](#xz) (8)
- [Сборки XA…XM](#x) (15)

<a id="ya"></a>
## YA

сборка и проверка Picture Control

| Документ | Заголовок |
|---|---|
| [YA.md](YA.md) | Nikon Z 50 · YA firmware and complete SD add-ons |
| [YA.ru.md](YA.ru.md) | Nikon Z 50 · прошивка YA и все дополнения для SD |
| [README.md](experiments/ya-isp/README.md) | YA · early Picture Control entry tests |
| [README.ru.md](experiments/ya-isp/README.ru.md) | YA · проверка раннего входа в Picture Control |

<a id="lut"></a>
## Теория LUT/LOG

настоящие многобитные LUT, карта LUT/LOG/View Assist, путь цвета (WW)

| Документ | Заголовок |
|---|---|
| [02-REAL-LUTS-MULTIBIT-AND-PICCTRL-RU.md](docs/02-REAL-LUTS-MULTIBIT-AND-PICCTRL-RU.md) | Настоящие многобитные видео-LUT, View-LUT экрана и снятие ограничений Picture Control (Z50 / EXPEED 6) |
| [09-Z50-LUT-LOG-VIEWASSIST-MASTER-MAP-RU.md](docs/09-Z50-LUT-LOG-VIEWASSIST-MASTER-MAP-RU.md) | Nikon Z50 (Z_50_0260 / EXPEED 6): Полная техническая карта реализации видео-LUT, многобитного Log и аппаратной проявки View Assist |
| [25-Z50-WW-LUT-COLOUR-RU.md](docs/25-Z50-WW-LUT-COLOUR-RU.md) | Z50 · LUT и LOG: почему Live View, превью и запись расходятся · WW · 15.12.2026 |

<a id="handoff"></a>
## Передачи работы и результаты на камере

SD MOD 1.2, WS-handoff, WS на камере, после WY, XF/WV

| Документ | Заголовок |
|---|---|
| [17-Z50-SD-MOD-HANDOFF-RU.md](docs/17-Z50-SD-MOD-HANDOFF-RU.md) | Nikon Z50 C2.60 · передача SD MOD 1.2 следующему агенту |
| [20-Z50-SD-MENU-WS-HANDOFF-RU.md](docs/20-Z50-SD-MENU-WS-HANDOFF-RU.md) | Nikon Z50 C 2.60 • передача проекта SD-меню и LUT следующему агенту |
| [21-Z50-WS-PHYSICAL-RU.md](docs/21-Z50-WS-PHYSICAL-RU.md) | Nikon Z50 C 2.60 • WS на физической камере, SD-меню и LUT |
| [26-Z50-WY-HANDOFF-RU.md](docs/26-Z50-WY-HANDOFF-RU.md) | Nikon Z50 C2.60 · передача работы после WY · 15.12.2026 |
| [31-Z50-XF-WV-RU.md](docs/31-Z50-XF-WV-RU.md) | Z 50 · S239 · Что отличает XF от XE |

<a id="api"></a>
## Формат дополнений и API

MOD API 1, библиотека пакетов, переключатели

| Документ | Заголовок |
|---|---|
| [API-RU.md](builds/sd-menu-mod/API-RU.md) | Z50 MOD • API 1 |
| [LIBRARY-RU.md](builds/sd-menu-wo/LIBRARY-RU.md) | Пакеты MY LUTS и MY TOOLS для Z50 WP |
| [SETTINGS-RU.md](builds/sd-menu-wo/SETTINGS-RU.md) | Переключатели пакетов WP на компьютере |

<a id="proto"></a>
## Прототипы (14–15.12)

sd-menu, 3D, live, rec, mod

| Документ | Заголовок |
|---|---|
| [README-RU.md](builds/sd-menu/README-RU.md) | SD MENU для Nikon Z50 C2.60 |
| [REPORT-RU.md](builds/sd-menu/REPORT-RU.md) | Z50 SD MENU. Протокол проверки |
| [README-RU.md](builds/sd-menu-3d/README-RU.md) | Z50 SD MENU 3D. Полный куб для эмулятора |
| [REPORT-RU.md](builds/sd-menu-3d/REPORT-RU.md) | Проверка SD MENU 3D на Z50 C2.60 |
| [README-RU.md](builds/sd-menu-live/README-RU.md) | Nikon Z50 C2.60. Выбор 3D LUT из видеорежима Picture Control |
| [REPORT-RU.md](builds/sd-menu-live/REPORT-RU.md) | Z50 C2.60. Путь клавиш Picture Control и проверка LUT |
| [README-RU.md](builds/sd-menu-mod/README-RU.md) | Nikon Z50 MOD 1.2 • стенд C2.60 |
| [README-RU.md](builds/sd-menu-rec/README-RU.md) | Z50 C2.60 · 3D LUT в Picture Control и MOV |

<a id="w"></a>
## Сборки WO…WZ

README и отчёты каждой сборки

| Документ | Заголовок |
|---|---|
| [README-RU.md](builds/sd-menu-wo/README-RU.md) | Nikon Z50 C 2.60 · WP · экспериментальная ветка от S156 |
| [README-RU.md](builds/sd-menu-wq/README-RU.md) | Nikon Z50 C 2.60 • WQ • 15 декабря 2026 |
| [RECORD-HARDWARE-RU.md](builds/sd-menu-wr/RECORD-HARDWARE-RU.md) | Z50 C2.60 WQ · цвет в записи и IRVIBES |
| [README-RU.md](builds/sd-menu-ws/README-RU.md) | Z50 C 2.60, запуск SD и Infrared Vibes • 15 декабря 2026 |
| [README-RU.md](builds/sd-menu-wt/README-RU.md) | Nikon Z 50 C 2.60 • WT • 15 декабря 2026 |
| [README-RU.md](builds/sd-menu-wu/README-RU.md) | Nikon Z50 C2.60 · WU · 15 декабря 2026 |
| [README-RU.md](builds/sd-menu-wv/README-RU.md) | Nikon Z50 C2.60 · WV · 15 декабря 2026 |
| [README-RU.md](builds/sd-menu-ww/README-RU.md) | Nikon Z50 C2.60 · WW · 15 декабря 2026 |
| [README-RU.md](builds/sd-menu-wy/README-RU.md) | Nikon Z50 C2.60 • WY • 15 декабря 2026 |
| [README-RU.md](builds/sd-menu-wz/README-RU.md) | Nikon Z50 C2.60 · EG1630WZ · 15 декабря 2026 |

<a id="xz"></a>
## XM Play 4 и XN…XZ

переходы, меню и калибровка

| Документ | Заголовок |
|---|---|
| [33-Z50-PLAY-OG.md](docs/33-Z50-PLAY-OG.md) | 33 · The bottom band and the wrong frame size |
| [33-Z50-PLAY-OG.ru.md](docs/33-Z50-PLAY-OG.ru.md) | 33 · Полоса при просмотре и неверный размер записи |
| [34-Z50-COLOR.md](docs/34-Z50-COLOR.md) | 34 · Getting a reproducible colour change in JPEG and MOV |
| [34-Z50-COLOR.ru.md](docs/34-Z50-COLOR.ru.md) | 34 · Как проверяли изменение цвета в JPEG и MOV |
| [35-Z50-XZ.md](docs/35-Z50-XZ.md) | 35 · XZ field guide |
| [35-Z50-XZ.ru.md](docs/35-Z50-XZ.ru.md) | 35 · Как пользоваться XZ |
| [README.md](builds/sd-menu-xz/README.md) | XZ · source and test bench |
| [README.ru.md](builds/sd-menu-xz/README.ru.md) | XZ · исходники и стенд |

<a id="x"></a>
## Сборки XA…XM

README, USB-диагностика OG30, PLAY DEBUG

| Документ | Заголовок |
|---|---|
| [PHYSICAL-XA-RU.md](builds/sd-menu-xa/PHYSICAL-XA-RU.md) | Z50 C2.60 · XA на камере, сравнение INFRARED VIBES и OFF · 15.12.2026 |
| [README-RU.md](builds/sd-menu-xa/README-RU.md) | Nikon Z50 C2.60 · XA · USB-диагностика LUT |
| [README-RU.md](builds/sd-menu-xb/README-RU.md) | Nikon Z50 C2.60 · воспроизведение Open Gate · XB · 15 декабря 2026 |
| [README-RU.md](builds/sd-menu-xc/README-RU.md) | EG1630XC для модифицированной Nikon Z50 C2.60 |
| [README-RU.md](builds/sd-menu-xd/README-RU.md) | Nikon Z50 C2.60 • экспериментальный EG1630XD |
| [README-RU.md](builds/sd-menu-xe/README-RU.md) | Nikon Z50 C2.60 · экспериментальный EG1630XE |
| [README-RU.md](builds/sd-menu-xf/README-RU.md) | Nikon Z 50 C2.60 · XF · 15.12.2026 |
| [README-RU.md](builds/sd-menu-xg/README-RU.md) | Nikon Z 50 · XG · 16 декабря 2026 |
| [USB-OG30-RU.md](builds/sd-menu-xg/USB-OG30-RU.md) | Z 50 · XG · USB-диагностика OG30 · 16 декабря 2026 |
| [README-RU.md](builds/sd-menu-xh-r2/README-RU.md) | Nikon Z 50 C2.60 · XH, вторая сборка · 16 декабря 2026 |
| [USB-XH-RU.md](builds/sd-menu-xh-r2/USB-XH-RU.md) | Nikon Z 50 · Проверка XH R2 по USB 16 декабря 2026 |
| [README-RU.md](builds/sd-menu-xj/README-RU.md) | Nikon Z 50 C2.60 · XJ · 16 декабря 2026 |
| [README-RU.md](builds/sd-menu-xl/README-RU.md) | Nikon Z 50 C2.60 · XL · PLAY DEBUG |
| [USB-XL-OG30-RU.md](builds/sd-menu-xl/USB-XL-OG30-RU.md) | Nikon Z 50 C2.60 · XL · OG 3216×2160 30p · 16 декабря 2026 |
| [README-RU.md](builds/sd-menu-xm/README-RU.md) | Nikon Z 50 C2.60 · XM · диагностика Open Gate и экран |
