# YA · early Picture Control entry tests

[Русский](README.ru.md) · [Candidate and usage](../../YA.md)

`[UNI]` XZ checked status but could remain in WAIT ISP4 when the source arrived late. [YA code](xz.c) retries the colour update in the picker loop and checks the current selection, source and four ISP groups. Invalid baseline tables are kept out of the cache. Pending changes cannot be saved until ready. [Hooks and build](build_xz.py) · [report](report/build.json).

| Test | Photo | Video | Bench result |
|---|---|---|---|
| XZ, source returned at tick 350 | [log](report/early-ab-xz-0.json) | [log](report/early-ab-xz-1.json) | WAIT ISP4 until cancellation at tick 380 |
| YA, same test | [log](report/early-ab-ya-0.json) | [log](report/early-ab-ya-1.json) | READY at tick 354, four 30 ms intervals later |
| Cancel, timeout and reopen | [log](report/early-0.json) | [log](report/early-1.json) | MENU at 12, timeout at 401, then ZC03 saved after reopening |
| Incomplete RGB tables | [log](report/early-rgb-0.json) | [log](report/early-rgb-1.json) | Register checksums changed after recovery |
| REC, mode change and reopen | [log](report/early-cancel-0.json) | [log](report/early-cancel-1.json) | Early OK left CFG unchanged |

[17 LUTs and OFF](report/picker.json) · [16 switching scenarios](report/two-switch.json) · [CAL PHOTO](report/photo.json) · [CAL VIDEO](report/video.json) · [drops](report/drops.json). The harness simulates RTOS services, LCD, ISP, sensor and recording events. Times of 10.50 and 10.62 s derive from simulated delays. Camera startup time and recorded colour were not measured here.

## Rebuild

Run from the z50-sd-mods root. The [patch](YA.json) applies to the verified XZ image. The script compares card assets byte for byte.

```powershell
py -3.12 -B experiments\ya-isp\build_ya.py --package .\Z_50_0260.bin -o C:\tmp\Z50-YA
```

The optional Unicorn lab needs the full github2 collection. For source tests prepare the local XZ-lab directory per the [XZ guide](../../builds/sd-menu-xz/README.md) through verify --ws. Keep kit in sd-menu-xz. In the separate ya-isp-test directory, the harness keeps its internal EG1630XZ.BIN filename and checks the complete YA SHA-256.

`py -3.12 -B experiments\ya-isp\run_lab.py C:\tmp\XZ-lab`
