# Nikon Z 50 · YA firmware and complete SD add-ons

[Русский](README.ru.md)

## Nikon Z50 C2.60 · YA · Windows и macOS / Windows and macOS

**RU** · Для последней экспериментальной версии YA достаточно этой папки и вашего файла Nikon. В комплекте Open Gate 3840×2560 25p и 3216×2160 30p, 17 LUT, 10 меню, 10 приложений NKA, сетки и инструменты. В YA изменено ожидание готовности ISP при выборе LUT. Команда `z50fw.py latest` по-прежнему собирает предыдущую XZ.

**EN** · This folder and your Nikon file are enough to build YA, the latest experimental version. It includes Open Gate 3840×2560 25p and 3216×2160 30p, 17 LUTs, 10 menus, 10 NKA apps, guides and tools. YA changes how the LUT picker waits for the ISP. The separate `z50fw.py latest` command still builds the earlier XZ.

> **Только для оригинальной Nikon Z50, база C2.60.** Для сборки камера и карта не нужны.
>
> **Автор проекта проверил YA на реальной Nikon Z50.** Прошивка остаётся экспериментальной. При обновлении возможен сбой, после которого камера перестанет загружаться. Если это произошло, сначала прочитайте [руководство по восстановлению Z50 через SAPP](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md). Восстановление не гарантировано.
>
> **Original Nikon Z50 only, based on C2.60.** You can build without a camera or SD card.
>
> **The project author tested YA on a physical Nikon Z50.** This firmware is still experimental. An update can fail and leave the camera unable to start. If that happens, read the [Z50 SAPP recovery guide](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md) before attempting recovery. Recovery is not guaranteed.

### 1. Подготовка / Get the files

| Русский | English |
|---|---|
| [Скачайте ZIP этого проекта](https://github.com/n510z/z50-sd-mods/archive/refs/heads/main.zip) и распакуйте на компьютер. Откройте папку с `build.py`. | [Download this project](https://github.com/n510z/z50-sd-mods/archive/refs/heads/main.zip), extract it on your computer and open the folder containing `build.py`. |
| Установите [Python 3.12](https://www.python.org/downloads/release/python-31210/). Оставьте около 1 ГБ свободного места. | Install [Python 3.12](https://www.python.org/downloads/release/python-31210/). Allow about 1 GB of free space. |
| Скачайте [Z 50 C2.60 у Nikon](https://downloadcenter.nikonimglib.com/en/download/fw/555.html). Положите `Z_50_0260.bin` **рядом с build.py**. | Download [Z 50 C2.60 from Nikon](https://downloadcenter.nikonimglib.com/en/download/fw/555.html). Put `Z_50_0260.bin` **next to build.py**. |

### 2. Сборка / Build

**Windows** · В адресной строке Проводника в этой папке введите `powershell` и нажмите Enter. / Type `powershell` in the folder's address bar in File Explorer and press Enter.

```powershell
py -3.12 -I -S -B build.py
```

**macOS** · В Терминале введите `cd` и пробел, перетащите папку из Finder и нажмите Return. / In Terminal, type `cd` and a space, drag the folder from Finder and press Return.

```sh
python3.12 -I -S -B build.py
```

### 3. Проверка / Verify

**RU** · Дождитесь **`PASS YA 99/99`**. Сначала собирается XZ, затем YA. Результат в `out-YA/SD-card/`, копия в `out-YA/YA-card.zip`. Повторный запуск создаст `out-YA-2` и далее. Если проверка не прошла, остановитесь.

**EN** · Wait for **`PASS YA 99/99`**. XZ is built first, then YA. Find the files in `out-YA/SD-card/` and a ZIP copy in `out-YA/YA-card.zip`. Subsequent runs create `out-YA-2`, etc. Stop if verification fails.

**EG1630YA.BIN · SHA-256**

`9f2e6e8975db9da71ddf1c17e400897c24821709c1e769c7a0ee1841126ba139`

**RU** · Перед переносом сохраните резервную копию карты. В корень чистой SD идут только `EG1630YA.BIN` и папка `MODS` из `SD-card`. На карте должен быть один `EG1630*.BIN`. Замена одних MODS не обновит XZ до YA.

**EN** · Back up your card first. Copy only `EG1630YA.BIN` and `MODS` from `SD-card` to the root of a clean card. Keep one `EG1630*.BIN` there. Replacing MODS alone will not upgrade XZ to YA.

### Troubleshooting

- If Terminal cannot find Python after installing from Python.org, reopen Terminal and run `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12 -I -S -B build.py` in the project folder.
- If the input check fails, verify the filename, model and C2.60 version. Never rename another model's firmware.
- On macOS, from the output directory run `cd SD-card && shasum -a 256 -c ../SD-card-SHA256.txt`. Expect 99 OK lines. ZIP metadata may differ between platforms. Compare the files inside.
- Two builds passed on macOS with Python 3.12.7 using a separate kit. The public command was tested on Windows. These checks cover the build output.
- The alternative `BUILD-YA.cmd` produces a ZIP and BIN and ends at `PASS YA candidate`. Use `build.py` for the extracted folder and the 99/99 check.

## Copy to the card

If you already have the finished `YA-card.zip`, start here. The builder never accesses your SD card.

1. Back up the card, including custom menus, CFG and existing firmware. Prepare a separate clean SD card formatted by the camera. Disconnect the camera from USB.
2. Extract the **contents** of `YA-card.zip` to the SD root. Verify `EG1630YA.BIN` in the root and `MODS/MENU/MOD01.Z50` under it. Keep exactly one `EG1630*.BIN`. Leave the builder, Nikon package and ZIP on the PC.
3. If you already have the full XZ kit with ZC3 and CAL VIDEO V5, the MODS files match YA. Preserve your settings and replace only the previous BIN. The Picture Control fix requires installing YA through the camera firmware version menu with a fully charged battery. Do not interrupt the update.
4. Open **i → Picture Control** and select a LUT. Press OK after `YA ISP READY`. During `YA LOADING ISP` use MENU to cancel. If it times out, reopen the picker. The `XZ 2160 30P` label is retained for CAL compatibility.
