from pathlib import Path
import sys,hashlib
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent.parent/'emulator/tools'))
import build_nka as gcc
gcc.APPS['vidlut']=([D/'video/vidlut.c'],'video_main','VIDLUT',['-mno-unaligned-access'])
data,info=gcc.build_app('vidlut')
(D/'video/VIDLUT.NKA').write_bytes(data)
print(info,hashlib.sha256(data).hexdigest())
