# Сборка прошивки Nikon Z50 (EG1630xx.BIN) — инструкция

[English](FIRMWARE-BUILD.md) · инструмент: [tools/z50fw/z50fw.py](tools/z50fw/z50fw.py) · каталог документов: [DOCS-INDEX.ru.md](DOCS-INDEX.ru.md)

## Прошивка YA · один репозиторий

Для сборки нужен только один репозиторий — `z50-sd-mods`. Нужны Windows, Python 3.12 и официальный пакет Nikon Z 50 C2.60. Поместите `Z_50_0260.bin` рядом с [BUILD-YA.cmd](BUILD-YA.cmd) и запустите его двойным щелчком. [Пошаговая инструкция](YA.ru.md).

В `out-YA/YA-card.zip` входят `EG1630YA.BIN`, 98 файлов MODS и пустая папка LOGS. Распакуйте содержимое ZIP в корень подготовленной карты. На карте должен остаться один `EG1630*.BIN`. Команда `latest` закреплена за XZ.

**Экспериментальная сборка.** YA повторяет применение LUT при раннем входе в Picture Control. [Испытания в Unicorn](experiments/ya-isp/README.ru.md).

> **Автор проекта проверил YA на реальной Nikon Z50.** Прошивка остаётся экспериментальной. При обновлении возможен сбой, после которого камера перестанет загружаться. Если это произошло, сначала прочитайте [руководство по восстановлению Z50 через SAPP](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md). Восстановление не гарантировано.

## XZ · базовая версия

Откройте PowerShell в корне z50-sd-mods. Положите сюда свой пакет Nikon C2.60. Для Python 3.12 используйте новую папку вывода.

```powershell
py -3.12 -B tools\z50fw\z50fw.py latest --package .\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

38 образов из патчей и 34 сборки из исходников совпали с оригиналами побайтно. Старый пример рецепта XN ниже демонстрирует переименование. Он отличается от реальной XN. Для XZ используйте `latest`. Для YA запустите `BUILD-YA.cmd`. [XZ](builds/sd-menu-xz/README.ru.md)

> ⚠️ Любой `EG1630*.BIN` меняет исполняемый код камеры. Возможны зависание, перезагрузка, потеря дубля и,
> в худшем случае, камера, которая не включается ([z50-sapp/docs/rescue-guide.ru.md](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md)).
> Ни одна новая сборка, сделанная по этой инструкции, не проверена на камере, пока вы сами её не проверите.
> Ставит прошивку только владелец камеры.

## Коротко: своя прошивка одной командой

Нужен только Python 3.10+ и официальный файл Nikon. Ключ, стоковый модуль и базовая сборка получаются автоматически.

1. Скачайте с сайта Nikon (Download Center → Z 50 → Firmware → **C 2.60**) и распакуйте `Z_50_0260.bin`
   (SHA-256 `69745c9e…1542e49`; другой файл скрипт не примет).
2. Создайте рецепт своей версии (шаблон с подсказками и примером):
   ```powershell
   cd z50-sd-mods\tools\z50fw
   py z50fw.py new XN --base XM            # → recipes\my-XN.json
   ```
3. Впишите правки в `"edits"` (раздел 4; пример переименования уже лежит в `"_example_edits"`).
4. Одна команда — прошивка и архив карты:
   ```powershell
   py z50fw.py make recipes\my-XN.json --package D:\nikon\Z_50_0260.bin
   ```
   Что происходит: проверка SHA-256 файла Nikon → **автоматическое восстановление ключа** из самого файла (~10 с) →
   расшифровка, проверка CRC всех модулей → стоковый EG (SHA-256 `57e834fa…`, сохраняется в `.cache`, второй раз не
   нужен) → базовая сборка XM из патчей → ваши правки с проверкой старых байтов → CRC16 → `recipes\out\EG1630XN.BIN`,
   манифест, патч и **`XN-card.zip`** (ваш BIN + все дополнения опубликованной карты XM).
5. Храните демонстрацию отдельно. Выпущенный XN содержит другой образ.

Готовые версии без правок: `py z50fw.py build XM --package D:\nikon\Z_50_0260.bin` (или `build all`).
Сохранить ключ отдельно (формат nikon-fw-key-tool): `py z50fw.py key --package D:\nikon\Z_50_0260.bin -o key.json`.

[Отчёт](tools/z50fw/REBUILD-REPORT.md) разделяет раннюю проверку 27 сборок до XM и новую цепочку из 38 образов до XZ. Для полного комплекта XZ используйте `latest` выше. Пример переименования XM предназначен для проверки на ПК.

## 0. Три уровня изменений

| Уровень | Что меняете | Нужна перепрошивка | Инструмент |
|---|---|---|---|
| **1. Файлы карты** | меню `MODxx.Z50`, 3D LUT `.Z3D`, кривые `.NKC`, сетки `.GDE`, приложения `.NKA`, профили Open Gate и битрейт | нет, для поддерживаемых функций | текстовый редактор, `pack_cube.py` — см. [GUIDE.ru.md](GUIDE.ru.md) |
| **2. Рецепт** | точечные правки готовой сборки: текст, числа, слова, короткие инструкции Thumb, данные в конце образа | да | `z50fw.py recipe` (раздел 4) |
| **3. Исходники** | новые перехватчики на C/ассемблере, новые функции | да | оригинальные `build_*.py` в рабочем дереве `z50fw.py workspace` (раздел 5) |

Используйте функции, предусмотренные конкретным образом. В комплекте XZ доступны OG25 и OG30. Обе строки 4096 убраны.

## 1. Как устроен образ

- `EG1630xx.BIN` — основной модуль EG прошивки C2.60 (стоковый: `eg1630_026000.bi`, 31 404 090 байт) с нашими правками.
- Адрес в прошивке = смещение в файле + `0x10020000`. Все адреса в документах и `build_*.py` даны в адресах прошивки.
- Последние 2 байта — CRC-16/XMODEM (big-endian) всего, что перед ними: `binascii.crc_hqx(body, 0)`. У правильного образа
  `crc_hqx(весь_файл, 0) == 0`. Других подписей у голого модуля нет.
- Новые код и данные дописываются **в конец** образа (после стокового кода, до CRC), а в стоковый код ставятся переходы
  на них. Поэтому сборки WP…XM длиннее стока на 46–53 КБ.
- Буквы `xx` в имени файла выбираете вы (WO, WS, XM…); камера имя не проверяет, но на карте должен лежать ровно один `EG1630*.BIN`.
- Установка: файл в корень карты → **MENU → SETUP → Firmware version** (путь «голый модуль через меню» доказан на камере,
  повторная прошивка 2.60 → 2.60 проходит — [z50-sapp/docs/fw-signing-service.ru.md, §3](https://github.com/n510z/z50-sapp/blob/main/docs/fw-signing-service.ru.md#3-таблица-способов-прошивки-z50)).

## 2. Что нужно

| Для чего | Что |
|---|---|
| все команды [`z50fw.py`](tools/z50fw/z50fw.py) | Python 3.10+ (только стандартная библиотека) |
| стоковый EG из пакета Nikon | официальный `Z_50_0260.bin` (SHA-256 `69745c9e…1542e49`); ключ восстанавливается автоматически, сторонние инструменты не нужны |
| `asm`-правки в рецептах | `pip install keystone-engine` |
| уровень 3 (исходники) | Windows x64, Python 3.12 (`py -3.12`), `pip install keystone-engine capstone unicorn pyelftools numpy pillow`, xPack **arm-none-eabi-gcc 15.2.1-1.1** (каталог `bin`) |
| проверка в эмуляторе | [../releases/emulator-windows](https://github.com/n510z/z50-open-gate/blob/main/collection/releases/emulator-windows/README-RU.md) |

## 3. Шаг 1 — стоковый EG и любая опубликованная сборка

Стоковой прошивки Nikon в коллекции нет: её нужно извлечь из официального файла.

```powershell
cd z50-sd-mods\tools\z50fw
py z50fw.py extract --package D:\nikon\Z_50_0260.bin -o D:\z50\stock.bin
```

Ожидаемый результат: `eg1630_026000.bi`, 31 404 090 байт, SHA-256 `57e834fa…` (проверяется автоматически; полный хеш — в
[patches/chain.json](tools/z50fw/patches/chain.json)). Ключ восстанавливается из самого файла: форма маски — по секторам
с постоянным содержимым, константы строк и блоков — голосованием по всем секторам; несколько блоков, заполненных не нулями,
уточняются по хешам блоков из `chain.json` (только хеши, без содержимого). Результат проверяется по CRC всех модулей и SHA-256.
Вместо `--stock` везде можно писать `--package D:\nikon\Z_50_0260.bin` — сток извлечётся сам и сохранится в `.cache`.

Любая из 38 опубликованных сборок восстанавливается из стока цепочкой патчей, **байт в байт**:

```powershell
py z50fw.py build XM --stock D:\z50\stock.bin -o D:\z50\out      # одна сборка → out\EG1630XM.BIN
py z50fw.py build all --stock D:\z50\stock.bin -o D:\z50\all     # все сборки WE…XM
py z50fw.py info D:\z50\out\EG1630XM.BIN                          # размер, CRC16, SHA-256, имя сборки
```

Дерево сборок (каждая — патч к родителю, `tools/z50fw/patches/<имя>.z50p.json`):

```
stock C2.60 ─┬─ WE (S144, база первых прототипов SD-меню)
             ├─ WI (USB-линия, база эмулятора)
             └─ WO (USB-пульт, касания) ─┬─ WP, WQ, WR, WS*, WT, WV, WW
                                         └─ WU ── WX ─┬─ WY
                                                      └─ WZ ── XA ── XB ─┬─ XC
                                                                         └─ XD ─┬─ XE
                                                                                └─ XF ─┬─ XG, XH, XH-R2
                                                                                       └─ XJ ── XK, XL, XM
XM → XN → XQ → XR → XS → XT → XU → XV → XW → XX → XY → XZ
```
`*` WS — первая сборка, где LUT меняет цвет в записанном MOV `[CAM]`. Состояние каждой сборки — [README.ru.md](README.ru.md#сборки-ветки).
Родитель WX выбран по минимальному отличию (исходный сборщик WX не сохранился, образ получен готовым).

Патчи содержат **только наши байты** (новые значения изменённых мест), всего ~700 КБ на все сборки. Их можно публиковать
вместо готовых `.BIN` с кодом Nikon: владелец камеры соберёт образ сам из своей официальной прошивки.

## 4. Шаг 2 — своя сборка рецептом (уровень 2)

Рецепт — JSON со списком проверяемых правок. Пример: [recipes/example-XN-rename.json](tools/z50fw/recipes/example-XN-rename.json).

```json
{
  "name": "XN",
  "base": "XM",
  "base_sha256": "9da748669619739b16141a605440eafe347a97f2c7fe10807ffc58f145cb6373",
  "description": "XM, индикатор OG30 переименован в XN",
  "edits": [
    { "addr": "0x11e1fb9c", "old_ascii": "XM 2160 30P", "ascii": "XN 2160 30P", "note": "текст индикатора OG30" }
  ]
}
```

```powershell
py z50fw.py recipe recipes\example-XN-rename.json --package D:\nikon\Z_50_0260.bin -o D:\z50\xn
py z50fw.py make   recipes\example-XN-rename.json --package D:\nikon\Z_50_0260.bin -o D:\z50\xn   # то же + XN-card.zip
```

Результат в папке `-o`: `EG1630XN.BIN` (CRC16 пересчитан), `EG1630XN.json` (манифест: адрес, старые и новые байты каждой
правки, хеши), `XN.z50p.json` (патч XM → XN для публикации).

| Поле правки | Значение |
|---|---|
| `addr` | адрес в прошивке (`0x1…`) |
| `old` / `old_ascii` | **обязательно**: какие байты там должны быть сейчас. Не совпали — сборка останавливается (защита от неверной базы или адреса) |
| `hex` / `ascii` (+`pad`) / `u32` / `u16` / `asm` / `file` | новые байты: hex-строка, текст, слова little-endian (одно или список), инструкции Thumb-2 (нужен keystone), содержимое файла |
| `append: true` | дописать данные/код в конец образа (адрес печатается); переход туда ставится отдельной правкой `asm` |
| `note` | пояснение, попадает в манифест |

Правила: длина новых байтов = длине старых; `base` — имя сборки (тогда нужен `--stock`) или путь к `.BIN`; `name` — две
буквы/цифры. После сборки проверяется, что возврат старых байтов даёт исходный образ. Пример со всеми типами правок —
[recipes/example-XN-asm.json](tools/z50fw/recipes/example-XN-asm.json).

### Что можно менять и где искать адреса

| Задача | Где смотреть |
|---|---|
| какие места уже правились в каждой сборке (адрес, было/стало, назначение) | манифесты `EG1630xx.json` в [../releases/firmware/](https://github.com/n510z/z50-open-gate/tree/main/collection/releases/firmware) и `builds/sd-menu-*/out/*.json`; сами правки — функции `put()`/`patch()`/`jump()` в `builds/sd-menu-*/build*.py` |
| найти строку и её адрес | `py z50fw.py info IMG.BIN --string "XM 2160 30P"` |
| функции, таблицы, вызовы стоковой прошивки | [../z50-ghidra](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/README.ru.md), атлас [`../z50-qemu-emulator/workspace-2026-12-16/docs/firmware-atlas/INDEX.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/firmware-atlas/INDEX.md), [../z50-firmware-re](https://github.com/n510z/z50-firmware-re/blob/main/README.ru.md) |
| режимы сенсора, кодер, битрейт, буферы | [../z50-open-gate/DOCS-INDEX.ru.md](https://github.com/n510z/z50-open-gate/blob/main/DOCS-INDEX.ru.md), [../z50-firmware-re/DOCS-INDEX.ru.md](https://github.com/n510z/z50-firmware-re/blob/main/DOCS-INDEX.ru.md) (12-MEMORY-POOLS, 09-ENCODER) |
| что опасно трогать | [../z50-sapp/docs/forbidden-operations.ru.md](https://github.com/n510z/z50-sapp/blob/main/docs/forbidden-operations.ru.md) |

Для двух режимов записи XZ см. [комплектное меню](builds/sd-menu-xz/kit/MODS/MENU/MOD01.Z50). Поддержка параметров битрейта менялась между версиями.

## 5. Шаг 3 — сборка из исходников (уровень 3)

Исходники каждой версии — `builds/sd-menu-<x>/` (C-код `*.c`, `*.inc`, сборщик `build*.py`, тесты `test_*.py`). Сборщики
написаны под раскладку рабочей папки (`open+lut/…`, [`emulator/tools/build_nka.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/build_nka.py), `mv10/apps/…`, образ-родитель в `out/`).
`z50fw.py workspace` создаёт такую раскладку из github2 и кладёт все родительские образы, собранные из стока:

```powershell
py z50fw.py workspace --stock D:\z50\stock.bin --gcc-bin D:\tools\xpack-arm-none-eabi-gcc-15.2.1-1.1\bin -o D:\z50ws
cd "D:\z50ws\open+lut\sd-menu-xm"
py -3.12 -B build_xm.py            # → out\EG1630XM.BIN, тот же SHA-256 9da74866…, что у выпуска
py -3.12 -B bundle_xm.py           # (по желанию) XM-update.zip и XM-card.zip; нужны отчёты report/*.json
```

Проверено 16.12.2026: `build_xm.py` в таком дереве даёт образ, **побайтно совпадающий** с выпущенным XM. Результат
прогона всех сборщиков — в [tools/z50fw/REBUILD-REPORT.md](tools/z50fw/REBUILD-REPORT.md).

### Своя сборка

Работайте в отдельной копии. Выберите свободное имя по `py z50fw.py list`. Имена XM и XN уже заняты. Сохраните проверки SHA-256 родительского образа, исходных байтов и CRC. Запустите тесты для изменённых перехватчиков и используйте совместимые дополнения. Пример в разделе 4 меняет только подпись.

## 6. Проверка перед камерой

1. `py z50fw.py info EG1630XN.BIN` — CRC16 OK, размер ожидаемый.
2. Эмулятор: `.\run-live-camera.ps1 -Firmware D:\z50\xn\EG1630XN.BIN` ([../releases/emulator-windows](https://github.com/n510z/z50-open-gate/blob/main/collection/releases/emulator-windows/README-RU.md)) —
   загрузка до экрана, MENU, i, запись короткого MOV. Эмулятор не доказывает работу на камере, но ловит большинство ошибок загрузки.
3. Тесты сборки (`test_*.py`) — для правок уровня 3.
4. Сохраните на ПК: текущий `EG1630*.BIN` камеры (для отката), все файлы карты.

## 7. Установка и откат

1. Батарея заряжена полностью (при заряде ниже 30 % не начинать), USB отключён, режим фото.
2. В корне карты — **только один** `EG1630*.BIN` (старый удалите с карты, сохранив на ПК) плюс файлы дополнений этой версии.
3. MENU → SETUP → Firmware version → обновление. Не выключать камеру и не открывать крышки до конца.
4. Откат — тем же путём с предыдущим `.BIN` (например, WV или WO, собранными `z50fw.py build`). Полный возврат к стоку — штатное
   обновление официальным `Z_50_0260.bin` по инструкции Nikon.
5. Если камера не включается — [z50-sapp/docs/rescue-guide.ru.md](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md),
   [faq.ru.md](https://github.com/n510z/z50-sapp/blob/main/docs/faq.ru.md).

## 8. Справка по командам `z50fw.py`

| Команда | Что делает |
|---|---|
| `make RECIPE.json --package [-o] [--addons] [--no-addons]` | **одна команда**: пакет → ключ → сток → база → рецепт → `EG1630xx.BIN` + `xx-card.zip` |
| `latest --package FILE -o OUT` | XZ · EG1630XZ.BIN + XZ-card.zip + SHA-256 |
| `new NAME [--base XM] [-o]` | шаблон рецепта своей версии |
| `extract --package [--key] -o` | официальный пакет → стоковый EG (ключ автоматически), с проверкой SHA-256 |
| `key --package -o key.json` | сохранить восстановленный ключ (формат nikon-fw-key-tool); не публикуйте его |
| `info IMG… [--string TEXT]` | размер, CRC16, SHA-256, имя известной сборки, адрес строки |
| `build NAME\|all --package\|--stock -o` | опубликованная сборка из стока по [`patches/chain.json`](tools/z50fw/patches/chain.json) |
| `recipe RECIPE.json [--package\|--stock] [-o]` | новая сборка из базы и рецепта; манифест и патч рядом |
| `diff BASE TARGET -o P.z50p.json` | патч из двух образов (только новые байты) |
| `apply BASE P.z50p.json -o OUT` | применить патч, проверяя хеши базы и результата |
| `add NAME IMG [--parent auto] --note --workspace --builder` | зарегистрировать новую сборку в [`chain.json`](tools/z50fw/patches/chain.json) (патч от родителя, проверка из стока) |
| `verify --ws DIR [--only NAME…]` | запустить оригинальные сборщики в дереве `workspace` и сравнить с [`chain.json`](tools/z50fw/patches/chain.json) |
| `fixcrc IMG [-o]` | пересчитать CRC16 после ручной правки |
| `card FW.BIN --addons DIR\|ZIP … [--file F] -o DIR\|ZIP` | карта: один `EG1630*.BIN` + дополнения (без чужих BIN и пользовательских CFG) |
| `workspace --package\|--stock --gcc-bin -o` | дерево для запуска оригинальных `build_*.py` |
