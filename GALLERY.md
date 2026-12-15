# z50-sd-mods · gallery: our menu, add-ons and apps

[Русская версия](GALLERY.ru.md) · guide — [GUIDE.md](GUIDE.md)

## XZ · field notes and build

[Recording and PLAY](docs/33-Z50-PLAY-OG.md) · [JPEG and MOV measurements](docs/34-Z50-COLOR.md) · [Menu and CAL tests](docs/35-Z50-XZ.md)

<img src="images/XZ/141.png" width="375" alt="AEROCHROME"> <img src="images/XZ/142.png" width="375" alt="LOMO PURPLE">

[CAM] DSC_0141 · AEROCHROME / DSC_0142 · LOMO PURPLE · before final calibration

<img src="images/XZ/og.png" width="375" alt="VIDEO PROFILES"> <img src="images/XZ/apps.png" width="375" alt="APPS">

[UNI] XZ · VIDEO PROFILES / APPS

`[CAM]` frames were read from the camera screen over USB, with the build bytes in memory verified (`which-build.json` next to the frames). `[UNI]` frames are the same menu ARM code on the stand, where every screen can be seen without a camera.

Tags: `[CAM]` — captured or measured on the camera, `[QEMU]` — the real firmware in the emulator, `[UNI]` — real ARM code on the Unicorn/PC stand, `[STATIC]` — a calculation, model or mock-up, nothing ran. The images live in the repository; this page only links them.

## 1. `[CAM]` SETUP menu with the add-on items (WU)

<img src="builds/sd-menu-wu/report/camera-1215/nav/sheet.png" width="640" alt="sheet.png">

WU: navigating the SETUP menu — the new SD ADD-ONS, APPS, GAMES items and the MY TOOLS / LIVE GUIDES submenu.

## 2. `[CAM]` SUNSET LUT: A/B and picker (WV)

<img src="builds/sd-menu-wv/report/camera-1215b/ab-sunset.png" width="640" alt="ab-sunset.png">

WV: the "SUNSET" LUT in Live View — A/B comparison; on the right the LUT picker screen (UP A/B, OK ISP4, MENU BACK).

## 3. `[CAM]` LUT picker (WV)

<img src="builds/sd-menu-wv/report/camera-1215b/picker-1.png" width="640" alt="picker-1.png">

WV: the LUT picker close up.

## 4. `[UNI]` Our SD ADD-ONS menu

<img src="builds/sd-menu-wv/report/guides.png" width="640" alt="guides.png">

The root of our SD ADD-ONS menu: SETTINGS, VIDEO PROFILES, SD PICTURE CONTROL, APPS, GAMES, THEMES, LIVE GUIDES. Drawn by the real WV menu ARM code on the `test_tabs.py` stand.

## 5. `[UNI]` LIVE GUIDES overlays

<img src="builds/sd-menu-wv/report/gold-menu.png" width="640" alt="gold-menu.png">

LIVE GUIDES: spirals, golden grid, rule of thirds, 90 % safe frame; the star marks the chosen guide drawn over Live View.

## 6. `[UNI]` The GAMES section

<img src="builds/sd-menu-wv/report/nativegames.png" width="640" alt="nativegames.png">

The GAMES section: "DENDY – ALL GAMES" (the NES core from the card) and SCROLL TEST. The list is read from the card.

## 7. `[CAM]` Menu tabs on the camera (WU)

<img src="builds/sd-menu-wu/report/camera-1215/tabs/sheet.png" width="640" alt="sheet.png">

Walking the menu tabs on the camera (WU): stock SETUP / CUSTOM / MOVIE / PHOTO / PLAYBACK and our SD tab. On the camera WU draws SD ADD-ONS with missing font pieces, while the stand shows the same screen clean — that gap is what the camera-1215 report investigated.

## 8. `[CAM]` The VDLAB app from the card

<img src="https://raw.githubusercontent.com/n510z/z50-apps-menu/main/images/remote-camera/n6-app.png" width="640" alt="n6-app.png">

The VDLAB app launched from the card on the camera: modes, bitrate/GOP, running NKA from the card, RAM peek, USB bridge to a PC console.

## 9. `[CAM]` Menu navigation on the camera

<img src="https://raw.githubusercontent.com/n510z/z50-apps-menu/main/images/remote-camera/keys-sheet.png" width="640" alt="keys-sheet.png">

Real camera frames (remote-camera series, Nov 16): menu navigation with keys, resetting custom settings, back to Live View.

## 10. `[UNI]` Bluetooth: gamepad scan (BTSCAN)

<img src="https://raw.githubusercontent.com/n510z/z50-apps-menu/main/images/stand/btscan-screen.png" width="640" alt="btscan-screen.png">

The BTSCAN app — Bluetooth gamepad scan and pairing (▽=SELECT, OK=PAIR, MENU=EXIT). A Unicorn stand screenshot with test addresses; on the camera the scan worked from v5 ([`z50-apps-menu/docs/archive/apps-dev-log.md`](https://github.com/n510z/z50-apps-menu/blob/main/docs/archive/apps-dev-log.md)).

## 11. `[UNI]` The NES core on the stand

<img src="https://raw.githubusercontent.com/n510z/z50-apps-menu/main/images/nes/nes-host-scroll-right-left.png" width="640" alt="nes-host-scroll-right-left.png">

The NES (Dendy) core on the PC stand: the scroll test ROM, the second nametable fills most of the frame. There are no game screenshots from the camera screen in the collection yet.

---

More: the `builds/sd-menu-*/report/` folders — frames of every build (nav-*, lv-*, picker-*). The interface in the emulator — [../z50-qemu-emulator/GALLERY.md](https://github.com/n510z/z50-qemu-emulator/blob/main/GALLERY.md). The full apps gallery — [../z50-apps-menu/docs/gallery.md](https://github.com/n510z/z50-apps-menu/blob/main/docs/gallery.md).
