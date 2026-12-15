# Rebuild report · 2026-12-16

Every original builder of the SD add-on line was run from the github2 sources inside a tree made by
`z50fw.py workspace --stock <stock EG> --gcc-bin <xPack arm-none-eabi-gcc 15.2.1-1.1\bin>`.
The output image was **deleted before each run**; the parent came from the previous step. Python 3.12.10, Windows 11.

## XZ · 16.12.2026

From the github2 root with Python 3.12 and the official C2.60 package at the indicated path. Use a separate output folder.

```powershell
py -3.12 -B z50-sd-mods\tools\z50fw\z50fw.py latest --package ..\z50-work\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B z50-sd-mods\tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

[UNI] 38/38 images from patches. 34/34 source builders returned zero and matched. The card contains 99 files and an empty MODS/LOGS folder. [XZ tests](../../builds/sd-menu-xz/README.md) · [Русский](../../builds/sd-menu-xz/README.ru.md)

[Rebuild hashes](XZ-checks.json) · [Source run](XZ-builders.txt)

### Earlier XM baseline and rename example

| Build | Builder | Exit | Output SHA-256 = released |
|---|---|---|---|
| WP | [`builds/sd-menu-wo/build.py`](../../builds/sd-menu-wo/build.py) | 0 | ✅ |
| WQ | [`builds/sd-menu-wq/build.py`](../../builds/sd-menu-wq/build.py) | 0 | ✅ |
| WR | [`builds/sd-menu-wr/build.py`](../../builds/sd-menu-wr/build.py) | 0 | ✅ |
| WS | [`builds/sd-menu-ws/build.py`](../../builds/sd-menu-ws/build.py) | 0 | ✅ |
| WT | [`builds/sd-menu-wt/build.py`](../../builds/sd-menu-wt/build.py) | 0 | ✅ |
| WU | [`builds/sd-menu-wu/build.py`](../../builds/sd-menu-wu/build.py) | 0 | ✅ |
| WV | [`builds/sd-menu-wv/build.py`](../../builds/sd-menu-wv/build.py) | 0 | ✅ |
| WW | [`builds/sd-menu-ww/build.py`](../../builds/sd-menu-ww/build.py) | 0 | ✅ |
| WY | [`builds/sd-menu-wy/build.py`](../../builds/sd-menu-wy/build.py) | 0 | ✅ |
| WZ | [`builds/sd-menu-wz/build.py`](../../builds/sd-menu-wz/build.py) | 0 | ✅ |
| XA | [`builds/sd-menu-xa/build_xa.py`](../../builds/sd-menu-xa/build_xa.py) | 0 | ✅ |
| XB | [`builds/sd-menu-xb/build_xb.py`](../../builds/sd-menu-xb/build_xb.py) | 0 | ✅ |
| XC | [`builds/sd-menu-xc/build_xc.py`](../../builds/sd-menu-xc/build_xc.py) | 0 | ✅ |
| XD | [`builds/sd-menu-xd/build_xd.py`](../../builds/sd-menu-xd/build_xd.py) | 0 | ✅ |
| XE | [`builds/sd-menu-xe/build_xe.py`](../../builds/sd-menu-xe/build_xe.py) | 0 | ✅ |
| XF | [`builds/sd-menu-xf/build_xf.py`](../../builds/sd-menu-xf/build_xf.py) | 0 | ✅ |
| XG | [`builds/sd-menu-xg/build_xg.py`](../../builds/sd-menu-xg/build_xg.py) | 0 | ✅ |
| XH | [`builds/sd-menu-xh/build_xh.py`](../../builds/sd-menu-xh/build_xh.py) | 0 | ✅ |
| XH-R2 | [`builds/sd-menu-xh-r2/build_xh.py`](../../builds/sd-menu-xh-r2/build_xh.py) | 0 | ✅ |
| XJ | [`builds/sd-menu-xj/build_xj.py`](../../builds/sd-menu-xj/build_xj.py) | 0 | ✅ |
| XK | [`builds/sd-menu-xk/build_xk.py`](../../builds/sd-menu-xk/build_xk.py) | 0 | ✅ |
| XL | [`builds/sd-menu-xl/build_xl.py`](../../builds/sd-menu-xl/build_xl.py) | 0 | ✅ |
| XM | [`builds/sd-menu-xm/build_xm.py`](../../builds/sd-menu-xm/build_xm.py) | 0 | ✅ |

**23 / 23 byte-identical.** Not covered by this run:

- **WE, WI, WO** — produced by older lines (`emulator/tools/build_open_gate_s1xx.py`, `mv10/apps/fwpatch/build_*.py`); they
  are reproduced from stock only by the patches `WE/WI/WO.z50p.json`.
- **WX** — the image arrived ready-made (`sd-menu-wy/wx`); no builder exists; reproduced by `WX.z50p.json`.
- Inputs the workspace needs besides `builds/`: `z50-open-gate/tools/s172…s174-tools` (XF+), `builds/sd-menu-mod/out/Z50-MOD-card.zip`
  (card files only, no firmware; WP…WW), `z50-qemu-emulator/workspace-2026-12-16/tools` (build_nka.py), `z50-firmware-re/mv10-workspace/apps`,
  `z50-firmware-reconstruction/include` and `src`.
- The tests next to each builder (`test_*.py`) and packaging (`bundle_*.py`, `package.py`) were not part of this run.

## Second full check (2026-12-16, from scratch)

Starting point: only the official `Z_50_0260.bin` (SHA-256 `69745c9e…1542e49`) and github2. No cached stock, no key file.

| Check | Result |
|---|---|
| automatic key recovery (`z50fw.py key`) + decryption | all 3 module CRCs and the package CRC valid; EG SHA-256 `57e834fa…` = stock C2.60 |
| independent decryptor (WonderLantern nikon-fw-key-tool `decrypt_firmware.py`) with the recovered key | same stock EG SHA-256 |
| `build all` (27 builds by patches) vs every `EG1630*.BIN` on disk: [`releases/firmware`](https://github.com/n510z/z50-open-gate/tree/main/collection/releases/firmware), `open+lut/sd-menu-*/out`, `mv10/apps/out/usbw`, `emulator/output/open-gate-s144`, [`sd-menu-wy/wx`](../../builds/sd-menu-wy/wx/) | **37 / 37 identical** |
| the same vs every `EG1630*.BIN` inside release and update ZIPs (`*-card.zip`, `*-update.zip`, `*-to-*.zip`) | **49 / 49 identical** |
| new `workspace` tree, all 23 original builders rerun (outputs deleted first) | **23 / 23 identical** |
| `make` with the test recipe XN (XM + renamed OG30 indicator) | `EG1630XN.BIN` SHA-256 `25c120c8…`, CRC16 OK; differs from XM only at `0x11e1fb9d` and the 2 CRC bytes; `apply XM + XN.z50p.json` gives the same file |
| `XN-card.zip` from `make` vs published `XM-card.zip` | 47 files each; 46 identical, only `EG1630XN.BIN` / `EG1630XM.BIN` differ |
| XM card packed by `z50fw.py card` from the build folders ([`sd-menu-wz/kit`](../../builds/sd-menu-wz/kit/), [`sd-menu-xa/ir2`](../../builds/sd-menu-xa/ir2/), [`sd-menu-xm/out`](../../builds/sd-menu-xm/out/)) vs `XM-card.zip` | **47 / 47 identical** |

Time on the test PC: key + stock ~6 s, `make` from scratch 8.6 s, `build all` ~2 s with the stock cached.
The rename example XN above is unrelated to the later registered XN firmware.
