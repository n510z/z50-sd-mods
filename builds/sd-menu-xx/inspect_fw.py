from pathlib import Path
import re,struct
fw=Path('../sd-menu-xw/out/EG1630XW.BIN').read_bytes()
B=0x10020000
for d,n,loc in [(fw[0x11e10000-B:],'eg',0x11e10000)]+[(f.read_bytes(),f.name,0) for f in Path('E:/').glob('*.NKA')]:
 print(n)
 for v in [0x102e3643,0x102e3647,0x102e37b9,0x102e36d3,0x102924fb,0x11e17a00,0x11e18000]:
  l=[hex(i.start()+loc) for i in re.finditer(re.escape(struct.pack('<I',v)),d)]
  if l:print(hex(v),len(l),l[:14])
 print([(hex(i.start()+loc),i.group().decode()) for i in re.finditer(rb'A:\\[\x20-\x7e]*|[A-Z0-9]{2,8}\.(?:CFG|LOG|TXT|NKA|GDE|Z50|DAT|LAB)',d)][:45])
