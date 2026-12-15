from pathlib import Path
import sys,hashlib
D=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D.parent.parent/'emulator/tools'))
import build_nka as gcc
gcc.APPS['callut']=([D/'cal/callut.c'],'cal_main','CALLUT',['-mno-unaligned-access'])
data,info=gcc.build_app('callut')
(D/'cal/card/MODS/APPS/CALLUT.NKA').write_bytes(data)
print(info,hashlib.sha256(data).hexdigest())
