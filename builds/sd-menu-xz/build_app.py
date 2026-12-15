from pathlib import Path
import sys,hashlib
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent.parent/'emulator/tools'))
import build_nka as gcc
gcc.APPS['luttest']=([D/'luttest.c'],'lut_main','LUTTEST',['-mno-unaligned-access'])
data,info=gcc.build_app('luttest')
(D/'kit/MODS/APPS/LUTTEST.NKA').write_bytes(data)
p=Path('MODS/MENU/MOD03.Z50')
(D/'kit'/p).write_bytes((D.parent/'sd-menu-xy/kit'/p).read_bytes().rstrip()+b'\r\napp|LUTTEST.NKA|AUTO LUT 18 SHOTS\r\n')
print(info,hashlib.sha256(data).hexdigest())
