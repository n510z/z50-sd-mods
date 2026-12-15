# z50-sd-mods · галерея: наше меню, дополнения и приложения

[English](GALLERY.md) · инструкция — [GUIDE.ru.md](GUIDE.ru.md)

## XZ · опыты и сборка

[Запись и PLAY](docs/33-Z50-PLAY-OG.ru.md) · [Замеры JPEG и MOV](docs/34-Z50-COLOR.ru.md) · [Меню и тесты CAL](docs/35-Z50-XZ.ru.md)

<img src="images/XZ/141.png" width="375" alt="AEROCHROME"> <img src="images/XZ/142.png" width="375" alt="LOMO PURPLE">

[CAM] DSC_0141 · AEROCHROME / DSC_0142 · LOMO PURPLE · до итоговой калибровки

<img src="images/XZ/og.png" width="375" alt="VIDEO PROFILES"> <img src="images/XZ/apps.png" width="375" alt="APPS">

[UNI] XZ · VIDEO PROFILES / APPS

Кадры `[CAM]` прочитаны с экрана камеры по USB, байты сборки в памяти сверены (`which-build.json` рядом с кадрами). Кадры `[UNI]` — тот же ARM-код меню на стенде, где видно каждый экран без камеры.

Метки: `[CAM]` — снято или измерено на камере, `[QEMU]` — настоящая прошивка в эмуляторе, `[UNI]` — настоящий ARM-код на стенде Unicorn/ПК, `[STATIC]` — расчёт, модель или макет без запуска. Картинки лежат в репозитории, здесь только ссылки на них.

## 1. `[CAM]` Меню SETUP с пунктами дополнений (WU)

<img src="builds/sd-menu-wu/report/camera-1215/nav/sheet.png" width="640" alt="sheet.png">

WU: навигация по меню SETUP — новые пункты SD ADD-ONS, APPS, GAMES и подменю MY TOOLS / LIVE GUIDES.

## 2. `[CAM]` LUT SUNSET: A/B и выбор (WV)

<img src="builds/sd-menu-wv/report/camera-1215b/ab-sunset.png" width="640" alt="ab-sunset.png">

WV: LUT «SUNSET» в Live View — сравнение A/B; справа экран выбора LUT (UP A/B, OK ISP4, MENU BACK).

## 3. `[CAM]` Окно выбора LUT (WV)

<img src="builds/sd-menu-wv/report/camera-1215b/picker-1.png" width="640" alt="picker-1.png">

WV: окно выбора LUT крупно.

## 4. `[UNI]` Наше меню SD ADD-ONS

<img src="builds/sd-menu-wv/report/guides.png" width="640" alt="guides.png">

Корень нашего меню SD ADD-ONS: SETTINGS, VIDEO PROFILES, SD PICTURE CONTROL, APPS, GAMES, THEMES, LIVE GUIDES. Отрисовано настоящим ARM-кодом меню WV на стенде `test_tabs.py`.

## 5. `[UNI]` Сетки LIVE GUIDES

<img src="builds/sd-menu-wv/report/gold-menu.png" width="640" alt="gold-menu.png">

LIVE GUIDES: спирали, золотое сечение, правило третей, рамка 90 %; звёздочка — выбранная сетка, она рисуется поверх Live View.

## 6. `[UNI]` Раздел GAMES

<img src="builds/sd-menu-wv/report/nativegames.png" width="640" alt="nativegames.png">

Раздел GAMES: «DENDY – ALL GAMES» (NES-ядро с карты) и SCROLL TEST. Список читается с карты.

## 7. `[CAM]` Вкладки меню на камере (WU)

<img src="builds/sd-menu-wu/report/camera-1215/tabs/sheet.png" width="640" alt="sheet.png">

Обход вкладок меню на камере (WU): штатные SETUP / CUSTOM / MOVIE / PHOTO / PLAYBACK и наша вкладка SD. На камере у WU страница SD ADD-ONS рисуется с выпавшими элементами шрифта, на стенде тот же экран чистый — этот разрыв и разбирался в отчёте camera-1215.

## 8. `[CAM]` Приложение VDLAB с карты

<img src="https://raw.githubusercontent.com/n510z/z50-apps-menu/main/images/remote-camera/n6-app.png" width="640" alt="n6-app.png">

Приложение VDLAB, запущенное с карты на камере: режимы, битрейт/GOP, запуск NKA с карты, просмотр RAM, USB-мост к консоли ПК.

## 9. `[CAM]` Навигация по меню на камере

<img src="https://raw.githubusercontent.com/n510z/z50-apps-menu/main/images/remote-camera/keys-sheet.png" width="640" alt="keys-sheet.png">

Кадры настоящей камеры (серия remote-camera, 16.11): навигация по меню клавишами, сброс пользовательских настроек, возврат в Live View.

## 10. `[UNI]` Bluetooth: поиск геймпада (BTSCAN)

<img src="https://raw.githubusercontent.com/n510z/z50-apps-menu/main/images/stand/btscan-screen.png" width="640" alt="btscan-screen.png">

Приложение BTSCAN — поиск и сопряжение Bluetooth-геймпада (▽=SELECT, OK=PAIR, MENU=EXIT). Снимок со стенда Unicorn, адреса тестовые; на камере поиск заработал в версии v5 (журнал [`z50-apps-menu/docs/archive/apps-dev-log.ru.md`](https://github.com/n510z/z50-apps-menu/blob/main/docs/archive/apps-dev-log.ru.md)).

## 11. `[UNI]` NES-ядро на стенде

<img src="https://raw.githubusercontent.com/n510z/z50-apps-menu/main/images/nes/nes-host-scroll-right-left.png" width="640" alt="nes-host-scroll-right-left.png">

NES-ядро (Dendy) на ПК-стенде: тестовый ROM прокрутки, второй nametable занимает большую часть кадра. Снимков игр с экрана камеры в коллекции пока нет.

---

Ещё: папки `builds/sd-menu-*/report/` — кадры каждой сборки (nav-*, lv-*, picker-*). Как выглядит интерфейс в эмуляторе — [../z50-qemu-emulator/GALLERY.ru.md](https://github.com/n510z/z50-qemu-emulator/blob/main/GALLERY.ru.md). Полная галерея приложений — [../z50-apps-menu/docs/gallery.ru.md](https://github.com/n510z/z50-apps-menu/blob/main/docs/gallery.ru.md).
