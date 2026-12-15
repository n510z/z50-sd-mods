# XZ · source and test bench

[Русский](README.ru.md)

[Field guide](../../docs/35-Z50-XZ.md) · [Colour evidence](../../docs/34-Z50-COLOR.md) · [Recording profiles](../../docs/33-Z50-PLAY-OG.md)

From the github2 root with Python 3.12 and the official C2.60 package at the indicated path. Use a separate output folder.

```powershell
py -3.12 -B z50-sd-mods\tools\z50fw\z50fw.py latest --package ..\z50-work\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B z50-sd-mods\tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

## Reproduce the fit and bench [UNI]

Run in a fresh local workspace. The scripts regenerate outputs there. Python packages and GCC are specified in the [build guide](../../FIRMWARE-BUILD.md). The kit is the frozen card preset. The fit regenerates cal3/card separately. Compare its 39 SHA-256 hashes with [the measured card manifest](cal3/installed-picker.json). No card is used by these tests. Test JPEG names, hardware timing and sensor events are simulated. The earlier QEMU logs cover menu mounting only.

```powershell
py -3.12 -B z50-sd-mods\tools\z50fw\z50fw.py workspace --package ..\z50-work\Z_50_0260.bin --gcc-bin ..\firewere\.toolchain\xpack-arm-none-eabi-gcc-15.2.1-1.1\bin -o C:\tmp\XZ-lab
py -3.12 -B z50-sd-mods\tools\z50fw\z50fw.py verify --ws C:\tmp\XZ-lab
Set-Location C:\tmp\XZ-lab\open+lut\sd-menu-xz
py -3.12 -B cal_fit.py
py -3.12 -B cal2_fit.py
py -3.12 -B cal2/build.py
py -3.12 -B cal3_fit.py
py -3.12 -B cal3/build.py
py -3.12 -B test_og_screen.py
py -3.12 -B test_switch_w.py
py -3.12 -B test_final_picker.py
py -3.12 -B test_final_app.py
py -3.12 -B test_final_run.py photo
py -3.12 -B test_final_run.py video
py -3.12 -B test_final_run.py video --drop
```
