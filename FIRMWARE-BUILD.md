# Building Nikon Z50 firmware (EG1630xx.BIN) — guide

[Русская версия](FIRMWARE-BUILD.ru.md) · tool: [tools/z50fw/z50fw.py](tools/z50fw/z50fw.py) · document catalogue: [DOCS-INDEX.md](DOCS-INDEX.md)

## YA firmware · one repository

All build inputs except your official Nikon Z 50 C2.60 package are in `z50-sd-mods`. Use Windows with Python 3.12. Place `Z_50_0260.bin` next to [BUILD-YA.cmd](BUILD-YA.cmd) and double-click the script. [Step-by-step instructions](YA.md).

`out-YA/YA-card.zip` contains `EG1630YA.BIN`, 98 MODS files and an empty LOGS folder. Extract its contents to the root of a prepared SD card. Keep just one `EG1630*.BIN` there. The `latest` command is pinned to XZ.

**Experimental build.** YA retries LUT application on early Picture Control entry. [Unicorn tests](experiments/ya-isp/README.md).

> **The project author tested YA on a physical Nikon Z50.** This firmware is still experimental. An update can fail and leave the camera unable to start. If that happens, read the [Z50 SAPP recovery guide](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md) before attempting recovery. Recovery is not guaranteed.

## XZ · base build

Open PowerShell in the z50-sd-mods root. Place your own Nikon C2.60 package here. Use Python 3.12 and a new output folder.

```powershell
py -3.12 -B tools\z50fw\z50fw.py latest --package .\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

38 patch builds and 34 source builders matched their images byte for byte. The older XN recipe below is a rename demonstration. It differs from the real XN. Use `latest` for XZ and `BUILD-YA.cmd` for YA. [XZ](builds/sd-menu-xz/README.md)

> ⚠️ Every `EG1630*.BIN` changes the camera's executable code. Hangs, reboots, a lost take and, in the worst case, a camera
> that does not power on are possible ([z50-sapp/docs/rescue-guide.md](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md)). A new build made
> with this guide is untested on a camera until you test it. Only the camera owner installs firmware.

## Quick path: your own firmware in one command

All you need is Python 3.10+ and Nikon's official file. The key, the stock module and the base build are produced automatically.

1. Download from Nikon (Download Center → Z 50 → Firmware → **C 2.60**) and unpack `Z_50_0260.bin`
   (SHA-256 `69745c9e…1542e49`; the script refuses any other file).
2. Create a recipe for your version (a template with hints and an example):
   ```powershell
   cd z50-sd-mods\tools\z50fw
   py z50fw.py new XN --base XM            # -> recipes\my-XN.json
   ```
3. Put your edits into `"edits"` (section 4; a rename example is already in `"_example_edits"`).
4. One command — firmware and card archive:
   ```powershell
   py z50fw.py make recipes\my-XN.json --package D:\nikon\Z_50_0260.bin
   ```
   What happens: SHA-256 check of the Nikon file → **automatic key recovery** from the file itself (~10 s) → decryption,
   CRC check of every module → stock EG (SHA-256 `57e834fa…`, cached in `.cache`, not needed again) → base build XM from
   patches → your edits with old-byte checks → CRC16 → `recipes\out\EG1630XN.BIN`, manifest, patch and **`XN-card.zip`**
   (your BIN + all add-ons of the published XM card).
5. Keep this demonstration in a separate folder. The released XN has a different image.

Released versions without edits: `py z50fw.py build XM --package D:\nikon\Z_50_0260.bin` (or `build all`).
Save the key separately (nikon-fw-key-tool format): `py z50fw.py key --package D:\nikon\Z_50_0260.bin -o key.json`.

The [rebuild report](tools/z50fw/REBUILD-REPORT.md) distinguishes the older 27-build XM baseline from the 38-image XZ chain. For the complete XZ kit use `latest` above. The XM rename exercise is for offline testing only.

## 0. Three levels of change

| Level | What you change | Reflash needed | Tool |
|---|---|---|---|
| **1. Card files** | `MODxx.Z50` menus, `.Z3D` 3D LUTs, `.NKC` curves, `.GDE` guides, `.NKA` apps, Open Gate profiles and bitrate | no, for supported features | text editor, `pack_cube.py` — see [GUIDE.md](GUIDE.md) |
| **2. Recipe** | point edits of a released build: text, numbers, words, short Thumb code, data appended at the end | yes | `z50fw.py recipe` (section 4) |
| **3. Sources** | new C/assembly hooks and features | yes | the original `build_*.py` inside a `z50fw.py workspace` tree (section 5) |

Use only features supported by the target image. XZ ships with OG25 and OG30. Both 4096 rows are absent.

## 1. Image layout

- `EG1630xx.BIN` is the main EG module of firmware C2.60 (stock: `eg1630_026000.bi`, 31,404,090 bytes) with our changes.
- Firmware address = file offset + `0x10020000`. Documents and `build_*.py` use firmware addresses.
- The last 2 bytes are a big-endian CRC-16/XMODEM of everything before them: `binascii.crc_hqx(body, 0)`. For a valid image
  `crc_hqx(whole_file, 0) == 0`. The bare module carries no other signature.
- New code and data are appended **at the end** of the image (after stock code, before the CRC); branches into it are
  placed in stock code. That is why WP…XM are 46–53 KB longer than stock.
- You choose the `xx` letters (WO, WS, XM…); the camera does not check the name, but the card must hold exactly one `EG1630*.BIN`.
- Installation: file in the card root → **MENU → SETUP → Firmware version** (the "bare module from the menu" path is proven on
  the camera, re-flashing 2.60 → 2.60 works — [z50-sapp/docs/fw-signing-service.md, §3](https://github.com/n510z/z50-sapp/blob/main/docs/fw-signing-service.md#3-table-of-z50-flashing-methods)).

## 2. Requirements

| For | What |
|---|---|
| all [`z50fw.py`](tools/z50fw/z50fw.py) commands | Python 3.10+ (standard library only) |
| stock EG from the Nikon package | official `Z_50_0260.bin` (SHA-256 `69745c9e…1542e49`); the key is recovered automatically, no third-party tools |
| `asm` edits in recipes | `pip install keystone-engine` |
| level 3 (sources) | Windows x64, Python 3.12 (`py -3.12`), `pip install keystone-engine capstone unicorn pyelftools numpy pillow`, xPack **arm-none-eabi-gcc 15.2.1-1.1** (`bin` folder) |
| emulator check | [../releases/emulator-windows](https://github.com/n510z/z50-open-gate/blob/main/collection/releases/emulator-windows/README.md) |

## 3. Step 1 — stock EG and any published build

Nikon's stock firmware is not in the collection; extract it from the official file:

```powershell
cd z50-sd-mods\tools\z50fw
py z50fw.py extract --package D:\nikon\Z_50_0260.bin -o D:\z50\stock.bin
```

Expected: `eg1630_026000.bi`, 31,404,090 bytes, SHA-256 `57e834fa…` (checked automatically; the full hash is in
[patches/chain.json](tools/z50fw/patches/chain.json)). The key is recovered from the file itself: the mask shape from sectors with
constant content, the row and block constants by voting over all sectors; the few blocks filled with non-zero values are settled
by per-block hashes in `chain.json` (hashes only, no content). The result is checked by every module CRC and the SHA-256.
Everywhere `--stock` is accepted you may write `--package D:\nikon\Z_50_0260.bin` instead — stock is extracted and cached in `.cache`.

Each of the 38 published builds is rebuilt from stock by a patch chain, **byte for byte**:

```powershell
py z50fw.py build XM --stock D:\z50\stock.bin -o D:\z50\out      # one build -> out\EG1630XM.BIN
py z50fw.py build all --stock D:\z50\stock.bin -o D:\z50\all     # all builds WE…XZ
py z50fw.py info D:\z50\out\EG1630XM.BIN                          # size, CRC16, SHA-256, build name
```

Build tree (each build is a patch to its parent, `tools/z50fw/patches/<name>.z50p.json`):

```
stock C2.60 ─┬─ WE (S144, base of the first SD-menu prototypes)
             ├─ WI (USB line, emulator base)
             └─ WO (USB remote, touch) ─┬─ WP, WQ, WR, WS*, WT, WV, WW
                                        └─ WU ── WX ─┬─ WY
                                                     └─ WZ ── XA ── XB ─┬─ XC
                                                                        └─ XD ─┬─ XE
                                                                               └─ XF ─┬─ XG, XH, XH-R2
                                                                                      └─ XJ ── XK, XL, XM
XM → XN → XQ → XR → XS → XT → XU → XV → XW → XX → XY → XZ
```
`*` WS is the first build where the LUT changes colour inside the recorded MOV `[CAM]`. Status of each build — [README.md](README.md).
WX's parent was chosen as the closest image (the WX builder was not kept; the image arrived ready-made).

Patches carry **only our bytes** (new values of changed places), ~700 KB for all builds. They can be published instead of
ready `.BIN` files containing Nikon code: a camera owner builds the image from their own official firmware.

## 4. Step 2 — your own build from a recipe (level 2)

A recipe is JSON with a list of verified edits. Example: [recipes/example-XN-rename.json](tools/z50fw/recipes/example-XN-rename.json).

```json
{
  "name": "XN",
  "base": "XM",
  "base_sha256": "9da748669619739b16141a605440eafe347a97f2c7fe10807ffc58f145cb6373",
  "description": "XM with the OG30 indicator renamed to XN",
  "edits": [
    { "addr": "0x11e1fb9c", "old_ascii": "XM 2160 30P", "ascii": "XN 2160 30P", "note": "OG30 indicator text" }
  ]
}
```

```powershell
py z50fw.py recipe recipes\example-XN-rename.json --package D:\nikon\Z_50_0260.bin -o D:\z50\xn
py z50fw.py make   recipes\example-XN-rename.json --package D:\nikon\Z_50_0260.bin -o D:\z50\xn   # same + XN-card.zip
```

Output: `EG1630XN.BIN` (CRC16 recomputed), `EG1630XN.json` (manifest: address, old and new bytes of every edit, hashes),
`XN.z50p.json` (XM → XN patch for publishing).

| Edit field | Meaning |
|---|---|
| `addr` | firmware address (`0x1…`) |
| `old` / `old_ascii` | **required**: bytes that must be there now. A mismatch stops the build (protects against a wrong base or address) |
| `hex` / `ascii` (+`pad`) / `u32` / `u16` / `asm` / `file` | new bytes: hex string, text, little-endian words (one or a list), Thumb-2 instructions (needs keystone), file contents |
| `append: true` | append data/code at the image end (the address is printed); the branch to it is a separate `asm` edit |
| `note` | comment, kept in the manifest |

Rules: new length = old length; `base` is a build name (then `--stock` is needed) or a path to a `.BIN`; `name` is two
letters/digits. After building, the tool checks that putting the old bytes back gives the base again. An example with every
edit type — [recipes/example-XN-asm.json](tools/z50fw/recipes/example-XN-asm.json).

### What to change and where to find addresses

| Task | Where to look |
|---|---|
| which places each build already changed (address, before/after, purpose) | `EG1630xx.json` manifests in [../releases/firmware/](https://github.com/n510z/z50-open-gate/tree/main/collection/releases/firmware) and `builds/sd-menu-*/out/*.json`; the edits themselves — `put()`/`patch()`/`jump()` in `builds/sd-menu-*/build*.py` |
| find a string and its address | `py z50fw.py info IMG.BIN --string "XM 2160 30P"` |
| stock functions, tables, calls | [../z50-ghidra](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/README.md), atlas [`../z50-qemu-emulator/workspace-2026-12-16/docs/firmware-atlas/INDEX.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/firmware-atlas/INDEX.md), [../z50-firmware-re](https://github.com/n510z/z50-firmware-re/blob/main/README.md) |
| sensor modes, encoder, bitrate, buffers | [../z50-open-gate/DOCS-INDEX.md](https://github.com/n510z/z50-open-gate/blob/main/DOCS-INDEX.md), [../z50-firmware-re/DOCS-INDEX.md](https://github.com/n510z/z50-firmware-re/blob/main/DOCS-INDEX.md) (12-MEMORY-POOLS, 09-ENCODER) |
| what is dangerous to touch | [../z50-sapp/docs/forbidden-operations.md](https://github.com/n510z/z50-sapp/blob/main/docs/forbidden-operations.md) |

Use the [XZ menu](builds/sd-menu-xz/kit/MODS/MENU/MOD01.Z50) as the reference for its two recording profiles. Bitrate syntax varied by build.

## 5. Step 3 — building from sources (level 3)

Each version's sources are in `builds/sd-menu-<x>/` (C code `*.c`, `*.inc`, builder `build*.py`, tests `test_*.py`). The
builders expect the workspace layout (`open+lut/…`, [`emulator/tools/build_nka.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/build_nka.py), `mv10/apps/…`, parent image in `out/`).
`z50fw.py workspace` recreates that layout from github2 and places every parent image, built from stock:

```powershell
py z50fw.py workspace --stock D:\z50\stock.bin --gcc-bin D:\tools\xpack-arm-none-eabi-gcc-15.2.1-1.1\bin -o D:\z50ws
cd "D:\z50ws\open+lut\sd-menu-xm"
py -3.12 -B build_xm.py            # -> out\EG1630XM.BIN, same SHA-256 9da74866… as the release
py -3.12 -B bundle_xm.py           # (optional) XM-update.zip and XM-card.zip; needs report/*.json
```

Checked on 2026-12-16: `build_xm.py` in such a tree produces an image **byte-identical** to the released XM. The result of
running every builder — [tools/z50fw/REBUILD-REPORT.md](tools/z50fw/REBUILD-REPORT.md).

### Working on a new build

Use a separate workspace. Pick an unused name after checking `py z50fw.py list`. XM and XN already exist. Keep the parent SHA-256 check, expected original bytes and CRC verification. Run the tests for the modified hooks and use matching add-ons. The example in section 4 changes a label only.

## 6. Checks before the camera

1. `py z50fw.py info EG1630XN.BIN` — CRC16 OK, expected size.
2. Emulator: `.\run-live-camera.ps1 -Firmware D:\z50\xn\EG1630XN.BIN` ([../releases/emulator-windows](https://github.com/n510z/z50-open-gate/blob/main/collection/releases/emulator-windows/README.md)) —
   boot to the screen, MENU, i, a short MOV. The emulator does not prove camera behaviour, but catches most boot errors.
3. Build tests (`test_*.py`) for level-3 changes.
4. Keep on the PC: the camera's current `EG1630*.BIN` (for rollback) and all card files.

## 7. Installation and rollback

1. Battery fully charged (do not start below 30 %), USB disconnected, photo mode.
2. Exactly **one** `EG1630*.BIN` in the card root (remove the old one from the card, keep it on the PC) plus this version's add-on files.
3. MENU → SETUP → Firmware version → update. Do not power off or open covers until it finishes.
4. Rollback — the same way with the previous `.BIN` (e.g. WV or WO built by `z50fw.py build`). Full return to stock — the
   regular update with the official `Z_50_0260.bin` following Nikon's instructions.
5. If the camera does not power on — [z50-sapp/docs/rescue-guide.md](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md), [faq.md](https://github.com/n510z/z50-sapp/blob/main/docs/faq.md).

## 8. `z50fw.py` command reference

| Command | Does |
|---|---|
| `make RECIPE.json --package [-o] [--addons] [--no-addons]` | **one command**: package → key → stock → base → recipe → `EG1630xx.BIN` + `xx-card.zip` |
| `latest --package FILE -o OUT` | XZ · EG1630XZ.BIN + XZ-card.zip + SHA-256 |
| `new NAME [--base XM] [-o]` | recipe template for your version |
| `extract --package [--key] -o` | official package → stock EG (automatic key), SHA-256 checked |
| `key --package -o key.json` | save the recovered key (nikon-fw-key-tool format); do not publish it |
| `info IMG… [--string TEXT]` | size, CRC16, SHA-256, known build name, string address |
| `build NAME\|all --package\|--stock -o` | published build from stock via [`patches/chain.json`](tools/z50fw/patches/chain.json) |
| `recipe RECIPE.json [--package\|--stock] [-o]` | new build from a base and a recipe; manifest and patch alongside |
| `diff BASE TARGET -o P.z50p.json` | patch from two images (new bytes only) |
| `apply BASE P.z50p.json -o OUT` | apply a patch, checking base and result hashes |
| `add NAME IMG [--parent auto] --note --workspace --builder` | register a new build in [`chain.json`](tools/z50fw/patches/chain.json) (patch from its parent, verified from stock) |
| `verify --ws DIR [--only NAME…]` | run the original builders in a `workspace` tree and compare with [`chain.json`](tools/z50fw/patches/chain.json) |
| `fixcrc IMG [-o]` | recompute CRC16 after a manual edit |
| `card FW.BIN --addons DIR\|ZIP … [--file F] -o DIR\|ZIP` | card: one `EG1630*.BIN` + add-ons (no foreign BINs, no user CFG) |
| `workspace --package\|--stock --gcc-bin -o` | tree for running the original `build_*.py` |
