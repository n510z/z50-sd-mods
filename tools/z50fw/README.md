# z50fw — Nikon Z50 EG firmware builder

Python entry point with local patch data (`z50fw.py`, Python 3.10+, standard library only). From Nikon's official `Z_50_0260.bin` it recovers the key
by itself, extracts the stock EG module, rebuilds every published build (WE…XZ) byte-for-byte, makes your own build from a
verified recipe, packs the card ZIP, and prepares a tree in which the original `build_*.py` sources run.

## YA · standalone build

From the z50-sd-mods root run `BUILD-YA.cmd` with your official `Z_50_0260.bin` beside it. [English](../../YA.md) · [Русский](../../YA.ru.md). YA is a separate candidate. `latest` still builds XZ.

## XZ · 16.12.2026

From the github2 root with Python 3.12 and the official C2.60 package at the indicated path. Use a separate output folder.

```powershell
py -3.12 -B z50-sd-mods\tools\z50fw\z50fw.py latest --package ..\z50-work\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B z50-sd-mods\tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

[UNI] 38/38 images from patches. 34/34 source builders returned zero and matched. The card contains 99 files and an empty MODS/LOGS folder. [XZ tests](../../builds/sd-menu-xz/README.md) · [Русский](../../builds/sd-menu-xz/README.ru.md)

### Earlier XM baseline and rename example

- Guide: [../../FIRMWARE-BUILD.md](../../FIRMWARE-BUILD.md) · [по-русски](../../FIRMWARE-BUILD.ru.md)
- [`patches/chain.json`](patches/chain.json) — build tree, SHA-256 of every build, per-block hashes of the decrypted package (hashes only);
  `patches/*.z50p.json` — only our bytes (no Nikon code)
- [`recipes/`](recipes/) — example recipes; [`REBUILD-REPORT.md`](REBUILD-REPORT.md) — what was verified and how

## Full path / Полный путь

```powershell
# 0. Nikon Download Center -> Z 50 -> Firmware C 2.60 -> unpack Z_50_0260.bin  (скачать и распаковать с сайта Nikon)
cd z50-sd-mods\tools\z50fw

# 1. recipe template / шаблон рецепта своей версии
py z50fw.py new XN --base XM                     # -> recipes\my-XN.json, put edits into "edits"

# 2. ONE command / ОДНА команда: key -> stock -> XM -> your edits -> EG1630XN.BIN + XN-card.zip
py z50fw.py make recipes\my-XN.json --package D:\nikon\Z_50_0260.bin
```

Result in `recipes\out\`: `EG1630XN.BIN` (CRC16 fixed), `EG1630XN.json` (manifest of every edit), `XN.z50p.json` (patch XM → XN,
publishable), `XN-card.zip` (+ `.sha256.json`) — unpack into the card root, then MENU → SETUP → Firmware version.
The first run recovers the key and caches the stock EG in `.cache\` (~10 s); later runs take ~2 s.

Other commands:

```powershell
py z50fw.py build XM --package D:\nikon\Z_50_0260.bin -o out      # a released build, byte-identical
py z50fw.py build all -o all                                      # all 38 builds (stock from .cache)
py z50fw.py key --package D:\nikon\Z_50_0260.bin -o key.json      # save the key (nikon-fw-key-tool format), keep private
py z50fw.py info out\EG1630XM.BIN --string "XM 2160 30P"          # SHA, CRC, build name, string address
# info also prints the next append address (room up to 0x11E20000) and the PTP 0x94FD/94FE/94FF slots,
# see ../../USB-DEBUG.md section 5
py z50fw.py workspace --package D:\nikon\Z_50_0260.bin --gcc-bin <xpack-gcc>\bin -o D:\z50ws   # run original build_*.py
```

Check `py z50fw.py list` first. XN exists. The example assumes an unused YB name and a prepared YB image. New build in the chain (see [../../../AGENT-HANDOFF.md, §4](https://github.com/n510z/z50-open-gate/blob/main/collection/AGENT-HANDOFF.md#4-a-new-firmware-build-eg-xn-step-by-step)):

```powershell
py z50fw.py add YB EG1630YB.BIN --parent XM --note "..." --workspace open+lut/sd-menu-yb/out/EG1630YB.BIN --builder sd-menu-yb/build_yb.py
py z50fw.py verify --ws D:\z50ws        # all original builders, byte-identical check
```

Do not publish `.cache\`, `key.json` or the `EG1630*.BIN` you build: they contain or unlock Nikon code. Publish recipes and patches.

License: GPL-3.0-or-later (as the collection).
