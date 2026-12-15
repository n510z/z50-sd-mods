# Nikon Z 50 · YA firmware and complete SD add-ons

[Русский](README.ru.md)

**Output** — `out-YA\YA-card.zip` containing one `EG1630YA.BIN`, 98 files in `MODS` and an empty `MODS/LOGS` directory. Includes ten menus, two Open Gate modes (3840×2560 25p and 3216×2160 30p), 17 shared photo/video LUTs, OFF, CAL apps, guides and tools. LUTs start off on a clean card. Linux, third-party games and personal settings are separate.

**YA is experimental firmware for Nikon Z 50 C2.60.** Tested in Unicorn. Physical camera validation is pending. Modified firmware can prevent the camera from booting.

## One repository

1. Download the complete `z50-sd-mods` repository or extract the compact `Z50-YA-builder.zip` on your PC. Either option works by itself. This build has no dependency on github2 or other repositories.
2. Install Python 3.12 with the Windows `py` launcher. Place your own official Nikon Z 50 C2.60 package `Z_50_0260.bin` next to `BUILD-YA.cmd`. Stock firmware is excluded from the sources.
3. Double-click `BUILD-YA.cmd` or run the following PowerShell command from the directory containing that file. Choose a new output directory if rebuilding.

```powershell
py -3.12 -B experiments\ya-isp\build_ya.py --package .\Z_50_0260.bin -o .\out-YA
```

Wait for `PASS YA candidate`. The intermediate XZ check is expected because YA builds on XZ. The separate `z50fw.py latest` command still produces XZ.

## Copy to the card

If you already have the finished `YA-card.zip`, start here. The builder never accesses your SD card.

1. Back up the card, including custom menus, CFG and existing firmware. Prepare a separate clean SD card formatted by the camera. Disconnect the camera from USB.
2. Extract the **contents** of `YA-card.zip` to the SD root. Verify `EG1630YA.BIN` in the root and `MODS/MENU/MOD01.Z50` under it. Keep exactly one `EG1630*.BIN`. Leave the builder, Nikon package and ZIP on the PC.
3. If you already have the full XZ kit with ZC3 and CAL VIDEO V5, the MODS files match YA. Preserve your settings and replace only the previous BIN. The Picture Control fix requires installing YA through the camera firmware version menu with a fully charged battery. Do not interrupt the update.
4. Open **i → Picture Control** and select a LUT. Press OK after `YA ISP READY`. During `YA LOADING ISP` use MENU to cancel. If it times out, reopen the picker. The `XZ 2160 30P` label is retained for CAL compatibility.

EG1630YA.BIN SHA-256

`9f2e6e8975db9da71ddf1c17e400897c24821709c1e769c7a0ee1841126ba139`
