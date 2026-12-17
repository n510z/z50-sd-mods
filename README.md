# z50-sd-mods — SD-card add-ons and LUTs for the Nikon Z50

[Русская версия](README.ru.md)

<!-- quick-start -->
**RU**  Здесь можно собрать прошивку XZ для Nikon Z50 с двумя режимами Open Gate и 17 профилями цвета. Набор MODS содержит приложения и таблицы для SD-карты.

**EN**  Build XZ firmware for the Nikon Z50 with two Open Gate modes and 17 colour profiles. The MODS folder provides apps and tables for the SD card.

## Проверка на ПК · Check on your PC

| Русский | English |
|---|---|
| Для проверки нужен только Python 3.12. Официальный файл Nikon потребуется на этапе сборки. | The input check uses Python 3.12 alone. Building the firmware requires your official Nikon file. |
| `XZ-INPUTS-PASS` проверяет связи 21 патча и SHA-256 всех 98 файлов MODS. | `XZ-INPUTS-PASS` checks the metadata chain for 21 patches and the hashes of all 98 MODS files. |

**Code → Download ZIP** · Распакуйте проект и откройте PowerShell в папке с [reproduce.py](reproduce.py). / Extract the project and open PowerShell in the folder containing [reproduce.py](reproduce.py).

```powershell
py -3.12 -B reproduce.py
```

### Сборка XZ · Build XZ

**RU**  Положите официальный `Z_50_0260.bin` от Nikon Z50 C2.60 рядом с README. Выберите новую папку вывода. Ожидайте `PASS 99 files`. Изменённая прошивка может нарушить загрузку камеры.

**EN**  Place the official Nikon Z50 C2.60 `Z_50_0260.bin` beside this README. Use a fresh output folder. Expect `PASS 99 files`. Modified firmware can prevent the camera from starting.

```powershell
py -3.12 -B tools\z50fw\z50fw.py latest --package .\Z_50_0260.bin -o out-XZ
py -3.12 -B tools\z50fw\check_xz.py out-XZ\XZ-card.zip
```

**RU** · [Сборка](FIRMWARE-BUILD.ru.md) · [Карта и меню](GUIDE.ru.md) · [Вариант YA](YA.ru.md)

**EN** · [Build](FIRMWARE-BUILD.md) · [Card and menus](GUIDE.md) · [YA variant](YA.md)

[Опыты по теме / Related tests (reports in Russian)](https://github.com/n510z/z50-open-gate/blob/main/collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.md) · [Все 12 серий / All 12 series](https://github.com/n510z/z50-open-gate/blob/main/collection/workspace-archive/isledovania/README.md)

<!-- /quick-start -->

> **[Support the project](https://donatr.ee/zondst/)** · Development took nearly two months. Your support helps me continue researching the Nikon Z50, test new features on the camera and release updates.

## YA firmware · one repository

All build inputs except your official Nikon Z 50 C2.60 package are in `z50-sd-mods`. Use Windows with Python 3.12. Place `Z_50_0260.bin` next to [BUILD-YA.cmd](BUILD-YA.cmd) and double-click the script. [Step-by-step instructions](YA.md).

`out-YA/YA-card.zip` contains `EG1630YA.BIN`, 98 MODS files and an empty LOGS folder. Extract its contents to the root of a prepared SD card. Keep just one `EG1630*.BIN` there. The `latest` command is pinned to XZ.

**Experimental build.** YA retries LUT application on early Picture Control entry. [Unicorn tests](experiments/ya-isp/README.md). Physical camera validation is pending. Modified firmware can prevent the camera from booting.

**XZ · 16 December 2026**. Two Open Gate recording modes and 17 shared LUTs. [CAM] Earlier XZ JPEG and MOV series. [UNI] Final ZC3 tables and CAL VIDEO V5.

[Recording and PLAY](docs/33-Z50-PLAY-OG.md) · [JPEG and MOV measurements](docs/34-Z50-COLOR.md) · [Menu and CAL tests](docs/35-Z50-XZ.md)

## On the Nikon Z50 display

Compare the colours of the remote buttons in the preview. The video does not identify the firmware build. YA still needs testing on the camera. Select a frame to watch that moment on YouTube.

| LUT off | Infrared Vibes LUT | Aerochrome LUT |
| --- | --- | --- |
| [![LUT off](images/demo-off.jpg)](https://youtu.be/uACvmyoeXV8?t=270) | [![Infrared Vibes LUT](images/demo-infrared.jpg)](https://youtu.be/uACvmyoeXV8?t=280) | [![Aerochrome LUT](images/demo-aerochrome.jpg)](https://youtu.be/uACvmyoeXV8?t=281) |

## Rebuild XZ with the complete SD kit

Run in PowerShell from the **z50-sd-mods root**. Keep the full `z50-sd-mods` tree. Use Python 3.12 and your official Nikon Z 50 C2.60 package. Replace the input path if needed and choose a new output directory. No camera, SD card, compiler or third-party Python packages are required.

```powershell
py -3.12 -B tools\z50fw\z50fw.py latest --package .\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

`latest` is pinned to XZ. It rebuilds the image from patches and assembles the verified kit. [`check_xz.py`](tools/z50fw/check_xz.py) checks the ZIP against the local reference hashes. Expect `PASS 99 files`, including one EG image and 98 SD files, plus the empty `MODS/LOGS/` directory. The 10 menus expose OG25, OG30, 17 shared looks and OFF. The kit includes ZC3 and CAL VIDEO V5. The BIN alone omits the SD content. These commands write to the PC only. The last physical video sweep used V4. The final kit passed offline tests.

[FIRMWARE-BUILD](FIRMWARE-BUILD.md) · [REBUILD-REPORT](tools/z50fw/REBUILD-REPORT.md)

## Experiments by build

| Build | Evidence |
|---|---|
| XM | [CAM] DSC_0071 · USB · 65.065 s · 1950 frames |
| XM Play 4 | [CAM] Five plays of DSC_0068, clean I and damaged P samples |
| XN | [CAM] Playback substitution missed the proxy |
| XP | [UNI] Standalone PLAYDBG for XM/XN, no BIN |
| XQ | [CAM] OG30 produced 1080p in 0075 and 0076 |
| XR | [CAM] OG30 from the menu, DSC_0078, 171 frames |
| XS | [UNI] Shorter wait, badge logic, original playback |
| XT | [STATIC] Playback crop removed 672 columns in the code |
| XU | [UNI] Full-width 3840×2160 playback window |
| XV | [UNI] Two-phase switching, early REC rejection. Six new SDR looks |
| XW | [UNI] 4096 TAG and 16×9 experiments |
| XX | [CAM] MODS layout, similar framing in 0105/0106 |
| XY | [UNI] Descriptor selection, MOD01 reduced to two profiles |
| XZ | [CAM] JPEG and MOV sweeps. [UNI] Final shared ZC3 tables, CAL VIDEO V5 |
| [YA](YA.md) | [UNI] Early Picture Control, cancel and retry when the ISP is ready |

New repository of the collection (added after 2026-12-07). The modified Nikon Z50 C2.60 firmware line
**WO → WS → WW → WY/WZ → XA…XZ → YA** turns the camera into a "flash once, extend with SD files" platform:
extra rows in stock menus, own tabs, NKA apps, Dendy games, 3D LUTs, tone curves, guides, themes and
Open Gate profiles. The goal is a Magic Lantern–style platform for the Z50.

> ⚠️ Modified firmware can cause freezes, lost recordings or boot failure. Keep backups of the original files and settings. [YA preparation and installation](YA.md).

## Confirmed on the camera (as of 2026-12-16)

| Feature | Status |
|---|---|
| Add-on loader `MODxx.Z50` from SD | `[CAM]` |
| Rows in stock menus (photo, movie, Setup, Picture Control, frame size/rate) | `[CAM]` partly |
| LUT selection via **i → Picture Control** in movie mode, kept after exit | `[CAM]` (WS) |
| Colour change **inside the recorded MOV** (Infrared Vibes, four 4K25 clips) | `[CAM]` (WS) |
| Own tabs/icons, tab scrolling | `[QEMU]`/`[UNI]` |
| LUT in JPEG | [CAM] XZ · 0129–0146 and 0151–0168 |
| Full 3D LUT in hardware recording (now: H32/D4P approximation through Nikon colour sectors) | `[HYP]` |
| INFRARED VIBES tints the wrong objects; LUT applies only after an ISP re-setup | `[CAM]` defect (WY) |
| OG30 from the menu | [CAM] XR · DSC_0078 · 171 frames |
| [LCD band on XM with 3840×2560](docs/33-Z50-PLAY-OG.md) | [CAM] Sampled during PLAY. XU restored a full-width window on the bench. A physical XZ recheck remains open. |

## Card file formats

`.Z50` add-on/menu page (MOD01 Video Profiles, MOD02 SD Picture Control, MOD03 Apps, MOD04 Games,
MOD05 Themes, MOD06 PLAY DEBUG in XL/XM, MOD07 LOG VIEW ASSIST, MOD08 My Tools, MOD09 Live Guides,
MOD10 My LUTs) · `.Z3D` 3D LUT 2³…65³ RGB16 · `.D4P` direct ISP approximation (since WW) · `.H32`
32-sector hardware approximation · `.NKC` tone curves · `.GDE` guides · `.NKA` apps · `.NES` Dendy
(only our own test ROM SCROLL.NES is shipped) · `.CFG`/`.LAB` settings.

The [MODS directory](builds/sd-menu-xz/kit/MODS) contains all bundled YA and XZ add-ons. The [builder](YA.md) packages them with the YA image and verifies the hashes.

## Builds

The earlier branch through XM is covered below. See the version list above and the [YA experiment](experiments/ya-isp/README.md) for newer builds.

Historical builds are in [builds/](builds). The [YA candidate](experiments/ya-isp/README.md) is stored separately. The image is built locally from your C2.60 package. Key points: **WS** — first
camera-confirmed LUT colour in MOV; **WW** — LUT colour path fix (CMAT is RGB Q10), never installed;
**WY** — camera shows wrong IR colouring; **XF** — not recommended (OG30 cancel and Play band confirmed by
the owner); **XL** — PLAY DEBUG app + USB monitor (bench/QEMU/Unicorn only); **XM** — DSC_0071 over USB [CAM]. XA–XC included IR2 and 3216×2160 classification experiments. The XD/XE ring hypothesis (40/48 to 55 slots) was not confirmed.

## Documents

[docs/](docs) holds the original Russian hand-off reports (02, 09, 17-SD-MOD, 20, 21, 25, 26-WY, 31).
The S1–S239 timeline and project roadmap belong to the wider github2 collection and are optional for YA.

## License

GNU GPL v3.0 or later. `EG1630*.BIN` images contain Nikon code and must be built locally from your own Nikon package.

## Guides and document catalogue (2026-12-16)

[GUIDE.md](GUIDE.md) — installing firmware, add-ons, LUTs; [FIRMWARE-BUILD.md](FIRMWARE-BUILD.md) — building firmware (z50fw.py); [USB-DEBUG.md](USB-DEBUG.md) — USB debugging and your own commands; [DOCS-INDEX.md](DOCS-INDEX.md) — all documents by topic.
