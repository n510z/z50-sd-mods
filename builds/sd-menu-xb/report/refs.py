from pathlib import Path
import numpy as np
b=Path('../sd-menu-xa/out/EG1630XA.BIN').read_bytes()
a=np.frombuffer(b,dtype='<u2').astype('int64')
idx=np.where(((a[:-1]&0xf800)==0xf000)&((a[1:]&0x9000)==0x9000))[0]; x=a[idx];y=a[idx+1];s=(x>>10)&1
t=0x10020004+2*idx-(s<<24)+((1^s^((y>>13)&1))<<23)+((1^s^((y>>11)&1))<<22)+((x&1023)<<12)+((y&2047)<<1)
for target in [0x104f0d8a,0x104f11ea,0x104f0e12,0x104f232a,0x104f1600,0x104f20d2,0x104b428c,0x10507730,0x1051889e,0x104f0e96,0x104f0d7a]:
 print(hex(target),[hex(i*2+0x10020000) for i in idx[t==target]])
