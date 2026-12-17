# z50-sd-mods · guide: firmware, card add-ons, LUTs

[Русская версия](GUIDE.ru.md) · building your own firmware — [FIRMWARE-BUILD.md](FIRMWARE-BUILD.md) · USB debugging — [USB-DEBUG.md](USB-DEBUG.md) · all documents — [DOCS-INDEX.md](DOCS-INDEX.md)

## YA firmware · one repository

All build inputs except your official Nikon Z 50 C2.60 package are in `z50-sd-mods`. Use Windows with Python 3.12. Place `Z_50_0260.bin` next to [BUILD-YA.cmd](BUILD-YA.cmd) and double-click the script. [Step-by-step instructions](YA.md).

`out-YA/YA-card.zip` contains `EG1630YA.BIN`, 98 MODS files and an empty LOGS folder. Extract its contents to the root of a prepared SD card. Keep just one `EG1630*.BIN` there. The `latest` command is pinned to XZ.

**Experimental build.** YA retries LUT application on early Picture Control entry. [Unicorn tests](experiments/ya-isp/README.md).

> **The project author tested YA on a physical Nikon Z50.** This firmware is still experimental. An update can fail and leave the camera unable to start. If that happens, read the [Z50 SAPP recovery guide](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md) before attempting recovery. Recovery is not guaranteed.

**XZ · 16 December 2026**. Two Open Gate recording modes and 17 shared LUTs. [CAM] Earlier XZ JPEG and MOV series. [UNI] Final ZC3 tables and CAL VIDEO V5.

[Recording and PLAY](docs/33-Z50-PLAY-OG.md) · [JPEG and MOV measurements](docs/34-Z50-COLOR.md) · [Menu and CAL tests](docs/35-Z50-XZ.md)

> ⚠️ Experimental firmware. Installed only by the camera owner, at their own risk. Read section 6 before installing.

<!-- gallery-block -->
## At a glance

<img src="builds/sd-menu-wu/report/camera-1215/nav/sheet.png" width="380" alt="sheet.png"> <img src="builds/sd-menu-wv/report/camera-1215b/ab-sunset.png" width="380" alt="ab-sunset.png">

`[CAM]` SETUP menu with the add-on items (WU) · `[CAM]` SUNSET LUT: A/B and picker (WV).

All pictures with captions — [GALLERY.md](GALLERY.md).

## 1. Which build (as of 2026-12-16)

| Goal | Build | Why |
|---|---|---|
| LUT in recordings, SD menu, camera-tested | **WS** or **WV** | WS — first LUT colour inside the MOV `[CAM]`; WV — plus the RAM "cold cell" guard and 4096×2304 25p over USB (S238) `[CAM]` |
| Early Picture Control entry | **[YA](YA.md)** | [UNI] ISP retry and MENU cancel |
| Base release | **XZ** | [CAM] JPEG and MOV experiments. [UNI] ZC3 and CAL VIDEO V5 |
| Do not install | XF | the owner confirmed the OG30 cancel and the Play band |

Use [XZ downloads](https://github.com/n510z/z50-open-gate/blob/main/collection/releases/firmware/EG1630XZ/README.md) or the [rebuild instructions](README.md). `build WV --stock stock.bin` accepts an extracted EG module. `latest --package` accepts the official C2.60 package and produces the complete XZ card.

## 2. Installing firmware

For YA use the [YA guide](YA.md). The steps below cover XZ.

1. Copy the whole card to the PC. Battery charged (not below 30 %), USB disconnected, photo mode.
2. Extract `XZ-card.zip` into the root of a fresh camera-formatted card. Keep exactly one `EG1630*.BIN`. `XZ-update.zip` assumes a complete XY installation. If XZ is installed, use the MODS-only archive for updated add-ons. Back up custom menus and settings.

3. MENU → SETUP → Firmware version → update. Wait for it to finish; do not power off.
4. Rollback: the same, with the previous `.BIN` (keep it on the PC). Full return to stock — the official `Z_50_0260.bin` per Nikon's instructions.

## 3. Card add-ons (no reflash)

XZ uses MODS/MENU, MODS/LUTS and MODS/APPS. Earlier builds through XW used the root; the firmware re-reads them when a menu opens. Full format and API (Russian) — [builds/sd-menu-mod/API-RU.md](builds/sd-menu-mod/API-RU.md).

| File | What | How to make your own |
|---|---|---|
| `MOD01.Z50` … `MOD10.Z50` | a menu page/tab (≤1024 bytes ASCII) | text editor, see below |
| `*.Z3D` | 3D LUT 2³…65³ | `python pack_cube.py MYLOOK.cube MYLOOK.Z3D` ([../releases/luts-and-sd-addons/tools](https://github.com/n510z/z50-open-gate/tree/main/collection/releases/luts-and-sd-addons/tools)) |
| `*.D4P`, `*.H32` | hardware LUT approximations for recording (WW+ / WS) | `direct4.py`, `pack_hue.py`, `fit_sectors.py` there |
| `*.NKC` | tone curves (CINE, WARM, LOG10, LOG12) | included |
| `*.GDE` | grids and guides | text: `Z50GRID 1\|FFFFFF` + `x1,y1,x2,y2` lines in thousandths |
| `*.NKA` | apps (LEVEL, SNAKE, DENDY, PLAYDBG) | C + `sdk.py` ("Own program" in API-RU) |
| `*.NES` | games for DENDY.NKA (only our own test SCROLL.NES is included) | your own files |
| `*.CFG`, `OG30.LAB`, `DIRECT4.ON` | settings, created by the camera/you | do not copy someone else's |

### A menu in one file

XZ uses all ten menu slots. MOD08 is MY TOOLS. Back up the menu before replacing it. The following excerpt is from the shipped [MOD01](builds/sd-menu-xz/kit/MODS/MENU/MOD01.Z50). Keep the other lines, including the icon. Supported parameters depend on the firmware. The early API describes older modules.

```text
bind|FRAME|MODE
```

### Your own LUT

`pack_cube.py` creates a Z3D file. For XZ recording also prepare the matching D4P hardware approximation. Each released ZC pair in `MODS/LUTS` shares a base name and the D4P header identifies the Z3D by CRC. Preserve the shipped pairs for calibration tests. A new menu row or preview alone does not verify colour in JPEG or MOV. See [the paired files and test procedure](docs/35-Z50-XZ.md).

### Open Gate profiles (MOD01 VIDEO PROFILES)

```text
Z50MOD 1|V|VIDEO PROFILES
bind|FRAME|MODE
mode|OG25|OG 3840x2560 25p
mode|OG30|OG 3216x2160 30p
```

In movie mode open VIDEO PROFILES. Both 4096 rows are historical.

## 4. Checking without a camera

- Early MOD format: `python check_mods.py <card folder>` in `builds/sd-menu-mod` (the firmware's own parser runs in Unicorn).
- Emulator: [../releases/emulator-windows](https://github.com/n510z/z50-open-gate/blob/main/collection/releases/emulator-windows/README.md) — copy the card files into the SD image.

## 5. Known limits (2026-12-16)

The final ZC3 and V5 changes need a new physical recording. Long XZ takes, OG30 rows 1992/2159 and LCD stability remain open. [STATIC] The configured PLAY crop hides the lower 400 rows of 3840×2560 on the camera.

## 6. Safety

Do not flash below 30 % battery, do not interrupt the update, keep the previous `.BIN` and a card copy on the PC. If the camera
does not power on — [../z50-sapp/docs/rescue-guide.md](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md). NKA code runs with firmware rights:
run only trusted apps.
