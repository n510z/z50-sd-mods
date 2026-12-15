from pathlib import Path
import capstone as cs,struct
f=Path('../sd-menu-xm/out/EG1630XM.BIN').read_bytes()
b=0x10020000
d=cs.Cs(cs.CS_ARCH_ARM,cs.CS_MODE_THUMB)
def dis(a,n):
 for i in d.disasm(f[a-b:a-b+n],a):
  v=''
  if '[pc,' in i.op_str:v='=%08x'%struct.unpack_from('<I',f,(i.address&~3)+4+i.operands[-1].mem.disp-b)[0]
  print('%08x'%i.address,i.mnemonic,i.op_str,v)
d.detail=True
def calls(to):
 import numpy as np
 z=np.frombuffer(f,dtype='<u2').astype(np.int64)
 idx=np.nonzero(((z[:-1]&0xf800)==0xf000)&((z[1:]&0x9000)==0x9000))[0]
 a=z[idx];c=z[idx+1];s=(a>>10)&1
 t=b+idx*2+4+(((a&1023)<<12)|((c&2047)<<1)|((1^s^((c>>13)&1))<<23)|((1^s^((c>>11)&1))<<22))-(s<<24)
 return [int(x) for x in b+idx[t==to]*2]
