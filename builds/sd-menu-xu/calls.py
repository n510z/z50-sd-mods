import numpy as np,sys
from pathlib import Path
base=0x10020000
b=Path('../sd-menu-xs/out/EG1630XS.BIN').read_bytes()
v=np.frombuffer(b[:0xa00000],'<u2')
idx=np.where(((v[:-1]&0xf800)==0xf000)&((v[1:]&0x9000)==0x9000))[0]
a=v[idx].astype('i8');d=v[idx+1].astype('i8')
s=a>>10&1
dst=base+idx*2+4+(a&1023)*4096+(d&2047)*2 - s*2**24 + ((d>>13^s^1)&1)*2**23+((d>>11^s^1)&1)*2**22
for g in sys.argv[1:]:
 x=int(g,16)
 print(g,[hex(i) for i in (base+idx[dst==x]*2)][:50], 'ptr',hex(base+b.find((x|1).to_bytes(4,'little'))))
