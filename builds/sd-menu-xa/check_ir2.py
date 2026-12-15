from pathlib import Path
import json,hashlib,struct,binascii
p=Path('../10-Z50-EXPERIMENTS-MEMORY-RU.md')
b=p.read_bytes()
nl=b'\r\n' if b'\r\n' in b[:300] else b'\n'
line='**15.12.2026. [XA на камере, IR против OFF, тестовая пара IR2](sd-menu-xa/PHYSICAL-XA-RU.md)**. Подтверждена версия XA. Сначала 0x2019 и штатное меню. После ручного выбора подтверждены IR поколения 7 и обе CRC. На светлом верху красный, на тёмном корпусе бирюзовый переходит в зелёный. Даже при OFF поколения 8 чтение HS расходится со штатным. IR2 пока проверен только в модели.'.encode()
if b'sd-menu-xa/PHYSICAL-XA-RU.md' not in b:
 i=b.index(nl)+len(nl)
 p.write_bytes(b[:i]+nl+line+nl+b[i:])
e=Path('E:/')
files=json.load(open('out/release.json'))['files']
h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
print('EG',list(e.glob('EG*.BIN')))
print('diffs',[(n,h(e/n) if (e/n).is_file() else None) for n,v in files.items() if not (e/n).is_file() or h(e/n)!=v])
for n in ['ZCLRA.CFG','ZCLRB.CFG']:
 d=(e/n).read_bytes()
 print(n,int.from_bytes(d[4:8],'little'),d[12:25].split(b'\0')[0],binascii.crc32(d[:-4])==int.from_bytes(d[-4:],'little'))
