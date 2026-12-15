from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from menu_two import D,rel,new
import json, hashlib, binascii
report=D/'report'
fw=D/'out/EG1630XY.BIN'
assert not binascii.crc_hqx(fw.read_bytes(),0)
assert hashlib.sha256(fw.read_bytes()).hexdigest()==json.loads((report/'build.json').read_text())['sha']
assert (D/'kit'/rel).read_bytes()==new
with ZipFile(D/'out/XY-update.zip','w',ZIP_DEFLATED,compresslevel=3) as z:
 z.write(fw,fw.name)
 z.write(D/'kit'/rel,rel.as_posix())
with ZipFile(D/'out/XY-update.zip') as z:
 assert z.testzip() is None and z.read(rel.as_posix())==new
p=D/'README-RU.md'
s=p.read_text(encoding='utf-8-sig')
if '## Меню с двумя профилями' not in s:
 (report/'previous-geometry.md').write_text(s,encoding='utf8')
 p.write_text("""# Nikon Z 50 · XX и XY

## Меню с двумя профилями

| Профиль записи | Частота |
|---|---|
| OG 3840×2560 | 25 кадров/с |
| OG 3216×2160 | 30000/1001 кадра/с |

В VIDEO PROFILES и в списке размеров записи остались два дополнительных режима. Обе строки 4096×2304 исключены из [MOD01.Z50](kit/MODS/MENU/MOD01.Z50). Штатные режимы Nikon сохранены.

Для камеры с XX или XY достаточно [обновления меню](out/OpenGate-2.zip). В архиве один файл MODS/MENU/MOD01.Z50. После замены полностью закройте меню и откройте снова. При включённом ранее режиме 4096 выберите один из оставшихся профилей перед записью.

[Обновление с образом XY](out/XY-update.zip) дополнительно содержит EG1630XY.BIN. Оставляйте в корне один EG*.BIN. Установку на камеру выполняет владелец. Для удаления режимов прошивать камеру не требуется. XY экспериментальная, на физической камере не проверена.

Проверки в эмуляторах — [XX](report/two-EG1630XX-saved.json), [XY](report/two-EG1630XY-saved.json), [16 сценариев](report/two-switch.json). В тестах моделировались сенсор и события записи. Физическая запись MOV на XY не проверялась.

![Список на XY](report/two-EG1630XY.png)
""",encoding='utf8')
