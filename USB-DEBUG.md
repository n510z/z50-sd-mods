# z50-sd-mods · USB debugging through our firmware: how to work with it and how to add your own command

[Русская версия](USB-DEBUG.ru.md) · building your own firmware — [FIRMWARE-BUILD.md](FIRMWARE-BUILD.md) · channel reference — [../z50-firmware-re/docs/usb-debugging.md](https://github.com/n510z/z50-firmware-re/blob/main/docs/usb-debugging.md)

[CAM] XM USB take and PLAY 4, followed by XV state checks. [Recording and PLAY](docs/33-Z50-PLAY-OG.md) · [JPEG and MOV measurements](docs/34-Z50-COLOR.md) · [Menu and CAL tests](docs/35-Z50-XZ.md)

> ⚠️ The debug commands work in the memory of a live camera. Reads are safe, while a RAM write or a function call can hang
> the camera until the battery is pulled. Our commands never touch NVRAM or the photo path. Battery at least 40 %, short
> sessions, a log on the PC.

## 1. How it works

```
PC (Python, Windows WPD)  ──USB, PTP──►  camera: operation table 0x11387fe0
  WpdCamera.send/read/write              ├─ 0x94FD  no data            slots +0x10 begin, +0x14 data
                                         ├─ 0x94FE  data to camera     slots +0x0C receive, +0x10, +0x14
                                         └─ 0x94FF  data to PC         slots +0x10, +0x14
                                               │
                         our code after the image end (≥ 0x11E1xxxx) looks at param1/param3:
                         "mine" → answers itself; "not mine" → the previous handler (stock or the previous build's)
```

- The stock Z50 has a Nikon service channel of three PTP operations: `0x94FD`, `0x94FE`, `0x94FF` `[STATIC]`, verified
  on the camera `[CAM]`. Each table record takes 0x1C bytes. Its slots hold handler addresses (Thumb, bit 0 = 1).
- Our firmware appends its code after the image end and changes one to four slot words. The new handler sees the request
  first. It recognises its own requests by the sub-command code (param1) and a 32-bit tag (param3). It passes every other
  request to the address that was in the slot before. So stock USB functions (Live View, recording, files) keep working.
- Every service request carries **exactly 5 parameters**. The request container in camera memory:
  `req[0]` — length (32), `req[1]` — type and operation code, `req[2]` — transaction id, `req[3..7]` — param1…param5.
- The reply is sent by `0x1041998A(req, 0x2001, 5, params, 0)`. The outer response code is always `0x2001`. The command
  result is in param[0]: `0x2001` — done, `0xA001` — not movie mode or the monitor is off, `0x201D` — bad parameter,
  `0x2019` — busy or the data is changing.
- The PC goes through the stock Windows MTP driver (WPD), no driver of our own. Client:
  [z50_ptp.py](https://github.com/n510z/z50-firmware-re/blob/main/tools/usb/z50_ptp.py) (`WpdCamera`: `send` — no data, `read` — data from the camera,
  `write` — data to the camera).

## 2. What each build can do

Slots were read from the published BINs with `z50fw.py info` `[STATIC]`. The "Status" column says what is confirmed.

| Build | 0x94FD | 0x94FE | 0x94FF | Sub-commands | Status |
|---|---|---|---|---|---|
| WZ | stock | stock | stock | no debugging, stock USB only | — |
| WI (`releases/firmware/base-WO-WI-for-emulator`) | ours | ours (3 slots) | ours | `FEE7` who am I (`UWS2`), `FEE1` probe, `FEE2` 4 words, `FEE0` RAM block ≤ 0x8000, `FEE3` RAM write, `FEE4` function call | USBW line: FEE7, FEE4 and reads worked on the camera (S146) `[CAM]`, the FEE3 receive was fixed in S148 |
| WO, WW | ours | ours | ours | as WI, plus USB remote and touch (S153) | slot shape as in WI `[STATIC]` |
| XA…XJ | ours | stock | stock | `FEED` — read-only page monitor, tag `0x3141585A` | XA: pages 0–7 (LUT); checked in Unicorn and QEMU |
| XL, XM | ours | stock | ours | `FEED` pages 0–14, `FEEB` — player and screen frames (0x4500 bytes, magic `0x314B5850`) with USB MONITOR on | XL on the camera: pages were read `[CAM]`; XM [CAM] DSC_0071 via USB |

The WZ→XM line has **no** `FEE0`–`FEE4` and `FEE7`: XA puts its `FEED` over the stock handler.
For arbitrary RAM reads and writes you need a USBW-line build (WI/WO/WW) or your own command (section 5).

## 3. Preparation

1. A Windows PC, Python 3.12, `comtypes`: `py -3.12 -m pip install comtypes` (plus `numpy pillow` for frame analysis).
2. On the camera: Setup menu → USB → **MTP/PTP**. The camera must be **on**. A switched-off camera on the cable reports a
   reduced list of 11 operations: `0x94FD`–`0x94FF` are not in it, and Live View answers `0x200F`.
3. Close NX Studio and Webcam Utility: they hold the camera.
4. Movie mode. Almost all our commands answer `0xA001` in photo mode: that is the guard, not an error.

## 4. Working with it

### 4.1 Find out who is on the other end

```powershell
py -3.12 z50-firmware-re\tools\usb\z50_probe.py info
```

Model, version (`V2.60`) and the operation list. The list must contain `94FD`, `94FE`, `94FF`.

Then, by build:

- WI/WO/WW: `py -3.12 z50-firmware-re\tools\usb\z50_debug.py identify` (FEE1).
- XA…XM: page 0 of `FEED` returns `[0x2001, 0x3141585A, 1, mode]`, where mode 1 means movie:

```python
import sys; sys.path.insert(0, r'z50-firmware-re\tools\usb')
from z50_ptp import WpdCamera
TAG = 0x3141585A
with WpdCamera() as cam:
    code, p = cam.send(0x94FD, (0xFEED, 0, TAG, 0, 0))      # always 5 parameters
    print(hex(code), [hex(x) for x in p])                   # 0x2001 ['0x2001', '0x3141585a', '0x1', '0x1']
```

### 4.2 Ready clients

| Task | Command | Build |
|---|---|---|
| capture ISP, resizer and IMP registers | `py -3.12 z50-firmware-re\tools\usb\z50_debug.py capture --profile quick --label 4k30-preview` (`full`, `imp-deep`, `playback`, `irq`) | WI/WO/WW |
| LUT telemetry | `py -3.12 z50-sd-mods\builds\sd-menu-xa\read_xa.py [--live]` | XA…XM |
| player and screen monitor | on the camera: Setup → PLAY DEBUG → USB MONITOR → OK (ON); on the PC [`z50-sd-mods\builds\sd-menu-xl\Start-Monitor.ps1`](builds/sd-menu-xl/Start-Monitor.ps1) | XL, XM |
| OG30 and REC state log | `py -3.12 z50-sd-mods\builds\sd-menu-xl\trace_xl.py` | XL, XM |
| recording over USB | `py -3.12 z50-firmware-re\tools\usb\z50_record_test.py --app-mode` | any |

Every client writes a report or log into its own `report/` folder and changes nothing on the card.

`z50_debug.py` reads with words (FEE2) by default. `--bulk-ram` switches to FEE0, but on S76 that data phase hung the
camera's PTP stack: use it only when you need it.

### 4.3 Recording video from the PC

The sequence: `D1F0=1` (application mode) → `0x9201` Live View → check that `D0A4 == 0` → `0x920A` start → frames `0x9203` →
`0x920B` stop → events `0x4002` and `0xC108`.

`0xA004` means recording is prohibited: see the `D0A4` bits for the reason. `D1F0` is reset only by switching the camera off.

### 4.4 Your own script

Template: `send` for `0x94FD`, `read` for `0x94FF` (returns `(data, (code, params))`), `write` for `0x94FE`.

- Log every call: time, code, parameters, SHA-256 of the data (as `z50_debug.py` does).
- If a command got no answer, do not send it again: read the camera state first.

## 5. Adding your own command (packet) to the firmware

### 5.1 Pick the base and find the addresses

```powershell
py -3.12 z50-sd-mods\tools\z50fw\z50fw.py info releases\firmware\EG1630XM-latest\EG1630XM.BIN
```

Example output:

```
next append address: 0x11e1fef0  (free up to the builders' limit 0x11e20000: 272 bytes)
PTP 0x94FD: +0x0c 0x00000000  +0x10 0x11e1f485  +0x14 0x1053d67d  (slots 0x11387fec/+4/+8)
PTP 0x94FE: +0x0c 0x1053d683  +0x10 0x1053d693  +0x14 0x1053d699  (slots 0x11388008/+4/+8)
PTP 0x94FF: +0x0c 0x00000000  +0x10 0x11e147e1  +0x14 0x11e14841  (slots 0x11388024/+4/+8)
```

- **next append address** — where `z50fw` will append your code. Build the code for exactly this address.
- **The 0x11E20000 limit.** Every published builder (WO…XM) keeps below it. After XM there are 272 free bytes: enough for a
  short C handler (−Os). `z50fw` refuses to build past the limit. Going past it is possible only with `--allow-unchecked`
  and only after QEMU and camera checks. Why the limit is exactly here is not recorded in the documents.
- **Slot** — the address of the word you replace: `0x94FD` begin = `0x11387FF0`, `0x94FF` begin/data = `0x11388028`/`0x1138802C`,
  `0x94FE` receive/begin/data = `0x11388008`/`0x1138800C`/`0x11388010`. The slot's current value becomes your "previous handler".

### 5.2 Pick the transport

| Need | Operation | What to hook | Example |
|---|---|---|---|
| return up to 4 numbers | `0x94FD` | slot +0x10 | [`xa.c`](builds/sd-menu-xa/xa.c) (FEED), `build_usbwrite.py` (FEE4/FEE7) |
| send a data block to the PC | `0x94FF` | +0x10 (checks) and +0x14 (send `0x104198FC(ctx, src, len, 5000)`) | S70R/XL builders (`FEE0`, `FEEB`) |
| receive data into the camera | `0x94FE` | **all three**: +0x0C, +0x10, +0x14 | [`z50-firmware-re/tools/fwpatch/build_usbwrite.py`](https://github.com/n510z/z50-firmware-re/blob/main/tools/fwpatch/build_usbwrite.py) (FEE3) |

The S146/S147 lesson `[CAM]` about `0x94FE`:

- Without hooking slot +0x0C the transport does not find the sub-command and aborts the receive: WPD `0x802A0006`.
- The +0x0C handler must fill the caller's pointers (r2 — buffer, r3 — length) via `0x10419810`/`0x10419824`, as the
  stock stub `0x10328582` does. Otherwise the USB session wedges until a reboot.

### 5.3 Pick a code and a tag

**Taken codes:**
- `FEE0`–`FEE4`, `FEE7` — the USBW line;
- `FEEB`, `FEED` — XA…XM.

The stock sub-commands are the 161 records of table `0x1138A154` (codes F0xx–F3xx, A0xx, B0xx, C001). There are no `FExx`
codes among them.

**Free:** for example `FEE5`, `FEE6`, `FEE8`–`FEEA`, `FEEC`, `FEEE`, `FEEF`.

Add your own tag in param3 (four ASCII letters, e.g. `'MYN1'` = `0x314E594D`). Then a stray request with the same code goes
to the previous handler.

Never use the stock `F001` (service entry) and `F02E` (write): on the Z6/Z7 they change NVRAM.

### 5.4 Write the handler

A C template for `0x94FD`, after `builds/sd-menu-xa/xa.c`:

```c
// my_usb.c — own command FEE8 on top of XM. Movie mode only, read-only.
#include <stdint.h>
typedef volatile const unsigned *words;
#define PREV      0x11e1f485u   /* what slot 0x11387ff0 held in the base (z50fw info) */
#define SEND_RESP 0x1041998bu   /* (req, 0x2001, 5, params, 0), Thumb */
#define MY_CODE   0xfee8u
#define MY_TAG    0x314e594du   /* 'MYN1' */
#define MOVIE     (*(volatile const unsigned *)0xc24df5f4u)   /* 1 = movie (as in XA/XL) */

unsigned my_usb(unsigned a, words req, unsigned c, unsigned d) {
    if (!req || req[0] != 32 || req[3] != MY_CODE || req[5] != MY_TAG || req[6] || req[7])
        return ((unsigned (*)(unsigned, words, unsigned, unsigned))PREV)(a, req, c, d);
    unsigned r[5];
    for (unsigned i = 0; i < 5; i++) ((volatile unsigned *)r)[i] = 0;   /* no memset: there is no libc */
    r[0] = 0x2001;
    if (MOVIE != 1) r[0] = 0xa001;          /* photo mode: refuse */
    else            r[1] = req[4] + 1;      /* your logic; param2 = req[4] */
    ((void (*)(words, unsigned, unsigned, unsigned *, unsigned))SEND_RESP)(req, 0x2001, 5, r, 0);
    return 0;
}
```

Rules for the handler:

- No `.data` and no `.bss`: the image is ROM. Keep constants in the code and state in a known RAM area.
- Always pass a foreign request to `PREV` with the same four arguments. Never answer foreign requests silently.
- Read addresses only from checked ranges: RAM `0x80000000–0xD1000000`, image `0x10020000–0x12000000`. MMIO only as aligned
  words and only from windows already captured on the camera.
- A write or a call needs the movie-mode gate: `MOVIE == 1` or `0x10172412(0x158E) == 1`, as in the USBW line.
- No long loops or waits in the handler: it runs in the PTP task.

### 5.5 Build the code for the address

The compiler is xPack `arm-none-eabi-gcc` 15.2 (the `GCC_BIN` path in
[build_nka.py](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/build_nka.py)). The same path `build_xa.py` uses:

```python
import sys, struct; from pathlib import Path
sys.path.insert(0, r'z50-qemu-emulator\workspace-2026-12-16\tools')
import build_nka as gcc
elf = gcc.link([Path('my_usb.c')], gcc.LOADER_LD, {'BASE': '0x11e1fef0'}, 'my_usb', Path('tmp'), 'my',
               flags=['-mno-unaligned-access'])
assert not any((elf.section(k) or {}).get('size') for k in ('.data', '.bss'))
fn = elf.symbols['my_usb']                      # odd: Thumb
assert fn & 1 and elf.section('.text')['addr'] == 0x11e1fef0
Path('my_usb.bin').write_bytes(elf.bytes('.text'))
print(hex(fn), len(elf.bytes('.text')), 'bytes')
```

### 5.6 The z50fw recipe

```powershell
py -3.12 z50-sd-mods\tools\z50fw\z50fw.py new XN --base XM
```

Put two edits into `recipes\my-XN.json`. The first appends the code, the second switches the slot. `old` is the slot's
current bytes in little-endian, `u32` is the address of your function:

```json
"edits": [
  {"append": true, "file": "my_usb.bin", "note": "FEE8 handler"},
  {"addr": "0x11387ff0", "old": "85f4e111", "u32": "0x11e1fef1", "note": "0x94FD begin -> my_usb (prev 0x11e1f485)"}
]
```

```powershell
py -3.12 z50-sd-mods\tools\z50fw\z50fw.py make z50-sd-mods\tools\z50fw\recipes\my-XN.json --package D:\nikon\Z_50_0260.bin
```

`z50fw` checks the old bytes, the 0x11E20000 limit and the CRC-16. It produces `EG1630XN.BIN` and the card archive.
The "append code + switch the slot" path itself was checked on XM on 2026-12-16: the CRC is valid and the slot points to the
appended code `[STATIC]`. Such a build was never run on a camera.

### 5.7 Check without the camera, then on the camera

1. **Unicorn.** Call the slot function with a synthetic container `struct.pack('<IHHI5I', 32, 1, 0x94FD, 1, MY_CODE, x, MY_TAG, 0, 0)`.
   Examples: `builds/sd-menu-xa/test_xa.py` and `builds/sd-menu-xl/test_usb.py`. Check:
   - your reply;
   - the `0xA001` refusal in photo mode;
   - that a foreign code, a foreign tag and a short container go to `PREV`;
   - that camera memory did not change.
2. **QEMU.** The real handler from the operation table with a PTP container and a stop at `0x1041998A`
   (`builds/sd-menu-xa/qemu_xa.py`). Plus the photo-path check (`photo_safety_probe`, see the emulator).
3. **Into the chain.** `z50fw.py add XN EG1630XN.BIN --parent XM --builder <your builder>`, the build document per
   [AGENT-HANDOFF.md](https://github.com/n510z/z50-open-gate/blob/main/collection/AGENT-HANDOFF.md) §4.
4. **Camera.** A short session: page 0 or identity first, then one new command. Save the log into `report/`.
   Rollback — the stock or previous firmware through the same update menu.

## 6. Safety

- Reads only through address whitelists. RAM writes and function calls only in movie mode.
- The photo path, NVRAM and the image area (`0x10020000…`) are never written: the CPU can only read the image, a write to it
  gives a Data abort.
- Do not send `F001`/`F02E` or any stock sub-command at random.
- If the camera stops answering (`0x80070079`, `0x800704C7`), stop sending commands. Switch the camera off; if it does not
  switch off, pull the battery. `D1F0` and the modes then return to their defaults.
- One new command per session, emulator first. Tag every result `[CAM]`, `[QEMU]`, `[UNI]` or `[STATIC]`.

## 7. Common answers and what they mean

| Answer | Meaning | What to do |
|---|---|---|
| `0x200F` on Live View, no `94FD` in the list | the camera is off or USB is not in MTP/PTP mode | switch it on, check the USB mode |
| `0x2006` / `0x201D` (outer) | the sub-command is unknown to this build, or there are not 5 parameters | check the build (section 2) and the parameter count |
| outer `0x2001`, param[0] `0xA001` | photo mode or the monitor is off | switch to movie, turn USB MONITOR on |
| param[0] `0x2019` | the data is changing or the object is not ready | retry later, close the menu |
| `0xA004` on `0x920A` | recording is prohibited | read `D0A4`, set `D1F0=1` |
| WPD `0x802A0006` on `0x94FE` | slot +0x0C is not hooked | see `build_usbwrite.py` |
| WPD `0x80070079` | the camera does not answer (PTP stack hung) | stop; switch the camera off or pull the battery |

## 8. Where things are

| What | Where |
|---|---|
| PTP client, debugger, probes, recording | [z50-firmware-re/tools/usb](https://github.com/n510z/z50-firmware-re/blob/main/tools/usb/INSTRUCTION.md) |
| reference: channel, FEE0–FEE7, gates, session photos | [z50-firmware-re/docs/usb-debugging.md](https://github.com/n510z/z50-firmware-re/blob/main/docs/usb-debugging.md) |
| FEE3/FEE4/FEE7 builder (USBW line) | [z50-firmware-re/tools/fwpatch/build_usbwrite.py](https://github.com/n510z/z50-firmware-re/blob/main/tools/fwpatch/build_usbwrite.py) |
| FEED page monitor in C | [builds/sd-menu-xa/xa.c](builds/sd-menu-xa/xa.c), [build_xa.py](builds/sd-menu-xa/build_xa.py), [read_xa.py](builds/sd-menu-xa/read_xa.py) |
| FEEB player monitor, OG30 log | [builds/sd-menu-xl](builds/sd-menu-xl/README-RU.md) |
| Open Gate USB session scripts | [../z50-open-gate/tools/z50_usb](https://github.com/n510z/z50-open-gate/blob/main/tools/z50_usb/README.md) |
| firmware builder, slot addresses | [tools/z50fw](tools/z50fw/README.md) (`info`, `new`, `make`, `add`) |
