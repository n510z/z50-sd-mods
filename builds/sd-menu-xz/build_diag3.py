from pathlib import Path
import sys,hashlib
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent.parent/'emulator/tools'))
import build_nka as gcc
gcc.APPS['luttest']=([D/'diag3/luttest.c'],'lut_main','LUTTEST',['-mno-unaligned-access'])
data,info=gcc.build_app('luttest')
(D/'diag3/LUTTEST.NKA').write_bytes(data)
print(info,hashlib.sha256(data).hexdigest())
