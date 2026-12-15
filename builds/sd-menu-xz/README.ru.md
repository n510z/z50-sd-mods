# XZ · исходники и стенд

[English](README.md)

[Инструкция](../../docs/35-Z50-XZ.ru.md) · [Проверка цвета](../../docs/34-Z50-COLOR.ru.md) · [Профили записи](../../docs/33-Z50-PLAY-OG.ru.md)

Из корня github2, Python 3.12, штатная C2.60 по указанному пути. Выберите отдельную папку вывода.

```powershell
py -3.12 -B z50-sd-mods\tools\z50fw\z50fw.py latest --package ..\z50-work\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B z50-sd-mods\tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

## Повтор калибровки и проверок [UNI]

Запускайте в новой локальной папке. Скрипты пересоздают там результаты. Пакеты Python и GCC перечислены в [инструкции](../../FIRMWARE-BUILD.ru.md). В kit лежит зафиксированный комплект карты. Расчёт отдельно создаёт cal3/card. Сверьте 39 SHA-256 с [данными карты](cal3/installed-picker.json). Для команд ниже карта не нужна. Имена тестовых JPEG, время аппаратных операций и сигналы сенсора моделируются. Сохранённые логи QEMU проверяют подключение меню.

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
