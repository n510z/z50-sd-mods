# z50-sd-mods · USB-отладка через нашу прошивку: как работать и как добавить свою команду

[English](USB-DEBUG.md) · сборка своей прошивки — [FIRMWARE-BUILD.ru.md](FIRMWARE-BUILD.ru.md) · справочник по каналу — [../z50-firmware-re/docs/usb-debugging.ru.md](https://github.com/n510z/z50-firmware-re/blob/main/docs/usb-debugging.ru.md)

[CAM] Съёмка XM по USB и PLAY 4, затем проверка состояний XV. [Запись и PLAY](docs/33-Z50-PLAY-OG.ru.md) · [Замеры JPEG и MOV](docs/34-Z50-COLOR.ru.md) · [Меню и тесты CAL](docs/35-Z50-XZ.ru.md)

> ⚠️ Отладочные команды работают в памяти живой камеры. Чтения безопасны, а запись в RAM и вызов функции могут повесить
> камеру до снятия батареи. NVRAM и фото-путь наши команды не трогают. Батарея не ниже 40 %, короткие сессии, журнал на ПК.

## 1. Как это устроено

```
ПК (Python, Windows WPD)  ──USB, PTP──►  камера: таблица операций 0x11387fe0
  WpdCamera.send/read/write              ├─ 0x94FD  без данных         слоты +0x10 begin, +0x14 data
                                         ├─ 0x94FE  данные в камеру    слоты +0x0C приём, +0x10, +0x14
                                         └─ 0x94FF  данные на ПК       слоты +0x10, +0x14
                                               │
                         наш код в конце образа (≥ 0x11E1xxxx) смотрит param1/param3:
                         «моё» → отвечает сам; «чужое» → прежний обработчик (штатный или предыдущей сборки)
```

- В стоковой Z50 есть служебный канал Nikon из трёх PTP-операций: `0x94FD`, `0x94FE`, `0x94FF` `[STATIC]`, проверен на камере `[CAM]`.
  Каждая запись таблицы занимает 0x1C байт. В её слотах лежат адреса обработчиков (Thumb, бит 0 = 1).
- Наша прошивка дописывает свой код за концом образа и меняет одно–четыре слова в слотах. Новый обработчик видит
  запрос первым. Свои запросы он узнаёт по коду подкоманды (param1) и по 32-битному тегу (param3). Все остальные запросы
  он передаёт тому адресу, который стоял в слоте раньше. Поэтому штатные функции USB (Live View, запись, файлы)
  работают как прежде.
- Каждый служебный запрос несёт **ровно 5 параметров**. Контейнер запроса в памяти камеры:
  `req[0]` — длина (32), `req[1]` — тип и код операции, `req[2]` — номер транзакции, `req[3..7]` — param1…param5.
- Ответ отправляет функция `0x1041998A(req, 0x2001, 5, params, 0)`. Внешний код ответа всегда `0x2001`. Результат команды
  лежит в param[0]: `0x2001` — готово, `0xA001` — не видеорежим или монитор выключен, `0x201D` — неверный параметр,
  `0x2019` — занято или данные меняются.
- ПК работает через штатный MTP-драйвер Windows (WPD), свой драйвер не нужен. Клиент:
  [z50_ptp.py](https://github.com/n510z/z50-firmware-re/blob/main/tools/usb/z50_ptp.py) (`WpdCamera`: `send` — без данных, `read` — данные с камеры,
  `write` — данные в камеру).

## 2. Какая сборка что умеет

Слоты прочитаны из опубликованных BIN командой `z50fw.py info` `[STATIC]`. В колонке «Статус» указано, что подтверждено.

| Сборка | 0x94FD | 0x94FE | 0x94FF | Подкоманды | Статус |
|---|---|---|---|---|---|
| WZ | сток | сток | сток | нет отладки, только штатный USB | — |
| WI (`releases/firmware/base-WO-WI-for-emulator`) | наш | наш (3 слота) | наш | `FEE7` кто я (`UWS2`), `FEE1` проба, `FEE2` 4 слова, `FEE0` блок RAM ≤ 0x8000, `FEE3` запись RAM, `FEE4` вызов функции | линия USBW: FEE7, FEE4 и чтения работали на камере (S146) `[CAM]`, приём FEE3 исправлен в S148 |
| WO, WW | наш | наш | наш | как WI, плюс USB-пульт и касания (S153) | форма слотов как у WI `[STATIC]` |
| XA…XJ | наш | сток | сток | `FEED` — страничный монитор только на чтение, тег `0x3141585A` | XA: страницы 0–7 (LUT); проверено в Unicorn и QEMU |
| XL, XM | наш | сток | наш | `FEED` страницы 0–14, `FEEB` — кадры плеера и экрана (0x4500 байт, магия `0x314B5850`) при включённом USB MONITOR | XL на камере: страницы читались `[CAM]`; XM [CAM] DSC_0071 по USB |

В линии WZ→XM команд `FEE0`–`FEE4` и `FEE7` **нет**: XA вешает свой `FEED` поверх штатного обработчика.
Чтобы читать и писать RAM произвольно, нужна сборка линии USBW (WI/WO/WW) или своя команда (раздел 5).

## 3. Подготовка

1. ПК с Windows, Python 3.12, библиотека `comtypes`: `py -3.12 -m pip install comtypes` (для анализа кадров ещё `numpy pillow`).
2. На камере: Меню настройки → USB → **MTP/PTP**. Камера должна быть **включена**. Выключенная камера на кабеле отдаёт урезанный
   список из 11 операций: `0x94FD`–`0x94FF` в нём нет, а Live View отвечает `0x200F`.
3. Закрыть NX Studio и Webcam Utility: они держат камеру.
4. Видеорежим. Почти все наши команды отвечают `0xA001` в фоторежиме: это защита, а не ошибка.

## 4. Работа

### 4.1 Проверить, кто на том конце

```powershell
py -3.12 z50-firmware-re\tools\usb\z50_probe.py info
```

Модель, версия (`V2.60`) и список операций. В списке должны быть `94FD`, `94FE`, `94FF`.

Дальше — по сборке:

- WI/WO/WW: `py -3.12 z50-firmware-re\tools\usb\z50_debug.py identify` (FEE1).
- XA…XM: страница 0 команды `FEED` возвращает `[0x2001, 0x3141585A, 1, режим]`, где режим 1 означает видео:

```python
import sys; sys.path.insert(0, r'z50-firmware-re\tools\usb')
from z50_ptp import WpdCamera
TAG = 0x3141585A
with WpdCamera() as cam:
    code, p = cam.send(0x94FD, (0xFEED, 0, TAG, 0, 0))      # всегда 5 параметров
    print(hex(code), [hex(x) for x in p])                   # 0x2001 ['0x2001', '0x3141585a', '0x1', '0x1']
```

### 4.2 Готовые клиенты

| Задача | Команда | Сборка |
|---|---|---|
| снять регистры ISP, ресайзера и IMP | `py -3.12 z50-firmware-re\tools\usb\z50_debug.py capture --profile quick --label 4k30-preview` (`full`, `imp-deep`, `playback`, `irq`) | WI/WO/WW |
| телеметрия LUT | `py -3.12 z50-sd-mods\builds\sd-menu-xa\read_xa.py [--live]` | XA…XM |
| монитор плеера и экрана | на камере: Настройка → PLAY DEBUG → USB MONITOR → OK (ON); на ПК [`z50-sd-mods\builds\sd-menu-xl\Start-Monitor.ps1`](builds/sd-menu-xl/Start-Monitor.ps1) | XL, XM |
| журнал состояния OG30 и REC | `py -3.12 z50-sd-mods\builds\sd-menu-xl\trace_xl.py` | XL, XM |
| запись по USB | `py -3.12 z50-firmware-re\tools\usb\z50_record_test.py --app-mode` | любая |

Все клиенты пишут отчёт или журнал в свою папку `report/` и ничего не меняют на карте.

`z50_debug.py` по умолчанию читает словами (FEE2). Ключ `--bulk-ram` включает FEE0, но на S76 эта data-фаза подвешивала
PTP-стек камеры: используйте его только при необходимости.

### 4.3 Запись видео с ПК

Последовательность: `D1F0=1` (режим приложения) → `0x9201` Live View → проверить, что `D0A4 == 0` →
`0x920A` старт → кадры `0x9203` → `0x920B` стоп → события `0x4002` и `0xC108`.

Ответ `0xA004` означает запрет: причину смотрите в битах `D0A4`. `D1F0` сбрасывается только выключением камеры.

### 4.4 Свой скрипт

Шаблон: `send` для `0x94FD`, `read` для `0x94FF` (возвращает `(data, (code, params))`), `write` для `0x94FE`.

- Каждый вызов записывайте в журнал: время, код, параметры, SHA-256 данных (так сделано в `z50_debug.py`).
- Если ответ на команду не пришёл, второй раз её не шлите: сначала прочитайте состояние камеры.

## 5. Как добавить свою команду (пакет) в прошивку

### 5.1 Выбрать базу и узнать адреса

```powershell
py -3.12 z50-sd-mods\tools\z50fw\z50fw.py info releases\firmware\EG1630XM-latest\EG1630XM.BIN
```

Пример вывода:

```
next append address: 0x11e1fef0  (free up to the builders' limit 0x11e20000: 272 bytes)
PTP 0x94FD: +0x0c 0x00000000  +0x10 0x11e1f485  +0x14 0x1053d67d  (slots 0x11387fec/+4/+8)
PTP 0x94FE: +0x0c 0x1053d683  +0x10 0x1053d693  +0x14 0x1053d699  (slots 0x11388008/+4/+8)
PTP 0x94FF: +0x0c 0x00000000  +0x10 0x11e147e1  +0x14 0x11e14841  (slots 0x11388024/+4/+8)
```

- **next append address** — адрес, по которому `z50fw` допишет ваш код. Код нужно собрать именно под этот адрес.
- **Граница 0x11E20000.** Её соблюдают все опубликованные сборщики (WO…XM). После XM свободно 272 байта: этого хватает на
  короткий обработчик на C (−Os). `z50fw` откажется собирать дальше границы. Выход за неё — только ключом
  `--allow-unchecked` и только после проверки в QEMU и на камере. Почему граница именно здесь, в документах не записано.
- **Слот** — адрес слова, которое вы замените: `0x94FD` begin = `0x11387FF0`, `0x94FF` begin/data = `0x11388028`/`0x1138802C`,
  `0x94FE` приём/begin/data = `0x11388008`/`0x1138800C`/`0x11388010`. Текущее значение слота станет вашим «прежним обработчиком».

### 5.2 Выбрать транспорт

| Нужно | Операция | Что перехватывать | Образец |
|---|---|---|---|
| вернуть до 4 чисел | `0x94FD` | слот +0x10 | [`xa.c`](builds/sd-menu-xa/xa.c) (FEED), `build_usbwrite.py` (FEE4/FEE7) |
| отдать блок данных на ПК | `0x94FF` | +0x10 (проверка) и +0x14 (отправка `0x104198FC(ctx, src, len, 5000)`) | сборщики S70R/XL (`FEE0`, `FEEB`) |
| принять данные в камеру | `0x94FE` | **все три**: +0x0C, +0x10, +0x14 | [`z50-firmware-re/tools/fwpatch/build_usbwrite.py`](https://github.com/n510z/z50-firmware-re/blob/main/tools/fwpatch/build_usbwrite.py) (FEE3) |

Урок S146/S147 `[CAM]` про `0x94FE`:

- Без перехвата слота +0x0C транспорт не находит подкоманду и обрывает приём: WPD `0x802A0006`.
- Обработчик +0x0C должен заполнить указатели вызывающего (r2 — буфер, r3 — длина) через `0x10419810`/`0x10419824`,
  как делает штатная заглушка `0x10328582`. Иначе USB-сессия заклинивает до перезагрузки.

### 5.3 Выбрать код и тег

**Занятые коды:**
- `FEE0`–`FEE4`, `FEE7` — линия USBW;
- `FEEB`, `FEED` — XA…XM.

Штатные подкоманды — 161 запись таблицы `0x1138A154` (коды F0xx–F3xx, A0xx, B0xx, C001). Кодов `FExx` среди них нет.

**Свободные:** например, `FEE5`, `FEE6`, `FEE8`–`FEEA`, `FEEC`, `FEEE`, `FEEF`.

Добавьте свой тег в param3 (четыре ASCII-буквы, например `'MYN1'` = `0x314E594D`). Тогда случайный запрос с тем же кодом
уйдёт прежнему обработчику.

Штатные `F001` (вход в сервис) и `F02E` (запись) не используйте никогда: на Z6/Z7 они меняют NVRAM.

### 5.4 Написать обработчик

Шаблон на C для `0x94FD`, по образцу `builds/sd-menu-xa/xa.c`:

```c
// my_usb.c — своя команда FEE8 поверх XM. Только видеорежим, только чтение.
#include <stdint.h>
typedef volatile const unsigned *words;
#define PREV      0x11e1f485u   /* было в слоте 0x11387ff0 у базы (z50fw info) */
#define SEND_RESP 0x1041998bu   /* (req, 0x2001, 5, params, 0), Thumb */
#define MY_CODE   0xfee8u
#define MY_TAG    0x314e594du   /* 'MYN1' */
#define MOVIE     (*(volatile const unsigned *)0xc24df5f4u)   /* 1 = видео (как в XA/XL) */

unsigned my_usb(unsigned a, words req, unsigned c, unsigned d) {
    if (!req || req[0] != 32 || req[3] != MY_CODE || req[5] != MY_TAG || req[6] || req[7])
        return ((unsigned (*)(unsigned, words, unsigned, unsigned))PREV)(a, req, c, d);
    unsigned r[5];
    for (unsigned i = 0; i < 5; i++) ((volatile unsigned *)r)[i] = 0;   /* без memset: libc нет */
    r[0] = 0x2001;
    if (MOVIE != 1) r[0] = 0xa001;          /* фоторежим: отказ */
    else            r[1] = req[4] + 1;      /* ваша логика; param2 = req[4] */
    ((void (*)(words, unsigned, unsigned, unsigned *, unsigned))SEND_RESP)(req, 0x2001, 5, r, 0);
    return 0;
}
```

Правила для обработчика:

- Никаких `.data` и `.bss`: образ лежит в ПЗУ. Константы держите в коде, состояние — в известной области RAM.
- Чужой запрос всегда передавайте в `PREV` с теми же четырьмя аргументами. Нельзя молча отвечать на чужие запросы.
- Адреса читайте только из проверенных диапазонов: RAM `0x80000000–0xD1000000`, образ `0x10020000–0x12000000`.
  MMIO — только выровненными словами и только из окон, уже снятых на камере.
- Для записи и вызова нужен шлюз видеорежима: `MOVIE == 1` или `0x10172412(0x158E) == 1`, как в линии USBW.
- Долгие циклы и ожидания в обработчике запрещены: он работает в задаче PTP.

### 5.5 Собрать код под адрес

Компилятор — xPack `arm-none-eabi-gcc` 15.2 (путь `GCC_BIN` в
[build_nka.py](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/build_nka.py)). Тот же путь, что у `build_xa.py`:

```python
import sys, struct; from pathlib import Path
sys.path.insert(0, r'z50-qemu-emulator\workspace-2026-12-16\tools')
import build_nka as gcc
elf = gcc.link([Path('my_usb.c')], gcc.LOADER_LD, {'BASE': '0x11e1fef0'}, 'my_usb', Path('tmp'), 'my',
               flags=['-mno-unaligned-access'])
assert not any((elf.section(k) or {}).get('size') for k in ('.data', '.bss'))
fn = elf.symbols['my_usb']                      # нечётный: Thumb
assert fn & 1 and elf.section('.text')['addr'] == 0x11e1fef0
Path('my_usb.bin').write_bytes(elf.bytes('.text'))
print(hex(fn), len(elf.bytes('.text')), 'bytes')
```

### 5.6 Рецепт z50fw

```powershell
py -3.12 z50-sd-mods\tools\z50fw\z50fw.py new XN --base XM
```

В `recipes\my-XN.json` впишите две правки. Первая дописывает код, вторая переключает слот. `old` — текущие байты слота
в little-endian, `u32` — адрес вашей функции:

```json
"edits": [
  {"append": true, "file": "my_usb.bin", "note": "FEE8 handler"},
  {"addr": "0x11387ff0", "old": "85f4e111", "u32": "0x11e1fef1", "note": "0x94FD begin -> my_usb (prev 0x11e1f485)"}
]
```

```powershell
py -3.12 z50-sd-mods\tools\z50fw\z50fw.py make z50-sd-mods\tools\z50fw\recipes\my-XN.json --package D:\nikon\Z_50_0260.bin
```

`z50fw` проверит старые байты, границу 0x11E20000 и CRC-16. Он выпустит `EG1630XN.BIN` и архив для карты.
Сам путь «дописать код + переключить слот» проверен на XM 16.12.2026: CRC верна, слот указывает на дописанный код
`[STATIC]`. На камере такая сборка не запускалась.

### 5.7 Проверить без камеры, потом на камере

1. **Unicorn.** Вызовите функцию из слота с синтетическим контейнером `struct.pack('<IHHI5I', 32, 1, 0x94FD, 1, MY_CODE, x, MY_TAG, 0, 0)`.
   Образец — `builds/sd-menu-xa/test_xa.py` и `builds/sd-menu-xl/test_usb.py`. Проверьте:
   - свой ответ;
   - отказ `0xA001` в фоторежиме;
   - что чужой код, чужой тег и короткий контейнер уходят в `PREV`;
   - что память камеры не изменилась.
2. **QEMU.** Настоящий обработчик из таблицы операций с PTP-контейнером и остановкой на `0x1041998A`
   (`builds/sd-menu-xa/qemu_xa.py`). Плюс проверка фото-пути (`photo_safety_probe`, см. эмулятор).
3. **В цепочку.** `z50fw.py add XN EG1630XN.BIN --parent XM --builder <ваш сборщик>`, документ сборки по
   [AGENT-HANDOFF.ru.md](https://github.com/n510z/z50-open-gate/blob/main/collection/AGENT-HANDOFF.ru.md) §4.
4. **Камера.** Короткая сессия: сначала страница 0 или identity, потом одна новая команда. Журнал сохраните в `report/`.
   Откат — штатная или предыдущая прошивка тем же меню обновления.

## 6. Безопасность

- Чтения — только по белым спискам адресов. Запись в RAM и вызов функции — только в видеорежиме.
- Фото-путь, NVRAM и область образа (`0x10020000…`) не пишутся никогда: образ ЦП только читает, запись в него даёт Data abort.
- Не отправляйте `F001`/`F02E` и любые штатные подкоманды наугад.
- Если камера перестала отвечать (`0x80070079`, `0x800704C7`), прекратите отправлять команды. Выключите камеру; если
  не выключается — снимите батарею. После этого `D1F0` и режимы вернутся к исходным.
- Одна новая команда за сессию, сначала эмулятор. Каждый результат помечайте `[CAM]`, `[QEMU]`, `[UNI]` или `[STATIC]`.

## 7. Частые ответы и что они значат

| Ответ | Значение | Что делать |
|---|---|---|
| `0x200F` на Live View, нет `94FD` в списке | камера выключена или USB не в режиме MTP/PTP | включить, проверить режим USB |
| `0x2006` / `0x201D` (внешний) | подкоманда неизвестна этой сборке или параметров не 5 | проверить сборку (раздел 2) и число параметров |
| внешний `0x2001`, param[0] `0xA001` | фоторежим или монитор выключен | перейти в видео, включить USB MONITOR |
| param[0] `0x2019` | данные меняются или объект не готов | повторить позже, закрыть меню |
| `0xA004` на `0x920A` | запись запрещена | прочитать `D0A4`, выставить `D1F0=1` |
| WPD `0x802A0006` на `0x94FE` | слот +0x0C не перехвачен | смотреть `build_usbwrite.py` |
| WPD `0x80070079` | камера не отвечает (PTP-стек завис) | прекратить, выключить камеру или снять батарею |

## 8. Где что лежит

| Что | Где |
|---|---|
| PTP-клиент, отладчик, пробы, запись | [z50-firmware-re/tools/usb](https://github.com/n510z/z50-firmware-re/blob/main/tools/usb/INSTRUCTION.ru.md) |
| справочник: канал, FEE0–FEE7, гейты, фото сессий | [z50-firmware-re/docs/usb-debugging.ru.md](https://github.com/n510z/z50-firmware-re/blob/main/docs/usb-debugging.ru.md) |
| сборщик FEE3/FEE4/FEE7 (линия USBW) | [z50-firmware-re/tools/fwpatch/build_usbwrite.py](https://github.com/n510z/z50-firmware-re/blob/main/tools/fwpatch/build_usbwrite.py) |
| страничный монитор FEED на C | [builds/sd-menu-xa/xa.c](builds/sd-menu-xa/xa.c), [build_xa.py](builds/sd-menu-xa/build_xa.py), [read_xa.py](builds/sd-menu-xa/read_xa.py) |
| монитор плеера FEEB, журнал OG30 | [builds/sd-menu-xl](builds/sd-menu-xl/README-RU.md) |
| скрипты сессий Open Gate по USB | [../z50-open-gate/tools/z50_usb](https://github.com/n510z/z50-open-gate/blob/main/tools/z50_usb/README.ru.md) |
| сборщик прошивки, адреса слотов | [tools/z50fw](tools/z50fw/README.md) (`info`, `new`, `make`, `add`) |
